"""Self-healing: put a broken review or run back in working order before a command carries it on.

The script part runs by itself at the start of `review start|resume|run` and `run resume`, and on demand with
`workboy heal <review key or run slug>`. It finds what is wrong, fixes what a script can fix safely, and says the rest in
plain words. Running it twice changes nothing the second time.

Its safety rules (the owner's, for everything workboy does):
- uncommitted work is never deleted: in a REVIEW worktree it is kept as a commit under workboy's own git name
  refs/workboy/stash/<run>-<time> (never in the stash list the owner's main checkout shares), and the owner is told the
  command that brings it back; a build run's worktree is never touched;
- the main checkout is never changed, and no database is ever dropped;
- a run's database names always come from its slug (they start with rx_run_), whatever a file says;
- a file a repair overwrites is first copied to <name>.bak-<YYYYmmdd-HHMMSS>.

`--ai` (`--heal-ai` on the other commands) hands what the script could not fix to Haiku, working only on COPIES of the
record files in a staging folder, with no shell and no access to anything else. Its results are checked, the fields
that could point at another run's databases or containers are put back to the values workboy derives, and only then
are they copied back (old files kept as .bak copies)."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

import workboy as fm

HEAL_BUDGET_USD = 0.5      # one Haiku repair
REVIEW_PREFIX = "rv-"       # the run name start of a review (review.RUN_PREFIX); only those worktrees are ever cleaned
HEAL_TIMEOUT_S = 600
HEAL_MODEL = "haiku"
HERE = os.path.dirname(os.path.realpath(__file__))
CONTRACT = os.path.join(HERE, "prompts", "heal", "contract.md")

# the record files Haiku may see (copies) and the ones whose repaired copy may come back
REVIEW_FILES = ("setup.json", "RECORD.md", "SETUP.md", "spec.md", "changemap.json")
RUN_FILES = ("run.json", "state.json")
WRITABLE = ("setup.json", "run.json", "state.json", "RECORD.md")


class Report:
    """What the heal did (`fixed`) and what it could not do (`problems`), each a plain sentence. `dry`: nothing is
    changed, the lines say what would be done."""

    def __init__(self, dry=False):
        self.fixed, self.problems, self.dry = [], [], dry

    def fix(self, line):
        self.fixed.append(line)
        fm.say(("would fix: " if self.dry else "repaired: ") + line)

    def problem(self, line):
        self.problems.append(line)
        fm.say("could not repair: " + line)


def read_json(path):
    """(object, "ok" | "missing" | "corrupt"). A file that is not a JSON object counts as corrupt."""
    try:
        with open(path) as f:
            obj = json.load(f)
    except FileNotFoundError:
        return None, "missing"
    except (OSError, ValueError):
        return None, "corrupt"
    return (obj, "ok") if isinstance(obj, dict) else (None, "corrupt")


def git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], text=True, capture_output=True)


def now_stamp():
    return time.strftime("%Y%m%d-%H%M%S")


def backup(path, move=False):
    import review as rv
    return rv.backup_file(path, move=move)


# ---------------------------------------------------------------- what a run must look like

def is_pms(profile):
    return getattr(profile, "NAME", None) == "pms" and hasattr(profile, "db_names")


def derived(profile, common, slug):
    """The fields of a run record that workboy decides from the slug alone. Nothing a file says may change them."""
    project = profile.project_name(slug)
    return {"slug": slug, "profile": profile.NAME, "repo": os.path.dirname(common), "git_common_dir": common,
            "path": profile.worktree_path(slug), "project": project, "container": f"{project}-{profile.SERVICE}-1",
            "service": profile.SERVICE, "exec_user": profile.EXEC_USER,
            "compose_file": os.path.join(fm.runs_dir(common), slug, "compose.yml"),
            "phpunit_candidates": list(profile.PHPUNIT_CANDIDATES), "planned_databases": profile.db_names(slug)}


def enforce_derived(profile, common, rec, rep, who="the run record"):
    """Put every derived field back to its derived value. Recorded databases keep only names this run owns."""
    want = derived(profile, common, rec["slug"])
    changed = []
    for k, v in want.items():
        if rec.get(k) != v:
            changed.append(k)
            rec[k] = v
    dbs = rec.get("databases") if isinstance(rec.get("databases"), dict) else {}
    own = {k: v for k, v in dbs.items() if want["planned_databases"].get(k) == v}
    if own != dbs:
        changed.append("databases")
        rec["databases"] = own
    if changed:
        rep.fix(f"{who} of {rec['slug']} named the wrong {', '.join(changed)}; set them back to the values workboy "
                "derives from the run's name (its own worktree, container and rx_run_ databases)")
    return changed


def worktree_entries(repo):
    out = git(repo, "worktree", "list", "--porcelain").stdout
    entries, cur = [], {}
    for line in out.splitlines() + [""]:
        if not line:
            if cur:
                entries.append(cur)
            cur = {}
            continue
        k, _, v = line.partition(" ")
        cur[k] = v
    return entries


def entry_at(repo, path):
    real = os.path.realpath(path)
    for e in worktree_entries(repo):
        if os.path.realpath(e.get("worktree", "")) == real:
            return e
    return None


# ---------------------------------------------------------------- the run's compose file

def compose_problems(profile, rec):
    """Why the run's compose.yml can not be used as it is ([] when it can). A file the owner edited by hand that still
    has only the run's one service, under the run's own project, container and worktree, is fine."""
    path = rec.get("compose_file")
    if not path:
        return ["the run record names no compose file"]
    try:
        with open(path) as f:
            text = f.read()
    except FileNotFoundError:
        return ["it is missing"]
    except OSError as e:
        return [f"it cannot be read ({e.strerror})"]
    try:
        doc = fm.parse_yaml(text)
    except fm.WorkboyError:
        return ["it is not valid YAML"]
    if not isinstance(doc, dict):
        return ["it is not valid YAML"]
    out = []
    if doc.get("name") != rec["project"]:
        out.append(f"it names the project {doc.get('name') or '(none)'} instead of {rec['project']}")
    services = doc.get("services") if isinstance(doc.get("services"), dict) else {}
    if list(services) != [profile.SERVICE]:
        out.append(f"it has the services {', '.join(services) or '(none)'} instead of only {profile.SERVICE}")
    svc = services.get(profile.SERVICE)
    if isinstance(svc, dict):
        if svc.get("container_name") not in (None, "", rec["container"]):
            out.append(f"it names the container {svc['container_name']} instead of {rec['container']}")
        vols = svc.get("volumes") if isinstance(svc.get("volumes"), list) else []
        if not any(str(v).startswith(rec["path"] + ":") for v in vols):
            out.append(f"it does not mount the run's own worktree {rec['path']}")
    return out


def regenerate_compose(profile, common, rec, rep):
    """Write the run's compose.yml again from the run record (the old file is kept as a .bak copy). The base compose
    file comes from the run's worktree (else the main checkout at the run's base), the ports from its .env."""
    wt = rec["path"]
    src, ref = (wt, "HEAD") if os.path.isdir(wt) else (rec["repo"], rec.get("base") or profile.DEFAULT_BASE)
    _, base_text = fm.base_file(src, ref, profile.COMPOSE_CANDIDATES)
    env_path = os.path.join(wt, ".env")
    if base_text is None or not os.path.isfile(env_path):
        rep.problem(f"the compose file of {rec['slug']} must be made again, but "
                    + ("the repo has no compose file to make it from" if base_text is None else
                       f"the run's {env_path} is missing") + "; remove the run and start it again")
        return False
    if rep.dry:
        rep.fix(f"would write the compose file of {rec['slug']} again from the run record")
        return True
    with open(env_path, errors="replace") as f:
        env_text = f.read()
    limits = profile.container_limits() if hasattr(profile, "container_limits") else None
    text = fm.run_compose_text(profile, src, common, rec, ref, base_text, env_text, limits)
    bak = backup(rec["compose_file"])
    os.makedirs(os.path.dirname(rec["compose_file"]), exist_ok=True)
    with open(rec["compose_file"], "w") as f:
        f.write(text)
    fm.save_run(common, rec)
    rep.fix(f"wrote the compose file of {rec['slug']} again from the run record"
            + (f" (the old one is kept as {bak})" if bak else ""))
    return True


# ---------------------------------------------------------------- rebuilding a lost run record

def ports_of(rec_path, compose_file, profile):
    """The run's ports from its worktree's .env, else from its compose file. {} when neither has them."""
    ports = {}
    try:
        with open(os.path.join(rec_path, ".env"), errors="replace") as f:
            text = f.read()
        for k in profile.PORT_START:
            v = fm.env_get(text, k)
            if v and v.isdigit():
                ports[k] = int(v)
    except OSError:
        pass
    if len(ports) == len(profile.PORT_START):
        return ports
    try:
        with open(compose_file) as f:
            doc = fm.parse_yaml(f.read())
        found = (doc.get("services") or {}).get(profile.SERVICE, {}).get("ports") or []
    except (OSError, fm.WorkboyError, AttributeError):
        return ports
    inner = {"80": "APP_PORT", "9003": "XDEBUG_PORT"}
    for p in found:
        host, _, cont = str(p).rpartition(":")
        host = host.rpartition(":")[2]
        key = inner.get(cont) or ("VITE_PORT" if host == cont else None)
        if key and host.isdigit():
            ports.setdefault(key, int(host))
    return ports


def rebuild_run_json(profile, common, slug, rep, review_key=None):
    """run.json is lost or corrupt: make it again from the slug, `git worktree list` and the run's own files. A corrupt
    file is kept as run.json.bak-<time>. Returns the record, or None when there is too little to go on."""
    d = derived(profile, common, slug)
    path = fm.run_json_path(common, slug)
    entry = entry_at(d["repo"], d["path"])
    if not entry and not os.path.isfile(d["compose_file"]):
        rep.problem(f"the run record of {slug} is lost and neither its worktree nor its compose file is left to rebuild it "
                    "from; remove what is left with `workboy worktree rm " + slug + " --force`")
        return None
    ports = ports_of(d["path"], d["compose_file"], profile)
    if len(ports) != len(profile.PORT_START):
        taken = {v for r in fm.all_runs(common) if r.get("status") != "closed" for v in (r.get("ports") or {}).values()}
        for k, start in profile.PORT_START.items():
            if k not in ports:
                ports[k] = fm.pick_free_port(start, taken)
                taken.add(ports[k])
    branch = (entry or {}).get("branch", "").removeprefix("refs/heads/") or None
    rec = dict(d, status="running", branch=branch, base=profile.DEFAULT_BASE, ports=ports,
               databases=dict(d["planned_databases"]), created_at=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
               branch_reused=False, ready_at=None,
               rebuilt=f"rebuilt by workboy heal on {time.strftime('%Y-%m-%d %H:%M')} from the worktree list and the run's files")
    if review_key:
        rec["review"] = review_key
    if rep.dry:
        rep.fix(f"would rebuild the run record of {slug} from its worktree and compose file")
        return rec
    bak = backup(path, move=True)
    fm.save_run(common, rec)
    rep.fix(f"rebuilt the lost run record of {slug} from its worktree and compose file"
            + (f" (the unreadable one is kept as {bak})" if bak else ""))
    return rec


# ---------------------------------------------------------------- worktrees

def ensure_worktree(rec, rep):
    """A run's worktree folder that is gone: drop git's stale entry and add the worktree again on its branch."""
    main, path, branch = rec["repo"], rec["path"], rec.get("branch")
    if os.path.isdir(path):
        return True
    if os.path.exists(path):
        rep.problem(f"{path} exists but is not a folder; move it away and run the command again")
        return False
    if rep.dry:
        rep.fix(f"would add the worktree {path} again on {branch}")
        return True
    git(main, "worktree", "prune")
    if branch and git(main, "rev-parse", "--verify", "-q", f"refs/heads/{branch}").returncode == 0:
        p = git(main, "worktree", "add", "-q", path, branch)
    elif branch and git(main, "rev-parse", "--verify", "-q", f"{rec.get('base')}^{{commit}}").returncode == 0:
        p = git(main, "worktree", "add", "-q", "-b", branch, path, rec["base"])
    else:
        rep.problem(f"the worktree {path} is gone and its branch {branch or '(unknown)'} too; remove the run and start again")
        return False
    if p.returncode != 0:
        rep.problem(f"the worktree {path} is gone and adding it again failed: {(p.stderr or '').strip()[-300:]}")
        return False
    rep.fix(f"the worktree folder {path} was gone; added it again on {branch} (git's stale entry was dropped)")
    return True


def clean_review_worktree(wt, profile, rep, slug):
    """REVIEW worktrees only (never a build run's, never the main checkout): a merge left half done is aborted, and any
    other uncommitted change to tracked files is kept as a commit under refs/workboy/stash/<slug>-<time>, then cleared,
    so the review can move its branch. Nothing is deleted, and git's stash list (shared with the main checkout) is not
    used: the owner's own stash entries stay where they are."""
    if not wt or not os.path.isdir(wt):
        return
    if not str(slug or "").startswith(REVIEW_PREFIX):
        rep.problem(f"not cleaning {wt}: its run {slug} is not a review (only review worktrees are ever cleaned)")
        return
    tenant = getattr(profile, "TENANT_TEST_SUPPORT_FILE", None)
    if tenant and hasattr(profile, "supports_tenant_test_db") and profile.supports_tenant_test_db(wt):
        flagged = git(wt, "ls-files", "-v", "--", tenant).stdout.startswith("S ")
        committed = git(wt, "show", f"HEAD:{tenant}").stdout
        if not flagged and not profile.text_supports_tenant_test_db(committed) and not rep.dry:
            git(wt, "update-index", "--skip-worktree", tenant)   # workboy's own patch, not the owner's work
    merging = git(wt, "rev-parse", "-q", "--verify", "MERGE_HEAD").returncode == 0
    if merging:
        if rep.dry:
            rep.fix(f"would abort the merge left half done in {wt}")
        else:
            p = git(wt, "merge", "--abort")
            if p.returncode != 0:
                rep.problem(f"a merge is half done in {wt} and `git merge --abort` failed: {(p.stderr or '').strip()[-200:]}")
                return
            rep.fix(f"a merge was left half done in the review worktree {wt}; aborted it (the review merges again)")
    if not git(wt, "status", "--porcelain", "--untracked-files=no").stdout.strip():
        return
    if rep.dry:
        rep.fix(f"would keep the uncommitted changes in {wt} as a commit under refs/workboy/stash/, then clear them")
        return
    keep_hint = "commit or move them, then run the command again"
    p = git(wt, "stash", "create", f"workboy heal {now_stamp()}: uncommitted changes found in the review worktree")
    sha = (p.stdout or "").strip()
    if p.returncode != 0:
        rep.problem(f"the review worktree {wt} has uncommitted changes and saving them failed "
                    f"(`git stash create`: {(p.stderr or '').strip()[-200:]}); {keep_hint}")
        return
    if not sha:
        return   # nothing to keep after all
    ref = f"refs/workboy/stash/{slug}-{now_stamp()}"
    n = 1
    while git(wt, "rev-parse", "-q", "--verify", ref).returncode == 0:
        n += 1
        ref = f"refs/workboy/stash/{slug}-{now_stamp()}-{n}"
    p = git(wt, "update-ref", ref, sha)
    if p.returncode != 0 or git(wt, "rev-parse", "-q", "--verify", ref).stdout.strip() != sha:
        rep.problem(f"the review worktree {wt} has uncommitted changes and keeping them under {ref} failed "
                    f"({(p.stderr or '').strip()[-200:]}); nothing was cleared; {keep_hint}")
        return
    # only now that the changes are safe under the ref: clear the tracked changes (untracked files stay)
    p = git(wt, "reset", "-q", "--hard", "HEAD")
    back = f"git -C {wt} stash apply {sha}"
    if p.returncode != 0:
        rep.problem(f"the uncommitted changes in the review worktree {wt} are kept as commit {sha} ({ref}), but "
                    f"clearing them failed: {(p.stderr or '').strip()[-200:]}. Get them back any time with: {back}")
        return
    rep.fix(f"the review worktree {wt} had uncommitted changes; they are kept as commit {sha} under workboy's own git "
            f"name {ref} (not in your stash list), and the worktree was cleared. Get them back with: {back}")


# ---------------------------------------------------------------- finishing a half-built run

# ---------------------------------------------------------------- the PHP version of the run's container

PHP_IMAGE_VERSIONS = ("8.5", "8.4", "8.3", "8.2")   # prebuilt tags isupply/rx:php85 ... that a run may fall back to


def php_requirement(wt):
    """The `require.php` constraint of the worktree's composer.json (e.g. "^8.5"), or None."""
    doc, _ = read_json(os.path.join(wt, "composer.json"))
    req = doc.get("require") if isinstance(doc, dict) else None
    val = req.get("php") if isinstance(req, dict) else None
    return val if isinstance(val, str) and val.strip() else None


def _ver(text):
    parts = [int(x) for x in re.findall(r"\d+", text)[:3]]
    return tuple(parts + [0] * (3 - len(parts)))


def php_satisfies(version, constraint):
    """Whether PHP `version` ("8.2") can satisfy a composer constraint such as "^8.5", ">=8.2 <8.5" or "~8.3.0 || ^8.4".
    Only the common operators are understood; anything else counts as satisfied (never rebuild on a guess)."""
    v = _ver(version)
    for alt in constraint.split("||"):
        ok = True
        for tok in re.split(r"[\s,]+", alt.strip()):
            if not tok:
                continue
            m = re.match(r"^(\^|~|>=|<=|>|<|==|=)?v?(\d+(?:\.\d+){0,2})(\.\*)?$", tok)
            if not m:
                return True
            op, num, wild = m.group(1), m.group(2), m.group(3)
            n = _ver(num)
            depth = len(num.split("."))
            if wild or (not op and depth < 3):
                ok &= v[:depth] == n[:depth]
            elif op == "^":
                ok &= v >= n and v[0] == n[0]
            elif op == "~":
                keep = max(depth - 1, 1)
                ok &= v >= n and v[:keep] == n[:keep]
            elif op == ">=":
                ok &= v >= n
            elif op == ">":
                ok &= v > n if depth == 3 else v[:2] > n[:2]
            elif op == "<=":
                ok &= v <= n if depth == 3 else v[:2] <= n[:2]
            elif op == "<":
                ok &= v < n
            else:
                ok &= v == n if depth == 3 else v[:2] == n[:2]
        if ok:
            return True
    return False


def compose_php(rec):
    """(php version like "8.2" or None, build folder or None, image or None) of the run's compose service. The version
    comes from the build folder name (docker/php/8.2, docker/8.5) or else the image tag (isupply/rx:php85)."""
    try:
        with open(rec["compose_file"]) as f:
            doc = fm.parse_yaml(f.read())
        services = doc.get("services") if isinstance(doc, dict) else None
        svc = next(iter(services.values())) if isinstance(services, dict) and services else None
    except (OSError, fm.WorkboyError):
        return None, None, None
    if not isinstance(svc, dict):
        return None, None, None
    build = svc.get("build")
    ctx = build.get("context") if isinstance(build, dict) else build if isinstance(build, str) else None
    if ctx and not os.path.isabs(ctx):
        ctx = os.path.join(rec["path"], ctx)
    image = svc.get("image") if isinstance(svc.get("image"), str) else None
    ver = None
    m = re.search(r"(\d)\.(\d+)$", ctx.rstrip("/")) if ctx else None
    if m:
        ver = f"{m.group(1)}.{m.group(2)}"
    else:
        m = re.search(r":php(\d)(\d+)$", image or "")
        if m:
            ver = f"{m.group(1)}.{m.group(2)}"
    return ver, ctx, image


def php_problem(rec):
    """Why the run's compose file can not run the worktree's PHP code ("" when it can, or when nothing is known):
    its PHP version fails composer.json's `require.php`, or its build folder is gone from the worktree."""
    need = php_requirement(rec["path"])
    if not need:
        return ""
    ver, ctx, _ = compose_php(rec)
    if ver and not php_satisfies(ver, need):
        return f"the container ran PHP {ver} but composer.json needs {need}"
    if ctx and not os.path.isdir(ctx):
        return f"the build folder {ctx} of the container no longer exists in the worktree (composer.json needs {need})"
    return ""


def pin_prebuilt_image(rec, need):
    """Last resort: drop the build section of the run's compose file and use the prebuilt image tag whose PHP
    satisfies `need` (isupply/rx:php85). Returns the PHP version used, or None when no such image exists."""
    _, _, image = compose_php(rec)
    repo = (image or "isupply/rx").split(":")[0]
    pick = None
    for ver in PHP_IMAGE_VERSIONS:
        if not php_satisfies(ver, need):
            continue
        tag = f"{repo}:php{ver.replace('.', '')}"
        if fm.run(["docker", "image", "inspect", tag], check=False).returncode == 0:
            pick = (ver, tag)
            break
    if not pick:
        return None
    with open(rec["compose_file"]) as f:
        lines = f.read().split("\n")
    out, skipping = [], False
    for line in lines:
        if skipping and (not line.strip() or len(line) - len(line.lstrip()) > 8):
            continue
        skipping = False
        if line.startswith("        build:"):
            skipping = True
            continue
        if line.startswith("        image:"):
            line = f"        image: '{pick[1]}'"
        out.append(line)
    backup(rec["compose_file"])
    with open(rec["compose_file"], "w") as f:
        f.write("\n".join(out))
    return pick[0]


def fix_php(profile, common, rec, rep):
    """When the compose file's PHP does not fit the checked-out branch, make it again for the right PHP and recreate
    the container. Returns False when the run can not go on."""
    why = php_problem(rec)
    if not why:
        return True
    need = php_requirement(rec["path"])
    if rep.dry:
        rep.fix(f"{why}; would write the compose file again for the right PHP and recreate the container")
        return True
    if not regenerate_compose(profile, common, rec, rep):
        return False
    how = "rebuilt the compose file"
    if php_problem(rec):
        ver = pin_prebuilt_image(rec, need)
        if not ver:
            rep.problem(f"{why}, and no prebuilt image for a PHP that fits {need} exists; build one and start the run again")
            return False
        how = f"the branch has no usable build folder, so pointed the compose file at the prebuilt PHP {ver} image"
    else:
        ver, _, _ = compose_php(rec)
        how += f" for PHP {ver}" if ver else ""
    fm.run(fm.compose_cmd(rec, "up", "-d", "--no-build", "--force-recreate"))
    rep.fix(f"{why}; {how} and recreated the container")
    return True


def _volumes(profile, rec):
    """The volume lines of the run's one service in its compose file ([] when it can not be read)."""
    try:
        doc = fm.parse_yaml(_read_text(rec["compose_file"]))
        vols = doc["services"][profile.SERVICE]["volumes"]
    except (fm.WorkboyError, KeyError, TypeError):
        return []
    return vols if isinstance(vols, list) else []


def fix_phpunit_override(profile, common, rec, rep):
    """The run's patched phpunit file (the run's own test database in place of the one the repo names), mounted over
    the worktree's own file, must be made from the phpunit file the worktree has now: a merge can change it. And a
    merge or reset that replaces the worktree's file while the container runs makes Linux drop the container's mount
    of the patched copy, so the container sees the plain file (DB_DATABASE=testing) until it is recreated.
    Writes the patched copy (or the compose file) again when it is out of date, the old one kept as a .bak copy.
    Returns why the container must be recreated ("" when it need not be), or None when the run can not go on."""
    wt, slug = rec["path"], rec["slug"]
    pname, ptext = fm.base_file(wt, "HEAD", profile.PHPUNIT_CANDIDATES)
    if ptext is None:
        return ""
    patched, changed = profile.patch_phpunit_xml(ptext, rec["planned_databases"]["test"])
    want = os.path.join(os.path.dirname(rec["compose_file"]), pname) if changed else None
    target = f"/var/www/html/{pname}"
    sources = [str(v).split(":")[0] for v in _volumes(profile, rec) if str(v).split(":")[1:2] == [target]]
    action = None
    mounts_right = sources == ([want] if want else [])
    if mounts_right:
        rec["phpunit_override"] = want   # a rebuilt or older record may lack it; the compose file mounts it already
    if not mounts_right:
        action = "compose"
        why = (f"the compose file of {slug} does not mount the run's patched {pname}" if want else
               f"the compose file of {slug} mounts a patched {pname}, but the worktree's {pname} names no database")
    elif want and _read_text(want) != patched:
        action = "copy"
        why = f"the worktree's {pname} changed (a merge), so the run's patched copy of it was out of date"
    elif want and fm.container_state(rec) == "running":
        seen = fm.container_file(rec, pname)
        if seen is None or seen == patched:
            return ""
        why = (f"the container saw the worktree's own {pname} instead of the run's patched copy (a merge or reset "
               "replaced the file while the container ran, which drops the container's mount of the copy)")
    else:
        return ""
    if rep.dry:
        rep.fix(f"{why}; would make the patched copy again from the worktree's {pname} and recreate the container")
        return ""
    if action == "compose":
        if not regenerate_compose(profile, common, rec, rep):
            return None
        return why + f"; wrote the compose file and the patched {pname} again"
    if action == "copy":
        bak = backup(want)
        with open(want, "w") as f:   # in place: a container that still mounts it sees the new text
            f.write(patched)
        return why + f"; made it again from the merged {pname}" + (f" (the old one is kept as {bak})" if bak else "")
    return why


def wrapper_texts(profile, rec):
    bindir = os.path.join(fm.runs_dir(rec["git_common_dir"]), rec["slug"], "bin")
    out = {os.path.join(bindir, "sail"): profile.sail_wrapper_text(rec)}
    fm_path = os.path.join(fm.HERE, "workboy.py")
    for name in getattr(profile, "TOOLS", ()):
        out[os.path.join(bindir, name)] = profile.tool_wrapper_text(fm_path, rec, name)
    return out


def stale_vendor(wt):
    """Packages whose version in composer.lock differs from what vendor/ was installed with, as (name, installed,
    wanted). Only packages found on both sides count (a --no-dev vendor lacks the dev ones). Unreadable files: none."""
    lock, _ = read_json(os.path.join(wt, "composer.lock"))
    inst, _ = read_json(os.path.join(wt, "vendor", "composer", "installed.json"))
    if lock is None or inst is None:
        return []
    pk = inst.get("packages", [])
    have = {p.get("name"): p.get("version") for p in pk if isinstance(p, dict)}
    out = []
    for p in lock.get("packages", []) + lock.get("packages-dev", []):
        n = p.get("name")
        if n in have and have[n] != p.get("version"):
            out.append((n, have[n], p.get("version")))
    out.sort(key=lambda t: t[0] != "laravel/framework")
    return out


# Laravel's lists of package service providers, written from vendor/ the first time the app starts. They are not
# written again when vendor/ changes under them, so a replaced vendor/ leaves them naming packages that are gone
# ('Class "...ServiceProvider" not found' on every artisan command). Laravel writes them again when they are missing.
BOOT_CACHE_FILES = ("packages.php", "services.php")


def _php_strings(pattern, text):
    """The single-quoted PHP strings (var_export form) that `pattern`'s first group matches, unescaped."""
    return [re.sub(r"\\(.)", r"\1", m) for m in re.findall(pattern, text, re.M)]


def _autoload_prefixes(doc):
    auto = [doc.get(k) for k in ("autoload", "autoload-dev") if isinstance(doc.get(k), dict)]
    return [p for a in auto for kind in ("psr-4", "psr-0") if isinstance(a.get(kind), dict) for p in a[kind]]


def stale_boot_cache(wt):
    """Why the worktree's bootstrap/cache/packages.php or services.php no longer fit its vendor/ ("" when they fit, or
    when vendor/ or composer.json can not be read to tell): packages.php names a package vendor/ does not have, or
    services.php names a provider whose namespace no installed package (and not the app itself) loads."""
    cache = os.path.join(wt, "bootstrap", "cache")
    inst, _ = read_json(os.path.join(wt, "vendor", "composer", "installed.json"))
    if inst is None or not isinstance(inst.get("packages"), list):
        return ""
    pkgs = [p for p in inst["packages"] if isinstance(p, dict)]
    names = {p.get("name") for p in pkgs}
    packages = _read_text(os.path.join(cache, "packages.php"))
    for name in _php_strings(r"^  '((?:[^'\\]|\\.)*)'\s*=>", packages):   # the top-level keys: package names
        if name not in names:
            return f"bootstrap/cache/packages.php names the package {name}, which is not in vendor/"
    app, _ = read_json(os.path.join(wt, "composer.json"))
    services = _read_text(os.path.join(cache, "services.php"))
    m = re.search(r"^  'providers'\s*=>(.*?)(?=^  '|\Z)", services, re.M | re.S)
    if app is None or not m:
        return ""
    prefixes = _autoload_prefixes(app) + [x for p in pkgs for x in _autoload_prefixes(p)]
    for cls in _php_strings(r"^\s+\d+\s*=>\s*'((?:[^'\\]|\\.)*)'", m.group(1)):
        if not any(cls.startswith(p) for p in prefixes):
            return f"bootstrap/cache/services.php names the provider {cls}, whose package is not in vendor/"
    return ""


def _read_text(path):
    try:
        with open(path, errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def clear_boot_cache(wt, why, rep):
    """Set bootstrap/cache/packages.php and services.php aside (as .bak copies), so Laravel writes them again from the
    vendor/ the worktree has now. Only inside the run's own worktree."""
    cache = os.path.join(wt, "bootstrap", "cache")
    found = [n for n in BOOT_CACHE_FILES if os.path.isfile(os.path.join(cache, n))]
    if not found:
        return
    names = " and ".join(f"bootstrap/cache/{n}" for n in found)
    if os.path.dirname(os.path.dirname(os.path.realpath(cache))) != os.path.realpath(wt):
        rep.problem(f"{why}, but {cache} is not inside the worktree {wt}; not touching it. Delete {names} by hand")
        return
    if rep.dry:
        rep.fix(f"{why}; would set aside {names} (Laravel writes them again from vendor/)")
        return
    for n in found:
        try:
            backup(os.path.join(cache, n), move=True)
        except OSError as e:
            rep.problem(f"{why}, but bootstrap/cache/{n} could not be set aside ({e.strerror}); delete it by hand")
            return
    rep.fix(f"{why}; set aside {names}, the package provider lists written from the old vendor/ (kept as .bak "
            "copies; Laravel writes them again from the current vendor/ on its next start)")


def complete_run(profile, common, rec, rep, readd_worktree=True):
    """Finish a PMS run step by step, skipping what is done: worktree, Docker and MySQL, databases (created, never
    dropped), .env files, compose file, vendor/, container, bin wrappers, tenant test patch. Saves the record."""
    if not is_pms(profile) or not rec.get("container") or rec.get("status") == "closed":
        return
    slug, wt = rec["slug"], rec["path"]
    if not os.path.isdir(wt):
        if not readd_worktree:
            return   # a review makes its own worktree again (`review resume`)
        if not ensure_worktree(rec, rep):
            return
    if rep.dry and not fm.docker_reachable():
        rep.fix("would start Docker, which is not running")
        return
    for line in (fm.ensure_docker(), fm.ensure_mysql_running(profile)):
        if line:
            rep.fix(line)
    dbs = rec.get("planned_databases") or profile.db_names(slug)
    rec.setdefault("databases", {})
    for key, name in dbs.items():
        if not name.startswith(profile.DB_PREFIX):
            rep.problem(f"the database name {name} does not start with {profile.DB_PREFIX}; not creating it")
            continue
        if not fm.database_exists(profile, name):
            if rep.dry:
                rep.fix(f"would create the missing database {name} (empty)")
                continue
            fm.create_database(profile, name)
            rep.fix(f"database {name} was missing; created it empty")
        rec["databases"][key] = name
    write_env_files(profile, rec, dbs, rep)
    probs = compose_problems(profile, rec)
    if probs:
        fm.say(f"the compose file of {slug} can not be used as it is: {'; '.join(probs)}")
        if not regenerate_compose(profile, common, rec, rep):
            return
    # before fix_php: a compose file written again here loses a prebuilt-image pin, which fix_php then puts back
    phpunit_why = fix_phpunit_override(profile, common, rec, rep)
    if phpunit_why is None:
        return
    php_recreates = bool(php_problem(rec))
    if not fix_php(profile, common, rec, rep):
        return
    if phpunit_why:
        if not php_recreates:
            fm.run(fm.compose_cmd(rec, "up", "-d", "--no-build", "--force-recreate"))
        rep.fix(f"{phpunit_why}; recreated the container so it mounts the run's patched copy")
    need_composer = False
    vendor_changed = False
    lock = os.path.join(wt, "composer.lock")
    vendor = os.path.join(wt, "vendor")
    if os.path.isfile(lock):
        has_vendor = os.path.isfile(os.path.join(vendor, "autoload.php"))
        stale = stale_vendor(wt) if has_vendor else []
        why = "vendor/ was missing"
        if stale:
            name, have, want = stale[0]
            why = (f"vendor/ was out of date ({name} {have} installed, composer.lock wants {want}"
                   + (f"; {len(stale) - 1} more packages differ" if len(stale) > 1 else "") + ")")
        if not has_vendor or stale:
            vendor_changed = True
            donor = fm.find_vendor_donor(rec["repo"], lock, wt)
            if rep.dry:
                rep.fix(("would replace the out-of-date vendor/ " if stale else "would copy vendor/ ")
                        + (f"from {donor}" if donor else "with composer install"))
            else:
                if stale:
                    real = os.path.realpath(vendor)
                    if os.path.dirname(real) != os.path.realpath(wt) or os.path.basename(real) != "vendor":
                        raise RuntimeError(f"refusing to remove {vendor}: it is not the vendor folder of {wt}")
                    shutil.rmtree(vendor) if not os.path.islink(vendor) else os.remove(vendor)
                if donor and not os.path.exists(vendor):
                    fm.run(["cp", "-a", "--reflink=auto", os.path.join(donor, "vendor"), vendor])
                    rec["vendor_from"] = donor
                    rep.fix(f"{why}; replaced it with a copy from {donor} (same composer.lock)" if stale
                            else f"{why}; copied it from {donor} (same composer.lock)")
                else:
                    need_composer = why
    # before composer install: its package:discover step boots the app, which a stale provider list crashes
    cache_why = "vendor/ was replaced" if vendor_changed else stale_boot_cache(wt)
    if cache_why:
        clear_boot_cache(wt, cache_why, rep)
    if rep.dry:
        if fm.container_state(rec) != "running":
            rep.fix(f"would start the container {rec['container']}")
        return
    line = fm.ensure_container_running(rec)
    if line:
        rep.fix(line)
    if need_composer:
        fm.exec_in(rec, "composer", "install", "--no-interaction", "--prefer-dist", user=rec["exec_user"])
        rep.fix(f"{need_composer}; ran composer install in the container")
    for path, text in wrapper_texts(profile, rec).items():
        try:
            with open(path) as f:
                same = f.read() == text
        except OSError:
            same = False
        if not same:
            bak = backup(path)
            profile.write_wrappers(fm, rec)
            rep.fix(f"the run's command wrappers in {os.path.dirname(path)} were missing or out of date; wrote them again"
                    + (f" (old copy {bak})" if bak else ""))
            break
    if hasattr(profile, "supports_tenant_test_db") and not profile.supports_tenant_test_db(wt):
        if profile.ensure_tenant_test_db_support(fm, wt):
            rep.fix("patched the run's tenant test helper so its tests use the run's own tenant test database")
    if rec.get("status") == "creating" or not rec.get("ready_at"):
        rec["status"] = "running"
        rec["ready_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        rep.fix(f"the run {slug} was left half built; it is complete now")
    fm.save_run(common, rec)


def write_env_files(profile, rec, dbs, rep):
    """.env and .env.testing the worktree lacks, made from the main checkout's the same way `worktree new` does."""
    wt, main = rec["path"], rec["repo"]
    todo = [n for n in (".env", ".env.testing") if not os.path.isfile(os.path.join(wt, n))]
    if not todo:
        return
    if rep.dry:
        rep.fix(f"would write the missing {', '.join(todo)} of the worktree")
        return
    if not rec.get("ports"):
        rep.problem(f"the worktree lacks {', '.join(todo)} and the run record has no ports to write them with")
        return
    updates = {".env": profile.env_updates(rec["slug"], rec["ports"], dbs),
               ".env.testing": profile.env_testing_updates(rec["slug"], dbs)}
    for name in todo:
        src = os.path.join(main, name)
        if not os.path.isfile(src):
            rep.problem(f"the worktree lacks {name} and the main checkout has none to copy ({src})")
            continue
        with open(src, errors="replace") as f:
            text = fm.rewrite_env(f.read(), updates[name])
        bad = fm.foreign_databases(text, profile.allowed_databases(dbs))
        if bad:
            rep.problem(f"the worktree's new {name} would still name other databases ({', '.join(k for k, _ in bad)}); "
                        "not written")
            continue
        dest = os.path.join(wt, name)
        with open(dest, "w") as f:
            f.write(text)
        os.chmod(dest, 0o600)
        rep.fix(f"the worktree lacked {name}; wrote it from the main checkout's with this run's databases and ports")


# ---------------------------------------------------------------- the run record, both kinds

def heal_record(profile, common, slug, rep, review_key=None, evidence=True):
    """run.json read, or rebuilt when corrupt (or lost while the worktree is still there). Its derived fields are
    enforced. Returns the record or None."""
    path = fm.run_json_path(common, slug)
    rec, how = read_json(path)
    if how == "missing" and not evidence:
        return None
    if how != "ok":
        if not is_pms(profile):
            if how == "corrupt":
                rep.problem(f"the run record {path} cannot be read; remove the run with `workboy worktree rm {slug} --force`")
            return None
        if how == "missing" and not entry_at(os.path.dirname(common), profile.worktree_path(slug)):
            return None   # nothing was ever made, or it is all gone: the command makes it fresh
        return rebuild_run_json(profile, common, slug, rep, review_key)
    if rec.get("slug") != slug:
        rec["slug"] = slug
    if is_pms(profile) and rec.get("container") and rec.get("status") != "closed":
        if enforce_derived(profile, common, rec, rep) and not rep.dry:
            backup(path)
            fm.save_run(common, rec)
    return rec


def profile_for(common, name=None):
    return fm.load_profile(name or fm.pick_profile(None, os.path.dirname(common)))


def ours(common, slug):
    import containers
    return containers._session is not None and (common, slug) in containers._session["runs"]


def refuse_if_busy(key, common, slug):
    """Raises when another workboy command (not this one) is working on the review right now."""
    import containers
    import review as rv
    if not ours(common, slug) and containers.review_alive(common, slug):
        raise rv.ReviewError(f"review {key} is being worked on by another workboy command right now; wait for it to end "
                             "(or stop it), then run this again")


def review_before(key, ai=False, repo=None, common=None, slug=None, dry=False):
    """The script heal of a review, before `review start|resume|run` carries it on (and `workboy heal <key>`). Raises
    when another workboy command is working on the review, and DockerDown (after parking the review) when Docker is
    down. Returns the Report."""
    import containers
    import review as rv
    rep = Report(dry)
    setup = rv.read_setup(key) if not dry else (rv.complete_setup(read_json(rv.setup_path(key))[0], key))
    if setup:
        common = setup["repo"]["common"]
        slug = setup["worktree"]["run_slug"]
        pname = setup["repo"].get("profile")
    else:
        pname = None
        if not common:
            try:
                common = fm.resolve_repo(repo)[1]
            except fm.WorkboyError:
                return rep
        slug = slug or rv.run_slug(key)
    refuse_if_busy(key, common, slug)
    if setup and setup.get("status") in ("running", "reviewing"):
        rep.fix(f"review {key} was still marked as running, but no workboy command is working on it (Ctrl-C, a crash "
                "or a restart stopped it); marked it as interrupted, so it carries on from here")
        if not dry:
            setup["status"] = "interrupted"
            setup["park_reason"] = "the last review command stopped without finishing (Ctrl-C, a crash or a restart)"
            rv.save_setup(setup)
            rv.write_status(setup)
    try:
        profile = profile_for(common, pname)
        rec = heal_record(profile, common, slug, rep, review_key=key)
        main_dir = (setup or {}).get("repo", {}).get("path") or os.path.dirname(common)
        expected = rv.review_worktree_path(profile, main_dir, slug)   # the only folder a review heal ever cleans
        wt = (rec or {}).get("path") or ((setup or {}).get("worktree") or {}).get("path")
        if wt and os.path.isdir(wt) and git(wt, "rev-parse", "--git-dir").returncode == 0:
            why = rv.unsafe_review_path(profile, main_dir, wt)
            if not why and os.path.realpath(wt) != os.path.realpath(expected):
                why = f"it is not this review's worktree folder {expected}"
            if why:
                rep.problem(f"not cleaning {wt}: {why}. Fix the path in the review's records (or start the review again "
                            f"with --fresh)")
            else:
                clean_review_worktree(wt, profile, rep, slug)
        if rec and rec.get("status") != "closed":
            complete_run(profile, common, rec, rep, readd_worktree=False)
        if setup and rec and rec.get("status") != "closed" and os.path.isdir(rec.get("path") or ""):
            w = setup["worktree"]
            branch = rv.review_branch_for(setup["feature_branch"], rec.get("branch") or w.get("branch"))
            if rec.get("branch") and rec["branch"] != branch:
                rep.problem(f"the run record of {slug} names the branch {rec['branch']}, not a review branch "
                            f"({branch}); the setup keeps {branch}. Start the review again with --fresh")
            if os.path.realpath(rec["path"]) != os.path.realpath(expected):
                rep.problem(f"the run record of {slug} points at {rec['path']}, not the review's worktree folder "
                            f"{expected}; the setup was not changed")
            elif w.get("path") != rec["path"] or w.get("branch") != branch:
                w["path"] = rec["path"]
                w["branch"] = branch
                if not dry:
                    rv.save_setup(setup)
                rep.fix(f"the review's setup now points at its worktree {rec['path']} on {w['branch']}")
    except fm.DockerDown as e:
        if setup and not dry:
            rv.fail(setup, e)
        raise
    finish(rep, ai, "review", key, common, slug, setup)
    return rep


def after_merge(profile, rec):
    """The same environment repair as `review_before`, run by a review right after it merged the target branch and
    before its database check, on a first `review start` too: the worktree, container and vendor/ were made from the
    feature branch, and the merged code may need another PHP version, other packages and so new provider lists.
    PMS runs only. Returns the Report; raises ReviewError when something could not be repaired, so the review stops
    with the reason instead of at a database check that can not say it."""
    import review as rv
    rep = Report()
    if not rec or not is_pms(profile):
        return rep
    complete_run(profile, rec["git_common_dir"], rec, rep, readd_worktree=False)
    if rep.problems:
        raise rv.ReviewError("the review's environment does not fit the merged code and could not be repaired:\n  - "
                             + "\n  - ".join(rep.problems))
    return rep


def heal_run_before(common, slug, ai=False, dry=False):
    """The script heal of a build run before `run resume` (and `workboy heal <slug>`): run record, pipeline state,
    worktree, containers. A build run's uncommitted work and merges are never touched."""
    rep = Report(dry)
    rec, _ = read_json(fm.run_json_path(common, slug))
    profile = profile_for(common, (rec or {}).get("profile"))
    rec = heal_record(profile, common, slug, rep)
    sp = os.path.join(fm.runs_dir(common), slug, "state.json")
    if os.path.isfile(sp) and read_json(sp)[1] == "corrupt":
        if dry:
            rep.fix("would restore the pipeline state from the copy saved before its last write")
        else:
            import engine
            try:
                engine.load_state(common, slug)
                rep.fix("the pipeline state was corrupt; restored the copy saved before its last write")
            except fm.WorkboyError as e:
                rep.problem(str(e))
    if rec and rec.get("status") != "closed":
        if not is_pms(profile) or not rec.get("container"):
            ensure_worktree(rec, rep)
        else:
            complete_run(profile, common, rec, rep, readd_worktree=True)
    finish(rep, ai, "run", None, common, slug, None)
    return rep


def finish(rep, ai, kind, key, common, slug, setup):
    if not rep.problems:
        return
    if ai and not rep.dry:
        ai_heal(kind, key, common, slug, rep)
    else:
        target = key if kind == "review" else slug
        fm.say(f"the automatic repair could not fix everything above; to let Haiku try on a copy of the files, run: "
               f"workboy heal {target} --ai")


# ---------------------------------------------------------------- Haiku on copies of the files

def record_dirs(kind, key, common, slug):
    import review as rv
    dirs = {}
    if kind == "review" and key:
        dirs.update({n: os.path.join(rv.review_dir(key), n) for n in REVIEW_FILES})
        folder = rv.review_dir(key)
        if os.path.isdir(folder):
            for n in sorted(os.listdir(folder)):
                if n.startswith("REVIEW-") and n.endswith(".json"):
                    dirs[n] = os.path.join(folder, n)
    if common and slug:
        dirs.update({n: os.path.join(fm.runs_dir(common), slug, n) for n in RUN_FILES})
    return dirs


def listing(folder):
    try:
        return "\n".join(f"- {n}" for n in sorted(os.listdir(folder))) or "(empty)"
    except OSError:
        return "(missing)"


def facts_text(kind, key, common, slug, rep, error=None):
    import review as rv
    repo = os.path.dirname(common) if common else None
    parts = [f"# What workboy found ({kind} {key or slug})", "",
             "## Problems the automatic repair could not fix",
             *([f"- {p}" for p in rep.problems] or ["- (none)"]),
             "", "## What it already fixed", *([f"- {p}" for p in rep.fixed] or ["- (nothing)"])]
    if error:
        parts += ["", "## The error", error]
    if repo:
        parts += ["", "## git worktree list", "```", git(repo, "worktree", "list").stdout.strip(), "```",
                  "", "## Local branches", "```", git(repo, "branch", "--list", "--format=%(refname:short)").stdout.strip(),
                  "```"]
    if kind == "review" and key:
        parts += ["", f"## Files in the review folder {rv.review_dir(key)}", listing(rv.review_dir(key))]
    if common and slug:
        parts += ["", f"## Files in the run folder {os.path.join(fm.runs_dir(common), slug)}",
                  listing(os.path.join(fm.runs_dir(common), slug))]
        try:
            d = derived(profile_for(common), common, slug)
            parts += ["", "## Values workboy derives from the run name (it sets these itself; do not invent others)",
                      "```json", json.dumps(d, indent=2), "```"]
        except (AttributeError, fm.WorkboyError):
            pass
    return "\n".join(parts) + "\n"


def heal_cmd(spec, staging):
    """The Claude command: Haiku with Read, Write, Edit, Glob and Grep inside the staging folder only. No shell."""
    import claude_adapter
    rule = "/" + staging.rstrip("/") + "/**"   # `//abs/path` form: an absolute path in a permission rule
    allowed = [f"Read({rule})", f"Edit({rule})", f"Write({rule})", "Glob", "Grep"]
    cmd = claude_adapter.build_cmd(spec, HEAL_MODEL, None, allowed,
                                   ["Bash", "Agent", "Task", "WebFetch", "WebSearch", "Skill", "NotebookEdit"], [],
                                   permission_mode="dontAsk")
    if "--tools" in cmd:
        i = cmd.index("--tools")
        j = cmd.index("--disallowedTools", i)
        cmd[i:j] = ["--tools", "Read", "Write", "Edit", "Glob", "Grep"]
    return cmd


def call_haiku(prompt, staging, step_dir):
    """One Haiku session working in the staging folder. Returns {"text", "cost", "error"}. The tests replace it."""
    import claude_adapter
    os.makedirs(step_dir, exist_ok=True)
    spec = {"budget_usd": HEAL_BUDGET_USD, "slim_start": True, "worker_hooks": False, "step_dir": step_dir,
            "worktree": staging}
    res = claude_adapter.ClaudeAdapter().invoke(spec, heal_cmd(spec, staging), prompt, HEAL_TIMEOUT_S)
    return {"text": res.get("text") or "", "cost": res.get("cost") or 0.0, "error": bool(res.get("error"))}


def review_branch_of(key, common, slug):
    """The review branch workboy derives for a review's run record: review/<slug of the feature branch>, or the -2, ...
    variant the setup or the old record already names. None when no feature branch is known."""
    import review as rv
    setup = read_json(rv.setup_path(key))[0] if key else None
    setup = setup if isinstance(setup, dict) else {}
    old = read_json(fm.run_json_path(common, slug))[0] if common else None
    current = [((setup.get("worktree") or {}) if isinstance(setup.get("worktree"), dict) else {}).get("branch"),
               (old or {}).get("branch") if isinstance(old, dict) else None]
    feature = setup.get("feature_branch")
    if not feature:
        return None
    base = rv.review_branch_for(feature)
    return next((b for b in current if b and rv.review_branch_for(feature, b) == b), base)


def check_result(name, text, kind, key, common, slug):
    """(object or text to copy back, why not). JSON files must parse and hold what workboy needs; dangerous fields are
    put back to derived values here."""
    import review as rv
    if name == "RECORD.md":
        if "## PRs" not in text:
            return None, "it lost its '## PRs' table"
        return text, None
    try:
        obj = json.loads(text)
    except ValueError:
        return None, "it is not valid JSON"
    if not isinstance(obj, dict):
        return None, "it is not a JSON object"
    if name == "setup.json":
        repo = (obj.get("repo") or {}) if isinstance(obj.get("repo"), dict) else {}
        if common:
            repo.update(common=common, path=os.path.dirname(common))
        obj["repo"] = repo
        obj = rv.complete_setup(obj, key)
        if obj is None:
            return None, "it lacks the PR, the feature branch or the repo"
        rslug = slug if str(slug or "").startswith(REVIEW_PREFIX) else rv.run_slug(key)   # a review's run: rv-...
        obj["worktree"]["run_slug"] = obj["run_slug"] = rslug
        profile = profile_for(common, repo.get("profile"))
        old = read_json(rv.setup_path(key))[0] or {}
        obj["feature_branch"] = old.get("feature_branch") or obj["feature_branch"]
        # `review finish` removes this folder and deletes this branch: Haiku never picks either
        obj["worktree"]["branch"] = rv.review_branch_for(obj["feature_branch"], (old.get("worktree") or {}).get("branch"))
        if obj["worktree"].get("path"):
            obj["worktree"]["path"] = rv.review_worktree_path(profile, repo["path"], obj["run_slug"])
        return obj, None
    if name == "run.json":
        obj["slug"] = slug
        profile = profile_for(common, obj.get("profile"))
        if common:
            obj["path"] = rv.review_worktree_path(profile, os.path.dirname(common), slug)
        if kind == "review" or str(slug).startswith(REVIEW_PREFIX):
            branch = review_branch_of(key, common, slug)
            if not branch:
                return None, "workboy can not work out the review branch it must name"
            obj["branch"] = branch
        if is_pms(profile):
            for k, v in derived(profile, common, slug).items():
                obj[k] = v
            obj["databases"] = {k: v for k, v in (obj.get("databases") or {}).items()
                                if obj["planned_databases"].get(k) == v} if isinstance(obj.get("databases"), dict) else {}
        missing = [k for k in ("slug", "status", "path", "branch", "repo", "git_common_dir") if not obj.get(k)]
        if missing:
            return None, f"it lacks {', '.join(missing)}"
        return obj, None
    if name == "state.json":
        obj.update(slug=slug, common=common)
        if not obj.get("status") or "stage" not in obj:
            return None, "it lacks the status or the stage"
        return obj, None
    return None, "workboy does not take this file back"


def ai_heal(kind, key, common, slug, rep, error=None):
    """Haiku repairs COPIES of the record files in a fresh staging folder; the results are checked and copied back."""
    files = {n: p for n, p in record_dirs(kind, key, common, slug).items() if os.path.isfile(p)}
    staging = tempfile.mkdtemp(prefix="workboy-heal-")
    try:
        for n, p in files.items():
            shutil.copyfile(p, os.path.join(staging, n))
        with open(os.path.join(staging, "facts.md"), "w") as f:
            f.write(facts_text(kind, key, common, slug, rep, error))
        before = {n: open(os.path.join(staging, n), "rb").read() for n in os.listdir(staging)}
        with open(CONTRACT) as f:
            prompt = f.read().replace("{{staging}}", staging)
        import review as rv
        home = rv.review_dir(key) if kind == "review" else os.path.join(fm.runs_dir(common), slug)
        fm.say("asking Haiku to repair copies of the record files (it sees nothing else and runs no commands)")
        res = call_haiku(prompt, staging, os.path.join(home, "heal", now_stamp()))
        if res.get("error"):
            fm.say("Haiku could not finish the repair; nothing was changed")
            return False
        changed = []
        for n in sorted(os.listdir(staging)):
            path = os.path.join(staging, n)
            if not os.path.isfile(path):
                continue
            data = open(path, "rb").read()
            if n == "notes.md":
                dest = os.path.join(home, "heal-notes.md")
                os.makedirs(home, exist_ok=True)
                backup(dest)
                shutil.copyfile(path, dest)
                fm.say(f"Haiku's notes on what it could not know: {dest}")
                continue
            if before.get(n) == data or n == "facts.md":
                continue
            if n not in WRITABLE:
                fm.say(f"ignored {n} from Haiku (workboy only takes back {', '.join(WRITABLE)})")
                continue
            obj, why = check_result(n, data.decode("utf-8", "replace"), kind, key, common, slug)
            if why:
                fm.say(f"did not take Haiku's {n}: {why}")
                continue
            dest = files.get(n) or record_dirs(kind, key, common, slug)[n]
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            bak = backup(dest)
            if isinstance(obj, dict):
                tmp = dest + ".tmp"
                with open(tmp, "w") as f:
                    json.dump(obj, f, indent=2)
                    f.write("\n")
                os.replace(tmp, dest)
            else:
                with open(dest, "w") as f:
                    f.write(obj)
            changed.append(n)
            fm.say(f"Haiku repaired {n}" + (f" (the old one is kept as {bak})" if bak else ""))
        if not changed:
            fm.say("Haiku changed none of the files workboy takes back")
            return False
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    fm.say("checking again after Haiku's repair")
    again = review_before(key, False, common=common, slug=slug) if kind == "review" else heal_run_before(common, slug)
    if not again.problems:
        fm.say("all fixed")
    return True


# ---------------------------------------------------------------- `workboy heal`

def cmd_heal(args, profile=None):
    import review as rv
    target = args.target
    if os.path.isdir(rv.review_dir(target)) or os.path.isfile(rv.setup_path(target)):
        try:
            rep = review_before(target, args.ai, repo=args.repo, dry=args.dry_run)
        except fm.DockerDown as e:
            print(f"workboy: {e}", file=sys.stderr)
            return 1
        what = f"review {target}"
    else:
        _, common = fm.resolve_repo(args.repo)
        slug = fm.validate_slug(target)
        if not os.path.isdir(os.path.join(fm.runs_dir(common), slug)):
            raise fm.WorkboyError(f"no review folder and no run named '{target}' (looked in {rv.review_dir(target)} and "
                                  f"{os.path.join(fm.runs_dir(common), slug)}); give a review key or a run name, and "
                                  "--repo when you are not inside the repo")
        import engine
        import runstatus
        if not args.dry_run and engine.loop_alive(common, slug):
            # the loop rewrites state.json all the time: a repair now would race it and could lose its progress
            print(f"workboy: run '{slug}' is running right now (its loop is working on it), so it is not repaired while "
                  f"it runs. If it looks stuck, run: workboy retry {slug} --repo {runstatus.repo_path_of(common)} (it stops the "
                  f"loop and starts it again, repairing first). `workboy heal {slug} --dry-run` shows what a repair "
                  "would change without changing anything", file=sys.stderr)
            return 1
        rep = heal_run_before(common, slug, ai=args.ai, dry=args.dry_run)
        what = f"run {slug}"
    if args.dry_run:
        fm.say(f"dry run of {what}: nothing was changed")
    elif not rep.fixed and not rep.problems:
        fm.say(f"{what}: nothing to repair")
    return 1 if rep.problems else 0


def add_parser(sub):
    h = sub.add_parser("heal", help="repair a broken review or run (Docker, run record, compose file, worktree, status)")
    h.add_argument("target", help="a review key (as in `workboy review resume <key>`) or a run name (slug)")
    h.add_argument("--ai", action="store_true",
                   help="what the script cannot fix goes to Haiku, which works on copies of the record files only")
    h.add_argument("--dry-run", action="store_true", help="say what would be repaired; change nothing")
    h.add_argument("--repo", help="the repo of a run (default: the current directory)")
    h.set_defaults(fn=cmd_heal)

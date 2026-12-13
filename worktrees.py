"""`workboy worktrees report|clean`: the owner's list of every git worktree on the machine, `<data>/worktrees.md`.

report  gathers every fact from git (and Docker, and workboy's own run records), computes a verdict per worktree
        (`delete`, `check first`, `keep`), asks Haiku only two soft questions (why the worktree was probably made, and
        a one-line description of its uncommitted changes), and writes the list. A verdict the owner edited by hand in
        the list is kept on the next report, unless the worktree changed since.
clean   deletes every row marked `delete`, after checking each one again, and after the owner typed `yes`.

The sidecar `<data>/.worktrees-state.json` keeps what the script last wrote (to tell the owner's edits apart), the
facts of every entry (so `clean` can rewrite the list) and the model's answers (so a re-run only asks about worktrees
that changed). Facts come from git only; the model never decides a verdict.
"""

import datetime
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.realpath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import runstatus  # noqa: E402

DELETE, CHECK, KEEP = "delete", "check first", "keep"
VERDICTS = (DELETE, CHECK, KEEP)
SET_BY_YOU = " (set by you)"
MD_NAME = "worktrees.md"
STATE_NAME = ".worktrees-state.json"
MODEL = "haiku"
MODEL_BATCH = 40
FETCH_TIMEOUT = 60
SCAN_DEPTH = 6
IGNORED_PARTS = ("graphify-out", "vendor", "node_modules")
SCAN_SKIP = {".git", "node_modules", "vendor", "graphify-out", "__pycache__", ".venv", "venv", "storage", ".cache"}
# untracked files that look like leftovers of a session rather than work: they make a worktree `check first`, not `keep`
LEFTOVER_GLOBS = ("*.md", "*.txt", "*.log", ".env*", "compose*.yml", "compose*.yaml", "docker-compose*.yml",
                  "docker-compose*.yaml", "*.override.yml", ".phpunit*", ".claude/", ".claude/*", "*.orig", "*.rej",
                  ".DS_Store", ".workboy*")
DOCKER_GLOBS = ("compose*.yml", "compose*.yaml", "docker-compose*.yml", "docker-compose*.yaml")
COMMON_BRANCHES = {"main", "master", "develop", "dev", "staging", "stg", "prod", "production", "release"}
ACTIVE_RUN_STATES = {"running", "waiting", "paused", "parked", "stopped", None}


# ---------------------------------------------------------------- where things are

def default_config():
    home = os.path.expanduser("~")
    projects = os.path.expanduser(os.environ.get("WORKBOY_PROJECTS_DIR") or "~/Projects")
    scan = os.environ.get("WORKBOY_WORKTREE_SCAN")
    return {
        "repos_file": os.path.expanduser(os.environ.get("WORKBOY_REPOS_FILE")
                                         or "~/Projects/isupply-thoth/repos.local.md"),
        "projects_dir": projects,
        "scan_roots": [os.path.expanduser(p) for p in scan.split(":") if p] if scan is not None
        else [projects, os.path.join(home, ".claude")],
        "data_dir": runstatus.data_dir(),
    }


def md_path(cfg):
    return os.path.join(cfg["data_dir"], MD_NAME)


def state_path(cfg):
    return os.path.join(cfg["data_dir"], STATE_NAME)


def tilde(path):
    home = os.path.expanduser("~")
    return "~" + path[len(home):] if path == home or path.startswith(home + os.sep) else path


# ---------------------------------------------------------------- shell

def sh(cmd, cwd=None, timeout=60, env=None):
    """(exit code, stdout, stderr); a timeout or a missing program is exit code 124 / 127, never an exception."""
    try:
        p = subprocess.run(cmd, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "timed out"
    except OSError as e:
        return 127, "", str(e)


def git(repo, *args, timeout=60):
    return sh(["git", "-C", repo, *args], timeout=timeout)


def git_ok(repo, *args):
    rc, out, _ = git(repo, *args)
    return out.strip() if rc == 0 else None


# ---------------------------------------------------------------- finding main clones and worktrees

def listed_repos(repos_file):
    """[(name, path)] from `- name: /path` lines of repos.local.md (team and own repos), skipping `not cloned`."""
    out = []
    try:
        with open(repos_file) as f:
            for line in f:
                m = re.match(r"^- ([^:]+):\s*(\S.*?)\s*$", line)
                if m and m.group(2) != "not cloned" and m.group(2).startswith(("/", "~")):
                    out.append((m.group(1).strip(), os.path.expanduser(m.group(2))))
    except OSError:
        pass
    return out


def common_dir(path):
    return git_ok(path, "rev-parse", "--path-format=absolute", "--git-common-dir")


def main_clone_of(common):
    """The main clone of a git common dir: the folder holding `.git`; None for a bare repo."""
    common = os.path.abspath(common)
    return os.path.dirname(common) if os.path.basename(common) == ".git" else None


def stray_worktrees(roots, depth=SCAN_DEPTH):
    """Main clones of worktrees found by their `.git` FILE under the roots (a submodule's `.git` file is skipped)."""
    clones = set()
    for root in roots:
        root = os.path.abspath(root)
        if not os.path.isdir(root):
            continue
        base = root.rstrip(os.sep).count(os.sep)
        for d, dirs, files in os.walk(root):
            if d.count(os.sep) - base >= depth:
                dirs[:] = []
            dirs[:] = [x for x in dirs if x not in SCAN_SKIP]
            if ".git" not in files:
                continue
            try:
                with open(os.path.join(d, ".git")) as f:
                    m = re.match(r"gitdir:\s*(.+)", f.read().strip())
            except OSError:
                continue
            if not m:
                continue
            gitdir = os.path.normpath(os.path.join(d, m.group(1).strip()))
            if os.sep + "worktrees" + os.sep not in gitdir:
                continue   # a submodule checkout, not a worktree
            try:
                with open(os.path.join(gitdir, "commondir")) as f:
                    common = os.path.normpath(os.path.join(gitdir, f.read().strip()))
            except OSError:
                continue
            mc = main_clone_of(common)
            if mc and os.path.isdir(mc):
                clones.add(mc)
    return clones


def find_clones(cfg):
    """[(name, main clone path, listed in repos.local.md)] in a stable order: the list's order, then the rest by name."""
    seen, out = set(), []
    names = {}
    for name, p in listed_repos(cfg["repos_file"]):
        rp = os.path.realpath(p)
        names.setdefault(rp, name)
        if os.path.isdir(os.path.join(p, ".git")) and rp not in seen:
            seen.add(rp)
            out.append((name, p, True))
    extra = set()
    pd = cfg["projects_dir"]
    if os.path.isdir(pd):
        for x in os.listdir(pd):
            p = os.path.join(pd, x)
            if os.path.isdir(os.path.join(p, ".git")):
                extra.add(p)
    extra |= stray_worktrees(cfg["scan_roots"])
    for p in sorted(extra, key=lambda q: os.path.basename(q)):
        rp = os.path.realpath(p)
        if rp not in seen:
            seen.add(rp)
            out.append((names.get(rp, os.path.basename(p)), p, rp in names))
    return out


def list_worktrees(main):
    """Extra worktrees of a main clone from `git worktree list --porcelain` (the main clone itself left out)."""
    rc, out, _ = git(main, "worktree", "list", "--porcelain")
    if rc != 0:
        return []
    items, cur = [], {}
    for line in out.splitlines() + [""]:
        if not line.strip():
            if cur:
                items.append(cur)
            cur = {}
            continue
        key, _, val = line.partition(" ")
        if key == "worktree":
            cur = {"path": val}
        elif key == "HEAD":
            cur["head"] = val
        elif key == "branch":
            cur["branch"] = val[len("refs/heads/"):] if val.startswith("refs/heads/") else val
        elif key in ("bare", "detached", "locked", "prunable"):
            cur[key] = val or True
    real_main = os.path.realpath(main)
    return [w for w in items if not w.get("bare") and os.path.realpath(w["path"]) != real_main]


# ---------------------------------------------------------------- facts

def fetch(main):
    """`git fetch origin` with a time limit and no prompts. True when it worked (or there is no origin to fetch)."""
    if git_ok(main, "remote", "get-url", "origin") is None:
        return True
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    env.setdefault("GIT_SSH_COMMAND", "ssh -o BatchMode=yes")
    rc, _, _ = sh(["git", "-C", main, "fetch", "--quiet", "origin"], timeout=FETCH_TIMEOUT, env=env)
    return rc == 0


def default_ref(main):
    """The remote's default branch as `origin/<name>` (origin/HEAD, else origin/main or origin/master), or None."""
    ref = git_ok(main, "symbolic-ref", "-q", "refs/remotes/origin/HEAD")
    if ref and ref.startswith("refs/remotes/"):
        return ref[len("refs/remotes/"):]
    for cand in ("origin/main", "origin/master"):
        if git_ok(main, "rev-parse", "-q", "--verify", f"refs/remotes/{cand}") is not None:
            return cand
    return None


def ignored_path(path):
    parts = path.rstrip("/").split("/")
    return any(p in IGNORED_PARTS for p in parts)


def uncommitted(path):
    """`git status --porcelain` lines, without graphify-out/, vendor/ and node_modules/; None when git failed."""
    rc, out, _ = git(path, "status", "--porcelain")
    if rc != 0:
        return None
    lines = []
    for line in out.splitlines():
        if len(line) < 4:
            continue
        name = line[3:].split(" -> ")[-1].strip('"')
        if not ignored_path(name):
            lines.append(line)
    return sorted(lines)


def is_leftover(line):
    """A session leftover rather than work: a new note, log, env or Docker file, Python cache, or a local edit of a
    Docker Compose file (a worktree's own port or container setup)."""
    name = line[3:].split(" -> ")[-1].strip('"')
    base = os.path.basename(name.rstrip("/"))
    if not line.startswith("??"):
        return any(fnmatch.fnmatch(base, g) for g in DOCKER_GLOBS)
    if "__pycache__" in name.rstrip("/").split("/"):
        return True
    return any(fnmatch.fnmatch(name, g) or fnmatch.fnmatch(base, g) for g in LEFTOVER_GLOBS)


def files_hash(lines):
    return hashlib.sha1("\n".join(lines or []).encode()).hexdigest()[:16]


def fingerprint(path, head, lines):
    return hashlib.sha1(f"{path}\n{head}\n{files_hash(lines)}".encode()).hexdigest()[:20]


def run_records(main):
    """{worktree path: {slug, state, active, profile, ticket}} from <common>/workboy/runs/*/run.json and state.json."""
    common = common_dir(main)
    out = {}
    if not common:
        return out
    d = os.path.join(common, "workboy", "runs")
    if not os.path.isdir(d):
        return out
    for slug in sorted(os.listdir(d)):
        try:
            with open(os.path.join(d, slug, "run.json")) as f:
                rec = json.load(f)
        except (OSError, ValueError):
            continue
        if not isinstance(rec, dict) or not rec.get("path"):
            continue
        st = {}
        try:
            with open(os.path.join(d, slug, "state.json")) as f:
                st = json.load(f) or {}
        except (OSError, ValueError):
            pass
        closed = rec.get("status") == "closed"
        state = "closed" if closed else st.get("status")
        info = {"slug": rec.get("slug") or slug, "state": state or "made by hand, no pipeline",
                "active": (not closed) and st.get("status") in ACTIVE_RUN_STATES,
                "closed": closed, "profile": rec.get("profile", "pms"),
                "ticket": (st.get("vars") or {}).get("ticket_slug"),
                "project": rec.get("project"), "container": rec.get("container")}
        key = os.path.realpath(rec["path"])
        if key not in out or not closed:   # an open run wins over an old closed one at the same path
            out[key] = info
    return out


def running_containers():
    """Names of running Docker containers, or None when Docker could not be asked."""
    rc, out, _ = sh(["docker", "ps", "--format", "{{.Names}}"], timeout=15)
    return [x.strip() for x in out.splitlines() if x.strip()] if rc == 0 else None


def containers_for(path, names, run=None):
    """Running containers that belong to the worktree: its folder name is in the container's name, or the container
    is its workboy run's own (the recorded container name, or any container of the run's compose project)."""
    folder = os.path.basename(path.rstrip("/")).lower()
    own = (run or {}).get("container")
    project = (run or {}).get("project")
    return [n for n in names or [] if (folder and folder in n.lower()) or (own and n == own)
            or (project and (n.startswith(project + "-") or n.startswith(project + "_")))]


def unreachable(main, head):
    """How many commits of head are on no local branch and no remote branch; None when git could not say."""
    n = git_ok(main, "rev-list", "--count", head, "--not", "--branches", "--remotes")
    return int(n) if n and n.isdigit() else None


def rescue(main, head):
    """Keep head's commits on a new branch `workboy/rescued-<short sha>` (a suffix when taken): (name, error)."""
    short = git_ok(main, "rev-parse", "--short", head) or head[:7]
    base = name = f"workboy/rescued-{short}"
    i = 2
    while git_ok(main, "rev-parse", "-q", "--verify", f"refs/heads/{name}") is not None:
        name, i = f"{base}-{i}", i + 1
    rc, _, err = git(main, "branch", name, head)
    return (name, None) if rc == 0 else (None, err.strip() or "git branch failed")


def prune_plan(main):
    """[{name, path, lost}] for every entry plain `git worktree prune` would clear in this repo right now (path None
    when git's record does not say where the folder was; lost: commits on no branch or remote, None when unknown, 0
    for a worktree that had a branch). None when git could not say."""
    rc, out, err = git(main, "worktree", "prune", "--dry-run", "-v")
    common = common_dir(main)
    if rc != 0 or not common:
        return None
    plan = []
    for line in (out + "\n" + err).splitlines():
        m = re.match(r"^Removing worktrees/(.+?): ", line)
        if not m:
            continue
        adm = os.path.join(common, "worktrees", m.group(1))
        path = head = None
        try:
            with open(os.path.join(adm, "gitdir")) as f:
                gd = f.read().strip()
            path = os.path.dirname(gd) if gd else None
        except OSError:
            pass
        try:
            with open(os.path.join(adm, "HEAD")) as f:
                head = f.read().strip()
        except OSError:
            pass
        lost = None
        if head and head.startswith("ref:"):
            lost = 0
        elif head:
            lost = unreachable(main, head)
        plan.append({"name": m.group(1), "path": path, "lost": lost})
    return plan


def prune_blockers(main, allowed):
    """(plan, [reasons not to run plain `git worktree prune` in this repo]): it would clear an entry not in allowed
    (real paths the owner confirmed for deletion), or a detached one whose commits would be lost."""
    plan = prune_plan(main)
    if plan is None:
        return None, ["git could not list what `git worktree prune` would clear"]
    why = []
    for p in plan:
        where = f"`{tilde(p['path'])}`" if p["path"] else f"git's record `{p['name']}`"
        if not p["path"] or os.path.realpath(p["path"]) not in allowed:
            why.append(f"{where} is not marked delete")
        elif p["lost"] is None or p["lost"] > 0:
            n = "some commits" if p["lost"] is None else plural(p["lost"], "commit")
            why.append(f"{where} has no branch and {n} on no branch or remote")
    return plan, why


def notes(data_dir):
    """{file name relative to parked/: text} of every parked note (README.md left out)."""
    out, root = {}, os.path.join(data_dir, "parked")
    for d, _, files in os.walk(root):
        for f in files:
            if f.endswith(".md") and f != "README.md":
                p = os.path.join(d, f)
                try:
                    with open(p, errors="replace") as fh:
                        out[os.path.relpath(p, root)] = fh.read()
                except OSError:
                    pass
    return out


def notes_pointing_at(path, branch, projects_dir, parked):
    """Parked notes that name the worktree: its full path, its ~ path, its path under ~/Projects, or its branch."""
    keys = {path, tilde(path)}
    if path.startswith(projects_dir.rstrip("/") + "/"):
        rel = path[len(projects_dir.rstrip("/")) + 1:]
        if "/" in rel or len(rel) >= 8:
            keys.add(rel)
    pats = [re.compile(r"(?<![\w/.~-])" + re.escape(k) + r"(?![\w.-])") for k in keys]
    if branch and branch not in COMMON_BRANCHES and ("/" in branch or len(branch) >= 8):
        pats.append(re.compile(r"(?<![\w/.-])" + re.escape(branch) + r"(?![\w/.-])"))
    return sorted(n for n, text in parked.items() if any(p.search(text) for p in pats))


def reviews_for(branch, path, data_dir):
    root = os.path.join(data_dir, "reviews")
    if not os.path.isdir(root):
        return []
    hay = f"{branch or ''} {os.path.basename(path)}"
    return sorted(r for r in os.listdir(root) if len(r) >= 5 and r in hay)


def facts_for(wt, name, main, listed, ref, stale, runs, containers, parked, cfg):
    """Every fact about one worktree, as a plain JSON-able dict."""
    path, head, branch = wt["path"], wt.get("head") or "", wt.get("branch")
    prunable = bool(wt.get("prunable")) or not os.path.isdir(path)
    e = {"path": path, "repo": name, "main_clone": main, "listed": listed, "branch": branch, "head": head,
         "prunable": prunable, "stale": stale, "default_ref": ref, "locked": bool(wt.get("locked"))}
    log = git_ok(main, "log", "-1", "--format=%cs%x00%an%x00%s", head) if head else None
    if log and log.count("\x00") == 2:
        e["last_date"], e["last_author"], e["last_subject"] = log.split("\x00")
    n = git_ok(main, "rev-list", "--count", head, "--not", "--remotes") if head else None
    e["unpushed"] = int(n) if n and n.isdigit() else None
    e["detached"] = not branch
    e["lost"] = unreachable(main, head) if (not branch and head) else 0
    e["on_remote"] = bool(branch) and git_ok(main, "rev-parse", "-q", "--verify", f"refs/remotes/origin/{branch}") is not None
    e["merged"] = None
    e["ahead"] = e["behind"] = None
    if ref and head:
        rc, _, _ = git(main, "merge-base", "--is-ancestor", head, ref)
        e["merged"] = rc == 0 if rc in (0, 1) else None
        ab = git_ok(main, "rev-list", "--left-right", "--count", f"{head}...{ref}")
        if ab and len(ab.split()) == 2:
            e["ahead"], e["behind"] = (int(x) for x in ab.split())
    subj = git_ok(main, "log", "-5", "--format=%s", head, *(["--not", ref] if ref else [])) if head else None
    e["subjects"] = (subj or e.get("last_subject") or "").splitlines()[:5]
    files = [] if prunable else uncommitted(path)
    e["status_failed"] = files is None
    e["files"] = files or []
    e["leftover_files"] = [x for x in e["files"] if is_leftover(x)]
    e["real_files"] = [x for x in e["files"] if not is_leftover(x)]
    e["diffstat"] = (git_ok(path, "diff", "--shortstat", "HEAD") or "") if e["files"] else ""
    e["run"] = runs.get(os.path.realpath(path))
    e["containers"] = [] if prunable else containers_for(path, containers, e["run"])
    e["docker_unknown"] = containers is None
    e["parked"] = notes_pointing_at(path, branch, cfg["projects_dir"], parked)
    e["reviews"] = reviews_for(branch, path, cfg["data_dir"])
    e["fingerprint"] = fingerprint(path, head, e["files"])
    return e


def gather(cfg, do_fetch=True, out=None):
    """(entries, notes about the gathering) for every extra worktree of every main clone."""
    out = out or sys.stdout
    parked = notes(cfg["data_dir"])
    containers = running_containers()
    entries, fetch_failed = [], []
    for name, main, listed in find_clones(cfg):
        wts = list_worktrees(main)
        if not wts:
            continue
        stale = False
        if do_fetch:
            print(f"fetching {name} ...", file=out, flush=True)
            stale = not fetch(main)
            if stale:
                fetch_failed.append(name)
        ref = default_ref(main)
        runs = run_records(main)
        for wt in wts:
            entries.append(facts_for(wt, name, main, listed, ref, stale, runs, containers, parked, cfg))
    return entries, {"fetch_failed": fetch_failed, "docker_unknown": containers is None}


# ---------------------------------------------------------------- the verdict

def plural(n, word, many=None):
    return f"{n} {word if n == 1 else (many or word + 's')}"


def verdict(e):
    """(verdict, short reason, [full reasons]) computed from the facts alone."""
    if e.get("prunable"):
        r = "Folder already gone; only git's record of it is left"
        return DELETE, r, [r + ". Deleting just clears that record (`git worktree prune`)."]
    keep, check = [], []
    run = e.get("run")
    if run and run.get("active"):
        keep.append((f"Workboy run still open ({run['state']})",
                     f"A workboy run, `{run['slug']}`, still uses it (its state: {run['state']})."))
    if e.get("unpushed"):
        keep.append((f"{plural(e['unpushed'], 'commit')} never pushed",
                     f"{plural(e['unpushed'], 'commit')} exist only here and on no remote branch."))
    if e.get("real_files"):
        keep.append((f"Uncommitted changes in {plural(len(e['real_files']), 'file')}",
                     f"{plural(len(e['real_files']), 'file')} have changes that were never committed."))
    if e.get("parked"):
        keep.append(("A parked note points at it",
                     "A parked note names it: " + ", ".join(f"`parked/{n}`" for n in e["parked"]) + "."))
    if e.get("status_failed"):
        keep.append(("Git could not read its files", "Git could not list its uncommitted files."))
    if keep:
        return KEEP, "; ".join(s for s, _ in keep[:2]), [x for _, x in keep]
    if e.get("leftover_files"):
        check.append((f"Only loose leftover files ({len(e['leftover_files'])})",
                      f"Its only uncommitted {plural(len(e['leftover_files']), 'file')} look like leftovers of a "
                      "session (notes, logs, Python cache, Docker or env files); look at them before deleting."))
    if e.get("containers"):
        check.append(("A Docker container is still running for it",
                      "A running Docker container carries its folder name: " + ", ".join(e["containers"]) + "."))
    if e.get("stale"):
        check.append(("Could not reach the remote",
                      "Fetching from the remote failed, so what it says about pushed and merged may be out of date."))
    branch, unpushed = e.get("branch"), e.get("unpushed")
    safe = bool(e.get("merged")) or (unpushed == 0 and (e.get("on_remote") or not branch))
    if not safe:
        if unpushed is None:
            check.append(("Could not tell whether it is pushed", "Git could not count its unpushed commits."))
        else:
            check.append(("Pushed, but the branch is not on the remote",
                          "Its commits are on the remote, but not on a branch of the same name and not merged."))
    if check:
        return CHECK, "; ".join(s for s, _ in check[:2]), [x for _, x in check]
    if e.get("merged"):
        short = "Merged, nothing uncommitted"
        full = f"Everything in it is already in `{e.get('default_ref')}`, and nothing is uncommitted."
    elif not branch:
        short = "Its commit is on the remote, nothing uncommitted"
        full = "It is a fixed copy of a commit that is on the remote, with nothing uncommitted."
    else:
        short = "Pushed, nothing uncommitted"
        full = "Every commit is on the remote branch of the same name, and nothing is uncommitted."
    return DELETE, short, [full]


def normalize(cell):
    """The verdict word in a table cell (`delete`, `check first`, `keep`), or None."""
    c = re.sub(r"[*_`]", "", cell or "").strip().lower()
    c = c.replace(SET_BY_YOU.strip(), "").strip()
    c = re.sub(r"\s+", " ", c)
    return c if c in VERDICTS else None


def cell_for(e):
    return e["verdict"] + (SET_BY_YOU if e.get("owner_verdict") and e["owner_verdict"] != e["script_verdict"] else "")


def apply_overrides(entries, old_entries, cells):
    """Set script_verdict, owner_verdict, verdict and owner_note on each entry. An owner's verdict is one the .md shows
    that differs from what the script last wrote there; it is kept while the worktree's facts (HEAD and uncommitted
    files) stay the same, and dropped with a note when they changed."""
    for e in entries:
        e["script_verdict"], e["short"], e["reasons"] = verdict(e)
        old = old_entries.get(e["path"]) or {}
        owner, owner_fp = old.get("owner_verdict"), old.get("owner_fingerprint")
        cell = cells.get(e["path"])
        if cell is not None and old.get("written") is not None and cell.strip() != old["written"]:
            word = normalize(cell)
            if word:
                owner, owner_fp = word, old.get("fingerprint")
        e["owner_verdict"] = e["owner_fingerprint"] = None
        e["owner_note"] = None
        if owner and owner != e["script_verdict"]:
            if owner_fp == e["fingerprint"]:
                e["owner_verdict"], e["owner_fingerprint"] = owner, owner_fp
            else:
                e["owner_note"] = (f"You had set this to `{owner}`, but it changed since (new commits or uncommitted "
                                   "files), so the script's verdict is back.")
                e["short"] = f"Your `{owner}` dropped: it changed since; " + e["short"][:1].lower() + e["short"][1:]
        e["verdict"] = e["owner_verdict"] or e["script_verdict"]
        e["written"] = cell_for(e)
    return entries


# ---------------------------------------------------------------- the model's two soft answers

PROMPT = """You help an owner tidy the git worktrees (extra working folders of a repo) on their machine.
For each worktree below you get its repo, folder, branch, recent commit subjects, parked notes and review folders
that mention it, the workboy run that made it (if any), and its uncommitted files.

For each one write, in plain everyday English (no jargon, no codes the reader would have to look up):
- "why": one short sentence on why it was probably created. Guess from the clues; say "probably".
- "changes": one short sentence describing the uncommitted changes, or "none" when the file list is empty.

Reply with ONLY one JSON object, no other text: {"<id>": {"why": "...", "changes": "..."}, ...} with every id.

Worktrees:
"""


def model_item(e, parked):
    run = e.get("run") or {}
    return {
        "repo": e["repo"], "folder": tilde(e["path"]), "branch": e.get("branch") or "(none, detached)",
        "commits": e.get("subjects") or [],
        "parked_notes": [{"file": n, "start": parked.get(n, "")[:400]} for n in e.get("parked") or []],
        "review_folders": e.get("reviews") or [],
        "workboy_run": {"slug": run.get("slug"), "state": run.get("state"), "ticket": run.get("ticket")} if run else None,
        "uncommitted_files": (e.get("files") or [])[:25] + (["..."] if len(e.get("files") or []) > 25 else []),
        "diff_summary": e.get("diffstat") or "",
    }


def ask_model(prompt, model=MODEL, timeout=600):
    """One headless Claude call with no tools. (answer text, cost, error or None)."""
    import claude_adapter
    cmd = ["claude", "-p", "--model", model, "--output-format", "stream-json", "--verbose", "--tools", "",
           "--max-budget-usd", "1", "--permission-prompts", "none", "--no-session-persistence",
           "--setting-sources", "project,local", "--settings", claude_adapter.slim_settings(), "--strict-mcp-config"]
    env = dict(os.environ, WORKBOY_STEP="1")
    for k in ("CLAUDECODE", "CLAUDE_PROJECT_DIR"):
        env.pop(k, None)
    with tempfile.TemporaryDirectory(prefix="workboy-worktrees-") as tmp:
        log = os.path.join(tmp, "log")
        try:
            with open(log, "w") as f:
                subprocess.run(cmd, cwd=tmp, env=env, input=prompt, stdout=f, stderr=subprocess.STDOUT, text=True,
                               timeout=timeout)
        except subprocess.TimeoutExpired:
            return "", 0.0, "timed out"
        except OSError as e:
            return "", 0.0, str(e)
        res = claude_adapter.parse_stream(log)
    return res["text"], res["cost"], ("model call failed: " + res["subtype"]) if res["error"] else None


def parse_answer(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return {}
    try:
        data = json.loads(m.group(0))
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def fill_soft_answers(entries, cache, parked, use_model=True, out=None):
    """Set `why` and `changes` on each entry from the cache, asking the model about the rest in batches.
    Returns (number of model calls, cost). The cache maps fingerprint to {"why", "changes"}."""
    out = out or sys.stdout
    todo = []
    for e in entries:
        hit = cache.get(e["fingerprint"])
        if hit:
            e["why"], e["changes"] = hit.get("why") or "unknown", hit.get("changes") or "unknown"
        elif not use_model:
            e["why"], e["changes"] = "unknown", ("none" if not e["files"] else "unknown")
        else:
            e["why"], e["changes"] = "unknown", ("none" if not e["files"] else "unknown")
            todo.append(e)
    calls, cost = 0, 0.0
    for i in range(0, len(todo), MODEL_BATCH):
        batch = todo[i:i + MODEL_BATCH]
        items = {str(j + 1): model_item(e, parked) for j, e in enumerate(batch)}
        print(f"asking {MODEL} about {plural(len(batch), 'worktree')} ...", file=out, flush=True)
        text, c, err = ask_model(PROMPT + json.dumps(items, indent=1, ensure_ascii=False))
        calls, cost = calls + 1, cost + (c or 0.0)
        if err:
            print(f"workboy: {err}; those worktrees keep `unknown`", file=out)
        answers = parse_answer(text)
        for j, e in enumerate(batch):
            a = answers.get(str(j + 1))
            if not isinstance(a, dict) or not str(a.get("why") or "").strip():
                continue
            e["why"] = " ".join(str(a["why"]).split())
            e["changes"] = "none" if not e["files"] else (" ".join(str(a.get("changes") or "").split()) or "unknown")
            cache[e["fingerprint"]] = {"why": e["why"], "changes": e["changes"]}
    return calls, cost


# ---------------------------------------------------------------- the list (worktrees.md)

def esc(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def split_row(line):
    cells = re.split(r"(?<!\\)\|", line.strip())
    return [c.strip().replace("\\|", "|") for c in cells[1:-1]]


def parse_md(text):
    """{worktree path: verdict cell text} from every table row whose first cell is a backticked folder path."""
    out = {}
    for line in (text or "").splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = split_row(line)
        if len(cells) != 4:
            continue
        m = re.fullmatch(r"`([^`]+)`", cells[0])
        if not m or not m.group(1).startswith(("/", "~")):
            continue
        out[os.path.expanduser(m.group(1))] = cells[2]
    return out


ORDER = {DELETE: 0, CHECK: 1, KEEP: 2}


def branch_words(e):
    return f"`{esc(e['branch'])}`" if e.get("branch") else "none (detached)"


def detail_lines(e):
    lines = [f"#### `{tilde(e['path'])}`", ""]
    lines.append(f"- Repo: {e['repo']}, main clone `{tilde(e['main_clone'])}`.")
    if e.get("branch"):
        lines.append(f"- Branch: `{e['branch']}`.")
    else:
        lines.append(f"- Branch: none; it is detached at commit `{(e.get('head') or '')[:9]}`.")
    if e.get("last_date"):
        lines.append(f"- Last commit: {e['last_date']}, by {e['last_author']}: \"{e['last_subject']}\".")
    if e.get("prunable"):
        lines.append("- The folder no longer exists; git still has a record of it.")
    else:
        up = e.get("unpushed")
        if up is None:
            pushed = "could not tell."
        elif up:
            pushed = f"no, {plural(up, 'commit')} are on no remote branch."
        elif e.get("branch"):
            pushed = "yes" + (", and the branch is on the remote." if e.get("on_remote")
                              else ", every commit is on the remote, but not on a branch of this name.")
        else:
            pushed = "detached, so there is no branch to push; the commit itself is on the remote."
        lines.append(f"- Pushed: {pushed}")
        ref = e.get("default_ref")
        if ref:
            ab = f"; {e['ahead']} ahead, {e['behind']} behind" if e.get("ahead") is not None else ""
            lines.append(f"- Merged into `{ref}`: {'yes' if e.get('merged') else 'no'}{ab}.")
        else:
            lines.append("- Merged: unknown, the repo has no default branch on a remote called origin.")
        if e.get("files"):
            shown = ", ".join(f"`{x[3:]}`" for x in e["files"][:5]) + (" and more" if len(e["files"]) > 5 else "")
            lines.append(f"- Uncommitted work: {plural(len(e['files']), 'file')} ({shown}). {e.get('changes', 'unknown')}")
        else:
            lines.append("- Uncommitted work: none.")
    run = e.get("run")
    if run:
        lines.append(f"- Workboy run: `{run['slug']}`, {run['state']}.")
    if e.get("containers"):
        lines.append(f"- Running Docker containers with its folder name: {', '.join(e['containers'])}.")
    if e.get("parked"):
        lines.append("- Parked notes that name it: " + ", ".join(f"`parked/{n}`" for n in e["parked"]) + ".")
    if e.get("stale"):
        lines.append("- The remote could not be reached, so pushed and merged may be out of date.")
    lines.append(f"- Why it was probably created: {e.get('why', 'unknown')}")
    v = f"**{e['verdict']}**" + (" (set by you)" if e.get("owner_verdict") and e["owner_verdict"] != e["script_verdict"] else "")
    why = " ".join(e.get("reasons") or [])
    if e.get("owner_verdict") and e["owner_verdict"] != e["script_verdict"]:
        why = f"The script said `{e['script_verdict']}`: {why}"
    if e.get("owner_note"):
        why += " " + e["owner_note"]
    lines.append(f"- Verdict: {v}. {why}")
    lines.append("")
    return lines


def render(entries, meta):
    """The whole worktrees.md."""
    counts = {v: sum(1 for e in entries if e["verdict"] == v) for v in VERDICTS}
    when = meta.get("checked_at") or ""
    fetched = "after fetching every remote"
    if meta.get("fetch_failed"):
        fetched = "after fetching every remote except " + ", ".join(meta["fetch_failed"]) + " (could not be reached)"
    if not meta.get("fetched", True):
        fetched = "without fetching the remotes"
    out = ["# Git worktrees on this machine", ""]
    out.append(f"> **Read this first.** Every extra working folder (git worktree) of every repo on this machine, with a "
               f"verdict on whether it can go. Made by `workboy worktrees report` on {when}, {fetched}.")
    out.append(f"> There {'is' if len(entries) == 1 else 'are'} {plural(len(entries), 'worktree')}: **{counts[DELETE]} to delete**, "
               f"{counts[CHECK]} to check first, {counts[KEEP]} to keep.")
    if meta.get("cleaned"):
        out.append(f"> {meta['cleaned']}")
    out.append("> To change a verdict, edit the word in the Verdict column (`delete`, `check first` or `keep`), then "
               "run `workboy worktrees clean`: it checks every `delete` row again, asks you, and deletes those folders.")
    out.append("> Deleting a worktree removes only the folder; its branch and commits stay in the repo. A worktree with "
               "no branch (detached) whose commits are on no branch or remote first gets a new branch "
               "`workboy/rescued-<commit>` holding them, so they stay in the repo too.")
    out += ["", "## Words used here", "",
            "- **Worktree**: a second (third, ...) working folder of the same repo, each with its own branch checked "
            "out. The main clone is the original folder.",
            "- **Pushed**: the commits are also on the remote (Azure DevOps or GitHub), so deleting the folder loses "
            "nothing.",
            "- **Merged**: every commit of the branch is already in the repo's main branch on the remote.",
            "- **Uncommitted work**: edited or new files never saved in a commit. They exist only in the folder: "
            "deleting it throws them away. Generated folders (`graphify-out/`, `vendor/`, `node_modules/`) are not "
            "counted.",
            "- **Ahead / behind**: how many commits the branch has that main lacks, and how many main has that the "
            "branch lacks.",
            "",
            "**Verdicts.** `delete`: nothing uncommitted, the work is merged or fully pushed, and no workboy run uses "
            "it. `check first`: only leftover files, a running container, or pushed work whose branch is not on the "
            "remote. `keep`: something would be lost, a workboy run still uses it, or a parked note points at it. "
            "`(set by you)` marks a verdict you changed by hand; it stays until the worktree changes.",
            ""]
    by_repo = {}
    for e in entries:
        by_repo.setdefault((e["repo"], e["main_clone"]), []).append(e)
    for (repo, main), es in by_repo.items():
        es.sort(key=lambda x: (ORDER[x["verdict"]], x["path"]))
        title = repo + ("" if es[0].get("listed") else " (not in the repo list)")
        out += [f"## {title}", "", f"Main clone: `{tilde(main)}`. {plural(len(es), 'worktree')}.", "",
                "| Folder | Branch | Verdict | Why |", "|---|---|---|---|"]
        for e in es:
            out.append(f"| `{tilde(e['path'])}` | {branch_words(e)} | {e['written']} | {esc(e['short'])} |")
        out.append("")
    if entries:
        out += ["## Details", "", "One block per worktree, in the same order as above. \"Unpushed\" commits are on no "
                "remote branch at all.", ""]
        for (repo, _), es in by_repo.items():
            out += [f"### {repo}", ""]
            for e in es:
                out += detail_lines(e)
    return "\n".join(out).rstrip() + "\n"


# ---------------------------------------------------------------- sidecar

def load_state(cfg):
    try:
        with open(state_path(cfg)) as f:
            st = json.load(f)
        return st if isinstance(st, dict) else {}
    except (OSError, ValueError):
        return {}


def write_atomic(path, text):
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".worktrees-", suffix=".tmp", dir=d)
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def save(cfg, entries, meta, cache):
    live = {e["fingerprint"] for e in entries}
    st = {"version": 1, "meta": meta, "entries": {e["path"]: e for e in entries},
          "model_cache": {k: v for k, v in cache.items() if k in live}}
    write_atomic(md_path(cfg), render(entries, meta))
    write_atomic(state_path(cfg), json.dumps(st, indent=1, ensure_ascii=False) + "\n")


def read_md(cfg):
    try:
        with open(md_path(cfg)) as f:
            return f.read()
    except OSError:
        return ""


# ---------------------------------------------------------------- report

def report(cfg=None, use_model=True, do_fetch=True, out=None, now=None):
    cfg = cfg or default_config()
    out = out or sys.stdout
    old = load_state(cfg)
    old_entries = old.get("entries") or {}
    cells = parse_md(read_md(cfg))
    for p, c in cells.items():
        if p in old_entries and c.strip() != old_entries[p].get("written") and not normalize(c):
            print(f"workboy: the verdict `{c}` for {tilde(p)} is not delete, check first or keep; ignored", file=out)
    entries, info = gather(cfg, do_fetch=do_fetch, out=out)
    apply_overrides(entries, old_entries, cells)
    cache = dict(old.get("model_cache") or {})
    calls, cost = fill_soft_answers(entries, cache, notes(cfg["data_dir"]), use_model=use_model, out=out)
    meta = {"checked_at": (now or datetime.datetime.now()).strftime("%Y-%m-%d %H:%M"), "fetched": do_fetch,
            "fetch_failed": info["fetch_failed"], "docker_unknown": info["docker_unknown"],
            "model_calls": calls, "model_cost_usd": round(cost, 4)}
    save(cfg, entries, meta, cache)
    counts = {v: sum(1 for e in entries if e["verdict"] == v) for v in VERDICTS}
    print(f"wrote {md_path(cfg)}: {plural(len(entries), 'worktree')}, {counts[DELETE]} to delete, "
          f"{counts[CHECK]} to check first, {counts[KEEP]} to keep. Model calls: {calls} (${cost:.4f}).", file=out)
    if info["fetch_failed"]:
        print("could not fetch: " + ", ".join(info["fetch_failed"]) + " (their pushed and merged state may be old)",
              file=out)
    if info["docker_unknown"]:
        print("could not ask Docker for running containers", file=out)
    return {"entries": entries, "calls": calls, "cost": cost, "counts": counts}


# ---------------------------------------------------------------- clean

def recheck(e_old, owner_set, cfg, containers, parked, do_fetch=True, fetched=None):
    """(fresh entry or None, reason to skip or None): the same git checks as the report, right now."""
    main, path = e_old["main_clone"], e_old["path"]
    wts = {os.path.realpath(w["path"]): w for w in list_worktrees(main)}
    wt = wts.get(os.path.realpath(path))
    if wt is None:
        return None, "git no longer knows this worktree (already removed)"
    fetched = {} if fetched is None else fetched
    if main not in fetched:
        fetched[main] = fetch(main) if do_fetch else True
    runs = run_records(main)
    e = facts_for(wt, e_old["repo"], main, e_old.get("listed", True), default_ref(main), not fetched[main], runs,
                  containers, parked, cfg)
    if owner_set and e["fingerprint"] != e_old.get("fingerprint"):
        return e, "it changed since the report (new commits or uncommitted files); run `workboy worktrees report` again"
    if e["prunable"]:
        return e, None
    if containers is None:
        return e, "could not ask Docker whether a container is still using it"
    if e["files"]:
        return e, f"it now has uncommitted work ({plural(len(e['files']), 'file')})"
    if e.get("status_failed"):
        return e, "git could not list its files"
    if e.get("run") and e["run"].get("active"):
        return e, f"workboy run `{e['run']['slug']}` is still open ({e['run']['state']})"
    if e["containers"]:
        return e, "a Docker container is running for it: " + ", ".join(e["containers"])
    if owner_set:
        return e, None   # the owner said delete: not being merged or pushed is accepted
    v, _, reasons = verdict(e)
    if v != DELETE:
        return e, "it is no longer safe: " + " ".join(reasons)
    return e, None


def confirm(n, out):
    print(f"Delete these {n} worktrees? Type yes: ", end="", file=out, flush=True)
    try:
        return input().strip().lower() == "yes"
    except EOFError:
        return False


def remove(e, out):
    """Delete one worktree. Returns None, or the error text."""
    main = e["main_clone"]
    wts = {os.path.realpath(w["path"]): w for w in list_worktrees(main)}
    if e.get("prunable"):
        if os.path.realpath(e["path"]) not in wts:
            return None   # an earlier prune of this repo already cleared it
        _, why = prune_blockers(main, set(e.get("prune_ok") or ()))
        if why:
            return "not pruning: " + "; ".join(why)
        rc, _, err = git(main, "worktree", "prune")
        if rc != 0:
            return err.strip() or "git worktree prune failed"
        still = {os.path.realpath(w["path"]) for w in list_worktrees(main)}
        return "git still lists it after prune" if os.path.realpath(e["path"]) in still else None
    cur = wts.get(os.path.realpath(e["path"])) or {}
    head = cur.get("head") or e.get("head")
    if not cur.get("branch") and head:
        lost = unreachable(main, head)
        if lost is None or lost > 0:
            name, err = rescue(main, head)
            if err:
                return "could not keep its commits on a new branch first: " + err
            e["rescued"] = name
            n = "its commits" if lost is None else f"its {plural(lost, 'commit')}"
            print(f"kept {n} (no branch) on new branch {name}", file=out)
    run = e.get("run")
    if run and not run.get("closed"):
        import argparse
        import workboy
        try:
            workboy.cmd_rm(argparse.Namespace(slug=run["slug"], force=False, delete_branch=False, repo=main),
                           workboy.load_profile(run.get("profile") or "pms"))
        except workboy.WorkboyError as ex:
            return str(ex)
        return "the run was closed but the folder is still there" if os.path.isdir(e["path"]) else None
    rc, _, err = git(main, "worktree", "remove", e["path"])
    return None if rc == 0 else (err.strip() or "git worktree remove failed")


def keep_hand_edits(entries, cells, deleted):
    """The list's entries without the deleted paths, each keeping the verdict the owner typed into its row."""
    remaining = [dict(e) for p, e in entries.items() if p not in deleted]
    for e in remaining:
        cell = cells.get(e["path"])
        if cell is not None and e.get("written") is not None and cell.strip() != e["written"]:
            word = normalize(cell)
            if word and word != e.get("script_verdict"):
                e["owner_verdict"], e["owner_fingerprint"] = word, e.get("fingerprint")
            elif word:
                e["owner_verdict"] = e["owner_fingerprint"] = None
            if word:
                e["verdict"] = word
                e["written"] = cell_for(e)
    return remaining


def forget(path, note=None, cfg=None):
    """Drop one worktree's row from worktrees.md (after `workboy finish` removed it), keeping the owner's hand edits
    of the other rows. Returns True when a row was dropped; no list or no such row: False. Never prompts."""
    cfg = cfg or default_config()
    st = load_state(cfg)
    entries = st.get("entries") or {}
    want = os.path.realpath(path)
    gone = [p for p in entries if p == path or os.path.realpath(p) == want]
    if not gone:
        return False
    remaining = keep_hand_edits(entries, parse_md(read_md(cfg)), gone)
    meta = dict(st.get("meta") or {})
    if note:
        meta["cleaned"] = note
    save(cfg, remaining, meta, st.get("model_cache") or {})
    return True


def clean(cfg=None, yes=False, do_fetch=True, out=None, interactive=None, ask=None):
    cfg = cfg or default_config()
    out = out or sys.stdout
    st = load_state(cfg)
    entries = st.get("entries") or {}
    text = read_md(cfg)
    if not text or not entries:
        print(f"workboy: no list yet; run `workboy worktrees report` first ({md_path(cfg)})", file=out)
        return 1
    cells = parse_md(text)
    picked = []
    for path, cell in cells.items():
        if normalize(cell) != DELETE or path not in entries:
            continue
        old = entries[path]
        owner_set = SET_BY_YOU.strip() in cell.lower() or (old.get("written") is not None
                                                           and cell.strip() != old["written"]
                                                           and old.get("script_verdict") != DELETE)
        picked.append((old, owner_set))
    if not picked:
        print("no worktree is marked `delete`", file=out)
        return 0
    parked, containers, fetched = notes(cfg["data_dir"]), running_containers(), {}
    ready, skipped = [], []
    for old, owner_set in picked:
        fresh, why = recheck(old, owner_set, cfg, containers, parked, do_fetch=do_fetch, fetched=fetched)
        if why:
            skipped.append((old, why))
        else:
            ready.append(dict(old, **{k: fresh[k] for k in ("prunable", "run", "head", "fingerprint", "branch",
                                                            "detached", "lost")}))
    # plain `git worktree prune` clears every prunable entry of a repo: only run it where all of them are confirmed
    prunes = {}
    for main in dict.fromkeys(e["main_clone"] for e in ready if e.get("prunable")):
        allowed = {os.path.realpath(e["path"]) for e in ready if e["main_clone"] == main and e.get("prunable")}
        plan, why = prune_blockers(main, allowed)
        if why:
            for e in [x for x in ready if x["main_clone"] == main and x.get("prunable")]:
                ready.remove(e)
                skipped.append((e, "`git worktree prune` would also clear what it should not: " + "; ".join(why)
                                + f". Prune by hand once you are sure: `git -C {tilde(main)} worktree prune`"))
        else:
            prunes[main] = plan
            for e in ready:
                if e["main_clone"] == main and e.get("prunable"):
                    e["prune_ok"] = sorted(allowed)
    for old, why in skipped:
        print(f"skipped {tilde(old['path'])} ({old['repo']}): {why}", file=out)
    if not ready:
        print("nothing left to delete", file=out)
        return 0
    print("", file=out)
    for e in ready:
        extra = ""
        if not e.get("prunable") and not e.get("branch") and (e.get("lost") is None or e.get("lost")):
            extra = "  (its commits are on no branch: they will be kept on a new branch workboy/rescued-<commit>)"
        print(f"  {e['repo']}  {tilde(e['path'])}  {e.get('branch') or '(detached)'}{extra}", file=out)
    for main, plan in prunes.items():
        print(f"  `git worktree prune` in {tilde(main)} will clear: "
              + ", ".join(tilde(p["path"]) for p in plan), file=out)
    print(f"{plural(len(ready), 'worktree')} to delete.", file=out)
    if not yes:
        interactive = sys.stdin.isatty() if interactive is None else interactive
        if not interactive:
            print("workboy: not asking without a terminal; run it in a terminal or pass --yes", file=out)
            return 1
        if not (ask or confirm)(len(ready), out):
            print("nothing deleted", file=out)
            return 1
    deleted = []
    for e in ready:
        err = remove(e, out)
        if err:
            print(f"could not delete {tilde(e['path'])}: {err}", file=out)
        else:
            print(f"deleted {tilde(e['path'])}", file=out)
            deleted.append(e["path"])
    remaining = keep_hand_edits(entries, cells, deleted)
    meta = dict(st.get("meta") or {})
    if deleted:
        today = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        meta["cleaned"] = f"`workboy worktrees clean` deleted {plural(len(deleted), 'worktree')} on {today}."
    rescued = [e["rescued"] for e in ready if e.get("rescued")]
    if rescued:
        meta["cleaned"] = ((meta.get("cleaned") or "") + " Commits of detached worktrees were kept on new branches: "
                           + ", ".join(f"`{r}`" for r in rescued) + ".").strip()
    save(cfg, remaining, meta, st.get("model_cache") or {})
    print(f"{plural(len(deleted), 'worktree')} deleted; {md_path(cfg)} updated", file=out)
    return 0 if len(deleted) == len(ready) else 1


# ---------------------------------------------------------------- command line (registered in workboy.py)

def cmd_report(args, profile=None):
    report(use_model=not getattr(args, "no_model", False))
    return 0


def cmd_clean(args, profile=None):
    return clean(yes=getattr(args, "yes", False))

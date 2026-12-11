"""`workboy review`, part 1: everything the script does before any agent reads code.

    workboy review start <feature branch> <PR id or link> [--spec <file or text>] [--checks]
                         [--on-conflict ask|park|haiku] [--repo <path>] [--dry-run]
    workboy review resume <key>

Steps (the plan's "What the script does"): read the PR and its work items and comment threads (Azure DevOps through
the `az` CLI, GitHub through `gh`); pick the review key (work item id, else the branch slug); create a worktree of the
feature branch on a local branch `review/<slug>` with no upstream; merge the latest `origin/<target>` into it (a
conflict parks, asks or goes to Haiku); confirm the per-worktree environment and its own test database; refresh the
code graph; sort the changed files into kinds and pick rule files; list the entry points the change reaches; run the
checks only with --checks. Everything lands in `<data dir>/reviews/<key>/setup.json` (for the agent stages built later)
and a plain `SETUP.md` for the owner. Status goes to `<data dir>/runs/` with kind "review".

The review worktree never pushes: its branch has no upstream and nothing here runs `git push`.
"""

import datetime
import difflib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
from urllib.parse import urlparse

import repoconfig
import rulemap
import runstatus
import workboy as fm

SETUP_VERSION = 1
RUN_PREFIX = "rv-"                 # run slug of a review: rv-<key>, inside workboy's 24-character slug limit
BRANCH_PREFIX = "review/"
ON_CONFLICT = ("ask", "park", "haiku")
MERGE_CONFLICT_CATEGORY = "merge-conflict"
CONFLICT_MODEL = "haiku"           # overrides the category's own model for this job
CONFLICT_BUDGET_USD = 0.5
CONFLICT_TIMEOUT_S = 600
CONFLICT_MAX_BYTES = 200_000       # bigger conflicted files are never sent to a model; the review parks instead
CALLER_DEPTH = 3                   # how far callers are followed up from a changed service or model
CALLER_LIMIT = 200                 # files looked at per changed file, so a hub class cannot stall the setup
GRAPHIFY_TIMEOUT_S = 1800
CHECK_TIMEOUT_S = 3600
DEFAULT_RULES_INDEX = "docs/rules/index.md"
CHECKS_SKIPPED = "skipped (CI runs these)"
FILE_BEGIN, FILE_END = "<<<RESOLVED-FILE", "RESOLVED-FILE>>>"
MARKER_RE = re.compile(r"^(<{7}|={7}|>{7}|\|{7})( |$)", re.M)

# Kinds of changed files, by path pattern (`**` any folders, `*` within one name). A file may have several kinds; a
# test file is only `test`. `.workboy.toml` [review.kinds] replaces this table, a profile may set REVIEW_KINDS.
DEFAULT_KINDS = {
    "migration": ["database/migrations/**"],
    "money": ["**/*Wallet*", "**/*Payment*", "**/*Payout*", "**/*Invoice*", "**/*Settlement*", "**/*Copay*",
              "**/*Price*", "**/*Commission*", "**/*Refund*", "**/*Balance*", "**/*Money*", "**/*Credit*"],
    "auth": ["app/Policies/**", "app/Http/Middleware/**", "**/Auth/**", "**/*Auth*", "**/*Permission*", "**/*Role*",
             "config/auth.php", "config/permission.php", "config/sanctum.php"],
    "api": ["routes/**", "app/Http/Controllers/**", "app/Http/Resources/**", "app/Http/Requests/**"],
    "livewire": ["app/Livewire/**", "app/Http/Livewire/**", "resources/views/livewire/**"],
    "job": ["app/Jobs/**", "app/Listeners/**", "app/Events/**", "app/Console/**", "routes/console.php"],
    "model": ["app/Models/**"],
    "service": ["app/Services/**", "app/Actions/**", "app/DTOs/**", "app/DTO/**", "app/Data/**"],
    "test": ["tests/**"],
    "config": ["config/**", "composer.json", "composer.lock", "package.json", "phpunit.xml*", "*.neon", ".env.example",
               "docker-compose*.yml", "compose*.yml", ".workboy.toml"],
    "view": ["resources/views/**", "resources/js/**", "resources/css/**", "lang/**"],
}
# Words in a rules index "Load when" cell that pull a rule file in for a file of that kind (matched at a word start).
DEFAULT_RULE_KEYWORDS = {
    "migration": ["migration"],
    "money": ["transaction", "lock", "counter", "money", "wallet", "payment"],
    "auth": ["polic", "permission", "auth", "security"],
    "api": ["api"],
    "livewire": ["livewire"],
    "job": ["job", "listener", "event", "schedul", "command", "queue", "horizon"],
    "model": ["model", "eloquent", "quer", "scope"],
    "service": ["service"],
    "test": ["test"],
    "config": ["config"],
    "view": ["view", "blade", "translation", "react"],
}


class ReviewError(fm.WorkboyError):
    pass


def say(msg):
    print(msg, flush=True)


def now_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def run(argv, cwd=None, timeout=None, input=None):
    """A command's CompletedProcess (never raises on a non-zero exit). A missing program is exit 127."""
    try:
        return subprocess.run(argv, cwd=cwd, text=True, capture_output=True, timeout=timeout, input=input)
    except FileNotFoundError:
        return subprocess.CompletedProcess(argv, 127, "", f"{argv[0]}: not installed")
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(argv, 124, "", f"{argv[0]}: timed out after {timeout}s")


def git(repo, *args):
    return run(["git", "-C", repo, *args])


def git_ok(repo, *args):
    p = git(repo, *args)
    if p.returncode != 0:
        raise ReviewError(f"git {' '.join(args[:3])} failed: {(p.stderr or p.stdout).strip()[-600:]}")
    return p.stdout


# ---------------------------------------------------------------- the PR: where it lives

def slugify(text):
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return s or "review"


def parse_pr_ref(ref):
    """{"id", "host", "org", "project", "repo", "owner"} from a PR id or link. Host None when only an id is given."""
    ref = (ref or "").strip()
    m = re.match(r"^[!#]?(\d+)$", ref)
    if m:
        return {"id": int(m.group(1)), "host": None}
    u = urlparse(ref)
    host = (u.hostname or "").lower()
    parts = [p for p in u.path.split("/") if p]
    if host == "dev.azure.com" or host.endswith(".visualstudio.com"):
        org = parts[0] if host == "dev.azure.com" else host.split(".")[0]
        rest = parts[1:] if host == "dev.azure.com" else parts
        if "_git" in rest and "pullrequest" in [p.lower() for p in rest]:
            gi = rest.index("_git")
            pi = [p.lower() for p in rest].index("pullrequest")
            if pi + 1 < len(rest) and rest[pi + 1].isdigit() and gi + 1 < len(rest):
                return {"id": int(rest[pi + 1]), "host": "azure", "org": org,
                        "project": rest[gi - 1] if gi >= 1 else None, "repo": rest[gi + 1]}
    if host in ("github.com", "www.github.com") and len(parts) >= 4 and parts[2] == "pull" and parts[3].isdigit():
        return {"id": int(parts[3]), "host": "github", "owner": parts[0], "repo": parts[1]}
    raise ReviewError(f"cannot read a PR from {ref!r}: give a number or a dev.azure.com / github.com PR link")


def parse_remote(url):
    """Where a git remote lives. Only the org/project/repo names are kept: a remote URL may hold a token and is never
    printed or stored."""
    url = (url or "").strip()
    m = re.match(r"^(?:ssh://)?git@ssh\.dev\.azure\.com:(?:22/)?v3/([^/]+)/([^/]+)/([^/]+?)/?$", url)
    if m:
        return {"host": "azure", "org": m.group(1), "project": m.group(2), "repo": m.group(3)}
    m = re.match(r"^https?://(?:[^@/]+@)?dev\.azure\.com/([^/]+)/([^/]+)/_git/([^/?#]+)", url)
    if m:
        return {"host": "azure", "org": m.group(1), "project": m.group(2), "repo": m.group(3)}
    m = re.match(r"^https?://(?:[^@/]+@)?([^./]+)\.visualstudio\.com/(?:DefaultCollection/)?([^/]+)/_git/([^/?#]+)", url)
    if m:
        return {"host": "azure", "org": m.group(1), "project": m.group(2), "repo": m.group(3)}
    m = re.match(r"^(?:git@github\.com:|ssh://git@github\.com/|https?://(?:[^@/]+@)?github\.com/)([^/]+)/([^/]+?)(?:\.git)?/?$", url)
    if m:
        return {"host": "github", "owner": m.group(1), "repo": m.group(2)}
    return {"host": None}


def pr_location(ref, main_dir):
    """The PR reference completed from the repo's origin remote when the link does not say where it lives."""
    loc = parse_pr_ref(ref)
    if loc["host"] and all(loc.get(k) for k in (("org", "repo") if loc["host"] == "azure" else ("owner", "repo"))):
        return loc
    remote = parse_remote(git(main_dir, "remote", "get-url", "origin").stdout)
    if not remote["host"]:
        raise ReviewError("cannot tell where the PR lives: the repo's origin remote is neither Azure DevOps nor GitHub; "
                          "give the full PR link instead of its number")
    if loc["host"] and loc["host"] != remote["host"]:
        raise ReviewError(f"the PR link is on {loc['host']} but the repo's origin is on {remote['host']}")
    return dict(remote, id=loc["id"])


# ---------------------------------------------------------------- the PR: reading it

AZ_SIGNED_OUT = re.compile(r"az login|az devops login|before you can run azure devops|TF400813|not authorized|"
                           r"credentials|unauthori[sz]ed|\b401\b", re.I)
GH_SIGNED_OUT = re.compile(r"gh auth login|not logged in|authentication|\b401\b", re.I)


def html_text(s):
    """Plain text of an Azure HTML field (descriptions, acceptance criteria)."""
    if not s:
        return ""
    s = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h\d|tr)>", "\n", s)
    s = re.sub(r"(?i)<li[^>]*>", "- ", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s).replace("\xa0", " ")
    lines = [re.sub(r"[ \t]+", " ", l).strip() for l in s.split("\n")]
    out = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", out).strip()


def az_json(args, what):
    p = run(["az", *args, "-o", "json", "--only-show-errors"], timeout=120)
    if p.returncode == 127:
        raise ReviewError("the Azure CLI (`az`) is not installed; install it and its extension: az extension add --name azure-devops")
    if p.returncode != 0:
        err = (p.stderr or p.stdout or "").strip()
        if AZ_SIGNED_OUT.search(err):
            raise ReviewError("the Azure CLI is not signed in to Azure DevOps. Run `az login` (or `az devops login` with a "
                              "personal access token), then run this command again.")
        raise ReviewError(f"az could not read {what}: {err[-400:]}")
    try:
        return json.loads(p.stdout or "null")
    except ValueError:
        raise ReviewError(f"az returned something that is not JSON for {what}")


def az_commands(loc, project=None, repo_id=None):
    """The az argument lists used for a PR (also printed by --dry-run). Thread commands need the project and repo id."""
    org = f"https://dev.azure.com/{loc['org']}"
    pr = str(loc["id"])
    cmds = {"pr": ["repos", "pr", "show", "--id", pr, "--org", org],
            "work_items": ["repos", "pr", "work-item", "list", "--id", pr, "--org", org]}
    if project and repo_id:
        cmds["threads"] = ["devops", "invoke", "--area", "git", "--resource", "pullRequestThreads", "--org", org,
                           "--route-parameters", f"project={project}", f"repositoryId={repo_id}", f"pullRequestId={pr}",
                           "--api-version", "7.1"]
    return cmds


def az_work_item(org, wid):
    return ["boards", "work-item", "show", "--id", str(wid), "--org", f"https://dev.azure.com/{org}"]


def branch_name(ref):
    return re.sub(r"^refs/heads/", "", ref or "")


def azure_thread(t):
    comments = [c for c in t.get("comments") or [] if not c.get("isDeleted")]
    first = comments[0] if comments else {}
    ctx = t.get("threadContext") or {}
    line = ((ctx.get("rightFileStart") or {}).get("line") or (ctx.get("leftFileStart") or {}).get("line"))
    return {"id": t.get("id"), "status": t.get("status"), "author": (first.get("author") or {}).get("displayName"),
            "file": ctx.get("filePath"), "line": line, "text": (first.get("content") or "").strip(),
            "replies": max(0, len(comments) - 1), "system": first.get("commentType") == "system"}


def read_azure(loc):
    cmds = az_commands(loc)
    pr = az_json(cmds["pr"], f"PR {loc['id']}")
    repo = pr.get("repository") or {}
    project = (repo.get("project") or {}).get("name") or loc.get("project")
    out = {
        "host": "azure", "id": pr.get("pullRequestId") or loc["id"], "org": loc["org"], "project": project,
        "repository": repo.get("name") or loc.get("repo"),
        "url": f"https://dev.azure.com/{loc['org']}/{project}/_git/{repo.get('name') or loc.get('repo')}/pullrequest/{loc['id']}",
        "title": pr.get("title") or "", "description": (pr.get("description") or "").strip(),
        "source_branch": branch_name(pr.get("sourceRefName")), "target_branch": branch_name(pr.get("targetRefName")),
        "author": (pr.get("createdBy") or {}).get("displayName"), "status": pr.get("status"),
        "is_draft": bool(pr.get("isDraft")),
    }
    items = az_json(cmds["work_items"], f"the work items of PR {loc['id']}") or []
    ids = []
    for w in items if isinstance(items, list) else []:
        wid = w.get("id") if isinstance(w, dict) else None
        if wid is not None and wid not in ids:
            ids.append(wid)
    work = []
    for wid in ids:
        w = az_json(az_work_item(loc["org"], wid), f"work item {wid}") or {}
        f = w.get("fields") or {}
        work.append({"id": w.get("id") or wid, "type": f.get("System.WorkItemType"), "title": f.get("System.Title") or "",
                     "state": f.get("System.State"),
                     "description": html_text(f.get("System.Description") or f.get("Microsoft.VSTS.TCM.ReproSteps")),
                     "acceptance_criteria": html_text(f.get("Microsoft.VSTS.Common.AcceptanceCriteria")),
                     "url": f"https://dev.azure.com/{loc['org']}/_workitems/edit/{w.get('id') or wid}"})
    threads = []
    tcmd = az_commands(loc, project, repo.get("id")).get("threads")
    if tcmd:
        data = az_json(tcmd, f"the comment threads of PR {loc['id']}") or {}
        for t in data.get("value") or [] if isinstance(data, dict) else []:
            if not t.get("isDeleted"):
                threads.append(azure_thread(t))
    return out, work, threads


def gh_json(args, what):
    p = run(["gh", *args], timeout=120)
    if p.returncode == 127:
        raise ReviewError("the GitHub CLI (`gh`) is not installed; install it, then run: gh auth login")
    if p.returncode != 0:
        err = (p.stderr or p.stdout or "").strip()
        if GH_SIGNED_OUT.search(err):
            raise ReviewError("the GitHub CLI is not signed in. Run `gh auth login`, then run this command again.")
        raise ReviewError(f"gh could not read {what}: {err[-400:]}")
    try:
        return json.loads(p.stdout or "null")
    except ValueError:
        raise ReviewError(f"gh returned something that is not JSON for {what}")


def gh_commands(loc):
    full = f"{loc['owner']}/{loc['repo']}"
    n = str(loc["id"])
    return {"pr": ["pr", "view", n, "--repo", full, "--json",
                   "number,title,body,headRefName,baseRefName,url,author,state,isDraft,closingIssuesReferences"],
            "review_comments": ["api", f"repos/{full}/pulls/{n}/comments", "--paginate"],
            "issue_comments": ["api", f"repos/{full}/issues/{n}/comments", "--paginate"]}


def read_github(loc):
    cmds = gh_commands(loc)
    pr = gh_json(cmds["pr"], f"PR {loc['id']}") or {}
    out = {"host": "github", "id": pr.get("number") or loc["id"], "owner": loc["owner"], "repository": loc["repo"],
           "url": pr.get("url") or f"https://github.com/{loc['owner']}/{loc['repo']}/pull/{loc['id']}",
           "title": pr.get("title") or "", "description": (pr.get("body") or "").strip(),
           "source_branch": pr.get("headRefName") or "", "target_branch": pr.get("baseRefName") or "",
           "author": (pr.get("author") or {}).get("login"), "status": pr.get("state"), "is_draft": bool(pr.get("isDraft"))}
    work = []
    for ref in pr.get("closingIssuesReferences") or []:
        n = ref.get("number")
        if n is None:
            continue
        full = "/".join(x for x in ((ref.get("repository") or {}).get("owner", {}).get("login"),
                                    (ref.get("repository") or {}).get("name")) if x) or f"{loc['owner']}/{loc['repo']}"
        issue = gh_json(["issue", "view", str(n), "--repo", full, "--json", "number,title,body,state,url"], f"issue {n}") or {}
        work.append({"id": n, "type": "issue", "title": issue.get("title") or ref.get("title") or "",
                     "state": issue.get("state"), "description": (issue.get("body") or "").strip(),
                     "acceptance_criteria": "", "url": issue.get("url") or ref.get("url")})
    threads = []
    for c in gh_json(cmds["review_comments"], "the review comments") or []:
        if c.get("in_reply_to_id"):
            for t in threads:
                if t["id"] == c["in_reply_to_id"]:
                    t["replies"] += 1
            continue
        threads.append({"id": c.get("id"), "status": None, "author": (c.get("user") or {}).get("login"),
                        "file": c.get("path"), "line": c.get("line") or c.get("original_line"),
                        "text": (c.get("body") or "").strip(), "replies": 0, "system": False})
    for c in gh_json(cmds["issue_comments"], "the PR comments") or []:
        threads.append({"id": c.get("id"), "status": None, "author": (c.get("user") or {}).get("login"), "file": None,
                        "line": None, "text": (c.get("body") or "").strip(), "replies": 0, "system": False})
    return out, work, threads


def read_pr(loc):
    """(pr, work items, threads) from the PR's host. Never reads or prints a token: the CLIs hold their own login."""
    return read_azure(loc) if loc["host"] == "azure" else read_github(loc)


# ---------------------------------------------------------------- folders, keys, status

def review_key(work_items, feature_branch):
    return str(work_items[0]["id"]) if work_items else slugify(feature_branch)


def reviews_root():
    return os.path.join(runstatus.data_dir(), "reviews")


def review_dir(key):
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]*$", key or ""):
        raise ReviewError(f"bad review key {key!r}")
    return os.path.join(reviews_root(), key)


def setup_path(key):
    return os.path.join(review_dir(key), "setup.json")


def parked_dir():
    return os.environ.get("WORKBOY_PARKED_DIR") or os.path.join(runstatus.data_dir(), "parked")


def park_note_path(setup):
    return os.path.join(parked_dir(), f"review-{os.path.basename(setup['repo']['path'])}-{setup['key']}.md")


def run_slug(key):
    """The run slug of a review: rv-<key> cut to workboy's slug rules (24 characters, no -test / -tenant end)."""
    s = (RUN_PREFIX + slugify(key))[:24].rstrip("-")
    if s.endswith("-test") or s.endswith("-tenant"):
        s = s[:21].rstrip("-") + "-rv"
    return fm.validate_slug(s)


def save_setup(setup):
    setup["updated"] = now_iso()
    path = setup_path(setup["key"])
    runstatus.write_atomic(path, setup)
    return path


def load_setup(key):
    path = setup_path(key)
    if not os.path.isfile(path):
        raise ReviewError(f"no review '{key}' ({path} is missing)")
    with open(path) as f:
        return json.load(f)


def resume_cmd(setup):
    # the setup finished; the agent stages (review_stages.py) stopped or left some stage failed. `review run` runs them
    # all again: part 2 has no per-stage retry, and a later stage needs the earlier ones' output anyway.
    if setup.get("agent_stages"):
        return f"workboy review run {setup['key']}"
    return f"workboy review resume {setup['key']}"


def write_status(setup):
    """status.json in <data dir>/runs/ through runstatus, from a minimal state it accepts."""
    rp = setup.get("repo") or {}
    if not rp.get("common") or not setup.get("run_slug"):
        return None
    status = {"running": "running", "parked": "parked", "ready": "done", "failed": "parked", "reviewing": "running",
              "reviewed": "done", "reviewed-incomplete": "parked"}.get(setup["status"], "running")   # never done
    st = {"slug": setup["run_slug"], "common": rp["common"], "kind": "review", "status": status,
          "stage": setup.get("phase"), "created": setup.get("created_epoch"),
          "history": [{"cost": setup.get("cost_usd") or 0.0}],
          "vars": {"ticket_slug": f"review {setup['key']}: {(setup.get('pr') or {}).get('title', '')}"[:120]},
          "park_reason": setup.get("park_reason"), "park_kind": "engine_error" if setup["status"] == "failed" else "review",
          "resume_command": resume_cmd(setup) if setup["status"] in ("parked", "failed", "reviewed-incomplete") else None}
    return runstatus.write(st)


def set_phase(setup, phase, status="running"):
    setup["phase"], setup["status"] = phase, status
    save_setup(setup)
    write_status(setup)


# ---------------------------------------------------------------- worktree and merge

def fetch(main_dir, branches):
    specs = [f"+refs/heads/{b}:refs/remotes/origin/{b}" for b in branches]
    p = git(main_dir, "fetch", "--quiet", "origin", *specs)
    if p.returncode != 0:
        raise ReviewError(f"git fetch failed: {(p.stderr or '').strip()[-400:]}")


def rev(repo, ref):
    p = git(repo, "rev-parse", "--verify", "-q", f"{ref}^{{commit}}")
    return p.stdout.strip() if p.returncode == 0 else None


def create_worktree(profile, setup):
    """The profile's worktree (and for PMS its container and databases) on review/<slug> from origin/<feature>."""
    rp, wt = setup["repo"], setup["worktree"]
    common, slug = rp["common"], wt["run_slug"]
    if os.path.isfile(fm.run_json_path(common, slug)) and fm.load_run(common, slug).get("status") != "closed":
        raise ReviewError(f"a review worktree for '{setup['key']}' already exists (run {slug}). Resume it with "
                          f"`{resume_cmd(setup)}`, or remove it first: workboy worktree rm {slug} --delete-branch --repo {rp['path']}")
    rec = profile.provision(fm, slug, f"origin/{setup['feature_branch']}", wt["branch"], rp["path"])
    # a branch made from a remote-tracking branch tracks it by default: a review branch must have no upstream
    git(rp["path"], "branch", "--unset-upstream", wt["branch"])
    # the run's base is the target, so the profile's "changed files" (PHPStan, pint) mean what this PR changes
    rec["base"] = f"origin/{setup['pr']['target_branch']}"
    rec["review"] = setup["key"]
    fm.save_run(common, rec)
    wt["path"] = rec["path"]
    return rec


def upstream_of(repo, branch):
    p = git(repo, "rev-parse", "--abbrev-ref", f"{branch}@{{upstream}}")
    return p.stdout.strip() if p.returncode == 0 else None


def hold_skip_worktree(wt):
    """Files the profile patched in place and hid with skip-worktree (PMS: the tenant test database helper). They are
    put back to the committed version for the merge, so a merge touching them cannot fail. Returns {path: patched text}."""
    held = {}
    for line in git(wt, "ls-files", "-v").stdout.splitlines():
        if not line.startswith("S "):
            continue
        rel = line[2:]
        path = os.path.join(wt, rel)
        git(wt, "update-index", "--no-skip-worktree", rel)
        if os.path.isfile(path) and git(wt, "diff", "--quiet", "--", rel).returncode != 0:
            with open(path, errors="replace") as f:
                held[rel] = f.read()
            git(wt, "checkout", "--", rel)
    return held


def restore_skip_worktree(wt, held, profile, warnings, before):
    """Put the held patches back. `before` is HEAD before the merge: a file the merge did not change gets its patch back
    as it was; PMS's tenant test helper is patched again by the profile; anything else is a warning. On resume `before`
    is taken before the reset to the author's branch, so an author change to the file counts as a change too."""
    for rel, text in held.items():
        path = os.path.join(wt, rel)
        if git(wt, "diff", "--quiet", before, "HEAD", "--", rel).returncode == 0 or not os.path.isfile(path):
            with open(path, "w") as f:   # the merge did not change it: put the patch back as it was
                f.write(text)
            git(wt, "update-index", "--skip-worktree", rel)
        elif hasattr(profile, "ensure_tenant_test_db_support") and rel == getattr(profile, "TENANT_TEST_SUPPORT_FILE", None):
            # the author or the merge changed it: patch the new version, never put the old patched text back
            if profile.ensure_tenant_test_db_support(fm, wt) is False:
                warnings.append(f"{rel} changed and the worktree's patch no longer applies to the new version; "
                                "tests share the common tenant test database")
        else:
            warnings.append(f"{rel} was patched for this worktree and changed in the merge; the patch was not put back")


def conflicted_files(wt):
    return [l for l in git(wt, "diff", "--name-only", "--diff-filter=U").stdout.splitlines() if l]


def merge_target(wt, target, label):
    """Merge origin/<target> into the worktree. Returns ("up-to-date"|"clean", []) or ("conflict", files)."""
    if git(wt, "merge-base", "--is-ancestor", f"origin/{target}", "HEAD").returncode == 0:
        return "up-to-date", []
    p = git(wt, "merge", "--no-ff", "--no-edit", "-m", f"Merge origin/{target} into {label} (workboy review, local only)",
            f"origin/{target}")
    if p.returncode == 0:
        return "clean", []
    files = conflicted_files(wt)
    if not files:
        git(wt, "merge", "--abort")
        raise ReviewError(f"git merge of origin/{target} failed without conflicts: {(p.stderr or p.stdout).strip()[-400:]}")
    return "conflict", files


def ask_on_conflict(files):
    """The owner's choice for --on-conflict ask: park or haiku. No terminal means park."""
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        say("merge conflicts and no terminal to ask: parking")
        return "park"
    say("The merge of the target branch hit conflicts in:")
    for f in files:
        say(f"  - {f}")
    say("  park:  stop here and wait for the author to fix them (resume later)")
    say("  haiku: let Haiku resolve them, keeping both sides' changes (local only, never pushed)")
    try:
        ans = input("park or haiku? [park] ").strip().lower()
    except EOFError:
        ans = ""
    return "haiku" if ans in ("h", "haiku") else "park"


# ---- Haiku resolves conflicts

def conflict_regions(lines):
    """[(start, end)] 0-based line indexes of every conflict block (markers included) in a conflicted file."""
    regions, start = [], None
    for i, l in enumerate(lines):
        if l.startswith("<<<<<<<") and start is None:
            start = i
        elif l.startswith(">>>>>>>") and start is not None:
            regions.append((start, i))
            start = None
    return regions


def resolved_ranges(conflicted, resolved):
    """1-based [first, last] line ranges of the resolved file that came out of conflict blocks (what Haiku wrote)."""
    a, b = conflicted.splitlines(), resolved.splitlines()
    inside = [False] * len(a)
    for s, e in conflict_regions(a):
        for i in range(s, e + 1):
            inside[i] = True
    mark = [True] * len(b)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                mark[j1 + k] = inside[i1 + k]
    ranges, start = [], None
    for j, m in enumerate(mark + [False]):
        if m and start is None:
            start = j
        elif not m and start is not None:
            ranges.append([start + 1, j])
            start = None
    return ranges


def conflict_prompt(rel, text):
    return (f"You resolve one git merge conflict in the file `{rel}`. The branch under review is the `HEAD` side "
            "(ours); the target branch being merged in is the other side (theirs).\n\n"
            "Rules:\n- Keep the changes of BOTH sides. When both change the same lines, combine them so each side's intent "
            "survives; never drop one side to make it simple.\n- Change nothing outside the conflict blocks.\n"
            "- Leave no conflict markers (<<<<<<<, =======, >>>>>>>, |||||||).\n- Do not use any tools.\n\n"
            f"Answer with the whole resolved file and nothing else, between a line `{FILE_BEGIN}` and a line `{FILE_END}`.\n\n"
            f"The conflicted file:\n\n{FILE_BEGIN}\n{text}{'' if text.endswith(chr(10)) else chr(10)}{FILE_END}\n")


def extract_resolved(answer, original):
    """The file text between the markers in a model's answer, or None."""
    m = re.search(re.escape(FILE_BEGIN) + r"\n(.*?)\n?" + re.escape(FILE_END), answer or "", re.S)
    if not m:
        return None
    body = m.group(1)
    if original.endswith("\n") and not body.endswith("\n"):
        body += "\n"
    return body


def call_model(prompt, model, effort, step_dir, cwd):
    """One prompt to a model through workboy's Claude CLI code, with no tools. Returns {"text", "cost", "error"}.
    The tests replace this function."""
    import claude_adapter
    os.makedirs(step_dir, exist_ok=True)
    spec = {"budget_usd": CONFLICT_BUDGET_USD, "slim_start": True, "worker_hooks": False, "step_dir": step_dir,
            "worktree": cwd}
    res = claude_adapter.ClaudeAdapter().invoke(spec, conflict_cmd(spec, model, effort), prompt, CONFLICT_TIMEOUT_S)
    return {"text": res.get("text") or "", "cost": res.get("cost") or 0.0, "error": bool(res.get("error"))}


def conflict_cmd(spec, model, effort):
    """The Claude command for one conflicted file: no tools at all (`--tools ""`, as worktrees.ask_model). The file's
    text is in the prompt; a Read tool could open the worktree's .env, and the model's log is kept on disk."""
    import claude_adapter
    cmd = claude_adapter.build_cmd(spec, model, effort, [], ["Bash", "Edit", "Write", "Agent", "Task"], [],
                                   permission_mode="default")
    if "--tools" in cmd:   # slim start lists the always-on tools (Read, Grep, ...): drop them
        i = cmd.index("--tools")
        j = cmd.index("--disallowedTools", i)
        cmd[i:j] = []
    cmd = cmd[:cmd.index("--allowedTools")] if "--allowedTools" in cmd else cmd
    return cmd + ["--tools", ""]


def conflict_model():
    import claude_adapter
    return claude_adapter.resolve_model({"category": MERGE_CONFLICT_CATEGORY, "model": CONFLICT_MODEL})


def resolve_with_model(wt, files, steps_dir):
    """Resolve every conflicted file with Haiku and commit the merge locally. Returns (auto_resolved, cost, problem):
    problem is None on success, else why the merge was given up (the caller aborts it and parks)."""
    model, effort = conflict_model()
    done, cost = [], 0.0
    for rel in files:
        path = os.path.join(wt, rel)
        if not os.path.isfile(path):
            return done, cost, f"{rel}: deleted on one side and changed on the other (needs a person)"
        with open(path, "rb") as f:
            raw = f.read()
        if len(raw) > CONFLICT_MAX_BYTES or b"\0" in raw:
            return done, cost, f"{rel}: too big or binary for an automatic fix"
        text = raw.decode("utf-8", "replace")
        res = call_model(conflict_prompt(rel, text), model, effort, os.path.join(steps_dir, slugify(rel)), wt)
        cost += float(res.get("cost") or 0.0)
        new = extract_resolved(res.get("text"), text)
        if res.get("error") or new is None:
            return done, cost, f"{rel}: {model} gave no resolved file"
        if MARKER_RE.search(new):
            return done, cost, f"{rel}: {model} left conflict markers"
        with open(path, "w") as f:
            f.write(new)
        git_ok(wt, "add", "--", rel)
        done.append({"file": rel, "lines": resolved_ranges(text, new), "model": model})
    p = git(wt, "commit", "--no-edit", "--no-verify")
    if p.returncode != 0:
        return done, cost, f"the merge commit failed: {(p.stderr or p.stdout).strip()[-300:]}"
    return done, cost, None


# ---- parking

def write_park_note(setup, files):
    d = parked_dir()
    os.makedirs(d, exist_ok=True)
    path = park_note_path(setup)
    pr = setup["pr"]
    with open(path, "w") as f:
        f.write(f"# Parked: review {setup['key']} ({os.path.basename(setup['repo']['path'])})\n\n"
                f"- PR: {pr.get('id')} {pr.get('title')} ({pr.get('url')})\n"
                f"- Feature branch: {setup['feature_branch']}, target: {pr.get('target_branch')}\n"
                f"- Why: waiting for the author to fix the merge conflicts in {', '.join(files)}\n"
                f"- Worktree (kept): {setup['worktree']['path']}\n"
                f"- Resume once the author has pushed: {resume_cmd(setup)}\n")
    return path


def park(setup, files):
    setup["merge"] = {"result": "conflict-parked", "conflicted_files": files}
    setup["park_reason"] = f"waiting for the author to fix the merge conflicts in {', '.join(files)}"
    setup["park_note"] = write_park_note(setup, files)
    set_phase(setup, "merge", "parked")
    write_setup_md(setup)
    say(f"parked: {setup['park_reason']}")
    say(f"note: {setup['park_note']}")
    say(f"resume: {resume_cmd(setup)}")


# ---------------------------------------------------------------- changed files, kinds, rule files

glob_re, glob_match = rulemap.glob_re, rulemap.glob_match   # one glob syntax for kinds and rule lists


def kinds_of(path, table):
    kinds = [k for k, pats in table.items() if any(glob_match(p, path) for p in pats)]
    if "test" in kinds:
        return ["test"]
    return kinds or ["other"]


def review_config(main_dir, profile):
    """The kinds table, the rule keyword table and the rules index path, from the repo's settings file [review]
    (data/repos/<name>.toml or .workboy.toml), else the profile,
    else the defaults here."""
    cfg = fm.repo_config(main_dir) or {}
    rv = cfg.get("review") or {}
    return {"kinds": rv.get("kinds") or getattr(profile, "REVIEW_KINDS", None) or DEFAULT_KINDS,
            "rule_keywords": rv.get("rule_keywords") or getattr(profile, "REVIEW_RULE_KEYWORDS", None) or DEFAULT_RULE_KEYWORDS,
            "rules_index": rv.get("rules_index") or getattr(profile, "REVIEW_RULES_INDEX", None) or DEFAULT_RULES_INDEX,
            "source": repoconfig.label(cfg) if rv.get("kinds") else ("profile" if getattr(profile, "REVIEW_KINDS", None) else "defaults")}


def changed_files(wt, target_ref):
    """[{path, status, old_path, added, deleted}] of `git diff origin/<target>...HEAD`."""
    rng = f"{target_ref}...HEAD"
    files, order = {}, []
    for line in git_ok(wt, "diff", "--name-status", "-M", rng).splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        st = parts[0][:1]
        path, old = (parts[2], parts[1]) if st in ("R", "C") and len(parts) > 2 else (parts[1], None)
        files[path] = {"path": path, "status": st, "old_path": old, "added": 0, "deleted": 0}
        order.append(path)
    raw = git_ok(wt, "diff", "--numstat", "-z", "-M", rng)
    toks, i = raw.split("\0"), 0
    while i < len(toks):
        t = toks[i]
        if not t:
            i += 1
            continue
        a, d, rest = (t.split("\t", 2) + ["", ""])[:3]
        if rest:
            path, i = rest, i + 1
        else:   # rename: "a\td\t" then old\0new\0
            path, i = (toks[i + 2] if i + 2 < len(toks) else ""), i + 3
        if path in files:
            files[path]["added"] = int(a) if a.isdigit() else None
            files[path]["deleted"] = int(d) if d.isdigit() else None
    return [files[p] for p in order]


def parse_rules_index(text):
    """[{"file", "when"}] from a rules index: the markdown table whose header has a "Load when" column. The file is the
    link target (or a backticked/plain *.md) of the first cell. Returns ([], warning) when no such table is found."""
    rows, col, in_table = [], None, False
    for line in (text or "").splitlines():
        s = line.strip()
        if not s.startswith("|"):
            if col is not None and rows:
                break
            in_table, col = False, None
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if col is None:
            for i, c in enumerate(cells):
                if re.search(r"load\s+when", c, re.I):
                    col, in_table = i, True
            continue
        if not in_table or all(re.match(r"^:?-{2,}:?$", c) for c in cells if c):
            continue
        if col >= len(cells):
            continue
        m = (re.search(r"\]\(([^)\s]+\.md)\)", cells[0]) or re.search(r"`([^`]+\.md)`", cells[0])
             or re.search(r"([\w./-]+\.md)", cells[0]))
        if m:
            rows.append({"file": m.group(1), "when": cells[col]})
    if not rows:
        return [], "the rules index has no table with a \"Load when\" column; no rule files picked"
    return rows, None


def row_matches(when, f, kinds, keywords):
    """Does a rules index row ("Load when" text) apply to the changed file f (with its kinds)?"""
    path = f["path"]
    for tok in re.findall(r"`([^`]+)`", when):
        if ("/" in tok or "*" in tok) and not re.search(r"\s|::", tok) and glob_match(tok, path):
            return True
    plain = re.sub(r"`[^`]*`", " ", when).lower()
    if re.search(r"\balways\b|\bany code\b", plain):
        return True
    if "new class" in plain and f.get("status") == "A" and path.endswith(".php") \
            and not path.startswith(("tests/", "database/migrations/")):
        return True
    for k in kinds:
        for w in keywords.get(k, []):
            if re.search(r"\b" + re.escape(w.lower()), plain):
                return True
    return False


def pick_rule_files(wt, files, conf):
    """Adds "kinds" and "rule_files" to each changed file. Returns {"index", "warning", "files"}, plus "source" and
    "reasons" ({rule file: [why]}) when the repo has a rule list (rulemap.py); without one the rules index's "Load when"
    text is matched by kind keywords as before."""
    rl = rulemap.load(wt)
    if rl is not None:
        return pick_from_rule_list(wt, files, conf, rl)
    index_rel = conf["rules_index"]
    path = os.path.join(wt, index_rel)
    info = {"index": index_rel, "warning": None, "files": []}
    rows = []
    if not os.path.isfile(path):
        info["warning"] = f"no rules index at {index_rel}; no rule files picked"
    else:
        try:
            with open(path, errors="replace") as f:
                rows, info["warning"] = parse_rules_index(f.read())
        except OSError as e:
            info["warning"] = f"could not read {index_rel}: {e}; no rule files picked"
    base = os.path.dirname(index_rel)
    missing = set()
    for f in files:
        f["kinds"] = kinds_of(f["path"], conf["kinds"])
        f["rule_files"] = []
        if f["status"] == "D":
            continue
        for r in rows:
            rel = os.path.normpath(os.path.join(base, r["file"]))
            if row_matches(r["when"], f, f["kinds"], conf["rule_keywords"]) and rel not in f["rule_files"]:
                f["rule_files"].append(rel)
                if not os.path.isfile(os.path.join(wt, rel)):
                    missing.add(rel)
                if rel not in info["files"]:
                    info["files"].append(rel)
    if missing:
        info["warning"] = ((info["warning"] + "; ") if info["warning"] else "") + \
            "named in the index but missing: " + ", ".join(sorted(missing))
    return info


def pick_from_rule_list(wt, files, conf, rl):
    """pick_rule_files through the repo's rule list: every reason a rule file matched is kept."""
    for f in files:
        f["kinds"] = kinds_of(f["path"], conf["kinds"])
        f["rule_files"] = []
    live = [f for f in files if f["status"] != "D"]
    matches = rulemap.rules_for(wt, paths=[f["path"] for f in live],
                                added=[f["path"] for f in live if f["status"] == "A"],
                                read=rulemap.file_reader(wt), rule_list=rl)
    by_path = {f["path"]: f for f in live}
    for m in matches:
        for p in m["paths"]:
            if p in by_path:
                by_path[p]["rule_files"].append(m["file"])
    warns = list(rl["warnings"])
    missing = [m["file"] for m in matches if not os.path.isfile(os.path.join(wt, m["file"]))]
    if missing:
        warns.append("named in the rule list but missing: " + ", ".join(missing))
    return {"index": rl["source"], "source": "rule list", "warning": "; ".join(warns) or None,
            "files": [m["file"] for m in matches], "reasons": {m["file"]: m["reasons"] for m in matches}}


# ---------------------------------------------------------------- entry points (Laravel)

ENTRY_TYPES = (("app/Http/Controllers/", "controller"), ("app/Livewire/", "livewire"), ("app/Http/Livewire/", "livewire"),
               ("app/Jobs/", "job"), ("app/Listeners/", "listener"), ("app/Console/Commands/", "command"),
               ("routes/", "route"))
TRACE_KINDS = ("service", "model")


def entry_type(path):
    for prefix, t in ENTRY_TYPES:
        if path.startswith(prefix):
            return t
    return None


def class_name(path):
    return os.path.splitext(os.path.basename(path))[0]


def added_lines(wt, target_ref, path):
    """[(line number, text)] of the lines this PR adds to a file."""
    out, n = [], 0
    for line in git(wt, "diff", "-U0", f"{target_ref}...HEAD", "--", path).stdout.splitlines():
        m = re.match(r"^@@ -\S+ \+(\d+)", line)
        if m:
            n = int(m.group(1))
        elif line.startswith("+") and not line.startswith("+++"):
            out.append((n, line[1:].strip()))
            n += 1
    return out


def grep_files(wt, word, roots=("app", "routes", "resources/views")):
    roots = [r for r in roots if os.path.exists(os.path.join(wt, r))]
    if not roots or not re.match(r"^\w+$", word):
        return []
    p = git(wt, "grep", "-l", "-w", "-F", word, "--", *roots)
    return [l for l in p.stdout.splitlines() if l]


def routes_using(wt, controller):
    if not os.path.isdir(os.path.join(wt, "routes")):
        return []
    p = git(wt, "grep", "-n", "-w", "-F", controller, "--", "routes")
    out = []
    for l in p.stdout.splitlines()[:20]:
        file, line, text = (l.split(":", 2) + ["", ""])[:3]
        out.append({"file": file, "line": int(line) if line.isdigit() else None, "text": text.strip()[:200]})
    return out


def trace_callers(wt, start, depth=CALLER_DEPTH, limit=CALLER_LIMIT):
    """Entry points reached from a changed class by grepping callers up to `depth` levels. ([reached], truncated)"""
    reached, seen, frontier, truncated = [], {start}, [(start, [start])], False
    for _ in range(depth):
        nxt = []
        for path, chain in frontier:
            for caller in grep_files(wt, class_name(path)):
                if caller in seen or caller.startswith("tests/"):
                    continue
                if len(seen) >= limit:
                    truncated = True
                    break
                seen.add(caller)
                t = entry_type(caller)
                if t:
                    item = {"type": t, "file": caller, "via": chain[1:]}
                    if t == "controller":
                        item["routes"] = routes_using(wt, class_name(caller))
                    reached.append(item)
                elif caller.startswith("app/") and caller.endswith(".php"):
                    nxt.append((caller, chain + [caller]))
        frontier = nxt
        if not frontier:
            break
    return reached, truncated


def entry_points(wt, target_ref, files):
    """Routes, Livewire components, jobs, listeners, commands and schedules the change touches or reaches."""
    if not os.path.isfile(os.path.join(wt, "artisan")):
        return {"laravel": False, "note": "not a Laravel repo (no artisan file); skipped", "direct": [], "reached": []}
    direct, reached = [], []
    for f in files:
        path = f["path"]
        if f["status"] == "D" or not path.endswith(".php"):
            continue
        if path.startswith("routes/") or path == "app/Console/Kernel.php":
            for n, text in added_lines(wt, target_ref, path):
                if re.search(r"Schedule::|->schedule\(|\$schedule->", text) or (
                        path in ("routes/console.php", "app/Console/Kernel.php") and re.search(r"->(daily|hourly|everyMinute|cron|weekly|monthly|at)\(", text)):
                    direct.append({"type": "schedule", "file": path, "line": n, "text": text[:200]})
                elif path.startswith("routes/") and re.search(r"Route::|->(get|post|put|patch|delete|resource|group|name)\(", text):
                    direct.append({"type": "route", "file": path, "line": n, "text": text[:200]})
            continue
        t = entry_type(path)
        if t:
            item = {"type": t, "file": path, "change": f["status"]}
            if t == "controller":
                item["routes"] = routes_using(wt, class_name(path))
            direct.append(item)
        if t is None and (any(k in f.get("kinds", []) for k in TRACE_KINDS) or "/DTO" in path):
            got, truncated = trace_callers(wt, path)
            reached.append({"from": path, "reached": got, "truncated": truncated, "depth": CALLER_DEPTH})
    return {"laravel": True, "direct": direct, "reached": reached}


# ---------------------------------------------------------------- environment, graph, checks

def env_safety_problems(rec, main_env_text, wt_env_testing_text, other_recs, protected=(), prefix=""):
    """Problems with a worktree's own test database. Pure; [] means it is safe to run tests there.
    - the run record names a test database that starts with the profile's prefix and is not protected;
    - the worktree's .env.testing points at exactly that database;
    - no database named in the main clone's .env is that database;
    - no other open run records the same test database."""
    problems = []
    test_db = (rec.get("databases") or {}).get("test")
    if not test_db:
        return ["the worktree has no test database of its own recorded"]
    if prefix and not test_db.startswith(prefix):
        problems.append(f"test database {test_db} does not start with {prefix}")
    if test_db in protected:
        problems.append(f"test database {test_db} is a protected database")
    got = fm.env_get(wt_env_testing_text or "", "DB_DATABASE")
    if got != test_db:
        problems.append(f"the worktree's .env.testing sets DB_DATABASE={got}, expected {test_db}")
    main_dbs = {v for _, v in fm.foreign_databases(main_env_text or "", set())}
    if not main_env_text:
        problems.append("the main clone's .env could not be read, so its database cannot be ruled out")
    elif test_db in main_dbs:
        problems.append(f"test database {test_db} is a database the main clone's .env or .env.testing uses")
    for r in other_recs:
        if r.get("slug") != rec.get("slug") and r.get("status") != "closed" and \
                test_db in (r.get("databases") or {}).values():
            problems.append(f"test database {test_db} is also used by run {r.get('slug')}")
    return problems


def _read(path):
    try:
        with open(path, errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def main_env_text(main_dir):
    """The main clone's .env and .env.testing joined, or "" when .env itself is missing, unreadable or empty (for example
    owned by root after a Sail run): .env.testing alone must not hide that .env's database could not be ruled out."""
    if not _read(os.path.join(main_dir, ".env")).strip():
        return ""
    return "\n".join(_read(os.path.join(main_dir, n)) for n in (".env", ".env.testing")).strip()


def environment(profile, rec):
    """Confirm the per-worktree environment. Profiles without containers skip; PMS must prove its own test database."""
    if not rec.get("container") and not rec.get("databases"):
        return {"status": "skipped", "note": f"profile {rec.get('profile')} has no containers or databases"}
    main_dir, common = rec["repo"], rec["git_common_dir"]
    main_env = main_env_text(main_dir)
    problems = env_safety_problems(rec, main_env, _read(os.path.join(rec["path"], ".env.testing")),
                                   fm.all_runs(common), getattr(profile, "PROTECTED_DATABASES", ()),
                                   getattr(profile, "DB_PREFIX", ""))
    if problems:
        raise ReviewError("the review's test database could not be confirmed safe; stopping before anything runs:\n  - "
                          + "\n  - ".join(problems))
    ok, text = profile.check(fm, rec)
    if not ok:
        raise ReviewError(f"the worktree's database check failed; stopping:\n{text}")
    return {"status": "ready", "container": rec.get("container"), "compose_file": rec.get("compose_file"),
            "databases": rec.get("databases"), "test_database": rec["databases"]["test"], "check": text[-1500:]}


def refresh_graph(wt, main_dir):
    """graphify for the worktree: copy the main clone's graph and update it, or build one. Skipped when not installed."""
    exe = shutil.which("graphify")
    if not exe:
        return {"status": "skipped", "note": "graphify is not installed"}
    common = git(wt, "rev-parse", "--path-format=absolute", "--git-common-dir").stdout.strip()
    excl = os.path.join(common, "info", "exclude")
    if git(wt, "check-ignore", "-q", "graphify-out").returncode != 0:
        os.makedirs(os.path.dirname(excl), exist_ok=True)
        with open(excl, "a") as f:
            f.write("graphify-out/\n")
    out = os.path.join(wt, "graphify-out")
    src = os.path.join(main_dir, "graphify-out")
    t0 = time.time()
    if not os.path.isfile(os.path.join(out, "graph.json")) and os.path.isfile(os.path.join(src, "graph.json")):
        shutil.copytree(src, out, dirs_exist_ok=True)
    if os.path.isfile(os.path.join(out, "graph.json")):
        p, how = run([exe, "update", wt], timeout=GRAPHIFY_TIMEOUT_S), "update"
    else:
        p, how = run([exe, "extract", ".", "--code-only"], cwd=wt, timeout=GRAPHIFY_TIMEOUT_S), "extract"
    if p.returncode != 0 or not os.path.isfile(os.path.join(out, "graph.json")):
        return {"status": "failed", "note": f"graphify {how} failed; rerun by hand: cd {wt} && graphify update .",
                "output": (p.stderr or p.stdout or "").strip()[-400:]}
    return {"status": "updated", "how": how, "graph": os.path.join(out, "graph.json"), "seconds": round(time.time() - t0, 1)}


def check_plan(profile, rec, files):
    """[(name, args)] of the checks for the changed areas, by profile."""
    changed = [f["path"] for f in files if f["status"] != "D"]
    if getattr(profile, "NAME", "") == "pms":
        php = [p for p in changed if p.endswith(".php") and p.startswith(getattr(profile, "PHPSTAN_ROOTS", ("app/",)))]
        tests = [p for p in changed if p.startswith("tests/") and p.endswith("Test.php") and not p.startswith("tests/e2e/")]
        plan = [("pint", ["--test"])]
        if php:
            plan.append(("phpstan", php))
        if tests:
            plan.append(("test", tests))
        return plan
    cfg = fm.repo_config(rec["repo"]) or {}
    return [(n, []) for n in ("style", "lint", "check", "checks", "static", "test") if n in (cfg.get("tools") or {})]


def run_checks(profile, rec, files, folder):
    plan = check_plan(profile, rec, files)
    if not plan:
        return {"status": "none", "note": f"profile {getattr(profile, 'NAME', '?')} defines no checks for a review"}
    os.makedirs(os.path.join(folder, "checks"), exist_ok=True)
    results = []
    for name, args in plan:
        log = os.path.join(folder, "checks", f"{name}.log")
        argv = [sys.executable, os.path.join(fm.HERE, "workboy.py"), "--profile", profile.NAME, "tool", name, rec["slug"],
                "--repo", rec["repo"], "--", *args]
        say(f"  check {name} ...")
        with open(log, "w") as f:
            try:
                rc = subprocess.run(argv, stdout=f, stderr=subprocess.STDOUT, timeout=CHECK_TIMEOUT_S).returncode
            except subprocess.TimeoutExpired:
                rc = 124
        results.append({"name": name, "args": args, "exit_code": rc, "passed": rc == 0, "log": log})
    return {"status": "ran", "results": results}


# ---------------------------------------------------------------- SETUP.md

def write_setup_md(setup):
    pr, m = setup.get("pr") or {}, setup.get("merge") or {}
    L = [f"# Review setup: {setup['key']}", "",
         f"PR {pr.get('id')}: {pr.get('title')} ({pr.get('url')})",
         f"Feature branch `{setup['feature_branch']}` into `{pr.get('target_branch')}`. Status: **{setup['status']}**"
         + (f" ({setup.get('park_reason')})" if setup.get("park_reason") else "") + ".", ""]
    wis = setup.get("work_items") or []
    L.append("## Work items")
    L += [f"- {w['id']} ({w.get('type') or 'item'}): {w.get('title')}" for w in wis] or ["- none linked"]
    th = [t for t in setup.get("threads") or [] if not t.get("system")]
    open_n = sum(1 for t in th if t.get("status") in ("active", "pending"))
    L += ["", f"## Comment threads", f"{len(th)} threads from people ({open_n} still open)." if th else "No comment threads."]
    L += ["", "## Worktree", f"- Path: {(setup.get('worktree') or {}).get('path')}",
          f"- Local branch `{(setup.get('worktree') or {}).get('branch')}`, no upstream (it never pushes)."]
    if m:
        what = {"up-to-date": "already had the latest target; nothing merged",
                "clean": "the latest target merged in without conflicts",
                "auto-resolved": "the latest target merged in; Haiku resolved conflicts (listed below)",
                "conflict-parked": "merge conflicts; parked until the author fixes them"}.get(m.get("result"), m.get("result"))
        L.append(f"- Merge: {what}.")
    for a in setup.get("auto_resolved") or []:
        L.append(f"  - {a['file']} lines {', '.join(f'{x}-{y}' for x, y in a['lines']) or '(none)'}: a finding here may "
                 "come from the automatic conflict fix, not the author")
    env = setup.get("environment") or {}
    if env:
        L.append(f"- Environment: {env.get('status')}" + (f", test database `{env['test_database']}`" if env.get("test_database")
                                                         else (f" ({env.get('note')})" if env.get("note") else "")))
    g = setup.get("graph") or {}
    if g:
        L.append(f"- Code graph: {g.get('status')}" + (f" ({g.get('note')})" if g.get("note") else ""))
    files = setup.get("changed_files")
    if files is not None:
        added = sum(f.get("added") or 0 for f in files)
        deleted = sum(f.get("deleted") or 0 for f in files)
        L += ["", "## Changed files", f"{len(files)} files, +{added} -{deleted} lines."]
        counts = {}
        for f in files:
            for k in f.get("kinds") or []:
                counts[k] = counts.get(k, 0) + 1
        if counts:
            L.append("By kind: " + ", ".join(f"{k} {n}" for k, n in sorted(counts.items(), key=lambda x: -x[1])) + ".")
        rf = setup.get("rules") or {}
        if rf.get("reasons"):
            L.append(f"Rule files picked (from the rule list in {rf.get('index')}):")
            L += rulemap.brief_lines([{"file": x, "reasons": rf["reasons"].get(x) or []} for x in rf["files"]])
        elif rf.get("files"):
            L.append("Rule files picked: " + ", ".join(f"`{x}`" for x in rf["files"]) + ".")
        if rf.get("warning"):
            L.append(f"Rules note: {rf['warning']}.")
    ep = setup.get("entry_points") or {}
    if ep.get("laravel"):
        reached = sum(len(r["reached"]) for r in ep.get("reached") or [])
        L += ["", "## Entry points", f"{len(ep.get('direct') or [])} changed directly (routes, screens, jobs, commands, "
              f"schedules), {reached} reached through callers of changed services and models."]
    ck = setup.get("checks") or {}
    if ck:
        L += ["", "## Checks"]
        if ck.get("status") == "ran":
            L += [f"- {r['name']}: {'passed' if r['passed'] else 'FAILED'} ({r['log']})" for r in ck["results"]]
        else:
            L.append(ck.get("note") or ck.get("status"))
    for w in setup.get("warnings") or []:
        L.append(f"\nWarning: {w}")
    L += ["", f"Everything above, in full: `setup.json` in this folder. Next: the agent stages (change map, planner, "
              "reviewers), not built yet."]
    with open(os.path.join(review_dir(setup["key"]), "SETUP.md"), "w") as f:
        f.write("\n".join(L) + "\n")


# ---------------------------------------------------------------- the commands

def read_spec(value):
    if not value:
        return None
    path = os.path.expanduser(value)
    if os.path.isfile(path):
        with open(path, errors="replace") as f:
            return {"source": os.path.abspath(path), "text": f.read()}
    return {"source": "text", "text": value}


def gather(args):
    """Steps 1 and 2: the PR and where the review goes. Creates nothing."""
    main_dir, common = fm.resolve_repo(args.repo)
    loc = pr_location(args.pr, main_dir)
    pr, work, threads = read_pr(loc)
    feature = args.branch
    if pr.get("source_branch") and pr["source_branch"] != feature:
        say(f"note: the PR's source branch is {pr['source_branch']}; reviewing {feature} as given")
    key = review_key(work, feature)
    return main_dir, common, loc, pr, work, threads, key


def print_dry_run(main_dir, profile, loc, pr, work, threads, key, args):
    slug = run_slug(key)
    branch = BRANCH_PREFIX + slugify(args.branch)
    people = [t for t in threads if not t.get("system")]
    say(f"PR {pr['id']} ({pr['host']}): {pr['title']}")
    say(f"  {pr.get('url')}")
    say(f"  source {pr.get('source_branch')} -> target {pr.get('target_branch')}; author {pr.get('author')}; status {pr.get('status')}")
    say(f"  work items: " + (", ".join(f"{w['id']} {w['title']}" for w in work) or "none linked"))
    say(f"  comment threads: {len(people)} from people, {len(threads) - len(people)} system")
    say(f"review key: {key}  (folder {review_dir(key)})")
    say(f"repo: {main_dir}  (profile {profile.NAME})")
    say("would:")
    say(f"  1. git fetch origin {args.branch} {pr.get('target_branch')}")
    say(f"  2. create the worktree of run {slug} on local branch {branch} from origin/{args.branch}, no upstream"
        + ("; for PMS also its own php container and databases (test database rx_run_" + slug.replace('-', '_') + "_test)"
           if profile.NAME == "pms" else ""))
    say(f"  3. merge origin/{pr.get('target_branch')} into it; on conflict: {args.on_conflict}")
    say("  4. confirm the environment, refresh the code graph, sort the changed files, pick rule files, list entry points")
    say(f"  5. checks: {'run' if args.checks else CHECKS_SKIPPED}")
    say(f"  6. write {setup_path(key)} and SETUP.md")
    say("dry run: nothing was created")


def new_setup(main_dir, common, profile, loc, pr, work, threads, key, args):
    return {"version": SETUP_VERSION, "key": key, "status": "running", "phase": "read-pr", "created": now_iso(),
            "created_epoch": time.time(), "updated": None, "on_conflict": args.on_conflict, "checks_requested": bool(args.checks),
            "pr_ref": args.pr, "pr": pr, "feature_branch": args.branch, "spec": read_spec(args.spec),
            "work_items": work, "threads": threads,
            "repo": {"path": main_dir, "common": common, "profile": profile.NAME},
            "run_slug": run_slug(key),
            "worktree": {"run_slug": run_slug(key), "branch": BRANCH_PREFIX + slugify(args.branch), "path": None,
                         "upstream": None},
            "shas": {}, "merge": None, "auto_resolved": [], "environment": None, "graph": None, "changed_files": None,
            "rules": None, "entry_points": None, "checks": None, "warnings": [], "park_reason": None, "park_note": None,
            "cost_usd": 0.0}


def continue_from_merge(setup, profile, on_conflict, reset_to=None):
    """Steps 4 to 10 on an existing worktree. Returns 0 when ready, 3 when parked. `reset_to` (resume): the review
    branch first moves to that ref, the feature branch as the author has pushed it now (local only)."""
    rp, wt = setup["repo"], setup["worktree"]
    main_dir, path, target = rp["path"], wt["path"], setup["pr"]["target_branch"]
    rec = fm.load_run(rp["common"], wt["run_slug"])
    set_phase(setup, "merge")
    # `before` is taken before the reset: a file the author changed since the last run is then seen as changed, and
    # its held patch is not put back over the author's new version
    before = rev(path, "HEAD")
    held = hold_skip_worktree(path)
    try:
        if reset_to:
            git_ok(path, "reset", "--hard", "--quiet", reset_to)
        result, files = merge_target(path, target, wt["branch"])
        if result == "conflict":
            choice = ask_on_conflict(files) if on_conflict == "ask" else on_conflict
            if choice == "haiku":
                say(f"merge conflicts in {len(files)} file(s); asking Haiku to resolve them")
                done, cost, problem = resolve_with_model(path, files, os.path.join(review_dir(setup["key"]), "conflicts"))
                setup["cost_usd"] = round(setup.get("cost_usd", 0.0) + cost, 4)
                if problem:
                    git(path, "merge", "--abort")
                    setup["warnings"].append(f"Haiku could not resolve the conflicts ({problem}); parked instead")
                    park(setup, files)
                    return 3
                setup["auto_resolved"] = done
                result = "auto-resolved"
            else:
                git(path, "merge", "--abort")
                park(setup, files)
                return 3
    finally:
        restore_skip_worktree(path, held, profile, setup["warnings"], before or rev(path, "HEAD"))
    target_ref = f"origin/{target}"
    setup["merge"] = {"result": result, "conflicted_files": files, "target_ref": target_ref}
    setup["shas"] = {"target": rev(path, target_ref), "feature": rev(path, f"origin/{setup['feature_branch']}"),
                     "head": rev(path, "HEAD"), "merge_base": git(path, "merge-base", target_ref, "HEAD").stdout.strip()}
    setup["park_reason"] = None
    if setup.get("park_note") and os.path.isfile(setup["park_note"]):
        os.remove(setup["park_note"])
    setup["park_note"] = None
    save_setup(setup)
    say(f"merge: {result}")

    set_phase(setup, "environment")
    setup["environment"] = environment(profile, rec)
    say(f"environment: {setup['environment']['status']}")

    set_phase(setup, "graph")
    setup["graph"] = refresh_graph(path, main_dir)
    say(f"code graph: {setup['graph']['status']}" + (f" ({setup['graph'].get('note')})" if setup["graph"].get("note") else ""))

    set_phase(setup, "changed-files")
    files = changed_files(path, target_ref)
    conf = review_config(main_dir, profile)
    setup["rules"] = pick_rule_files(path, files, conf)
    setup["rules"]["kinds_from"] = conf["source"]
    setup["changed_files"] = files
    if setup["rules"]["warning"]:
        setup["warnings"].append(setup["rules"]["warning"])
        say(f"warning: {setup['rules']['warning']}")
    say(f"changed files: {len(files)}")

    set_phase(setup, "entry-points")
    setup["entry_points"] = entry_points(path, target_ref, files)

    set_phase(setup, "checks")
    if setup.get("checks_requested"):
        setup["checks"] = run_checks(profile, rec, files, review_dir(setup["key"]))
    else:
        setup["checks"] = {"status": "skipped", "note": CHECKS_SKIPPED}

    setup["phase"] = "setup"
    set_phase(setup, "setup", "ready")
    write_setup_md(setup)
    say(f"ready: {setup_path(setup['key'])}")
    say(f"summary: {os.path.join(review_dir(setup['key']), 'SETUP.md')}")
    return 0


def fail(setup, e):
    setup["park_reason"] = str(e)[:500]
    try:
        set_phase(setup, setup.get("phase") or "setup", "failed")
        write_setup_md(setup)
    except Exception:
        pass


def cmd_start(args, profile):
    if args.on_conflict not in ON_CONFLICT:
        raise ReviewError(f"--on-conflict must be one of {', '.join(ON_CONFLICT)}")
    main_dir, common, loc, pr, work, threads, key = gather(args)
    if not pr.get("target_branch"):
        raise ReviewError("the PR has no target branch")
    if args.dry_run:
        print_dry_run(main_dir, profile, loc, pr, work, threads, key, args)
        return 0
    if os.path.isfile(setup_path(key)):
        old = load_setup(key)
        if old.get("status") in ("parked", "running") and old.get("run_slug"):
            raise ReviewError(f"review {key} is already set up ({old['status']}); resume it with `{resume_cmd(old)}`")
    os.makedirs(review_dir(key), exist_ok=True)
    setup = new_setup(main_dir, common, profile, loc, pr, work, threads, key, args)
    if setup["spec"]:
        with open(os.path.join(review_dir(key), "spec.md"), "w") as f:
            f.write(setup["spec"]["text"])
    set_phase(setup, "worktree")
    try:
        say(f"fetching {args.branch} and {pr['target_branch']}")
        fetch(main_dir, [args.branch, pr["target_branch"]])
        if not rev(main_dir, f"origin/{args.branch}"):
            raise ReviewError(f"origin has no branch {args.branch}")
        create_worktree(profile, setup)
        setup["worktree"]["upstream"] = upstream_of(main_dir, setup["worktree"]["branch"])
        if setup["worktree"]["upstream"]:
            raise ReviewError(f"{setup['worktree']['branch']} still tracks {setup['worktree']['upstream']}; stopping")
        save_setup(setup)
        say(f"worktree: {setup['worktree']['path']} on {setup['worktree']['branch']} (no upstream)")
        rc = continue_from_merge(setup, profile, args.on_conflict)
    except fm.WorkboyError as e:
        fail(setup, e)
        raise
    return then_agents(setup, rc, args)


def cmd_resume(args, profile):
    setup = load_setup(args.key)
    if setup.get("status") == "ready":
        say(f"review {args.key} is already set up: {setup_path(args.key)}")
        return 0
    rp = setup["repo"]
    profile = fm.load_profile(rp["profile"])
    rec = fm.load_run(rp["common"], setup["worktree"]["run_slug"])
    if rec.get("status") == "closed" or not setup["worktree"].get("path") or not os.path.isdir(setup["worktree"]["path"]):
        raise ReviewError(f"review {args.key} has no worktree to resume; start it again with `workboy review start`")
    try:
        loc = pr_location(setup["pr_ref"], rp["path"])
        pr, work, threads = read_pr(loc)
        setup.update(pr=pr, work_items=work, threads=threads)
        say(f"fetching {setup['feature_branch']} and {pr['target_branch']}")
        fetch(rp["path"], [setup["feature_branch"], pr["target_branch"]])
        path = setup["worktree"]["path"]
        if git(path, "status", "--porcelain", "--untracked-files=no").stdout.strip():
            raise ReviewError(f"the review worktree {path} has uncommitted changes; clean it before resuming")
        setup["agent_stages"] = False   # back in the setup until it finishes again
        rec["base"] = f"origin/{pr['target_branch']}"
        fm.save_run(rp["common"], rec)
        on_conflict = getattr(args, "on_conflict", None) or setup.get("on_conflict") or "ask"
        # the author's new commits: the review branch moves to the feature branch again (local only, nothing pushed)
        rc = continue_from_merge(setup, profile, on_conflict, reset_to=f"origin/{setup['feature_branch']}")
    except fm.WorkboyError as e:
        fail(setup, e)
        raise
    return then_agents(setup, rc, args)


def then_agents(setup, rc, args):
    """After a finished setup, `start` and `resume` go on into the agent stages unless --setup-only."""
    if rc != 0 or getattr(args, "setup_only", False):
        if rc == 0:
            say(f"setup only; run the review with: workboy review run {setup['key']}")
        return rc
    import review_stages
    return review_stages.run_stages(setup)


def add_parser(sub):
    """`workboy review start|resume|run|verdicts|post`, registered by workboy.build_parser."""
    rv = sub.add_parser("review", help="set up a PR review in a fresh worktree").add_subparsers(dest="cmd", required=True)
    s = rv.add_parser("start", help="read the PR, make the worktree, merge the target, sort the changed files")
    s.add_argument("branch", help="the feature branch to review (may differ from the PR's source branch)")
    s.add_argument("pr", help="PR number or link (Azure DevOps or GitHub)")
    s.add_argument("--spec", help="the story or feature description: a file, or the text itself")
    s.add_argument("--checks", action="store_true", help="run style, static analysis and tests (off: CI runs them)")
    s.add_argument("--on-conflict", choices=ON_CONFLICT, default="ask")
    s.add_argument("--repo")
    s.add_argument("--dry-run", action="store_true", help="read the PR and print what would happen; create nothing")
    s.add_argument("--setup-only", action="store_true", help="stop after the setup; run the agents later with `review run`")
    s.set_defaults(fn=lambda a, p: cmd_start(a, p))
    r = rv.add_parser("resume", help="fetch again and carry on from the merge")
    r.add_argument("key")
    r.add_argument("--on-conflict", choices=ON_CONFLICT, default=None)
    r.add_argument("--repo")
    r.add_argument("--setup-only", action="store_true", help="stop after the setup")
    r.set_defaults(fn=lambda a, p: cmd_resume(a, p))
    import review_stages
    n = rv.add_parser("run", help="(re)run the agent stages on a finished setup: change map, reviewers, deep check, "
                      "then CHANGES.md, REVIEW-<date>.md and RECORD.md")
    n.add_argument("key")
    n.add_argument("--repo")
    n.add_argument("--reparse", action="store_true",
                   help="call no model: read every stage's answer back from its saved log in steps/, then rebuild "
                        "CHANGES.md, REVIEW-<date>.md and RECORD.md")
    n.set_defaults(fn=lambda a, p: review_stages.cmd_run(a, p))
    import review_post
    review_post.add_parsers(rv)   # `review verdicts` and `review post`
    return rv

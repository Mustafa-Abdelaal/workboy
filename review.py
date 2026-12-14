"""`workboy review`, part 1: everything the script does before any agent reads code.

    workboy review start <feature branch> <PR id or link> [--spec <file or text>] [--checks]
                         [--target B] [--pivot B] [--main B] [--on-conflict auto|ask|park|haiku] [--repo <path>] [--dry-run]
    workboy review resume <key>

Steps (the plan's "What the script does"): read the PR and its work items and comment threads (Azure DevOps through
the `az` CLI, GitHub through `gh`); pick the review key (work item id, else the branch slug); create a worktree of the
feature branch on a local branch `review/<slug>` with no upstream; merge the latest `origin/<target>` (the branch the PR
goes into; `origin/<main>` when the PR has no target on origin) into it, as the PR itself would (a conflict is resolved
by a script keeping both sides, or parks, asks or goes to Haiku); the diff is against that same branch, and merge noise
(files that only came in through merges of development or staging) is filtered out, see own_files and
apply_noise_filter; an optional pivot branch is only checked by branchcheck.py; confirm the per-worktree environment and its own test database; refresh the
code graph; sort the changed files into kinds and pick rule files; list the entry points the change reaches; run the
checks only with --checks. Everything lands in `<data dir>/reviews/<key>/setup.json` (for the agent stages built later)
and a plain `SETUP.md` for the owner. Status goes to `<data dir>/runs/` with kind "review".

The review worktree never pushes: its branch has no upstream and nothing here runs `git push`.
"""

import argparse
import datetime
import difflib
import fnmatch
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlparse

import branchcheck
import repoconfig
import rulemap
import activity
import runstatus
import workboy as fm

SETUP_VERSION = 1
RUN_PREFIX = "rv-"                 # run slug of a review: rv-<key>, inside workboy's 24-character slug limit
BRANCH_PREFIX = "review/"
ON_CONFLICT = ("auto", "ask", "park", "haiku")
DEFAULT_ON_CONFLICT = "auto"
MAX_REVIEW_FILES = 400             # a review never goes on with more files than this, whatever the diff says
NOISE_RATIO = 3                    # the diff is merge noise when it holds more than this many times the branch's own files...
NOISE_MIN_FILES = 150              # ...and more than this many files
# kinds in the order they are kept when a review still has too many files (most risky first)
RISK_ORDER = ("money", "auth", "migration", "api", "livewire", "job", "model", "service", "config", "view", "other", "test")
GENERATED_GLOBS = ("*.min.js", "*.min.css", "*.map", "public/vendor/*", "public/build/*", "graphify-out/*",
                   "storage/*", "bootstrap/cache/*", "*.snap")   # generated files: the review branch's version is taken
MERGE_CONFLICT_CATEGORY = "merge-conflict"
CONFLICT_MODEL = "haiku"           # overrides the category's own model for this job
CONFLICT_BUDGET_USD = 0.5
CONFLICT_TIMEOUT_S = 600
CONFLICT_MAX_BYTES = 200_000       # bigger conflicted text files are resolved block by block, not sent whole
CONFLICT_MAX_BLOCKS = 25           # a bigger file with more conflict blocks than this stops the automatic fix
CONFLICT_CONTEXT_LINES = 40        # lines of context sent before and after each block
LOCK_FILES = ("composer.lock", "package-lock.json", "yarn.lock", "pnpm-lock.yaml")   # never sent to a model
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
    activity.log(None, "note", msg)


def now_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def run(argv, cwd=None, timeout=None, input=None):
    """A command's CompletedProcess (never raises on a non-zero exit). A missing program is exit 127."""
    t0 = time.time()
    try:
        p = subprocess.run(argv, cwd=cwd, text=True, capture_output=True, timeout=timeout, input=input)
    except FileNotFoundError:
        p = subprocess.CompletedProcess(argv, 127, "", f"{argv[0]}: not installed")
    except subprocess.TimeoutExpired:
        p = subprocess.CompletedProcess(argv, 124, "", f"{argv[0]}: timed out after {timeout}s")
    activity.log_cmd(None, argv, cwd, p.returncode, time.time() - t0, out=p.stdout or "", err=p.stderr or "")
    return p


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


def review_branch_for(feature, current=None):
    """The review branch workboy derives: review/<slug of the feature branch>, or the -2, -3, ... variant already
    chosen (free_review_branch). Any other name (from a hand-edited or AI-repaired file) gives the base name."""
    base = BRANCH_PREFIX + slugify(feature)
    if isinstance(current, str) and re.fullmatch(re.escape(base) + r"(-\d{1,2})?", current):
        return current
    return base


def review_worktree_path(profile, main_dir, slug):
    """The worktree folder workboy derives for a run: the profile's own place (PMS: /home/mustafa/Projects/pms-run-<slug>),
    else the sibling folder <main checkout>-run-<slug> (the scratch and scripts profiles)."""
    if hasattr(profile, "worktree_path"):
        return profile.worktree_path(slug)
    main_dir = os.path.normpath(main_dir)
    return os.path.join(os.path.dirname(main_dir), f"{os.path.basename(main_dir)}-run-{slug}")


def unsafe_review_path(profile, main_dir, path):
    """Why a repair must never clean or remove `path`, or None when it is a workboy run worktree folder: not the main
    checkout, and inside the profile's folder for run worktrees with the run-folder name start."""
    if not path:
        return "it has no path"
    real = os.path.realpath(path)
    if main_dir and real == os.path.realpath(main_dir):
        return f"{path} is the main checkout"
    sample = review_worktree_path(profile, main_dir, "x")
    parent, start = os.path.realpath(os.path.dirname(sample)), os.path.basename(sample)[:-1]
    if os.path.dirname(real) != parent or not os.path.basename(real).startswith(start) or os.path.basename(real) == start:
        return f"{path} is not a workboy run worktree (those are folders named {start}<run name> in {parent})"
    return None


def save_setup(setup):
    setup["updated"] = now_iso()
    path = setup_path(setup["key"])
    runstatus.write_atomic(path, setup)
    return path


# keys an older workboy may not have written; a setup.json without them gets these values when it is read
SETUP_DEFAULTS = {"version": SETUP_VERSION, "status": "parked", "phase": None, "created": None, "created_epoch": None,
                  "updated": None, "on_conflict": DEFAULT_ON_CONFLICT, "checks_requested": False, "target_override": None,
                  "pivot_override": None, "main_override": None, "branches": None, "branch_checks": None, "spec": None,
                  "focus": None,
                  "work_items": [], "threads": [], "shas": {}, "merge": None, "auto_resolved": [], "noise": None, "environment": None,
                  "graph": None, "changed_files": None, "rules": None, "entry_points": None, "checks": None,
                  "warnings": [], "park_reason": None, "park_note": None, "cost_usd": 0.0, "pr": {}}
# what a setup.json must hold to be carried on; without one of them it is rebuilt from RECORD.md and the PR
SETUP_REQUIRED = ("feature_branch", "pr_ref", "repo")
SETUP_STATUSES = ("running", "parked", "ready", "failed", "interrupted", "reviewing", "reviewed", "reviewed-incomplete",
                  "finished")


def backup_file(path, move=False):
    """Keep a copy of a file before a repair overwrites it: <name>.bak-<YYYYmmdd-HHMMSS>. `move` renames it instead
    (a corrupt file that must stop being read). Returns the copy's path, or None when there was no file."""
    if not os.path.isfile(path):
        return None
    bak = path + time.strftime(".bak-%Y%m%d-%H%M%S")
    n = 2
    while os.path.exists(bak):
        bak = path + time.strftime(".bak-%Y%m%d-%H%M%S") + f"-{n}"
        n += 1
    if move:
        os.replace(path, bak)
    else:
        shutil.copy2(path, bak)
    return bak


def complete_setup(setup, key):
    """Fill what an older or hand-made setup.json lacks. Returns the setup, or None when it can not be carried on."""
    if not isinstance(setup, dict) or any(not setup.get(k) for k in SETUP_REQUIRED):
        return None
    rp = setup["repo"]
    if not isinstance(rp, dict) or not rp.get("path") or not rp.get("common"):
        return None
    rp.setdefault("profile", "pms")
    for k, v in SETUP_DEFAULTS.items():
        if k not in setup or (setup[k] is None and v is not None and k in ("work_items", "threads", "shas", "warnings",
                                                                              "auto_resolved", "pr")):
            setup[k] = json.loads(json.dumps(v))
    setup["key"] = key   # the folder decides the key, whatever the file says
    if setup.get("status") not in SETUP_STATUSES:
        setup["status"] = "parked"
    slug = run_slug(key)
    wt = setup.get("worktree") if isinstance(setup.get("worktree"), dict) else {}
    wt.setdefault("run_slug", setup.get("run_slug") or slug)
    wt.setdefault("branch", BRANCH_PREFIX + slugify(setup["feature_branch"]))
    wt.setdefault("path", None)
    wt.setdefault("upstream", None)
    setup["worktree"] = wt
    setup.setdefault("run_slug", wt["run_slug"])
    return setup


def read_setup(key, repair=True):
    """setup.json, completed with defaults; None when it is missing. With `repair` (the commands that carry a review
    on, and the heal): a file that is not JSON, or lacks what a review needs, is set aside as setup.json.bak-<time>
    (said on screen) and reads as missing, so it is rebuilt from RECORD.md. Without it nothing is moved."""
    path = setup_path(key)
    if not os.path.isfile(path):
        return None
    try:
        with open(path) as f:
            raw = json.load(f)
    except (OSError, ValueError):
        raw = None
    setup = complete_setup(raw, key) if raw is not None else None
    if setup is None and repair:
        bak = backup_file(path, move=True)
        say(f"{path} could not be used ({'not valid JSON' if raw is None else 'it lacks the PR, branch or repo'}); "
            f"set it aside as {bak} and rebuilding the review from RECORD.md and the PR")
    return setup


def load_setup(key):
    """setup.json for the commands that only read or update a review (post, dashboard, reparse). Never moves the file:
    a missing one or one that is not JSON is an error that says how to repair it."""
    path = setup_path(key)
    try:
        with open(path) as f:
            setup = json.load(f)
    except FileNotFoundError:
        raise ReviewError(f"no review '{key}' ({path} is missing); rebuild it with `workboy review resume {key}`")
    except (OSError, ValueError) as e:
        raise ReviewError(f"the setup file of review {key} ({path}) can not be read ({e}); repair it with "
                          f"`workboy heal {key}` (the broken file is kept as a .bak copy)")
    if not isinstance(setup, dict):
        raise ReviewError(f"the setup file of review {key} ({path}) does not hold a review; repair it with "
                          f"`workboy heal {key}`")
    return setup


def resume_cmd(setup):
    # the setup finished; the agent stages (review_stages.py) stopped or left some stage failed. `review run` runs them
    # all again: part 2 has no per-stage retry, and a later stage needs the earlier ones' output anyway.
    if setup.get("agent_stages"):
        return f"workboy review run {setup['key']}"
    return f"workboy review resume {setup['key']}"


def bind_activity(setup):
    """Point the activity log at this review's run folder (<repo>/.git/workboy/runs/<run slug>), the same folder its
    worktree's commands land in."""
    rp = setup.get("repo") or {}
    slug = setup.get("run_slug") or (setup.get("worktree") or {}).get("run_slug")
    if rp.get("common") and slug:
        activity.bind(activity.run_dir_of(rp["common"], slug), create=True)
        import containers
        containers.track(rp["common"], slug)   # inside a review command: its containers stop when the command ends


def write_status(setup):
    """status.json in <data dir>/runs/ through runstatus, from a minimal state it accepts."""
    rp = setup.get("repo") or {}
    bind_activity(setup)
    if not rp.get("common") or not setup.get("run_slug"):
        return None
    status = {"running": "running", "parked": "parked", "ready": "done", "failed": "parked", "reviewing": "running",
              "reviewed": "done", "reviewed-incomplete": "parked", "interrupted": "parked",
              "finished": "finished"}.get(setup["status"], "running")   # never done
    st = {"slug": setup["run_slug"], "common": rp["common"], "kind": "review", "status": status,
          "stage": setup.get("phase"), "created": setup.get("created_epoch"),
          "history": [{"cost": setup.get("cost_usd") or 0.0}],
          "vars": {"ticket_slug": f"review {setup['key']}: {(setup.get('pr') or {}).get('title', '')}"[:120]},
          "park_reason": setup.get("park_reason"), "park_kind": "engine_error" if setup["status"] == "failed" else "review",
          "resume_command": resume_cmd(setup) if setup["status"] in ("parked", "failed", "reviewed-incomplete",
                                                                     "interrupted") else None}
    if status != "finished":
        st["retry_command"] = f"workboy retry {setup['key']}"
    if status == "running":
        if setup.get("limit_until"):   # waiting for Claude's usage limit to reset (review_stages.Run.wait_for_limit)
            st["status"], st["pause_until"] = "paused", setup["limit_until"]
        st["process"] = runstatus.this_process()   # so a dead review shows as stopped unexpectedly
    return runstatus.write(st)


def set_phase(setup, phase, status="running"):
    setup["phase"], setup["status"] = phase, status
    save_setup(setup)
    write_status(setup)


# ---------------------------------------------------------------- the three branches

def plan_branches(main_dir, pr, feature, pivot_override, main_override, heads):
    """{"feature", "target", "pivot", "main"}: main is --main, else the repo setting `main_branch`, else origin's main,
    else master, else what origin/HEAD points to; the pivot is --pivot, else the PR's source branch when it is not the feature branch."""
    main = main_override or branchcheck.default_branch(main_dir, heads, (fm.repo_config(main_dir) or {}).get("main_branch"))
    target = pr.get("target_branch") or None
    pivot = pivot_override or pr.get("source_branch") or None
    if pivot == feature or (not pivot_override and pivot in (main, target)):
        pivot = None
    return {"feature": feature, "target": target, "pivot": pivot, "main": main}


def fetch_branches(setup):
    """Decide the branches and fetch each from origin. No feature or main branch stops the review; a missing target or
    pivot only becomes a flag of the branch checks."""
    main_dir = setup["repo"]["path"]
    try:
        heads = branchcheck.remote_heads(main_dir)
    except branchcheck.CheckError as e:
        raise ReviewError(f"git fetch failed: could not list origin's branches ({e})")
    b = plan_branches(main_dir, setup["pr"], setup["feature_branch"], setup.get("pivot_override"),
                      setup.get("main_override"), heads)
    if b["feature"] not in heads:
        raise ReviewError(f"origin has no branch {b['feature']}; push it, or give the branch's right name")
    if b["main"] not in heads:
        raise ReviewError(f"origin has no main branch{' ' + b['main'] if b['main'] else ''}; name it with --main <branch> "
                          "or the `main_branch` repo setting")
    cfg = fm.repo_config(main_dir) or {}
    dev_names = [*(cfg.get("development_branch") or branchcheck.DEFAULT_DEVELOPMENT),
                 *(cfg.get("staging_branch") or branchcheck.DEFAULT_STAGING)]
    b["dev"] = branchcheck.dev_branches(heads, b["main"], cfg.get("development_branch"), cfg.get("staging_branch"))
    b["dev_names"] = dev_names
    b["missing"] = [[role, b[role]] for role in ("target", "pivot") if b[role] and b[role] not in heads]
    # the branch the review merges in and diffs against: the PR's target when origin has it, else main
    b["base"] = b["target"] if b["target"] and b["target"] in heads else b["main"]
    wanted = [b["feature"], b["main"], b["target"], b["pivot"], *b["dev"]]
    if b["feature"].startswith("pivot/"):
        wanted += sorted(heads)   # to find the branch this pivot was made from
    wanted = [x for x in dict.fromkeys(wanted) if x in heads]
    say("fetching " + (", ".join(wanted) if len(wanted) <= 8 else f"{len(wanted)} branches"))
    fetch(main_dir, wanted)
    setup["branches"] = b
    return b


def base_name(setup):
    """The branch the review merges in and diffs against: the PR's target; main when the PR has none on origin. A
    setup.json from before this existed has no "base" and meant main."""
    b = setup["branches"]
    return b.get("base") or b["main"]


def check_branches(setup, show=True):
    """Run the static branch checks (branchcheck.py), keep them in setup.json and print them. Never stops a review."""
    b = setup["branches"]
    flags = branchcheck.check(setup["repo"]["path"], b["feature"], b["main"], b["target"], b["pivot"], b.get("dev") or (),
                              b.get("missing") or (), b.get("dev_names"))
    setup["branch_checks"] = {"flags": flags}
    save_setup(setup)
    if show:
        for line in branchcheck.markdown(flags):
            say(f"branch check: {line.removeprefix('- ')}" if line.startswith("- ") else line)


# ---------------------------------------------------------------- worktree and merge

def fetch(main_dir, branches):
    specs = [f"+refs/heads/{b}:refs/remotes/origin/{b}" for b in branches]
    p = git(main_dir, "fetch", "--quiet", "origin", *specs)
    if p.returncode != 0:
        raise ReviewError(f"git fetch failed: {(p.stderr or '').strip()[-400:]}")


def rev(repo, ref):
    p = git(repo, "rev-parse", "--verify", "-q", f"{ref}^{{commit}}")
    return p.stdout.strip() if p.returncode == 0 else None


def create_worktree(profile, setup, reuse=False):
    """The profile's worktree (and for PMS its container and databases) on review/<slug> from origin/<feature>."""
    rp, wt = setup["repo"], setup["worktree"]
    common, slug = rp["common"], wt["run_slug"]
    bind_activity(setup)
    if os.path.isfile(fm.run_json_path(common, slug)) and fm.load_run(common, slug).get("status") != "closed":
        raise ReviewError(f"a review worktree for '{setup['key']}' already exists (run {slug}). Resume it with "
                          f"`{resume_cmd(setup)}`, or remove it first: workboy worktree rm {slug} --delete-branch --repo {rp['path']}")
    extra = {"reuse_databases": True} if reuse and profile.NAME == "pms" else {}
    rec = profile.provision(fm, slug, f"origin/{setup['feature_branch']}", wt["branch"], rp["path"], **extra)
    # a branch made from a remote-tracking branch tracks it by default: a review branch must have no upstream
    git(rp["path"], "branch", "--unset-upstream", wt["branch"])
    # the run's base is the diff base (the PR's target), so the profile's "changed files" (PHPStan, pint) mean what this
    # branch changes
    rec["base"] = f"origin/{base_name(setup)}"
    rec["review"] = setup["key"]
    fm.save_run(common, rec)
    wt["path"] = rec["path"]
    return rec


def worktree_entries(main_dir):
    out = git(main_dir, "worktree", "list", "--porcelain").stdout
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


def prepare_worktree(profile, setup):
    """Clear the leftovers of a review worktree that is gone or half gone, so create_worktree can make it fresh:
    prune dead worktree entries, remove a CLEAN leftover worktree of the review branch, set a stale run record
    aside, delete the local-only review branch. A worktree with uncommitted changes is never touched."""
    rp, wt = setup["repo"], setup["worktree"]
    main_dir, common, slug = rp["path"], rp["common"], wt["run_slug"]
    if not slug.startswith(RUN_PREFIX):
        raise ReviewError(f"the review's run name {slug} does not start with {RUN_PREFIX}, so it is not a review "
                          f"worktree; not touching it. Start the review again with --fresh")
    # only the names workboy derives, never what a hand-edited or repaired file says: this removes and deletes them
    branch = wt["branch"] = review_branch_for(setup["feature_branch"], wt.get("branch"))
    path = review_worktree_path(profile, main_dir, slug)
    why = unsafe_review_path(profile, main_dir, path)
    if why:
        raise ReviewError(f"the review's worktree folder would be {path}, but {why}; not touching it")
    git(main_dir, "worktree", "prune")
    ref = "refs/heads/" + branch
    held = None   # a worktree that keeps the review branch and must not be touched
    for e in worktree_entries(main_dir):
        if e.get("branch") != ref:
            continue
        if os.path.realpath(e["worktree"]) == os.path.realpath(main_dir):
            held = f"the main checkout {main_dir} is on it"
            continue
        if unsafe_review_path(profile, main_dir, e["worktree"]):
            held = f"the folder {e['worktree']} is on it and is not a workboy run worktree"
            continue
        if git(e["worktree"], "status", "--porcelain").stdout.strip():
            held = f"the worktree {e['worktree']} is on it and has uncommitted changes"
            continue
        p = git(main_dir, "worktree", "remove", e["worktree"])
        if p.returncode != 0:
            held = f"the worktree {e['worktree']} is on it and could not be removed ({(p.stderr or '').strip()[-200:]})"
            continue
        say(f"removed the old, clean worktree {e['worktree']} (its run record was missing)")
    if held:
        branch = free_review_branch(main_dir, branch)
        say(f"the review branch {wt['branch']} is in use ({held}); left it alone and using {branch} instead")
        wt["branch"] = branch
        ref = "refs/heads/" + branch
    if path and os.path.exists(path):
        raise ReviewError(f"{path} exists but is not a worktree of {branch}; not touching it. Move it away and resume again")
    old = fm.run_json_path(common, slug)
    if os.path.isfile(old):
        if fm.load_run(common, slug).get("status") != "closed":
            os.replace(old, os.path.join(os.path.dirname(old), time.strftime("run.closed-%Y%m%d-%H%M%S.json")))
            say(f"set the stale run record of {slug} aside (its worktree is gone)")
    if rev(main_dir, ref) and branch.startswith(BRANCH_PREFIX):   # never delete a branch not named review/...
        up = upstream_of(main_dir, branch)
        if up:
            raise ReviewError(f"local branch {branch} tracks {up}; a review branch must be local only. Not deleting it")
        git_ok(main_dir, "branch", "-D", branch)
        say(f"deleted the old local review branch {branch} (it is made again from origin/{setup['feature_branch']})")


def free_review_branch(main_dir, branch):
    """The first of <branch>-2, <branch>-3, ... that no worktree has checked out and no local branch has."""
    used = {e.get("branch") for e in worktree_entries(main_dir)}
    for n in range(2, 100):
        cand = f"{branch}-{n}"
        if "refs/heads/" + cand not in used and not rev(main_dir, "refs/heads/" + cand):
            return cand
    raise ReviewError(f"no free name for the review branch next to {branch} (tried {branch}-2 to {branch}-99)")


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
    """Merge origin/<target> (the branch the review is based on) into the worktree. Returns ("up-to-date"|"clean", []) or ("conflict", files)."""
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
    say("The merge of the main branch hit conflicts in:")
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
            "(ours); the main branch being merged in is the other side (theirs).\n\n"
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


def cache_path(steps_dir, key):
    return os.path.join(steps_dir, "accepted", key + ".txt")


def cache_key(*parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(p.encode("utf-8", "replace") + b"\0")
    return h.hexdigest()[:24]


def cache_get(steps_dir, key):
    """A model answer accepted on an earlier try for the same conflicted text, or None."""
    try:
        with open(cache_path(steps_dir, key), encoding="utf-8") as f:
            return f.read()
    except OSError:
        return None


def cache_put(steps_dir, key, text):
    p = cache_path(steps_dir, key)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)


def block_prompt(rel, before, block, after):
    return (f"You resolve one git merge conflict block in the file `{rel}`. The branch under review is the `HEAD` side "
            "(ours); the main branch being merged in is the other side (theirs).\n\n"
            "Rules:\n- Keep the changes of BOTH sides. When both change the same lines, combine them so each side's intent "
            "survives; never drop one side to make it simple.\n- Answer with the resolved block only, never the surrounding lines.\n"
            "- Leave no conflict markers (<<<<<<<, =======, >>>>>>>, |||||||).\n- Do not use any tools.\n\n"
            f"Answer with the resolved block and nothing else, between a line `{FILE_BEGIN}` and a line `{FILE_END}`.\n\n"
            f"The lines before the block (context only):\n\n{before}\nThe conflict block:\n\n{block}\n"
            f"The lines after the block (context only):\n\n{after}")


def resolve_blocks(rel, text, model, effort, steps_dir, wt):
    """Resolve a big text file one conflict block at a time. Returns (new_text, lines, cost, problem)."""
    lines = text.splitlines(keepends=True)
    regions = conflict_regions(lines)
    if not regions:
        return None, [], 0.0, f"{rel}: too big for an automatic fix and no conflict blocks found"
    if len(regions) > CONFLICT_MAX_BLOCKS:
        return None, [], 0.0, f"{rel}: too big for an automatic fix ({len(regions)} conflict blocks, the limit is {CONFLICT_MAX_BLOCKS})"
    answers, cost = [], 0.0
    for n, (s, e) in enumerate(regions):
        block = "".join(lines[s:e + 1])
        before = "".join(lines[max(0, s - CONFLICT_CONTEXT_LINES):s])
        after = "".join(lines[e + 1:e + 1 + CONFLICT_CONTEXT_LINES])
        prompt = block_prompt(rel, before, block, after)
        key = cache_key(rel, prompt)
        new = cache_get(steps_dir, key)
        if new is None:
            res = call_model(prompt, model, effort, os.path.join(steps_dir, slugify(rel) + f"-block{n + 1}"), wt)
            cost += float(res.get("cost") or 0.0)
            new = extract_resolved(res.get("text"), block)
            if res.get("error") or new is None:
                return None, [], cost, f"{rel}: {model} gave no resolved block (block {n + 1} of {len(regions)})"
            if MARKER_RE.search(new):
                return None, [], cost, f"{rel}: {model} left conflict markers (block {n + 1} of {len(regions)})"
            cache_put(steps_dir, key, new)
        answers.append(new)
    out, pos, ranges, out_lines = [], 0, [], 0
    for (s, e), new in zip(regions, answers):
        keep = "".join(lines[pos:s])
        out.append(keep)
        out_lines += len(lines[pos:s])
        n_new = len(new.splitlines())
        if n_new:
            ranges.append([out_lines + 1, out_lines + n_new])
        out.append(new)
        out_lines += n_new
        pos = e + 1
    out.append("".join(lines[pos:]))
    return "".join(out), ranges, cost, None


def resolve_with_model(wt, files, steps_dir):
    """Resolve every conflicted file and commit the merge locally. Lock files are never sent to a model: the review
    branch's own version is kept. Returns (auto_resolved, cost, problem): problem is None on success, else why the merge
    was given up (the caller aborts it and parks); auto_resolved then lists the files that were fine before that."""
    model, effort = conflict_model()
    done, cost = [], 0.0
    for rel in files:
        path = os.path.join(wt, rel)
        if os.path.basename(rel) in LOCK_FILES:
            if git(wt, "checkout", "--ours", "--", rel).returncode != 0 or git(wt, "add", "--", rel).returncode != 0:
                return done, cost, f"{rel}: lock file could not be taken from the review branch (needs a person)"
            done.append({"file": rel, "lines": [], "model": "none", "method": "ours (lock file)"})
            continue
        if not os.path.isfile(path):
            return done, cost, f"{rel}: deleted on one side and changed on the other (needs a person)"
        with open(path, "rb") as f:
            raw = f.read()
        if b"\0" in raw:
            return done, cost, f"{rel}: binary file (needs a person)"
        text = raw.decode("utf-8", "replace")
        if len(raw) > CONFLICT_MAX_BYTES:
            new, lines, c, problem = resolve_blocks(rel, text, model, effort, steps_dir, wt)
            cost += c
            if problem:
                return done, cost, problem
        else:
            key = cache_key(rel, text)
            new = cache_get(steps_dir, key)
            if new is None:
                res = call_model(conflict_prompt(rel, text), model, effort, os.path.join(steps_dir, slugify(rel)), wt)
                cost += float(res.get("cost") or 0.0)
                new = extract_resolved(res.get("text"), text)
                if res.get("error") or new is None:
                    return done, cost, f"{rel}: {model} gave no resolved file"
                if MARKER_RE.search(new):
                    return done, cost, f"{rel}: {model} left conflict markers"
                cache_put(steps_dir, key, new)
            lines = resolved_ranges(text, new)
        with open(path, "w") as f:
            f.write(new)
        git_ok(wt, "add", "--", rel)
        done.append({"file": rel, "lines": lines, "model": model, "method": f"{model}, " + ("block by block" if len(raw) > CONFLICT_MAX_BYTES else "whole file")})
    p = git(wt, "commit", "--no-edit", "--no-verify")
    if p.returncode != 0:
        return done, cost, f"the merge commit failed: {(p.stderr or p.stdout).strip()[-300:]}"
    return done, cost, None


# ---- the script resolves conflicts (the default: nothing is ever pushed or kept, it only has to be good enough to read)

SCRIPT_METHOD = "both sides (script)"


def stage_blob(wt, stage, rel):
    """The bytes of a conflicted file at a merge stage (1 base, 2 review branch, 3 the merged-in branch); None when that
    side has no such file."""
    p = subprocess.run(["git", "-C", wt, "show", f":{stage}:{rel}"], capture_output=True)
    return p.stdout if p.returncode == 0 else None


def take_ours(wt, rel):
    """Keep the review branch's version of a path (or its absence). True when done."""
    if stage_blob(wt, 2, rel) is None:
        return git(wt, "rm", "--quiet", "--force", "--", rel).returncode == 0
    return git(wt, "checkout", "--ours", "--", rel).returncode == 0 and git(wt, "add", "--", rel).returncode == 0


def resolve_with_script(wt, files):
    """Resolve every conflicted file without a model and commit the merge locally. Text files keep both sides
    (`git merge-file --union`); lock files, generated files and binaries take the review branch's version; a file deleted
    on one side and changed on the other takes the review branch's side too. Returns (auto_resolved, problem): problem
    is None on success, else why the merge could not be completed (the caller aborts it and parks)."""
    done = []
    for rel in files:
        base = os.path.basename(rel)
        why = ("lock file" if base in LOCK_FILES else
               "generated file" if any(fnmatch.fnmatch(rel, g) for g in GENERATED_GLOBS) else None)
        ours, theirs = stage_blob(wt, 2, rel), stage_blob(wt, 3, rel)
        if why is None and (ours is None or theirs is None):
            why = "delete/modify conflict"
        elif why is None and (b"\0" in ours or b"\0" in theirs):
            why = "binary file"
        if why is None:
            base_blob = stage_blob(wt, 1, rel) or b""
            with tempfile.TemporaryDirectory() as d:
                paths = []
                for name, blob in (("ours", ours), ("base", base_blob), ("theirs", theirs)):
                    paths.append(os.path.join(d, name))
                    with open(paths[-1], "wb") as f:
                        f.write(blob)
                p = subprocess.run(["git", "-C", wt, "merge-file", "-p", "--union", *paths], capture_output=True)
            if p.returncode < 0 or p.returncode > 127:
                why = "script merge failed"
            else:
                with open(os.path.join(wt, rel), "wb") as f:
                    f.write(p.stdout)
                if git(wt, "add", "--", rel).returncode != 0:
                    return done, f"{rel}: could not stage the merged file"
                done.append({"file": rel, "lines": [], "model": "none", "method": SCRIPT_METHOD})
                continue
        if not take_ours(wt, rel):
            return done, f"{rel}: could not take the review branch's version ({why})"
        done.append({"file": rel, "lines": [], "model": "none", "method": f"ours ({why})"})
    p = git(wt, "commit", "--no-edit", "--no-verify")
    if p.returncode != 0:
        return done, f"the merge commit failed: {(p.stderr or p.stdout).strip()[-300:]}"
    return done, None


# ---- parking

def park_why(setup, files, reason=None):
    return reason or f"waiting for the author to fix the merge conflicts in {', '.join(files)}"


def write_park_note(setup, files, reason=None, resume=None):
    d = parked_dir()
    os.makedirs(d, exist_ok=True)
    path = park_note_path(setup)
    pr = setup["pr"]
    with open(path, "w") as f:
        f.write(f"# Parked: review {setup['key']} ({os.path.basename(setup['repo']['path'])})\n\n"
                f"- PR: {pr.get('id')} {pr.get('title')} ({pr.get('url')})\n"
                f"- Feature branch: {setup['feature_branch']}, target: {pr.get('target_branch')}, "
                f"merged into the review: {(setup.get('branches') or {}).get('base') or (setup.get('branches') or {}).get('main')}\n"
                f"- Why: {park_why(setup, files, reason)}\n"
                f"- Worktree (kept): {setup['worktree']['path']}\n"
                f"- {'Resume' if reason else 'Resume once the author has pushed'}: {resume or resume_cmd(setup)}\n")
    return path


def park(setup, files, reason=None, resume=None):
    """Park the review. `reason` is the true reason when it is not "waiting for the author" (Haiku failed);
    `resume` is the command to print for it."""
    setup["merge"] = {"result": "conflict-parked", "conflicted_files": files}
    setup["park_reason"] = park_why(setup, files, reason)
    setup["park_note"] = write_park_note(setup, files, reason, resume)
    set_phase(setup, "merge", "parked")
    write_setup_md(setup)
    say(f"parked: {setup['park_reason']}")
    say(f"note: {setup['park_note']}")
    say(f"resume: {resume or resume_cmd(setup)}")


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
    """[{path, status, old_path, added, deleted}] of `git diff origin/<main>...HEAD`."""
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


def own_files(wt, feature_ref, not_refs):
    """The files the branch's authors touched themselves: files of non-merge commits reachable from `feature_ref` but
    from none of `not_refs` (main, the target, development, staging), plus files of merge commits whose result differs
    from every parent (a conflict somebody resolved by hand). Files that only came in by merging those branches are not
    in it. A set of paths (the new path for a rename)."""
    refs = [r for r in dict.fromkeys(not_refs) if rev(wt, r)]
    cmd = ("log", "--format=", "--name-only", "-z", feature_ref, "--not", *refs)
    out = set()
    for extra in (("--no-merges",), ("--merges", "--cc")):
        p = git(wt, cmd[0], *extra, *cmd[1:])
        if p.returncode != 0:
            raise ReviewError(f"git log failed while finding the branch's own files: {(p.stderr or '').strip()[-300:]}")
        out |= {x for x in p.stdout.split("\0") if x.strip("\n")}
    return {x.strip("\n") for x in out}


def risk_rank(f, table):
    ks = kinds_of(f["path"], table)
    return min((RISK_ORDER.index(k) if k in RISK_ORDER else RISK_ORDER.index("other") for k in ks), default=len(RISK_ORDER))


def apply_noise_filter(files, own, auto_resolved, table):
    """(files kept, noise or None). `files` is the diff against the base branch, `own` the branch's own files.
    1. a diff more than NOISE_RATIO times the own files and over NOISE_MIN_FILES is merge noise: only the own files stay;
    2. a file a script merged for a conflict that is not the branch's own is noise too;
    3. whatever is still over MAX_REVIEW_FILES is cut to the own files, then to the riskiest kinds. Nothing goes on with
    thousands of files. `noise` is {"diff_files", "kept", "dropped_examples", "why", "cut"} for the setup file."""
    n = len(files)
    in_own = lambda f: f["path"] in own or (f.get("old_path") or "") in own   # noqa: E731
    kept, reasons, cut = list(files), [], False
    if n > NOISE_MIN_FILES and n > NOISE_RATIO * len(own):
        kept = [f for f in kept if in_own(f)]
        reasons.append(f"The diff against the target has {n} files, but the branch's own commits touch only {len(own)}. "
                       "The rest came in by merging development or staging into the branch, so they are left out")
    noisy = {a["file"] for a in auto_resolved if not a.get("own")}
    if noisy & {f["path"] for f in kept}:
        kept = [f for f in kept if f["path"] not in noisy]
        reasons.append(f"{len(noisy)} file(s) had a merge conflict that a script settled and are not the branch's own work, "
                       "so they are left out")
    if len(kept) > MAX_REVIEW_FILES:
        if len(kept) == n:
            kept = [f for f in kept if in_own(f)]
        if len(kept) > MAX_REVIEW_FILES:
            kept = sorted(kept, key=lambda f: risk_rank(f, table))[:MAX_REVIEW_FILES]
            cut = True
            reasons.append(f"STILL MORE THAN {MAX_REVIEW_FILES} FILES: only the {MAX_REVIEW_FILES} riskiest kinds (money, "
                           "auth, migrations, API...) are reviewed; the review is NOT complete")
        else:
            reasons.append(f"more than {MAX_REVIEW_FILES} files is too many to review, so only the branch's own files stay")
    if len(kept) == n:
        return files, None
    keep = {f["path"] for f in kept}
    dropped = [f["path"] for f in files if f["path"] not in keep]
    return [f for f in files if f["path"] in keep], {"diff_files": n, "kept": len(kept), "dropped_examples": dropped[:10],
                                                      "why": ". ".join(reasons) + ".", "cut": cut}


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
    # heal first (MySQL, container, databases), so the safety check below sees the real, rebuilt state
    for line in fm.heal_environment(profile, rec):
        say(line)
    main_env = main_env_text(main_dir)
    problems = env_safety_problems(rec, main_env, _read(os.path.join(rec["path"], ".env.testing")),
                                   fm.all_runs(common), getattr(profile, "PROTECTED_DATABASES", ()),
                                   getattr(profile, "DB_PREFIX", ""))
    if problems:
        raise ReviewError("the review's test database could not be confirmed safe; stopping before anything runs:\n  - "
                          + "\n  - ".join(problems))
    ok, text = profile.check(fm, rec)
    if not ok:
        saved = save_check_output(rec, text)
        raise ReviewError(f"the worktree's database check failed; stopping:\n{text[:3000]}"
                          + (f"\n(the whole check output is kept in {saved})" if saved else ""))
    return {"status": "ready", "container": rec.get("container"), "compose_file": rec.get("compose_file"),
            "databases": rec.get("databases"), "test_database": rec["databases"]["test"], "check": text[-1500:]}


def save_check_output(rec, text):
    """Keep a failed database check's whole output in the run folder (next to its compose file), where a cut-off
    console line or the short park reason can not lose it. Returns the path, or None when it could not be written."""
    folder = os.path.dirname(rec.get("compose_file") or "")
    if not folder:
        return None
    path = os.path.join(folder, "database-check.txt")
    try:
        os.makedirs(folder, exist_ok=True)
        with open(path, "w") as f:
            f.write(f"{now_iso()}: the worktree's database check failed\n\n{text}\n")
    except OSError:
        return None
    return path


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
    b = setup.get("branches") or {}
    if b:
        bn = b.get("base") or b["main"]
        L += [f"Reviewed: `{b['feature']}` with the latest `{bn}` merged in; changes are counted against "
              f"`{bn}`." + (f" Pivot (the throwaway merge branch): `{b['pivot']}`." if b.get("pivot") else ""), ""]
    if setup.get("branch_checks") is not None:
        L += ["## Branch checks"] + branchcheck.markdown(setup["branch_checks"]["flags"]) + [""]
    wis = setup.get("work_items") or []
    L.append("## Work items")
    L += [f"- {w['id']} ({w.get('type') or 'item'}): {w.get('title')}" for w in wis] or ["- none linked"]
    th = [t for t in setup.get("threads") or [] if not t.get("system")]
    open_n = sum(1 for t in th if t.get("status") in ("active", "pending"))
    L += ["", f"## Comment threads", f"{len(th)} threads from people ({open_n} still open)." if th else "No comment threads."]
    L += ["", "## Worktree", f"- Path: {(setup.get('worktree') or {}).get('path')}",
          f"- Local branch `{(setup.get('worktree') or {}).get('branch')}`, no upstream (it never pushes)."]
    if m:
        what = {"up-to-date": "already had the latest base branch; nothing merged",
                "clean": "the latest base branch merged in without conflicts",
                "auto-resolved": "the latest base branch merged in; conflicts were resolved automatically (listed below)",
                "conflict-parked": "merge conflicts; parked until the author fixes them"}.get(m.get("result"), m.get("result"))
        L.append(f"- Merge: {what}.")
    for a in setup.get("auto_resolved") or []:
        if str(a.get("method", "")).startswith("ours"):
            L.append(f"  - {a['file']}: taken from the review branch ({a['method']}), not merged; it may not match the "
                     "merged result")
            continue
        if a.get("method") == SCRIPT_METHOD:
            L.append(f"  - {a['file']}: both sides kept by a script" + (" (a file this branch changed itself: read it with "
                     "care)" if a.get("own") else " (merge noise, not part of this review)"))
            continue
        L.append(f"  - {a['file']} lines {', '.join(f'{x}-{y}' for x, y in a['lines']) or '(none)'}: a finding here may "
                 "come from the automatic conflict fix, not the author")
    env = setup.get("environment") or {}
    if env:
        L.append(f"- Environment: {env.get('status')}" + (f", test database `{env['test_database']}`" if env.get("test_database")
                                                         else (f" ({env.get('note')})" if env.get("note") else "")))
    g = setup.get("graph") or {}
    if g:
        L.append(f"- Code graph: {g.get('status')}" + (f" ({g.get('note')})" if g.get("note") else ""))
    nz = setup.get("noise")
    if nz:
        L += ["", "## Merge noise left out", nz.get("why") or "", f"{nz.get('diff_files')} files differ from the target, "
              f"{nz.get('kept')} are reviewed. Left out, for example: " + ", ".join(f"`{x}`" for x in nz.get("dropped_examples") or []) + "."]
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


def write_spec(key, spec):
    """spec.md in the review folder; an older one is kept as spec.md.bak-<date>."""
    path = os.path.join(review_dir(key), "spec.md")
    if os.path.isfile(path):
        shutil.copyfile(path, f"{path}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
    with open(path, "w") as f:
        f.write(spec["text"])


def saved_spec(key):
    """The spec an earlier start or resume saved (setup.json, else spec.md), so it survives a command without --spec."""
    try:
        spec = load_setup(key).get("spec")
    except (ReviewError, OSError, ValueError, AttributeError):
        spec = None
    if spec and spec.get("text"):
        return spec
    path = os.path.join(review_dir(key), "spec.md")
    if os.path.isfile(path):
        with open(path, errors="replace") as f:
            text = f.read()
        if text:
            return {"source": path, "text": text}
    return None


def heal_container(setup):
    """Start the review's stopped container (and MySQL) before `run` or a finished resume. No-op without a live run."""
    rp = setup.get("repo") or {}
    slug = (setup.get("worktree") or {}).get("run_slug")
    if not rp.get("common") or not slug or not os.path.isfile(fm.run_json_path(rp["common"], slug)):
        return
    rec = fm.load_run(rp["common"], slug)
    if rec.get("status") == "closed":
        return
    for line in fm.heal_environment(fm.load_profile(rp["profile"]), rec):
        say(line)


def parse_record_prs(path):
    """(PR number, source branch, note) from the '## PRs' table of a RECORD.md: the last active row, else the last row.
    The note says when a row was picked by a guess. Older records (made by the review skill) work the same."""
    with open(path, errors="replace") as f:
        lines = f.read().splitlines()
    rows, inside = [], False
    for line in lines:
        if line.startswith("## "):
            inside = line[3:].strip().lower() == "prs"
            continue
        if inside:
            m = re.match(r"^\|\s*#?(\d+)\s*\|\s*`?([^|\s`]+)`?\s*(?:→|->)\s*`?([^|\s`]+)`?\s*\|\s*([^|]*?)\s*\|", line)
            if m:
                rows.append(m.groups())
    if not rows:
        raise ReviewError(f"{path} has no row in its '## PRs' table that looks like "
                          f"`| <PR number> | <source> → <target> | <status> |`; start the review with `workboy review start <branch> <PR>`")
    active = [r for r in rows if r[3].lower().startswith("active")]
    row = (active or rows)[-1]
    note = "" if active else "no active PR row; took the last one"
    return row[0], row[1], note


def record_feature(path, source):
    """The feature branch behind a PR whose source is a pivot branch: the last row of the PRs table from a branch that
    is not a pivot, else None."""
    if not source.startswith("pivot/"):
        return None
    with open(path, errors="replace") as f:
        found = re.findall(r"^\|\s*#?\d+\s*\|\s*`?([^|\s`]+)`?\s*(?:→|->)", f.read(), re.M)
    plain = [b for b in found if not b.startswith("pivot/")]
    return plain[-1] if plain else None


def retarget(pr, target):
    """--target: run the branch checks against this branch instead of the PR's own target. The PR's own target is kept as
    `pr_target_branch`."""
    if target and target != pr.get("target_branch"):
        pr["pr_target_branch"] = pr.get("target_branch")
        pr["target_branch"] = target
        say(f"note: the PR targets {pr['pr_target_branch']}; checking against {target} as asked (--target)")


def gather(args):
    """Steps 1 and 2: the PR and where the review goes. Creates nothing."""
    main_dir, common = fm.resolve_repo(args.repo)
    loc = pr_location(args.pr, main_dir)
    pr, work, threads = read_pr(loc)
    retarget(pr, getattr(args, "target", None))
    feature = args.branch
    if pr.get("source_branch") and pr["source_branch"] != feature and not getattr(args, "pivot", None):
        say(f"note: the PR's source branch is {pr['source_branch']}; reviewing {feature} as given and checking "
            f"{pr['source_branch']} as its pivot")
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
    try:
        heads = branchcheck.remote_heads(main_dir)
    except branchcheck.CheckError:
        heads = set()
    b = plan_branches(main_dir, pr, args.branch, args.pivot, args.main, heads)
    say("would:")
    base = b["target"] if b["target"] and b["target"] in heads else b["main"]
    say("  1. git fetch origin " + " ".join(dict.fromkeys(x for x in (args.branch, b["main"], b["target"], b["pivot"]) if x))
        + (f" (pivot: {b['pivot']})" if b["pivot"] else ""))
    say(f"  2. create the worktree of run {slug} on local branch {branch} from origin/{args.branch}, no upstream"
        + ("; for PMS also its own php container and databases (test database rx_run_" + slug.replace('-', '_') + "_test)"
           if profile.NAME == "pms" else ""))
    say(f"  3. merge origin/{base} (the PR's target, as the PR itself would; main when there is none) into it; on conflict: "
        f"{args.on_conflict}; then check the branches")
    say(f"  4. confirm the environment, refresh the code graph, list the changed files against origin/{base} (files that only "
        "came in through merges of development or staging are dropped), sort them, pick rule files, list entry points")
    say(f"  5. checks: {'run' if args.checks else CHECKS_SKIPPED}")
    say(f"  6. write {setup_path(key)} and SETUP.md")
    say("dry run: nothing was created")


def new_setup(main_dir, common, profile, loc, pr, work, threads, key, args):
    return {"version": SETUP_VERSION, "key": key, "status": "running", "phase": "read-pr", "created": now_iso(),
            "created_epoch": time.time(), "updated": None, "on_conflict": args.on_conflict, "checks_requested": bool(args.checks),
            "pr_ref": args.pr, "pr": pr, "feature_branch": args.branch,
            "target_override": getattr(args, "target", None), "pivot_override": getattr(args, "pivot", None),
            "main_override": getattr(args, "main", None), "branches": None, "branch_checks": None,
            "spec": read_spec(args.spec) or saved_spec(key), "focus": (getattr(args, "focus", None) or "").strip() or None,
            "work_items": work, "threads": threads,
            "repo": {"path": main_dir, "common": common, "profile": profile.NAME},
            "run_slug": run_slug(key),
            "worktree": {"run_slug": run_slug(key), "branch": BRANCH_PREFIX + slugify(args.branch), "path": None,
                         "upstream": None},
            "shas": {}, "merge": None, "auto_resolved": [], "environment": None, "graph": None, "changed_files": None,
            "rules": None, "entry_points": None, "checks": None, "warnings": [], "park_reason": None, "park_note": None,
            "cost_usd": 0.0}


def add_warning(setup, text):
    if text not in setup["warnings"]:
        setup["warnings"].append(text)


def continue_from_merge(setup, profile, on_conflict, reset_to=None):
    """Steps 4 to 10 on an existing worktree. Returns 0 when ready, 3 when parked. `reset_to` (resume): the review
    branch first moves to that ref, the feature branch as the author has pushed it now (local only)."""
    rp, wt = setup["repo"], setup["worktree"]
    main_dir, path, base = rp["path"], wt["path"], base_name(setup)
    rec = fm.load_run(rp["common"], wt["run_slug"])
    set_phase(setup, "merge")
    check_branches(setup)
    # `before` is taken before the reset: a file the author changed since the last run is then seen as changed, and
    # its held patch is not put back over the author's new version
    before = rev(path, "HEAD")
    held = hold_skip_worktree(path)
    try:
        if reset_to:
            git_ok(path, "reset", "--hard", "--quiet", reset_to)
        result, files = merge_target(path, base, wt["branch"])
        if result == "conflict":
            choice = ask_on_conflict(files) if on_conflict == "ask" else on_conflict
            if choice == "auto":
                say(f"merge conflicts in {len(files)} file(s); resolving them with a script that keeps both sides")
                done, problem = resolve_with_script(path, files)
                if problem:
                    git(path, "merge", "--abort")
                    setup["warnings"].append(f"the script could not complete the merge ({problem}); parked instead")
                    park(setup, files, f"the merge of origin/{base} could not be completed by the script ({problem}); "
                         "the merge was dropped. Fix it by hand or ask the author, then resume with the command below",
                         f"{resume_cmd(setup)} --on-conflict haiku")
                    return 3
                setup["auto_resolved"] = done
                for a in done:
                    say(f"  conflict resolved: {a['file']}: {a['method']}")
                result = "auto-resolved"
            elif choice == "haiku":
                say(f"merge conflicts in {len(files)} file(s); asking Haiku to resolve them")
                done, cost, problem = resolve_with_model(path, files, os.path.join(review_dir(setup["key"]), "conflicts"))
                setup["cost_usd"] = round(setup.get("cost_usd", 0.0) + cost, 4)
                if problem:
                    git(path, "merge", "--abort")
                    setup["warnings"].append(f"Haiku could not resolve the conflicts ({problem}); parked instead")
                    n = len(done)
                    reason = (f"Haiku could not resolve {problem.split(':')[0] if ':' in problem else 'the conflicts'} "
                              f"({problem.split(': ', 1)[-1]}); it resolved {n} other file(s) before that "
                              f"({', '.join(a['file'] for a in done) or 'none'}), the merge was dropped. "
                              "Fix it by hand or ask the author, then resume with the command below")
                    park(setup, files, reason, f"{resume_cmd(setup)} --on-conflict haiku")
                    return 3
                setup["auto_resolved"] = done
                if any(a.get("method") == "ours (lock file)" for a in done):
                    setup["warnings"].append("A lock file was taken from the review branch (" + ", ".join(
                        a["file"] for a in done if a.get("method") == "ours (lock file)")
                        + "); it may not match the merged composer.json or package.json")
                result = "auto-resolved"
            else:
                git(path, "merge", "--abort")
                park(setup, files)
                return 3
    finally:
        restore_skip_worktree(path, held, profile, setup["warnings"], before or rev(path, "HEAD"))
    base_ref = f"origin/{base}"
    target = setup["branches"]["target"]
    setup["merge"] = {"result": result, "conflicted_files": files, "base_ref": base_ref}
    setup["shas"] = {"base": rev(path, base_ref), "main": rev(path, f"origin/{setup['branches']['main']}"), "target": rev(path, f"origin/{target}") if target else None,
                     "feature": rev(path, f"origin/{setup['feature_branch']}"), "head": rev(path, "HEAD"),
                     "merge_base": git(path, "merge-base", base_ref, "HEAD").stdout.strip()}
    setup["park_reason"] = None
    if setup.get("park_note") and os.path.isfile(setup["park_note"]):
        os.remove(setup["park_note"])
    setup["park_note"] = None
    save_setup(setup)
    say(f"merge: {result}")

    set_phase(setup, "environment")
    import heal   # the merged code may need another PHP or other packages than the feature branch it was set up from
    heal.after_merge(profile, rec)
    setup["environment"] = environment(profile, rec)
    say(f"environment: {setup['environment']['status']}")

    set_phase(setup, "graph")
    setup["graph"] = refresh_graph(path, main_dir)
    say(f"code graph: {setup['graph']['status']}" + (f" ({setup['graph'].get('note')})" if setup["graph"].get("note") else ""))

    set_phase(setup, "changed-files")
    files = changed_files(path, base_ref)
    conf = review_config(main_dir, profile)
    say(f"diff against origin/{base}: {len(files)} files")
    br = setup["branches"]
    own = own_files(path, f"origin/{setup['feature_branch']}",
                    [f"origin/{x}" for x in (br["main"], base, br.get("target"), *(br.get("dev") or ())) if x])
    say(f"the branch's own files (its authors' commits, not merges of other branches): {len(own)}")
    for a in setup.get("auto_resolved") or []:
        a["own"] = a["file"] in own
    mine = [a["file"] for a in setup.get("auto_resolved") or [] if a.get("method") == SCRIPT_METHOD and a["own"]]
    if mine:
        add_warning(setup, "A merge conflict in " + ", ".join(mine) + " was settled by a script that keeps both sides, so "
                    "these files may hold doubled lines or code that does not belong together. A finding there may come "
                    "from the script, not the author")
    files, noise = apply_noise_filter(files, own, setup.get("auto_resolved") or [], conf["kinds"])
    setup["noise"] = noise
    if noise:
        say(f"merge noise: kept {noise['kept']} of {noise['diff_files']} files; dropped e.g. "
            + ", ".join(noise["dropped_examples"][:3]))
        add_warning(setup, f"{noise['diff_files'] - noise['kept']} of the {noise['diff_files']} files in the diff were left "
                    f"out as merge noise. {noise['why']}")
    setup["rules"] = pick_rule_files(path, files, conf)
    setup["rules"]["kinds_from"] = conf["source"]
    setup["changed_files"] = files
    if setup["rules"]["warning"]:
        setup["warnings"].append(setup["rules"]["warning"])
        say(f"warning: {setup['rules']['warning']}")
    say(f"changed files to review: {len(files)}")

    set_phase(setup, "entry-points")
    setup["entry_points"] = entry_points(path, base_ref, files)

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
        # Docker not running is not the review's fault: it parks, and the same command carries on once Docker runs
        set_phase(setup, setup.get("phase") or "setup", "parked" if isinstance(e, fm.DockerDown) else "failed")
        write_setup_md(setup)
    except Exception:
        pass


def interrupted(setup, e):
    """Ctrl-C, SIGTERM or a crash: the review must not stay `running`. Recorded as interrupted, to be resumed."""
    why = ("it was stopped (Ctrl-C)" if isinstance(e, KeyboardInterrupt) else
           "it was stopped (the process was told to end)" if isinstance(e, SystemExit) else
           f"workboy crashed ({type(e).__name__}: {str(e)[:200]})")
    setup["park_reason"] = f"the review command was interrupted: {why}; carry on with `{resume_cmd(setup)}`"
    try:
        set_phase(setup, setup.get("phase") or "setup", "interrupted")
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
    import heal
    if getattr(args, "fresh", False):
        # the heal below is skipped here, and with it its check that no other command is working on this review
        heal.refuse_if_busy(key, common, run_slug(key))
        keep = None
        if os.path.isfile(setup_path(key)):
            keep = read_setup(key)
            if keep is not None:
                say(f"--fresh: the old setup is kept as {backup_file(setup_path(key))}; starting over")
        return start_flow(args, profile, main_dir, common, loc, pr, work, threads, key, heal=True, keep=keep)
    refuse_other_review(key, args.branch, pr)
    heal.review_before(key, getattr(args, "heal_ai", False), common=common, slug=run_slug(key))
    if read_setup(key) is not None:
        say(f"review {key} already exists; carrying it on (spec, rounds, cost and comments kept). "
            "Use --fresh to start it over")
        return cmd_resume(argparse.Namespace(
            key=key, spec=args.spec, on_conflict=None if args.on_conflict == DEFAULT_ON_CONFLICT else args.on_conflict,
            target=args.target, pivot=args.pivot, main=args.main, repo=args.repo, setup_only=args.setup_only,
            heal_ai=False, feature=None, pr=None, healed=True, force=getattr(args, "force", False),
            focus=getattr(args, "focus", None)), profile)
    leftovers = os.path.isfile(fm.run_json_path(common, run_slug(key))) or os.path.isfile(
        os.path.join(review_dir(key), "RECORD.md"))
    return start_flow(args, profile, main_dir, common, loc, pr, work, threads, key, heal=leftovers)


def refuse_other_review(key, feature, pr):
    """`start` carries on a saved review of the same key only when it is for the branch and PR the owner typed now;
    otherwise it stops instead of quietly reviewing the old branch or PR."""
    saved = read_setup(key, repair=False)
    if not saved:
        return
    old_pr = (saved.get("pr") or {}).get("id") if isinstance(saved.get("pr"), dict) else None
    if old_pr is None and saved.get("pr_ref"):
        try:
            old_pr = parse_pr_ref(str(saved["pr_ref"])).get("id")
        except ReviewError:
            old_pr = None
    diff = []
    if saved.get("feature_branch") and saved["feature_branch"] != feature:
        diff.append(("branch", saved["feature_branch"], feature))
    if old_pr is not None and pr.get("id") is not None and str(old_pr) != str(pr["id"]):
        diff.append(("PR", old_pr, pr["id"]))
    if diff:
        was = " and ".join(f"{what} {old}" for what, old, _ in diff)
        now = " and ".join(f"{what} {new}" for what, _, new in diff)
        raise ReviewError(f"the saved review {key} is for {was}, but you typed {now}. To start a new review of what "
                          f"you typed (the old one's setup is kept as a backup copy), run the same command with --fresh. "
                          f"To carry on the old review instead, run: workboy review resume {key}")


def start_flow(args, profile, main_dir, common, loc, pr, work, threads, key, heal=False, keep=None):
    """Steps 3 to 10 of `start`: new setup, fetch, worktree, merge. `heal`: leftovers of an earlier worktree are cleared
    first. `keep`: an earlier setup whose cost, dates and last review are carried over."""
    os.makedirs(review_dir(key), exist_ok=True)
    setup = new_setup(main_dir, common, profile, loc, pr, work, threads, key, args)
    for k in ("cost_usd", "created", "created_epoch", "review"):
        if keep and keep.get(k) is not None:
            setup[k] = keep[k]
    if setup["spec"] and (args.spec or not os.path.isfile(os.path.join(review_dir(key), "spec.md"))):
        write_spec(key, setup["spec"])
    set_phase(setup, "worktree")
    try:
        fetch_branches(setup)
        if heal:
            prepare_worktree(profile, setup)
        create_worktree(profile, setup, reuse=heal)
        setup["worktree"]["upstream"] = upstream_of(main_dir, setup["worktree"]["branch"])
        if setup["worktree"]["upstream"]:
            raise ReviewError(f"{setup['worktree']['branch']} still tracks {setup['worktree']['upstream']}; stopping")
        save_setup(setup)
        say(f"worktree: {setup['worktree']['path']} on {setup['worktree']['branch']} (no upstream)")
        rc = continue_from_merge(setup, profile, args.on_conflict)
    except fm.WorkboyError as e:
        fail(setup, e)
        raise
    except BaseException as e:
        interrupted(setup, e)
        raise
    return then_agents(setup, rc, args)


def apply_resume_spec(setup, value):
    """--spec on resume: the new text replaces the stored one (the old spec.md is kept as a .bak file)."""
    spec = read_spec(value)
    if spec:
        write_spec(setup["key"], spec)
        setup["spec"] = spec
        say(f"spec replaced from {spec['source']}")


def resume_from_record(args, profile):
    """No setup.json, but a RECORD.md: start the review again from the PR in its table, keeping the folder and RECORD.md."""
    record = os.path.join(review_dir(args.key), "RECORD.md")
    feature, pr_number = getattr(args, "feature", None), getattr(args, "pr", None)
    pivot = getattr(args, "pivot", None)
    if not os.path.isfile(record) and not (feature and pr_number):
        raise ReviewError(f"no review '{args.key}' ({setup_path(args.key)} is missing) and there is no RECORD.md to rebuild "
                          f"it from; start it with `workboy review start <branch> <PR>`, or give both "
                          f"--feature <branch> and --pr <number> to resume")
    note = ""
    if not (feature and pr_number):
        got_pr, source, note = parse_record_prs(record)
        pr_number = pr_number or got_pr
        if not feature:
            feature = record_feature(record, source) or source
            if feature != source:
                pivot = pivot or source
                note = (note + "; " if note else "") + f"the PR comes from the pivot branch {source}, so the feature branch is {feature}"
    say(f"{setup_path(args.key)} is missing; rebuilding the setup from "
        + (os.path.basename(record) if os.path.isfile(record) else "--feature and --pr")
        + f": PR {pr_number}, branch {feature}" + (f" ({note})" if note else ""))
    sargs = argparse.Namespace(branch=feature, pr=pr_number, repo=getattr(args, "repo", None), spec=getattr(args, "spec", None),
                               checks=False, on_conflict=getattr(args, "on_conflict", None) or DEFAULT_ON_CONFLICT, dry_run=False,
                               target=getattr(args, "target", None), pivot=pivot,
                               main=getattr(args, "main", None),
                               setup_only=getattr(args, "setup_only", False))
    if sargs.on_conflict not in ON_CONFLICT:
        raise ReviewError(f"--on-conflict must be one of {', '.join(ON_CONFLICT)}")
    main_dir, common, loc, pr, work, threads, key = gather(sargs)
    if key != args.key:   # a record made by the review skill is named by branch, not by work item: the folder wins
        say(f"note: PR {pr_number} would give the review key {key}; keeping the existing folder {args.key}")
    if not pr.get("target_branch"):
        raise ReviewError("the PR has no target branch")
    return start_flow(sargs, profile, main_dir, common, loc, pr, work, threads, args.key, heal=True)


def cmd_resume(args, profile):
    if not getattr(args, "healed", False):
        import heal   # the script repair first: Docker, run record, compose file, worktree, interrupted status
        heal.review_before(args.key, getattr(args, "heal_ai", False), repo=getattr(args, "repo", None))
    setup = read_setup(args.key)
    if setup is None:
        return resume_from_record(args, profile)
    asked = new_ask(setup, args)   # a changed --spec or a --focus: the owner wants a new review, so never "nothing new"
    apply_resume_spec(setup, getattr(args, "spec", None))
    if (getattr(args, "focus", None) or "").strip():
        setup["focus"] = args.focus.strip()
        save_setup(setup)
    if setup.get("spec") is not None and getattr(args, "spec", None):
        save_setup(setup)
    if not setup.get("spec") and saved_spec(args.key):
        setup["spec"] = saved_spec(args.key)
        save_setup(setup)
    rp = setup["repo"]
    wt = setup["worktree"]
    rec = fm.load_run(rp["common"], wt["run_slug"]) if os.path.isfile(fm.run_json_path(rp["common"], wt["run_slug"])) else None
    gone = rec is None or rec.get("status") == "closed" or not wt.get("path") or not os.path.isdir(wt["path"])
    renamed = any(getattr(args, x, None) for x in ("target", "pivot", "main"))
    if setup.get("status") == "ready" and not gone and not renamed:
        say(f"review {args.key} is already set up: {setup_path(args.key)}")
        heal_container(setup)   # so the next `workboy review run` finds its container running
        return 0
    profile = fm.load_profile(rp["profile"])
    try:
        loc = pr_location(setup["pr_ref"], rp["path"])
        pr, work, threads = read_pr(loc)
        if getattr(args, "target", None):
            setup["target_override"] = args.target
        for x in ("pivot", "main"):
            if getattr(args, x, None):
                setup[f"{x}_override"] = getattr(args, x)
        retarget(pr, setup.get("target_override"))
        setup.update(pr=pr, work_items=work, threads=threads)
        fetch_branches(setup)
        note = None if asked or getattr(args, "force", False) else nothing_new(setup)
        if note:
            if not answer_nothing_new(setup, note):
                return 0
        if gone:
            say("the review worktree is gone; making it again")
            prepare_worktree(profile, setup)
            rec = create_worktree(profile, setup, reuse=True)
            setup["worktree"]["upstream"] = upstream_of(rp["path"], wt["branch"])
            if setup["worktree"]["upstream"]:
                raise ReviewError(f"{wt['branch']} still tracks {wt['upstream']}; stopping")
            save_setup(setup)
            say(f"worktree: {wt['path']} on {wt['branch']} (no upstream)")
        on_conflict = getattr(args, "on_conflict", None) or setup.get("on_conflict") or DEFAULT_ON_CONFLICT
        rc = update_review(setup, profile, rec, on_conflict)
    except fm.WorkboyError as e:
        fail(setup, e)
        raise
    except BaseException as e:
        interrupted(setup, e)
        raise
    return then_agents(setup, rc, args)


def new_ask(setup, args):
    """True when this resume carries a request that needs a review: a --spec whose text differs from the saved one, or a
    --focus."""
    if (getattr(args, "focus", None) or "").strip():
        return True
    new = read_spec(getattr(args, "spec", None))
    if not new:
        return False
    old = setup.get("spec") or saved_spec(setup["key"])
    return not old or old.get("text") != new["text"]


def _stdin_tty():
    return sys.stdin.isatty()


def nothing_new(setup):
    """None, or what is known when the feature branch has no new authored work since the last finished review pass:
    the real tip (the newest non-merge commit that is not main, development or staging work, branchcheck.real_tip) is the
    same as the one last reviewed. Only a finished pass counts; an unfinished review carries on as before. Compares the
    reviewed commit (reviewed_through, else the setup's feature commit for an older review) with origin's feature branch,
    both through real_tip, so merging main, development or staging into the branch changes nothing."""
    pass_ = setup.get("pass") or {}
    b, repo = setup.get("branches") or {}, setup["repo"]["path"]
    reviewed = setup.get("reviewed_through") or (setup.get("shas") or {}).get("feature")
    if pass_.get("finished") is not True or not reviewed or not b.get("feature") or not b.get("main"):
        return None
    dev, tip = b.get("dev") or (), f"origin/{b['feature']}"
    try:
        now, before = branchcheck.real_tip(repo, tip, b["main"], dev), branchcheck.real_tip(repo, reviewed, b["main"], dev)
        if not now or now != before:
            return None
        info = git(repo, "log", "-1", "--format=%h%x00%s%x00%cs", now).stdout.strip().split("\0")
        count, names = branchcheck.merges_after(repo, now, tip, b["main"], dev)
    except (branchcheck.CheckError, OSError):
        return None
    return {"sha": info[0], "subject": info[1] if len(info) > 1 else "", "date": info[2] if len(info) > 2 else "",
            "merges": count, "merged": names}


def nothing_new_text(setup, note):
    done = (setup.get("review") or {}).get("date")
    text = (f"Nothing new to review: the last real commit {note['sha']} '{note['subject']}' ({note['date']}) was reviewed "
            + (f"on {done}." if done else "in the last review."))
    if note["merges"]:
        n = note["merges"]
        text += (f" {n} merge commit{'s' if n != 1 else ''}" + (f" ({', '.join(note['merged'])})" if note["merged"] else "")
                 + " came after it.")
    return text + " The step that settles the PR's comment threads belongs to a review pass, so it is skipped too."


def update_review_file_checks(setup):
    """Put the new branch checks into the "Branch checks" part of the last review file (best effort)."""
    name = (setup.get("review") or {}).get("file")
    path = os.path.join(review_dir(setup["key"]), name) if name else None
    if not path or not os.path.isfile(path) or setup.get("branch_checks") is None:
        return
    try:
        with open(path, errors="replace") as f:
            lines = f.read().split("\n")
        block = ["## Branch checks", ""] + branchcheck.markdown(setup["branch_checks"]["flags"]) + [""]
        start = next((i for i, l in enumerate(lines) if l.strip() == "## Branch checks"), None)
        if start is None:
            start = next((i for i, l in enumerate(lines) if l.startswith("## ")), None)
            if start is None:
                return
            end = start
        else:
            end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        with open(path, "w") as f:
            f.write("\n".join(lines[:start] + block + lines[end:]))
    except OSError:
        pass


def answer_nothing_new(setup, note):
    """The mechanical part (branch checks into setup.json, SETUP.md and the review file), then the message. True when the
    review should go on: only after a "y" at the terminal."""
    check_branches(setup)
    write_setup_md(setup)
    update_review_file_checks(setup)
    say(nothing_new_text(setup, note))
    if not _stdin_tty():
        say("Not asking (no terminal). Add --force to review again anyway.")
        return False
    if input("Review again anyway? [y/N] ").strip().lower() not in ("y", "yes"):
        return False
    focus = input("Anything specific you want checked? (Enter to skip) ").strip()
    if focus:
        setup["focus"] = focus
        save_setup(setup)
    return True


def update_review(setup, profile, rec, on_conflict):
    """Move an existing review worktree to the feature branch as pushed now, merge main again and redo the setup."""
    path = setup["worktree"]["path"]
    if git(path, "status", "--porcelain", "--untracked-files=no").stdout.strip():
        raise ReviewError(f"the review worktree {path} has uncommitted changes; clean it before resuming")
    setup["agent_stages"] = False   # back in the setup until it finishes again
    rec["base"] = f"origin/{base_name(setup)}"
    fm.save_run(setup["repo"]["common"], rec)
    # the author's new commits: the review branch moves to the feature branch again (local only, nothing pushed)
    return continue_from_merge(setup, profile, on_conflict, reset_to=f"origin/{setup['feature_branch']}")


def refresh_for_run(setup):
    """Before `review run`: fetch again. When the feature or main branch moved, the worktree is updated first, so the
    agents never review old code; else only the branch checks are redone. Returns 0 to go on, 3 when parked. A fetch
    that fails or a dirty worktree stops the run and leaves the setup as it was."""
    rp, wt, shas = setup["repo"], setup["worktree"], setup.get("shas") or {}
    branches = fetch_branches(setup)
    base = branches.get("base") or branches["main"]
    moved = [name for name, s in ((branches["feature"], "feature"), (base, "base"))
             if rev(rp["path"], f"origin/{name}") != shas.get(s)]
    if not moved:
        check_branches(setup)
        write_setup_md(setup)
        return 0
    say(f"{' and '.join(moved)} moved since the setup; updating the review worktree first")
    if not os.path.isfile(fm.run_json_path(rp["common"], wt["run_slug"])) or not os.path.isdir(wt.get("path") or ""):
        raise ReviewError(f"the review worktree is gone; run `workboy review resume {setup['key']}`")
    if git(wt["path"], "status", "--porcelain", "--untracked-files=no").stdout.strip():
        raise ReviewError(f"the review worktree {wt['path']} has uncommitted changes; clean it, then run again")
    rec = fm.load_run(rp["common"], wt["run_slug"])
    try:
        return update_review(setup, fm.load_profile(rp["profile"]), rec, setup.get("on_conflict") or DEFAULT_ON_CONFLICT)
    except fm.WorkboyError as e:
        fail(setup, e)
        raise


def then_agents(setup, rc, args):
    """After a finished setup, `start` and `resume` go on into the agent stages unless --setup-only."""
    if rc != 0 or getattr(args, "setup_only", False):
        if rc == 0:
            say(f"setup only; run the review with: workboy review run {setup['key']}")
        return rc
    import review_stages
    return review_stages.run_stages(setup)


def in_session(fn, args, profile):
    """Run one review command so that however it ends (done, parked, error, Ctrl-C, SIGTERM) the containers of the
    review's run are stopped; `review resume` and `review run` start them again."""
    import containers
    with containers.session("the review command ended"):
        return fn(args, profile)


FOCUS_HELP = ("something specific the reviewers must also check; kept in the review for later resumes. Asking for it "
              "means a new review, so the 'nothing new to review' check is skipped")
FORCE_HELP = ("review again even when no new work was pushed since the last finished review (without it, a review with "
              "nothing new stops, or asks at a terminal)")
HEAL_AI_HELP = ("when the automatic repair can not fix the review's files, let Haiku try on a copy of them "
                "(see `workboy heal --ai`)")


def add_parser(sub):
    """`workboy review start|resume|run|finish|verdicts|post`, registered by workboy.build_parser."""
    rv = sub.add_parser("review", help="set up a PR review in a fresh worktree").add_subparsers(dest="cmd", required=True)
    s = rv.add_parser("start", help="read the PR, make the worktree, merge main, check the branches, sort the changed files")
    s.add_argument("branch", help="the feature branch to review (may differ from the PR's source branch)")
    s.add_argument("pr", help="PR number or link (Azure DevOps or GitHub)")
    s.add_argument("--spec", help="the story or feature description: a file, or the text itself")
    s.add_argument("--checks", action="store_true", help="run style, static analysis and tests (off: CI runs them)")
    s.add_argument("--on-conflict", choices=ON_CONFLICT, default=DEFAULT_ON_CONFLICT,
                   help="auto (default): a script keeps both sides of every conflict, never parks; ask: park or Haiku, you "
                   "choose; park: wait for the author; haiku: Haiku resolves them")
    s.add_argument("--target", help="the branch the PR goes into, for the branch checks (default: the PR's target)")
    s.add_argument("--pivot", help="the throwaway merge branch to check (default: the PR's source branch, when it is not "
                   "the feature branch)")
    s.add_argument("--main", help="the main branch: merged into the review and diffed against (default: the `main_branch` "
                   "repo setting, else main, else master, else origin's default branch)")
    s.add_argument("--repo")
    s.add_argument("--dry-run", action="store_true", help="read the PR and print what would happen; create nothing")
    s.add_argument("--setup-only", action="store_true", help="stop after the setup; run the agents later with `review run`")
    s.add_argument("--fresh", action="store_true", help="start an existing review over (its setup.json is kept as a "
                   ".bak file); without it, an existing review is carried on")
    s.add_argument("--heal-ai", action="store_true", help=HEAL_AI_HELP)
    s.add_argument("--focus", help=FOCUS_HELP)
    s.add_argument("--force", action="store_true", help=FORCE_HELP)
    s.set_defaults(fn=lambda a, p: in_session(cmd_start, a, p))
    r = rv.add_parser("resume", help="fetch again and carry on from the merge; makes anything missing again "
                      "(setup from RECORD.md, worktree, stopped container, database)")
    r.add_argument("key")
    r.add_argument("--spec", help="a new story or feature description (a file, or the text itself); replaces the stored one")
    r.add_argument("--on-conflict", choices=ON_CONFLICT, default=None)
    for flag in ("--target", "--pivot", "--main"):
        r.add_argument(flag, help="as in `review start`; remembered for later resumes")
    r.add_argument("--repo")
    r.add_argument("--setup-only", action="store_true", help="stop after the setup")
    r.add_argument("--feature", help="the feature branch, when the review's files do not say it (a record made by hand)")
    r.add_argument("--pr", help="the PR number or link, when the review's files do not say it")
    r.add_argument("--heal-ai", action="store_true", help=HEAL_AI_HELP)
    r.add_argument("--focus", help=FOCUS_HELP)
    r.add_argument("--force", action="store_true", help=FORCE_HELP)
    r.set_defaults(fn=lambda a, p: in_session(cmd_resume, a, p))
    import review_stages
    n = rv.add_parser("run", help="(re)run the agent stages on a finished setup: change map, reviewers, deep check, "
                      "then CHANGES.md, REVIEW-<date>.md and RECORD.md")
    n.add_argument("key")
    n.add_argument("--repo")
    n.add_argument("--heal-ai", action="store_true", help=HEAL_AI_HELP)
    n.add_argument("--reparse", action="store_true",
                   help="call no model: read every stage's answer back from its saved log in steps/, then rebuild "
                        "CHANGES.md, REVIEW-<date>.md and RECORD.md")
    n.set_defaults(fn=lambda a, p: in_session(review_stages.cmd_run, a, p))
    import retry
    t = rv.add_parser("retry", help="get a stuck review going again: stop a hung or usage-limit-waiting review command "
                      "in another terminal, then carry on here from the first unfinished stage")
    t.add_argument("key")
    retry.add_arguments(t, "review command")
    t.set_defaults(fn=lambda a, p: retry.cmd_review_retry(a, p))
    import finishrun
    f = rv.add_parser("finish", help="clean the review up for good: containers, volumes, databases, worktree and run "
                      "folder go (logs are archived); the review's files in data/reviews/ stay")
    f.add_argument("key")
    finishrun.add_arguments(f)
    f.set_defaults(fn=lambda a, p: finishrun.cmd_finish(a, p))
    import review_post
    review_post.add_parsers(rv)   # `review verdicts` and `review post`
    return rv

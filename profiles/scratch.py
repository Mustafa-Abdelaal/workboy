"""Plain-git profile: no Docker, no databases. Used by the tests and for repos that need nothing else."""

import os
import sys
import time

NAME = "scratch"
DEFAULT_BASE = "HEAD"


def provision(fm, slug, base, branch, repo):
    main_dir, common = fm.resolve_repo(repo)
    base = base or DEFAULT_BASE
    branch = branch or f"feature/{slug}"
    wt = os.path.join(os.path.dirname(main_dir), f"{os.path.basename(main_dir)}-run-{slug}")
    old = fm.run_json_path(common, slug)
    if os.path.exists(old):
        if fm.load_run(common, slug).get("status") != "closed":
            raise fm.WorkboyError(f"run '{slug}' already recorded; remove it first")
        os.replace(old, os.path.join(os.path.dirname(old), time.strftime("run.closed-%Y%m%d-%H%M%S.json")))
    if os.path.exists(wt):
        raise fm.WorkboyError(f"{wt} already exists")
    if fm.git(main_dir, "rev-parse", "--verify", "-q", f"{base}^{{commit}}", check=False).returncode != 0:
        raise fm.WorkboyError(f"base '{base}' is not a known commit")
    branch_reused = fm.branch_exists_checked(main_dir, branch, base)
    if branch_reused:
        fm.git(main_dir, "worktree", "add", "-q", wt, branch)
    else:
        fm.git(main_dir, "worktree", "add", "-q", "-b", branch, wt, base)
    rec = {"slug": slug, "status": "running", "profile": NAME, "repo": main_dir, "git_common_dir": common,
           "path": wt, "branch": branch, "base": base, "branch_reused": branch_reused, "databases": {}, "container": "",
           "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    fm.save_run(common, rec)
    return rec


def check(fm, rec):
    return True, "OK (scratch profile has no databases)"


def teardown(fm, rec, force=False, delete_branch=False):
    wt, main_dir = rec["path"], rec["repo"]
    if os.path.isdir(wt):
        fm.git(main_dir, "worktree", "remove", *(["--force"] if force else []), wt)
    if delete_branch:
        fm.git(main_dir, "branch", "-D", rec["branch"], check=False)
    rec["status"] = "closed"
    rec["closed_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    fm.save_run(rec["git_common_dir"], rec)


def shell_argv(fm, rec, cmd):
    return ["sh", "-c", cmd]


def worker_tools(rec, run_dir):
    """(allowed tools, note for the prompt) of the `worker` preset."""
    return ["Read", "Edit", "Write", "Glob", "Grep", "Bash"], "Run commands with the Bash tool in the working directory."


def tool(fm, rec, name, args):
    """`workboy tool test|checks <slug> -- <command...>`: run the command the pipeline gives, in the worktree."""
    import subprocess
    if name not in ("test", "checks"):
        print(f"workboy tool: the scratch profile has no tool '{name}' (only test and checks)", file=sys.stderr)
        return 2
    if not args:
        print(f"workboy tool {name}: give the command to run after --", file=sys.stderr)
        return 2
    sys.stdout.flush()
    rc = subprocess.run(list(args), cwd=rec["path"]).returncode
    if name == "checks":
        print("CHECKS: PASS" if rc == 0 else "CHECKS: FAIL (tests)")
    return rc

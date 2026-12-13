"""Profile for repos whose own scripts are the command interface (no containers, no databases).

Everything repo-specific comes from the repo's settings file (data/repos/<name>.toml, else `.workboy.toml` in the
repo root): `tools` (name -> command), `env`, `allow`,
`test_lock_tools`. The worktree is a sibling folder `<repo>-run-<slug>` on branch `run/<slug>`, based on origin/main.
"""

import os
import shlex
import signal
import subprocess
import sys
import time

NAME = "scripts"
DEFAULT_BASE = "origin/main"
TEST_LOCK_NAME = "workboy-tests.lock"   # in the workboy state dir; one test process per machine
TEST_LOCK_WAIT_S = 1800                 # WORKBOY_TEST_LOCK_WAIT_S overrides
MIN_MEM_MB = 2000                       # WORKBOY_MIN_MEM_MB overrides
MEM_WAIT_S = 600                        # WORKBOY_MEM_WAIT_S overrides
TOOL_TIMEOUT_S = 2400                   # WORKBOY_TOOL_TIMEOUT_S overrides

READ_ONLY_TOOLS = ["Read", "Edit", "Write", "Glob", "Grep",
                   "Bash(git status:*)", "Bash(git diff:*)", "Bash(git log:*)", "Bash(git show:*)",
                   "Bash(git ls-files:*)", "Bash(ls:*)", "Bash(grep:*)", "Bash(rg:*)",
                   "Bash(head:*)", "Bash(tail:*)", "Bash(wc:*)"]


def config(fm, rec):
    import repoconfig
    cfg = fm.repo_config(rec["repo"]) or fm.repo_config(rec["path"])
    return cfg or repoconfig.empty()


def run_dir_of(fm, rec):
    return os.path.join(fm.runs_dir(rec["git_common_dir"]), rec["slug"])


def provision(fm, slug, base, branch, repo):
    main_dir, common = fm.resolve_repo(repo)
    base = base or DEFAULT_BASE
    branch = branch or f"run/{slug}"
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
        fm.git(main_dir, "worktree", "add", "-q", "--no-track", "-b", branch, wt, base)
    rec = {"slug": slug, "status": "running", "profile": NAME, "repo": main_dir, "git_common_dir": common,
           "path": wt, "branch": branch, "base": base, "branch_reused": branch_reused, "databases": {}, "container": "",
           "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    fm.save_run(common, rec)
    write_wrappers(fm, rec)
    return rec


def check(fm, rec):
    return True, "OK (scripts profile has no databases)"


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
    """Shell stages run on the host (cwd is the worktree); the config's env is set through env(1)."""
    env = config(fm, rec)["env"]
    return ["env", *[f"{k}={v}" for k, v in env.items()], "sh", "-c", cmd]


# ---------------------------------------------------------------- wrappers and worker permissions

def bindir(fm, rec):
    return os.path.join(run_dir_of(fm, rec), "bin")


def tool_wrapper_text(fm_path, rec, name):
    return ("#!/bin/sh\n"
            f"exec python3 {shlex.quote(fm_path)} tool {shlex.quote(name)} "
            f"{shlex.quote(rec['slug'])} --repo {shlex.quote(rec['repo'])} -- \"$@\"\n")


def write_wrappers(fm, rec):
    b = bindir(fm, rec)
    os.makedirs(b, exist_ok=True)
    fm_path = os.path.join(fm.HERE, "workboy.py")
    paths = []
    for name in config(fm, rec)["tools"]:
        p = os.path.join(b, name)
        with open(p, "w") as f:
            f.write(tool_wrapper_text(fm_path, rec, name))
        os.chmod(p, 0o755)
        paths.append(p)
    return paths


def worker_tools(rec, run_dir):
    """(allowed tools, note for the prompt): only the wrappers in <run>/bin, the read-only git set, and the config's `allow`."""
    import workboy as fm
    cfg = config(fm, rec)
    b = os.path.join(run_dir, "bin")
    rules = [f"Bash({b}/{n} *)" for n in cfg["tools"]]
    lines = "\n".join(f"- `{b}/{n} <args>`: runs `{c}` in the worktree" for n, c in cfg["tools"].items())
    note = ("Run the repo's commands only through these wrappers (they run in this run's worktree):\n" + lines
            if lines else "This repo defines no tool wrappers.")
    return rules + READ_ONLY_TOOLS + list(cfg["allow"]), note


# ---------------------------------------------------------------- `workboy tool`

def conf(name, default):
    import tooling
    return tooling.conf_seconds(name, default)


def tool(fm, rec, name, args):
    import tooling
    cfg = config(fm, rec)
    if name not in cfg["tools"]:
        known = ", ".join(cfg["tools"]) or "none"
        import repoconfig
        print(f"workboy tool: this repo has no tool '{name}' ({repoconfig.label(cfg)} defines: {known})", file=sys.stderr)
        return 2
    if rec.get("status") == "closed":
        raise fm.WorkboyError(f"run '{rec['slug']}' is closed")
    cmd = cfg["tools"][name] + "".join(" " + shlex.quote(a) for a in args)
    env = dict(os.environ, **cfg["env"])
    owner_cmd = "workboy tool {} {} --repo {} -- {}".format(name, rec["slug"], shlex.quote(rec["repo"]),
                                                          " ".join(shlex.quote(a) for a in args))
    fd = None
    try:
        if name in cfg["test_lock_tools"]:
            fd = tooling.acquire_lock(os.path.join(tooling.state_dir(), TEST_LOCK_NAME),
                                      conf("TEST_LOCK_WAIT_S", TEST_LOCK_WAIT_S))
            tooling.wait_for_memory(conf("MIN_MEM_MB", MIN_MEM_MB), conf("MEM_WAIT_S", MEM_WAIT_S), owner_cmd)
        sys.stdout.flush()
        sys.stderr.flush()
        p = subprocess.Popen(["sh", "-c", cmd], cwd=rec["path"], env=env, start_new_session=True)
        try:
            return p.wait(timeout=conf("TOOL_TIMEOUT_S", TOOL_TIMEOUT_S))
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            p.wait()
            print(f"workboy tool {name}: timed out after {int(conf('TOOL_TIMEOUT_S', TOOL_TIMEOUT_S))}s; stopped", file=sys.stderr)
            return 124
    except tooling.ToolError as e:
        print(f"workboy tool {name}: {e}", file=sys.stderr)
        return 2
    finally:
        if fd is not None:
            tooling.release_lock(fd)

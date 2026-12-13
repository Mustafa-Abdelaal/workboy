"""Stop a run's containers when the process that drives it ends, start them again when the run goes on, and find
containers left running by a run that is no longer alive (`workboy run reap`).

Stopping is `docker compose -p <project> stop`: the containers, their volumes, the run's databases and the worktree
all stay, so `workboy run resume` (and `review resume` / `review run`) only has to start them again. Removing them
for good is `workboy finish` (finishrun.py).

Only a compose project that workboy recorded for a run (run.json `project`, starting with the profile's
PROJECT_PREFIX) is ever touched. Every stop is one `container` line in the run's activity log. Nothing here raises:
stopping is a clean-up on the way out and must never hide the error that caused the exit.
"""

import contextlib
import fcntl
import glob
import json
import os
import signal
import sys
import threading

import activity
import runstatus
import workboy as fm

REVIEW_LOCK = "review.lock"

_session = None   # {"runs": {(common, slug): lock fd}} while a review command runs (see `session`)


# ---------------------------------------------------------------- which project, and is it ours

def prefix_of(rec):
    try:
        return getattr(fm.load_profile(rec.get("profile") or "pms"), "PROJECT_PREFIX", None)
    except Exception:
        return None


def project_of(rec):
    """The run's recorded compose project, or None when it has none or the name does not look like a run's."""
    p, pre = (rec or {}).get("project"), prefix_of(rec or {})
    if isinstance(p, str) and pre and p.startswith(pre) and len(p) > len(pre):
        return p
    return None


def log_target(rec, common=None):
    common = common or rec.get("git_common_dir")
    return activity.run_dir_of(common, rec["slug"]) if common and rec.get("slug") else None


# ---------------------------------------------------------------- stop / start

def stop(rec, why, common=None):
    """`docker compose stop` for the run's recorded project. Returns True when docker said it stopped. Never raises."""
    try:
        project = project_of(rec)
        if not project:
            return False
        cmd = ["docker", "compose", "-p", project]
        if rec.get("compose_file") and os.path.isfile(rec["compose_file"]):
            cmd += ["-f", rec["compose_file"]]
        p = fm.run(cmd + ["stop"], check=False)
        ok = p.returncode == 0
        activity.log(log_target(rec, common), "container",
                     f"containers stopped (compose project {project}): {why}" if ok
                     else f"could not stop containers (compose project {project}): {(p.stderr or '').strip()[-200:]}",
                     action="stop", project=project, reason=why, exit_code=p.returncode)
        return ok
    except Exception:
        return False


def stop_run(common, slug, why):
    """`stop` for a run known by its folder. A closed run (its containers already removed) is left alone."""
    try:
        rec = fm.load_run(common, slug)
    except Exception:
        return False
    if rec.get("status") == "closed":
        return False
    return stop(rec, why, common)


def ensure_up(common, slug):
    """Start the run's environment again (MySQL, its containers, missing databases) before the run goes on.
    Returns plain lines of what was done. Raises fm.WorkboyError when it cannot. A run without containers: []."""
    rec = fm.load_run(common, slug)
    if rec.get("status") == "closed" or not project_of(rec):
        return []
    return fm.heal_environment(fm.load_profile(rec.get("profile") or "pms"), rec)


# ---------------------------------------------------------------- exit on signals

@contextlib.contextmanager
def exit_on_signals():
    """While inside: SIGTERM and SIGHUP raise SystemExit, so `finally` blocks (and with them the container stop) run.
    The old handlers come back afterwards. Outside the main thread this does nothing (Python allows signals only there)."""
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    def bye(signum, frame):
        raise SystemExit(128 + signum)
    old = {}
    for sig in (signal.SIGTERM, signal.SIGHUP):
        try:
            old[sig] = signal.signal(sig, bye)
        except (ValueError, OSError):
            pass
    try:
        yield
    finally:
        for sig, h in old.items():
            with contextlib.suppress(ValueError, OSError, TypeError):
                signal.signal(sig, h)


# ---------------------------------------------------------------- review commands (foreground)

def review_lock_path(common, slug):
    return os.path.join(activity.run_dir_of(common, slug), REVIEW_LOCK)


def review_alive(common, slug):
    """True while a `workboy review start|resume|run` process holds the review's lock."""
    p = review_lock_path(common, slug)
    if not os.path.exists(p):
        return False
    try:
        fd = os.open(p, os.O_RDWR)
    except OSError:
        return False
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return False
    except OSError:
        return True
    finally:
        os.close(fd)


def track(common, slug):
    """Called when a review command binds to its run folder: inside `session`, remember the run (its containers are
    stopped when the command ends) and hold its lock (so `finish` and `reap` see it alive). Outside: nothing."""
    if _session is None or not common or not slug or (common, slug) in _session["runs"]:
        return
    fd = None
    try:
        os.makedirs(activity.run_dir_of(common, slug), exist_ok=True)
        fd = os.open(review_lock_path(common, slug), os.O_RDWR | os.O_CREAT, 0o644)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        if fd is not None:
            os.close(fd)
        fd = None
    if fd is not None:   # who holds it, so `workboy retry` can stop a hung review command
        with contextlib.suppress(OSError):
            import runstatus
            os.ftruncate(fd, 0)
            os.pwrite(fd, json.dumps(runstatus.this_process()).encode(), 0)
    _session["runs"][(common, slug)] = fd


def review_holder(common, slug):
    """The {"pid", "boot", "argv"} that the review command holding the lock wrote into it, or None."""
    try:
        with open(review_lock_path(common, slug)) as f:
            data = json.loads(f.read() or "null")
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and isinstance(data.get("pid"), int) else None


@contextlib.contextmanager
def session(why="the review command ended"):
    """Wrap one foreground review command: on any exit (return, error, Ctrl-C, SIGTERM) stop the containers of every
    run it bound to. Nested use is one session."""
    global _session
    if _session is not None:
        yield
        return
    _session = {"runs": {}}
    try:
        with exit_on_signals():
            yield
    finally:
        runs, _session = _session["runs"], None
        for (common, slug), fd in runs.items():
            stop_run(common, slug, why)
            if fd is not None:
                with contextlib.suppress(OSError):
                    os.close(fd)


# ---------------------------------------------------------------- is a run alive

def run_alive(common, slug):
    """True while the run's loop, its step process or a review command for it is running."""
    import engine
    try:
        if engine.loop_alive(common, slug) or review_alive(common, slug):
            return True
        p = engine.state_path(common, slug)
        if os.path.isfile(p):
            with open(p) as f:
                step = (json.load(f) or {}).get("step")
            if step and engine.step_alive(step):
                return True
    except Exception:
        return True   # cannot tell: treat it as alive, never stop what may be working
    return False


# ---------------------------------------------------------------- reap

def known_commons(repos=()):
    """Git common dirs of every repo with a run: the given repos, plus every repo_path in <data dir>/runs/*/status.json."""
    out = []
    paths = list(repos)
    for p in sorted(glob.glob(os.path.join(runstatus.runs_root(), "*", "status.json"))):
        try:
            with open(p) as f:
                rp = (json.load(f) or {}).get("repo_path")
            if isinstance(rp, str) and rp:
                paths.append(rp)
        except (OSError, ValueError, AttributeError):
            continue
    for path in paths:
        if not path or not os.path.isdir(path):
            continue
        try:
            _, common = fm.resolve_repo(path)
        except fm.WorkboyError:
            continue
        if common not in out:
            out.append(common)
    return out


def running_projects():
    """Compose project names of the running containers (`docker ps`). None when docker cannot be asked."""
    p = fm.run(["docker", "ps", "--format", '{{.Label "com.docker.compose.project"}}'], check=False)
    if p.returncode != 0:
        return None
    return {line.strip() for line in (p.stdout or "").splitlines() if line.strip()}


def reap(repos=(), dry_run=False, out=None):
    """Stop the running containers of recorded runs that nothing drives any more. Returns (stopped, kept) as lists of
    (project, why). A container whose project no run recorded is never looked at."""
    out = out or sys.stdout
    running = running_projects()
    if running is None:
        print("workboy: could not ask docker which containers run (`docker ps` failed)", file=out)
        return [], []
    stopped, kept = [], []
    for common in known_commons(repos):
        for rec in fm.all_runs(common):
            project = project_of(rec)
            if not project or project not in running:
                continue
            slug = rec.get("slug")
            import engine
            if not os.path.isfile(engine.state_path(common, slug)) and not rec.get("review"):
                kept.append((project, f"run '{slug}' is a hand-made worktree (`workboy worktree new`), not a run"))
                continue
            if run_alive(common, slug):
                kept.append((project, f"run '{slug}' is still running"))
                continue
            if dry_run:
                stopped.append((project, f"run '{slug}' is not running (dry run: not stopped)"))
                continue
            if stop(rec, "workboy run reap: nothing drives this run any more", common):
                stopped.append((project, f"run '{slug}' is not running"))
            else:
                kept.append((project, f"run '{slug}': docker compose stop failed"))
    return stopped, kept


def cmd_reap(args, profile=None):
    repos = [args.repo] if getattr(args, "repo", None) else []
    stopped, kept = reap(repos, dry_run=getattr(args, "dry_run", False))
    for project, why in stopped:
        fm.say(f"{'would stop' if args.dry_run else 'stopped'} {project}: {why}")
    for project, why in kept:
        fm.say(f"left running {project}: {why}")
    if not stopped and not kept:
        fm.say("no recorded run has containers running")
    return 0

"""`workboy retry <review key or run name>`: get a stuck review or build run going again, from this shell.

It always runs the script heal first (heal.py), then:
- a build run: engine.cmd_retry (a usage-limit wait, a dead or stopped loop, a parked run, a hung step or manager call).
- a review: when no command works on it, it carries on from the first unfinished stage (answers the unfinished pass
  already got at the same head commit are used again, see review_stages.Run.call_agent). When a command in another
  terminal holds it (hung, or waiting for the usage limit), that command is stopped first, after checking the process
  is that review command; a review whose agents wrote to their logs in the last two minutes needs --force.
The new process inherits this shell's environment, so a different CLAUDE_CONFIG_DIR set here is the one used.
`workboy run retry <slug>` and `workboy review retry <key>` are the same command for one kind only.
"""
import argparse
import glob
import os
import signal
import time

import workboy as fm

RECENT_S = 120   # a review whose agents wrote this recently is working, not stuck: --force needed to stop it


def add_arguments(p, what):
    p.add_argument("--force", action="store_true",
                   help=f"stop the {what} even when it wrote to its logs in the last two minutes (it may still be working)")
    p.add_argument("--heal-ai", action="store_true",
                   help="when the automatic repair cannot fix the files, let Haiku try (see `workboy heal --ai`)")
    p.add_argument("--repo", help="the repo of a build run (default: the current directory)")


def add_parser(sub):
    r = sub.add_parser("retry", help="get a stuck review or build run going again (usage-limit wait, dead or hung "
                       "process, parked run); repairs it first")
    r.add_argument("target", help="a review key (as in `workboy review run <key>`) or a run name (slug)")
    add_arguments(r, "review or run")
    r.set_defaults(fn=cmd_retry)


def is_review(target):
    import review as rv
    try:
        return os.path.isdir(rv.review_dir(target)) or os.path.isfile(rv.setup_path(target))
    except Exception:
        return False


def cmd_retry(args, profile=None):
    target = args.target
    if is_review(target):
        return review_retry(target, bool(args.force), bool(args.heal_ai), args.repo, profile)
    import engine
    return engine.cmd_retry(argparse.Namespace(slug=target, force=args.force, heal_ai=args.heal_ai, repo=args.repo))


def cmd_review_retry(args, profile=None):
    return review_retry(args.key, bool(args.force), bool(args.heal_ai), args.repo, profile)


# ---------------------------------------------------------------- reviews

def children_of(pid):
    """Every live descendant of `pid` (its agents' `claude` processes and their children), deepest last."""
    kids = {}
    for d in glob.glob("/proc/[0-9]*/stat"):
        try:
            with open(d) as f:
                rest = f.read().rsplit(")", 1)[1].split()
            kids.setdefault(int(rest[1]), []).append(int(d.split("/")[2]))
        except (OSError, IndexError, ValueError):
            pass
    out, todo = [], [pid]
    while todo:
        for c in kids.get(todo.pop(), []):
            if c not in out:
                out.append(c)
                todo.append(c)
    return out


def ancestors():
    out, pid = set(), os.getpid()
    while pid > 1 and pid not in out:
        out.add(pid)
        try:
            with open(f"/proc/{pid}/stat") as f:
                pid = int(f.read().rsplit(")", 1)[1].split()[1])
        except (OSError, IndexError, ValueError):
            break
    return out


def holder_pid(common, slug):
    """The pid of the review command holding the review's lock, after checking it is that command: same boot, still
    running, and its command line is the one it wrote into the lock. None when that cannot be shown."""
    import containers
    import engine
    h = containers.review_holder(common, slug)
    if not h:
        return None
    pid, words = h["pid"], [w for w in (h.get("argv") or []) if isinstance(w, str)]
    if pid in ancestors() or not engine.proc_running(pid, h.get("boot")):
        return None
    argv = engine.proc_argv(pid)
    if not words or any(w not in argv for w in words):
        return None
    return pid


def signal_all(pids, sig):
    for p in pids:
        try:
            os.kill(p, sig)
        except OSError:
            pass


def stop_review_command(common, slug, pid):
    """SIGTERM the review command and its agents (it then stops its containers and lets go of the lock); SIGKILL
    whatever is left after 30 seconds. True when the lock is free."""
    import containers
    import engine
    kids = children_of(pid)
    signal_all([pid] + kids, signal.SIGTERM)
    if engine.wait_until(lambda: not containers.review_alive(common, slug), 30):
        return True
    signal_all([pid] + kids + children_of(pid), signal.SIGKILL)
    return engine.wait_until(lambda: not containers.review_alive(common, slug), 5)


def newest_write(key, setup):
    import review as rv
    import engine
    d = rv.review_dir(key)
    return engine.newest_mtime(glob.glob(os.path.join(d, "steps", "*", "log")) + [rv.setup_path(key)])


def review_retry(key, force, heal_ai, repo, profile=None):
    import containers
    import review as rv
    import review_stages
    setup = rv.read_setup(key)
    status = (setup or {}).get("status")
    if status == "finished":
        fm.say(f"review {key} is finished and cleaned up (`workboy review finish`); there is nothing to retry")
        return 0
    if status == "reviewed":
        fm.say(f"review {key} is done: every stage ran and its review was written (REVIEW-<date>.md in "
               f"{rv.review_dir(key)}). Nothing is stuck. To review it again from the start, run: "
               f"workboy review run {key}")
        return 0
    if setup:
        common, slug = setup["repo"]["common"], setup["worktree"]["run_slug"]
        if containers.review_alive(common, slug):
            pid = holder_pid(common, slug)
            if pid is None:
                raise fm.WorkboyError(
                    f"another workboy command is working on review {key}, but it did not write down which process it "
                    "is (it was started by an older workboy), so it is not stopped from here. Stop it in its own "
                    f"terminal with Ctrl-C, then run: workboy retry {key}")
            waiting = setup.get("limit_until")
            age = time.time() - newest_write(key, setup)
            if not waiting and age < RECENT_S and not force:
                fm.say(f"review {key} is being worked on by process {pid}, and its agents wrote to their logs "
                       f"{int(age)} seconds ago, so it may still be working, not stuck. Look at it first: "
                       f"workboy dashboard, or the logs in {os.path.join(rv.review_dir(key), 'steps')}. To stop it "
                       f"anyway and carry on here, run: workboy retry {key} --force")
                return 1
            why = "it was waiting for the usage limit" if waiting else "it looked stuck"
            fm.say(f"stopping the review command in the other terminal (process {pid}; {why}); its finished stage "
                   "results are kept")
            if not stop_review_command(common, slug, pid):
                raise fm.WorkboyError(f"process {pid} did not let go of review {key}; stop it by hand "
                                      f"(kill {pid}), then run: workboy retry {key}")
    fm.say(f"carrying on review {key} here, in this terminal")
    return rv.in_session(review_stages.cmd_run,
                         argparse.Namespace(key=key, heal_ai=heal_ai, repo=repo, reparse=False), profile)

"""Generic building blocks of `workboy tool`: the machine-wide lock, memory checks, waiting, argument rules.

Pure functions where possible (clock, sleep and /proc/meminfo path are parameters) so tests need no waiting.
Nothing here knows about PMS; the profile calls these.
"""

import fcntl
import os
import re
import time


class ToolError(Exception):
    """A refusal or a failure of a safe tool command; the message is printed as is."""


def state_dir():
    """~/.local/state/workboy (WORKBOY_STATE_DIR overrides it, for tests)."""
    return os.environ.get("WORKBOY_STATE_DIR") or os.path.expanduser("~/.local/state/workboy")


def outbox_root():
    return os.path.join(state_dir(), "outbox")


def conf_seconds(name, default):
    """A wait or timeout in seconds; WORKBOY_<NAME> in the environment overrides the profile's default."""
    v = os.environ.get("WORKBOY_" + name)
    if v:
        try:
            return float(v)
        except ValueError:
            raise ToolError(f"WORKBOY_{name} must be a number of seconds, got {v!r}")
    return float(default)


def conf_limit(name):
    """An optional limit in seconds: WORKBOY_<NAME> when it is set, else None (wait with no end)."""
    v = os.environ.get("WORKBOY_" + name)
    if v is None or v.strip() == "":
        return None
    return conf_seconds(name, 0)


def conf_number(name, default):
    """A plain number; WORKBOY_<NAME> in the environment overrides the default."""
    v = os.environ.get("WORKBOY_" + name)
    if v:
        try:
            return float(v)
        except ValueError:
            raise ToolError(f"WORKBOY_{name} must be a number, got {v!r}")
    return float(default)


def say_now(msg):
    """Print a status line at once: a buffered line would not reach the step's log, and a quiet log looks like a stall."""
    print(msg, flush=True)


def _waited(start, clock):
    return int(clock() - start)


# ---------------------------------------------------------------- memory and load (the start gate)

def mem_available_mb(meminfo="/proc/meminfo"):
    with open(meminfo) as f:
        for line in f:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) // 1024
    raise ToolError("MemAvailable not found in /proc/meminfo")


def load_1min(loadavg="/proc/loadavg"):
    """The 1-minute load average of the machine."""
    try:
        with open(loadavg) as f:
            return float(f.read().split()[0])
    except (OSError, ValueError, IndexError):
        return os.getloadavg()[0]


def cpu_count():
    try:
        return max(1, len(os.sched_getaffinity(0)))
    except (AttributeError, OSError):
        return max(1, os.cpu_count() or 1)


def start_gate_problem(have_mb, min_mb, load, cpus, max_load_per_core):
    """'' when a heavy command may start, else what it still waits for (with the current numbers). Pure."""
    why = []
    if have_mb < min_mb:
        why.append(f"free memory {have_mb} MB, need {int(min_mb)} MB")
    if max_load_per_core is not None:
        per_core = load / max(1, cpus)
        if per_core > max_load_per_core:
            why.append(f"load per core {per_core:.2f} ({load:.2f} on {cpus} cores), need at most {max_load_per_core:.2f}")
    return "; ".join(why)


def wait_for_start(min_mb, max_load_per_core, owner_cmd, wait_s=None, meminfo="/proc/meminfo", loadavg=None, cpus=None,
                   sleep=time.sleep, clock=time.time, say=say_now, interval=15.0, report_every=60.0):
    """The start gate of a heavy command (tests, PHPStan): block until MemAvailable >= min_mb AND the 1-minute load
    average per CPU is at most max_load_per_core (None skips the load check). Polls every `interval` seconds and prints
    one status line a minute. With no `wait_s` it waits as long as it takes; with one it fails after wait_s and names
    the command the owner can run later. `loadavg` and `cpus` are callables (tests inject them). Returns the free MB."""
    start = clock()
    end = None if wait_s is None else start + wait_s
    told_at = None
    while True:
        have = mem_available_mb(meminfo)
        load = (loadavg or load_1min)() if max_load_per_core is not None else 0.0
        n = (cpus or cpu_count)() if max_load_per_core is not None else 1
        why = start_gate_problem(have, min_mb, load, n, max_load_per_core)
        if not why:
            if told_at is not None:
                say(f"start gate open after {_waited(start, clock)}s: {have} MB free")
            return have
        if end is not None and clock() >= end:
            raise ToolError(f"the machine is still busy after waiting {int(wait_s)}s ({why}); "
                            f"nothing was run. Run it yourself later with:\n  {owner_cmd}")
        if told_at is None or clock() - told_at >= report_every:
            limit = f", up to {int(wait_s)}s" if wait_s is not None else ", no time limit"
            say(f"waiting to start ({why}; waited {_waited(start, clock)}s{limit})")
            told_at = clock()
        sleep(interval if end is None else min(interval, max(0.0, end - clock())))


def wait_for_memory(min_mb, wait_s, owner_cmd, meminfo="/proc/meminfo", sleep=time.sleep, clock=time.time, say=say_now,
                    interval=15.0):
    """Memory only, with a limit (the `scripts` profile): the start gate without the load check."""
    return wait_for_start(min_mb, None, owner_cmd, wait_s=wait_s, meminfo=meminfo, sleep=sleep, clock=clock, say=say,
                          interval=interval)


def phpstan_workers(mem_mb, cap=4, per_worker_mb=1536, reserve_mb=1000):
    """min(cap, floor((available - reserve) / per worker)), at least 1."""
    return max(1, min(cap, (mem_mb - reserve_mb) // per_worker_mb))


# ---------------------------------------------------------------- lock

def acquire_lock(path, wait_s=None, sleep=time.sleep, clock=time.time, say=say_now, interval=2.0, report_every=60.0):
    """Take an exclusive flock on `path`. With no wait_s it waits as long as it takes (one status line a minute);
    with one it fails after wait_s. Returns the open fd (close it to release)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    start = clock()
    end = None if wait_s is None else start + wait_s
    told_at = None
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return fd
        except OSError:
            pass
        if end is not None and clock() >= end:
            os.close(fd)
            raise ToolError(f"another test run holds the machine-wide test lock ({path}); waited {int(wait_s)}s and gave up. "
                            "Only one test process may run on this machine at a time (they share one test database). "
                            "Try again later.")
        if told_at is None or clock() - told_at >= report_every:
            limit = f"up to {int(wait_s)}s" if wait_s is not None else "no time limit"
            say(f"waiting for the machine-wide test lock (another test run is active; waited {_waited(start, clock)}s, {limit})")
            told_at = clock()
        sleep(interval if end is None else min(interval, max(0.0, end - clock())))


def release_lock(fd):
    try:
        fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def wait_until(predicate, wait_s, what, sleep=time.sleep, clock=time.time, say=say_now, interval=5.0, report_every=60.0):
    """Wait while predicate() returns a non-empty reason (one status line a minute). wait_s None waits as long as it
    takes; a number fails with `what` after that many seconds."""
    start = clock()
    end = None if wait_s is None else start + wait_s
    told_at = None
    while True:
        reason = predicate()
        if not reason:
            return
        if end is not None and clock() >= end:
            raise ToolError(f"{what}: still busy after {int(wait_s)}s ({reason}); nothing was run")
        if told_at is None or clock() - told_at >= report_every:
            say(f"waiting: {reason} (waited {_waited(start, clock)}s)")
            told_at = clock()
        sleep(interval if end is None else min(interval, max(0.0, end - clock())))


# ---------------------------------------------------------------- argument rules

def test_args_problem(args):
    """None, or why `tool test` refuses these arguments. A run needs --group, --filter or a path under tests/."""
    narrow = False
    for i, a in enumerate(args):
        if a == "--parallel" or a.startswith("--parallel=") or a == "-p":
            return "--parallel is not allowed (tests share one database)"
        if a in ("--env", "-e") or a.startswith("--env="):
            return "--env is set by the tool; do not pass it"
        if a == "--testsuite" or a.startswith("--testsuite="):
            return "--testsuite runs a whole suite; use --group, --filter or a path under tests/"
        if re.match(r"^--(group|filter)(=.+)?$", a):
            if a in ("--group", "--filter"):
                if i + 1 >= len(args) or args[i + 1].startswith("-"):
                    return f"{a} needs a value"
            narrow = True
        elif not a.startswith("-"):
            prev = args[i - 1] if i else ""
            if prev in ("--group", "--filter", "--exclude-group"):
                continue
            if re.match(r"^(\./)?tests/[^.].*", a) and ".." not in a.split("/") and a.rstrip("/") != "tests":
                narrow = True
            else:
                return f"'{a}' is not a path under tests/ (give a test file or folder, e.g. tests/Unit/FooTest.php)"
    if not narrow:
        return ("refusing to run: give at least one of --group=<name>, --filter=<name> or a path under tests/. "
                "The whole suite is never run through this tool.")
    return None


ARTISAN_ALLOWED = re.compile(r"^(make:[A-Za-z0-9:_-]+|route:list)$")


def artisan_problem(args):
    if not args:
        return "give an artisan command: only make:* and route:list are allowed"
    if not ARTISAN_ALLOWED.match(args[0]):
        return f"artisan command '{args[0]}' is not allowed: only make:* and route:list can be run here"
    return None


def pint_problem(args):
    bad = [a for a in args if a != "--test"]
    if bad:
        return f"pint takes no arguments except --test (got {' '.join(bad)})"
    return None


def phpstan_problem(args):
    for a in args:
        if re.match(r"^--?(generate-baseline|b)\b", a) or a in ("-c", "--configuration") or a.startswith("--configuration=") \
                or a.startswith("--memory-limit") or a.startswith("--error-format=baseline"):
            return f"phpstan argument '{a}' is not allowed (the tool sets configuration and memory itself; the baseline is never touched)"
    return None

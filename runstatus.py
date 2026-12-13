"""data/runs/: one status.json per run in the owner's data folder, so one place (a future dashboard) sees every run.

A run's real state stays in <repo>/.git/workboy/runs/<slug>/state.json. On every state change the engine also writes
<data dir>/runs/<repo>-<slug>/status.json here (`write`). It is written atomically (temp file in the same folder, then
rename), and a failure here never reaches the run: `write` catches everything and logs one line.

The data folder is `WORKBOY_DATA_DIR`, else ~/Projects/workboy/data (`data_dir`).

States: running, waiting (for the owner), usage_limit (waiting for a Claude usage limit to reset), parked, failed,
stopped, done, finished, and stopped_unexpectedly. The last one is never written: the process that drives a run (a
build's loop, a review command) cannot write it when it dies, so `live` works it out when status.json is READ, from the
`process` it names (pid, boot, command line). Every status that is not finished carries `retry_command`
(`workboy retry <id>`), and `waiting_for` says in plain words what the run waits for.
"""

import datetime
import json
import os
import sys
import tempfile

import activity
import runsdoc

DEFAULT_DATA_DIR = "~/Projects/workboy/data"
QUESTION_MAX = 300
FAILED_PARK_KINDS = ("engine_error", "died")   # parked by a crash, not by a decision the run needs


def data_dir():
    """The owner's data folder: WORKBOY_DATA_DIR, else ~/Projects/workboy/data."""
    return os.path.expanduser(os.environ.get("WORKBOY_DATA_DIR") or DEFAULT_DATA_DIR)


def runs_root():
    return os.path.join(data_dir(), "runs")


def repo_path_of(common):
    """The main clone of a git common dir (its parent when the common dir is <repo>/.git)."""
    common = os.path.abspath(common)
    return runsdoc.main_checkout(common) or os.path.dirname(common)


def status_path(common, slug):
    return os.path.join(runs_root(), f"{os.path.basename(repo_path_of(common))}-{slug}", "status.json")


def iso(epoch):
    if not epoch:
        return None
    return datetime.datetime.fromtimestamp(float(epoch)).astimezone().isoformat(timespec="seconds")


def state_of(st):
    """The engine's status mapped to running, waiting, parked, failed, done, stopped or finished (cleaned up by
    `workboy finish`)."""
    s = st.get("status")
    if s == "parked":
        return "failed" if st.get("park_kind") in FAILED_PARK_KINDS else "parked"
    if s == "paused":   # waiting for a usage limit to reset; it goes on by itself
        return "usage_limit"
    if s in ("running", "waiting", "done", "stopped", "finished"):
        return s
    return str(s or "unknown")


def cost_of(st):
    """Cost so far: every finished step, plus the running step's estimate."""
    total = sum((h.get("cost") or 0.0) for h in st.get("history") or [])
    meter = (st.get("step") or {}).get("meter") or {}
    total += meter.get("cost") or 0.0
    return round(total, 4)


def log_of(st):
    """The live log of the running step, else the log of the last step that ran (None when there is no such file)."""
    candidates = [(st.get("step") or {}).get("log")]
    candidates += [h.get("log") for h in reversed(st.get("history") or [])][:1]
    for p in candidates:
        if p and os.path.isfile(p):
            return p
    return None


def activity_of(st):
    """The run's activity.jsonl (activity.py) when it has one, else None."""
    p = os.path.join(activity.run_dir_of(st["common"], st["slug"]), activity.FILE)
    return p if os.path.isfile(p) else None


def stage_of(st):
    sid = st.get("stage")
    if not sid:
        return None
    entry = {"rec": {}, "state": st}
    words = runsdoc.stage_words(entry)
    if st.get("status") == "paused":
        words += ", " + runsdoc.status_words(entry)
    return {"name": sid, "description": words}


def resume_command(st, slug, repo_path):
    if "resume_command" in st:   # a run not driven by the engine (a review) names its own command, or None
        return st["resume_command"]
    s, wf = st.get("status"), st.get("waiting_for") or {}
    tail = f" --repo {repo_path}"
    if s in ("parked", "stopped"):
        return f"workboy run resume {slug}{tail}"
    if s == "waiting" and wf.get("kind") == "approve":
        return f"workboy run approve {slug}{tail}"
    if s == "waiting":
        return f'workboy run answer {slug} "..."{tail}'
    return None


def retry_command(st, slug, repo_path):
    if "retry_command" in st:   # a review names its own
        return st["retry_command"]
    return f"workboy retry {slug} --repo {repo_path}"


def waiting_words(st, slug, repo_path, question=None):
    """What the run waits for, in plain words with the command to run (None when it waits for nothing)."""
    import usagelimit
    s, wf = st.get("status"), st.get("waiting_for") or {}
    if s == "paused":
        until = st.get("pause_until")
        if not until:
            return f"Claude's usage limit to reset; to go on now, run: {retry_command(st, slug, repo_path)}"
        return usagelimit.waiting_words(until, retry_command(st, slug, repo_path))
    if s == "waiting" and wf.get("kind") == "approve":
        return f"your approval at a gate; when you are happy with the work so far, run: workboy run approve {slug} --repo {repo_path}"
    if s == "waiting":
        return f'your answer to its question ({question or "see the question file"}); run: workboy run answer {slug} "your answer" --repo {repo_path}'
    return None


def process_of(st):
    """The process that drives the run, for `live`: a build's loop, or the review command."""
    if st.get("process"):
        return st["process"]
    lp = st.get("loop") or {}
    if lp.get("pid"):
        return {"pid": lp["pid"], "boot": lp.get("boot"), "argv": ["_loop", st.get("slug")]}
    return None


def build(st, run_rec=None, updated=None):
    """status.json's content for a run state (and its run.json record when known)."""
    slug, rec = st["slug"], run_rec or {}
    repo_path = repo_path_of(st["common"])
    wf = st.get("waiting_for") or {}
    question = None
    if st.get("status") == "waiting":
        question = (runsdoc.question_text(wf, QUESTION_MAX) if wf.get("kind") == "answer" else "") or wf.get("text") or None
    vars_ = st.get("vars") or {}
    state = state_of(st)
    closed = rec.get("status") == "closed"
    return {
        "id": slug,
        "repo": os.path.basename(repo_path),
        "repo_path": repo_path,
        "kind": st.get("kind") or "build",
        "title": vars_.get("ticket_slug") or slug,
        "stage": stage_of(st),
        "state": state,
        "park_reason": st.get("park_reason") if st.get("status") == "parked" else None,
        "waiting_question": question,
        "started": iso(st.get("created")),
        "updated": iso(updated or datetime.datetime.now().timestamp()),
        "cost_usd": cost_of(st),
        "worktree": rec.get("path"),
        "log": log_of(st),
        "activity": activity_of(st),
        "resume_command": resume_command(st, slug, repo_path),
        "retry_command": None if closed or state in ("done", "finished") else retry_command(st, slug, repo_path),
        "waiting_for": waiting_words(st, slug, repo_path, question),
        "pause_until": iso(st.get("pause_until")) if st.get("status") == "paused" else None,
        "process": process_of(st) if state in ("running", "usage_limit") else None,
        "closed": closed,
    }


def boot_id():
    try:
        with open("/proc/sys/kernel/random/boot_id") as f:
            return f.read().strip()
    except OSError:
        return ""


def process_alive(proc):
    """True while the process named in status.json runs: same boot, live and not a zombie, and its command line holds
    every word of `argv`. None when it cannot be told (no process named)."""
    if not isinstance(proc, dict) or not isinstance(proc.get("pid"), int):
        return None
    pid = proc["pid"]
    if proc.get("boot") and proc["boot"] != boot_id():
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    try:
        with open(f"/proc/{pid}/stat") as f:
            if f.read().rsplit(")", 1)[1].split()[0] == "Z":
                return False
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            argv = [a.decode("utf-8", "replace") for a in f.read().split(b"\0") if a]
    except (OSError, IndexError):
        return False
    return all(w in argv for w in proc.get("argv") or [])


def this_process():
    """This process, as `process` for status.json (a review command writes its own status)."""
    try:
        with open(f"/proc/{os.getpid()}/cmdline", "rb") as f:
            argv = [a.decode("utf-8", "replace") for a in f.read().split(b"\0") if a]
    except OSError:
        argv = []
    return {"pid": os.getpid(), "boot": boot_id(), "argv": argv[1:4]}


def live(status):
    """status.json as read, with a dead driver shown: a running or usage-limit run whose process is gone becomes
    `stopped_unexpectedly`, with `workboy retry` as what to do. Returns a new dict; never raises."""
    try:
        if status.get("state") not in ("running", "usage_limit") or process_alive(status.get("process")) is not False:
            return status
        out = dict(status)
        out["state"] = "stopped_unexpectedly"
        cmd = status.get("retry_command") or f"workboy retry {status.get('id')}"
        out["waiting_for"] = (f"nothing: the process that drives it stopped unexpectedly (a crash, a kill or a restart). "
                              f"Start it again with: {cmd}")
        out["pause_until"] = None
        return out
    except Exception:
        return status


def write_atomic(path, data):
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".status-", suffix=".tmp", dir=d)
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, indent=2)
            f.write("\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _run_rec(common, slug):
    try:
        with open(os.path.join(common, "workboy", "runs", slug, "run.json")) as f:
            rec = json.load(f)
        return rec if isinstance(rec, dict) else {}
    except (OSError, ValueError):
        return {}


def write(st, err=None):
    """Write the run's status.json. Never raises: a problem becomes one log line. Returns the path, or None."""
    try:
        path = status_path(st["common"], st["slug"])
        write_atomic(path, build(st, _run_rec(st["common"], st["slug"])))
        return path
    except Exception as e:   # the data folder is a convenience; it must never stop a run
        try:
            print(f"workboy: could not write the run status into {runs_root()}: {e}", file=err or sys.stderr)
        except Exception:
            pass
        return None


def write_from_disk(common, slug, err=None):
    """`write` for a run known only by its folder (no-op when it has no pipeline state). Never raises."""
    try:
        with open(os.path.join(common, "workboy", "runs", slug, "state.json")) as f:
            st = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(st, dict):
        return None
    st.setdefault("common", common)
    st.setdefault("slug", slug)
    return write(st, err)

"""`workboy dashboard`: a small page over the owner's data folder, served on 127.0.0.1 only.

    workboy dashboard [start] [--port N] [--no-browser]   start it in the background (or reuse the running one), open it
    workboy dashboard status                              whether it runs, and its link
    workboy dashboard stop

One stdlib process (`http.server` with a thread per request). It sleeps until a file in data/ changes: on Linux an
inotify watch per folder wakes it (no work at all while nothing changes), elsewhere a scan of file times every second.
Changes reach the page as Server-Sent Events (`/events`). The server only hands out raw files and JSON; the browser
renders the Markdown with the vendored marked.js (dashboard/marked.min.js) and an allowlist sanitiser in app.js.

Safety, since any website the owner visits can send requests to localhost:
- a random token, made at start, opens the page (`/?token=`, or a one-time code `/?code=` that the CLI asks for, so the
  token never sits on the browser's command line). The page keeps it in memory and the tab's sessionStorage, takes it
  out of the address bar, and sends it as the `X-Workboy-Token` header on every request, else 403. Only the SSE stream
  (`/events`) also takes `?token=`, since EventSource can't set headers. No cookie: browsers share cookies across
  every port of 127.0.0.1, so any other local server would receive it. The static files (our own code) and the empty
  page shell need no token. Every reply says `Referrer-Policy: no-referrer` and `Cache-Control: no-store`.
- the Host header must be 127.0.0.1:<port> or localhost:<port> (DNS rebinding); a POST's Origin, when sent, as well.
- file paths are resolved (symlinks too) and must stay inside data/; .git and the dashboard's own files are hidden.
- editing a Markdown file (POST /api/file/save) writes only an existing .md inside data/ (symlinks resolved), only when
  it still holds what the page loaded (its sha256), and atomically (temp file, then rename).
- buttons call fixed functions (engine.cmd_stop, cmd_resume, cmd_approve, cmd_answer, review_post.set_verdict,
  review_post.cmd_post) with checked arguments; no shell is ever built from request text.
- posting a review needs the `review post --dry-run` preview first, then a typed `yes`; the post only goes ahead when
  the real run prints the very preview the owner read (a hash of it), and cmd_post still re-checks the PR's commit.

Its pid, port and token live in data/.dashboard.json (mode 600), its log in data/.dashboard.log.
"""

import argparse
import collections
import contextlib
import datetime
import hashlib
import hmac
import http.server
import io
import json
import os
import re
import secrets
import select
import signal
import socket
import struct
import subprocess
import sys
import threading
import time
import types
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import activity  # noqa: E402
import logview  # noqa: E402
import runstatus  # noqa: E402
import steplog  # noqa: E402

STATIC_DIR = os.path.join(HERE, "dashboard")
STATIC = {"app.js": "text/javascript; charset=utf-8", "app.css": "text/css; charset=utf-8",
          "marked.min.js": "text/javascript; charset=utf-8"}
STATE_NAME = ".dashboard.json"
LOG_NAME = ".dashboard.log"
DEFAULT_PORT = 8765
TOKEN_ENV = "WORKBOY_DASHBOARD_TOKEN"
MAX_FILE = 4_000_000            # bytes of one file the page may open
MAX_BODY = 256_000              # bytes of one POST body
LOG_TAIL = 64_000               # bytes of a run's log sent at once
QUIET_FLAG_S = 300              # a running step whose log has not grown this long is shown amber on the page
WRITE_LOCK = threading.Lock()   # one Markdown save at a time, so the stale-file check and the rename are one step
FOLDER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
REVIEW_NAME_RE = re.compile(r"^REVIEW-\d{4}-\d{2}-\d{2}(?:-\d+)?\.md$")
STATE_WORDS = {"running": "running", "waiting": "waiting for you", "parked": "parked", "failed": "failed",
               "done": "done", "stopped": "stopped", "finished": "finished",
               "usage_limit": "waiting for usage limit", "stopped_unexpectedly": "stopped unexpectedly"}
FINISH_STATES = ("parked", "stopped", "done", "failed")   # a run in one of these gets the Finish button
CSP = ("default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; "
       "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
ACTION_LOCK = threading.Lock()  # one button at a time: actions print through a swapped sys.stdout


class Refused(Exception):
    """A request the dashboard will not serve: (HTTP status, message)."""

    def __init__(self, status, msg):
        super().__init__(msg)
        self.status = status


def say(msg):
    print(msg, flush=True)


def data_dir():
    return runstatus.data_dir()


def state_path(root=None):
    return os.path.join(root or data_dir(), STATE_NAME)


def log_path(root=None):
    return os.path.join(root or data_dir(), LOG_NAME)


# ---------------------------------------------------------------- files inside data/

def hidden(name):
    """Names the page never shows or opens: git's folder and the dashboard's own state and log."""
    return name == ".git" or name.startswith(".dashboard")


def safe_path(root, rel):
    """The real path of `rel` (a path relative to data/) when it stays inside data/ after resolving symlinks and is
    not hidden; Refused(403) otherwise."""
    if not isinstance(rel, str) or not rel or "\x00" in rel or rel.startswith(("/", "~", "\\")):
        raise Refused(403, "path outside the data folder")
    parts = [p for p in rel.replace("\\", "/").split("/") if p not in ("", ".")]
    if not parts or any(p == ".." or hidden(p) for p in parts):
        raise Refused(403, "path outside the data folder")
    base = os.path.realpath(root)
    full = os.path.realpath(os.path.join(base, *parts))
    if full == base or os.path.commonpath([base, full]) != base:
        raise Refused(403, "path outside the data folder")
    if any(hidden(p) for p in os.path.relpath(full, base).split(os.sep)):
        raise Refused(403, "path outside the data folder")
    return full


def walk(root):
    """{relative path: (mtime_ns, size)} for every visible file under root. Folders are not followed through symlinks."""
    out, stack = {}, [""]
    while stack:
        rel = stack.pop()
        try:
            it = os.scandir(os.path.join(root, rel) if rel else root)
        except OSError:
            continue
        with it:
            for e in it:
                if hidden(e.name):
                    continue
                r = f"{rel}/{e.name}" if rel else e.name
                try:
                    if e.is_dir(follow_symlinks=False):
                        stack.append(r)
                        continue
                    s = e.stat(follow_symlinks=False)
                except OSError:
                    continue
                out[r] = (s.st_mtime_ns, s.st_size)
    return out


def tree(root):
    return [{"path": p, "mtime": m / 1e9, "size": s} for p, (m, s) in sorted(walk(root).items())]


def read_file(root, rel):
    full = safe_path(root, rel)
    if not os.path.isfile(full):
        raise Refused(404, "no such file")
    if os.path.getsize(full) > MAX_FILE:
        raise Refused(413, f"the file is over {MAX_FILE // 1_000_000} MB; open it in an editor")
    with open(full, "rb") as f:
        return f.read()


def content_hash(data):
    return hashlib.sha256(data).hexdigest()


def write_md(root, rel, text, base_hash):
    """Save the page's edit of a Markdown file in data/. Only an existing .md file inside data/ (symlinks resolved, so a
    link pointing out is refused), only when the file still holds what the page loaded (`base_hash`, the sha256 the
    page got with the file), and atomically: a temp file in the same folder, then a rename over the real file."""
    if not isinstance(rel, str) or not rel.lower().endswith(".md"):
        raise Refused(403, "only Markdown (.md) files can be edited here")
    full = safe_path(root, rel)
    if not full.lower().endswith(".md"):
        raise Refused(403, "only Markdown (.md) files can be edited here")
    if not os.path.isfile(full):
        raise Refused(404, "no such file")
    if not isinstance(text, str):
        raise Refused(400, "the text is missing")
    data = text.encode("utf-8")
    if len(data) > MAX_FILE:
        raise Refused(413, f"the text is over {MAX_FILE // 1_000_000} MB")
    if not isinstance(base_hash, str) or not re.fullmatch(r"[0-9a-f]{64}", base_hash):
        raise Refused(400, "the edit does not say which version of the file it started from; reload the file")
    import tempfile
    with WRITE_LOCK:
        with open(full, "rb") as f:
            now = f.read()
        if not hmac.compare_digest(content_hash(now), base_hash):
            raise Refused(409, "the file changed on disk since you opened it, so nothing was saved. Copy your text "
                               "somewhere, reload the file, and make your edit again.")
        mode = os.stat(full).st_mode & 0o777
        fd, tmp = tempfile.mkstemp(prefix=".dashboard-edit-", suffix=".tmp", dir=os.path.dirname(full))
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.chmod(tmp, mode)
            os.replace(tmp, full)
        except BaseException:
            with contextlib.suppress(OSError):
                os.unlink(tmp)
            raise
    return {"hash": content_hash(data), "mtime": os.path.getmtime(full), "size": len(data)}


# ---------------------------------------------------------------- runs (data/runs/*/status.json)

def actions_for(st):
    """The buttons a run gets. Only engine runs (kind build) have them: a review run is driven by `workboy review`."""
    if (st.get("kind") or "build") != "build" or st.get("closed") or not st.get("repo_path"):
        return []
    state, cmd = st.get("state"), st.get("resume_command") or ""
    acts = []
    if state in ("parked", "failed", "stopped", "stopped_unexpectedly"):
        acts.append("resume")
    if state in ("running", "waiting", "usage_limit"):
        acts.append("stop")
    if state == "waiting" and " run approve " in f" {cmd} ":
        acts.append("approve")
    if state == "waiting" and " run answer " in f" {cmd} ":
        acts.append("answer")
    return acts


def read_status(root, folder):
    if not FOLDER_RE.match(folder or ""):
        raise Refused(400, "bad run name")
    path = os.path.join(root, "runs", folder, "status.json")
    try:
        with open(path) as f:
            st = json.load(f)
    except FileNotFoundError:
        raise Refused(404, f"no run {folder}")
    except (OSError, ValueError) as e:
        raise Refused(500, f"runs/{folder}/status.json cannot be read: {e}")
    if not isinstance(st, dict):
        raise Refused(500, f"runs/{folder}/status.json is not an object")
    return runstatus.live(st)   # a driver that died shows as "stopped unexpectedly"


def state_words(st, state):
    if state == "usage_limit" and st.get("pause_until"):
        try:
            import usagelimit
            t = datetime.datetime.fromisoformat(st["pause_until"]).timestamp()
            return f"waiting for usage limit until {usagelimit.clock(t)}"
        except (ValueError, TypeError):
            pass
    return STATE_WORDS.get(state, state)


def run_row(folder, st):
    stage = st.get("stage")
    if isinstance(stage, dict):
        stage = stage.get("description") or stage.get("name")
    state = st.get("state") or "unknown"
    return {
        "folder": folder, "id": st.get("id") or folder, "repo": st.get("repo"), "repo_path": st.get("repo_path"),
        "kind": st.get("kind") or "build", "title": st.get("title") or st.get("id") or folder, "stage": stage,
        "state": state, "state_words": state_words(st, state), "park_reason": st.get("park_reason"),
        "waiting_for": st.get("waiting_for"), "pause_until": st.get("pause_until"),
        "retry_command": st.get("retry_command"),
        "waiting_question": st.get("waiting_question"), "started": st.get("started"), "updated": st.get("updated"),
        "cost_usd": st.get("cost_usd"), "worktree": st.get("worktree"), "log": st.get("log"),
        "has_activity": bool(st.get("activity")),
        "resume_command": st.get("resume_command"), "closed": bool(st.get("closed")), "actions": actions_for(st),
        "can_finish": can_finish(st), "can_retry": can_retry(st),
    }


def can_retry(st):
    """The Retry button: on every run or review that is not finished (the same rule as `retry_command` in status.json)."""
    return bool(st.get("retry_command")) and not st.get("closed") and st.get("state") not in ("done", "finished")


def can_finish(st):
    """Finish (finishrun.py) is offered for a run or review that is parked, stopped, done or failed; never while it runs."""
    return st.get("state") in FINISH_STATES and isinstance(st.get("repo_path"), str) and bool(st["repo_path"])


def load_runs(root):
    """Every run under data/runs/, newest update first. A status.json that cannot be read is listed with its error."""
    out, rdir = [], os.path.join(root, "runs")
    try:
        names = sorted(os.listdir(rdir))
    except OSError:
        return []
    for name in names:
        if not FOLDER_RE.match(name) or not os.path.isfile(os.path.join(rdir, name, "status.json")):
            continue
        try:
            out.append(run_row(name, read_status(root, name)))
        except Refused as e:
            out.append({"folder": name, "id": name, "title": name, "state": "unknown", "state_words": "unreadable",
                        "error": str(e), "actions": []})
    out.sort(key=lambda r: r.get("updated") or "", reverse=True)
    return out


def run_log_path(root, folder):
    """The run's live log, when status.json points at a file inside data/ or the repo's .git/workboy/runs/."""
    st = read_status(root, folder)
    p = st.get("log")
    if not isinstance(p, str) or not p:
        return None
    full = os.path.realpath(p)
    bases = [os.path.realpath(root)]
    if isinstance(st.get("repo_path"), str) and st["repo_path"]:
        bases.append(os.path.realpath(os.path.join(st["repo_path"], ".git", "workboy", "runs")))
    if not any(os.path.commonpath([b, full]) == b for b in bases) or not os.path.isfile(full):
        return None
    return full


def run_activity_dir(root, folder):
    """The run's activity folder (the one holding activity.jsonl and calls/) when status.json points at it and it lies
    inside data/ or the repo's .git/workboy/runs/. None otherwise."""
    st = read_status(root, folder)
    p = st.get("activity")
    if not isinstance(p, str) or not p:
        return None
    full = os.path.realpath(os.path.dirname(p))
    bases = [os.path.realpath(root)]
    if isinstance(st.get("repo_path"), str) and st["repo_path"]:
        bases.append(os.path.realpath(os.path.join(st["repo_path"], ".git", "workboy", "runs")))
    if not any(os.path.commonpath([b, full]) == b for b in bases) or not os.path.isfile(os.path.join(full, activity.FILE)):
        return None
    return full


def read_activity(root, folder, offset=None):
    """The run's activity log (activity.jsonl) as rows, from byte `offset` on."""
    d = run_activity_dir(root, folder)
    if not d:
        return {"path": None, "size": 0, "offset": 0, "reset": True, "rows": []}
    out = activity.read(os.path.join(d, activity.FILE), offset)
    out["path"] = os.path.join(d, activity.FILE)
    return out


CALL_RE = re.compile(r"^[0-9]+-[A-Za-z0-9._-]+$")
CALL_FILES = {"prompt": "prompt.md", "response": "response.md", "meta": "meta.json", "stream": "stream.jsonl"}


def read_call_file(root, folder, call, which):
    """One file of a model call (calls/<n>-<stage>/): the whole prompt, response, meta or streamed events."""
    d = run_activity_dir(root, folder)
    name = CALL_FILES.get(which)
    if not d or not name or not CALL_RE.match(call or ""):
        raise Refused(404, "no such call file")
    p = os.path.join(d, activity.CALLS, call, name)
    try:
        with open(p, encoding="utf-8", errors="replace") as f:
            return {"text": f.read(), "call": call, "file": name}
    except OSError:
        raise Refused(404, "no such call file")


def read_log(root, folder, offset=None):
    path = run_log_path(root, folder)
    if not path:
        return {"path": None, "size": 0, "offset": 0, "text": "", "reset": True}
    size = os.path.getsize(path)
    reset = offset is None or offset > size or size - offset > LOG_TAIL
    start = max(0, size - LOG_TAIL) if reset else offset
    with open(path, "rb") as f:
        f.seek(start)
        data = f.read(size - start)
    return {"path": path, "size": start + len(data), "offset": start, "reset": reset,
            "text": data.decode("utf-8", "replace")}


def read_log_events(root, folder, offset=None):
    """The run's log as timeline rows, read from `offset` on (logview.read_events)."""
    path = run_log_path(root, folder)
    if not path:
        return {"path": None, "size": 0, "offset": 0, "reset": True, "events": [], "dropped": 0}
    st = read_status(root, folder)
    base = st.get("worktree") if isinstance(st.get("worktree"), str) else None
    out = logview.read_events(path, offset, base)
    out["path"] = path
    return out


SLUG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def stage_state(stage, run_state, current, last_verdict):
    """One pipeline stage's box on the progress strip: done, running, waiting (for you), parked, failed,
    todo (not reached yet) or skipped (the run finished without it)."""
    if stage == current and run_state not in ("done",):
        return {"running": "running", "waiting": "waiting", "parked": "parked", "failed": "failed",
                "stopped": "parked"}.get(run_state, "running")
    if last_verdict:
        return "done"
    return "skipped" if run_state == "done" else "todo"


def run_overview(root, folder):
    """What the Runs page shows above the log: the pipeline's stages as a strip, the running step, elapsed and quiet
    times, spend against the budget and the full question. Read from the run's state.json (never written here)."""
    import engine
    st = read_status(root, folder)
    now = time.time()
    out = {"folder": folder, "stages": [], "now": now}
    log = run_log_path(root, folder)
    if log:
        with contextlib.suppress(OSError):
            out["log_quiet_seconds"] = round(now - os.path.getmtime(log))
    slug, repo = st.get("id"), st.get("repo_path")
    if (st.get("kind") or "build") == "review":   # a review: its branch checks (setup.json) go on its page
        m = re.match(r"^workboy retry (\S+)$", st.get("retry_command") or "")
        if m and KEY_RE.match(m.group(1)):
            flags, _ = review_setup_facts(m.group(1))
            if flags is not None:
                out["branch_checks"] = flags
    if (st.get("kind") or "build") != "build" or not isinstance(repo, str) or not SLUG_RE.match(slug or ""):
        return out
    runs = os.path.realpath(os.path.join(repo, ".git", "workboy", "runs"))
    path = os.path.realpath(os.path.join(runs, slug, "state.json"))
    if os.path.commonpath([runs, path]) != runs or not os.path.isfile(path):
        return out
    try:
        with open(path) as f:
            state = json.load(f)
        s = engine.summary(state)
    except Exception as e:   # an old or odd state file: the page still shows the rest
        out["error"] = f"the run's state cannot be read: {e}"
        return out
    run_state = runstatus.state_of(state)
    cur = s.get("stage")
    for x in s["stages"]:
        out["stages"].append({"id": x["id"], "kind": x["kind"], "visits": x["visits"], "max_visits": x["max_visits"],
                              "last_verdict": x["last_verdict"], "spend_usd": x["spend_usd"],
                              "state": stage_state(x["id"], run_state, cur, x["last_verdict"])})
    out.update({"stage": cur, "visit": state.get("visit"), "pipeline": s.get("pipeline"), "spend_usd": s["spend_usd"],
                "budget_usd": s.get("budget_usd"), "running": s.get("running"), "answers_mode": s.get("answers_mode"),
                "split": (s.get("split") or {}).get("text"), "quiet_flag_s": QUIET_FLAG_S,
                "elapsed_seconds": round(now - state["created"]) if state.get("created") else None,
                "pause_until": s.get("pause_until")})
    if s.get("running"):
        out["log_quiet_seconds"] = s["running"]["log_quiet_seconds"]
    wf = state.get("waiting_for") or {}
    if state.get("status") == "waiting":
        import runsdoc
        out["question"] = (runsdoc.question_text(wf, 6000) if wf.get("kind") == "answer" else "") or wf.get("text")
        out["waiting_kind"] = wf.get("kind")
    return out


# ---------------------------------------------------------------- the log as steps

MAX_STEP_LOG = 30_000_000   # bytes of activity.jsonl read for the folded view; a bigger file shows its newest part


def read_step_lines(path):
    """[(byte offset of the line, row)] of an activity file; a bigger one from the first line start in its last MAX_STEP_LOG
    bytes. Also the file size."""
    size = os.path.getsize(path)
    start = max(0, size - MAX_STEP_LOG)
    with open(path, "rb") as f:
        f.seek(start)
        data = f.read(size - start)
    if start:
        nl = data.find(b"\n")
        start += nl + 1 if nl >= 0 else len(data)
        data = data[nl + 1:] if nl >= 0 else b""
    out, pos = [], start
    for raw in data.split(b"\n")[:-1]:   # a half-written last line waits
        at, pos = pos, pos + len(raw) + 1
        if not raw.strip():
            continue
        try:
            o = json.loads(raw.decode("utf-8", "replace"))
        except ValueError:
            o = {"ts": None, "kind": "raw", "text": raw.decode("utf-8", "replace")[:300]}
        if isinstance(o, dict):
            out.append((at, o))
    return out, size


def read_steps(root, folder, known_size=None):
    """The run's activity log folded into steps (steplog.fold): the summary rows, the timeline and the totals.
    `known_size`: the size the page already shows; unchanged means `{"unchanged": true}`."""
    d = run_activity_dir(root, folder)
    if not d:
        return {"path": None, "size": 0, "steps": [], "timeline": [], "totals": {}}
    path = os.path.join(d, activity.FILE)
    size = os.path.getsize(path)
    if known_size is not None and known_size == size:
        return {"unchanged": True, "size": size}
    lines, size = read_step_lines(path)
    out = steplog.fold(lines)
    out.update({"path": path, "size": size})
    return out


def read_activity_row(root, folder, at):
    """One whole row of the activity log (command output, the agent's text), by the byte offset a folded row names."""
    d = run_activity_dir(root, folder)
    if not d or not isinstance(at, int) or at < 0:
        raise Refused(404, "no such row")
    with open(os.path.join(d, activity.FILE), "rb") as f:
        if at:
            f.seek(at - 1)
            if f.read(1) != b"\n":
                raise Refused(404, "no such row")
        line = f.readline(5_000_000)
    try:
        row = json.loads(line.decode("utf-8", "replace"))
    except ValueError:
        raise Refused(404, "no such row")
    if not isinstance(row, dict):
        raise Refused(404, "no such row")
    return {"row": row}


# ---------------------------------------------------------------- retry (workboy retry, in its own process)

RETRY_WAIT = 8.0   # seconds the page waits for `workboy retry` to say something before it lets it carry on alone
KEY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,120}$")


def retry_argv(target, repo=None):
    """The only command the page ever runs: `workboy retry <target>` (with --repo for a build run). The target is checked
    against KEY_RE by the caller; nothing else from the page reaches the command line."""
    argv = [sys.executable, os.path.join(HERE, "workboy.py"), "retry", target]
    if repo:
        argv += ["--repo", repo]
    return argv


def start_retry(target, repo=None, log_path=None):
    """Run `workboy retry` detached, with this process's environment. A retry that carries on for long (a review
    continuing) is left running; what it printed so far comes back. Its output goes to `log_path` (the run's or
    review's own retry.log; default <data folder>/retries/<target>.log), which is kept: a long retry goes on writing
    to it after the page has its answer."""
    if not KEY_RE.match(target or ""):
        raise Refused(400, "bad name")
    import runstatus
    log_path = log_path or os.path.join(runstatus.data_dir(), "retries", f"{target}.log")
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    with open(log_path, "a") as out:
        out.write(f"\n---- workboy retry {target}, started from the dashboard at {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        out.flush()
        start = out.tell()
        p = subprocess.Popen(retry_argv(target, repo), stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                             start_new_session=True, cwd=repo if repo and os.path.isdir(repo) else HERE)
    try:
        rc = p.wait(RETRY_WAIT)
    except subprocess.TimeoutExpired:
        rc = None
    with open(log_path, errors="replace") as f:
        f.seek(start)
        text = f.read()[-6000:]
    if rc is None:
        text += (f"\n(workboy retry is still going: it carries on by itself; this page updates as it moves. "
                 f"Everything it prints goes on into {log_path})")
    return {"rc": rc, "text": text, "started": rc is None or rc == 0, "log": log_path}


def run_retry(root, folder):
    """Retry the run or review whose status.json is `folder`. Refused for a finished or closed one."""
    st = read_status(root, folder)
    if not can_retry(st):
        raise Refused(409, f"run {folder} is {st.get('state')}: there is nothing to retry")
    if (st.get("kind") or "build") == "review":
        m = re.match(r"^workboy retry (\S+)$", st.get("retry_command") or "")
        if not m:
            raise Refused(409, "this review has no retry command")
        return start_retry(m.group(1), log_path=os.path.join(root, "runs", folder, "retry.log"))
    repo = st.get("repo_path")
    if not isinstance(repo, str) or not os.path.isdir(repo):
        raise Refused(409, f"the run's repo {repo} is gone")
    if not SLUG_RE.match(st.get("id") or ""):
        raise Refused(400, "bad run id")
    return start_retry(st["id"], repo, log_path=os.path.join(root, "runs", folder, "retry.log"))


def review_retry(key):
    """Retry a review by its key (the folder under reviews/). Refused when it is finished or reviewed."""
    import review as rv
    if not KEY_RE.match(key or ""):
        raise Refused(400, "bad review key")
    try:
        setup = rv.read_setup(key, repair=False)
    except rv.ReviewError as e:
        raise Refused(400, str(e))
    if not setup:
        raise Refused(404, f"no review {key}")
    if setup.get("status") in ("finished", "reviewed"):
        raise Refused(409, f"review {key} is {setup.get('status')}: there is nothing to retry")
    return start_retry(key, log_path=os.path.join(rv.review_dir(key), "retry.log"))


# ---------------------------------------------------------------- actions (the CLI's own functions)

@contextlib.contextmanager
def captured():
    """Hold the action lock and collect what the action prints (the CLI functions print through sys.stdout)."""
    buf = io.StringIO()
    with ACTION_LOCK, contextlib.redirect_stdout(buf):
        yield buf


def run_action(root, folder, action, text=None):
    """Stop, resume, approve or answer one engine run, through engine.cmd_<action>. Returns what it printed."""
    import engine
    import workboy as fm
    st = read_status(root, folder)
    if action not in ("stop", "resume", "approve", "answer"):
        raise Refused(400, f"unknown action {action!r}")
    if action not in actions_for(st):
        raise Refused(409, f"run {folder} is {st.get('state')}: it cannot {action} now")
    repo = st["repo_path"]
    if not os.path.isdir(repo):
        raise Refused(409, f"the run's repo {repo} is gone")
    args = types.SimpleNamespace(slug=st.get("id"), repo=repo)
    tmp = None
    if action == "answer":
        if not isinstance(text, str) or not text.strip():
            raise Refused(400, "the answer is empty")
        if len(text) > 100_000:
            raise Refused(413, "the answer is too long")
        # cmd_answer reads `@<file>` as a file name: hand it the text through a file of our own, so an answer that
        # starts with @ is never read as a path
        import tempfile
        fd, tmp = tempfile.mkstemp(prefix="workboy-answer-", suffix=".txt")
        with os.fdopen(fd, "w") as f:
            f.write(text)
        args.text = "@" + tmp
    try:
        with captured() as buf:
            try:
                rc = getattr(engine, "cmd_" + action)(args, None)
            except fm.WorkboyError as e:
                raise Refused(409, str(e))
    finally:
        if tmp:
            os.unlink(tmp)
    return {"rc": rc, "text": buf.getvalue()}


def finish_target(root, folder):
    """(main checkout, git common dir, slug) of a run the page may finish."""
    import workboy as fm
    st = read_status(root, folder)
    if not can_finish(st):
        raise Refused(409, f"run {folder} is {st.get('state')}: only a parked, stopped, done or failed run can be finished")
    slug, repo = st.get("id"), st["repo_path"]
    if not SLUG_RE.match(slug or ""):
        raise Refused(400, "bad run id")
    if not os.path.isdir(repo):
        raise Refused(409, f"the run's repo {repo} is gone")
    try:
        main_dir, common = fm.resolve_repo(repo)
    except fm.WorkboyError as e:
        raise Refused(409, str(e))
    return main_dir, common, slug


def finish_plan(root, folder, delete_branch=False):
    """The dry run of finishing a run: what would be removed and what blocks it (finishrun.plan, as the CLI)."""
    import finishrun
    import workboy as fm
    main_dir, common, slug = finish_target(root, folder)
    try:
        with captured():
            return finishrun.public(finishrun.plan(main_dir, common, slug, delete_branch=bool(delete_branch), root=root))
    except fm.WorkboyError as e:
        raise Refused(409, str(e))


def finish_run(root, folder, delete_branch=False):
    """Finish a run (finishrun.finish, as `workboy finish --yes`). Never forces: a blocker is refused with its reason."""
    import finishrun
    import workboy as fm
    main_dir, common, slug = finish_target(root, folder)
    with captured() as buf:
        try:
            res = finishrun.finish(main_dir, common, slug, yes=True, force=False, delete_branch=bool(delete_branch),
                                   root=root, out=buf)
        except fm.WorkboyError as e:
            raise Refused(409, str(e))
    return {"rc": 0, "text": buf.getvalue(), "moved": res["moved"], "rescued": res["rescued"]}


def review_target(key, name):
    """(review folder, REVIEW file name) after checking both."""
    import review as rv
    import review_post as rp
    try:
        dir_ = rv.review_dir(key)
    except rv.ReviewError as e:
        raise Refused(400, str(e))
    if not REVIEW_NAME_RE.match(name or "") or name not in rp.review_files(dir_):
        raise Refused(404, f"no review {name!r} with its .json in reviews/{key}")
    return dir_, name


def review_info(key, name):
    """The labels of a review file with their current verdicts, for the page's approve and reject buttons."""
    import review_post as rp
    dir_, name = review_target(key, name)
    try:
        data, findings, verdicts = rp.read_verdicts(dir_, name)
    except (OSError, ValueError) as e:
        raise Refused(500, f"the review cannot be read: {e}")
    def verdict(label):
        v = verdicts[label]
        # the reason as written (parse_verdict_line drops * _ and backticks): the box is prefilled with it, and a
        # click must not rewrite the owner's words
        m = re.search(r"(?i)\breason\s*[:=\-]?\s*(.*)$", v.get("line") or "")
        raw = m.group(1).strip() if m and v["verdict"] in ("approve", "reject", "pending") else v["reason"]
        return {"verdict": v["verdict"], "reason": raw}

    labels = []
    for fid, f in findings.items():
        labels.append({"label": fid, "kind": "finding", "title": f.get("title"), "severity": f.get("severity"),
                       **verdict(fid)})
    for tid, s in rp.settlements_of(data).items():
        labels.append({"label": tid, "kind": "thread", "title": s.get("summary"), "severity": s.get("status"),
                       **verdict(tid)})
    flags, can_retry = review_setup_facts(key)
    return {"key": key, "name": name, "files": rp.review_files(dir_), "labels": labels,
            "summary": rp.verdict_lines(verdicts), "branch_checks": flags, "can_retry": can_retry}


def review_setup_facts(key):
    """(branch-check flags or None, whether the review can be retried) from the review's setup.json; read only."""
    import review as rv
    try:
        setup = rv.read_setup(key, repair=False) or {}
    except Exception:
        return None, False
    bc = setup.get("branch_checks")
    flags = bc.get("flags") if isinstance(bc, dict) and isinstance(bc.get("flags"), list) else None
    return flags, bool(setup) and setup.get("status") not in ("finished", "reviewed")


def write_verdict(key, name, label, decision, reason):
    import review_post as rp
    dir_, name = review_target(key, name)
    if not isinstance(label, str) or not re.match(r"^[FT]\d+$", label):
        raise Refused(400, "bad finding label")
    if decision not in ("approve", "reject"):
        raise Refused(400, "a verdict is approve or reject")
    if not isinstance(reason, str) or len(reason) > 4000:
        raise Refused(400, "bad reason")
    with captured():
        try:
            return rp.set_verdict(dir_, name, label, decision, reason)
        except rp.PostError as e:
            raise Refused(409, str(e))


DRY_RUN_TAIL = "dry run: nothing posted, no evidence added\n"


def preview_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def post_args(key, name, dry_run):
    return types.SimpleNamespace(key=key, date=name, dry_run=dry_run, repost=[])


def post_preview(key, name):
    """`review post --dry-run`'s exact output, and (when there is something to post) the hash the post must match."""
    import review as rv
    import review_post as rp
    review_target(key, name)
    out = io.StringIO()
    with captured() as noise:
        try:
            rc = rp.cmd_post(post_args(key, name, True), None, out=out, interactive=False)
        except rv.ReviewError as e:
            raise Refused(409, str(e))
    text = out.getvalue()
    can_post = rc == 0 and text.endswith(DRY_RUN_TAIL)
    shown = text[:-len(DRY_RUN_TAIL)] if can_post else text
    return {"rc": rc, "text": text, "other": noise.getvalue(), "can_post": can_post,
            "hash": preview_hash(shown) if can_post else None}


def post_review(key, name, typed, want_hash):
    """The real `review post`, confirmed by the page: the owner typed yes, and the run is about to post exactly the
    preview the owner read. cmd_post then re-checks the PR's commit as it does for the CLI."""
    import review as rv
    import review_post as rp
    review_target(key, name)
    if not isinstance(typed, str) or typed.strip().lower() != "yes":
        return {"rc": 1, "posted": False, "text": "nothing posted: type yes to post", "other": ""}
    if not isinstance(want_hash, str) or not re.match(r"^[0-9a-f]{64}$", want_hash):
        return {"rc": 1, "posted": False, "text": "nothing posted: show the preview first", "other": ""}
    out, why = io.StringIO(), []

    def ask(n, pr_id, _out):
        if hmac.compare_digest(preview_hash(out.getvalue()), want_hash):
            return True
        why.append("the comments to post changed since the preview you read; nothing posted. Show the preview again.")
        return False

    with captured() as noise:
        try:
            rc = rp.cmd_post(post_args(key, name, False), None, ask=ask, out=out, interactive=False)
        except rv.ReviewError as e:
            raise Refused(409, str(e))
    text = out.getvalue() + ("".join(f"\n{w}" for w in why))
    return {"rc": rc, "posted": rc == 0 and not why, "text": text, "other": noise.getvalue()}



# ---------------------------------------------------------------- feature backlogs (data/plans/<repo>/<feature>/BACKLOG.md)

def backlog_names(root, repo, feature):
    if not (isinstance(repo, str) and FOLDER_RE.match(repo) and isinstance(feature, str) and FOLDER_RE.match(feature)):
        raise Refused(400, "bad repo or feature name")
    if not os.path.isdir(os.path.join(root or data_dir(), "plans", repo, feature)):
        raise Refused(404, "no such feature folder")


def backlog_features(root):
    import featurebacklog as fb
    return fb.features(root)


def backlog_info(root, repo, feature):
    import featurebacklog as fb
    backlog_names(root, repo, feature)
    items = [{k: it[k] for k in ("id", "state", "text", "size", "source")} for it in fb.list_items(repo, feature, root)]
    return {"repo": repo, "feature": feature, "items": items, "path": f"plans/{repo}/{feature}/{fb.NAME}"}


def backlog_action(root, action, body):
    """Add an item, mark one done, or transfer the open items to the main backlog, through featurebacklog."""
    import featurebacklog as fb
    repo, feature = body.get("repo"), body.get("feature")
    backlog_names(root, repo, feature)
    try:
        if action == "add":
            text = body.get("text")
            if not isinstance(text, str) or not text.strip():
                raise Refused(400, "the item is empty")
            if len(text) > 5_000:
                raise Refused(413, "the item is too long")
            size = body.get("size") or None
            if size is not None and size not in fb.SIZES:
                raise Refused(400, "size must be S, M, L or XL")
            fb.add(repo, feature, text, size=size, source=body.get("source") or None, root=root)
        elif action == "done":
            fb.done(repo, feature, str(body.get("id")), root=root)
        else:
            moved = fb.transfer(repo, feature, root=root)
            return dict(backlog_info(root, repo, feature), moved=moved)
    except fb.BacklogError as e:
        raise Refused(409, str(e))
    return backlog_info(root, repo, feature)


# ---------------------------------------------------------------- change events

class Hub:
    """The latest change version and the recent changed paths; SSE threads wait on it."""

    def __init__(self, keep=64):
        self.cond = threading.Condition()
        self.version = 0
        self.recent = collections.deque(maxlen=keep)
        self.closed = False

    def publish(self, paths):
        with self.cond:
            self.version += 1
            self.recent.append((self.version, sorted(set(paths))))
            self.cond.notify_all()

    def close(self):
        with self.cond:
            self.closed = True
            self.cond.notify_all()

    def wait(self, since, timeout):
        """(version, paths) once something changed after `since`, or (since, []) after `timeout` seconds. paths is
        None when this waiter missed changes (reload everything)."""
        with self.cond:
            if self.version == since and not self.closed:
                self.cond.wait(timeout)
            if self.version == since:
                return since, []
            if not self.recent or self.recent[0][0] > since + 1:
                return self.version, None
            paths = sorted({p for v, ps in self.recent if v > since for p in ps})
            return self.version, (None if "*" in paths else paths)


def diff(old, new):
    return sorted(k for k in old.keys() | new.keys() if old.get(k) != new.get(k))


class PollWatcher:
    """Scans data/ every `interval` seconds and publishes the paths whose time or size changed."""

    kind = "poll"

    def __init__(self, root, publish, interval=1.0, scan=walk):
        self.root, self.publish, self.interval, self.scan = root, publish, interval, scan
        self.snap = scan(root)
        self.stop_event = threading.Event()

    def poll_once(self):
        new = self.scan(self.root)
        changed = diff(self.snap, new)
        self.snap = new
        if changed:
            self.publish(changed)
        return changed

    def run(self):
        while not self.stop_event.wait(self.interval):
            self.poll_once()

    def stop(self):
        self.stop_event.set()


IN_MODIFY, IN_CLOSE_WRITE, IN_MOVED_FROM, IN_MOVED_TO = 0x2, 0x8, 0x40, 0x80
IN_CREATE, IN_DELETE, IN_DELETE_SELF, IN_MOVE_SELF = 0x100, 0x200, 0x400, 0x800
IN_Q_OVERFLOW, IN_IGNORED, IN_ONLYDIR, IN_ISDIR = 0x4000, 0x8000, 0x01000000, 0x40000000
IN_NONBLOCK, IN_CLOEXEC = 0o4000, 0o2000000
WATCH_MASK = (IN_MODIFY | IN_CLOSE_WRITE | IN_MOVED_FROM | IN_MOVED_TO | IN_CREATE | IN_DELETE | IN_DELETE_SELF
              | IN_MOVE_SELF | IN_ONLYDIR)
EVENT = struct.Struct("iIII")


class InotifyWatcher:
    """Linux: one inotify watch per folder; the thread blocks in select() until the kernel reports a change, so an idle
    dashboard does no work. Events are gathered for up to a second (until 0.25 s pass without one) and sent as one."""

    kind = "inotify"

    def __init__(self, root, publish, quiet=0.25, gather=1.0):
        import ctypes
        import ctypes.util
        self.libc = ctypes.CDLL(ctypes.util.find_library("c") or "libc.so.6", use_errno=True)
        self.libc.inotify_init1.argtypes = [ctypes.c_int]
        self.libc.inotify_add_watch.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_uint32]
        self.fd = self.libc.inotify_init1(IN_NONBLOCK | IN_CLOEXEC)
        if self.fd < 0:
            raise OSError(ctypes.get_errno(), "inotify_init1 failed")
        self.root, self.publish, self.quiet, self.gather = root, publish, quiet, gather
        self.dirs = {}                      # watch descriptor -> folder relative to root ("" for root)
        self.stop_r, self.stop_w = os.pipe()
        self.add_tree("")

    def add_tree(self, rel):
        """Watch `rel` and every folder under it; returns the files found there (a new folder's files are changes)."""
        import ctypes
        files, stack = [], [rel]
        while stack:
            r = stack.pop()
            path = os.path.join(self.root, r) if r else self.root
            wd = self.libc.inotify_add_watch(self.fd, os.fsencode(path), WATCH_MASK)
            if wd < 0:
                if not r:
                    raise OSError(ctypes.get_errno(), f"cannot watch {path}")
                continue
            self.dirs[wd] = r
            try:
                with os.scandir(path) as it:
                    for e in it:
                        if hidden(e.name):
                            continue
                        sub = f"{r}/{e.name}" if r else e.name
                        if e.is_dir(follow_symlinks=False):
                            stack.append(sub)
                        else:
                            files.append(sub)
            except OSError:
                pass
        return files

    def read_events(self):
        changed = set()
        while True:
            try:
                buf = os.read(self.fd, 65536)
            except BlockingIOError:
                return changed
            if not buf:
                return changed
            i = 0
            while i + EVENT.size <= len(buf):
                wd, mask, _cookie, ln = EVENT.unpack_from(buf, i)
                name = buf[i + EVENT.size:i + EVENT.size + ln].split(b"\0", 1)[0].decode("utf-8", "surrogateescape")
                i += EVENT.size + ln
                if mask & IN_Q_OVERFLOW:
                    changed.add("*")
                    continue
                base = self.dirs.get(wd)
                if mask & IN_IGNORED:
                    self.dirs.pop(wd, None)
                    continue
                if base is None or (name and hidden(name)):
                    continue
                rel = f"{base}/{name}" if base and name else (name or base)
                if mask & IN_ISDIR and mask & (IN_CREATE | IN_MOVED_TO):
                    changed.update(self.add_tree(rel))
                changed.add(rel)

    def run(self):
        try:
            while True:
                r, _, _ = select.select([self.fd, self.stop_r], [], [])
                if self.stop_r in r:
                    return
                changed = self.read_events()
                end = time.monotonic() + self.gather
                while time.monotonic() < end:
                    r, _, _ = select.select([self.fd, self.stop_r], [], [], self.quiet)
                    if not r:
                        break
                    if self.stop_r in r:
                        return
                    changed |= self.read_events()
                changed.discard("")
                if changed:
                    self.publish(sorted(changed))
        finally:
            for fd in (self.fd, self.stop_r, self.stop_w):
                try:
                    os.close(fd)
                except OSError:
                    pass

    def stop(self):
        try:
            os.write(self.stop_w, b"x")
        except OSError:
            pass


def make_watcher(root, publish, prefer_inotify=True):
    if prefer_inotify and sys.platform.startswith("linux"):
        try:
            return InotifyWatcher(root, publish)
        except (OSError, AttributeError):
            pass
    return PollWatcher(root, publish)


# ---------------------------------------------------------------- HTTP

def allowed_hosts(port):
    return {f"127.0.0.1:{port}", f"localhost:{port}"}


CODE_TTL = 60.0                 # seconds a one-time launch code stays valid


def body_length(value, limit=MAX_BODY):
    """The POST body's size from Content-Length: missing, not a number or negative is 400 (a negative one would make
    the server read until the client hangs up), over `limit` (MAX_BODY; a Markdown save may be a whole file) is 413."""
    v = (value or "").strip()
    if not re.fullmatch(r"[0-9]{1,12}", v):
        raise Refused(400, "missing or bad Content-Length")
    n = int(v)
    if n > limit:
        raise Refused(413, "request too large")
    return n


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "workboy-dashboard"
    sys_version = ""

    def log_message(self, fmt, *args):   # quiet: only errors reach the log
        pass

    def log_error(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), fmt % args))

    # -- checks

    @property
    def port(self):
        return self.server.server_address[1]

    def token_ok(self, value):
        return isinstance(value, str) and hmac.compare_digest(value.encode(), self.server.token.encode())

    def check_host(self):
        if (self.headers.get("Host") or "") not in allowed_hosts(self.port):
            raise Refused(403, "wrong Host header")

    def check_token(self, query_token=None):
        """The header carries the token; `query_token` (the ?token= value) counts only where the caller allows it."""
        if self.token_ok(self.headers.get("X-Workboy-Token")):
            return
        if query_token is not None and self.token_ok(query_token):
            return
        raise Refused(403, "missing or wrong token: open the link `workboy dashboard status` prints")

    def check_origin(self):
        origin = self.headers.get("Origin")
        if origin is not None and origin not in {"http://" + h for h in allowed_hosts(self.port)}:
            raise Refused(403, "wrong Origin")

    # -- replies

    def send(self, status, body, ctype="application/json; charset=utf-8", extra=()):
        if isinstance(body, (dict, list)):
            body = json.dumps(body)
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.common_headers()
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def common_headers(self):
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", CSP)

    def fail(self, e):
        self.send(e.status, {"error": str(e)})

    def query(self):
        u = urllib.parse.urlsplit(self.path)
        return u.path, {k: v[-1] for k, v in urllib.parse.parse_qs(u.query, keep_blank_values=True).items()}

    # -- GET

    def do_GET(self):
        try:
            self.check_host()
            path, q = self.query()
            if path == "/":
                # ?token= or a one-time ?code= puts the token into the page; with neither, the empty shell (no data in
                # it), whose script reuses the token this tab already holds or shows the 403s.
                given = ""
                if "token" in q:
                    if not self.token_ok(q["token"]):
                        raise Refused(403, "wrong token: open the link `workboy dashboard status` prints")
                    given = self.server.token
                elif "code" in q:
                    if not self.server.use_code(q["code"]):
                        raise Refused(403, "this link has expired: run `workboy dashboard` again")
                    given = self.server.token
                with open(os.path.join(STATIC_DIR, "index.html")) as f:
                    page = f.read().replace("{{TOKEN}}", given)
                return self.send(200, page, "text/html; charset=utf-8")
            if path.startswith("/static/"):    # our own code, no data: script and link tags can't send a header
                name = path[len("/static/"):]
                if name not in STATIC:
                    raise Refused(404, "no such file")
                with open(os.path.join(STATIC_DIR, name), "rb") as f:
                    return self.send(200, f.read(), STATIC[name])
            self.check_token(q.get("token") if path == "/events" else None)
            root = self.server.root
            if path == "/api/ping":
                return self.send(200, {"ok": True, "pid": os.getpid(), "watcher": self.server.watcher_kind})
            if path == "/api/tree":
                return self.send(200, tree(root))
            if path == "/api/file":
                data = read_file(root, q.get("path"))
                return self.send(200, data, "text/plain; charset=utf-8", extra=[("X-File-Hash", content_hash(data))])
            if path == "/api/runs":
                return self.send(200, load_runs(root))
            if path == "/api/log":
                off = q.get("offset")
                return self.send(200, read_log(root, q.get("run"), int(off) if off and re.fullmatch(r"[0-9]{1,18}", off) else None))
            if path == "/api/activity":
                off = q.get("offset")
                return self.send(200, read_activity(root, q.get("run"), int(off) if off and re.fullmatch(r"[0-9]{1,18}", off) else None))
            if path == "/api/run/steps":
                sz = q.get("size")
                return self.send(200, read_steps(root, q.get("run"), int(sz) if sz and re.fullmatch(r"[0-9]{1,18}", sz) else None))
            if path == "/api/activity/row":
                at = q.get("at")
                return self.send(200, read_activity_row(root, q.get("run"), int(at) if at and re.fullmatch(r"[0-9]{1,18}", at) else None))
            if path == "/api/activity/call":
                return self.send(200, read_call_file(root, q.get("run"), q.get("call"), q.get("file")))
            if path == "/api/log/events":
                off = q.get("offset")
                return self.send(200, read_log_events(root, q.get("run"),
                                                      int(off) if off and re.fullmatch(r"[0-9]{1,18}", off) else None))
            if path == "/api/run/overview":
                return self.send(200, run_overview(root, q.get("run")))
            if path == "/api/review":
                return self.send(200, review_info(q.get("key"), q.get("name")))
            if path == "/api/backlogs":
                return self.send(200, backlog_features(root))
            if path == "/api/backlog":
                return self.send(200, backlog_info(root, q.get("repo"), q.get("feature")))
            if path == "/events":
                return self.events(q.get("tail"))
            raise Refused(404, "no such page")
        except Refused as e:
            self.fail(e)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def events(self, tail):
        """Server-Sent Events: `change` with the changed paths (null: reload everything), or for ?tail=<run> a `log`
        event whenever that run's log grows. A comment line every 15 s finds closed pages."""
        root = self.server.root
        if tail is not None:
            read_status(root, tail)
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.common_headers()
        self.end_headers()
        hub, ver = self.server.hub, self.server.hub.version
        size, last_ping = None, time.monotonic()
        try:
            self.wfile.write(b"retry: 2000\n\n")
            self.wfile.flush()
            while not hub.closed:
                if tail is None:
                    new, paths = hub.wait(ver, 15.0)
                    if new != ver:
                        ver = new
                        self.wfile.write(b"event: change\ndata: " + json.dumps({"paths": paths}).encode() + b"\n\n")
                    else:
                        self.wfile.write(b": ping\n\n")
                else:
                    time.sleep(1.0)
                    try:
                        p = run_log_path(root, tail)
                        now = os.path.getsize(p) if p else 0
                    except (Refused, OSError):
                        now = 0
                    if now != size:
                        size = now
                        self.wfile.write(b"event: log\ndata: " + json.dumps({"size": now}).encode() + b"\n\n")
                    elif time.monotonic() - last_ping > 15:
                        self.wfile.write(b": ping\n\n")
                    else:
                        continue
                    last_ping = time.monotonic()
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            return

    # -- POST

    def do_POST(self):
        try:
            self.check_host()
            self.check_token()
            self.check_origin()
            if not (self.headers.get("Content-Type") or "").startswith("application/json"):
                raise Refused(415, "send JSON")
            path, _ = self.query()
            n = body_length(self.headers.get("Content-Length"), MAX_FILE * 2 if path == "/api/file/save" else MAX_BODY)
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                raise Refused(400, "bad JSON")
            if not isinstance(body, dict):
                raise Refused(400, "bad JSON")
            root = self.server.root
            if path == "/api/launch-code":
                return self.send(200, {"code": self.server.new_code()})
            m = re.match(r"^/api/run/(stop|resume|approve|answer)$", path)
            if m:
                return self.send(200, run_action(root, body.get("run"), m.group(1), body.get("text")))
            if path == "/api/run/retry":
                return self.send(200, run_retry(root, body.get("run")))
            if path == "/api/review/retry":
                return self.send(200, review_retry(body.get("key")))
            if path == "/api/run/finish/plan":
                return self.send(200, finish_plan(root, body.get("run"), body.get("delete_branch")))
            if path == "/api/run/finish":
                return self.send(200, finish_run(root, body.get("run"), body.get("delete_branch")))
            if path == "/api/file/save":
                return self.send(200, write_md(root, body.get("path"), body.get("text"), body.get("hash")))
            m = re.match(r"^/api/backlog/(add|done|transfer)$", path)
            if m:
                return self.send(200, backlog_action(root, m.group(1), body))
            if path == "/api/review/verdict":
                v = write_verdict(body.get("key"), body.get("name"), body.get("label"), body.get("decision"),
                                  body.get("reason") or "")
                return self.send(200, {"verdict": v})
            if path == "/api/review/preview":
                return self.send(200, post_preview(body.get("key"), body.get("name")))
            if path == "/api/review/post":
                return self.send(200, post_review(body.get("key"), body.get("name"), body.get("typed"), body.get("hash")))
            raise Refused(404, "no such action")
        except Refused as e:
            self.fail(e)
        except (BrokenPipeError, ConnectionResetError):
            pass


class DashboardServer(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, root, token, port=0, prefer_inotify=True, watcher_factory=None):
        super().__init__(("127.0.0.1", port), Handler)
        self.root, self.token, self.hub = os.path.realpath(root), token, Hub()
        self.watcher = (watcher_factory or (lambda r, pub: make_watcher(r, pub, prefer_inotify)))(self.root, self.hub.publish)
        self.watcher_kind = self.watcher.kind
        self.watch_thread = threading.Thread(target=self.watcher.run, name="watcher", daemon=True)
        self.watch_thread.start()
        self.codes, self.codes_lock = {}, threading.Lock()

    def new_code(self):
        """A one-time code for the link the CLI opens in the browser: valid CODE_TTL seconds, good for one page load."""
        code = secrets.token_urlsafe(24)
        now = time.monotonic()
        with self.codes_lock:
            self.codes = {c: t for c, t in self.codes.items() if t > now}
            self.codes[code] = now + CODE_TTL
        return code

    def use_code(self, code):
        with self.codes_lock:
            until = self.codes.pop(code, None) if isinstance(code, str) else None
        return until is not None and until > time.monotonic()

    def close(self):
        """Stop serving: wake the SSE threads, the watcher and the accept loop (which sleeps in select)."""
        self.hub.close()
        self.watcher.stop()
        t = threading.Thread(target=self.shutdown, daemon=True)
        t.start()
        while t.is_alive():
            with contextlib.suppress(OSError):
                socket.create_connection(self.server_address, timeout=1).close()   # a poke wakes the select
            t.join(0.2)
        self.server_close()
        self.watch_thread.join(5)


# ---------------------------------------------------------------- the background process

def url_of(state):
    return f"http://127.0.0.1:{state['port']}/?token={state['token']}"


def read_state(root=None):
    try:
        with open(state_path(root)) as f:
            st = json.load(f)
        return st if isinstance(st, dict) and {"pid", "port", "token"} <= st.keys() else None
    except (OSError, ValueError):
        return None


def write_state(root, state):
    path = state_path(root)
    tmp = path + f".{os.getpid()}.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(state, f, indent=2)
    os.replace(tmp, path)


def pid_is_dashboard(pid):
    try:
        os.kill(pid, 0)
    except (OSError, TypeError):
        return False
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            return b"dashboard.py" in f.read()
    except OSError:
        return True          # no /proc (not Linux): trust the pid


def ping(state, timeout=2.0):
    req = urllib.request.Request(f"http://127.0.0.1:{state['port']}/api/ping", headers={"X-Workboy-Token": state["token"]})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r).get("pid") == state["pid"]
    except (OSError, ValueError):
        return False


def running(root=None):
    """The running dashboard's state, or None (a stale state file is removed)."""
    st = read_state(root)
    if not st:
        return None
    if not pid_is_dashboard(st["pid"]):
        with contextlib.suppress(OSError):
            os.unlink(state_path(root))
        return None
    return st if ping(st) else None


def serve(port, token, root=None):
    """The background process: bind, write the state file, serve until SIGTERM."""
    root = root or data_dir()
    os.makedirs(root, exist_ok=True)
    try:
        srv = DashboardServer(root, token, port)
    except OSError:
        srv = DashboardServer(root, token, 0)      # the port is taken: any free one
    state = {"pid": os.getpid(), "port": srv.server_address[1], "token": token, "data_dir": srv.root,
             "started": runstatus.iso(time.time()), "watcher": srv.watcher_kind}
    write_state(root, state)

    def bye(*_):
        threading.Thread(target=srv.close, daemon=True).start()

    signal.signal(signal.SIGTERM, bye)
    signal.signal(signal.SIGINT, bye)
    sys.stderr.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} dashboard on port {state['port']}, watcher {srv.watcher_kind}\n")
    sys.stderr.flush()
    try:
        srv.serve_forever(poll_interval=30)   # close() pokes it awake; the long interval keeps it asleep
    finally:
        cur = read_state(root)
        if cur and cur.get("pid") == os.getpid():
            with contextlib.suppress(OSError):
                os.unlink(state_path(root))
    return 0


def launch_url(state, timeout=2.0):
    """A link for the browser without the token in it: a one-time code from the server. The browser launcher's command
    line is readable by every process, so the token itself never goes there. None when the server gives no code."""
    req = urllib.request.Request(f"http://127.0.0.1:{state['port']}/api/launch-code", data=b"{}", method="POST",
                                 headers={"X-Workboy-Token": state["token"], "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            code = json.load(r).get("code")
    except urllib.error.HTTPError as e:
        e.close()
        return None
    except (OSError, ValueError, AttributeError):
        return None
    return f"http://127.0.0.1:{state['port']}/?code={code}" if isinstance(code, str) and code else None


def open_browser(state):
    url = launch_url(state)
    if not url:
        say("workboy: could not open the browser; open the link above")
        return
    import webbrowser
    with contextlib.suppress(Exception):
        webbrowser.open(url)


def start(port=DEFAULT_PORT, browser=True, wait_s=10.0):
    st = running()
    if st:
        say(f"the dashboard is already running: {url_of(st)}")
        if browser:
            open_browser(st)
        return 0
    root = data_dir()
    os.makedirs(root, exist_ok=True)
    token = secrets.token_urlsafe(32)
    env = dict(os.environ, **{TOKEN_ENV: token})
    with open(log_path(root), "ab") as log:
        p = subprocess.Popen([sys.executable, os.path.join(HERE, "dashboard.py"), "serve", "--port", str(port)],
                             stdin=subprocess.DEVNULL, stdout=log, stderr=log, env=env, cwd=HERE,
                             start_new_session=True)
    end = time.monotonic() + wait_s
    while time.monotonic() < end:
        st = read_state(root)
        if st and st.get("pid") == p.pid and st.get("token") == token and ping(st):
            say(f"dashboard running: {url_of(st)}")
            if browser:
                open_browser(st)
            return 0
        if p.poll() is not None:
            break
        time.sleep(0.1)
    say(f"workboy: the dashboard did not start; see {log_path(root)}")
    return 1


def stop():
    st = read_state()
    if not st or not pid_is_dashboard(st.get("pid")):
        with contextlib.suppress(OSError):
            os.unlink(state_path())
        say("the dashboard is not running")
        return 0
    pid = st["pid"]
    os.kill(pid, signal.SIGTERM)
    end = time.monotonic() + 5
    while time.monotonic() < end and pid_is_dashboard(pid):
        time.sleep(0.1)
    if pid_is_dashboard(pid):
        os.kill(pid, signal.SIGKILL)
    with contextlib.suppress(OSError):
        os.unlink(state_path())
    say("dashboard stopped")
    return 0


def status():
    st = running()
    if not st:
        say("the dashboard is not running; start it with `workboy dashboard`")
        return 1
    say(f"the dashboard is running (pid {st['pid']}, watcher {st.get('watcher', '?')}): {url_of(st)}")
    return 0


def cmd_dashboard(args, profile=None):
    action = getattr(args, "action", None) or "start"
    if action == "stop":
        return stop()
    if action == "status":
        return status()
    return start(getattr(args, "port", None) or DEFAULT_PORT, not getattr(args, "no_browser", False))


def add_parser(sub):
    d = sub.add_parser("dashboard", help="a page over the data folder: files, runs, review verdicts (127.0.0.1 only)")
    d.add_argument("action", nargs="?", choices=["start", "stop", "status"], default="start")
    d.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"port to try first (default {DEFAULT_PORT})")
    d.add_argument("--no-browser", action="store_true", help="do not open the browser")
    d.set_defaults(fn=cmd_dashboard)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="dashboard.py")
    ap.add_argument("cmd", choices=["serve"])
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    a = ap.parse_args(argv)
    token = os.environ.pop(TOKEN_ENV, None)
    if not token:
        print("dashboard.py serve is started by `workboy dashboard`", file=sys.stderr)
        return 2
    return serve(a.port, token)


if __name__ == "__main__":
    sys.exit(main())

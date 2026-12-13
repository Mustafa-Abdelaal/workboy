"""One activity log per run: `<run dir>/activity.jsonl`, one JSON object per line, oldest first.

Every step workboy takes is one line: {"ts": ISO time, "kind": ..., "text": one plain line, ...extra fields}.
Kinds: event (engine events: stage start, retry, park, escalation, cleanup), note (what a command printed with `say`),
cmd (a shell command: argv, cwd, exit_code, seconds, tail of the output), tool (a `workboy tool` call: test, pint, ...),
git (a commit or push), db (a database created or dropped), container (a compose project started or stopped),
worktree (created or removed), stage (a step ended: verdict, cost), model (one model call), error.

A model call (`model_call`) writes its whole prompt and whole answer, untruncated, to
`<run dir>/calls/<n>-<stage>/{prompt.md,response.md,meta.json}` and logs one `model` line that names that folder.

Nothing here ever raises into the run (like runstatus.write): a failure just drops the line. Secrets: the output
tail of a command has the value of every NAME=value line whose name looks secret blanked out, and .env files are never
read by this module.

The run dir is the engine's `<repo>/.git/workboy/runs/<slug>` (a review uses the same folder through its run slug).
Code that has no state at hand calls `bind(run_dir)` once; `log(None, ...)` then writes there.
"""

import contextlib
import contextvars
import datetime
import json
import os
import re
import time

FILE = "activity.jsonl"
CALLS = "calls"
TAIL_LINES = 20
SECRET_RE = re.compile(r"^(\s*(?:export\s+)?[A-Za-z0-9_.]*(?:PASSWORD|PASSWD|SECRET|TOKEN|API_?KEY|PRIVATE_?KEY|CREDENTIAL)"
                       r"[A-Za-z0-9_.]*\s*[=:]\s*).+$", re.I | re.M)

_bound = None
STEP_ENV = "WORKBOY_STEP"   # an engine step process gets its step id from this variable
_step = contextvars.ContextVar("workboy_step", default=None)   # per thread: parallel review calls must not mix up


def current_step():
    """The id of the step this thread (or this process, through WORKBOY_STEP) is in, or None."""
    return _step.get() or os.environ.get(STEP_ENV) or None


@contextlib.contextmanager
def in_step(step_id):
    """Every row written by this thread inside the block carries `step`: step_id. A new thread starts without one,
    so a worker thread sets its own."""
    tok = _step.set(step_id)
    try:
        yield step_id
    finally:
        _step.reset(tok)


def first_line(text, limit=160):
    """The first meaningful line of an agent's final output, as plain text: no blank lines, code fences, heading marks,
    bullets or emphasis; cut at `limit` characters."""
    for line in str(text or "").splitlines():
        t = line.strip()
        if not t or t.startswith("```") or re.fullmatch(r"[-=_*#\s|]+", t):
            continue
        t = re.sub(r"^(?:#{1,6}\s+|>\s*|[-*+]\s+|\d+[.)]\s+)+", "", t)
        t = re.sub(r"[*_`]+", "", t).strip()
        if t:
            return t if len(t) <= limit else t[:limit - 3].rstrip() + "..."
    return ""


def step_title(name):
    """A step folder or stage name in plain words: 'reviewer-api-2' -> 'reviewer api 2'."""
    return re.sub(r"\s+", " ", re.sub(r"[-_]+", " ", str(name or "step"))).strip() or "step"


def step_start(target, step_id, title, **fields):
    return log(target, "step_start", f"{title}: started", step=step_id, title=title, **fields)


def step_end(target, step_id, title, status, seconds=None, cost=None, model=None, result_text=None, **fields):
    """The end of a step. `status`: done, failed, or waiting for usage limit. The one-line result is the first
    meaningful line of `result_text` (the agent's final output); no model writes it."""
    result = first_line(result_text)
    return log(target, "step_end", f"{title}: {status}" + (f" - {result}" if result else ""), step=step_id, title=title,
               status=status, seconds=None if seconds is None else round(float(seconds), 1),
               cost=None if cost is None else round(float(cost), 4), model=model, result=result or None, **fields)


def bind(run_dir, create=False):
    """From now on `log(None, ...)` writes into run_dir. `create` makes the folder when it is missing."""
    global _bound
    _bound = run_dir
    if run_dir and create:
        try:
            os.makedirs(run_dir, exist_ok=True)
        except OSError:
            pass
    return run_dir


def bound():
    return _bound


def run_dir_of(common, slug):
    return os.path.join(common, "workboy", "runs", slug)


def resolve(target):
    """The run dir for a state dict (common + slug), a path, or None (the bound dir)."""
    if target is None:
        return _bound
    if isinstance(target, dict):
        if target.get("run_dir"):
            return target["run_dir"]
        if target.get("common") and target.get("slug"):
            return run_dir_of(target["common"], target["slug"])
        return _bound
    return str(target)


def path_of(target=None):
    d = resolve(target)
    return os.path.join(d, FILE) if d else None


def now_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec="milliseconds")


def redact(text):
    return SECRET_RE.sub(lambda m: m.group(1) + "***", text or "")


def tail(text, n=TAIL_LINES):
    """The last n lines of a command's output, secrets blanked."""
    if isinstance(text, bytes):
        text = text.decode("utf-8", "replace")
    lines = (text or "").rstrip().split("\n")
    return redact("\n".join(lines[-n:])) if text and text.strip() else ""


def log(target, kind, text, **fields):
    """Append one line. Never raises. Returns True when the line was written."""
    try:
        d = resolve(target)
        if not d or not os.path.isdir(d):
            return False
        row = {"ts": now_iso(), "kind": kind, "text": str(text)}
        row.update({k: v for k, v in fields.items() if v is not None})
        if "step" not in row and current_step():
            row["step"] = current_step()
        data = (json.dumps(row, ensure_ascii=False, default=str) + "\n").encode("utf-8")
        fd = os.open(os.path.join(d, FILE), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, data)   # one write on an O_APPEND file: lines of parallel processes do not mix
        finally:
            os.close(fd)
        return True
    except Exception:
        return False


def log_cmd(target, argv, cwd, rc, seconds, out="", err="", kind="cmd", text=None, **fields):
    """One finished shell command."""
    try:
        words = argv if isinstance(argv, str) else " ".join(_q(a) for a in argv)
        short = words if len(words) <= 160 else words[:157] + "..."
        log(target, kind, text or f"{short} -> exit {rc}", argv=list(argv) if not isinstance(argv, str) else argv,
            cwd=cwd, exit_code=rc, seconds=round(seconds, 2), stdout_tail=tail(out) or None, stderr_tail=tail(err) or None,
            **fields)
    except Exception:
        pass


def _q(a):
    a = str(a)
    return a if re.fullmatch(r"[A-Za-z0-9_@%+=:,./-]+", a) else "'" + a.replace("'", "'\\''") + "'"


def timed(fn):
    """(result, seconds) of fn()."""
    t = time.time()
    r = fn()
    return r, time.time() - t


def _slug(s):
    return re.sub(r"[^A-Za-z0-9._-]+", "-", str(s or "call")).strip("-")[:60] or "call"


def model_call(target, stage, prompt, response, extra_files=None, **meta):
    """Keep one model call whole: calls/<n>-<stage>/{prompt.md,response.md,meta.json}, and one `model` line in the log.
    `meta` (model, effort, tools, permission_mode, cost, tokens, seconds, session_id, ...) goes to meta.json and the line.
    Never raises; returns the call folder or None."""
    try:
        d = resolve(target)
        if not d or not os.path.isdir(d):
            return None
        base = os.path.join(d, CALLS)
        os.makedirs(base, exist_ok=True)
        n = len([x for x in os.listdir(base) if x[:1].isdigit()]) + 1
        while True:
            folder = os.path.join(base, f"{n}-{_slug(stage)}")
            try:
                os.mkdir(folder)
                break
            except FileExistsError:
                n += 1
        with open(os.path.join(folder, "prompt.md"), "w", encoding="utf-8") as f:
            f.write(prompt or "")
        with open(os.path.join(folder, "response.md"), "w", encoding="utf-8") as f:
            f.write(response or "")
        for name, text in (extra_files or {}).items():   # e.g. the streamed events, kept whole
            with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                f.write(text or "")
        meta = {k: v for k, v in meta.items() if v is not None}
        meta.update({"stage": stage, "n": n, "ts": now_iso()})
        with open(os.path.join(folder, "meta.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f, indent=2, default=str)
            f.write("\n")
        rel = os.path.join(CALLS, os.path.basename(folder))
        bits = [str(meta.get("model") or "?")]
        if meta.get("effort"):
            bits.append(f"effort {meta['effort']}")
        if meta.get("cost") is not None:
            bits.append(f"${float(meta['cost']):.4f}")
        line = {k: v for k, v in meta.items() if k not in ("argv", "ts")}
        log(target, "model", f"model call {n} ({stage}): " + ", ".join(bits), call=rel, call_dir=folder, **line)
        return folder
    except Exception:
        return None


# ---------------------------------------------------------------- reading (the dashboard)

def read(path, offset=None, limit=2_000_000):
    """Rows of an activity file from byte `offset` on. {"rows", "size", "offset", "reset"}; a partly written last line
    waits for the next read. `offset` None (or past the end) starts from the beginning of the last `limit` bytes."""
    size = os.path.getsize(path)
    reset = offset is None or offset > size or size - offset > limit
    start = max(0, size - limit) if reset else offset
    with open(path, "rb") as f:
        f.seek(start)
        data = f.read(size - start)
    if reset and start:   # begin at a line start
        nl = data.find(b"\n")
        data = data[nl + 1:] if nl >= 0 else b""
        start = size - len(data)
    end = data.rfind(b"\n") + 1
    rows = []
    for line in data[:end].decode("utf-8", "replace").split("\n"):
        if not line.strip():
            continue
        try:
            o = json.loads(line)
            if isinstance(o, dict):
                rows.append(o)
        except ValueError:
            rows.append({"ts": None, "kind": "raw", "text": line})
    return {"rows": rows, "size": start + end, "offset": start, "reset": reset}

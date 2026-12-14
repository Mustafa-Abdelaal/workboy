"""The dashboard's readable log: a stage's log turned into a timeline of short plain rows.

A step's log (`steps/<stage>-<visit>/log`) is what the agent CLI printed: for Claude, one stream-json object per line
(after a `--- claude ... ---` header line); for a shell stage, plain text. Nothing here changes how a log is written:
it is only read, and only when the page shows it.

Cheap by design: `read_events` reads only the bytes after the offset the page already has (or the last TAIL bytes on
the first look), parses only whole lines, and hands back the offset to ask from next time. A partial last line is left
for the next poll. At most MAX_EVENTS rows go back per call.

Each event is a dict: {"t": ISO time or None, "kind", "text": one short line, "detail": longer text or None,
"error": bool, "sub": True when a subagent did it, "id": tool call id (on tool rows), "ref": the tool call a result
belongs to, "exit": a command's exit code when known}. The page pairs a result with its tool row by `ref`.
"""

import datetime
import json
import os
import re

TAIL = 512_000          # bytes read on the first look at a log
MAX_READ = 4_000_000    # bytes read on one later poll (more than that: start again from the tail)
MAX_EVENTS = 400        # rows sent back at once
TEXT_MAX = 220          # characters of a row's one line
DETAIL_MAX = 6000       # characters of a row's hidden detail (tool output, a long message)
SKIP_SYSTEM = {"thinking_tokens", "task_updated", "background_tasks_changed", "hook_started", "hook_response",
               "status"}
EXIT_RE = re.compile(r"^\s*(?:Error:\s*)?Exit code (\d+)")


def one_line(s, n=TEXT_MAX):
    s = " ".join(str(s or "").split())
    return s if len(s) <= n else s[:n - 1] + "…"


def clip(s, n=DETAIL_MAX):
    s = str(s or "")
    return s if len(s) <= n else s[:n] + f"\n… ({len(s) - n} more characters)"


def short_path(p, base):
    if not isinstance(p, str):
        return "?"
    if base and (p == base or p.startswith(base.rstrip("/") + "/")):
        return p[len(base.rstrip("/")) + 1:] or "."
    return re.sub(r"^/home/[^/]+", "~", p)


def count_lines(s):
    return len(s.splitlines()) if isinstance(s, str) and s else 0


def describe_tool(name, inp, base):
    """(kind, short line, detail) for one tool call."""
    inp = inp if isinstance(inp, dict) else {}
    p = lambda k="file_path": short_path(inp.get(k) or inp.get("path") or inp.get("notebook_path"), base)
    if name == "Read":
        rng = ""
        if inp.get("offset") or inp.get("limit"):
            start = inp.get("offset") or 1
            rng = f" (lines {start}–{start + inp['limit'] - 1})" if inp.get("limit") else f" (from line {start})"
        return "read", f"Read `{p()}`{rng}", None
    if name == "Edit":
        plus, minus = count_lines(inp.get("new_string")), count_lines(inp.get("old_string"))
        return "edit", f"Edited `{p()}` (+{plus} −{minus})" + (" everywhere" if inp.get("replace_all") else ""), None
    if name == "MultiEdit":
        edits = inp.get("edits") or []
        plus = sum(count_lines(e.get("new_string")) for e in edits if isinstance(e, dict))
        minus = sum(count_lines(e.get("old_string")) for e in edits if isinstance(e, dict))
        return "edit", f"Edited `{p()}` in {len(edits)} places (+{plus} −{minus})", None
    if name == "Write":
        return "edit", f"Wrote `{p()}` ({count_lines(inp.get('content'))} lines)", None
    if name == "NotebookEdit":
        return "edit", f"Edited notebook `{p('notebook_path')}`", None
    if name == "Bash":
        cmd = str(inp.get("command") or "")
        if base:
            cmd = re.sub(r"^cd " + re.escape(base) + r"\s*&&\s*", "", cmd)
        bg = " in the background" if inp.get("run_in_background") else ""
        return "bash", f"Ran `{one_line(cmd, 160)}`{bg}", (inp.get("description") or None)
    if name == "Grep":
        where = inp.get("path") or inp.get("glob")
        return "search", f"Searched for `{one_line(inp.get('pattern'), 100)}`" + (
            f" in `{short_path(where, base)}`" if where else ""), None
    if name == "Glob":
        where = inp.get("path")
        return "search", f"Listed files matching `{one_line(inp.get('pattern'), 100)}`" + (
            f" in `{short_path(where, base)}`" if where else ""), None
    if name in ("Agent", "Task"):
        kind = inp.get("subagent_type")
        return "agent", f"Started subagent: {one_line(inp.get('description') or 'no description', 140)}" + (
            f" ({kind})" if kind else ""), clip(inp.get("prompt")) or None
    if name == "Skill":
        return "tool", f"Used skill `{inp.get('skill') or inp.get('name') or '?'}`", None
    if name == "WebFetch":
        return "web", f"Fetched {one_line(inp.get('url'), 160)}", None
    if name == "WebSearch":
        return "web", f"Searched the web for `{one_line(inp.get('query'), 120)}`", None
    if name == "TodoWrite":
        todos = inp.get("todos") or []
        doing = [t.get("content") for t in todos if isinstance(t, dict) and t.get("status") == "in_progress"]
        return "tool", "Updated the to-do list" + (f": now {one_line(doing[0], 120)}" if doing else ""), None
    return "tool", f"Called `{name}` {one_line(json.dumps(inp, ensure_ascii=False), 140)}", None


def result_text(block):
    c = block.get("content")
    if isinstance(c, list):
        c = "\n".join(str(x.get("text") or "") for x in c if isinstance(x, dict) and x.get("type") == "text")
    return str(c or "")


def event(o, kind, text, **kw):
    ev = {"t": o.get("timestamp") or o.get("written_at"), "kind": kind, "text": text, "detail": None, "error": False,
          "sub": bool(o.get("parent_tool_use_id"))}
    ev.update(kw)
    return ev


def money(x):
    return f"${x:.2f}" if isinstance(x, (int, float)) else "?"


def seconds_words(ms):
    if not isinstance(ms, (int, float)):
        return None
    s = int(ms / 1000)
    return f"{s // 3600}h{s % 3600 // 60:02d}m" if s >= 3600 else (f"{s // 60}m{s % 60:02d}s" if s >= 60 else f"{s}s")


def parse_json_event(o, base):
    """The rows for one stream-json object ([] for noise such as thinking-token counts)."""
    t, sub = o.get("type"), o.get("subtype")
    if t == "system":
        if sub == "init":
            return [event(o, "start", f"Session started: {o.get('model') or '?'} in `{short_path(o.get('cwd'), base)}`")]
        if sub in SKIP_SYSTEM:
            return []
        if sub == "task_started":
            return [event(o, "task", f"Background task started: {one_line(o.get('description'), 160)}",
                          task_id=o.get("task_id"), call=o.get("tool_use_id"), task_type=o.get("task_type"),
                          background=bool(o.get("is_backgrounded")) or o.get("task_type") == "local_agent",
                          what=one_line(o.get("description"), 160))]
        if sub == "task_notification":
            bad = o.get("status") not in ("completed", "success", None)
            return [event(o, "task", one_line(o.get("summary") or f"Background task {o.get('status')}"), error=bad,
                          task_id=o.get("task_id"), ended=True)]
        if sub == "permission_denied":
            return [event(o, "denied", f"Permission denied for {o.get('tool_name') or 'a tool'}",
                          detail=clip(o.get("message") or o.get("decision_reason")), error=True)]
        if sub == "compact_boundary":
            return [event(o, "note", "The agent's context was compacted")]
    if t == "tool_progress":
        return []
    if t == "rate_limit_event":
        info = o.get("rate_limit_info") or {}
        if info.get("status") in (None, "allowed"):
            return []
        words = {"allowed_warning": "getting close", "rejected": "reached"}.get(info.get("status"), info.get("status"))
        return [event(o, "note", f"Usage limit {words} ({info.get('rateLimitType') or '?'})",
                      error=info.get("status") == "rejected")]
    if t == "assistant":
        msg = o.get("message") or {}
        out = []
        if o.get("error") or o.get("is_api_error_message"):
            texts = [b.get("text") for b in msg.get("content") or [] if isinstance(b, dict) and b.get("type") == "text"]
            return [event(o, "error", "API error: " + one_line(" ".join(filter(None, texts)) or o.get("error")),
                          error=True)]
        for b in msg.get("content") or []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "text" and (b.get("text") or "").strip():
                txt = b["text"].strip()
                lines = txt.splitlines()
                head = one_line(" ".join(lines[:3]), 300)
                out.append(event(o, "say", head, detail=clip(txt) if len(txt) > len(head) else None))
            elif b.get("type") == "tool_use":
                kind, line, detail = describe_tool(b.get("name"), b.get("input"), base)
                out.append(event(o, kind, line, detail=detail, id=b.get("id"), tool=b.get("name")))
        return out
    if t == "user":
        msg = o.get("message") or {}
        c = msg.get("content")
        if isinstance(c, str):
            return [event(o, "prompt", f"Message to the agent: {one_line(c, 160)}", detail=clip(c))]
        out = []
        for b in c or []:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "tool_result":
                txt = result_text(b)
                m = EXIT_RE.match(txt)
                code = int(m.group(1)) if m else (None if b.get("is_error") else 0)
                n = count_lines(txt)
                line = (one_line(txt.splitlines()[0] if txt else "error", 200) if b.get("is_error")
                        else f"{n} line{'s' if n != 1 else ''} of output" if n else "no output")
                out.append(event(o, "result", line, detail=clip(txt) if txt else None, ref=b.get("tool_use_id"),
                                 error=bool(b.get("is_error")), exit=code))
            elif b.get("type") == "text" and (b.get("text") or "").strip():
                out.append(event(o, "prompt", f"Message to the agent: {one_line(b['text'], 160)}",
                                 detail=clip(b["text"])))
        return out
    if t == "result":
        bits = [o.get("subtype") or "finished"]
        if o.get("num_turns") is not None:
            bits.append(f"{o['num_turns']} turns")
        if o.get("total_cost_usd") is not None:
            bits.append(money(o["total_cost_usd"]))
        if seconds_words(o.get("duration_ms")):
            bits.append(seconds_words(o["duration_ms"]))
        return [event(o, "done", "Finished: " + " · ".join(bits), detail=clip(o.get("result")) or None,
                      error=bool(o.get("is_error")))]
    raw = json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    return [event(o, "raw", one_line(raw, 300), detail=clip(raw) if len(raw) > 300 else None)]


FAIL_RE = re.compile(r"\b(fail(ed|ure)?|error|fatal|refused)\b|\[fail\]", re.I)


def parse_line(line, base=None):
    """The rows for one log line."""
    s = line.strip()
    if not s:
        return []
    if s.startswith("{"):
        try:
            o = json.loads(s)
        except ValueError:
            o = None
        if isinstance(o, dict):
            try:
                return parse_json_event(o, base)
            except Exception:   # one odd line never stops the timeline
                return [{"t": None, "kind": "raw", "text": one_line(s, 300), "detail": None, "error": False,
                         "sub": False}]
    m = re.match(r"^---\s*(.*?)\s*---$", s)
    if m:
        return [{"t": None, "kind": "header", "text": f"Started `{one_line(m.group(1), 160)}`", "detail": None,
                 "error": False, "sub": False}]
    return [{"t": None, "kind": "out", "text": one_line(s, 300), "detail": clip(s) if len(s) > 300 else None,
             "error": bool(FAIL_RE.search(s)), "sub": False}]


def read_events(path, offset=None, base=None):
    """New rows of the log at `path` since byte `offset` (None: the first look, from the last TAIL bytes).
    Returns {"size": the offset to ask from next time, "offset": where this read started, "reset": True when the page
    must drop what it has, "events": [...], "dropped": rows left out by the MAX_EVENTS cap}."""
    size = os.path.getsize(path)
    reset = offset is None or offset > size or size - offset > MAX_READ
    start = max(0, size - TAIL) if reset else offset
    with open(path, "rb") as f:
        f.seek(start)
        data = f.read(size - start)
    if reset and start > 0:   # the tail starts mid-line: drop that part
        nl = data.find(b"\n")
        data, start = (data[nl + 1:], start + nl + 1) if nl >= 0 else (b"", size)
    last = data.rfind(b"\n")
    whole = data[:last + 1] if last >= 0 else b""
    events = []
    for raw in whole.split(b"\n"):
        events.extend(parse_line(raw.decode("utf-8", "replace"), base))
    dropped = max(0, len(events) - MAX_EVENTS)
    return {"size": start + len(whole), "offset": start, "reset": reset, "events": events[dropped:],
            "dropped": dropped}


# ---------------------------------------------------------------- the live block of `run status` and `run watch`

LIVE_ACTIONS = 8
ACTION_KINDS = {"read", "edit", "bash", "search", "agent", "tool", "web", "say", "denied", "error", "done", "note", "out"}
TEST_CMD_RE = re.compile(r"(?:\bbin/test\b|\btool\s+test\b|\bartisan\s+test\b|\bbin/phpunit\b|-m\s+(?:pytest|unittest)\b)")
TEST_ARG_RE = re.compile(r"--(?:filter|group)(?:=|\s+)[^\s'\"`|;&>]+|\btests?[/_][\w./-]+")
PATH_RE = re.compile(r"`([^`]*/[^`]*)`")


def squeeze_path(p):
    """A long path keeps its end: the file name is what tells the reader something."""
    parts = p.split("/")
    return p if len(p) <= 60 or len(parts) <= 3 else "…/" + "/".join(parts[-3:])


def plain_action(ev):
    """One event in plain words, never the raw command."""
    kind, text = ev["kind"], ev.get("text") or ""
    if kind == "bash":
        cmd = text[len("Ran `"):].rsplit("`", 1)[0]
        bg = " (in the background)" if text.endswith(" in the background") else ""
        desc = one_line(ev.get("detail"), 120)
        m = TEST_CMD_RE.search(cmd)
        if m:
            what = " ".join(TEST_ARG_RE.findall(cmd[m.end():]))
            words = "running tests" + (f": {what}" if what else "") + (f" ({desc})" if desc else "")
        elif desc:
            words = desc
        else:
            program = next((w for w in cmd.split() if "=" not in w and w not in ("cd", "&&")), "?")
            words = f"a shell command ({program.rsplit('/', 1)[-1]})"
        return words + bg
    if kind == "say":
        first = re.sub(r"[*_`#]+", "", (ev.get("detail") or text).strip().split("\n")[0]).strip()
        return "said: " + re.split(r"(?<=[.!?])\s", first)[0]
    text = PATH_RE.sub(lambda m: squeeze_path(m.group(1)), text).replace("`", "")
    return text[:1].lower() + text[1:]


def age_words(ev, now):
    try:
        t = datetime.datetime.fromisoformat(str(ev.get("t"))).timestamp()
    except ValueError:
        return None
    return seconds_words(max(0, now - t) * 1000)


def live_lines(path, now, base=None, limit=LIVE_ACTIONS):
    """What the agent of this step is doing, from the tail of its log: the last `limit` actions (oldest first), the
    background work still going, and what is in progress now. Plain lines; the caller cuts them to the screen."""
    events = read_events(path, base=base)["events"]
    open_calls, background, failed = {}, {}, set()
    for ev in events:
        kind = ev["kind"]
        if kind == "header":   # a new attempt in the same log: nothing from before is still running
            open_calls, background = {}, {}
        elif kind == "done":
            open_calls = {}
        elif kind == "result":
            open_calls.pop(ev.get("ref"), None)
            if ev.get("error") or ev.get("exit") not in (None, 0):
                failed.add(ev.get("ref"))
        elif kind == "task":
            if ev.get("ended"):
                background.pop(ev.get("task_id"), None)
                if ev.get("error"):
                    failed.update(e.get("id") for e in events if e.get("task") == ev.get("task_id"))
            elif ev.get("background"):
                background[ev.get("task_id")] = ev
                for e in events:
                    if e.get("id") and e.get("id") == ev.get("call"):
                        e["task"] = ev.get("task_id")
        elif ev.get("id"):
            open_calls[ev["id"]] = ev
    out = []
    acts = [e for e in events if e["kind"] in ACTION_KINDS][-limit:]
    for e in acts:
        age = age_words(e, now)
        who = "subagent: " if e.get("sub") else ""
        mark = " - still running" if e.get("id") in open_calls or e.get("task") in background else (
            " - failed" if e.get("id") in failed else "")
        out.append(f"  {age + ' ago' if age else '':>11}  {who}{plain_action(e)}{mark}")
    if out:
        out.insert(0, "recent actions (newest last):")
    running = []
    for e in list(open_calls.values()) + [background[k] for k in background]:
        since = e
        if e["kind"] == "task":
            call = next((x for x in events if x.get("id") and x.get("id") == e.get("call")), None)
            if call and call["id"] in open_calls:
                continue
            what = plain_action(call) if call else (
                ("subagent: " if e.get("task_type") == "local_agent" else "background task: ") + (e.get("what") or "?"))
            since = call or e
        else:
            what = ("subagent: " if e.get("sub") else "") + plain_action(e)
        age = age_words(since, now)
        running.append(f"  {what}" + (f", for {age}" if age else ""))
    last = next((a for a in (age_words(e, now) for e in reversed(events)) if a), None)
    if running:
        out += ["still running now:"] + running
    elif events and events[-1]["kind"] == "done":
        out.append("now: the agent has finished; waiting for the engine to take the result")
    elif last:
        out.append(f"now: no command is running; the model is thinking or writing its next step (last entry {last} ago)")
    return out or ["no actions in the log yet"]

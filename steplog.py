"""The run's activity log (activity.jsonl) folded into steps, for the dashboard. No model, no writes.

`fold(lines)` takes [(byte offset, row)] oldest first and returns
  {"steps": [one summary row per step, in start order], "timeline": [items], "totals": {...}}
A timeline item is one of
  {"type": "step", "id", "title", "model", "status", "seconds", "cost", "result", "last", "running", "failed", "legacy",
   "calls": [model rows], "items": [row / cmds items inside the step]}
  {"type": "row", "row": light row}            a loose line (an event, a note, a git push ...)
  {"type": "cmds", "count", "failed", "rows": [light rows]}   consecutive commands folded into one line
A light row keeps ts, kind, text and a few facts, and `at` (its byte offset in the file): the big fields (command output,
the agent's whole text) stay in the file and are fetched one row at a time (`/api/activity/row`).

Steps are found by the `step` id every row can carry (activity.py). Rows of parallel review calls interleave in the file;
the id keeps them apart. An older log has no ids: a step then runs from a "started <stage> visit <n>" event to the stage's
"ended" row, and a model call outside any such span is a step of its own.
"""

import datetime
import re

import activity

KEEP = ("ts", "kind", "text", "exit_code", "seconds", "cost", "model", "call", "step", "status", "error", "stage", "visit",
        "verdict", "limit", "timed_out", "subtype", "title", "result", "effort")
STARTED_RE = re.compile(r"^started (\S+) visit (\d+)(?: package (\S+)| \(lead check\))?")
ENDED_RE = re.compile(r"^(\S+) visit (\d+)(?: (\S+))? attempt \d+ ended (\S+)")


def light(at, row):
    out = {k: row[k] for k in KEEP if k in row and row[k] not in (None, "")}
    out["at"] = at
    big = [k for k in ("stdout_tail", "stderr_tail", "result_text", "argv", "output") if row.get(k)]
    if big:
        out["more"] = True
    return out


def epoch(ts):
    try:
        return datetime.datetime.fromisoformat(str(ts)).timestamp()
    except (TypeError, ValueError):
        return None


def failed_row(r):
    return r.get("kind") == "error" or r.get("error") is True or (
        r.get("exit_code") not in (None, 0) and r.get("kind") not in ("model", "step_start", "step_end"))


def fold_items(rows):
    """Loose rows in order; consecutive commands become one item."""
    items = []
    for r in rows:
        if r["kind"] == "cmd":
            if items and items[-1]["type"] == "cmds":
                items[-1]["rows"].append(r)
                items[-1]["count"] += 1
                items[-1]["failed"] += 1 if failed_row(r) else 0
            else:
                items.append({"type": "cmds", "count": 1, "failed": 1 if failed_row(r) else 0, "rows": [r]})
        else:
            items.append({"type": "row", "row": r})
    return items


class Step:
    def __init__(self, sid, legacy=False):
        self.id, self.legacy = sid, legacy
        self.title = None
        self.model = self.status = self.result = None
        self.cost = None
        self.seconds = None
        self.start = self.last_ts = None
        self.ended = False
        self.rows = []     # the light rows of the step except step_start and step_end
        self.calls = []
        self.fail = False
        self.exit_cost = None
        self.verdict = ""

    def take(self, at, row):
        kind, ts = row.get("kind"), row.get("ts")
        if ts:
            self.last_ts = ts
            self.start = self.start or ts
        if kind == "step_start":
            self.title = row.get("title") or self.title
            self.model = row.get("model") or self.model
            self.start, self.ended, self.status = ts or self.start, False, None   # a new attempt of the same step
            return
        if kind == "step_end":
            self.title = row.get("title") or self.title
            self.status, self.ended = row.get("status") or "done", True
            self.model = row.get("model") or self.model
            self.cost = row.get("cost") if row.get("cost") is not None else self.cost
            self.seconds = row.get("seconds")
            self.result = row.get("result") or self.result
            return
        r = light(at, row)
        if kind == "model":
            self.calls.append(r)
            self.model = self.model or row.get("model")
            if row.get("exit_code") not in (None, 0) or row.get("error"):
                self.fail = True
        elif kind == "step":   # older logs: the line a step process wrote when it ended
            self.exit_cost = row.get("cost")
            self.model = self.model or row.get("model")
            self.result = self.result or activity.first_line(row.get("result_text"))
            if row.get("exit_code") not in (None, 0):
                self.fail = True
        elif kind == "stage":
            self.verdict = row.get("verdict") or self.verdict
        if kind == "error":     # a failing command alone does not fail a step: an agent runs many that are meant to
            self.fail = True
        self.rows.append(r)

    def finish(self, now_running=True):
        status = self.status
        if not status:
            v = str(self.verdict or "").upper()
            if self.legacy:
                status = "waiting for usage limit" if v == "LIMIT" else "failed" if self.fail or v in ("FAIL", "FAILED", "ERROR", "STALL", "STALLED", "TIMEOUT", "BAD_PLAN", "DIED", "INCOMPLETE", "NO_BASIS") else "done"
                self.ended = True
            else:
                status = "running"
        failed = status == "failed"
        secs = self.seconds
        if secs is None and self.start and self.last_ts:
            a, b = epoch(self.start), epoch(self.last_ts)
            secs = round(b - a, 1) if a is not None and b is not None and b >= a else None
        cost = self.cost
        if cost is None:
            vals = [c.get("cost") for c in self.calls if c.get("cost") is not None]
            cost = round(sum(vals), 4) if vals else self.exit_cost
        text_rows = [r for r in self.rows if r.get("text")]
        last = (text_rows[-1]["text"] if text_rows else (self.calls[-1].get("text") if self.calls else "")) or ""
        title = self.title or (self.calls[0].get("text") if self.calls and self.legacy else activity.step_title(self.id))
        return {"type": "step", "id": self.id, "title": title, "model": self.model, "status": status, "seconds": secs,
                "cost": cost, "result": self.result, "last": last[:200], "running": status == "running",
                "failed": failed, "legacy": self.legacy, "start": self.start, "end": self.last_ts, "calls": self.calls,
                "items": fold_items(self.rows)}


def fold(lines):
    steps, order = {}, []   # by id; order = timeline slots: ("step", id) or ("row", light row)
    legacy_open = None
    n_legacy = 0
    first_ts = last_ts = None
    for at, row in lines:
        kind = row.get("kind") or "raw"
        row.setdefault("kind", kind)
        if row.get("ts"):
            first_ts = first_ts or row["ts"]
            last_ts = row["ts"]
        sid = row.get("step")
        if sid:
            if sid not in steps:
                steps[sid] = Step(sid)
                order.append(("step", sid))
            steps[sid].take(at, row)
            continue
        text = str(row.get("text") or "")
        if kind == "event" and STARTED_RE.match(text):          # an older log: the span of one engine step
            m = STARTED_RE.match(text)
            n_legacy += 1
            sid = f"legacy-{n_legacy}"
            steps[sid] = legacy_open = Step(sid, legacy=True)
            legacy_open.title = f"{activity.step_title(m.group(1))}, visit {m.group(2)}" + (f", part {m.group(3)}" if m.group(3) else "")
            order.append(("step", sid))
            legacy_open.take(at, row)
            continue
        if legacy_open is not None:
            legacy_open.take(at, row)
            if kind == "stage":
                legacy_open = None
            continue
        if kind == "model":   # an older review log: a model call is a step of its own
            n_legacy += 1
            sid = f"legacy-{n_legacy}"
            steps[sid] = Step(sid, legacy=True)
            steps[sid].title = text or "model call"
            order.append(("step", sid))
            steps[sid].take(at, row)
            continue
        order.append(("row", light(at, row)))
    built = {sid: s.finish() for sid, s in steps.items()}
    loose, timeline = [], []
    for what, x in order:
        if what == "row":
            loose.append(x)
            continue
        if loose:
            timeline.extend(fold_items(loose))
            loose = []
        timeline.append(built[x])
    if loose:
        timeline.extend(fold_items(loose))
    ordered = sorted((built[sid] for sid in steps), key=lambda s: s["start"] or "")
    summary = [{k: s[k] for k in ("id", "title", "model", "status", "seconds", "cost", "result", "failed", "running")}
               for s in ordered]
    costs = [s["cost"] for s in summary if s["cost"] is not None]
    secs = [s["seconds"] for s in summary if s["seconds"] is not None]
    a, b = epoch(first_ts), epoch(last_ts)
    return {"steps": summary, "timeline": timeline,
            "totals": {"cost": round(sum(costs), 4) if costs else None, "step_seconds": round(sum(secs), 1) if secs else None,
                       "seconds": round(b - a, 1) if a is not None and b is not None and b >= a else None,
                       "steps": len(summary), "failed": sum(1 for s in summary if s["failed"]),
                       "first": first_ts, "last": last_ts}}

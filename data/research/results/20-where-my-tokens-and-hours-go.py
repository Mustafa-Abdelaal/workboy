#!/usr/bin/env python3
"""Where my Claude Code tokens and hours went: a monthly report (research brief 20).

Run it once a month on the laptop that holds the session files:

    python3 20-where-my-tokens-and-hours-go.py                    # last 30 days
    python3 20-where-my-tokens-and-hours-go.py --month 2026-12    # one calendar month
    python3 20-where-my-tokens-and-hours-go.py --days 21 --out report.md
    python3 20-where-my-tokens-and-hours-go.py --selftest         # checks itself on made-up data

It reads only local files and sends nothing anywhere. Standard library only, Python 3.9+.

Inputs (all optional except the first):
  ~/.claude/projects/**/*.jsonl          session transcripts, subagents included
  --labels  .../ledger/labels.jsonl      task categories from work-ledger (joins by session id)
  --usage   ~/.local/state/claude-usage/usage.jsonl   status-line readings (time spent at a limit)

How it counts (and why it differs from agent-costs and work-ledger):
  * One API response is written as several rows that share message.id and requestId. Rows written
    before the response ends carry a placeholder output_tokens. This script keeps, per response, the
    row with a stop_reason, else the row with the biggest token total. agent-costs and work-ledger keep
    the first row, which undercounts output.
  * Cache writes are priced by their real lifetime: 5-minute writes at 1.25x input, 1-hour writes at 2x
    input (usage.cache_creation.ephemeral_5m/1h_input_tokens). Older rows without the split count as 1-hour.
    agent-costs and work-ledger price all writes at 2x, which overstates subagents (Claude Code gives
    subagents 5-minute caching on a subscription).
  * Haiku 5.5 costs 5x more per token when one request's prompt is over 100K tokens.
  * Dollars are API list prices. A subscription does not charge them; they show where usage goes.
"""
import argparse
import collections
import datetime as dt
import glob
import json
import os
import re
import statistics
import sys
import tempfile

# ---------------------------------------------------------------- prices
# $ per million tokens: input, output, cache read. Writes: 5m = 1.25x input, 1h = 2x input.
# Checked 2026-12-17 against Anthropic's model table and Claude Code's own costUSD (exact fit).
PRICES = [  # (substring of model id, input, output, cache read)
    ("fable-5-2", 8.0, 40.0, 0.20), ("mythos-5-2", 8.0, 40.0, 0.20),
    ("fable-5-1", 10.0, 50.0, 1.00), ("fable-5", 10.0, 50.0, 1.00),
    ("opus-5-5", 4.0, 20.0, 0.20), ("opus-5", 5.0, 25.0, 0.50), ("opus-4", 5.0, 25.0, 0.50),
    ("sonnet-5-5", 2.0, 10.0, 0.10), ("sonnet-5", 2.0, 10.0, 0.20), ("sonnet-4", 3.0, 15.0, 0.30),
    ("haiku-5-5", 0.10, 0.50, 0.01), ("haiku-4", 1.0, 5.0, 0.10),
    # bare aliases seen in some rows
    ("fable", 8.0, 40.0, 0.20), ("opus", 4.0, 20.0, 0.20), ("sonnet", 2.0, 10.0, 0.10), ("haiku", 0.10, 0.50, 0.01),
]
HAIKU_LONG = (0.50, 2.50, 0.05)   # Haiku 5.5 when the prompt is over 100K tokens
FAST_MULT = 2.0                   # fast mode on Opus 5.5 / Fable 5.2
MECHANICAL = {"docs-update", "code-locate", "static-fix", "merge-conflict", "pr-comment-post", "test-run-triage",
              "sql-report", "git-chore", "refactor-mechanical", "log-explain"}
EXPENSIVE = ("opus", "fable", "mythos")

TEST_RE = re.compile(r"\b(phpunit|pest|artisan\s+test|pytest|vitest|jest|npm\s+(run\s+)?test|yarn\s+test|pnpm\s+test|"
                     r"go\s+test|cargo\s+test|playwright|dusk|paratest)\b|(^|[/\s])bin/test\b|\s--(filter|group)[= ]")
CMD_KINDS = [("tests", TEST_RE),
             ("database", re.compile(r"\b(mysql|psql|artisan\s+(migrate|db|tinker)|sqlite3)\b")),
             ("containers", re.compile(r"\b(docker|podman|sail|compose)\b")),
             ("install/build", re.compile(r"\b(composer|npm\s+(i|ci|install)|pip\s+install|yarn\s+install|vite\s+build|npm\s+run\s+build)\b")),
             ("static checks", re.compile(r"\b(phpstan|psalm|pint|eslint|tsc|ruff|mypy|larastan|rector)\b")),
             ("git", re.compile(r"^\s*git\b"))]


def family(model):
    m = (model or "").lower()
    for key, *_ in PRICES:
        if key in m:
            return key
    return None


def price_of(model):
    m = (model or "").lower()
    for key, pin, pout, pread in PRICES:
        if key in m:
            return pin, pout, pread
    return None


def short_model(model):
    m = (model or "?").lower()
    for k in ("fable", "mythos", "opus", "sonnet", "haiku"):
        if k in m:
            return k
    return m or "?"


def tokens(u):
    """(input, output, cache read, write 5m, write 1h) from a usage dict."""
    i = u.get("input_tokens") or 0
    o = u.get("output_tokens") or 0
    cr = u.get("cache_read_input_tokens") or 0
    cw = u.get("cache_creation_input_tokens") or 0
    split = u.get("cache_creation") or {}
    w5 = split.get("ephemeral_5m_input_tokens") or 0
    w1 = split.get("ephemeral_1h_input_tokens") or 0
    if w5 + w1 == 0 and cw:
        w1 = cw          # no split recorded: assume 1-hour (the more expensive, Claude Code's main default)
    elif w5 + w1 < cw:
        w1 += cw - w5 - w1
    return i, o, cr, w5, w1


def cost(model, u):
    """Dollar cost of one response, split into parts."""
    p = price_of(model)
    if not p:
        return None
    pin, pout, pread = p
    i, o, cr, w5, w1 = tokens(u)
    if "haiku-5-5" in (model or "") and i + cr + w5 + w1 > 100_000:
        pin, pout, pread = HAIKU_LONG
    mult = FAST_MULT if (u.get("speed") == "fast") else 1.0
    parts = {"input": i * pin, "output": o * pout, "cache read": cr * pread,
             "cache write 5m": w5 * pin * 1.25, "cache write 1h": w1 * pin * 2.0}
    return {k: v * mult / 1e6 for k, v in parts.items()}


def ts(s):
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except Exception:
        return None


def total_tokens(u):
    return sum(tokens(u))


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        out = []
        for c in content:
            if isinstance(c, dict):
                if c.get("type") == "text":
                    out.append(c.get("text") or "")
                elif c.get("type") == "tool_result":
                    out.append(text_of(c.get("content")))
        return "\n".join(out)
    return ""


# ---------------------------------------------------------------- reading one transcript file
class Stream:
    """One transcript file: a main session or one subagent run."""

    def __init__(self, path, root):
        self.path = path
        rel = os.path.relpath(path, root).split(os.sep)
        self.project = rel[0]
        self.is_sub = "subagents" in rel
        self.session = rel[1] if self.is_sub else os.path.basename(path)[:-6]
        self.agent = "main"
        if self.is_sub:
            self.agent = "subagent"
            meta = path[:-6] + ".meta.json"
            try:
                with open(meta) as f:
                    m = json.load(f)
                self.agent = m.get("agentType") or m.get("subagent_type") or "subagent"
            except Exception:
                pass
        self.responses = collections.OrderedDict()   # (message.id, requestId) -> best row
        self.rows = []          # light copies of user/assistant/system rows in order
        self.efforts = collections.Counter()

    def read(self, since, until):
        with open(self.path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                t = ts(r.get("timestamp") or "")
                if t is None or t < since or t >= until:
                    continue
                kind = r.get("type")
                if kind == "assistant":
                    msg = r.get("message") or {}
                    u = msg.get("usage")
                    if u:
                        key = (msg.get("id"), r.get("requestId"))
                        cur = self.responses.get(key)
                        better = cur is None or (msg.get("stop_reason") and not cur["stop"]) or (
                            bool(msg.get("stop_reason")) == bool(cur["stop"]) and total_tokens(u) >= total_tokens(cur["u"]))
                        if better:
                            first_t = cur["t"] if cur else t
                            self.responses[key] = {"u": u, "model": msg.get("model"), "stop": msg.get("stop_reason"), "t": first_t, "t_last": t,
                                                   "side": bool(r.get("isSidechain")) and not self.is_sub}
                        else:
                            cur["t_last"] = t
                    for k in ("effort", "effortLevel"):
                        if r.get(k) or msg.get(k):
                            self.efforts[str(r.get(k) or msg.get(k))] += 1
                if kind in ("user", "assistant", "system"):
                    self.rows.append(r)
        return self


# ---------------------------------------------------------------- analysis
def analyse(root, since, until, labels, limit_files):
    files = [p for p in glob.glob(os.path.join(root, "**", "*.jsonl"), recursive=True)
             if os.path.getmtime(p) >= since.timestamp()]
    streams = [Stream(p, root).read(since, until) for p in files]
    streams = [s for s in streams if s.responses or s.rows]

    R = {"since": since, "until": until, "files": len(files)}
    parts_total = collections.Counter()
    by = {k: collections.Counter() for k in ("project", "model", "agent", "main/sub", "category", "effort", "category x model", "day")}
    count = {k: collections.Counter() for k in by}
    sessions = collections.defaultdict(lambda: {"cost": 0.0, "sub": 0.0, "nsub": 0, "project": "", "model": collections.Counter(),
                                                "first": None, "signals": collections.Counter(), "waste": 0.0, "agents": collections.Counter()})
    start_ctx = collections.defaultdict(list)
    unknown_models = collections.Counter()
    waits = collections.Counter()           # seconds by kind
    cmd_secs = collections.Counter()
    cmd_n = collections.Counter()

    for s in streams:
        lab = labels.get(s.session, {})
        cat = lab.get("category", "unlabelled")
        sess = sessions[s.session]
        sess["project"] = s.project
        eff = s.efforts.most_common(1)[0][0] if s.efforts else "not recorded"
        first_ctx = None
        prev_end = None
        prev_prompt = 0
        for (mid, rid), resp in s.responses.items():
            c = cost(resp["model"], resp["u"])
            if c is None:
                unknown_models[resp["model"]] += 1
                continue
            d = sum(c.values())
            parts_total.update(c)
            fam = short_model(resp["model"])
            day = resp["t"].astimezone().strftime("%Y-%m-%d")
            agent = "subagent (inside the main file)" if resp.get("side") else s.agent
            is_sub = s.is_sub or resp.get("side")
            for key, val in (("project", s.project), ("model", fam), ("agent", agent),
                             ("main/sub", "main" if not is_sub else "subagent"), ("category", cat),
                             ("effort", eff), ("category x model", f"{cat} / {fam}"), ("day", day)):
                by[key][val] += d
                count[key][val] += 1
            sess["cost"] += d
            sess["model"][fam] += d
            if is_sub:
                sess["sub"] += d
                sess["agents"][agent] += d
            if sess["first"] is None or resp["t"] < sess["first"]:
                sess["first"] = resp["t"]
            i, o, cr, w5, w1 = tokens(resp["u"])
            prompt = i + cr + w5 + w1
            if first_ctx is None:
                first_ctx = prompt
            # cache rebuilt: a big prompt that was mostly written again instead of read
            elif prompt > 20_000 and (w5 + w1) > 0.5 * prompt and prev_prompt > 20_000:
                pin = (price_of(resp["model"]) or (0, 0, 0))[0]
                pread = (price_of(resp["model"]) or (0, 0, 0))[2]
                gap = (resp["t"] - prev_end).total_seconds() if prev_end else 0
                sess["signals"]["cache rebuilt" + (" after >5 min pause" if gap > 300 else "")] += 1
                sess["waste"] += (w5 * 1.25 + w1 * 2.0) * pin / 1e6 - (w5 + w1) * pread / 1e6
            prev_end = resp["t_last"]
            prev_prompt = prompt
        if first_ctx is not None:
            start_ctx["main" if not s.is_sub else s.agent].append(first_ctx)
        if s.is_sub:
            sess["nsub"] += 1
        # Opus / Fable on a mechanical category
        if cat in MECHANICAL:
            exp = sum(v for k, v in sess["model"].items() if k in EXPENSIVE)
            if exp:
                sess["signals"][f"{cat} on Opus/Fable"] = 1

        # tool results, rereads, compactions, interruptions, waits
        tool_start = {}
        reads = collections.Counter()
        last_assistant_end = None
        for r in s.rows:
            t = ts(r.get("timestamp") or "")
            msg = r.get("message") or {}
            content = msg.get("content")
            if r.get("type") == "system" and (r.get("subtype") == "compact_boundary"):
                sess["signals"]["compaction"] += 1
            if r.get("isCompactSummary"):
                sess["signals"]["compaction"] += 1
            if r.get("type") == "assistant":
                if r.get("isApiErrorMessage"):
                    txt = text_of(content).lower()
                    if "limit" in txt:
                        sess["signals"]["hit a usage limit"] += 1
                    else:
                        sess["signals"]["API error"] += 1
                if isinstance(content, list):
                    for c in content:
                        if isinstance(c, dict) and c.get("type") == "tool_use":
                            inp = c.get("input") or {}
                            tool_start[c.get("id")] = (t, c.get("name"), inp)
                            if c.get("name") == "Read" and inp.get("file_path"):
                                reads[(inp.get("file_path"), inp.get("offset"), inp.get("limit"))] += 1
                if msg.get("stop_reason") == "end_turn":
                    last_assistant_end = t
            elif r.get("type") == "user":
                if isinstance(content, list) and any(isinstance(c, dict) and c.get("type") == "tool_result" for c in content):
                    for c in content:
                        if not (isinstance(c, dict) and c.get("type") == "tool_result"):
                            continue
                        size = len(text_of([c]))
                        if size > 40_000:
                            sess["signals"]["tool output over 40K characters"] += 1
                        st = tool_start.pop(c.get("tool_use_id"), None)
                        if st and st[0] and t:
                            secs = max(0.0, (t - st[0]).total_seconds())
                            if st[1] == "Bash":
                                cmd = (st[2].get("command") or "")
                                kind = next((k for k, rx in CMD_KINDS if rx.search(cmd)), "other commands")
                                cmd_secs[kind] += secs
                                cmd_n[kind] += 1
                            elif st[1] in ("Agent", "Task"):
                                cmd_secs["waiting on a subagent"] += secs
                                cmd_n["waiting on a subagent"] += 1
                            else:
                                cmd_secs["other tools"] += secs
                                cmd_n["other tools"] += 1
                else:
                    txt = text_of(content)
                    if "[Request interrupted by user" in txt:
                        sess["signals"]["interrupted by you"] += 1
                    elif not s.is_sub and last_assistant_end and t and not r.get("isMeta"):
                        gap = (t - last_assistant_end).total_seconds()
                        if gap > 0:
                            waits["your reply, under 30 min"] += min(gap, 1800)
                            if gap > 1800:
                                waits["your reply, over 30 min (away)"] += gap - 1800
                        last_assistant_end = None
        extra = sum(n - 1 for n in reads.values() if n > 1)
        if extra:
            sess["signals"]["same file section read again"] += extra

    # usage-limit time from status-line readings
    limit_time = collections.Counter()
    for path in limit_files:
        for acct, secs in limit_seconds(path, since, until).items():
            limit_time[acct] += secs

    R.update(parts=parts_total, by=by, count=count, sessions=sessions, start_ctx=start_ctx,
             unknown=unknown_models, waits=waits, cmd_secs=cmd_secs, cmd_n=cmd_n, limit_time=limit_time)
    return R


def limit_seconds(path, since, until):
    """Hours each account spent at 100% of its 5-hour or weekly limit, from usage-log.py readings."""
    out = collections.Counter()
    opener = open
    if path.endswith(".gz"):
        import gzip
        opener = gzip.open
    try:
        f = opener(path, "rt")
    except OSError:
        return out
    last = {}
    with f:
        for line in f:
            try:
                r = json.loads(line)
            except Exception:
                continue
            t = r.get("t") or r.get("ts")
            if isinstance(t, str):
                t = ts(t)
                t = t.timestamp() if t else None
            if not t or t < since.timestamp() or t >= until.timestamp():
                continue
            acct = r.get("label") or r.get("acct") or "?"
            at_limit = (r.get("h5") or 0) >= 100 or (r.get("week") or 0) >= 100
            prev = last.get(acct)
            if prev and prev[1]:
                out[acct] += min(t - prev[0], 900)   # gaps over 15 min count as 15 min
            last[acct] = (t, at_limit)
    return out


# ---------------------------------------------------------------- report
def money(x):
    return f"${x:,.0f}" if x >= 10 else f"${x:,.2f}"


def table(counter, cnt, total, n=12, label="Part"):
    lines = [f"| {label} | Cost | Share | Responses |", "|---|---:|---:|---:|"]
    for k, v in counter.most_common(n):
        lines.append(f"| {k} | {money(v)} | {100 * v / total:.1f}% | {cnt[k]:,} |")
    rest = sum(v for k, v in counter.items()) - sum(v for _, v in counter.most_common(n))
    if rest > 0.005:
        lines.append(f"| (the rest) | {money(rest)} | {100 * rest / total:.1f}% | |")
    return "\n".join(lines)


def hours(s):
    return f"{s / 3600:.1f} h"


def render(R):
    total = sum(R["parts"].values()) or 1e-9
    out = [f"# Claude Code usage, {R['since']:%Y-%m-%d} to {(R['until'] - dt.timedelta(seconds=1)):%Y-%m-%d}", "",
           f"API-equivalent cost: **{money(total)}** across {len(R['sessions'])} sessions "
           f"({R['files']} transcript files read). A subscription does not charge these dollars; they show where usage goes.", ""]
    out += ["## What the money paid for", "", "| Part | Cost | Share |", "|---|---:|---:|"]
    for k, v in R["parts"].most_common():
        out.append(f"| {k} | {money(v)} | {100 * v / total:.1f}% |")
    for key, label in (("main/sub", "Main session or subagent"), ("agent", "Agent type"), ("model", "Model"),
                       ("project", "Project"), ("category", "Task category (from work-ledger labels)"),
                       ("category x model", "Category and model"), ("effort", "Effort (only where the transcript records it)")):
        out += ["", f"## By {label.lower()}", "", table(R["by"][key], R["count"][key], total, label=label)]

    out += ["", "## Starting context (tokens in the first request)", "",
            "| Who | Sessions | Median | Smallest | Largest |", "|---|---:|---:|---:|---:|"]
    for who, xs in sorted(R["start_ctx"].items(), key=lambda kv: -len(kv[1])):
        out.append(f"| {who} | {len(xs)} | {int(statistics.median(xs)):,} | {min(xs):,} | {max(xs):,} |")
    out += ["", "Run `/context all` in a fresh session to see which pieces make up the main number."]

    out += ["", "## The 10 most expensive sessions (subagents included)", "",
            "| Session | Project | Started | Cost | Of which subagents | Waste signals |", "|---|---|---|---:|---:|---|"]
    top = sorted(R["sessions"].items(), key=lambda kv: -kv[1]["cost"])[:10]
    for sid, s in top:
        sig = ", ".join(f"{k} x{v}" if v > 1 else k for k, v in s["signals"].most_common()) or "none found"
        if s["waste"] >= 0.01:
            sig += f" (cache rebuilds cost about {money(s['waste'])} more than reads would have)"
        started = s["first"].astimezone().strftime("%m-%d %H:%M") if s["first"] else "?"
        out.append(f"| {sid[:8]} | {s['project'][-28:]} | {started} | {money(s['cost'])} | "
                   f"{money(s['sub'])} ({s['nsub']}) | {sig} |")
    out += ["", "Open one with `cs <first 8 characters>` to see what happened."]

    out += ["", "## Where the clock time went", "", "| Waiting on | Time | Count |", "|---|---:|---:|"]
    for k, v in R["cmd_secs"].most_common():
        out.append(f"| {k} | {hours(v)} | {R['cmd_n'][k]:,} |")
    for k, v in R["waits"].most_common():
        out.append(f"| {k} | {hours(v)} | |")
    for k, v in R["limit_time"].most_common():
        out.append(f"| usage limit reached, account {k} | {hours(v)} | |")
    if not R["limit_time"]:
        out.append("| usage limit reached | (no --usage file given) | |")
    out += ["", "Command and tool times overlap when subagents run side by side."]
    if R["unknown"]:
        out += ["", "Responses from models this script has no price for (left out): " +
                ", ".join(f"{k} x{v}" for k, v in R["unknown"].most_common())]
    return "\n".join(out) + "\n"


def load_labels(path):
    out = {}
    if path and os.path.exists(path):
        for line in open(path):
            try:
                d = json.loads(line)
                out[d["id"]] = d
            except Exception:
                pass
    return out


def window(args):
    now = dt.datetime.now(dt.timezone.utc)
    if args.month:
        y, m = map(int, args.month.split("-"))
        start = dt.datetime(y, m, 1).astimezone()
        end = dt.datetime(y + (m == 12), m % 12 + 1, 1).astimezone()
        return start.astimezone(dt.timezone.utc), end.astimezone(dt.timezone.utc)
    return now - dt.timedelta(days=args.days), now


# ---------------------------------------------------------------- self test on made-up data
def selftest():
    root = tempfile.mkdtemp(prefix="usage-selftest-")
    proj = os.path.join(root, "-home-me-proj")
    os.makedirs(os.path.join(proj, "s1", "subagents"))
    T = lambda m, s=0: f"2026-12-01T10:{m:02d}:{s:02d}.000Z"
    rows = [
        {"type": "user", "timestamp": T(0), "message": {"role": "user", "content": "please fix it"}},
        # one response written as three rows; the first two carry placeholder output
        {"type": "assistant", "timestamp": T(1), "requestId": "r1", "message": {"id": "m1", "model": "claude-opus-5-5", "stop_reason": None,
         "content": [{"type": "thinking", "thinking": ""}], "usage": {"input_tokens": 10, "output_tokens": 1, "cache_read_input_tokens": 0,
         "cache_creation_input_tokens": 50000, "cache_creation": {"ephemeral_1h_input_tokens": 50000}}}},
        {"type": "assistant", "timestamp": T(1, 5), "requestId": "r1", "message": {"id": "m1", "model": "claude-opus-5-5", "stop_reason": None,
         "content": [{"type": "tool_use", "id": "tu1", "name": "Bash", "input": {"command": "php artisan test --filter X"}}],
         "usage": {"input_tokens": 10, "output_tokens": 1, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 50000,
                   "cache_creation": {"ephemeral_1h_input_tokens": 50000}}}},
        {"type": "assistant", "timestamp": T(1, 6), "requestId": "r1", "message": {"id": "m1", "model": "claude-opus-5-5", "stop_reason": "tool_use",
         "content": [], "usage": {"input_tokens": 10, "output_tokens": 1000, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 50000,
                                  "cache_creation": {"ephemeral_1h_input_tokens": 50000}}}},
        {"type": "user", "timestamp": T(3, 6), "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "tu1", "content": "x" * 50000}]}},
        # cache expired: the whole prompt written again
        {"type": "assistant", "timestamp": T(20), "requestId": "r2", "message": {"id": "m2", "model": "claude-opus-5-5", "stop_reason": "end_turn",
         "content": [{"type": "text", "text": "done"}], "usage": {"input_tokens": 5, "output_tokens": 200, "cache_read_input_tokens": 0,
                                                                 "cache_creation_input_tokens": 62000}}},
        {"type": "user", "timestamp": T(25), "message": {"role": "user", "content": "thanks, next"}},
    ]
    with open(os.path.join(proj, "s1.jsonl"), "w") as f:
        f.write("\n".join(json.dumps(r) for r in rows) + "\n")
    sub = [{"type": "assistant", "timestamp": T(2), "requestId": "r9", "message": {"id": "m9", "model": "claude-haiku-5-5", "stop_reason": "end_turn",
            "content": [], "usage": {"input_tokens": 1000, "output_tokens": 100, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 120000,
                                     "cache_creation": {"ephemeral_5m_input_tokens": 120000}}}}]
    with open(os.path.join(proj, "s1", "subagents", "agent-a1.jsonl"), "w") as f:
        f.write(json.dumps(sub[0]) + "\n")
    with open(os.path.join(proj, "s1", "subagents", "agent-a1.meta.json"), "w") as f:
        json.dump({"agentType": "finder"}, f)
    R = analyse(root, dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc), dt.datetime(2026, 12, 2, tzinfo=dt.timezone.utc), {}, [])
    p = R["parts"]
    exp_out = (1000 + 200) * 20 / 1e6 + 100 * 2.50 / 1e6          # final rows kept, Haiku long-prompt price
    assert abs(p["output"] - exp_out) < 1e-9, p
    assert abs(p["cache write 1h"] - (50000 + 62000) * 4 * 2 / 1e6) < 1e-9, p
    assert abs(p["cache write 5m"] - 120000 * 0.50 * 1.25 / 1e6) < 1e-9, p
    s = R["sessions"]["s1"]
    assert s["signals"]["cache rebuilt after >5 min pause"] == 1, s["signals"]
    assert s["signals"]["tool output over 40K characters"] == 1, s["signals"]
    assert R["cmd_n"]["tests"] == 1 and abs(R["cmd_secs"]["tests"] - 121) < 1, R["cmd_secs"]
    assert abs(R["waits"]["your reply, under 30 min"] - 300) < 1, R["waits"]
    assert R["start_ctx"]["main"] == [50010] and R["start_ctx"]["finder"] == [121000], R["start_ctx"]
    assert R["by"]["agent"]["finder"] > 0 and R["count"]["main/sub"]["main"] == 2
    render(R)
    print("selftest passed:", {k: round(v, 4) for k, v in p.items()})


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--month", help="YYYY-MM, a calendar month in local time")
    ap.add_argument("--root", default=os.path.expanduser("~/.claude/projects"))
    ap.add_argument("--labels", default=os.path.expanduser("~/.local/share/offload/ledger/labels.jsonl"))
    ap.add_argument("--usage", action="append", default=None,
                    help="status-line readings (repeatable; .gz allowed). Default ~/.local/state/claude-usage/usage.jsonl")
    ap.add_argument("--out", help="write the report here instead of printing it")
    ap.add_argument("--json", help="also write the raw totals as JSON here")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    since, until = window(a)
    usage = a.usage if a.usage is not None else [os.path.expanduser("~/.local/state/claude-usage/usage.jsonl")]
    R = analyse(a.root, since, until, load_labels(a.labels), [u for u in usage if os.path.exists(u)])
    text = render(R)
    if a.out:
        with open(a.out, "w") as f:
            f.write(text)
    else:
        sys.stdout.write(text)
    if a.json:
        with open(a.json, "w") as f:
            json.dump({"since": since.isoformat(), "until": until.isoformat(), "parts": R["parts"],
                       **{f"by_{k}": v for k, v in R["by"].items()},
                       "start_ctx": {k: sorted(v) for k, v in R["start_ctx"].items()},
                       "cmd_secs": R["cmd_secs"], "waits": R["waits"], "limit_secs": R["limit_time"],
                       "top": [{"session": k, "cost": v["cost"], "sub": v["sub"], "signals": v["signals"]}
                               for k, v in sorted(R["sessions"].items(), key=lambda kv: -kv[1]["cost"])[:10]]},
                      f, indent=1, default=str)


if __name__ == "__main__":
    main()

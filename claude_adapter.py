"""The `claude` adapter: one stage = one headless Claude Code process (`claude -p`).

Pure parts (prompt assembly, command line, stream-json parsing, model lookup, skill lookup) are plain
functions so the tests need no model. `ClaudeAdapter.run(spec)` does the real work.
"""

import json
import os
import re
import shutil
import subprocess
import time
import tomllib

HERE = os.path.dirname(os.path.realpath(__file__))
MODELS_FILE = os.path.join(HERE, "models.toml")
CONTEXT_EMBED_MAX = 40 * 1024
CONTEXT_MAX_FILES = 60
DEFAULT_BUDGET = 3.0
MODEL_NAMES = ("haiku", "sonnet", "opus")
TOOL_PRESETS = ("worker", "readonly")
# Denied for every stage. The Read rules use gitignore-style patterns (permission rule syntax of Claude Code); they also
# cover the built-in file tools that honour Read denials. Bash reads of env files are not covered by a Read rule.
ENV_DENY = ["Read(**/.env)", "Read(**/.env.*)"]
NEVER_TOOLS = ["Agent", "Task", "WebFetch", "WebSearch", "NotebookEdit"] + ENV_DENY
READONLY_TOOLS = [
    "Read", "Glob", "Grep",
    "Bash(git status:*)", "Bash(git diff:*)", "Bash(git log:*)", "Bash(git show:*)", "Bash(git ls-files:*)",
    "Bash(git grep:*)", "Bash(ls:*)", "Bash(grep:*)", "Bash(rg:*)", "Bash(head:*)",
    "Bash(tail:*)", "Bash(wc:*)",
]

PREAMBLE = """You are one stage of an automated pipeline. The reader of your output is a script, not a person.
Ignore any instructions you were given about reply style, summaries for the owner, output styles, memory or the
workboard, delegating to subagents or other models (including `offload`), and asking the user questions: they are
for interactive sessions, not for you. Do only this stage, nothing more.
"""

PLAIN_WORDS = """The owner reads your question or decision entry cold, between other work, with none of the spec, ledger or code
in their head. Write it so it makes sense on its own:
- Start with a short story of the situation in everyday words: what the feature does for a pharmacy, what you were
  doing, and what stopped you.
- Never use a bare label. Ledger rows (CN9), section numbers, status numbers, class and method names, file paths and
  names you coined all come with a one-sentence plain meaning the first time ("CN9, the test row that cancels an
  insurance return"; "`delete()` in `InvoiceReturnService`, the method that cancels a return").
- Say what each option means for the owner in practice, then give your pick and why. Say what happens if they do not
  answer.
- Use the project's own domain words, short sentences, no jargon, no filler. Detail stays, but after the plain
  explanation, in backticks.
"""

OPEN_QUESTIONS_HEADING = "## Open questions"
TEST_FIXES_HEADING = "## Test fixes made"

TEST_RULE = """## RULE (from the owner): a failing test is almost always the test's fault
When a test fails against the product code, or a test cannot run at all (its setup crashes, a frozen clock, a fixture
that breaks a database constraint, made-up data, a wrong helper, a test that asserts behaviour the repo deliberately
forbids or that no code path can produce), it is almost certainly the TEST that is wrong. Fix the test yourself:
keep the intent of its ledger row and its real assertions, and never loosen an assertion just to make it pass. List
every such test edit in the report body under a section headed exactly `""" + TEST_FIXES_HEADING + """`: which test,
what was wrong with it, what you changed.
The one exception: when you believe the PRODUCT code has a real bug and the test shows the correct behaviour, it is
not a test fix. Do not change the test to match the code. Record it as an open question (or end with
`STATUS: QUESTION` if it blocks all further work), because the owner looks into those personally.
"""

ANSWERS_ASK = """## When something is unclear
Do not stop to ask. The owner reads your report later, often hours later, and a stage that stops to wait for an
answer is expensive to restart. If the spec does not settle something that matters, pick the option you would
recommend, keep working on that basis, and finish the stage with `STATUS: DONE`. At the end of the report body add a
section headed exactly `""" + OPEN_QUESTIONS_HEADING + """`, with one entry per question in this form:

### <short title>
- Question: <what was unclear, with the situation explained>
- Options: <each option, and what it means in practice>
- Pick: <the option you carried on with, and why>
- Depends on it: <the files that would change if the owner picks differently>

Leave the section out when nothing was unclear. Only list things that really change the result.
`STATUS: QUESTION` is allowed only when the work cannot continue at all without the answer: there is nothing sensible
to build in the meantime, and any guess would be thrown away. Then write `STATUS: QUESTION` on line 1 and the question
under it, in the same form. Someone will answer and your work will continue.

Write every open question in plain words, following these rules.
""" + PLAIN_WORDS + "\n" + TEST_RULE

# Manager mode: a manager agent answers within minutes, so a worker may still stop and ask.
ANSWERS_MANAGER = """## When something is unclear
If the spec does not settle something that matters, do not guess. Stop, write the report with `STATUS: QUESTION`
on the first line, and under it the question, the options you see, and your recommendation. Someone will answer and
your work will continue. Only ask about things that really change the result.

""" + PLAIN_WORDS

# A Claude session idle longer than this is not resumed: its prompt cache (one hour) has gone cold, so resuming would
# write the whole transcript to the cache again. A fresh session with a short "where you left off" brief is cheaper.
COLD_RESUME_S = 50 * 60

ANSWERS_JUDGEMENT = """## When something is unclear
Nobody is available to answer questions. Decide yourself, pick the best-supported option (a clearly stated assumption
is fine) and finish the stage with `STATUS: DONE`. Never end with `STATUS: QUESTION`, and use `STATUS: BLOCKED` only if
the work is truly impossible without the answer.
For every decision the spec did not settle, append one entry to {decisions} (create it if missing, never
rewrite earlier entries) in this form:

### <short title>
- Question: <what was unclear>
- Options: <the options you considered>
- Pick: <what you chose and why>
- Affects: <the files it affects>
- Should have been answered by: <which document should have settled it>

Write each entry in plain words, following these rules.
""" + PLAIN_WORDS

JUDGEMENT_NUDGE = ("Nobody is available to answer. Use your best judgement and record the decision: append an entry "
                   "(Question, Options, Pick and why, Affects, Should have been answered by) to {decisions}, then keep "
                   "going and finish the stage with STATUS: DONE. Do not end with STATUS: QUESTION this time.")

CONTRACT = """## Finishing
Write your report to this exact path with the Write tool (the folder exists; shell redirection is not allowed): {report}
- Line 1 must be {statuses}.
{verdict_line}- Then a short body: what you did, or why you are blocked, or the question.
- Never run `git commit`, `git push` or any command that changes branches: the pipeline commits for you.
- Do nothing beyond this stage.
"""
VERDICT_LINE = "- Line 2, only if your stage reviews or checks something (otherwise leave it out): `VERDICT: PASS` or `VERDICT: FINDINGS`.\n"


# ---------------------------------------------------------------- models

def load_models(path=None):
    with open(path or MODELS_FILE, "rb") as f:
        return tomllib.load(f)


def categories(models=None):
    return sorted((models or load_models()).get("category", {}))


def model_problem(stage, models=None):
    """None, or a message for a stage whose model or category cannot be resolved."""
    models = models or load_models()
    cats = models.get("category", {})
    if stage.get("model"):
        m = stage["model"]
        if m not in MODEL_NAMES and not str(m).startswith("claude-"):
            return f"model {m!r} is not one of {', '.join(MODEL_NAMES)} (or a full claude-... id)"
    elif "{" in str(stage.get("category")):
        pass   # filled from a run variable at start; the engine checks the value then
    elif stage.get("category") not in cats:
        return f"unknown category {stage.get('category')!r} (known: {', '.join(sorted(cats))})"
    esc = stage.get("escalate")
    if esc and esc not in MODEL_NAMES and not str(esc).startswith("claude-"):
        return f"escalate {esc!r} is not one of {', '.join(MODEL_NAMES)}"
    if stage.get("tools") not in (None, *TOOL_PRESETS):
        return f"tools must be one of {', '.join(TOOL_PRESETS)}"
    return None


def resolve_model(stage, models=None):
    """(model, effort-or-None) for a stage dict: an explicit `model` wins over the category."""
    models = models or load_models()
    cat = models.get("category", {}).get(stage.get("category") or "", {})
    model = stage.get("model") or cat.get("model")
    effort = cat.get("effort") if not stage.get("model") else None
    if effort is None:
        effort = models.get("effort", {}).get(model, "")
    return model, (effort or None)


def default_tools(stage_id):
    return "readonly" if str(stage_id).startswith("review") else "worker"


# ---------------------------------------------------------------- skills

def find_skill(name, worktree, home):
    for base in (worktree, home):
        if not base:
            continue
        # .agents/skills is where some repos (PMS) keep the tracked skills; .claude/skills is then an untracked
        # symlink that a fresh worktree does not have
        for sub in ((".claude", "skills"), (".agents", "skills")):
            p = os.path.join(base, *sub, name, "SKILL.md")
            if os.path.isfile(p):
                return p
    return None


def skill_problems(skills, worktree, home):
    """One message per skill name that resolves nowhere."""
    return [f"skill '{s}' not found in {worktree}/.claude/skills or {home}/.claude/skills"
            for s in skills if not find_skill(s, worktree, home)]


def learned_skill(category, home):
    if not category:
        return None
    p = os.path.join(home, ".claude", "skills", f"learned-{category}", "SKILL.md")
    return p if os.path.isfile(p) else None


def skills_block(spec, home):
    paths = []
    for name in spec.get("skills") or []:
        p = find_skill(name, spec["worktree"], home)
        if not p:
            raise RuntimeError(f"skill '{name}' not found")
        paths.append((name, p))
    cat = spec.get("category") or (spec.get("stage") or {}).get("category")
    lp = learned_skill(cat, home)
    if lp:
        paths.append((f"learned-{cat}", lp))
    if not paths:
        return ""
    lines = ["## Skills"]
    for name, p in paths:
        lines.append(f"- Before you start, read and follow the skill `{name}`: {p}")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- context

def _files_of(path):
    if os.path.isdir(path):
        out = []
        for root, dirs, files in os.walk(path):
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            out += [os.path.join(root, f) for f in sorted(files)]
        return out[:CONTEXT_MAX_FILES]
    return [path]


def context_block(paths):
    if not paths:
        return ""
    parts = ["## Context files"]
    for top in paths:
        for p in _files_of(top):
            try:
                size = os.path.getsize(p)
            except OSError:
                parts.append(f"### {p}\n(missing)")
                continue
            if size < CONTEXT_EMBED_MAX:
                with open(p, errors="replace") as f:
                    text = f.read()
                parts.append(f"### {p}\n```\n{text.rstrip()}\n```")
            else:
                parts.append(f"### {p}\n(large file, {size} bytes: read it yourself when needed)")
    return "\n\n".join(parts) + "\n"


def rules_block(matches):
    """The repo's rule files that match this work (engine.rule_matches), each with why, to read before editing."""
    if not matches:
        return ""
    lines = []
    for m in matches:
        rs = m.get("reasons") or []
        more = f" (and {len(rs) - 3} more)" if len(rs) > 3 else ""
        lines.append(f"- `{m['file']}`: " + "; ".join(rs[:3]) + more)
    return ("## Rule files: read these before editing\n"
            "These are the repo's rule files that match the paths this work touches, with why each one matched. Read "
            "them before your first edit; you do not need the repo's rules index or table of contents. A line that "
            "starts with \"if you add\" applies only when you create such a file.\n\n" + "\n".join(lines) + "\n")


# ---------------------------------------------------------------- prompt

def answers_block(mode, decisions_path):
    if mode == "judgement":
        return ANSWERS_JUDGEMENT.format(decisions=decisions_path)
    if mode == "manager":
        return ANSWERS_MANAGER
    return ANSWERS_ASK


def open_questions_of(body):
    """(section text, count) of the `## Open questions` section of a report body, or ("", 0) when it has none or it
    only says there are none. The section runs to the next `#` or `##` heading. Entries are counted by their `###`
    headings, else by top-level list items, else as one."""
    lines = (body or "").split("\n")
    # "## Open questions", also with a count or colon after it ("## Open questions (2)")
    start = next((i for i, l in enumerate(lines) if re.match(r"^##\s+open questions\b", l.strip(), re.I)), None)
    if start is None:
        return "", 0
    out = []
    for line in lines[start + 1:]:
        if re.match(r"^#{1,2}\s", line):
            break
        out.append(line)
    text = "\n".join(out).strip()
    if not text or re.fullmatch(r"[-*\s]*\(?(none|n/?a|no open questions)\.?\)?", text, re.I):
        return "", 0
    n = sum(1 for l in out if l.startswith("### "))
    if not n:
        n = sum(1 for l in out if re.match(r"^(?:[-*]|\d+[.)])\s", l))
    return text, max(n, 1)


def session_is_cold(last_active, at=None, limit=COLD_RESUME_S):
    """True when a session last active at epoch `last_active` has been idle longer than `limit` seconds. An unknown
    time (an older spec) is never cold: the session is resumed as before."""
    if not isinstance(last_active, (int, float)) or isinstance(last_active, bool):
        return False
    return (time.time() if at is None else at) - last_active > limit


def left_off_block(spec, why):
    """The "Where you left off" part of a fresh prompt that replaces continuing an earlier Claude session."""
    lines = ["## Where you left off",
             f"An earlier session already worked on this stage. It is not continued ({why}); you are a fresh session "
             f"that carries on from where it stopped."]
    if spec.get("resume_note"):
        lines.append(f"It was stopped before it finished: {spec['resume_note']}.")
    for a in spec.get("answers") or []:
        lines += ["", "It asked this question (its report):", "```", str(a.get("question", "")).strip(), "```",
                  "The answer:", "```", str(a.get("answer", "")).strip(), "```"]
    if spec.get("escalation_file") and os.path.isfile(spec["escalation_file"]):
        lines += ["", "What the earlier attempt left (its report and the end of its output) is in the section "
                      "\"An earlier attempt did not finish\" above."]
    lines += ["", "Its work is already committed or still in the working tree. Before anything else run `git status`, "
                  "`git diff` and `git log -1 --stat` to see what is done, then finish the stage from there. Do not "
                  "redo finished work."]
    return "\n".join(lines) + "\n"


def status_words(spec):
    """The STATUS values a step may write: the lead plan of a split stage (`planned_ok`) may also write PLANNED."""
    return ("DONE", "PLANNED", "BLOCKED", "QUESTION") if spec.get("planned_ok") else ("DONE", "BLOCKED", "QUESTION")


def contract_block(report_path, role="worker", planned_ok=False):
    """The completion contract (the same for every role)."""
    words = [f"`STATUS: {w}`" for w in status_words({"planned_ok": planned_ok})]
    return CONTRACT.format(report=report_path, verdict_line=VERDICT_LINE,
                           statuses=", ".join(words[:-1]) + " or " + words[-1])


def build_prompt(spec, home, stage_text, tools_note="", escalation_text="", with_answers=False, left_off=""):
    """The whole first prompt of a stage, in the fixed order: preamble, answers mode, skills, context,
    (escalation note), (where you left off), the stage's own prompt, the completion contract. `left_off` (from
    left_off_block) already carries the answers, so they are not repeated."""
    decisions = spec.get("decisions_path") or os.path.join(spec["run_dir"], "artifacts", "decisions.md")
    parts = [PREAMBLE]
    if spec.get("role", "worker") == "worker":
        parts.append(answers_block(spec.get("answers_mode", "owner"), decisions))
    sk = skills_block(spec, home)
    if sk:
        parts.append(sk)
    ctx = context_block(spec.get("context") or [])
    if ctx:
        parts.append(ctx)
    rules = rules_block(spec.get("rule_list") or [])
    if rules:
        parts.append(rules)
    if escalation_text:
        parts.append("## An earlier attempt did not finish\n" + escalation_text.rstrip() + "\n")
    if left_off:
        parts.append(left_off.rstrip() + "\n")
    parts.append("## Your stage\n" + stage_text.rstrip() + "\n")
    if with_answers and spec.get("answers") and not left_off:
        qa = "\n\n".join(f"Question: {a['question']}\nAnswer: {a['answer']}" for a in spec["answers"])
        parts.append("## Questions already answered\n" + qa + "\n")
    if tools_note:
        parts.append("## Running commands\n" + tools_note.rstrip() + "\n")
    parts.append(contract_block(spec["report_path"], spec.get("role", "worker"), bool(spec.get("planned_ok"))))
    return "\n".join(parts)


def resume_prompt(spec):
    a = spec["answers"][-1]
    return (f"Your question was answered.\n\nQuestion: {a['question']}\nAnswer: {a['answer']}\n\n"
            f"Continue the stage with this answer. When finished, write your report to {spec['report_path']} "
            f"(line 1 `STATUS: {'|'.join(status_words(spec))}`, optional `VERDICT: PASS|FINDINGS` on line 2). "
            f"Never commit or push.")


# ---------------------------------------------------------------- command line

ALWAYS_TOOLS = ("Read", "Grep", "Glob", "Skill")
SLIM_NEVER = {"Agent", "Task", "WebFetch", "WebSearch"}   # workers never start subagents or use the web


def slim_settings(home=None, hooks=False):
    """The --settings JSON of a slim worker start: no hooks, no auto-memory, the owner's personal CLAUDE.md left out."""
    home = home or os.path.expanduser("~")
    return json.dumps({"disableAllHooks": not hooks, "autoMemoryEnabled": False,
                       "claudeMdExcludes": [os.path.join(home, ".claude", "CLAUDE.md")]})


def tool_names(allowed):
    """Built-in tool names for `--tools`: the names in the allowed list without their `(...)` pattern, plus the always-on
    ones. An `Edit` rule covers every file-writing tool, so it also brings `Write`. Never an agent or web tool."""
    names = list(ALWAYS_TOOLS)
    for rule in allowed:
        name = rule.split("(", 1)[0].strip()
        for n in (name, "Write" if name == "Edit" else None):
            if n and n not in names and n not in SLIM_NEVER and re.match(r"^[A-Za-z]+$", n):
                names.append(n)
    return names


def build_cmd(spec, model, effort, allowed, disallowed, add_dirs, resume=None, permission_mode="acceptEdits", home=None):
    budget = spec.get("budget_usd") or DEFAULT_BUDGET
    slim = bool(spec.get("slim_start", False))   # the engine always sets it (pipeline default true)
    cmd = ["claude", "-p", "--model", model]
    if effort:
        cmd += ["--effort", effort]
    hooks = bool(spec.get("worker_hooks"))   # the repo's own hooks run (they read WORKBOY_RUN / WORKBOY_MAY_EDIT)
    settings = slim_settings(home, hooks) if slim else json.dumps({"disableAllHooks": not hooks})
    cmd += ["--max-budget-usd", str(budget), "--permission-mode", permission_mode, "--permission-prompts", "none",
            "--output-format", "stream-json", "--verbose",
            "--setting-sources", "project,local", "--settings", settings, "--strict-mcp-config"]
    if resume:
        cmd += ["--resume", resume]
    # variadic flags last: the prompt goes on stdin, never after them
    if add_dirs:
        cmd += ["--add-dir", *add_dirs]
    if slim:
        cmd += ["--tools", *tool_names(allowed)]
    cmd += ["--disallowedTools", *disallowed, "--allowedTools", *allowed]
    return cmd


def tools_for(spec, profile, rec):
    """(allowed, disallowed, permission_mode, note) for the stage's tool preset."""
    preset = spec.get("tools") or default_tools(spec["stage"]["id"])
    if preset == "readonly":
        # an Edit rule covers every file-writing tool; only the report (and the decisions file, and the staged files
        # the engine asked for, such as a split stage's plan) may be written
        paths = [spec["report_path"]] + ([spec["decisions_path"]] if spec.get("decisions_path") else [])
        paths += [staged for staged, _ in spec.get("copy_back") or []]
        return (READONLY_TOOLS + [f"Edit(/{p})" for p in paths], NEVER_TOOLS, "dontAsk", "")
    allowed, note = profile.worker_tools(rec, spec["run_dir"])
    return allowed, NEVER_TOOLS, "acceptEdits", note


# ---------------------------------------------------------------- stream-json

# Claude's own usage-limit replies: "Claude AI usage limit reached|1700000000", "You've hit your limit", "You've hit
# your 5-hour limit · resets 11:40pm", "5-hour limit reached ∙ resets 3pm". A reply that only mentions a rate limit (an
# ordinary API error, a 429 that clears in seconds, an answer quoting the words) is not one.
LIMIT_TEXT_RE = re.compile(r"^\W*(?:claude(?: ai)? usage limit reached\b|you(?:'|’)?ve hit your (?:[\w-]+ )?limit\b|"
                           r"(?:[\w-]+ )?(?:usage )?limit reached\s*(?:[|∙·]|$))", re.I)
LIMIT_TEXT_MAX = 300   # a limit reply is one short line


def limit_text(result):
    """True when a `result` event is an error whose text is Claude's usage-limit message (or that names the usage limit
    as its API error). Never for a run that wrote no result, or for a long or ordinary error text."""
    if not result or not result.get("is_error"):
        return False
    if str(result.get("api_error") or "").lower() == "usage_limit_reached":
        return True
    text = str(result.get("result") or "").strip()
    return 0 < len(text) <= LIMIT_TEXT_MAX and bool(LIMIT_TEXT_RE.search(text))


def parse_stream(path, offset=0):
    """Result text, cost, session and usage-limit state from the stream-json written after `offset`."""
    rate, result, other, session, model = None, None, [], None, None
    with open(path, "rb") as f:
        f.seek(offset)
        data = f.read().decode("utf-8", "replace")
    for line in data.splitlines():
        try:
            e = json.loads(line)
        except json.JSONDecodeError:
            other.append(line)
            continue
        if not isinstance(e, dict):
            continue
        if e.get("session_id"):
            session = e["session_id"]
        if e.get("type") == "system" and e.get("model"):
            model = e["model"]
        if e.get("type") == "rate_limit_event":
            rate = e.get("rate_limit_info") or rate
        elif e.get("type") == "result":
            result = e
    r = result or {}
    # The model's final answer is kept whole: a review stage's JSON answer can run past 15,000 characters, and cutting
    # its start (the old 12,000-character cap) lost the opening brace and with it the whole answer. Only the fallback,
    # the last non-JSON lines of a run that wrote no result, is capped.
    text = r.get("result") or "\n".join(other[-40:])[-12000:]
    failed = result is None or bool(r.get("is_error"))
    if r.get("modelUsage"):
        model = next(iter(r["modelUsage"]))
    out = {"text": text, "cost": float(r.get("total_cost_usd") or 0), "error": failed,
           "subtype": r.get("subtype", "no result"), "session_id": session, "model": model,
           "turns": r.get("num_turns"), "denials": [d.get("tool_name", "?") for d in (r.get("permission_denials") or [])
                                                    if isinstance(d, dict)],
           "limit": False, "reset": None, "usage": r.get("usage"), "model_usage": r.get("modelUsage"),
           "duration_ms": r.get("duration_ms"), "stop_reason": r.get("stop_reason")}
    limited = rate and rate.get("status") not in (None, "allowed", "allowed_warning")
    if failed and (limited or limit_text(r)):
        reset = (rate or {}).get("resetsAt")
        if not reset:
            m = re.search(r"\|(\d{10})\b", text)
            reset = int(m.group(1)) if m else None
        out.update(limit=True, reset=reset)
    return out


# ---------------------------------------------------------------- running-cost estimate (the meter)

# Used when models.toml has no [price.default]: high on purpose, so an unknown model never looks cheap.
FALLBACK_PRICE = {"input": 15.0, "cache_write": 30.0, "cache_read": 1.5, "output": 75.0}
USAGE_KEYS = (("in", "input_tokens"), ("cw", "cache_creation_input_tokens"), ("cr", "cache_read_input_tokens"),
              ("out", "output_tokens"))
# The usage of an `assistant` event carries only the first few output tokens of the message; the length of what it
# wrote (text, tool input, thinking signature) stands in for the rest, at about four characters a token.
OUT_CHARS_PER_TOKEN = 4
METER_RECENT = 50


def prices(models=None):
    return (models or load_models()).get("price") or {}


def price_for(model, table):
    m = str(model or "")
    for name, p in table.items():
        if name != "default" and name in m:
            return dict(FALLBACK_PRICE, **p)
    return dict(FALLBACK_PRICE, **(table.get("default") or {}))


def new_meter(offset=0):
    """The running-cost state of one step attempt, kept in the step record (small: one open message at a time)."""
    return {"offset": offset, "done": 0.0, "inv": 0.0, "cur": None, "recent": [], "session": None, "model": None,
            "cost": 0.0}


def _content_chars(content):
    n = 0
    for c in content if isinstance(content, list) else []:
        if not isinstance(c, dict):
            continue
        t = c.get("type")
        if t == "text":
            n += len(c.get("text") or "")
        elif t == "thinking":
            n += len(c.get("thinking") or "") + len(c.get("signature") or "")
        elif t == "tool_use":
            n += len(json.dumps(c.get("input"), ensure_ascii=False))
    return n


def message_cost(cur, table):
    p = price_for(cur.get("model"), table)
    out = max(cur.get("out", 0), cur.get("chars", 0) // OUT_CHARS_PER_TOKEN)
    return (cur.get("in", 0) * p["input"] + cur.get("cw", 0) * p["cache_write"] + cur.get("cr", 0) * p["cache_read"]
            + out * p["output"]) / 1e6


def meter_feed(meter, text, table):
    """Account the stream-json lines in `text`. One API message comes as several `assistant` events with the same id
    and the same usage, so usage is taken once per message. A `result` event's own total replaces the estimate of
    that CLI call. Pure; returns the meter with `cost` (the estimate of the attempt so far) updated."""
    for line in text.splitlines():
        try:
            e = json.loads(line)
        except (json.JSONDecodeError, ValueError):
            continue
        if not isinstance(e, dict):
            continue
        if e.get("session_id"):
            meter["session"] = e["session_id"]
        typ = e.get("type")
        if typ == "system" and e.get("model"):
            meter["model"] = e["model"]
        elif typ == "assistant" and isinstance(e.get("message"), dict):
            m = e["message"]
            mid = m.get("id") or ""
            usage = m.get("usage") if isinstance(m.get("usage"), dict) else {}
            chars = _content_chars(m.get("content"))
            model = m.get("model") or meter["model"]
            cur = meter["cur"]
            if cur and mid and cur["id"] == mid:
                for k, uk in USAGE_KEYS:
                    cur[k] = max(cur[k], int(usage.get(uk) or 0))
                cur["chars"] += chars
            elif mid and mid in meter["recent"]:
                # a late block of a message already counted: only what it wrote is new
                meter["inv"] += (chars // OUT_CHARS_PER_TOKEN) * price_for(model, table)["output"] / 1e6
            else:
                if cur:
                    meter["inv"] += message_cost(cur, table)
                    meter["recent"] = (meter["recent"] + [cur["id"]])[-METER_RECENT:]
                meter["cur"] = dict({k: int(usage.get(uk) or 0) for k, uk in USAGE_KEYS}, id=mid, model=model, chars=chars)
            if m.get("model"):
                meter["model"] = m["model"]
        elif typ == "result":
            cur = meter["cur"]
            total = e.get("total_cost_usd")
            if total is None:
                meter["done"] += meter["inv"] + (message_cost(cur, table) if cur else 0.0)
            else:
                meter["done"] += float(total)
            if cur:
                meter["recent"] = (meter["recent"] + [cur["id"]])[-METER_RECENT:]
            meter["inv"], meter["cur"] = 0.0, None
    cur = meter["cur"]
    meter["cost"] = round(meter["done"] + meter["inv"] + (message_cost(cur, table) if cur else 0.0), 6)
    return meter


def meter_read(meter, path, table):
    """Feed the meter with the complete lines the log gained since its offset (a half-written line waits)."""
    try:
        with open(path, "rb") as f:
            f.seek(meter["offset"])
            data = f.read()
    except OSError:
        return meter
    end = data.rfind(b"\n")
    if end < 0:
        return meter
    meter["offset"] += end + 1
    return meter_feed(meter, data[:end + 1].decode("utf-8", "replace"), table)


def continue_prompt(spec):
    return (f"Your previous run of this stage was stopped before it finished ({spec.get('resume_note') or 'interrupted'}). "
            f"Continue the stage from where you were: check `git status` and `git diff` for what is already done. "
            f"When finished, write your report to {spec['report_path']} (line 1 `STATUS: {'|'.join(status_words(spec))}`, "
            f"optional `VERDICT: PASS|FINDINGS` on line 2). Never commit or push.")


# ---------------------------------------------------------------- the adapter

def cmd_facts(cmd):
    """Model, effort, permission mode and tool lists, read back from a claude command line (for the activity log)."""
    def one(flag):
        return cmd[cmd.index(flag) + 1] if flag in cmd and cmd.index(flag) + 1 < len(cmd) else None

    def many(flag):
        if flag not in cmd:
            return None
        out = []
        for w in cmd[cmd.index(flag) + 1:]:
            if w.startswith("--"):
                break
            out.append(w)
        return out
    return {"model": one("--model"), "effort": one("--effort"), "permission_mode": one("--permission-mode"),
            "tools": many("--tools"), "allowed_tools": many("--allowedTools"), "disallowed_tools": many("--disallowedTools"),
            "resume": one("--resume"), "max_budget_usd": one("--max-budget-usd"), "add_dirs": many("--add-dir")}


class ClaudeAdapter:
    def home(self):
        return os.path.expanduser("~")

    def invoke(self, spec, cmd, prompt, timeout):
        env = dict(os.environ, WORKBOY_STEP="1")
        for k in ("CLAUDECODE", "CLAUDE_PROJECT_DIR"):
            env.pop(k, None)
        log = os.path.join(spec["step_dir"], "log")
        os.makedirs(spec["step_dir"], exist_ok=True)
        t0 = time.time()
        with open(log, "ab") as f:
            f.write(f"\n--- claude {' '.join(cmd[:4])} ... ---\n".encode())
            f.flush()
            offset = f.tell()
            proc = subprocess.Popen(cmd, cwd=spec["worktree"], env=env, stdin=subprocess.PIPE, stdout=f,
                                    stderr=subprocess.STDOUT, text=True)
            timed_out = False
            try:
                proc.communicate(prompt, timeout=timeout)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.communicate()
                timed_out = True
        parsed = parse_stream(log, offset)
        parsed["exit_code"] = proc.returncode if not timed_out else 124
        parsed["timed_out"] = timed_out
        self.keep_call(spec, cmd, prompt, parsed, time.time() - t0, offset, log)
        return parsed

    def keep_call(self, spec, cmd, prompt, parsed, seconds, offset, log):
        """Put this model call, whole, in the run's activity log (activity.model_call). Never raises."""
        try:
            import activity
            with open(log, "rb") as f:
                f.seek(offset)
                stream = f.read().decode("utf-8", "replace")
            facts = cmd_facts(cmd)
            stage = ((spec.get("stage") or {}).get("id") if isinstance(spec.get("stage"), dict) else None) \
                or os.path.basename(spec["step_dir"].rstrip("/"))
            if spec.get("package"):
                stage += "-" + str(spec["package"])
            activity.model_call(
                spec.get("run_dir"), stage, prompt, parsed.get("text") or "",
                extra_files={"stream.jsonl": stream}, **{**facts, "model": parsed.get("model") or facts["model"]},
                cost=parsed.get("cost"), usage=parsed.get("usage"), model_usage=parsed.get("model_usage"),
                turns=parsed.get("turns"), seconds=round(seconds, 1), api_ms=parsed.get("duration_ms"),
                session_id=parsed.get("session_id"), exit_code=parsed.get("exit_code"), subtype=parsed.get("subtype"),
                error=parsed.get("error"), timed_out=parsed.get("timed_out"), limit=parsed.get("limit"),
                denials=parsed.get("denials"), cwd=spec.get("worktree"), step_dir=spec.get("step_dir"),
                visit=spec.get("visit"), attempt=spec.get("attempt"), argv=cmd)
        except Exception:
            pass

    def run(self, spec):
        import workboy as fm
        t0 = time.time()
        home = self.home()
        stage = spec["stage"]
        models = load_models()
        model, effort = resolve_model({"model": spec.get("model"), "category": spec.get("category")}, models)
        if not model:
            raise RuntimeError("no model: the stage has neither a model nor a known category")
        profile = fm.load_profile(spec["profile"])
        rec = fm.load_run(spec["common"], spec["slug"])
        # The run folder is inside .git, which Claude Code refuses to let a worker write. The worker writes its report
        # (and decisions) in an outbox outside the repository; this adapter copies them into place afterwards.
        import tooling
        # `outbox` names the step (a split stage's package steps each have their own); older specs have none
        outbox = os.path.join(tooling.outbox_root(), spec["slug"], spec.get("outbox") or f"{stage['id']}-{spec['visit']}")
        os.makedirs(outbox, exist_ok=True)
        staged_report, staged_decisions = os.path.join(outbox, "report.md"), os.path.join(outbox, "decisions.md")
        # copy_back: [[staged path, real path]] of further files the worker writes in its outbox (a split stage's plan)
        copy_back = [(s, r) for s, r in spec.get("copy_back") or []]
        for q in [staged_report, staged_decisions] + [s for s, _ in copy_back]:
            if os.path.exists(q):
                os.remove(q)
        real_spec = spec
        spec = dict(spec, report_path=staged_report, decisions_path=staged_decisions)
        allowed, disallowed, pmode, note = tools_for(spec, profile, rec)
        add_dirs = [outbox]
        # no wall clock unless the stage sets one: the engine watches the step for stalls instead
        timeout = max(5.0, float(spec["timeout_s"]) - 5) if spec.get("timeout_s") else None
        with open(spec["prompt_file"]) as f:
            stage_text = f.read()
        esc_text = ""
        if spec.get("escalation_file") and os.path.isfile(spec["escalation_file"]):
            with open(spec["escalation_file"]) as f:
                esc_text = f.read()
        answered = bool(spec.get("answers"))
        res = None
        left_off, fresh_why = "", None
        # continue the session: after an answer, or after a stall / usage limit / timeout (`resume_note` says which)
        continuing = bool(spec.get("resume_session") and (answered or spec.get("resume_note")))
        if continuing and session_is_cold(spec.get("resume_last_active")):
            # idle past the prompt cache's life: resuming would re-write the whole transcript to the cache
            idle = int((time.time() - spec["resume_last_active"]) // 60)
            fresh_why = f"it has been idle for {idle} minutes, so continuing it would cost more than starting fresh"
        elif continuing:
            cmd = build_cmd(spec, model, effort, allowed, disallowed, add_dirs, resume=spec["resume_session"],
                            permission_mode=pmode)
            prompt = continue_prompt(spec) if spec.get("resume_note") else resume_prompt(spec)
            res = self.invoke(spec, cmd, prompt, timeout)
            if res["error"] and not res["limit"] and not os.path.exists(staged_report):
                res = None   # the session could not be resumed: start a fresh one with the question and answer
                fresh_why = "the earlier session could not be resumed"
        if res is None:
            if fresh_why:
                left_off = left_off_block(spec, fresh_why)
            prompt = build_prompt(spec, home, stage_text, note, esc_text, with_answers=answered, left_off=left_off)
            with open(os.path.join(spec["step_dir"], "claude-prompt.md"), "w") as f:
                f.write(prompt)
            cmd = build_cmd(spec, model, effort, allowed, disallowed, add_dirs, permission_mode=pmode)
            res = self.invoke(spec, cmd, prompt, timeout)
        if not os.path.isfile(staged_report) and re.match(r"^STATUS:\s*(%s)\s*$" % "|".join(status_words(spec)),
                                                          (res["text"] or "").lstrip().split("\n")[0]):
            # the worker gave its report as its final message instead of writing the file (seen with Haiku when a
            # shell write was denied): keep the work instead of counting the stage as incomplete
            with open(staged_report, "w") as f:
                f.write((res["text"] or "").lstrip().rstrip() + "\n")
        if os.path.isfile(staged_report):
            os.makedirs(os.path.dirname(real_spec["report_path"]), exist_ok=True)
            shutil.copyfile(staged_report, real_spec["report_path"])
        for staged, real in copy_back:
            if os.path.isfile(staged):
                os.makedirs(os.path.dirname(real), exist_ok=True)
                shutil.copyfile(staged, real)
        if os.path.isfile(staged_decisions) and os.path.getsize(staged_decisions):
            with open(staged_decisions) as f, open(os.path.join(spec["run_dir"], "artifacts", "decisions.md"), "a") as g:
                g.write(f.read().rstrip() + "\n\n")
        secs = round(time.time() - t0, 1)
        meta = {"model": res["model"] or model, "cost": res["cost"], "turns": res["turns"], "seconds": secs,
                "permission_denials": res["denials"], "session_id": res["session_id"], "subtype": res["subtype"],
                "timed_out": res["timed_out"]}
        if fresh_why:
            meta["fresh_instead_of_resume"] = fresh_why
        with open(os.path.join(spec["step_dir"], "meta.json"), "w") as f:
            json.dump(meta, f, indent=2)
        out = {"exit_code": res["exit_code"], "text": res["text"], "cost": res["cost"], "session_id": res["session_id"],
               "model": meta["model"], "limit_reset": None}
        if res["limit"]:
            import usagelimit   # a number, a numeric string or an ISO time; none: half an hour from now
            out["limit_reset"] = usagelimit.reset_epoch(res["reset"])
        return out

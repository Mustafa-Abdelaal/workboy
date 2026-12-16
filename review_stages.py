"""`workboy review`, part 2: the agent stages that turn setup.json into the review files.

    workboy review run <key>        (re)run the stages on an existing setup; `review start` and `resume` go on into them

Stages, in order (the plan's "workboy review" section):
0. settle (Sonnet, a rerun only): every open thread on the PR, read live, is fixed, not fixed, partly fixed or disputed.
   Threads this tool posted get a T label with a Verdict line (an approved one is replied to by `review post`); others'
   threads are settled for the record only. A new finding matching an open, not-fixed thread of this tool is folded
   into its settlement instead of being raised again.
1. change map (Haiku): CHANGES.md, drafted as JSON and rendered by the script, so later corrections apply per entry.
2. planner (Sonnet): slices of files, each with its rule files and model; the script holds it to 1-4 slices.
3. mechanical sweep (`offload ask --task review`, Haiku when offload declines or fails): candidates the script checks
   against the line at head; only those go on, to the reviewer of that file, who confirms or rejects each.
4. reviewers (Sonnet, in parallel): findings as JSON, plus corrections to the change map.
5. deep check (Opus, one agent; two when the input is large): every changed place in money, permission, sync and
   migration files, every flag, every Critical and Major finding to confirm, downgrade or reject.
6. merge (script): rulings, dedupe, match against RECORD.md, F-numbers, where each finding came from.
7. write: CHANGES.md, REVIEW-<date>.md (+ .json for posting later), RECORD.md.

Every finding is checked against a schema; one that misses a field goes back to its writer once, then is marked
incomplete. Agents read the worktree and run read-only git; none of them writes a file. Posting and the owner's
verdicts are part 3.

CHANGES.md class hover links. To add them to a hand-written CHANGES.md (every backticked class name alone, like
`InsuranceInvoiceReview`, becomes [`InsuranceInvoiceReview`](# "App\\Livewire\\Landlord\\InsuranceInvoiceReview")):

    python3 -c "import review_stages as r; p='CHANGES.md'; i=r.class_index('/path/to/worktree', ['app/A.php']); \\
        open(p,'w').write(r.linkify_classes(open(p).read(), i))"

`class_index(worktree_path, changed_files)` maps a short class name to its full name (changed files first, then app/
and tests/ by file name, unique names only); `changed_files` are paths or dicts with a `path`.
"""

import argparse
import concurrent.futures
import datetime
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import threading
import time

import activity
import branchcheck
import review as rv

HERE = os.path.dirname(os.path.realpath(__file__))
PROMPTS = os.path.join(HERE, "prompts", "review")

STAGE_MODELS = {"change-map": "haiku", "planner": "sonnet", "reviewer": "sonnet", "sweep": "haiku",
                "deep-check": "opus", "settle": "sonnet"}   # defaults; models.toml [review] wins
BUDGET = {"change-map": 1.0, "planner": 1.0, "reviewer": 6.0, "sweep": 0.5, "deep-check": 12.0, "settle": 3.0}
TIMEOUT = {"change-map": 900, "planner": 600, "reviewer": 2700, "sweep": 900, "deep-check": 3600, "settle": 1500}
SPEC_CHARS = 100_000            # the owner's spec goes into prompts whole up to this; past it, cut and said so
SLICE_MODELS = ("sonnet", "opus")
MAX_SLICES = 4
SMALL_PR_LINES = 400            # fewer changed lines than this: always one reviewer
DEEP_SPLIT_AT = 40              # changed places + flags + findings above this: two deep-check agents
FILE_DIFF_LINES = 300           # per-file diff cap; past it a file is shown by its stats and hunk headers only
MAP_DIFF_CHARS = 180_000        # all diffs given to the change map together
SLICE_DIFF_CHARS = 60_000       # diffs embedded in one reviewer's prompt (it reads the rest with git)
SWEEP_DIFF_CHARS = 150_000
OFFLOAD_DECLINED = 12
# Size guard: a finished prompt is estimated in tokens (characters / CHARS_PER_TOKEN) and must stay under its stage's
# ceiling, well below the 1,000,000-token window. Over it, the prompt is rebuilt shorter (levels 1 to 3, see SHRINK_WORDS).
CHARS_PER_TOKEN = 3.2
TOKEN_CEILING = {"planner": 150_000, "reviewer": 400_000, "sweep": 200_000, "deep-check": 400_000,
                 "change-map": 300_000, "settle": 200_000}
MAX_LEVEL = 3
LEVEL_FILE_LINES = (FILE_DIFF_LINES, 100, 0, 0)                    # per-file diff cap by level (0: hunk headers only)
LEVEL_TOTAL_SHARE = (1.0, 0.5, 0.25, 0.0)                            # share of the stage's diff budget by level
LEVEL_SPEC_CHARS = (10**9, 40_000, 20_000, 8_000)
LEVEL_CHANGES_CHARS = (10**9, 150_000, 60_000, 20_000)
STATS_ROWS_AT_MAX = 200         # at the last shrink step the file table lists only this many files, highest risk first
SHRINK_WORDS = ("", "each file's diff was cut shorter and long texts were trimmed",
                "diffs were replaced by hunk headers and long texts were trimmed",
                "no diffs are included, the file table lists only the highest-risk files and long texts were cut hard")
# Money: a call that runs out of budget is retried once with the budget doubled up to BUDGET_CEILING; every stage has a
# total spend ceiling over all its calls, retries and splits (BUDGET * SPEND_FACTOR, per planned call for the reviewers).
BUDGET_CEILING = 12.0
SPEND_FACTOR = {"deep-check": 1.5}
DEFAULT_SPEND_FACTOR = 3.0
# The code split (no model) used when the planner fails or a slice is too big for one reviewer.
MAX_FALLBACK_SLICES = MAX_SLICES * 2
SLICE_MAX_FILES = 150           # a reviewer gets more than this many files or lines: its slice is split in code
SLICE_MAX_LINES = 12_000
CHUNK_FILES = 60                # the split aims at chunks up to this size, larger only to stay within MAX_FALLBACK_SLICES
CHUNK_LINES = 2_500
NOT_REVIEWED_LISTED = 30        # files listed by name in the summary; the rest as "and N more"
DEEP_KINDS = ("money", "auth", "migration", "sync")
# Changed lines matching one of these (case-insensitive regex) send their hunk to the deep check whatever the file's path.
# .workboy.toml [review].deep_words or a profile's REVIEW_DEEP_WORDS replaces this table.
DEEP_WORDS = {
    "money": [r"price", r"total", r"amount", r"discount", r"co_?pay", r"balance", r"wallet", r"commission",
              r"DB::transaction", r"lockForUpdate"],
    "auth": [r"authori[sz]e", r"Gate::", r"->can(not)?\(", r"middleware\(", r"\bcan:"],
}
SYNC_PATTERNS = ["**/*Sync*", "**/*Tenant*", "**/*Landlord*", "**/Kafka/**", "**/*Kafka*"]
MAX_PARALLEL = 3                # WORKBOY_REVIEW_PARALLEL

SEVERITIES = ("Critical", "Major", "Minor")
LIKELIHOODS = ("happens in normal use", "needs unusual but possible steps in the UI",
               "only through a hand-made request or browser dev tools", "only in theory: no path found")
ORIGINS = ("introduced", "made worse", "already on main")
ORIGIN_WORDS = {"introduced": "introduced by this PR", "made worse": "made worse by this PR",
                "already on main": "already on main"}
CONFIDENCES = ("traced and confirmed", "read only")
LEDGER_STATUSES = ("open", "fixed", "disputed", "won't fix", "regressed")
LAYER_ORDER = ("routes", "controllers", "requests", "resources", "livewire", "views", "services", "models", "jobs",
               "migrations", "config", "tests", "other")
REVIEW_SKILLS = (".claude/skills/rx-code-review/SKILL.md", ".claude/skills/code-review/SKILL.md")


class StageError(rv.ReviewError):
    pass


class LimitStuck(StageError):
    """One stage hit Claude's usage limit usagelimit.MAX_HITS times in a row: the review stops (parked as interrupted,
    finished results kept) instead of calling Claude again forever."""


# ---------------------------------------------------------------- small helpers

def prompt_text(name, **values):
    with open(os.path.join(PROMPTS, name + ".md")) as f:
        text = f.read()
    values.setdefault("writing", _raw("writing"))
    values.setdefault("finding_format", _raw("finding-format"))
    values.setdefault("corrections_rules", _raw("corrections"))
    for k, v in values.items():
        text = text.replace("{{" + k + "}}", str(v))
    return text


def _raw(name):
    with open(os.path.join(PROMPTS, name + ".md")) as f:
        return f.read().strip()


def extract_json(text):
    """The JSON value in a model's reply: the last ```json block, else the outermost {...} or [...] (the one that opens
    first). None if none."""
    if not text:
        return None
    blocks = re.findall(r"```(?:json)?\s*\n(.*?)```", text, re.S)
    for b in reversed(blocks):
        try:
            return json.loads(b)
        except json.JSONDecodeError:
            pass
    pairs = [("{", "}"), ("[", "]")]
    firsts = [text.find(o) for o, _ in pairs]
    if firsts[1] != -1 and (firsts[0] == -1 or firsts[1] < firsts[0]):
        pairs.reverse()   # whichever bracket opens first: a one-item array is not read as its only object
    for open_c, close_c in pairs:
        s, e = text.find(open_c), text.rfind(close_c)
        if s != -1 and e > s:
            try:
                return json.loads(text[s:e + 1])
            except json.JSONDecodeError:
                pass
    return None


def git_out(wt, *args):
    p = subprocess.run(["git", *args], cwd=wt, text=True, capture_output=True, errors="replace")
    return p.stdout if p.returncode == 0 else ""


def diff_range(setup):
    """(base, head): the main branch's commit and the review worktree's. A setup made before reviews were diffed against
    main has only the target's commit."""
    return setup["shas"].get("base") or setup["shas"]["target"], setup["shas"]["head"]


def model_for(stage, override=None):
    """(model, effort) of a stage: the override (a slice's model), else models.toml [review], else STAGE_MODELS."""
    import claude_adapter
    models = claude_adapter.load_models()
    model = override or (models.get("review") or {}).get(stage) or STAGE_MODELS[stage]
    return claude_adapter.resolve_model({"model": model}, models)


def parallel():
    try:
        return max(1, int(os.environ.get("WORKBOY_REVIEW_PARALLEL") or MAX_PARALLEL))
    except ValueError:
        return MAX_PARALLEL


def call_agent(prompt, model, effort, step_dir, cwd, budget, timeout):
    """One agent through workboy's Claude CLI code: reads the worktree and runs read-only git, writes nothing.
    Returns {"text", "cost", "error", "model", "seconds", "limit", "reset"}: `limit` is True when Claude's usage limit
    stopped it, `reset` then the epoch time it resets (usagelimit.reset_epoch). The tests replace this function."""
    import claude_adapter
    os.makedirs(step_dir, exist_ok=True)
    with open(os.path.join(step_dir, "prompt.md"), "w") as f:
        f.write(prompt)
    spec = {"budget_usd": budget, "slim_start": True, "worker_hooks": False, "step_dir": step_dir, "worktree": cwd}
    allowed = list(claude_adapter.READONLY_TOOLS) + ["Bash(git blame:*)"]
    disallowed = ["Edit", "Write", "NotebookEdit", "Agent", "Task", "WebFetch", "WebSearch"] + claude_adapter.ENV_DENY
    cmd = claude_adapter.build_cmd(spec, model, effort, allowed, disallowed, [], permission_mode="default")
    t0 = time.time()
    step_id = os.path.basename(step_dir.rstrip("/"))
    title = activity.step_title(step_id)
    # the rows of this call carry its step id; this runs in a pool thread, so the id is set here, for this thread only
    with activity.in_step(step_id):
        activity.step_start(None, step_id, title, model=model, effort=effort)
        res = claude_adapter.ClaudeAdapter().invoke(spec, cmd, prompt, timeout)
        out = {"text": res.get("text") or "", "cost": float(res.get("cost") or 0.0), "error": bool(res.get("error")),
               "model": res.get("model") or model, "seconds": round(time.time() - t0, 1), "limit": bool(res.get("limit")),
               "reset": None, "subtype": res.get("subtype")}
        activity.step_end(None, step_id, title, "waiting for usage limit" if out["limit"] else (
            "failed" if out["error"] else "done"), seconds=out["seconds"], cost=out["cost"], model=out["model"],
            result_text=out["text"])
    if out["limit"]:
        import usagelimit
        out["reset"] = usagelimit.reset_epoch(res.get("reset"))
    return out


ANSWER_FILE = "answer.json"   # in a step folder: the last good answer, with the prompt and head commit it answered


def prompt_hash(prompt):
    return hashlib.sha256(prompt.encode("utf-8", "replace")).hexdigest()


def saved_answer(step_dir, prompt, head):
    """The answer a step gave in an unfinished earlier pass, when it answered this same prompt at this same head commit."""
    try:
        with open(os.path.join(step_dir, ANSWER_FILE)) as f:
            data = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("prompt_sha256") != prompt_hash(prompt) or data.get("head") != head:
        return None
    res = data.get("result")
    return res if isinstance(res, dict) and not res.get("error") else None


def keep_answer(step_dir, prompt, head, res):
    os.makedirs(step_dir, exist_ok=True)
    rv.runstatus.write_atomic(os.path.join(step_dir, ANSWER_FILE),
                              {"prompt_sha256": prompt_hash(prompt), "head": head,
                               "result": {k: res.get(k) for k in ("text", "cost", "error", "model", "seconds")}})


def drop_answer(step_dir):
    try:
        os.remove(os.path.join(step_dir, ANSWER_FILE))
    except OSError:
        pass


def replay_agent(step_dir, model):
    """`review run --reparse`: the answer a stage gave last time, read back from its saved log (the stream-json
    `claude -p` wrote). Calls no model. A step with no log comes back as an error with `missing` set."""
    import claude_adapter
    log = os.path.join(step_dir, "log")
    if not os.path.isfile(log):
        return {"text": "", "cost": 0.0, "error": True, "model": model, "seconds": 0, "missing": True}
    r = claude_adapter.parse_stream(log)
    return {"text": r["text"] or "", "cost": float(r["cost"] or 0.0), "error": bool(r["error"]),
            "model": r.get("model") or model, "seconds": 0, "replayed": True}


def est_tokens(text):
    return int(len(text) / CHARS_PER_TOKEN)


def failure_kind(res):
    """Why an agent call failed, when the retry logic knows a cure: "budget" (the call hit its dollar cap), "too long"
    (the prompt was over the model's window), else None."""
    sub = str(res.get("subtype") or "").lower()
    text = str(res.get("text") or "").lower()
    if "max_budget" in sub or "max budget" in text:
        return "budget"
    if "prompt is too long" in text or ("invalid_request" in (sub + text) and ("too long" in text or "too large" in text)):
        return "too long"
    return None


def why_words(res):
    """What to say in a failure about a call that was stopped, too big or retried: '' or 'reason; '."""
    if res.get("stopped"):
        return res["stopped"] + f" (${res.get('cost') or 0:.2f} spent by this call); "
    if res.get("too_big"):
        return res["too_big"] + "; "
    return ""


class Run:
    """One pass of the stages over a setup: keeps cost per stage and the status line up to date."""

    def __init__(self, setup, replay=False):
        self.setup = setup
        self.replay = replay               # `review run --reparse`: answers come from the saved step logs, no model runs
        self.dir = rv.review_dir(setup["key"])
        self.wt = setup["worktree"]["path"]
        self.base, self.head = diff_range(setup)
        self.steps = os.path.join(self.dir, "steps")
        setup["stages"] = {}
        setup.setdefault("warnings", [])   # part 1's setup warnings; kept as they are
        self.warnings = []                 # this pass's stage warnings, reset every run
        self.failures = []                 # stages that failed this pass: the review is incomplete when any
        self.unread = []                   # (heading, files) a failed stage left unread: listed once, in the summary
        setup["stage_warnings"] = self.warnings
        self.offload = None                # {"id", "total", "found", "ids"} of an offload sweep, rated after the reviewers
        self.reuse = False                 # an unfinished earlier pass at this head: its good answers are used again
        self.limit_until = None            # set while Claude's usage limit stops new agents (see wait_for_limit)
        self.limit_account = None
        self.limit_lock = threading.Lock()
        self.limit_hits = {}               # step folder -> usage-limit hits in a row (reset by a call that got through)
        self.limit_stuck = None            # (step folder, hits) once a stage hit the limit usagelimit.MAX_HITS times
        self.spent = {}                    # stage -> dollars spent on it this pass, over every call, retry and split
        self.ceilings = {}                 # stage -> total spend ceiling, when a stage sets its own (see spend_ceiling)
        self.spend_lock = threading.Lock()
        rv.bind_activity(setup)            # model calls, commands and notes of this pass go to the run's activity.jsonl
        activity.log(None, "event", f"review pass started ({'reparse of saved answers' if replay else 'live'}) for review "
                     f"{setup.get('key')}", replay=replay, worktree=self.wt, base=self.base, head=self.head)

    def phase(self, words):
        activity.log(None, "event", f"review phase: {words}")
        rv.set_phase(self.setup, words, "reviewing")
        self.keep_env_up()

    env_checked = 0.0

    def keep_env_up(self):
        """Before each stage: Docker, MySQL and the review's container up again if they died mid-review (at most once a
        minute). A failure is said and logged but never stops the review: its agents read the code, not the container."""
        if self.replay or time.time() - self.env_checked < 60:
            return
        self.env_checked = time.time()
        try:
            rv.heal_container(self.setup)
        except Exception as e:
            rv.say(f"note: could not start the review's container ({str(e)[:200]}); carrying on without it")

    def ask(self, stage, label, prompt, model=None, effort=None):
        """Call one agent for `stage`; records its cost under `label`. Returns the call result.
        `prompt` is the finished text, or a function level -> text that can build it shorter (see run_fit)."""
        if model is None:
            model, effort = model_for(stage)
        step_dir = os.path.join(self.steps, rv.slugify(label))
        build = prompt if callable(prompt) else (lambda level, text=prompt: text)
        res = self.run_fit(stage, label, build, model, effort, step_dir)
        self.record_ask(label, res, model, step_dir)
        return res

    def record_ask(self, label, res, model, step_dir):
        """The cost row and the warning for a finished call. Main thread only (see add_cost)."""
        self.add_cost(label, res.get("model") or model, res.get("cost") or 0.0, "failed" if res.get("error") else "done",
                      self.missing_note(label, res, step_dir) or res.get("note"))
        if res.get("error") and (res.get("stopped") or res.get("too_big")):
            self.warn(f"the {label} did not run to the end: {res.get('stopped') or res.get('too_big')}")

    # ---- the size guard, retries and the spend ceiling

    def spend_ceiling(self, stage):
        return self.ceilings.get(stage) or BUDGET[stage] * SPEND_FACTOR.get(stage, DEFAULT_SPEND_FACTOR)

    def charge(self, stage, cost):
        with self.spend_lock:
            self.spent[stage] = self.spent.get(stage, 0.0) + float(cost or 0.0)

    def headroom(self, stage):
        with self.spend_lock:
            return self.spend_ceiling(stage) - self.spent.get(stage, 0.0)

    def note(self, msg, step_dir=None):
        """Said on screen and put in the run's activity log; with `step_dir`, also in that step's own retries.log."""
        rv.say(msg)
        activity.log(None, "event", msg)
        if step_dir:
            try:
                os.makedirs(step_dir, exist_ok=True)
                with open(os.path.join(step_dir, "retries.log"), "a") as f:
                    f.write(msg + "\n")
            except OSError:
                pass

    def fit(self, stage, build, start=0, max_level=MAX_LEVEL, label=None, step_dir=None):
        """(prompt, level) for the first shrink level from `start` whose prompt stays under the stage's token ceiling, or
        None when even the last allowed level is too big (the caller then splits the work). A shortened prompt ends
        with a note saying what was cut, and the cut is written to the run log."""
        ceiling = TOKEN_CEILING[stage]
        for level in range(start, max_level + 1):
            text = build(level)
            tokens = est_tokens(text)
            if tokens <= ceiling:
                if level:
                    text += (f"\n\n---\nNOTE: this prompt was shortened to fit the size limit (step {level} of {MAX_LEVEL}): "
                             f"{SHRINK_WORDS[level]}. Read what is missing with read-only git in the worktree.\n")
                    self.note(f"size guard: the {label or stage} prompt was shortened to step {level} ({SHRINK_WORDS[level]}); "
                              f"about {tokens:,} tokens", step_dir)
                return text, level
            self.note(f"size guard: the {label or stage} prompt is about {tokens:,} tokens, over the {ceiling:,} limit "
                      f"(shrink step {level})", step_dir)
        return None

    def run_fit(self, stage, label, build, model, effort, step_dir, first=None, timeout=None):
        """One agent call with the guards around it. `build(level)` makes the prompt; `first` is (prompt, level) when the
        caller already fitted it. Over the size limit at every step: no call, result has `too_big`. Out of budget
        (error_max_budget_usd): once more with the budget doubled (at most BUDGET_CEILING, and what the stage's spend
        ceiling still allows) and a shorter prompt. Prompt too long: once more one step shorter. A stage over its spend
        ceiling is stopped: result has `stopped`. The result's cost is the sum over every attempt; `note` says what
        was retried. Safe in the reviewers' thread pool."""
        budget, level, total, notes, res = BUDGET[stage], 0, 0.0, [], None
        timeout = timeout or TIMEOUT[stage]
        for attempt in range(2):
            if attempt == 0 and first:
                got = first
            else:
                got = self.fit(stage, build, level, label=label, step_dir=step_dir)
            if got is None:
                res = dict(res or {"text": "", "model": model}, text="", error=True, limit=False,
                           too_big=f"the prompt is over the {TOKEN_CEILING[stage]:,}-token limit even when shortened")
                break
            prompt, level = got
            if self.headroom(stage) <= 0:
                res = dict(res or {"text": "", "model": model}, text="", error=True, limit=False, stopped=(
                    f"stopped: the {stage} stage already spent ${self.spent.get(stage, 0):.2f}, its ceiling is "
                    f"${self.spend_ceiling(stage):.2f}"))
                break
            res = self.call_agent(prompt, model, effort, step_dir, self.wt, budget, timeout)
            cost = float(res.get("cost") or 0.0)
            total += cost
            self.charge(stage, cost)
            kind = failure_kind(res)
            failed = res.get("error") or (kind == "budget" and not res.get("text"))
            if not failed or res.get("limit") or attempt == 1:
                break
            if kind == "budget":
                room = self.headroom(stage)
                bigger = min(budget * 2, BUDGET_CEILING, room)
                if bigger <= budget:
                    res = dict(res, stopped=(f"stopped: ran out of its ${budget:.2f} budget and the {stage} stage has "
                                             f"${max(room, 0):.2f} left of its ${self.spend_ceiling(stage):.2f} ceiling "
                                             f"(${self.spent.get(stage, 0):.2f} spent)"))
                    break
                notes.append(f"out of budget at ${cost:.2f}: tried again with ${bigger:.2f} and a shorter prompt")
                budget, level = bigger, min(level + 1, MAX_LEVEL)
            elif kind == "too long":
                if level >= MAX_LEVEL:
                    break
                notes.append("prompt too long for the model: tried again one step shorter")
                level += 1
            else:
                break
            self.note(f"{label}: {notes[-1]}", step_dir)
        out = dict(res, cost=round(total, 4))
        if notes:
            out["note"] = "; ".join(notes)
            out["retried"] = len(notes)
        return out

    def call_agent(self, prompt, model, effort, step_dir, cwd, budget, timeout):
        """The model call, or on a reparse its saved answer. Safe to run in the reviewers' thread pool.
        Continuing an unfinished pass at the same head commit, a step that already answered this same prompt is not
        called again (its answer comes back with cost 0 and `reused`). On a usage limit: in the main thread it waits
        (wait_for_limit) and calls again; in a pool thread it comes back at once with `limit` set, and no new agent
        starts until the main thread has waited."""
        if self.replay:
            return replay_agent(step_dir, model)
        if self.reuse:
            got = saved_answer(step_dir, prompt, self.head)
            if got:
                return dict(got, cost=0.0, reused=True, reused_cost=float(got.get("cost") or 0.0))
        main = threading.current_thread() is threading.main_thread()
        while True:
            if self.limit_until is not None:
                if not main:   # another agent hit the limit: do not start this one now
                    return {"text": "", "cost": 0.0, "error": True, "model": model, "seconds": 0, "limit": True,
                            "reset": self.limit_until, "deferred": True}
                self.wait_for_limit()
            drop_answer(step_dir)
            res = call_agent(prompt, model, effort, step_dir, cwd, budget, timeout)
            if not res.get("limit"):
                with self.limit_lock:
                    self.limit_hits.pop(step_dir, None)   # the call got through: the next limit hit counts from 1
                if not res.get("error"):
                    keep_answer(step_dir, prompt, self.head, res)
                return res
            self.note_limit(res, step_dir)
            if not main:
                return res

    def note_limit(self, res, step_dir):
        """An agent hit Claude's usage limit: from now on no new agent starts until the wait is over. The wait is never
        shorter than the backoff for this stage's hits in a row (60 s, 2, 5, then 10 minutes); the usagelimit.MAX_HITS-th
        hit in a row marks the review as stuck, and wait_for_limit then stops it."""
        import usagelimit
        with self.limit_lock:
            n = self.limit_hits.get(step_dir, 0) + 1
            self.limit_hits[step_dir] = n
            if usagelimit.too_many(n):
                self.limit_stuck = self.limit_stuck or (step_dir, n)
            until = usagelimit.wait_until(res.get("reset"), n)
            if self.limit_until is None:
                self.limit_account = usagelimit.account_id()
            self.limit_until = until if self.limit_until is None else max(self.limit_until, until)
            activity.log(None, "event", f"usage limit hit by the agent in {os.path.basename(step_dir)} ({n} in a row); "
                         f"no new agent starts until {usagelimit.clock(self.limit_until)}")

    def wait_for_limit(self):
        """Main thread only: say what is happening, set the review's status to waiting for the usage limit, and wait
        until the reset time or a change of Claude account (`workboy retry` stops this process and carries on in a
        new one). Finished stage results stay; the agent that hit the limit runs again afterwards. Raises LimitStuck
        when one stage has hit the limit too many times in a row."""
        import usagelimit
        until = self.limit_until
        if until is None:
            return
        retry = f"workboy retry {self.setup['key']}"
        if self.limit_stuck:
            step_dir, n = self.limit_stuck
            raise LimitStuck(usagelimit.stuck_words(
                f"the agent in {activity.step_title(os.path.basename(step_dir.rstrip('/')))}", n, retry))
        phase = self.setup.get("phase")
        rv.say(usagelimit.waiting_words(until, retry))
        self.setup["limit_until"] = until
        rv.set_phase(self.setup, usagelimit.short_status(until), "reviewing")
        why = usagelimit.wait(until, self.limit_account)
        rv.say(f"carrying on with the review: {why}")
        activity.log(None, "event", f"usage limit wait over: {why}")
        with self.limit_lock:
            self.limit_until = None
            self.limit_account = None
        self.setup["limit_until"] = None
        rv.set_phase(self.setup, phase or "reviewing", "reviewing")

    def missing_note(self, label, res, step_dir):
        """On a reparse, a step with no saved log: warned about, and the note for its cost-table row. Continuing an
        unfinished pass, a step whose answer was used again: says so (its cost was counted by that pass)."""
        if res.get("reused"):
            return f"answer from the unfinished earlier pass used again (${res.get('reused_cost') or 0:.2f}, counted then)"
        if not res.get("missing"):
            return None
        self.warn(f"no saved answer for the {label} (no log in {os.path.relpath(step_dir, self.dir)}); it stays failed")
        return "no saved answer"

    def unusable(self, label, why="no usable answer"):
        """A stage whose call ended but whose answer could not be used: `failed` in the cost table, not `done`."""
        rec = self.setup["stages"].get(label)
        if rec is None:
            return
        rec["status"] = "failed"
        rec.setdefault("note", why)
        rv.save_setup(self.setup)

    def add_cost(self, label, model, cost, status, note=None):
        """Called from the main thread only (results of parallel calls are recorded as they arrive)."""
        rec = self.setup["stages"].setdefault(label, {"model": model, "cost_usd": 0.0, "status": status})
        rec["cost_usd"] = round(rec["cost_usd"] + float(cost or 0.0), 4)
        rec["status"], rec["model"] = status, model
        if note:
            rec["note"] = note
        self.setup["cost_usd"] = round(self.setup.get("cost_usd", 0.0) + float(cost or 0.0), 4)
        rv.save_setup(self.setup)
        rv.write_status(self.setup)

    def warn(self, msg):
        self.warnings.append(msg)
        rv.say(f"warning: {msg}")

    def fail(self, what, unread_heading=None, files=()):
        """A stage that failed: named in the review's Result line, RECORD.md and the status. `files` it left unread
        are listed once each, under `unread_heading`, in the review's summary only."""
        self.failures.append(what)
        files = list(dict.fromkeys(files))
        if unread_heading and files:
            self.unread.append((unread_heading, files))

    def old_path(self, path):
        f = next((x for x in self.setup["changed_files"] or [] if x["path"] == path), None)
        return (f or {}).get("old_path") or None


# ---------------------------------------------------------------- diffs and hunks

HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", re.M)


def diff_args(base, head, path, old_path=None):
    """Diff arguments for one file: a renamed one is diffed against its old path (-M), so only real changes show."""
    if old_path and old_path != path:
        return ["-M", f"{base}...{head}", "--", old_path, path]
    return [f"{base}...{head}", "--", path]


def hunks(wt, base, head, path, old_path=None):
    """New-side line ranges [[first, last]] the PR adds or changes in `path`. A pure deletion is [[c, c]]: the line
    after which lines were removed (its neighbours count as touched too)."""
    out = []
    for m in HUNK_RE.finditer(git_out(wt, "diff", "-U0", "--no-color", *diff_args(base, head, path, old_path))):
        c, d = int(m.group(3)), int(m.group(4)) if m.group(4) is not None else 1
        out.append([c, c + d - 1] if d > 0 else [max(c, 1), c + 1])
    return out


def file_diff(wt, base, head, path, cap=FILE_DIFF_LINES, old_path=None):
    """(text, cut): the file's diff, or its stats and hunk headers when longer than `cap` lines (cap 0: always)."""
    text = git_out(wt, "diff", "--no-color", *diff_args(base, head, path, old_path))
    lines = text.splitlines()
    if cap and len(lines) <= cap:
        return text, False
    heads = [l for l in lines if l.startswith("@@")]
    return (f"(diff of {len(lines)} lines cut: {len(heads)} changed places; the first {cap // 3} lines, then the "
            "hunk headers)\n" + "\n".join(lines[:cap // 3]) + "\n...\n" + "\n".join(heads[:200]) + "\n"), True


def diffs_block(run, files, total_cap, level=0):
    """The files' diffs, shorter at each shrink level: a lower per-file cap and total, then hunk headers only, then
    none at all (the reviewer reads them with git)."""
    if level >= MAX_LEVEL:
        return f"(the diffs of these {len(files)} file(s) are not included: read them with git)\n", [f["path"] for f in files]
    total_cap = int(total_cap * LEVEL_TOTAL_SHARE[level])
    parts, used, cut = [], 0, []
    for f in files:
        if f.get("status") == "D":
            parts.append(f"### {f['path']} (deleted)\n")
            continue
        text, was_cut = file_diff(run.wt, run.base, run.head, f["path"], LEVEL_FILE_LINES[level], f.get("old_path"))
        if used + len(text) > total_cap:
            heads = [l for l in text.splitlines() if l.startswith("@@")]
            text, was_cut = "(not shown: the total size limit was reached; hunk headers only)\n" + "\n".join(heads[:80]) + "\n", True
        used += len(text)
        if was_cut:
            cut.append(f["path"])
        parts.append(f"### {f['path']} (+{f.get('added')} -{f.get('deleted')})\n```diff\n{text}```\n")
    return "\n".join(parts), cut


def risk_order(f):
    return (-len(set(f.get("kinds") or []) & set(DEEP_KINDS)), -((f.get("added") or 0) + (f.get("deleted") or 0)), f["path"])


def stats_block(files, level=0):
    """The file table. At the last shrink level only the highest-risk files are listed, and it says how many are not."""
    shown = files
    if level >= MAX_LEVEL and len(files) > STATS_ROWS_AT_MAX:
        shown = sorted(files, key=risk_order)[:STATS_ROWS_AT_MAX]
    rows = ["| File | Status | + | - | Kinds | Rule files |", "|---|---|---|---|---|---|"]
    for f in shown:
        rows.append(f"| {f['path']} | {status_word(f['status'])} | {f.get('added')} | {f.get('deleted')} | "
                    f"{', '.join(f.get('kinds') or []) or '-'} | {', '.join(f.get('rule_files') or []) or '-'} |")
    if len(shown) < len(files):
        rows.append(f"\n{len(files) - len(shown)} more files not listed (the {len(shown)} with the highest risk and the most "
                    "changed lines are shown). Read the others with git.")
    return "\n".join(rows)


def trim_text(text, limit, what):
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n\n[cut: {len(text) - limit:,} more characters of {what} are not shown]"


def spec_at(setup, level=0):
    """The PR and spec text, cut at the shrink levels, with the merge-noise notes (see noise_block) after it."""
    return trim_text(spec_block(setup), LEVEL_SPEC_CHARS[level], "the spec") + noise_block(setup)


def changes_at(changes_md, level=0):
    return trim_text(changes_md, LEVEL_CHANGES_CHARS[level], "the change map")


def noise_block(setup):
    """Text for the prompts when part 1 dropped merge noise from the changed files or a script merged conflicts."""
    out = []
    n = setup.get("noise") or {}
    if n:
        ex = ", ".join(f"`{x}`" for x in (n.get("dropped_examples") or [])[:5])
        out.append(f"The file list is already cleaned. Git showed {n.get('diff_files', '?')} files against the target, but only "
                   f"{n.get('kept', '?')} are this PR's: the rest were dropped as merge noise"
                   + (f" ({n['why']})" if n.get("why") else "") + (f", for example {ex}" if ex else "")
                   + ". Do not go looking for the dropped files with git, and do not review or mention them.")
    both = [a.get("file") for a in setup.get("auto_resolved") or [] if a.get("method") == "both sides (script)"]
    if both:
        out.append("A script merged these files by keeping both sides of a conflict: " + ", ".join(f"`{x}`" for x in both[:30])
                   + (f" and {len(both) - 30} more" if len(both) > 30 else "")
                   + ". Odd duplicated lines or leftover conflict-style lines in them are merge residue: ignore them, "
                   "they are not findings.")
    return ("\n\n" + "\n\n".join(out)) if out else ""


def status_word(st):
    return {"A": "new", "D": "deleted", "R": "renamed", "C": "copied"}.get(st, "changed")


def spec_block(setup):
    pr = setup.get("pr") or {}
    out = [f"PR {pr.get('id')}: {pr.get('title', '')} ({pr.get('source_branch')} into {pr.get('target_branch')}, "
           f"by {pr.get('author')})"]
    b = setup.get("branches") or {}
    if b:
        out.append(f"Under review: the branch {b['feature']} with the latest {b['main']} merged in; the change is what it "
                   f"adds to {b['main']}."
                   + (f" The PR is opened from {b['pivot']}, a throwaway merge branch that is not reviewed."
                      if b.get("pivot") else ""))
        if b.get("target") == b.get("main"):
            out.append(f"This PR goes straight to production (it targets {b['main']}). Judge production safety too: "
                       "migrations on live data, old rows, jobs already queued, config that must exist before the deploy.")
    if pr.get("description"):
        out.append("PR description:\n" + pr["description"][:4000])
    for w in setup.get("work_items") or []:
        out.append(f"Work item {w.get('id')} ({w.get('type')}): {w.get('title')}\n"
                   f"Description:\n{(w.get('description') or '')[:4000]}\n"
                   f"Acceptance criteria:\n{(w.get('acceptance_criteria') or '-')[:4000]}")
    if setup.get("spec"):
        text = setup["spec"]["text"]
        if len(text) > SPEC_CHARS:
            path = os.path.join(rv.review_dir(setup["key"]), "spec.md")
            text = (text[:SPEC_CHARS] + f"\n\n(The spec is cut here: it is {len(text)} characters and only the first "
                    f"{SPEC_CHARS} are shown. Read the rest in {path} before you judge against it.)")
        out.append("The owner's spec and what to look at:\n" + text)
    if setup.get("focus"):
        out.append("The owner also asked you to check: " + setup["focus"])
    return "\n\n".join(out)


def agreement_block(setup):
    """What reviewers check besides correctness: code, docs or specs, and tests saying the same thing."""
    if setup.get("spec"):
        what = ("Check that the code, the changed docs and specs, and the new or updated tests all match the owner's spec "
                "(above) and each other.")
    else:
        what = "Check that the code, the changed docs and specs, and the tests agree with each other in logic."
    return ("Docs and specs this PR changes are under review too: never treat one as true just because it is committed. "
            f"{what} A mismatch is a finding: say which side looks wrong and why. This comes on top of the normal "
            "correctness review, not instead of it.")


def entry_block(setup):
    ep = setup.get("entry_points") or {}
    if not ep.get("laravel"):
        return ep.get("note") or "none found"
    lines = []
    for d in ep.get("direct") or []:
        routes = f" routes: {', '.join(str(r) for r in d['routes'][:8])}" if d.get("routes") else ""
        lines.append(f"- {d['type']}: {d['file']}" + (f":{d['line']} {d.get('text', '')}" if d.get("line") else "") + routes)
    for r in ep.get("reached") or []:
        got = ", ".join(f"{g.get('type', '')} {g.get('file', g)}" if isinstance(g, dict) else str(g) for g in r["reached"][:10])
        lines.append(f"- {r['from']} is reached from: {got or 'nothing found'}")
    return "\n".join(lines) or "none found"


def review_skill(setup):
    """The repo's own review skill, if it has one: the settings file's [review].skill (data/repos/<name>.toml or .workboy.toml), else a known path."""
    wt = setup["worktree"]["path"]
    import workboy as fm
    cfg = (fm.repo_config(setup["repo"]["path"]) or {}).get("review") or {}
    for rel in ([cfg["skill"]] if cfg.get("skill") else []) + list(REVIEW_SKILLS):
        if os.path.isfile(os.path.join(wt, rel)):
            return rel
    return None


def method_block(setup, deep=False):
    skill = review_skill(setup)
    if not skill:
        return "Use your own judgement, following the steps below."
    part = "its \"Deep check\" section" if deep else "its checking steps (the questions, the bar for a finding, the deep-check triggers, the severity scale)"
    return (f"This repo has its own review skill: read `{skill}` first and follow {part}. Two exceptions: skip its "
            "mechanical sweep, and do not use its output format: return findings in the JSON format below, which "
            "carries every field its finding record asks for and a few more.")


# ---------------------------------------------------------------- stage 1: the change map

def change_map(run):
    s = run.setup
    files = s["changed_files"] or []
    run.phase("writing the change map")
    cuts = {}

    def build(level):
        diffs, cuts["cut"] = diffs_block(run, files, MAP_DIFF_CHARS, level)
        return prompt_text("change-map", pr=spec_at(s, level), stats=stats_block(files, level),
                           entry_points=trim_text(entry_block(s), 20_000, "the entry points"), diffs=diffs)
    res = run.ask("change-map", "change map", build)
    cut = cuts.get("cut", [])
    data = extract_json(res["text"]) if not res.get("error") else None
    cmap = normalise_map(data if isinstance(data, dict) else {}, files)
    if not isinstance(data, dict):
        run.unusable("change map")
        run.warn("the change map model gave no usable answer; CHANGES.md lists the files from git only")
        run.fail(f"the change map failed ({why_words(res)}CHANGES.md lists the files from git only)")
        cmap["drafted_by"] = None
    else:
        cmap["drafted_by"] = res.get("model")
    cmap["cut"] = cut
    return cmap


def normalise_map(data, files):
    """The change map as the renderer uses it. Older answers (one `unusual` paragraph per file, `qc` as one string,
    a flat `unusual` list, routes with only a `route` string, no flows) are split into the same lists, so
    `review run --reparse` lays old reviews out the new way. New keys: routes[] screen, method, uri, qc as
    {title, setup, do, expect}; flows[] name, steps, small, files; file methods[] `change` (added or changed)."""
    by_path = {}
    for e in data.get("files") or []:
        if isinstance(e, dict) and e.get("path"):
            by_path[e["path"]] = e
    out_files = []
    for f in files:
        e = by_path.get(f["path"], {})
        layer = e.get("layer") if e.get("layer") in LAYER_ORDER else guess_layer(f)
        risk = norm(e.get("risk")).lower()
        watch = e.get("watch_out") if e.get("watch_out") is not None else e.get("unusual")
        status = status_word(f["status"])
        out_files.append({"path": f["path"], "status": status, "layer": layer,
                          "added": f.get("added"), "deleted": f.get("deleted"),
                          "what": strip_size(e.get("what")) or "(no summary from the change map)", "why": norm(e.get("why")),
                          "methods": method_points(e.get("methods"), default_change(status)), "watch_out": split_points(watch),
                          "risk": risk if risk in ("high", "medium", "low") else None, "corrected": False})
    routes = [normalise_route(r) for r in data.get("routes") or [] if isinstance(r, dict) and (r.get("screen") or r.get("route"))]
    top = data.get("top") if data.get("top") is not None else data.get("unusual")
    return {"summary": norm(data.get("summary")) or "(no summary from the change map)", "files": out_files,
            "routes": routes, "flows": normalise_flows(data.get("flows"), files), "top": top_points(top),
            "summary_corrected": False}


def default_change(status):
    return "Added" if status == "new" else "Changed"


def normalise_flows(value, files):
    """Flows as {name, steps, small, files}, files only those in the PR. Flows are never corrected by reviewers."""
    known = {f["path"] for f in files}
    out = []
    for fl in value or []:
        if not isinstance(fl, dict) or not norm(fl.get("name")):
            continue
        paths = [p for p in (fl.get("files") or []) if isinstance(p, str) and p in known]
        out.append({"name": norm(fl["name"]), "steps": split_points(fl.get("steps"), sentences=False),
                    "small": norm(fl.get("small")), "files": paths})
    return out


SIZE_FILLER_RE = re.compile(r"^New\b[^.]{0,30}?\b\d+ lines(?:\.|,(?: and)?)\s*")


def strip_size(text):
    """`text` without an opening "New service, 162 lines, and ...": the heading already gives status and size."""
    text = SIZE_FILLER_RE.sub("", norm(text), count=1)
    return text[:1].upper() + text[1:]


QC_LABELS_RE = re.compile(r"(?i)\b(setup|action|do|expect(?:ed)?)\s*:\s*")


def qc_items(value):
    """QC checks as [{title, setup, do, expect}]. Accepts the new dicts, or the old strings (one check each, or a
    numbered list in one string) with "Setup: ... Action: ... Expect: ..." split on those labels."""
    out = []
    for v in value if isinstance(value, (list, tuple)) else split_points(value, sentences=False):
        if isinstance(v, dict):
            item = {k: norm(v.get(k)) for k in ("title", "setup", "do", "expect")}
            item["do"] = item["do"] or norm(v.get("action"))
            if not item["title"]:
                item["title"] = first_sentence(item["do"] or item["setup"] or item["expect"])
        elif isinstance(v, str) and norm(v):
            text = norm(v)
            marks = list(QC_LABELS_RE.finditer(text))
            item = {"title": "", "setup": "", "do": "", "expect": ""}
            if marks:
                head = text[:marks[0].start()].strip(" .:;-")
                for i, m in enumerate(marks):
                    end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
                    key = {"setup": "setup", "action": "do", "do": "do"}.get(m.group(1).lower(), "expect")
                    item[key] = text[m.end():end].strip()
                item["title"] = head or first_sentence(item["do"] or item["setup"] or item["expect"])
            else:
                item["title"] = text
        else:
            continue
        if item["title"]:
            out.append(item)
    return out


def qc_text(q):
    return " ".join(q[k] for k in ("title", "setup", "do", "expect") if q.get(k))


def normalise_route(r):
    screen = norm(r.get("screen")) or norm(r.get("route"))
    method = norm(r.get("method")).upper()
    return {"screen": screen, "route": norm(r.get("route")) or screen, "method": method or None,
            "uri": norm(r.get("uri")).strip("`") or None, "what_changed": norm(r.get("what_changed")),
            "risk": norm(r.get("risk")).lower() or None, "risk_reason": norm(r.get("risk_reason")),
            "qc": qc_items(r.get("qc")), "corrected": r.get("corrected") or False}


def top_points(value):
    out = []
    for t in value or []:
        if isinstance(t, dict) and norm(t.get("point")):
            out.append({"file": t.get("file") or None, "point": norm(t["point"])})
        elif isinstance(t, str) and norm(t):
            out.append({"file": None, "point": norm(t)})
    return out


CHANGE_WORDS = ("Added", "Changed", "Removed", "Renamed", "Moved")


def method_points(value, default="Changed"):
    """One line per method, keyword first: "Added `foo()`: does X". The keyword comes from the method's `change`
    ("added" or "changed"), else `default` (Added for a new file, Changed otherwise)."""
    out = []
    for m in value or []:
        if isinstance(m, dict) and (m.get("name") or m.get("does")):
            name = norm(m.get("name")).strip("`")
            word = {"added": "Added", "changed": "Changed", "removed": "Removed"}.get(norm(m.get("change")).lower(), default)
            does = norm(m.get("does"))
            out.append(f"{word} `{name}`" + (f": {does}" if does else "") if name else does)
        elif isinstance(m, str) and norm(m):
            text = norm(m)
            out.append(text if text.split(" ", 1)[0] in CHANGE_WORDS else f"{default} {text}")
    return out


NUMBERED_RE = re.compile(r"(?:^|\s)\(?(\d{1,2})[).]\s+")


def numbered_items(text):
    """The items of an inline numbered list ("1) a. 2) b."), or None when the text is not one."""
    text = norm(text)
    marks = list(NUMBERED_RE.finditer(text))
    nums = [int(m.group(1)) for m in marks]
    if len(marks) < 2 or nums != list(range(nums[0], nums[0] + len(nums))) or nums[0] != 1:
        return None
    head = text[:marks[0].start()].strip()
    items = [text[m.end():(marks[i + 1].start() if i + 1 < len(marks) else len(text))].strip() for i, m in enumerate(marks)]
    return ([head] if head else []) + [i for i in items if i]


SENTENCE_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z`'\"(])")


def split_points(value, sentences=True):
    """A list of short points from a list, an inline numbered list or (`sentences`) a paragraph, one per sentence."""
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [norm(v) for v in value if isinstance(v, str) and norm(v)]
    text = norm(value)
    if not text or text.lower() in ("null", "none"):
        return []
    items = numbered_items(text)
    if items:
        return items
    return [s for s in SENTENCE_RE.split(text) if s] if sentences else [text]


# Corrected text must read as the final description: a reader never saw the draft it corrects.
CHATTER_RE = re.compile(r"(?i)\b(the (draft|change map|map)('s)?\b|(concern|note|claim|flag) (is|was) (wrong|right|correct|"
                        r"incorrect|unfounded)|no change needed)")
NOTE_TO_DRAFTER_RE = re.compile(r"(?i)^(remove|drop|delete|downgrade|strike|take out)\b")
QUOTED_RE = re.compile(r"'([^']{6,})'|\"([^\"]{6,})\"|‘([^’]{6,})’|“([^”]{6,})”")


def clean_sentences(text):
    """`text` without sentences that talk about the draft instead of the code."""
    kept = [s for s in SENTENCE_RE.split(norm(text)) if s and not CHATTER_RE.search(s)]
    return " ".join(kept)


def drafter_notes(points):
    """(points to keep, points the note says to drop) from a corrected watch-out list: a point like "Remove the
    'x' note" is an instruction to the drafter, so it is not shown; what it quotes, or the point itself, is dropped."""
    keep, dropped = [], []
    for p in points:
        if NOTE_TO_DRAFTER_RE.match(p):
            quoted = [next(g for g in m.groups() if g) for m in QUOTED_RE.finditer(p)]
            dropped += quoted or [p]
        elif not CHATTER_RE.search(p):
            keep.append(p)
    return keep, dropped


STOP_WORDS = frozenset("the a an and or of to in on at is are was be it its this that for with as by from so not no "
                       "when then than but if into only one any all can has have does do which there their".split())


def key_words(text):
    return {w[:5] for w in re.findall(r"[a-z0-9_]+", norm(text).lower().replace("`", "")) if w not in STOP_WORDS and len(w) > 1}


def covers(point, text, bar=0.6):
    """True when most of the words of `point` appear in `text`: `text` repeats that point."""
    words = key_words(point)
    return bool(words) and len(words & key_words(text)) / len(words) >= bar


def guess_layer(f):
    p, kinds = f["path"], f.get("kinds") or []
    for k, layer in (("migration", "migrations"), ("test", "tests"), ("livewire", "livewire"), ("job", "jobs"),
                     ("model", "models"), ("service", "services"), ("config", "config"), ("view", "views")):
        if k in kinds:
            return layer
    if p.startswith("routes/"):
        return "routes"
    for part, layer in (("Controllers/", "controllers"), ("Requests/", "requests"), ("Resources/", "resources")):
        if part in p:
            return layer
    return "other"


def apply_corrections(cmap, corrections, who):
    """Corrections from a reviewer or the deep check, applied per entry. Returns how many were applied.
    A point a correction takes away (a watch-out no longer in the file's list, or one named in `dropped`) is also taken
    out of every other place that repeats it: the top list, and the QC steps of routes this batch did not rewrite.
    Routes are matched on `screen` (or the old `route`). Flows (their steps and file lists) are not corrected."""
    n = 0
    files = {f["path"]: f for f in cmap["files"]}
    removed, kept_now, rewritten, touched = [], [], set(), set()
    for c in corrections or []:
        if not isinstance(c, dict):
            continue
        if c.get("file") in files:
            e = files[c["file"]]
            for k in ("what", "why"):
                if c.get(k):
                    e[k] = clean_sentences(c[k]) or (e[k] if k == "what" else "")
            if c.get("methods"):
                e["methods"] = method_points(c["methods"], default_change(e["status"]))
            watch_key = "watch_out" if "watch_out" in c else "unusual" if "unusual" in c else None
            dropped = split_points(c.get("dropped"), sentences=False) if isinstance(c.get("dropped"), str) else \
                split_points(c.get("dropped"))
            if watch_key:
                new, notes = drafter_notes(split_points(c[watch_key]))
                dropped += notes
                removed += [p for p in e["watch_out"] if not any(covers(p, q) or covers(q, p) for q in new)]
                e["watch_out"] = new
                kept_now += new
            removed += dropped
            e["watch_out"] = [p for p in e["watch_out"] if not any(covers(d, p) for d in dropped)]
            e["corrected"] = who
            touched.add(e["path"])
            n += 1
        elif c.get("screen") or c.get("route"):
            key = norm(c.get("screen") or c.get("route"))
            r = next((r for r in cmap["routes"] if key in (r["screen"], r["route"])), None)
            if r is None:
                r = normalise_route({"screen": key})
                cmap["routes"].append(r)
            for k in ("what_changed", "risk_reason"):
                if c.get(k):
                    r[k] = clean_sentences(c[k]) or r[k]
            if c.get("risk"):
                r["risk"] = norm(c["risk"]).lower()
            if c.get("qc"):
                r["qc"] = [q for q in qc_items(c["qc"]) if not CHATTER_RE.search(qc_text(q))]
            for k in ("method", "uri"):
                if c.get(k):
                    r[k] = norm(c[k]).upper() if k == "method" else norm(c[k]).strip("`")
            r["corrected"] = who
            rewritten.add(r["screen"])
            n += 1
        elif c.get("summary"):
            cmap["summary"], cmap["summary_corrected"] = clean_sentences(c["summary"]) or cmap["summary"], who
            n += 1
    if removed:
        def gone(text):
            return any(covers(p, text) for p in removed) and not any(covers(q, text) for q in kept_now)
        cmap["top"] = [t for t in cmap["top"] if not gone(t["point"])]
        for e in cmap["files"]:
            if e["path"] not in touched:
                e["watch_out"] = [p for p in e["watch_out"] if not gone(p)]
        for r in cmap["routes"]:
            if r["screen"] not in rewritten:
                r["qc"] = [q for q in r["qc"] if not gone(qc_text(q))]
    return n


TOP_LIMIT = 5
NOT_A_FEATURE_FLOW = ("not part of", "other change", "unrelated")
FOLLOW_RE = re.compile(r"(?i)\b(imports?|namespace|renam\w+|moved|move of)\b")
TEST_LAYER, SCHEMA_LAYER = "tests", "migrations"


def size_words(f):
    a, d = f.get("added"), f.get("deleted")
    if a is None:
        return None
    return f"{a} lines" if f["status"] == "new" else f"+{a} -{d or 0}"


def first_sentence(text):
    return SENTENCE_RE.split(norm(text), 1)[0]


def render_file(f):
    path = f["path"]
    folder, name = (path.rsplit("/", 1) if "/" in path else ("", path))
    head = ", ".join(x for x in (f["status"], size_words(f), "corrected" if f.get("corrected") else None) if x)
    out = [f"#### `{name}` ({head})"]
    if folder:
        out.append(f"`{folder}/`")
    out.append("")
    out += [f"- {m}" for m in f.get("methods") or []] or [f"- {f['what']}"]
    if f.get("why"):
        out.append(f"- **Why:** {f['why']}")
    out += [f"- **Watch out:** {p}" for p in f.get("watch_out") or []]
    return out + [""]


def render_top(cmap):
    names = {f["path"]: f["path"].rsplit("/", 1)[-1] for f in cmap["files"]}
    out = []
    for t in cmap["top"][:TOP_LIMIT]:
        where = f"`{names[t['file']]}`: " if t.get("file") in names else ""
        out.append(f"- {where}{first_sentence(t['point'])}")
    return out


def severity_word(risk):
    return f"**{risk.capitalize()}**" if risk else "-"


def render_routes_table(cmap):
    out = ["| # | Screen | Method | URI | Severity | What changed |", "|---|--------|--------|-----|----------|--------------|"]
    for i, r in enumerate(cmap["routes"], 1):
        what = r.get("what_changed") or "-"
        if r.get("corrected"):
            what += " (corrected)"
        uri = f"`{cell(r['uri'])}`" if r.get("uri") else "-"
        out.append(f"| {i} | {cell(r['screen'])} | {cell(r.get('method') or '-')} | {uri} | {severity_word(r.get('risk'))} | {cell(what)} |")
    return out


def up_body(worktree, path):
    """The text of a migration's `up()` method (from the line with `function up` to just before `function down`),
    or "" when the file cannot be read or has no `up()`."""
    try:
        with open(os.path.join(worktree, path), errors="replace") as fh:
            lines = fh.read().splitlines()
    except (OSError, TypeError):
        return ""
    start = next((i for i, l in enumerate(lines) if "function up" in l), None)
    if start is None:
        return ""
    end = next((i for i in range(start + 1, len(lines)) if "function down" in lines[i]), len(lines))
    body = lines[start:end]
    # A docblock or attribute written above down() is cut with it.
    while body and (not body[-1].strip() or re.match(r"^\s*(/\*|\*|//|#\[)", body[-1])):
        body.pop()
    indent = min((len(l) - len(l.lstrip()) for l in body if l.strip()), default=0)
    return "\n".join(l[indent:] for l in body)


def migration_table(body, path):
    m = re.search(r"Schema::\w+\(\s*['\"]([\w.]+)['\"]", body)
    if m:
        return m.group(1)
    m = re.search(r"_(?:to|from|in|on)_(\w+?)_table\.php$|create_(\w+?)_table\.php$", path)
    return (m.group(1) or m.group(2)) if m else None


def render_schema(cmap, worktree):
    migs = [f for f in cmap["files"] if f["layer"] == SCHEMA_LAYER and f["status"] != "deleted"]
    if not migs:
        return ["No migrations in this PR.", ""]
    multi = any("landlord" in f["path"].lower() for f in migs)
    out = []
    for f in migs:
        body = up_body(worktree, f["path"]) if worktree else ""
        db = "Landlord DB" if "landlord" in f["path"].lower() else ("Tenant DB" if multi or "tenant" in f["path"].lower() else "Database")
        table = migration_table(body, f["path"])
        size = ", ".join(x for x in (f["status"], size_words(f)) if x)
        out += [f"**{db}" + (f", table `{table}`" if table else "") + f":** {f['what']}",
                f"`{f['path']}` ({size})", ""]
        if body:
            out += ["```php", body, "```", ""]
    watch = [p for f in migs for p in f.get("watch_out") or []]
    if watch:
        out += ["**Watch out**", ""] + [f"- {p}" for p in watch] + [""]
    return out


def is_feature_flow(name):
    return not norm(name).lower().startswith(NOT_A_FEATURE_FLOW)


def flow_titles(flows):
    """[(flow, heading)]: "Flow 1. name" for each feature flow, the plain name for one like "Not part of this feature"."""
    out, n = [], 0
    for fl in flows:
        if is_feature_flow(fl["name"]):
            n += 1
            out.append((fl, f"Flow {n}. {fl['name']}"))
        else:
            out.append((fl, fl["name"]))
    return out


def render_flows(cmap):
    flows = cmap.get("flows") or []
    if not flows:
        return ["No flows were given for this map. Section 4 lists the files by layer.", ""]
    titles = flow_titles(flows)
    n = sum(1 for fl in flows if is_feature_flow(fl["name"]))
    out = [f"{n} flow{'s' if n != 1 else ''}. Each one says how the pieces connect. Method-level detail is in section 4.", ""]
    for fl, title in titles:
        out += [f"## {title}", ""]
        if is_feature_flow(fl["name"]):
            out += [f"{i}. {step}" for i, step in enumerate(fl["steps"], 1)]
        else:
            out += [f"- {step}" for step in fl["steps"]]
        if fl["steps"]:
            out.append("")
        small = re.sub(r"(?i)^small supporting changes:\s*", "", fl.get("small") or "")
        if small:
            out += [f"Small supporting changes: {small}", ""]
    return out


def file_groups(cmap):
    """[(heading, [file entries])] for section 4: per flow in the model's order, then "Other changes"; per layer when
    the map has no flows. Migrations (section 2) and tests (the Tests table) are left out."""
    shown = [f for f in cmap["files"] if f["layer"] not in (SCHEMA_LAYER, TEST_LAYER)]
    by_path = {f["path"]: f for f in shown}
    groups, seen = [], set()
    if cmap.get("flows"):
        for fl, title in flow_titles(cmap["flows"]):
            entries = [by_path[p] for p in fl["files"] if p in by_path and p not in seen]
            seen.update(f["path"] for f in entries)
            groups.append([title, entries])
        rest = [f for f in shown if f["path"] not in seen]
        if rest:
            other = next((g for g in groups if g[0].lower() == "other changes"), None)
            if other:
                other[1] += rest
            else:
                groups.append(["Other changes", rest])
    else:
        for layer in LAYER_ORDER:
            entries = [f for f in shown if f["layer"] == layer]
            if entries:
                groups.append([layer.capitalize(), entries])
    return [(t, e) for t, e in groups if e]


def render_tests(cmap):
    tests = [f for f in cmap["files"] if f["layer"] == TEST_LAYER]
    if not tests:
        return []
    def change(f):
        size = size_words(f)
        return f"{f['status'].capitalize()}" + (f", {size}" if size else "") + f". {f['what']}"
    follow = [f for f in tests if FOLLOW_RE.search(f["what"]) and not f.get("methods") and f["status"] != "new"]
    rows = []
    if len(follow) > 1:
        names = ", ".join(f"`{f['path'].rsplit('/', 1)[-1]}`" for f in follow)
        rows.append(f"| {len(follow)} test files: {names} | {cell(first_sentence(follow[0]['what']))} Each changed by one or two lines. |")
    else:
        follow = []
    rows += [f"| `{f['path']}` | {cell(change(f))} |" for f in tests if f not in follow]
    return ["## Tests", "", "| File | Change |", "|---|---|"] + rows + [""]


def render_qc(cmap):
    out = []
    for r in cmap["routes"]:
        if not r.get("qc"):
            continue
        out += [f"## {r['screen']}", ""]
        for q in r["qc"]:
            out.append(f"- [ ] **{q['title']}**")
            for label, key in (("Setup", "setup"), ("Do", "do"), ("Expect", "expect")):
                if q.get(key):
                    out.append(f"  - **{label}:** {q[key]}")
        out.append("")
    return out or ["No QC checks were given.", ""]


def render_changes(setup, cmap):
    pr, files = setup.get("pr") or {}, setup.get("changed_files") or []
    added = sum(f.get("added") or 0 for f in files)
    deleted = sum(f.get("deleted") or 0 for f in files)
    by = cmap.get("drafted_by") or "nobody (the model gave no answer)"
    worktree = (setup.get("worktree") or {}).get("path")
    out = [f"# What changed: {pr.get('title', setup['key'])}", "",
           "> **Read this first**",
           f"> PR {pr.get('id')}, `{setup.get('feature_branch') or pr.get('source_branch')}` into {pr.get('target_branch')}. "
           f"{len(files)} files, "
           f"+{added} -{deleted}, up to commit `{(setup['shas'].get('feature') or '')[:10]}`.",
           "> Order: routes table, schema, the flows (most important first), file by file, then QC checks written in screen names.",
           f"> Drafted by {by} from the diff. \"(corrected)\" means a reviewer or the deep check fixed the entry after reading the code.",
           "", "**What the PR does:** " + cmap["summary"] + (" (corrected)" if cmap.get("summary_corrected") else ""), "",
           "---", "", "# 1. Routes and screens affected", ""]
    if cmap["routes"]:
        out += render_routes_table(cmap) + [""]
    else:
        out += ["None found.", ""]
    out += ["**Look at first**", ""] + (render_top(cmap) or ["- Nothing stood out."]) + ["", "---", "",
            "# 2. Schema changes", ""] + render_schema(cmap, worktree) + ["---", "",
            "# 3. The flows, most important first", ""] + render_flows(cmap) + ["---", "",
            "# 4. File by file, grouped by flow" if cmap.get("flows") else "# 4. File by file, grouped by layer", "",
            "Each file: status and size, its folder, then one line per method (Added or Changed), then why and watch-outs.", ""]
    for title, entries in file_groups(cmap):
        out += [f"## {title}", ""]
        for f in entries:
            out += render_file(f)
    out += render_tests(cmap)
    if setup.get("auto_resolved"):
        out += ["## Lines written by the automatic conflict fix", "",
                "The branch conflicted with the main branch; Haiku merged these lines, not the author:", ""]
        for a in setup["auto_resolved"]:
            if a.get("method") == "ours (lock file)":
                out.append(f"- `{a['file']}` taken from the review branch ({a['method']}), not merged")
                continue
            out.append(f"- `{a['file']}` lines " + ", ".join(f"{s}-{e}" for s, e in a.get("lines") or []))
        out.append("")
    if cmap.get("cut"):
        out += [f"**Draft limit:** the diff of {len(cmap['cut'])} large file(s) was cut short for the draft: "
                + ", ".join(f"`{p}`" for p in cmap["cut"][:20]) + ". Their entries are less certain.", ""]
    out += ["---", "", "# 5. QC checks, by screen", "",
            "Written to send to QC as is. Screens are in the same order as the routes table. Tick a box when it passes.", ""]
    out += render_qc(cmap)
    while out and out[-1] == "":
        out.pop()
    text = "\n".join(out) + "\n"
    return linkify_classes(text, class_index(worktree, files))


# ---- class names with a hover title

CLASS_RE = re.compile(r"(?<![\[\w`])`([A-Z][A-Za-z0-9]*[a-z][A-Za-z0-9]*)`(?![\]\w`])")
NAMESPACE_RE = re.compile(r"^namespace\s+([\w\\]+)\s*;", re.M)
DECLARATION_RE = re.compile(r"^\s*(?:(?:final|abstract|readonly)\s+)*(?:class|trait|enum|interface)\s+(\w+)", re.M)


def declared_class(path):
    """The full class name declared in a PHP file, or None."""
    try:
        with open(path, errors="replace") as fh:
            text = fh.read(20000)
    except (OSError, TypeError):
        return None
    decl = DECLARATION_RE.search(text)
    if not decl:
        return None
    ns = NAMESPACE_RE.search(text)
    return (ns.group(1) + "\\" if ns else "") + decl.group(1)


class ClassIndex(dict):
    """Short class name to full class name. Holds the changed files up front; `get` falls back to app/ and tests/ by
    file name, only when exactly one file there carries the name. A name two changed files share is left out."""

    def __init__(self, worktree):
        super().__init__()
        self.worktree, self._by_name, self._missing = worktree, None, set()

    def lookup(self, name):
        if name in self:
            return self[name]
        if not self.worktree or name in self._missing or name in self.ambiguous:
            return None
        if self._by_name is None:
            self._by_name = {}
            for top in ("app", "tests"):
                for root, _dirs, names in os.walk(os.path.join(self.worktree, top)):
                    for n in names:
                        if n.endswith(".php"):
                            self._by_name.setdefault(n[:-4], []).append(os.path.join(root, n))
        paths = self._by_name.get(name) or []
        full = declared_class(paths[0]) if len(paths) == 1 else None
        if full and full.rsplit("\\", 1)[-1] == name:
            self[name] = full
            return full
        self._missing.add(name)
        return None

    ambiguous = frozenset()


def class_index(worktree_path, changed_files):
    """A ClassIndex for the worktree: the classes of `changed_files` (paths or dicts with a `path`) first, the rest of
    app/ and tests/ on demand. An empty index when the worktree is missing."""
    idx = ClassIndex(worktree_path if worktree_path and os.path.isdir(worktree_path) else None)
    if not idx.worktree:
        return idx
    seen, clash = {}, set()
    for f in changed_files or []:
        path = f.get("path") if isinstance(f, dict) else f
        if not isinstance(path, str) or not path.endswith(".php"):
            continue
        full = declared_class(os.path.join(idx.worktree, path))
        if not full:
            continue
        short = full.rsplit("\\", 1)[-1]
        if short in seen and seen[short] != full:
            clash.add(short)
        seen[short] = full
    idx.update({k: v for k, v in seen.items() if k not in clash})
    idx.ambiguous = frozenset(clash)
    return idx


def linkify_classes(text, index):
    """`text` with each backticked CamelCase class name that is alone in its backticks turned into a link with a hover
    title: [`Name`](# "Full\\Name"). Method calls (`foo()`), paths, `A::B`, names inside headings, fenced code or an
    existing link stay as they are. `index` is a dict or ClassIndex from class_index(); no index entry, no link."""
    if index is None or (not index and not getattr(index, "worktree", None)):
        return text
    look = index.lookup if hasattr(index, "lookup") else index.get
    def link(m):
        full = look(m.group(1))
        return f'[`{m.group(1)}`](# "{full}")' if full else m.group(0)
    out, fenced = [], False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced and not line.startswith("#"):
            line = CLASS_RE.sub(link, line)
        out.append(line)
    return "\n".join(out)


def cell(text):
    return str(text or "").replace("|", "\\|").replace("\n", " ").strip()


# ---------------------------------------------------------------- stage 2: the planner

def plan_slices(run, changes_md):
    """The reviewers' slices: the planner's, held to the rules; when the planner fails or gives nothing usable, or a
    slice is too big for one reviewer, the files are split in code (split_files) without a model. Every changed file
    ends in exactly one slice, so a failed planner is a warning, not an INCOMPLETE review."""
    s = run.setup
    files = s["changed_files"] or []
    run.phase("planning who reviews what")
    res = run.ask("planner", "planner", lambda level: prompt_text(
        "planner", spec=spec_at(s, level), changes=changes_at(changes_md, level), stats=stats_block(files, level)))
    data = extract_json(res["text"]) if not res.get("error") else None
    raw = data.get("slices") if isinstance(data, dict) else None
    known = {f["path"] for f in files}
    usable = isinstance(raw, list) and any(isinstance(r, dict) and known & set(r.get("files") or []) for r in raw)
    slices = bound_slices(raw, files) if usable else []
    if not usable:
        run.unusable("planner")
        run.warn("the planner gave no usable answer; the files were split in code instead (no model)" if files else
                 "the planner gave no usable answer")
        slices = s["slices"] if run.replay and s.get("slices") else fallback_slices(files)   # a reparse: the earlier pass's slices
    return enforce_size(files, slices)


def line_count(f):
    return (f.get("added") or 0) + (f.get("deleted") or 0)


def test_stem(path):
    """The class a test file is about (OrderServiceTest.php -> orderservice), or None for a non-test path."""
    base = os.path.splitext(os.path.basename(path))[0]
    low = path.lower()
    if base.endswith("Test") or base.endswith("Spec") or "/tests/" in "/" + low or "/test/" in "/" + low or ".test." in low or ".spec." in low:
        return re.sub(r"(?i)(\.test|\.spec|test|spec)$", "", base).lower() or None
    return None


def group_key(path):
    parts = path.split("/")
    return "/".join(parts[:2]) if len(parts) > 2 else (parts[0] if len(parts) > 1 else "(root)")


def split_files(files, k):
    """`files` (dicts with path, added, deleted) split without a model into at most `k` chunks: ordered by top-level
    folder, a test next to the code of the same name, each chunk filled up to CHUNK_FILES and CHUNK_LINES (more only
    as needed to stay within `k`). Every file lands in exactly one chunk; the chunks are lists of file dicts."""
    k = max(1, k)
    code_group = {}
    for f in files:
        if not test_stem(f["path"]):
            code_group.setdefault(os.path.splitext(os.path.basename(f["path"]))[0].lower(), group_key(f["path"]))

    def key(f):
        stem = test_stem(f["path"])
        g = code_group.get(stem) if stem else None
        return (g or group_key(f["path"]), stem or os.path.splitext(os.path.basename(f["path"]))[0].lower(), f["path"])
    ordered = sorted(files, key=key)
    cap_files = max(CHUNK_FILES, -(-len(ordered) * 115 // (100 * k)) + 1)
    cap_lines = max(CHUNK_LINES, int(sum(line_count(f) for f in ordered) / k * 1.15) + 1)
    chunks, cur, lines = [], [], 0
    for f in ordered:
        if cur and (len(cur) >= cap_files or lines + line_count(f) > cap_lines):
            chunks.append(cur)
            cur, lines = [], 0
        cur.append(f)
        lines += line_count(f)
    if cur:
        chunks.append(cur)
    while len(chunks) > k:
        chunks[-2] += chunks.pop()
    return chunks


def chunk_slices(files, k, why):
    """Slices (the planner's shape) from split_files; named by their dominant folder, numbered when there are several."""
    rules_of = {f["path"]: f.get("rule_files") or [] for f in files}
    chunks = split_files(files, k)
    out = []
    for i, chunk in enumerate(chunks, 1):
        tops = {}
        for f in chunk:
            tops[group_key(f["path"])] = tops.get(group_key(f["path"]), 0) + 1
        top = max(tops, key=lambda t: tops[t])
        name = (f"{top} and more" if len(tops) > 1 else top) + (f" (part {i} of {len(chunks)})" if len(chunks) > 1 else "")
        paths = [f["path"] for f in chunk]
        out.append({"name": name, "files": paths, "why": why, "model": "sonnet",
                    "rule_files": sorted({r for p in paths for r in rules_of.get(p, [])})})
    return out


def fallback_slices(files):
    """No planner: one slice for a small PR, else chunks of CHUNK_FILES / CHUNK_LINES, at most MAX_FALLBACK_SLICES."""
    if not files:
        return []
    lines = sum(line_count(f) for f in files)
    if len(files) <= CHUNK_FILES and lines <= CHUNK_LINES:
        sl = chunk_slices(files, 1, "the planner gave no answer: one reviewer")[0]
        sl["name"] = "the whole PR"
        return [sl]
    k = min(MAX_FALLBACK_SLICES, max(2, -(-len(files) // CHUNK_FILES), -(-lines // CHUNK_LINES)))
    return chunk_slices(files, k, "the planner gave no answer: the files were split in code by folder")


def enforce_size(files, slices):
    """A slice over SLICE_MAX_FILES files or SLICE_MAX_LINES changed lines is split in code; in all there are at most
    MAX_FALLBACK_SLICES slices when something was split (MAX_SLICES when nothing was)."""
    by = {f["path"]: f for f in files}

    def big(sl):
        fl = [by[p] for p in sl["files"] if p in by]
        return len(fl) > SLICE_MAX_FILES or sum(line_count(f) for f in fl) > SLICE_MAX_LINES
    heavy = [sl for sl in slices if big(sl)]
    if not heavy:
        return slices
    want = {id(sl): max(2, -(-len(sl["files"]) // CHUNK_FILES),
                        -(-sum(line_count(by[p]) for p in sl["files"] if p in by) // CHUNK_LINES)) for sl in heavy}
    room = MAX_FALLBACK_SLICES - (len(slices) - len(heavy))
    if sum(want.values()) > room:
        total = sum(want.values())
        want = {i: max(1, room * w // total) for i, w in want.items()}
    out = []
    for sl in slices:
        if id(sl) not in want:
            out.append(sl)
            continue
        parts = chunk_slices([by[p] for p in sl["files"] if p in by], want[id(sl)], f"{sl['name']}: too big for one reviewer, split in code")
        for part in parts:
            part["name"] = f"{sl['name']}: {part['name']}" if len(parts) > 1 else sl["name"]
            part["model"] = sl.get("model") or "sonnet"
        out.extend(parts)
    return out


def bound_slices(raw, files):
    """The planner's slices held to the rules: 1 to MAX_SLICES, every changed file in exactly one, only known files,
    rule files from setup, a model reviewers may use. A small PR always gets one slice."""
    known = [f["path"] for f in files]
    rules_of = {f["path"]: f.get("rule_files") or [] for f in files}
    slices, seen = [], set()
    for r in raw if isinstance(raw, list) else []:
        if not isinstance(r, dict):
            continue
        fl = [p for p in r.get("files") or [] if p in rules_of and p not in seen]
        if not fl:
            continue
        seen.update(fl)
        model = r.get("model") if r.get("model") in SLICE_MODELS else "sonnet"
        slices.append({"name": str(r.get("name") or "").strip() or f"part of the PR ({fl[0]})", "files": fl,
                       "why": r.get("why") or "", "model": model})
    if len(slices) > MAX_SLICES:
        extra = slices[MAX_SLICES - 1:]
        slices = slices[:MAX_SLICES - 1] + [{"name": " and ".join(x["name"] for x in extra), "files": sum((x["files"] for x in extra), []),
                                              "why": "joined: at most four reviewers", "model": max((x["model"] for x in extra), key=SLICE_MODELS.index)}]
    left = [p for p in known if p not in seen]
    if left:
        if slices:
            slices[0]["files"] += left
        else:
            slices = [{"name": "the whole PR", "files": left, "why": "one reviewer", "model": "sonnet"}]
    total = sum((f.get("added") or 0) + (f.get("deleted") or 0) for f in files)
    if len(slices) > 1 and total < SMALL_PR_LINES:
        slices = [{"name": "the whole PR", "files": [p for x in slices for p in x["files"]],   # Sonnet: the deep check
                   "why": f"a small PR ({total} changed lines): one reviewer", "model": "sonnet"}]   # covers risky code
    for x in slices:
        x["rule_files"] = sorted({r for p in x["files"] for r in rules_of.get(p, [])})
    return slices


# ---------------------------------------------------------------- stage 3: the mechanical sweep

def sweep(run):
    """Candidates from offload (Haiku when offload declines or fails), each checked by reading its line at head.
    Returns the confirmed candidates with ids S1, S2... and a note."""
    s = run.setup
    files = [f for f in s["changed_files"] or [] if f["status"] != "D"]
    rule_files = [r for r in (s.get("rules") or {}).get("files") or [] if os.path.isfile(os.path.join(run.wt, r))]
    if not files or not rule_files:
        return [], "skipped: no rule files picked for the changed files"
    run.phase("mechanical rule sweep")
    brief = _raw("sweep")
    diffs = {}

    def diff_at(level):
        if level not in diffs:
            diffs[level] = diffs_block(run, files, SWEEP_DIFF_CHARS, level)[0]
        return diffs[level]

    def build(level):
        return (brief + "\n\nRule files (read them): " + ", ".join(rule_files) + "\n\nThe diff:\n\n" + diff_at(level))
    fitted = None if run.replay else run.fit("sweep", build, 0, MAX_LEVEL - 1, "sweep")   # level 3 has no diff to sweep
    if fitted is None and not run.replay:
        run.warn("the mechanical sweep prompt is too big even with hunk headers only; no sweep this round")
        return [], "no usable answer"
    level = fitted[1] if fitted else 0
    raw, how = saved_offload_sweep(run) if run.replay else offload_sweep(run, brief, rule_files, diff_at(level))
    if raw is None:
        res = run.ask("sweep", "sweep (haiku)", lambda lv: build(max(lv, level) if lv < MAX_LEVEL else MAX_LEVEL - 1))
        raw = extract_json(res["text"]) if not res.get("error") else None
        how = "Haiku (offload declined or failed)"
        if not isinstance(raw, list):
            run.unusable("sweep (haiku)")
    if not isinstance(raw, list):
        run.warn("the mechanical sweep gave no usable answer; no sweep this round")
        return [], "no usable answer"
    confirmed = confirm_candidates(run, raw)
    note = f"{how}: {len(raw)} candidate(s), {len(confirmed)} found at the line they named"
    if run.setup.get("_offload_id"):   # rated once the reviewers have ruled on the candidates
        run.offload = {"id": run.setup.pop("_offload_id"), "total": len(raw), "found": len(confirmed),
                       "ids": [c["id"] for c in confirmed]}
    return confirmed, note


def offload_answer_path(run):
    return os.path.join(run.steps, "sweep-offload", "answer.txt")


def saved_offload_sweep(run):
    """On a reparse: the offload sweep's saved answer, when this pass used offload. (None, None) otherwise."""
    path = offload_answer_path(run)
    if not os.path.isfile(path):
        return None, None
    with open(path, errors="replace") as f:
        data = extract_json(f.read())
    return (data, "offload (saved answer)") if isinstance(data, list) else (None, None)


def offload_sweep(run, brief, rule_files, diff):
    """The sweep through `offload ask`. A usable answer is saved under steps/ so `review run --reparse` can read it."""
    saved = offload_answer_path(run)
    if os.path.isfile(saved):
        os.remove(saved)
    argv = ["offload", "ask", "--task", "review", "--claude", "haiku", brief, *rule_files, "-"]
    t0 = time.time()
    try:
        p = subprocess.run(argv, cwd=run.wt, input=diff, text=True, capture_output=True, timeout=TIMEOUT["sweep"])
    except (OSError, subprocess.TimeoutExpired) as e:
        activity.log(None, "error", f"offload sweep did not finish: {e}")
        return None, None
    activity.model_call(None, "sweep-offload", brief + "\n\n--- stdin (the diff) ---\n" + (diff or ""), p.stdout or "",
                        model="offload (task review, Claude fallback haiku)", exit_code=p.returncode,
                        seconds=round(time.time() - t0, 1), argv=argv, cwd=run.wt, stderr=p.stderr,
                        rule_files=list(rule_files))
    if p.returncode != 0:
        if p.returncode != OFFLOAD_DECLINED:
            run.warn(f"offload failed (exit {p.returncode}); the sweep fell back to Haiku")
        return None, None
    m = re.search(r"\[offload\] id ([A-Za-z0-9_-]+)", p.stdout + "\n" + p.stderr)
    if m:
        run.setup["_offload_id"] = m.group(1)
    data = extract_json(p.stdout)
    if not isinstance(data, list):
        return None, None
    os.makedirs(os.path.dirname(saved), exist_ok=True)
    with open(saved, "w") as f:
        f.write(p.stdout)
    return data, "offload"


def offload_result(total, confirmed, ruled):
    """The offload model's rating from the reviewers' rulings: good when every candidate it gave was confirmed, bad when
    none was, partial otherwise. An empty answer, or one nobody ruled on, is partial: there is nothing to judge."""
    if not total or not ruled:
        return "partial"
    if confirmed == total:
        return "good"
    return "partial" if confirmed else "bad"


def rate_offload(run, results):
    """Rate the offload sweep after the reviewers ruled on its candidates. Never raises."""
    o = run.offload
    if not o or run.replay:   # a reparse rates nothing: the offload answer was rated, or not, when it was given
        return None
    rulings = {x["id"]: norm(x.get("ruling")).lower() for r in results for x in r["sweep"] if x.get("id") in o["ids"]}
    confirmed = sum(1 for v in rulings.values() if v.startswith("confirm"))
    result = offload_result(o["total"], confirmed, len(rulings))
    try:
        subprocess.run(["offload", "feedback", o["id"], result,
                        f"workboy review sweep: {o['total']} candidate(s), {o['found']} at the line they named, "
                        f"{confirmed} confirmed and {len(rulings) - confirmed} rejected by the reviewers"],
                       capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        pass
    return result


def head_lines(run, path, cache):
    if path not in cache:
        cache[path] = git_out(run.wt, "show", f"{run.head}:{path}").splitlines()
    return cache[path]


def norm(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def confirm_candidates(run, raw):
    """Keep a candidate only when its quote is on its line at head (or within 3 lines: the line is moved there) and
    that line is one the PR adds or changes."""
    changed = {f["path"] for f in run.setup["changed_files"] or [] if f["status"] != "D"}
    cache, hcache, out = {}, {}, []
    for c in raw:
        if not isinstance(c, dict) or c.get("file") not in changed or not norm(c.get("quote")):
            continue
        try:
            line = int(c.get("line"))
        except (TypeError, ValueError):
            continue
        lines, q = head_lines(run, c["file"], cache), norm(c["quote"])
        hit = None
        for n in sorted(range(line - 3, line + 4), key=lambda n: abs(n - line)):
            if 1 <= n <= len(lines) and q in norm(lines[n - 1]):
                hit = n
                break
        if hit is None:
            continue
        if c["file"] not in hcache:
            hcache[c["file"]] = hunks(run.wt, run.base, run.head, c["file"], run.old_path(c["file"]))
        if not in_ranges(hit, hit, hcache[c["file"]]):
            continue
        out.append({"id": f"S{len(out) + 1}", "file": c["file"], "line": hit, "rule": c.get("rule") or "",
                    "quote": lines[hit - 1].strip()[:200], "problem": c.get("problem") or ""})
    return out


def in_ranges(first, last, ranges):
    return any(first <= e and last >= s for s, e in ranges)


# ---------------------------------------------------------------- findings: schema, normalising, the one retry

def _pick(value, choices):
    v = norm(value).lower()
    for c in choices:
        if v == c.lower() or v.startswith(c.lower()):
            return c
    return value


def normalise_finding(f):
    if not isinstance(f, dict):
        return f
    f = dict(f)
    if isinstance(f.get("severity"), str):
        f["severity"] = f["severity"].strip().capitalize()
    f["likelihood"] = _pick(f.get("likelihood"), LIKELIHOODS)
    origin = norm(f.get("origin")).lower()
    for o in ORIGINS:
        if origin.startswith(o):
            f["origin"] = o
    f["confidence"] = _pick(f.get("confidence"), CONFIDENCES)
    if f.get("rule") in ("", "-", "—", "none", "None"):
        f["rule"] = None
    if isinstance(f.get("steps"), str):
        f["steps"] = [f["steps"]]
    return f


def finding_problems(f):
    """The fields a finding is missing or has wrong; [] when it is complete."""
    if not isinstance(f, dict):
        return ["the whole finding (not a JSON object)"]
    bad = []
    for k in ("title", "severity_reason", "whats_wrong", "why_it_matters"):
        if not norm(f.get(k)):
            bad.append(k)
    if f.get("severity") not in SEVERITIES:
        bad.append("severity (Critical, Major or Minor)")
    if f.get("rule") is not None and not isinstance(f.get("rule"), str):
        bad.append("rule (a code or null)")
    w = f.get("where")
    if not isinstance(w, dict):
        bad.append("where")
    else:
        if not norm(w.get("file")):
            bad.append("where.file")
        if not isinstance(w.get("line"), int) or w["line"] < 1:
            bad.append("where.line (a line number)")
        for k in ("class_method", "responsibility", "entry"):
            if not norm(w.get(k)):
                bad.append(f"where.{k}")
    if f.get("likelihood") not in LIKELIHOODS:
        bad.append("likelihood (one of the four phrases)")
    if not isinstance(f.get("path_traced"), bool):
        bad.append("path_traced (true or false)")
    st = f.get("steps")
    if not isinstance(st, list) or not [x for x in st if norm(x)]:
        bad.append("steps")
    if f.get("origin") not in ORIGINS:
        bad.append("origin (introduced, made worse or already on main)")
    fx = f.get("fix")
    if not isinstance(fx, dict) or not norm(fx.get("text")) or not norm(fx.get("code")) or not isinstance(fx.get("exact"), bool):
        bad.append("fix (text, code and exact)")
    if f.get("confidence") not in CONFIDENCES:
        bad.append("confidence (traced and confirmed, or read only)")
    return bad


def complete_findings(run, findings, stage, label, model, effort):
    """Every finding normalised and checked. Invalid ones go back to the writer once; what is still invalid is kept
    with `incomplete` naming the missing fields. Returns the list (same order)."""
    out = [normalise_finding(f) for f in findings if isinstance(f, dict)]
    bad = [(i, finding_problems(f)) for i, f in enumerate(out)]
    bad = [(i, p) for i, p in bad if p]
    if not bad:
        return out
    problems = "\n\n".join(f"Finding {n + 1} is missing: {', '.join(p)}\n```json\n{json.dumps(out[i], indent=2)}\n```"
                           for n, (i, p) in enumerate(bad))
    res = run.ask(stage, f"{label} (fixing findings)", prompt_text("fix-findings", problems=problems), model, effort)
    data = extract_json(res["text"]) if not res.get("error") else None
    fixed = data.get("findings") if isinstance(data, dict) else None
    if not isinstance(fixed, list):
        run.unusable(f"{label} (fixing findings)")
    by_index = {}
    for x in fixed if isinstance(fixed, list) else []:   # paired by the index each answer carries, not by position
        if isinstance(x, dict) and isinstance(x.get("index"), int) and not isinstance(x.get("index"), bool):
            by_index.setdefault(x["index"], {k: v for k, v in x.items() if k != "index"})
    for n, (i, _) in enumerate(bad):
        cand = by_index.get(n + 1)
        if cand is None:
            out[i]["incomplete"] = finding_problems(out[i])
            continue
        cand = normalise_finding(dict(out[i], **cand))   # the retried version, over the fields it left out
        if not finding_problems(cand):
            out[i] = cand
        else:
            out[i] = dict(cand, incomplete=finding_problems(cand))
    return out


# ---------------------------------------------------------------- stage 4: reviewers

def earlier_on(record, files):
    rows = [r for r in record["findings"] if r.get("file") in files]
    if not rows:
        return "None."
    return "\n".join(f"- {r['id']} ({r['status']}, {r.get('severity')}): {r.get('title')} at `{r.get('where')}`" for r in rows)


def files_block(run, sl):
    by = {f["path"]: f for f in run.setup["changed_files"] or []}
    return "\n".join(f"- `{p}` ({status_word(by[p]['status'])}, +{by[p].get('added')} -{by[p].get('deleted')}, "
                     f"kinds: {', '.join(by[p].get('kinds') or []) or '-'})" for p in sl["files"])


def slice_builder(run, sl, changes_md, record, candidates):
    """level -> the prompt of one reviewer: the same text, shorter at each shrink level."""
    s = run.setup
    by = {f["path"]: f for f in s["changed_files"] or []}
    sweep_here = [c for c in candidates if c["file"] in sl["files"]]
    files = [by[p] for p in sl["files"]]

    def build(level):
        diffs, _ = diffs_block(run, files, SLICE_DIFF_CHARS, level)
        return prompt_text(
            "reviewer", agreement=agreement_block(s), slice_name=sl["name"], base=run.base, head=run.head, method=method_block(s), spec=spec_at(s, level),
            changes=changes_at(changes_md, level), files=files_block(run, sl),
            rules="\n".join(f"- `{r}`" for r in sl["rule_files"]) or "None picked.",
            earlier=trim_text(earlier_on(record, set(sl["files"])), 20_000, "the earlier findings"),
            sweep="\n".join(f"- {c['id']}: `{c['file']}:{c['line']}` rule {c['rule'] or '?'}: {c['problem']} (line: `{c['quote']}`)"
                            for c in sweep_here) or "None.", diffs=diffs)
    return build


def fit_slices(run, slices, changes_md, record, candidates):
    """[(slice, build, (prompt, level))] with each prompt under the reviewer ceiling. A slice that does not fit even
    shortened is split in two in code (a few times at most) and its halves fitted instead."""
    out, todo = [], [(sl, 0) for sl in slices]
    while todo:
        sl, depth = todo.pop(0)
        build = slice_builder(run, sl, changes_md, record, candidates)
        got = run.fit("reviewer", build, 0, label=f"reviewer: {sl['name']}")
        if got is None and len(sl["files"]) > 1 and depth < 4:
            by = {f["path"]: f for f in run.setup["changed_files"] or []}
            halves = chunk_slices([by[p] for p in sl["files"]], 2, f"{sl['name']}: too big for one prompt, split in code")
            if len(halves) < 2:
                half = len(sl["files"]) // 2
                halves = [dict(sl, files=sl["files"][:half]), dict(sl, files=sl["files"][half:])]
            for h in halves:
                h["name"] = f"{sl['name']}: {h['name']}"
                h["model"] = sl.get("model") or "sonnet"
            run.warn(f"the reviewer prompt for {sl['name']} was too big even shortened; its {len(sl['files'])} files were split in two")
            todo = [(h, depth + 1) for h in halves] + todo
            continue
        out.append((sl, build, got))
    return out


def review_slices(run, slices, changes_md, record, candidates):
    s = run.setup
    fitted = fit_slices(run, slices, changes_md, record, candidates)
    slices = [sl for sl, _, _ in fitted]
    run.ceilings["reviewer"] = BUDGET["reviewer"] * DEFAULT_SPEND_FACTOR * max(1, len(slices))
    jobs = []
    for sl, build, got in fitted:
        model, effort = model_for("reviewer", sl["model"])
        jobs.append((sl, build, got, model, effort))
    names = [sl["name"] for sl in slices]

    def step_dir(sl):
        return os.path.join(run.steps, rv.slugify("reviewer " + sl["name"]))

    def one(sl, build, got, model, effort):
        return run.run_fit("reviewer", f"reviewer: {sl['name']}", build, model, effort, step_dir(sl), first=got)
    run.phase("reviewing: " + ", ".join(names))
    results = {}
    pending = jobs
    while pending:
        limited = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=parallel()) as pool:
            futs = {pool.submit(one, *job): job for job in pending}
            for fut in concurrent.futures.as_completed(futs):
                job = futs[fut]
                sl, build, got, model, effort = job
                try:
                    res = fut.result()
                except Exception as e:   # one reviewer's crash must not lose the others' work
                    res = {"text": "", "cost": 0.0, "error": True, "model": model, "note": str(e)}
                if res.get("limit"):     # Claude's usage limit: this reviewer runs again after the wait
                    limited.append(job)
                    continue
                label = f"reviewer: {sl['name']}"
                run.add_cost(label, res.get("model") or model, res.get("cost"), "failed" if res.get("error") else "done",
                             run.missing_note(label, res, step_dir(sl)) or res.get("note"))
                results[sl["name"]] = (sl, res, model, effort)
                left = [n for n in names if n not in results]
                if left:
                    run.phase("reviewing: " + ", ".join(left))
        if limited:
            run.wait_for_limit()
            run.phase("reviewing: " + ", ".join(job[0]["name"] for job in limited))
        pending = limited
    out = []
    for name in names:
        sl, res, model, effort = results[name]
        data = extract_json(res["text"]) if not res.get("error") else None
        if not isinstance(data, dict):
            files = list(dict.fromkeys(sl["files"]))
            run.unusable(f"reviewer: {name}")
            run.warn(f"the reviewer of {name} gave no usable answer; its {len(files)} file(s) were not reviewed")
            run.fail(f"the reviewer of {name} failed ({why_words(res)}{len(files)} file(s) not reviewed, listed in the summary)",
                     f"Not reviewed, because the reviewer of {name} failed", files)
            out.append({"slice": sl, "ok": False, "findings": [], "corrections": [], "sweep": [], "flags": [], "not_verified": []})
            continue
        run.phase(f"checking the findings of: {name}")
        findings = complete_findings(run, data.get("findings") or [], "reviewer", f"reviewer: {name}", model, effort)
        for f in findings:
            f["found_by"] = [f"reviewer ({name})"]
            f["written_by"] = {"model": model, "stage": f"reviewer ({name})"}   # rejected verdicts become evidence on it
        out.append({"slice": sl, "ok": True, "findings": findings, "corrections": data.get("corrections") or [],
                    "sweep": [x for x in data.get("sweep") or [] if isinstance(x, dict)],
                    "flags": [x for x in data.get("flags") or [] if isinstance(x, dict)],
                    "not_verified": [str(x) for x in data.get("not_verified") or []]})
    return out


# ---------------------------------------------------------------- stage 5: the deep check

def deep_words(setup):
    """{kind: [compiled regex]}: changed lines matching one send their hunk to the deep check. From the settings file
    [review].deep_words, else the profile's REVIEW_DEEP_WORDS, else DEEP_WORDS."""
    table = review_cfg(setup).get("deep_words") or profile_attr(setup, "REVIEW_DEEP_WORDS") or DEEP_WORDS
    out = {}
    for kind, pats in table.items():
        for pat in pats:
            try:
                out.setdefault(kind, []).append(re.compile(pat, re.I))
            except re.error:
                out.setdefault(kind, []).append(re.compile(re.escape(pat), re.I))
    return out


def review_cfg(setup):
    import workboy as fm
    try:
        return (fm.repo_config((setup.get("repo") or {}).get("path")) or {}).get("review") or {}
    except Exception:   # a broken settings file was reported by the setup; the defaults do here
        return {}


def profile_attr(setup, name):
    pname = (setup.get("repo") or {}).get("profile")
    if not pname:
        return None
    try:
        import workboy as fm
        return getattr(fm.load_profile(pname), name, None)
    except Exception:
        return None


def hunk_bodies(wt, base, head, path, old_path=None):
    """[(first, last, changed lines)] per hunk: the new-side range as in hunks(), with its added and removed lines."""
    out, cur = [], None
    for line in git_out(wt, "diff", "-U0", "--no-color", *diff_args(base, head, path, old_path)).splitlines():
        m = HUNK_RE.match(line)
        if m:
            c, d = int(m.group(3)), int(m.group(4)) if m.group(4) is not None else 1
            cur = [c, c + d - 1] if d > 0 else [max(c, 1), c + 1]
            out.append((cur[0], cur[1], []))
        elif line.startswith("diff --git"):
            cur = None
        elif cur is not None and line[:1] in "+-" and not line.startswith(("+++", "---")):
            out[-1][2].append(line[1:])
    return out


def deep_places(run, high_risk=()):
    """Changed places the deep check reads: every hunk of a money, permission, sync or migration file (by path) or of a
    file the change map rated high risk, and any other hunk whose changed lines match a money or permission word
    (a route dropping `->middleware('can:...')`, a cart total). Test files are left out."""
    words, places = deep_words(run.setup), []
    for f in run.setup["changed_files"] or []:
        if f["status"] == "D":
            continue
        kinds = set(f.get("kinds") or [])
        if "test" in kinds:
            continue
        if any(rv.glob_match(p, f["path"]) for p in SYNC_PATTERNS):
            kinds.add("sync")
        base_kinds = kinds & set(DEEP_KINDS)
        if f["path"] in high_risk:
            base_kinds.add("high risk")
        for first, last, body in hunk_bodies(run.wt, run.base, run.head, f["path"], f.get("old_path")):
            hk = set(base_kinds)
            for kind, regs in words.items():
                if any(r.search(l) for r in regs for l in body):
                    hk.add(kind)
            if hk:
                places.append({"file": f["path"], "start": first, "end": last, "kinds": sorted(hk)})
    return places


def deep_check(run, changes_md, findings, flags, high_risk=()):
    """Rulings on Critical and Major findings (by their position in `findings`), new findings, corrections."""
    places = deep_places(run, high_risk)
    by_path = {f["path"]: f for f in run.setup["changed_files"] or []}
    to_rule = [(i, f) for i, f in enumerate(findings) if f.get("severity") in ("Critical", "Major")]
    empty = {"rulings": {}, "findings": [], "corrections": [], "cleared": [], "not_verified": [], "ran": False}
    if not places and not to_rule and not flags:
        return empty
    groups = split_deep(places, to_rule, flags)
    rules = sorted({r for p in places for r in by_path[p["file"]].get("rule_files") or []} |
                   {r for _, f in to_rule for r in rule_files_of(run, f)})
    out = dict(empty, ran=True, unchecked=[])

    def builder(pl, tr, fl):
        def build(level):
            def finding_text(f):
                keep = {k: v for k, v in f.items() if k != "found_by"}
                if level >= 2:   # the ruling needs the claim and its place, not the walk-through
                    keep = {k: v for k, v in keep.items() if k not in ("steps", "fix", "path_traced", "why_it_matters")}
                return json.dumps(keep, indent=None if level >= 2 else 2)
            return prompt_text(
                "deep-check", agreement=agreement_block(run.setup), base=run.base, head=run.head, method=method_block(run.setup, deep=True),
                spec=spec_at(run.setup, level), changes=changes_at(changes_md, level),
                rules="\n".join(f"- `{r}`" for r in rules) or "None picked.",
                hunks="\n".join(f"- `{p['file']}:{p['start']}-{p['end']}` ({', '.join(p['kinds'])})" for p in pl) or "None.",
                flags="\n".join(f"- `{x.get('file')}:{x.get('line')}`: {x.get('why')}" for x in fl) or "None.",
                findings="\n\n".join(f"ref {i + 1}:\n```json\n{finding_text(f)}\n```" for i, f in tr) or "None.")
        return build
    model, effort = model_for("deep-check")
    total_groups, gi = len(groups), 0
    pending = [((i,), g, 0, None) for i, g in enumerate(groups)]   # (order key, group, split depth, label once numbered)
    done = []                                                      # (order key, group, result)

    def one(item):
        """In a pool thread: ("split", halves) when the prompt is too big even shortened, else ("ran", result)."""
        _, (pl, tr, fl), depth, label = item
        build = builder(pl, tr, fl)
        step_dir = os.path.join(run.steps, rv.slugify(label))
        got = run.fit("deep-check", build, 0, label=label, step_dir=step_dir)
        if got is None and depth < 3:
            halves = split_deep(pl, tr, fl, at=0)
            if len(halves) > 1:
                return "split", halves
        return "ran", run.run_fit("deep-check", label, build, model, effort, step_dir)

    while pending:
        numbered = []
        for key, g, depth, label in pending:
            gi += label is None   # a group run again after a usage-limit wait keeps its number
            numbered.append((key, g, depth, label or "deep check" + (f" ({gi} of {total_groups})" if total_groups > 1 else "")))
        what = sorted({k for _, (pl, _, _), _, _ in numbered for p in pl for k in p["kinds"]})
        run.phase("deep check on " + (", ".join(KIND_WORDS.get(k, k) for k in what) + " changes" if what else "the serious findings"))
        limited, splits = [], []
        with concurrent.futures.ThreadPoolExecutor(max_workers=parallel()) as pool:
            futs = {pool.submit(one, item): item for item in numbered}
            for fut in concurrent.futures.as_completed(futs):
                key, g, depth, label = item = futs[fut]
                try:
                    kind, val = fut.result()
                except Exception as e:   # one group's crash must not lose the others' work
                    kind, val = "ran", {"text": "", "cost": 0.0, "error": True, "model": model, "note": str(e)}
                if kind == "split":
                    run.warn(f"the {label} prompt was too big even shortened; its changed places were split in two")
                    splits.append((key, val, depth))
                elif val.get("limit"):   # Claude's usage limit: this group runs again after the wait
                    limited.append(item)
                else:
                    run.record_ask(label, val, model, os.path.join(run.steps, rv.slugify(label)))
                    done.append((key, g, label, val))
        if limited:
            run.wait_for_limit()
        pending = list(limited)
        for key, halves, depth in splits:
            total_groups += len(halves) - 1
            gi -= 1   # the split group's number goes to its first half
            pending += [(key + (j,), h, depth + 1, None) for j, h in enumerate(halves)]
    for _, (pl, tr, fl), label, res in sorted(done, key=lambda d: d[0]):
        data = extract_json(res["text"]) if not res.get("error") else None
        if not isinstance(data, dict):
            run.unusable(label)
            run.warn(f"the {label} gave no usable answer; its Critical and Major findings are not confirmed and its "
                     "money, permission, sync and migration changes were not checked")
            out["failed"] = True
            out["why"] = out.get("why") or why_words(res)
            out["unchecked"] = list(dict.fromkeys(out["unchecked"] + [p["file"] for p in pl]))   # a file per hunk: once each
            continue
        for r in data.get("rulings") or []:
            try:
                ref = int(r.get("ref")) - 1
            except (TypeError, ValueError, AttributeError):
                continue
            if any(i == ref for i, _ in tr):
                out["rulings"][ref] = r
        new = complete_findings(run, data.get("findings") or [], "deep-check", label, model, effort)
        for f in new:
            f["found_by"] = ["deep check"]
            f["written_by"] = {"model": model, "stage": "deep check"}
        out["findings"] += new
        out["corrections"] += data.get("corrections") or []
        out["cleared"] += [str(x) for x in data.get("cleared") or []]
        out["not_verified"] += [str(x) for x in data.get("not_verified") or []]
    out["unruled"] = [i for i, _ in to_rule if i not in out["rulings"]]
    if out.get("failed"):
        n = len(out["unchecked"])
        run.fail("the deep check failed (" + out.get("why", "") + (f"{n} file(s) not checked, listed in the summary; " if n else "")
                 + "its Critical and Major findings are not confirmed)",
                 "Not checked, because the deep check failed", out["unchecked"])
    return out


KIND_WORDS = {"money": "money", "auth": "permission", "migration": "migration", "sync": "landlord-tenant sync",
              "high risk": "high-risk"}


def rule_files_of(run, finding):
    path = (finding.get("where") or {}).get("file")
    for f in run.setup["changed_files"] or []:
        if f["path"] == path:
            return f.get("rule_files") or []
    return []


def split_deep(places, to_rule, flags, at=DEEP_SPLIT_AT):
    """One group, or two split by file when the input is large (more than `at`). A finding or flag goes with its file's group."""
    if len(places) + len(to_rule) + len(flags) <= at:
        return [(places, to_rule, flags)]
    files = []
    for p in places:
        if p["file"] not in files:
            files.append(p["file"])
    for _, f in to_rule:
        fp = (f.get("where") or {}).get("file")
        if fp not in files:
            files.append(fp)
    weight = {fp: sum(1 for p in places if p["file"] == fp) + sum(1 for _, f in to_rule if (f.get("where") or {}).get("file") == fp)
              for fp in files}
    half, acc, first = sum(weight.values()) / 2, 0, set()
    for fp in files:
        if acc >= half:
            break
        first.add(fp)
        acc += weight[fp]
    g1 = ([p for p in places if p["file"] in first], [x for x in to_rule if (x[1].get("where") or {}).get("file") in first],
          [x for x in flags if x.get("file") in first])
    g2 = ([p for p in places if p["file"] not in first], [x for x in to_rule if (x[1].get("where") or {}).get("file") not in first],
          [x for x in flags if x.get("file") not in first])
    return [g for g in (g1, g2) if any(g)]


# ---------------------------------------------------------------- stage 0: settle the earlier threads (a rerun only)

SETTLE_STATUSES = ("fixed", "not fixed", "partly fixed", "disputed")
SETTLE_BATCH = 15               # threads per settle agent
CODE_AROUND = 15                # lines each side of a thread's line, in the reviewed code
SINCE_DIFF_LINES = 200          # cap on the diff of a thread's file since it was posted
FINDING_STATUS = {"fixed": "fixed", "not fixed": "open", "partly fixed": "open", "disputed": "disputed"}


def fetch_threads(setup):
    """(target, live threads): the PR's source commit and every thread with all its comments, read now. The tests
    replace this function."""
    import review_post as rp
    target = rp.pr_target(setup)
    return target, rp.read_threads(target)


def saved_threads(setup):
    """On a reparse: (target, threads) as setup.json saved them on the pass being rebuilt, so the settle answers pair
    with the same threads, offline. Only each thread's first comment is kept there."""
    pr = setup.get("pr") or {}
    host = "github" if "github.com" in str(pr.get("url") or setup.get("pr_ref") or "") else "azure"
    target = {"host": host, "id": str(pr.get("id")),
              "sha": setup["shas"].get("feature") or setup["shas"].get("head")}
    live = [{"id": str(t.get("id")), "status": t.get("status") or "active",
             "open": (t.get("status") or "active") in ("active", "pending"), "file": (t.get("file") or "").lstrip("/") or None,
             "line": t.get("line"), "system": t.get("system", False), "deleted": False, "node": None,
             "comments": [{"id": 1, "author": t.get("author"), "text": t.get("text") or ""}]}
            for t in setup.get("threads") or []]
    return target, live


def strip_markers(text):
    return re.sub(r"<!-- workboy(?:-reply)?:[^>]*-->", "", text or "").strip()


def have_commit(wt, sha):
    return bool(sha) and git_out(wt, "cat-file", "-t", sha).strip() == "commit"


def fence_for(text):
    """A backtick fence one longer than the longest backtick run in the text (at least three), so code that holds its own
    ``` lines cannot close the block early. review_post.fenced() closes a block only on a run as long or longer."""
    runs = [len(m) for m in re.findall(r"`+", text or "")]
    return "`" * max([3] + [n + 1 for n in runs])


def code_around(run, sha, path, line):
    if not path:
        return "(a comment on the whole PR, not on a file)"
    used, text = sha, git_out(run.wt, "show", f"{sha}:{path}")
    if not text:
        return f"`{path}` is not in the reviewed code (deleted or renamed)."
    lines = text.splitlines()
    if isinstance(line, int) and line >= 1:
        first, last = max(1, line - CODE_AROUND), min(len(lines), line + CODE_AROUND)
    else:
        first, last = 1, min(len(lines), 2 * CODE_AROUND)
    body = "\n".join(f"{n:>5}  {lines[n - 1]}" for n in range(first, last + 1))
    fence = fence_for(body)
    return (f"`{path}` lines {first}-{last} at `{used[:10]}` (the thread's line may have moved since it was posted):\n"
            f"{fence}\n{body}\n{fence}")


def diff_since(run, sha, now, path):
    """The file's diff from the commit a thread was posted on to now, or None when that commit is unknown here."""
    if not (path and sha and re.match(r"^[0-9a-f]{6,40}$", str(sha)) and have_commit(run.wt, sha)):
        return None
    lines = git_out(run.wt, "diff", sha, now, "--", path).splitlines()
    if not lines:
        return "(no change to this file since then)"
    if len(lines) > SINCE_DIFF_LINES:
        lines = lines[:SINCE_DIFF_LINES] + [f"... ({len(lines) - SINCE_DIFF_LINES} more lines; read them with git)"]
    return "```diff\n" + "\n".join(lines) + "\n```"


def thread_block(run, ref, e, now):
    t, post = e["thread"], e["post"] or {}
    first = t["comments"][0]
    where = f"`{t['file']}:{t['line']}`" if t.get("file") else "the whole PR"
    who = "this review tool, in an earlier round" if e["ours"] else "a person on the team"
    out = [f"### Thread ref {ref}", "", f"Posted by {first.get('author') or 'unknown'} ({who}), on {where}.", "",
           "Comments, oldest first:", ""]
    for i, c in enumerate(t["comments"], 1):
        out.append(f"{i}. **{c.get('author') or 'unknown'}:** " + strip_markers(c.get("text")).replace("\n", "\n   "))
    out += ["", "The code now:", "", code_around(run, now, t.get("file"), t.get("line")), ""]
    since = diff_since(run, post.get("sha"), now, t.get("file"))
    if since:
        out += [f"How `{t['file']}` changed since the thread was posted (`{post['sha'][:10]}` to now):", "", since]
    else:
        out.append("The commit the thread was posted on is not known here, so there is no diff since then; compare with "
                   "the code above.")
    return "\n".join(out)


def make_settlement(e, a, target, model, stage, sha=None, judged_at=None):
    t, post = e["thread"], e["post"] or {}
    first = t["comments"][0]
    a = a if isinstance(a, dict) else {}
    status = _pick(a.get("status"), SETTLE_STATUSES) if a else None
    status = status if status in SETTLE_STATUSES else "unsettled"
    s = {"thread": t["id"], "pr": str(target["id"]), "host": target["host"], "ours": e["ours"],
         "author": first.get("author") or "", "file": t.get("file"), "line": t.get("line"),
         "summary": thread_summary(strip_markers(first.get("text"))), "label": post.get("label"),
         "title": post.get("title"), "text": post.get("text"), "status": status,
         "reason": norm(a.get("reason")), "what_changed": norm(a.get("what_changed")), "missing": norm(a.get("missing")),
         "why_it_matters": norm(a.get("why_it_matters")), "author_point": norm(a.get("author_point")),
         "holds": a.get("holds") if isinstance(a.get("holds"), bool) else None, "answer": norm(a.get("answer")),
         "replies": max(0, len(t["comments"]) - 1), "folded": [], "raised_again": [],
         "sha": sha or target.get("sha"),       # the PR's head when it was settled: post refuses it once the PR moves
         "judged_at": judged_at,                # the reviewed commit the code was read at (feature with main merged in)
         "written_by": {"model": model, "stage": stage}}
    gaps = []
    if status == "unsettled":
        s["reason"] = "not settled: the step that checks earlier threads gave no answer for it"
    elif not s["reason"]:
        gaps.append("reason")
    if status in ("not fixed", "partly fixed") and not s["missing"]:
        gaps.append("what is still missing")
    if status == "fixed" and not (s["what_changed"] or s["reason"]):
        gaps.append("what changed")
    if status == "disputed" and (s["holds"] is None or not s["answer"]):
        gaps.append("whether the author's argument holds, and the answer to them")
    if gaps:
        s["incomplete"] = gaps
    return s


def sync_threads(setup, live):
    """setup.json's thread list takes the live statuses and reply counts, and gains threads posted since."""
    threads = setup.setdefault("threads", [])
    have = {str(t.get("id")): t for t in threads}
    for t in live:
        first = t["comments"][0] if t["comments"] else {}
        rec = have.get(t["id"])
        if rec is None:
            rec = {"id": t["id"], "author": first.get("author"), "file": "/" + t["file"] if t.get("file") else None,
                   "line": t.get("line"), "text": (first.get("text") or "").strip(), "system": t.get("system", False)}
            threads.append(rec)
        rec["status"], rec["replies"] = t["status"], max(0, len(t["comments"]) - 1)


def settle_threads(run, record):
    """On a rerun (RECORD.md exists, or posted.json holds posts): every open thread on the PR, read live, settled as
    fixed, not fixed, partly fixed or disputed by a Sonnet agent. Returns {"settlements", "ran", "failed"}; each
    settlement gets a T label. A failed agent leaves its threads "unsettled" and the review INCOMPLETE."""
    import review_post as rp
    out = {"settlements": [], "ran": False, "failed": False}
    posted = rp.load_json(rp.posted_path(run.dir), {"posts": []})
    if not (record.get("exists") or posted.get("posts")):
        return out
    run.phase("settling the earlier comment threads")
    try:
        target, live = saved_threads(run.setup) if run.replay else fetch_threads(run.setup)
    except Exception as e:
        run.warn(f"the PR's comment threads could not be read ({e}); no earlier thread is settled")
        run.fail("the earlier comment threads were not settled (the PR's threads could not be read)")
        out["failed"] = True
        return out
    sync_threads(run.setup, live)
    open_ = [t for t in live if t.get("open") and not t.get("system") and not t.get("deleted") and t.get("comments")]
    if not open_:
        return out
    out["ran"] = True
    by_post = {str(p.get("thread")): p for p in posted.get("posts") or [] if str(p.get("pr")) == str(target["id"])}
    entries = [{"thread": t, "ours": rp.ours(target, t, posted)[0], "post": by_post.get(t["id"])} for t in open_]
    entries.sort(key=lambda e: not e["ours"])           # this tool's threads first: those are the ones it can answer
    # judged at the reviewed code (the feature branch with main merged in), where the author is reviewed; not at the
    # PR's head, which may be a pivot branch: a fix missing from the pivot is caught by the pivot checks instead
    now = run.head
    model, effort = model_for("settle")
    batches = [entries[i:i + SETTLE_BATCH] for i in range(0, len(entries), SETTLE_BATCH)]
    run.ceilings["settle"] = BUDGET["settle"] * DEFAULT_SPEND_FACTOR * max(1, len(batches))
    for bi, batch in enumerate(batches):
        label = "settle threads" + (f" ({bi + 1} of {len(batches)})" if len(batches) > 1 else "")
        blocks = "\n\n".join(thread_block(run, i + 1, e, now) for i, e in enumerate(batch))

        def build(level, blocks=blocks):
            return prompt_text("settle", sha=now, spec=spec_at(run.setup, level), threads=blocks)
        res = run.ask("settle", label, build, model, effort)
        data = extract_json(res["text"]) if not res.get("error") else None
        answers = {}
        if isinstance(data, dict) and isinstance(data.get("settlements"), list):
            for a in data["settlements"]:
                if isinstance(a, dict) and isinstance(a.get("ref"), int) and not isinstance(a.get("ref"), bool):
                    answers.setdefault(a["ref"], a)
        else:
            run.unusable(label)
            run.warn(f"the {label} step gave no usable answer; {len(batch)} earlier thread(s) are not settled")
        for i, e in enumerate(batch):
            out["settlements"].append(make_settlement(e, answers.get(i + 1), target, res.get("model") or model, label,
                                                      judged_at=now))
    for i, s in enumerate(out["settlements"], 1):
        s["id"] = f"T{i}"
    left = [s for s in out["settlements"] if s["status"] == "unsettled"]
    if left:
        out["failed"] = True
        run.fail(f"settling the earlier comment threads failed ({len(left)} of {len(out['settlements'])} not settled)")
    return out


def thread_match(f, s):
    """True when a new finding is the problem this tool's earlier thread raised: the same record id, or the same file
    with the same lines of code or a close title."""
    import review_post as rp
    w = f.get("where") or {}
    if s.get("label") and f.get("id") == s["label"]:
        return True
    if not s.get("file") or w.get("file") != s["file"]:
        return False
    text = rp.block_text(w.get("code_block")) if isinstance(w.get("code_block"), dict) else (w.get("code_line") or "")
    if (s.get("text") or "").strip() and text.strip() == s["text"].strip():
        return True
    title = s.get("title") or re.sub(r"^(Critical|Major|Minor)(\s*·\s*\S+)?\s+", "", s.get("summary") or "")
    return similar(f.get("title"), title) >= 0.6


def fold_into_threads(findings, settlements):
    """A new finding matching an open, not-fixed thread this tool posted is not a new finding: it goes into that
    thread's settlement (`folded`), so it is never posted twice. One matching a thread settled as fixed stays, with a
    note, and the settlement lists it under `raised_again` (after numbering)."""
    kept = []
    for f in findings:
        s = next((x for x in settlements if x.get("ours") and thread_match(f, x)), None)
        if s is None:
            kept.append(f)
        elif s["status"] == "fixed":
            kept.append(dict(f, raised_again_of=s["id"],
                             note=((f.get("note") + "; ") if f.get("note") else "")
                             + f"an earlier thread on this problem ({s['id']} in this file) was settled as fixed this round"))
        else:
            w = f.get("where") or {}
            s["folded"].append({"id": f.get("id"), "title": f.get("title"), "severity": f.get("severity"),
                                "where": f"{w.get('file')}:{w.get('line')}"})
    return kept


# ---------------------------------------------------------------- stage 6: merge (script only)

SEV_RANK = {s: i for i, s in enumerate(SEVERITIES)}


def apply_rulings(findings, rulings):
    """Returns (kept, rejected). A downgrade moves the severity and keeps the deep check's reason."""
    kept, rejected = [], []
    for i, f in enumerate(findings):
        r = rulings.get(i)
        if not r:
            kept.append(f)
            continue
        ruling = norm(r.get("ruling")).lower()
        reason = r.get("reason") or ""
        if ruling.startswith("reject"):
            rejected.append(dict(f, rejected_reason=reason))
            continue
        if ruling.startswith("downgrade") and r.get("severity") in SEVERITIES and SEV_RANK[r["severity"]] > SEV_RANK.get(f["severity"], 0):
            f = dict(f, ruling=f"downgraded from {f['severity']} by the deep check: {reason}", severity=r["severity"])
        else:
            f = dict(f, ruling=f"confirmed by the deep check: {reason}" if reason else "confirmed by the deep check")
        f["found_by"] = f.get("found_by", []) + ["deep check"]
        kept.append(f)
    return kept, rejected


def same_place(a, b, slack=3):
    wa, wb = a.get("where") or {}, b.get("where") or {}
    if not wa.get("file") or wa.get("file") != wb.get("file"):
        return False
    try:
        a1, a2 = int(wa["line"]), int(wa.get("line_end") or wa["line"])
        b1, b2 = int(wb["line"]), int(wb.get("line_end") or wb["line"])
    except (KeyError, TypeError, ValueError):
        return False
    return a1 - slack <= b2 and b1 - slack <= a2


def similar(a, b):
    return difflib.SequenceMatcher(None, norm(a).lower(), norm(b).lower()).ratio()


def same_failure(a, b):
    if a.get("rule") and a.get("rule") == b.get("rule"):
        return True
    return similar(a.get("title"), b.get("title")) >= 0.5 or similar(a.get("whats_wrong"), b.get("whats_wrong")) >= 0.6


def dedupe(findings):
    """Same place and same failure is one finding: the higher severity wins (on a tie the deep check's wording, then a
    complete one), and the finders are merged."""
    out = []
    for f in findings:
        twin = next((o for o in out if same_place(o, f) and same_failure(o, f)), None)
        if twin is None:
            out.append(f)
            continue
        def score(x):
            return (-SEV_RANK.get(x.get("severity"), 9), "deep check" in x.get("found_by", []), not x.get("incomplete"))
        keep, drop = (f, twin) if score(f) > score(twin) else (twin, f)
        keep = dict(keep, found_by=list(dict.fromkeys(keep.get("found_by", []) + drop.get("found_by", []))))
        out[out.index(twin)] = keep
    return out


def file_changed_since(wt, sha, head, path):
    """True / False, or None when it can not tell (unknown or missing commit)."""
    if not sha or not re.match(r"^[0-9a-f]{6,40}$", sha):
        return None
    if subprocess.run(["git", "cat-file", "-e", f"{sha}^{{commit}}"], cwd=wt, capture_output=True).returncode != 0:
        return None
    p = subprocess.run(["git", "diff", "--quiet", sha, head, "--", path], cwd=wt, capture_output=True)
    return p.returncode == 1


LEDGER_NEAR_LINES = 30


def ledger_match(f, row, old_paths=None):
    """True when a finding is the record row's problem: same file (or the file it was renamed from), and a close title,
    or the same rule together with a fairly close title or a line within LEDGER_NEAR_LINES. The same rule alone is not
    enough: one file can break one rule in two places."""
    w = f.get("where") or {}
    path = w.get("file")
    if row.get("file") not in {path, (old_paths or {}).get(path)} or not row.get("file"):
        return False
    title = similar(f.get("title"), row.get("title"))
    if title >= 0.6:
        return True
    if not (f.get("rule") and f.get("rule") == row.get("rule")):
        return False
    try:
        near = abs(int(w.get("line")) - int(row.get("line"))) <= LEDGER_NEAR_LINES
    except (TypeError, ValueError):
        near = False
    return title >= 0.4 or near


def match_ledger(findings, record, wt, head, old_paths=None):
    """Each finding against the record's rows. Returns (kept, dropped): a match on a disputed or won't-fix row is
    dropped unless the file changed since that row was last checked; a match on a fixed row is regressed and keeps its
    id; a match on an open or regressed row keeps its id. `old_paths` maps a renamed file to its path on the target."""
    kept, dropped, used = [], [], set()
    for f in findings:
        w = f.get("where") or {}
        row = next((r for r in record["findings"] if r["id"] not in used and ledger_match(f, r, old_paths)), None)
        if row is None:
            kept.append(f)
            continue
        used.add(row["id"])
        status = row["status"]
        if status in ("disputed", "won't fix"):
            changed = file_changed_since(wt, row.get("last_checked"), head, w["file"])
            if not changed:
                dropped.append(dict(f, ledger_id=row["id"], ledger_status=status,
                                    drop_note="the code is unchanged" if changed is False else "the record has no commit to compare with"))
                continue
            f = dict(f, id=row["id"], status="open", note=f"you marked it {status} earlier; the code there has changed since")
        elif status == "fixed":
            f = dict(f, id=row["id"], status="regressed", note="it was marked fixed earlier and is back")
        else:
            f = dict(f, id=row["id"], status=status)
        kept.append(f)
    return kept, dropped


def number(findings, record):
    top = max([int(m.group(1)) for r in record["findings"] for m in [re.match(r"^F(\d+)$", r.get("id") or "")] if m] or [0])
    for f in sorted(findings, key=sort_key):
        if not f.get("id"):
            top += 1
            f["id"], f["status"] = f"F{top}", "open"
    return findings


def add_code_lines(run, findings):
    """where.code_block: the finding's lines at head with up to 2 lines of context each side, so posting can find them
    in the PR's own commit (where.code_line, the first line alone, is kept for readers of older reviews)."""
    cache = {}
    for f in findings:
        w = f.get("where") or {}
        if not (w.get("file") and isinstance(w.get("line"), int)):
            continue
        lines = head_lines(run, w["file"], cache)
        if not 1 <= w["line"] <= len(lines):
            continue
        last = min(w["line_end"] if isinstance(w.get("line_end"), int) and w["line_end"] >= w["line"] else w["line"], len(lines))
        w["code_line"] = lines[w["line"] - 1]
        w["code_block"] = {"before": lines[max(0, w["line"] - 3):w["line"] - 1], "lines": lines[w["line"] - 1:last],
                           "after": lines[last:last + 2]}


def sort_key(f):
    return (SEV_RANK.get(f.get("severity"), 9), LIKELIHOODS.index(f["likelihood"]) if f.get("likelihood") in LIKELIHOODS else 9)


def decide_origin(run, f, cache=None):
    """Where a finding came from, from the diff where the script can tell: lines inside the PR's hunks (or a new file)
    are the PR's; lines the PR did not touch are already on main. Sets origin, origin_checked ("script" or "model")
    and origin_note."""
    cache = {} if cache is None else cache
    w = f.get("where") or {}
    claim = f.get("origin") if f.get("origin") in ORIGINS else None
    files = {x["path"]: x for x in run.setup["changed_files"] or []}
    path = w.get("file")
    try:
        first = int(w.get("line"))
        last = int(w.get("line_end") or first)
    except (TypeError, ValueError):
        return dict(f, origin=claim, origin_checked="model", origin_note="no line to check, so the reviewer's word is kept")
    for a in run.setup.get("auto_resolved") or []:
        if a["file"] == path and in_ranges(first, last, a.get("lines") or []):
            f = dict(f, conflict_note="may come from the automatic conflict fix, not the author")
    if path not in files:
        if git_out(run.wt, "cat-file", "-t", f"{run.base}:{path}").strip():
            return dict(f, origin="made worse" if claim == "made worse" else "already on main", origin_checked="script",
                        origin_note="this PR does not change that file" + ("; the reviewer says a change elsewhere makes it worse" if claim == "made worse" else ""))
        return dict(f, origin=claim, origin_checked="model", origin_note="the file is in neither the PR nor main, so the reviewer's word is kept")
    if files[path]["status"] == "A":
        return dict(f, origin="introduced", origin_checked="script", origin_note="the file is new in this PR")
    if path not in cache:
        cache[path] = hunks(run.wt, run.base, run.head, path, files[path].get("old_path"))
    if in_ranges(first, last, cache[path]):
        return dict(f, origin="made worse" if claim == "made worse" else "introduced", origin_checked="script",
                    origin_note="the lines are among those this PR adds or changes")
    if last > len(head_lines(run, path, {})):
        return dict(f, origin=claim, origin_checked="model", origin_note="the line is past the end of the file, so the reviewer's word is kept")
    if claim == "made worse":
        return dict(f, origin="made worse", origin_checked="model",
                    origin_note="the lines themselves are unchanged since main; the reviewer says a change elsewhere in this PR makes it worse")
    return dict(f, origin="already on main", origin_checked="script", origin_note="this PR does not touch those lines")


# ---------------------------------------------------------------- RECORD.md: read and write

def parse_tables(text):
    """{section heading (lowercase): [row dicts keyed by lowercase header]} for every markdown table under a ## heading."""
    out, section, header = {}, None, None
    for line in text.splitlines():
        if line.startswith("## "):
            section, header = line[3:].strip().lower(), None
            continue
        if not line.startswith("|") or section is None:
            header = None if not line.strip() else header
            continue
        cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if all(re.match(r"^:?-+:?$", c) for c in cells if c):
            continue
        out.setdefault(section, []).append(dict(zip(header, cells)))
    return out


def section_text(text, heading):
    m = re.search(rf"^## {re.escape(heading)}\s*\n(.*?)(?=^## |\Z)", text, re.M | re.S | re.I)
    return m.group(1).strip() if m else ""


def read_record(path):
    rec = {"prs": [], "rounds": [], "findings": [], "threads": [], "rulings": "", "exists": False}
    if not os.path.isfile(path):
        return rec
    with open(path, errors="replace") as f:
        text = f.read()
    t = parse_tables(text)
    rec["exists"] = True
    rec["prs"] = t.get("prs", [])
    rec["rounds"] = t.get("review rounds") or t.get("passes") or []
    rec["threads"] = t.get("pr comment threads", [])
    rec["rulings"] = section_text(text, "Owner rulings")
    for r in t.get("findings", []):
        where = (r.get("where") or "").strip("`")
        m = re.match(r"^`?([^`:\s]+):(\d+)", where)
        status = (r.get("status") or "open").strip().lower()
        rec["findings"].append({"id": r.get("id", ""), "severity": r.get("severity") or r.get("sev"), "rule": (r.get("rule") or "").strip("`—- ") or None,
                                "where": where, "file": m.group(1) if m else where, "line": int(m.group(2)) if m else None,
                                "title": r.get("what goes wrong", ""), "status": status if status in LEDGER_STATUSES else status,
                                "thread": r.get("thread", ""), "found_by": r.get("found by", ""),
                                "last_checked": (r.get("last checked") or "").strip("`")})
    return rec


def thread_summary(text, limit=110):
    # the first line that says something: not inside or opening a code block, not markup alone. A posted finding's
    # first line is its severity and title.
    first_line, fenced = "", False
    for x in (text or "").splitlines():
        if re.match(r"^\s*(```|~~~)", x):
            fenced = not fenced
            continue
        if fenced or not re.sub(r"[*_`#>|\-=~\s]", "", x) or re.match(r"^\s*<!--.*-->\s*$", x):
            continue
        first_line = x
        break
    t = norm(re.sub(r"[*_`#>]", "", first_line))
    first = re.split(r"(?<=[.!?])\s", t)[0] if t else ""
    s = first if len(first) <= limit else first[:limit - 1].rstrip() + "…"
    return s or "(empty comment)"


def write_record(run, record, findings, outcome, review_name, settlements=(), date=None):
    s, path = run.setup, os.path.join(run.dir, "RECORD.md")
    pr = s.get("pr") or {}
    head7 = (s["shas"].get("feature") or run.head)[:10]
    prs = [r for r in record["prs"] if str(r.get("pr")) != str(pr.get("id"))]
    prs.append({"pr": str(pr.get("id")), "branches": f"{run.setup.get('feature_branch') or pr.get('source_branch')} into {pr.get('target_branch')}",
                "status": pr.get("status") or "", "link": pr.get("url") or ""})
    rounds = record["rounds"] + [{"date": date or datetime.date.today().isoformat(), "reviewed through": f"`{head7}`",
                                  "outcome": f"{outcome} ({review_name})"}]
    rows = {r["id"]: r for r in record["findings"]}
    for f in findings:
        w = f.get("where") or {}
        old = rows.get(f["id"], {})
        rows[f["id"]] = {"id": f["id"], "severity": f.get("severity"), "rule": f.get("rule") or "—",
                         "where": f"{w.get('file')}:{w.get('line')}", "title": f.get("title"), "status": f.get("status", "open"),
                         "thread": old.get("thread") or "—", "found_by": ", ".join(f.get("found_by", [])),
                         "last_checked": head7}
    raised = {f["id"] for f in findings}
    for x in settlements:            # a finding this tool posted takes its thread's settlement, unless raised again
        st = FINDING_STATUS.get(x.get("status"))
        if x.get("ours") and x.get("label") in rows and st:
            row = rows[x["label"]]
            row = dict(row, thread=row.get("thread") if row.get("thread") not in (None, "", "—") else x["thread"])
            if x["label"] not in raised:     # raised again this round: the ledger match already set its status
                row = dict(row, status=st, last_checked=head7)
            rows[x["label"]] = row
    def fkey(i):
        m = re.match(r"^F(\d+)$", i)
        return (0, int(m.group(1))) if m else (1, i)
    open_rows = [r for r in rows.values() if r.get("status") in ("open", "regressed")]
    counts = ", ".join(f"{sum(1 for r in open_rows if r.get('severity') == sv)} {sv}" for sv in SEVERITIES)
    out = [f"# Review record: {s['key']} {pr.get('title', '')}", "",
           "> **Read this first.** The review record of this work across every PR and review round: which findings were "
           "raised, what became of them, and the PR's comment threads.",
           f"> **State:** {len(open_rows)} open findings ({counts}) · last reviewed through `{head7}`.",
           f"> **Next step:** give your verdict on each finding in {review_name}.", "",
           "## PRs", "", "| PR | Branches | Status | Link |", "|---|---|---|---|"]
    out += [f"| {cell(r.get('pr'))} | {cell(r.get('branches') or r.get('source → target'))} | {cell(r.get('status'))} | {cell(r.get('link'))} |" for r in prs]
    out += ["", "## Review rounds", "", "| Date | Reviewed through | Outcome |", "|---|---|---|"]
    out += [f"| {cell(r.get('date'))} | {cell(r.get('reviewed through'))} | {cell(r.get('outcome'))} |" for r in rounds]
    out += ["", "## Findings", "", "Status: open, fixed, disputed, won't fix or regressed (fixed earlier and back again).", "",
            "| ID | Severity | Rule | Where | What goes wrong | Status | Thread | Found by | Last checked |",
            "|---|---|---|---|---|---|---|---|---|"]
    for i in sorted(rows, key=fkey):
        r = rows[i]
        out.append(f"| {cell(r['id'])} | {cell(r.get('severity'))} | {cell(r.get('rule') or '—')} | {cell(r.get('where'))} | "
                   f"{cell(r.get('title'))} | {cell(r.get('status'))} | {cell(r.get('thread') or '—')} | {cell(r.get('found_by'))} | "
                   f"{cell(r.get('last_checked'))} |")
    out += ["", "## PR comment threads", "",
            "Azure DevOps does not show thread ids, so each is listed with what its first comment says.", "",
            "| PR | Thread | What the comment says | File and line | Author | Status |", "|---|---|---|---|---|---|"]
    trows = [r for r in record["threads"] if str(r.get("pr")) != str(pr.get("id"))]
    settled = {str(x["thread"]): x for x in settlements if x.get("status") in FINDING_STATUS}
    today = datetime.date.today().isoformat()
    for t in s.get("threads") or []:
        if t.get("system"):
            continue
        where = f"{(t.get('file') or '').lstrip('/')}:{t.get('line')}" if t.get("file") else "the whole PR"
        status = str(t.get("status") or "")
        x = settled.get(str(t.get("id")))
        if x:
            status += f"; settled {today}: {x['status']}" + ("" if x.get("ours") else " (for the record only)")
        trows.append({"pr": str(pr.get("id")), "thread": str(t.get("id")), "what the comment says": thread_summary(t.get("text")),
                      "file and line": where, "author": t.get("author") or "", "status": status})
    out += [f"| {cell(r.get('pr'))} | {cell(r.get('thread'))} | {cell(r.get('what the comment says'))} | {cell(r.get('file and line'))} | "
            f"{cell(r.get('author'))} | {cell(r.get('status'))} |" for r in trows]
    if not trows:
        out.append("| — | — | no comment threads yet | — | — | — |")
    out += ["", "## Owner rulings", "", record["rulings"] or "None yet.", ""]
    runstatus_write_text(path, "\n".join(out))
    return path


def runstatus_write_text(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(text)
    os.replace(tmp, path)


# ---------------------------------------------------------------- REVIEW-<date>.md

def review_name(dir_):
    d = datetime.date.today().isoformat()
    name, n = f"REVIEW-{d}.md", 2
    while os.path.exists(os.path.join(dir_, name)):
        name, n = f"REVIEW-{d}-{n}.md", n + 1
    return name


def labelled(label, text, missing="not stated"):
    """A labelled part of a finding on its own lines: an inline numbered list ("1) a 2) b") becomes a real one."""
    items = numbered_items(text or "")
    if not items:
        return [f"**{label}:** {norm(text) or missing}", ""]
    head = items[0] if not NUMBERED_RE.match(" " + norm(text)) else None
    steps = items[1:] if head else items
    return [f"**{label}:**" + (f" {head}" if head else ""), ""] + [f"{i + 1}. {x}" for i, x in enumerate(steps)] + [""]


def render_finding(f):
    w = f.get("where") or {}
    rule = f" · {f['rule']}" if f.get("rule") else ""
    loc = f"`{w.get('file')}:{w.get('line')}" + (f"-{w['line_end']}" if w.get("line_end") and w.get("line_end") != w.get("line") else "") + "`"
    out = [f"### {f['id']} · {f.get('severity')}{rule} · {f.get('title')}", ""]
    if f.get("incomplete"):
        out += [f"> **Incomplete:** the reviewer left out or got wrong: {', '.join(f['incomplete'])}.", ""]
    if f.get("note"):
        out += [f"> **Note:** {f['note']}.", ""]
    out += ["**Where:**", "", f"- File: {loc}", f"- Method: `{w.get('class_method')}`"
            + (f". {w['responsibility']}" if w.get("responsibility") else ""),
            f"- Reached from: {w.get('entry') or 'not stated'}", ""]
    out += labelled("What's wrong", f.get("whats_wrong")) + labelled("Why it matters", f.get("why_it_matters"))
    out += [f"**How bad:** {f.get('severity')}, because {f.get('severity_reason') or 'no reason given'}"]
    if f.get("ruling"):
        out += ["", f"**The deep check:** {f['ruling']}"]
    traced = "the path was traced through the code" if f.get("path_traced") else "the path was not traced"
    out += ["", f"**How likely:** {f.get('likelihood') or 'not stated'}; {traced}.", "", "**How to make it happen:**", ""]
    out += [f"{i + 1}. {s_}" for i, s_ in enumerate(f.get("steps") or [])] or ["Not given."]
    origin = ORIGIN_WORDS.get(f.get("origin"), "not known")
    checked = "checked against the diff by the script" if f.get("origin_checked") == "script" else "the reviewer's word"
    out += ["", f"**Where it came from:** {origin} ({checked}: {f.get('origin_note') or ''}).".replace(": )", ")")]
    if f.get("conflict_note"):
        out[-1] += f" These lines {f['conflict_note']}."
    fx = f.get("fix") or {}
    out += [""] + labelled("How to fix it", fx.get("text"), "not given")
    if fx.get("code"):
        lang = os.path.splitext(w.get("file") or "")[1].lstrip(".")
        fence = fence_for(fx["code"])
        out += [f"{fence}{lang}", fx["code"].rstrip(), fence]
        if not fx.get("exact"):
            out.append("This is an example with placeholders, not meant to be pasted as is.")
        out.append("")
    out += [f"**Confidence:** {f.get('confidence') or 'not stated'}", "", f"**Found by:** {', '.join(f.get('found_by') or [])}", "",
            "Verdict: approve | reject · reason:", ""]
    return "\n".join(out)


def settle_words(settlements):
    counts = {}
    for x in settlements:
        counts[x["status"]] = counts.get(x["status"], 0) + 1
    return f"{len(settlements)} open thread(s) checked: " + ", ".join(
        f"{counts[k]} {k}" for k in SETTLE_STATUSES + ("unsettled",) if k in counts)


def render_settlements(settlements):
    import review_post as rp
    out = ["", "## Earlier comment threads", "",
           "The PR's open comment threads, checked against the reviewed code (the feature branch with main merged in) before the new review. T1, T2 and so on "
           "name them in this file only. Threads this tool posted end with a Verdict line: approve one and `workboy "
           "review post` replies on the thread with the text shown (and marks it fixed when it is fixed). Threads other "
           "people posted are settled for the record only; this tool never replies to them or resolves them.", "",
           "| Thread | What the comment says | File and line | Who posted it | Settlement |", "|---|---|---|---|---|"]
    for x in settlements:
        where = f"{x['file']}:{x['line']}" if x.get("file") else "the whole PR"
        who = f"{x.get('author')} (this tool)" if x.get("ours") else x.get("author")
        out.append(f"| {x['id']} | {cell(x.get('summary'))} | {cell(where)} | {cell(who)} | {cell(x['status'])} |")
    out.append("")
    for x in settlements:
        where = f"`{x['file']}:{x['line']}`" if x.get("file") else "the whole PR"
        who = f"{x.get('author')}, through this tool" if x.get("ours") else f"{x.get('author')} (not this tool)"
        out += [f"### {x['id']} · {x['status']} · {x.get('summary')}", "",
                f"**Thread:** on {where}, posted by {who}; thread {x['thread']} on PR {x['pr']}, {x.get('replies', 0)} "
                "repl" + ("y" if x.get("replies") == 1 else "ies") + " so far.", ""]
        if x.get("incomplete"):
            out += [f"> **Incomplete:** the settlement left out: {', '.join(x['incomplete'])}.", ""]
        out += [f"**Why:** {x.get('reason') or 'not stated'}", ""]
        if x.get("what_changed"):
            out += [f"**What changed:** {x['what_changed']}", ""]
        if x.get("missing"):
            out += [f"**Still missing:** {x['missing']}" + (f" {x['why_it_matters']}" if x.get("why_it_matters") else ""), ""]
        if x["status"] == "disputed":
            holds = {True: "yes, the concern can be dropped", False: "no, the concern stands"}.get(x.get("holds"), "not said")
            out += [f"**The author's point:** {x.get('author_point') or 'not stated'}", f"**Does it hold:** {holds}", ""]
        if x.get("folded"):
            out += ["**Raised again this round, kept here instead of as a new finding** (so it is not posted twice):", ""]
            out += [f"- {f_.get('severity')}: {cell(f_.get('title'))} at `{f_.get('where')}`" for f_ in x["folded"]]
            out.append("")
        if x.get("raised_again"):
            out += [f"> **Check:** a reviewer raised the same problem again this round as {', '.join(x['raised_again'])}, "
                    "though this thread looks fixed. Read that finding before approving the reply below.", ""]
        if x.get("ours") and x["status"] in SETTLE_STATUSES:
            then = "then the thread is marked fixed" if x["status"] == "fixed" else "the thread stays open"
            out += [f"**Reply that will be posted** ({then}):", ""]
            out += ["> " + ln if ln else ">" for ln in rp.reply_text(x).split("\n")]
            out += ["", "Verdict: approve | reject · reason:", ""]
        elif x.get("ours"):
            out += ["Not settled, so nothing will be sent on this thread. Run the review again to settle it.", ""]
        else:
            out += ["Settled for the record only: someone else posted this thread, so this tool never replies to it or "
                    "resolves it.", ""]
    return out


def outcome_words(findings):
    if not findings:
        return "no findings"
    parts = [f"{sum(1 for f in findings if f['severity'] == sv)} {sv}" for sv in SEVERITIES
             if any(f["severity"] == sv for f in findings)]
    return f"{len(findings)} finding(s): " + ", ".join(parts)


def incomplete_words(failures):
    """"INCOMPLETE: ..." naming the failed stages and the files they left unread, or None when nothing failed."""
    return ("INCOMPLETE: " + "; ".join(failures)) if failures else None


def result_words(findings, failures):
    """The Result line and RECORD.md round outcome: a failed stage is never reported as "no findings"."""
    inc = incomplete_words(failures)
    if not inc:
        return outcome_words(findings)
    return inc + (f". From the stages that ran: {outcome_words(findings)}" if findings else
                  ". The stages that ran found nothing, but that is not a clean review")


def render_review(run, name, findings, ctx):
    s, pr = run.setup, run.setup.get("pr") or {}
    head = (s["shas"].get("feature") or run.head)[:10]
    serious = [f for f in findings if f["severity"] in ("Critical", "Major")]
    warns = ctx["warnings"]
    failures = ctx.get("failures") or []
    out = [f"# Review of PR {pr.get('id')}: {pr.get('title', '')}", "",
           "> **Read this first.**",
           f"> - **What was reviewed:** {s.get('feature_branch') or pr.get('source_branch')} (PR into "
           f"{pr.get('target_branch')}), up to commit `{head}`, "
           f"{len(s.get('changed_files') or [])} changed files. The map of what changed is in CHANGES.md.",
           f"> - **Result:** {result_words(findings, failures)}" + (f"; {len(serious)} of them Critical or Major." if serious else "."),
           f"> - **Who looked:** " + "; ".join(ctx["who"]) + ".",
           f"> - **Cost:** ${s.get('cost_usd', 0):.2f} for the whole review so far.",
           "> - **Next step:** read each finding and fill in its `Verdict:` line (approve or reject, with a reason). "
           "Only approved findings will be posted to the PR."]
    settlements = ctx.get("settlements") or []
    if settlements:
        out.append(f"> - **Earlier threads:** {settle_words(settlements)}. Approve a settlement of a thread this tool "
                   "posted to have `workboy review post` reply on it (and resolve it when fixed).")
    for w_ in warns:
        out.append(f"> - **Warning:** {w_}")
    if s.get("branch_checks") is not None:
        out += ["", "## Branch checks", ""] + branchcheck.markdown(s["branch_checks"]["flags"])
    if settlements:
        out += render_settlements(settlements)
    out += ["", "## Summary", ""]
    if findings:
        out += ["| Finding | Title | Severity | How likely | Where it came from |", "|---|---|---|---|---|"]
        out += [f"| {f['id']} | {cell(f.get('title'))}{' (incomplete)' if f.get('incomplete') else ''} | {f.get('severity')} | "
                f"{cell(f.get('likelihood'))} | {ORIGIN_WORDS.get(f.get('origin'), 'not known')} |" for f in findings]
    elif failures:
        out.append("No findings from the stages that ran, but the review is incomplete: " + "; ".join(failures) + ".")
    else:
        out.append("No findings: the reviewers found nothing that would go wrong for users.")
    unread = ctx.get("unread") or []
    lost = {p for h, fl in unread if h.startswith("Not reviewed") for p in fl}
    if failures and lost:
        total = len(s.get("changed_files") or [])
        out += ["", f"**Coverage:** {max(total - len(lost), 0)} of {total} changed files were reviewed; {len(lost)} were not "
                "(listed below). The findings of the parts that worked are kept."]
    for heading, files in unread:
        out += ["", f"**{heading}:**", ""] + [f"- `{p}`" for p in files[:NOT_REVIEWED_LISTED]]
        if len(files) > NOT_REVIEWED_LISTED:
            out.append(f"- and {len(files) - NOT_REVIEWED_LISTED} more")
    out += ["", "## Findings", ""]
    out += [render_finding(f) for f in findings] or ["None.", ""]
    if ctx["mechanical"]:
        out += ["## Rule notes with no user impact", "",
                "Confirmed by a reviewer as breaking a repo rule, with no consequence for users. Not posted unless you ask.", ""]
        out += [f"- `{c['file']}:{c['line']}` rule {c['rule'] or '?'}: {c['problem']}" + (f" ({c['note']})" if c.get("note") else "")
                for c in ctx["mechanical"]]
        out.append("")
    if ctx["rejected"]:
        out += ["## Findings the deep check rejected", "", "Listed so you can see what was raised and why it was dropped.", ""]
        out += [f"- {cell(f.get('title'))} at `{(f.get('where') or {}).get('file')}:{(f.get('where') or {}).get('line')}`: "
                f"{f.get('rejected_reason') or 'no reason given'}" for f in ctx["rejected"]]
        out.append("")
    if ctx["dropped"]:
        out += ["## Raised again but left out (you ruled on them earlier)", ""]
        out += [f"- {f['ledger_id']} ({f['ledger_status']}): {cell(f.get('title'))}; left out because {f['drop_note']}."
                for f in ctx["dropped"]]
        out.append("")
    if ctx["not_raised"]:
        out += ["## Earlier open findings not raised this round", "",
                "Still marked open in RECORD.md; no reviewer raised them again. They may be fixed: check them when the "
                "threads are settled.", ""]
        out += [f"- {r['id']} ({r.get('severity')}): {cell(r.get('title'))} at `{r.get('where')}`" for r in ctx["not_raised"]]
        out.append("")
    if ctx["not_verified"]:
        out += ["## Not verified", "", "Things the reviewers could not check, and what would settle them.", ""]
        out += [f"- {x}" for x in ctx["not_verified"]]
        out.append("")
    out += ["## Cost by stage", "", "| Stage | Model | Cost (USD) | Status |", "|---|---|---|---|"]
    for label, rec in (s.get("stages") or {}).items():
        out.append(f"| {label} | {rec.get('model')} | {rec.get('cost_usd', 0):.2f} | {rec.get('status')}{(': ' + rec['note']) if rec.get('note') else ''} |")
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- the whole run

def run_stages(setup, replay=False):
    """All stages on a ready setup. Returns 0; raises on an error that stops the review (status: failed).
    `replay`: `review run --reparse`, every stage's answer read back from its saved log; no model is called."""
    if not (setup.get("shas") or {}).get("head") or setup.get("changed_files") is None:
        raise StageError(f"review {setup['key']} is not set up yet; run `workboy review resume {setup['key']}` first")
    if not os.path.isdir(setup["worktree"].get("path") or ""):
        raise StageError(f"the review worktree {setup['worktree'].get('path')} is gone; start the review again")
    record_before = None
    if replay:
        record_before = pass_record(setup)   # raises before anything changes when the record can't be rebuilt
        # this pass's cost is counted again from the saved logs: take the old count off first
        setup["cost_usd"] = round(setup.get("cost_usd", 0.0) - sum(float(r.get("cost_usd") or 0.0)
                                                                   for r in (setup.get("stages") or {}).values()), 4)
    setup["agent_stages"] = True
    run = Run(setup, replay)
    run.record_before = record_before
    if not replay:
        # a pass that did not finish (interrupted, failed, killed by `workboy retry`) at this same head commit and base:
        # this pass carries it on, using again every answer it already got for the same prompt
        prev = setup.get("pass") or {}
        run.reuse = prev.get("head") == run.head and prev.get("base") == run.base and prev.get("finished") is False
        if run.reuse:
            rv.say("carrying on the unfinished review pass at the same commit: answers it already got are used again")
        setup["pass"] = {"head": run.head, "base": run.base, "finished": False}
        setup["limit_until"] = None
    try:
        return _run(run)
    except LimitStuck as e:   # parked, not failed: `workboy retry` carries the unfinished pass on
        setup["park_reason"] = str(e)[:700]
        setup["limit_until"] = None
        rv.set_phase(setup, "stopped by Claude's usage limit", "interrupted")
        raise
    except Exception as e:
        setup["park_reason"] = f"the review stages stopped: {e}"[:500]
        rv.set_phase(setup, setup.get("phase") or "review", "failed")
        raise
    except BaseException as e:   # Ctrl-C or SIGTERM: recorded as interrupted, never left `reviewing`
        rv.interrupted(setup, e)
        raise


def _run(run):
    s = run.setup
    if not s["changed_files"]:
        run.warn("the PR changes no files")
    record_path = os.path.join(run.dir, "RECORD.md")
    if run.replay:
        record = run.record_before
    else:
        record = read_record(record_path)
        save_record_before(run, record_path)

    settled = settle_threads(run, record)
    settlements = settled["settlements"]
    rv.save_setup(s)

    cmap = change_map(run)
    changes_md = render_changes(s, cmap)
    runstatus_write_text(os.path.join(run.dir, "CHANGES.md"), changes_md)

    slices = plan_slices(run, changes_md)
    s["slices"] = slices
    rv.save_setup(s)

    candidates, sweep_note = sweep(run)
    run.setup["stages"].setdefault("sweep", {"model": "offload or haiku", "cost_usd": 0.0,
                                             "status": "failed" if sweep_note == "no usable answer" else "done"})["note"] = sweep_note

    results = review_slices(run, slices, changes_md, record, candidates)
    slices = [r["slice"] for r in results]     # a reviewer's slice may have been split again to fit its prompt
    s["slices"] = slices
    rv.save_setup(s)
    rate_offload(run, results)
    findings = [f for r in results for f in r["findings"]]
    flags = [x for r in results for x in r["flags"]]
    who = [f"{sl['model'].capitalize()} reviewed {sl['name']} ({len(sl['files'])} files)" for sl in slices]
    for r in results:
        apply_corrections(cmap, r["corrections"], "reviewer")

    high_risk = {f["path"] for f in cmap["files"] if f.get("risk") == "high"}
    deep = deep_check(run, changes_md, findings, flags, high_risk)
    kept, rejected = apply_rulings(findings, deep["rulings"])
    for i in deep.get("unruled", []):
        f = findings[i]
        if f in kept:
            f["ruling"] = "the deep check gave no ruling on it"
    apply_corrections(cmap, deep["corrections"], "deep check")
    if deep["ran"] and not deep.get("failed"):
        who.append("Opus ran the deep check on money, permission, sync and migration changes and on the serious findings")
    elif deep["ran"]:
        who.append("the Opus deep check failed, so money, permission, sync and migration changes were not checked by it")

    run.phase("merging the findings")
    merged = dedupe(kept + deep["findings"])
    old_paths = {f["path"]: f["old_path"] for f in s["changed_files"] or [] if f.get("old_path")}
    merged, dropped = match_ledger(merged, record, run.wt, run.head, old_paths)
    cache = {}
    merged = [decide_origin(run, f, cache) for f in merged]
    add_code_lines(run, merged)
    merged = fold_into_threads(merged, settlements)
    number(merged, record)
    for f in merged:
        for x in settlements:
            if f.get("raised_again_of") == x["id"]:
                x["raised_again"].append(f["id"])
    merged.sort(key=lambda f: sort_key(f) + (int(f["id"][1:]) if f["id"][1:].isdigit() else 0,))

    run.phase("writing the review files")
    changes_md = render_changes(s, cmap)
    runstatus_write_text(os.path.join(run.dir, "CHANGES.md"), changes_md)
    with open(os.path.join(run.dir, "changemap.json"), "w") as f:
        json.dump(cmap, f, indent=2)
    rulings = {x["id"]: x for r in results for x in r["sweep"] if x.get("id")}
    mechanical = [dict(c, note=rulings[c["id"]].get("note")) for c in candidates
                  if norm(rulings.get(c["id"], {}).get("ruling")).lower().startswith("confirm")]
    raised = {f["id"] for f in merged} | {x["label"] for x in settlements if x.get("label")}
    ctx = {"warnings": list(dict.fromkeys(s["warnings"] + run.warnings)), "who": who, "failures": run.failures,
           "unread": run.unread, "mechanical": mechanical, "rejected": rejected,
           "dropped": dropped, "not_verified": [x for r in results for x in r["not_verified"]] + deep["not_verified"],
           "not_raised": [r for r in record["findings"] if r["status"] in ("open", "regressed") and r["id"] not in raised],
           "settlements": settlements, "settle_ran": settled["ran"]}
    earlier = s.get("review") or {}
    name = earlier.get("file") if run.replay and earlier.get("file") else review_name(run.dir)   # a reparse rewrites its review
    date = earlier.get("date") if run.replay and earlier.get("date") else datetime.date.today().isoformat()
    text = render_review(run, name, merged, ctx)
    runstatus_write_text(os.path.join(run.dir, name), text)
    with open(os.path.join(run.dir, name[:-3] + ".json"), "w") as f:
        json.dump({"key": s["key"], "pr": s.get("pr"), "reviewed_through": s["shas"].get("feature"), "head": run.head,
                   "base": run.base, "findings": merged, "rejected": rejected, "mechanical": mechanical,
                   "settlements": settlements}, f, indent=2)
    write_record(run, record, merged, result_words(merged, run.failures), name, settlements, date)
    s["review"] = {"file": name, "findings": len(merged), "date": date, "failures": list(run.failures),
                   "unread": [{"heading": h, "files": f[:NOT_REVIEWED_LISTED], "more": max(len(f) - NOT_REVIEWED_LISTED, 0)}
                          for h, f in run.unread]}
    s["park_reason"] = incomplete_words(run.failures)
    if not run.replay:
        # an incomplete pass stays unfinished, so the next `review run` or `workboy retry` calls only the failed steps again
        s["pass"] = {"head": run.head, "base": run.base, "finished": not run.failures}
        if not run.failures:
            s["reviewed_through"] = s["shas"].get("feature")   # `review start` and `resume` compare new pushes against this
    rv.set_phase(s, "review written", "reviewed-incomplete" if run.failures else "reviewed")
    rv.say(f"review: {os.path.join(run.dir, name)} ({result_words(merged, run.failures)}; ${s.get('cost_usd', 0):.2f})")
    return 0


RECORD_BEFORE = "record-before.md"   # under steps/: RECORD.md as it was when the last pass started (empty: there was none)


def save_record_before(run, record_path):
    """Keep RECORD.md as it was before this pass, so `--reparse` can rebuild this pass's round instead of adding one."""
    os.makedirs(run.steps, exist_ok=True)
    dest = os.path.join(run.steps, RECORD_BEFORE)
    if os.path.isfile(record_path):
        shutil.copyfile(record_path, dest)
    else:
        open(dest, "w").close()


def pass_record(setup):
    """The record as it was before the pass being reparsed. From the copy the pass saved; for a pass from before that
    copy existed, a record whose only round is that pass counts as no record (its owner rulings and other PRs kept).
    Raises when the record holds earlier rounds too and no copy was saved."""
    dir_ = rv.review_dir(setup["key"])
    saved = os.path.join(dir_, "steps", RECORD_BEFORE)
    if os.path.isfile(saved):
        return read_record(saved) if os.path.getsize(saved) else read_record(os.path.join(dir_, "no-record"))
    rec = read_record(os.path.join(dir_, "RECORD.md"))
    if not rec["exists"]:
        return rec
    name = (setup.get("review") or {}).get("file") or ""
    if name and len(rec["rounds"]) == 1 and name in (rec["rounds"][0].get("outcome") or ""):
        return dict(rec, rounds=[], findings=[], exists=False)
    raise StageError(f"review {setup['key']}: RECORD.md has rounds before the one to rebuild and no copy from before it "
                     f"(steps/{RECORD_BEFORE}), so it can't be rebuilt without losing them")


def cmd_run(args, profile):
    if not getattr(args, "reparse", False):
        import heal   # the script repair first: Docker, run record, compose file, worktree, interrupted status
        heal.review_before(args.key, getattr(args, "heal_ai", False), repo=getattr(args, "repo", None))
        setup = rv.read_setup(args.key)
        ok = setup is not None and (setup.get("status") in ("ready", "reviewed", "reviewed-incomplete") or (
            setup.get("status") in ("failed", "interrupted") and setup.get("agent_stages")))
        if not ok or not (setup.get("shas") or {}).get("head"):
            rv.say(f"review {args.key} is not set up yet" + (f" ({setup.get('status')})" if setup else "")
                   + "; finishing its setup first")
            rc = rv.cmd_resume(argparse.Namespace(key=args.key, spec=None, on_conflict=None, target=None, pivot=None,
                                                  main=None, repo=getattr(args, "repo", None), setup_only=True,
                                                  heal_ai=False, feature=None, pr=None, healed=True), profile)
            if rc:
                return rc
    setup = rv.load_setup(args.key)
    if getattr(args, "reparse", False):
        if not (setup.get("shas") or {}).get("head") or not setup.get("review") \
                or not os.path.isdir(os.path.join(rv.review_dir(args.key), "steps")):
            raise StageError(f"review {args.key} has no earlier pass to reparse; run `workboy review run {args.key}` first")
        return run_stages(setup, replay=True)
    ok = setup.get("status") in ("ready", "reviewed", "reviewed-incomplete") or (
        setup.get("status") in ("failed", "interrupted") and setup.get("agent_stages"))
    if not ok or not (setup.get("shas") or {}).get("head"):
        raise StageError(f"review {args.key} is {setup.get('status')}; its setup must finish first "
                         f"(`workboy review resume {args.key}`)")
    rv.heal_container(setup)   # a stopped container breaks the stages
    if not setup.get("spec") and rv.saved_spec(args.key):
        setup["spec"] = rv.saved_spec(args.key)
    rc = rv.refresh_for_run(setup)   # never review old code
    return rc or run_stages(setup)

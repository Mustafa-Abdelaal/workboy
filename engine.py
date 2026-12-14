"""workboy pipeline engine: runs an approved spec through a TOML pipeline of stages.

No model runs here. Each stage is a detached process (`workboy.py _step <spec.json>`) that writes
result.json when it ends; the loop (`workboy.py _loop`) polls. Stages hand over files, never conversation.

Run folder: <git common dir>/workboy/runs/<slug>/
    run.json (phase 1 worktree record)   state.json (this engine)   pipeline.toml (copy)   events.log
    artifacts/{spec,reports,questions,plans}/   artifacts/decisions.md   artifacts/open-questions.md   steps/<stage>-<visit>/{spec.json,prompt.md,log,result.json}
    inbox/ (commands for the loop: stop, approve, answer)   loop.lock (held by the live loop)

A stage with `split = true` may be split by its lead into packages (see "split stages" below): each package step has its
own folder steps/<stage>-<visit>-<package>/ and report artifacts/reports/<stage>-<visit>-<package>.md, and the lead check
runs in steps/<stage>-<visit>-integrate/ and writes the stage's own report.
"""

import datetime
import fcntl
import json
import os
import re
import shutil
import signal
import sys
import time
import tempfile
import textwrap
import tomllib
import traceback

import activity
import adapters
import claude_adapter
import containers
import runsdoc
import rulemap
import runstatus
import workboy as fm
import tooling
import landing
import logview
import usagelimit

HERE = fm.HERE
KINDS = ("agent", "shell", "gate", "publish")
ANSWER_MODES = ("owner", "judgement", "manager")
TERMINAL = ("done", "parked", "stopped")
STAGE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
ALLOWED_KEYS = {
    "all": {"id", "kind", "on", "max_visits"},
    "agent": {"adapter", "category", "model", "prompt", "context", "skills", "outputs", "budget_usd", "timeout_s",
              "tools", "escalate", "evidence_for", "split"},
    "shell": {"cmd", "tests", "report", "timeout_s", "host"},
    "gate": set(),
    "publish": {"timeout_s", "mode", "push"},
}
PUBLISH_MODES = ("push", "land")
LAND_TIMEOUT = 1800
# Only publish stages have a wall-clock limit by default. Agent and shell stages are watched for stalls instead; an
# explicit `timeout_s` on such a stage (or `--set stage.timeout_s=`) still works as a hard limit.
DEFAULT_TIMEOUT = {"publish": 300}

# Health of a running step (each overridable by the environment variable named next to it, in seconds)
HEALTH_S = 30                 # WORKBOY_HEALTH_S: how often the loop looks at a running step's log, cost and children
STALL_S = 1200                # WORKBOY_STALL_S: log quiet this long and no child processes below the worker = stalled
STALL_WITH_CHILD_S = 5400     # WORKBOY_STALL_CHILD_S: same while the worker has child processes (a long test run)
MAX_STALLS = 3                # stalled attempts in a row for one visit, then the run parks
IDLE_VISIT_S = 4 * 3600       # WORKBOY_IDLE_VISIT_S: a writing agent visit this long with no worktree change parks
PROGRESS_S = 300              # WORKBOY_PROGRESS_S: how often the worktree is compared for that
# The CLI stops itself at the stage budget (--max-budget-usd). The engine's estimate from the log can run about a
# quarter high, so it kills only past this factor of the budget: a backstop for a call the CLI did not stop.
BUDGET_KILL_FACTOR = 1.25
CONTINUE_VERDICTS = ("STALLED", "LIMIT", "TIMEOUT")   # a resume continues the Claude session after these
REPORT_TAIL_LINES = 80
SET_KEYS = {"category": str, "model": str, "budget_usd": float, "max_visits": int, "timeout_s": float,
            "escalate": str, "tools": str, "split": bool}
TOP_KEYS = ("name", "cleanup", "stage", "budget_usd", "manager_model", "manager_fallback", "slim_start")
PIPELINE_SET_KEYS = {"slim_start": "bool"}   # `--set slim_start=false`: options of the whole pipeline, no stage in front
MANAGER_ROUNDS = 3


def tick_seconds():
    return float(os.environ.get("WORKBOY_TICK", "2"))


def env_seconds(name, default):
    v = os.environ.get(name)
    try:
        return float(v) if v not in (None, "") else float(default)
    except ValueError:
        return float(default)


# ---------------------------------------------------------------- small utilities

def now():
    return time.time()


def stamp(t=None):
    return datetime.datetime.fromtimestamp(t or now()).strftime("%Y-%m-%d %H:%M:%S")


def read_json(path):
    with open(path) as f:
        return json.load(f)


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def boot_id():
    try:
        with open("/proc/sys/kernel/random/boot_id") as f:
            return f.read().strip()
    except OSError:
        return ""


def spawn(argv, cwd, log, double=False, env=None):
    """Start argv detached (own session; stdout and stderr appended to `log`). `double` forks twice so the
    process is not our child (the loop). `env` replaces the environment when given. Returns the pid (None when double)."""
    pid = os.fork()
    if pid == 0:
        try:
            os.setsid()
            if double:
                if os.fork() != 0:
                    os._exit(0)
            os.chdir(cwd)
            fd = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
            null = os.open(os.devnull, os.O_RDONLY)
            os.dup2(null, 0)
            os.dup2(fd, 1)
            os.dup2(fd, 2)
            if env is None:
                os.execv(argv[0], argv)
            os.execve(argv[0], argv, env)
        finally:
            os._exit(127)
    if double:
        os.waitpid(pid, 0)
        return None
    return pid


def reap():
    while True:
        try:
            pid, _ = os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            return
        if pid == 0:
            return


def step_alive(step):
    """True while the recorded step process runs (same boot, its command line names our spec, not a zombie)."""
    if step.get("boot") != boot_id():
        return False
    pid = step["pid"]
    try:
        os.kill(pid, 0)
        with open(f"/proc/{pid}/stat") as f:
            stat = f.read()
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            cmdline = f.read().decode("utf-8", "replace")
    except (ProcessLookupError, PermissionError, FileNotFoundError):
        return False
    return stat.rsplit(")", 1)[1].split()[0] != "Z" and step["spec"] in cmdline


# ---------------------------------------------------------------- paths and state

def rdir(common, slug):
    return os.path.join(fm.runs_dir(common), slug)


def state_path(common, slug):
    return os.path.join(rdir(common, slug), "state.json")


def load_state(common, slug):
    p = state_path(common, slug)
    if not os.path.isfile(p):
        raise fm.WorkboyError(f"run '{slug}' has no pipeline state ({p}); start one with: workboy run start")
    activity.bind(rdir(common, slug))   # fm.run, say, tools: every later step lands in this run's activity.jsonl
    try:
        st = read_json(p)
        if isinstance(st, dict):
            return st
    except ValueError:
        pass
    return restore_state(p, slug)


def restore_state(p, slug):
    """state.json is corrupt: keep it as a .bak file and put back the copy saved before the last write (state.json.prev).
    Raises a plain error when there is no usable copy."""
    prev = p + ".prev"
    try:
        st = read_json(prev)
    except (OSError, ValueError):
        st = None
    if not isinstance(st, dict):
        raise fm.WorkboyError(f"run '{slug}': its pipeline state {p} cannot be read and there is no earlier copy "
                              f"({prev}) to restore; it was left as it is")
    bak = p + time.strftime(".bak-%Y%m%d-%H%M%S")
    shutil.copyfile(p, bak)
    write_json(p, st)
    print(f"note: run '{slug}': its pipeline state was corrupt; restored the copy from before the last save "
          f"(the corrupt file is kept as {bak})", file=sys.stderr)
    return st


def save_state(st):
    activity.bind(rdir(st["common"], st["slug"]))
    p = state_path(st["common"], st["slug"])
    if os.path.isfile(p):   # the last good copy, restored by load_state when a write is ever left half done
        try:
            if isinstance(read_json(p), dict):
                shutil.copyfile(p, p + ".prev")
        except (OSError, ValueError):
            pass
    write_json(p, st)
    runsdoc.refresh(st["common"])   # WORKBOY-RUNS.md in the main checkout; never raises
    runstatus.write(st)             # <data dir>/runs/<repo>-<slug>/status.json; never raises


def event(st, msg):
    p = os.path.join(rdir(st["common"], st["slug"]), "events.log")
    with open(p, "a") as f:
        f.write(f"{stamp()} {msg}\n")
    activity.log(st, "event", msg)   # the same line in the run's activity log, which the dashboard shows


def locate(args):
    """(common dir) for a command: from --repo or the current directory."""
    _, common = fm.resolve_repo(getattr(args, "repo", None))
    return common


# ---------------------------------------------------------------- pipeline

def resolve_prompt(path, pipe_dir):
    if os.path.isabs(path):
        return path if os.path.isfile(path) else None
    for base in (pipe_dir, HERE):
        p = os.path.join(base, path)
        if os.path.isfile(p):
            return os.path.realpath(p)
    return None


def parse_sets(sets):
    """['stage.key=value', ...] -> [(stage, key, typed value)]; raises WorkboyError on a bad item."""
    out = []
    for item in sets or []:
        pm = re.match(r"^(%s)=(.*)$" % "|".join(PIPELINE_SET_KEYS), item)
        if pm:
            word = pm.group(2).strip().lower()
            if word not in ("true", "false"):
                raise fm.WorkboyError(f"bad --set '{item}': {pm.group(1)} must be true or false")
            out.append((None, pm.group(1), word == "true"))
            continue
        m = re.match(r"^([A-Za-z0-9_-]+)\.([a-z_]+)=(.*)$", item)
        if not m or m.group(2) not in SET_KEYS:
            raise fm.WorkboyError(f"bad --set '{item}': use <stage>.<key>=<value> with key one of {', '.join(sorted(SET_KEYS))}")
        typ = SET_KEYS[m.group(2)]
        if typ is bool:
            word = m.group(3).strip().lower()
            if word not in ("true", "false"):
                raise fm.WorkboyError(f"bad --set '{item}': {m.group(2)} must be true or false")
            out.append((m.group(1), m.group(2), word == "true"))
            continue
        try:
            val = typ(m.group(3))
        except ValueError:
            raise fm.WorkboyError(f"bad --set '{item}': {m.group(2)} must be a {typ.__name__}")
        if typ is float and m.group(2) == "timeout_s":
            val = float(val)
        out.append((m.group(1), m.group(2), val))
    return out


def load_pipeline(path, sets=None, repo_dir=None):
    """Parse and validate a pipeline file. `sets` are --set overrides; `repo_dir` is where stage skills are looked up
    before the worktree exists. Returns the normalised dict; raises WorkboyError listing every problem."""
    if not os.path.isfile(path):
        raise fm.WorkboyError(f"pipeline file {path} not found")
    try:
        with open(path, "rb") as f:
            raw = tomllib.load(f)
    except tomllib.TOMLDecodeError as e:
        raise fm.WorkboyError(f"pipeline {path} is not valid TOML: {e}")
    pipe_dir = os.path.dirname(os.path.realpath(path))
    errs = []
    for k in raw:
        if k not in TOP_KEYS:
            errs.append(f"unknown top-level key '{k}'")
    stages = raw.get("stage")
    if not isinstance(stages, list) or not stages:
        raise fm.WorkboyError(f"pipeline {path}: needs at least one [[stage]]")
    for sid_, key, val in parse_sets(sets):
        if sid_ is None:
            raw[key] = val
            continue
        hit = [s for s in stages if isinstance(s, dict) and s.get("id") == sid_]
        if not hit:
            errs.append(f"--set names stage '{sid_}' which is not in the pipeline")
        else:
            hit[0][key] = val
    ids = [s.get("id") for s in stages if isinstance(s, dict)]
    out = []
    for i, s in enumerate(stages):
        if not isinstance(s, dict):
            errs.append(f"stage #{i + 1} is not a table")
            continue
        sid = s.get("id")
        tag = f"stage '{sid}'" if sid else f"stage #{i + 1}"
        if not isinstance(sid, str) or not STAGE_ID_RE.match(sid):
            errs.append(f"{tag}: id must be lower-case letters, digits, - or _")
        elif ids.count(sid) > 1:
            errs.append(f"{tag}: duplicate id")
        kind = s.get("kind")
        if kind not in KINDS:
            errs.append(f"{tag}: unknown kind {kind!r} (use {', '.join(KINDS)})")
            continue
        for k in s:
            if k not in ALLOWED_KEYS["all"] | ALLOWED_KEYS[kind]:
                errs.append(f"{tag}: unknown key '{k}' for kind {kind}")
        st = dict(s)
        st.setdefault("max_visits", 1)
        st.setdefault("on", {})
        if not isinstance(st["max_visits"], int) or isinstance(st["max_visits"], bool) or st["max_visits"] < 1:
            errs.append(f"{tag}: max_visits must be a whole number of at least 1")
        if not isinstance(st["on"], dict) or not all(isinstance(v, str) for v in st["on"].values()):
            errs.append(f"{tag}: 'on' must map a verdict to a stage id")
        else:
            for verdict, target in st["on"].items():
                if target != "done" and target not in ids:
                    errs.append(f"{tag}: on.{verdict} points at unknown stage '{target}'")
        if kind == "publish":
            if st.get("mode", "push") not in PUBLISH_MODES:
                errs.append(f"{tag}: mode must be one of {', '.join(PUBLISH_MODES)}")
            if "push" in st and not isinstance(st["push"], bool):
                errs.append(f"{tag}: push must be true or false")
            if "push" in st and st.get("mode", "push") != "land":
                errs.append(f"{tag}: push only applies to mode = \"land\"")
            if st.get("mode") == "land" and "timeout_s" not in st:
                st["timeout_s"] = LAND_TIMEOUT   # the repo's hooks run during the commit
        if kind in ("agent", "shell"):
            st.setdefault("timeout_s", None)   # none: watched for stalls instead
        if st.get("timeout_s") is not None or kind in DEFAULT_TIMEOUT:
            if st.get("timeout_s") is None:
                st["timeout_s"] = DEFAULT_TIMEOUT[kind]
            if not isinstance(st["timeout_s"], (int, float)) or isinstance(st["timeout_s"], bool) or st["timeout_s"] <= 0:
                errs.append(f"{tag}: timeout_s must be a positive number")
        if kind == "agent":
            ad = st.get("adapter")
            if not isinstance(ad, str) or not adapters.known(ad):
                errs.append(f"{tag}: unknown adapter {ad!r}")
            elif not adapters.available(ad):
                errs.append(f"{tag}: adapter '{ad}' is not built yet")
            if not st.get("category") and not st.get("model"):
                errs.append(f"{tag}: needs a category or a model")
            prompt = st.get("prompt")
            if not isinstance(prompt, str):
                errs.append(f"{tag}: needs a prompt template file")
            else:
                found = resolve_prompt(prompt, pipe_dir)
                if not found:
                    errs.append(f"{tag}: prompt file '{prompt}' not found")
                else:
                    st["prompt"] = found
            for key in ("context", "skills", "outputs"):
                st.setdefault(key, [])
                if not isinstance(st[key], list) or not all(isinstance(x, str) for x in st[key]):
                    errs.append(f"{tag}: {key} must be a list of strings")
            if "split" in st and not isinstance(st["split"], bool):
                errs.append(f"{tag}: split must be true or false")
            ev = st.get("evidence_for")
            if ev is not None and ev not in ids:
                errs.append(f"{tag}: evidence_for names unknown stage '{ev}'")
            st.setdefault("budget_usd", None)
            if st["budget_usd"] is not None and (not isinstance(st["budget_usd"], (int, float)) or st["budget_usd"] <= 0):
                errs.append(f"{tag}: budget_usd must be a positive number")
            if ad == "claude":
                problem = claude_adapter.model_problem(st)
                if problem:
                    errs.append(f"{tag}: {problem}")
                home = os.path.expanduser("~")
                for msg in claude_adapter.skill_problems(st["skills"], repo_dir or "", home):
                    errs.append(f"{tag}: {msg}")
        elif kind == "shell":
            if not isinstance(st.get("cmd"), str) or not st["cmd"].strip():
                errs.append(f"{tag}: needs a cmd")
            st.setdefault("tests", False)
            st.setdefault("report", None)
            if not isinstance(st["tests"], bool):
                errs.append(f"{tag}: tests must be true or false")
            st.setdefault("host", False)
            if not isinstance(st["host"], bool):
                errs.append(f"{tag}: host must be true or false")
        out.append(st)
    if "cleanup" in raw and not isinstance(raw["cleanup"], bool):
        errs.append("cleanup must be true or false")
    if raw.get("budget_usd") is not None and (not isinstance(raw["budget_usd"], (int, float)) or raw["budget_usd"] <= 0):
        errs.append("budget_usd must be a positive number")
    if "slim_start" in raw and not isinstance(raw["slim_start"], bool):
        errs.append("slim_start must be true or false")
    if raw.get("manager_fallback", "owner") not in ("owner", "judgement"):
        errs.append("manager_fallback must be 'owner' or 'judgement'")
    if raw.get("manager_model") is not None and raw["manager_model"] not in claude_adapter.MODEL_NAMES:
        errs.append(f"manager_model must be one of {', '.join(claude_adapter.MODEL_NAMES)}")
    if errs:
        raise fm.WorkboyError(f"pipeline {path} is not valid:\n  - " + "\n  - ".join(errs))
    return {"name": raw.get("name", os.path.basename(path)), "cleanup": bool(raw.get("cleanup", False)), "stages": out,
            "budget_usd": raw.get("budget_usd"), "manager_model": raw.get("manager_model"),
            "manager_fallback": raw.get("manager_fallback", "owner"), "slim_start": bool(raw.get("slim_start", True))}


def stage_of(st, sid):
    for s in st["pipeline"]["stages"]:
        if s["id"] == sid:
            return s
    raise fm.WorkboyError(f"stage '{sid}' not in the pipeline")


def next_in_file(st, sid):
    ids = [s["id"] for s in st["pipeline"]["stages"]]
    i = ids.index(sid)
    return ids[i + 1] if i + 1 < len(ids) else "done"


# ---------------------------------------------------------------- git helpers

def head_of(wt):
    p = fm.git(wt, "rev-parse", "HEAD", check=False)
    return p.stdout.strip() if p.returncode == 0 else ""


def commit_changes(st, wt, stage, visit, part=None):
    """Commit whatever the worker changed. No trailers, no hooks. Skips when nothing changed. `part` names the package
    (or the lead check) of a split stage."""
    fm.git(wt, "add", "-A")
    if not fm.git(wt, "status", "--porcelain").stdout.strip():
        return
    env = dict(os.environ)
    if not fm.git(wt, "config", "user.email", check=False).stdout.strip():
        env.update(GIT_AUTHOR_NAME="workboy", GIT_AUTHOR_EMAIL="workboy@localhost",
                   GIT_COMMITTER_NAME="workboy", GIT_COMMITTER_EMAIL="workboy@localhost")
    msg = f"wip({st['slug']}): {stage} round {visit}" + (f" {part}" if part else "")
    fm.run(["git", "-C", wt, "commit", "-q", "--no-verify", "-m", msg], env=env)
    activity.log(st, "git", f"commit: {msg}", message=msg, head=head_of(wt), stage=stage, visit=visit, package=part)


# ---------------------------------------------------------------- prompt rendering

def last_entry(st, sid):
    for h in reversed(st["history"]):
        if h["stage"] == sid:
            return h
    return None


def expand(text, st, extra=None, skip=None):
    """Fill in the placeholders. `skip` = (stage, visit) whose history entries {latest:}, {before:} and {after:} ignore:
    a split stage's later steps must see what its lead saw, not the visit's own plan and package entries."""
    rd = rdir(st["common"], st["slug"])
    rec = fm.load_run(st["common"], st["slug"])
    vals = {"run": rd, "worktree": rec["path"], "slug": st["slug"], "spec": os.path.join(rd, "artifacts", "spec"),
            "reports": os.path.join(rd, "artifacts", "reports"), "decisions": os.path.join(rd, "artifacts", "decisions.md"),
            "base": st["base_head"], "head": head_of(rec["path"])}
    vals["diff_range"] = f"{vals['base']}..{vals['head']}"
    vals.update(st.get("vars") or {})
    vals.update(extra or {})
    for k, v in vals.items():
        text = text.replace("{" + k + "}", str(v))

    def last(sid):
        for h in reversed(st["history"]):
            if h["stage"] == sid and (h["stage"], h["visit"]) != skip:
                return h
        return None

    def ba(m):
        h = last(m.group(2))
        return (h or {}).get("head_" + m.group(1), "") or ""

    text = re.sub(r"\{(before|after):([A-Za-z0-9_-]+)\}", ba, text)

    def latest(m):
        # the newest report of a stage; visit 0 (a path that does not exist) when it has not run yet
        h = last(m.group(1))
        return os.path.join(vals["reports"], f"{m.group(1)}-{(h or {}).get('visit', 0)}.md")

    return re.sub(r"\{latest:([A-Za-z0-9_-]+)\}", latest, text)


# ---------------------------------------------------------------- the step process

def parse_report(path, planned=False):
    """(status, verdict-or-None, body) from a report file, or None when missing or malformed. `planned` also accepts
    `STATUS: PLANNED` (only the lead of a split stage may write it)."""
    try:
        with open(path) as f:
            lines = f.read().split("\n")
    except OSError:
        return None
    statuses = "DONE|BLOCKED|QUESTION" + ("|PLANNED" if planned else "")
    m = re.match(r"^STATUS:\s*(%s)\s*$" % statuses, lines[0] if lines else "")
    if not m:
        return None
    verdict = None
    for line in lines[1:5]:
        if line.startswith("VERDICT:"):
            v = re.match(r"^VERDICT:\s*(PASS|FINDINGS)\s*$", line)
            if not v:
                return None
            verdict = v.group(1)
            break
    return m.group(1), verdict, "\n".join(lines[1:]).strip()


def step_main(spec_path):
    """Entry of a detached step process: run the stage, then write result.json (atomically)."""
    spec = read_json(spec_path)
    stage = spec["stage"]
    sdir = spec["step_dir"]
    activity.bind(spec.get("run_dir"))
    step_id = os.path.basename(sdir.rstrip("/"))
    title = f"{activity.step_title(stage.get('id'))}, visit {spec.get('visit')}" + (
        f", part {spec['package']}" if spec.get("package") else "")
    t_start = time.time()
    with activity.in_step(step_id):
        activity.step_start(None, step_id, title, stage=stage.get("id"), visit=spec.get("visit"),
                            attempt=spec.get("attempt"), package=spec.get("package"), kind_of_stage=stage.get("kind"))
    try:
        with containers.exit_on_signals():
            try:
                if stage["kind"] == "agent":
                    res = adapters.get(stage["adapter"]).run(spec)
                elif stage["kind"] == "shell":
                    res = run_shell(spec)
                else:
                    res = run_publish(spec)
            except Exception as e:  # the stage failed in a way it did not report; the log has the traceback
                traceback.print_exc()
                res = {"exit_code": 1, "text": f"step error: {e}", "cost": 0.0, "session_id": None, "model": None,
                       "limit_reset": None}
            res["ended"] = now()
            write_json(os.path.join(sdir, "result.json"), res)
            activity.log(None, "step", f"step process ended: {stage['id']} visit {spec.get('visit')} exit {res.get('exit_code')}",
                         stage=stage["id"], visit=spec.get("visit"), exit_code=res.get("exit_code"), cost=res.get("cost"),
                         session_id=res.get("session_id"), model=res.get("model"), result_text=res.get("text"))
            with activity.in_step(step_id):
                activity.step_end(None, step_id, title, "waiting for usage limit" if res.get("limit_reset") else (
                    "done" if res.get("exit_code") == 0 else "failed"), seconds=time.time() - t_start, cost=res.get("cost"),
                    model=res.get("model"), result_text=res.get("text"), exit_code=res.get("exit_code"))
    finally:
        # normally the loop is alive and stops the containers when it ends; a step that outlives its loop does it
        if spec.get("common") and spec.get("slug") and not loop_alive(spec["common"], spec["slug"]):
            containers.stop_run(spec["common"], spec["slug"], "the step process ended and the run's loop is not running")
    return 0


def run_shell(spec):
    import subprocess
    st = spec["stage"]
    profile = fm.load_profile(spec["profile"])
    rec = fm.load_run(spec["common"], spec["slug"])
    cmd = spec.get("cmd") or st["cmd"]
    import collections
    argv = ["sh", "-c", cmd] if st.get("host") else profile.shell_argv(fm, rec, cmd)
    # the output goes to the step's log line by line as it comes (a growing log is how the loop sees the step is alive)
    t0 = time.time()
    p = subprocess.Popen(argv, cwd=spec["worktree"], text=True, errors="replace", stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT)
    last = collections.deque(maxlen=REPORT_TAIL_LINES * 4)
    for line in p.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
        last.append(line)
    rc = p.wait()
    tail = "\n".join("".join(last).rstrip().split("\n")[-REPORT_TAIL_LINES:])
    activity.log_cmd(None, argv, spec["worktree"], rc, time.time() - t0, out="".join(last), kind="cmd",
                     stage=st.get("id"), text=f"shell stage: {cmd[:120]} -> exit {rc}")
    if spec.get("shell_report"):
        os.makedirs(os.path.dirname(spec["shell_report"]), exist_ok=True)
        with open(spec["shell_report"], "w") as f:
            f.write(f"exit code {rc}\n\n{tail}\n")
    return {"exit_code": rc, "text": tail, "cost": 0.0, "session_id": None, "model": None, "limit_reset": None}


def run_publish(spec):
    import subprocess
    land = spec.get("land")
    if land:
        ok, text = landing.land(spec["worktree"], land["main_dir"], spec["slug"], land["base"], spec["run_dir"],
                                land["trailers"], land["push"])
        print(text)
        activity.log(None, "git", f"land {'done' if ok else 'failed'}: {spec['slug']} onto {land['main_dir']}"
                     + ("" if land["push"] else " (no push)"), ok=ok, output=text, push=land["push"])
        return {"exit_code": 0 if ok else 1, "text": text, "cost": 0.0, "session_id": None, "model": None, "limit_reset": None}
    t0 = time.time()
    p = subprocess.run(["git", "-C", spec["worktree"], "push", "-u", "origin", spec["branch"]], text=True,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    print(p.stdout)
    activity.log_cmd(None, ["git", "-C", spec["worktree"], "push", "-u", "origin", spec["branch"]], spec["worktree"],
                     p.returncode, time.time() - t0, out=p.stdout, kind="git", text=f"push {spec['branch']} -> exit {p.returncode}")
    return {"exit_code": p.returncode, "text": p.stdout.strip()[-2000:], "cost": 0.0, "session_id": None, "model": None, "limit_reset": None}


# ---------------------------------------------------------------- rules context and evidence

def changed_so_far(st, wt):
    """(changed, added) repo-relative paths of {base}..{head}."""
    rng = f"{st['base_head']}..{head_of(wt) or 'HEAD'}"
    changed = fm.git(wt, "diff", "--name-only", rng, check=False).stdout.split("\n")
    added = fm.git(wt, "diff", "--name-only", "--diff-filter=A", rng, check=False).stdout.split("\n")
    return [c for c in changed if c], [a for a in added if a]


def rule_matches(st, wt):
    """The repo's rule files for this run (rulemap.rules_for): the files changed so far plus the run's scope (the
    paths a queue ticket names as its work). None when the repo has no rule list."""
    rl = rulemap.load(wt)
    if rl is None:
        return None
    changed, added = changed_so_far(st, wt)
    return rulemap.rules_for(wt, paths=changed, added=added, scope=st.get("scope") or [],
                             read=rulemap.file_reader(wt), rule_list=rl)


def rules_context(st, profile, wt, matches=False):
    """Absolute paths of the rule files that match the files changed in {base}..{head}: from the repo's rule list
    (rule_matches; pass `matches` when already computed), else the profile hook `rule_files`."""
    if matches is False:
        matches = rule_matches(st, wt)
    if matches is not None:
        out = []
        for m in matches:
            p = os.path.join(wt, m["file"])
            if os.path.isfile(p):
                out.append(p)
            else:
                event(st, f"context @rules: {m['file']} does not exist in the worktree; skipped")
        return out
    hook = getattr(profile, "rule_files", None)
    if not hook:
        event(st, "context @rules: the profile has no rule_files; skipped")
        return []
    out = []
    for r in hook(*changed_so_far(st, wt)):
        p = os.path.join(wt, r)
        if os.path.isfile(p):
            out.append(p)
        else:
            event(st, f"context @rules: {r} does not exist in the worktree; skipped")
    return out


def short_model(model):
    for n in claude_adapter.MODEL_NAMES:
        if n in str(model or ""):
            return n
    return model


def record_evidence(st, stage, verdict):
    """Tell `offload` how the model of the reviewed stage did (good on PASS, partial on FINDINGS). Never raises."""
    import subprocess
    if st.get("no_evidence"):
        return
    try:
        target = stage_of(st, stage["evidence_for"])
        h = last_entry(st, target["id"])
        model = short_model((h or {}).get("model"))
        cat = stage_category(st, target)
        if not model or not cat:
            event(st, f"evidence for '{target['id']}' skipped: no model or category recorded")
            return
        cmd = [os.environ.get("WORKBOY_OFFLOAD_BIN") or "offload", "evidence", "add", "--model", str(model), "--category", cat,
               "--source", "review", "--result", "good" if verdict == "PASS" else "partial",
               "--note", f"workboy {st['slug']}: {verdict}"]
        p = subprocess.run(cmd, text=True, capture_output=True, timeout=30)
        if p.returncode != 0:
            event(st, f"evidence command failed ({p.returncode}): {(p.stderr or p.stdout).strip()[-200:]}")
        else:
            event(st, f"evidence recorded for '{target['id']}' ({model}, {cat}): {verdict}")
    except Exception as e:
        event(st, f"evidence command failed: {e}")


# ---------------------------------------------------------------- split stages
#
# A stage with `split = true` runs in up to three parts inside one visit:
#   1. the lead plan: the normal first step of the visit, with prompts/common/split-lead.md appended. The lead either
#      does the work itself (its report routes the stage as usual) or writes a plan file and `STATUS: PLANNED`;
#   2. the packages of the plan, one fresh agent each, one at a time, in an order that respects `after`;
#   3. the lead check (part INTEGRATE): a fresh step that checks the pieces fit and writes the stage's own report, which
#      routes the stage like any other.
# The plan's progress is st["plans"]["<stage>-<visit>"]. Every per-step key (stalls, died, escalated, progress, answers,
# nudges, manager_calls, continue) is "<stage>-<visit>" for the lead plan and "<stage>-<visit>-<part>" for the others.

INTEGRATE = "integrate"                  # the part name of the lead check; never a package id
RESERVED_PACKAGE_IDS = (INTEGRATE, "plan")   # "plan": the lead's PLANNED report is kept as <stage>-<visit>-plan.md
MAX_PACKAGES = 12
PACKAGE_MODELS = ("haiku", "sonnet", "opus")   # weakest first
DEFAULT_PACKAGE_MODEL = "sonnet"
PACKAGE_REPORT_LINES = 60                # how much of a finished package's report later steps see inline
PLAN_KEYS = {"id", "goal", "ledger", "files", "after", "tests", "model", "budget_usd"}


class PlanError(Exception):
    pass


def step_key(sid, visit, part=None):
    """The key of a step in the per-visit dicts of the state: "<stage>-<visit>", plus "-<part>" for a package or the
    lead check of a split stage."""
    return f"{sid}-{visit}" + (f"-{part}" if part else "")


def step_dir(rd, sid, visit, part=None):
    return os.path.join(rd, "steps", step_key(sid, visit, part))


def report_file(rd, sid, visit, part=None):
    """The report a step writes. The lead check writes the stage's own report."""
    return os.path.join(rd, "artifacts", "reports", step_key(sid, visit, None if part == INTEGRATE else part) + ".md")


def plan_file(rd, sid, visit):
    return os.path.join(rd, "artifacts", "plans", f"{sid}-{visit}.json")


def plan_of(st, sid, visit):
    return (st.get("plans") or {}).get(step_key(sid, visit))


def current_part(st, sid, visit):
    """Which part of the visit runs next: None (the lead plan, or any stage that is not split), a package id, or
    INTEGRATE (the lead check)."""
    rec = plan_of(st, sid, visit)
    if not rec:
        return None
    return rec["current"] if rec["phase"] == "package" else INTEGRATE


def is_package(part):
    return bool(part) and part != INTEGRATE


def part_label(sid, visit, part=None):
    if part == INTEGRATE:
        return f"stage '{sid}' visit {visit} (lead check)"
    return f"stage '{sid}' visit {visit}" + (f" package '{part}'" if part else "")


def _str_list(v):
    return isinstance(v, list) and all(isinstance(x, str) and x.strip() for x in v)


def validate_plan(data):
    """(packages, order, why, ignored keys) from a lead's plan; raises PlanError naming every problem found. `order` is
    the run order: each time the first package in plan order whose `after` packages are all finished."""
    if not isinstance(data, dict):
        raise PlanError("the plan is not a JSON object")
    if data.get("split") is not True:
        raise PlanError('a plan reported with STATUS: PLANNED must say "split": true')
    pk = data.get("packages")
    if not isinstance(pk, list) or not pk:
        raise PlanError("the plan has no packages")
    if len(pk) > MAX_PACKAGES:
        raise PlanError(f"the plan has {len(pk)} packages; at most {MAX_PACKAGES} are allowed")
    errs, out, ids, ignored = [], [], [], set()
    for i, p in enumerate(pk):
        tag = f"package #{i + 1}"
        if not isinstance(p, dict):
            errs.append(f"{tag} is not an object")
            continue
        pid = p.get("id")
        if not isinstance(pid, str) or not STAGE_ID_RE.match(pid) or len(pid) > 40:
            errs.append(f"{tag}: id {pid!r} must be lower-case letters, digits, - or _ (at most 40)")
            continue
        tag = f"package '{pid}'"
        if pid in RESERVED_PACKAGE_IDS:
            errs.append(f"{tag}: the id is reserved; pick another")
        if pid in ids:
            errs.append(f"{tag}: duplicate id")
        ids.append(pid)
        ignored |= set(p) - PLAN_KEYS
        if not isinstance(p.get("goal"), str) or not p["goal"].strip():
            errs.append(f"{tag}: needs a goal")
        for key in ("ledger", "files", "after"):
            if key in p and not _str_list(p[key]):
                errs.append(f"{tag}: {key} must be a list of strings")
        if p.get("tests") is not None and (not isinstance(p["tests"], str) or not p["tests"].strip()):
            errs.append(f"{tag}: tests must be a test scope (text) or left out")
        if p.get("model") is not None and p["model"] not in PACKAGE_MODELS:
            errs.append(f"{tag}: model {p['model']!r} is not one of {', '.join(PACKAGE_MODELS)}")
        b = p.get("budget_usd")
        if b is not None and (not isinstance(b, (int, float)) or isinstance(b, bool) or b <= 0):
            errs.append(f"{tag}: budget_usd must be a positive number")
        out.append({"id": pid, "goal": p.get("goal"), "ledger": p.get("ledger") if _str_list(p.get("ledger")) else [],
                    "files": p.get("files") if _str_list(p.get("files")) else [],
                    "after": p.get("after") if _str_list(p.get("after")) else [],
                    "tests": p.get("tests"), "model": p.get("model"), "budget_usd": b})
    for p in out:
        for a in p["after"]:
            if a == p["id"]:
                errs.append(f"package '{p['id']}': lists itself in after")
            elif a not in ids:
                errs.append(f"package '{p['id']}': after names unknown package '{a}'")
    if errs:
        raise PlanError("; ".join(errs))
    order, done, left = [], set(), list(out)
    while left:
        ready = next((p for p in left if set(p["after"]) <= done), None)
        if ready is None:
            raise PlanError("the after lists form a cycle among: " + ", ".join(p["id"] for p in left))
        order.append(ready["id"])
        done.add(ready["id"])
        left.remove(ready)
    return out, order, str(data.get("why") or "").strip(), sorted(ignored)


def load_plan(path):
    if not os.path.isfile(path):
        raise PlanError(f"no plan file was written at {path}")
    try:
        data = read_json(path)
    except (ValueError, OSError) as e:
        raise PlanError(f"the plan file is not valid JSON: {e}")
    return validate_plan(data)


def model_rank(model):
    n = short_model(model)
    return PACKAGE_MODELS.index(n) if n in PACKAGE_MODELS else None


def stage_ceiling(st, stage):
    """The strongest model a package of this stage may use: the stage's `escalate` model, else its own model."""
    if stage.get("escalate"):
        return stage["escalate"]
    try:
        return claude_adapter.resolve_model({"model": stage.get("model"), "category": stage_category(st, stage)})[0]
    except (OSError, ValueError):
        return None


def package_model(st, stage, pkg):
    """The package's model (sonnet when it names none), lowered to the stage's ceiling when it is stronger."""
    want = pkg.get("model") or DEFAULT_PACKAGE_MODEL
    ceil = stage_ceiling(st, stage)
    rc = model_rank(ceil)
    if rc is not None and model_rank(want) > rc:
        return ceil
    return want


def package_of(st, sid, visit, part):
    rec = plan_of(st, sid, visit) or {}
    return next((p for p in rec.get("packages", []) if p["id"] == part), None)


def package_escalation(st, stage, visit, part):
    """The model a failed package gets for its one more attempt: the stage's ceiling when it is stronger than the
    model the package ran on, else None (the package parks)."""
    pkg = package_of(st, stage["id"], visit, part)
    if not pkg:
        return None
    ceil = stage_ceiling(st, stage)
    rc, rp = model_rank(ceil), model_rank(package_model(st, stage, pkg))
    return ceil if rc is not None and rp is not None and rc > rp else None


def common_prompt(name):
    with open(os.path.join(HERE, "prompts", "common", name)) as f:
        return f.read()


def plan_section(rec):
    body = json.dumps({"why": rec.get("why", ""), "packages": rec["packages"]}, indent=1)
    done = ", ".join(rec["done"]) or "none yet"
    return (f"## The plan\n\nFile: {rec['file']}\nRun order: {', '.join(rec['order'])}\nFinished: {done}\n\n"
            f"```json\n{body}\n```")


def package_section(pkg):
    lines = [f"## Your package: {pkg['id']}", "", f"- Goal: {pkg['goal']}",
             f"- Ledger rows: {', '.join(pkg['ledger']) or 'none named'}",
             f"- Files it owns: {', '.join(pkg['files']) or 'none named'}"]
    if pkg["after"]:
        lines.append(f"- Runs after (already finished): {', '.join(pkg['after'])}")
    if pkg.get("tests"):
        lines.append(f"- Tests: before you report DONE, run this scope with the run's `test` tool and make it pass: "
                     f"`{pkg['tests']}`")
    else:
        lines.append("- Tests: no test scope for this package.")
    return "\n".join(lines)


def package_reports(rd, sid, visit, ids):
    """The reports of finished packages: the path and the first PACKAGE_REPORT_LINES lines of each."""
    if not ids:
        return "## Reports of the packages already finished\n\nNone yet: yours is the first."
    parts = ["## Reports of the packages already finished"]
    for pid in ids:
        p = report_file(rd, sid, visit, pid)
        try:
            with open(p) as f:
                lines = f.read().rstrip().split("\n")
        except OSError:
            parts.append(f"### {pid}\n(no report file at {p})")
            continue
        more = len(lines) - PACKAGE_REPORT_LINES
        text = "\n".join(lines[:PACKAGE_REPORT_LINES])
        parts.append(f"### {pid}\nFile: {p}\n```\n{text}\n```" + (f"\n({more} more lines: read the file)" if more > 0 else ""))
    return "\n\n".join(parts)


def split_prompt(st, stage, visit, part, stage_text, extra):
    """(prompt text, extra spec keys) for a step of a split stage. `stage_text` is the stage's own prompt, expanded."""
    sid = stage["id"]
    rd = rdir(st["common"], st["slug"])
    if part is None:
        real = plan_file(rd, sid, visit)
        if os.path.exists(real):
            os.remove(real)
        # the run folder is inside .git, which Claude Code will not let a worker write: the lead writes the plan in the
        # step's outbox (like its report) and the adapter copies it into place
        staged = os.path.join(tooling.outbox_root(), st["slug"], step_key(sid, visit), "plan.json")
        lead = expand(common_prompt("split-lead.md"), st, dict(extra, plan_file=staged, max_packages=str(MAX_PACKAGES)),
                      (sid, visit))
        return stage_text.rstrip() + "\n\n" + lead.rstrip() + "\n", {"copy_back": [[staged, real]], "planned_ok": True}
    rec = plan_of(st, sid, visit)
    head = common_prompt("split-integrate.md" if part == INTEGRATE else "split-package.md")
    parts = [expand(head, st, dict(extra, package=part), (sid, visit)).rstrip(),
             "## The stage's instructions\n\n" + stage_text.rstrip(), plan_section(rec)]
    if part == INTEGRATE:
        parts.append(package_reports(rd, sid, visit, rec["order"]))
    else:
        parts.append(package_section(package_of(st, sid, visit, part)))
        parts.append(package_reports(rd, sid, visit, rec["done"]))
    return "\n\n".join(parts) + "\n", {}


def accept_plan(st, stage, step, res, after):
    """The lead reported PLANNED: check its plan, then start the packages (or park when the plan is refused)."""
    sid, visit = step["stage"], step["visit"]
    rd = rdir(st["common"], st["slug"])
    pf = plan_file(rd, sid, visit)
    try:
        packages, order, why, ignored = load_plan(pf)
    except PlanError as e:
        h = history_entry(st, step, "BAD_PLAN", res, after)
        h["note"] = str(e)
        st["rerun"] = True
        park(st, f"stage '{sid}' visit {visit}: the lead reported PLANNED but its plan was refused: {e} (plan file: {pf}). "
                 f"'workboy run resume' runs the lead again", "plan")
        return
    history_entry(st, step, "PLANNED", res, after)
    rp = report_file(rd, sid, visit)
    if os.path.isfile(rp):
        shutil.copyfile(rp, report_file(rd, sid, visit, "plan"))   # the stage report is rewritten by the lead check
    st.setdefault("plans", {})[step_key(sid, visit)] = {
        "stage": sid, "visit": visit, "phase": "package", "why": why, "file": pf, "packages": packages,
        "order": order, "done": [], "current": order[0], "created": now()}
    st["rerun"] = True   # the same visit goes on with the packages
    if ignored:
        event(st, f"{sid} visit {visit}: the plan's unknown keys were ignored: {', '.join(ignored)}")
    event(st, f"{sid} visit {visit}: the lead split the stage into {len(order)} packages: {', '.join(order)}")


def finish_package(st, sid, visit, part):
    rec = plan_of(st, sid, visit)
    if part not in rec["done"]:
        rec["done"].append(part)
    left = [p for p in rec["order"] if p not in rec["done"]]
    n = len(rec["order"])
    if left:
        rec["current"] = left[0]
        event(st, f"{sid} visit {visit}: package '{part}' done ({len(rec['done'])}/{n}); next '{left[0]}'")
    else:
        rec["phase"], rec["current"] = INTEGRATE, None
        event(st, f"{sid} visit {visit}: package '{part}' done; all {n} packages finished, the lead checks them")
    st["rerun"] = True


def split_progress(st):
    """Where the current stage's split stands, or None: {"stage", "visit", "phase", "done", "total", "current", "text"}."""
    sid, visit = st.get("stage"), st.get("visit")
    if not sid or st.get("status") == "done":
        return None
    try:
        stage = stage_of(st, sid)
    except fm.WorkboyError:
        return None
    if not stage.get("split"):
        return None
    rec = plan_of(st, sid, visit)
    if not rec:
        ent = st.get("entered") or {}
        if (ent.get("stage"), ent.get("visit")) != (sid, visit):
            return None
        return {"stage": sid, "visit": visit, "phase": "plan", "done": 0, "total": 0, "current": None,
                "text": f"{sid} visit {visit}: lead planning"}
    n = len(rec["order"])
    if rec["phase"] == "package":
        text = f"{sid} visit {visit}: package {len(rec['done']) + 1}/{n} {rec['current']}"
    else:
        text = f"{sid} visit {visit}: lead check ({n} packages done)"
    return {"stage": sid, "visit": visit, "phase": rec["phase"], "done": len(rec["done"]), "total": n,
            "current": rec.get("current"), "text": text}


# ---------------------------------------------------------------- the loop

PARK_KINDS = ("budget", "max_visits", "worktree", "check", "context", "no_route", "incomplete", "question", "died",
              "stalled", "stage_budget", "no_progress", "cleanup", "engine_error", "plan", "blocked", "usage_limit")


def park(st, reason, kind):
    """Park the run. `kind` (one of PARK_KINDS) tells `resume` what caused it, without reading the reason text."""
    step = st.get("step")
    if step:
        try:
            if step_alive(step):   # never leave a worker running that nothing watches any more
                kill_step(step)
                event(st, f"stopped the running step {step['stage']} (process {step['pid']}) because the run parked")
        except (KeyError, TypeError):
            pass
    st["status"] = "parked"
    st["park_reason"] = reason
    st["park_kind"] = kind
    st["step"] = None
    event(st, f"PARKED: {reason}")
    auto_report(st)


def finish(st):
    st["status"] = "done"
    st["stage"] = None
    st["entered"] = None
    event(st, "run done")
    auto_report(st)


def route(st, stage, verdict):
    target = stage["on"].get(verdict)
    if target is None and verdict in ("PASS", "DONE"):
        target = next_in_file(st, stage["id"])
    if target is None:
        park(st, f"stage '{stage['id']}' ended {verdict} and the pipeline has no 'on' rule for it", "no_route")
    elif target == "done":
        finish(st)
    else:
        st["stage"] = target
        st["entered"] = None   # the visit is over: the next launch of `target` starts a new one
        event(st, f"{stage['id']} -> {verdict} -> {target}")


WAIT_OWNER = {"wait": True}


def parse_manager_answer(body):
    """(answer, source) from a manager's report body, or None for `NO BASIS` or an answer without a source."""
    m = re.search(r"^ANSWER:\s*(.*?)(?=^SOURCE:|\Z)", body, re.M | re.S)
    src = re.search(r"^SOURCE:\s*(.+)\Z", body, re.M | re.S)
    if not m or not src:
        return None
    answer, source = m.group(1).strip(), src.group(1).strip()
    if not answer or not source:
        return None
    return answer, source


def manager_stage(st, stage):
    pipe = st["pipeline"]
    return {"id": "manager", "kind": "agent", "adapter": stage["adapter"], "category": "design-decision",
            "model": pipe.get("manager_model"), "skills": [], "tools": "readonly"}


def run_manager(st, stage, visit, qfile, n, part=None):
    """Run the read-only manager stage for a question. Returns (answer, source), or None for NO BASIS or a failure.
    It runs inside the loop (one short read-only call), recorded in the history like any step."""
    rd = rdir(st["common"], st["slug"])
    rec = fm.load_run(st["common"], st["slug"])
    sid = stage["id"]
    sdir = os.path.join(rd, "steps", f"manager-{step_key(sid, visit, part)}-{n}")
    os.makedirs(sdir, exist_ok=True)
    report = os.path.join(sdir, "report.md")
    with open(qfile) as f:
        question = f.read().strip()
    spec_dir = os.path.join(rd, "artifacts", "spec")
    decisions = os.path.join(rd, "artifacts", "decisions.md")
    with open(os.path.join(HERE, "prompts", "manager.md")) as f:
        text = f.read()
    for k, v in (("spec", spec_dir), ("decisions", decisions), ("worktree", rec["path"]), ("report", report),
                 ("question", question)):
        text = text.replace("{" + k + "}", v)
    pf = os.path.join(sdir, "prompt.md")
    with open(pf, "w") as f:
        f.write(text)
    mstage = manager_stage(st, stage)
    spec = {"slug": st["slug"], "common": st["common"], "profile": st["profile"], "stage": mstage, "visit": visit,
            "attempt": 0, "run_dir": rd, "step_dir": sdir, "worktree": rec["path"], "branch": rec["branch"],
            "answers_mode": "owner", "head_before": head_of(rec["path"]), "report_path": report, "answers": [],
            "role": "manager", "tools": "readonly", "prompt_file": pf, "context": [spec_dir, decisions],
            "category": "design-decision", "model": mstage["model"], "skills": [], "budget_usd": 1.0,
            "timeout_s": 900, "outputs": [], "slim_start": st["pipeline"].get("slim_start", True),
            "outbox": f"manager-{step_key(sid, visit, part)}-{n}"}
    write_json(os.path.join(sdir, "spec.json"), spec)
    step = {"stage": "manager", "visit": visit, "attempt": 0, "start": now(), "log": os.path.join(sdir, "log"),
            "head_before": spec["head_before"]}
    try:
        res = adapters.get(stage["adapter"]).run(spec)
    except Exception as e:
        traceback.print_exc()
        res = {"exit_code": 1, "cost": 0.0, "text": f"manager error: {e}"}
    if res.get("limit_reset"):   # the manager hit a usage limit: the question is asked again after the wait
        history_entry(st, step, "LIMIT", res, head_of(rec["path"]))
        return {"limit": res["limit_reset"]}
    parsed = parse_report(report)
    got = parse_manager_answer(parsed[2]) if parsed and parsed[0] == "DONE" else None
    history_entry(st, step, "ANSWERED" if got else "NO_BASIS", res, head_of(rec["path"]))
    return got


def judgement_text(st):
    return claude_adapter.JUDGEMENT_NUDGE.format(decisions=os.path.join(rdir(st["common"], st["slug"]), "artifacts", "decisions.md"))


def answer_question(st, stage, visit, qfile, part=None):
    """Answers modes `judgement` and `manager`. Returns {"answer", "who", "log", "source"} to resume the worker with,
    WAIT_OWNER to wait for the owner, or None to park. `part` is the package (or lead check) of a split stage."""
    mode = st["answers_mode"]
    key = step_key(stage["id"], visit, part)
    if mode == "manager":
        n = st.setdefault("manager_calls", {}).get(key, 0) + 1
        st["manager_calls"][key] = n
        got = run_manager(st, stage, visit, qfile, n, part) if n <= MANAGER_ROUNDS else None
        if isinstance(got, dict) and "limit" in got:
            st["manager_calls"][key] = n - 1   # a call cut off by a usage limit does not count as one of its rounds
            return got
        if got:
            answer, source = got
            event(st, f"manager answered {key} from {source[:80]}")
            return {"answer": f"{answer}\n\nSource: {source}", "who": "manager", "log": True, "source": source,
                    "plain": answer}
        if st["pipeline"].get("manager_fallback", "owner") == "owner":
            event(st, f"manager has no basis for {key}; falling back to the owner")
            return WAIT_OWNER
        mode = "judgement"
        event(st, f"manager has no basis for {key}; falling back to judgement")
    if mode == "judgement":
        nudges = st.setdefault("nudges", {})
        if nudges.get(key, 0) >= 1:
            return None
        nudges[key] = 1
        return {"answer": judgement_text(st), "who": "judgement", "log": False, "source": None}
    return None


def over_budget(st):
    cap = st["pipeline"].get("budget_usd")
    return cap is not None and spend(st) > cap


def launch(st):
    stage = stage_of(st, st["stage"])
    sid = stage["id"]
    if over_budget(st):
        if st.get("budget_waive"):
            st["budget_waive"] = False
        else:
            park(st, f"the run has spent ${spend(st):.2f}, over its budget of ${st['pipeline']['budget_usd']:.2f}; "
                     f"stage '{sid}' was not started. 'workboy run resume' lets one more step through", "budget")
            return
    if not st["rerun"]:
        n = st["visits"].get(sid, 0) + 1
        if n > stage["max_visits"]:
            park(st, f"stage '{sid}' would start visit {n} but max_visits is {stage['max_visits']}", "max_visits")
            return
        st["visits"][sid] = n
        st["visit"] = n
        st["entered"] = {"stage": sid, "visit": n}
    elif "entered" not in st:
        st["entered"] = {"stage": sid, "visit": st["visit"]}   # a state file from before `entered`: this visit is open
    st["rerun"] = False
    visit = st["visit"]
    rd = rdir(st["common"], st["slug"])
    rec = fm.load_run(st["common"], st["slug"])
    wt = rec["path"]
    if not os.path.isdir(wt):
        st["rerun"] = True
        park(st, f"worktree {wt} is missing", "worktree")
        return
    profile = fm.load_profile(st["profile"])

    if stage["kind"] == "gate":
        st["status"] = "waiting"
        st["waiting_for"] = {"kind": "approve", "text": f"approval of gate '{sid}': workboy run approve {st['slug']}",
                             "since": now()}
        st["rerun"] = True   # re-entering the gate (after stop/resume) must not count another visit
        event(st, f"waiting at gate '{sid}'")
        return
    # Docker or the container may have died since the loop started: start them again before every step
    try:
        for line in containers.ensure_up(st["common"], st["slug"]):
            event(st, line)
    except Exception as e:
        st["rerun"] = True
        park(st, f"could not start the run's containers before stage '{sid}': {e}", "check")
        return
    if stage["kind"] == "shell" and stage["tests"]:
        ok, text = profile.check(fm, rec)
        if not ok:
            st["rerun"] = True
            park(st, f"database check failed before stage '{sid}'; tests were not run:\n{text[-600:]}", "check")
            return

    # a split stage's visit runs its lead plan (part None), then its packages, then the lead check
    part = current_part(st, sid, visit) if stage["kind"] == "agent" else None
    key = step_key(sid, visit, part)
    pkg = package_of(st, sid, visit, part) if is_package(part) else None
    attempt = sum(1 for h in st["history"] if h["stage"] == sid and h["visit"] == visit and h.get("package") == part)
    sdir = step_dir(rd, sid, visit, part)
    os.makedirs(sdir, exist_ok=True)
    result = os.path.join(sdir, "result.json")
    if os.path.exists(result):
        os.remove(result)
    report = report_file(rd, sid, visit, part)
    spec = {"slug": st["slug"], "common": st["common"], "profile": st["profile"], "stage": stage, "visit": visit,
            "attempt": attempt, "run_dir": rd, "step_dir": sdir, "worktree": wt, "branch": rec["branch"],
            "answers_mode": st["answers_mode"], "head_before": head_of(wt), "report_path": report,
            "answers": st["answers"].get(key, []), "slim_start": st["pipeline"].get("slim_start", True)}
    if stage["kind"] == "agent":
        spec["worker_hooks"] = bool((fm.repo_config(rec["repo"]) or {}).get("worker_hooks"))
        if os.path.exists(report):
            os.remove(report)
        skip = (sid, visit) if stage.get("split") else None   # every step of a split visit sees what its lead saw
        ctx = []
        matches = rule_matches(st, wt)
        if matches:
            spec["rule_list"] = [{"file": m["file"], "reasons": m["reasons"]} for m in matches]
        for c in stage["context"]:
            if c == "@rules":
                for rp in rules_context(st, profile, wt, matches):
                    if rp not in ctx:
                        ctx.append(rp)
                continue
            optional = c.startswith("?")
            p = expand(c[1:] if optional else c, st, skip=skip)
            p = p if os.path.isabs(p) else os.path.join(wt, p)
            if optional and not os.path.exists(p):
                continue
            if not os.path.exists(p):
                st["rerun"] = True
                park(st, f"context file for stage '{sid}' is missing: {p}", "context")
                return
            ctx.append(p)
        answers = "\n\n".join(f"Question: {a['question']}\nAnswer: {a['answer']}" for a in spec["answers"])
        extra = {"report": report, "stage": sid, "visit": str(visit), "answers": answers}
        with open(stage["prompt"]) as f:
            prompt = expand(f.read(), st, extra, skip)
        if stage.get("split"):
            prompt, more = split_prompt(st, stage, visit, part, prompt, extra)
            spec.update(more)
        pf = os.path.join(sdir, "prompt.md")
        with open(pf, "w") as f:
            f.write(prompt)
        esc_model = st.get("escalated", {}).get(key)
        # after a stall (or a resume of a parked visit) the loop left a note: continue that Claude session, or start
        # fresh with the previous-attempt handoff when there is no session to continue
        cont = st.get("continue")
        if not cont or (cont.get("stage"), cont.get("visit"), cont.get("package")) != (sid, visit, part):
            cont = None
        handoff = os.path.join(sdir, "previous-attempt.md")
        resume = (cont or {}).get("session")
        if not resume and spec["answers"]:
            for h in reversed(st["history"]):
                if h["stage"] == sid and h["visit"] == visit and h.get("package") == part and h.get("session_id"):
                    resume = h["session_id"]
                    break
        spec.update({"tools": stage.get("tools") or claude_adapter.default_tools(sid), "role": "worker",
                     "resume_session": resume, "resume_note": cont["why"] if cont and cont.get("session") else None,
                     "resume_last_active": session_last_active(st, sdir, resume) if resume else None,
                     "escalation_file": handoff if esc_model or (cont and os.path.isfile(handoff)) else None})
        outputs = [] if pkg else stage["outputs"]   # a package is a piece: the stage's outputs are checked at its end
        spec.update({"prompt_file": pf, "context": ctx, "category": stage_category(st, stage),
                     "model": esc_model or (package_model(st, stage, pkg) if pkg else stage.get("model")),
                     "skills": stage["skills"],
                     "budget_usd": ((pkg or {}).get("budget_usd") or stage["budget_usd"]), "timeout_s": stage.get("timeout_s"),
                     "outputs": [(lambda p: p if os.path.isabs(p) else os.path.join(wt, p))(expand(o, st, skip=skip)) for o in outputs],
                     "package": part, "outbox": key})
    elif stage["kind"] == "publish" and stage.get("mode", "push") == "land":
        cfg = fm.repo_config(rec["repo"]) or {}
        spec["land"] = {"main_dir": rec["repo"], "base": st["base_head"], "trailers": cfg.get("commit_trailers", []),
                        "push": stage["push"] if "push" in stage else cfg.get("land_push", True)}
    elif stage["kind"] == "shell":
        spec["cmd"] = expand(stage["cmd"], st)
    if stage["kind"] == "shell" and stage["report"]:
        p = expand(stage["report"], st)
        spec["shell_report"] = p if os.path.isabs(p) else os.path.join(rd, "artifacts", "reports", p)
    spec_path = os.path.join(sdir, "spec.json")
    write_json(spec_path, spec)
    log = os.path.join(sdir, "log")
    try:
        log_start = os.path.getsize(log)   # the log of a visit is shared by its attempts: meter only this one
    except OSError:
        log_start = 0
    extra_env = st.get("env") or {}
    # the step process writes its activity rows with this step id (activity.py), so the dashboard can fold them together
    pid = spawn([sys.executable, os.path.join(HERE, "workboy.py"), "_step", spec_path], wt, log,
                env=dict(os.environ, **extra_env, **{activity.STEP_ENV: step_key(sid, visit, part)}))
    t = now()
    st["step"] = {"stage": sid, "visit": visit, "attempt": attempt, "pid": pid, "boot": boot_id(), "spec": spec_path,
                  "dir": sdir, "start": t, "head_before": spec["head_before"], "log": log,
                  "health": {"at": 0.0, "size": -1, "grown": t}}
    if part:
        st["step"]["package"] = part
    if stage["kind"] == "agent":
        st["step"]["meter"] = claude_adapter.new_meter(log_start)
        if pkg and pkg.get("budget_usd"):
            st["step"]["budget_usd"] = pkg["budget_usd"]
    st["continue"] = None
    prog = st.setdefault("progress", {}).get(key)
    if prog:
        prog["at"] = t   # time between attempts (parked, paused, waiting) is not time spent without progress
    what = {None: "", INTEGRATE: " (lead check)"}.get(part, f" package {part}")
    cold = bool(spec.get("resume_session") and (spec.get("resume_note") or spec["answers"])
                and claude_adapter.session_is_cold(spec.get("resume_last_active")))
    event(st, f"started {sid} visit {visit}{what}" + (f" attempt {attempt + 1}" if attempt else "")
          + (f" on {spec['model']}" if pkg else "")
          + (f", continuing session {spec['resume_session']}" if spec.get("resume_note") and not cold else "")
          + (f", fresh session instead of the idle session {spec['resume_session']} (idle over "
             f"{claude_adapter.COLD_RESUME_S // 60} minutes)" if cold else ""))


def session_last_active(st, sdir, session):
    """When the Claude session `session` of this step last did anything (epoch), or None when unknown: the earlier of
    the step log's last write and the end of the newest attempt that used the session (the log is shared by the
    visit's attempts, so a later attempt without that session must not make it look recent)."""
    times = []
    try:
        times.append(os.path.getmtime(os.path.join(sdir, "log")))
    except OSError:
        pass
    end = next((h.get("end") for h in reversed(st["history"]) if h.get("session_id") == session), None)
    if isinstance(end, (int, float)):
        times.append(float(end))
    return min(times) if times else None


def stage_category(st, stage):
    """The stage's category with run variables filled in (`category = "{category}"`), or None."""
    cat = stage.get("category")
    return expand(cat, st) if cat and "{" in cat else cat


def history_entry(st, step, verdict, res=None, head_after=""):
    res = res or {}
    h = {"stage": step["stage"], "visit": step["visit"], "attempt": step["attempt"], "start": step["start"], "end": now(),
         "verdict": verdict, "cost": float(res.get("cost") or 0.0), "model": res.get("model"),
         "session_id": res.get("session_id"), "log": step["log"], "head_before": step["head_before"],
         "head_after": head_after, "exit_code": res.get("exit_code")}
    if step.get("package"):
        h["package"] = step["package"]   # a package (or the lead check, "integrate") of a split stage
    st["history"].append(h)
    activity.log(st, "stage", f"{step['stage']} visit {step['visit']}{' ' + step['package'] if step.get('package') else ''} "
                 f"attempt {step['attempt'] + 1} ended {verdict}"
                 + (f" (cost ${h['cost']:.4f})" if h["cost"] else ""),
                 stage=step["stage"], visit=step["visit"], attempt=step["attempt"], package=step.get("package"),
                 step=step_key(step["stage"], step["visit"], step.get("package")), verdict=verdict, cost=h["cost"], model=h["model"], session_id=h["session_id"],
                 exit_code=h["exit_code"], head_before=h["head_before"], head_after=head_after,
                 seconds=round(h["end"] - h["start"], 1) if isinstance(h["end"], (int, float)) and isinstance(h["start"], (int, float)) else None)
    return h


def to_epoch(v):
    if isinstance(v, (int, float)):
        return float(v)
    return datetime.datetime.fromisoformat(str(v)).timestamp()


def write_handoff(st, step, lead, res_text=""):
    """previous-attempt.md in the step folder: what the last attempt of this visit left (its report, the tail of its
    output). The next attempt's prompt starts with it when it can not continue the same session."""
    rd = rdir(st["common"], st["slug"])
    parts = [lead]
    rp = report_file(rd, step["stage"], step["visit"], step.get("package"))
    if os.path.isfile(rp):
        with open(rp) as f:
            parts.append(f"Its report:\n```\n{f.read().strip()[-4000:]}\n```")
    tail = (res_text or "").strip()
    if not tail and step.get("log") and os.path.isfile(step["log"]):
        with open(step["log"], "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 3000))
            tail = f.read().decode("utf-8", "replace")
    if tail:
        parts.append(f"Tail of its output:\n```\n{tail[-3000:]}\n```")
    parts.append("The files it changed are still in the working directory (see `git status` and `git diff`).")
    os.makedirs(step["dir"], exist_ok=True)
    path = os.path.join(step["dir"], "previous-attempt.md")
    with open(path, "w") as f:
        f.write("\n\n".join(parts) + "\n")
    return path


def escalate(st, stage, step, why, res_text=""):
    """Rerun the step once with a stronger model, handing over the failed attempt's report and log tail: the stage's
    `escalate` model, or for a package of a split stage the stage's ceiling when it is stronger than the package's
    model. Returns False when there is none or this step (visit, or package) already used it."""
    part = step.get("package")
    key = step_key(step["stage"], step["visit"], part)
    model = package_escalation(st, stage, step["visit"], part) if is_package(part) else stage.get("escalate")
    if not model or key in st.setdefault("escalated", {}):
        return False
    write_handoff(st, step, f"A previous attempt on a cheaper model ended {why}. You are the second attempt: finish the job.",
                  res_text)
    st["escalated"][key] = model
    st["rerun"] = True
    event(st, f"{step['stage']}{' ' + part if part else ''} {why}; escalating to {model} for one more attempt")
    return True


def on_died(st, step, why="process ended without writing result.json"):
    stage = stage_of(st, step["stage"])
    key = step_key(step["stage"], step["visit"], step.get("package"))
    st["died"][key] = st["died"].get(key, 0) + 1
    st.setdefault("stalls", {}).pop(key, None)   # stalls are counted in a row; a death breaks the row
    history_entry(st, step, "DIED", estimate(step), head_of(fm.load_run(st["common"], st["slug"])["path"]))
    st["step"] = None
    st["rerun"] = True
    if st["died"][key] >= 2 and escalate(st, stage, step, "died twice"):
        st["died"][key] = 0
    elif st["died"][key] >= 2:
        park(st, f"{part_label(stage['id'], step['visit'], step.get('package'))} died twice ({why}); log: {step['log']}",
             "died")
    else:
        event(st, f"{stage['id']}{' ' + step['package'] if step.get('package') else ''} died ({why}); retrying once")


# ---------------------------------------------------------------- health of a running step

def estimate(step):
    """What a step that ended without a result has cost, from its log: {"cost", "session_id", "model"} (cost 0 for a
    shell stage). Its history entry carries this so spend() and the budgets see the money."""
    meter = step.get("meter")
    if not meter:
        return {}
    try:
        claude_adapter.meter_read(meter, step["log"], claude_adapter.prices())
    except Exception as e:   # an estimate must never break the loop
        print(f"cost estimate failed: {e}", file=sys.stderr)
    return {"cost": meter.get("cost") or 0.0, "session_id": meter.get("session"), "model": meter.get("model")}


def proc_children(proc="/proc"):
    """{parent pid: [child pids]} of every live (not zombie) process."""
    kids = {}
    try:
        names = os.listdir(proc)
    except OSError:
        return kids
    for name in names:
        if not name.isdigit():
            continue
        try:
            with open(os.path.join(proc, name, "stat")) as f:
                rest = f.read().rsplit(")", 1)[1].split()
            if rest[0] == "Z":
                continue
            kids.setdefault(int(rest[1]), []).append(int(name))
        except (OSError, IndexError, ValueError):
            continue
    return kids


def descendants(pid, kids, min_depth=1):
    """Pids below `pid` at depth >= min_depth (1 = its children). Pure."""
    out, frontier, depth, seen = [], list(kids.get(pid, [])), 1, {pid}
    while frontier:
        nxt = []
        for p in frontier:
            if p in seen:
                continue
            seen.add(p)
            if depth >= min_depth:
                out.append(p)
            nxt += kids.get(p, [])
        frontier, depth = nxt, depth + 1
    return out


def worker_children(pid, kids=None):
    """Processes the worker started (a test run, a tool command). The step process always has one child, the worker
    itself (the Claude CLI, or the shell of a shell stage), so the count starts one level below it."""
    return descendants(pid, proc_children() if kids is None else kids, min_depth=2)


def proc_cmdline(pid):
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            return " ".join(a.decode("utf-8", "replace") for a in f.read().split(b"\0") if a)
    except OSError:
        return ""


def last_command(step, cap=200):
    """(the step's newest command, True when it is still running), or (None, False). A command the worker started
    that is still running wins (a long test run); else the newest Bash command in the step's log; else the log's
    last line. Shown by `workboy retry` so the owner sees what a quiet step is doing, not only how long it was quiet."""
    def short(text):
        text = " ".join(str(text).split())
        return text if len(text) <= cap else text[:cap - 3] + "..."
    try:
        running = [c for c in (proc_cmdline(p) for p in worker_children(int(step["pid"]))) if c]
    except (KeyError, TypeError, ValueError):
        running = []
    if running:
        return short(running[-1]), True
    try:
        with open(step.get("log") or "", "rb") as f:
            f.seek(0, os.SEEK_END)
            f.seek(max(0, f.tell() - 200_000))
            lines = f.read().decode("utf-8", "replace").splitlines()
    except (OSError, TypeError):
        return None, False
    for line in reversed(lines):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        content = ((e.get("message") or {}).get("content") or []) if isinstance(e, dict) else []
        for c in reversed(content if isinstance(content, list) else []):
            if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") == "Bash" \
                    and isinstance(c.get("input"), dict) and c["input"].get("command"):
                return short(c["input"]["command"]), False
    last = next((ln for ln in reversed(lines) if ln.strip()), None)
    return (short(last), False) if last else (None, False)


def kill_step(step):
    """SIGKILL the step's process group and every process below it (a tool may have started its own group)."""
    pids = descendants(step["pid"], proc_children())
    try:
        os.killpg(step["pid"], signal.SIGKILL)
    except OSError:
        pass
    for p in pids:
        try:
            os.kill(p, signal.SIGKILL)
        except OSError:
            pass
    time.sleep(0.05)
    reap()


def writes_files(stage):
    return stage["kind"] == "agent" and (stage.get("tools") or claude_adapter.default_tools(stage["id"])) != "readonly"


def worktree_fingerprint(wt):
    """HEAD plus `git status --porcelain` plus the size and time of each listed file (so further edits of an already
    changed file count as a change too)."""
    import hashlib
    p = fm.git(wt, "--no-optional-locks", "status", "--porcelain", "--untracked-files=all", check=False)
    h = hashlib.sha1((head_of(wt) + "\n" + p.stdout).encode())
    for line in p.stdout.splitlines():
        path = line[3:].split(" -> ")[-1].strip('"')
        try:
            s = os.stat(os.path.join(wt, path))
            h.update(f"{path}:{s.st_size}:{s.st_mtime_ns}\n".encode())
        except OSError:
            pass
    return h.hexdigest()


def stop_step(st, step, verdict):
    """Kill a running step and record it with its estimated cost. Returns the history entry."""
    kill_step(step)
    wt = fm.load_run(st["common"], st["slug"])["path"]
    h = history_entry(st, step, verdict, estimate(step), head_of(wt))
    st["step"] = None
    return h


def on_stall(st, step, stage, quiet, kids):
    sid, visit, part = step["stage"], step["visit"], step.get("package")
    key = step_key(sid, visit, part)
    what = (f"its log did not grow for {fmt_dur(quiet)} "
            + ("while it had child processes" if kids else "and it had no child processes"))
    h = stop_step(st, step, "STALLED")
    n = st.setdefault("stalls", {}).get(key, 0) + 1
    st["stalls"][key] = n
    st["rerun"] = True   # the same visit again, never a new one
    pk = f" package {part}" if part else ""
    event(st, f"{sid} visit {visit}{pk} stalled: {what}; killed (estimated cost {money(h['cost'])})")
    if n >= MAX_STALLS:
        park(st, f"{part_label(sid, visit, part)} stalled {n} times in a row (last: {what}); log: {step['log']}", "stalled")
        return
    if stage["kind"] == "agent":
        write_handoff(st, step, f"A previous attempt of this stage stalled ({what}) and was stopped. You are a new "
                                f"attempt: finish the job.")
        st["continue"] = {"stage": sid, "visit": visit, "session": h.get("session_id"), "why": f"it stalled: {what}"}
        if part:
            st["continue"]["package"] = part
    event(st, f"{sid}: relaunching visit {visit}{pk} (stall {n} of {MAX_STALLS})")


def check_health(st, step, stage):
    """Look at a running agent or shell step (at most every HEALTH_S): its estimated cost against the stage budget,
    progress of a writing agent visit, and whether it stalled. May kill it, park the run, or set up a relaunch."""
    t = now()
    hl = step.setdefault("health", {"at": 0.0, "size": -1, "grown": t})
    if t - hl["at"] < env_seconds("WORKBOY_HEALTH_S", HEALTH_S):
        return
    hl["at"] = t
    try:
        size = os.path.getsize(step["log"])
    except OSError:
        size = 0
    if size != hl["size"]:
        hl["size"], hl["grown"] = size, t
    sid, visit, part = step["stage"], step["visit"], step.get("package")
    if stage["kind"] == "agent" and step.get("meter") is not None:
        estimate(step)
        # what the adapter gives the CLI: a package's own budget, else the stage's
        budget = step.get("budget_usd") or stage.get("budget_usd") or claude_adapter.DEFAULT_BUDGET
        cost = step["meter"]["cost"]
        if budget and cost > budget * BUDGET_KILL_FACTOR:
            stop_step(st, step, "OVER_BUDGET")
            st["rerun"] = True
            park(st, f"{part_label(sid, visit, part)} was stopped: its estimated cost {money(cost)} passed its budget of "
                     f"{money(budget)} (the CLI did not stop it). 'workboy run resume' runs the visit again", "stage_budget")
            return
    if writes_files(stage):
        key = step_key(sid, visit, part)
        pr = st.setdefault("progress", {}).setdefault(key, {"fp": None, "idle": 0.0, "at": t, "checked": 0.0})
        if t - pr["checked"] >= env_seconds("WORKBOY_PROGRESS_S", PROGRESS_S):
            fp = worktree_fingerprint(fm.load_run(st["common"], st["slug"])["path"])
            dt = max(0.0, t - pr["at"])
            pr["at"] = pr["checked"] = t
            if fp != pr["fp"]:
                pr["fp"], pr["idle"] = fp, 0.0
            else:
                pr["idle"] += dt
            ceiling = env_seconds("WORKBOY_IDLE_VISIT_S", IDLE_VISIT_S)
            if pr["idle"] >= ceiling:
                stop_step(st, step, "NO_PROGRESS")
                st["rerun"] = True
                park(st, f"{part_label(sid, visit, part)} ran {fmt_dur(pr['idle'])} without changing the worktree (HEAD and "
                         f"git status); stopped. Look at its log ({step['log']}), then 'workboy run resume'", "no_progress")
                return
    quiet = t - hl["grown"]
    if quiet <= 0:
        return
    # Children are looked at on every quiet check, so a worker whose long test run just ended is timed from the end
    # of that run, not from the last log line before it (the model may need a while to answer the test output).
    kids = worker_children(step["pid"])
    if kids:
        hl["kids_seen"] = t
        if quiet >= env_seconds("WORKBOY_STALL_CHILD_S", STALL_WITH_CHILD_S):
            on_stall(st, step, stage, quiet, kids)
    elif t - max(hl["grown"], hl.get("kids_seen") or 0.0) >= env_seconds("WORKBOY_STALL_S", STALL_S):
        on_stall(st, step, stage, t - max(hl["grown"], hl.get("kids_seen") or 0.0), kids)


def on_result(st, step, res):
    stage = stage_of(st, step["stage"])
    sid, visit, part = step["stage"], step["visit"], step.get("package")
    rd = rdir(st["common"], st["slug"])
    wt = fm.load_run(st["common"], st["slug"])["path"]
    st["step"] = None
    st.setdefault("stalls", {}).pop(step_key(sid, visit, part), None)   # the attempt ended by itself: the row is broken
    if stage["kind"] == "agent" and not res.get("cost"):
        # the CLI gave no cost (killed by the adapter's own timeout, or no result event): use the log's estimate
        est = estimate(step)
        if est.get("cost"):
            res = dict(res, cost=est["cost"], session_id=res.get("session_id") or est.get("session_id"),
                       model=res.get("model") or est.get("model"))
    if stage["kind"] in ("agent", "shell"):
        commit_changes(st, wt, sid, visit, part)
    after = head_of(wt)
    if stage["kind"] == "agent" and res.get("limit_reset"):
        history_entry(st, step, "LIMIT", res, after)
        st["rerun"] = True
        pause_for_limit(st, res["limit_reset"], f"stage {sid}")
        return
    if stage["kind"] == "agent":
        (st.get("limit_hits") or {}).pop(f"stage {sid}", None)   # a call that got through ends the run of limit hits
    if stage["kind"] in ("shell", "publish"):
        verdict = "PASS" if res.get("exit_code") == 0 else "FAIL"
        history_entry(st, step, verdict, res, after)
        if stage["kind"] == "publish" and verdict == "PASS" and st["pipeline"]["cleanup"]:
            try:
                rec = fm.load_run(st["common"], st["slug"])
                landed = stage.get("mode", "push") == "land"
                fm.load_profile(st["profile"]).teardown(fm, rec, delete_branch=landed)
                event(st, "published; worktree removed (cleanup)")
            except fm.WorkboyError as e:
                st["rerun"] = True
                park(st, f"pushed, but cleanup failed: {e}", "cleanup")
                return
        route(st, stage, verdict)
        return
    # agent: the report decides, never the exit code
    report = report_file(rd, sid, visit, part)
    planning = bool(stage.get("split")) and part is None   # only a split stage's lead plan may answer PLANNED
    parsed = parse_report(report, planned=planning)
    verdict = "INCOMPLETE"
    if parsed:
        status, v, body = parsed
        if status == "DONE":
            outs = (read_json(step["spec"]).get("outputs") or [])
            if all(os.path.exists(o) for o in outs):
                verdict = v or "DONE"
        else:
            verdict = status
    if verdict == "PLANNED":
        accept_plan(st, stage, step, res, after)
        return
    history_entry(st, step, verdict, res, after)
    if parsed and parsed[0] == "DONE" and verdict != "INCOMPLETE":
        collect_open_questions(st, sid, visit, part, parsed[2])
    if not is_package(part) and stage.get("evidence_for") and verdict in ("PASS", "FINDINGS"):
        record_evidence(st, stage, verdict)
    if verdict in ("INCOMPLETE", "BLOCKED") and escalate(st, stage, step, f"{verdict}", res.get("text") or ""):
        return
    if verdict == "QUESTION":
        ask(st, stage, visit, part, parsed[2])
        return
    if is_package(part):
        # a package never routes the stage: DONE (or a review chunk's PASS/FINDINGS) goes on to the next package
        if verdict in ("INCOMPLETE", "BLOCKED"):
            why = "" if verdict == "BLOCKED" else " (no valid report)"
            st["rerun"] = True
            park(st, f"{part_label(sid, visit, part)} ended {verdict}{why}; report: {report}. 'workboy run resume' runs "
                     f"this package again", "incomplete" if verdict == "INCOMPLETE" else "blocked")
            return
        finish_package(st, sid, visit, part)
        return
    if verdict == "INCOMPLETE" and stage["on"].get("INCOMPLETE") is None:
        why = "no valid report" if not parsed else "a required output file is missing"
        park(st, f"{part_label(sid, visit, part)} is INCOMPLETE ({why}); report: {report}", "incomplete")
        return
    if part == INTEGRATE and plan_of(st, sid, visit):
        plan_of(st, sid, visit)["phase"] = "done"   # shown in the report; a resume of this visit still runs the lead check
    route(st, stage, verdict)


def retry_command(st):
    return f"workboy retry {st['slug']} --repo {runstatus.repo_path_of(st['common'])}"


def pause_for_limit(st, reset, who):
    """A usage limit: the run waits (status "paused") until the reset time, a change of Claude account, or
    `workboy retry`. The step that hit it runs again afterwards."""
    hits = st.setdefault("limit_hits", {})
    n = hits[who] = int(hits.get(who) or 0) + 1
    if usagelimit.too_many(n):
        # a reset time already past, or a limit that comes back at once, must not repeat the step forever
        hits.pop(who, None)   # `workboy retry` starts counting again
        park(st, usagelimit.stuck_words(who, n, retry_command(st)), "usage_limit")
        return
    until = usagelimit.wait_until(reset, n)   # never sooner than 60 s, 2, 5, then 10 minutes for repeats
    st["status"] = "paused"
    st["pause_until"] = until
    st["pause_account"] = usagelimit.account_id()
    event(st, f"usage limit hit by {who} ({n} in a row); paused until {stamp(until)}. "
              + usagelimit.waiting_words(until, retry_command(st)))


OPEN_QUESTIONS_FILE = "open-questions.md"
OPEN_QUESTIONS_INTRO = ("# Open questions\n\nQuestions the agents did not stop for: each one picked an option and "
                        "carried on. Check the pick; to change one, tell the next run or fix the named files.\n")


def open_questions_path(st):
    return os.path.join(rdir(st["common"], st["slug"]), "artifacts", OPEN_QUESTIONS_FILE)


def collect_open_questions(st, sid, visit, part, body):
    """A DONE report's `## Open questions` section goes to artifacts/open-questions.md under a heading for the step
    (replacing that step's earlier section, so a rerun never doubles it) and its count to the state. Never pauses the
    run. Returns the count."""
    text, n = claude_adapter.open_questions_of(body)
    key = step_key(sid, visit, part)
    counts = st.setdefault("open_questions", {})
    if not n and key not in counts:
        return 0
    path = open_questions_path(st)
    head = f"## {sid} visit {visit}" + {None: "", INTEGRATE: " (lead check)"}.get(part, f" package {part}")
    sections, cur = [], None
    if os.path.isfile(path):
        with open(path) as f:
            for line in f.read().split("\n"):
                if line.startswith("## "):
                    cur = [line]
                    sections.append(cur)
                elif cur is not None:
                    cur.append(line)
    sections = [s for s in sections if s[0].strip() != head]
    if n:
        sections.append([head, "", text, ""])
        counts[key] = n
    else:
        counts.pop(key, None)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(OPEN_QUESTIONS_INTRO + "".join("\n" + "\n".join(s).rstrip() + "\n" for s in sections))
    if n:
        event(st, f"{n} open question(s) from {part_label(sid, visit, part)}: {path}")
    return n


def open_question_count(st):
    return sum((st.get("open_questions") or {}).values())


def ask(st, stage, visit, part, body):
    """A step reported QUESTION: wait for the owner, or get an answer from the answers mode, or park."""
    sid = stage["id"]
    rd = rdir(st["common"], st["slug"])
    qdir = os.path.join(rd, "artifacts", "questions")
    os.makedirs(qdir, exist_ok=True)
    qfile = os.path.join(qdir, f"{step_key(sid, visit, part)}.md")
    with open(qfile, "w") as f:
        f.write(body + "\n")
    st["rerun"] = True
    if st["answers_mode"] == "owner":
        wait_for_owner(st, sid, visit, qfile, part)
        return
    resolve_question(st, stage, visit, part, qfile)


def resolve_question(st, stage, visit, part, qfile):
    """Answer a stored question through the answers mode (or wait for the owner, or park). A manager call cut off by a
    usage limit pauses the run and keeps the question in `pending_question`, asked again when the wait is over."""
    sid = stage["id"]
    ans = answer_question(st, stage, visit, qfile, part)
    if isinstance(ans, dict) and "limit" in ans:
        st["pending_question"] = {"stage": sid, "visit": visit, "part": part, "file": qfile}
        pause_for_limit(st, ans["limit"], "the manager")
        return
    (st.get("limit_hits") or {}).pop("the manager", None)   # the manager call got through
    if ans is None:
        park(st, f"stage '{sid}' asked a question again ({qfile}) and answers mode '{st['answers_mode']}' has nothing more to give",
             "question")
    elif ans is WAIT_OWNER:
        wait_for_owner(st, sid, visit, qfile, part)
    else:
        store_answer(st, sid, visit, qfile, ans["answer"], who=ans["who"], log=ans["log"], source=ans["source"],
                     plain=ans.get("plain"), package=part)


def wait_for_owner(st, sid, visit, qfile, package=None):
    st["status"] = "waiting"
    st["waiting_for"] = {"kind": "answer", "file": qfile, "since": now(), "stage": sid, "visit": visit,
                         "text": f"an answer to the question in {qfile}: workboy run answer {st['slug']} <text|@file>"}
    if package:
        st["waiting_for"]["package"] = package
    event(st, f"{sid}{' ' + package if package else ''} asks a question: {qfile}")


def store_answer(st, sid, visit, qfile, text, who="owner", log=True, source=None, plain=None, package=None):
    """Remember an answer for the step's next run (the visit's, or the package's of a split stage). `log` writes it to
    decisions.md (a judgement nudge does not: the worker records its own decisions)."""
    rd = rdir(st["common"], st["slug"])
    with open(qfile) as f:
        q = f.read().strip()
    st["answers"].setdefault(step_key(sid, visit, package), []).append({"question": q, "answer": text})
    with open(qfile.replace(".md", ".answer.md"), "w") as f:
        f.write(text + "\n")
    where = {None: "", INTEGRATE: " lead check"}.get(package, f" package {package}")
    if log:
        mark = " (manager)" if who == "manager" else ""
        src = f"Source: {source}\n" if source else ""
        with open(os.path.join(rd, "artifacts", "decisions.md"), "a") as f:
            f.write(f"## {sid} visit {visit}{where}{mark}\nQuestion: {q}\nAnswer: {plain or text}\n{src}\n")
    st["status"] = "running"
    st["waiting_for"] = None
    event(st, f"answer stored for {sid} visit {visit}{where}; rerunning")


INBOX_NAMES = ("stop", "approve", "answer")


def take_inbox(st):
    """The commands waiting in the run's inbox, read but not deleted: `done_inbox` deletes the ones the loop handled,
    so a command that arrives when the run cannot use it yet is kept, never lost."""
    d = os.path.join(rdir(st["common"], st["slug"]), "inbox")
    got = {}
    if os.path.isdir(d):
        for name in os.listdir(d):
            if name not in INBOX_NAMES:
                continue
            try:
                with open(os.path.join(d, name)) as f:
                    got[name] = f.read()
            except OSError:
                continue
    return got


def done_inbox(st, name):
    try:
        os.remove(os.path.join(rdir(st["common"], st["slug"]), "inbox", name))
    except OSError:
        pass


def tick(st):
    """One pass of the loop. Returns False when the loop should exit."""
    reap()
    cmds = take_inbox(st)
    if "stop" in cmds:
        st["stop"] = True
        done_inbox(st, "stop")
    step = st["step"]
    if step:
        res_path = os.path.join(step["dir"], "result.json")
        if os.path.isfile(res_path):
            on_result(st, step, read_json(res_path))
        elif step_alive(step):
            stage = stage_of(st, step["stage"])
            # a wall clock only when the stage has one (publish by default, others only when set explicitly)
            limit = stage.get("timeout_s") or DEFAULT_TIMEOUT.get(stage["kind"])
            if limit and now() - step["start"] > limit:
                stop_step(st, step, "TIMEOUT")
                st["rerun"] = False
                event(st, f"{step['stage']} timed out after {limit}s")
                route(st, stage, "TIMEOUT")
            elif stage["kind"] in ("agent", "shell"):
                check_health(st, step, stage)
            return True
        elif os.path.isfile(res_path):  # finished between the two checks
            on_result(st, step, read_json(res_path))
        else:
            on_died(st, step)
    status = st["status"]
    if status in TERMINAL:
        return False
    if st.get("stop") and not st["step"]:
        st["stopped_from"] = status if status in ("waiting", "paused") else None
        st["status"] = "stopped"
        st["stop"] = False
        event(st, "stopped")
        return False
    if status == "paused":
        why = usagelimit.wake_reason(st.get("pause_until") or 0, st.get("pause_account"))
        if why:
            st["status"] = "running"
            st["pause_until"] = None
            st.pop("pause_account", None)
            event(st, f"usage limit wait over ({why}); carrying on")
        return True
    if status == "waiting":
        wf = st["waiting_for"] or {}
        if wf.get("kind") == "approve" and "approve" in cmds:
            stage = stage_of(st, st["stage"])
            step = {"stage": st["stage"], "visit": st["visit"], "attempt": 0, "start": wf.get("since", now()), "log": "",
                    "head_before": ""}
            history_entry(st, step, "PASS", head_after=head_of(fm.load_run(st["common"], st["slug"])["path"]))
            st["status"] = "running"
            st["waiting_for"] = None
            st["rerun"] = False
            done_inbox(st, "approve")
            route(st, stage, "PASS")
        elif wf.get("kind") == "answer" and "answer" in cmds:
            done_inbox(st, "answer")
            store_answer(st, wf["stage"], wf["visit"], wf["file"], cmds["answer"].strip(), package=wf.get("package"))
        return True
    if status == "running" and not st["step"]:
        if st["stage"] is None:
            finish(st)
            return False
        if st.get("pending_question"):   # a manager call cut off by a usage limit: ask it again, no step rerun first
            q = st.pop("pending_question")
            resolve_question(st, stage_of(st, q["stage"]), q["visit"], q.get("part"), q["file"])
            return st["status"] not in TERMINAL
        launch(st)
    return st["status"] not in TERMINAL


def loop_lock_path(common, slug):
    return os.path.join(rdir(common, slug), "loop.lock")


def loop_alive(common, slug):
    """True while some loop holds the run's lock (the kernel drops it when that loop dies, even on reboot)."""
    p = loop_lock_path(common, slug)
    if not os.path.exists(p):
        return False
    fd = os.open(p, os.O_RDWR)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return False
    except OSError:
        return True
    finally:
        os.close(fd)


def loop_main(common, slug):
    fd = os.open(loop_lock_path(common, slug), os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return 0   # another loop owns this run
    seen = []   # every step this loop saw: one may still run after a park dropped it from the state
    try:
        with containers.exit_on_signals():
            st = load_state(common, slug)
            st["loop"] = {"pid": os.getpid(), "boot": boot_id(), "started": now()}
            if st["status"] not in TERMINAL:
                start_environment(st)
            save_state(st)
            last, last_core = "", ""
            while True:
                if st.get("step") and st["step"] not in seen:
                    seen.append(st["step"])
                try:
                    go = tick(st)
                except Exception as e:
                    traceback.print_exc()
                    park(st, f"engine error: {e}", "engine_error")
                    go = False
                dumped = json.dumps(st, sort_keys=True)
                if dumped != last:
                    core = json.dumps(dict(st, step=dict(st["step"], health=None, meter=None) if st.get("step") else None,
                                           progress=None), sort_keys=True)
                    if core != last_core:
                        save_state(st)      # also rewrites WORKBOY-RUNS.md
                    else:
                        write_json(state_path(st["common"], st["slug"]), st)   # only the health numbers of the running step
                        runstatus.write(st)   # keeps the cost so far current; never raises
                    last, last_core = dumped, core
                if not go:
                    return 0
                time.sleep(tick_seconds())
    finally:
        os.close(fd)   # the loop is no longer alive: a step ending from now on stops the containers itself
        if any(s and step_alive(s) for s in seen):
            activity.log(activity.run_dir_of(common, slug), "container",
                         "the loop ended while a step process still runs; that step stops the containers when it ends",
                         action="keep")
        else:
            containers.stop_run(common, slug, "the run's loop ended (the run is parked, stopped, done or failed)")


def start_environment(st):
    """Before the loop drives the run again: start its containers (stopped when the last loop ended) and recreate
    missing databases. When that fails and nothing runs yet, the run parks with the reason."""
    try:
        for line in containers.ensure_up(st["common"], st["slug"]):
            event(st, line)
    except Exception as e:
        if st["status"] == "running" and not st.get("step"):
            park(st, f"could not start the run's containers: {e}", "check")
        else:
            event(st, f"could not start the run's containers: {e}")


def spawn_loop(common, slug):
    rd = rdir(common, slug)
    spawn([sys.executable, os.path.join(HERE, "workboy.py"), "_loop", common, slug], rd, os.path.join(rd, "loop.log"), double=True)


# ---------------------------------------------------------------- status view

def money(x):
    return f"${x:.2f}" if x >= 0.1 or x == 0 else f"${x:.3f}"


def fmt_dur(sec):
    sec = int(max(0, sec))
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    return f"{h}h{m:02d}m" if h else (f"{m}m{s:02d}s" if m else f"{s}s")


def spend(st):
    return sum(h.get("cost") or 0.0 for h in st["history"])


def summary(st, alive=None):
    stages = []
    for s in st["pipeline"]["stages"]:
        last = last_entry(st, s["id"])
        stages.append({"id": s["id"], "kind": s["kind"], "visits": st["visits"].get(s["id"], 0), "max_visits": s["max_visits"],
                       "last_verdict": last["verdict"] if last else None,
                       "spend_usd": round(sum(h.get("cost") or 0.0 for h in st["history"] if h["stage"] == s["id"]), 4)})
    step = st.get("step")
    running = None
    if step:
        key = step_key(step["stage"], step["visit"], step.get("package"))
        running = {"stage": step["stage"], "visit": step["visit"], "package": step.get("package"),
                   "seconds": round(now() - step["start"]),
                   "attempt": step.get("attempt", 0) + 1, "stalls": (st.get("stalls") or {}).get(key, 0),
                   "max_stalls": MAX_STALLS,
                   "estimated_cost_usd": round((step.get("meter") or {}).get("cost") or 0.0, 4),
                   "log_quiet_seconds": round(now() - (step.get("health") or {}).get("grown", step["start"]))}
    return {"slug": st["slug"], "status": st["status"], "stage": st["stage"], "pipeline": st["pipeline"]["name"],
            "answers_mode": st["answers_mode"], "spend_usd": round(spend(st), 4), "budget_usd": st["pipeline"].get("budget_usd"),
            "manager_spend_usd": round(sum(h.get("cost") or 0.0 for h in st["history"] if h["stage"] == "manager"), 4),
            "stages": stages, "running": running, "split": split_progress(st),
            "waiting_for": st.get("waiting_for"), "park_reason": st.get("park_reason"), "park_kind": st.get("park_kind"),
            "pause_until": st.get("pause_until"), "loop_alive": alive,
            "open_questions": open_question_count(st),
            "open_questions_file": open_questions_path(st) if open_question_count(st) else None}


def live_block(st, width=None):
    """Under the "running:" line: the package's goal and what the agent is doing right now (logview.live_lines), each
    line cut to the terminal's width. A log that cannot be read never breaks the status view."""
    step = st["step"]
    width = width or shutil.get_terminal_size((120, 24)).columns
    try:
        lines = []
        plan = (st.get("plans") or {}).get(f"{step['stage']}-{step['visit']}") or {}
        goal = next((p.get("goal") for p in plan.get("packages") or [] if p.get("id") == step.get("package")), None)
        if goal:
            lines += textwrap.wrap("goal: " + " ".join(goal.split()), width, max_lines=2, placeholder=" …",
                                   subsequent_indent="      ")
        if step.get("log") and os.path.isfile(step["log"]):
            base = None
            try:
                with open(step["spec"]) as f:
                    base = json.load(f).get("worktree")
            except (KeyError, OSError, ValueError):
                pass
            lines += logview.live_lines(step["log"], now(), base)
    except Exception as e:
        lines = [f"(could not read what the agent is doing: {e})"]
    lines = [activity.redact(x) for x in lines]
    return [""] + [x if len(x) <= width else x[:width - 1] + "…" for x in lines] if lines else []


def render(st, alive=None):
    s = summary(st, alive)
    out = [f"run {s['slug']}   status: {s['status'].upper()}   pipeline: {s['pipeline']}   answers: {s['answers_mode']}"
           + ("" if alive is None else f"   loop: {'alive' if alive else 'not running'}")]
    cap = f" of a ${s['budget_usd']:.2f} budget" if s["budget_usd"] else ""
    out.append(f"spend so far: {money(s['spend_usd'])}{cap}" + (f" (manager {money(s['manager_spend_usd'])})" if s["manager_spend_usd"] else ""))
    out.append("")
    width = max(len(x["id"]) for x in s["stages"])
    for x in s["stages"]:
        mark = ">" if x["id"] == s["stage"] and s["status"] != "done" else " "
        out.append(f" {mark} {x['id']:<{width}}  {x['kind']:<7} visits {x['visits']}/{x['max_visits']}  last: {x['last_verdict'] or '-'}"
                   + (f"  {money(x['spend_usd'])}" if x["spend_usd"] else ""))
    out.append("")
    if s["split"]:
        out.append(f"split: {s['split']['text']}")
    if s["running"]:
        r = s["running"]
        pk = {None: "", INTEGRATE: ", lead check"}.get(r["package"], f", package {r['package']}")
        out.append(f"running: {r['stage']} (visit {r['visit']}{pk}, attempt {r['attempt']}, stalled {r['stalls']} of "
                   f"{r['max_stalls']}) for {fmt_dur(r['seconds'])}; log quiet for {fmt_dur(r['log_quiet_seconds'])}"
                   + (f"; about {money(r['estimated_cost_usd'])} so far (estimate)" if r["estimated_cost_usd"] else ""))
        out += live_block(st)
    if s["status"] == "paused" and s["pause_until"]:
        out.append(f"paused by a usage limit until {stamp(s['pause_until'])} (in {fmt_dur(s['pause_until'] - now())})")
        out.append(usagelimit.waiting_words(s["pause_until"], retry_command(st)))
    if alive is False and s["status"] in ("running", "paused"):
        out.append(f"the run's background process stopped unexpectedly; start it again with: {retry_command(st)}")
    if s["open_questions"]:
        out.append(f"open questions: {s['open_questions']} (the agents picked an option and carried on; check the "
                   f"picks in {s['open_questions_file']})")
    if s["status"] == "waiting" and s["waiting_for"]:
        out.append(f"waiting for: {s['waiting_for']['text']}")
    if s["status"] == "parked":
        out.append(f"parked: {s['park_reason']}")
        out.append(f"fix the cause, then: workboy run resume {s['slug']}")
    if s["status"] == "stopped":
        out.append(f"stopped; continue with: workboy run resume {s['slug']}")
    if s["status"] == "done":
        out.append("all stages finished")
    return "\n".join(out)


# ---------------------------------------------------------------- the run report

def report_path(common, slug):
    return os.path.join(rdir(common, slug), "artifacts", "REPORT.md")


def mark_manager_entries(text):
    """decisions.md headers written for a manager's answer carry '(manager)'; mark them so they stand out."""
    out = []
    for line in text.split("\n"):
        if line.startswith("## ") and "(manager)" in line:
            line = "## [MANAGER] " + line[3:].replace(" (manager)", "")
        out.append(line)
    return "\n".join(out)


def open_questions(st):
    qdir = os.path.join(rdir(st["common"], st["slug"]), "artifacts", "questions")
    out = []
    if os.path.isdir(qdir):
        for n in sorted(os.listdir(qdir)):
            if n.endswith(".answer.md") or not n.endswith(".md"):
                continue
            if os.path.exists(os.path.join(qdir, n[:-3] + ".answer.md")):
                continue
            with open(os.path.join(qdir, n)) as f:
                out.append((n[:-3], f.read().strip()))
    return out


def build_report(st):
    slug, common = st["slug"], st["common"]
    rd = rdir(common, slug)
    try:
        rec = fm.load_run(common, slug)
    except fm.WorkboyError:
        rec = {}
    status = st["status"]
    if status == "done":
        outcome = "DONE: every stage of the pipeline finished."
    elif status == "parked":
        outcome = f"PARKED: {st.get('park_reason')}"
    elif status == "waiting":
        outcome = f"WAITING for {(st.get('waiting_for') or {}).get('text', 'an answer or an approval')}"
    elif status == "paused":
        outcome = f"PAUSED by a usage limit until {stamp(st['pause_until'])}" if st.get("pause_until") else "PAUSED"
    else:
        outcome = status.upper()
    n_open = open_question_count(st)
    lines = [f"# Run report: {slug}", "", f"Outcome: {outcome}", ""]
    if n_open:
        lines += [f"Open questions: {n_open}, settled by the agents themselves; check their picks in \"Open questions\" "
                  f"below.", ""]
    lines += [f"Pipeline: {st['pipeline']['name']}   answers mode: {st['answers_mode']}   written: {stamp()}", "",
              "## Stages", "",
              "| stage | visits | last verdict | model | time | cost |", "|---|---|---|---|---|---|"]
    ids = [s_["id"] for s_ in st["pipeline"]["stages"]]
    if any(h["stage"] == "manager" for h in st["history"]):
        ids.append("manager")
    for sid in ids:
        hs = [h for h in st["history"] if h["stage"] == sid]
        stage = next((x for x in st["pipeline"]["stages"] if x["id"] == sid), {})
        visits = len({h["visit"] for h in hs})
        last = hs[-1]["verdict"] if hs else "-"
        models = [h["model"] for h in hs if h.get("model")]
        secs = sum(max(0.0, (h.get("end") or 0) - (h.get("start") or 0)) for h in hs)
        cost = sum(h.get("cost") or 0.0 for h in hs)
        lines.append(f"| {sid} | {visits}/{stage.get('max_visits', '-')} | {last} | {models[-1] if models else '-'} | "
                     f"{fmt_dur(secs) if hs else '-'} | {money(cost)} |")
    lines += ["", f"Total cost: {money(spend(st))}"
              + (f" of a {money(st['pipeline']['budget_usd'])} budget" if st["pipeline"].get("budget_usd") else ""), ""]
    lines += split_report_lines(st)
    lines += ["## Decisions log", ""]
    dp = os.path.join(rd, "artifacts", "decisions.md")
    dtext = open(dp).read().strip() if os.path.isfile(dp) else ""
    lines += [mark_manager_entries(dtext) if dtext else "(no decisions were recorded)", ""]
    lines += ["## Open questions", ""]
    qs = open_questions(st)
    if qs:
        lines += ["Waiting for your answer:", ""] + [f"### {n}\n{t}\n" for n, t in qs]
    op = open_questions_path(st)
    if n_open and os.path.isfile(op):
        with open(op) as f:
            body = f.read()
        body = body[body.find("\n## ") + 1:] if "\n## " in body else body   # the step sections, without the intro
        body = "\n".join("#" + line if re.match(r"^#{2,5}\s", line) else line for line in body.split("\n")).strip()
        lines += [f"{n_open} open question(s) the agents settled themselves and carried on past (kept in {op}). "
                  f"Check each pick:", "", body, ""]
    if not qs and not n_open:
        lines += ["(none)", ""]
    branch = rec.get("branch", "?")
    pushed = any(stage_kind(st, h["stage"]) == "publish" for h in st["history"] if h["verdict"] == "PASS")
    if pushed:
        push = "yes (the publish stage pushed it)"
    else:
        n = fm.unpushed_count(rec["repo"], branch) if rec.get("repo") else None
        push = "no" + (f" ({n} commit(s) are on no remote)" if n else "")
    lines += ["## Branch", "", f"Branch: {branch}   pushed: {push}", "", "## Continue", "",
              f"- resume a parked or stopped run: `workboy run resume {slug}`",
              f"- answer a waiting question: `workboy run answer {slug} \"<text>\"` (or `@file`)",
              f"- remove the worktree, container and databases when you are finished: "
              f"`workboy worktree rm {slug}` (add `--force --delete-branch` to throw the work away)", ""]
    return "\n".join(lines)


def split_report_lines(st):
    """The "Split stages" section of the run report: per plan, one line per package (verdict, model, attempts, cost)."""
    plans = st.get("plans") or {}
    if not plans:
        return []
    lines = ["## Split stages", ""]
    for rec in plans.values():
        sid, visit, n = rec["stage"], rec["visit"], len(rec["order"])
        where = {"package": f"at package {len(rec['done']) + 1}/{n} {rec.get('current')}",
                 INTEGRATE: "all packages finished, lead check next or running", "done": "finished"}.get(rec["phase"], rec["phase"])
        lines.append(f"### {sid} visit {visit}: {n} packages, {where}")
        if rec.get("why"):
            lines += ["", f"Why split: {rec['why']}"]
        lines += ["", "| package | verdict | model | attempts | cost |", "|---|---|---|---|---|"]
        for pid in [None] + rec["order"] + [INTEGRATE]:
            hs = [h for h in st["history"] if h["stage"] == sid and h["visit"] == visit and h.get("package") == pid]
            if pid == INTEGRATE and not hs:
                continue
            models = [h["model"] for h in hs if h.get("model")]
            name = {None: "lead plan", INTEGRATE: "lead check"}.get(pid, pid)
            lines.append(f"| {name} | {hs[-1]['verdict'] if hs else '-'} | "
                         f"{models[-1] if models else '-'} | {len(hs)} | {money(sum(h.get('cost') or 0.0 for h in hs))} |")
        lines.append("")
    return lines


def stage_kind(st, sid):
    return next((x["kind"] for x in st["pipeline"]["stages"] if x["id"] == sid), None)


def write_report(st):
    text = build_report(st)
    p = report_path(st["common"], st["slug"])
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(text)
    return text


def auto_report(st):
    try:
        write_report(st)
    except Exception as e:   # a report problem must never change the run's outcome
        event(st, f"could not write REPORT.md: {e}")


# ---------------------------------------------------------------- commands

def parse_vars(items):
    out = {}
    for item in items or []:
        m = re.match(r"^([a-z][a-z0-9_]*)=(.*)$", item, re.S)
        if not m:
            raise fm.WorkboyError(f"bad --var '{item}': use name=value (name in lower case letters, digits and _)")
        out[m.group(1)] = m.group(2)
    return out


def parse_env(items):
    out = {}
    for item in items or []:
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", item, re.S)
        if not m:
            raise fm.WorkboyError(f"bad --env '{item}': use NAME=value")
        out[m.group(1)] = m.group(2)
    return out


def category_problems(pipe, variables):
    """Messages for agent stages whose `category` has {placeholders} that the run variables do not turn into a known category."""
    models = claude_adapter.load_models()
    cats = models.get("category", {})
    errs = []
    for s in pipe["stages"]:
        cat = s.get("category")
        if s["kind"] != "agent" or s.get("model") or not cat or "{" not in cat:
            continue
        for k, v in variables.items():
            cat = cat.replace("{" + k + "}", str(v))
        if cat not in cats:
            errs.append(f"stage '{s['id']}': category {cat!r} (from {s['category']!r}) is not a known category; "
                        f"known: {', '.join(sorted(cats))}")
    return errs


def derive_vars(profile, spec_dir, given):
    """Run variables: what the profile derives from the spec files, overridden by --var."""
    hook = getattr(profile, "run_vars", None)
    derived = {}
    if hook:
        try:
            derived = hook(spec_dir, tuple(given))
        except tooling.ToolError as e:
            raise fm.WorkboyError(str(e))
    return dict(derived, **given)

def cmd_start(args, profile):
    slug = fm.validate_slug(args.slug)
    mode = args.answers
    main_dir, common = fm.resolve_repo(args.repo)
    if not args.pipeline:
        cfg = fm.repo_config(main_dir)
        if not cfg or not cfg["pipeline"]:
            import repoconfig
            raise fm.WorkboyError("give --pipeline, or set `pipeline` in the repo's settings file ("
                                  + (cfg["path"] if cfg else repoconfig.places(main_dir)) + ")")
        args.pipeline = cfg["pipeline"]
    pipe = load_pipeline(args.pipeline, getattr(args, "set", None), main_dir)
    if getattr(args, "no_push", False):
        gone = {s["id"] for s in pipe["stages"] if s["kind"] == "publish"}
        pipe["stages"] = [s for s in pipe["stages"] if s["id"] not in gone]
        for s in pipe["stages"]:
            s["on"] = {k: ("done" if v in gone else v) for k, v in s["on"].items()}
        pipe["cleanup"] = False
    specs = [os.path.abspath(p) for p in args.spec]
    names = [os.path.basename(p) for p in specs]
    for p in specs:
        if not os.path.isfile(p):
            raise fm.WorkboyError(f"spec file {p} not found")
    if len(set(names)) != len(names):
        raise fm.WorkboyError("two spec files have the same file name")
    given = parse_vars(getattr(args, "var", None))
    with tempfile.TemporaryDirectory() as tmp:   # fail before anything is provisioned
        for p in specs:
            shutil.copy(p, tmp)
        checked = derive_vars(profile, tmp, given)
    bad = category_problems(pipe, checked)
    if bad:
        raise fm.WorkboyError("pipeline category problems:\n  - " + "\n  - ".join(bad))
    extra_env = parse_env(getattr(args, "env", None))
    rd = rdir(common, slug)
    if os.path.exists(os.path.join(rd, "state.json")):
        raise fm.WorkboyError(f"run '{slug}' already has a pipeline state; pick another slug")
    activity.bind(rd, create=True)
    activity.log(None, "event", f"creating the worktree for run '{slug}' (profile {profile.NAME}, base {args.base or 'default'}, "
                 f"branch {args.branch or 'default'})", profile=profile.NAME, base=args.base, branch=args.branch)
    rec = profile.provision(fm, slug, args.base, args.branch, args.repo)
    try:   # anything failing from here on leaves no containers running for a run that never started
        if profile.NAME != "pms":   # the pms profile logs its own steps in workboy.cmd_new
            activity.log(None, "worktree", f"worktree created: {rec.get('path')} (branch {rec.get('branch')} from {rec.get('base')})",
                         action="create", path=rec.get("path"), branch=rec.get("branch"), base=rec.get("base"), slug=slug)
        for sub in ("artifacts/spec", "artifacts/reports", "artifacts/questions", "steps", "inbox"):
            os.makedirs(os.path.join(rd, sub), exist_ok=True)
        for p in specs:
            shutil.copy(p, os.path.join(rd, "artifacts", "spec", os.path.basename(p)))
        shutil.copy(args.pipeline, os.path.join(rd, "pipeline.toml"))
        run_vars = derive_vars(profile, os.path.join(rd, "artifacts", "spec"), given)
        open(os.path.join(rd, "artifacts", "decisions.md"), "a").close()
        st = {"slug": slug, "common": common, "profile": profile.NAME, "answers_mode": mode,
              "pipeline_path": os.path.abspath(args.pipeline), "pipeline": pipe, "status": "running",
              "stage": pipe["stages"][0]["id"], "visit": 0, "rerun": False, "visits": {}, "history": [], "step": None,
              "pause_until": None, "waiting_for": None, "park_reason": None, "stopped_from": None, "stop": False,
              "died": {}, "answers": {}, "escalated": {}, "nudges": {}, "manager_calls": {}, "budget_waive": False,
              "park_kind": None, "entered": None, "stalls": {}, "progress": {}, "continue": None, "plans": {},
              "loop": None, "base_head": head_of(rec["path"]), "created": now(), "vars": run_vars,
              "no_evidence": bool(getattr(args, "no_evidence", False)), "env": extra_env,
              "scope": list(getattr(args, "scope", None) or [])}
        save_state(st)
        event(st, f"run started (pipeline {pipe['name']}, answers {mode}{', no evidence' if st['no_evidence'] else ''})")
        seed = getattr(profile, "seed_worktree", None)
        if seed:
            for line in seed(fm, rec, os.path.join(rd, "artifacts", "spec"), run_vars) or []:
                event(st, line)
    except BaseException:
        containers.stop_run(common, slug, "workboy run start failed after the worktree was made")
        raise
    spawn_loop(common, slug)
    fm.say(f"run '{slug}' started in {rec['path']}; watch it with: workboy run watch {slug}")
    return 0


def cmd_report(args, profile):
    common = locate(args)
    st = load_state(common, fm.validate_slug(args.slug))
    print(write_report(st))
    return 0


def cmd_status(args, profile):
    common = locate(args)
    if not args.slug:
        return cmd_list(args, profile)
    st = load_state(common, fm.validate_slug(args.slug))
    alive = loop_alive(common, st["slug"])
    if args.json:
        print(json.dumps(summary(st, alive), indent=2))
    else:
        print(render(st, alive))
    return 0


def cmd_watch(args, profile):
    common = locate(args)
    slug = fm.validate_slug(args.slug)
    try:
        while True:
            st = load_state(common, slug)
            sys.stdout.write("\033[H\033[J" + render(st, loop_alive(common, slug)) + "\n\n(Ctrl-C stops watching; the run goes on)\n")
            sys.stdout.flush()
            time.sleep(1)
    except KeyboardInterrupt:
        print()
        return 0


def cmd_list(args, profile):
    common = locate(args)
    d = fm.runs_dir(common)
    found = False
    for slug in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if os.path.isfile(state_path(common, slug)):
            found = True
            try:
                st = load_state(common, slug)
                fm.say(f"{slug}\t{st['status']}\tstage: {st['stage'] or '-'}\t${spend(st):.2f}\t{st['pipeline']['name']}")
            except Exception as e:   # one broken run never hides the others
                fm.say(f"{slug}\tunreadable\t({str(e)[:160]}; repair it with: workboy heal {slug})")
    if not found:
        fm.say("no pipeline runs")
    return 0


def start_loop_if_needed(common, slug):
    if not loop_alive(common, slug):
        spawn_loop(common, slug)


def cmd_stop(args, profile):
    common = locate(args)
    slug = fm.validate_slug(args.slug)
    st = load_state(common, slug)
    if st["status"] in TERMINAL:
        fm.say(f"run '{slug}' is already {st['status']}")
        return 0
    if loop_alive(common, slug):
        with open(os.path.join(rdir(common, slug), "inbox", "stop"), "w") as f:
            f.write("stop\n")
        fm.say("stop requested: no new step will start; the running step is allowed to end")
    else:
        st["stopped_from"] = st["status"] if st["status"] in ("waiting", "paused") else None
        st["status"] = "stopped"
        save_state(st)
        if not (st.get("step") and step_alive(st["step"])):
            containers.stop_run(common, slug, "workboy run stop: the run's loop was not running")
        fm.say("loop was not running; run marked stopped")
    return 0


def reenters_visit(st):
    """Whether resuming this parked run runs the visit that parked again (True) or lets launch start the next visit
    as before (False). The visit limit and the run budget park before a visit is entered, so they never re-enter:
    after raising max_visits in state.json the owner gets the new visit. A state file from before `entered` existed
    falls back to the history: the visit was entered when the newest entry belongs to the current stage and visit."""
    if not st.get("stage") or st.get("park_kind") in ("max_visits", "budget"):
        return False
    if "entered" in st:
        ent = st["entered"] or {}
        return ent.get("stage") == st["stage"] and ent.get("visit") == st["visit"]
    last = st["history"][-1] if st["history"] else None
    return bool(last) and last["stage"] == st["stage"] and last["visit"] == st["visit"]


def prepare_continue(st, sid, visit):
    """For an agent stage re-entered by resume: continue the last Claude session when the last attempt was cut off
    (STALLED, LIMIT, TIMEOUT) and has a session id; otherwise the next attempt starts fresh with a handoff note.
    For a split stage this is about the part that runs next (the lead plan, a package or the lead check)."""
    try:
        stage = stage_of(st, sid)
    except fm.WorkboyError:
        return
    part = current_part(st, sid, visit)
    h = last_entry(st, sid)
    if part:   # the newest attempt of that part (a package that has not started yet has none: it starts fresh)
        h = next((x for x in reversed(st["history"]) if x["stage"] == sid and x.get("package") == part), None)
    if stage["kind"] != "agent" or not h or h["visit"] != visit or h.get("package") != part:
        return
    cont = {"stage": sid, "visit": visit}
    if part:
        cont["package"] = part
    if h.get("session_id") and h["verdict"] in CONTINUE_VERDICTS:
        st["continue"] = dict(cont, session=h["session_id"],
                              why=f"it ended {h['verdict']} and the run was parked, then resumed")
        return
    step = {"stage": sid, "visit": visit, "log": h.get("log") or "", "package": part,
            "dir": step_dir(rdir(st["common"], st["slug"]), sid, visit, part)}
    if h["verdict"] == "BAD_PLAN":
        lead = (f"A previous attempt of this stage reported PLANNED but its plan was refused: {h.get('note')}. You are a "
                f"new attempt: write a valid plan, or do the work yourself if it fits one session.")
    else:
        lead = f"A previous attempt of this stage ended {h['verdict']} and the run was parked. You are a new attempt: finish the job."
    write_handoff(st, step, lead)
    st["continue"] = dict(cont, session=None, why=f"it ended {h['verdict']}")


def cmd_resume(args, profile):
    common = locate(args)
    slug = fm.validate_slug(args.slug)
    if loop_alive(common, slug):
        fm.say(f"run '{slug}': the loop is already running, so there is nothing to resume. If it looks stuck (or is "
               f"waiting for a usage limit you want to skip), run: workboy retry {slug}")
        return 0
    import heal   # repair what a script can first (run record, state file, worktree, containers); never uncommitted work
    heal.heal_run_before(common, slug, ai=getattr(args, "heal_ai", False))
    st = load_state(common, slug)
    if st["status"] == "done":
        fm.say(f"run '{slug}' is already done")
        return 0
    if st["status"] == "parked":
        unpark(st)
    elif st["status"] == "stopped":
        st["status"] = st.get("stopped_from") or "running"
    st["stop"] = False
    st["loop"] = None   # the old loop's process; the new loop writes its own (status.json never shows a stale one)
    save_state(st)
    spawn_loop(common, slug)
    fm.say(f"run '{slug}' resumed from {st['status']} at stage {st['stage']}")
    return 0


def unpark(st, fresh=False):
    """A parked run goes on: the parked visit runs again when it was entered, and the counters that parked it start
    over (deaths, stalls, the no-progress clock). `fresh` (workboy retry) also gives back what would park it again at
    once: one more visit when the visit limit parked it, and another manager round and judgement nudge for a question."""
    # the step that runs next: the visit's, or for a split stage its current package or lead check
    key = step_key(st["stage"], st["visit"], current_part(st, st["stage"], st["visit"]) if st["stage"] else None)
    st["budget_waive"] = over_budget(st)
    if fresh and st.get("park_kind") == "max_visits" and st.get("stage"):
        try:
            stage = stage_of(st, st["stage"])
            stage["max_visits"] = max(stage["max_visits"], st["visits"].get(stage["id"], 0) + 1)
            fm.say(f"stage {stage['id']} may now run {stage['max_visits']} times (one more visit than it had)")
        except fm.WorkboyError:
            pass
    if fresh:
        for name in ("manager_calls", "nudges"):
            (st.get(name) or {}).pop(key, None)
    if reenters_visit(st):
        st["rerun"] = True   # the visit that parked runs again; launch does not count a new one
        prepare_continue(st, st["stage"], st["visit"])
    st["status"] = "running"
    st["park_reason"] = None
    st["park_kind"] = None
    st["died"] = {k: v for k, v in st["died"].items() if k != key}
    st.setdefault("stalls", {}).pop(key, None)
    if key in st.setdefault("progress", {}):
        st["progress"][key]["idle"] = 0.0   # the owner looked at it: the no-progress clock starts again


def cmd_approve(args, profile):
    common = locate(args)
    slug = fm.validate_slug(args.slug)
    st = load_state(common, slug)
    wf = st.get("waiting_for") or {}
    if st["status"] != "waiting" or wf.get("kind") != "approve":
        raise fm.WorkboyError(f"run '{slug}' is not waiting at a gate (status {st['status']})")
    with open(os.path.join(rdir(common, slug), "inbox", "approve"), "w") as f:
        f.write("approve\n")
    start_loop_if_needed(common, slug)
    fm.say("approved")
    return 0


def cmd_answer(args, profile):
    common = locate(args)
    slug = fm.validate_slug(args.slug)
    st = load_state(common, slug)
    wf = st.get("waiting_for") or {}
    if st["status"] != "waiting" or wf.get("kind") != "answer":
        raise fm.WorkboyError(f"run '{slug}' is not waiting for an answer (status {st['status']})")
    text = args.text
    if text.startswith("@"):
        try:
            with open(text[1:]) as f:
                text = f.read()
        except OSError as e:
            raise fm.WorkboyError(f"cannot read answer file: {e}")
    if not text.strip():
        raise fm.WorkboyError("the answer is empty")
    with open(os.path.join(rdir(common, slug), "inbox", "answer"), "w") as f:
        f.write(text)
    start_loop_if_needed(common, slug)
    fm.say("answer stored; the step will rerun")
    return 0


# ---------------------------------------------------------------- workboy retry (build runs)

RECENT_S = 120   # a step whose log was written this recently is working, not stuck: retry needs --force to stop it


def proc_argv(pid):
    try:
        with open(f"/proc/{pid}/cmdline", "rb") as f:
            return [a.decode("utf-8", "replace") for a in f.read().split(b"\0") if a]
    except OSError:
        return []


def proc_running(pid, boot=None):
    """True while `pid` is a live (not zombie) process of this boot."""
    if not isinstance(pid, int) or pid <= 1 or (boot and boot != boot_id()):
        return False
    try:
        os.kill(pid, 0)
        with open(f"/proc/{pid}/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[0] != "Z"
    except (OSError, IndexError):
        return False


def loop_pid(st):
    """The pid of the run's loop when the process recorded in the state really is this run's loop, else None."""
    lp = st.get("loop") or {}
    pid = lp.get("pid")
    if not proc_running(pid, lp.get("boot")):
        return None
    argv = proc_argv(pid)
    return pid if "_loop" in argv and st["common"] in argv and st["slug"] in argv else None


def wait_until(test, seconds):
    end = now() + seconds
    while now() < end:
        if test():
            return True
        time.sleep(0.05)
    return test()


def stop_loop(common, slug, pid):
    """Stop the run's loop and what it started in its own process group (a manager call); never a step, which runs in
    a session of its own. SIGTERM first (the loop cleans up), SIGKILL when it is still there after 10 seconds."""
    try:
        pgid = os.getpgid(pid)
    except OSError:
        return True
    target = (lambda sig: os.killpg(pgid, sig)) if pgid not in (os.getpgid(0), 0, 1) else (lambda sig: os.kill(pid, sig))
    for sig, secs in ((signal.SIGTERM, 10), (signal.SIGKILL, 5)):
        try:
            target(sig)
        except OSError:
            pass
        if wait_until(lambda: not loop_alive(common, slug), secs):
            return True
    return False


def newest_mtime(paths):
    best = 0.0
    for p in paths:
        try:
            best = max(best, os.path.getmtime(p))
        except (OSError, TypeError):
            pass
    return best


def abandon_step(st, step):
    """`workboy retry` stopped a stuck step: recorded like a stall (the next attempt continues its Claude session or
    starts from a handoff), but not counted towards the stall limit."""
    stage = stage_of(st, step["stage"])
    h = history_entry(st, step, "STALLED", estimate(step), head_of(fm.load_run(st["common"], st["slug"])["path"]))
    st["step"] = None
    st["rerun"] = True
    if stage["kind"] == "agent":
        write_handoff(st, step, "A previous attempt of this stage looked stuck and was stopped by `workboy retry`. You "
                                "are a new attempt: finish the job.")
        st["continue"] = {"stage": step["stage"], "visit": step["visit"], "session": h.get("session_id"),
                          "why": "it looked stuck and the owner ran workboy retry"}
        if step.get("package"):
            st["continue"]["package"] = step["package"]
    event(st, f"workboy retry stopped the stuck step {part_label(step['stage'], step['visit'], step.get('package'))}")


def waiting_help(st):
    """What a run waiting for the owner needs, and the exact command."""
    wf = st.get("waiting_for") or {}
    repo = runstatus.repo_path_of(st["common"])
    if wf.get("kind") == "approve":
        return (f"run '{st['slug']}' is waiting for your approval at the gate '{st.get('stage')}'. When you are happy "
                f"with the work so far, run:\n  workboy run approve {st['slug']} --repo {repo}")
    q = runsdoc.question_text(wf, 2000) or f"(see {wf.get('file')})"
    return (f"run '{st['slug']}' is waiting for your answer to a question from stage '{wf.get('stage')}':\n  {q}\n"
            f"Answer it with:\n  workboy run answer {st['slug']} \"your answer\" --repo {repo}\n"
            f"(or put a long answer in a file and run: workboy run answer {st['slug']} @answer.md --repo {repo})")


def cmd_retry(args, profile=None):
    """Get a build run going again, whatever it is stuck on. See commands.md, `workboy retry`."""
    common = locate(args)
    slug = fm.validate_slug(args.slug)
    force = bool(getattr(args, "force", False))
    if not os.path.isfile(state_path(common, slug)):
        raise fm.WorkboyError(f"run '{slug}' has no pipeline state, so there is nothing to retry; "
                              f"repair its files with: workboy heal {slug}")
    st = load_state(common, slug)
    try:
        rec = fm.load_run(common, slug)
    except fm.WorkboyError:
        rec = {}
    if rec.get("status") == "closed":
        fm.say(f"run '{slug}' is closed (finished and cleaned up); there is nothing to retry")
        return 0
    if st["status"] == "done":
        fm.say(f"run '{slug}' is done; all its stages finished, so there is nothing to retry")
        return 0
    if st["status"] == "waiting" and (st.get("waiting_for") or {}).get("kind") in ("approve", "answer"):
        fm.say(waiting_help(st))
        return 0

    killed_step = None
    if loop_alive(common, slug):
        if st["status"] in TERMINAL and wait_until(lambda: not loop_alive(common, slug), 5):
            pass   # it was just ending by itself
        else:
            pid = loop_pid(st)
            if pid is None:
                raise fm.WorkboyError(f"run '{slug}': its loop (the background process that drives it) is running, but "
                                      f"the state does not say which process it is, so it was not stopped. Stop it with "
                                      f"`workboy run stop {slug}`, wait until `workboy run status {slug}` says the loop is "
                                      f"not running, then run `workboy retry {slug}` again")
            step = st.get("step")
            live_step = bool(step) and step_alive(step)
            if st["status"] == "paused":
                why = "it was waiting for the usage limit"
            elif live_step:
                quiet = now() - newest_mtime([step.get("log")])
                label = part_label(step['stage'], step['visit'], step.get('package'))
                cmd, running = last_command(step)
                seen = f" Its {'running' if running else 'last'} command: {cmd}." if cmd else ""
                if quiet < RECENT_S and not force:
                    fm.say(f"run '{slug}' is working: step {label} wrote to its log {int(quiet)} seconds ago, so it does "
                           f"not look stuck.{seen} Retrying now would stop that work. If you are sure it is stuck, run: "
                           f"workboy retry {slug} --force")
                    return 1
                if running and not force:
                    # a quiet log with a command still running is often a long test run, not a stuck step
                    fm.say(f"run '{slug}': step {label} has written nothing to its log for {fmt_dur(quiet)}, but a "
                           f"command it started is still running: {cmd}. That can be a long test run rather than a stuck "
                           f"step, and retrying now would stop it. If you are sure it is stuck, run: "
                           f"workboy retry {slug} --force")
                    return 1
                why = f"its step had written nothing for {fmt_dur(quiet)}" + (f" (last command: {cmd})" if cmd else "")
            else:
                rd = rdir(common, slug)
                mlogs = [os.path.join(rd, "steps", n, "log") for n in os.listdir(os.path.join(rd, "steps"))
                         if n.startswith("manager-")] if os.path.isdir(os.path.join(rd, "steps")) else []
                quiet = now() - newest_mtime(mlogs + [state_path(common, slug)])
                if quiet < RECENT_S and not force:
                    fm.say(f"run '{slug}': its loop changed something {int(quiet)} seconds ago (it may be between two "
                           f"steps or asking the manager a question), so it does not look stuck. If you are sure it is, "
                           f"run: workboy retry {slug} --force")
                    return 1
                why = f"the loop had done nothing for {fmt_dur(quiet)}"
            if not stop_loop(common, slug, pid):
                raise fm.WorkboyError(f"run '{slug}': its loop (process {pid}) did not stop; stop it by hand with "
                                      f"`kill -9 {pid}`, then run `workboy retry {slug}` again")
            fm.say(f"stopped the run's loop ({why})")
            st = load_state(common, slug)
            step = st.get("step")
            if live_step and step and step_alive(step) and not os.path.isfile(os.path.join(step["dir"], "result.json")):
                kill_step(step)
                killed_step = step
                fm.say(f"stopped the stuck step {part_label(step['stage'], step['visit'], step.get('package'))} "
                       f"(process {step['pid']})")

    import heal   # repair what a script can first (run record, state file, worktree, containers); never uncommitted work
    heal.heal_run_before(common, slug, ai=getattr(args, "heal_ai", False))
    st = load_state(common, slug)
    if killed_step and st.get("step") and st["step"].get("pid") == killed_step["pid"]:
        abandon_step(st, st["step"])
    was = st["status"]
    if was == "paused" or (was == "stopped" and st.get("stopped_from") == "paused"):
        st["status"] = "running"
        st["pause_until"] = None
        st.pop("pause_account", None)
        event(st, "workboy retry: not waiting for the usage limit any longer; carrying on")
    elif was == "parked":
        unpark(st, fresh=True)
    elif was == "stopped":
        st["status"] = st.get("stopped_from") or "running"
    elif was == "waiting":   # waiting for something this command does not know: leave it to the loop
        pass
    st["stopped_from"] = None
    st["stop"] = False
    done_inbox(st, "stop")   # a stop asked for before: the owner wants it going now
    st["loop"] = None
    save_state(st)
    spawn_loop(common, slug)
    fm.say(f"run '{slug}' started again from {was} at stage {st['stage'] or '-'}; follow it with: workboy run watch {slug}")
    return 0

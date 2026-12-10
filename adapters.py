"""Model adapters for workboy stages.

An adapter is a module-level object with one method:

    run(spec: dict) -> dict

`spec` is the step's spec.json (a plain dict). Keys an adapter may use:
    slug, visit, attempt        run name, visit number of the stage, 0-based rerun count of this visit
    stage                       the whole stage table of the pipeline (id, category, model, skills, ...)
    category, model, skills     passed through from the stage; the adapter picks the model from `category`
                                unless `model` is set
    prompt_file                 path of the rendered prompt (placeholders already filled in)
    context                     list of absolute file paths the worker is given up front
    outputs                     absolute paths that must exist afterwards
    report_path                 absolute path of the report the worker must write; its first line is
                                `STATUS: DONE|BLOCKED|QUESTION`, optionally `VERDICT: PASS|FINDINGS` next
    worktree, run_dir, step_dir directories (the process is started with the worktree as cwd)
    budget_usd, timeout_s       limits for the step; timeout_s is None unless the stage sets one (the engine then
                                watches the step for stalls instead of a wall clock)
    tools, role                 worker | readonly (the tool preset); worker | manager (the kind of step)
    resume_session              session id to continue (adapters that cannot resume ignore it): with the newest
                                answer, or after a stall / usage limit / timeout when resume_note is set
    resume_note                 why the session is continued (None when it continues with an answer)
    escalation_file             path of a note about the failed earlier attempt (set when the stage escalated)
    answers_mode                owner | judgement | manager
    answers                     [{"question": str, "answer": str}] already given for this visit
    head_before                 git head of the worktree before this step
    package                     for a split stage: None (the lead plan), a package id, or "integrate" (the lead check)
    outbox                      name of the step's outbox folder (the adapter's staging place for its report)
    copy_back                   [[staged path, real path]]: further files the worker writes in its outbox, copied into
                                place afterwards (the lead plan's plan file)
    planned_ok                  true for the lead plan of a split stage: `STATUS: PLANNED` is allowed too

It returns a dict:
    exit_code    int, the worker process exit code (0 means it ended normally)
    text         str, the worker's final text (kept in result.json)
    cost         float, USD spent by this step (0.0 when unknown)
    session_id   str or None
    model        str or None, the model actually used
    limit_reset  epoch seconds (float) or None; set when the worker hit a usage limit. The engine then
                 pauses until that time and reruns the same step without counting a visit.

The adapter must write the report file itself (the worker does, following the prompt). The engine never
trusts the exit code for the outcome: only the report decides. A process that dies without returning
leaves no result.json and the engine treats the step as DIED.
"""

import json
import os
import sys
import time


class AdapterError(Exception):
    pass


AVAILABLE = ("fake", "claude")
PLANNED = ("opencode",)   # built in a later phase


def known(name):
    return name in AVAILABLE or name in PLANNED


def available(name):
    return name in AVAILABLE


def get(name):
    if name == "fake":
        return FakeAdapter()
    if name == "claude":
        import claude_adapter
        return claude_adapter.ClaudeAdapter()
    if name in PLANNED:
        raise AdapterError(f"adapter '{name}' is not built yet")
    raise AdapterError(f"unknown adapter '{name}'")


class FakeAdapter:
    """Scripted adapter for tests. WORKBOY_FAKE_SCRIPT names a JSON file:

        {"<stage id>": [ <visit 1>, <visit 2>, ... ]}

    A visit entry is an action dict, or a list of action dicts (one per attempt of that visit: attempt 0
    first, then reruns after a death, a usage-limit pause or an answer). Past the end, the last entry
    repeats. A stage missing from the script just ends DONE. A package step of a split stage reads "<stage>/<package>"
    instead (and the lead check "<stage>/integrate"); missing ones end DONE too. Action keys:
        files        {path: text}   written first; relative paths are in the worktree, {run} is expanded
        status       DONE (default) | BLOCKED | QUESTION | PLANNED
        verdict      PASS | FINDINGS (optional)
        body         text under the header lines of the report (the question text for QUESTION)
        report_text  the whole report verbatim (to test malformed reports)
        no_report    true: write no report
        cost         float
        exit_code    int, default 0
        die          true: exit at once without a result
        limit_in     seconds: report a usage limit that resets in that many seconds (no report)
        sleep        seconds to wait before anything else (for timeout and stall tests)
        stream       list of stream-json events printed to the step's log first (as the Claude CLI would)
        child        seconds: run `sh -c "sleep N; true"` and wait for it (a worker busy in a child process)
        dump_env     path (`{run}` expanded): write the worker's WORKBOY_* environment there, one NAME=value per line
        dump_category path: write the category the engine handed this step
    """

    def run(self, spec):
        path = os.environ.get("WORKBOY_FAKE_SCRIPT")
        script = {}
        if path:
            with open(path) as f:
                script = json.load(f)
        name = spec["stage"]["id"] + (f"/{spec['package']}" if spec.get("package") else "")
        entry = script.get(name, {})
        if isinstance(entry, list):
            entry = entry[min(spec["visit"] - 1, len(entry) - 1)] if entry else {}
        return self._act(spec, entry)

    def _act(self, spec, action):
        # a visit entry may itself be a list of per-attempt actions; run() hands it over as a list
        if isinstance(action, list):
            action = action[min(spec["attempt"], len(action) - 1)] if action else {}
        for e in action.get("stream") or []:
            print(json.dumps(e), flush=True)
        if action.get("child"):
            import subprocess
            subprocess.run(["sh", "-c", f"sleep {float(action['child'])}; true"])
        if action.get("sleep"):
            time.sleep(float(action["sleep"]))
        if action.get("die"):
            sys.stdout.flush()
            os._exit(3)
        if action.get("dump_env"):
            p = action["dump_env"].replace("{run}", spec["run_dir"])
            with open(p, "w") as f:
                f.write("".join(f"{k}={v}\n" for k, v in sorted(os.environ.items()) if k.startswith("WORKBOY_")))
        if action.get("dump_category"):
            with open(action["dump_category"].replace("{run}", spec["run_dir"]), "w") as f:
                f.write(str(spec.get("category")))
        for rel, text in (action.get("files") or {}).items():
            rel = rel.replace("{run}", spec["run_dir"])
            p = rel if os.path.isabs(rel) else os.path.join(spec["worktree"], rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w") as f:
                f.write(text)
        pk = f"-{spec['package']}" if spec.get("package") else ""
        res = {"exit_code": int(action.get("exit_code", 0)), "text": "fake done", "cost": float(action.get("cost", 0.01)),
               "session_id": f"fake-{spec['stage']['id']}-{spec['visit']}{pk}-{spec['attempt']}", "model": "fake",
               "limit_reset": None}
        if action.get("limit_in") is not None:
            res["limit_reset"] = time.time() + float(action["limit_in"])
            res["text"] = "usage limit reached"
            return res
        if not action.get("no_report"):
            if "report_text" in action:
                text = action["report_text"]
            else:
                text = f"STATUS: {action.get('status', 'DONE')}\n"
                if action.get("verdict"):
                    text += f"VERDICT: {action['verdict']}\n"
                text += "\n" + action.get("body", "fake report") + "\n"
            os.makedirs(os.path.dirname(spec["report_path"]), exist_ok=True)
            with open(spec["report_path"], "w") as f:
                f.write(text)
        return res

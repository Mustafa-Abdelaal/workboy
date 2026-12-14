"""Live cost, stall check instead of wall-clock timeouts, no-progress ceiling, and `resume` re-entering a parked visit.
Real runs with the fake adapter in scratch repos; no Docker, no model."""

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import claude_adapter as ca  # noqa: E402
import engine  # noqa: E402
import workboy  # noqa: E402
from test_engine import EngineCase, git, read  # noqa: E402

PRICES = {"default": {"input": 15.0, "cache_write": 30.0, "cache_read": 1.5, "output": 75.0},
          "sonnet": {"input": 2.0, "cache_write": 4.0, "cache_read": 0.1, "output": 10.0},
          "haiku": {"input": 0.1, "cache_write": 0.2, "cache_read": 0.01, "output": 0.5}}


def stream(session="sess-1", model="claude-sonnet-5-5", cw=100000, mid="m1"):
    """What the Claude CLI writes first: the init event and one assistant message whose usage costs cw * $4/M."""
    return [{"type": "system", "subtype": "init", "session_id": session, "model": model},
            {"type": "assistant", "session_id": session,
             "message": {"id": mid, "model": model, "content": [],
                         "usage": {"input_tokens": 0, "cache_creation_input_tokens": cw, "cache_read_input_tokens": 0,
                                   "output_tokens": 0}}}]


def lines(*events):
    return "".join(json.dumps(e) + "\n" for e in events)


def assistant(mid, model="claude-sonnet-5-5", cw=0, cr=0, inp=0, out=0, text=""):
    content = [{"type": "text", "text": text}] if text else []
    return {"type": "assistant", "message": {"id": mid, "model": model, "content": content,
                                             "usage": {"input_tokens": inp, "cache_creation_input_tokens": cw,
                                                       "cache_read_input_tokens": cr, "output_tokens": out}}}


class Meter(unittest.TestCase):
    def test_usage_once_per_message_and_result_replaces_the_estimate(self):
        m = ca.new_meter()
        ca.meter_feed(m, lines({"type": "system", "subtype": "init", "session_id": "S", "model": "claude-sonnet-5-5"},
                               assistant("a", cw=1_000_000, cr=1_000_000),     # $4 + $0.10
                               assistant("a", cw=1_000_000, cr=1_000_000),     # a second block of the same message
                               assistant("b", inp=1_000_000, text="x" * 400)), PRICES)   # $2 + 100 tokens * $10/M
        self.assertAlmostEqual(m["cost"], 4.1 + 2.0 + 0.001)
        self.assertEqual((m["session"], m["model"]), ("S", "claude-sonnet-5-5"))
        ca.meter_feed(m, lines({"type": "result", "total_cost_usd": 5.0}), PRICES)
        self.assertAlmostEqual(m["cost"], 5.0)                                # the CLI's own total wins
        ca.meter_feed(m, lines(assistant("c", model="claude-haiku-5-5", cw=1_000_000)), PRICES)
        self.assertAlmostEqual(m["cost"], 5.2)                                # a second call after the first ended
        ca.meter_feed(m, lines(assistant("b", text="y" * 4000)), PRICES)      # a late block of a counted message
        self.assertAlmostEqual(m["cost"], 5.2 + 0.01)

    def test_unknown_model_is_priced_high_and_garbage_is_ignored(self):
        m = ca.meter_feed(ca.new_meter(), "not json\n[1,2]\n" + lines(assistant("a", model="gpt-x", cw=1_000_000)), PRICES)
        self.assertAlmostEqual(m["cost"], 30.0)
        self.assertEqual(ca.price_for("claude-opus-9", {})["output"], ca.FALLBACK_PRICE["output"])   # no table at all
        self.assertEqual(ca.price_for("claude-haiku-5-5", ca.prices())["cache_read"], 0.01)       # models.toml

    def test_incremental_read_keeps_a_half_written_line_for_later(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            f.write("--- claude -p ... ---\n" + lines(assistant("a", cw=1_000_000)))
            whole = lines(assistant("b", cw=1_000_000))
            f.write(whole[:20])
        m = ca.meter_read(ca.new_meter(), f.name, PRICES)
        self.assertAlmostEqual(m["cost"], 4.0)
        with open(f.name, "a") as g:
            g.write(whole[20:])
        ca.meter_read(m, f.name, PRICES)
        ca.meter_read(m, f.name, PRICES)                                      # nothing new: nothing counted twice
        self.assertAlmostEqual(m["cost"], 8.0)
        self.assertEqual(m["offset"], os.path.getsize(f.name))
        os.remove(f.name)


class Processes(unittest.TestCase):
    def test_descendants_by_depth(self):
        kids = {1: [2], 2: [3, 4], 4: [5]}
        self.assertEqual(sorted(engine.descendants(1, kids)), [2, 3, 4, 5])
        self.assertEqual(sorted(engine.worker_children(1, kids)), [3, 4, 5])  # the worker itself (2) does not count
        self.assertEqual(engine.worker_children(1, {1: [2]}), [])

    def test_real_proc_walk_sees_a_grandchild(self):
        p = subprocess.Popen(["sh", "-c", "sleep 3; true"])
        try:
            time.sleep(0.2)
            kids = engine.proc_children()
            self.assertIn(p.pid, kids.get(os.getpid(), []))
            self.assertTrue(engine.worker_children(os.getpid(), kids))        # the sleep below the sh
        finally:
            p.kill()
            p.wait()


class HealthCase(EngineCase):
    stall_env = True   # a stall after 2 s of quiet log (more than a step's start-up); children keep a step alive 60 s

    def setUp(self):
        super().setUp()
        if self.stall_env:
            os.environ.update(WORKBOY_HEALTH_S="0", WORKBOY_STALL_S="2", WORKBOY_STALL_CHILD_S="60")

    def resume(self, slug):
        for _ in range(200):
            if not engine.loop_alive(self.common, slug):
                break
            time.sleep(0.05)
        rc, out, err = self.workboy("run", "resume", slug, "--repo", self.repo)
        self.assertEqual(rc, 0, err)
        return out

    def plain(self, sid, extra=""):
        """An agent stage with no timeout_s (the default of the PMS pipeline now)."""
        return f'''
            [[stage]]
            id = "{sid}"
            kind = "agent"
            adapter = "fake"
            category = "implement"
            prompt = "prompts/implement.md"
            {extra}
        '''


class Timeouts(HealthCase):
    stall_env = False

    def test_agent_and_shell_have_no_wall_clock_unless_set(self):
        p = self.pipeline('''
            [[stage]]
            id = "a"
            kind = "agent"
            adapter = "fake"
            category = "implement"
            prompt = "prompts/implement.md"

            [[stage]]
            id = "s"
            kind = "shell"
            cmd = "true"

            [[stage]]
            id = "s2"
            kind = "shell"
            cmd = "true"
            timeout_s = 99

            [[stage]]
            id = "pub"
            kind = "publish"

            [[stage]]
            id = "land"
            kind = "publish"
            mode = "land"
        ''')
        stages = {s["id"]: s for s in engine.load_pipeline(p)["stages"]}
        self.assertIsNone(stages["a"]["timeout_s"])
        self.assertIsNone(stages["s"]["timeout_s"])
        self.assertEqual(stages["s2"]["timeout_s"], 99)
        self.assertEqual(stages["pub"]["timeout_s"], 300)
        self.assertEqual(stages["land"]["timeout_s"], 1800)
        stages = {s["id"]: s for s in engine.load_pipeline(p, ["a.timeout_s=120"])["stages"]}
        self.assertEqual(stages["a"]["timeout_s"], 120.0)
        with self.assertRaises(workboy.WorkboyError):
            engine.load_pipeline(self.pipeline(self.agent("a", timeout=0)))

    def test_pms_pipeline_has_no_stage_timeouts(self):
        import tomllib
        with open(os.path.join(HERE, "pipelines", "pms-feature.toml"), "rb") as f:
            raw = tomllib.load(f)
        self.assertEqual([s["id"] for s in raw["stage"] if "timeout_s" in s], [])

    def test_the_step_gets_no_timeout_and_the_adapter_passes_none(self):
        p = self.pipeline('''
            [[stage]]
            id = "a"
            kind = "agent"
            adapter = "fake"
            category = "implement"
            prompt = "prompts/implement.md"
        ''')
        self.start("nt", p)
        self.wait("nt", ("done",))
        spec = json.loads(read(os.path.join(engine.rdir(self.common, "nt"), "steps", "a-1", "spec.json")))
        self.assertIsNone(spec["timeout_s"])

    def run_adapter(self, **kw):
        tmp = tempfile.mkdtemp(dir=self.tmp)
        pf = os.path.join(tmp, "prompt.md")
        with open(pf, "w") as f:
            f.write("do it")
        spec = {"run_dir": os.path.join(tmp, "run"), "worktree": tmp, "report_path": os.path.join(tmp, "run", "r.md"),
                "stage": {"id": "build", "category": "test-write"}, "category": "test-write", "skills": [], "context": [],
                "answers": [], "answers_mode": "owner", "role": "worker", "step_dir": os.path.join(tmp, "step"),
                "prompt_file": pf, "profile": "scratch", "common": self.common, "slug": "x", "visit": 1}
        spec.update(kw)
        os.makedirs(spec["step_dir"])
        calls = []

        def invoke(_self, spec_, cmd, prompt, timeout):
            calls.append((cmd, prompt, timeout))
            return {"text": "", "cost": 0.5, "error": False, "subtype": "success", "session_id": "S1", "model": "m",
                    "turns": 1, "denials": [], "limit": False, "reset": None, "exit_code": 0, "timed_out": False}
        with mock.patch.object(ca.ClaudeAdapter, "invoke", invoke), \
                mock.patch.object(workboy, "load_run", return_value={"path": tmp}), \
                mock.patch.dict(os.environ, {"WORKBOY_STATE_DIR": os.path.join(tmp, "state")}):
            ca.ClaudeAdapter().run(spec)
        return calls

    def test_claude_call_has_no_timeout_and_continues_a_stalled_session(self):
        calls = self.run_adapter(timeout_s=None, resume_session="S0", resume_note="it stalled: quiet for 20m")
        cmd, prompt, timeout = calls[0]
        self.assertIsNone(timeout)
        self.assertEqual(cmd[cmd.index("--resume") + 1], "S0")
        self.assertIn("stopped before it finished (it stalled: quiet for 20m)", prompt)
        cmd, prompt, timeout = self.run_adapter(timeout_s=100)[0]
        self.assertEqual(timeout, 95.0)                                    # an explicit stage timeout still applies
        self.assertNotIn("--resume", cmd)
        self.assertNotIn("--resume", self.run_adapter(resume_session="S0")[0][0])   # a session alone is not continued

    def test_a_session_idle_past_fifty_minutes_is_not_resumed(self):
        old = time.time() - ca.COLD_RESUME_S - 60
        ans = [{"question": "Which fee?", "answer": "the flat one"}]
        cmd, prompt, _ = self.run_adapter(resume_session="S0", answers=ans, resume_last_active=old)[0]
        self.assertNotIn("--resume", cmd)
        self.assertIn("## Where you left off", prompt)
        self.assertIn("Which fee?", prompt)
        self.assertIn("the flat one", prompt)
        self.assertIn("`git status`", prompt)
        self.assertIn("do it", prompt)                                     # the stage's own prompt, as on a first start
        self.assertNotIn("## Questions already answered", prompt)         # the answer is not given twice
        cmd, prompt, _ = self.run_adapter(resume_session="S0", resume_note="it stalled", resume_last_active=old)[0]
        self.assertNotIn("--resume", cmd)
        self.assertIn("It was stopped before it finished: it stalled.", prompt)

    def test_a_recent_session_is_still_resumed(self):
        recent = time.time() - ca.COLD_RESUME_S + 120
        cmd, prompt, _ = self.run_adapter(resume_session="S0", answers=[{"question": "Q", "answer": "A"}],
                                          resume_last_active=recent)[0]
        self.assertEqual(cmd[cmd.index("--resume") + 1], "S0")
        self.assertIn("Your question was answered", prompt)

    def test_explicit_timeout_parks_and_resume_continues_the_session(self):
        p = self.pipeline(self.agent("a", timeout=1))
        self.script({"a": [[{"stream": stream("sess-t"), "sleep": 30}, {}]]})
        self.start("tmo", p)
        st = self.wait("tmo", ("parked",))
        self.assertEqual(self.verdicts("tmo"), [("a", 1, "TIMEOUT")])
        self.assertEqual(st["history"][0]["session_id"], "sess-t")
        self.assertAlmostEqual(st["history"][0]["cost"], 0.4)              # the killed step's estimate is kept
        self.assertEqual(st["park_kind"], "no_route")
        self.resume("tmo")
        st = self.wait("tmo", ("done",))
        self.assertEqual(self.verdicts("tmo"), [("a", 1, "TIMEOUT"), ("a", 1, "DONE")])
        spec = json.loads(read(os.path.join(engine.rdir(self.common, "tmo"), "steps", "a-1", "spec.json")))
        self.assertEqual(spec["resume_session"], "sess-t")


class Stalls(HealthCase):
    """A step whose log stops growing is killed and the same visit runs again."""

    def test_stall_relaunches_the_same_visit_continuing_the_session_with_its_cost(self):
        self.script({"a": [[{"stream": stream("sess-1"), "sleep": 60}, {}]]})
        self.start("st1", self.pipeline(self.plain("a")))
        st = self.wait("st1", ("done",))
        self.assertEqual(self.verdicts("st1"), [("a", 1, "STALLED"), ("a", 1, "DONE")])
        self.assertEqual(st["visits"], {"a": 1})                           # no new visit counted
        h = st["history"][0]
        self.assertEqual(h["session_id"], "sess-1")
        self.assertAlmostEqual(h["cost"], 0.4)
        self.assertAlmostEqual(engine.spend(st), 0.41)                    # the budget sees the stalled step's money
        spec = json.loads(read(os.path.join(engine.rdir(self.common, "st1"), "steps", "a-1", "spec.json")))
        self.assertEqual(spec["resume_session"], "sess-1")
        self.assertIn("stalled", spec["resume_note"])
        events = read(os.path.join(engine.rdir(self.common, "st1"), "events.log"))
        self.assertIn("a visit 1 stalled: its log did not grow", events)
        self.assertIn("continuing session sess-1", events)
        self.assertEqual(st["stalls"], {})                                 # the row ended with a normal end

    def test_stall_without_a_session_starts_fresh_with_a_handoff(self):
        self.script({"a": [[{"sleep": 60}, {}]]})
        self.start("st2", self.pipeline(self.plain("a")))
        self.wait("st2", ("done",))
        spec = json.loads(read(os.path.join(engine.rdir(self.common, "st2"), "steps", "a-1", "spec.json")))
        self.assertIsNone(spec["resume_session"])
        self.assertIn("stalled", read(spec["escalation_file"]))

    def test_three_stalls_in_a_row_park_and_resume_continues_the_last_session(self):
        s = {"stream": stream("sess-9"), "sleep": 60}
        self.script({"a": [[s, s, s, {}]]})
        self.start("st3", self.pipeline(self.plain("a")))
        st = self.wait("st3", ("parked",))
        self.assertEqual([v for _, _, v in self.verdicts("st3")], ["STALLED"] * 3)
        self.assertEqual(st["park_kind"], "stalled")
        self.assertIn("stalled 3 times in a row", st["park_reason"])
        self.assertAlmostEqual(engine.spend(st), 1.2)
        self.resume("st3")
        st = self.wait("st3", ("done",))
        self.assertEqual(st["visits"], {"a": 1})
        spec = json.loads(read(os.path.join(engine.rdir(self.common, "st3"), "steps", "a-1", "spec.json")))
        self.assertEqual(spec["resume_session"], "sess-9")

    def test_a_quiet_step_with_a_child_process_is_alive(self):
        os.environ["WORKBOY_STALL_S"] = "3"                               # more than a slow start of the step process
        self.script({"a": [{"stream": [{"type": "system"}], "child": 4.5}]})   # quiet longer than that, with a child
        self.start("st4", self.pipeline(self.plain("a")))
        self.wait("st4", ("done",))
        self.assertEqual(self.verdicts("st4"), [("a", 1, "DONE")])

    def test_quiet_time_after_a_child_ends_counts_from_its_end(self):
        step = {"stage": "a", "visit": 1, "pid": 4242, "log": "/nonexistent", "health": {"at": 0.0, "size": 0, "grown": 0.0}}
        stage = {"id": "a", "kind": "shell"}
        t = [7200.0]
        kids = [[4244]]
        stalled = []
        os.environ.update(WORKBOY_STALL_S="1200", WORKBOY_STALL_CHILD_S="5400", WORKBOY_HEALTH_S="30")
        with mock.patch.object(engine, "now", lambda: t[0]), \
                mock.patch.object(engine, "worker_children", lambda pid: kids[0]), \
                mock.patch.object(engine, "on_stall", lambda *a: stalled.append(a[3])):
            engine.check_health({}, step, stage)                 # a child for 2 hours with a quiet log: stalled
            self.assertEqual(stalled, [7200.0])
            stalled.clear()
            step["health"] = {"at": 0.0, "size": 0, "grown": 0.0}
            t[0] = 3000.0
            engine.check_health({}, step, stage)                 # a child, log quiet for 50 minutes: alive
            kids[0] = []
            for t[0] in (3030.0, 3600.0, 4170.0):                # the child ended; 19.5 minutes later still alive
                engine.check_health({}, step, stage)
            self.assertEqual(stalled, [])
            t[0] = 4230.0                                        # 20.5 minutes after the child was last seen
            engine.check_health({}, step, stage)
            self.assertEqual(stalled, [1230.0])

    def test_shell_stage_that_prints_lives_and_a_quiet_one_stalls(self):
        p = self.pipeline('''
            [[stage]]
            id = "talks"
            kind = "shell"
            host = true
            cmd = "for i in 1 2 3 4 5 6; do echo tick $i; sleep 0.4; done"

            [[stage]]
            id = "quiet"
            kind = "shell"
            host = true
            cmd = "exec sleep 30"
        ''')
        self.start("sh1", p)
        st = self.wait("sh1", ("parked",))                                 # output reaches the log as it comes
        self.assertEqual(self.verdicts("sh1"), [("talks", 1, "PASS")] + [("quiet", 1, "STALLED")] * 3)
        self.assertIn("tick 6", read(os.path.join(engine.rdir(self.common, "sh1"), "steps", "talks-1", "log")))
        self.assertEqual((st["park_kind"], st["visits"]["quiet"]), ("stalled", 1))

    def test_died_step_keeps_its_estimated_cost(self):
        os.environ["WORKBOY_STALL_S"] = "600"
        self.script({"a": [[dict(stream=stream(), die=True), {}]]})
        self.start("dc", self.pipeline(self.plain("a")))
        st = self.wait("dc", ("done",))
        self.assertEqual([h["verdict"] for h in st["history"]], ["DIED", "DONE"])
        self.assertAlmostEqual(st["history"][0]["cost"], 0.4)

    def test_over_the_stage_budget_is_killed_and_parks_resumable(self):
        os.environ["WORKBOY_STALL_S"] = "600"
        self.script({"a": [[{"stream": stream(cw=1_000_000), "sleep": 60}, {}]]})   # $4 against a $1 budget
        self.start("ob", self.pipeline(self.plain("a", "budget_usd = 1")))
        st = self.wait("ob", ("parked",))
        self.assertEqual(self.verdicts("ob"), [("a", 1, "OVER_BUDGET")])
        self.assertEqual(st["park_kind"], "stage_budget")
        self.assertAlmostEqual(st["history"][0]["cost"], 4.0)
        self.assertIn("passed its budget of $1.00", st["park_reason"])
        self.resume("ob")
        st = self.wait("ob", ("done",))
        self.assertEqual(st["visits"], {"a": 1})

    def test_writing_visit_without_worktree_change_parks_but_readonly_does_not(self):
        os.environ.update(WORKBOY_STALL_S="600", WORKBOY_IDLE_VISIT_S="1", WORKBOY_PROGRESS_S="0")
        self.script({"a": [[{"sleep": 60}, {}]], "review": [{"sleep": 2.5}]})
        self.start("np", self.pipeline(self.plain("review", 'tools = "readonly"') + self.plain("a")))
        st = self.wait("np", ("parked",))
        self.assertEqual(self.verdicts("np"), [("review", 1, "DONE"), ("a", 1, "NO_PROGRESS")])
        self.assertEqual(st["park_kind"], "no_progress")
        self.assertIn("without changing the worktree", st["park_reason"])
        self.resume("np")
        self.wait("np", ("done",))
        self.assertEqual(self.state("np")["visits"], {"review": 1, "a": 1})

    def test_fingerprint_sees_edits_of_an_already_changed_file(self):
        f = os.path.join(self.repo, "README")
        fp0 = engine.worktree_fingerprint(self.repo)
        with open(f, "w") as g:
            g.write("one\n")
        fp1 = engine.worktree_fingerprint(self.repo)
        with open(f, "w") as g:
            g.write("one two\n")                                          # porcelain still says " M README"
        fp2 = engine.worktree_fingerprint(self.repo)
        self.assertEqual(len({fp0, fp1, fp2}), 3)
        self.assertEqual(fp2, engine.worktree_fingerprint(self.repo))

    def test_status_shows_attempt_stalls_and_running_estimate(self):
        self.start("view", self.pipeline(self.plain("a")))
        st = self.wait("view", ("done",))
        t = time.time()
        st["status"], st["stage"] = "running", "a"
        st["stalls"] = {"a-1": 2}
        st["step"] = {"stage": "a", "visit": 1, "attempt": 2, "start": t - 3700, "meter": {"cost": 3.21},
                      "health": {"grown": t - 125}}
        out = engine.render(st)
        self.assertIn("running: a (visit 1, attempt 3, stalled 2 of 3) for 1h01m; log quiet for 2m05s; about $3.21 so far", out)
        r = engine.summary(st)["running"]
        self.assertEqual((r["attempt"], r["stalls"], r["estimated_cost_usd"]), (3, 2, 3.21))


class ResumeReentersTheVisit(HealthCase):
    def test_incomplete_with_max_visits_1_runs_again_on_resume(self):
        # the eta-stmt case: implement (max_visits = 1) parked INCOMPLETE; resume must not park on the visit limit
        self.script({"a": [[{"no_report": True}, {}]]})
        self.start("inc", self.pipeline(self.plain("a", "max_visits = 1")))
        st = self.wait("inc", ("parked",))
        self.assertEqual(st["park_kind"], "incomplete")
        self.resume("inc")
        st = self.wait("inc", ("done",))
        self.assertEqual(self.verdicts("inc"), [("a", 1, "INCOMPLETE"), ("a", 1, "DONE")])
        self.assertEqual(st["visits"], {"a": 1})
        spec = json.loads(read(os.path.join(engine.rdir(self.common, "inc"), "steps", "a-1", "spec.json")))
        self.assertIsNone(spec["resume_session"])                          # INCOMPLETE: a fresh attempt ...
        self.assertIn("ended INCOMPLETE", read(spec["escalation_file"]))   # ... with the handoff note

    def test_old_state_without_the_new_fields_still_reenters(self):
        self.script({"a": [[{"no_report": True}, {}]]})
        self.start("old", self.pipeline(self.plain("a")))
        self.wait("old", ("parked",))
        for _ in range(200):
            if not engine.loop_alive(self.common, "old"):
                break
            time.sleep(0.05)
        st = self.state("old")
        for k in ("park_kind", "entered", "stalls", "progress", "continue"):
            st.pop(k, None)
        engine.write_json(engine.state_path(self.common, "old"), st)
        self.resume("old")
        st = self.wait("old", ("done",))
        self.assertEqual(st["visits"], {"a": 1})

    def test_blocked_without_a_rule_runs_the_visit_again(self):
        self.script({"a": [[{"status": "BLOCKED", "body": "no access"}, {}]]})
        self.start("blk", self.pipeline(self.plain("a")))
        self.assertEqual(self.wait("blk", ("parked",))["park_kind"], "no_route")
        self.resume("blk")
        self.assertEqual(self.wait("blk", ("done",))["visits"], {"a": 1})

    def test_missing_context_runs_the_visit_once_after_the_fix(self):
        self.start("ctx", self.pipeline(self.plain("a", 'context = ["need.txt"]')))
        st = self.wait("ctx", ("parked",))
        self.assertEqual(st["park_kind"], "context")
        with open(os.path.join(self.worktree("ctx"), "need.txt"), "w") as f:
            f.write("x")
        self.resume("ctx")
        st = self.wait("ctx", ("done",))
        self.assertEqual((st["visits"], self.verdicts("ctx")), ({"a": 1}, [("a", 1, "DONE")]))

    def test_visit_limit_park_resumes_as_before_and_honours_a_raised_limit(self):
        with open(os.path.join(self.repo, "t.sh"), "w") as f:
            f.write("exit 1\n")
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", "failing tests", cwd=self.repo)
        p = self.pipeline('''
            [[stage]]
            id = "tests"
            kind = "shell"
            cmd = "sh t.sh"
            max_visits = 2
            on = { PASS = "done", FAIL = "fix" }
        ''' + self.plain("fix", 'max_visits = 2\non = { DONE = "tests" }'))
        self.start("cap", p)
        st = self.wait("cap", ("parked",))
        self.assertEqual(st["park_kind"], "max_visits")
        self.resume("cap")                                                 # nothing raised: parks again the same way
        st = self.wait("cap", ("parked",))
        self.assertIn("would start visit 3 but max_visits is 2", st["park_reason"])
        self.assertEqual(st["visits"], {"tests": 2, "fix": 2})
        for _ in range(200):
            if not engine.loop_alive(self.common, "cap"):
                break
            time.sleep(0.05)
        st["pipeline"]["stages"][0]["max_visits"] = 3                      # the owner raises the limit in state.json
        engine.write_json(engine.state_path(self.common, "cap"), st)
        self.resume("cap")
        st = self.wait("cap", ("parked",))
        self.assertEqual(st["visits"], {"tests": 3, "fix": 2})              # a new visit of tests, then fix hits its limit
        self.assertEqual(st["park_kind"], "max_visits")

    def test_run_budget_park_does_not_force_a_rerun(self):
        self.start("bud", self.pipeline("budget_usd = 0.015\n" + self.plain("a") + self.plain("b") + self.plain("c")))
        st = self.wait("bud", ("parked",))
        self.assertEqual(st["park_kind"], "budget")
        self.resume("bud")
        st = self.wait("bud", ("done",))
        self.assertEqual(st["visits"], {"a": 1, "b": 1, "c": 1})

    def test_reenter_rules_on_plain_states(self):
        def st(**kw):
            base = {"stage": "a", "visit": 2, "history": [{"stage": "a", "visit": 2}], "park_kind": "incomplete",
                    "entered": {"stage": "a", "visit": 2}}
            base.update(kw)
            return base
        self.assertTrue(engine.reenters_visit(st()))
        self.assertTrue(engine.reenters_visit(st(park_kind="engine_error")))
        self.assertFalse(engine.reenters_visit(st(park_kind="engine_error", entered=None)))   # crashed before the visit
        self.assertFalse(engine.reenters_visit(st(park_kind="max_visits")))
        self.assertFalse(engine.reenters_visit(st(park_kind="budget")))
        self.assertFalse(engine.reenters_visit(st(entered={"stage": "b", "visit": 2})))
        legacy = st()
        del legacy["entered"], legacy["park_kind"]
        self.assertTrue(engine.reenters_visit(legacy))
        legacy["history"] = [{"stage": "fix", "visit": 2}]                 # an old visit-limit park: routed from fix
        self.assertFalse(engine.reenters_visit(legacy))
        self.assertFalse(engine.reenters_visit(st(stage=None)))

    def test_limit_entry_with_a_session_is_continued(self):
        self.start("lim", self.pipeline(self.plain("a")))
        st = self.wait("lim", ("done",))
        st["history"][-1].update(verdict="LIMIT", session_id="sess-L")
        st["continue"] = None
        engine.prepare_continue(st, "a", 1)
        self.assertEqual(st["continue"]["session"], "sess-L")
        st["history"][-1].update(verdict="BLOCKED")
        engine.prepare_continue(st, "a", 1)
        self.assertIsNone(st["continue"]["session"])


if __name__ == "__main__":
    unittest.main()

"""Engine tests: real runs in scratch git repos with the fake adapter. No Docker, no model, no network."""

import atexit
import contextlib
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import engine  # noqa: E402
import workboy  # noqa: E402

SCRATCH_PARENT = tempfile.mkdtemp(prefix="workboy-tests-")
atexit.register(shutil.rmtree, SCRATCH_PARENT, True)
EXAMPLE = os.path.join(HERE, "pipelines", "scratch-example.toml")


def read(path):
    with open(path) as f:
        return f.read()


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True, check=True).stdout.strip()


class EngineCase(unittest.TestCase):
    def setUp(self):
        parent = SCRATCH_PARENT if os.path.isdir(SCRATCH_PARENT) else None
        self.tmp = tempfile.mkdtemp(prefix="workboy-eng-", dir=parent)
        self.repo = os.path.join(self.tmp, "repo")
        self.remote = os.path.join(self.tmp, "remote.git")
        os.makedirs(self.repo)
        git("init", "-q", "-b", "main", cwd=self.repo)
        git("config", "user.email", "t@example.com", cwd=self.repo)
        git("config", "user.name", "t", cwd=self.repo)
        with open(os.path.join(self.repo, "README"), "w") as f:
            f.write("hello\n")
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", "init", cwd=self.repo)
        git("init", "-q", "--bare", self.remote)
        git("remote", "add", "origin", self.remote, cwd=self.repo)
        self.common = os.path.join(self.repo, ".git")
        self.spec = os.path.join(self.tmp, "feature.md")
        with open(self.spec, "w") as f:
            f.write("Build the thing.\n")
        self.script_path = os.path.join(self.tmp, "script.json")
        self.env_backup = dict(os.environ)
        os.environ["WORKBOY_TICK"] = "0.05"
        os.environ["WORKBOY_FAKE_SCRIPT"] = self.script_path
        self.script({})
        self.slugs = []

    def tearDown(self):
        for slug in self.slugs:
            try:
                st = engine.load_state(self.common, slug)
                if st.get("loop"):
                    os.kill(st["loop"]["pid"], signal.SIGKILL)
                if st.get("step"):
                    os.killpg(st["step"]["pid"], signal.SIGKILL)
            except (OSError, workboy.WorkboyError, KeyError):
                pass
        os.environ.clear()
        os.environ.update(self.env_backup)
        shutil.rmtree(self.tmp, ignore_errors=True)
        subprocess.run(["git", "-C", self.repo, "worktree", "prune"], capture_output=True)

    # ---- helpers
    def script(self, data):
        with open(self.script_path, "w") as f:
            json.dump(data, f)

    def pipeline(self, body, name="p", cleanup=False):
        path = os.path.join(self.tmp, name + ".toml")
        head = f'name = "{name}"\ncleanup = {"true" if cleanup else "false"}\n'
        with open(path, "w") as f:
            f.write(head + textwrap.dedent(body))
        return path

    AGENT = textwrap.dedent('''
        [[stage]]
        id = "{id}"
        kind = "agent"
        adapter = "fake"
        category = "implement"
        prompt = "prompts/implement.md"
        timeout_s = {timeout}
        {extra}
    ''')

    def agent(self, sid, extra="", timeout=30):
        return self.AGENT.format(id=sid, extra=extra, timeout=timeout)

    def workboy(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = workboy.main(list(argv))
        return rc, out.getvalue(), err.getvalue()

    def start(self, slug, pipeline, mode="owner"):
        self.slugs.append(slug)
        rc, out, err = self.workboy("run", "start", slug, "--pipeline", pipeline, "--spec", self.spec,
                                    "--profile", "scratch", "--repo", self.repo, "--answers", mode)
        self.assertEqual(rc, 0, err)

    def state(self, slug):
        return engine.load_state(self.common, slug)

    def wait(self, slug, statuses, timeout=30):
        end = time.time() + timeout
        st = None
        while time.time() < end:
            try:
                st = self.state(slug)
            except (ValueError, OSError):
                time.sleep(0.02)
                continue
            if st["status"] in statuses:
                return st
            time.sleep(0.05)
        self.fail(f"run {slug} never reached {statuses}; last status {st and st['status']} stage {st and st['stage']}")

    def verdicts(self, slug):
        return [(h["stage"], h["visit"], h["verdict"]) for h in self.state(slug)["history"]]

    def worktree(self, slug):
        return workboy.load_run(self.common, slug)["path"]


class StraightRun(EngineCase):
    def test_straight_pipeline_to_done(self):
        p = self.pipeline(self.agent("build", 'outputs = ["out.txt"]') + '''
            [[stage]]
            id = "check"
            kind = "shell"
            cmd = "test -f out.txt"
            tests = true
        ''')
        self.script({"build": [{"files": {"out.txt": "x"}, "cost": 0.25}]})
        self.start("s1", p)
        st = self.wait("s1", ("done",))
        self.assertEqual(self.verdicts("s1"), [("build", 1, "DONE"), ("check", 1, "PASS")])
        self.assertAlmostEqual(engine.spend(st), 0.25)
        wt = self.worktree("s1")
        self.assertIn("wip(s1): build round 1", git("log", "--format=%s", cwd=wt))
        self.assertEqual(git("log", "-1", "--format=%b", cwd=wt), "")   # no trailers
        h = st["history"][0]
        self.assertNotEqual(h["head_before"], h["head_after"])
        self.assertEqual(h["head_after"], git("rev-parse", "HEAD", cwd=wt))
        for sub in ("spec/feature.md", "reports/build-1.md"):
            self.assertTrue(os.path.exists(os.path.join(engine.rdir(self.common, "s1"), "artifacts", sub)), sub)
        for f in ("spec.json", "log", "result.json", "prompt.md"):
            self.assertTrue(os.path.exists(os.path.join(engine.rdir(self.common, "s1"), "steps", "build-1", f)), f)
        self.assertTrue(os.path.exists(os.path.join(engine.rdir(self.common, "s1"), "events.log")))

    def test_no_commit_when_nothing_changed(self):
        p = self.pipeline(self.agent("a"))
        self.start("nc", p)
        st = self.wait("nc", ("done",))
        self.assertEqual(st["history"][0]["head_before"], st["history"][0]["head_after"])

    def test_status_and_list_output(self):
        p = self.pipeline(self.agent("a"))
        self.start("view", p)
        self.wait("view", ("done",))
        rc, out, _ = self.workboy("run", "status", "view", "--repo", self.repo)
        self.assertIn("status: DONE", out)
        self.assertIn("visits 1/1", out)
        rc, out, _ = self.workboy("run", "status", "view", "--json", "--repo", self.repo)
        self.assertEqual(json.loads(out)["status"], "done")
        rc, out, _ = self.workboy("run", "list", "--repo", self.repo)
        self.assertIn("view", out)


class LoopRuns(EngineCase):
    def loop_pipeline(self, tests_max=3):
        return self.pipeline(f'''
            [[stage]]
            id = "tests"
            kind = "shell"
            cmd = "sh t.sh"
            tests = true
            max_visits = {tests_max}
            on = {{ PASS = "done", FAIL = "fix" }}
        ''' + self.agent("fix", 'max_visits = 2\non = { DONE = "tests" }'))

    def test_fix_loop_passes_second_round(self):
        # tests fail, fix 1 does not help, fix 2 writes a passing script
        self.script({"fix": [{"files": {"t.sh": "exit 1"}}, {"files": {"t.sh": "exit 0"}}]})
        with open(os.path.join(self.repo, "t.sh"), "w") as f:
            f.write("exit 1\n")
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", "failing tests", cwd=self.repo)
        self.start("loop", self.loop_pipeline())
        self.wait("loop", ("done",))
        self.assertEqual(self.verdicts("loop"), [("tests", 1, "FAIL"), ("fix", 1, "DONE"), ("tests", 2, "FAIL"),
                                                 ("fix", 2, "DONE"), ("tests", 3, "PASS")])

    def test_loop_parks_when_max_visits_exceeded(self):
        with open(os.path.join(self.repo, "t.sh"), "w") as f:
            f.write("exit 1\n")
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", "failing tests", cwd=self.repo)
        self.start("cap", self.loop_pipeline(tests_max=2))
        st = self.wait("cap", ("parked",))
        self.assertIn("max_visits is 2", st["park_reason"])
        self.assertEqual(st["visits"], {"tests": 2, "fix": 2})
        rc, out, _ = self.workboy("run", "status", "cap", "--repo", self.repo)
        self.assertIn("parked:", out)

    def test_unmapped_verdict_parks_with_reason(self):
        p = self.pipeline(self.agent("a"))
        self.script({"a": [{"status": "BLOCKED", "body": "no access"}]})
        self.start("blk", p)
        st = self.wait("blk", ("parked",))
        self.assertIn("ended BLOCKED", st["park_reason"])


class StepProblems(EngineCase):
    def test_died_step_is_retried_once(self):
        p = self.pipeline(self.agent("a"))
        self.script({"a": [[{"die": True}, {}]]})
        self.start("die1", p)
        self.wait("die1", ("done",))
        self.assertEqual(self.verdicts("die1"), [("a", 1, "DIED"), ("a", 1, "DONE")])
        self.assertEqual(self.state("die1")["visits"]["a"], 1)

    def test_died_twice_parks(self):
        p = self.pipeline(self.agent("a"))
        self.script({"a": [[{"die": True}]]})
        self.start("die2", p)
        st = self.wait("die2", ("parked",))
        self.assertIn("died twice", st["park_reason"])
        self.assertEqual([v for _, _, v in self.verdicts("die2")], ["DIED", "DIED"])

    def test_exit_zero_without_valid_report_is_incomplete(self):
        p = self.pipeline(self.agent("a"))
        for bad in ({"no_report": True}, {"report_text": "all done, trust me\n"},
                    {"report_text": "STATUS: DONE\nVERDICT: MAYBE\n"}):
            slug = "inc" + str(abs(hash(json.dumps(bad))) % 1000)
            self.script({"a": [bad]})
            self.start(slug, p)
            st = self.wait(slug, ("parked",))
            self.assertEqual(self.verdicts(slug), [("a", 1, "INCOMPLETE")], bad)
            self.assertEqual(st["history"][0]["exit_code"], 0)
            self.assertIn("INCOMPLETE", st["park_reason"])

    def test_missing_required_output_is_incomplete(self):
        p = self.pipeline(self.agent("a", 'outputs = ["wanted.txt"]'))
        self.start("out", p)
        self.wait("out", ("parked",))
        self.assertEqual(self.verdicts("out"), [("a", 1, "INCOMPLETE")])

    def test_timeout_kills_the_step_and_parks(self):
        p = self.pipeline(self.agent("a", timeout=1))
        self.script({"a": [{"sleep": 30}]})
        self.start("slow", p)
        st = self.wait("slow", ("parked",))
        self.assertEqual(self.verdicts("slow"), [("a", 1, "TIMEOUT")])
        self.assertIn("TIMEOUT", st["park_reason"])


class WaitingAndPausing(EngineCase):
    def test_usage_limit_pause_resumes_by_itself(self):
        p = self.pipeline(self.agent("a"))
        self.script({"a": [[{"limit_in": 1.0}, {}]]})
        self.start("lim", p)
        st = self.wait("lim", ("paused",))
        self.assertGreater(st["pause_until"], time.time() - 1)
        self.wait("lim", ("done",))
        self.assertEqual(self.verdicts("lim"), [("a", 1, "LIMIT"), ("a", 1, "DONE")])
        self.assertEqual(self.state("lim")["visits"]["a"], 1)

    def test_gate_waits_for_approve(self):
        p = self.pipeline(self.agent("a") + '''
            [[stage]]
            id = "g"
            kind = "gate"
        ''' + self.agent("b"))
        self.start("gate", p)
        st = self.wait("gate", ("waiting",))
        self.assertEqual(st["stage"], "g")
        time.sleep(0.4)
        self.assertEqual(self.state("gate")["status"], "waiting")   # really waits
        rc, out, _ = self.workboy("run", "status", "gate", "--repo", self.repo)
        self.assertIn("workboy run approve gate", out)
        self.assertEqual(self.workboy("run", "approve", "gate", "--repo", self.repo)[0], 0)
        self.wait("gate", ("done",))
        self.assertEqual([v for _, _, v in self.verdicts("gate")], ["DONE", "PASS", "DONE"])
        rc, _, err = self.workboy("run", "approve", "gate", "--repo", self.repo)
        self.assertEqual(rc, 1)

    def test_question_waits_for_answer_then_reruns_with_it(self):
        p = self.pipeline(self.agent("a"))
        self.script({"a": [[{"status": "QUESTION", "body": "Which colour?"}, {}]]})
        self.start("q", p)
        st = self.wait("q", ("waiting",))
        qfile = st["waiting_for"]["file"]
        self.assertIn("Which colour?", read(qfile))
        rc, out, _ = self.workboy("run", "status", "q", "--repo", self.repo)
        self.assertIn(qfile, out)
        self.assertEqual(self.workboy("run", "answer", "q", "blue", "--repo", self.repo)[0], 0)
        self.wait("q", ("done",))
        self.assertEqual(self.state("q")["visits"]["a"], 1)
        spec = json.loads(read(os.path.join(engine.rdir(self.common, "q"), "steps", "a-1", "spec.json")))
        self.assertEqual(spec["answers"], [{"question": "Which colour?", "answer": "blue"}])
        self.assertEqual(spec["answers_mode"], "owner")
        # when the asking session last did anything, so the adapter can start fresh instead of resuming a cold one
        self.assertLess(time.time() - spec["resume_last_active"], 60)
        self.assertIn("blue", read(os.path.join(engine.rdir(self.common, "q"), "artifacts", "decisions.md")))

    def test_answer_from_file(self):
        p = self.pipeline(self.agent("a"))
        self.script({"a": [[{"status": "QUESTION", "body": "Why?"}, {}]]})
        self.start("qf", p)
        self.wait("qf", ("waiting",))
        af = os.path.join(self.tmp, "ans.txt")
        with open(af, "w") as f:
            f.write("because\n")
        self.workboy("run", "answer", "qf", "@" + af, "--repo", self.repo)
        self.wait("qf", ("done",))

    def test_open_questions_in_a_done_report_are_collected_without_pausing(self):
        body = ("Built it.\n\n## Open questions\n\n### Which colour\n- Question: red or blue?\n- Pick: blue\n\n"
                "### Rounding\n- Question: up or down?\n\n## Test fixes made\n- none\n")
        p = self.pipeline(self.agent("a") + self.agent("b"))
        self.script({"a": [{"body": body}], "b": [{"body": "no questions here"}]})
        self.start("oq", p)
        st = self.wait("oq", ("done",))
        self.assertEqual(self.verdicts("oq"), [("a", 1, "DONE"), ("b", 1, "DONE")])   # never waited
        self.assertEqual(st["open_questions"], {"a-1": 2})
        rd = engine.rdir(self.common, "oq")
        path = os.path.join(rd, "artifacts", "open-questions.md")
        text = read(path)
        self.assertIn("## a visit 1\n", text)
        self.assertIn("### Which colour", text)
        self.assertNotIn("Test fixes made", text)
        self.assertIn(f"2 open question(s) from stage 'a' visit 1: {path}", read(os.path.join(rd, "events.log")))
        rc, out, _ = self.workboy("run", "status", "oq", "--repo", self.repo)
        self.assertIn("open questions: 2", out)
        self.assertIn(path, out)
        rc, out, _ = self.workboy("run", "report", "oq", "--repo", self.repo)
        self.assertIn("Open questions: 2", out)
        self.assertIn("#### Which colour", out)                           # one level below the report's section
        self.assertIn("### a visit 1", out)

    def test_a_rerun_step_replaces_its_open_questions(self):
        st = {"common": self.common, "slug": "oq2", "history": []}
        os.makedirs(engine.rdir(self.common, "oq2"), exist_ok=True)
        engine.collect_open_questions(st, "a", 1, None, "## Open questions\n### One\n- q\n")
        engine.collect_open_questions(st, "b", 2, "p1", "## Open questions\n- x\n- y\n")
        engine.collect_open_questions(st, "a", 1, None, "## Open questions\n### Two\n- q\n")
        text = read(engine.open_questions_path(st))
        self.assertEqual((text.count("## a visit 1\n"), "One" in text, "Two" in text), (1, False, True))
        self.assertIn("## b visit 2 package p1", text)
        self.assertEqual(engine.open_question_count(st), 3)
        engine.collect_open_questions(st, "a", 1, None, "all settled now")
        self.assertNotIn("a visit 1", read(engine.open_questions_path(st)))
        self.assertEqual(st["open_questions"], {"b-2-p1": 2})

    def test_manager_with_no_basis_falls_back_to_waiting_for_the_owner(self):
        p = self.pipeline(self.agent("a"))
        self.script({"a": [{"status": "QUESTION", "body": "Why?"}]})   # the fake manager just says DONE: no ANSWER
        self.start("qm", p, mode="manager")
        st = self.wait("qm", ("waiting",))
        self.assertEqual(st["waiting_for"]["kind"], "answer")
        self.assertEqual([h["verdict"] for h in st["history"]], ["QUESTION", "NO_BASIS"])


class LoopLifecycle(EngineCase):
    def test_killed_loop_resume_does_not_redo_finished_steps(self):
        p = self.pipeline(self.agent("a", 'outputs = ["a.txt"]') + self.agent("b") + self.agent("c"))
        self.script({"a": [{"files": {"a.txt": "1"}}], "b": [{"sleep": 1.5}]})
        self.start("kill", p)
        end = time.time() + 20
        while time.time() < end:    # wait until b is running
            st = self.state("kill")
            if st["step"] and st["step"]["stage"] == "b":
                break
            time.sleep(0.05)
        self.assertEqual(st["step"]["stage"], "b")
        rc, out, _ = self.workboy("run", "resume", "kill", "--repo", self.repo)
        self.assertIn("already running", out)
        os.kill(st["loop"]["pid"], signal.SIGKILL)
        time.sleep(0.3)
        self.assertFalse(engine.loop_alive(self.common, "kill"))
        rc, out, _ = self.workboy("run", "resume", "kill", "--repo", self.repo)
        self.assertEqual(rc, 0, out)
        st = self.wait("kill", ("done",))
        self.assertEqual(self.verdicts("kill"), [("a", 1, "DONE"), ("b", 1, "DONE"), ("c", 1, "DONE")])
        self.assertEqual(st["visits"], {"a": 1, "b": 1, "c": 1})

    def test_stop_lets_running_step_end_then_resume_continues(self):
        p = self.pipeline(self.agent("a") + self.agent("b"))
        self.script({"a": [{"sleep": 1.0}]})
        self.start("stp", p)
        end = time.time() + 20
        while time.time() < end and not (self.state("stp")["step"]):
            time.sleep(0.02)
        self.assertEqual(self.workboy("run", "stop", "stp", "--repo", self.repo)[0], 0)
        st = self.wait("stp", ("stopped",))
        self.assertEqual(self.verdicts("stp"), [("a", 1, "DONE")])   # a ended, b never started
        self.assertEqual(st["stage"], "b")
        time.sleep(0.2)
        self.assertFalse(engine.loop_alive(self.common, "stp"))
        self.workboy("run", "resume", "stp", "--repo", self.repo)
        self.wait("stp", ("done",))
        self.assertEqual(self.verdicts("stp"), [("a", 1, "DONE"), ("b", 1, "DONE")])

    def test_resume_of_parked_died_run_retries(self):
        p = self.pipeline(self.agent("a"))
        self.script({"a": [[{"die": True}, {"die": True}, {}]]})
        self.start("pd", p)
        self.wait("pd", ("parked",))
        time.sleep(0.2)
        self.workboy("run", "resume", "pd", "--repo", self.repo)
        self.wait("pd", ("done",))
        self.assertEqual(self.state("pd")["visits"]["a"], 1)


class Publish(EngineCase):
    def test_example_pipeline_end_to_end_and_push(self):
        self.script({
            "write-tests": [{"files": {"run_tests.sh": "exit 1"}}],
            "implement": [{"files": {"impl.txt": "v1"}}],
            "fix": [{"files": {"run_tests.sh": "exit 0"}}],
            "review": [{"verdict": "FINDINGS"}, {"verdict": "PASS"}],
        })
        self.start("ex", EXAMPLE)
        self.wait("ex", ("waiting",))
        self.workboy("run", "approve", "ex", "--repo", self.repo)
        self.wait("ex", ("done",))
        self.assertEqual([v for _, _, v in self.verdicts("ex")],
                         ["DONE", "DONE", "FAIL", "DONE", "PASS", "FINDINGS", "DONE", "PASS", "PASS", "PASS"])
        branches = git("--git-dir", self.remote, "branch", "--list")
        self.assertIn("feature/ex", branches)
        self.assertEqual(git("--git-dir", self.remote, "rev-parse", "feature/ex"), git("rev-parse", "feature/ex", cwd=self.repo))
        tail = read(os.path.join(engine.rdir(self.common, "ex"), "artifacts", "reports", "tests-latest.md"))
        self.assertIn("exit code 0", tail)

    def test_cleanup_removes_worktree_only_after_push(self):
        p = self.pipeline(self.agent("a", 'outputs = ["f.txt"]') + '''
            [[stage]]
            id = "pub"
            kind = "publish"
        ''', cleanup=True)
        self.script({"a": [{"files": {"f.txt": "1"}}]})
        self.start("cl", p)
        self.wait("cl", ("done",))
        self.assertFalse(os.path.isdir(self.worktree("cl")))
        self.assertEqual(workboy.load_run(self.common, "cl")["status"], "closed")
        self.assertIn("feature/cl", git("--git-dir", self.remote, "branch", "--list"))

    def test_failed_push_keeps_worktree_and_parks(self):
        git("remote", "set-url", "origin", os.path.join(self.tmp, "nowhere.git"), cwd=self.repo)
        p = self.pipeline(self.agent("a") + '''
            [[stage]]
            id = "pub"
            kind = "publish"
        ''', cleanup=True)
        self.start("nopush", p)
        st = self.wait("nopush", ("parked",))
        self.assertTrue(os.path.isdir(self.worktree("nopush")))
        self.assertEqual(self.verdicts("nopush")[-1], ("pub", 1, "FAIL"))


class Validation(EngineCase):
    def refuses(self, body, needle):
        path = self.pipeline(body)
        with self.assertRaises(workboy.WorkboyError) as cm:
            engine.load_pipeline(path)
        self.assertIn(needle, str(cm.exception))
        # and `run start` refuses before it creates a worktree
        rc, _, err = self.workboy("run", "start", "bad", "--pipeline", path, "--spec", self.spec,
                                  "--profile", "scratch", "--repo", self.repo)
        self.assertEqual(rc, 1)
        self.assertIn(needle, err)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "repo-run-bad")))

    def test_unknown_on_target(self):
        self.refuses(self.agent("a", 'on = { DONE = "nope" }'), "unknown stage 'nope'")

    def test_missing_prompt(self):
        self.refuses('[[stage]]\nid="a"\nkind="agent"\nadapter="fake"\ncategory="x"\nprompt="prompts/missing.md"\n',
                     "prompt file 'prompts/missing.md' not found")

    def test_unknown_kind(self):
        self.refuses('[[stage]]\nid="a"\nkind="magic"\n', "unknown kind 'magic'")

    def test_duplicate_id_unknown_key_and_adapter(self):
        self.refuses(self.agent("a") + self.agent("a", "bogus = 1"), "duplicate id")
        self.refuses(self.agent("a", "bogus = 1"), "unknown key 'bogus'")
        self.refuses(self.agent("a").replace('"fake"', '"nonesuch"'), "unknown adapter")
        self.refuses(self.agent("a").replace('"fake"', '"opencode"'), "not built yet")

    def test_agent_needs_category_or_model(self):
        self.refuses('[[stage]]\nid="a"\nkind="agent"\nadapter="fake"\nprompt="prompts/fix.md"\n', "category or a model")

    def test_shell_needs_cmd_and_bad_max_visits(self):
        self.refuses('[[stage]]\nid="a"\nkind="shell"\n', "needs a cmd")
        self.refuses('[[stage]]\nid="a"\nkind="shell"\ncmd="true"\nmax_visits=0\n', "max_visits")

    def test_not_toml(self):
        path = self.pipeline("[[stage\n")
        with self.assertRaises(workboy.WorkboyError):
            engine.load_pipeline(path)

    def test_example_pipeline_is_valid(self):
        pipe = engine.load_pipeline(EXAMPLE)
        self.assertEqual(pipe["stages"][3]["max_visits"], 2)
        self.assertEqual(pipe["stages"][0]["max_visits"], 1)


class ToolFeatures(EngineCase):
    def start_with(self, slug, pipeline, *extra, mode="owner"):
        self.slugs.append(slug)
        return self.workboy("run", "start", slug, "--pipeline", pipeline, "--spec", self.spec, "--profile", "scratch",
                            "--repo", self.repo, "--answers", mode, *extra)

    def test_placeholders_in_cmd_vars_and_commit_after_shell(self):
        p = self.pipeline('''
            [[stage]]
            id = "fmt"
            kind = "shell"
            cmd = "echo {slug}:{group}:{suite_dir} > got.txt"
            host = true
        ''')
        rc, _, err = self.start_with("ph", p, "--var", "group=abc", "--var", "suite_dir=tests/X/")
        self.assertEqual(rc, 0, err)
        st = self.wait("ph", ("done",))
        wt = self.worktree("ph")
        self.assertEqual(read(os.path.join(wt, "got.txt")).strip(), "ph:abc:tests/X/")
        self.assertEqual(st["vars"], {"group": "abc", "suite_dir": "tests/X/"})
        self.assertEqual(git("log", "-1", "--format=%s", cwd=wt), "wip(ph): fmt round 1")
        self.assertEqual(git("status", "--porcelain", cwd=wt), "")

    def test_no_commit_after_shell_when_tree_unchanged(self):
        p = self.pipeline('''
            [[stage]]
            id = "noop"
            kind = "shell"
            cmd = "true"
        ''')
        self.start("nochg", p)
        st = self.wait("nochg", ("done",))
        self.assertEqual(st["history"][0]["head_before"], st["history"][0]["head_after"])

    def test_host_true_skips_the_profile_wrapper(self):
        class Boom:
            def shell_argv(self, *a):
                raise AssertionError("profile.shell_argv must not be used for a host stage")
        wt = tempfile.mkdtemp(dir=self.tmp)
        spec = {"stage": {"cmd": "ignored", "host": True}, "cmd": "pwd > where.txt", "profile": "x", "common": "c", "slug": "s",
                "worktree": wt}
        orig = (workboy.load_profile, workboy.load_run)
        workboy.load_profile, workboy.load_run = (lambda n: Boom()), (lambda c, s: {})
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                res = engine.run_shell(spec)
        finally:
            workboy.load_profile, workboy.load_run = orig
        self.assertEqual(res["exit_code"], 0)
        self.assertEqual(os.path.realpath(read(os.path.join(wt, "where.txt")).strip()), os.path.realpath(wt))

    def test_derive_vars_hook_and_override(self):
        import types
        import tooling

        def hook(d, given=()):
            if "group" not in given:
                raise tooling.ToolError("the test ledger header lacks: group")
            return {"suite_dir": "tests/A/"}
        prof = types.SimpleNamespace(run_vars=hook)
        with self.assertRaises(workboy.WorkboyError) as cm:
            engine.derive_vars(prof, "/x", {})
        self.assertIn("lacks: group", str(cm.exception))
        self.assertEqual(engine.derive_vars(prof, "/x", {"group": "g"}), {"suite_dir": "tests/A/", "group": "g"})
        self.assertEqual(engine.derive_vars(types.SimpleNamespace(), "/x", {"a": "1"}), {"a": "1"})
        with self.assertRaises(workboy.WorkboyError):
            engine.parse_vars(["Bad Name=1"])

    def test_rules_context_uses_profile_hook_on_the_diff(self):
        import types
        os.makedirs(os.path.join(self.repo, "docs", "rules"))
        for n in ("general", "exemplars"):
            with open(os.path.join(self.repo, "docs", "rules", n + ".md"), "w") as f:
                f.write(n)
        base = git("rev-parse", "HEAD", cwd=self.repo)
        os.makedirs(os.path.join(self.repo, "app"))
        with open(os.path.join(self.repo, "app", "New.php"), "w") as f:
            f.write("<?php\n")
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", "x", cwd=self.repo)
        seen = {}

        def hook(changed, added=()):
            seen.update(changed=changed, added=added)
            return ["docs/rules/general.md", "docs/rules/exemplars.md", "docs/rules/missing.md"]
        st = {"base_head": base, "slug": "r", "common": self.common}
        os.makedirs(engine.rdir(self.common, "r"))
        got = engine.rules_context(st, types.SimpleNamespace(rule_files=hook), self.repo)
        self.assertIn("app/New.php", seen["added"])
        self.assertIn("app/New.php", seen["changed"])
        self.assertEqual([os.path.basename(g) for g in got], ["general.md", "exemplars.md"])   # the missing one is skipped
        self.assertEqual(engine.rules_context(st, types.SimpleNamespace(), self.repo), [])

    def fake_offload(self, exit_code=0):
        path = os.path.join(self.tmp, "fake-offload.sh")
        self.offload_log = os.path.join(self.tmp, "offload.log")
        with open(path, "w") as f:
            f.write(f"#!/bin/sh\necho \"$@\" >> {self.offload_log}\nexit {exit_code}\n")
        os.chmod(path, 0o755)
        os.environ["WORKBOY_OFFLOAD_BIN"] = path

    def review_pipeline(self):
        return self.pipeline(self.agent("impl") + self.agent("review", 'evidence_for = "impl"'))

    def test_evidence_call_good_and_partial(self):
        self.fake_offload()
        self.script({"review": [{"verdict": "PASS"}]})
        self.start("ev1", self.review_pipeline())
        self.wait("ev1", ("done",))
        self.assertEqual(read(self.offload_log).strip(),
                         "evidence add --model fake --category implement --source review --result good --note workboy ev1: PASS")
        os.remove(self.offload_log)
        self.script({"review": [{"verdict": "FINDINGS"}]})
        self.start("ev2", self.review_pipeline())
        self.wait("ev2", ("parked",))
        self.assertIn("--result partial --note workboy ev2: FINDINGS", read(self.offload_log))

    def test_evidence_failure_is_ignored(self):
        self.fake_offload(exit_code=1)
        self.script({"review": [{"verdict": "PASS"}]})
        self.start("ev3", self.review_pipeline())
        self.wait("ev3", ("done",))
        self.assertIn("evidence command failed", read(os.path.join(engine.rdir(self.common, "ev3"), "events.log")))
        os.environ["WORKBOY_OFFLOAD_BIN"] = "/nonexistent/offload"
        self.start("ev4", self.review_pipeline())
        self.wait("ev4", ("done",))

    def test_evidence_for_must_name_a_stage(self):
        p = self.pipeline(self.agent("review", 'evidence_for = "nope"'))
        with self.assertRaises(workboy.WorkboyError) as cm:
            engine.load_pipeline(p)
        self.assertIn("evidence_for names unknown stage", str(cm.exception))

    def test_report_for_done_run_and_command(self):
        p = self.pipeline(self.agent("impl") + self.agent("review"))
        self.script({"impl": [{"cost": 0.5}], "review": [{"verdict": "PASS", "cost": 0.25}]})
        self.start("rep1", p)
        self.wait("rep1", ("done",))
        path = os.path.join(engine.rdir(self.common, "rep1"), "artifacts", "REPORT.md")
        self.assertTrue(os.path.exists(path))      # written by the engine itself
        with open(os.path.join(engine.rdir(self.common, "rep1"), "artifacts", "decisions.md"), "w") as f:
            f.write("### worker pick\n- Pick: A\n\n## impl visit 1 (manager)\nQuestion: q\nAnswer: a\n")
        rc, out, _ = self.workboy("run", "report", "rep1", "--repo", self.repo)
        self.assertEqual(rc, 0)
        self.assertEqual(out.strip(), read(path).strip())
        for needle in ("Outcome: DONE", "| impl | 1/1 | DONE | fake |", "| review | 1/1 | PASS | fake |", "$0.75",
                       "## [MANAGER] impl visit 1", "### worker pick", "Branch: feature/rep1   pushed: no",
                       "workboy run resume rep1", "workboy run answer rep1", "workboy worktree rm rep1"):
            self.assertIn(needle, out)

    def test_report_for_parked_run_with_reason(self):
        p = self.pipeline(self.agent("a"))
        self.script({"a": [{"status": "BLOCKED", "body": "no access"}]})
        self.start("rep2", p)
        self.wait("rep2", ("parked",))
        text = read(os.path.join(engine.rdir(self.common, "rep2"), "artifacts", "REPORT.md"))
        self.assertIn("Outcome: PARKED: stage 'a' ended BLOCKED", text)
        self.assertIn("| a | 1/1 | BLOCKED |", text)

    def test_report_lists_open_question(self):
        p = self.pipeline(self.agent("a"))
        self.script({"a": [{"status": "QUESTION", "body": "Which colour?"}]})
        self.start("rep3", p)
        self.wait("rep3", ("waiting",))
        rc, out, _ = self.workboy("run", "report", "rep3", "--repo", self.repo)
        self.assertIn("WAITING for an answer", out)
        self.assertIn("Which colour?", out)

    def test_pms_pipeline_keys_in_scratch_tool_pipeline_are_valid(self):
        p = self.pipeline('''
            [[stage]]
            id = "checks"
            kind = "shell"
            cmd = "echo ok"
            host = true
            tests = false
        ''')
        self.assertTrue(engine.load_pipeline(p)["stages"][0]["host"])


class ReportParsing(unittest.TestCase):
    def parse(self, text):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write(text)
        try:
            return engine.parse_report(f.name)
        finally:
            os.remove(f.name)

    def test_cases(self):
        self.assertEqual(self.parse("STATUS: DONE\n")[:2], ("DONE", None))
        self.assertEqual(self.parse("STATUS: DONE\nVERDICT: FINDINGS\n\nbody")[:2], ("DONE", "FINDINGS"))
        self.assertEqual(self.parse("STATUS: QUESTION\n\nWhy?")[2], "Why?")
        for bad in ("", "\nSTATUS: DONE", "status: DONE", "STATUS: MAYBE", "STATUS: DONE\nVERDICT: FAIL"):
            self.assertIsNone(self.parse(bad), bad)
        self.assertIsNone(engine.parse_report("/nonexistent/report.md"))


if __name__ == "__main__":
    unittest.main()

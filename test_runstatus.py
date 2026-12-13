"""data/runs/<repo>-<slug>/status.json: written on every state change, atomically, and never at the cost of the run."""

import io
import json
import os
import sys
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import engine  # noqa: E402
import runstatus  # noqa: E402
import workqueue  # noqa: E402
from test_engine import EngineCase  # noqa: E402


class DataFolder(unittest.TestCase):
    def test_the_suite_never_uses_the_real_data_folder(self):
        real = os.path.expanduser(runstatus.DEFAULT_DATA_DIR)
        self.assertEqual(runstatus.data_dir(), testenv.DATA_DIR)
        self.assertNotEqual(os.path.realpath(runstatus.data_dir()), os.path.realpath(real))

    def test_default_and_override(self):
        with mock.patch.dict(os.environ, {"WORKBOY_DATA_DIR": ""}):
            self.assertEqual(runstatus.data_dir(), os.path.expanduser("~/Projects/workboy/data"))
        with mock.patch.dict(os.environ, {"WORKBOY_DATA_DIR": "/x/data"}):
            self.assertEqual(runstatus.runs_root(), "/x/data/runs")

    def test_parked_notes_default_to_the_data_folder(self):
        with mock.patch.dict(os.environ, {"WORKBOY_DATA_DIR": "/x/data", "WORKBOY_PARKED_DIR": ""}):
            self.assertEqual(workqueue.parked_dir(), "/x/data/parked")
        with mock.patch.dict(os.environ, {"WORKBOY_DATA_DIR": "/x/data", "WORKBOY_PARKED_DIR": "/p"}):
            self.assertEqual(workqueue.parked_dir(), "/p")


class StatusFile(EngineCase):
    def setUp(self):
        super().setUp()
        os.environ["WORKBOY_DATA_DIR"] = os.path.join(self.tmp, "data")   # restored by EngineCase.tearDown

    def status(self, slug):
        with open(runstatus.status_path(self.common, slug)) as f:
            return json.load(f)

    def fake_state(self, **kw):
        st = {"slug": "u1", "common": self.common, "status": "running", "stage": "a", "visits": {"a": 1},
              "history": [], "step": None, "waiting_for": None, "park_reason": None, "park_kind": None,
              "created": time.time() - 60, "vars": {}}
        st.update(kw)
        return st

    def test_path_is_repo_name_and_slug(self):
        self.assertEqual(runstatus.status_path(self.common, "s9"),
                         os.path.join(self.tmp, "data", "runs", "repo-s9", "status.json"))

    def test_written_on_start_and_waiting_then_done(self):
        p = self.pipeline(self.agent("a") + '''
            [[stage]]
            id = "g"
            kind = "gate"
        ''')
        self.start("gs", p)
        self.wait("gs", ("waiting",))
        s = self.status("gs")
        self.assertEqual((s["id"], s["repo"], s["repo_path"], s["kind"], s["title"]),
                         ("gs", "repo", self.repo, "build", "gs"))
        self.assertEqual(s["state"], "waiting")
        self.assertEqual(s["stage"]["name"], "g")
        self.assertIn("approval of gate 'g'", s["waiting_question"])
        self.assertEqual(s["resume_command"], f"workboy run approve gs --repo {self.repo}")
        self.assertEqual(s["worktree"], self.worktree("gs"))
        self.assertTrue(s["started"] and s["updated"])
        self.assertTrue(s["log"].endswith(os.path.join("steps", "a-1", "log")))
        self.assertEqual(self.workboy("run", "approve", "gs", "--repo", self.repo)[0], 0)
        self.wait("gs", ("done",))
        s = self.status("gs")
        self.assertEqual((s["state"], s["stage"], s["waiting_question"], s["resume_command"]), ("done", None, None, None))

    def test_parked_run(self):
        p = self.pipeline(self.agent("a"))
        self.script({"a": [{"status": "BLOCKED", "body": "no access"}]})
        self.start("pk", p)
        self.wait("pk", ("parked",))
        s = self.status("pk")
        self.assertEqual(s["state"], "parked")
        self.assertIn("ended BLOCKED", s["park_reason"])
        self.assertEqual(s["resume_command"], f"workboy run resume pk --repo {self.repo}")

    def test_crashed_run_is_failed(self):
        p = self.pipeline(self.agent("a"))
        self.script({"a": [[{"die": True}]]})
        self.start("dd", p)
        self.wait("dd", ("parked",))
        self.assertEqual(self.status("dd")["state"], "failed")

    def test_updated_on_stage_change_with_cost_and_title(self):
        st = self.fake_state(vars={"ticket_slug": "02-x"})
        os.makedirs(engine.rdir(self.common, "u1"))
        engine.save_state(st)
        self.assertEqual(self.status("u1")["stage"]["name"], "a")
        st.update(stage="b", visits={"a": 1, "b": 2}, history=[{"cost": 0.5, "log": "/nope"}],
                  step={"log": "/nope", "meter": {"cost": 0.25}})
        engine.save_state(st)
        s = self.status("u1")
        self.assertEqual(s["stage"], {"name": "b", "description": "b, round 2"})
        self.assertEqual((s["title"], s["cost_usd"], s["log"]), ("02-x", 0.75, None))

    def test_state_mapping(self):
        cases = [({"status": "running"}, "running"), ({"status": "paused", "pause_until": time.time() + 60}, "usage_limit"),
                 ({"status": "waiting", "waiting_for": {"kind": "approve", "text": "t"}}, "waiting"),
                 ({"status": "parked", "park_kind": "no_route"}, "parked"),
                 ({"status": "parked", "park_kind": "engine_error"}, "failed"),
                 ({"status": "stopped"}, "stopped"), ({"status": "done", "stage": None}, "done")]
        for kw, want in cases:
            self.assertEqual(runstatus.build(self.fake_state(**kw))["state"], want, kw)

    def test_answer_question_is_the_question_text(self):
        q = os.path.join(self.tmp, "q.md")
        with open(q, "w") as f:
            f.write("STATUS: QUESTION\nWhich table holds the batches?\n")
        st = self.fake_state(status="waiting", waiting_for={"kind": "answer", "file": q, "text": "x"})
        s = runstatus.build(st)
        self.assertEqual(s["waiting_question"], "Which table holds the batches?")
        self.assertEqual(s["resume_command"], f'workboy run answer u1 "..." --repo {self.repo}')

    def test_write_is_atomic(self):
        st = self.fake_state()
        path = runstatus.write(st)
        before = self.status("u1")
        real_replace = os.replace
        seen = []

        def spy(src, dst):
            seen.append((src, dst))
            raise OSError("disk gone")

        with mock.patch("runstatus.os.replace", spy):
            self.assertIsNone(runstatus.write(self.fake_state(stage="b"), err=io.StringIO()))
        self.assertEqual(len(seen), 1)
        self.assertEqual(os.path.dirname(seen[0][0]), os.path.dirname(path))   # temp file in the same folder
        self.assertEqual(seen[0][1], path)
        self.assertEqual(self.status("u1"), before)                           # the old file is untouched
        self.assertEqual(os.listdir(os.path.dirname(path)), ["status.json"])   # no temp file left behind
        self.assertIs(os.replace, real_replace)

    def test_failing_write_never_breaks_the_run(self):
        blocker = os.path.join(self.tmp, "a-file")
        with open(blocker, "w") as f:
            f.write("x")
        os.environ["WORKBOY_DATA_DIR"] = os.path.join(blocker, "data")   # cannot be a folder
        err = io.StringIO()
        self.assertIsNone(runstatus.write(self.fake_state(), err=err))
        self.assertIn("could not write the run status", err.getvalue())
        self.start("brk", self.pipeline(self.agent("a")))
        self.wait("brk", ("done",))
        self.assertFalse(os.path.exists(os.path.join(blocker, "data")))

    def test_rm_marks_closed(self):
        self.start("cl", self.pipeline(self.agent("a")))
        self.wait("cl", ("done",))
        self.assertFalse(self.status("cl")["closed"])
        self.assertEqual(self.workboy("worktree", "rm", "cl", "--repo", self.repo, "--force")[0], 0)
        self.assertTrue(self.status("cl")["closed"])


if __name__ == "__main__":
    unittest.main()

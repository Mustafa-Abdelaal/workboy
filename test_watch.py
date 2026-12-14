"""The live block of `run status` / `run watch`: what the running agent is doing, read from the step's log. No agent."""

import datetime
import json
import os
import shutil
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import engine  # noqa: E402
import logview  # noqa: E402

NOW = time.time()


def stamp(ago):
    return datetime.datetime.fromtimestamp(NOW - ago, datetime.timezone.utc).isoformat()


def use(i, name, ago, **inp):
    return {"type": "assistant", "timestamp": stamp(ago),
            "message": {"content": [{"type": "tool_use", "id": i, "name": name, "input": inp}]}}


def done(i, ago, error=False):
    return {"type": "user", "timestamp": stamp(ago), "message": {"content": [
        {"type": "tool_result", "tool_use_id": i, "content": "x", "is_error": error}]}}


class LiveBlock(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="wb-watch-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.log = os.path.join(self.dir, "log")

    def write(self, *rows):
        with open(self.log, "w") as f:
            f.write("--- claude ---\n" + "".join(json.dumps(r) + "\n" for r in rows))

    def text(self):
        return "\n".join(logview.live_lines(self.log, NOW, "/wt"))

    def test_a_running_command_shows_what_it_is_and_for_how_long(self):
        self.write(use("a", "Read", 400, file_path="/wt/app/A.php"), done("a", 399),
                   use("b", "Bash", 252, command="DB_PASSWORD=hunter2 /r/bin/test tests/Tenant/ATest.php",
                       description="Run the tests"))
        out = self.text()
        self.assertIn("6m40s ago  read app/A.php", out)
        self.assertIn("still running now:\n  running tests: tests/Tenant/ATest.php (Run the tests), for 4m12s", out)
        self.assertNotIn("hunter2", out)

    def test_finished_commands_are_not_running_and_a_failure_is_marked(self):
        self.write(use("b", "Bash", 60, command="curl -H 'Authorization: secret' x"), done("b", 30, error=True))
        out = self.text()
        self.assertIn("a shell command (curl) - failed", out)
        self.assertNotIn("Authorization", out)
        self.assertNotIn("still running", out)
        self.assertIn("thinking or writing its next step (last entry 30s ago)", out)

    def test_background_work_runs_until_its_notification(self):
        start = [use("b", "Bash", 100, command="sleep 500", description="Wait for the build", run_in_background=True),
                 {"type": "system", "subtype": "task_started", "task_id": "t1", "tool_use_id": "b",
                  "is_backgrounded": True, "task_type": "local_bash", "description": "Wait for the build"},
                 done("b", 99)]
        self.write(*start)
        self.assertIn("still running now:\n  Wait for the build (in the background), for 1m40s", self.text())
        self.write(*start, {"type": "system", "subtype": "task_notification", "task_id": "t1", "status": "completed"})
        self.assertNotIn("still running", self.text())

    def test_render_block_has_the_goal_and_fits_the_width(self):
        self.write(use("a", "Agent", 5, description="Check the " + "very " * 40 + "long thing"))
        st = {"step": {"stage": "implement", "visit": 1, "package": "p", "log": self.log, "spec": self.log + ".none"},
              "plans": {"implement-1": {"packages": [{"id": "p", "goal": "Build the thing. " * 30}]}}}
        lines = engine.live_block(st, width=60)
        self.assertTrue(lines[1].startswith("goal: Build the thing."))
        self.assertIn("started subagent: Check the", "\n".join(lines))
        self.assertLessEqual(max(map(len, lines)), 60)


if __name__ == "__main__":
    unittest.main()

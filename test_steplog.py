"""The log made of steps: step ids on activity rows (also from parallel threads), the fold of old and new logs
(steplog.py), the dashboard's routes for it, and the retry route's safety. No real agent, docker or workboy runs."""

import json
import os
import shutil
import subprocess
import sys
import time
import tempfile
import threading
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import activity  # noqa: E402
import dashboard as db  # noqa: E402
import steplog  # noqa: E402
from test_dashboard import write_status  # noqa: E402


def row(kind, text, ts="2026-12-12T10:00:00+00:00", **f):
    return dict({"ts": ts, "kind": kind, "text": text}, **f)


def fold(rows):
    return steplog.fold([(i * 100, r) for i, r in enumerate(rows)])


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="wb-steps-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.addCleanup(activity.bind, activity.bound())
        activity.bind(None)


class StepIds(Base):
    def rows(self):
        with open(os.path.join(self.dir, activity.FILE)) as f:
            return [json.loads(x) for x in f if x.strip()]

    def test_rows_in_a_step_carry_its_id_and_others_do_not(self):
        activity.log(self.dir, "note", "before")
        with activity.in_step("reviewer-api"):
            activity.log(self.dir, "cmd", "inside")
        activity.log(self.dir, "note", "after")
        self.assertEqual([r.get("step") for r in self.rows()], [None, "reviewer-api", None])

    def test_env_var_gives_a_step_process_its_id(self):
        with mock.patch.dict(os.environ, {activity.STEP_ENV: "build-2"}):
            activity.log(self.dir, "cmd", "from the step process")
        self.assertEqual(self.rows()[0]["step"], "build-2")

    def test_parallel_threads_keep_their_own_step(self):
        gate = threading.Barrier(4)

        def work(n):
            with activity.in_step(f"reviewer-{n}"):
                gate.wait()                     # all four are inside their step at the same time
                for i in range(20):
                    activity.log(self.dir, "cmd", f"{n}:{i}")
        ts = [threading.Thread(target=work, args=(n,)) for n in range(4)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        rows = self.rows()
        self.assertEqual(len(rows), 80)
        for r in rows:
            self.assertEqual(r["step"], "reviewer-" + r["text"].split(":")[0])

    def test_step_end_takes_the_first_meaningful_line(self):
        activity.step_end(self.dir, "s-1", "Step one", "done", seconds=12.34, cost=0.123456, model="opus",
                          result_text="\n```\n## **Done**: the change is in `src/a.py`\nmore text\n")
        r = self.rows()[0]
        self.assertEqual((r["kind"], r["status"], r["result"], r["seconds"], r["cost"]),
                         ("step_end", "done", "Done: the change is in src/a.py", 12.3, 0.1235))
        self.assertEqual(activity.first_line(""), "")
        self.assertEqual(len(activity.first_line("x" * 500)), 160)


class Fold(unittest.TestCase):
    def test_new_log_groups_by_step_id_even_when_parallel_rows_interleave(self):
        t = lambda s: f"2026-12-12T10:00:{s:02d}+00:00"
        rows = [
            row("event", "review pass started", t(0)),
            row("step_start", "a", t(1), step="rev-a", title="reviewer a"),
            row("step_start", "b", t(1), step="rev-b", title="reviewer b"),
            row("cmd", "git diff", t(2), step="rev-a", exit_code=0),
            row("cmd", "git log", t(3), step="rev-b", exit_code=0),
            row("cmd", "git show", t(4), step="rev-a", exit_code=0),
            row("model", "model call 1", t(5), step="rev-b", call="calls/1-x", cost=0.5, model="sonnet"),
            row("step_end", "b", t(6), step="rev-b", title="reviewer b", status="done", seconds=5, cost=0.5, model="sonnet",
                result="No problems found"),
            row("note", "loose", t(7)),
            row("step_end", "a", t(9), step="rev-a", title="reviewer a", status="failed", seconds=8, cost=0.1, model="opus"),
        ]
        out = fold(rows)
        kinds = [(i["type"], i.get("id")) for i in out["timeline"]]
        self.assertEqual(kinds, [("row", None), ("step", "rev-a"), ("step", "rev-b"), ("row", None)])
        a, b = out["timeline"][1], out["timeline"][2]
        self.assertEqual(a["items"][0]["count"], 1 + 1)           # a's two commands folded, b's did not mix in
        self.assertEqual(b["items"][0]["count"], 1)
        self.assertTrue(a["failed"])
        self.assertFalse(b["failed"])
        self.assertEqual(len(b["calls"]), 1)
        self.assertEqual([s["id"] for s in out["steps"]], ["rev-a", "rev-b"])
        self.assertEqual(out["steps"][1]["result"], "No problems found")
        self.assertEqual(out["totals"]["cost"], 0.6)
        self.assertEqual(out["totals"]["failed"], 1)

    def test_running_step_has_no_end_and_shows_its_last_line(self):
        out = fold([row("step_start", "x", step="s", title="build, visit 1"), row("cmd", "php artisan test", step="s")])
        s = out["timeline"][0]
        self.assertTrue(s["running"])
        self.assertEqual(s["status"], "running")
        self.assertEqual(s["last"], "php artisan test")

    def test_a_second_attempt_reopens_the_same_step(self):
        out = fold([row("step_start", "x", step="s", title="t"), row("step_end", "x", step="s", status="failed", title="t"),
                    row("step_start", "x", step="s", title="t")])
        self.assertEqual(len(out["steps"]), 1)
        self.assertTrue(out["steps"][0]["running"])

    def test_old_engine_log_groups_between_started_and_ended(self):
        rows = [
            row("event", "creating the worktree"),
            row("event", "started build visit 1"),
            row("cmd", "git status", exit_code=0),
            row("cmd", "php -v", exit_code=0),
            row("model", "model call 1 (build)", call="calls/1-build", cost=0.4, model="opus"),
            row("step", "step process ended: build visit 1 exit 0", cost=0.4, model="opus", exit_code=0,
                result_text="## Built it\nall done"),
            row("stage", "build visit 1 attempt 1 ended PASS", verdict="PASS", cost=0.4),
            row("event", "started test visit 1"),
            row("stage", "test visit 1 attempt 1 ended FAIL", verdict="FAIL"),
            row("note", "after"),
        ]
        out = fold(rows)
        self.assertEqual([i["type"] for i in out["timeline"]], ["row", "step", "step", "row"])
        b, t = out["timeline"][1], out["timeline"][2]
        self.assertEqual((b["title"], b["status"], b["result"], b["cost"], b["legacy"]), ("build, visit 1", "done", "Built it", 0.4, True))
        self.assertEqual(len(b["calls"]), 1)
        self.assertEqual(t["status"], "failed")
        self.assertTrue(t["failed"])

    def test_old_review_log_makes_each_model_call_its_own_step(self):
        out = fold([row("cmd", "git fetch", exit_code=0), row("model", "model call 1 (reviewer-a): sonnet", call="calls/1-a",
                                                              cost=0.2, model="sonnet"),
                    row("model", "model call 2 (reviewer-b): sonnet", call="calls/2-b", cost=0.3, model="sonnet", exit_code=1)])
        self.assertEqual([i["type"] for i in out["timeline"]], ["cmds", "step", "step"])
        self.assertEqual(out["timeline"][1]["title"], "model call 1 (reviewer-a): sonnet")
        self.assertEqual(out["totals"]["cost"], 0.5)
        self.assertEqual(out["totals"]["steps"], 2)

    def test_garbage_rows_do_not_break_the_fold(self):
        out = fold([{"text": "no kind"}, row("raw", "junk"), row("step_end", "x", step="z")])
        self.assertEqual(out["totals"]["steps"], 1)

    def test_big_fields_stay_out_of_light_rows(self):
        out = fold([row("cmd", "x", stdout_tail="o" * 5000, argv=["a"], exit_code=1)])
        r = out["timeline"][0]["rows"][0]
        self.assertNotIn("stdout_tail", r)
        self.assertTrue(r["more"])
        self.assertEqual(out["timeline"][0]["failed"], 1)

    def test_real_shaped_run_folds_into_few_items(self):
        rows = [row("event", "started build visit 1")] + [row("cmd", f"c{i}", exit_code=0) for i in range(247)] + [
            row("stage", "build visit 1 attempt 1 ended PASS", verdict="PASS")]
        out = fold(rows)
        self.assertEqual(len(out["timeline"]), 1)
        self.assertEqual([i.get("count") for i in out["timeline"][0]["items"] if i["type"] == "cmds"], [247])


class Routes(Base):
    def setUp(self):
        super().setUp()
        self.root = tempfile.mkdtemp(prefix="wb-steps-root-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.run = os.path.join(self.root, "runs", "r1")
        os.makedirs(self.run)
        write_status(self.root, "r1", activity=os.path.join(self.run, activity.FILE))
        activity.log(self.run, "event", "started build visit 1")
        activity.log(self.run, "cmd", "ls", stdout_tail="THE-OUTPUT", exit_code=0)
        activity.log(self.run, "stage", "build visit 1 attempt 1 ended PASS", verdict="PASS")

    def test_steps_route_folds_and_reports_unchanged(self):
        out = db.read_steps(self.root, "r1")
        self.assertEqual(out["totals"]["steps"], 1)
        again = db.read_steps(self.root, "r1", out["size"])
        self.assertEqual(again, {"unchanged": True, "size": out["size"]})
        activity.log(self.run, "note", "more")
        self.assertNotIn("unchanged", db.read_steps(self.root, "r1", out["size"]))

    def test_half_written_last_line_waits(self):
        with open(os.path.join(self.run, activity.FILE), "ab") as f:
            f.write(b'{"ts": "x", "kind": "note", "te')
        self.assertEqual(sum(len(i.get("rows", [i])) for i in db.read_steps(self.root, "r1")["timeline"] if i["type"] != "step"), 0)

    def test_one_row_is_fetched_whole_by_offset_and_only_at_a_line_start(self):
        cmd = [i for i in db.read_steps(self.root, "r1")["timeline"][0]["items"] if i["type"] == "cmds"][0]["rows"][0]
        self.assertEqual(db.read_activity_row(self.root, "r1", cmd["at"])["row"]["stdout_tail"], "THE-OUTPUT")
        for bad in (cmd["at"] + 3, -1, None):
            with self.assertRaises(db.Refused):
                db.read_activity_row(self.root, "r1", bad)

    def test_missing_activity_gives_an_empty_view(self):
        write_status(self.root, "r2")
        self.assertEqual(db.read_steps(self.root, "r2")["timeline"], [])


class Retry(Base):
    def setUp(self):
        super().setUp()
        self.root = tempfile.mkdtemp(prefix="wb-retry-root-")
        self.repo = tempfile.mkdtemp(prefix="wb-retry-repo-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.addCleanup(shutil.rmtree, self.repo, True)

    def fake(self):   # replaces the process: records the argv, prints one line
        seen = []

        def argv(target, repo=None):
            seen.append((target, repo))
            return [sys.executable, "-c", "print('retried')"]
        return seen, mock.patch.object(db, "retry_argv", side_effect=argv)

    def test_the_command_is_always_workboy_retry_with_the_checked_name(self):
        a = db.retry_argv("run-1", "/r")
        self.assertEqual(a[1:], [os.path.join(HERE, "workboy.py"), "retry", "run-1", "--repo", "/r"])
        for bad in ("a b", "x;rm -rf /", "-f", "../x", "", None, "a" * 200):
            with self.assertRaises(db.Refused, msg=repr(bad)):
                db.start_retry(bad)

    def test_build_run_retry_runs_workboy_retry_for_its_slug(self):
        write_status(self.root, "r1", id="slug-1", repo_path=self.repo, state="stopped_unexpectedly",
                     retry_command="workboy retry slug-1 --repo x")
        seen, patch = self.fake()
        with patch:
            res = db.run_retry(self.root, "r1")
        self.assertEqual(seen, [("slug-1", self.repo)])
        self.assertIn("retried", res["text"])
        self.assertTrue(res["started"])

    def test_review_retry_takes_the_key_from_its_retry_command(self):
        write_status(self.root, "rv-1", id="rv-1", kind="review", repo_path=self.repo, state="parked",
                     retry_command="workboy retry 12345")
        seen, patch = self.fake()
        with patch:
            db.run_retry(self.root, "rv-1")
        self.assertEqual(seen, [("12345", None)])
        write_status(self.root, "rv-2", id="rv-2", kind="review", repo_path=self.repo, state="parked",
                     retry_command="workboy retry 1; rm -rf /")
        with patch, self.assertRaises(db.Refused):
            db.run_retry(self.root, "rv-2")

    def test_finished_closed_or_unknown_runs_are_refused(self):
        for state, closed in (("done", False), ("finished", False), ("running", True)):
            write_status(self.root, "x", id="x", repo_path=self.repo, state=state, closed=closed, retry_command="workboy retry x")
            with self.assertRaises(db.Refused) as cm:
                db.run_retry(self.root, "x")
            self.assertEqual(cm.exception.status, 409)
        with self.assertRaises(db.Refused) as cm:
            db.run_retry(self.root, "nope")
        self.assertEqual(cm.exception.status, 404)
        with self.assertRaises(db.Refused):
            db.run_retry(self.root, "../etc")
        write_status(self.root, "gone", id="gone", repo_path="/no/such/dir", state="parked", retry_command="workboy retry gone")
        with self.assertRaises(db.Refused):
            db.run_retry(self.root, "gone")

    def test_can_retry_is_in_the_run_row(self):
        write_status(self.root, "a", state="parked", retry_command="workboy retry a")
        write_status(self.root, "b", state="done", retry_command="workboy retry b")
        by = {r["folder"]: r for r in db.load_runs(self.root)}
        self.assertTrue(by["a"]["can_retry"])
        self.assertFalse(by["b"]["can_retry"])

    def test_review_retry_by_key_refuses_a_finished_review(self):
        import review as rv
        with mock.patch.object(rv, "read_setup", return_value={"status": "reviewed"}):
            with self.assertRaises(db.Refused) as cm:
                db.review_retry("123")
            self.assertEqual(cm.exception.status, 409)
        with mock.patch.object(rv, "read_setup", return_value=None):
            with self.assertRaises(db.Refused) as cm:
                db.review_retry("123")
            self.assertEqual(cm.exception.status, 404)
        with self.assertRaises(db.Refused):
            db.review_retry("1 2")

    def test_a_slow_retry_is_left_running(self):
        with mock.patch.object(db, "RETRY_WAIT", 0.2), mock.patch.object(
                db, "retry_argv", return_value=[sys.executable, "-c", "import time; print('hi', flush=True); time.sleep(3)"]):
            res = db.start_retry("k1")
        self.assertIsNone(res["rc"])
        self.assertIn("still going", res["text"])

    def test_a_long_retry_goes_on_writing_into_a_kept_retry_log(self):
        # the output file was deleted after 8 seconds while the retry went on writing to it
        log = os.path.join(self.root, "runs", "r1", "retry.log")
        code = "import time; print('first', flush=True); time.sleep(0.6); print('later', flush=True)"
        with mock.patch.object(db, "RETRY_WAIT", 0.2), mock.patch.object(db, "retry_argv",
                                                                         return_value=[sys.executable, "-c", code]):
            res = db.start_retry("k1", log_path=log)
        self.assertEqual(res["log"], log)
        self.assertIn(log, res["text"])
        self.assertIn("first", res["text"])
        deadline = time.time() + 10
        while time.time() < deadline and "later" not in open(log).read():
            time.sleep(0.05)
        self.assertIn("later", open(log).read())

    def test_run_retry_writes_into_the_runs_own_folder(self):
        write_status(self.root, "r1", id="slug-1", repo_path=self.repo, state="stopped_unexpectedly",
                     retry_command="workboy retry slug-1 --repo x")
        seen, patch = self.fake()
        with patch:
            res = db.run_retry(self.root, "r1")
        self.assertEqual(res["log"], os.path.join(self.root, "runs", "r1", "retry.log"))
        with open(res["log"]) as f:
            self.assertIn("retried", f.read())


class Js(unittest.TestCase):
    def test_app_js_has_no_syntax_error(self):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        p = subprocess.run([node, "--check", os.path.join(HERE, "dashboard", "app.js")], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)


if __name__ == "__main__":
    unittest.main()

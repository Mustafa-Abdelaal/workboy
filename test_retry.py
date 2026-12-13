"""`workboy retry` and usage-limit waits: build runs (real loops with the fake adapter), the usage-limit module, the
status file's new states, and stopping a review command that another process runs. No Docker, no model, no network."""

import json
import os
import signal
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import containers  # noqa: E402
import dashboard  # noqa: E402
import engine  # noqa: E402
import retry  # noqa: E402
import runstatus  # noqa: E402
import usagelimit  # noqa: E402
from test_engine import EngineCase  # noqa: E402


def write_account(config_dir, account, org="org-1", **extra):
    os.makedirs(config_dir, exist_ok=True)
    with open(os.path.join(config_dir, ".claude.json"), "w") as f:
        json.dump(dict({"oauthAccount": {"accountUuid": account, "organizationUuid": org,
                                         "emailAddress": "someone@example.com"}}, **extra), f)


class UsageLimit(unittest.TestCase):
    def test_reset_epoch(self):
        t = 1_800_000_000.0
        self.assertEqual(usagelimit.reset_epoch(t + 100, t), t + 100)
        self.assertEqual(usagelimit.reset_epoch(str(t + 100), t), t + 100)
        self.assertEqual(usagelimit.reset_epoch((t + 100) * 1000, t), t + 100)       # milliseconds
        self.assertEqual(usagelimit.reset_epoch("1970-01-02T00:00:00Z", 0), 86400.0)          # ISO time
        self.assertEqual(usagelimit.reset_epoch(t - 5, t), t - 5)                    # already past: the wait ends at once
        self.assertEqual(usagelimit.reset_epoch(None, t), t + usagelimit.FALLBACK_S)
        self.assertEqual(usagelimit.reset_epoch("soon", t), t + usagelimit.FALLBACK_S)
        self.assertEqual(usagelimit.reset_epoch(True, t), t + usagelimit.FALLBACK_S)

    def test_wait_until_never_ends_sooner_than_the_backoff(self):
        t = 1_000_000.0
        with mock.patch.object(usagelimit, "BACKOFF_S", (60, 120, 300, 600)):
            self.assertEqual(usagelimit.wait_until(t - 5, 1, t), t + 60)      # a reset time already past still waits
            self.assertEqual(usagelimit.wait_until(None, 1, t), t + usagelimit.FALLBACK_S)
            self.assertEqual(usagelimit.wait_until(t + 30, 2, t), t + 120)
            self.assertEqual(usagelimit.wait_until(t + 1, 3, t), t + 300)
            self.assertEqual(usagelimit.wait_until(t + 1, 4, t), t + 600)
            self.assertEqual(usagelimit.wait_until(t + 1, 9, t), t + 600)
            self.assertEqual(usagelimit.wait_until(t + 5000, 1, t), t + 5000)  # a later reset time wins
        self.assertFalse(usagelimit.too_many(4))
        self.assertTrue(usagelimit.too_many(5))
        words = usagelimit.stuck_words("stage build", 5, "workboy retry r1")
        self.assertIn("5 times in a row", words)
        self.assertIn("workboy retry r1", words)

    def test_account_id_is_a_hash_of_the_two_ids_only(self):
        d = tempfile.mkdtemp()
        self.addCleanup(lambda: subprocess.run(["rm", "-rf", d]))
        env = {"CLAUDE_CONFIG_DIR": d}
        self.assertEqual(usagelimit.account_id(env), "")                           # no file: nothing
        write_account(d, "acc-1", primaryApiKey="sk-secret-token")
        a = usagelimit.account_id(env)
        self.assertRegex(a, r"^[0-9a-f]{16}$")
        self.assertNotIn("acc-1", a)
        write_account(d, "acc-1", primaryApiKey="sk-other-token-longer")            # tokens do not count
        self.assertEqual(usagelimit.account_id(env), a)
        write_account(d, "acc-22")
        self.assertNotEqual(usagelimit.account_id(env), a)

    def test_wake_reasons(self):
        d = tempfile.mkdtemp()
        self.addCleanup(lambda: subprocess.run(["rm", "-rf", d]))
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": d}):
            write_account(d, "acc-1")
            before = usagelimit.account_id()
            later = time.time() + 3600
            self.assertIsNone(usagelimit.wake_reason(later, before))
            self.assertIsNone(usagelimit.wake_reason(later, None))                 # not recorded: never a change
            self.assertIn("reset time", usagelimit.wake_reason(time.time() - 1, before))
            write_account(d, "acc-other")
            self.assertIn("different Claude account", usagelimit.wake_reason(later, before))
            self.assertIsNone(usagelimit.wake_reason(later, None))

    def test_waiting_words_say_how_to_go_on(self):
        words = usagelimit.waiting_words(time.time() + 600, "workboy retry x1 --repo /r")
        for part in ("Waiting until", "/login", "workboy retry x1 --repo /r", "by itself"):
            self.assertIn(part, words)


class StatusFile(EngineCase):
    def fake_state(self, **kw):
        st = {"slug": "u1", "common": self.common, "status": "running", "stage": "a", "visits": {"a": 1},
              "history": [], "step": None, "waiting_for": None, "park_reason": None, "park_kind": None,
              "created": time.time() - 60, "vars": {}}
        st.update(kw)
        return st

    def test_usage_limit_state_and_fields(self):
        until = time.time() + 600
        s = runstatus.build(self.fake_state(status="paused", pause_until=until))
        self.assertEqual(s["state"], "usage_limit")
        self.assertIn(f"workboy retry u1 --repo {self.repo}", s["retry_command"])
        self.assertIn("Waiting until", s["waiting_for"])
        self.assertIn(s["retry_command"], s["waiting_for"])
        self.assertTrue(s["pause_until"])
        self.assertIn(usagelimit.clock(until), dashboard.state_words(s, s["state"]))
        done = runstatus.build(self.fake_state(status="done", stage=None))
        self.assertIsNone(done["retry_command"])
        self.assertIsNone(done["pause_until"])

    def test_dead_process_shows_as_stopped_unexpectedly(self):
        p = subprocess.Popen(["sleep", "0"])
        p.wait()
        st = self.fake_state(loop={"pid": p.pid, "boot": runstatus.boot_id()})
        s = runstatus.live(runstatus.build(st))
        self.assertEqual(s["state"], "stopped_unexpectedly")
        self.assertIn("workboy retry u1", s["waiting_for"])
        me = dict(runstatus.build(self.fake_state()), process=runstatus.this_process())
        self.assertEqual(runstatus.live(me)["state"], "running")
        self.assertIn("resume", dashboard.actions_for(dict(s, repo_path=self.repo)))


class BuildRetry(EngineCase):
    def setUp(self):
        super().setUp()
        self.config = os.path.join(self.tmp, "claude-config")
        os.environ["CLAUDE_CONFIG_DIR"] = self.config
        write_account(self.config, "acc-1")

    def retry(self, slug, *extra):
        return self.workboy("retry", slug, "--repo", self.repo, *extra)

    def test_paused_run_wakes_when_the_account_changes(self):
        self.script({"a": [[{"limit_in": 3600}, {}]]})
        self.start("acct", self.pipeline(self.agent("a")))
        st = self.wait("acct", ("paused",))
        self.assertTrue(st["pause_account"])
        rc, out, _ = self.workboy("run", "status", "acct", "--repo", self.repo)
        self.assertIn("/login", out)
        write_account(self.config, "acc-two")
        self.wait("acct", ("done",))
        self.assertEqual(self.verdicts("acct"), [("a", 1, "LIMIT"), ("a", 1, "DONE")])

    def test_retry_of_a_usage_limit_wait_carries_on_now(self):
        self.script({"a": [[{"limit_in": 3600}, {}]]})
        self.start("lim", self.pipeline(self.agent("a")))
        self.wait("lim", ("paused",))
        rc, out, err = self.retry("lim")
        self.assertEqual(rc, 0, out + err)
        st = self.wait("lim", ("done",))
        self.assertIsNone(st.get("pause_until"))
        self.assertEqual(self.verdicts("lim"), [("a", 1, "LIMIT"), ("a", 1, "DONE")])

    def test_dead_loop_shows_stopped_unexpectedly_then_retry_starts_it(self):
        self.script({"a": [[{"limit_in": 3600}, {}]]})
        self.start("dead", self.pipeline(self.agent("a")))
        st = self.wait("dead", ("paused",))
        os.kill(st["loop"]["pid"], signal.SIGKILL)
        self.assertTrue(engine.wait_until(lambda: not engine.loop_alive(self.common, "dead"), 5))
        with open(runstatus.status_path(self.common, "dead")) as f:
            s = runstatus.live(json.load(f))
        self.assertEqual(s["state"], "stopped_unexpectedly")
        rc, out, _ = self.workboy("run", "status", "dead", "--repo", self.repo)
        self.assertIn("stopped unexpectedly", out)
        self.assertIn("workboy retry dead", out)
        self.assertEqual(self.workboy("run", "retry", "dead", "--repo", self.repo)[0], 0)
        self.wait("dead", ("done",))

    def test_a_limit_that_keeps_coming_back_parks_after_five_hits(self):
        # a reset time already past ended the wait at once and called the stage again, forever
        self.script({"a": [[{"limit_in": -30}] * 5 + [{}]]})
        self.start("loop", self.pipeline(self.agent("a")))
        st = self.wait("loop", ("parked",))
        self.assertEqual(st["park_kind"], "usage_limit")
        self.assertIn("5 times in a row", st["park_reason"])
        self.assertIn("workboy retry loop", st["park_reason"])
        self.assertEqual([h["verdict"] for h in st["history"]], ["LIMIT"] * 5)
        self.assertEqual(st.get("limit_hits"), {})   # `workboy retry` counts from 1 again
        self.assertEqual(self.retry("loop")[0], 0)
        self.wait("loop", ("done",))

    def test_a_call_that_gets_through_resets_the_count(self):
        self.script({"a": [[{"limit_in": -30}] * 4 + [{}]], "b": [[{"limit_in": -30}] * 4 + [{}]]})
        self.start("rs", self.pipeline(self.agent("a") + self.agent("b")))
        st = self.wait("rs", ("done",))
        self.assertEqual([h["verdict"] for h in st["history"]], ["LIMIT"] * 4 + ["DONE"] + ["LIMIT"] * 4 + ["DONE"])
        self.assertEqual(st.get("limit_hits"), {})   # each stage's count was cleared by its call that got through

    def test_manager_usage_limit_waits_then_asks_again(self):
        self.script({"a": [[{"status": "QUESTION", "body": "Why?"}, {}]], "manager": [{"limit_in": 3600}]})
        self.start("ml", self.pipeline(self.agent("a")), mode="manager")
        st = self.wait("ml", ("paused",))
        self.assertEqual([h["verdict"] for h in st["history"]], ["QUESTION", "LIMIT"])
        self.assertTrue(st.get("pending_question"))
        self.script({"a": [[{"status": "QUESTION", "body": "Why?"}, {}]], "manager": [{}]})   # now: no basis
        self.assertEqual(self.retry("ml")[0], 0)
        st = self.wait("ml", ("waiting",))
        self.assertEqual([h["verdict"] for h in st["history"]], ["QUESTION", "LIMIT", "NO_BASIS"])
        self.assertEqual(st["waiting_for"]["kind"], "answer")
        self.assertFalse(st.get("pending_question"))

    def test_retry_of_a_parked_run(self):
        self.script({"a": [[{"die": True}, {"die": True}, {}]]})
        self.start("pk", self.pipeline(self.agent("a")))
        self.wait("pk", ("parked",))
        time.sleep(0.2)
        rc, out, err = self.retry("pk")
        self.assertEqual(rc, 0, out + err)
        self.wait("pk", ("done",))

    def test_retry_of_a_run_waiting_for_an_answer_changes_nothing(self):
        self.script({"a": [[{"status": "QUESTION", "body": "Which colour?"}, {}]]})
        self.start("q", self.pipeline(self.agent("a")))
        before = self.wait("q", ("waiting",))
        rc, out, _ = self.retry("q")
        self.assertEqual(rc, 0)
        self.assertIn("Which colour?", out)
        self.assertIn("workboy run answer q", out)
        after = self.state("q")
        self.assertEqual((after["status"], after["waiting_for"]), (before["status"], before["waiting_for"]))

    def test_retry_of_a_done_run_says_so(self):
        self.start("dn", self.pipeline(self.agent("a")))
        self.wait("dn", ("done",))
        rc, out, _ = self.retry("dn")
        self.assertEqual(rc, 0)
        self.assertIn("done", out)

    def test_working_step_needs_force(self):
        self.script({"a": [[{"sleep": 60}, {}]]})
        self.start("hung", self.pipeline(self.agent("a", timeout=120)))
        end = time.time() + 20
        while time.time() < end and not self.state("hung").get("step"):
            time.sleep(0.05)
        step = self.state("hung")["step"]
        self.assertTrue(step)
        rc, out, _ = self.retry("hung")
        self.assertEqual(rc, 1)
        self.assertIn("--force", out)
        self.assertTrue(engine.step_alive(step))                                   # nothing was stopped
        rc, out, err = self.retry("hung", "--force")
        self.assertEqual(rc, 0, out + err)
        self.assertTrue(engine.wait_until(lambda: not engine.step_alive(step), 5))   # the stuck step was stopped
        self.wait("hung", ("done",))
        self.assertEqual([v for _, _, v in self.verdicts("hung")], ["STALLED", "DONE"])

    def test_a_quiet_step_with_a_command_still_running_asks_for_force_and_shows_it(self):
        bash = {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": "vendor/bin/sail artisan test --parallel"}}]}}
        self.script({"a": [[{"stream": [bash], "child": 60}, {}]]})
        self.start("lt", self.pipeline(self.agent("a", timeout=120)))
        end = time.time() + 20
        step = None
        while time.time() < end:
            step = self.state("lt").get("step")
            if step and engine.worker_children(step["pid"]):
                break
            time.sleep(0.05)
        self.assertEqual(engine.last_command(step), ("sleep 60.0", True))
        with mock.patch.object(engine, "RECENT_S", 0):   # the step has been quiet for "over 2 minutes"
            rc, out, _ = self.retry("lt")
        self.assertEqual(rc, 1)
        self.assertIn("still running: sleep 60.0", out)
        self.assertIn("long test run", out)
        self.assertIn("--force", out)
        self.assertTrue(engine.step_alive(step))   # nothing was stopped
        rc, out, err = self.retry("lt", "--force")
        self.assertEqual(rc, 0, out + err)
        self.wait("lt", ("done",))

    def test_last_command_falls_back_to_the_logs_newest_bash_call(self):
        log = os.path.join(self.tmp, "step.log")
        rows = [{"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash",
                                                                "input": {"command": "phpunit --filter Old"}}]}},
                {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash",
                                                                "input": {"command": "phpunit --filter New"}}]}},
                {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}}]
        with open(log, "w") as f:
            f.write("".join(json.dumps(r) + "\n" for r in rows))
        self.assertEqual(engine.last_command({"pid": 999999999, "log": log}), ("phpunit --filter New", False))
        with open(log, "w") as f:
            f.write("plain line one\nrunning migrations\n\n")
        self.assertEqual(engine.last_command({"pid": 999999999, "log": log}), ("running migrations", False))
        self.assertEqual(engine.last_command({"pid": 999999999, "log": "/no/such/log"}), (None, False))

    def test_heal_refuses_while_the_runs_loop_is_running(self):
        self.script({"a": [[{"sleep": 30}, {}]]})
        self.start("hl", self.pipeline(self.agent("a", timeout=120)))
        self.assertTrue(engine.wait_until(lambda: engine.loop_alive(self.common, "hl"), 20))
        rc, out, err = self.workboy("heal", "hl", "--repo", self.repo)
        self.assertEqual(rc, 1)
        self.assertIn("running right now", err)
        self.assertIn("workboy retry hl", err)
        rc, out, err = self.workboy("heal", "hl", "--repo", self.repo, "--dry-run")   # looking changes nothing: allowed
        self.assertNotIn("running right now", out + err)
        self.workboy("run", "stop", "hl", "--repo", self.repo)

    def test_inbox_keeps_files_it_does_not_handle(self):
        self.script({"a": [{"sleep": 0.5}]})
        self.start("ib", self.pipeline(self.agent("a")))
        note = os.path.join(engine.rdir(self.common, "ib"), "inbox", "notes.txt")
        with open(note, "w") as f:
            f.write("mine\n")
        self.wait("ib", ("done",))
        self.assertTrue(os.path.exists(note))

    def test_park_stops_the_running_step(self):
        spec = os.path.join(self.tmp, "spec-park.json")
        p = subprocess.Popen(["sh", "-c", "sleep 30", spec], start_new_session=True)
        self.addCleanup(lambda: (p.poll() is None and p.kill(), p.wait()))
        step = {"pid": p.pid, "boot": engine.boot_id(), "spec": spec, "stage": "a"}
        self.assertTrue(engine.step_alive(step))
        st = {"step": step, "status": "running"}
        with mock.patch.object(engine, "event"), mock.patch.object(engine, "auto_report"):
            engine.park(st, "test", "engine_error")
        self.assertTrue(engine.wait_until(lambda: p.poll() is not None, 5))
        self.assertEqual((st["status"], st["step"]), ("parked", None))


HOLDER = textwrap.dedent("""
    import sys, time
    sys.path.insert(0, {here!r})
    import containers
    with containers.session("test"):
        containers.track({common!r}, "rv1")
        print("held", flush=True)
        time.sleep(60)
""")


class ReviewHolder(unittest.TestCase):
    def setUp(self):
        self.common = tempfile.mkdtemp(prefix="workboy-retry-")
        self.addCleanup(lambda: subprocess.run(["rm", "-rf", self.common]))

    def test_own_process_is_never_the_one_stopped(self):
        with containers.session("test"):
            containers.track(self.common, "rv1")
            self.assertTrue(containers.review_alive(self.common, "rv1"))
            self.assertEqual(containers.review_holder(self.common, "rv1")["pid"], os.getpid())
            self.assertIsNone(retry.holder_pid(self.common, "rv1"))

    def test_hung_review_command_is_checked_then_stopped(self):
        p = subprocess.Popen([sys.executable, "-c", HOLDER.format(here=HERE, common=self.common)],
                             stdout=subprocess.PIPE, text=True)
        self.addCleanup(lambda: (p.poll() is None and p.kill(), p.wait(), p.stdout.close()))
        self.assertEqual(p.stdout.readline().strip(), "held")
        self.assertTrue(containers.review_alive(self.common, "rv1"))
        self.assertEqual(retry.holder_pid(self.common, "rv1"), p.pid)
        with mock.patch.object(containers, "stop_run"):
            self.assertTrue(retry.stop_review_command(self.common, "rv1", p.pid))
        self.assertFalse(containers.review_alive(self.common, "rv1"))
        self.assertTrue(engine.wait_until(lambda: p.poll() is not None, 5))

    def test_a_pid_that_is_not_the_review_command_is_refused(self):
        with containers.session("test"):
            containers.track(self.common, "rv1")
            with open(containers.review_lock_path(self.common, "rv1"), "w") as f:
                json.dump({"pid": 1, "boot": runstatus.boot_id(), "argv": ["workboy.py", "review", "run"]}, f)
            self.assertIsNone(retry.holder_pid(self.common, "rv1"))


if __name__ == "__main__":
    unittest.main()

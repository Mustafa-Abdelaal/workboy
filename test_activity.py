"""The per-run activity log (activity.py): what is written, that it never breaks a run, and that the dashboard reads it."""

import json
import os
import shutil
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import activity  # noqa: E402
import claude_adapter  # noqa: E402
import dashboard as db  # noqa: E402
import review as rv  # noqa: E402
import workboy  # noqa: E402
from test_engine import EngineCase  # noqa: E402


def rows(run_dir):
    with open(os.path.join(run_dir, activity.FILE)) as f:
        return [json.loads(line) for line in f if line.strip()]


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="wb-activity-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.addCleanup(activity.bind, activity.bound())
        activity.bind(None)


class Log(Base):
    def test_one_json_line_per_call_with_ts_kind_text_and_fields(self):
        self.assertTrue(activity.log(self.dir, "cmd", "ran it", exit_code=3, nothing=None))
        activity.log(self.dir, "note", "second")
        r = rows(self.dir)
        self.assertEqual([x["kind"] for x in r], ["cmd", "note"])
        self.assertEqual(r[0]["exit_code"], 3)
        self.assertNotIn("nothing", r[0])
        self.assertRegex(r[0]["ts"], r"^\d{4}-\d\d-\d\dT")

    def test_state_dict_and_bound_dir_resolve_to_the_run_folder(self):
        run = activity.run_dir_of(self.dir, "s1")
        os.makedirs(run)
        activity.log({"common": self.dir, "slug": "s1"}, "event", "from state")
        activity.bind(run)
        activity.log(None, "event", "from bound")
        self.assertEqual([x["text"] for x in rows(run)], ["from state", "from bound"])

    def test_never_raises_and_never_creates_a_missing_folder(self):
        gone = os.path.join(self.dir, "nope")
        self.assertFalse(activity.log(gone, "event", "x"))
        self.assertFalse(os.path.exists(gone))
        self.assertFalse(activity.log(None, "event", "nothing bound"))
        self.assertIsNone(activity.model_call(gone, "s", "p", "r"))
        activity.log_cmd(gone, ["x"], None, 0, 0.1)
        self.assertTrue(activity.log(self.dir, "event", "odd value", obj=object()))   # not JSON: written as text

    def test_secret_values_in_output_are_blanked(self):
        activity.log_cmd(self.dir, ["cat", "x"], "/w", 0, 0.5, out="APP_KEY=base64:abc\nDB_PASSWORD=hunter2\nhello\nAPI_TOKEN: t0k")
        out = rows(self.dir)[0]["stdout_tail"]
        self.assertNotIn("hunter2", out)
        self.assertNotIn("t0k", out)
        self.assertIn("DB_PASSWORD=***", out)
        self.assertIn("hello", out)

    def test_log_cmd_keeps_argv_cwd_exit_seconds_and_the_last_lines(self):
        out = "\n".join(f"line {i}" for i in range(100))
        activity.log_cmd(self.dir, ["git", "status", "a b"], "/wt", 2, 1.234, out=out, err="boom")
        r = rows(self.dir)[0]
        self.assertEqual((r["argv"], r["cwd"], r["exit_code"], r["seconds"]), (["git", "status", "a b"], "/wt", 2, 1.23))
        self.assertTrue(r["stdout_tail"].endswith("line 99"))
        self.assertEqual(len(r["stdout_tail"].split("\n")), activity.TAIL_LINES)
        self.assertEqual(r["stderr_tail"], "boom")
        self.assertIn("'a b'", r["text"])

    def test_parallel_writers_never_mix_lines(self):
        def work(n):
            for i in range(50):
                activity.log(self.dir, "event", f"w{n}-{i}", pad="x" * 3000)
        ts = [threading.Thread(target=work, args=(n,)) for n in range(6)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertEqual(len(rows(self.dir)), 300)


class ModelCalls(Base):
    def test_prompt_and_response_are_kept_whole(self):
        prompt, response = "P" * 300_000 + "\nend-of-prompt", "R" * 200_000 + "\nend-of-response"
        folder = activity.model_call(self.dir, "implement", prompt, response, extra_files={"stream.jsonl": "{}\n"},
                                     model="opus", effort="high", cost=1.5, session_id="s-1", tools=["Read", "Edit"])
        self.assertTrue(folder.endswith(os.path.join("calls", "1-implement")))
        self.assertEqual(open(os.path.join(folder, "prompt.md")).read(), prompt)
        self.assertEqual(open(os.path.join(folder, "response.md")).read(), response)
        self.assertEqual(open(os.path.join(folder, "stream.jsonl")).read(), "{}\n")
        meta = json.load(open(os.path.join(folder, "meta.json")))
        self.assertEqual((meta["model"], meta["effort"], meta["session_id"], meta["tools"]), ("opus", "high", "s-1", ["Read", "Edit"]))
        line = rows(self.dir)[0]
        self.assertEqual((line["kind"], line["call"], line["cost"]), ("model", "calls/1-implement", 1.5))
        self.assertNotIn(prompt[:100], json.dumps(line))   # the line names the files; it does not copy the text

    def test_calls_are_numbered_in_order(self):
        activity.model_call(self.dir, "a b/c", "p", "r")
        second = activity.model_call(self.dir, "review", "p", "r")
        self.assertEqual(sorted(os.listdir(os.path.join(self.dir, "calls"))), ["1-a-b-c", "2-review"])
        self.assertTrue(second.endswith("2-review"))


class Reading(Base):
    def test_read_from_an_offset_and_wait_for_a_half_written_line(self):
        for i in range(3):
            activity.log(self.dir, "event", f"e{i}")
        path = os.path.join(self.dir, activity.FILE)
        first = activity.read(path)
        self.assertEqual([r["text"] for r in first["rows"]], ["e0", "e1", "e2"])
        with open(path, "a") as f:
            f.write('{"ts": "x", "kind": "event", "te')   # a line still being written
        again = activity.read(path, first["size"])
        self.assertEqual((again["rows"], again["size"]), ([], first["size"]))
        with open(path, "a") as f:
            f.write('xt": "e3"}\n')
        self.assertEqual([r["text"] for r in activity.read(path, first["size"])["rows"]], ["e3"])
        self.assertTrue(activity.read(path, 10 ** 9)["reset"])


class Worktree(Base):
    def test_workboy_run_and_say_log_once_a_run_is_bound(self):
        activity.bind(self.dir)
        workboy.run(["sh", "-c", "echo hi; exit 3"], check=False)
        workboy.say("hello there")
        r = rows(self.dir)
        self.assertEqual((r[0]["kind"], r[0]["exit_code"], r[0]["stdout_tail"]), ("cmd", 3, "hi"))
        self.assertEqual((r[1]["kind"], r[1]["text"]), ("note", "hello there"))


class AdapterCall(Base):
    def test_invoke_keeps_the_whole_call(self):
        step = os.path.join(self.dir, "steps", "implement-1")
        script = ("import sys,json;p=sys.stdin.read();"
                  "print(json.dumps({'type':'system','model':'claude-x','session_id':'sess-9'}));"
                  "print(json.dumps({'type':'assistant','message':{'content':[{'type':'text','text':'thinking'}]}}));"
                  "print(json.dumps({'type':'result','result':'ANSWER '+str(len(p)),'total_cost_usd':0.25,'num_turns':2,"
                  "'usage':{'input_tokens':5,'output_tokens':7},'session_id':'sess-9'}))")
        cmd = ["claude-fake", "--model", "opus", "--effort", "high", "--permission-mode", "dontAsk",
               "--tools", "Read", "Grep", "--allowedTools", "Read", "Edit(/x)", "--disallowedTools", "Bash"]
        # the adapter runs cmd as given: swap the program for python, keep the flags for the facts it records
        real = [sys.executable, "-c", script]
        spec = {"step_dir": step, "worktree": self.dir, "run_dir": self.dir, "stage": {"id": "implement"}, "visit": 1, "attempt": 0}
        prompt = "do the thing\n" * 5000
        orig = claude_adapter.cmd_facts
        claude_adapter.cmd_facts = lambda c: orig(cmd)
        self.addCleanup(setattr, claude_adapter, "cmd_facts", orig)
        res = claude_adapter.ClaudeAdapter().invoke(spec, real, prompt, 30)
        self.assertEqual(res["text"], f"ANSWER {len(prompt)}")
        folder = os.path.join(self.dir, "calls", "1-implement")
        self.assertEqual(open(os.path.join(folder, "prompt.md")).read(), prompt)
        self.assertEqual(open(os.path.join(folder, "response.md")).read(), res["text"])
        self.assertIn("thinking", open(os.path.join(folder, "stream.jsonl")).read())
        meta = json.load(open(os.path.join(folder, "meta.json")))
        self.assertEqual((meta["model"], meta["effort"], meta["permission_mode"]), ("claude-x", "high", "dontAsk"))
        self.assertEqual((meta["tools"], meta["allowed_tools"], meta["disallowed_tools"]),
                         (["Read", "Grep"], ["Read", "Edit(/x)"], ["Bash"]))
        self.assertEqual((meta["cost"], meta["session_id"], meta["usage"]["output_tokens"]), (0.25, "sess-9", 7))
        self.assertGreaterEqual(meta["seconds"], 0)

    def test_cmd_facts_reads_a_real_command(self):
        cmd = claude_adapter.build_cmd({"budget_usd": 2, "slim_start": True}, "opus", "high", ["Read", "Edit(/r)"], ["Bash"], ["/o"])
        f = claude_adapter.cmd_facts(cmd)
        self.assertEqual((f["model"], f["effort"], f["permission_mode"], f["max_budget_usd"]), ("opus", "high", "acceptEdits", "2"))
        self.assertIn("Read", f["tools"])
        self.assertEqual(f["disallowed_tools"], ["Bash"])
        self.assertEqual(f["add_dirs"], ["/o"])


class EnginePipeline(EngineCase):
    def test_a_run_writes_its_story_and_the_status_points_at_it(self):
        pipe = self.pipeline(self.agent("build", 'outputs = ["out.txt"]') + self.agent("done-check"))
        self.script({"build": {"files": {"out.txt": "x"}}})
        self.start("act1", pipe)
        st = self.wait("act1", ("done", "parked"))
        self.assertEqual(st["status"], "done")
        run = os.path.join(self.common, "workboy", "runs", "act1")
        r = rows(run)
        kinds = {x["kind"] for x in r}
        self.assertTrue({"event", "stage", "git", "worktree", "cmd", "step"} <= kinds, kinds)
        self.assertTrue(any(x["kind"] == "event" and x["text"].startswith("started build") for x in r))
        ends = [x for x in r if x["kind"] == "stage"]
        self.assertEqual([(x["stage"], x["verdict"]) for x in ends], [("build", "DONE"), ("done-check", "DONE")])
        self.assertTrue(any(x["kind"] == "git" and x["text"].startswith("commit:") for x in r))
        self.assertTrue(any(x["kind"] == "worktree" and x.get("action") == "create" for x in r))
        # everything that went to events.log is in the activity log too
        events = [l.split(" ", 2)[2].rstrip("\n") for l in open(os.path.join(run, "events.log"))]
        self.assertEqual([x["text"] for x in r if x["kind"] == "event"][-len(events):], events)
        import runstatus
        status = json.load(open(runstatus.status_path(self.common, "act1")))
        self.assertEqual(status["activity"], os.path.join(run, activity.FILE))


class DashboardApi(Base):
    def setUp(self):
        super().setUp()
        self.root = os.path.join(self.dir, "data")
        run = os.path.join(self.dir, "repo", ".git", "workboy", "runs", "s1")
        os.makedirs(run)
        os.makedirs(os.path.join(self.root, "runs", "repo-s1"))
        self.run = run
        activity.log(run, "event", "hello")
        activity.model_call(run, "plan", "the prompt", "the answer", model="opus")
        self.write_status(activity=os.path.join(run, activity.FILE))

    def write_status(self, **kw):
        st = {"id": "s1", "repo": "repo", "repo_path": os.path.join(self.dir, "repo"), "kind": "build", "state": "running"}
        st.update(kw)
        with open(os.path.join(self.root, "runs", "repo-s1", "status.json"), "w") as f:
            json.dump(st, f)

    def test_rows_and_call_files_are_served(self):
        out = db.read_activity(self.root, "repo-s1")
        self.assertEqual([x["kind"] for x in out["rows"]], ["event", "model"])
        again = db.read_activity(self.root, "repo-s1", out["size"])
        self.assertEqual(again["rows"], [])
        self.assertEqual(db.read_call_file(self.root, "repo-s1", "1-plan", "prompt")["text"], "the prompt")
        self.assertEqual(db.read_call_file(self.root, "repo-s1", "1-plan", "response")["text"], "the answer")
        self.assertTrue(db.load_runs(self.root)[0]["has_activity"])

    def test_refuses_paths_outside_and_odd_names(self):
        for call in ("../x", "1-plan/../../x", "", None):
            with self.assertRaises(db.Refused):
                db.read_call_file(self.root, "repo-s1", call, "prompt")
        with self.assertRaises(db.Refused):
            db.read_call_file(self.root, "repo-s1", "1-plan", "../prompt")
        self.write_status(activity="/etc/passwd", repo_path="/")
        self.assertEqual(db.read_activity(self.root, "repo-s1")["path"], None)

    def test_a_run_without_activity_shows_an_empty_list(self):
        self.write_status()
        self.assertEqual(db.read_activity(self.root, "repo-s1")["rows"], [])


class Review(Base):
    def test_review_binds_to_its_run_folder(self):
        common = os.path.join(self.dir, "repo", ".git")
        os.makedirs(os.path.join(common, "workboy", "runs", "rv-7"))
        rv.bind_activity({"repo": {"common": common}, "run_slug": "rv-7"})
        rv.say("starting the review")
        self.assertEqual(rows(os.path.join(common, "workboy", "runs", "rv-7"))[0]["text"], "starting the review")


if __name__ == "__main__":
    unittest.main()

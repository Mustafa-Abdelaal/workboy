"""workboy dashboard: saving an edited Markdown file (only .md inside the data folder, never a stale copy, written
atomically), the log timeline parser (logview) against a trimmed real log, reading the log a piece at a time, and the
run overview's stage strip. No az, git or claude call is made; every server is closed at the end."""

import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import dashboard as db  # noqa: E402
import logview  # noqa: E402
from test_dashboard import ServerCase, write_status  # noqa: E402

FIXTURE = os.path.join(HERE, "fixtures", "logs", "claude-stream.log")
BASE = "/home/owner/Projects/app-run-demo"


class WriteMd(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="wb-edit-")
        self.out = tempfile.mkdtemp(prefix="wb-edit-out-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.addCleanup(shutil.rmtree, self.out, True)
        os.makedirs(os.path.join(self.root, "plans"))
        self.md = os.path.join(self.root, "plans", "a.md")
        with open(self.md, "w") as f:
            f.write("# old\n")
        with open(os.path.join(self.root, "plans", "notes.txt"), "w") as f:
            f.write("txt")
        with open(os.path.join(self.out, "secret.md"), "w") as f:
            f.write("outside")
        self.h = db.content_hash(b"# old\n")

    def refused(self, rel, status, text="new", h=None):
        with self.assertRaises(db.Refused, msg=rel) as cm:
            db.write_md(self.root, rel, text, h or self.h)
        self.assertEqual(cm.exception.status, status, rel)

    def test_good_write_saved_atomically(self):
        out = db.write_md(self.root, "plans/a.md", "# new\n", self.h)
        with open(self.md) as f:
            self.assertEqual(f.read(), "# new\n")
        self.assertEqual(out["hash"], db.content_hash(b"# new\n"))
        self.assertEqual(sorted(os.listdir(os.path.join(self.root, "plans"))), ["a.md", "notes.txt"])  # no temp left

    def test_path_escapes_refused(self):
        os.symlink(os.path.join(self.out, "secret.md"), os.path.join(self.root, "plans", "link.md"))
        os.symlink(self.out, os.path.join(self.root, "outdir"))
        for rel in ("../x.md", "plans/../../x.md", "/etc/x.md", "plans/link.md", "outdir/secret.md", ".git/x.md"):
            self.refused(rel, 403)
        with open(os.path.join(self.out, "secret.md")) as f:
            self.assertEqual(f.read(), "outside")

    def test_non_md_refused(self):
        self.refused("plans/notes.txt", 403)
        os.symlink(os.path.join(self.root, "plans", "notes.txt"), os.path.join(self.root, "plans", "fake.md"))
        self.refused("plans/fake.md", 403)   # named .md, but the real file is not
        with open(os.path.join(self.root, "plans", "notes.txt")) as f:
            self.assertEqual(f.read(), "txt")

    def test_stale_write_refused(self):
        with open(self.md, "w") as f:
            f.write("# changed by someone else\n")
        self.refused("plans/a.md", 409)
        with open(self.md) as f:
            self.assertEqual(f.read(), "# changed by someone else\n")

    def test_bad_input(self):
        self.refused("plans/missing.md", 404)
        self.refused("plans/a.md", 400, h="nothex")
        self.refused("plans/a.md", 400, text=5)


class SaveEndpoint(ServerCase):
    def setUp(self):
        super().setUp()
        os.makedirs(os.path.join(self.root, "plans"), exist_ok=True)
        with open(os.path.join(self.root, "plans", "a.md"), "w") as f:
            f.write("# old\n")

    def test_round_trip_and_checks(self):
        st, body, hdr = self.req("GET", "/api/file?path=plans/a.md")
        self.assertEqual(st, 200)
        h = hdr.get("X-File-Hash")
        self.assertEqual(h, db.content_hash(body))
        save = {"path": "plans/a.md", "text": "# new\n", "hash": h}
        self.assertEqual(self.req("POST", "/api/file/save", save, token=None)[0], 403)
        self.assertEqual(self.req("POST", "/api/file/save", save, origin="http://evil.example")[0], 403)
        st, body, _ = self.req("POST", "/api/file/save", save)
        self.assertEqual(st, 200, body)
        self.assertEqual(self.req("POST", "/api/file/save", save)[0], 409)   # the old hash is now stale
        with open(os.path.join(self.root, "plans", "a.md")) as f:
            self.assertEqual(f.read(), "# new\n")


class LogParser(unittest.TestCase):
    def test_fixture_rows(self):
        out = logview.read_events(FIXTURE, None, BASE)
        ev = out["events"]
        kinds = [e["kind"] for e in ev]
        self.assertEqual(kinds[0], "header")
        for k in ("start", "bash", "result", "read", "edit", "search", "say", "done", "agent", "denied", "raw"):
            self.assertIn(k, kinds)
        self.assertNotIn("thinking_tokens", json.dumps(ev))      # noise rows are dropped
        texts = [e["text"] for e in ev]
        self.assertIn("Ran `vendor/bin/pint --test`", texts)     # the worktree `cd ... &&` is stripped
        fail = next(e for e in ev if e.get("ref") == "toolu_fail1")
        self.assertTrue(fail["error"])
        self.assertEqual(fail["exit"], 1)
        self.assertTrue(next(e for e in ev if e["kind"] == "denied")["error"])
        done = next(e for e in ev if e["kind"] == "done")
        self.assertIn("122 turns", done["text"])
        self.assertIn("$7.69", done["text"])
        sub = next(e for e in ev if "validateStock" in e["text"])
        self.assertTrue(sub["sub"])
        self.assertEqual(sub["text"], "Searched for `validateStock` in `app`")
        self.assertTrue(next(e for e in ev if e["kind"] == "raw")["text"].startswith('{"type":"brand_new_event"'))
        self.assertEqual(out["size"], os.path.getsize(FIXTURE))

    def test_incremental_and_partial_line(self):
        d = tempfile.mkdtemp(prefix="wb-log-")
        self.addCleanup(shutil.rmtree, d, True)
        p = os.path.join(d, "log")
        with open(FIXTURE, "rb") as f:
            lines = f.read().splitlines(keepends=True)
        with open(p, "wb") as f:
            f.writelines(lines[:10])
            f.write(lines[10][:25])                 # a half-written line: not parsed yet
        first = logview.read_events(p, None, BASE)
        self.assertEqual(first["size"], sum(len(x) for x in lines[:10]))
        with open(p, "ab") as f:
            f.write(lines[10][25:])
            f.writelines(lines[11:])
        more = logview.read_events(p, first["size"], BASE)
        self.assertFalse(more["reset"])
        self.assertEqual(more["size"], os.path.getsize(p))
        whole = logview.read_events(p, None, BASE)
        self.assertEqual(len(first["events"]) + len(more["events"]), len(whole["events"]))
        again = logview.read_events(p, more["size"], BASE)
        self.assertEqual(again["events"], [])
        self.assertTrue(logview.read_events(p, more["size"] + 99, BASE)["reset"])   # file shrank: start over

    def test_big_log_reads_only_the_tail(self):
        d = tempfile.mkdtemp(prefix="wb-log-")
        self.addCleanup(shutil.rmtree, d, True)
        p = os.path.join(d, "log")
        row = json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "x" * 200}]}}) + "\n"
        with open(p, "w") as f:
            f.write(row * 6000)                     # about 1.4 MB, over the tail size
        out = logview.read_events(p, None, None)
        self.assertTrue(out["reset"])
        self.assertLessEqual(len(out["events"]), logview.MAX_EVENTS)
        self.assertTrue(all(e["kind"] == "say" for e in out["events"]))   # the cut first line is dropped, not garbled

    def test_plain_text_log(self):
        d = tempfile.mkdtemp(prefix="wb-log-")
        self.addCleanup(shutil.rmtree, d, True)
        p = os.path.join(d, "log")
        with open(p, "w") as f:
            f.write("running tests\nTests: 3 passed\nFAILED tests/x.py::test_a\n")
        ev = logview.read_events(p, None, None)["events"]
        self.assertEqual([e["kind"] for e in ev], ["out", "out", "out"])
        self.assertEqual([e["error"] for e in ev], [False, False, True])


class Overview(unittest.TestCase):
    def test_stage_state(self):
        self.assertEqual(db.stage_state("implement", "running", "implement", None), "running")
        self.assertEqual(db.stage_state("implement", "waiting", "implement", None), "waiting")
        self.assertEqual(db.stage_state("implement", "parked", "implement", "BLOCKED"), "parked")
        self.assertEqual(db.stage_state("plan", "running", "implement", "DONE"), "done")
        self.assertEqual(db.stage_state("review", "running", "implement", None), "todo")
        self.assertEqual(db.stage_state("review", "done", "ship", None), "skipped")

    def test_overview_without_state_file(self):
        root = tempfile.mkdtemp(prefix="wb-ov-")
        self.addCleanup(shutil.rmtree, root, True)
        write_status(root, "repo-a")
        ov = db.run_overview(root, "repo-a")
        self.assertEqual(ov["folder"], "repo-a")
        self.assertEqual(ov["stages"], [])
        self.assertEqual(db.read_log_events(root, "repo-a")["path"], None)


if __name__ == "__main__":
    unittest.main()

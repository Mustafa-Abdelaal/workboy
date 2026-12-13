"""Feature backlogs: add, list, mark done, transfer to the main backlog (once only), the command line, and the dashboard's
API for them. Everything runs in a temp data folder."""

import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: temp data folder)
import dashboard as db  # noqa: E402
import featurebacklog as fb  # noqa: E402
import workboy  # noqa: E402
from test_dashboard import ServerCase  # noqa: E402

MAIN = "# Backlog\n\n## Items\n- [ ] pms: old item (size: S) [status: todo]\n"


def make_root():
    root = tempfile.mkdtemp(prefix="wb-fbl-")
    os.makedirs(os.path.join(root, "backlog"))
    with open(os.path.join(root, "backlog", "BACKLOG.md"), "w") as f:
        f.write(MAIN)
    os.makedirs(os.path.join(root, "plans", "pms", "invoices"))
    return root


def read(root, *p):
    with open(os.path.join(root, *p)) as f:
        return f.read()


class Core(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        self.addCleanup(shutil.rmtree, self.root, True)

    def test_add_list_and_format(self):
        fb.add("pms", "invoices", "check the rounding", size="s", source="review F3", root=self.root)
        fb.add("pms", "invoices", "rename the column", root=self.root)
        text = read(self.root, "plans", "pms", "invoices", "BACKLOG.md")
        self.assertIn("- [ ] check the rounding (size: S) [source: review F3]\n", text)
        self.assertIn("- [ ] rename the column\n", text)
        items = fb.list_items("pms", "invoices", root=self.root)
        self.assertEqual([(i["text"], i["size"], i["source"], i["state"]) for i in items],
                         [("check the rounding", "S", "review F3", "open"), ("rename the column", None, None, "open")])

    def test_duplicate_open_item_not_added_twice(self):
        fb.add("pms", "invoices", "same", root=self.root)
        fb.add("pms", "invoices", "same", root=self.root)
        self.assertEqual(len(fb.list_items("pms", "invoices", root=self.root)), 1)

    def test_bad_input(self):
        for args in (("../x", "f", "t"), ("r", "a/b", "t"), ("r", "f", "  ")):
            with self.assertRaises(fb.BacklogError):
                fb.add(*args, root=self.root)
        with self.assertRaises(fb.BacklogError):
            fb.add("pms", "invoices", "t", size="XXL", root=self.root)

    def test_done_marks_one_item(self):
        a = fb.add("pms", "invoices", "one", root=self.root)
        fb.add("pms", "invoices", "two", root=self.root)
        fb.done("pms", "invoices", a["id"], root=self.root)
        self.assertEqual([i["state"] for i in fb.list_items("pms", "invoices", root=self.root)], ["done", "open"])
        with self.assertRaises(fb.BacklogError):
            fb.done("pms", "invoices", a["id"], root=self.root)   # no longer open

    def test_transfer_moves_open_items_once(self):
        fb.add("pms", "invoices", "open one", size="L", source="F9", root=self.root)
        fb.add("pms", "invoices", "open two", root=self.root)
        d = fb.add("pms", "invoices", "finished", root=self.root)
        fb.done("pms", "invoices", d["id"], root=self.root)
        moved = fb.transfer("pms", "invoices", root=self.root)
        self.assertEqual(moved, [
            "- [ ] pms: open one. From feature invoices (F9). (size: L) [status: todo]",
            "- [ ] pms: open two. From feature invoices. (size: M) [status: todo]"])
        main = read(self.root, "backlog", "BACKLOG.md")
        self.assertTrue(main.startswith(MAIN))
        self.assertEqual(main[len(MAIN):], "\n".join(moved) + "\n")
        self.assertEqual([i["state"] for i in fb.list_items("pms", "invoices", root=self.root)], ["moved", "moved", "done"])
        self.assertEqual(fb.transfer("pms", "invoices", root=self.root), [])   # second run: nothing
        self.assertEqual(read(self.root, "backlog", "BACKLOG.md"), main)
        self.assertEqual(sorted(os.listdir(os.path.join(self.root, "backlog"))), ["BACKLOG.md"])   # no temp file left

    def test_transfer_skips_line_already_in_main(self):
        fb.add("pms", "invoices", "twice", root=self.root)
        fb.transfer("pms", "invoices", root=self.root)
        p = os.path.join(self.root, "plans", "pms", "invoices", "BACKLOG.md")
        with open(p) as f:   # a crash after the main write: the feature file still says open
            t = f.read().replace("[moved]", "[ ]")
        with open(p, "w") as f:
            f.write(t)
        self.assertEqual(fb.transfer("pms", "invoices", root=self.root), [])
        self.assertEqual(read(self.root, "backlog", "BACKLOG.md").count("pms: twice"), 1)

    def test_transfer_without_backlog_or_main(self):
        with self.assertRaises(fb.BacklogError):
            fb.transfer("pms", "invoices", root=self.root)
        fb.add("pms", "invoices", "x", root=self.root)
        os.unlink(os.path.join(self.root, "backlog", "BACKLOG.md"))
        with self.assertRaises(fb.BacklogError):
            fb.transfer("pms", "invoices", root=self.root)

    def test_features_counts(self):
        fb.add("pms", "invoices", "a", root=self.root)
        os.makedirs(os.path.join(self.root, "plans", "pms", "empty"))
        with open(os.path.join(self.root, "plans", "workboy-v2.md"), "w") as f:
            f.write("x")
        got = {(f["feature"], f["open"], f["has_backlog"]) for f in fb.features(self.root)}
        self.assertEqual(got, {("invoices", 1, True), ("empty", 0, False)})


class Cli(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.old = os.environ["WORKBOY_DATA_DIR"]
        os.environ["WORKBOY_DATA_DIR"] = self.root
        self.addCleanup(os.environ.__setitem__, "WORKBOY_DATA_DIR", self.old)

    def run_cli(self, *argv):
        out = io.StringIO()
        with redirect_stdout(out):
            rc = workboy.main(list(argv))
        return rc, out.getvalue()

    def test_add_list_transfer(self):
        self.assertEqual(self.run_cli("backlog", "add", "pms", "invoices", "fix it", "--size", "S")[0], 0)
        rc, out = self.run_cli("backlog", "list", "pms", "invoices")
        self.assertIn("[ ] fix it (size: S)", out)
        self.assertIn("pms/invoices: 1 open", self.run_cli("backlog", "list")[1])
        rc, out = self.run_cli("backlog", "transfer", "pms", "invoices")
        self.assertIn("moved: - [ ] pms: fix it.", out)
        self.assertIn("nothing to move", self.run_cli("backlog", "transfer", "pms", "invoices")[1])

    def test_missing_backlog_is_an_error(self):
        self.assertEqual(self.run_cli("backlog", "transfer", "pms", "invoices")[0], 1)


class Dashboard(ServerCase):
    def setUp(self):
        self.root = make_root()
        super().setUp()

    def call(self, method, path, body=None):
        st, data, _ = self.req(method, path, body)
        return st, json.loads(data)

    def test_round_trip(self):
        st, j = self.call("POST", "/api/backlog/add", {"repo": "pms", "feature": "invoices", "text": "from the page", "size": "M"})
        self.assertEqual(st, 200)
        self.assertEqual([(i["text"], i["size"]) for i in j["items"]], [("from the page", "M")])
        st, j = self.call("GET", "/api/backlogs")
        self.assertEqual((st, j[0]["open"]), (200, 1))
        st, j = self.call("GET", "/api/backlog?repo=pms&feature=invoices")
        iid = j["items"][0]["id"]
        st, j = self.call("POST", "/api/backlog/add", {"repo": "pms", "feature": "invoices", "text": "second"})
        st, j = self.call("POST", "/api/backlog/done", {"repo": "pms", "feature": "invoices", "id": iid})
        self.assertEqual([i["state"] for i in j["items"]], ["done", "open"])
        st, j = self.call("POST", "/api/backlog/transfer", {"repo": "pms", "feature": "invoices"})
        self.assertEqual(len(j["moved"]), 1)
        self.assertIn("pms: second. From feature invoices.", read(self.root, "backlog", "BACKLOG.md"))
        st, j = self.call("POST", "/api/backlog/transfer", {"repo": "pms", "feature": "invoices"})
        self.assertEqual(j["moved"], [])

    def test_refusals(self):
        for body, want in (({"repo": "..", "feature": "x", "text": "t"}, 400),
                           ({"repo": "pms", "feature": "nope", "text": "t"}, 404),
                           ({"repo": "pms", "feature": "invoices", "text": " "}, 400),
                           ({"repo": "pms", "feature": "invoices", "text": "t", "size": "XXL"}, 400)):
            self.assertEqual(self.call("POST", "/api/backlog/add", body)[0], want, body)
        self.assertEqual(self.call("POST", "/api/backlog/done", {"repo": "pms", "feature": "invoices", "id": "zz"})[0], 409)
        self.assertEqual(self.call("POST", "/api/backlog/transfer", {"repo": "pms", "feature": "invoices"})[0], 409)
        st, _, _ = self.req("POST", "/api/backlog/add", {"repo": "pms", "feature": "invoices", "text": "t"}, token=None)
        self.assertEqual(st, 403)


if __name__ == "__main__":
    unittest.main()

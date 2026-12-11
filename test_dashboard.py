"""workboy dashboard: path containment, the token, Host and Origin checks, the verdict write/read round trip, the post
confirmation (no yes, a changed preview or a moved PR commit: nothing posted), the runs list, the run buttons, and change
detection through to the SSE stream. Every az, git and offload call is mocked; every server is closed at the end."""

import http.client
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import dashboard as db  # noqa: E402
import review_post as rp  # noqa: E402
import review_stages as rs  # noqa: E402
from test_review_post import TEMPLATE, PostBase, finding  # noqa: E402

TOKEN = "t0ken-for-tests"


class SafePath(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="wb-dash-")
        self.out = tempfile.mkdtemp(prefix="wb-dash-out-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.addCleanup(shutil.rmtree, self.out, True)
        os.makedirs(os.path.join(self.root, "plans"))
        os.makedirs(os.path.join(self.root, ".git"))
        for rel in ("plans/a.md", ".git/config", ".dashboard.json"):
            with open(os.path.join(self.root, rel), "w") as f:
                f.write("x")
        with open(os.path.join(self.out, "secret"), "w") as f:
            f.write("s")

    def refused(self, rel):
        with self.assertRaises(db.Refused, msg=rel) as cm:
            db.safe_path(self.root, rel)
        self.assertEqual(cm.exception.status, 403)

    def test_inside(self):
        self.assertEqual(db.safe_path(self.root, "plans/a.md"), os.path.realpath(os.path.join(self.root, "plans/a.md")))
        self.assertEqual(db.safe_path(self.root, "./plans//a.md"), os.path.realpath(os.path.join(self.root, "plans/a.md")))

    def test_escapes_and_hidden(self):
        for rel in ("../x", "plans/../../x", "/etc/passwd", "~/x", "", ".", "plans/\x00a", ".git/config", ".dashboard.json",
                    "plans/../.git/config", None, 5):
            self.refused(rel)

    def test_symlinks(self):
        os.symlink(os.path.join(self.out, "secret"), os.path.join(self.root, "plans", "out"))
        os.symlink(self.out, os.path.join(self.root, "outdir"))
        os.symlink(os.path.join(self.root, ".git", "config"), os.path.join(self.root, "plans", "gitcfg"))
        os.symlink(os.path.join(self.root, "plans", "a.md"), os.path.join(self.root, "plans", "inside"))
        for rel in ("plans/out", "outdir/secret", "plans/gitcfg"):
            self.refused(rel)
        self.assertTrue(db.safe_path(self.root, "plans/inside").endswith("plans/a.md"))

    def test_tree_hides_git_and_state(self):
        self.assertEqual([f["path"] for f in db.tree(self.root)], ["plans/a.md"])


class ServerCase(unittest.TestCase):
    """A real server on 127.0.0.1 (any free port) over a temp data folder; its watcher only polls when told to."""

    root = None

    def setUp(self):
        self.root = self.root or tempfile.mkdtemp(prefix="wb-dash-root-")
        if not self.root.startswith(testenv.DATA_DIR):
            self.addCleanup(shutil.rmtree, self.root, True)
        self.srv = db.DashboardServer(self.root, TOKEN, 0, watcher_factory=lambda r, pub: db.PollWatcher(r, pub, 3600))
        threading.Thread(target=self.srv.serve_forever, kwargs={"poll_interval": 30}, daemon=True).start()
        self.addCleanup(self.srv.close)
        self.port = self.srv.server_address[1]
        self.host = f"127.0.0.1:{self.port}"

    def req(self, method, path, body=None, host=None, token="header", origin=None, ctype="application/json",
            raw=None, length=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        self.addCleanup(c.close)
        h = {"Host": host or self.host}
        if token == "header":
            h["X-Workboy-Token"] = TOKEN
        elif token == "cookie":   # what the old login cookie looked like: no longer accepted anywhere
            h["Cookie"] = f"other=1; workboy_dashboard_{self.port}={TOKEN}"
        elif token:
            h["X-Workboy-Token"] = token
        if origin:
            h["Origin"] = origin
        data = raw
        if body is not None:
            data = json.dumps(body).encode()
            h["Content-Type"] = ctype
        if length is not None:
            h["Content-Type"] = ctype
            c.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
            for k, v in dict(h, **{"Content-Length": length}).items():
                c.putheader(k, v)
            c.endheaders(data)
        else:
            c.request(method, path, body=data, headers=h)
        r = c.getresponse()
        return r.status, r.read(), dict(r.getheaders())


class Security(ServerCase):
    def setUp(self):
        super().setUp()
        os.makedirs(os.path.join(self.root, "plans"))
        with open(os.path.join(self.root, "plans", "a.md"), "w") as f:
            f.write("# hello\n")

    def test_token_needed(self):
        self.assertEqual(self.req("GET", "/api/tree", token=None)[0], 403)
        self.assertEqual(self.req("GET", "/api/tree", token="wrong")[0], 403)
        self.assertEqual(self.req("GET", "/events", token=None)[0], 403)
        st, body, _ = self.req("GET", "/api/tree")
        self.assertEqual((st, [f["path"] for f in json.loads(body)]), (200, ["plans/a.md"]))
        self.assertEqual(self.req("GET", "/api/file?path=plans/a.md")[1], b"# hello\n")

    def test_cookie_alone_is_refused(self):
        self.assertEqual(self.req("GET", "/api/tree", token="cookie")[0], 403)
        self.assertEqual(self.req("GET", "/api/file?path=plans/a.md", token="cookie")[0], 403)
        self.assertEqual(self.req("GET", "/events", token="cookie")[0], 403)
        st, body, h = self.req("GET", "/", token="cookie")
        self.assertEqual(st, 200)
        self.assertNotIn(TOKEN.encode(), body)
        self.assertNotIn("Set-Cookie", h)

    def test_query_token_only_on_page_and_stream(self):
        self.assertEqual(self.req("GET", f"/api/tree?token={TOKEN}", token=None)[0], 403)
        self.assertEqual(self.req("GET", f"/api/file?path=plans/a.md&token={TOKEN}", token=None)[0], 403)
        self.assertEqual(self.req("POST", f"/api/run/stop?token={TOKEN}", {"run": "x"}, token=None)[0], 403)
        self.assertEqual(self.req("GET", "/events?token=nope", token=None)[0], 403)

    def test_page_link(self):
        st, body, h = self.req("GET", f"/?token={TOKEN}", token=None)
        self.assertEqual(st, 200)
        self.assertIn(f'content="{TOKEN}"'.encode(), body)
        self.assertNotIn("Set-Cookie", h)
        self.assertEqual(h["Referrer-Policy"], "no-referrer")
        self.assertEqual(h["Cache-Control"], "no-store")
        self.assertIn("script-src 'self'", h["Content-Security-Policy"])
        self.assertEqual(self.req("GET", "/?token=nope", token=None)[0], 403)
        st, body, _ = self.req("GET", "/", token=None)          # the empty shell: no token, no data
        self.assertEqual(st, 200)
        self.assertIn(b'content=""', body)
        self.assertEqual(self.req("GET", "/static/app.js", token=None)[0], 200)   # our own code, no data
        for path in ("/api/tree", "/static/nope.js", "/api/ping"):
            h = self.req("GET", path, token=None)[2]
            self.assertEqual((h["Referrer-Policy"], h["Cache-Control"]), ("no-referrer", "no-store"), path)

    def test_one_time_code(self):
        st, body, _ = self.req("POST", "/api/launch-code", {})
        code = json.loads(body)["code"]
        self.assertEqual(self.req("POST", "/api/launch-code", {}, token=None)[0], 403)
        st, body, _ = self.req("GET", f"/?code={code}", token=None)
        self.assertEqual(st, 200)
        self.assertIn(f'content="{TOKEN}"'.encode(), body)
        self.assertEqual(self.req("GET", f"/?code={code}", token=None)[0], 403)     # used once
        self.assertEqual(self.req("GET", "/?code=made-up", token=None)[0], 403)
        code = self.srv.new_code()
        self.srv.codes[code] = time.monotonic() - 1                                 # older than a minute
        self.assertEqual(self.req("GET", f"/?code={code}", token=None)[0], 403)
        state = {"port": self.port, "token": TOKEN}
        url = db.launch_url(state)
        self.assertNotIn(TOKEN, url)
        self.assertTrue(url.startswith(f"http://127.0.0.1:{self.port}/?code="))
        self.assertIsNone(db.launch_url(dict(state, token="wrong")))

    def test_bad_content_length(self):
        for length in ("abc", "-1", "", "1e3", "²", " "):
            st = self.req("POST", "/api/run/stop", token="header", raw=b'{"run": "x"}', length=length)[0]
            self.assertEqual(st, 400, repr(length))
        st = self.req("POST", "/api/run/stop", raw=b"{}", length=str(db.MAX_BODY + 1))[0]
        self.assertEqual(st, 413)
        self.assertEqual(self.req("POST", "/api/run/stop", raw=b'{"run": "x"}', length="12")[0], 404)   # no run x

    def test_host_checked(self):
        self.assertEqual(self.req("GET", "/api/tree", host=f"evil.example:{self.port}")[0], 403)
        self.assertEqual(self.req("GET", "/api/tree", host="127.0.0.1:1")[0], 403)
        self.assertEqual(self.req("GET", "/api/tree", host=f"localhost:{self.port}")[0], 200)

    def test_paths_contained(self):
        for p in ("../etc/passwd", "%2e%2e/x", "/etc/passwd", ".git/config", ".dashboard.json"):
            self.assertEqual(self.req("GET", f"/api/file?path={p}")[0], 403, p)
        self.assertEqual(self.req("GET", "/static/../dashboard.py")[0], 404)

    def test_posts_need_header_origin_and_json(self):
        body = {"run": "x"}
        self.assertEqual(self.req("POST", "/api/run/stop", body, token="cookie")[0], 403)   # a cookie alone never acts
        self.assertEqual(self.req("POST", "/api/run/stop", body, origin="http://evil.example")[0], 403)
        self.assertEqual(self.req("POST", "/api/run/stop", body, origin=f"http://localhost:{self.port + 1}")[0], 403)
        self.assertEqual(self.req("POST", "/api/run/stop", body, host=f"evil.example:{self.port}")[0], 403)
        self.assertEqual(self.req("POST", "/api/run/stop", body, ctype="text/plain")[0], 415)
        self.assertEqual(self.req("POST", "/api/run/stop", body, origin=f"http://127.0.0.1:{self.port}")[0], 404)  # no run x
        self.assertEqual(self.req("POST", "/api/run/rm", body)[0], 404)
        self.assertEqual(self.req("GET", "/api/run/stop")[0], 404)   # state changes are POST only


class VerdictRoundTrip(unittest.TestCase):
    def test_template_then_change(self):
        md = "# Review\n\n## Findings\n\n" + rs.render_finding(finding("F1")) + rs.render_finding(finding("F2")) \
             + "\n## Cost by stage\n\nVerdict: approve\n"
        md2 = rp.set_verdict_text(md, "F1", "reject", "already guarded\nin the  controller")
        v = rp.parse_verdicts(md2, ["F1", "F2"])
        self.assertEqual((v["F1"]["verdict"], v["F1"]["reason"]), ("reject", "already guarded in the controller"))
        self.assertEqual(v["F2"]["verdict"], "pending")
        md3 = rp.set_verdict_text(md2, "f1", "approve", "real bug: 100 EGP | 80 EGP · twice")
        v = rp.parse_verdicts(md3, ["F1"])["F1"]
        self.assertEqual((v["verdict"], v["reason"]), ("approve", "real bug: 100 EGP | 80 EGP · twice"))
        self.assertEqual(md3.count("Verdict:"), md.count("Verdict:"))
        self.assertTrue(md3.endswith("## Cost by stage\n\nVerdict: approve\n"))

    def test_duplicates_and_missing(self):
        md = "\n".join(["## Findings", "### F1 · a", "Verdict: approve", "text", "**Verdict:** reject", "",
                        "### F2 · b", "no line here", "", "", "### T1 · fixed · thread", "> reply", "", "## Later", "x"])
        self.assertEqual(rp.parse_verdicts(md, ["F1"])["F1"]["verdict"], "unreadable")
        md = rp.set_verdict_text(md, "F1", "reject", "no")
        md = rp.set_verdict_text(md, "F2", "approve", "yes")
        md = rp.set_verdict_text(md, "T1", "approve", "")
        v = rp.parse_verdicts(md, ["F1", "F2", "T1"])
        self.assertEqual({k: (x["verdict"], x["reason"]) for k, x in v.items()},
                         {"F1": ("reject", "no"), "F2": ("approve", "yes"), "T1": ("approve", "")})
        self.assertEqual(md.count("Verdict:"), 3)
        self.assertIn("no line here\n\nVerdict: approve · reason: yes\n", md)
        self.assertTrue(md.endswith("## Later\nx"))

    def test_code_blocks_are_not_verdicts(self):
        # a fix whose code has a `verdict = ...` line, a `# comment` and even a fake heading: none of it is the review
        md = "\n".join(["## Findings", "### F1 · a", "text", "```python", "verdict = compute()", "# not a heading",
                        "### F2 · fake", "Verdict: approve", "```", "",
                        "~~~", "verdict: reject", "~~~", "",
                        "Verdict: approve | reject · reason:", "", "### F2 · b", "Verdict: approve | reject · reason:", ""])
        v = rp.parse_verdicts(md, ["F1", "F2"])
        self.assertEqual((v["F1"]["verdict"], v["F1"]["line"]), ("pending", "Verdict: approve | reject · reason:"))
        self.assertEqual(v["F2"]["verdict"], "pending")
        md2 = rp.set_verdict_text(md, "F1", "reject", "already guarded")
        self.assertIn("```python\nverdict = compute()\n# not a heading\n### F2 · fake\nVerdict: approve\n```", md2)
        self.assertIn("~~~\nverdict: reject\n~~~", md2)
        self.assertIn("\nVerdict: reject · reason: already guarded\n\n### F2 · b", md2)
        self.assertEqual(len(md2.split("\n")), len(md.split("\n")))
        v = rp.parse_verdicts(md2, ["F1", "F2"])
        self.assertEqual((v["F1"]["verdict"], v["F2"]["verdict"]), ("reject", "pending"))

    def test_last_verdict_line_is_replaced(self):
        md = "\n".join(["### F1 · a", "Verdict: approve", "text", "Verdict: approve | reject · reason:", "end"])
        self.assertEqual(rp.set_verdict_text(md, "F1", "reject", "no"),
                         "\n".join(["### F1 · a", "text", "Verdict: reject · reason: no", "end"]))

    def test_refusals(self):
        with self.assertRaises(rp.PostError):
            rp.set_verdict_text("### F1 · a\n", "F2", "approve", "")
        with self.assertRaises(rp.PostError):
            rp.set_verdict_text("### F1 · a\n", "F1", "maybe", "")
        with self.assertRaises(rp.PostError):
            rp.set_verdict_text("### F1 · a\n", "X1", "approve", "")


class ReviewPage(PostBase, ServerCase):
    """Verdict buttons and posting through the server, on the review folder PostBase builds (az and git mocked)."""

    root = testenv.DATA_DIR

    def setUp(self):
        PostBase.setUp(self)
        ServerCase.setUp(self)

    def test_verdict_endpoint_writes_the_file(self):
        st, body, _ = self.req("GET", f"/api/review?key={self.KEY}&name={self.name}")
        info = json.loads(body)
        self.assertEqual(st, 200)
        self.assertEqual({l["label"]: l["verdict"] for l in info["labels"]},
                         {"F1": "approve", "F2": "approve", "F3": "approve", "F4": "pending"})
        st, body, _ = self.req("POST", "/api/review/verdict", {"key": self.KEY, "name": self.name, "label": "F4",
                                                               "decision": "reject", "reason": "not real"},
                               origin=f"http://127.0.0.1:{self.port}")
        self.assertEqual((st, json.loads(body)["verdict"]["verdict"]), (200, "reject"))
        _, _, v = rp.read_verdicts(self.dir, self.name)
        self.assertEqual((v["F4"]["verdict"], v["F4"]["reason"]), ("reject", "not real"))
        for bad in ({"key": "../x", "name": self.name}, {"key": self.KEY, "name": "../setup.json"},
                    {"key": self.KEY, "name": self.name, "label": "F1; rm"}, {"key": self.KEY, "name": self.name, "label": "F9"}):
            body = dict({"label": "F1", "decision": "approve", "reason": ""}, **bad)
            self.assertIn(self.req("POST", "/api/review/verdict", body)[0], (400, 404, 409), bad)

    def page_post(self, typed="yes", hash_=None):
        ok = subprocess.CompletedProcess([], 0, "", "")
        with mock.patch.object(rp.subprocess, "run", return_value=ok):
            pre = db.post_preview(self.KEY, self.name)
            res = db.post_review(self.KEY, self.name, typed, pre["hash"] if hash_ is None else hash_)
        return pre, res

    def test_preview_then_yes_posts(self):
        pre, res = self.page_post()
        self.assertTrue(pre["can_post"])
        self.assertIn("dry run: nothing posted", pre["text"])
        self.assertIn("**What's wrong:**", pre["text"])
        self.assertTrue(res["posted"], res["text"])
        self.assertEqual(len(self.posts), 3)

    def test_no_yes_no_post(self):
        for typed in ("", "no", "y", None):
            _, res = self.page_post(typed=typed)
            self.assertFalse(res["posted"])
        self.assertEqual(self.posts, [])
        _, res = self.page_post(hash_="not-a-hash")
        self.assertEqual((res["posted"], self.posts), (False, []))

    def test_moved_commit_no_post(self):
        self.shas = ["srcsha", "srcsha", "newsha"]     # preview, the post's own read, the re-check after yes
        _, res = self.page_post()
        self.assertEqual((res["posted"], self.posts), (False, []))
        self.assertIn("the PR moved from commit srcsha to newsha", res["text"])

    def test_changed_preview_no_post(self):
        self.shas = ["srcsha", "othersha"]              # the PR moved between the preview and the post
        _, res = self.page_post()
        self.assertEqual((res["posted"], self.posts), (False, []))
        self.assertIn("changed since the preview", res["text"])

    def test_post_over_http_needs_yes(self):
        ok = subprocess.CompletedProcess([], 0, "", "")
        with mock.patch.object(rp.subprocess, "run", return_value=ok):
            st, body, _ = self.req("POST", "/api/review/preview", {"key": self.KEY, "name": self.name})
            pre = json.loads(body)
            st2, body2, _ = self.req("POST", "/api/review/post", {"key": self.KEY, "name": self.name, "typed": "nope",
                                                                  "hash": pre["hash"]})
        self.assertEqual((st, st2, json.loads(body2)["posted"], self.posts), (200, 200, False, []))


def write_status(root, folder, **over):
    st = {"id": folder, "repo": "repo", "repo_path": root, "kind": "build", "title": folder, "stage": {"name": "implement",
          "description": "building the change"}, "state": "running", "started": "2026-12-11T01:00:00+02:00",
          "updated": "2026-12-11T02:00:00+02:00", "cost_usd": 1.5, "worktree": "/wt", "log": None,
          "resume_command": None, "closed": False}
    st.update(over)
    d = os.path.join(root, "runs", folder)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "status.json"), "w") as f:
        json.dump(st, f)
    return st


class Runs(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="wb-dash-runs-")
        self.addCleanup(shutil.rmtree, self.root, True)

    def test_list(self):
        write_status(self.root, "repo-a", state="parked", resume_command="workboy run resume a --repo /r",
                     park_reason="tests failed", updated="2026-12-11T03:00:00+02:00")
        write_status(self.root, "repo-b", state="waiting", resume_command='workboy run answer b "..." --repo /r',
                     waiting_question="which table?")
        write_status(self.root, "repo-c", state="waiting", resume_command="workboy run approve c --repo /r",
                     updated="2026-12-10T00:00:00+02:00")
        write_status(self.root, "repo-rv-1", kind="review", state="running", updated="2026-12-09T00:00:00+02:00")
        write_status(self.root, "repo-d", state="done", closed=True, updated="2026-12-08T00:00:00+02:00")
        os.makedirs(os.path.join(self.root, "runs", "broken"))
        with open(os.path.join(self.root, "runs", "broken", "status.json"), "w") as f:
            f.write("{nope")
        os.makedirs(os.path.join(self.root, "runs", "empty"))
        runs = db.load_runs(self.root)
        by = {r["folder"]: r for r in runs}
        self.assertEqual([r["folder"] for r in runs][:5], ["repo-a", "repo-b", "repo-c", "repo-rv-1", "repo-d"])
        self.assertNotIn("empty", by)
        self.assertIn("cannot be read", by["broken"]["error"])
        self.assertEqual(by["repo-a"]["actions"], ["resume"])
        self.assertEqual(by["repo-a"]["stage"], "building the change")
        self.assertEqual(by["repo-b"]["actions"], ["stop", "answer"])
        self.assertEqual(by["repo-b"]["state_words"], "waiting for you")
        self.assertEqual(by["repo-c"]["actions"], ["stop", "approve"])
        self.assertEqual(by["repo-rv-1"]["actions"], [])
        self.assertEqual(by["repo-d"]["actions"], [])
        self.assertEqual(db.load_runs(os.path.join(self.root, "nothing")), [])

    def test_log_must_be_inside(self):
        log = os.path.join(self.root, "steps.log")
        with open(log, "w") as f:
            f.write("a" * 10 + "b" * 10)
        write_status(self.root, "inside", log=log)
        write_status(self.root, "outside", log="/etc/passwd", repo_path="/")
        self.assertEqual(db.run_log_path(self.root, "outside"), None)
        self.assertEqual(db.read_log(self.root, "outside")["text"], "")
        self.assertEqual(db.read_log(self.root, "inside")["text"], "a" * 10 + "b" * 10)
        self.assertEqual(db.read_log(self.root, "inside", 10)["text"], "b" * 10)
        self.assertTrue(db.read_log(self.root, "inside", 999)["reset"])
        with self.assertRaises(db.Refused):
            db.read_log(self.root, "../x")

    def test_actions_call_the_cli_functions(self):
        import engine
        write_status(self.root, "repo-b", id="b", state="waiting", resume_command='workboy run answer b "..." --repo /r')
        write_status(self.root, "repo-a", id="a", state="parked")
        seen = []

        def answer(args, profile):
            with open(args.text[1:]) as f:
                seen.append((args.slug, args.repo, args.text.startswith("@"), f.read()))
            print("answer stored")
            return 0
        with mock.patch.object(engine, "cmd_answer", side_effect=answer), \
                mock.patch.object(engine, "cmd_stop", return_value=0) as stop:
            res = db.run_action(self.root, "repo-b", "answer", "@/etc/passwd")
            db.run_action(self.root, "repo-b", "stop")
            with self.assertRaises(db.Refused) as cm:
                db.run_action(self.root, "repo-a", "stop")      # parked: only resume
            self.assertEqual(cm.exception.status, 409)
            with self.assertRaises(db.Refused):
                db.run_action(self.root, "repo-b", "answer", "  ")
            with self.assertRaises(db.Refused):
                db.run_action(self.root, "repo-b", "rm")
        self.assertEqual(seen, [("b", self.root, True, "@/etc/passwd")])   # the text itself, never read as a path
        self.assertEqual(res["text"], "answer stored\n")
        self.assertEqual((stop.call_args[0][0].slug, stop.call_args[0][0].repo), ("b", self.root))


class Changes(unittest.TestCase):
    def test_poll_watcher_with_injected_scan(self):
        snaps = [{"a.md": (1, 1)}, {"a.md": (1, 1)}, {"a.md": (2, 1), "b.md": (1, 1)}, {"b.md": (1, 1)}]
        got = []
        w = db.PollWatcher("/nowhere", got.append, scan=lambda root: snaps.pop(0))
        self.assertEqual(w.poll_once(), [])
        self.assertEqual(w.poll_once(), ["a.md", "b.md"])
        self.assertEqual(w.poll_once(), ["a.md"])
        self.assertEqual(got, [["a.md", "b.md"], ["a.md"]])

    def test_walk_sees_edits(self):
        root = tempfile.mkdtemp(prefix="wb-dash-walk-")
        self.addCleanup(shutil.rmtree, root, True)
        got = []
        w = db.PollWatcher(root, got.append)
        os.makedirs(os.path.join(root, "reviews", "1"))
        with open(os.path.join(root, "reviews", "1", "R.md"), "w") as f:
            f.write("x")
        with open(os.path.join(root, ".dashboard.json"), "w") as f:
            f.write("{}")
        self.assertEqual(w.poll_once(), ["reviews/1/R.md"])
        with open(os.path.join(root, "reviews", "1", "R.md"), "a") as f:
            f.write("more")
        self.assertEqual(w.poll_once(), ["reviews/1/R.md"])

    def test_hub(self):
        h = db.Hub(keep=2)
        self.assertEqual(h.wait(0, 0.01), (0, []))
        h.publish(["b", "a"])
        h.publish(["a"])
        self.assertEqual(h.wait(0, 1), (2, ["a", "b"]))
        self.assertEqual(h.wait(1, 1), (2, ["a"]))
        h.publish(["c"])
        self.assertEqual(h.wait(0, 1), (3, None))      # missed one: reload everything
        h.publish(["*"])
        self.assertEqual(h.wait(3, 1), (4, None))

    @unittest.skipUnless(sys.platform.startswith("linux"), "inotify is Linux only")
    def test_inotify_watcher(self):
        root = tempfile.mkdtemp(prefix="wb-dash-ino-")
        self.addCleanup(shutil.rmtree, root, True)
        got, ev = [], threading.Event()
        w = db.InotifyWatcher(root, lambda p: (got.append(p), ev.set()), quiet=0.05, gather=0.3)
        t = threading.Thread(target=w.run, daemon=True)
        t.start()
        self.addCleanup(t.join, 5)
        self.addCleanup(w.stop)
        with open(os.path.join(root, ".dashboard.log"), "w") as f:
            f.write("ignored")
        os.makedirs(os.path.join(root, "runs", "x"))
        with open(os.path.join(root, "runs", "x", "status.json"), "w") as f:
            f.write("{}")
        self.assertTrue(ev.wait(5))
        time.sleep(0.4)
        seen = {p for batch in got for p in batch}
        self.assertIn("runs/x/status.json", seen)
        self.assertFalse(any(p.startswith(".dashboard") for p in seen))


class Events(ServerCase):
    def test_change_reaches_the_stream(self):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        self.addCleanup(c.close)
        c.request("GET", f"/events?token={TOKEN}", headers={"Host": self.host})
        r = c.getresponse()
        self.assertEqual((r.status, r.getheader("Content-Type")), (200, "text/event-stream"))
        self.assertEqual(r.fp.readline() + r.fp.readline(), b"retry: 2000\n\n")
        time.sleep(0.2)   # the stream has taken its starting version
        os.makedirs(os.path.join(self.root, "plans"))
        with open(os.path.join(self.root, "plans", "new.md"), "w") as f:
            f.write("# new")
        self.assertEqual(self.srv.watcher.poll_once(), ["plans/new.md"])
        lines = []
        while not lines or lines[-1] != b"\n":
            lines.append(r.fp.readline())
        self.assertIn(b"event: change\n", lines)
        data = next(x for x in lines if x.startswith(b"data: "))
        self.assertEqual(json.loads(data[6:]), {"paths": ["plans/new.md"]})


class Process(unittest.TestCase):
    """The background process itself: start, reuse, status, stop, all inside the temp data folder."""

    def test_start_reuse_stop(self):
        import warnings
        def quiet_stop():
            with mock.patch.object(db, "say"):
                db.stop()
        self.addCleanup(quiet_stop)
        with mock.patch.object(db, "say"), warnings.catch_warnings():
            warnings.simplefilter("ignore", ResourceWarning)   # the started process outlives its Popen on purpose
            self.assertEqual(db.start(port=0, browser=False), 0)
            st = db.read_state()
            self.assertEqual(oct(os.stat(db.state_path()).st_mode & 0o777), "0o600")
            self.assertEqual(db.start(port=0, browser=False), 0)
            self.assertEqual(db.read_state()["pid"], st["pid"])     # reused, not a second one
            self.assertEqual(db.status(), 0)
            c = http.client.HTTPConnection("127.0.0.1", st["port"], timeout=5)
            c.request("GET", "/api/tree", headers={"Host": f"127.0.0.1:{st['port']}"})
            self.assertEqual(c.getresponse().status, 403)
            c.close()
            self.assertEqual(db.stop(), 0)
            self.assertIsNone(db.read_state())
            self.assertFalse(db.pid_is_dashboard(st["pid"]))
            self.assertEqual(db.status(), 1)



class ExampleNote(unittest.TestCase):
    """A fix shown as an example (not a suggestion) only asks to fill in `<...>` when the code has such placeholders."""

    def body(self, code):
        return rp.comment_body({"severity": "Major", "title": "t", "where": {"file": "a.php"},
                                "fix": {"text": "x", "code": code, "exact": False}})

    def test_with_placeholders(self):
        for code in ("$w = Wallet::find(<wallet_id>);", "f(<...>)", "x = <…>", "<real column name> = 1"):
            self.assertIn("replace the parts in `<...>` with the real values", self.body(code), code)

    def test_without_placeholders(self):
        for code in ("$w->lockForUpdate();", "if ($a < $b && $c > $d) {}", "array<int> $ids", "<?php echo 1;"):
            b = self.body(code)
            self.assertNotIn("<...>", b, code)
            self.assertIn("An example of the fix; check it against your code before using it.", b, code)


if __name__ == "__main__":
    unittest.main()

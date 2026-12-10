"""workboy review, part 3a: verdict parsing, evidence once only, the PR comment text, line relocation, posting with its
dedupe and partial failure, the Azure body, the confirmation and --dry-run. Every az, gh, git and offload call is
mocked: nothing reaches the network or the real data folder."""

import io
import json
import os
import subprocess
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import repoconfig  # noqa: E402
import review as rv  # noqa: E402
import review_post as rp  # noqa: E402
import review_stages as rs  # noqa: E402


def finding(fid, **over):
    f = {"id": fid, "title": "Wallet goes negative when two refunds run at once", "severity": "Major", "rule": "TX3",
         "severity_reason": "money", "where": {"file": "app/Services/WalletService.php", "line": 10, "line_end": 10,
                                               "class_method": "WalletService::debit()", "responsibility": "takes money",
                                               "entry": "POST /api/refunds", "code_line": "    $w->balance -= $amount;"},
         "whats_wrong": "the balance is read and written without a lock",
         "why_it_matters": "a pharmacy with 100 EGP and two 80 EGP refunds ends at -60 EGP",
         "likelihood": "needs unusual but possible steps in the UI", "path_traced": True, "steps": ["a"],
         "origin": "introduced", "confidence": "traced and confirmed", "found_by": ["reviewer (wallet)"],
         "written_by": {"model": "sonnet", "stage": "reviewer (wallet)"},
         "fix": {"text": "lock the wallet row", "code": "$wallet = Wallet::lockForUpdate()->find(<wallet_id>);", "exact": False}}
    for k, v in over.items():
        f[k] = dict(f[k], **v) if isinstance(v, dict) and isinstance(f.get(k), dict) else v
    return f


TEMPLATE = "Verdict: approve | reject · reason:"


class Verdicts(unittest.TestCase):
    def test_lines(self):
        cases = {
            TEMPLATE: "pending",
            "Verdict:": "pending",
            "Verdict: approve · reason: real bug": "approve",
            "verdict: APPROVED - reason: real bug": "approve",
            "**Verdict:** reject | reason: already guarded in the controller": "reject",
            "Verdict:reject·reason:x": "reject",
            "  Verdict :  Approve  ": "approve",
            "Verdict: maybe · reason: unsure": "unreadable",
            "Verdict: approve | reject · reason: dunno": "pending",
            "Verdict: approve, but later · reason: x": "unreadable",
        }
        for line, want in cases.items():
            self.assertEqual(rp.parse_verdict_line(line)[0], want, line)
        self.assertEqual(rp.parse_verdict_line("**Verdict: reject · reason: already guarded**"),
                         ("reject", "already guarded"))

    def test_sections(self):
        md = "\n".join([
            "# Review", "## Findings", "",
            "### F1 · Major · TX3 · a", "text", "Verdict: approve · reason: real bug", "",
            "### F2 · Minor · b", "Verdict: reject - reason: no", "",
            "### F3 · Minor · c", TEMPLATE, "",
            "### F4 · Minor · d", "no verdict here", "",
            "### F5 · Minor · e", "Verdict: approve", "Verdict: reject", "",
            "## Cost by stage", "Verdict: approve"])
        v = rp.parse_verdicts(md, ["F1", "F2", "F3", "F4", "F5", "F6"])
        self.assertEqual({k: x["verdict"] for k, x in v.items()},
                         {"F1": "approve", "F2": "reject", "F3": "pending", "F4": "missing", "F5": "unreadable", "F6": "missing"})
        self.assertEqual(v["F2"]["reason"], "no")

    def test_rendered_finding_template_is_pending(self):
        md = rs.render_finding(finding("F1"))
        self.assertEqual(rp.parse_verdicts(md, ["F1"])["F1"]["verdict"], "pending")
        md = md.replace(TEMPLATE, "**Verdict:** Reject · reason: already guarded")
        self.assertEqual(rp.parse_verdicts(md, ["F1"])["F1"], {"verdict": "reject", "reason": "already guarded",
                                                               "line": "**Verdict:** Reject · reason: already guarded"})


class Folder(unittest.TestCase):
    """A review folder in the temp data dir: setup.json, REVIEW md + json, RECORD.md."""

    KEY = "4242"

    def setUp(self):
        self.dir = rv.review_dir(self.KEY)
        os.makedirs(self.dir, exist_ok=True)
        self.addCleanup(lambda: __import__("shutil").rmtree(self.dir, True))
        self.setup = {"key": self.KEY, "repo": {"path": "/nowhere/repo"}, "pr_ref": "77", "feature_branch": "feat",
                      "threads": []}
        rv.save_setup(self.setup)

    def write_review(self, findings, verdicts, name="REVIEW-2026-12-10.md"):
        md = "# Review\n\n## Findings\n\n" + "\n".join(rs.render_finding(f) for f in findings)
        for fid, line in verdicts.items():
            head, _, tail = md.partition(f"### {fid} ·")
            md = head + f"### {fid} ·" + tail.replace(TEMPLATE, line, 1)
        with open(os.path.join(self.dir, name), "w") as f:
            f.write(md)
        with open(os.path.join(self.dir, name[:-3] + ".json"), "w") as f:
            json.dump({"key": self.KEY, "head": "headsha", "findings": findings}, f)
        return name


class Evidence(Folder):
    def test_once_only_and_old_json(self):
        fs = [finding("F1"), finding("F2", written_by={"model": "claude-opus-4-7", "stage": "deep check"}),
              finding("F3", written_by=None), finding("F4")]
        del fs[2]["written_by"]
        name = self.write_review(fs, {"F1": "Verdict: reject · reason: already guarded in the controller by a policy "
                                            "check that runs before the service is called at all",
                                      "F2": "Verdict: reject · reason: wrong", "F3": "Verdict: reject · reason: x",
                                      "F4": "Verdict: approve · reason: ok"})
        _, findings, verdicts = rp.read_verdicts(self.dir, name)
        ok = subprocess.CompletedProcess([], 0, "", "")
        warns = []
        with mock.patch.object(rp.subprocess, "run", return_value=ok) as run:
            added = rp.record_evidence(self.dir, name, findings, verdicts, say=warns.append)
        self.assertEqual(added, ["F1", "F2"])
        self.assertEqual(run.call_count, 2)
        argv = run.call_args_list[0][0][0]
        self.assertEqual(argv[:3], ["offload", "evidence", "add"])
        self.assertEqual(argv[argv.index("--model") + 1], "sonnet")
        self.assertEqual(argv[argv.index("--category") + 1], "pr-review")
        self.assertEqual((argv[argv.index("--source") + 1], argv[argv.index("--result") + 1]), ("review", "bad"))
        self.assertTrue(argv[argv.index("--note") + 1].startswith("already guarded in the controller"))
        self.assertTrue(argv[argv.index("--note") + 1].endswith("…"))
        self.assertEqual(run.call_args_list[1][0][0][4], "opus")
        self.assertTrue(any("F3" in w and "no evidence" in w for w in warns))
        with mock.patch.object(rp.subprocess, "run", return_value=ok) as run:
            self.assertEqual(rp.record_evidence(self.dir, name, findings, verdicts, say=warns.append), [])
        self.assertEqual(run.call_count, 0)

    def test_approved_after_rejected_keeps_evidence(self):
        name = self.write_review([finding("F1")], {"F1": "Verdict: reject · reason: no"})
        _, findings, verdicts = rp.read_verdicts(self.dir, name)
        with mock.patch.object(rp.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "", "")):
            rp.record_evidence(self.dir, name, findings, verdicts, say=lambda m: None)
        said = []
        verdicts["F1"] = {"verdict": "approve", "reason": "changed my mind", "line": ""}
        with mock.patch.object(rp.subprocess, "run") as run:
            rp.record_evidence(self.dir, name, findings, verdicts, say=said.append)
        self.assertEqual(run.call_count, 0)
        self.assertEqual(said, ['note: F1 is approved now; the "bad" evidence line its earlier rejection added stays'])

    def test_failed_offload_is_retried_later(self):
        name = self.write_review([finding("F1")], {"F1": "Verdict: reject · reason: no"})
        _, findings, verdicts = rp.read_verdicts(self.dir, name)
        with mock.patch.object(rp.subprocess, "run", return_value=subprocess.CompletedProcess([], 2, "", "bad")):
            self.assertEqual(rp.record_evidence(self.dir, name, findings, verdicts, say=lambda m: None), [])
        with mock.patch.object(rp.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "", "")):
            self.assertEqual(rp.record_evidence(self.dir, name, findings, verdicts, say=lambda m: None), ["F1"])

    def test_newest_review(self):
        self.write_review([finding("F1")], {}, "REVIEW-2026-12-09.md")
        self.write_review([finding("F1")], {}, "REVIEW-2026-12-10.md")
        self.write_review([finding("F1")], {}, "REVIEW-2026-12-10-2.md")
        self.assertEqual(rp.pick_review(self.dir), "REVIEW-2026-12-10-2.md")
        self.assertEqual(rp.pick_review(self.dir, "2026-12-09"), "REVIEW-2026-12-09.md")
        with self.assertRaises(rp.PostError):
            rp.pick_review(self.dir, "2026-01-01")


class Body(unittest.TestCase):
    def test_example_code(self):
        b = rp.comment_body(finding("F7"))
        self.assertTrue(b.startswith("**Major · TX3** Wallet goes negative"))
        for part in ("**What's wrong:** the balance", "**Why it matters:** a pharmacy", "**How likely:** needs unusual",
                     "**How to fix:** lock the wallet row", "An example, not meant to be pasted as is", "```php\n"):
            self.assertIn(part, b)
        self.assertNotIn("suggestion", b)
        for leak in ("F7", "reviewer", "sonnet", "deep check", "wallet)"):
            self.assertNotIn(leak, b)
        self.assertEqual(rp.label_leaks(b, finding("F7")), [])

    def test_suggestion_and_no_rule(self):
        f = finding("F1", rule=None, fix={"code": "    $w->lockForUpdate();", "exact": True})
        b = rp.comment_body(f)
        self.assertTrue(b.startswith("**Major** Wallet"))
        self.assertIn("```suggestion\n    $w->lockForUpdate();\n```", b)
        self.assertNotIn("An example", b)
        # on the whole file a suggestion cannot apply: it becomes an example, and the method is named
        fb = rp.comment_body(f, file_level=True)
        self.assertNotIn("suggestion", fb)
        self.assertIn("`WalletService::debit()`", fb)

    def test_backticks_in_code(self):
        b = rp.comment_body(finding("F1", fix={"code": "```\nx\n```", "exact": True}))
        self.assertIn("````suggestion", b)

    def test_leak_warning(self):
        f = finding("F1", whats_wrong="same as F2, found by the deep check")
        self.assertEqual(rp.label_leaks(rp.comment_body(f), f), ["F2", "deep check"])


class Relocate(unittest.TestCase):
    SRC = ["<?php", "class W {", "  function a() {", "    $w->balance -= $amount;", "    $w->save();", "  }", "",
           "  function b() {", "    $w->balance -= $amount;", "    $w->log();", "  }", "}"]

    @staticmethod
    def block(src, line, end=None):
        end = end or line
        return {"before": src[max(0, line - 3):line - 1], "lines": src[line - 1:end], "after": src[end:end + 2]}

    def test_same_and_exact(self):
        b = self.block(self.SRC, 4, 5)
        self.assertEqual(rp.relocate(self.SRC, 4, 5, b), {"line": 4, "line_end": 5, "how": "same", "exact": True})

    def test_moved_whole_block_is_exact(self):
        b = self.block(self.SRC, 9)
        moved = ["// new", "// lines"] + self.SRC
        self.assertEqual(rp.relocate(moved, 9, 9, b), {"line": 11, "line_end": 11, "how": "moved", "exact": True})

    def test_context_changed_but_range_unique_is_fuzzy(self):
        b = self.block(self.SRC, 5)
        changed = self.SRC[:2] + ["  function a(int $x) {"] + self.SRC[3:]
        self.assertEqual(rp.relocate(changed, 5, 5, b), {"line": 5, "line_end": 5, "how": "fuzzy", "exact": False})

    def test_range_not_unique_without_context_is_missing(self):
        b = {"before": ["gone"], "lines": ["    $w->balance -= $amount;"], "after": ["gone"]}
        self.assertEqual(rp.relocate(self.SRC, 4, 4, b)["how"], "missing")

    def test_punctuation_never_matched_alone(self):
        src = ["a", "b", "}", "c", "d", "}"]
        self.assertEqual(rp.relocate(src, 4, 5, {"before": ["x"], "lines": ["}"], "after": ["y"]})["how"], "missing")
        self.assertEqual(rp.relocate(src, 4, 5, "}")["how"], "missing")
        for line in ("}", "return;", "else {", "", "  ", "});", "end"):
            self.assertTrue(rp.trivial(line), line)
        self.assertFalse(rp.trivial("return $total;"))

    def test_old_json_one_line(self):
        src = ["a", "    $w->save();", "b"]
        self.assertEqual(rp.relocate(src, 2, 2, "$w->save();"), {"line": 2, "line_end": 2, "how": "same", "exact": True})
        self.assertEqual(rp.relocate(src, 5, 5, "$w->save();"), {"line": 2, "line_end": 2, "how": "fuzzy", "exact": False})
        self.assertEqual(rp.relocate(src, 2, 3, "$w->save();")["exact"], False)   # one line known, a range commented
        self.assertEqual(rp.relocate(src + ["    $w->save();"], 2, 2, "$w->save();")["how"], "missing")

    def test_missing(self):
        self.assertEqual(rp.relocate(None, 3, 3, "x")["how"], "missing")
        self.assertEqual(rp.relocate(self.SRC, 3, 3, None)["how"], "missing")

    def test_suggestion_only_for_exact_place(self):
        f = finding("F1", fix={"code": "    $w->lock();", "exact": True})
        self.assertIn("```suggestion", rp.comment_body(f, exact_place=True))
        self.assertNotIn("suggestion", rp.comment_body(f, exact_place=False))
        self.assertIn("An example", rp.comment_body(f, exact_place=False))


class Summary(unittest.TestCase):
    def test_skips_code_and_markup(self):
        self.assertEqual(rs.thread_summary("```php\n$x = 1;\n```\nThis breaks the totals. More."), "This breaks the totals.")
        self.assertEqual(rs.thread_summary("## \n---\n**Major · TX3** Wallet goes negative"), "Major · TX3 Wallet goes negative")
        self.assertEqual(rs.thread_summary("```\nonly code\n```"), "(empty comment)")


class Azure(unittest.TestCase):
    def test_body_shape(self):
        it = {"file": "app/X.php", "line": 10, "line_end": 12, "body": "hi"}
        self.assertEqual(rp.azure_body(it), {
            "comments": [{"parentCommentId": 0, "content": "hi", "commentType": 1}], "status": 1,
            "threadContext": {"filePath": "/app/X.php", "rightFileStart": {"line": 10, "offset": 1},
                              "rightFileEnd": {"line": 12, "offset": 1}}})
        self.assertEqual(rp.azure_body(dict(it, line=None, line_end=None))["threadContext"], {"filePath": "/app/X.php"})

    def test_github_body(self):
        it = {"file": "a.py", "line": 3, "line_end": 5, "body": "b"}
        self.assertEqual(rp.github_body(it, "s"), {"body": "b", "commit_id": "s", "path": "a.py", "line": 5, "side": "RIGHT",
                                                   "start_line": 3, "start_side": "RIGHT"})
        self.assertEqual(rp.github_body(dict(it, line=None, line_end=None), "s")["subject_type"], "file")


SRC_FILE = "\n".join(["<?php", "class WalletService {", "  // moved down", "    $w->balance -= $amount;", "}"]) + "\n"
OTHER = "\n".join(f"line {i}" for i in range(1, 30)) + "\n"


class Post(Folder):
    """`review post` with az and git mocked: one Azure PR, the source commit holding the wallet line at line 4."""

    def setUp(self):
        super().setUp()
        with open(os.path.join(self.dir, "RECORD.md"), "w") as f:
            f.write("\n".join([
                "# Review record: 4242", "", "## Findings", "",
                "| ID | Severity | Rule | Where | What goes wrong | Status | Thread | Found by | Last checked |",
                "|---|---|---|---|---|---|---|---|---|",
                "| F1 | Major | TX3 | app/Services/WalletService.php:10 | Wallet | open | — | r | abc |",
                "| F2 | Minor | — | app/Other.php:5 | Other | open | — | r | abc |", "",
                "## PR comment threads", "", "Azure DevOps does not show thread ids.", "",
                "| PR | Thread | What the comment says | File and line | Author | Status |", "|---|---|---|---|---|---|",
                "| — | — | no comment threads yet | — | — | — |", "", "## Owner rulings", "", "None yet.", ""]))
        self.findings = [finding("F1"),
                         finding("F2", title="Other thing breaks", rule=None,
                                 where={"file": "app/Other.php", "line": 5, "line_end": 5, "code_line": "line 5", "class_method": "Other::x()"}),
                         finding("F3", title="Gone thing", where={"file": "app/Other.php", "line": 7, "line_end": 7, "code_line": "not there"}),
                         finding("F4", title="Pending one")]
        self.name = self.write_review(self.findings, {"F1": "Verdict: approve · reason: real",
                                                      "F2": "Verdict: approve · reason: yes",
                                                      "F3": "Verdict: approve · reason: yes",
                                                      "F4": TEMPLATE})
        self.posts = []
        self.live = []
        self.shows = 0
        self.shas = ["srcsha"]
        self.fail_on = None
        self.next_id = 500
        self.patches = [
            mock.patch.object(rv, "pr_location", return_value={"host": "azure", "org": "o", "project": "P", "repo": "r", "id": 77}),
            mock.patch.object(rv, "az_json", side_effect=self.az),
            mock.patch.object(rv, "git", side_effect=self.git),
            mock.patch.object(rp.subprocess, "run", side_effect=AssertionError("offload must not run in this test")),
        ]
        for p in self.patches:
            p.start()
            self.addCleanup(p.stop)

    def text(self, name):
        with open(os.path.join(self.dir, name)) as f:
            return f.read()

    def load(self, name):
        return json.loads(self.text(name))

    def az(self, args, what):
        if args[:3] == ["repos", "pr", "show"]:
            self.shows += 1
            sha = self.shas[min(self.shows, len(self.shas)) - 1]
            return {"repository": {"id": "repo-guid", "project": {"name": "P"}}, "sourceRefName": "refs/heads/feat",
                    "lastMergeSourceCommit": {"commitId": sha}}
        if "--http-method" not in args:      # the GET of the PR's threads
            return {"value": [{"id": int(a), "comments": [{"content": b}]} for a, b in self.live]}
        with open(args[args.index("--in-file") + 1]) as f:
            body = json.load(f)
        if self.fail_on is not None and len(self.posts) == self.fail_on:
            raise rv.ReviewError("boom")
        self.posts.append((args, body))
        self.next_id += 1
        self.live.append((self.next_id, body["comments"][0]["content"]))
        return {"id": self.next_id, "comments": [{"id": 1, "author": {"displayName": "Owner Name"}}]}

    def git(self, repo, *args):
        if args[0] == "cat-file":
            return subprocess.CompletedProcess(args, 0, "", "")
        if args[0] == "show":
            files = {"srcsha:app/Services/WalletService.php": SRC_FILE, "srcsha:app/Other.php": OTHER}
            if args[1] in files:
                return subprocess.CompletedProcess(args, 0, files[args[1]], "")
            return subprocess.CompletedProcess(args, 128, "", "no such path")
        raise AssertionError(f"unexpected git {args}")

    def post(self, dry=False, answer="yes", repost=()):
        out = io.StringIO()
        args = mock.Mock(key=self.KEY, date=None, dry_run=dry, repost=list(repost))
        ok = subprocess.CompletedProcess([], 0, "", "")
        with mock.patch.object(rp.subprocess, "run", return_value=ok) as off:
            rc = rp.cmd_post(args, None, ask=lambda n, pr, o: answer == "yes", out=out, interactive=True)
        return rc, out.getvalue(), off

    def test_dry_run_posts_nothing(self):
        rc, out, off = self.post(dry=True)
        self.assertEqual(rc, 0)
        self.assertEqual(self.posts, [])
        self.assertEqual(off.call_count, 0)
        self.assertIn("dry run: nothing posted", out)
        self.assertIn("no verdict yet (not posted): F4", out)
        self.assertIn("the review's line 10 is probably line 4 in the PR's commit", out)
        self.assertIn("app/Other.php:5", out)
        self.assertIn("line 7 was not found once in the PR's commit; posted on the file", out)
        self.assertIn("**What's wrong:**", out)
        self.assertFalse(os.path.exists(os.path.join(self.dir, "posted.json")))

    def test_no_answers_no_post(self):
        rc, out, _ = self.post(answer="no")
        self.assertEqual((rc, self.posts), (1, []))
        self.assertIn("nothing posted", out)

    def test_post_then_never_twice(self):
        rc, out, _ = self.post()
        self.assertEqual(rc, 0, out)
        self.assertEqual(len(self.posts), 3)
        args, body = self.posts[0]
        self.assertEqual(args[:6], ["devops", "invoke", "--area", "git", "--resource", "pullRequestThreads"])
        self.assertIn("repositoryId=repo-guid", args)
        self.assertIn("pullRequestId=77", args)
        self.assertEqual(body["threadContext"]["rightFileStart"], {"line": 4, "offset": 1})
        self.assertNotIn("rightFileStart", self.posts[2][1]["threadContext"])
        self.assertIn("`WalletService::debit()`", self.posts[2][1]["comments"][0]["content"])
        posted = self.load("posted.json")["posts"]
        self.assertEqual([(p["label"], p["thread"]) for p in posted], [("F1", "501"), ("F2", "502"), ("F3", "503")])
        record = self.text("RECORD.md")
        self.assertNotIn("no comment threads yet", record)
        self.assertIn("| 77 | 501 | Major · TX3 Wallet goes negative when two refunds run at once | app/Services/WalletService.php:4 | Owner Name via workboy | active |",
                      record)
        self.assertIn("app/Other.php (whole file)", record)
        self.assertIn("| F1 | Major | TX3 | app/Services/WalletService.php:10 | Wallet | open | 501 |", record)
        self.assertEqual(len(rv.load_setup(self.KEY)["threads"]), 3)
        rc, out, _ = self.post()
        self.assertEqual(len(self.posts), 3)
        self.assertIn("F1: already posted to PR 77 as thread 501", out)
        self.assertIn("nothing to post", out)

    def test_marker_on_every_post_and_recovery(self):
        self.post()
        fp = self.load("posted.json")["posts"][0]["fingerprint"]
        self.assertTrue(self.posts[0][1]["comments"][0]["content"].rstrip().endswith(f"<!-- workboy:{fp} -->"))
        os.remove(os.path.join(self.dir, "posted.json"))    # e.g. a Ctrl-C after Azure made the threads
        rc, out, _ = self.post()
        self.assertEqual((rc, len(self.posts)), (0, 3))
        self.assertIn("F1: already on PR 77 as thread 501 (found by its hidden marker", out)
        self.assertEqual([(p["label"], p["thread"]) for p in self.load("posted.json")["posts"]],
                         [("F1", "501"), ("F2", "502"), ("F3", "503")])

    def test_pr_moved_during_question(self):
        self.shas = ["srcsha", "newsha"]
        rc, out, _ = self.post()
        self.assertEqual((rc, self.posts), (1, []))
        self.assertIn("the PR moved from commit srcsha to newsha", out)
        self.assertFalse(os.path.exists(os.path.join(self.dir, "posted.json")))

    def test_reworded_title_is_flagged(self):
        self.post()
        f = finding("F9", title="Balance can drop below zero")      # same file and line, new words
        self.write_review([f], {"F9": "Verdict: approve · reason: x"}, "REVIEW-2026-12-11.md")
        self.live = []                                               # not caught by the marker either
        rc, out, _ = self.post()
        self.assertEqual(len(self.posts), 3)
        self.assertIn("F9: looks like an earlier comment: Major · TX3 Wallet goes negative when two refunds run at once, "
                      "thread 501; skipped (pass --repost F9", out)
        rc, out, _ = self.post(repost=["F9"])
        self.assertEqual((rc, len(self.posts)), (0, 4))

    def test_fingerprint_dedupe_after_relabel(self):
        self.post()
        # the same finding under a new label in a newer review is still not posted again
        f = finding("F9")
        self.write_review([f], {"F9": "Verdict: approve · reason: x"}, "REVIEW-2026-12-11.md")
        rc, out, _ = self.post()
        self.assertEqual(len(self.posts), 3)
        self.assertIn("F9: already posted", out)

    def test_partial_failure_then_rerun(self):
        self.fail_on = 1
        rc, out, _ = self.post()
        self.assertEqual(rc, 1)
        self.assertIn("posting F2 failed: boom. 1 posted and recorded", out)
        self.assertEqual([p["label"] for p in self.load("posted.json")["posts"]], ["F1"])
        self.assertIn("| 77 | 501 |", self.text("RECORD.md"))
        self.fail_on = None
        rc, out, _ = self.post()
        self.assertEqual(rc, 0)
        self.assertEqual(len(self.posts), 3)
        self.assertEqual([p["label"] for p in self.load("posted.json")["posts"]],
                         ["F1", "F2", "F3"])

    def test_rejected_adds_evidence_when_posting(self):
        self.write_review(self.findings[:1], {"F1": "Verdict: reject · reason: already guarded"}, "REVIEW-2026-12-11.md")
        rc, out, off = self.post()
        self.assertEqual((rc, self.posts), (0, []))
        self.assertEqual(off.call_count, 1)
        self.assertIn("rejected (not posted): F1", out)

    def test_no_terminal_no_post(self):
        out = io.StringIO()
        rc = rp.cmd_post(mock.Mock(key=self.KEY, date=None, dry_run=False, repost=[]), None, out=out, interactive=False)
        self.assertEqual((rc, self.posts), (1, []))
        self.assertIn("not asking without a terminal", out.getvalue())


class LooseEnds(unittest.TestCase):
    def test_incomplete_review_has_a_resume_command(self):
        setup = {"key": "k1", "status": "reviewed-incomplete", "agent_stages": True, "run_slug": "rv-k1",
                 "repo": {"common": "/x/.git"}, "park_reason": "INCOMPLETE: x"}
        with mock.patch.object(rv.runstatus, "write") as w:
            rv.write_status(setup)
        self.assertEqual(w.call_args[0][0]["resume_command"], "workboy review run k1")

    def test_review_skill_key(self):
        errs = []
        self.assertEqual(repoconfig._review({"skill": ".claude/skills/x/SKILL.md"}, errs), {"skill": ".claude/skills/x/SKILL.md"})
        self.assertEqual(errs, [])
        for bad in (3, "", "/abs/SKILL.md", "../x/SKILL.md"):
            errs = []
            repoconfig._review({"skill": bad}, errs)
            self.assertTrue(errs and errs[0].startswith("review.skill"), bad)


if __name__ == "__main__":
    unittest.main()

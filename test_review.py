"""workboy review, part 1 (the script setup): PR reading for both hosts through fake `az` / `gh`, the merge of the
target (clean, parked, resolved by a stubbed Haiku), kinds and rule files, entry points, the test database safety
check, checks skipped by default, and a dry run that creates nothing. Temp git repos, no network."""

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import review  # noqa: E402
import runstatus  # noqa: E402
import workboy  # noqa: E402

AZ_LINK = "https://dev.azure.com/acme/Proj/_git/repo/pullrequest/12"
GH_LINK = "https://github.com/octo/repo/pull/5"

FAKE_CLI = r'''#!/usr/bin/env python3
import json, os, sys
name = os.path.basename(sys.argv[0])
args = sys.argv[1:]
with open(os.environ["FAKE_CLI_LOG"], "a") as f:
    f.write(json.dumps([name] + args) + "\n")
fx = json.load(open(os.environ["FAKE_CLI_FIXTURES"]))
if fx.get("signed_out"):
    sys.stderr.write("ERROR: Before you can run Azure DevOps commands, you need to run the login command(az login ...)\n"
                     if name == "az" else "To get started with GitHub CLI, please run:  gh auth login\n")
    sys.exit(1)
def out(key):
    if key not in fx:
        sys.stderr.write("no fixture " + key + "\n"); sys.exit(2)
    print(json.dumps(fx[key])); sys.exit(0)
if name == "az":
    if args[:3] == ["repos", "pr", "show"]: out("pr")
    if args[:4] == ["repos", "pr", "work-item", "list"]: out("work_items")
    if args[:3] == ["boards", "work-item", "show"]: out("wi_" + args[args.index("--id") + 1])
    if args[:2] == ["devops", "invoke"]: out("threads")
if name == "gh":
    if args[:2] == ["pr", "view"]: out("gh_pr")
    if args[:2] == ["issue", "view"]: out("gh_issue_" + args[2])
    if args[0] == "api" and "/pulls/" in args[1]: out("gh_review_comments")
    if args[0] == "api" and "/issues/" in args[1]: out("gh_issue_comments")
sys.stderr.write("unexpected call\n"); sys.exit(2)
'''


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True, check=True).stdout.strip()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def azure_fixtures(work_items=(777,), source="feature/x", target="main"):
    fx = {"pr": {"pullRequestId": 12, "title": "Add the thing", "description": "Adds it.",
                 "sourceRefName": f"refs/heads/{source}", "targetRefName": f"refs/heads/{target}",
                 "repository": {"id": "rid-1", "name": "repo", "project": {"name": "Proj"}},
                 "createdBy": {"displayName": "Author A"}, "status": "active"},
          "work_items": [{"id": w} for w in work_items],
          "threads": {"count": 3, "value": [
              {"id": 101, "status": "active", "threadContext": {"filePath": "/feat.txt", "rightFileStart": {"line": 3}},
               "comments": [{"author": {"displayName": "Rev R"}, "content": "Why this?", "commentType": "text"},
                            {"author": {"displayName": "Author A"}, "content": "Because.", "commentType": "text"}]},
              {"id": 102, "status": None, "comments": [{"author": {"displayName": "Microsoft.VisualStudio.Services.TFS"},
                                                         "content": "Policy updated", "commentType": "system"}]},
              {"id": 103, "isDeleted": True, "comments": []}]}}
    for w in work_items:
        fx[f"wi_{w}"] = {"id": w, "fields": {"System.Title": "Story title", "System.WorkItemType": "User Story",
                                             "System.State": "Active", "System.Description": "<div>Do <b>it</b></div>",
                                             "Microsoft.VSTS.Common.AcceptanceCriteria": "<ul><li>One</li><li>Two &amp; three</li></ul>"}}
    return fx


class FakeCli(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="workboy-review-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.bin = os.path.join(self.tmp, "bin")
        os.makedirs(self.bin)
        for n in ("az", "gh"):
            p = os.path.join(self.bin, n)
            write(p, FAKE_CLI)
            os.chmod(p, 0o755)
        self.fixtures = os.path.join(self.tmp, "fixtures.json")
        self.cli_log = os.path.join(self.tmp, "cli.log")
        env = {"PATH": self.bin + os.pathsep + os.environ["PATH"], "FAKE_CLI_FIXTURES": self.fixtures,
               "FAKE_CLI_LOG": self.cli_log, "WORKBOY_PARKED_DIR": os.path.join(self.tmp, "parked"),
               "WORKBOY_DATA_DIR": os.path.join(self.tmp, "data")}
        p = mock.patch.dict(os.environ, env)
        p.start()
        self.addCleanup(p.stop)
        self.set_fixtures(azure_fixtures())

    def set_fixtures(self, fx):
        with open(self.fixtures, "w") as f:
            json.dump(fx, f)

    def cli_calls(self):
        if not os.path.isfile(self.cli_log):
            return []
        with open(self.cli_log) as f:
            return [json.loads(l) for l in f if l.strip()]


class PrRefs(unittest.TestCase):
    def test_links_and_ids(self):
        self.assertEqual(review.parse_pr_ref(AZ_LINK),
                         {"id": 12, "host": "azure", "org": "acme", "project": "Proj", "repo": "repo"})
        self.assertEqual(review.parse_pr_ref("https://acme.visualstudio.com/Proj/_git/repo/pullrequest/9")["org"], "acme")
        self.assertEqual(review.parse_pr_ref(GH_LINK), {"id": 5, "host": "github", "owner": "octo", "repo": "repo"})
        self.assertEqual(review.parse_pr_ref("17080"), {"id": 17080, "host": None})
        self.assertEqual(review.parse_pr_ref("!42")["id"], 42)
        with self.assertRaises(review.ReviewError):
            review.parse_pr_ref("https://example.com/x")

    def test_remotes_keep_names_only(self):
        self.assertEqual(review.parse_remote("git@ssh.dev.azure.com:v3/milesegyptdt/RX/rx-backend"),
                         {"host": "azure", "org": "milesegyptdt", "project": "RX", "repo": "rx-backend"})
        r = review.parse_remote("https://user:SECRET@dev.azure.com/acme/Proj/_git/repo")
        self.assertEqual(r, {"host": "azure", "org": "acme", "project": "Proj", "repo": "repo"})
        self.assertNotIn("SECRET", json.dumps(r))
        self.assertEqual(review.parse_remote("git@github.com:octo/repo.git"), {"host": "github", "owner": "octo", "repo": "repo"})
        self.assertEqual(review.parse_remote("/tmp/remote.git"), {"host": None})

    def test_keys_and_slugs(self):
        self.assertEqual(review.review_key([{"id": 777}], "feature/x"), "777")
        self.assertEqual(review.review_key([], "bugfix/Wallet_sync"), "bugfix-wallet-sync")
        self.assertEqual(review.run_slug("777"), "rv-777")
        s = review.run_slug("a-very-long-branch-name-that-goes-on-test")
        self.assertLessEqual(len(s), 24)
        workboy.validate_slug(s)
        self.assertEqual(review.run_slug("x-test"), "rv-x-test-rv")


class ReadPr(FakeCli):
    def test_azure(self):
        pr, work, threads = review.read_pr(review.parse_pr_ref(AZ_LINK))
        self.assertEqual((pr["title"], pr["source_branch"], pr["target_branch"], pr["project"]),
                         ("Add the thing", "feature/x", "main", "Proj"))
        self.assertEqual(work[0]["id"], 777)
        self.assertEqual(work[0]["description"], "Do it")
        self.assertEqual(work[0]["acceptance_criteria"], "- One\n- Two & three")
        self.assertEqual([t["id"] for t in threads], [101, 102])   # deleted thread left out
        t = threads[0]
        self.assertEqual((t["status"], t["author"], t["file"], t["line"], t["text"], t["replies"], t["system"]),
                         ("active", "Rev R", "/feat.txt", 3, "Why this?", 1, False))
        self.assertTrue(threads[1]["system"])
        calls = self.cli_calls()
        inv = [c for c in calls if c[1:3] == ["devops", "invoke"]][0]
        for word in ("--area", "git", "--resource", "pullRequestThreads", "project=Proj", "repositoryId=rid-1",
                     "pullRequestId=12"):
            self.assertIn(word, inv)
        self.assertIn(["az", "boards", "work-item", "show", "--id", "777", "--org", "https://dev.azure.com/acme",
                       "-o", "json", "--only-show-errors"], calls)

    def test_github(self):
        self.set_fixtures({
            "gh_pr": {"number": 5, "title": "GH thing", "body": "Body", "headRefName": "feat", "baseRefName": "main",
                      "url": GH_LINK, "author": {"login": "octocat"}, "state": "OPEN", "isDraft": False,
                      "closingIssuesReferences": [{"number": 9, "repository": {"name": "repo", "owner": {"login": "octo"}}}]},
            "gh_issue_9": {"number": 9, "title": "Issue nine", "body": "Do nine", "state": "OPEN", "url": "u"},
            "gh_review_comments": [{"id": 1, "path": "a.py", "line": 4, "user": {"login": "rev"}, "body": "Hm"},
                                   {"id": 2, "in_reply_to_id": 1, "user": {"login": "octocat"}, "body": "ok"}],
            "gh_issue_comments": [{"id": 3, "user": {"login": "rev"}, "body": "General"}]})
        pr, work, threads = review.read_pr(review.parse_pr_ref(GH_LINK))
        self.assertEqual((pr["host"], pr["source_branch"], pr["target_branch"]), ("github", "feat", "main"))
        self.assertEqual((work[0]["id"], work[0]["title"], work[0]["description"]), (9, "Issue nine", "Do nine"))
        self.assertEqual([(t["id"], t["file"], t["line"], t["replies"]) for t in threads],
                         [(1, "a.py", 4, 1), (3, None, None, 0)])

    def test_signed_out_says_what_to_run(self):
        self.set_fixtures({"signed_out": True})
        with self.assertRaises(review.ReviewError) as c:
            review.read_pr(review.parse_pr_ref(AZ_LINK))
        self.assertIn("az login", str(c.exception))
        with self.assertRaises(review.ReviewError) as c:
            review.read_pr(review.parse_pr_ref(GH_LINK))
        self.assertIn("gh auth login", str(c.exception))


class ReviewRepo(FakeCli):
    """A remote with main and feature/x; the main clone uses the scratch profile."""

    def setUp(self):
        super().setUp()
        self.remote = os.path.join(self.tmp, "remote.git")
        self.repo = os.path.join(self.tmp, "repo")
        git("init", "-q", "--bare", "-b", "main", self.remote)
        os.makedirs(self.repo)
        g = lambda *a: git(*a, cwd=self.repo)  # noqa: E731
        g("init", "-q", "-b", "main")
        g("config", "user.email", "t@example.com")
        g("config", "user.name", "t")
        write(os.path.join(self.repo, ".workboy.toml"), 'profile = "scratch"\n')
        write(os.path.join(self.repo, "shared.txt"), "line one\nline two\nline three\n")
        g("add", "-A")
        g("commit", "-q", "-m", "init")
        g("remote", "add", "origin", self.remote)
        g("push", "-q", "origin", "main")
        g("checkout", "-q", "-b", "feature/x")
        write(os.path.join(self.repo, "feat.txt"), "feature\n")
        g("add", "-A")
        g("commit", "-q", "-m", "feature")
        g("push", "-q", "origin", "feature/x")
        g("checkout", "-q", "main")
        self.addCleanup(subprocess.run, ["git", "-C", self.repo, "worktree", "prune"], capture_output=True)
        p = mock.patch.object(review, "refresh_graph", return_value={"status": "skipped", "note": "test"})
        p.start()
        self.addCleanup(p.stop)
        p = mock.patch("review_stages.run_stages", return_value=0)   # the agent stages: test_review_stages.py
        p.start()
        self.addCleanup(p.stop)

    def g(self, *a):
        return git(*a, cwd=self.repo)

    def advance_main(self, shared=None):
        """main moves on after the branch was cut: a new file, and optionally a change to shared.txt line two."""
        write(os.path.join(self.repo, "other.txt"), "main moved\n")
        if shared:
            write(os.path.join(self.repo, "shared.txt"), f"line one\n{shared}\nline three\n")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "main moves")
        self.g("push", "-q", "origin", "main")

    def feature_changes_shared(self, text):
        self.g("checkout", "-q", "feature/x")
        write(os.path.join(self.repo, "shared.txt"), f"line one\n{text}\nline three\n")
        self.g("commit", "-q", "-am", "feature edits shared")
        self.g("push", "-q", "origin", "feature/x")
        self.g("checkout", "-q", "main")

    def wb(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = workboy.main(list(argv))
        return rc, out.getvalue() + err.getvalue()

    def start(self, *extra):
        return self.wb("review", "start", "feature/x", AZ_LINK, "--repo", self.repo, *extra)

    def setup(self, key="777"):
        with open(review.setup_path(key)) as f:
            return json.load(f)


class DryRun(ReviewRepo):
    def test_dry_run_creates_nothing(self):
        before = self.g("worktree", "list")
        rc, out = self.start("--dry-run")
        self.assertEqual(rc, 0, out)
        self.assertIn("dry run: nothing was created", out)
        self.assertIn("review key: 777", out)
        self.assertIn("review/feature-x", out)
        self.assertFalse(os.path.exists(review.review_dir("777")))
        self.assertEqual(self.g("worktree", "list"), before)
        self.assertEqual(self.g("branch", "--list", "review/*"), "")
        self.assertFalse(os.path.exists(os.path.join(self.repo, ".git", "workboy")))
        self.assertFalse(os.path.exists(runstatus.status_path(os.path.join(self.repo, ".git"), "rv-777")))


class Setup(ReviewRepo):
    def test_outdated_branch_is_merged_and_the_diff_is_exact(self):
        self.advance_main()
        rc, out = self.start("--spec", "Look at the thing.")
        self.assertEqual(rc, 0, out)
        s = self.setup()
        wt = s["worktree"]["path"]
        self.assertEqual(s["status"], "ready")
        self.assertEqual(s["merge"]["result"], "clean")
        self.assertEqual([f["path"] for f in s["changed_files"]], ["feat.txt"])   # other.txt came from main
        self.assertEqual((s["changed_files"][0]["status"], s["changed_files"][0]["added"]), ("A", 1))
        self.assertTrue(os.path.isfile(os.path.join(wt, "other.txt")))
        self.assertEqual(s["shas"]["target"], self.g("rev-parse", "origin/main"))
        self.assertEqual(s["shas"]["head"], git("rev-parse", "HEAD", cwd=wt))
        self.assertEqual(git("rev-parse", "--abbrev-ref", "HEAD", cwd=wt), "review/feature-x")
        p = subprocess.run(["git", "-C", wt, "rev-parse", "--abbrev-ref", "review/feature-x@{upstream}"], capture_output=True)
        self.assertNotEqual(p.returncode, 0)   # no upstream: the review branch never pushes
        self.assertEqual(s["checks"], {"status": "skipped", "note": "skipped (CI runs these)"})
        self.assertEqual(s["environment"]["status"], "skipped")
        self.assertEqual(s["spec"]["text"], "Look at the thing.")
        self.assertEqual(s["work_items"][0]["acceptance_criteria"], "- One\n- Two & three")
        self.assertEqual([t["id"] for t in s["threads"]], [101, 102])
        for key in ("pr", "work_items", "threads", "shas", "merge", "auto_resolved", "worktree", "environment",
                    "changed_files", "rules", "entry_points", "checks"):
            self.assertIn(key, s)
        self.assertTrue(os.path.isfile(os.path.join(review.review_dir("777"), "SETUP.md")))
        with open(runstatus.status_path(os.path.join(self.repo, ".git"), "rv-777")) as f:
            st = json.load(f)
        self.assertEqual((st["kind"], st["state"], st["resume_command"], st["worktree"]), ("review", "done", None, wt))

    def test_the_environment_is_repaired_right_after_the_merge_on_a_first_start(self):
        # the worktree was set up from the feature branch; the merged code may need another PHP or other packages
        import heal
        self.advance_main()
        order = []
        real_env = review.environment

        def env(profile, rec):
            order.append("database check")
            return real_env(profile, rec)
        with mock.patch.object(heal, "after_merge",
                               side_effect=lambda p, rec: order.append(
                                   ("repair", os.path.isfile(os.path.join(rec["path"], "other.txt"))))), \
                mock.patch.object(review, "environment", side_effect=env):
            rc, out = self.start()
        self.assertEqual(rc, 0, out)
        self.assertEqual(order, [("repair", True), "database check"])   # after the merge brought other.txt in

    def test_up_to_date_branch_merges_nothing(self):
        rc, out = self.start()
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.setup()["merge"]["result"], "up-to-date")

    def test_branch_key_without_work_item(self):
        self.set_fixtures(azure_fixtures(work_items=()))
        rc, out = self.start()
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.setup("feature-x")["key"], "feature-x")

    def test_second_start_carries_the_review_on(self):
        self.advance_main(shared="main two")
        self.feature_changes_shared("feature two")
        self.assertEqual(self.start("--on-conflict", "park")[0], 3)
        cost = dict(self.setup(), cost_usd=1.25)
        review.save_setup(cost)
        rc, out = self.start("--on-conflict", "park")
        self.assertEqual(rc, 3, out)   # carried on: it parks on the same conflict again
        self.assertIn("already exists; carrying it on", out)
        self.assertEqual(self.setup()["cost_usd"], 1.25)

    def test_fresh_start_keeps_the_old_setup_as_a_copy(self):
        self.assertEqual(self.start("--setup-only")[0], 0)
        rc, out = self.start("--setup-only", "--fresh")
        self.assertEqual(rc, 0, out)
        self.assertIn("starting over", out)
        folder = review.review_dir("777")
        self.assertTrue([n for n in os.listdir(folder) if n.startswith("setup.json.bak-")])
        self.assertEqual(self.setup()["status"], "ready")

    def test_start_with_another_branch_or_pr_than_the_saved_review_stops(self):
        # the key comes from the work item, so another branch of the same work item lands on the saved review
        self.assertEqual(self.start("--setup-only")[0], 0)
        s = self.setup()
        s["feature_branch"] = "feature/old"
        review.save_setup(s)
        rc, out = self.start("--setup-only")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("the saved review 777 is for branch feature/old, but you typed branch feature/x", out)
        self.assertIn("--fresh", out)
        self.assertIn("workboy review resume 777", out)
        self.assertEqual(self.setup()["feature_branch"], "feature/old")   # nothing carried on
        s = dict(self.setup(), feature_branch="feature/x")
        s["pr"] = dict(s["pr"], id=999)
        review.save_setup(s)
        rc, out = self.start("--setup-only")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("is for PR 999", out)

    def test_fresh_start_refuses_while_another_command_works_on_the_review(self):
        import containers
        self.assertEqual(self.start("--setup-only")[0], 0)
        with mock.patch.object(containers, "review_alive", return_value=True):
            rc, out = self.start("--setup-only", "--fresh")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("being worked on by another workboy command right now", out)
        folder = review.review_dir("777")
        self.assertFalse([n for n in os.listdir(folder) if n.startswith("setup.json.bak-")])   # nothing was started over

    def test_run_on_an_unfinished_setup_finishes_it_first(self):
        self.assertEqual(self.start("--setup-only")[0], 0)
        s = self.setup()
        s["status"] = "running"   # a start that was killed half way: no workboy command holds the review
        review.save_setup(s)
        rc, out = self.wb("review", "run", "777", "--repo", self.repo)
        self.assertEqual(rc, 0, out)
        self.assertIn("marked it as interrupted", out)
        self.assertIn("finishing its setup first", out)
        self.assertEqual(self.setup()["status"], "ready")


class Conflicts(ReviewRepo):
    def setUp(self):
        super().setUp()
        self.advance_main(shared="main two")
        self.feature_changes_shared("feature two")

    def test_park_then_resume_after_the_author_fixes_it(self):
        rc, out = self.start("--on-conflict", "park")
        self.assertEqual(rc, 3, out)
        s = self.setup()
        wt = s["worktree"]["path"]
        self.assertEqual((s["status"], s["merge"]["result"], s["merge"]["conflicted_files"]),
                         ("parked", "conflict-parked", ["shared.txt"]))
        self.assertFalse(os.path.exists(git("rev-parse", "--git-path", "MERGE_HEAD", cwd=wt)))   # aborted
        self.assertEqual(git("status", "--porcelain", "--untracked-files=no", cwd=wt), "")
        with open(s["park_note"]) as f:
            note = f.read()
        self.assertIn("waiting for the author to fix the merge conflicts in shared.txt", note)
        self.assertIn("workboy review resume 777", note)
        with open(runstatus.status_path(os.path.join(self.repo, ".git"), "rv-777")) as f:
            st = json.load(f)
        self.assertEqual((st["kind"], st["state"], st["resume_command"]), ("review", "parked", "workboy review resume 777"))

        # resume before the author pushed: parks again
        self.assertEqual(self.wb("review", "resume", "777", "--on-conflict", "park")[0], 3)
        # the author merges main into the branch and pushes
        self.g("checkout", "-q", "feature/x")
        subprocess.run(["git", "-C", self.repo, "merge", "-q", "origin/main"], capture_output=True)
        write(os.path.join(self.repo, "shared.txt"), "line one\nfeature two and main two\nline three\n")
        self.g("commit", "-q", "-am", "fix conflicts")
        self.g("push", "-q", "origin", "feature/x")
        self.g("checkout", "-q", "main")
        rc, out = self.wb("review", "resume", "777")
        self.assertEqual(rc, 0, out)
        s = self.setup()
        self.assertEqual((s["status"], s["merge"]["result"]), ("ready", "up-to-date"))
        self.assertEqual(sorted(f["path"] for f in s["changed_files"]), ["feat.txt", "shared.txt"])
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "parked", "review-repo-777.md")))
        self.assertIsNone(s["park_note"])

    def test_haiku_resolves_and_the_lines_are_recorded(self):
        calls = []

        def stub(prompt, model, effort, step_dir, cwd):
            calls.append((model, prompt))
            return {"text": f"{review.FILE_BEGIN}\nline one\nfeature two\nmain two\nline three\n{review.FILE_END}",
                    "cost": 0.01, "error": False}

        with mock.patch.object(review, "call_model", stub):
            rc, out = self.start("--on-conflict", "haiku")
        self.assertEqual(rc, 0, out)
        self.assertEqual(calls[0][0], "haiku")
        self.assertIn("<<<<<<<", calls[0][1])
        s = self.setup()
        wt = s["worktree"]["path"]
        self.assertEqual(s["merge"]["result"], "auto-resolved")
        self.assertEqual(s["auto_resolved"], [{"file": "shared.txt", "lines": [[2, 3]], "model": "haiku",
                                                  "method": "haiku, whole file", "own": True}])
        self.assertEqual(len(git("rev-list", "--parents", "-n", "1", "HEAD", cwd=wt).split()), 3)   # a merge commit
        with open(os.path.join(wt, "shared.txt")) as f:
            self.assertNotIn("<<<<<<<", f.read())
        self.assertEqual(s["cost_usd"], 0.01)
        self.assertEqual(sorted(f["path"] for f in s["changed_files"]), ["feat.txt", "shared.txt"])

    def test_haiku_leaving_markers_parks(self):
        stub = lambda *a: {"text": f"{review.FILE_BEGIN}\n<<<<<<< HEAD\nx\n{review.FILE_END}", "cost": 0, "error": False}  # noqa: E731
        with mock.patch.object(review, "call_model", stub):
            rc, out = self.start("--on-conflict", "haiku")
        self.assertEqual(rc, 3, out)
        s = self.setup()
        self.assertEqual(s["status"], "parked")
        self.assertTrue(any("left conflict markers" in w for w in s["warnings"]))

    def both_change(self, name, main_text, feature_text, binary=False):
        """main and the feature branch each add the same file with different content: a conflict in `name`."""
        mode = "wb" if binary else "w"
        self.g("checkout", "-q", "feature/x")
        with open(os.path.join(self.repo, name), mode) as f:
            f.write(feature_text)
        self.g("add", "-A")
        self.g("commit", "-q", "-m", f"feature adds {name}")
        self.g("push", "-q", "origin", "feature/x")
        self.g("checkout", "-q", "main")
        with open(os.path.join(self.repo, name), mode) as f:
            f.write(main_text)
        self.g("add", "-A")
        self.g("commit", "-q", "-m", f"main adds {name}")
        self.g("push", "-q", "origin", "main")

    def shared_stub(self, calls):
        def stub(prompt, model, effort, step_dir, cwd):
            calls.append(prompt)
            if "conflict block in" in prompt:
                return {"text": f"{review.FILE_BEGIN}\nboth\n{review.FILE_END}", "cost": 0.01, "error": False}
            return {"text": f"{review.FILE_BEGIN}\nline one\nfeature two\nmain two\nline three\n{review.FILE_END}",
                    "cost": 0.01, "error": False}
        return stub

    def test_lock_file_is_taken_as_ours_and_never_sent_to_a_model(self):
        self.both_change("composer.lock", "main lock\n", "feature lock\n")
        calls = []
        with mock.patch.object(review, "call_model", self.shared_stub(calls)):
            rc, out = self.start("--on-conflict", "haiku")
        self.assertEqual(rc, 0, out)
        s = self.setup()
        self.assertFalse(any("composer.lock" in c for c in calls))
        with open(os.path.join(s["worktree"]["path"], "composer.lock")) as f:
            self.assertEqual(f.read(), "feature lock\n")
        lock = [a for a in s["auto_resolved"] if a["file"] == "composer.lock"][0]
        self.assertEqual((lock["method"], lock["model"], lock["lines"]), ("ours (lock file)", "none", []))
        self.assertTrue(any("lock file was taken from the review branch" in w for w in s["warnings"]))

    def test_oversized_text_file_is_resolved_block_by_block(self):
        base = [f"row {i}\n" for i in range(100)]
        main_l, feat_l = list(base), list(base)
        main_l[10], feat_l[10] = "main ten\n", "feature ten\n"
        main_l[80], feat_l[80] = "main eighty\n", "feature eighty\n"
        self.both_change("big.txt", "".join(main_l), "".join(feat_l))
        calls = []
        with mock.patch.object(review, "CONFLICT_MAX_BYTES", 100), \
                mock.patch.object(review, "call_model", self.shared_stub(calls)):
            rc, out = self.start("--on-conflict", "haiku")
        self.assertEqual(rc, 0, out)
        block_calls = [c for c in calls if "conflict block in" in c]
        self.assertEqual(len(block_calls), 2)
        self.assertNotIn("row 99", block_calls[0])   # only about 40 lines of context, not the whole file
        s = self.setup()
        with open(os.path.join(s["worktree"]["path"], "big.txt")) as f:
            got = f.read()
        want = list(base)
        want[10] = want[80] = "both\n"
        self.assertEqual(got, "".join(want))
        big = [a for a in s["auto_resolved"] if a["file"] == "big.txt"][0]
        self.assertEqual(big["lines"], [[11, 11], [81, 81]])

    def test_too_many_blocks_parks_and_names_the_file_and_the_true_reason(self):
        rows = lambda t: "".join(f"{t} {i}\n" if i % 10 == 5 else f"same {i}\n" for i in range(30))  # noqa: E731
        self.both_change("zbig.txt", rows("m"), rows("f"))
        calls = []
        with mock.patch.object(review, "CONFLICT_MAX_BYTES", 10), mock.patch.object(review, "CONFLICT_MAX_BLOCKS", 1), \
                mock.patch.object(review, "call_model", self.shared_stub(calls)):
            rc, out = self.start("--on-conflict", "haiku")
        self.assertEqual(rc, 3, out)
        self.assertIn("Haiku could not resolve zbig.txt", out)
        self.assertIn("resolved 1 other file(s)", out)
        self.assertIn("shared.txt", out)
        self.assertNotIn("waiting for the author", out)
        self.assertIn("--on-conflict haiku", out)
        with open(self.setup()["park_note"]) as f:
            note = f.read()
        self.assertIn("Haiku could not resolve zbig.txt", note)
        self.assertIn("workboy review resume 777 --on-conflict haiku", note)
        self.assertNotIn("waiting for the author", note)

    def test_binary_file_stops_the_merge_and_is_named(self):
        self.both_change("pic.bin", b"main\0bytes", b"feature\0bytes", binary=True)
        with mock.patch.object(review, "call_model", self.shared_stub([])):
            rc, out = self.start("--on-conflict", "haiku")
        self.assertEqual(rc, 3, out)
        self.assertIn("Haiku could not resolve pic.bin (binary file", out)

    def test_an_accepted_answer_is_reused_on_the_next_try(self):
        rows = lambda t: "".join(f"{t} {i}\n" if i % 10 == 5 else f"same {i}\n" for i in range(30))  # noqa: E731
        self.both_change("zbig.txt", rows("m"), rows("f"))
        calls = []
        with mock.patch.object(review, "CONFLICT_MAX_BYTES", 10), mock.patch.object(review, "CONFLICT_MAX_BLOCKS", 1), \
                mock.patch.object(review, "call_model", self.shared_stub(calls)):
            self.assertEqual(self.start("--on-conflict", "haiku")[0], 3)
        first = len(calls)
        calls.clear()
        with mock.patch.object(review, "CONFLICT_MAX_BYTES", 10), mock.patch.object(review, "CONFLICT_MAX_BLOCKS", 99), \
                mock.patch.object(review, "call_model", self.shared_stub(calls)):
            rc, out = self.wb("review", "resume", "777", "--on-conflict", "haiku")
        self.assertEqual(rc, 0, out)
        self.assertEqual(first, 1)
        self.assertFalse(any("shared.txt" in c for c in calls))   # shared.txt came from the saved answer

    def resume_with_a_held_file(self, applies):
        """A file the worktree patched and hid (PMS: the tenant test helper) that the author changed since the last
        start: the profile patches the new version; the old patched text is never put back."""
        self.assertEqual(self.start("--on-conflict", "park")[0], 3)
        wt = self.setup()["worktree"]["path"]
        write(os.path.join(wt, "feat.txt"), "feature\npatched for the worktree\n")
        git("update-index", "--skip-worktree", "feat.txt", cwd=wt)
        # the author fixes the conflicts and also changes feat.txt
        self.g("checkout", "-q", "feature/x")
        subprocess.run(["git", "-C", self.repo, "merge", "-q", "origin/main"], capture_output=True)
        write(os.path.join(self.repo, "shared.txt"), "line one\nfeature two and main two\nline three\n")
        write(os.path.join(self.repo, "feat.txt"), "feature v2\n")
        self.g("commit", "-q", "-am", "fix conflicts, new feat")
        self.g("push", "-q", "origin", "feature/x")
        self.g("checkout", "-q", "main")
        profile, seen = review.fm.load_profile("scratch"), []

        def ensure(fm, checkout):
            with open(os.path.join(checkout, "feat.txt")) as f:
                seen.append(f.read())
            if not applies:
                return False
            write(os.path.join(checkout, "feat.txt"), seen[-1] + "patched again\n")
            git("update-index", "--skip-worktree", "feat.txt", cwd=checkout)
            return True

        profile.TENANT_TEST_SUPPORT_FILE = "feat.txt"
        profile.ensure_tenant_test_db_support = ensure
        with mock.patch.object(review.fm, "load_profile", return_value=profile):
            rc, out = self.wb("review", "resume", "777", "--setup-only")
        self.assertEqual(rc, 0, out)
        self.assertEqual(seen, ["feature v2\n"])   # the author's version, not the old patched text
        with open(os.path.join(wt, "feat.txt")) as f:
            text = f.read()
        return text, self.setup()["warnings"]

    def test_resume_patches_the_authors_new_version_of_a_held_file(self):
        text, warnings = self.resume_with_a_held_file(applies=True)
        self.assertEqual(text, "feature v2\npatched again\n")
        self.assertFalse(any("no longer applies" in w for w in warnings))

    def test_resume_warns_when_the_patch_no_longer_applies(self):
        text, warnings = self.resume_with_a_held_file(applies=False)
        self.assertEqual(text, "feature v2\n")
        self.assertTrue(any("no longer applies" in w for w in warnings))

    def test_default_is_a_script_that_keeps_both_sides_and_never_parks(self):
        rc, out = self.start()
        self.assertEqual(rc, 0, out)
        s = self.setup()
        wt = s["worktree"]["path"]
        self.assertEqual((s["status"], s["merge"]["result"]), ("ready", "auto-resolved"))
        self.assertEqual([(a["file"], a["method"], a["own"]) for a in s["auto_resolved"]],
                         [("shared.txt", "both sides (script)", True)])
        with open(os.path.join(wt, "shared.txt")) as f:
            text = f.read()
        self.assertIn("feature two", text)
        self.assertIn("main two", text)
        self.assertNotIn("<<<<<<<", text)
        self.assertEqual(len(git("rev-list", "--parents", "-n", "1", "HEAD", cwd=wt).split()), 3)   # merge committed
        self.assertEqual(git("status", "--porcelain", "--untracked-files=no", cwd=wt), "")
        self.assertTrue(any("settled by a script" in w and "shared.txt" in w for w in s["warnings"]))
        self.assertIsNone(s["park_note"])

    def test_delete_modify_conflict_takes_the_review_branchs_side(self):
        self.g("checkout", "-q", "main")
        write(os.path.join(self.repo, "gone.txt"), "one\n")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "add gone")
        self.g("push", "-q", "origin", "main")
        self.g("checkout", "-q", "-B", "feature/x", "origin/feature/x")
        self.g("merge", "-q", "origin/main", "-X", "ours")   # the branch has gone.txt, then deletes it
        self.g("rm", "-q", "gone.txt")
        self.g("commit", "-q", "-m", "delete gone")
        self.g("push", "-q", "origin", "feature/x")
        self.g("checkout", "-q", "main")
        write(os.path.join(self.repo, "gone.txt"), "one\ntwo\n")
        self.g("commit", "-q", "-am", "main edits gone")
        self.g("push", "-q", "origin", "main")
        rc, out = self.start()
        self.assertEqual(rc, 0, out)
        s = self.setup()
        self.assertIn(("gone.txt", "ours (delete/modify conflict)"), [(a["file"], a["method"]) for a in s["auto_resolved"]])
        self.assertFalse(os.path.exists(os.path.join(s["worktree"]["path"], "gone.txt")))

    def test_ask_without_a_terminal_parks(self):
        rc, out = self.start("--on-conflict", "ask")   # the test has no terminal
        self.assertEqual(rc, 3, out)
        self.assertIn("no terminal to ask", out)


class MergeNoise(ReviewRepo):
    """The PR goes into development; the branch once merged staging (200 files development lacks) and has 3 own commits
    touching 5 files. The review must look at the 5, not the 205."""

    def setUp(self):
        super().setUp()
        self.set_fixtures(azure_fixtures(source="pivot/x", target="development"))
        self.g("checkout", "-q", "-b", "development", "main")
        write(os.path.join(self.repo, "dev.txt"), "development\n")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "development work")
        self.g("push", "-q", "origin", "development")
        self.g("checkout", "-q", "-b", "staging", "main")
        for i in range(200):
            write(os.path.join(self.repo, "stg", f"f{i}.txt"), f"staging {i}\n")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "staging work")
        self.g("push", "-q", "origin", "staging")
        self.g("checkout", "-q", "-b", "pivot/x", "main")
        for n, names in enumerate((("a.txt", "b.txt"), ("c.txt",), ("d.txt", "e.txt"))):
            for name in names:
                write(os.path.join(self.repo, "own", name), f"own {name}\n")
            self.g("add", "-A")
            self.g("commit", "-q", "-m", f"own {n}")
        self.g("merge", "-q", "--no-ff", "-m", "Merge staging", "staging")
        self.g("push", "-q", "origin", "pivot/x")
        self.g("checkout", "-q", "main")

    def start_pivot(self, *extra):
        return self.wb("review", "start", "pivot/x", AZ_LINK, "--repo", self.repo, *extra)

    def test_the_review_is_the_five_own_files_not_the_whole_diff(self):
        rc, out = self.start_pivot()
        self.assertEqual(rc, 0, out)
        s = self.setup()
        self.assertEqual(sorted(f["path"] for f in s["changed_files"]), [f"own/{x}.txt" for x in "abcde"])
        self.assertEqual(s["noise"]["diff_files"], 205)
        self.assertEqual(s["noise"]["kept"], 5)
        self.assertEqual(len(s["noise"]["dropped_examples"]), 10)
        self.assertTrue(all(x.startswith("stg/") for x in s["noise"]["dropped_examples"]))
        self.assertTrue(any("200 of the 205 files" in w for w in s["warnings"]))
        self.assertIn("diff against origin/development: 205 files", out)
        self.assertIn("own files", out)
        # the base is the PR's target, development, and it was merged in
        self.assertEqual(s["shas"]["base"], self.g("rev-parse", "origin/development"))
        self.assertEqual(s["shas"]["main"], self.g("rev-parse", "origin/main"))
        self.assertTrue(os.path.isfile(os.path.join(s["worktree"]["path"], "dev.txt")))
        with open(os.path.join(review.review_dir("777"), "SETUP.md")) as f:
            self.assertIn("## Merge noise left out", f.read())

    def test_the_branch_checks_say_info_not_warning(self):
        rc, out = self.start_pivot()
        self.assertEqual(rc, 0, out)
        flags = {f["kind"]: f for f in self.setup()["branch_checks"]["flags"]}
        self.assertEqual(flags["looks-like-pivot"]["level"], "info")
        self.assertEqual(flags["merged-dev"]["level"], "info")

    def test_a_small_diff_is_left_alone(self):
        self.assertEqual(self.start("--setup-only")[0], 0)   # feature/x: a plain branch from main
        self.assertIsNone(self.setup()["noise"])

    def test_old_setup_without_a_base_means_main(self):
        self.assertEqual(review.base_name({"branches": {"main": "main", "target": "development"}}), "main")

    def test_ceiling_cuts_to_the_riskiest_kinds(self):
        files = [{"path": f"tests/t{i}.php", "old_path": None} for i in range(500)] + \
                [{"path": f"app/Services/WalletService{i}.php", "old_path": None} for i in range(30)]
        own = {f["path"] for f in files}   # everything is the branch's own: only the ceiling can cut
        with mock.patch.object(review, "MAX_REVIEW_FILES", 100):
            kept, noise = review.apply_noise_filter(files, own, [], review.DEFAULT_KINDS)
        self.assertEqual(len(kept), 100)
        self.assertEqual(sum(1 for f in kept if "Wallet" in f["path"]), 30)
        self.assertTrue(noise["cut"])
        self.assertIn("NOT complete", noise["why"])

    def test_a_renamed_own_file_survives_the_filter(self):
        files = [{"path": f"stg/f{i}.txt", "old_path": None} for i in range(200)] + \
                [{"path": "new/name.txt", "old_path": "old/name.txt"}]
        kept, noise = review.apply_noise_filter(files, {"new/name.txt"}, [], review.DEFAULT_KINDS)
        self.assertEqual([f["path"] for f in kept], ["new/name.txt"])
        self.assertEqual(noise["diff_files"], 201)


RECORD_TEXT = textwrap.dedent("""\
    # Review 777

    ## PRs
    | PR | Source → target | Status |
    |---|---|---|
    | 10 | feature/old → main | merged |
    | 12 | feature/x → main | active |

    ## Passes
    | Date | Reviewed through | Outcome |
    |---|---|---|
    """)


class RecordTable(unittest.TestCase):
    def parse(self, text):
        path = os.path.join(tempfile.mkdtemp(prefix="workboy-record-"), "RECORD.md")
        self.addCleanup(shutil.rmtree, os.path.dirname(path), True)
        write(path, text)
        return review.parse_record_prs(path)

    def test_last_active_row_wins(self):
        text = RECORD_TEXT.replace("| 10 | feature/old → main | merged |", "| 10 | feature/old → main | active |")
        self.assertEqual(self.parse(text), ("12", "feature/x", ""))

    def test_no_active_row_takes_the_last_and_says_so(self):
        pr, branch, note = self.parse(RECORD_TEXT.replace("| active |", "| merged |"))
        self.assertEqual((pr, branch), ("12", "feature/x"))
        self.assertIn("no active", note)

    def test_table_that_does_not_match_names_the_file(self):
        with self.assertRaises(review.ReviewError) as cm:
            self.parse("# x\n\n## PRs\nnothing here\n")
        self.assertIn("RECORD.md", str(cm.exception))


class ResumeHeals(ReviewRepo):
    def started(self, *extra):
        rc, out = self.start("--setup-only", *extra)
        self.assertEqual(rc, 0, out)
        return self.setup()

    def resume(self, *extra):
        return self.wb("review", "resume", "777", "--repo", self.repo, "--setup-only", *extra)

    def test_missing_setup_is_rebuilt_from_record(self):
        record = os.path.join(review.review_dir("777"), "RECORD.md")
        write(record, RECORD_TEXT)
        real = review.pr_location   # a bare PR number needs a real Azure remote; the test remote is a local folder
        with mock.patch.object(review, "pr_location", side_effect=lambda ref, d: real(AZ_LINK, d)):
            rc, out = self.resume()
        self.assertEqual(rc, 0, out)
        self.assertIn("rebuilding the setup from", out)
        s = self.setup()
        self.assertEqual((s["status"], s["feature_branch"], s["pr"]["id"]), ("ready", "feature/x", 12))
        self.assertTrue(os.path.isdir(s["worktree"]["path"]))
        with open(record) as f:
            self.assertEqual(f.read(), RECORD_TEXT)

    def test_no_setup_and_no_record_says_to_start(self):
        rc, out = self.resume()
        self.assertEqual(rc, 1)
        self.assertIn("workboy review start <branch> <PR>", out)

    def test_missing_worktree_directory_is_made_again(self):
        s = self.started()
        old = s["worktree"]["path"]
        shutil.rmtree(old)   # the directory is gone; the run record, the branch and git's entry are not
        rc, out = self.resume()
        self.assertEqual(rc, 0, out)
        self.assertIn("deleted the old local review branch", out)
        self.assertTrue(os.path.isfile(os.path.join(old, "feat.txt")))
        self.assertEqual(self.setup()["status"], "ready")

    def test_closed_run_is_made_again(self):
        s = self.started()
        common = s["repo"]["common"]
        rec = review.fm.load_run(common, s["worktree"]["run_slug"])
        rec["status"] = "closed"
        review.fm.save_run(common, rec)
        git("worktree", "remove", s["worktree"]["path"], cwd=self.repo)
        rc, out = self.resume()
        self.assertEqual(rc, 0, out)
        self.assertNotEqual(review.fm.load_run(common, s["worktree"]["run_slug"])["status"], "closed")

    def test_missing_run_record_with_clean_worktree_is_made_again(self):
        s = self.started()
        os.remove(review.fm.run_json_path(s["repo"]["common"], s["worktree"]["run_slug"]))
        rc, out = self.resume()
        self.assertEqual(rc, 0, out)
        self.assertIn("removed the old, clean worktree", out)
        self.assertTrue(os.path.isfile(review.fm.run_json_path(s["repo"]["common"], s["worktree"]["run_slug"])))

    def test_missing_run_record_with_dirty_worktree_stashes_the_edit(self):
        s = self.started()
        os.remove(review.fm.run_json_path(s["repo"]["common"], s["worktree"]["run_slug"]))
        write(os.path.join(s["worktree"]["path"], "feat.txt"), "my edit\n")
        rc, out = self.resume()
        self.assertEqual(rc, 0, out)
        sha = re.search(r"stash apply ([0-9a-f]{40})", out).group(1)
        self.assertEqual(self.g("stash", "list"), "")   # the stash list the main checkout shares is never used
        self.assertIn(sha, self.g("for-each-ref", "refs/workboy/stash/"))
        self.assertIn("my edit", self.g("stash", "show", "-p", sha))   # nothing lost: the edit sits in that commit

    def test_dirty_worktree_with_a_run_record_stashes_the_edit(self):
        s = self.started()
        write(os.path.join(s["worktree"]["path"], "feat.txt"), "my edit\n")
        self.advance_main()
        s["status"] = "parked"
        review.save_setup(s)
        rc, out = self.resume()
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.g("stash", "list"), "")
        sha = re.search(r"stash apply ([0-9a-f]{40})", out).group(1)
        git("stash", "apply", "-q", sha, cwd=s["worktree"]["path"])   # the command the message names
        with open(os.path.join(s["worktree"]["path"], "feat.txt")) as f:
            self.assertEqual(f.read(), "my edit\n")

    def test_spec_on_resume_replaces_the_stored_one(self):
        self.started("--spec", "the old story")
        rc, out = self.resume("--spec", "the new story")
        self.assertEqual(rc, 0, out)
        folder = review.review_dir("777")
        self.assertEqual(self.setup()["spec"]["text"], "the new story")
        with open(os.path.join(folder, "spec.md")) as f:
            self.assertEqual(f.read(), "the new story")
        baks = [n for n in os.listdir(folder) if n.startswith("spec.md.bak-")]
        self.assertEqual(len(baks), 1)
        with open(os.path.join(folder, baks[0])) as f:
            self.assertEqual(f.read(), "the old story")

    def test_resume_without_spec_keeps_the_stored_one(self):
        self.started("--spec", "the old story")
        self.assertEqual(self.resume()[0], 0)
        self.assertEqual(self.setup()["spec"]["text"], "the old story")

    def test_ready_review_still_heals_its_container(self):
        self.started()
        with mock.patch.object(review, "heal_container") as heal:
            self.assertEqual(self.resume()[0], 0)
        heal.assert_called_once()


class ContainerHealing(unittest.TestCase):
    """Fakes for docker: no real container, MySQL or compose file is touched."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="workboy-heal-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.compose = os.path.join(self.tmp, "compose.yml")
        write(self.compose, "services: {}\n")
        self.rec = {"slug": "rv-1", "profile": "pms", "container": "rx-run-rv-1-laravel.test-1", "project": "rx-run-rv-1",
                    "compose_file": self.compose, "databases": {"default": "rx_run_rv_1", "test": "rx_run_rv_1_test"}}
        self.states, self.calls = [], []
        for target, new in (("container_state", self.fake_state), ("run", self.fake_run), ("nap", lambda s: None),
                            ("ensure_mysql_running", lambda p: None)):
            p = mock.patch.object(workboy, target, new)
            p.start()
            self.addCleanup(p.stop)

    def fake_state(self, rec):
        return self.states.pop(0) if len(self.states) > 1 else self.states[0]

    def fake_run(self, cmd, **kw):
        self.calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "", "")

    def test_stopped_container_is_started_and_waited_for(self):
        self.states = ["exited", "created", "running"]
        line = workboy.ensure_container_running(self.rec)
        self.assertIn("was exited; started it", line)
        self.assertEqual(self.calls[0][:3], ["docker", "compose", "-p"])
        self.assertEqual(self.calls[0][-3:], ["up", "-d", "--no-build"])

    def test_running_container_is_left_alone(self):
        self.states = ["running"]
        self.assertIsNone(workboy.ensure_container_running(self.rec))
        self.assertEqual(self.calls, [])

    def test_container_that_never_starts_gives_a_clear_error(self):
        self.states = ["exited"]
        with self.assertRaises(workboy.WorkboyError) as cm:
            workboy.ensure_container_running(self.rec)
        self.assertIn("did not reach 'running'", str(cm.exception))

    def test_gone_compose_file_gives_a_clear_error(self):
        os.remove(self.compose)
        self.states = ["absent"]
        with self.assertRaises(workboy.WorkboyError) as cm:
            workboy.ensure_container_running(self.rec)
        self.assertIn("compose file", str(cm.exception))
        self.assertEqual(self.calls, [])

    def test_missing_database_is_created_empty_and_nothing_is_dropped(self):
        self.states = ["running"]
        profile = review.fm.load_profile("pms")
        made = []
        with mock.patch.object(workboy, "database_exists", side_effect=lambda p, n: n.endswith("_test") is False), \
                mock.patch.object(workboy, "create_database", side_effect=lambda p, n: made.append(n)):
            lines = workboy.heal_environment(profile, self.rec)
        self.assertEqual(made, ["rx_run_rv_1_test"])
        self.assertIn("created it empty", lines[0])

    def test_environment_heals_before_the_safety_check(self):
        order = []
        profile = mock.Mock(PROTECTED_DATABASES=(), DB_PREFIX="rx_run_")
        profile.check.return_value = (True, "OK")
        rec = dict(self.rec, repo=self.tmp, git_common_dir=self.tmp, path=self.tmp)
        with mock.patch.object(review.fm, "heal_environment", side_effect=lambda p, r: order.append("heal") or ["healed"]), \
                mock.patch.object(review, "env_safety_problems", side_effect=lambda *a, **k: order.append("safety") or []):
            out = review.environment(profile, rec)
        self.assertEqual(order, ["heal", "safety"])
        self.assertEqual(out["status"], "ready")

    def test_a_failed_database_check_says_why_and_keeps_the_whole_output(self):
        profile = mock.Mock(PROTECTED_DATABASES=(), DB_PREFIX="rx_run_")
        why = ('command failed (1): Error | Class "Acme\\Mail\\MailServiceProvider" not found\n'
               "  the command: docker compose -p rx-run-rv-1 -f /x/compose.yml exec -T laravel.test php artisan tinker")
        profile.check.return_value = (False, why + "\n" + "more output\n" * 400)
        rec = dict(self.rec, repo=self.tmp, git_common_dir=self.tmp, path=self.tmp)
        with mock.patch.object(review.fm, "heal_environment", return_value=[]), \
                mock.patch.object(review, "env_safety_problems", return_value=[]):
            with self.assertRaises(review.ReviewError) as cm:
                review.environment(profile, rec)
        msg = str(cm.exception)
        self.assertIn('Class "Acme\\Mail\\MailServiceProvider" not found', msg.splitlines()[1])
        self.assertIn('not found', msg[:500])   # what a parked review keeps as its reason
        saved = os.path.join(self.tmp, "database-check.txt")
        self.assertIn(saved, msg)
        with open(saved) as f:
            self.assertEqual(f.read().count("more output"), 400)

    def test_unsafe_database_still_stops_after_healing(self):
        profile = mock.Mock(PROTECTED_DATABASES=(), DB_PREFIX="rx_run_")
        rec = dict(self.rec, repo=self.tmp, git_common_dir=self.tmp, path=self.tmp)
        with mock.patch.object(review.fm, "heal_environment", return_value=[]), \
                mock.patch.object(review, "env_safety_problems", return_value=["not safe"]):
            with self.assertRaises(review.ReviewError):
                review.environment(profile, rec)
        profile.check.assert_not_called()


SAMPLE_INDEX = textwrap.dedent("""\
    # Rules index

    ## Rule files

    | File | Load when the change touches | Rule ID prefixes |
    |---|---|---|
    | [`general.md`](general.md) | any code at all (always load) | G |
    | [`php-layers.md`](php-layers.md) | any PHP under `app/` (controllers, services, DTOs, policies, routes) | L |
    | [`models-queries.md`](models-queries.md) | models, Eloquent queries, scopes | Q |
    | [`api.md`](api.md) | `routes/api*.php`, API controllers, API Resources | A |
    | [`security.md`](security.md) | policies, permissions, Form Requests, auth | AZ |
    | [`schema-migrations.md`](schema-migrations.md) | `database/migrations/**`, new or changed columns | DB |
    | [`transactions-locking.md`](transactions-locking.md) | `DB::transaction`, `lockForUpdate`, counters | TX |
    | [`jobs-queues.md`](jobs-queues.md) | jobs, listeners, events, schedulers, commands | J |
    | [`tests.md`](tests.md) | anything under `tests/` except E2E | TS |
    | [`e2e.md`](e2e.md) | `tests/e2e/**` (Playwright) | E2E |
    | [`exemplars.md`](exemplars.md) | writing or reviewing a new class | — |

    ## Domain docs

    | Area | Docs |
    |---|---|
    | Wallets | `docs/modules/wallet.md` |
    """)


class KindsAndRules(unittest.TestCase):
    def setUp(self):
        self.wt = os.path.realpath(tempfile.mkdtemp(prefix="workboy-review-rules-"))
        self.addCleanup(shutil.rmtree, self.wt, True)
        write(os.path.join(self.wt, "docs", "rules", "index.md"), SAMPLE_INDEX)
        for name in re.findall(r"\(([a-z0-9-]+\.md)\)", SAMPLE_INDEX):
            write(os.path.join(self.wt, "docs", "rules", name), "# rules\n")
        self.conf = {"kinds": review.DEFAULT_KINDS, "rule_keywords": review.DEFAULT_RULE_KEYWORDS,
                     "rules_index": "docs/rules/index.md"}

    def pick(self, files):
        files = [{"path": p, "status": st} for p, st in files]
        info = review.pick_rule_files(self.wt, files, self.conf)
        return {f["path"]: (f["kinds"], [os.path.basename(r) for r in f["rule_files"]]) for f in files}, info

    def test_kinds_and_rule_files(self):
        got, info = self.pick([("database/migrations/2026_01_01_add_x.php", "A"), ("app/Services/WalletService.php", "M"),
                               ("tests/Feature/WalletTest.php", "M"), ("tests/e2e/wallet.spec.js", "M"),
                               ("routes/api.php", "M"), ("app/Models/Pharmacy.php", "M"), ("app/Jobs/SyncJob.php", "A"),
                               ("README.md", "M"), ("app/Old.php", "D")])
        mig_k, mig_r = got["database/migrations/2026_01_01_add_x.php"]
        self.assertEqual(mig_k, ["migration"])
        self.assertEqual(mig_r, ["general.md", "schema-migrations.md"])
        svc_k, svc_r = got["app/Services/WalletService.php"]
        self.assertEqual(svc_k, ["money", "service"])
        self.assertEqual(svc_r, ["general.md", "php-layers.md", "transactions-locking.md"])
        self.assertEqual(got["tests/Feature/WalletTest.php"], (["test"], ["general.md", "tests.md"]))
        self.assertIn("e2e.md", got["tests/e2e/wallet.spec.js"][1])
        self.assertIn("api.md", got["routes/api.php"][1])
        self.assertIn("models-queries.md", got["app/Models/Pharmacy.php"][1])
        job_r = got["app/Jobs/SyncJob.php"][1]
        self.assertIn("jobs-queues.md", job_r)
        self.assertIn("exemplars.md", job_r)   # a new class
        self.assertNotIn("exemplars.md", svc_r)
        self.assertEqual(got["README.md"], (["other"], ["general.md"]))
        self.assertEqual(got["app/Old.php"][1], [])   # deleted: nothing to read
        self.assertIsNone(info["warning"])
        self.assertIn("docs/rules/schema-migrations.md", info["files"])

    def test_index_without_load_when_column_warns(self):
        write(os.path.join(self.wt, "docs", "rules", "index.md"), "# Rules\n\n| File | What |\n|---|---|\n| a.md | x |\n")
        got, info = self.pick([("app/X.php", "M")])
        self.assertEqual(got["app/X.php"][1], [])
        self.assertIn("Load when", info["warning"])

    def test_missing_index_warns(self):
        os.remove(os.path.join(self.wt, "docs", "rules", "index.md"))
        got, info = self.pick([("app/X.php", "M")])
        self.assertEqual(got["app/X.php"][1], [])
        self.assertIn("no rules index", info["warning"])

    def test_globs(self):
        self.assertTrue(review.glob_match("database/migrations/**", "database/migrations/a/b.php"))
        self.assertTrue(review.glob_match("routes/api*.php", "routes/api_v2.php"))
        self.assertFalse(review.glob_match("routes/api*.php", "routes/web.php"))
        self.assertTrue(review.glob_match("**/*Wallet*", "app/Services/WalletService.php"))
        self.assertTrue(review.glob_match("app/", "app/X.php"))
        self.assertFalse(review.glob_match("*.neon", "a/b.neon"))

    def test_workboy_toml_review_table(self):
        import repoconfig
        write(os.path.join(self.wt, ".workboy.toml"),
              '[review]\nrules_index = "RULES.md"\n[review.kinds]\nscript = ["scripts/**"]\n')
        cfg = repoconfig.load(self.wt)
        self.assertEqual(cfg["review"], {"kinds": {"script": ["scripts/**"]}, "rules_index": "RULES.md"})
        conf = review.review_config(self.wt, object())
        self.assertEqual((conf["kinds"], conf["rules_index"], conf["source"]), ({"script": ["scripts/**"]}, "RULES.md", ".workboy.toml"))
        write(os.path.join(self.wt, ".workboy.toml"), '[review]\nkinds = "x"\n')
        with self.assertRaises(repoconfig.ConfigError):
            repoconfig.load(self.wt)


class EntryPoints(unittest.TestCase):
    def test_routes_screens_and_callers(self):
        repo = os.path.realpath(tempfile.mkdtemp(prefix="workboy-review-ep-"))
        self.addCleanup(shutil.rmtree, repo, True)
        g = lambda *a: git(*a, cwd=repo)  # noqa: E731
        g("init", "-q", "-b", "main")
        g("config", "user.email", "t@example.com")
        g("config", "user.name", "t")
        write(os.path.join(repo, "artisan"), "#!/usr/bin/env php\n")
        write(os.path.join(repo, "app/Services/FooService.php"), "<?php class FooService {}\n")
        write(os.path.join(repo, "app/Support/FooHelper.php"), "<?php class FooHelper { function a(FooService $s) {} }\n")
        write(os.path.join(repo, "app/Http/Controllers/FooController.php"), "<?php class FooController { FooHelper $h; }\n")
        write(os.path.join(repo, "app/Livewire/FooTable.php"), "<?php class FooTable { FooService $s; }\n")
        write(os.path.join(repo, "routes/web.php"), "<?php\nRoute::get('/foo', [FooController::class, 'index']);\n")
        g("add", "-A")
        g("commit", "-q", "-m", "base")
        write(os.path.join(repo, "app/Services/FooService.php"), "<?php class FooService { function b() {} }\n")
        write(os.path.join(repo, "routes/web.php"),
              "<?php\nRoute::get('/foo', [FooController::class, 'index']);\nRoute::post('/foo', [FooController::class, 'store']);\n")
        write(os.path.join(repo, "app/Jobs/BarJob.php"), "<?php class BarJob {}\n")
        g("add", "-A")
        g("commit", "-q", "-m", "change")
        files = review.changed_files(repo, "HEAD~1")
        conf = {"kinds": review.DEFAULT_KINDS, "rule_keywords": {}, "rules_index": "none.md"}
        review.pick_rule_files(repo, files, conf)
        ep = review.entry_points(repo, "HEAD~1", files)
        self.assertTrue(ep["laravel"])
        self.assertIn({"type": "route", "file": "routes/web.php", "line": 3,
                       "text": "Route::post('/foo', [FooController::class, 'store']);"}, ep["direct"])
        self.assertIn({"type": "job", "file": "app/Jobs/BarJob.php", "change": "A"}, ep["direct"])
        r = [x for x in ep["reached"] if x["from"] == "app/Services/FooService.php"][0]
        got = {(x["type"], x["file"]) for x in r["reached"]}
        self.assertEqual(got, {("livewire", "app/Livewire/FooTable.php"), ("controller", "app/Http/Controllers/FooController.php")})
        ctl = [x for x in r["reached"] if x["type"] == "controller"][0]
        self.assertEqual(ctl["via"], ["app/Support/FooHelper.php"])
        self.assertEqual(len(ctl["routes"]), 2)

    def test_not_laravel_is_skipped(self):
        d = os.path.realpath(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        self.assertFalse(review.entry_points(d, "HEAD", [])["laravel"])


class TestDatabaseSafety(unittest.TestCase):
    rec = {"slug": "rv-1", "databases": {"default": "rx_run_rv_1", "test": "rx_run_rv_1_test"}}

    def problems(self, rec=None, main_env="DB_DATABASE=rx-landlord\nTENANT_DB_DATABASE=rx-db\n",
                 wt_envt="DB_DATABASE=rx_run_rv_1_test\n", others=()):
        return review.env_safety_problems(rec or self.rec, main_env, wt_envt, list(others),
                                          protected={"testing", "rx-landlord"}, prefix="rx_run_")

    def test_safe(self):
        self.assertEqual(self.problems(), [])

    def test_each_unsafe_case(self):
        self.assertIn("main clone", self.problems(main_env="DB_DATABASE=rx_run_rv_1_test\n")[0])
        self.assertIn("could not be read", self.problems(main_env="")[0])
        self.assertIn("expected rx_run_rv_1_test", self.problems(wt_envt="DB_DATABASE=testing\n")[0])
        self.assertIn("run rv-2", self.problems(others=[{"slug": "rv-2", "status": "running",
                                                        "databases": {"test": "rx_run_rv_1_test"}}])[0])
        self.assertEqual(self.problems(others=[{"slug": "rv-2", "status": "closed",
                                                "databases": {"test": "rx_run_rv_1_test"}}]), [])
        self.assertTrue(self.problems(rec={"slug": "rv-1", "databases": {"test": "testing"}}))
        self.assertTrue(self.problems(rec={"slug": "rv-1", "databases": {}}))

    def test_unreadable_main_env_stops_even_with_env_testing(self):
        d = tempfile.mkdtemp(prefix="workboy-env-")
        self.addCleanup(shutil.rmtree, d, True)
        write(os.path.join(d, ".env.testing"), "DB_DATABASE=testing\n")
        self.assertEqual(review.main_env_text(d), "")   # no .env at all
        self.assertIn("could not be read", self.problems(main_env=review.main_env_text(d))[0])
        write(os.path.join(d, ".env"), "DB_DATABASE=rx-landlord\n")
        if os.geteuid() != 0:   # root reads anything
            os.chmod(os.path.join(d, ".env"), 0)
            self.assertEqual(review.main_env_text(d), "")
            os.chmod(os.path.join(d, ".env"), 0o600)
        self.assertIn("rx-landlord", review.main_env_text(d))
        self.assertIn("testing", review.main_env_text(d))

    def test_graph_skipped_without_graphify(self):
        with mock.patch.object(review.shutil, "which", return_value=None):
            self.assertEqual(review.refresh_graph("/nowhere", "/nowhere")["status"], "skipped")


class ConflictCommand(unittest.TestCase):
    def test_the_conflict_model_gets_no_tools(self):
        spec = {"budget_usd": 0.5, "slim_start": True, "worker_hooks": False, "step_dir": "/tmp/x", "worktree": "/tmp/x"}
        cmd = review.conflict_cmd(spec, "haiku", None)
        i = cmd.index("--tools")
        self.assertEqual(cmd[i + 1], "")
        self.assertEqual(cmd.count("--tools"), 1)
        self.assertNotIn("--allowedTools", cmd)
        for tool in ("Read", "Grep", "Glob", "Skill"):
            self.assertNotIn(tool, cmd)


class ResolvedRanges(unittest.TestCase):
    def test_only_lines_from_conflict_blocks(self):
        conflicted = "a\n<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> origin/main\nz\n"
        self.assertEqual(review.resolved_ranges(conflicted, "a\nours\ntheirs\nz\n"), [[2, 3]])
        self.assertEqual(review.resolved_ranges(conflicted, "a\ncombined\nz\n"), [[2, 2]])


if __name__ == "__main__":
    unittest.main()

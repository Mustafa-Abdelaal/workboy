"""branchcheck.py against real temporary repos, and the three branches through `workboy review`."""

import testenv  # noqa: F401  (first: keeps the tests out of the real data folder)

import os
import shutil
import tempfile
import unittest

import branchcheck
import review
import review_stages
from test_review import AZ_LINK, ReviewRepo, git, write

BODY = [f"line number {i}" for i in range(1, 11)]


class Repo(unittest.TestCase):
    """main, staging (cut from main) and feature/x (cut from main), in a clone of a bare remote."""

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="workboy-branches-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.remote, self.repo = os.path.join(self.tmp, "remote.git"), os.path.join(self.tmp, "repo")
        git("init", "-q", "--bare", "-b", "main", self.remote)
        git("init", "-q", "-b", "main", self.repo)
        self.g("config", "user.email", "t@example.com")
        self.g("config", "user.name", "t")
        self.g("remote", "add", "origin", self.remote)
        self.commit("init", **{"shared.txt": BODY, "calm.txt": BODY})
        self.g("push", "-q", "origin", "main")
        self.branch("staging", "main")
        self.branch("feature/x", "main")
        self.commit("feature work", **{"feat.txt": ["feature code"], "shared.txt": self.changed(2, "feature two")})

    def g(self, *a):
        return git(*a, cwd=self.repo)

    def changed(self, n, text, body=BODY):
        return [text if i == n else l for i, l in enumerate(body, 1)]

    def branch(self, name, start):
        self.g("checkout", "-q", "-b", name, start)

    def commit(self, message, **files):
        for name, lines in files.items():
            write(os.path.join(self.repo, name), "\n".join(lines) + "\n")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", message)

    def merge(self, other, **resolved):
        """Merge `other` into the current branch; `resolved` files are written over the result before committing."""
        import subprocess
        subprocess.run(["git", "-C", self.repo, "merge", "--no-ff", "--no-commit", other], capture_output=True)
        self.commit(f"Merge {other}", **resolved)

    def staging(self, **files):
        self.g("checkout", "-q", "staging")
        self.commit("staging work", **files)

    def check(self, target="staging", pivot=None, feature="feature/x"):
        for b in ("main", "staging", feature, pivot):
            if b:
                self.g("push", "-q", "-f", "origin", b)
        self.g("fetch", "-q", "origin")
        flags = branchcheck.check(self.repo, feature, "main", target, pivot, ["staging"])
        self.assertNotIn("error", [f["kind"] for f in flags], flags)
        return {f["kind"]: f for f in flags}, "\n".join(branchcheck.markdown(flags))

    def pivot(self, **resolved):
        self.branch("pivot/x", "feature/x")
        self.merge("staging", **resolved)


class Pivots(Repo):
    def test_clean_pivot(self):
        self.staging(**{"calm.txt": self.changed(5, "staging five")})
        self.pivot()
        flags, _ = self.check(pivot="pivot/x")
        self.assertEqual(flags, {})

    def test_missing_a_feature_commit(self):
        self.staging(**{"calm.txt": self.changed(5, "staging five")})
        self.pivot()
        self.g("checkout", "-q", "feature/x")
        self.commit("late fix", **{"late.txt": ["late"]})
        flags, text = self.check(pivot="pivot/x")
        self.assertIn("late fix", text)
        self.assertEqual(flags["pivot-missing"]["level"], "warn")

    def test_extra_commit(self):
        self.staging(**{"calm.txt": self.changed(5, "staging five")})
        self.pivot()
        self.commit("sneaked in", **{"extra.txt": ["extra"]})
        flags, text = self.check(pivot="pivot/x")
        self.assertIn("sneaked in", text)
        self.assertIn("lost when the pivot is thrown away", flags["pivot-only"]["text"])
        self.assertIn("`extra.txt`", text)

    def test_edit_hidden_in_a_merge(self):
        self.staging(**{"calm.txt": self.changed(5, "staging five")})
        self.pivot(**{"feat.txt": ["feature code", "slipped in during the merge"]})
        flags, _ = self.check(pivot="pivot/x")
        self.assertEqual(set(flags), {"pivot-differs"})
        self.assertIn("`feat.txt`", flags["pivot-differs"]["text"])
        self.assertIn("+1 -0", flags["pivot-differs"]["text"])

    def test_dropped_feature_line_in_a_conflicted_file(self):
        self.staging(**{"shared.txt": self.changed(2, "staging two")})
        self.pivot(**{"shared.txt": self.changed(2, "staging two")[:-1] + ["invented line"]})
        flags, text = self.check(pivot="pivot/x")
        self.assertIn("A pivot will be needed", self.check()[0]["target-conflict"]["text"])
        self.assertNotIn("pivot will be needed", flags["target-conflict"]["text"])
        self.assertIn("feature line 2: `feature two`", text)
        self.assertIn("pivot line 10: `invented line`", text)

    def test_pivot_already_merged_into_the_target(self):
        self.staging(**{"calm.txt": self.changed(5, "staging five")})
        self.pivot()
        self.g("checkout", "-q", "staging")
        self.g("merge", "-q", "--no-ff", "-m", "PR", "pivot/x")
        flags, _ = self.check(pivot="pivot/x")
        self.assertEqual(flags, {})


class Carried(Repo):
    def test_feature_that_merged_staging_in(self):
        self.staging(**{"calm.txt": self.changed(5, "staging five")})
        self.g("checkout", "-q", "feature/x")
        self.merge("staging")
        flags, text = self.check()
        self.assertIn("Someone merged `staging` into the feature branch", text)
        self.assertNotIn("from-dev", flags)

    def test_merged_dev_is_info_with_the_noise_guard_and_a_warning_without_it(self):
        self.staging(**{"calm.txt": self.changed(5, "staging five")})
        self.g("checkout", "-q", "feature/x")
        self.merge("staging")
        flags, _ = self.check()
        self.assertEqual(flags["merged-dev"]["level"], "info")
        self.assertIn("this is fine", flags["merged-dev"]["text"])
        raw = branchcheck.check(self.repo, "feature/x", "main", "main", None, ["staging"], noise_guard=False)
        self.assertEqual({f["kind"]: f["level"] for f in raw}["merged-dev"], "warn")
        raw = branchcheck.check(self.repo, "feature/x", "main", "staging", None, ["staging"], noise_guard=False)
        self.assertEqual({f["kind"]: f["level"] for f in raw}["merged-dev"], "info")   # staging is the PR's target

    def test_feature_merged_into_staging_the_normal_way(self):
        self.staging(**{"calm.txt": self.changed(5, "staging five")})
        self.g("merge", "-q", "--no-ff", "-m", "PR", "feature/x")
        flags, _ = self.check()
        self.assertEqual(flags, {})

    def test_feature_branched_from_staging(self):
        self.staging(**{"calm.txt": self.changed(5, "staging five")})
        self.branch("feature/y", "staging")
        self.commit("y work", **{"y.txt": ["y"]})
        flags, _ = self.check(feature="feature/y")
        self.assertIn("branched from `staging`", flags["from-dev"]["text"])

    def test_behind_main_and_target_main(self):
        self.g("checkout", "-q", "feature/x")
        os.makedirs(os.path.join(self.repo, "database", "migrations"))
        self.commit("migration", **{"database/migrations/1_add.php": ["<?php"]})
        self.g("checkout", "-q", "main")
        self.commit("main moves", **{"new.txt": ["new"]})
        flags, _ = self.check(target="main")
        self.assertEqual(flags["behind-main"]["level"], "info")
        self.assertIn("straight to production", flags["production"]["text"])
        self.assertEqual(flags["production"]["details"], ["database/migrations/1_add.php"])

    def test_missing_branch_and_a_check_that_cannot_run(self):
        flags = branchcheck.check(self.repo, "feature/x", "main", "gone", None, missing=[["target", "gone"]])
        self.assertIn("`gone` is not on origin", "\n".join(branchcheck.markdown(flags)))
        flags = branchcheck.check(self.repo, "feature/x", "main", "nowhere", None)
        self.assertIn("could not run", "\n".join(f["text"] for f in flags))


class ReviewBranches(ReviewRepo):
    """`workboy review` with the fake az: the PR is feature/x into main unless a test says otherwise."""

    def push_branch(self, name, start, files):
        self.g("checkout", "-q", "-B", name, start)
        for f, text in files.items():
            write(os.path.join(self.repo, f), text)
        self.g("add", "-A")
        self.g("commit", "-q", "-m", f"{name} work")
        self.g("push", "-q", "origin", name)
        self.g("checkout", "-q", "main")

    def test_the_target_is_merged_and_is_the_diff_base(self):
        self.push_branch("staging", "main", {"staging.txt": "staging only\n"})
        self.advance_main()
        rc, out = self.start("--target", "staging")
        self.assertEqual(rc, 0, out)
        s = self.setup()
        wt = s["worktree"]["path"]
        self.assertFalse(os.path.isfile(os.path.join(wt, "other.txt")))   # main is not merged when the PR has a target
        self.assertTrue(os.path.isfile(os.path.join(wt, "staging.txt")))
        self.assertEqual(s["shas"]["base"], self.g("rev-parse", "origin/staging"))
        self.assertEqual(s["shas"]["main"], self.g("rev-parse", "origin/main"))
        self.assertEqual(s["shas"]["target"], self.g("rev-parse", "origin/staging"))
        self.assertEqual([f["path"] for f in s["changed_files"]], ["feat.txt"])
        self.assertIn("1 commit(s) behind `main`", out)
        with open(os.path.join(review.review_dir("777"), "SETUP.md")) as f:
            self.assertIn("## Branch checks", f.read())

    def test_missing_main_stops(self):
        rc, out = self.start("--main", "nope")
        self.assertNotEqual(rc, 0)
        self.assertIn("origin has no main branch nope", out)

    def test_missing_target_is_a_flag(self):
        rc, out = self.start("--target", "release/none")
        self.assertEqual(rc, 0, out)
        self.assertIn("`release/none` is not on origin", out)

    def test_pivot_given_as_the_feature_warns(self):
        self.push_branch("staging", "main", {"staging.txt": "staging only\n"})
        self.g("checkout", "-q", "-b", "pivot/x", "feature/x")
        self.g("merge", "-q", "--no-ff", "-m", "pivot", "staging")
        self.g("push", "-q", "origin", "pivot/x")
        self.g("checkout", "-q", "main")
        rc, out = self.wb("review", "start", "pivot/x", AZ_LINK, "--repo", self.repo, "--target", "staging")
        self.assertIn("looks like a pivot", out)
        self.assertIn("likely feature branch is `feature/x`", out)
        self.assertNotIn("**Check this:** `pivot/x` looks like a pivot", out)   # an info line now
        flags = {f["kind"]: f for f in self.setup()["branch_checks"]["flags"]}
        self.assertEqual(flags["looks-like-pivot"]["level"], "info")

    def test_run_fetches_and_refreshes_and_keeps_the_spec(self):
        rc, out = self.start("--spec", "the owner's words " + "x" * 9000)
        self.assertEqual(rc, 0, out)
        old = self.setup()["shas"]["head"]
        self.push_branch("feature/x", "feature/x", {"more.txt": "pushed later\n"})
        rc, out = self.wb("review", "run", "777", "--repo", self.repo)
        self.assertEqual(rc, 0, out)
        self.assertIn("moved since the setup", out)
        s = self.setup()
        self.assertNotEqual(s["shas"]["head"], old)
        self.assertTrue(os.path.isfile(os.path.join(s["worktree"]["path"], "more.txt")))
        self.assertIn("the owner's words", s["spec"]["text"])
        self.assertEqual(review.saved_spec("777")["text"], s["spec"]["text"])
        self.assertIn("x" * 9000, review_stages.spec_block(s))
        rc, out = self.wb("review", "run", "777", "--repo", self.repo)
        self.assertNotIn("moved since", out)


class Prompts(unittest.TestCase):
    SETUP = {"key": "5", "pr": {"id": 1}, "work_items": [], "spec": None}

    def test_long_spec_is_cut_and_says_so(self):
        setup = dict(self.SETUP, spec={"text": "s" * (review_stages.SPEC_CHARS + 5)})
        block = review_stages.spec_block(setup)
        self.assertIn("The spec is cut here", block)
        self.assertIn(os.path.join(review.review_dir("5"), "spec.md"), block)

    def test_agreement_and_production_words(self):
        self.assertIn("agree with each other", review_stages.agreement_block(self.SETUP))
        self.assertIn("owner's spec", review_stages.agreement_block(dict(self.SETUP, spec={"text": "s"})))
        setup = dict(self.SETUP, branches={"feature": "f", "main": "main", "target": "main", "pivot": None})
        self.assertIn("straight to production", review_stages.spec_block(setup))
        for name in ("reviewer", "deep-check"):
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "prompts", "review", f"{name}.md")) as f:
                self.assertIn("{{agreement}}", f.read())

    def test_docs_and_tests_reach_a_reviewer(self):
        files = [{"path": p, "status": "M", "added": 1, "deleted": 0, "kind": "other"}
                 for p in ("app/A.php", "docs/spec.md", "tests/ATest.php")]
        slices = review_stages.bound_slices([{"name": "a", "files": ["app/A.php"]}], files)
        self.assertEqual(sorted(p for s in slices for p in s["files"]), sorted(f["path"] for f in files))


if __name__ == "__main__":
    unittest.main()

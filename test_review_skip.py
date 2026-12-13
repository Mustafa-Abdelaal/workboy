"""Branch settings (development_branch, staging_branch, main_branch lists) in `workboy review`, and `review start` and
`review resume` skipping the agents when no new authored work was pushed since the last finished review pass."""

import testenv  # noqa: F401  (first: keeps the tests out of the real data folder)

import json
import os
import unittest
from unittest import mock

import branchcheck
import review
import repoconfig
import review_stages
from test_review import ReviewRepo, git, write

TOML = 'profile = "scratch"\n'


class Settings(ReviewRepo):
    def push_branch(self, name, start="main"):
        self.g("checkout", "-q", "-b", name, start)
        write(os.path.join(self.repo, f"{name}.txt"), "x\n")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", f"work on {name}")
        self.g("push", "-q", "origin", name)
        self.g("checkout", "-q", "main")

    def settings(self, text):
        write(os.path.join(self.repo, ".workboy.toml"), TOML + text)

    def branches(self, *extra):
        rc, out = self.start("--setup-only", *extra)
        return rc, out, (self.setup().get("branches") if rc == 0 else None)

    def test_develop_is_recognised_with_no_setting(self):
        self.push_branch("develop")
        rc, out, b = self.branches()
        self.assertEqual(rc, 0, out)
        self.assertEqual(b["dev"], ["develop"])

    def test_no_setting_keeps_the_old_names(self):
        self.push_branch("staging")
        rc, out, b = self.branches()
        self.assertEqual((rc, b["dev"]), (0, ["staging"]))

    def test_development_branch_setting_replaces_the_defaults(self):
        self.push_branch("develop")
        self.push_branch("dev")
        self.settings('development_branch = "dev"\n')
        rc, out, b = self.branches()
        self.assertEqual((rc, b["dev"]), (0, ["dev"]))

    def test_list_values_and_staging_setting(self):
        for n in ("integration", "qa", "staging"):
            self.push_branch(n)
        self.settings('development_branch = ["nothing", "integration"]\nstaging_branch = ["qa"]\n')
        rc, out, b = self.branches()
        self.assertEqual((rc, b["dev"]), (0, ["integration", "qa"]))   # `staging` is not named, so it is not a dev branch

    def test_main_setting_picks_master_when_origin_has_both(self):
        self.g("push", "-q", "origin", "main:master")
        self.settings('main_branch = "master"\n')
        rc, out, b = self.branches()
        self.assertEqual((rc, b["main"]), (0, "master"))

    def test_main_setting_list_takes_the_first_that_exists(self):
        self.g("push", "-q", "origin", "main:master")
        self.settings('main_branch = ["trunk", "master", "main"]\n')
        rc, out, b = self.branches()
        self.assertEqual((rc, b["main"]), (0, "master"))

    def test_main_defaults_to_main_when_origin_has_both(self):
        self.g("push", "-q", "origin", "main:master")
        rc, out, b = self.branches()
        self.assertEqual((rc, b["main"]), (0, "main"))

    def test_bad_value_gives_a_clear_error(self):
        for bad in ('development_branch = 5\n', 'staging_branch = []\n', 'main_branch = ["a", 2]\n',
                    'development_branch = "two words"\n'):
            self.settings(bad)
            rc, out = self.start("--setup-only")
            self.assertNotEqual(rc, 0, bad)
            key = bad.split(" =")[0]
            self.assertIn(f"{key} must be a branch name or a list of branch names", out)

    def test_default_branch_unit(self):
        heads = {"master", "main"}
        self.assertEqual(branchcheck.default_branch(self.repo, heads), "main")
        self.assertEqual(branchcheck.default_branch(self.repo, heads, ["master"]), "master")
        self.assertEqual(branchcheck.default_branch(self.repo, heads, ["nope", "other"]), "nope")
        self.assertEqual(branchcheck.dev_branches({"develop", "stg", "main"}, "main"), ["develop", "stg"])
        self.assertEqual(branchcheck.dev_branches({"develop", "stg"}, "develop"), ["stg"])


class RepoconfigKeys(unittest.TestCase):
    def test_keys_and_defaults(self):
        cfg = repoconfig.empty()
        self.assertEqual((cfg["main_branch"], cfg["development_branch"], cfg["staging_branch"]), (None, None, None))
        self.assertIn("development_branch", repoconfig.KEYS)
        self.assertIn("staging_branch", repoconfig.KEYS)
        errs = []
        self.assertEqual(repoconfig._branch_names({"k": "a"}, "k", errs), ["a"])
        self.assertEqual(repoconfig._branch_names({"k": ["a", "b"]}, "k", errs), ["a", "b"])
        self.assertIsNone(repoconfig._branch_names({}, "k", errs))
        self.assertEqual(errs, [])
        self.assertIsNone(repoconfig._branch_names({"k": ""}, "k", errs))
        self.assertEqual(len(errs), 1)


class Skip(ReviewRepo):
    """A review that finished one agent pass at the feature branch as it stands, then pushes of different kinds."""

    def setUp(self):
        super().setUp()
        self.agents = mock.patch("review_stages.run_stages", return_value=0)
        self.run_stages = self.agents.start()
        self.addCleanup(self.agents.stop)
        self.tty = mock.patch.object(review, "_stdin_tty", return_value=False)
        self.tty.start()
        self.addCleanup(self.tty.stop)
        rc, out = self.start("--setup-only")
        self.assertEqual(rc, 0, out)
        self.finish_pass()

    def finish_pass(self, **extra):
        """What a finished agent pass leaves in setup.json."""
        s = self.setup()
        s["pass"] = {"head": s["shas"]["head"], "base": s["shas"]["base"], "finished": True}
        s["reviewed_through"] = s["shas"]["feature"]
        s["review"] = {"file": "REVIEW-2026-12-01.md", "findings": 0, "date": "2026-12-01", "failures": [], "unread": []}
        s["status"] = "reviewed"
        s.update(extra)
        with open(review.setup_path("777"), "w") as f:
            json.dump(s, f)

    def resume(self, *extra):
        return self.wb("review", "resume", "777", "--repo", self.repo, *extra)

    def agents_ran(self):
        return self.run_stages.called

    def merge_into_feature(self, other):
        self.g("checkout", "-q", "feature/x")
        self.g("merge", "-q", "--no-ff", "-m", f"Merge {other}", f"origin/{other}")
        self.g("push", "-q", "origin", "feature/x")
        self.g("checkout", "-q", "main")

    def feature_commit(self, name="more.txt"):
        self.g("checkout", "-q", "feature/x")
        write(os.path.join(self.repo, name), "new\n")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "more feature work")
        self.g("push", "-q", "origin", "feature/x")
        self.g("checkout", "-q", "main")

    def dev_branch(self, name="development"):
        self.g("checkout", "-q", "-b", name, "main")
        write(os.path.join(self.repo, "dev.txt"), "dev work\n")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "dev work")
        self.g("push", "-q", "origin", name)
        self.g("checkout", "-q", "main")

    def test_main_merged_in_skips(self):
        self.advance_main()
        self.merge_into_feature("main")
        rc, out = self.resume()
        self.assertEqual(rc, 0, out)
        self.assertFalse(self.agents_ran())
        self.assertIn("Nothing new to review: the last real commit", out)
        self.assertIn("'feature'", out)
        self.assertIn("was reviewed on 2026-12-01", out)
        self.assertIn("1 merge commit (main) came after it", out)
        self.assertIn("comment threads", out)
        self.assertIn("--force", out)

    def test_development_merged_in_skips(self):
        self.dev_branch("development")
        self.merge_into_feature("development")
        rc, out = self.resume()
        self.assertEqual(rc, 0, out)
        self.assertFalse(self.agents_ran())
        self.assertIn("1 merge commit (development) came after it", out)

    def test_develop_merged_in_skips(self):
        self.dev_branch("develop")
        self.merge_into_feature("develop")
        rc, out = self.resume()
        self.assertFalse(self.agents_ran(), out)

    def test_new_real_commit_reviews(self):
        self.feature_commit()
        rc, out = self.resume()
        self.assertEqual(rc, 0, out)
        self.assertTrue(self.agents_ran())
        self.assertNotIn("Nothing new", out)

    def test_unfinished_pass_reviews(self):
        s = self.setup()
        s["pass"]["finished"] = False
        with open(review.setup_path("777"), "w") as f:
            json.dump(s, f)
        rc, out = self.resume()
        self.assertTrue(self.agents_ran(), out)
        self.assertNotIn("Nothing new", out)

    def test_force_reviews(self):
        rc, out = self.resume("--force")
        self.assertEqual(rc, 0, out)
        self.assertTrue(self.agents_ran())
        self.assertNotIn("Nothing new", out)

    def test_start_on_an_existing_review_skips_and_force_reviews(self):
        rc, out = self.start()
        self.assertFalse(self.agents_ran(), out)
        self.assertIn("Nothing new to review", out)
        rc, out = self.start("--force")
        self.assertTrue(self.agents_ran(), out)

    def test_not_a_terminal_prints_and_exits_zero(self):
        with mock.patch("builtins.input", side_effect=AssertionError("must not ask")):
            rc, out = self.resume()
        self.assertEqual(rc, 0)
        self.assertFalse(self.agents_ran())
        self.assertIn("Add --force", out)

    def test_terminal_answer_no(self):
        with mock.patch.object(review, "_stdin_tty", return_value=True), mock.patch("builtins.input", side_effect=["n"]) as ask:
            rc, out = self.resume()
        self.assertEqual(rc, 0, out)
        self.assertFalse(self.agents_ran())
        self.assertEqual(ask.call_count, 1)
        self.assertIn("Review again anyway? [y/N]", ask.call_args[0][0])

    def test_terminal_empty_answer_is_no(self):
        with mock.patch.object(review, "_stdin_tty", return_value=True), mock.patch("builtins.input", side_effect=[""]):
            self.resume()
        self.assertFalse(self.agents_ran())

    def test_terminal_answer_yes_with_a_focus(self):
        with mock.patch.object(review, "_stdin_tty", return_value=True), \
                mock.patch("builtins.input", side_effect=["y", "the rounding in totals"]) as ask:
            rc, out = self.resume()
        self.assertEqual(rc, 0, out)
        self.assertTrue(self.agents_ran())
        self.assertIn("Anything specific you want checked? (Enter to skip)", ask.call_args[0][0])
        self.assertEqual(self.setup()["focus"], "the rounding in totals")

    def test_terminal_answer_yes_without_a_focus(self):
        with mock.patch.object(review, "_stdin_tty", return_value=True), mock.patch("builtins.input", side_effect=["y", ""]):
            self.resume()
        self.assertTrue(self.agents_ran())
        self.assertIsNone(self.setup()["focus"])

    def test_changed_spec_reviews_but_same_spec_does_not(self):
        rc, out = self.resume("--spec", "check the rounding")
        self.assertTrue(self.agents_ran(), out)
        self.run_stages.reset_mock()
        self.finish_pass()
        rc, out = self.resume("--spec", "check the rounding")
        self.assertFalse(self.agents_ran(), out)
        self.assertIn("Nothing new", out)

    def test_focus_option_reviews_and_is_kept(self):
        rc, out = self.resume("--focus", "the migration")
        self.assertTrue(self.agents_ran(), out)
        self.assertEqual(self.setup()["focus"], "the migration")
        self.run_stages.reset_mock()
        self.finish_pass()
        self.resume("--force")   # no --focus: the saved one stays
        self.assertEqual(self.setup()["focus"], "the migration")

    def test_focus_reaches_the_reviewer_prompts(self):
        s = self.setup()
        s["focus"] = "the rounding in totals"
        self.assertIn("The owner also asked you to check: the rounding in totals", review_stages.spec_block(s))
        s["focus"] = None
        self.assertNotIn("also asked", review_stages.spec_block(s))

    def test_old_setup_without_reviewed_through_works(self):
        s = self.setup()
        del s["reviewed_through"]
        with open(review.setup_path("777"), "w") as f:
            json.dump(s, f)
        rc, out = self.resume()
        self.assertFalse(self.agents_ran(), out)
        self.assertIn("Nothing new to review", out)

    def test_branch_checks_and_pivot_flags_still_made_on_a_skip(self):
        self.advance_main()   # main moved on: the feature is behind
        self.push_pivot()
        s = self.setup()
        s["branch_checks"] = None
        with open(review.setup_path("777"), "w") as f:
            json.dump(s, f)
        write(os.path.join(review.review_dir("777"), "REVIEW-2026-12-01.md"),
              "# Review\n\n## Branch checks\n\nOld.\n\n## Summary\n\nbody\n")
        rc, out = self.resume("--pivot", "pivot/feature-x")
        self.assertEqual(rc, 0, out)
        self.assertFalse(self.agents_ran())
        kinds = {f["kind"] for f in self.setup()["branch_checks"]["flags"]}
        self.assertIn("behind-main", kinds)
        self.assertIn("pivot-missing", kinds)   # the pivot lacks the feature's work
        self.assertIn("is missing 1 commit(s)", out)  # printed
        with open(os.path.join(review.review_dir("777"), "SETUP.md")) as f:
            self.assertIn("behind", f.read())
        with open(os.path.join(review.review_dir("777"), "REVIEW-2026-12-01.md")) as f:
            text = f.read()
        self.assertIn("behind", text)
        self.assertNotIn("Old.", text)
        self.assertIn("## Summary\n\nbody", text)

    def push_pivot(self):
        self.g("checkout", "-q", "-b", "pivot/feature-x", "main")
        write(os.path.join(self.repo, "pivot.txt"), "p\n")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "pivot only")
        self.g("push", "-q", "origin", "pivot/feature-x")
        self.g("checkout", "-q", "main")

    def test_real_tip_unit(self):
        self.advance_main()
        self.merge_into_feature("main")
        git("fetch", "-q", "origin", cwd=self.repo)
        tip = branchcheck.real_tip(self.repo, "origin/feature/x", "main")
        self.assertEqual(git("log", "-1", "--format=%s", tip, cwd=self.repo).strip(), "feature")
        n, names = branchcheck.merges_after(self.repo, tip, "origin/feature/x", "main")
        self.assertEqual((n, names), (1, ["main"]))
        self.assertIsNone(branchcheck.real_tip(self.repo, "origin/main", "main"))   # nothing of its own
        self.assertIsNone(branchcheck.real_tip(self.repo, "nonexistent", "main"))


if __name__ == "__main__":
    unittest.main()

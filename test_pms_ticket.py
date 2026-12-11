"""pipelines/pms-ticket.toml: it loads and validates, and the variables `workboy queue` gives a run fill every {...}
placeholder in its stages and prompts. No model, no Docker, no PMS database."""

import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import engine  # noqa: E402
import workboy  # noqa: E402
import workqueue as wq  # noqa: E402

PIPE = os.path.join(HERE, "pipelines", "pms-ticket.toml")
SKILLS = ("feature-development", "test-writing", "rx-code-review")
# What engine.expand fills in for every run, plus the extras it passes when rendering an agent's prompt
BUILTIN = {"run", "worktree", "slug", "spec", "reports", "decisions", "base", "head", "diff_range",
           "report", "stage", "visit", "answers"}
HISTORY_RE = re.compile(r"^(latest|before|after):[A-Za-z0-9_-]+$")   # a stage's report or head, also engine.expand


def write(path, text):
    with open(path, "w") as f:
        f.write(text)


class PmsTicketPipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="workboy-pms-ticket-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.repo = os.path.join(self.tmp, "pms")
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(self.home)
        for name in SKILLS:
            d = os.path.join(self.repo, ".claude", "skills", name)
            os.makedirs(d)
            write(os.path.join(d, "SKILL.md"), "s")

    def load(self, sets=None):
        with mock.patch.dict(os.environ, {"HOME": self.home}):
            return engine.load_pipeline(PIPE, sets, self.repo)

    def test_loads_and_validates(self):
        pipe = self.load()
        self.assertEqual(pipe["name"], "pms-ticket")
        self.assertEqual([s["id"] for s in pipe["stages"]],
                         ["implement", "checks", "fix-checks", "review-sweep", "review-map", "review", "fix-review",
                          "checks-2", "fix-checks-2", "publish"])
        self.assertTrue(pipe["cleanup"])
        self.assertTrue(pipe["slim_start"])
        by = {s["id"]: s for s in pipe["stages"]}
        self.assertEqual(by["publish"].get("mode", "push"), "push")   # PMS work goes through a pull request
        for sid in ("checks", "checks-2"):
            self.assertTrue(by[sid]["tests"] and by[sid]["host"])
            self.assertNotIn("{suite_dir}", by[sid]["cmd"])
        # the money/auth escalation the file's header documents
        pipe = self.load(["implement.category=money-logic", "fix-checks.model=opus", "fix-review.model=opus"])
        self.assertEqual({s["id"]: s for s in pipe["stages"]}["implement"]["category"], "money-logic")

    def test_missing_skill_is_reported(self):
        shutil.rmtree(os.path.join(self.repo, ".claude", "skills", "rx-code-review"))
        with self.assertRaises(workboy.WorkboyError) as cm:
            self.load()
        self.assertIn("rx-code-review", str(cm.exception))

    def test_queue_variables_fill_every_placeholder(self):
        pipe = self.load()
        tdir = os.path.join(self.tmp, "map", "tickets")
        os.makedirs(tdir)
        tpath = os.path.join(tdir, "01-widget.md")
        text = "---\nstatus: open\nmode: afk\ncategory: pattern-feature\nassignee:\nblocked-by: []\n---\n# W\n"
        write(tpath, text)
        given = wq.run_vars(self.repo, os.path.dirname(tdir), wq.Ticket(tpath, text))
        # the pms profile derives nothing for a ticket run and must not demand a test ledger
        spec = os.path.join(self.tmp, "spec")
        os.makedirs(spec)
        shutil.copy(tpath, spec)
        derived = engine.derive_vars(workboy.load_profile("pms"), spec, given)
        self.assertEqual(engine.category_problems(pipe, derived), [])
        known = BUILTIN | set(derived)
        texts = []
        for s in pipe["stages"]:
            texts += [s.get("cmd") or "", s.get("category") or ""] + list(s.get("context") or [])
            if s.get("prompt"):
                with open(s["prompt"]) as f:
                    texts.append(f.read())
        missing = set()
        for t in texts:
            for name in re.findall(r"\{([^{}\s]+)\}", t):
                if name not in known and not HISTORY_RE.match(name):
                    missing.add(name)
        self.assertEqual(missing, set())


class ChecksFileList(unittest.TestCase):
    """The checks stages hand `{run}/bin/checks` the test files the run added or changed, from a `git diff` in the
    pipeline's cmd. Real git in a temp repo: new and changed *Test.php files are picked, tests/e2e is left out, and an
    empty list makes the checks refuse rather than run nothing (or everything)."""

    def setUp(self):
        import subprocess
        import tomllib
        self.tmp = tempfile.mkdtemp(prefix="workboy-pms-checks-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        with open(PIPE, "rb") as f:
            stages = {s["id"]: s for s in tomllib.load(f)["stage"]}
        cmds = {stages[i]["cmd"] for i in ("checks", "checks-2")}
        self.assertEqual(len(cmds), 1, "checks and checks-2 should pick the same files")
        m = re.search(r"\$\((git diff [^)]*)\)", cmds.pop())
        self.assertIsNotNone(m)
        self.diff = m.group(1)
        self.run_ = lambda *a: subprocess.run(a, cwd=self.tmp, text=True, capture_output=True, check=True).stdout

        def git(*a):
            return self.run_("git", "-c", "user.email=t@example.com", "-c", "user.name=t", *a)
        self.git = git
        git("init", "-q", "-b", "main")
        for path in ("tests/Unit/OldTest.php", "tests/Unit/GoneTest.php", "tests/e2e/FlowTest.php", "app/Foo.php"):
            os.makedirs(os.path.join(self.tmp, os.path.dirname(path)), exist_ok=True)
            write(os.path.join(self.tmp, path), "<?php\n")
        git("add", "-A")
        git("commit", "-q", "-m", "base")
        self.base = git("rev-parse", "HEAD").strip()

    def files(self, base):
        return self.run_("sh", "-c", self.diff.replace("{base}", base)).split()

    def test_new_and_changed_tests_picked_e2e_and_deleted_left_out(self):
        import tooling
        self.assertEqual(self.files(self.base), [])
        self.assertIsNotNone(tooling.test_args_problem(self.files(self.base)))   # nothing changed: checks refuse
        os.makedirs(os.path.join(self.tmp, "tests", "Feature"))
        for path, text in (("tests/Unit/OldTest.php", "<?php // changed\n"), ("tests/Feature/NewTest.php", "<?php\n"),
                           ("tests/e2e/FlowTest.php", "<?php // changed\n"), ("tests/e2e/NewE2eTest.php", "<?php\n"),
                           ("tests/Unit/helper.php", "<?php\n"), ("app/Foo.php", "<?php // changed\n")):
            write(os.path.join(self.tmp, path), text)
        os.remove(os.path.join(self.tmp, "tests", "Unit", "GoneTest.php"))
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "run")
        picked = self.files(self.base)
        self.assertEqual(sorted(picked), ["tests/Feature/NewTest.php", "tests/Unit/OldTest.php"])
        self.assertIsNone(tooling.test_args_problem(picked))
        self.assertEqual(self.files("HEAD"), [])                       # a run that touched no test file
        self.assertIn("refusing to run", tooling.test_args_problem(self.files("HEAD")))


if __name__ == "__main__":
    unittest.main()

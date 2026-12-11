"""Where a repo's settings live: <data dir>/repos/<name>.toml first, the repo's own .workboy.toml second.
Real throwaway git repos; the data folder is the suite's temp folder (testenv)."""

import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import repoconfig  # noqa: E402
import workboy  # noqa: E402
import workqueue  # noqa: E402
from test_engine import git  # noqa: E402


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


class Where(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="workboy-rc-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.name = "rc-" + os.path.basename(self.tmp).split("-")[-1].lower()   # unique: the data dir is shared
        self.repo = os.path.join(self.tmp, self.name)
        os.makedirs(self.repo)
        git("init", "-q", "-b", "main", cwd=self.repo)
        git("config", "user.email", "t@example.com", cwd=self.repo)
        git("config", "user.name", "t", cwd=self.repo)
        write(os.path.join(self.repo, "README"), "x\n")
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", "init", cwd=self.repo)
        self.data_file = os.path.join(testenv.DATA_DIR, "repos", self.name + ".toml")
        self.addCleanup(lambda: os.path.exists(self.data_file) and os.remove(self.data_file))
        self.repo_file = os.path.join(self.repo, ".workboy.toml")

    def load(self, d=None):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            cfg = repoconfig.load(d or self.repo)
        return cfg, err.getvalue()

    def test_data_folder_file_only(self):
        write(self.data_file, 'profile = "scripts"\npipeline = "~/p.toml"\n')
        cfg, err = self.load()
        self.assertEqual((cfg["path"], cfg["profile"], cfg["pipeline"]),
                         (self.data_file, "scripts", os.path.expanduser("~/p.toml")))
        self.assertEqual(err, "")
        self.assertEqual(repoconfig.where(self.repo), self.data_file)

    def test_repo_file_only(self):
        write(self.repo_file, 'profile = "scratch"\n')
        cfg, err = self.load()
        self.assertEqual((cfg["path"], cfg["profile"]), (self.repo_file, "scratch"))
        self.assertEqual(err, "")

    def test_both_warns_once_and_data_wins(self):
        write(self.data_file, 'profile = "scripts"\n')
        write(self.repo_file, 'profile = "scratch"\n')
        cfg, err = self.load()
        self.assertEqual((cfg["path"], cfg["profile"]), (self.data_file, "scripts"))
        self.assertIn(self.data_file, err)
        self.assertIn(self.repo_file, err)
        _, again = self.load()
        self.assertEqual(again, "")   # one warning per process, not one per lookup

    def test_neither(self):
        cfg, _ = self.load()
        self.assertIsNone(cfg)
        self.assertIsNone(repoconfig.where(self.repo))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            workboy.cmd_config_where(type("A", (), {"repo": self.repo})(), None)
        self.assertIn("none", out.getvalue())
        self.assertIn(self.data_file, out.getvalue())
        with self.assertRaises(workqueue.QueueError) as cm:
            workqueue.run_queue(self.repo, "map", dry=True, say=lambda *a: None)
        self.assertIn(self.data_file, str(cm.exception))
        self.assertIn(self.repo_file, str(cm.exception))

    def test_worktree_resolves_to_main_checkout_name(self):
        wt = os.path.join(self.tmp, "some-other-folder")
        git("worktree", "add", "-q", "-b", "run/x", wt, cwd=self.repo)
        write(self.data_file, 'profile = "scripts"\n')
        self.assertEqual(repoconfig.data_path(wt), self.data_file)
        cfg, _ = self.load(wt)
        self.assertEqual(cfg["path"], self.data_file)
        self.assertEqual(workboy.pick_profile(None, wt), "scripts")

    def test_errors_name_the_data_file(self):
        write(self.data_file, 'bogus = 1\n')
        with self.assertRaises(repoconfig.ConfigError) as cm:
            self.load()
        self.assertIn(self.data_file, str(cm.exception))
        write(self.data_file, 'this is = = bad')
        with self.assertRaises(repoconfig.ConfigError) as cm:
            self.load()
        self.assertIn(self.data_file, str(cm.exception))

    def test_config_where_prints_the_file(self):
        write(self.data_file, 'profile = "scripts"\n')
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = workboy.main(["config", "where", "--repo", self.repo])
        self.assertEqual((rc, out.getvalue().strip()), (0, self.data_file))


if __name__ == "__main__":
    unittest.main()

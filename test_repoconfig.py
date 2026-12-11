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
        self.mine = f'repo = "{self.repo}"\n'   # a data-folder file says which repo it is for
        repoconfig._WARNED.clear()

    def load(self, d=None):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            cfg = repoconfig.load(d or self.repo)
        return cfg, err.getvalue()

    def test_data_folder_file_only(self):
        write(self.data_file, self.mine + 'profile = "scripts"\npipeline = "~/p.toml"\n')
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
        write(self.data_file, self.mine + 'profile = "scripts"\n')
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
        write(self.data_file, self.mine + 'profile = "scripts"\n')
        self.assertEqual(repoconfig.data_path(wt), self.data_file)
        cfg, _ = self.load(wt)
        self.assertEqual(cfg["path"], self.data_file)
        self.assertEqual(workboy.pick_profile(None, wt), "scripts")

    def test_errors_name_the_data_file(self):
        write(self.data_file, self.mine + 'bogus = 1\n')
        with self.assertRaises(repoconfig.ConfigError) as cm:
            self.load()
        self.assertIn(self.data_file, str(cm.exception))
        write(self.data_file, 'this is = = bad')
        with self.assertRaises(repoconfig.ConfigError) as cm:
            self.load()
        self.assertIn(self.data_file, str(cm.exception))

    def test_config_where_prints_the_file(self):
        write(self.data_file, self.mine + 'profile = "scripts"\n')
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = workboy.main(["config", "where", "--repo", self.repo])
        self.assertEqual((rc, out.getvalue().strip()), (0, self.data_file))

    # the data-folder file's `repo` key: two repos whose folders share a name must not share settings

    def where_out(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            workboy.cmd_config_where(type("A", (), {"repo": self.repo})(), None)
        return out.getvalue()

    def test_repo_key_mismatch_ignores_the_data_file(self):
        other = os.path.join(self.tmp, "elsewhere", self.name)
        write(self.data_file, f'repo = "{other}"\nprofile = "scripts"\n')
        write(self.repo_file, 'profile = "scratch"\n')
        cfg, err = self.load()
        self.assertEqual((cfg["path"], cfg["profile"]), (self.repo_file, "scratch"))
        for part in (self.data_file, other, self.repo):
            self.assertIn(part, err)
        self.assertEqual(err.count("warning"), 1)
        _, again = self.load()
        self.assertEqual(again, "")
        out = self.where_out()
        self.assertEqual(out.split("\n")[0], self.repo_file)
        self.assertIn("ignored:", out)
        self.assertIn(other, out)

    def test_repo_key_missing_ignores_the_data_file(self):
        write(self.data_file, 'profile = "scripts"\n')
        cfg, err = self.load()
        self.assertIsNone(cfg)
        self.assertIn(self.data_file, err)
        self.assertIn("no `repo` key", err)
        self.assertIn(self.repo, err)
        out = self.where_out()
        self.assertTrue(out.startswith("none"))
        self.assertIn("ignored:", out)

    def test_repo_key_with_tilde(self):
        home = os.path.expanduser("~")
        if os.path.commonpath([home, os.path.realpath(self.repo)]) != home:
            fake = tempfile.mkdtemp(prefix="workboy-home-")
            self.addCleanup(shutil.rmtree, fake, True)
            os.symlink(self.tmp, os.path.join(fake, "t"))
            old = os.environ.get("HOME")
            os.environ["HOME"] = fake
            self.addCleanup(lambda: os.environ.__setitem__("HOME", old) if old is not None else os.environ.pop("HOME"))
            tilde = f"~/t/{self.name}"
        else:
            tilde = "~/" + os.path.relpath(os.path.realpath(self.repo), home)
        write(self.data_file, f'repo = "{tilde}"\nprofile = "scripts"\n')
        cfg, err = self.load()
        self.assertEqual((cfg["path"], cfg["profile"]), (self.data_file, "scripts"))
        self.assertEqual(err, "")

    def test_repo_key_from_a_worktree_of_the_matching_repo(self):
        wt = os.path.join(self.tmp, "wt-" + self.name)
        git("worktree", "add", "-q", "-b", "run/y", wt, cwd=self.repo)
        write(self.data_file, self.mine + 'profile = "scripts"\n')
        cfg, err = self.load(wt)
        self.assertEqual((cfg["path"], err), (self.data_file, ""))

    def test_repo_key_is_validated(self):
        write(self.data_file, 'repo = 3\n')
        with self.assertRaises(repoconfig.ConfigError) as cm:
            self.load()
        self.assertIn("repo must be", str(cm.exception))
        os.remove(self.data_file)
        write(self.repo_file, f'repo = "{self.repo}"\n')
        with self.assertRaises(repoconfig.ConfigError) as cm:
            self.load()
        self.assertIn("not in .workboy.toml", str(cm.exception))


if __name__ == "__main__":
    unittest.main()

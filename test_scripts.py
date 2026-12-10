"""Repo config (.workboy.toml), the scripts profile and publish mode "land". Real throwaway git repos, no network."""

import contextlib
import io
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import engine  # noqa: E402
import landing  # noqa: E402
import repoconfig  # noqa: E402
import tooling  # noqa: E402
import workboy  # noqa: E402
from test_engine import EngineCase, git, read  # noqa: E402

SCRIPTS = workboy.load_profile("scripts")


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="workboy-scripts-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.env_backup = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(self.env_backup)))

    def init_repo(self, name="repo", toml=None):
        repo = os.path.join(self.tmp, name)
        os.makedirs(repo)
        git("init", "-q", "-b", "main", cwd=repo)
        git("config", "user.email", "t@example.com", cwd=repo)
        git("config", "user.name", "t", cwd=repo)
        write(os.path.join(repo, "README"), "hello\n")
        if toml is not None:
            write(os.path.join(repo, ".workboy.toml"), toml)
        git("add", "-A", cwd=repo)
        git("commit", "-q", "-m", "init", cwd=repo)
        return repo


class ConfigParsing(Tmp):
    def test_no_file_is_none(self):
        self.assertIsNone(repoconfig.load(self.tmp))

    def test_all_keys_and_defaults(self):
        write(os.path.join(self.tmp, ".workboy.toml"), textwrap.dedent('''
            profile = "scripts"
            pipeline = "pipes/x.toml"
            allow = ["Bash(cargo check*)"]
            commit_trailers = ["Co-Authored-By: A <a@b.c>"]
            land_push = false
            [tools]
            check = "scripts/check"
            [env]
            CARGO_HOME = "~/.cargo"
            PATH = "~/bin:/usr/bin"
        '''))
        c = repoconfig.load(self.tmp)
        self.assertEqual(c["profile"], "scripts")
        self.assertEqual(c["pipeline"], os.path.join(self.tmp, "pipes/x.toml"))
        self.assertEqual(c["tools"], {"check": "scripts/check"})
        self.assertEqual(c["env"]["CARGO_HOME"], os.path.expanduser("~/.cargo"))
        self.assertEqual(c["env"]["PATH"], os.path.expanduser("~/bin") + ":/usr/bin")
        self.assertEqual(c["allow"], ["Bash(cargo check*)"])
        self.assertEqual(c["test_lock_tools"], ["test", "check"])
        self.assertIs(c["land_push"], False)

    def test_defaults_when_keys_missing(self):
        write(os.path.join(self.tmp, ".workboy.toml"), 'profile = "scripts"\n')
        c = repoconfig.load(self.tmp)
        self.assertEqual((c["tools"], c["env"], c["allow"], c["commit_trailers"], c["land_push"]), ({}, {}, [], [], True))
        self.assertIsNone(c["pipeline"])

    def test_absolute_pipeline_kept(self):
        write(os.path.join(self.tmp, ".workboy.toml"), 'pipeline = "/abs/p.toml"\n')
        self.assertEqual(repoconfig.load(self.tmp)["pipeline"], "/abs/p.toml")

    def test_errors_list_every_problem(self):
        write(os.path.join(self.tmp, ".workboy.toml"), 'bogus = 1\nallow = "x"\nland_push = "yes"\n[tools]\n"bad name" = "x"\n')
        with self.assertRaises(repoconfig.ConfigError) as cm:
            repoconfig.load(self.tmp)
        for needle in ("unknown key 'bogus'", "allow must be", "land_push must be", "bad tool name"):
            self.assertIn(needle, str(cm.exception))

    def test_invalid_toml(self):
        write(os.path.join(self.tmp, ".workboy.toml"), "this is = = bad")
        with self.assertRaises(repoconfig.ConfigError):
            repoconfig.load(self.tmp)


class ProfileSelection(Tmp):
    def test_profile_choices_come_from_the_folder(self):
        names = workboy.profile_names()
        for n in ("pms", "scratch", "scripts"):
            self.assertIn(n, names)

    def test_precedence_flag_then_file_then_pms(self):
        repo = self.init_repo(toml='profile = "scripts"\n')
        self.assertEqual(workboy.pick_profile("scratch", repo), "scratch")
        self.assertEqual(workboy.pick_profile(None, repo), "scripts")
        plain = self.init_repo("plain")
        self.assertEqual(workboy.pick_profile(None, plain), "pms")

    def test_not_a_repo_defaults_to_pms(self):
        self.assertEqual(workboy.pick_profile(None, self.tmp), "pms")

    def test_parser_accepts_any_tool_name_and_rejects_unknown_profile(self):
        ap = workboy.build_parser()
        self.assertEqual(ap.parse_args(["tool", "check", "s1"]).name, "check")
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            ap.parse_args(["--profile", "nope", "worktree", "list"])
        self.assertEqual(ap.parse_args(["run", "start", "s", "--spec", "x", "--profile", "scripts"]).profile_sub, "scripts")
        self.assertIsNone(ap.parse_args(["run", "start", "s", "--spec", "x"]).pipeline)

    def test_explicit_flag_still_default_pms_without_file(self):
        self.assertIsNone(workboy.build_parser().parse_args(["worktree", "list"]).profile)


TOML = textwrap.dedent('''
    profile = "scripts"
    allow = ["Bash(cargo check*)"]
    commit_trailers = ["Co-Authored-By: Bot <bot@example.com>"]
    [tools]
    check = "sh -c 'printf %s \\"$FOO\\" > out.txt' --"
    test = "echo testing"
    fmt = "printf '%s|' "
    [env]
    FOO = "~/foo"
''')


class ScriptsProfile(Tmp):
    def setUp(self):
        super().setUp()
        os.environ["WORKBOY_STATE_DIR"] = os.path.join(self.tmp, "state")
        os.environ["WORKBOY_MIN_MEM_MB"] = "1"
        self.repo = self.init_repo(toml=TOML)
        git("update-ref", "refs/remotes/origin/main", "HEAD", cwd=self.repo)
        self.rec = SCRIPTS.provision(workboy, "s1", None, None, self.repo)

    def tool(self, name, *args):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = SCRIPTS.tool(workboy, self.rec, name, list(args))
        return rc, err.getvalue()

    def test_provision_layout(self):
        self.assertEqual(self.rec["branch"], "run/s1")
        self.assertEqual(self.rec["path"], os.path.join(self.tmp, "repo-run-s1"))
        self.assertTrue(os.path.isdir(self.rec["path"]))
        self.assertEqual(git("rev-parse", "HEAD", cwd=self.rec["path"]), git("rev-parse", "origin/main", cwd=self.repo))

    def test_unknown_tool_refused(self):
        rc, err = self.tool("rm")
        self.assertEqual(rc, 2)
        self.assertIn("no tool 'rm'", err)

    def test_tool_runs_in_worktree_with_config_env(self):
        self.assertEqual(self.tool("check")[0], 0)
        self.assertEqual(read(os.path.join(self.rec["path"], "out.txt")), os.path.expanduser("~/foo"))

    def test_arguments_are_quoted_not_interpreted(self):
        self.assertEqual(self.tool("fmt", "a b", "$(touch pwned)", ">x")[0], 0)
        self.assertFalse(os.path.exists(os.path.join(self.rec["path"], "pwned")))
        self.assertFalse(os.path.exists(os.path.join(self.rec["path"], "x")))

    def test_exit_code_passes_through(self):
        write(os.path.join(self.repo, ".workboy.toml"), TOML + '\n')
        self.rec["repo"] = self.repo
        with open(os.path.join(self.repo, ".workboy.toml"), "a") as f:
            f.write("")
        c = repoconfig.load(self.repo)
        c["tools"]["boom"] = "exit 3"
        orig = workboy.repo_config
        workboy.repo_config = lambda d: c
        try:
            self.assertEqual(self.tool("boom")[0], 3)
        finally:
            workboy.repo_config = orig

    def test_test_lock_tools_wait_for_the_lock_others_do_not(self):
        os.environ["WORKBOY_TEST_LOCK_WAIT_S"] = "0"
        fd = tooling.acquire_lock(os.path.join(tooling.state_dir(), SCRIPTS.TEST_LOCK_NAME), 0)
        try:
            rc, err = self.tool("test")
            self.assertEqual(rc, 2)
            self.assertIn("test lock", err)
            self.assertEqual(self.tool("fmt")[0], 0)
        finally:
            tooling.release_lock(fd)
        self.assertEqual(self.tool("test")[0], 0)

    def test_memory_wait_applies_to_lock_tools(self):
        os.environ["WORKBOY_MIN_MEM_MB"] = "999999999"
        os.environ["WORKBOY_MEM_WAIT_S"] = "0"
        rc, err = self.tool("test")
        self.assertEqual(rc, 2)
        self.assertIn("memory", err)
        self.assertEqual(self.tool("fmt")[0], 0)

    def test_wrappers_written_at_provision(self):
        b = os.path.join(workboy.runs_dir(self.rec["git_common_dir"]), "s1", "bin")
        self.assertEqual(sorted(os.listdir(b)), ["check", "fmt", "test"])
        p = os.path.join(b, "check")
        self.assertTrue(os.stat(p).st_mode & stat.S_IXUSR)
        text = read(p)
        self.assertIn("tool check s1", text)
        self.assertIn('-- "$@"', text)

    def test_worker_tools_rules(self):
        run_dir = os.path.join(workboy.runs_dir(self.rec["git_common_dir"]), "s1")
        allowed, note = SCRIPTS.worker_tools(self.rec, run_dir)
        for n in ("check", "test", "fmt"):
            self.assertIn(f"Bash({run_dir}/bin/{n} *)", allowed)
        self.assertIn("Bash(cargo check*)", allowed)
        self.assertIn("Bash(git diff:*)", allowed)
        self.assertNotIn("Bash", allowed)
        self.assertIn(run_dir + "/bin/check", note)

    def test_shell_argv_has_env_and_check_is_ok(self):
        argv = SCRIPTS.shell_argv(workboy, self.rec, "echo hi")
        self.assertEqual(argv[0], "env")
        self.assertIn("FOO=" + os.path.expanduser("~/foo"), argv)
        self.assertEqual(argv[-3:], ["sh", "-c", "echo hi"])
        self.assertTrue(SCRIPTS.check(workboy, self.rec)[0])

    def test_teardown_closes_and_deletes_branch(self):
        SCRIPTS.teardown(workboy, self.rec, delete_branch=True)
        self.assertFalse(os.path.isdir(self.rec["path"]))
        self.assertEqual(git("branch", "--list", "run/s1", cwd=self.repo), "")
        self.assertEqual(workboy.load_run(self.rec["git_common_dir"], "s1")["status"], "closed")


class LandBase(Tmp):
    """A bare origin, a main checkout and one run worktree with one change."""

    def setUp(self):
        super().setUp()
        self.origin = os.path.join(self.tmp, "origin.git")
        git("init", "-q", "--bare", "-b", "main", self.origin)
        self.repo = self.init_repo()
        git("remote", "add", "origin", self.origin, cwd=self.repo)
        git("push", "-q", "-u", "origin", "main", cwd=self.repo)
        self.base = git("rev-parse", "HEAD", cwd=self.repo)
        self.wt = os.path.join(self.tmp, "wt")
        git("worktree", "add", "-q", "-b", "run/x", self.wt, "origin/main", cwd=self.repo)
        self.run_dir = os.path.join(self.tmp, "rundir")
        os.makedirs(self.run_dir)

    def change(self, files=None, commits=2):
        for i in range(commits):
            for name, text in (files or {"f.txt": "v%d\n" % i}).items():
                write(os.path.join(self.wt, name), text if files else "v%d\n" % i)
            git("add", "-A", cwd=self.wt)
            git("commit", "-q", "-m", f"wip {i}", cwd=self.wt)

    def land(self, **kw):
        kw.setdefault("trailers", ["Co-Authored-By: Bot <bot@example.com>"])
        return landing.land(self.wt, self.repo, "x", self.base, self.run_dir, **kw)

    def origin_log(self):
        return git("--git-dir", self.origin, "log", "--format=%s", "main").split("\n")

    def other_clone_pushes(self, name, text):
        c = os.path.join(self.tmp, "other")
        if not os.path.isdir(c):
            git("clone", "-q", self.origin, c)
            git("config", "user.email", "o@example.com", cwd=c)
            git("config", "user.name", "o", cwd=c)
        write(os.path.join(c, name), text)
        git("add", "-A", cwd=c)
        git("commit", "-q", "-m", "other work", cwd=c)
        git("push", "-q", "origin", "HEAD:main", cwd=c)

    def assert_clean_and_unchanged(self, head):
        self.assertEqual(git("status", "--porcelain", cwd=self.wt), "")
        self.assertEqual(git("rev-parse", "HEAD", cwd=self.wt), head)
        self.assertFalse(os.path.exists(os.path.join(self.repo, ".git", "worktrees", "wt", "rebase-merge")))


class LandPush(LandBase):
    def test_happy_path_one_commit_with_trailer(self):
        self.change()
        ok, text = self.land()
        self.assertTrue(ok, text)
        self.assertEqual(self.origin_log(), ["chore(x): land run x", "init"])
        body = git("--git-dir", self.origin, "log", "-1", "--format=%B", "main")
        self.assertIn("Co-Authored-By: Bot <bot@example.com>", body)
        self.assertEqual(git("--git-dir", self.origin, "show", "main:f.txt"), "v1")

    def test_message_file_is_used(self):
        self.change()
        write(os.path.join(self.run_dir, "commit-message.md"), "feat(x): add the thing\n\nWhy it matters.\n")
        ok, text = self.land()
        self.assertTrue(ok, text)
        self.assertEqual(self.origin_log()[0], "feat(x): add the thing")
        body = git("--git-dir", self.origin, "log", "-1", "--format=%B", "main")
        self.assertTrue(body.rstrip().endswith("Co-Authored-By: Bot <bot@example.com>"))

    def test_rebases_onto_new_origin_main(self):
        self.change()
        self.other_clone_pushes("other.txt", "o\n")
        ok, text = self.land()
        self.assertTrue(ok, text)
        self.assertEqual(self.origin_log(), ["chore(x): land run x", "other work", "init"])

    def test_conflict_fails_and_leaves_worktree_clean(self):
        write(os.path.join(self.wt, "README"), "mine\n")
        git("add", "-A", cwd=self.wt)
        git("commit", "-q", "-m", "mine", cwd=self.wt)
        head = git("rev-parse", "HEAD", cwd=self.wt)
        self.other_clone_pushes("README", "theirs\n")
        ok, text = self.land()
        self.assertFalse(ok)
        self.assertIn("README", text)
        self.assertIn("conflict", text)
        self.assert_clean_and_unchanged(head)
        self.assertEqual(self.origin_log(), ["other work", "init"])

    def test_hook_failure_fails_with_hook_output(self):
        self.change()
        hook = os.path.join(self.repo, ".git", "hooks", "pre-commit")
        write(hook, "#!/bin/sh\necho 'lint says no'\nexit 1\n")
        os.chmod(hook, 0o755)
        head = git("rev-parse", "HEAD", cwd=self.wt)
        ok, text = self.land()
        self.assertFalse(ok)
        self.assertIn("lint says no", text)
        self.assert_clean_and_unchanged(head)
        self.assertEqual(self.origin_log(), ["init"])

    def test_nothing_to_land_fails(self):
        ok, text = self.land()
        self.assertFalse(ok)
        self.assertIn("nothing to land", text)

    def reject_hook(self, only_first):
        hook = os.path.join(self.origin, "hooks", "pre-receive")
        flag = os.path.join(self.tmp, "seen")
        guard = f'[ -e {flag} ] && exit 0\ntouch {flag}\n' if only_first else ""
        write(hook, f"#!/bin/sh\n{guard}echo 'no pushes today' >&2\nexit 1\n")
        os.chmod(hook, 0o755)

    def test_rejected_push_retries_once_then_succeeds(self):
        self.change()
        self.reject_hook(only_first=True)
        ok, text = self.land()
        self.assertTrue(ok, text)
        self.assertIn("rejected", text)
        self.assertEqual(self.origin_log(), ["chore(x): land run x", "init"])

    def test_rejected_push_twice_fails(self):
        self.change()
        self.reject_hook(only_first=False)
        head = git("rev-parse", "HEAD", cwd=self.wt)
        ok, text = self.land()
        self.assertFalse(ok)
        self.assertIn("no pushes today", text)
        self.assert_clean_and_unchanged(head)

    def test_main_checkout_fast_forwarded_when_clean(self):
        self.change()
        ok, text = self.land()
        self.assertTrue(ok, text)
        self.assertEqual(git("rev-parse", "HEAD", cwd=self.repo), git("--git-dir", self.origin, "rev-parse", "main"))
        self.assertTrue(os.path.exists(os.path.join(self.repo, "f.txt")))
        self.assertIn("fast-forwarded", text)

    def test_main_checkout_left_alone_when_dirty(self):
        self.change()
        write(os.path.join(self.repo, "README"), "local edit\n")
        ok, text = self.land()
        self.assertTrue(ok, text)
        self.assertEqual(git("rev-parse", "HEAD", cwd=self.repo), self.base)
        self.assertEqual(read(os.path.join(self.repo, "README")), "local edit\n")
        self.assertIn("uncommitted", text)

    def test_main_checkout_left_alone_when_on_another_branch(self):
        self.change()
        git("checkout", "-q", "-b", "side", cwd=self.repo)
        ok, text = self.land()
        self.assertTrue(ok, text)
        self.assertEqual(git("rev-parse", "main", cwd=self.repo), self.base)
        self.assertIn("does not have main checked out", text)


class LandLocal(LandBase):
    def land(self, **kw):
        return super().land(push=False, **kw)

    def test_clean_checkout_fast_forwards_and_nothing_is_pushed(self):
        self.change()
        ok, text = self.land()
        self.assertTrue(ok, text)
        self.assertEqual(git("log", "--format=%s", cwd=self.repo).split("\n"), ["chore(x): land run x", "init"])
        self.assertTrue(os.path.exists(os.path.join(self.repo, "f.txt")))
        self.assertEqual(self.origin_log(), ["init"])
        self.assertEqual(git("status", "--porcelain", cwd=self.repo), "")

    def test_rebases_onto_local_main_without_fetching(self):
        self.change()
        self.other_clone_pushes("other.txt", "o\n")        # origin moves; local main must not see it
        write(os.path.join(self.repo, "local.txt"), "l\n")
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", "local work", cwd=self.repo)
        ok, text = self.land()
        self.assertTrue(ok, text)
        self.assertEqual(git("log", "--format=%s", cwd=self.repo).split("\n"), ["chore(x): land run x", "local work", "init"])

    def test_dirty_checkout_fails_and_is_untouched(self):
        self.change()
        write(os.path.join(self.repo, "README"), "local edit\n")
        head = git("rev-parse", "HEAD", cwd=self.wt)
        ok, text = self.land()
        self.assertFalse(ok)
        self.assertIn("uncommitted", text)
        self.assertEqual(git("rev-parse", "main", cwd=self.repo), self.base)
        self.assertEqual(read(os.path.join(self.repo, "README")), "local edit\n")
        self.assert_clean_and_unchanged(head)

    def test_main_not_checked_out_moves_branch(self):
        self.change()
        git("checkout", "-q", "-b", "side", cwd=self.repo)
        ok, text = self.land()
        self.assertTrue(ok, text)
        self.assertEqual(git("log", "--format=%s", "-1", "main", cwd=self.repo), "chore(x): land run x")
        self.assertEqual(git("branch", "--show-current", cwd=self.repo), "side")

    def test_non_fast_forward_refused(self):
        self.change()
        sha = git("rev-parse", "HEAD", cwd=self.wt)
        git("checkout", "-q", "-b", "side", cwd=self.repo)
        write(os.path.join(self.repo, "z.txt"), "z\n")
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", "main moved", cwd=self.repo)
        git("branch", "-f", "main", "side", cwd=self.repo)
        before = git("rev-parse", "main", cwd=self.repo)
        with self.assertRaises(landing.LandError) as cm:
            landing.fast_forward_local_main(self.repo, sha)
        self.assertIn("not a fast-forward", str(cm.exception))
        self.assertEqual(git("rev-parse", "main", cwd=self.repo), before)

    def test_conflict_with_local_main_fails_clean(self):
        write(os.path.join(self.wt, "README"), "mine\n")
        git("add", "-A", cwd=self.wt)
        git("commit", "-q", "-m", "mine", cwd=self.wt)
        head = git("rev-parse", "HEAD", cwd=self.wt)
        write(os.path.join(self.repo, "README"), "theirs\n")
        git("commit", "-qam", "theirs", cwd=self.repo)
        ok, text = self.land()
        self.assertFalse(ok)
        self.assertIn("README", text)
        self.assert_clean_and_unchanged(head)


class LandInEngine(EngineCase):
    """A whole run: config picks the profile and pipeline, the fake worker writes a file, publish lands it."""

    def setUp(self):
        super().setUp()
        write(os.path.join(self.repo, ".workboy.toml"),
              'profile = "scripts"\npipeline = "p.toml"\ncommit_trailers = ["Reviewed-by: Nobody"]\n')
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", "config", cwd=self.repo)
        git("push", "-q", "-u", "origin", "main", cwd=self.repo)
        self.pipe = self.pipeline(self.agent("a", 'outputs = ["f.txt"]') + '''
            [[stage]]
            id = "pub"
            kind = "publish"
            mode = "land"
        ''', name="p", cleanup=True)
        shutil.copy(self.pipe, os.path.join(self.repo, "p.toml"))
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", "pipeline", cwd=self.repo)
        git("push", "-q", "origin", "main", cwd=self.repo)

    def start_from_config(self, slug):
        self.slugs.append(slug)
        rc, out, err = self.workboy("run", "start", slug, "--spec", self.spec, "--repo", self.repo)
        self.assertEqual(rc, 0, err)

    def test_land_through_the_engine(self):
        self.script({"a": [{"files": {"f.txt": "1"}}]})
        self.start_from_config("l1")
        self.wait("l1", ("done",))
        self.assertEqual(workboy.load_run(self.common, "l1")["profile"], "scripts")
        log = git("--git-dir", self.remote, "log", "--format=%s", "main").split("\n")
        self.assertEqual(log[0], "chore(l1): land run l1")
        self.assertEqual(len(log), 4)
        self.assertIn("Reviewed-by: Nobody", git("--git-dir", self.remote, "log", "-1", "--format=%B", "main"))
        self.assertFalse(os.path.isdir(self.worktree("l1")))
        self.assertEqual(git("branch", "--list", "run/l1", cwd=self.repo), "")
        self.assertTrue(os.path.exists(os.path.join(self.repo, "f.txt")))

    def test_conflict_parks_with_fail_verdict(self):
        self.script({"a": [{"files": {"README": "mine\n", "f.txt": "1"}}]})
        c = os.path.join(self.tmp, "other")
        git("clone", "-q", "-b", "main", self.remote, c)
        git("config", "user.email", "o@example.com", cwd=c)
        git("config", "user.name", "o", cwd=c)
        write(os.path.join(c, "README"), "theirs\n")
        git("commit", "-qam", "other", cwd=c)
        git("push", "-q", "origin", "HEAD:main", cwd=c)   # origin moves; the run is based on the older origin/main
        self.start_from_config("l2")
        st = self.wait("l2", ("parked", "done"))
        self.assertEqual(st["status"], "parked")
        self.assertEqual(self.verdicts("l2")[-1], ("pub", 1, "FAIL"))
        self.assertTrue(os.path.isdir(self.worktree("l2")))
        self.assertEqual(git("status", "--porcelain", cwd=self.worktree("l2")), "")


class PublishValidation(EngineCase):
    def test_modes_validated(self):
        base = self.agent("a") + '[[stage]]\nid = "pub"\nkind = "publish"\n'
        for extra, needle in (('mode = "yolo"', "mode must be"), ('push = false', "only applies to mode"),
                              ('mode = "land"\npush = "no"', "push must be true or false")):
            with self.assertRaises(workboy.WorkboyError) as cm:
                engine.load_pipeline(self.pipeline(base + extra + "\n"))
            self.assertIn(needle, str(cm.exception))
        ok = engine.load_pipeline(self.pipeline(base + 'mode = "land"\npush = false\n'))
        self.assertEqual(ok["stages"][-1]["timeout_s"], engine.LAND_TIMEOUT)
        plain = engine.load_pipeline(self.pipeline(base))
        self.assertEqual(plain["stages"][-1]["timeout_s"], 300)
        self.assertNotIn("mode", plain["stages"][-1])


if __name__ == "__main__":
    unittest.main()

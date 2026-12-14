"""Self-healing (heal.py and the repairs it leans on in workboy.py, engine.py and review.py). Temp git repos, a temp
data folder, Docker faked at the workboy level plus a fake `docker` on PATH that exits 0. No real Docker, MySQL,
systemctl or Claude is ever called."""

import contextlib
import fcntl
import io
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import branchcheck  # noqa: E402
import containers  # noqa: E402
import engine  # noqa: E402
import heal  # noqa: E402
import review as rv  # noqa: E402
import runstatus  # noqa: E402
import workboy as fm  # noqa: E402

PMS = fm.load_profile("pms")
REAL_RUNS_PARENT = PMS.RUNS_PARENT   # where real run worktrees live; tests must never add anything there
REAL_FIND_VENDOR_DONOR = fm.find_vendor_donor   # Repo fakes it; VendorDonor tests the real one
REAL_CONTAINER_FILE = fm.container_file          # Repo fakes it; PhpunitOverride tests the real one

BASE_COMPOSE = """services:
    laravel.test:
        image: 'sail-8.3/app'
        ports:
            - '${APP_PORT:-80}:80'
            - '${VITE_PORT:-5173}:${VITE_PORT:-5173}'
            - '${XDEBUG_PORT:-9003}:9003'
        volumes:
            - '.:/var/www/html'
        depends_on:
            - mysql
    mysql:
        image: 'mysql/mysql-server'
"""
PHPUNIT = '<phpunit><php><env name="DB_DATABASE" value="testing"/></php></phpunit>\n'
FAKE_DOCKER = "#!/bin/sh\necho \"$*\" >> \"$WB_DOCKER_LOG\"\nexit 0\n"


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True, check=True).stdout.strip()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def read(path):
    with open(path) as f:
        return f.read()


def quiet(fn, *a, **kw):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        res = fn(*a, **kw)
    return res, out.getvalue()


def baks(path):
    d, n = os.path.dirname(path), os.path.basename(path) + ".bak-"
    return [os.path.join(d, x) for x in os.listdir(d) if x.startswith(n)]


class Repo(unittest.TestCase):
    """A main checkout (pms profile by default) with compose.yml and phpunit.xml committed, its own .env files, and
    every Docker call faked."""

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="workboy-heal-", dir=testenv.DATA_DIR))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.repo = os.path.join(self.tmp, "repo")
        os.makedirs(self.repo)
        g = lambda *a: git(*a, cwd=self.repo)  # noqa: E731
        g("init", "-q", "-b", "main")
        g("config", "user.email", "t@example.com")
        g("config", "user.name", "t")
        write(os.path.join(self.repo, "compose.yml"), BASE_COMPOSE)
        write(os.path.join(self.repo, "phpunit.xml"), PHPUNIT)
        write(os.path.join(self.repo, "README"), "one\n")
        write(os.path.join(self.repo, ".gitignore"), ".env\n.env.testing\n")
        g("add", "-A")
        g("commit", "-q", "-m", "init")
        write(os.path.join(self.repo, ".env"), "APP_PORT=80\nDB_DATABASE=pharmacy\nTENANT_DB_DATABASE=tenant\n")
        write(os.path.join(self.repo, ".env.testing"), "DB_DATABASE=testing\n")
        self.common = os.path.join(self.repo, ".git")
        self.addCleanup(subprocess.run, ["git", "-C", self.repo, "worktree", "prune"], capture_output=True)
        bindir = os.path.join(self.tmp, "bin")
        write(os.path.join(bindir, "docker"), FAKE_DOCKER)
        os.chmod(os.path.join(bindir, "docker"), 0o755 | stat.S_IEXEC)
        self.docker_log = os.path.join(self.tmp, "docker.log")
        env = mock.patch.dict(os.environ, {"PATH": bindir + os.pathsep + os.environ.get("PATH", ""),
                                           "WB_DOCKER_LOG": self.docker_log})
        env.start()
        self.addCleanup(env.stop)
        self.existing, self.created, self.started = set(), [], []

        def container_up(rec):
            self.started.append(rec["container"])
            return None

        def container_file(rec, name):   # a healthy container: it sees the run's patched copy
            path = rec.get("phpunit_override")
            return read(path) if path and os.path.isfile(path) else None
        fakes = {"docker_reachable": lambda: True, "ensure_docker": lambda: None, "ensure_mysql_running": lambda p: None,
                 "database_exists": lambda p, n: n in self.existing,
                 "create_database": lambda p, n: (self.created.append(n), self.existing.add(n)),
                 "drop_database": mock.Mock(side_effect=AssertionError("a heal must never drop a database")),
                 "container_state": lambda rec: "running", "ensure_container_running": container_up,
                 "find_vendor_donor": lambda *a: None, "exec_in": mock.Mock(), "container_file": container_file}
        for name, fake in fakes.items():
            p = mock.patch.object(fm, name, fake)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(PMS, "RUNS_PARENT", self.tmp)
        p.start()
        self.addCleanup(p.stop)
        # every load_profile("pms") must give the patched module, or worktrees land in the real RUNS_PARENT
        real_load = fm.load_profile
        p = mock.patch.object(fm, "load_profile", lambda name="pms": PMS if name == "pms" else real_load(name))
        p.start()
        self.addCleanup(p.stop)
        real_parent = REAL_RUNS_PARENT
        def runs_there():
            return {n for n in os.listdir(real_parent) if n.startswith(PMS.WORKTREE_PREFIX)} \
                if os.path.isdir(real_parent) else set()
        before = runs_there()
        self.addCleanup(lambda: self.assertEqual(runs_there() - before, set(),
            "a test made a folder in the real worktree parent"))

    def make_run(self, slug="r1", branch="feature/r"):
        d = heal.derived(PMS, self.common, slug)
        git("worktree", "add", "-q", "-b", branch, d["path"], "main", cwd=self.repo)
        rec = dict(d, status="running", branch=branch, base="main",
                   ports={"APP_PORT": 8101, "VITE_PORT": 5301, "XDEBUG_PORT": 9101},
                   databases=dict(d["planned_databases"]), created_at="t", ready_at="t")
        quiet(heal.write_env_files, PMS, rec, rec["planned_databases"], heal.Report())
        text = fm.run_compose_text(PMS, d["path"], self.common, rec, "HEAD", BASE_COMPOSE,
                                   read(os.path.join(d["path"], ".env")), None)
        write(rec["compose_file"], text)
        fm.save_run(self.common, rec)
        PMS.write_wrappers(fm, rec)
        self.existing.update(rec["planned_databases"].values())
        return rec

    def load(self, slug="r1"):
        return fm.load_run(self.common, slug)


class Compose(Repo):
    def test_generated_file_is_fine(self):
        rec = self.make_run()
        self.assertEqual(heal.compose_problems(PMS, rec), [])

    def test_extra_service_is_regenerated_and_the_old_file_kept(self):
        rec = self.make_run()
        bad = BASE_COMPOSE.replace("services:", "name: 'rx-run-r1'\nservices:")
        write(rec["compose_file"], bad)
        self.assertTrue(heal.compose_problems(PMS, rec))
        rep = heal.Report()
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertEqual(heal.compose_problems(PMS, self.load()), [])
        self.assertEqual([read(b) for b in baks(rec["compose_file"])], [bad])
        self.assertNotIn("mysql", read(rec["compose_file"]))
        self.assertIn(f"{rec['path']}:/var/www/html", read(rec["compose_file"]))

    def test_other_project_or_missing_file_is_regenerated(self):
        rec = self.make_run()
        write(rec["compose_file"], read(rec["compose_file"]).replace("rx-run-r1", "rx-main"))
        self.assertTrue(any("project" in p for p in heal.compose_problems(PMS, rec)))
        quiet(heal.complete_run, PMS, self.common, self.load(), heal.Report())
        self.assertEqual(heal.compose_problems(PMS, self.load()), [])
        os.remove(rec["compose_file"])
        quiet(heal.complete_run, PMS, self.common, self.load(), heal.Report())
        self.assertTrue(os.path.isfile(rec["compose_file"]))

    def test_valid_hand_edit_is_kept(self):
        rec = self.make_run()
        edited = read(rec["compose_file"]).replace("    laravel.test:\n", "    laravel.test:\n        # mine\n"
                                                   "        stdin_open: true\n")
        write(rec["compose_file"], edited)
        rep = heal.Report()
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertEqual(read(rec["compose_file"]), edited)
        self.assertEqual(baks(rec["compose_file"]), [])
        self.assertEqual(rep.fixed, [])

    def test_dry_run_changes_nothing(self):
        rec = self.make_run()
        write(rec["compose_file"], "services: {}\n")
        rep = heal.Report(dry=True)
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertEqual(read(rec["compose_file"]), "services: {}\n")
        self.assertTrue(rep.fixed)


class StaleVendor(Repo):
    def lay(self, rec, installed, wanted="v13.46.0"):
        wt = rec["path"]
        write(os.path.join(wt, "composer.lock"), json.dumps({"packages": [{"name": "laravel/framework", "version": wanted}], "packages-dev": []}))
        write(os.path.join(wt, "vendor", "autoload.php"), "<?php\n")
        write(os.path.join(wt, "vendor", "composer", "installed.json"),
              json.dumps({"packages": [{"name": "laravel/framework", "version": installed}]}))
        return wt

    def donor(self):
        d = os.path.join(self.tmp, "donor")
        write(os.path.join(d, "vendor", "autoload.php"), "<?php // donor\n")
        return d

    def test_matching_vendor_is_left_alone(self):
        rec = self.make_run()
        wt = self.lay(rec, "v13.46.0")
        rep = heal.Report()
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertFalse([f for f in rep.fixed if "vendor" in f])
        self.assertEqual(read(os.path.join(wt, "vendor", "autoload.php")), "<?php\n")
        fm.exec_in.assert_not_called()

    def test_stale_vendor_is_replaced_from_a_donor(self):
        rec = self.make_run()
        wt = self.lay(rec, "v10.50.5")
        d = self.donor()
        with mock.patch.object(fm, "find_vendor_donor", lambda *a: d):
            rep = heal.Report()
            quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertIn("donor", read(os.path.join(wt, "vendor", "autoload.php")))
        self.assertTrue(any("out of date" in f and "10.50.5" in f and "13.46.0" in f for f in rep.fixed))
        fm.exec_in.assert_not_called()

    def test_stale_vendor_is_replaced_by_composer_install(self):
        rec = self.make_run()
        wt = self.lay(rec, "v10.50.5")
        fm.exec_in.reset_mock()
        rep = heal.Report()
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertFalse(os.path.exists(os.path.join(wt, "vendor")))
        self.assertEqual(fm.exec_in.call_args.args[1:4], ("composer", "install", "--no-interaction"))
        self.assertTrue(any("out of date" in f and "composer install" in f for f in rep.fixed))

    def test_dry_run_only_reports(self):
        rec = self.make_run()
        wt = self.lay(rec, "v10.50.5")
        fm.exec_in.reset_mock()
        rep = heal.Report(dry=True)
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertTrue(any("would replace the out-of-date vendor/" in f for f in rep.fixed))
        self.assertEqual(read(os.path.join(wt, "vendor", "autoload.php")), "<?php\n")
        fm.exec_in.assert_not_called()


class VendorDonor(Repo):
    """Only a checkout whose vendor/ was installed from its own composer.lock may hand its vendor/ on: one that is
    behind its lock (the main checkout after a `git pull` without `composer install`) would be copied run after run."""
    LOCK = {"packages": [{"name": "laravel/framework", "version": "v13.46.0"}], "packages-dev": []}

    def lay(self, d, installed):
        write(os.path.join(d, "composer.lock"), json.dumps(self.LOCK))
        write(os.path.join(d, "vendor", "autoload.php"), "<?php\n")
        if installed:
            write(os.path.join(d, "vendor", "composer", "installed.json"),
                  json.dumps({"packages": [{"name": "laravel/framework", "version": installed}]}))

    def find(self, wt):
        return REAL_FIND_VENDOR_DONOR(self.repo, os.path.join(wt, "composer.lock"), wt)

    def test_a_checkout_whose_vendor_is_behind_its_own_lock_is_no_donor(self):
        wt = self.make_run()["path"]
        self.lay(wt, "v13.45.0")
        self.lay(self.repo, "v13.45.0")   # the main checkout: the same composer.lock, its vendor/ never updated
        self.assertIsNone(self.find(wt))
        other = self.make_run("r2", "feature/r2")["path"]
        self.lay(other, "v13.46.0")
        self.assertEqual(os.path.realpath(self.find(wt)), os.path.realpath(other))

    def test_a_vendor_that_can_not_show_what_it_installed_is_no_donor(self):
        wt = self.make_run()["path"]
        self.lay(wt, "v13.45.0")
        self.lay(self.repo, None)
        self.assertIsNone(self.find(wt))

    def test_without_a_good_donor_composer_install_runs_once_and_not_on_the_next_run(self):
        wt = self.make_run()["path"]
        self.lay(wt, "v13.45.0")
        self.lay(self.repo, "v13.45.0")

        def exec_in(rec, *cmd, **kw):
            if cmd[:2] == ("composer", "install"):
                self.lay(wt, "v13.46.0")   # what composer install does: vendor/ from composer.lock
            return mock.Mock(returncode=0, stdout="", stderr="")
        with mock.patch.object(fm, "find_vendor_donor", REAL_FIND_VENDOR_DONOR), \
                mock.patch.object(fm, "exec_in", side_effect=exec_in) as ex:
            rep = heal.Report()
            quiet(heal.complete_run, PMS, self.common, self.load(), rep)
            again = heal.Report()
            quiet(heal.complete_run, PMS, self.common, self.load(), again)
        self.assertEqual([c.args[1:3] for c in ex.call_args_list], [("composer", "install")])
        self.assertEqual(ex.call_args.kwargs.get("user"), PMS.EXEC_USER)   # in the run's container, as sail
        self.assertTrue(any("13.45.0 installed" in f and "ran composer install" in f for f in rep.fixed))
        self.assertFalse([f for f in again.fixed if "vendor" in f])
        self.assertNotIn("vendor_from", self.load())
        self.assertIn("v13.45.0", read(os.path.join(self.repo, "vendor", "composer", "installed.json")))   # untouched


class PhpunitOverride(Repo):
    """The run's patched phpunit.xml (the run's own test database) is mounted over the worktree's. After a merge it
    is made again from the merged file, and the container is recreated when it does not see the copy: a file replaced
    under a running container loses its mount there, and the container then reads DB_DATABASE=testing."""
    NEW = PHPUNIT.replace("<php>", '<php><env name="APP_ENV" value="testing"/>')

    def recreated(self):
        log = read(self.docker_log) if os.path.isfile(self.docker_log) else ""
        return [line for line in log.splitlines() if "--force-recreate" in line]

    def merge_new_phpunit(self, wt):
        write(os.path.join(wt, "phpunit.xml"), self.NEW)
        git("commit", "-q", "-am", "the target's phpunit.xml", cwd=wt)

    def test_reading_the_file_as_the_container_sees_it(self):
        rec = self.make_run()
        with mock.patch.object(fm, "exec_in", return_value=mock.Mock(returncode=0, stdout="<phpunit/>")) as ex:
            self.assertEqual(REAL_CONTAINER_FILE(rec, "phpunit.xml"), "<phpunit/>")
        self.assertEqual(ex.call_args.args[1:], ("cat", "phpunit.xml"))
        self.assertEqual(ex.call_args.kwargs, {"user": PMS.EXEC_USER, "check": False})
        with mock.patch.object(fm, "exec_in", return_value=mock.Mock(returncode=1, stdout="")):
            self.assertIsNone(REAL_CONTAINER_FILE(rec, "phpunit.xml"))

    def test_healthy_run_is_left_alone(self):
        self.make_run()
        rep = heal.Report()
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertEqual(rep.fixed, [])
        self.assertEqual(self.recreated(), [])

    def test_merged_phpunit_file_is_patched_again_and_the_container_recreated(self):
        rec = self.make_run()
        old = read(rec["phpunit_override"])
        self.merge_new_phpunit(rec["path"])
        rep = heal.Report()
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        text = read(rec["phpunit_override"])
        self.assertIn('name="APP_ENV"', text)
        self.assertIn(f'name="DB_DATABASE" value="{rec["planned_databases"]["test"]}"', text)
        self.assertNotIn('name="DB_DATABASE" value="testing"', text)
        self.assertEqual([read(b) for b in baks(rec["phpunit_override"])], [old])
        self.assertEqual(len(self.recreated()), 1)
        self.assertTrue(any("changed (a merge)" in f and "recreated the container" in f for f in rep.fixed))
        again = heal.Report()
        quiet(heal.complete_run, PMS, self.common, self.load(), again)
        self.assertEqual(again.fixed, [])
        self.assertEqual(len(self.recreated()), 1)

    def test_container_that_lost_the_mount_after_the_merge_is_recreated(self):
        # the last review's state: the copy on disk is right, the container reads the worktree's own file
        rec = self.make_run()
        plain = read(os.path.join(rec["path"], "phpunit.xml"))
        with mock.patch.object(fm, "container_file", lambda r, n: plain):
            rep, _ = quiet(heal.after_merge, PMS, self.load())
        self.assertEqual(rep.problems, [])
        self.assertEqual(len(self.recreated()), 1)
        self.assertTrue(any("the container saw the worktree's own phpunit.xml" in f and "recreated" in f
                            for f in rep.fixed))
        self.assertEqual(baks(rec["phpunit_override"]), [])   # the copy itself was right
        self.assertIn(rec["planned_databases"]["test"], read(rec["phpunit_override"]))
        fm.drop_database.assert_not_called()

    def test_a_stopped_container_is_only_started(self):
        rec = self.make_run()
        with mock.patch.object(fm, "container_state", lambda r: "exited"), \
                mock.patch.object(fm, "container_file", side_effect=AssertionError("not read when stopped")):
            rep = heal.Report()
            quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertEqual(self.recreated(), [])
        self.assertEqual(self.started, [rec["container"]])

    def test_compose_file_without_the_mount_is_written_again(self):
        rec = self.make_run()
        text = read(rec["compose_file"])
        write(rec["compose_file"], "\n".join(l for l in text.split("\n") if "/var/www/html/phpunit.xml" not in l))
        rep = heal.Report()
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertIn(f"{rec['phpunit_override']}:/var/www/html/phpunit.xml", read(rec["compose_file"]))
        self.assertEqual(len(self.recreated()), 1)

    def test_dry_run_changes_nothing(self):
        rec = self.make_run()
        old = read(rec["phpunit_override"])
        self.merge_new_phpunit(rec["path"])
        rep = heal.Report(dry=True)
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertEqual(read(rec["phpunit_override"]), old)
        self.assertEqual(self.recreated(), [])
        self.assertTrue(any("would make the patched copy again" in f for f in rep.fixed))


class PhpVersion(Repo):
    """The container's PHP must fit the checked-out branch's composer.json (`require.php`)."""
    OLD = BASE_COMPOSE.replace("image: 'sail-8.3/app'", "build:\n            context: docker/php/8.2\n"
                               "        image: 'isupply/rx'")

    def lay(self, need, build_dir=None, image="isupply/rx", branch_compose=None):
        """branch_compose: the compose.yml the checked-out branch itself has (committed in the worktree)."""
        rec = self.make_run()
        wt = rec["path"]
        if branch_compose:
            write(os.path.join(wt, "compose.yml"), branch_compose)
            git("commit", "-q", "-am", "branch compose", cwd=wt)
        write(os.path.join(wt, "composer.json"), json.dumps({"require": {"php": need}}))
        ctx = os.path.join(wt, "docker", "php", "8.2")
        text = read(rec["compose_file"]).replace("image: 'sail-8.3/app'",
                                                 f"build:\n            context: '{ctx}'\n        image: '{image}'")
        write(rec["compose_file"], text)
        if build_dir:
            write(os.path.join(wt, build_dir, "Dockerfile"), "FROM scratch\n")
        self.runs = []
        real = fm.run
        def fake(cmd, **kw):
            self.runs.append(cmd)
            if cmd[:3] == ["docker", "image", "inspect"]:
                return mock.Mock(returncode=0 if cmd[3].endswith(":php85") else 1, stdout="", stderr="")
            if cmd[:1] == ["docker"]:
                return mock.Mock(returncode=0, stdout="", stderr="")
            return real(cmd, **kw)
        p = mock.patch.object(fm, "run", fake)
        p.start()
        self.addCleanup(p.stop)
        return rec

    def recreated(self):
        return [c for c in self.runs if "--force-recreate" in c]

    def test_satisfies(self):
        self.assertTrue(heal.php_satisfies("8.5", "^8.5"))
        self.assertFalse(heal.php_satisfies("8.2", "^8.5"))
        self.assertTrue(heal.php_satisfies("8.2", "^8.1"))
        self.assertTrue(heal.php_satisfies("8.4", "~8.3.0 || ^8.4"))
        self.assertFalse(heal.php_satisfies("8.2", ">=8.3 <8.6"))

    def test_matching_php_is_left_alone(self):
        rec = self.lay("^8.2", build_dir="docker/php/8.2")
        before = read(rec["compose_file"])
        rep = heal.Report()
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertEqual(read(rec["compose_file"]), before)
        self.assertEqual(self.recreated(), [])
        self.assertFalse([f for f in rep.fixed if "PHP" in f])

    def test_mismatch_regenerates_and_recreates(self):
        # the branch's own compose builds PHP 8.5 from docker/php/8.5
        rec = self.lay("^8.5", build_dir="docker/php/8.5",
                       branch_compose=self.OLD.replace("docker/php/8.2", "docker/php/8.5"))
        rep = heal.Report()
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertIn("docker/php/8.5", read(rec["compose_file"]))
        self.assertEqual(len(self.recreated()), 1)
        self.assertTrue(any("PHP 8.2 but composer.json needs ^8.5" in f and "recreated the container" in f for f in rep.fixed))

    def test_phpunit_and_php_repairs_recreate_the_container_once(self):
        rec = self.lay("^8.5", build_dir="docker/php/8.5",
                       branch_compose=self.OLD.replace("docker/php/8.2", "docker/php/8.5"))
        write(os.path.join(rec["path"], "phpunit.xml"), PhpunitOverride.NEW)
        git("commit", "-q", "-am", "the target's phpunit.xml", cwd=rec["path"])
        rep = heal.Report()
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertEqual(len(self.recreated()), 1)
        self.assertIn('name="APP_ENV"', read(rec["phpunit_override"]))
        self.assertTrue(any("mounts the run's patched copy" in f for f in rep.fixed))

    def test_missing_build_folder_falls_back_to_the_image_tag(self):
        # the branch's compose still names docker/php/8.2, a folder the branch no longer has
        rec = self.lay("^8.5", branch_compose=self.OLD)
        rep = heal.Report()
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        text = read(rec["compose_file"])
        self.assertIn("isupply/rx:php85", text)
        self.assertNotIn("build:", text)
        self.assertEqual(heal.php_problem(self.load()), "")
        self.assertEqual(len(self.recreated()), 1)
        self.assertTrue(any("prebuilt PHP 8.5 image" in f for f in rep.fixed))

    def test_dry_run_changes_nothing(self):
        rec = self.lay("^8.5")
        before = read(rec["compose_file"])
        rep = heal.Report(dry=True)
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertEqual(read(rec["compose_file"]), before)
        self.assertEqual(self.recreated(), [])
        self.assertTrue(any("would write the compose file again" in f and "recreate" in f for f in rep.fixed))


class HalfBuilt(Repo):
    def test_missing_pieces_are_finished_and_nothing_is_dropped(self):
        rec = self.make_run()
        rec.update(status="creating", ready_at=None, databases={})
        fm.save_run(self.common, rec)
        os.remove(os.path.join(rec["path"], ".env.testing"))
        shutil.rmtree(os.path.join(fm.runs_dir(self.common), "r1", "bin"))
        self.existing.discard(rec["planned_databases"]["test"])
        rep = heal.Report()
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        after = self.load()
        self.assertEqual((after["status"], bool(after["ready_at"])), ("running", True))
        self.assertEqual(after["databases"], rec["planned_databases"])
        self.assertEqual(self.created, [rec["planned_databases"]["test"]])
        envt = os.path.join(rec["path"], ".env.testing")
        self.assertIn(f"DB_DATABASE={rec['planned_databases']['test']}", read(envt))
        self.assertEqual(stat.S_IMODE(os.stat(envt).st_mode), 0o600)
        self.assertTrue(os.path.isfile(os.path.join(fm.runs_dir(self.common), "r1", "bin", "sail")))
        self.assertEqual(self.started, [rec["container"]])
        fm.drop_database.assert_not_called()
        again = heal.Report()
        quiet(heal.complete_run, PMS, self.common, self.load(), again)
        self.assertEqual(again.fixed, [])   # a second heal finds nothing to do

    def test_old_wrapper_is_rewritten_with_a_backup(self):
        rec = self.make_run()
        sail = os.path.join(fm.runs_dir(self.common), "r1", "bin", "sail")
        write(sail, "#!/bin/sh\nexec vendor/bin/sail \"$@\"\n")
        quiet(heal.complete_run, PMS, self.common, self.load(), heal.Report())
        self.assertIn("up -d --no-build", read(sail))
        self.assertEqual(len(baks(sail)), 1)

    def test_wrong_database_names_are_put_back(self):
        rec = self.make_run()
        rec["databases"]["default"] = "pharmacy"
        rec["container"] = "rx-main-mysql-1"
        fm.save_run(self.common, rec)
        rep = heal.Report()
        got, _ = quiet(heal.heal_record, PMS, self.common, "r1", rep)
        self.assertEqual(got["container"], "rx-run-r1-laravel.test-1")
        self.assertNotIn("pharmacy", json.dumps(self.load()))
        self.assertTrue(all(v.startswith("rx_run_") for v in self.load()["databases"].values()))
        self.assertEqual(len(baks(fm.run_json_path(self.common, "r1"))), 1)


class RunRecord(Repo):
    def test_corrupt_run_json_is_rebuilt_from_the_worktree(self):
        rec = self.make_run()
        path = fm.run_json_path(self.common, "r1")
        write(path, "{ not json")
        rep = heal.Report()
        got, _ = quiet(heal.heal_record, PMS, self.common, "r1", rep)
        self.assertEqual((got["branch"], got["path"], got["ports"]), ("feature/r", rec["path"], rec["ports"]))
        self.assertEqual(self.load()["databases"], rec["planned_databases"])
        self.assertEqual([read(b) for b in baks(path)], ["{ not json"])

    def test_nothing_left_is_not_rebuilt(self):
        rep = heal.Report()
        got, _ = quiet(heal.heal_record, PMS, self.common, "gone", rep)
        self.assertIsNone(got)
        self.assertFalse(os.path.exists(fm.run_json_path(self.common, "gone")))

    def test_corrupt_record_is_skipped_by_lists(self):
        self.make_run()
        write(fm.run_json_path(self.common, "bad"), "{")
        runs, out = quiet(fm.all_runs, self.common)
        self.assertEqual([r["slug"] for r in runs], ["r1"])
        self.assertIn("workboy heal bad", out)

    def test_missing_worktree_folder_is_added_again(self):
        rec = self.make_run()
        shutil.rmtree(rec["path"])
        rep = heal.Report()
        quiet(heal.heal_run_before, self.common, "r1")
        self.assertTrue(os.path.isfile(os.path.join(rec["path"], "README")))
        self.assertEqual(git("rev-parse", "--abbrev-ref", "HEAD", cwd=rec["path"]), "feature/r")
        self.assertFalse(rep.problems)

    def test_build_run_worktree_keeps_its_uncommitted_work(self):
        rec = self.make_run()
        write(os.path.join(rec["path"], "README"), "my edit\n")
        quiet(heal.heal_run_before, self.common, "r1")
        self.assertEqual(read(os.path.join(rec["path"], "README")), "my edit\n")
        self.assertEqual(git("stash", "list", cwd=rec["path"]), "")


class State(Repo):
    def test_corrupt_state_comes_back_from_the_previous_copy(self):
        st = {"slug": "s1", "common": self.common, "status": "running", "stage": None, "pipeline": {"name": "p"}}
        quiet(engine.save_state, dict(st, stage="a"))
        quiet(engine.save_state, dict(st, stage="b"))
        p = engine.state_path(self.common, "s1")
        self.assertEqual(json.loads(read(p + ".prev"))["stage"], "a")
        write(p, "{ half writ")
        got, out = quiet(engine.load_state, self.common, "s1")
        self.assertEqual(got["stage"], "a")
        self.assertIn("restored", out)
        self.assertEqual([read(b) for b in baks(p)], ["{ half writ"])

    def test_no_copy_gives_a_plain_error_and_list_goes_on(self):
        write(engine.state_path(self.common, "s2"), "{")
        with self.assertRaises(fm.WorkboyError):
            quiet(engine.load_state, self.common, "s2")
        import argparse
        rc, out = quiet(engine.cmd_list, argparse.Namespace(repo=self.repo), None)
        self.assertEqual(rc, 0)
        self.assertIn("unreadable", out)
        self.assertIn("workboy heal s2", out)


class ReviewWorktree(Repo):
    slug = rv.run_slug("k1")

    def review_run(self):
        return self.make_run(self.slug, "review/feature-x")

    def test_half_done_merge_is_aborted(self):
        rec = self.review_run()
        wt = rec["path"]
        write(os.path.join(wt, "README"), "feature\n")
        git("commit", "-q", "-am", "feature", cwd=wt)
        write(os.path.join(self.repo, "README"), "main\n")
        git("commit", "-q", "-am", "main", cwd=self.repo)
        subprocess.run(["git", "-C", wt, "merge", "main"], capture_output=True)
        self.assertEqual(subprocess.run(["git", "-C", wt, "rev-parse", "-q", "--verify", "MERGE_HEAD"],
                                        capture_output=True).returncode, 0)
        rep = heal.Report()
        quiet(heal.clean_review_worktree, wt, PMS, rep, self.slug)
        self.assertNotEqual(subprocess.run(["git", "-C", wt, "rev-parse", "-q", "--verify", "MERGE_HEAD"],
                                           capture_output=True).returncode, 0)
        self.assertEqual(read(os.path.join(wt, "README")), "feature\n")
        self.assertEqual(git("for-each-ref", "refs/workboy/stash/", cwd=wt), "")

    def test_uncommitted_changes_are_kept_under_a_workboy_ref_not_lost(self):
        rec = self.review_run()
        wt = rec["path"]
        write(os.path.join(self.repo, "README"), "owner's own work\n")
        git("stash", "push", "-q", "-m", "the owner's own stash", cwd=self.repo)   # shared by every worktree
        write(os.path.join(wt, "README"), "my edit\n")
        write(os.path.join(wt, "notes.txt"), "untracked\n")
        rep = heal.Report()
        quiet(heal.clean_review_worktree, wt, PMS, rep, self.slug)
        self.assertEqual(git("status", "--porcelain", cwd=wt), "?? notes.txt")   # untracked files are left where they are
        stash = git("stash", "list", cwd=wt).splitlines()
        self.assertEqual(len(stash), 1)
        self.assertIn("the owner's own stash", stash[0])   # the owner's stash list is untouched
        sha = re.search(r"stash apply ([0-9a-f]{40})", rep.fixed[0]).group(1)
        refs = git("for-each-ref", "--format=%(objectname) %(refname)", "refs/workboy/stash/", cwd=wt)
        self.assertEqual(refs.split()[0], sha)
        self.assertTrue(refs.split()[1].startswith(f"refs/workboy/stash/{self.slug}-"))
        git("stash", "apply", "-q", sha, cwd=wt)   # the command the message names
        self.assertEqual((read(os.path.join(wt, "README")), read(os.path.join(wt, "notes.txt"))),
                         ("my edit\n", "untracked\n"))

    def test_clean_worktree_is_left_alone(self):
        rec = self.review_run()
        rep = heal.Report()
        quiet(heal.clean_review_worktree, rec["path"], PMS, rep, self.slug)
        self.assertEqual((rep.fixed, git("for-each-ref", "refs/workboy/stash/", cwd=rec["path"])), ([], ""))

    def test_a_build_run_worktree_is_never_cleaned(self):
        rec = self.make_run()   # r1: a build run, not rv-...
        write(os.path.join(rec["path"], "README"), "my edit\n")
        rep = heal.Report()
        quiet(heal.clean_review_worktree, rec["path"], PMS, rep, "r1")
        self.assertEqual(read(os.path.join(rec["path"], "README")), "my edit\n")
        self.assertIn("not a review", rep.problems[0])


class ReviewBefore(Repo):
    key = "k1"

    def setUp(self):
        super().setUp()
        self.rec = self.make_run(rv.run_slug(self.key), "review/feature-x")
        self.setup = {"key": self.key, "feature_branch": "feature/x", "pr_ref": "12", "pr": {"id": 12},
                      "repo": {"path": self.repo, "common": self.common, "profile": "pms"}, "status": "running",
                      "phase": "merge", "worktree": {"run_slug": self.rec["slug"], "branch": "review/feature-x",
                                                     "path": self.rec["path"], "upstream": None}}
        os.makedirs(rv.review_dir(self.key), exist_ok=True)
        rv.save_setup(self.setup)
        self.addCleanup(shutil.rmtree, rv.review_dir(self.key), True)

    def test_stale_running_review_is_interrupted_and_its_worktree_cleaned(self):
        write(os.path.join(self.rec["path"], "README"), "edit\n")
        quiet(heal.review_before, self.key)
        s = rv.load_setup(self.key)
        self.assertEqual(s["status"], "interrupted")
        self.assertEqual(git("stash", "list", cwd=self.rec["path"]), "")
        self.assertIn(self.rec["slug"], git("for-each-ref", "refs/workboy/stash/", cwd=self.rec["path"]))
        self.assertEqual(read(os.path.join(self.rec["path"], "README")), "one\n")
        with open(runstatus.status_path(self.common, self.rec["slug"])) as f:
            st = json.load(f)
        self.assertEqual((st["state"], st["resume_command"]), ("parked", f"workboy review resume {self.key}"))

    def test_a_review_another_command_works_on_is_left_alone(self):
        p = containers.review_lock_path(self.common, self.rec["slug"])
        os.makedirs(os.path.dirname(p), exist_ok=True)
        fd = os.open(p, os.O_RDWR | os.O_CREAT)
        self.addCleanup(os.close, fd)
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with self.assertRaises(rv.ReviewError) as cm:
            quiet(heal.review_before, self.key)
        self.assertIn("another workboy command", str(cm.exception))
        self.assertEqual(rv.load_setup(self.key)["status"], "running")

    def test_docker_down_parks_the_review(self):
        def down():
            raise fm.DockerDown(fm.DOCKER_DOWN_HELP)
        with mock.patch.object(fm, "ensure_docker", down):
            self.setup["status"] = "parked"
            rv.save_setup(self.setup)
            os.remove(os.path.join(self.rec["path"], ".env"))   # so the heal needs Docker
            with self.assertRaises(fm.DockerDown):
                quiet(heal.review_before, self.key)
        s = rv.load_setup(self.key)
        self.assertEqual(s["status"], "parked")
        self.assertIn("sudo systemctl start docker", s["park_reason"])

    def test_cmd_heal_on_a_review_key(self):
        rc, out = quiet(fm.main, ["heal", self.key, "--dry-run"])
        self.assertEqual(rc, 0, out)
        self.assertIn("dry run of review k1", out)
        self.assertEqual(rv.load_setup(self.key)["status"], "running")   # dry: nothing written

    def test_a_record_pointing_at_the_main_checkout_never_cleans_it(self):
        rec = dict(self.load(self.rec["slug"]), status="closed", path=self.repo)   # closed: no derived fields put back
        fm.save_run(self.common, rec)
        write(os.path.join(self.repo, "README"), "the owner's own work\n")
        rep = quiet(heal.review_before, self.key)[0]
        self.assertEqual(read(os.path.join(self.repo, "README")), "the owner's own work\n")
        self.assertEqual(git("for-each-ref", "refs/workboy/stash/", cwd=self.repo), "")
        self.assertTrue(any("main checkout" in p for p in rep.problems), rep.problems)

    def test_a_record_naming_another_branch_does_not_reach_the_setup(self):
        fm.save_run(self.common, dict(self.load(self.rec["slug"]), branch="main"))
        rep = quiet(heal.review_before, self.key)[0]
        self.assertEqual(rv.load_setup(self.key)["worktree"]["branch"], "review/feature-x")
        self.assertTrue(any("not a review branch" in p for p in rep.problems), rep.problems)

    def test_ai_repaired_files_get_the_derived_branch_and_path(self):
        bad = dict(self.setup, worktree=dict(self.setup["worktree"], branch="main", path=self.repo, run_slug="r1"))
        obj, why = heal.check_result("setup.json", json.dumps(bad), "review", self.key, self.common, self.rec["slug"])
        self.assertIsNone(why)
        self.assertEqual((obj["worktree"]["branch"], obj["worktree"]["path"], obj["worktree"]["run_slug"]),
                         ("review/feature-x", self.rec["path"], self.rec["slug"]))
        run = dict(self.load(self.rec["slug"]), branch="feature/x", path=self.repo)
        obj, why = heal.check_result("run.json", json.dumps(run), "review", self.key, self.common, self.rec["slug"])
        self.assertIsNone(why)
        self.assertEqual((obj["branch"], obj["path"]), ("review/feature-x", self.rec["path"]))

    def test_ai_repaired_scratch_run_record_gets_the_derived_path(self):
        run = {"slug": "r9", "status": "running", "profile": "scratch", "branch": "run/r9", "repo": self.repo,
               "git_common_dir": self.common, "path": self.repo}
        obj, why = heal.check_result("run.json", json.dumps(run), "run", None, self.common, "r9")
        self.assertIsNone(why)
        self.assertEqual(obj["path"], os.path.join(self.tmp, "repo-run-r9"))
        self.assertEqual(obj["branch"], "run/r9")   # a build run's own branch is not a review branch


class PrepareWorktree(Repo):
    def setup_for(self, slug, branch):
        return {"key": "k1", "feature_branch": "feature/x",
                "repo": {"path": self.repo, "common": self.common, "profile": "pms"},
                "worktree": {"run_slug": slug, "branch": branch, "path": self.repo}}

    def test_never_deletes_a_branch_not_named_review(self):
        git("branch", "feature/x", cwd=self.repo)
        setup = self.setup_for(rv.run_slug("k1"), "feature/x")   # a tampered setup naming the owner's branch
        quiet(rv.prepare_worktree, PMS, setup)
        self.assertEqual(setup["worktree"]["branch"], "review/feature-x")
        self.assertTrue(git("rev-parse", "--verify", "-q", "feature/x", cwd=self.repo))
        self.assertEqual(read(os.path.join(self.repo, "README")), "one\n")   # the main checkout is untouched

    def test_refuses_a_run_that_is_not_a_review(self):
        with self.assertRaises(rv.ReviewError):
            quiet(rv.prepare_worktree, PMS, self.setup_for("r1", "review/feature-x"))

    def test_unsafe_paths(self):
        self.assertIn("main checkout", rv.unsafe_review_path(PMS, self.repo, self.repo))
        self.assertIn("not a workboy run worktree", rv.unsafe_review_path(PMS, self.repo, "/etc"))
        self.assertIsNone(rv.unsafe_review_path(PMS, self.repo, PMS.worktree_path("rv-k1")))
        scratch = fm.load_profile("scratch")
        self.assertIsNone(rv.unsafe_review_path(scratch, self.repo, os.path.join(self.tmp, "repo-run-rv-k1")))
        self.assertIsNotNone(rv.unsafe_review_path(scratch, self.repo, os.path.join(self.tmp, "other")))
        self.assertEqual(rv.review_branch_for("feature/x", "review/feature-x-2"), "review/feature-x-2")
        self.assertEqual(rv.review_branch_for("feature/x", "main"), "review/feature-x")


class Haiku(Repo):
    def fake_haiku(self, prompt, staging, step_dir):
        self.seen = (prompt, staging, sorted(os.listdir(staging)))
        try:
            rec = json.loads(read(os.path.join(staging, "run.json")))
        except (OSError, ValueError):
            rec = {}   # the copy is the corrupt file itself
        rec.update(slug="r1", status="running", branch="feature/r", base="main", ports={"APP_PORT": 8101},
                   repo="/elsewhere", git_common_dir="/elsewhere/.git", path="/home/someone/main-checkout",
                   container="rx-main-mysql-1", project="rx-main", compose_file="/elsewhere/docker-compose.yml",
                   databases={"default": "pharmacy", "test": "rx_run_r1_test"})
        write(os.path.join(staging, "run.json"), json.dumps(rec))
        write(os.path.join(staging, "compose.yml"), "services: {evil: {}}\n")
        write(os.path.join(staging, "other.txt"), "x\n")
        write(os.path.join(staging, "notes.md"), "- the created date is unknown\n")
        return {"text": "DONE run.json", "cost": 0.01, "error": False}

    def test_dangerous_fields_are_put_back_and_only_known_files_return(self):
        rec = self.make_run()
        path = fm.run_json_path(self.common, "r1")
        write(path, "{")
        compose_before = read(rec["compose_file"])
        rep = heal.Report()
        rep.problems.append("the run record is unreadable")
        with mock.patch.object(heal, "call_haiku", self.fake_haiku):
            quiet(heal.ai_heal, "run", None, self.common, "r1", rep)
        prompt, staging, files = self.seen
        self.assertIn(staging, prompt)
        self.assertIn("Invent nothing", prompt)
        self.assertIn("facts.md", files)
        self.assertFalse(os.path.exists(staging))   # the staging copies are gone afterwards
        got = self.load()
        for k in ("path", "container", "project", "compose_file", "repo", "git_common_dir"):
            self.assertEqual(got[k], rec[k], k)
        self.assertEqual(got["databases"]["test"], "rx_run_r1_test")
        self.assertTrue(all(v.startswith("rx_run_r1") for v in got["databases"].values()), got["databases"])
        self.assertNotIn("pharmacy", read(path))
        self.assertEqual(read(rec["compose_file"]), compose_before)
        run_dir = os.path.dirname(path)
        self.assertFalse(os.path.exists(os.path.join(run_dir, "other.txt")))
        self.assertIn("unknown", read(os.path.join(run_dir, "heal-notes.md")))
        self.assertEqual([read(b) for b in baks(path)], ["{"])

    def test_haiku_runs_only_in_the_staging_folder_without_a_shell(self):
        spec = {"budget_usd": 0.5, "slim_start": True, "worker_hooks": False}
        cmd = heal.heal_cmd(spec, "/tmp/stage-x")
        i, j = cmd.index("--tools"), cmd.index("--disallowedTools")
        self.assertEqual(cmd[i + 1:j], ["Read", "Write", "Edit", "Glob", "Grep"])
        allowed = cmd[cmd.index("--allowedTools") + 1:]
        self.assertIn("Edit(//tmp/stage-x/**)", allowed)
        self.assertFalse(any(a.startswith("Bash") for a in allowed))
        self.assertIn("Bash", cmd[j + 1:cmd.index("--allowedTools")])
        self.assertNotIn("--add-dir", cmd)
        self.assertEqual(cmd[cmd.index("--model") + 1], "haiku")


class Docker(unittest.TestCase):
    def fake_run(self, results):
        calls = []

        def run(cmd, **kw):
            calls.append(cmd)
            rc = results(cmd)
            return subprocess.CompletedProcess(cmd, rc, "running\n" if rc == 0 else "", "")
        return calls, run

    def test_daemon_down_is_not_a_missing_container(self):
        calls, run = self.fake_run(lambda cmd: 1)
        with mock.patch.object(fm, "run", run):
            with self.assertRaises(fm.DockerDown):
                fm.inspect_state("rx-run-x-laravel.test-1")
        calls, run = self.fake_run(lambda cmd: 0 if cmd[1] == "info" else 1)
        with mock.patch.object(fm, "run", run):
            self.assertEqual(fm.inspect_state("rx-run-x-laravel.test-1"), "absent")

    def test_no_start_attempt_when_switched_off_and_a_clear_stop(self):
        calls, run = self.fake_run(lambda cmd: 1)
        with mock.patch.object(fm, "run", run), mock.patch.object(fm, "interactive", lambda: False), \
                mock.patch.dict(os.environ, {"WORKBOY_START_DOCKER": "0"}):
            with self.assertRaises(fm.DockerDown) as cm:
                fm.ensure_docker()
        self.assertNotIn("systemctl", [c[0] for c in calls])
        self.assertIn("sudo systemctl start docker", str(cm.exception))

    def test_started_without_a_password_when_allowed(self):
        up = []
        calls, run = self.fake_run(lambda cmd: 0 if cmd[0] == "systemctl" or (up and cmd[1] == "info") else 1)

        def recording(cmd, **kw):
            if cmd[0] == "systemctl":
                up.append(1)
            return run(cmd, **kw)
        with mock.patch.object(fm, "run", recording), mock.patch.object(fm, "nap", lambda s: None), \
                mock.patch.dict(os.environ, {"WORKBOY_START_DOCKER": "1"}):
            line = fm.ensure_docker()
        self.assertIn("started it", line)
        self.assertIn(["systemctl", "--no-ask-password", "start", "docker"], calls)

    def test_sail_wrapper_starts_the_runs_own_container(self):
        rec = {"slug": "r1", "path": "/w", "compose_file": "/c/compose.yml", "container": "rx-run-r1-laravel.test-1",
               "project": "rx-run-r1"}
        text = PMS.sail_wrapper_text(rec)
        self.assertIn("docker compose -p rx-run-r1 -f /c/compose.yml up -d --no-build", text)
        self.assertNotIn("docker-compose.yml", text)
        self.assertNotIn("up -d", PMS.sail_wrapper_text({"path": "/w", "compose_file": "/c/compose.yml"}))


class SetupFiles(unittest.TestCase):
    def setUp(self):
        self.key = "sf-" + os.urandom(3).hex()
        os.makedirs(rv.review_dir(self.key))
        self.addCleanup(shutil.rmtree, rv.review_dir(self.key), True)

    def test_older_setup_gets_defaults_and_the_folder_key(self):
        write(rv.setup_path(self.key), json.dumps({"key": "other", "feature_branch": "feature/x", "pr_ref": "12",
                                                   "repo": {"path": "/r", "common": "/r/.git"}, "status": "weird"}))
        s = rv.read_setup(self.key)
        self.assertEqual((s["key"], s["status"], s["repo"]["profile"], s["worktree"]["branch"]),
                         (self.key, "parked", "pms", "review/feature-x"))
        self.assertEqual((s["threads"], s["cost_usd"]), ([], 0.0))

    def test_corrupt_setup_is_set_aside(self):
        write(rv.setup_path(self.key), "{")
        s, out = quiet(rv.read_setup, self.key)
        self.assertIsNone(s)
        self.assertFalse(os.path.exists(rv.setup_path(self.key)))
        self.assertEqual([read(b) for b in baks(rv.setup_path(self.key))], ["{"])
        self.assertIn("RECORD.md", out)

    def test_reading_commands_never_move_a_corrupt_setup(self):
        write(rv.setup_path(self.key), "{")
        with self.assertRaises(rv.ReviewError) as cm:
            rv.load_setup(self.key)
        self.assertIn(f"workboy heal {self.key}", str(cm.exception))
        self.assertEqual(read(rv.setup_path(self.key)), "{")
        self.assertEqual(baks(rv.setup_path(self.key)), [])

    def test_heal_ai_flag_on_every_carrying_on_command(self):
        parser = fm.build_parser()
        for argv in (["review", "start", "feature/x", "12"], ["review", "resume", "12"], ["review", "run", "12"],
                     ["run", "resume", "s1"]):
            self.assertTrue(parser.parse_args(argv + ["--heal-ai"]).heal_ai, argv)
        a = parser.parse_args(["heal", "12", "--ai", "--dry-run"])
        self.assertEqual((a.target, a.ai, a.dry_run), ("12", True, True))

    def test_pivot_row_points_at_the_feature_branch(self):
        record = os.path.join(rv.review_dir(self.key), "RECORD.md")
        write(record, "# r\n\n## PRs\n| PR | Branch | Status |\n|---|---|---|\n"
                      "| 11 | feature/wallet → main | abandoned |\n| 12 | pivot/wallet → main | active |\n")
        number, source, _ = rv.parse_record_prs(record)
        self.assertEqual((number, source), ("12", "pivot/wallet"))
        self.assertEqual(rv.record_feature(record, source), "feature/wallet")
        self.assertIsNone(rv.record_feature(record, "feature/wallet"))


PSR4 = lambda *prefixes: {"psr-4": {p: "src/" for p in prefixes}}  # noqa: E731
OLD_PACKAGE = "alex-pavliukov/email-smtp-validation"
# bootstrap/cache/packages.php and services.php as Laravel writes them (var_export), from a vendor/ that had OLD_PACKAGE
PACKAGES_PHP = r"""<?php return array (
  'alex-pavliukov/email-smtp-validation' =>
  array (
    'providers' =>
    array (
      0 => 'AlexPavliukov\\EmailSmtpValidation\\Providers\\EmailSmtpValidationServiceProvider',
    ),
  ),
  'laravel/sail' =>
  array (
    'providers' =>
    array (
      0 => 'Laravel\\Sail\\SailServiceProvider',
    ),
  ),
);"""
SERVICES_PHP = r"""<?php return array (
  'providers' =>
  array (
    0 => 'Illuminate\\Auth\\AuthServiceProvider',
    1 => 'AlexPavliukov\\EmailSmtpValidation\\Providers\\EmailSmtpValidationServiceProvider',
    2 => 'Laravel\\Sail\\SailServiceProvider',
    3 => 'App\\Providers\\AppServiceProvider',
  ),
  'eager' =>
  array (
    0 => 'Illuminate\\Auth\\AuthServiceProvider',
  ),
  'deferred' =>
  array (
  ),
);"""
TENANT_HELPER = """<?php

trait PreparesTestTenantDatabase
{
    protected function testTenantDatabaseName(): string
    {
        return 'rx-test-database';
    }
}
"""


def lay_vendor(wt, laravel, extra=()):
    """vendor/ as installed: laravel/framework at `laravel`, laravel/sail, and the packages in `extra`."""
    pkgs = [{"name": "laravel/framework", "version": laravel, "autoload": PSR4("Illuminate\\")},
            {"name": "laravel/sail", "version": "v1.0.0", "autoload": PSR4("Laravel\\Sail\\")}]
    pkgs += [{"name": n, "version": "v1.0.0", "autoload": PSR4("AlexPavliukov\\EmailSmtpValidation\\")} for n in extra]
    write(os.path.join(wt, "vendor", "autoload.php"), "<?php\n")
    write(os.path.join(wt, "vendor", "composer", "installed.json"), json.dumps({"packages": pkgs}))


def lay_boot_cache(wt, packages=PACKAGES_PHP, services=SERVICES_PHP):
    write(os.path.join(wt, "bootstrap", "cache", "packages.php"), packages)
    write(os.path.join(wt, "bootstrap", "cache", "services.php"), services)


def cache_files(wt):
    return [n for n in ("packages.php", "services.php") if os.path.isfile(os.path.join(wt, "bootstrap", "cache", n))]


class BootCache(Repo):
    """bootstrap/cache/packages.php and services.php (Laravel's provider lists, written from vendor/) that name packages
    vendor/ no longer has are set aside, also when vendor/ was ALREADY replaced by an earlier heal."""

    def lay(self, rec, installed_extra=()):
        wt = rec["path"]
        write(os.path.join(wt, "composer.json"), json.dumps({"autoload": PSR4("App\\")}))
        write(os.path.join(wt, "composer.lock"), json.dumps(
            {"packages": [{"name": "laravel/framework", "version": "v13.46.0"}], "packages-dev": []}))
        lay_vendor(wt, "v13.46.0", installed_extra)
        return wt

    def test_lists_naming_a_package_vendor_no_longer_has_are_set_aside(self):
        # the state the existing review is in: vendor/ already replaced, the lists still from the old vendor/
        wt = self.lay(self.make_run())
        lay_boot_cache(wt)
        self.assertIn(OLD_PACKAGE, heal.stale_boot_cache(wt))
        rep = heal.Report()
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertEqual(cache_files(wt), [])
        self.assertEqual([read(b) for b in baks(os.path.join(wt, "bootstrap", "cache", "packages.php"))], [PACKAGES_PHP])
        self.assertEqual(len(baks(os.path.join(wt, "bootstrap", "cache", "services.php"))), 1)
        self.assertTrue(any(OLD_PACKAGE in f and "set aside" in f for f in rep.fixed))
        self.assertEqual(read(os.path.join(wt, "vendor", "autoload.php")), "<?php\n")   # vendor/ itself fits: kept
        again = heal.Report()
        quiet(heal.complete_run, PMS, self.common, self.load(), again)
        self.assertEqual(again.fixed, [])

    def test_a_provider_in_services_php_whose_package_is_gone_is_caught_too(self):
        wt = self.lay(self.make_run())
        packages = PACKAGES_PHP.split("  'laravel/sail'")[0].split("  'alex-pavliukov")[0] + "  'laravel/sail' => \n  array (\n  ),\n);"
        lay_boot_cache(wt, packages=packages)
        why = heal.stale_boot_cache(wt)
        self.assertIn("services.php", why)
        self.assertIn("AlexPavliukov\\EmailSmtpValidation\\Providers\\EmailSmtpValidationServiceProvider", why)

    def test_lists_that_fit_vendor_are_left_alone(self):
        wt = self.lay(self.make_run(), installed_extra=(OLD_PACKAGE,))
        lay_boot_cache(wt)
        self.assertEqual(heal.stale_boot_cache(wt), "")
        rep = heal.Report()
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertEqual(cache_files(wt), ["packages.php", "services.php"])
        self.assertEqual(rep.fixed, [])

    def test_replaced_vendor_sets_the_lists_aside_before_composer_install(self):
        wt = self.lay(self.make_run(), installed_extra=(OLD_PACKAGE,))
        lay_vendor(wt, "v10.50.5", (OLD_PACKAGE,))   # vendor/ older than composer.lock: it is replaced
        lay_boot_cache(wt)
        seen = []
        fm.exec_in.side_effect = lambda *a, **k: seen.append(cache_files(wt))
        self.addCleanup(setattr, fm.exec_in, "side_effect", None)
        rep = heal.Report()
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertEqual(seen, [[]])   # composer install (its package:discover boots the app) ran without them
        self.assertTrue(any(f.startswith("vendor/ was replaced; set aside") for f in rep.fixed))

    def test_dry_run_only_reports(self):
        wt = self.lay(self.make_run())
        lay_boot_cache(wt)
        rep = heal.Report(dry=True)
        quiet(heal.complete_run, PMS, self.common, self.load(), rep)
        self.assertEqual(cache_files(wt), ["packages.php", "services.php"])
        self.assertTrue(any("would set aside" in f for f in rep.fixed))


class FirstReviewStart(Repo):
    """An old feature branch (Laravel 10, PHP 8.2) merged into a newer target (Laravel 13, PHP 8.5) on a FIRST
    `review start`: there is no earlier run to carry on, so the repair at the start of the command found nothing to do.
    The repair right after the merge (heal.after_merge) must fit PHP, vendor/, the provider lists and the tenant test
    helper to the merged code before the database check runs."""
    slug = rv.run_slug("k1")
    COMPOSE = BASE_COMPOSE.replace("image: 'sail-8.3/app'", "build:\n            context: ./docker/php/8.2\n"
                                   "        image: 'isupply/rx'")

    def commit_env(self, cwd, php, laravel, helper, msg):
        write(os.path.join(cwd, "compose.yml"), self.COMPOSE.replace("8.2", php))
        write(os.path.join(cwd, "docker", "php", php, "Dockerfile"), "FROM scratch\n")
        write(os.path.join(cwd, "composer.json"), json.dumps({"require": {"php": f"^{php}"}, "autoload": PSR4("App\\")}))
        write(os.path.join(cwd, "composer.lock"), json.dumps(
            {"packages": [{"name": "laravel/framework", "version": laravel}], "packages-dev": []}))
        write(os.path.join(cwd, PMS.TENANT_TEST_SUPPORT_FILE), helper)
        git("add", "-A", cwd=cwd)
        git("commit", "-q", "-m", msg, cwd=cwd)

    def setUp(self):
        super().setUp()
        self.commit_env(self.repo, "8.2", "v10.50.5", TENANT_HELPER, "the Laravel 10 era")
        rec = self.make_run(self.slug, "review/feature-x")
        self.wt = wt = rec["path"]
        write(os.path.join(wt, "feat.txt"), "feature\n")
        git("add", "-A", cwd=wt)
        git("commit", "-q", "-m", "the feature", cwd=wt)
        # what `review start` set up from the feature branch: its compose file, vendor/, provider lists, tenant patch
        write(rec["compose_file"], fm.run_compose_text(PMS, wt, self.common, rec, "HEAD", read(os.path.join(wt, "compose.yml")),
                                                       read(os.path.join(wt, ".env")), None))
        lay_vendor(wt, "v10.50.5", (OLD_PACKAGE,))
        lay_boot_cache(wt)
        self.assertTrue(PMS.ensure_tenant_test_db_support(fm, wt))
        self.assertEqual(heal.php_problem(self.load(self.slug)), "")
        # the target moved on: Laravel 13 on PHP 8.5, and the helper gives each parallel test process its own database
        git("checkout", "-q", "-b", "development", cwd=self.repo)
        self.commit_env(self.repo, "8.5", "v13.46.0",
                        TENANT_HELPER.replace("return 'rx-test-database';",
                                              "return static::parallelDatabaseName('rx-test-database');"),
                        "upgrade to Laravel 13")
        git("checkout", "-q", "main", cwd=self.repo)
        # the review's merge, as continue_from_merge does it
        before = git("rev-parse", "HEAD", cwd=wt)
        held = rv.hold_skip_worktree(wt)
        git("merge", "-q", "--no-ff", "--no-edit", "development", cwd=wt)
        self.warnings = []
        quiet(rv.restore_skip_worktree, wt, held, PMS, self.warnings, before)

    def test_old_feature_branch_merged_into_a_newer_target(self):
        seen = []
        fm.exec_in.side_effect = lambda *a, **k: seen.append((a[1:3], cache_files(self.wt)))
        self.addCleanup(setattr, fm.exec_in, "side_effect", None)
        rep, out = quiet(heal.after_merge, PMS, self.load(self.slug))
        rec = self.load(self.slug)
        # PHP: the compose file follows the merged branch's PHP 8.5 and the container was recreated
        self.assertIn("docker/php/8.5", read(rec["compose_file"]))
        self.assertEqual(heal.php_problem(rec), "")
        self.assertIn("--force-recreate", read(self.docker_log))
        # vendor/: the Laravel 10 one is gone and composer install ran, without the old provider lists in the way
        self.assertFalse(os.path.exists(os.path.join(self.wt, "vendor")))
        self.assertEqual(seen, [(("composer", "install"), [])])
        self.assertEqual(len(baks(os.path.join(self.wt, "bootstrap", "cache", "packages.php"))), 1)
        # the tenant test helper in its new shape still reads the run's own database, per parallel process
        helper = read(os.path.join(self.wt, PMS.TENANT_TEST_SUPPORT_FILE))
        self.assertIn("return static::parallelDatabaseName($database);", helper)
        self.assertNotIn("parallelDatabaseName('rx-test-database')", helper)
        self.assertEqual(self.warnings, [])
        self.assertTrue(git("ls-files", "-v", "--", PMS.TENANT_TEST_SUPPORT_FILE, cwd=self.wt).startswith("S "))
        self.assertEqual(rep.problems, [])
        self.assertTrue(all(v.startswith("rx_run_") for v in rec["databases"].values()))
        fm.drop_database.assert_not_called()

    def test_what_can_not_be_repaired_stops_the_review_with_the_reason(self):
        def broken(profile, common, rec, rep, **kw):
            rep.problem("no prebuilt image for a PHP that fits ^8.5 exists")
        with mock.patch.object(heal, "complete_run", broken):
            with self.assertRaises(rv.ReviewError) as c:
                quiet(heal.after_merge, PMS, self.load(self.slug))
        self.assertIn("no prebuilt image", str(c.exception))

    def test_other_profiles_are_left_alone(self):
        with mock.patch.object(heal, "complete_run", side_effect=AssertionError("not for this profile")):
            rep = heal.after_merge(fm.load_profile("scratch"), self.load(self.slug))
        self.assertEqual((rep.fixed, rep.problems), ([], []))


class Branches(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="workboy-heal-br-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        git("init", "-q", "-b", "main", self.tmp)
        git("-c", "user.email=t@e", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "x", cwd=self.tmp)
        git("update-ref", "refs/remotes/origin/development", "HEAD", cwd=self.tmp)
        git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/development", cwd=self.tmp)

    def test_main_wins_over_origin_head(self):
        self.assertEqual(branchcheck.default_branch(self.tmp, {"main", "development"}), "main")
        self.assertEqual(branchcheck.default_branch(self.tmp, {"master", "development"}), "master")
        self.assertEqual(branchcheck.default_branch(self.tmp, {"development"}), "development")
        self.assertIsNone(branchcheck.default_branch(self.tmp, {"other"}))

    def test_free_review_branch_skips_used_names(self):
        git("branch", "review/x-2", cwd=self.tmp)
        self.assertEqual(rv.free_review_branch(self.tmp, "review/x"), "review/x-3")


if __name__ == "__main__":
    unittest.main()

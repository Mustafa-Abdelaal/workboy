"""Tests of `workboy tool`: argument rules, the lock, memory maths, the PMS commands (with Docker faked), ledger and rule files."""

import io
import contextlib
import os
import shutil
import stat
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import workboy  # noqa: E402
import tooling  # noqa: E402

pms = workboy.load_profile("pms")
scratch = workboy.load_profile("scratch")

LEDGER = """# Invoice Commission Total per Insurance Company — Test Ledger

**Status:** Approved 2026-11-23, amended 2026-11-26 for bugs 16643 and 16644
**Feature doc:** `docs/feature/insurance-company-invoice-commission-total.md`
**Suite:** `tests/Tenant/InsuranceCommissionTotal/` (sale → sync → landlord screens runs on both DBs, so `BaseTenantTestCase`) and `tests/Landlord/Http/MedicalInsuranceCompanyCommissionTotalSettingTest.php` for the landlord form rows
**Browser suite:** `tests/e2e/specs/medical-insurance-companies/happy-path.spec.js` and `tests/e2e/specs/pos/insurance-happy-path.spec.js` (the `UI: yes` rows)
**Group prefix:** `commission-total`

## Scope
"""


class ArgRules(unittest.TestCase):
    def test_test_needs_a_narrowing_argument(self):
        for args in ([], ["--stop-on-failure"], ["--compact"]):
            self.assertIn("refusing", tooling.test_args_problem(args))

    def test_test_accepts_group_filter_or_path(self):
        for args in (["--group=x"], ["--filter=Foo"], ["--group", "x"], ["tests/Unit/FooTest.php"], ["./tests/Tenant/A/"],
                     ["--filter=Foo", "tests/Unit/FooTest.php", "--stop-on-failure"]):
            self.assertIsNone(tooling.test_args_problem(args), args)

    def test_test_refuses_parallel_suite_and_other_paths(self):
        for args in (["--group=x", "--parallel"], ["--parallel=4", "tests/Unit/A.php"], ["--testsuite=Tenant"],
                     ["app/Models/User.php"], ["tests"], ["tests/../app/X.php"], ["--group=x", "--env=local"], ["--group"]):
            self.assertIsNotNone(tooling.test_args_problem(args), args)

    def test_artisan_allow_list(self):
        for ok in (["make:model", "Foo"], ["make:migration", "x"], ["route:list", "--path=a"]):
            self.assertIsNone(tooling.artisan_problem(ok))
        for bad in ([], ["migrate"], ["migrate:fresh"], ["tinker"], ["db:seed"], ["--env=x", "make:model"], ["route:cache"],
                    ["make"], ["cache:clear"]):
            self.assertIsNotNone(tooling.artisan_problem(bad), bad)

    def test_pint_and_phpstan_arguments(self):
        self.assertIsNone(tooling.pint_problem(["--test"]))
        self.assertIsNotNone(tooling.pint_problem(["app/"]))
        self.assertIsNone(tooling.phpstan_problem(["app/Models"]))
        for bad in ("--generate-baseline", "--generate-baseline=x.neon", "-c", "--configuration=x", "--memory-limit=9G"):
            self.assertIsNotNone(tooling.phpstan_problem([bad]), bad)


class Maths(unittest.TestCase):
    def test_phpstan_workers(self):
        f = tooling.phpstan_workers
        self.assertEqual([f(m) for m in (500, 2000, 2535, 2536, 4072, 4073, 9000, 40000)], [1, 1, 1, 1, 2, 2, 4, 4])
        self.assertEqual(f(1000 + 3 * 1536), 3)

    def test_meminfo(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            f.write("MemTotal: 1 kB\nMemAvailable:    3145728 kB\n")
        self.assertEqual(tooling.mem_available_mb(f.name), 3072)

    def test_memory_wait_then_fail_names_command(self):
        t = [0.0]
        with mock.patch.object(tooling, "mem_available_mb", return_value=500):
            with self.assertRaises(tooling.ToolError) as cm:
                tooling.wait_for_memory(2000, 60, "/run/bin/test tests/x.php", sleep=lambda s: t.__setitem__(0, t[0] + s),
                                        clock=lambda: t[0], say=lambda m: None)
        self.assertIn("/run/bin/test tests/x.php", str(cm.exception))
        self.assertIn("500 MB", str(cm.exception))

    def test_memory_wait_returns_when_enough(self):
        seq = iter([100, 100, 2500])
        with mock.patch.object(tooling, "mem_available_mb", side_effect=lambda *_: next(seq)):
            self.assertEqual(tooling.wait_for_memory(2000, 600, "x", sleep=lambda s: None, say=lambda m: None), 2500)


class StartGate(unittest.TestCase):
    """The start gate of tests and PHPStan: free memory AND a calm CPU, no end date unless a limit is given."""

    def gate(self, mems, loads, cpus=4, wait_s=None, max_load=0.75):
        t = [0.0]
        said, slept = [], []
        mem = iter(mems)
        load = iter(loads)

        def sleep(s):
            slept.append(s)
            t[0] += s
        with mock.patch.object(tooling, "mem_available_mb", side_effect=lambda *_: next(mem)):
            got = tooling.wait_for_start(2000, max_load, "/run/bin/test --group=x", wait_s=wait_s, loadavg=lambda: next(load),
                                         cpus=lambda: cpus, sleep=sleep, clock=lambda: t[0], say=said.append)
        return got, said, slept, t[0]

    def test_waits_until_both_memory_and_load_are_fine(self):
        # memory first short, then load too high (4.0 on 4 cores = 1.0 per core), then both fine
        got, said, slept, _ = self.gate([500, 3000, 3000], [0.5, 4.0, 2.9])
        self.assertEqual(got, 3000)
        self.assertEqual(slept, [15.0, 15.0])                    # polls every 15 s
        self.assertIn("free memory 500 MB, need 2000 MB", said[0])
        self.assertIn("no time limit", said[0])
        self.assertIn("start gate open", said[-1])

    def test_load_alone_blocks_and_the_status_line_comes_once_a_minute(self):
        n = 40                                                   # 40 polls of 15 s = 10 minutes busy
        got, said, _, elapsed = self.gate([3000] * (n + 1), [8.0] * n + [1.0], cpus=8)
        self.assertEqual(got, 3000)
        self.assertEqual(elapsed, n * 15.0)
        waits = [s for s in said if s.startswith("waiting to start")]
        self.assertEqual(len(waits), 10)                         # one line per minute, not one per poll
        self.assertIn("load per core 1.00 (8.00 on 8 cores), need at most 0.75", waits[0])
        self.assertIn("waited 0s", waits[0])
        self.assertIn("waited 60s", waits[1])

    def test_no_end_date_by_default(self):
        n = 3000                                                 # 12.5 hours of a full machine: never gives up
        got, _, _, elapsed = self.gate([100] * n + [2500], [0.0] * (n + 1))
        self.assertEqual(got, 2500)
        self.assertGreater(elapsed, 12 * 3600)

    def test_an_explicit_limit_still_fails_and_names_the_command(self):
        with self.assertRaises(tooling.ToolError) as cm:
            self.gate([3000] * 100, [9.0] * 100, cpus=1, wait_s=60)
        msg = str(cm.exception)
        self.assertIn("after waiting 60s", msg)
        self.assertIn("load per core 9.00", msg)
        self.assertIn("/run/bin/test --group=x", msg)

    def test_problem_text_is_pure(self):
        self.assertEqual(tooling.start_gate_problem(2000, 2000, 3.0, 4, 0.75), "")
        self.assertEqual(tooling.start_gate_problem(2000, 2000, 99.0, 4, None), "")   # load check off
        self.assertIn("free memory", tooling.start_gate_problem(10, 2000, 0.0, 4, 0.75))

    def test_conf_limit_and_number(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("WORKBOY_MEM_WAIT_S", None)
            self.assertIsNone(tooling.conf_limit("MEM_WAIT_S"))
            os.environ["WORKBOY_MEM_WAIT_S"] = "30"
            self.assertEqual(tooling.conf_limit("MEM_WAIT_S"), 30.0)
            os.environ["WORKBOY_MAX_LOAD_PER_CORE"] = "1.5"
            self.assertEqual(tooling.conf_number("MAX_LOAD_PER_CORE", 0.75), 1.5)
            os.environ["WORKBOY_MAX_LOAD_PER_CORE"] = "high"
            with self.assertRaises(tooling.ToolError):
                tooling.conf_number("MAX_LOAD_PER_CORE", 0.75)

    def test_real_load_and_cpu_readers(self):
        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            f.write("2.50 1.00 0.50 1/100 42\n")
        self.assertEqual(tooling.load_1min(f.name), 2.5)
        self.assertGreaterEqual(tooling.cpu_count(), 1)


class LockCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="workboy-lock-")
        self.path = os.path.join(self.tmp, "sub", "t.lock")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_second_caller_waits_then_gets_it(self):
        first = tooling.acquire_lock(self.path, 1)
        got = {}

        def second():
            got["fd"] = tooling.acquire_lock(self.path, 10, say=lambda m: got.setdefault("said", m), interval=0.05)

        th = threading.Thread(target=second)
        th.start()
        time.sleep(0.3)
        self.assertNotIn("fd", got)
        tooling.release_lock(first)
        th.join(5)
        self.assertIn("fd", got)
        self.assertIn("waiting", got["said"])
        tooling.release_lock(got["fd"])

    def test_times_out_with_clear_message(self):
        first = tooling.acquire_lock(self.path, 1)
        try:
            with self.assertRaises(tooling.ToolError) as cm:
                tooling.acquire_lock(self.path, 0.2, say=lambda m: None, interval=0.05)
            self.assertIn("another test run holds the machine-wide test lock", str(cm.exception))
            self.assertIn("gave up", str(cm.exception))
        finally:
            tooling.release_lock(first)

    def test_no_limit_waits_as_long_as_it_takes(self):
        first = tooling.acquire_lock(self.path, 1)
        t = [0.0]
        said = []

        def sleep(s):
            t[0] += s
            if t[0] >= 3 * 3600:       # the other run lets go after three hours
                tooling.release_lock(first)
        fd = tooling.acquire_lock(self.path, None, sleep=sleep, clock=lambda: t[0], say=said.append)
        tooling.release_lock(fd)
        self.assertGreaterEqual(t[0], 3 * 3600)
        self.assertEqual(len(said), 180)                        # one status line a minute
        self.assertIn("no time limit", said[0])

    def test_wait_until_without_limit_and_status_once_a_minute(self):
        t = [0.0]
        said = []
        busy = iter(["busy"] * 720 + [""])                       # an hour of 5 s polls
        tooling.wait_until(lambda: next(busy), None, "x", sleep=lambda s: t.__setitem__(0, t[0] + s), clock=lambda: t[0],
                           say=said.append)
        self.assertEqual(t[0], 3600)
        self.assertEqual(len(said), 60)

    def test_wait_until_busy_then_free(self):
        seq = iter(["busy", "busy", ""])
        tooling.wait_until(lambda: next(seq), 100, "x", sleep=lambda s: None, say=lambda m: None)
        with self.assertRaises(tooling.ToolError):
            t = [0.0]
            tooling.wait_until(lambda: "busy", 10, "another test process is running", sleep=lambda s: t.__setitem__(0, t[0] + s),
                               clock=lambda: t[0], say=lambda m: None)


class FakePms(unittest.TestCase):
    """`workboy tool` on PMS with Docker, git and the gate replaced by fakes."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="workboy-tools-")
        self.env = mock.patch.dict(os.environ, {"WORKBOY_STATE_DIR": os.path.join(self.tmp, "state")})
        self.env.start()
        common = os.path.join(self.tmp, "repo", ".git")
        os.makedirs(os.path.join(common, "workboy", "runs", "t1"))
        self.compose = os.path.join(common, "workboy", "runs", "t1", "compose.yml")
        with open(self.compose, "w") as f:
            f.write(f"volumes:\n  - {common}:{common}\n")
        self.rec = {"slug": "t1", "profile": "pms", "status": "running", "repo": os.path.join(self.tmp, "repo"),
                    "git_common_dir": common, "path": os.path.join(self.tmp, "wt"), "base": "origin/main", "project": "rx-run-t1",
                    "compose_file": self.compose, "container": "rx-run-t1-laravel.test-1", "service": "laravel.test",
                    "exec_user": "sail"}
        os.makedirs(self.rec["path"])
        self.ran = []
        self.captured = []
        self.patches = [
            mock.patch.object(pms, "run_stream", side_effect=self.fake_stream),
            mock.patch.object(pms, "run_capture", side_effect=self.fake_capture),
            mock.patch.object(pms, "check", return_value=(True, "OK")),
            mock.patch.object(tooling, "mem_available_mb", return_value=6000),
            mock.patch.object(tooling, "load_1min", return_value=0.0),   # the real machine's load must not decide
        ]
        for p in self.patches:
            p.start()
        self.docker_ps ="rx-main-laravel.test-1\nrx-run-t1-laravel.test-1\nrx-main-mysql-1\nother\n"
        self.pgrep = {}

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.env.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def fake_stream(self, argv, timeout=None, cwd=None, input=None):
        self.ran.append((argv, timeout))
        return self.rc if hasattr(self, "rc") else 0

    def fake_capture(self, argv):
        self.captured.append(argv)
        if argv[:2] == ["docker", "ps"]:
            return 0, self.docker_ps
        if argv[:2] == ["docker", "exec"]:
            return self.pgrep.get(argv[2], 1), ""
        return 0, ""

    def tool(self, name, *args):
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            rc = pms.tool(workboy, self.rec, name, list(args))
        return rc, err.getvalue()

    # ---- test
    def test_test_refuses_without_narrowing_and_runs_nothing(self):
        rc, err = self.tool("test")
        self.assertEqual(rc, 2)
        self.assertIn("whole suite", err)
        self.assertEqual(self.ran, [])
        self.assertEqual(self.captured, [])

    def test_test_refuses_parallel(self):
        rc, err = self.tool("test", "--group=x", "--parallel")
        self.assertEqual(rc, 2)
        self.assertEqual(self.ran, [])

    def test_test_runs_the_exact_command(self):
        rc, _ = self.tool("test", "tests/Unit/Enum/InsuranceItemStatusEnumTest.php")
        self.assertEqual(rc, 0)
        argv = self.ran[0][0]
        self.assertEqual(argv, ["docker", "compose", "-p", "rx-run-t1", "-f", self.compose, "exec", "-T", "-u", "sail", "-e",
                                "APP_ENV=testing", "laravel.test", "timeout", "-k", "30", "2400", "php", "artisan", "test",
                                "--env=testing", "tests/Unit/Enum/InsuranceItemStatusEnumTest.php"])
        # leftovers of an earlier killed stage are stopped first, in this run's container only
        kills = [c for c in self.captured if "pkill" in c]
        self.assertEqual(len(kills), 1)
        self.assertEqual(kills[0][:4], ["docker", "compose", "-p", "rx-run-t1"])
        self.assertEqual(kills[0][-3:], ["pkill", "-f", "phpunit|artisan test"])

    def test_test_timeout_is_reported_and_non_zero(self):
        self.rc = 124
        rc, err = self.tool("test", "--filter=Foo")
        self.assertEqual(rc, 124)
        self.assertIn("timed out after 2400s", err)

    def test_test_returns_the_test_exit_code(self):
        self.rc = 1
        rc, _ = self.tool("test", "--filter=Foo")
        self.assertEqual(rc, 1)

    def test_gate_failure_runs_nothing_and_releases_lock(self):
        with mock.patch.object(pms, "check", return_value=(False, "FAIL: wrong database")):
            rc, err = self.tool("test", "--group=x")
        self.assertEqual(rc, 1)
        self.assertEqual(self.ran, [])
        fd = tooling.acquire_lock(os.path.join(tooling.state_dir(), pms.TEST_LOCK_NAME), 0.1)   # lock is free again
        tooling.release_lock(fd)

    def test_other_containers_are_checked_but_not_our_own_or_non_rx(self):
        self.pgrep = {"rx-main-laravel.test-1": 1, "rx-main-mysql-1": 127}
        self.assertEqual(pms.other_test_processes(workboy, self.rec), "")
        checked = [c[2] for c in self.captured if c[:2] == ["docker", "exec"]]
        self.assertEqual(checked, ["rx-main-laravel.test-1", "rx-main-mysql-1"])
        self.assertEqual(self.captured[-1][3:], ["pgrep", "-f", "phpunit|artisan test|paratest"])
        self.pgrep = {"rx-main-laravel.test-1": 0}
        self.assertIn("rx-main-laravel.test-1", pms.other_test_processes(workboy, self.rec))

    def test_test_waits_for_another_test_process_then_fails(self):
        with mock.patch.object(pms, "other_test_processes", return_value="a test process is running in rx-main-laravel.test-1"), \
                mock.patch.dict(os.environ, {"WORKBOY_OTHER_TESTS_WAIT_S": "0"}):
            rc, err = self.tool("test", "--group=x")
        self.assertEqual(rc, 2)
        self.assertIn("another test process", err)
        self.assertEqual(self.ran, [])

    def test_low_memory_fails_with_owner_command(self):
        with mock.patch.object(tooling, "mem_available_mb", return_value=900), mock.patch.dict(os.environ, {"WORKBOY_MEM_WAIT_S": "0"}):
            rc, err = self.tool("test", "--group=x")
        self.assertEqual(rc, 2)
        self.assertIn(os.path.join(self.tmp, "repo", ".git", "workboy", "runs", "t1", "bin", "test") + " --group=x", err)
        self.assertEqual(self.ran, [])

    def test_waits_have_no_end_date_by_default(self):
        # a checkout without its own tenant test database (no support file here) still takes the lock and the
        # other-tests wait, but none of the three waits gives up unless a WORKBOY_*_WAIT_S limit is set
        for k in ("WORKBOY_TEST_LOCK_WAIT_S", "WORKBOY_OTHER_TESTS_WAIT_S", "WORKBOY_MEM_WAIT_S"):
            os.environ.pop(k, None)
        with mock.patch.object(tooling, "acquire_lock", wraps=tooling.acquire_lock) as lock, \
                mock.patch.object(tooling, "wait_until", wraps=tooling.wait_until) as other, \
                mock.patch.object(tooling, "wait_for_start", wraps=tooling.wait_for_start) as gate:
            rc, _ = self.tool("test", "--group=x")
        self.assertEqual(rc, 0)
        self.assertIsNone(lock.call_args[0][1])
        self.assertIsNone(other.call_args[0][1])
        self.assertIsNone(gate.call_args[1]["wait_s"])
        self.assertEqual(gate.call_args[0][:2], (2000.0, 0.75))

    def test_busy_cpu_holds_back_tests_and_phpstan(self):
        with mock.patch.object(tooling, "load_1min", return_value=64.0), mock.patch.object(tooling, "cpu_count", return_value=8), \
                mock.patch.dict(os.environ, {"WORKBOY_MEM_WAIT_S": "0"}):
            rc, err = self.tool("test", "--group=x")
            self.assertEqual(rc, 2)
            self.assertIn("load per core 8.00", err)
            self.assertEqual(self.tool("phpstan")[0], 2)
            self.assertEqual(self.ran, [])
            with mock.patch.dict(os.environ, {"WORKBOY_MAX_LOAD_PER_CORE": "10"}):
                self.assertEqual(self.tool("test", "--group=x")[0], 0)   # the threshold is configurable

    def test_lock_timeout_message(self):
        fd = tooling.acquire_lock(os.path.join(tooling.state_dir(), pms.TEST_LOCK_NAME), 1)
        try:
            with mock.patch.dict(os.environ, {"WORKBOY_TEST_LOCK_WAIT_S": "0.1"}):
                rc, err = self.tool("test", "--group=x")
        finally:
            tooling.release_lock(fd)
        self.assertEqual(rc, 2)
        self.assertIn("machine-wide test lock", err)
        self.assertEqual(self.ran, [])

    # ---- pint
    def test_pint_uses_default_script_and_test_flag(self):
        with mock.patch.object(workboy, "git", return_value=mock.Mock(stdout="not json", returncode=1)):
            self.assertEqual(self.tool("pint", "--test")[0], 0)
        words = self.ran[0][0]
        self.assertEqual(words[words.index("laravel.test") + 1:],
                         "vendor/bin/pint app/ config/ database/ routes/ tests/ --config pint.json --dirty --test".split())

    def test_pint_reads_the_composer_script_of_the_base(self):
        composer = '{"scripts": {"pint": ["vendor/bin/pint app/ lang/ --config pint.json --dirty"]}}'
        self.assertEqual(pms.pint_script(mock.Mock(git=lambda *a, **k: mock.Mock(stdout=composer)), self.rec),
                         "vendor/bin/pint app/ lang/ --config pint.json --dirty".split())
        evil = '{"scripts": {"pint": "rm -rf /"}}'
        self.assertEqual(pms.pint_script(mock.Mock(git=lambda *a, **k: mock.Mock(stdout=evil)), self.rec)[0], "vendor/bin/pint")

    def test_pint_refuses_other_arguments(self):
        self.assertEqual(self.tool("pint", "app/")[0], 2)
        self.assertEqual(self.ran, [])

    # ---- artisan
    def test_artisan_only_allowed_commands(self):
        self.assertEqual(self.tool("artisan", "migrate")[0], 2)
        self.assertEqual(self.ran, [])
        self.assertEqual(self.tool("artisan", "route:list", "--path=x")[0], 0)
        self.assertEqual(self.ran[0][0][-4:], ["php", "artisan", "route:list", "--path=x"])

    # ---- phpstan
    def test_phpstan_generated_config_command_and_cleanup(self):
        rc, _ = self.tool("phpstan")
        self.assertEqual(rc, 0)
        cfg = os.path.join(self.rec["git_common_dir"], "workboy", "runs", "t1", "phpstan.run.neon")
        text = open(cfg).read()
        self.assertIn("- /var/www/html/phpstan.neon", text)
        self.assertIn("maximumNumberOfProcesses: 3", text)   # (6000 - 1000) // 1536
        argv, timeout = self.ran[0]
        tail = argv[argv.index("laravel.test") + 1:]
        self.assertEqual(tail, ["nice", "-n", "10", "vendor/bin/phpstan", "analyse", "-c", cfg, "--memory-limit=1536M", "--no-progress"])
        self.assertEqual(timeout, 1200)
        self.assertEqual(self.captured[-1][-3:], ["pkill", "-f", "phpstan"])
        self.assertIn("rx-run-t1", self.captured[-1])   # only this run's compose project

    def test_phpstan_workers_fit_the_containers_memory_limit(self):
        with open(self.compose, "a") as f:
            f.write("        mem_limit: '4g'\n")
        self.assertEqual(pms.container_mem_mb(self.rec), 4096)
        self.assertEqual(self.tool("phpstan")[0], 0)
        cfg = os.path.join(self.rec["git_common_dir"], "workboy", "runs", "t1", "phpstan.run.neon")
        self.assertIn("maximumNumberOfProcesses: 2", open(cfg).read())   # (4096 - 1000) // 1536, not the host's 3
        self.assertIsNone(pms.container_mem_mb({"compose_file": "/nonexistent"}))

    def test_phpstan_kills_leftovers_even_after_failure(self):
        self.rc = 1
        self.assertEqual(self.tool("phpstan")[0], 1)
        self.assertEqual(self.captured[-1][-3:], ["pkill", "-f", "phpstan"])

    def test_phpstan_refuses_baseline_flags(self):
        self.assertEqual(self.tool("phpstan", "--generate-baseline")[0], 2)
        self.assertEqual(self.ran, [])

    def test_phpstan_needs_the_git_dir_mounted(self):
        open(self.compose, "w").write("volumes: []\n")
        rc, err = self.tool("phpstan")
        self.assertEqual(rc, 2)
        self.assertIn("does not mount", err)

    def test_phpstan_low_memory_fails(self):
        with mock.patch.object(tooling, "mem_available_mb", return_value=1500), mock.patch.dict(os.environ, {"WORKBOY_MEM_WAIT_S": "0"}):
            self.assertEqual(self.tool("phpstan")[0], 2)
        self.assertEqual(self.ran, [])

    # ---- checks
    def test_checks_pass_runs_three_parts_in_order(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            rc = pms.tool(workboy, self.rec, "checks", ["--group=x"])
        self.assertEqual(rc, 0)
        text = out.getvalue()
        self.assertLess(text.index("checks: pint"), text.index("checks: tests"))
        self.assertLess(text.index("checks: tests"), text.index("checks: phpstan"))
        self.assertTrue(text.rstrip().endswith("CHECKS: PASS"))

    def test_checks_stop_at_first_failure(self):
        outcomes = iter([0, 1])
        with mock.patch.object(pms, "run_stream", side_effect=lambda *a, **k: next(outcomes)):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                rc = pms.tool(workboy, self.rec, "checks", ["--group=x"])
        self.assertEqual(rc, 1)
        self.assertTrue(out.getvalue().rstrip().endswith("CHECKS: FAIL (tests)"))
        self.assertNotIn("checks: phpstan", out.getvalue())

    def test_checks_without_test_arguments_fail_before_anything_runs(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            rc = pms.tool(workboy, self.rec, "checks", [])
        self.assertNotEqual(rc, 0)
        self.assertIn("CHECKS: FAIL (tests)", out.getvalue())
        self.assertEqual(self.ran, [])

    # ---- wrappers
    def test_wrapper_texts_and_files(self):
        text = pms.tool_wrapper_text("/t/workboy.py", self.rec, "test")
        self.assertEqual(text, f"#!/bin/sh\nexec python3 /t/workboy.py tool test t1 --repo {self.rec['repo']} -- \"$@\"\n")
        paths = pms.write_tool_wrappers(workboy, self.rec)
        self.assertEqual(sorted(os.path.basename(p) for p in paths), sorted(["test", "pint", "phpstan", "artisan", "checks"]))
        for p in paths:
            self.assertTrue(os.stat(p).st_mode & stat.S_IXUSR)
            self.assertEqual(os.path.dirname(p), os.path.join(self.rec["git_common_dir"], "workboy", "runs", "t1", "bin"))
        self.assertEqual(len(open(paths[0]).read().splitlines()), 2)


class LedgerAndRules(unittest.TestCase):
    def test_parse_real_ledger_header(self):
        self.assertEqual(pms.parse_ledger_header(LEDGER), {
            "group": "commission-total", "suite_dir": "tests/Tenant/InsuranceCommissionTotal/",
            "feature_doc": "docs/feature/insurance-company-invoice-commission-total.md"})

    def test_run_vars_from_spec_dir(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        open(os.path.join(d, "x-test-ledger.md"), "w").write(LEDGER)
        v = pms.run_vars(d)
        self.assertEqual(v["group"], "commission-total")
        self.assertEqual(v["suite_dir"], "tests/Tenant/InsuranceCommissionTotal/")
        self.assertEqual(v["ledger"], os.path.join(d, "x-test-ledger.md"))
        self.assertEqual(v["feature_doc"], os.path.join(d, "insurance-company-invoice-commission-total.md"))

    def test_missing_header_field_is_an_error_unless_given(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        open(os.path.join(d, "x-test-ledger.md"), "w").write(LEDGER.replace("**Group prefix:** `commission-total`", ""))
        with self.assertRaises(tooling.ToolError) as cm:
            pms.run_vars(d)
        self.assertIn("Group prefix", str(cm.exception))
        self.assertEqual(pms.run_vars(d, ("group",))["suite_dir"], "tests/Tenant/InsuranceCommissionTotal/")

    def test_no_ledger_is_an_error_unless_all_given(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        with self.assertRaises(tooling.ToolError):
            pms.run_vars(d)
        self.assertEqual(pms.run_vars(d, pms.RUN_VAR_NAMES), {})

    def r(self, changed, added=()):
        return [x.replace("docs/rules/", "").replace(".md", "") for x in pms.rule_files(changed, added)]

    def test_rule_files_mapping(self):
        self.assertEqual(self.r([]), ["general"])
        self.assertEqual(self.r(["README.md"]), ["general"])
        self.assertEqual(self.r(["app/Http/Controllers/Foo.php"]), ["general", "php-layers"])
        self.assertIn("models-queries", self.r(["app/Models/Tenant/Item.php"]))
        self.assertIn("api", self.r(["routes/api.php"]))
        self.assertIn("api", self.r(["app/Http/Resources/FooResource.php"]))
        self.assertIn("security", self.r(["app/Policies/FooPolicy.php"]))
        self.assertIn("security", self.r(["app/Http/Requests/StoreFoo.php"]))
        self.assertEqual(self.r(["database/migrations/2026_01_01_x.php"]), ["general", "schema-migrations"])
        self.assertIn("jobs-queues", self.r(["app/Jobs/Foo.php"]))
        self.assertIn("jobs-queues", self.r(["app/Listeners/Foo.php"]))
        self.assertIn("tenancy-sync", self.r(["app/Kafka/Consumer.php"]))
        self.assertIn("frontend-blade-livewire", self.r(["resources/views/a.blade.php"]))
        self.assertIn("frontend-blade-livewire", self.r(["app/Livewire/Foo.php"]))
        self.assertIn("frontend-react", self.r(["resources/js/App.jsx"]))
        self.assertEqual(self.r(["tests/Tenant/A/FooTest.php"]), ["general", "tests"])
        self.assertEqual(self.r(["tests/e2e/specs/a.spec.js"]), ["general", "e2e"])
        self.assertIn("transactions-locking", self.r(["app/Services/Foo/Bar.php"]))

    def test_exemplars_only_for_new_app_classes(self):
        self.assertNotIn("exemplars", self.r(["app/Services/A.php"]))
        self.assertIn("exemplars", self.r(["app/Services/A.php"], ["app/Services/A.php"]))
        self.assertNotIn("exemplars", self.r(["tests/FooTest.php"], ["tests/FooTest.php"]))
        self.assertEqual(pms.rule_files(["x"])[0], "docs/rules/general.md")


class MainSplit(unittest.TestCase):
    def test_arguments_after_double_dash_reach_the_tool_untouched(self):
        got = {}

        def fake(args, profile):
            got.update(name=args.name, slug=args.slug, repo=args.repo, args=args.args)
            return 0
        with mock.patch.object(workboy, "cmd_tool", fake):
            rc = workboy.main(["tool", "test", "t1", "--repo", "/r", "--", "--group=x", "--parallel", "--repo", "evil"])
        self.assertEqual(rc, 0)
        self.assertEqual(got, {"name": "test", "slug": "t1", "repo": "/r", "args": ["--group=x", "--parallel", "--repo", "evil"]})
        with mock.patch.object(workboy, "cmd_tool", fake):
            workboy.main(["tool", "test", "t1", "--repo", "/r", "--"])
        self.assertEqual(got["args"], [])


class ScratchTool(unittest.TestCase):
    def test_test_and_checks_run_the_given_command(self):
        wt = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, wt)
        rec = {"path": wt}
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(scratch.tool(workboy, rec, "test", ["sh", "-c", "echo hi > f; exit 0"]), 0)
            self.assertEqual(scratch.tool(workboy, rec, "checks", ["sh", "-c", "exit 3"]), 3)
        self.assertTrue(os.path.exists(os.path.join(wt, "f")))
        self.assertIn("CHECKS: FAIL (tests)", out.getvalue())
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(scratch.tool(workboy, rec, "pint", []), 2)
            self.assertEqual(scratch.tool(workboy, rec, "test", []), 2)


if __name__ == "__main__":
    unittest.main()

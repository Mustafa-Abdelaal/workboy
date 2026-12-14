"""Tests of the run-local patch that gives every PMS run its own tenant test database name."""

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import workboy  # noqa: E402

pms = workboy.load_profile("pms")

HELPER = """<?php

trait PreparesTestTenantDatabase
{
    protected function testTenantDatabaseName(): string
    {
        return 'rx-test-database';
    }
}
"""
# the shape PMS has had since parallel test databases: every `artisan test --parallel` process gets <name>_test_<token>
HELPER_PARALLEL = HELPER.replace("return 'rx-test-database';", "return static::parallelDatabaseName('rx-test-database');")


class PatchTextTest(unittest.TestCase):
    def test_the_fixed_name_becomes_an_environment_lookup_that_refuses_any_name_not_the_runs_own(self):
        new, changed = pms.patch_tenant_test_db_text(HELPER)
        self.assertTrue(changed)
        self.assertIn("$database = $_SERVER['TEST_TENANT_DB_DATABASE'] ?? $_ENV['TEST_TENANT_DB_DATABASE'] ?? null;", new)
        self.assertIn("! str_starts_with($database, 'rx_run_')", new)
        self.assertIn("throw new \\RuntimeException(", new)
        self.assertIn("        return $database;\n    }", new)
        self.assertNotIn(": 'rx-test-database';", new)   # no fallback to the database other runs share
        self.assertTrue(pms.text_supports_tenant_test_db(new))

    def test_the_parallel_shape_keeps_the_per_process_suffix_around_the_runs_own_name(self):
        new, changed = pms.patch_tenant_test_db_text(HELPER_PARALLEL)
        self.assertTrue(changed)
        self.assertIn("        return static::parallelDatabaseName($database);\n    }", new)
        self.assertNotIn("parallelDatabaseName('rx-test-database')", new)
        self.assertIn("! str_starts_with($database, 'rx_run_')", new)
        self.assertTrue(pms.text_supports_tenant_test_db(new))
        for variant in (HELPER_PARALLEL.replace("static::", "self::"), HELPER_PARALLEL.replace("'rx-test-database'", '"rx-test-database"')):
            got, changed = pms.patch_tenant_test_db_text(variant)
            self.assertTrue(changed, variant)
            self.assertIn("parallelDatabaseName($database);", got)

    def test_a_helper_that_already_reads_the_variable_or_has_no_fixed_line_is_left_alone(self):
        patched, _ = pms.patch_tenant_test_db_text(HELPER)
        self.assertEqual(pms.patch_tenant_test_db_text(patched), (patched, False))
        other = HELPER.replace("'rx-test-database'", "'something-else'")
        self.assertEqual(pms.patch_tenant_test_db_text(other), (other, False))
        self.assertEqual(pms.patch_tenant_test_db_text(""), ("", False))
        other_call = HELPER.replace("return 'rx-test-database';", "return static::otherName('rx-test-database');")
        self.assertEqual(pms.patch_tenant_test_db_text(other_call), (other_call, False))

    def test_two_fixed_lines_are_not_guessed_between(self):
        twice = HELPER.replace("    }\n}", "    }\n\n    protected function again(): string\n    {\n"
                               "        return static::parallelDatabaseName('rx-test-database');\n    }\n}")
        self.assertEqual(pms.patch_tenant_test_db_text(twice), (twice, False))


class EnsureInWorktreeTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)

        def git(*args):
            return subprocess.run(["git", "-C", self.dir, *args], text=True, capture_output=True, check=True)
        self.git = git
        git("init", "-q")
        git("config", "user.email", "t@t")
        git("config", "user.name", "t")
        os.makedirs(os.path.join(self.dir, "tests", "Support"))
        with open(os.path.join(self.dir, pms.TENANT_TEST_SUPPORT_FILE), "w") as f:
            f.write(HELPER)
        git("add", "-A")
        git("commit", "-q", "-m", "base")

    def test_the_patch_is_applied_and_never_staged_by_the_runs_commits(self):
        self.assertTrue(pms.ensure_tenant_test_db_support(workboy, self.dir))
        self.assertTrue(pms.supports_tenant_test_db(self.dir))
        self.git("add", "-A")
        self.assertEqual(self.git("status", "--porcelain").stdout.strip(), "")
        # a second call changes nothing
        self.assertTrue(pms.ensure_tenant_test_db_support(workboy, self.dir))

    def test_the_parallel_shape_is_patched_in_the_worktree_too(self):
        path = os.path.join(self.dir, pms.TENANT_TEST_SUPPORT_FILE)
        with open(path, "w") as f:
            f.write(HELPER_PARALLEL)
        self.git("commit", "-q", "-am", "parallel databases")
        self.assertTrue(pms.ensure_tenant_test_db_support(workboy, self.dir))
        with open(path) as f:
            self.assertIn("return static::parallelDatabaseName($database);", f.read())
        self.git("add", "-A")
        self.assertEqual(self.git("status", "--porcelain").stdout.strip(), "")

    def test_a_line_it_does_not_know_keeps_the_shared_database_and_says_so(self):
        path = os.path.join(self.dir, pms.TENANT_TEST_SUPPORT_FILE)
        unknown = HELPER.replace("return 'rx-test-database';", "return $this->someOtherName();")
        with open(path, "w") as f:
            f.write(unknown)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertFalse(pms.ensure_tenant_test_db_support(workboy, self.dir))
        self.assertIn("could not patch", err.getvalue())
        with open(path) as f:
            self.assertEqual(f.read(), unknown)


if __name__ == "__main__":
    unittest.main()

"""Tests of the run-local patch that gives every PMS run its own tenant test database name."""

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


class PatchTextTest(unittest.TestCase):
    def test_the_fixed_name_becomes_an_environment_lookup_with_the_old_name_as_fallback(self):
        new, changed = pms.patch_tenant_test_db_text(HELPER)
        self.assertTrue(changed)
        self.assertIn("$_SERVER['TEST_TENANT_DB_DATABASE']", new)
        self.assertIn(": 'rx-test-database';", new)
        self.assertTrue(pms.text_supports_tenant_test_db(new))

    def test_a_helper_that_already_reads_the_variable_or_has_no_fixed_line_is_left_alone(self):
        patched, _ = pms.patch_tenant_test_db_text(HELPER)
        self.assertEqual(pms.patch_tenant_test_db_text(patched), (patched, False))
        other = HELPER.replace("'rx-test-database'", "'something-else'")
        self.assertEqual(pms.patch_tenant_test_db_text(other), (other, False))
        self.assertEqual(pms.patch_tenant_test_db_text(""), ("", False))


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


if __name__ == "__main__":
    unittest.main()

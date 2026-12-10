"""Tests of the per-run tenant test database, the slim worker start and WORKBOY-RUNS.md (no Docker, no MySQL, no model)."""

import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import textwrap
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import claude_adapter as ca  # noqa: E402
import engine  # noqa: E402
import runsdoc  # noqa: E402
import tooling  # noqa: E402
import workboy  # noqa: E402

pms = workboy.load_profile("pms")


def put(path, text):
    with open(path, "w") as f:
        f.write(text)


DBS = pms.db_names("a-1")


class TenantTestDatabase(unittest.TestCase):
    def test_fourth_database_name_and_guard(self):
        self.assertEqual(DBS["tenant_test"], "rx_run_a_1_tenant_test")
        self.assertIn(DBS["tenant_test"], pms.allowed_databases(DBS))
        rec = {"databases": dict(DBS)}
        self.assertEqual(workboy.drop_guard(DBS["tenant_test"], rec, pms.DB_PREFIX), DBS["tenant_test"])
        # a run record from before this change does not record it: the guard refuses to drop it
        old = {"databases": {k: v for k, v in DBS.items() if k != "tenant_test"}}
        with self.assertRaises(workboy.WorkboyError):
            workboy.drop_guard(DBS["tenant_test"], old, pms.DB_PREFIX)
        for name in ("rx-test-database", "rx_run_x_tenant_test"):
            with self.assertRaises(workboy.WorkboyError):
                workboy.drop_guard(name, rec, pms.DB_PREFIX)

    def test_env_testing_gets_the_variable(self):
        up = pms.env_testing_updates("a-1", DBS)
        self.assertEqual(up["TEST_TENANT_DB_DATABASE"], DBS["tenant_test"])
        text = workboy.rewrite_env("DB_DATABASE=testing\nTEST_TENANT_DB_DATABASE=rx-test-database\n", up)
        self.assertEqual(workboy.env_get(text, "TEST_TENANT_DB_DATABASE"), DBS["tenant_test"])
        self.assertEqual(workboy.foreign_databases(text, pms.allowed_databases(DBS)), [])
        self.assertEqual(workboy.foreign_databases("TEST_TENANT_DB_DATABASE=rx-test-database\n", pms.allowed_databases(DBS)),
                         [("TEST_TENANT_DB_DATABASE", "rx-test-database")])

    def test_phpunit_xml_without_the_variable_needs_no_patch(self):
        xml = '<phpunit><php><env name="DB_DATABASE" value="testing"/></php></phpunit>'
        new, changed = pms.patch_phpunit_xml(xml, DBS["test"])
        self.assertTrue(changed)
        self.assertNotIn("TEST_TENANT_DB_DATABASE", new)

    def test_problems(self):
        own = DBS["tenant_test"]
        self.assertEqual(pms.tenant_test_problems(DBS, own), [])
        self.assertIn("has no TEST_TENANT_DB_DATABASE", pms.tenant_test_problems(DBS, None)[0])
        self.assertIn("has no TEST_TENANT_DB_DATABASE", pms.tenant_test_problems(DBS, "")[0])
        for protected in pms.PROTECTED_DATABASES:
            self.assertIn("protected", pms.tenant_test_problems(DBS, protected)[0])
        self.assertIn("expected " + own, pms.tenant_test_problems(DBS, "rx_run_other_tenant_test")[0])
        old = {k: v for k, v in DBS.items() if k != "tenant_test"}
        self.assertIn("no tenant test database", pms.tenant_test_problems(old, "rx-test-database")[0])
        self.assertIn("no tenant test database", pms.tenant_test_problems({}, own)[0])

    def test_support_detection(self):
        self.assertTrue(pms.text_supports_tenant_test_db("$_SERVER['TEST_TENANT_DB_DATABASE'] ?? 'x'"))
        self.assertFalse(pms.text_supports_tenant_test_db("return 'rx-test-database';"))
        self.assertFalse(pms.text_supports_tenant_test_db(None))
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(pms.supports_tenant_test_db(d))
            f = os.path.join(d, "tests", "Support", "PreparesTestTenantDatabase.php")
            os.makedirs(os.path.dirname(f))
            put(f, "<?php return 'rx-test-database';")
            self.assertFalse(pms.supports_tenant_test_db(d))
            put(f, "<?php $_ENV['TEST_TENANT_DB_DATABASE'] ?? 'rx-test-database';")
            self.assertTrue(pms.supports_tenant_test_db(d))

    def run_check(self, dbs, env_testing, phpunit=(None, {})):
        """cmd_check with the container replaced by fakes."""
        with tempfile.TemporaryDirectory() as wt:
            if env_testing is not None:
                put(os.path.join(wt, ".env.testing"), env_testing)
            rec = {"slug": "a-1", "status": "running", "profile": "pms", "databases": dbs, "path": wt, "container": "c"}
            info = {"cached": False, "env": "x", "default": dbs["default"], "landlord": dbs["default"], "tenant": dbs["tenant"]}
            tinfo = dict(info, default=dbs["test"], landlord=dbs["test"], tenant=dbs["tenant_test"] if "tenant_test" in dbs else dbs["tenant"])
            out, err = io.StringIO(), io.StringIO()
            with mock.patch.object(workboy, "resolve_repo", return_value=("/r", "/r/.git")), \
                    mock.patch.object(workboy, "load_run", return_value=rec), \
                    mock.patch.object(workboy, "container_state", return_value="running"), \
                    mock.patch.object(workboy, "effective_databases", side_effect=lambda r, e=None: tinfo if e else info), \
                    mock.patch.object(workboy, "phpunit_db_overrides", return_value=phpunit), \
                    contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                import argparse
                rc = workboy.cmd_check(argparse.Namespace(slug="a-1", repo=None), None)
            return rc, err.getvalue()

    def test_check_passes_and_fails(self):
        good = f"DB_DATABASE={DBS['test']}\nTEST_TENANT_DB_DATABASE={DBS['tenant_test']}\n"
        self.assertEqual(self.run_check(DBS, good)[0], 0)
        rc, err = self.run_check(DBS, f"DB_DATABASE={DBS['test']}\n")
        self.assertEqual(rc, 1)
        self.assertIn("no TEST_TENANT_DB_DATABASE", err)
        rc, err = self.run_check(DBS, f"DB_DATABASE={DBS['test']}\nTEST_TENANT_DB_DATABASE=rx-test-database\n")
        self.assertEqual(rc, 1)
        self.assertIn("protected", err)
        rc, err = self.run_check(DBS, None)   # no .env.testing at all
        self.assertEqual(rc, 1)
        old = {k: v for k, v in DBS.items() if k != "tenant_test"}
        rc, err = self.run_check(old, good)
        self.assertEqual(rc, 1)
        self.assertIn("no tenant test database", err)

    def test_check_catches_a_phpunit_xml_override(self):
        good = f"DB_DATABASE={DBS['test']}\nTEST_TENANT_DB_DATABASE={DBS['tenant_test']}\n"
        rc, err = self.run_check(DBS, good, ("phpunit.xml", {"TEST_TENANT_DB_DATABASE": "rx_run_zzz_tenant_test"}))
        self.assertEqual(rc, 1)
        self.assertIn("not one of this run's databases", err)
        rc, err = self.run_check(DBS, good, ("phpunit.xml", {"TEST_TENANT_DB_DATABASE": DBS["tenant"]}))
        self.assertEqual(rc, 1)
        self.assertIn("expected " + DBS["tenant_test"], err)


class ToolTestParallel(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="workboy-extras-")
        self.env = mock.patch.dict(os.environ, {"WORKBOY_STATE_DIR": os.path.join(self.tmp, "state"),
                                                "WORKBOY_OTHER_TESTS_WAIT_S": "0", "WORKBOY_TEST_LOCK_WAIT_S": "0.2"})
        self.env.start()
        self.wt = os.path.join(self.tmp, "wt")
        os.makedirs(os.path.join(self.wt, "tests", "Support"))
        self.rec = {"slug": "t1", "status": "running", "repo": self.tmp, "git_common_dir": os.path.join(self.tmp, ".git"),
                    "path": self.wt, "project": "rx-run-t1", "compose_file": "/c.yml", "container": "rx-run-t1-laravel.test-1",
                    "service": "laravel.test", "exec_user": "sail"}
        self.ran = []
        self.patches = [mock.patch.object(pms, "run_stream", side_effect=lambda a, timeout=None, cwd=None, input=None: self.ran.append(a) or 0),
                        mock.patch.object(pms, "run_capture", return_value=(0, "")),
                        mock.patch.object(pms, "check", return_value=(True, "OK")),
                        mock.patch.object(tooling, "mem_available_mb", return_value=6000),
                        mock.patch.object(tooling, "load_1min", return_value=0.0)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.env.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def support(self, yes):
        with open(os.path.join(self.wt, "tests", "Support", "PreparesTestTenantDatabase.php"), "w") as f:
            f.write("<?php " + ("$_ENV['TEST_TENANT_DB_DATABASE'] ?? 'x';" if yes else "return 'a-name-the-patch-does-not-know';"))

    def go(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = pms.tool_test(workboy, self.rec, ["--group=x"])
        return rc, out.getvalue(), err.getvalue()

    def test_supported_checkout_skips_lock_and_wait_but_keeps_gates(self):
        self.support(True)
        fd = tooling.acquire_lock(os.path.join(tooling.state_dir(), pms.TEST_LOCK_NAME), 1)   # someone else holds the machine lock
        try:
            with mock.patch.object(pms, "other_test_processes", return_value="busy") as other, \
                    mock.patch.object(pms, "mem_gate") as mem:
                rc, out, _ = self.go()
        finally:
            tooling.release_lock(fd)
        self.assertEqual(rc, 0)
        self.assertIn("tests run in parallel with others because this run has its own tenant test database", out)
        other.assert_not_called()
        mem.assert_called_once()
        self.assertEqual(len(self.ran), 1)
        self.assertIn("timeout", self.ran[0])   # the time limit stays

    def test_supported_checkout_still_stops_when_the_database_check_fails(self):
        self.support(True)
        with mock.patch.object(pms, "check", return_value=(False, "FAIL")):
            rc, _, err = self.go()
        self.assertEqual(rc, 1)
        self.assertEqual(self.ran, [])
        self.assertIn("database check failed", err)

    def test_unsupported_checkout_keeps_the_lock_and_the_wait(self):
        self.support(False)
        with mock.patch.object(pms, "other_test_processes", return_value="") as other:
            rc, out, _ = self.go()
        self.assertEqual(rc, 0)
        self.assertIn("waiting for the shared tenant test database", out)
        other.assert_called()
        fd = tooling.acquire_lock(os.path.join(tooling.state_dir(), pms.TEST_LOCK_NAME), 0.5)   # released again
        tooling.release_lock(fd)

    def test_unsupported_checkout_waits_for_the_lock(self):
        self.support(False)
        fd = tooling.acquire_lock(os.path.join(tooling.state_dir(), pms.TEST_LOCK_NAME), 1)
        try:
            with self.assertRaises(tooling.ToolError):
                self.go()
        finally:
            tooling.release_lock(fd)
        self.assertEqual(self.ran, [])


class SlimStart(unittest.TestCase):
    HOME = "/home/someone"
    WORKER = ["Bash(/r/bin/test *)", "Bash(/r/bin/pint*)", "Read", "Edit", "Write", "Glob", "Grep", "Bash(git status:*)"]

    def cmd(self, allowed, slim=True, **kw):
        return ca.build_cmd({"budget_usd": 1, "slim_start": slim}, "haiku", None, allowed, ca.NEVER_TOOLS, ["/out"], home=self.HOME, **kw)

    def test_slim_settings_use_the_real_home(self):
        s = json.loads(self.cmd(self.WORKER)[self.cmd(self.WORKER).index("--settings") + 1])
        self.assertEqual(s, {"disableAllHooks": True, "autoMemoryEnabled": False,
                             "claudeMdExcludes": ["/home/someone/.claude/CLAUDE.md"]})
        default_home = json.loads(ca.slim_settings())["claudeMdExcludes"][0]
        self.assertEqual(default_home, os.path.expanduser("~/.claude/CLAUDE.md"))

    def test_tool_names_for_a_writing_stage(self):
        names = ca.tool_names(self.WORKER)
        self.assertEqual(names, ["Read", "Grep", "Glob", "Skill", "Bash", "Edit", "Write"])

    def test_tool_names_for_a_read_only_stage(self):
        allowed = ca.READONLY_TOOLS + ["Edit(//runs/x/report.md)"]
        names = ca.tool_names(allowed)
        self.assertEqual(set(names), {"Read", "Grep", "Glob", "Skill", "Bash", "Edit", "Write"})
        self.assertEqual(len(names), len(set(names)))

    def test_never_agent_or_web_tools(self):
        names = ca.tool_names(["Agent", "Task", "WebFetch", "WebSearch(x)", "Bash(a:*)"])
        self.assertEqual(names, ["Read", "Grep", "Glob", "Skill", "Bash"])
        for preset in (ca.READONLY_TOOLS, self.WORKER):
            for bad in ("Agent", "Task", "WebFetch", "WebSearch"):
                self.assertNotIn(bad, ca.tool_names(preset))

    def test_every_preset_keeps_what_it_allows(self):
        for kind in ("worker", "readonly"):
            spec = {"stage": {"id": "x"}, "tools": kind, "report_path": "/r/report.md", "run_dir": "/run"}
            allowed, _, _, _ = ca.tools_for(spec, pms, {})
            names = ca.tool_names(allowed)
            for rule in allowed:
                self.assertIn(rule.split("(")[0], names)
            self.assertIn("Skill", names)

    def test_command_with_slim_start(self):
        cmd = self.cmd(self.WORKER, resume="sid")
        i = cmd.index("--tools")
        self.assertEqual(cmd[i + 1:i + 8], ["Read", "Grep", "Glob", "Skill", "Bash", "Edit", "Write"])
        self.assertEqual(cmd[i + 8], "--disallowedTools")   # the variadic flag ends before the next flag
        self.assertEqual(cmd[-len(self.WORKER):], self.WORKER)   # the prompt stays on stdin: nothing after the last variadic
        self.assertIn("--resume", cmd)
        self.assertLess(cmd.index("--resume"), i)

    def test_command_with_slim_start_off_is_the_old_one(self):
        cmd = self.cmd(self.WORKER, slim=False)
        self.assertNotIn("--tools", cmd)
        self.assertEqual(cmd[cmd.index("--settings") + 1], '{"disableAllHooks": true}')

    def pipeline(self, extra="", sets=None):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        put(os.path.join(d, "p.md"), "x")
        path = os.path.join(d, "p.toml")
        put(path, textwrap.dedent(f'''
            name = "t"
            {extra}
            [[stage]]
            id = "a"
            kind = "agent"
            adapter = "claude"
            category = "test-write"
            prompt = "p.md"
        '''))
        return engine.load_pipeline(path, sets)

    def test_pipeline_option(self):
        self.assertTrue(self.pipeline()["slim_start"])
        self.assertFalse(self.pipeline("slim_start = false")["slim_start"])
        self.assertFalse(self.pipeline(sets=["slim_start=false"])["slim_start"])
        self.assertTrue(self.pipeline("slim_start = false", sets=["slim_start=true"])["slim_start"])
        with self.assertRaises(workboy.WorkboyError):
            self.pipeline(sets=["slim_start=maybe"])
        with self.assertRaises(workboy.WorkboyError):
            self.pipeline('slim_start = "no"')

    def test_stage_sets_still_work(self):
        self.assertEqual(self.pipeline(sets=["a.model=haiku", "slim_start=false"])["stages"][0]["model"], "haiku")


def entry(slug, state=None, status="ready", updated=None, **rec):
    r = {"slug": slug, "status": status, "branch": f"feature/{slug}", "path": f"/nonexistent/pms-run-{slug}",
         "created_at": "2026-12-08T13:00:15+0200"}
    r.update(rec)
    return {"rec": r, "state": state, "updated": updated or time.time()}


def state(status, **kw):
    st = {"status": status, "stage": "implement", "visits": {"implement": 2}, "history": [{"cost": 1.5}, {"cost": 0.25}],
          "created": time.time() - 3600, "waiting_for": None, "park_reason": None, "pause_until": None}
    st.update(kw)
    return st


class RunsDoc(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="workboy-doc-")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_empty(self):
        text = runsdoc.render([])
        self.assertIn("Read this first", text)
        self.assertIn("Active runs: 0", text)
        self.assertIn("No active runs.", text)
        self.assertIn("rewrites this file on every stage", text.splitlines()[-1])

    def test_waiting_question_and_commands(self):
        q = os.path.join(self.tmp, "q.md")
        put(q, "STATUS: QUESTION\nShould refunds round up?\nOptions: yes, no\n")
        text = runsdoc.render([
            entry("ask", state("waiting", waiting_for={"kind": "answer", "file": q, "stage": "implement", "visit": 2})),
            entry("gate", state("waiting", waiting_for={"kind": "approve"})),
            entry("stuck", state("parked", park_reason="review loop hit its cap")),
            entry("busy", state("running")),
        ])
        self.assertIn("Waiting for you: 3.", text)
        self.assertIn("Should refunds round up?", text)
        self.assertNotIn("STATUS:", text)
        self.assertIn('`workboy run answer ask "..."`', text)
        self.assertIn("`workboy run approve gate`", text)
        self.assertIn("`workboy run resume stuck`", text)
        self.assertIn("waiting for your answer", text)
        self.assertIn("paused: review loop hit its cap", text)
        self.assertIn("| busy | feature/busy | /nonexistent/pms-run-busy | implement, round 2 | running | $1.75 |", text)

    def test_paused_by_usage_limit_and_stopped(self):
        text = runsdoc.render([entry("lim", state("paused", pause_until=time.time() + 600)), entry("st", state("stopped"))])
        self.assertIn("(usage limit)", text)
        self.assertIn("stopped by you", text)

    def test_finished_is_limited_to_ten_and_has_report_command(self):
        es = [entry(f"d{i}", state("done"), status="closed", updated=1000 + i) for i in range(12)]
        text = runsdoc.render(es)
        self.assertEqual(text.count("workboy run report"), 10)
        self.assertIn("workboy run report d11", text)
        self.assertNotIn("workboy run report d0`", text)
        self.assertIn("No active runs.", text)

    def test_closed_run_without_pipeline_has_no_report(self):
        text = runsdoc.render([entry("w", None, status="closed")])
        self.assertIn("removed", text)
        self.assertIn("none (no pipeline ran)", text)

    def test_kept_worktrees(self):
        wt = os.path.join(self.tmp, "wt")
        os.makedirs(wt)
        text = runsdoc.render([entry("kept", state("done"), path=wt), entry("gone", state("done"), path="/nonexistent/x")])
        kept = text.split("## Kept worktrees")[1]
        self.assertIn("workboy worktree rm kept", kept)
        self.assertNotIn("gone", kept)

    def test_table_cells_never_break_on_pipes_or_newlines(self):
        text = runsdoc.render([entry("p", state("parked", park_reason="a | b\nc"))])
        self.assertIn("paused: a / b c", text)

    def make_repo(self):
        root = os.path.join(self.tmp, "repo")
        common = os.path.join(root, ".git")
        d = os.path.join(common, "workboy", "runs", "r1")
        os.makedirs(d)
        put(os.path.join(d, "run.json"), json.dumps({"slug": "r1", "status": "ready", "branch": "feature/r1", "path": "/x"}))
        put(os.path.join(d, "state.json"), json.dumps(state("running")))
        return root, common

    def test_collect_and_write_doc(self):
        root, common = self.make_repo()
        os.makedirs(os.path.join(common, "workboy", "runs", "junk"))   # a folder without run.json is ignored
        path = runsdoc.write_doc(common)
        self.assertEqual(path, os.path.join(root, "WORKBOY-RUNS.md"))
        self.assertIn("| r1 |", open(path).read())
        self.assertFalse(os.path.exists(path + ".tmp"))

    def test_exclude_line_is_added_once(self):
        root, common = self.make_repo()
        runsdoc.write_doc(common)
        runsdoc.write_doc(common)
        lines = open(os.path.join(common, "info", "exclude")).read().splitlines()
        self.assertEqual(lines.count("/WORKBOY-RUNS.md"), 1)
        ex = os.path.join(common, "info", "exclude")
        put(ex, "# keep\n*.log")   # no trailing newline: the line must not be glued on
        runsdoc.ensure_excluded(common)
        self.assertEqual(open(ex).read().splitlines(), ["# keep", "*.log", "/WORKBOY-RUNS.md"])

    def test_write_failure_is_logged_not_raised(self):
        root, common = self.make_repo()
        err = io.StringIO()
        with mock.patch.object(runsdoc, "write_atomic", side_effect=OSError("disk full")):
            self.assertIsNone(runsdoc.refresh(common, err=err))
        self.assertEqual(len(err.getvalue().strip().splitlines()), 1)
        self.assertIn("disk full", err.getvalue())

    def test_no_main_checkout_means_no_write(self):
        self.assertIsNone(runsdoc.refresh(os.path.join(self.tmp, "bare.git")))

    def test_save_state_rewrites_the_doc(self):
        root, common = self.make_repo()
        st = state("waiting", slug="r1", common=common, waiting_for={"kind": "approve"})
        engine.save_state(st)
        self.assertIn("waiting for your approval", open(os.path.join(root, "WORKBOY-RUNS.md")).read())
        with mock.patch.object(runsdoc, "write_doc", side_effect=RuntimeError("boom")), contextlib.redirect_stderr(io.StringIO()):
            engine.save_state(dict(st, status="running"))   # a doc failure never fails the save
        self.assertEqual(json.load(open(engine.state_path(common, "r1")))["status"], "running")


if __name__ == "__main__":
    unittest.main()

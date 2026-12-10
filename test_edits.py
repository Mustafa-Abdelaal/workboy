"""Tests for the small edits made during the first real run: placeholders, optional context, --no-push, --no-evidence,
skill lookup, report salvage, the PMS profile hooks (stubs only) and the PMS pipeline file."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import claude_adapter as ca  # noqa: E402
import engine  # noqa: E402
import workboy  # noqa: E402
from test_engine import EngineCase, git, read  # noqa: E402

pms = workboy.load_profile("pms")


class Placeholders(EngineCase):
    def test_latest_gives_newest_report_or_visit_zero(self):
        p = self.pipeline(self.agent("a") + self.agent("b"))
        self.start("lat", p)
        st = self.wait("lat", ("done",))
        reports = os.path.join(engine.rdir(self.common, "lat"), "artifacts", "reports")
        self.assertEqual(engine.expand("{latest:a}|{latest:b}", st), f"{reports}/a-1.md|{reports}/b-1.md")
        self.assertEqual(engine.expand("{latest:never}", st), f"{reports}/never-0.md")
        st["history"].append(dict(st["history"][0], visit=2))   # a second visit of stage a
        self.assertEqual(engine.expand("{latest:a}", st), f"{reports}/a-2.md")


class OptionalContext(EngineCase):
    def spec_context(self, slug):
        return json.load(open(os.path.join(engine.rdir(self.common, slug), "steps", "a-1", "spec.json")))["context"]

    def test_optional_missing_is_skipped_and_present_is_kept(self):
        p = self.pipeline(self.agent("a", 'context = ["?nope.md", "?README", "README"]'))
        self.start("opt", p)
        self.wait("opt", ("done",))
        wt = self.worktree("opt")
        self.assertEqual(self.spec_context("opt"), [os.path.join(wt, "README"), os.path.join(wt, "README")])

    def test_missing_required_file_parks(self):
        p = self.pipeline(self.agent("a", 'context = ["nope.md"]'))
        self.start("req", p)
        st = self.wait("req", ("parked",))
        self.assertIn("context file for stage 'a' is missing", st["park_reason"])
        self.assertEqual(st["history"], [])


class NoPush(EngineCase):
    PIPE = '''
        [[stage]]
        id = "a"
        kind = "agent"
        adapter = "fake"
        category = "implement"
        prompt = "prompts/implement.md"
        on = { DONE = "pub" }

        [[stage]]
        id = "pub"
        kind = "publish"
    '''

    def start_flags(self, slug, pipeline, *extra):
        self.slugs.append(slug)
        rc, _, err = self.workboy("run", "start", slug, "--pipeline", pipeline, "--spec", self.spec, "--profile", "scratch",
                                  "--repo", self.repo, *extra)
        self.assertEqual(rc, 0, err)

    def test_no_push_drops_publish_stages_redirects_on_and_turns_cleanup_off(self):
        p = self.pipeline(self.PIPE, cleanup=True)
        self.start_flags("np", p, "--no-push")
        st = self.wait("np", ("done",))
        pipe = st["pipeline"]
        self.assertEqual([s["id"] for s in pipe["stages"]], ["a"])
        self.assertEqual(pipe["stages"][0]["on"]["DONE"], "done")
        self.assertFalse(pipe["cleanup"])
        self.assertTrue(os.path.isdir(self.worktree("np")))   # kept
        self.assertEqual(git("branch", "--list", "-r", cwd=self.repo), "")   # nothing pushed

    def test_without_the_flag_the_publish_stage_stays(self):
        p = self.pipeline(self.PIPE, cleanup=True)
        self.start_flags("np2", p)
        st = self.wait("np2", ("done",))
        self.assertEqual([s["id"] for s in st["pipeline"]["stages"]], ["a", "pub"])


class NoEvidence(EngineCase):
    def fake_offload(self):
        path = os.path.join(self.tmp, "fake-offload.sh")
        self.offload_log = os.path.join(self.tmp, "offload.log")
        with open(path, "w") as f:
            f.write(f"#!/bin/sh\necho \"$@\" >> {self.offload_log}\n")
        os.chmod(path, 0o755)
        os.environ["WORKBOY_OFFLOAD_BIN"] = path

    def pipe(self):
        return self.pipeline(self.agent("impl") + self.agent("review", 'evidence_for = "impl"'))

    def test_flag_is_stored_and_nothing_is_recorded(self):
        self.fake_offload()
        self.script({"review": [{"verdict": "PASS"}]})
        self.slugs.append("ne")
        rc, _, err = self.workboy("run", "start", "ne", "--pipeline", self.pipe(), "--spec", self.spec, "--profile", "scratch",
                                  "--repo", self.repo, "--no-evidence")
        self.assertEqual(rc, 0, err)
        st = self.wait("ne", ("done",))
        self.assertTrue(st["no_evidence"])
        self.assertFalse(os.path.exists(self.offload_log))

    def test_default_still_records(self):
        self.fake_offload()
        self.script({"review": [{"verdict": "PASS"}]})
        self.start("ne2", self.pipe())
        st = self.wait("ne2", ("done",))
        self.assertFalse(st["no_evidence"])
        self.assertIn("evidence add", read(self.offload_log))


class SeedHookCall(EngineCase):
    def test_engine_calls_seed_worktree_after_the_spec_is_copied_and_logs_lines(self):
        seen = {}
        profile = workboy.load_profile("scratch")

        def seed(fm_, rec, spec_dir, run_vars):
            seen.update(files=sorted(os.listdir(spec_dir)), path=rec["path"])
            return ["seeded something"]
        profile.seed_worktree = seed
        self.slugs.append("sd")
        with mock.patch.object(workboy, "load_profile", return_value=profile):
            rc, _, err = self.workboy("run", "start", "sd", "--pipeline", self.pipeline(self.agent("a")), "--spec", self.spec,
                                      "--profile", "scratch", "--repo", self.repo)
        self.assertEqual(rc, 0, err)
        self.wait("sd", ("done",))
        self.assertEqual(seen["files"], ["feature.md"])
        self.assertIn("seeded something", read(os.path.join(engine.rdir(self.common, "sd"), "events.log")))


class FindSkill(unittest.TestCase):
    def test_agents_skills_folder_is_found(self):
        base = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, base)
        d = os.path.join(base, ".agents", "skills", "spec-tests")
        os.makedirs(d)
        open(os.path.join(d, "SKILL.md"), "w").write("x")
        self.assertEqual(ca.find_skill("spec-tests", base, "/nonexistent-home"), os.path.join(d, "SKILL.md"))
        self.assertIsNone(ca.find_skill("other", base, "/nonexistent-home"))


class ReportSalvage(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="workboy-salvage-")
        self.addCleanup(shutil.rmtree, self.tmp)
        self.env = mock.patch.dict(os.environ, {"WORKBOY_STATE_DIR": os.path.join(self.tmp, "state")})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.run_dir = os.path.join(self.tmp, "run")
        self.step_dir = os.path.join(self.tmp, "step")
        os.makedirs(os.path.join(self.run_dir, "artifacts"))
        self.report = os.path.join(self.run_dir, "artifacts", "reports", "a-1.md")

    def go(self, text):
        spec = {"slug": "s", "common": self.tmp, "profile": "scratch", "visit": 1, "run_dir": self.run_dir,
                "step_dir": self.step_dir, "worktree": self.tmp, "report_path": self.report, "answers": [],
                "answers_mode": "owner", "skills": [], "context": [], "category": "implement", "model": "haiku",
                "stage": {"id": "a", "category": "implement"}, "role": "worker",
                "prompt_file": os.path.join(self.tmp, "prompt.md")}
        open(spec["prompt_file"], "w").write("do it")
        os.makedirs(self.step_dir, exist_ok=True)
        res = {"text": text, "cost": 0.01, "error": False, "subtype": "success", "session_id": "S", "model": "haiku",
               "turns": 1, "denials": [], "limit": False, "reset": None, "exit_code": 0, "timed_out": False}
        with mock.patch.object(workboy, "load_run", return_value={"path": self.tmp}), \
                mock.patch.object(ca.ClaudeAdapter, "invoke", return_value=res):
            return ca.ClaudeAdapter().run(spec)

    def test_final_message_with_a_status_line_becomes_the_report(self):
        self.go("\nSTATUS: DONE\n\nAll done.\n")
        self.assertEqual(read(self.report), "STATUS: DONE\n\nAll done.\n")

    def test_question_status_is_salvaged_too(self):
        self.go("STATUS: QUESTION\n\nWhich colour?")
        self.assertTrue(read(self.report).startswith("STATUS: QUESTION"))

    def test_other_messages_are_not_a_report(self):
        self.go("I finished the work.\nSTATUS: DONE")
        self.assertFalse(os.path.exists(self.report))
        self.go("STATUS: MAYBE")
        self.assertFalse(os.path.exists(self.report))

    def test_a_report_the_worker_wrote_is_not_replaced(self):
        outbox = os.path.join(__import__("tooling").outbox_root(), "s", "a-1")
        os.makedirs(outbox, exist_ok=True)
        open(os.path.join(outbox, "report.md"), "w").write("STATUS: BLOCKED\n\nreal\n")
        # run() removes a stale staged report first, so write it from inside invoke
        res = {"text": "STATUS: DONE\n\nmessage", "cost": 0, "error": False, "subtype": "success", "session_id": "S",
               "model": "haiku", "turns": 1, "denials": [], "limit": False, "reset": None, "exit_code": 0, "timed_out": False}

        def invoke(self_, spec, cmd, prompt, timeout):
            open(spec["report_path"], "w").write("STATUS: BLOCKED\n\nreal\n")
            return res
        with mock.patch.object(ca.ClaudeAdapter, "invoke", invoke), mock.patch.object(workboy, "load_run", return_value={"path": self.tmp}):
            spec = {"slug": "s", "common": self.tmp, "profile": "scratch", "visit": 1, "run_dir": self.run_dir,
                    "step_dir": self.step_dir, "worktree": self.tmp, "report_path": self.report, "answers": [],
                    "answers_mode": "owner", "skills": [], "context": [], "category": "implement", "model": "haiku",
                    "stage": {"id": "a", "category": "implement"}, "role": "worker",
                    "prompt_file": os.path.join(self.tmp, "prompt.md")}
            open(spec["prompt_file"], "w").write("x")
            os.makedirs(self.step_dir, exist_ok=True)
            ca.ClaudeAdapter().run(spec)
        self.assertIn("real", read(self.report))


class PmsHooks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="workboy-pmshooks-")
        self.addCleanup(shutil.rmtree, self.tmp)

    def repo(self):
        wt = os.path.join(self.tmp, "wt")
        os.makedirs(wt)
        git("init", "-q", "-b", "main", cwd=wt)
        git("config", "user.email", "t@example.com", cwd=wt)
        git("config", "user.name", "t", cwd=wt)
        for rel in ("app/Old.php", "README.md"):
            os.makedirs(os.path.dirname(os.path.join(wt, rel)) or wt, exist_ok=True)
            open(os.path.join(wt, rel), "w").write("x")
        git("add", "-A", cwd=wt)
        git("commit", "-q", "-m", "base", cwd=wt)
        git("checkout", "-q", "-b", "feature", cwd=wt)
        return wt

    def write(self, wt, rel):
        os.makedirs(os.path.dirname(os.path.join(wt, rel)), exist_ok=True)
        open(os.path.join(wt, rel), "w").write("y")

    def test_changed_php_files_committed_modified_untracked_within_roots(self):
        wt = self.repo()
        self.write(wt, "app/Committed.php")
        self.write(wt, "app/readme.txt")
        self.write(wt, "public/index.php")          # outside the PHPStan roots
        git("add", "-A", cwd=wt)
        git("commit", "-q", "-m", "work", cwd=wt)
        self.write(wt, "app/Old.php")               # modified, uncommitted (tracked)
        self.write(wt, "tests/Tenant/NewTest.php")  # untracked
        self.write(wt, "vendor/x/Y.php")            # untracked, outside the roots
        rec = {"path": wt, "base": "main"}
        self.assertEqual(pms.changed_php_files(workboy, rec),
                         ["app/Committed.php", "app/Old.php", "tests/Tenant/NewTest.php"])

    def test_changed_php_files_empty_and_deleted_files_dropped(self):
        wt = self.repo()
        rec = {"path": wt, "base": "main"}
        self.assertEqual(pms.changed_php_files(workboy, rec), [])
        os.remove(os.path.join(wt, "app/Old.php"))
        self.assertEqual(pms.changed_php_files(workboy, rec), [])

    def checks(self, files):
        calls = []

        def stub(label):
            def f(fm, rec, args):
                calls.append((label, args))
                return 0
            return f
        with mock.patch.object(pms, "tool_pint", stub("pint")), mock.patch.object(pms, "tool_test", stub("tests")), \
                mock.patch.object(pms, "tool_phpstan", stub("phpstan")), mock.patch.object(pms, "changed_php_files", return_value=files):
            rc = pms.tool_checks(workboy, {"slug": "x"}, ["--group=g"])
        return rc, calls

    def test_checks_skip_phpstan_without_changed_php_files(self):
        rc, calls = self.checks([])
        self.assertEqual(rc, 0)
        self.assertEqual(calls, [("pint", []), ("tests", ["--group=g"])])

    def test_checks_pass_changed_files_to_phpstan(self):
        rc, calls = self.checks(["app/A.php", "tests/BTest.php"])
        self.assertEqual(rc, 0)
        self.assertEqual(calls[-1], ("phpstan", ["app/A.php", "tests/BTest.php"]))


class ProfileLoading(unittest.TestCase):
    def test_profile_is_registered_in_sys_modules_by_name(self):
        mod = workboy.load_profile("pms")
        self.assertIs(sys.modules["workboy_profile_pms"], mod)
        self.assertEqual(mod.__name__, "workboy_profile_pms")

    def test_pms_provision_and_teardown_hooks_find_themselves(self):
        mod = workboy.load_profile("pms")
        got = {}
        rec = {"slug": "x", "repo": "/r", "path": "/nonexistent-worktree"}
        with mock.patch.object(workboy, "cmd_new", side_effect=lambda a, p: got.update(new=(a.slug, p))), \
                mock.patch.object(workboy, "resolve_repo", return_value=("/r", "/r/.git")), \
                mock.patch.object(workboy, "load_run", return_value=rec), \
                mock.patch.object(mod, "write_wrappers") as ww:
            self.assertEqual(mod.provision(workboy, "x", None, None, "/r"), rec)
        self.assertEqual(got["new"], ("x", mod))
        ww.assert_called_once()
        with mock.patch.object(workboy, "cmd_rm", side_effect=lambda a, p: got.update(rm=(a.slug, p))):
            mod.teardown(workboy, rec, force=True)
        self.assertEqual(got["rm"], ("x", mod))


class SeedWorktree(unittest.TestCase):
    LEDGER = ("# L\n\n**Feature doc:** `docs/feature/thing.md`\n**Suite:** `tests/Tenant/Thing/`\n**Group prefix:** `thing`\n")

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="workboy-seed-")
        self.addCleanup(shutil.rmtree, self.tmp)
        self.spec = os.path.join(self.tmp, "spec")
        self.wt = os.path.join(self.tmp, "wt")
        os.makedirs(self.spec)
        os.makedirs(self.wt)
        self.rec = {"path": self.wt}

    def put(self, name, text="doc"):
        with open(os.path.join(self.spec, name), "w") as f:
            f.write(text)

    def seed(self):
        return pms.seed_worktree(workboy, self.rec, self.spec, {})

    def test_copies_the_feature_doc_and_never_the_ledger(self):
        self.put("thing-test-ledger.md", self.LEDGER)
        self.put("thing.md", "the doc")
        lines = self.seed()
        self.assertEqual(read(os.path.join(self.wt, "docs/feature/thing.md")), "the doc")
        self.assertFalse(os.path.exists(os.path.join(self.wt, "docs/feature/thing-test-ledger.md")))
        self.assertEqual(os.listdir(os.path.join(self.wt, "docs/feature")), ["thing.md"])
        self.assertIn("docs/feature/thing.md", lines[0])

    def test_existing_doc_on_the_branch_is_left_alone(self):
        self.put("thing-test-ledger.md", self.LEDGER)
        self.put("thing.md", "from spec")
        os.makedirs(os.path.join(self.wt, "docs/feature"))
        with open(os.path.join(self.wt, "docs/feature/thing.md"), "w") as f:
            f.write("on branch")
        self.assertEqual(self.seed(), [])
        self.assertEqual(read(os.path.join(self.wt, "docs/feature/thing.md")), "on branch")

    def test_nothing_without_the_spec_file_header_or_with_none(self):
        self.put("thing-test-ledger.md", self.LEDGER)
        self.assertEqual(self.seed(), [])                     # no thing.md given
        self.put("thing.md")
        self.put("thing-test-ledger.md", self.LEDGER.replace("`docs/feature/thing.md`", "none"))
        self.assertEqual(self.seed(), [])
        self.put("thing-test-ledger.md", "# L\n\n**Suite:** `tests/X/`\n")
        self.assertEqual(self.seed(), [])
        os.remove(os.path.join(self.spec, "thing-test-ledger.md"))
        self.assertEqual(self.seed(), [])                     # no ledger at all
        self.assertEqual(os.listdir(self.wt), [])

    def test_a_header_path_that_leaves_the_worktree_is_ignored(self):
        self.put("thing-test-ledger.md", self.LEDGER.replace("docs/feature/thing.md", "../../escape/thing.md"))
        self.put("thing.md")
        self.assertEqual(self.seed(), [])
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "escape")))


class TestTimeout(unittest.TestCase):
    def setUp(self):
        self.rec = {"slug": "t1", "project": "rx-run-t1", "compose_file": "/c.yml", "service": "laravel.test",
                    "exec_user": "sail", "container": "rx-run-t1-laravel.test-1", "path": "/wt"}

    def test_command_runs_php_under_timeout_inside_the_container(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("WORKBOY_TEST_TIMEOUT_S", None)
            argv = pms.test_command(workboy, self.rec, ["--group=x"])
        self.assertEqual(argv[:4], ["docker", "compose", "-p", "rx-run-t1"])
        i = argv.index("timeout")
        self.assertEqual(argv[i:], ["timeout", "-k", "30", "2400", "php", "artisan", "test", "--env=testing", "--group=x"])
        self.assertLess(argv.index("laravel.test"), i)   # inside the container, after the service name

    def test_env_overrides_the_limit(self):
        with mock.patch.dict(os.environ, {"WORKBOY_TEST_TIMEOUT_S": "90"}):
            argv = pms.test_command(workboy, self.rec, ["--group=x"])
        self.assertEqual(argv[argv.index("timeout") + 3], "90")

    def test_leftover_kill_targets_only_this_runs_project(self):
        with mock.patch.object(pms, "run_capture", return_value=(0, "")) as rc:
            pms.kill_test_leftovers(workboy, self.rec)
        argv = rc.call_args[0][0]
        self.assertEqual(argv[:4], ["docker", "compose", "-p", "rx-run-t1"])
        self.assertEqual(argv[-3:], ["pkill", "-f", "phpunit|artisan test"])
        self.assertNotIn("rx-main", " ".join(argv))


class PmsPipelineFile(EngineCase):
    def test_loads_and_validates_with_a_repo_that_has_the_skills(self):
        home = os.path.join(self.tmp, "home")
        os.makedirs(home)
        for name in ("spec-tests", "test-writing", "feature-development", "rx-code-review"):
            d = os.path.join(self.repo, ".agents", "skills", name)
            os.makedirs(d)
            open(os.path.join(d, "SKILL.md"), "w").write("s")
        with mock.patch.dict(os.environ, {"HOME": home}):
            pipe = engine.load_pipeline(os.path.join(HERE, "pipelines", "pms-feature.toml"), None, self.repo)
        ids = [s["id"] for s in pipe["stages"]]
        self.assertEqual(ids[0], "harvest")
        self.assertIn("publish", [s["kind"] for s in pipe["stages"]])
        self.assertEqual(pipe["name"], "pms-feature")

    def test_missing_skill_is_reported(self):
        home = os.path.join(self.tmp, "home")
        os.makedirs(home)
        with mock.patch.dict(os.environ, {"HOME": home}), self.assertRaises(workboy.WorkboyError) as cm:
            engine.load_pipeline(os.path.join(HERE, "pipelines", "pms-feature.toml"), None, self.repo)
        self.assertIn("spec-tests", str(cm.exception))


if __name__ == "__main__":
    unittest.main()

"""Containers stop on every way a run ends, `workboy run reap`, and `workboy finish`. Real scratch-profile runs in temp
git repos, a temp data folder, and a fake `docker` on PATH that only writes down what it was asked. No real Docker."""

import contextlib
import io
import json
import os
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import containers  # noqa: E402
import dashboard as db  # noqa: E402
import engine  # noqa: E402
import featurebacklog  # noqa: E402
import finishrun  # noqa: E402
import runstatus  # noqa: E402
import workboy  # noqa: E402
import worktrees  # noqa: E402

FAKE_DOCKER = """#!/bin/sh
echo "$*" >> "$WB_DOCKER_LOG"
if [ "$1" = ps ]; then
  for p in $WB_DOCKER_PS; do echo "$p"; done
fi
exit 0
"""

GATE = """
[[stage]]
id = "g"
kind = "gate"
"""


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True, check=True).stdout.strip()


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="workboy-fin-", dir=testenv.DATA_DIR))
        self.repo = os.path.join(self.tmp, "repo")
        self.remote = os.path.join(self.tmp, "remote.git")
        self.data = os.path.join(self.tmp, "data")
        os.makedirs(self.repo)
        os.makedirs(self.data)
        git("init", "-q", "-b", "main", cwd=self.repo)
        git("config", "user.email", "t@example.com", cwd=self.repo)
        git("config", "user.name", "t", cwd=self.repo)
        with open(os.path.join(self.repo, "README"), "w") as f:
            f.write("hello\n")
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", "init", cwd=self.repo)
        git("init", "-q", "--bare", self.remote)
        git("remote", "add", "origin", self.remote, cwd=self.repo)
        git("push", "-q", "origin", "main", cwd=self.repo)   # so a new run branch has no unpushed commits
        self.common = os.path.join(self.repo, ".git")
        self.spec = os.path.join(self.tmp, "feature.md")
        with open(self.spec, "w") as f:
            f.write("Build the thing.\n")
        bindir = os.path.join(self.tmp, "bin")
        os.makedirs(bindir)
        shim = os.path.join(bindir, "docker")
        with open(shim, "w") as f:
            f.write(FAKE_DOCKER)
        os.chmod(shim, os.stat(shim).st_mode | stat.S_IEXEC)
        self.docker_log = os.path.join(self.tmp, "docker.log")
        self.env_backup = dict(os.environ)
        os.environ.update(WORKBOY_TICK="0.05", WORKBOY_DATA_DIR=self.data, WB_DOCKER_LOG=self.docker_log,
                          WB_DOCKER_PS="", PATH=bindir + os.pathsep + os.environ.get("PATH", ""),
                          WORKBOY_FAKE_SCRIPT=os.path.join(self.tmp, "script.json"))
        with open(os.environ["WORKBOY_FAKE_SCRIPT"], "w") as f:
            f.write("{}")
        # the scratch profile has no containers; in this process its runs get a pms-like compose project
        p = mock.patch.object(containers, "prefix_of", lambda rec: "rx-run-")
        p.start()
        self.addCleanup(p.stop)
        self.slugs = []

    def tearDown(self):
        for slug in self.slugs:
            try:
                st = engine.load_state(self.common, slug)
                # only the detached processes a run started; loop_main called in this process records our own pid
                if st.get("loop") and st["loop"]["pid"] not in (os.getpid(), 0, 1) and \
                        engine.loop_alive(self.common, slug):
                    os.kill(st["loop"]["pid"], signal.SIGKILL)
                if st.get("step") and engine.step_alive(st["step"]) and st["step"]["pid"] > 1:
                    os.killpg(st["step"]["pid"], signal.SIGKILL)
            except (OSError, workboy.WorkboyError, KeyError, ValueError):
                pass
        os.environ.clear()
        os.environ.update(self.env_backup)
        subprocess.run(["git", "-C", self.repo, "worktree", "prune"], capture_output=True)
        shutil.rmtree(self.tmp, ignore_errors=True)

    # ---- helpers
    def workboy(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = workboy.main(list(argv))
        return rc, out.getvalue(), err.getvalue()

    def docker_calls(self):
        try:
            with open(self.docker_log) as f:
                return [line.strip() for line in f if line.strip()]
        except OSError:
            return []

    def clear_docker(self):
        with contextlib.suppress(OSError):
            os.remove(self.docker_log)

    def stops(self):
        return [c for c in self.docker_calls() if c.endswith(" stop")]

    def wait(self, slug, statuses, timeout=30):
        end = time.time() + timeout
        st = None
        while time.time() < end:
            try:
                st = engine.load_state(self.common, slug)
            except (ValueError, OSError):
                time.sleep(0.02)
                continue
            if st["status"] in statuses:
                return st
            time.sleep(0.05)
        self.fail(f"run {slug} never reached {statuses}; last status {st and st['status']}")

    def wait_loop_gone(self, slug, timeout=15):
        end = time.time() + timeout
        while time.time() < end and engine.loop_alive(self.common, slug):
            time.sleep(0.05)
        self.assertFalse(engine.loop_alive(self.common, slug))

    def set_project(self, slug):
        rec = workboy.load_run(self.common, slug)
        rec["project"] = f"rx-run-{slug}"
        workboy.save_run(self.common, rec)

    def start_gate_run(self, slug):
        """A run waiting at a gate (its loop alive), with a recorded compose project."""
        self.slugs.append(slug)
        path = os.path.join(self.tmp, f"{slug}.toml")
        with open(path, "w") as f:
            f.write('name = "p"\ncleanup = false\n' + textwrap.dedent(GATE))
        rc, out, err = self.workboy("run", "start", slug, "--pipeline", path, "--spec", self.spec,
                                    "--profile", "scratch", "--repo", self.repo)
        self.assertEqual(rc, 0, err + out)
        self.wait(slug, ("waiting",))
        self.set_project(slug)

    def stopped_run(self, slug):
        """A run that was stopped by the owner: its loop ended, its worktree and branch are still there."""
        self.start_gate_run(slug)
        self.assertEqual(self.workboy("run", "stop", slug, "--repo", self.repo)[0], 0)
        self.wait(slug, ("stopped",))
        self.wait_loop_gone(slug)
        self.clear_docker()
        return workboy.load_run(self.common, slug)

    def set_state(self, slug, **kw):
        st = engine.load_state(self.common, slug)
        st.update(kw)
        engine.save_state(st)
        return st

    def activity_kinds(self, slug):
        p = os.path.join(engine.rdir(self.common, slug), "activity.jsonl")
        with open(p) as f:
            return [json.loads(line) for line in f if line.strip()]


# ---------------------------------------------------------------- containers stop on every exit path

class ContainersStop(Case):
    def test_loop_ending_stops_the_containers_and_logs_it(self):
        self.stopped_run("ends")
        engine.loop_main(self.common, "ends")
        self.assertEqual(self.stops(), ["compose -p rx-run-ends stop"])
        lines = [a for a in self.activity_kinds("ends") if a.get("kind") == "container"]
        self.assertTrue(lines and lines[-1].get("action") == "stop", lines)

    def test_engine_error_parks_and_stops(self):
        self.stopped_run("err")
        self.set_state("err", status="running")
        with mock.patch.object(containers, "ensure_up", return_value=[]), \
                mock.patch.object(engine, "tick", side_effect=RuntimeError("boom")), \
                contextlib.redirect_stderr(io.StringIO()):
            engine.loop_main(self.common, "err")
        st = engine.load_state(self.common, "err")
        self.assertEqual((st["status"], st["park_kind"]), ("parked", "engine_error"))
        self.assertEqual(self.stops(), ["compose -p rx-run-err stop"])

    def test_ctrl_c_stops(self):
        self.stopped_run("ctrlc")
        self.set_state("ctrlc", status="running")
        with mock.patch.object(containers, "ensure_up", return_value=[]), \
                mock.patch.object(engine, "tick", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                engine.loop_main(self.common, "ctrlc")
        self.assertEqual(self.stops(), ["compose -p rx-run-ctrlc stop"])
        self.assertFalse(engine.loop_alive(self.common, "ctrlc"))

    def test_sigterm_stops_and_restores_the_handler(self):
        self.stopped_run("term")
        self.set_state("term", status="running")
        before = signal.getsignal(signal.SIGTERM)

        def killed(st):
            os.kill(os.getpid(), signal.SIGTERM)
            time.sleep(2)
            return False
        with mock.patch.object(containers, "ensure_up", return_value=[]), \
                mock.patch.object(engine, "tick", side_effect=killed):
            with self.assertRaises(SystemExit) as cm:
                engine.loop_main(self.common, "term")
        self.assertEqual(cm.exception.code, 128 + signal.SIGTERM)
        self.assertEqual(self.stops(), ["compose -p rx-run-term stop"])
        self.assertEqual(signal.getsignal(signal.SIGTERM), before)

    def test_a_step_still_running_keeps_the_containers(self):
        self.stopped_run("keep")
        self.set_state("keep", status="running", step={"pid": 1, "stage": "g", "spec": "x"})
        with mock.patch.object(containers, "ensure_up", return_value=[]), \
                mock.patch.object(engine, "tick", return_value=False), \
                mock.patch.object(engine, "step_alive", return_value=True):
            engine.loop_main(self.common, "keep")
        self.assertEqual(self.stops(), [])
        self.assertIn("keep", [a.get("action") for a in self.activity_kinds("keep") if a.get("kind") == "container"])

    def step_spec(self, slug):
        sdir = os.path.join(self.tmp, f"step-{slug}")
        os.makedirs(sdir)
        spec = {"stage": {"id": "s", "kind": "shell"}, "step_dir": sdir, "run_dir": engine.rdir(self.common, slug),
                "common": self.common, "slug": slug, "visit": 1}
        path = os.path.join(sdir, "spec.json")
        with open(path, "w") as f:
            json.dump(spec, f)
        return path

    def test_step_outliving_its_loop_stops_the_containers(self):
        self.stopped_run("step")
        res = {"exit_code": 0, "text": "", "cost": 0.0, "session_id": None, "model": None, "limit_reset": None}
        with mock.patch.object(engine, "run_shell", return_value=dict(res)), \
                mock.patch.object(engine, "loop_alive", return_value=True):
            engine.step_main(self.step_spec("step"))
        self.assertEqual(self.stops(), [])   # the loop is alive: it stops them when it ends
        with mock.patch.object(engine, "run_shell", return_value=dict(res)), \
                mock.patch.object(engine, "loop_alive", return_value=False):
            os.rename(os.path.join(self.tmp, "step-step"), os.path.join(self.tmp, "step-old"))
            engine.step_main(self.step_spec("step"))
        self.assertEqual(self.stops(), ["compose -p rx-run-step stop"])

    def test_run_stop_with_a_dead_loop_stops(self):
        self.stopped_run("dead")
        self.set_state("dead", status="waiting")   # as if its loop was killed while it waited
        self.assertEqual(self.workboy("run", "stop", "dead", "--repo", self.repo)[0], 0)
        self.assertEqual(engine.load_state(self.common, "dead")["status"], "stopped")
        self.assertEqual(self.stops(), ["compose -p rx-run-dead stop"])

    def test_run_start_failing_after_the_worktree_stops(self):
        prof = workboy.load_profile("scratch")
        real = prof.provision

        def provision(fm, slug, *a):
            rec = real(fm, slug, *a)
            rec["project"] = f"rx-run-{slug}"
            fm.save_run(rec["git_common_dir"], rec)
            return rec
        path = os.path.join(self.tmp, "p.toml")
        with open(path, "w") as f:
            f.write('name = "p"\ncleanup = false\n' + textwrap.dedent(GATE))
        prof.provision = provision   # load_profile makes a fresh module each call: hand this one out
        with mock.patch.object(workboy, "load_profile", lambda name="pms": prof), \
                mock.patch.object(engine, "head_of", side_effect=RuntimeError("disk full")):
            with self.assertRaises(RuntimeError):
                self.workboy("run", "start", "bad", "--pipeline", path, "--spec", self.spec, "--profile", "scratch",
                             "--repo", self.repo)
        self.assertEqual(self.stops(), ["compose -p rx-run-bad stop"])

    def test_review_session_stops_on_error_and_holds_the_lock(self):
        self.stopped_run("rv")
        with self.assertRaises(ValueError):
            with containers.session():
                containers.track(self.common, "rv")
                self.assertTrue(containers.review_alive(self.common, "rv"))
                self.assertTrue(containers.run_alive(self.common, "rv"))
                raise ValueError("review failed")
        self.assertFalse(containers.review_alive(self.common, "rv"))
        self.assertEqual(self.stops(), ["compose -p rx-run-rv stop"])
        containers.track(self.common, "rv")   # outside a session: nothing
        self.assertFalse(containers.review_alive(self.common, "rv"))

    def test_closed_run_is_left_alone(self):
        rec = self.stopped_run("closed")
        rec["status"] = "closed"
        workboy.save_run(self.common, rec)
        self.assertFalse(containers.stop_run(self.common, "closed", "test"))
        self.assertEqual(self.docker_calls(), [])

    def test_resume_starts_the_containers_again(self):
        self.stopped_run("up")
        self.set_state("up", status="running")
        with mock.patch.object(containers, "ensure_up", return_value=["started the run's containers"]) as up, \
                mock.patch.object(engine, "tick", return_value=False):
            engine.loop_main(self.common, "up")
        up.assert_called_once_with(self.common, "up")
        with open(os.path.join(engine.rdir(self.common, "up"), "events.log")) as f:
            self.assertIn("started the run's containers", f.read())

    def test_resume_parks_when_the_containers_cannot_start(self):
        self.stopped_run("noup")
        self.set_state("noup", status="running", step=None)
        with mock.patch.object(containers, "ensure_up", side_effect=workboy.WorkboyError("mysql is down")), \
                mock.patch.object(engine, "tick", return_value=False):
            engine.loop_main(self.common, "noup")
        st = engine.load_state(self.common, "noup")
        self.assertEqual((st["status"], st["park_kind"]), ("parked", "check"))
        self.assertIn("mysql is down", st["park_reason"])

    def test_terminal_run_does_not_start_containers(self):
        self.stopped_run("term2")
        with mock.patch.object(containers, "ensure_up") as up:
            engine.loop_main(self.common, "term2")
        up.assert_not_called()


# ---------------------------------------------------------------- reap

class Reap(Case):
    def test_reap_only_touches_recorded_runs_that_nothing_drives(self):
        self.stopped_run("deadrun")
        self.start_gate_run("liverun")
        self.clear_docker()
        os.environ["WB_DOCKER_PS"] = "rx-run-deadrun rx-run-liverun rx-run-other foreign"
        out = io.StringIO()
        stopped, kept = containers.reap([self.repo], dry_run=True, out=out)
        self.assertEqual([p for p, _ in stopped], ["rx-run-deadrun"])
        self.assertEqual(self.stops(), [])   # dry run
        stopped, kept = containers.reap([self.repo], out=out)
        self.assertEqual([p for p, _ in stopped], ["rx-run-deadrun"])
        self.assertEqual([p for p, _ in kept], ["rx-run-liverun"])
        self.assertEqual(self.stops(), ["compose -p rx-run-deadrun stop"])
        rc, text, _ = self.workboy("run", "reap", "--repo", self.repo, "--dry-run")
        self.assertEqual(rc, 0)
        self.assertIn("would stop rx-run-deadrun", text)
        self.assertNotIn("rx-run-other", text)


# ---------------------------------------------------------------- finish

class Finish(Case):
    def finish(self, slug, **kw):
        kw.setdefault("yes", True)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            res = finishrun.finish(self.repo, self.common, slug, root=self.data, out=out, **kw)
        return res, out.getvalue()

    def status(self, slug):
        with open(runstatus.status_path(self.common, slug)) as f:
            return json.load(f)

    def test_refuses_while_running(self):
        self.start_gate_run("busy")
        with self.assertRaises(finishrun.FinishError) as cm:
            self.finish("busy", force=True)
        self.assertIn("still running", str(cm.exception))
        self.assertTrue(os.path.isdir(workboy.load_run(self.common, "busy")["path"]))
        self.assertEqual([c for c in self.docker_calls() if "down" in c], [])
        rc, _, err = self.workboy("finish", "busy", "--repo", self.repo, "--yes")
        self.assertEqual(rc, 1)

    def test_refuses_a_dirty_worktree_unless_forced(self):
        rec = self.stopped_run("dirty")
        with open(os.path.join(rec["path"], "wip.txt"), "w") as f:
            f.write("not committed\n")
        with self.assertRaises(finishrun.FinishError) as cm:
            self.finish("dirty")
        self.assertIn("uncommitted", str(cm.exception))
        self.assertTrue(os.path.isdir(rec["path"]))
        self.assertTrue(os.path.isdir(engine.rdir(self.common, "dirty")))
        self.assertEqual(self.docker_calls(), [])
        res, _ = self.finish("dirty", force=True)
        self.assertTrue(res["finished"])
        self.assertFalse(os.path.isdir(rec["path"]))

    def test_refuses_unpushed_commits_and_rescues_them_with_force_and_delete_branch(self):
        rec = self.stopped_run("unp")
        with open(os.path.join(rec["path"], "new.txt"), "w") as f:
            f.write("x\n")
        git("add", "-A", cwd=rec["path"])
        git("commit", "-q", "-m", "work", cwd=rec["path"])
        head = git("rev-parse", "HEAD", cwd=rec["path"])
        with self.assertRaises(finishrun.FinishError) as cm:
            self.finish("unp", delete_branch=True)
        self.assertIn("on no remote", str(cm.exception))
        res, _ = self.finish("unp", force=True, delete_branch=True)
        self.assertTrue(res["rescued"])
        self.assertEqual(git("rev-parse", res["rescued"], cwd=self.repo), head)
        self.assertEqual(git("branch", "--list", rec["branch"], cwd=self.repo), "")

    def test_no_terminal_and_no_yes_refuses(self):
        self.stopped_run("ask")
        with self.assertRaises(finishrun.FinishError):
            self.finish("ask", yes=False, interactive=False)
        with self.assertRaises(finishrun.FinishError):
            self.finish("ask", yes=False, interactive=True, ask=lambda out: False)
        self.assertTrue(os.path.isdir(engine.rdir(self.common, "ask")))

    def test_happy_path_and_twice_is_harmless(self):
        rec = self.stopped_run("ok")
        rd = engine.rdir(self.common, "ok")
        os.makedirs(os.path.join(rd, "calls"), exist_ok=True)
        with open(os.path.join(rd, "calls", "c1.json"), "w") as f:
            f.write("{}")
        with open(engine.report_path(self.common, "ok"), "w") as f:
            f.write("# Report\n")
        res, text = self.finish("ok")
        self.assertTrue(res["finished"] and not res["already"])
        self.assertIn("compose -p rx-run-ok down -v --remove-orphans", self.docker_calls())
        self.assertFalse(os.path.isdir(rec["path"]))
        self.assertFalse(os.path.isdir(rd))
        arch = finishrun.archive_dir(self.common, "ok")
        for name in ("activity.jsonl", "REPORT.md", os.path.join("calls", "c1.json"), "state.json", "run.json"):
            self.assertTrue(os.path.exists(os.path.join(arch, name)), name)
        with open(os.path.join(arch, "activity.jsonl")) as f:
            actions = [json.loads(line).get("action") for line in f if line.strip()]
        self.assertIn("finished", actions)
        self.assertIn("down", actions)
        st = self.status("ok")
        self.assertEqual((st["state"], st["closed"]), ("finished", True))
        self.assertEqual(runstatus.state_of({"status": "finished"}), "finished")
        self.assertNotEqual(git("branch", "--list", rec["branch"], cwd=self.repo), "")   # kept by default
        self.clear_docker()
        res, text = self.finish("ok")
        self.assertTrue(res["already"])
        self.assertIn("already finished", text)
        self.assertEqual(self.docker_calls(), [])
        rc, out, err = self.workboy("finish", "ok", "--repo", self.repo, "--yes")
        self.assertEqual(rc, 0, err)
        self.assertIn("already finished", out)
        with self.assertRaises(finishrun.FinishError):
            self.finish("never-was")

    def test_delete_branch(self):
        rec = self.stopped_run("br")
        self.finish("br", delete_branch=True)
        self.assertEqual(git("branch", "--list", rec["branch"], cwd=self.repo), "")
        self.assertTrue(self.status("br")["finish"]["branch_deleted"])

    def test_feature_backlog_moves_from_the_queue_map_folder(self):
        self.stopped_run("feat")
        featurebacklog.add("repo", "search", "add paging", root=self.data)
        os.makedirs(os.path.join(self.data, "backlog"))
        main = featurebacklog.main_path(self.data)
        with open(main, "w") as f:
            f.write("# Backlog\n")
        st = engine.load_state(self.common, "feat")
        st["vars"] = dict(st.get("vars") or {}, map=os.path.join(self.data, "plans", "repo", "search"))
        engine.save_state(st)
        p = finishrun.public(finishrun.plan(self.repo, self.common, "feat", root=self.data))
        self.assertEqual((p["feature"], p["feature_open"]), ("search", 1))
        res, text = self.finish("feat")
        self.assertEqual(len(res["moved"]), 1)
        with open(main) as f:
            self.assertIn("repo: add paging", f.read())
        self.assertEqual(self.status("feat")["finish"]["moved_to_backlog"], 1)
        res, _ = self.finish("feat")   # second time: nothing moves twice
        self.assertEqual(res["moved"], [])
        with open(main) as f:
            self.assertEqual(f.read().count("add paging"), 1)

    def test_feature_flag_calls_the_transfer(self):
        self.stopped_run("flag")
        featurebacklog.add("repo", "other", "write docs", root=self.data)
        with mock.patch.object(featurebacklog, "transfer", return_value=["- [ ] repo: write docs."]) as tr:
            res, _ = self.finish("flag", feature="other")
        tr.assert_called_once_with("repo", "other", root=self.data)
        self.assertEqual(res["moved"], ["- [ ] repo: write docs."])

    def test_review_finish_needs_a_recorded_worktree(self):
        import review
        with mock.patch.object(review, "load_setup", return_value={"key": "k1", "repo": {}}):
            with self.assertRaises(finishrun.FinishError):
                finishrun.locate(key="k1")


class Forget(unittest.TestCase):
    def test_forget_drops_one_row(self):
        tmp = tempfile.mkdtemp(prefix="workboy-forget-", dir=testenv.DATA_DIR)
        self.addCleanup(shutil.rmtree, tmp, True)
        cfg = {"data_dir": tmp}
        a, b = os.path.join(tmp, "a"), os.path.join(tmp, "b")
        with open(worktrees.state_path(cfg), "w") as f:
            json.dump({"entries": {a: {"path": a, "fingerprint": "1"}, b: {"path": b, "fingerprint": "2"}},
                       "meta": {}}, f)
        with mock.patch.object(worktrees, "save") as save:
            self.assertTrue(worktrees.forget(a, "gone", cfg))
            self.assertFalse(worktrees.forget(os.path.join(tmp, "c"), None, cfg))
        args = save.call_args_list[0][0]
        self.assertEqual([e["path"] for e in args[1]], [b])
        self.assertEqual(args[2]["cleaned"], "gone")
        self.assertEqual(save.call_count, 1)


# ---------------------------------------------------------------- dashboard

class DashboardFinish(Case):
    def test_finish_button_backend(self):
        self.assertTrue(db.can_finish({"state": "parked", "repo_path": "/r"}))
        self.assertFalse(db.can_finish({"state": "running", "repo_path": "/r"}))
        self.assertFalse(db.can_finish({"state": "finished", "repo_path": "/r"}))
        self.assertEqual(db.STATE_WORDS.get("finished") is not None, True)
        rec = self.stopped_run("dash")
        folder = "repo-dash"
        p = db.finish_plan(self.data, folder)
        self.assertFalse(p["blocked"])
        self.assertTrue(any(rec["path"] in line for line in p["removes"]))
        self.assertTrue(os.path.isdir(rec["path"]))   # the dry run removes nothing
        with open(os.path.join(rec["path"], "wip.txt"), "w") as f:
            f.write("x")
        with self.assertRaises(db.Refused) as cm:   # the page never forces
            db.finish_run(self.data, folder)
        self.assertEqual(cm.exception.status, 409)
        os.remove(os.path.join(rec["path"], "wip.txt"))
        res = db.finish_run(self.data, folder)
        self.assertEqual(res["rc"], 0)
        self.assertIn("finished", res["text"])
        self.assertFalse(os.path.isdir(rec["path"]))
        with self.assertRaises(db.Refused) as cm:   # finished: no Finish button any more
            db.finish_plan(self.data, folder)
        self.assertEqual(cm.exception.status, 409)
        row = [r for r in db.load_runs(self.data) if r["folder"] == folder][0]
        self.assertFalse(row["can_finish"])

    def test_refused_while_running(self):
        self.start_gate_run("live")
        with self.assertRaises(db.Refused) as cm:
            db.finish_plan(self.data, "repo-live")
        self.assertEqual(cm.exception.status, 409)


if __name__ == "__main__":
    unittest.main()

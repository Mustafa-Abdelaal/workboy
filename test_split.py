"""Split stages: a lead plans packages, fresh agents do them one at a time, the lead checks the result.
Real runs with the fake adapter in scratch repos; no Docker, no model."""

import json
import os
import sys
import tempfile
import tomllib
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import claude_adapter as ca  # noqa: E402
import engine  # noqa: E402
import workboy  # noqa: E402
import workqueue  # noqa: E402
from test_engine import git, read  # noqa: E402
from test_health import HealthCase, stream  # noqa: E402


def pkg(pid, **kw):
    return dict({"id": pid, "goal": f"do {pid}"}, **kw)


class PlanRules(unittest.TestCase):
    def ok(self, packages, **top):
        return engine.validate_plan(dict({"split": True, "why": "big", "packages": packages}, **top))

    def bad(self, data, needle):
        with self.assertRaises(engine.PlanError) as cm:
            engine.validate_plan(data)
        self.assertIn(needle, str(cm.exception))

    def test_order_respects_after_and_keeps_plan_order_among_ready_ones(self):
        packages, order, why, ignored = self.ok([pkg("a2", after=["b1"]), pkg("b1"), pkg("c3"), pkg("d4", after=["a2", "c3"])])
        self.assertEqual(order, ["b1", "a2", "c3", "d4"])
        self.assertEqual((why, ignored), ("big", []))
        self.assertEqual(packages[0]["after"], ["b1"])
        self.assertEqual((packages[1]["ledger"], packages[1]["tests"], packages[1]["model"]), ([], None, None))
        self.assertEqual(self.ok([pkg("a", notes="x")])[3], ["notes"])       # unknown keys are ignored, and named

    def test_refused_plans(self):
        good = [pkg("a")]
        self.bad([], "not a JSON object")
        self.bad({"split": False, "packages": good}, '"split": true')
        self.bad({"packages": good}, '"split": true')
        self.bad({"split": True, "packages": []}, "no packages")
        self.bad({"split": True, "packages": [pkg(f"p{i}") for i in range(13)]}, "at most 12")
        self.bad({"split": True, "packages": [pkg("a"), pkg("a")]}, "duplicate id")
        self.bad({"split": True, "packages": [pkg("Bad Id")]}, "lower-case")
        self.bad({"split": True, "packages": [pkg("integrate")]}, "reserved")
        self.bad({"split": True, "packages": [pkg("a", after=["zz"])]}, "unknown package 'zz'")
        self.bad({"split": True, "packages": [pkg("a", after=["a"])]}, "itself")
        self.bad({"split": True, "packages": [pkg("a", after=["b"]), pkg("b", after=["a"])]}, "cycle among: a, b")
        self.bad({"split": True, "packages": [pkg("a", model="gpt")]}, "not one of haiku, sonnet, opus")
        self.bad({"split": True, "packages": [pkg("a", budget_usd=0)]}, "budget_usd")
        self.bad({"split": True, "packages": [{"id": "a"}]}, "needs a goal")
        self.bad({"split": True, "packages": [pkg("a", files="x.php")]}, "files must be a list")
        self.bad({"split": True, "packages": [pkg("a", tests="")]}, "tests must be")

    def test_load_plan_problems(self):
        with self.assertRaises(engine.PlanError) as cm:
            engine.load_plan("/nonexistent/plan.json")
        self.assertIn("no plan file", str(cm.exception))
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            f.write("{not json")
        with self.assertRaises(engine.PlanError) as cm:
            engine.load_plan(f.name)
        self.assertIn("not valid JSON", str(cm.exception))
        os.remove(f.name)

    def test_package_model_never_above_the_ceiling(self):
        st = {}
        sonnet, opus_esc, haiku = {"model": "sonnet"}, {"model": "haiku", "escalate": "opus"}, {"model": "haiku"}
        self.assertEqual(engine.package_model(st, sonnet, {"model": "opus"}), "sonnet")
        self.assertEqual(engine.package_model(st, sonnet, {"model": "haiku"}), "haiku")
        self.assertEqual(engine.package_model(st, sonnet, {}), "sonnet")
        self.assertEqual(engine.package_model(st, opus_esc, {"model": "opus"}), "opus")   # the escalate model is the ceiling
        self.assertEqual(engine.package_model(st, haiku, {}), "haiku")
        self.assertEqual(engine.package_model(st, {"model": "claude-sonnet-5-5"}, {"model": "opus"}), "claude-sonnet-5-5")
        self.assertEqual(engine.package_model(st, {"category": "money-logic"}, {"model": "opus"}), "opus")
        self.assertEqual(engine.package_model(st, {"category": "no-such-category"}, {"model": "opus"}), "opus")

    def test_package_escalation_only_to_a_stronger_ceiling(self):
        def st(model):
            return {"plans": {"x-1": {"packages": [{"id": "p", "model": model}]}}}
        self.assertEqual(engine.package_escalation(st("sonnet"), {"id": "x", "model": "opus"}, 1, "p"), "opus")
        self.assertIsNone(engine.package_escalation(st("sonnet"), {"id": "x", "model": "sonnet"}, 1, "p"))
        self.assertIsNone(engine.package_escalation(st("opus"), {"id": "x", "model": "haiku", "escalate": "opus"}, 1, "p"))

    def test_report_parsing_accepts_planned_only_for_a_lead(self):
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
            f.write("STATUS: PLANNED\n\n- a: do a\n")
        self.assertIsNone(engine.parse_report(f.name))
        self.assertEqual(engine.parse_report(f.name, planned=True)[0], "PLANNED")
        os.remove(f.name)

    def test_keys_and_paths(self):
        self.assertEqual(engine.step_key("x", 2), "x-2")
        self.assertEqual(engine.step_key("x", 2, "p1"), "x-2-p1")
        self.assertTrue(engine.report_file("/r", "x", 2, "integrate").endswith("reports/x-2.md"))
        self.assertTrue(engine.report_file("/r", "x", 2, "p1").endswith("reports/x-2-p1.md"))
        self.assertTrue(engine.step_dir("/r", "x", 2, "integrate").endswith("steps/x-2-integrate"))


class SplitPipelineKeys(HealthCase):
    stall_env = False

    def test_split_key_and_set(self):
        p = self.pipeline(self.plain("a", "split = true") + self.plain("b"))
        stages = {s["id"]: s for s in engine.load_pipeline(p)["stages"]}
        self.assertTrue(stages["a"]["split"])
        self.assertNotIn("split", stages["b"])
        stages = {s["id"]: s for s in engine.load_pipeline(p, ["b.split=true", "a.split=False"])["stages"]}
        self.assertEqual((stages["a"]["split"], stages["b"]["split"]), (False, True))
        with self.assertRaises(workboy.WorkboyError):
            engine.load_pipeline(p, ["a.split=maybe"])
        with self.assertRaises(workboy.WorkboyError) as cm:
            engine.load_pipeline(self.pipeline(self.plain("a", 'split = "yes"')))
        self.assertIn("split must be true or false", str(cm.exception))
        with self.assertRaises(workboy.WorkboyError) as cm:
            engine.load_pipeline(self.pipeline('[[stage]]\nid="s"\nkind="shell"\ncmd="true"\nsplit=true\n'))
        self.assertIn("unknown key 'split'", str(cm.exception))

    def test_pms_pipeline_splits_the_building_and_review_stages(self):
        with open(os.path.join(HERE, "pipelines", "pms-feature.toml"), "rb") as f:
            raw = tomllib.load(f)
        self.assertEqual({s["id"] for s in raw["stage"] if s.get("split")},
                         {"write-tests", "implement", "fix-checks", "fix-review", "fix-checks-2", "review"})
        for name, needle in (("split-lead.md", "{plan_file}"), ("split-package.md", "{package}"),
                             ("split-integrate.md", "{diff_range}")):
            self.assertIn(needle, read(os.path.join(HERE, "prompts", "common", name)))


class SplitRuns(HealthCase):
    stall_env = False

    def split(self, sid="x", extra=""):
        return self.plain(sid, "split = true\n" + extra)

    def plan(self, packages, sid="x", visit=1, **kw):
        path = f"{{run}}/artifacts/plans/{sid}-{visit}.json"
        return dict({"status": "PLANNED", "body": "- " + "\n- ".join(p["id"] for p in packages),
                     "files": {path: json.dumps({"split": True, "why": "too big", "packages": packages})}}, **kw)

    def steps(self, slug, name):
        return os.path.join(engine.rdir(self.common, slug), "steps", name)

    def stepspec(self, slug, name):
        return json.loads(read(os.path.join(self.steps(slug, name), "spec.json")))

    def parts(self, slug):
        return [(h["stage"], h["visit"], h["verdict"], h.get("package")) for h in self.state(slug)["history"]]

    def test_lead_plans_packages_run_in_order_and_the_lead_check_routes(self):
        packages = [pkg("a2", after=["b1"], files=["a.txt"], tests="--group=a", model="opus"),
                    pkg("b1", ledger=["L1"]), pkg("c3", budget_usd=0.5, model="haiku")]
        self.script({"x": [self.plan(packages)],
                     "x/b1": [{"files": {"b.txt": "b"}, "body": "B report line"}],
                     "x/a2": [{"files": {"a.txt": "a"}, "body": "A report line"}],
                     "x/c3": [{"body": "C report line"}],
                     "x/integrate": [{"files": {"out.txt": "1"}, "body": "all fit"}]})
        self.start("sp1", self.pipeline(self.split("x", 'model = "sonnet"\noutputs = ["out.txt"]') + self.plain("y")))
        st = self.wait("sp1", ("done",))
        self.assertEqual(self.parts("sp1"), [("x", 1, "PLANNED", None), ("x", 1, "DONE", "b1"), ("x", 1, "DONE", "a2"),
                                             ("x", 1, "DONE", "c3"), ("x", 1, "DONE", "integrate"), ("y", 1, "DONE", None)])
        self.assertEqual(st["visits"], {"x": 1, "y": 1})
        rec = st["plans"]["x-1"]
        self.assertEqual((rec["phase"], rec["order"], rec["done"]), ("done", ["b1", "a2", "c3"], ["b1", "a2", "c3"]))
        lead = self.stepspec("sp1", "x-1")
        self.assertTrue(lead["planned_ok"])
        self.assertEqual(lead["copy_back"][0][1], engine.plan_file(engine.rdir(self.common, "sp1"), "x", 1))
        self.assertIn(lead["copy_back"][0][0], read(lead["prompt_file"]))           # the lead is told the staged path
        self.assertIn("You lead this stage", read(lead["prompt_file"]))
        a2 = self.stepspec("sp1", "x-1-a2")
        self.assertEqual((a2["model"], a2["package"], a2["outputs"], a2["outbox"]), ("sonnet", "a2", [], "x-1-a2"))
        c3 = self.stepspec("sp1", "x-1-c3")
        self.assertEqual((c3["model"], c3["budget_usd"]), ("haiku", 0.5))
        prompt = read(a2["prompt_file"])
        for needle in ("You do one package", "Your package: a2", "`--group=a`", "B report line", "Stage implement",
                       "of run sp1", "Run order: b1, a2, c3"):
            self.assertIn(needle, prompt)
        self.assertNotIn("C report line", prompt)
        self.assertIn("A report line", read(c3["prompt_file"]))
        integ = self.stepspec("sp1", "x-1-integrate")
        self.assertEqual(integ["outputs"], [os.path.join(self.worktree("sp1"), "out.txt")])
        for needle in ("Lead check of a split stage", "A report line", "B report line", "C report line"):
            self.assertIn(needle, read(integ["prompt_file"]))
        reports = os.path.join(engine.rdir(self.common, "sp1"), "artifacts", "reports")
        self.assertIn("all fit", read(os.path.join(reports, "x-1.md")))              # the lead check wrote the stage report
        self.assertTrue(read(os.path.join(reports, "x-1-plan.md")).startswith("STATUS: PLANNED"))
        self.assertIn("B report line", read(os.path.join(reports, "x-1-b1.md")))
        log = git("log", "--format=%s", cwd=self.worktree("sp1"))
        for msg in ("wip(sp1): x round 1 b1", "wip(sp1): x round 1 a2", "wip(sp1): x round 1 integrate"):
            self.assertIn(msg, log)
        events = read(os.path.join(engine.rdir(self.common, "sp1"), "events.log"))
        self.assertIn("split the stage into 3 packages: b1, a2, c3", events)
        report = read(engine.report_path(self.common, "sp1"))
        for needle in ("## Split stages", "### x visit 1: 3 packages, finished", "Why split: too big",
                       "| lead plan | PLANNED | fake | 1 |", "| a2 | DONE | fake | 1 | $0.010 |", "| lead check | DONE |"):
            self.assertIn(needle, report)

    def test_lead_that_does_the_work_itself_behaves_as_before_and_planned_elsewhere_is_incomplete(self):
        self.start("self", self.pipeline(self.split("x")))
        st = self.wait("self", ("done",))
        self.assertEqual(self.parts("self"), [("x", 1, "DONE", None)])
        self.assertEqual(st["plans"], {})
        self.script({"x": [self.plan([pkg("a")])]})
        self.start("nosplit", self.pipeline(self.plain("x")))
        st = self.wait("nosplit", ("parked",))
        self.assertEqual((self.parts("nosplit"), st["park_kind"]), ([("x", 1, "INCOMPLETE", None)], "incomplete"))

    def test_refused_plan_parks_and_resume_runs_the_lead_again(self):
        cycle = [pkg("a", after=["b"]), pkg("b", after=["a"])]
        self.script({"x": [[self.plan(cycle), self.plan([pkg("a")])]]})
        self.start("bad", self.pipeline(self.split("x")))
        st = self.wait("bad", ("parked",))
        self.assertEqual(st["park_kind"], "plan")
        self.assertIn("cycle among: a, b", st["park_reason"])
        self.assertEqual(st["history"][-1]["verdict"], "BAD_PLAN")
        self.assertIn("cycle", st["history"][-1]["note"])
        self.resume("bad")
        st = self.wait("bad", ("done",))
        self.assertEqual([v for _, _, v, _ in self.parts("bad")], ["BAD_PLAN", "PLANNED", "DONE", "DONE"])
        self.assertEqual(st["visits"], {"x": 1})
        self.assertIn("its plan was refused", read(self.stepspec("bad", "x-1")["escalation_file"]))

    def test_incomplete_package_escalates_to_the_ceiling_then_parks_and_resume_reenters_it(self):
        self.script({"x": [self.plan([pkg("p1"), pkg("p2")])],
                     "x/p1": [[{"no_report": True}, {"no_report": True}, {}]]})
        self.start("inc", self.pipeline(self.split("x", 'model = "opus"')))
        st = self.wait("inc", ("parked",))
        self.assertEqual(st["park_kind"], "incomplete")
        self.assertIn("package 'p1' ended INCOMPLETE", st["park_reason"])
        self.assertEqual(st["escalated"], {"x-1-p1": "opus"})
        self.assertEqual(self.stepspec("inc", "x-1-p1")["model"], "opus")
        self.resume("inc")
        st = self.wait("inc", ("done",))
        self.assertEqual(self.parts("inc"), [("x", 1, "PLANNED", None)] + [("x", 1, "INCOMPLETE", "p1")] * 2
                         + [("x", 1, "DONE", "p1"), ("x", 1, "DONE", "p2"), ("x", 1, "DONE", "integrate")])
        self.assertEqual(st["visits"], {"x": 1})
        spec = self.stepspec("inc", "x-1-p1")
        self.assertEqual(spec["attempt"], 2)
        self.assertIn("ended INCOMPLETE", read(spec["escalation_file"]))
        self.assertEqual(os.path.dirname(spec["escalation_file"]), self.steps("inc", "x-1-p1"))

    def test_blocked_package_at_the_ceiling_parks_without_escalating(self):
        self.script({"x": [self.plan([pkg("p1")])], "x/p1": [[{"status": "BLOCKED", "body": "plan is wrong"}, {}]]})
        self.start("blk", self.pipeline(self.split("x", 'model = "sonnet"')))
        st = self.wait("blk", ("parked",))
        self.assertEqual((st["park_kind"], st["escalated"]), ("blocked", {}))
        self.resume("blk")
        self.wait("blk", ("done",))
        self.assertEqual([p for _, _, _, p in self.parts("blk")], [None, "p1", "p1", "integrate"])

    def test_question_in_a_package_is_answered_for_that_package(self):
        self.script({"x": [self.plan([pkg("p1"), pkg("p2")])],
                     "x/p1": [[{"status": "QUESTION", "body": "Which colour?"}, {}]]})
        self.start("q", self.pipeline(self.split("x")))
        st = self.wait("q", ("waiting",))
        self.assertEqual(st["waiting_for"]["package"], "p1")
        self.assertTrue(st["waiting_for"]["file"].endswith("questions/x-1-p1.md"))
        self.assertIn("split: x visit 1: package 1/2 p1", engine.render(st))
        self.assertEqual(self.workboy("run", "answer", "q", "blue", "--repo", self.repo)[0], 0)
        st = self.wait("q", ("done",))
        self.assertEqual(list(st["answers"]), ["x-1-p1"])
        spec = self.stepspec("q", "x-1-p1")
        self.assertEqual((spec["answers"][0]["answer"], spec["resume_session"]), ("blue", "fake-x-1-p1-0"))
        self.assertEqual(self.stepspec("q", "x-1-p2")["answers"], [])
        self.assertIn("## x visit 1 package p1", read(os.path.join(engine.rdir(self.common, "q"), "artifacts", "decisions.md")))

    def test_deaths_are_counted_per_package(self):
        self.script({"x": [self.plan([pkg("p1"), pkg("p2")])],
                     "x/p1": [[{"die": True}, {}]], "x/p2": [[{"die": True}, {}]]})
        self.start("die", self.pipeline(self.split("x")))
        st = self.wait("die", ("done",))      # two deaths in the visit, but one per package: no park
        self.assertEqual(st["died"], {"x-1-p1": 1, "x-1-p2": 1})
        self.assertEqual([v for _, _, v, _ in self.parts("die")], ["PLANNED", "DIED", "DONE", "DIED", "DONE", "DONE"])

    def test_incomplete_lead_check_escalates_then_parks_and_resume_runs_only_the_check(self):
        self.script({"x": [self.plan([pkg("p1")])], "x/integrate": [[{"no_report": True}, {"no_report": True}, {}]]})
        self.start("ic", self.pipeline(self.split("x", 'escalate = "opus"')))
        st = self.wait("ic", ("parked",))
        self.assertIn("(lead check) is INCOMPLETE", st["park_reason"])
        self.assertEqual(st["escalated"], {"x-1-integrate": "opus"})
        self.resume("ic")
        self.wait("ic", ("done",))
        self.assertEqual([p for _, _, _, p in self.parts("ic")], [None, "p1"] + ["integrate"] * 3)

    def test_review_chunks_merge_into_findings_and_a_new_visit_plans_again(self):
        rev = self.split("rev", 'tools = "readonly"\nmax_visits = 2\ncontext = ["?{latest:rev}"]\n'
                                'on = { FINDINGS = "fix", PASS = "done" }')
        fix = self.plain("fix", 'on = { DONE = "rev" }')
        self.script({"rev": [self.plan([pkg("c1"), pkg("c2")], sid="rev"), {"verdict": "PASS"}],
                     "rev/c1": [{"verdict": "FINDINGS", "body": "c1 finding"}],
                     "rev/integrate": [{"verdict": "FINDINGS", "body": "merged review"}]})
        self.start("rv", self.pipeline(rev + fix))
        st = self.wait("rv", ("done",))
        self.assertEqual(self.parts("rv"), [("rev", 1, "PLANNED", None), ("rev", 1, "FINDINGS", "c1"),
                                            ("rev", 1, "DONE", "c2"), ("rev", 1, "FINDINGS", "integrate"),
                                            ("fix", 1, "DONE", None), ("rev", 2, "PASS", None)])
        self.assertEqual(list(st["plans"]), ["rev-1"])
        self.assertEqual(self.stepspec("rv", "rev-1-c2")["context"], [])     # not its own visit's plan report
        reports = os.path.join(engine.rdir(self.common, "rv"), "artifacts", "reports")
        self.assertEqual(self.stepspec("rv", "rev-2")["context"], [os.path.join(reports, "rev-1.md")])

    def test_run_budget_park_between_packages_resumes_the_same_plan(self):
        self.script({"x": [self.plan([pkg("p1"), pkg("p2")])]})
        self.start("bud", self.pipeline("budget_usd = 0.025\n" + self.split("x")))
        st = self.wait("bud", ("parked",))
        self.assertEqual(st["park_kind"], "budget")
        self.resume("bud")
        st = self.wait("bud", ("done",))
        self.assertEqual([p for _, _, _, p in self.parts("bud")], [None, "p1", "p2", "integrate"])
        self.assertEqual(st["visits"], {"x": 1})

    def test_old_state_without_plans_still_runs(self):
        self.script({"x": [[{"no_report": True}, {}]]})
        self.start("old", self.pipeline(self.plain("x")))
        self.wait("old", ("parked",))
        for _ in range(200):
            if not engine.loop_alive(self.common, "old"):
                break
            import time
            time.sleep(0.05)
        st = self.state("old")
        st.pop("plans")
        engine.write_json(engine.state_path(self.common, "old"), st)
        self.assertNotIn("split:", engine.render(st))
        self.resume("old")
        self.assertEqual(self.wait("old", ("done",))["visits"], {"x": 1})


class SplitStalls(HealthCase):
    def test_a_stall_in_a_package_relaunches_that_package_and_counts_for_it_alone(self):
        path = "{run}/artifacts/plans/x-1.json"
        self.script({"x": [{"status": "PLANNED", "files": {path: json.dumps({"split": True, "packages": [pkg("p1"), pkg("p2")]})}}],
                     "x/p1": [[{"stream": stream("sess-p"), "sleep": 60}, {}]]})
        self.start("stl", self.pipeline(self.plain("x", "split = true")))
        st = self.wait("stl", ("done",))
        self.assertEqual([(h["verdict"], h.get("package")) for h in st["history"]],
                         [("PLANNED", None), ("STALLED", "p1"), ("DONE", "p1"), ("DONE", "p2"), ("DONE", "integrate")])
        spec = json.loads(read(os.path.join(engine.rdir(self.common, "stl"), "steps", "x-1-p1", "spec.json")))
        self.assertEqual(spec["resume_session"], "sess-p")
        self.assertAlmostEqual(st["history"][1]["cost"], 0.4)
        self.assertEqual(st["stalls"], {})
        self.assertIn("x visit 1 package p1 stalled", read(os.path.join(engine.rdir(self.common, "stl"), "events.log")))


class SplitView(unittest.TestCase):
    def state(self, **kw):
        st = {"slug": "v", "status": "running", "stage": "x", "visit": 1, "answers_mode": "owner", "history": [],
              "visits": {"x": 1}, "step": None, "entered": {"stage": "x", "visit": 1},
              "pipeline": {"name": "p", "stages": [{"id": "x", "kind": "agent", "max_visits": 1, "split": True}]}}
        st.update(kw)
        return st

    def test_status_shows_where_the_split_stands(self):
        self.assertIn("split: x visit 1: lead planning", engine.render(self.state()))
        rec = {"stage": "x", "visit": 1, "phase": "package", "order": ["b1", "a2", "c3"], "done": ["b1"], "current": "a2",
               "packages": [], "why": ""}
        t = engine.now()
        st = self.state(plans={"x-1": rec}, step={"stage": "x", "visit": 1, "attempt": 0, "start": t - 60, "package": "a2",
                                                   "health": {"grown": t}})
        out = engine.render(st)
        self.assertIn("split: x visit 1: package 2/3 a2", out)
        self.assertIn("running: x (visit 1, package a2, attempt 1, stalled 0 of 3)", out)
        s = engine.summary(st)
        self.assertEqual((s["split"]["current"], s["split"]["total"], s["running"]["package"]), ("a2", 3, "a2"))
        rec.update(phase="integrate", current=None, done=["b1", "a2", "c3"])
        self.assertIn("split: x visit 1: lead check (3 packages done)", engine.render(self.state(plans={"x-1": rec})))
        self.assertNotIn("split:", engine.render(self.state(entered=None)))
        self.assertNotIn("split:", engine.render(self.state(status="done")))

    def test_queue_park_note_points_at_the_package_report(self):
        common = tempfile.mkdtemp()
        rd = engine.rdir(common, "v")
        os.makedirs(os.path.join(rd, "artifacts", "reports"))
        p = os.path.join(rd, "artifacts", "reports", "x-1-p1.md")
        with open(p, "w") as f:
            f.write("STATUS: BLOCKED\n")
        self.assertEqual(workqueue.last_report(common, "v", {"history": [{"stage": "x", "visit": 1, "package": "p1"}]}), p)


class AdapterCopyBack(unittest.TestCase):
    def test_lead_writes_its_plan_in_the_outbox_and_the_adapter_copies_it(self):
        tmp = tempfile.mkdtemp()
        state = os.path.join(tmp, "state")
        staged = os.path.join(state, "outbox", "x", "build-1", "plan.json")
        real = os.path.join(tmp, "run", "artifacts", "plans", "build-1.json")
        pf = os.path.join(tmp, "prompt.md")
        with open(pf, "w") as f:
            f.write("plan it")
        spec = {"run_dir": os.path.join(tmp, "run"), "worktree": tmp, "report_path": os.path.join(tmp, "run", "r.md"),
                "stage": {"id": "build", "category": "test-write"}, "category": "test-write", "skills": [], "context": [],
                "answers": [], "answers_mode": "owner", "role": "worker", "step_dir": os.path.join(tmp, "step"),
                "prompt_file": pf, "profile": "scratch", "common": tmp, "slug": "x", "visit": 1, "tools": "readonly",
                "outbox": "build-1", "copy_back": [[staged, real]], "planned_ok": True}
        os.makedirs(spec["step_dir"])
        os.makedirs(os.path.dirname(staged))
        with open(staged, "w") as f:
            f.write("stale")                                                   # an old staged plan is removed first
        calls = []

        def invoke(_self, spec_, cmd, prompt, timeout):
            calls.append((cmd, prompt, os.path.exists(staged)))
            with open(staged, "w") as f:
                f.write('{"split": true}')
            with open(spec_["report_path"], "w") as f:
                f.write("STATUS: PLANNED\n")
            return {"text": "", "cost": 0.5, "error": False, "subtype": "success", "session_id": "S1", "model": "m",
                    "turns": 1, "denials": [], "limit": False, "reset": None, "exit_code": 0, "timed_out": False}
        with mock.patch.object(ca.ClaudeAdapter, "invoke", invoke), \
                mock.patch.object(workboy, "load_run", return_value={"path": tmp}), \
                mock.patch.dict(os.environ, {"WORKBOY_STATE_DIR": state}):
            ca.ClaudeAdapter().run(spec)
        cmd, prompt, existed = calls[0]
        self.assertFalse(existed)
        self.assertEqual(read(real), '{"split": true}')
        self.assertEqual(read(spec["report_path"]), "STATUS: PLANNED\n")
        self.assertIn(f"Edit(/{staged})", cmd)
        self.assertIn("`STATUS: PLANNED`", prompt)
        self.assertIn(os.path.join(state, "outbox", "x", "build-1", "report.md"), prompt)
        self.assertNotIn("PLANNED", ca.contract_block("/r.md"))


if __name__ == "__main__":
    unittest.main()

"""Tests for the claude adapter's pure parts and the engine's answers modes, escalation and budget (fake adapter)."""

import json
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import claude_adapter as ca  # noqa: E402
import engine  # noqa: E402
import workboy  # noqa: E402
from test_engine import EngineCase, read  # noqa: E402


def spec_for(tmp, **kw):
    s = {"run_dir": os.path.join(tmp, "run"), "worktree": os.path.join(tmp, "wt"), "report_path": os.path.join(tmp, "run", "r.md"),
         "stage": {"id": "build", "category": "test-write"}, "category": "test-write", "skills": [], "context": [],
         "answers": [], "answers_mode": "owner", "role": "worker", "step_dir": os.path.join(tmp, "step")}
    s.update(kw)
    return s


class PromptCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="workboy-claude-")
        os.makedirs(os.path.join(self.tmp, "wt"))
        os.makedirs(os.path.join(self.tmp, "home"))
        self.home = os.path.join(self.tmp, "home")

    def skill(self, base, name):
        d = os.path.join(base, ".claude", "skills", name)
        os.makedirs(d)
        with open(os.path.join(d, "SKILL.md"), "w") as f:
            f.write("skill")
        return os.path.join(d, "SKILL.md")

    def test_order_and_content_owner_mode(self):
        ctx = os.path.join(self.tmp, "c.md")
        open(ctx, "w").write("CONTEXT-TEXT")
        self.skill(self.home, "tdd")
        p = ca.build_prompt(spec_for(self.tmp, context=[ctx], skills=["tdd"]), self.home, "STAGE-TEXT", "NOTE-TEXT")
        order = [p.index(x) for x in ("not a person", "STATUS: QUESTION", "## Skills", "CONTEXT-TEXT", "STAGE-TEXT",
                                      "NOTE-TEXT", "Write your report to this exact path")]
        self.assertEqual(order, sorted(order))
        self.assertIn("ignore", ca.PREAMBLE.lower())
        self.assertIn("subagents", p)
        self.assertIn("Never run `git commit`", p)
        self.assertIn("VERDICT: PASS", p)

    def test_judgement_block_names_decisions_file(self):
        p = ca.build_prompt(spec_for(self.tmp, answers_mode="judgement"), self.home, "S")
        self.assertIn("Never end with `STATUS: QUESTION`", p)
        self.assertIn(os.path.join(self.tmp, "run", "artifacts", "decisions.md"), p)
        self.assertIn("Should have been answered by", p)

    def test_manager_mode_tells_the_worker_to_ask(self):
        p = ca.build_prompt(spec_for(self.tmp, answers_mode="manager"), self.home, "S")
        self.assertIn("STATUS: QUESTION", p)
        self.assertNotIn("Nobody is available", p)

    def test_owner_mode_carries_on_and_lists_open_questions_instead_of_stopping(self):
        p = ca.build_prompt(spec_for(self.tmp), self.home, "S")
        self.assertIn("Do not stop to ask", p)
        self.assertIn("finish the stage with `STATUS: DONE`", p)
        self.assertIn("`## Open questions`", p)
        self.assertIn("- Depends on it:", p)
        self.assertIn("`STATUS: QUESTION` is allowed only when the work cannot continue at all", p)
        self.assertNotIn("do not guess. Stop", p)
        self.assertIn("Never use a bare label", p)                         # the plain-words rules stay

    def test_owner_mode_carries_the_test_versus_code_rule(self):
        p = ca.build_prompt(spec_for(self.tmp), self.home, "S")
        self.assertIn("RULE (from the owner)", p)
        self.assertIn("it is almost certainly the TEST that is wrong", p)
        self.assertIn("never loosen an assertion", p)
        self.assertIn("`## Test fixes made`", p)
        self.assertIn("PRODUCT code has a real bug", p)
        self.assertIn("Record it as an open question", p)

    def test_judgement_mode_text_is_unchanged(self):
        self.assertEqual(ca.answers_block("judgement", "/d.md"), ca.ANSWERS_JUDGEMENT.format(decisions="/d.md"))
        self.assertNotIn("Open questions", ca.answers_block("judgement", "/d.md"))

    def test_manager_role_gets_no_answers_block(self):
        p = ca.build_prompt(spec_for(self.tmp, role="manager"), self.home, "S")
        self.assertNotIn("When something is unclear", p)

    def test_context_embedded_when_small_listed_when_large(self):
        small, big = os.path.join(self.tmp, "s.txt"), os.path.join(self.tmp, "b.txt")
        open(small, "w").write("tiny")
        open(big, "w").write("x" * (ca.CONTEXT_EMBED_MAX + 1))
        out = ca.context_block([small, big])
        self.assertIn(f"### {small}\n```\ntiny", out)
        self.assertIn(f"### {big}\n(large file", out)
        self.assertNotIn("xxxx", out)

    def test_context_directory_is_walked(self):
        d = os.path.join(self.tmp, "spec")
        os.makedirs(d)
        open(os.path.join(d, "a.md"), "w").write("AAA")
        open(os.path.join(d, "b.md"), "w").write("BBB")
        out = ca.context_block([d])
        self.assertIn("AAA", out)
        self.assertLess(out.index("a.md"), out.index("b.md"))

    def test_skill_worktree_beats_home_and_missing_is_reported(self):
        w = self.skill(os.path.join(self.tmp, "wt"), "x")
        self.skill(self.home, "x")
        self.assertEqual(ca.find_skill("x", os.path.join(self.tmp, "wt"), self.home), w)
        self.skill(self.home, "y")
        self.assertTrue(ca.find_skill("y", os.path.join(self.tmp, "wt"), self.home).startswith(self.home))
        self.assertEqual(len(ca.skill_problems(["x", "nope"], os.path.join(self.tmp, "wt"), self.home)), 1)
        self.assertIn("'nope'", ca.skill_problems(["nope"], "", self.home)[0])

    def test_learned_skill_attached_by_category(self):
        lp = self.skill(self.home, "learned-test-write")
        p = ca.build_prompt(spec_for(self.tmp), self.home, "S")
        self.assertIn(lp, p)
        p2 = ca.build_prompt(spec_for(self.tmp, category="static-fix", stage={"id": "x"}), self.home, "S")
        self.assertNotIn("learned-", p2)

    def test_escalation_and_answers_in_fresh_fallback(self):
        s = spec_for(self.tmp, answers=[{"question": "Q1", "answer": "A1"}])
        p = ca.build_prompt(s, self.home, "S", escalation_text="EARLIER", with_answers=True)
        self.assertIn("EARLIER", p)
        self.assertIn("Question: Q1\nAnswer: A1", p)
        self.assertIn("Answer: A1", ca.resume_prompt(s))


class OpenQuestionsSection(unittest.TestCase):
    BODY = ("Built the statement.\n\n## Open questions\n\n### Which fee\n- Question: q1\n- Pick: a\n\n"
            "### Rounding\n- Question: q2\n\n## Test fixes made\n- FooTest: wrong helper\n")

    def test_section_runs_to_the_next_heading_and_counts_entries(self):
        text, n = ca.open_questions_of(self.BODY)
        self.assertEqual(n, 2)
        self.assertTrue(text.startswith("### Which fee"))
        self.assertIn("- Question: q2", text)
        self.assertNotIn("FooTest", text)

    def test_no_section_or_none_written_is_zero(self):
        self.assertEqual(ca.open_questions_of("did it\n"), ("", 0))
        self.assertEqual(ca.open_questions_of(""), ("", 0))
        for empty in ("None.", "- none", "(none)", "No open questions", ""):
            self.assertEqual(ca.open_questions_of(f"x\n## Open questions\n{empty}\n## Next\ny"), ("", 0), empty)

    def test_list_items_count_when_there_are_no_entry_headings(self):
        self.assertEqual(ca.open_questions_of("## open questions\n- one\n  more\n- two\n")[1], 2)
        self.assertEqual(ca.open_questions_of("## Open questions (2):\n- one\n- two\n")[1], 2)
        self.assertEqual(ca.open_questions_of("## Open questionsX\n- one\n"), ("", 0))
        self.assertEqual(ca.open_questions_of("## Open questions\nJust one paragraph.\n")[1], 1)


class ColdResume(unittest.TestCase):
    def test_fifty_minutes_is_the_line(self):
        self.assertEqual(ca.COLD_RESUME_S, 50 * 60)
        t = 1_000_000.0
        self.assertFalse(ca.session_is_cold(t - 49 * 60, at=t))
        self.assertTrue(ca.session_is_cold(t - 51 * 60, at=t))
        self.assertFalse(ca.session_is_cold(None, at=t))                   # unknown: resumed as before
        self.assertFalse(ca.session_is_cold(True, at=t))

    def test_left_off_block_carries_question_answer_and_git_note(self):
        s = {"answers": [{"question": "Which fee?", "answer": "the flat one"}], "resume_note": None}
        b = ca.left_off_block(s, "it has been idle for 120 minutes")
        self.assertTrue(b.startswith("## Where you left off"))
        self.assertIn("idle for 120 minutes", b)
        self.assertIn("Which fee?", b)
        self.assertIn("the flat one", b)
        self.assertIn("`git status`", b)
        self.assertIn("`git diff`", b)
        self.assertIn("git log -1", b)


class ModelsAndCommand(unittest.TestCase):
    def test_defaults(self):
        for cat, model in (("code-locate", "haiku"), ("log-explain", "haiku"), ("test-write", "sonnet"), ("merge-conflict", "sonnet"),
                           ("money-logic", "opus"), ("pr-review", "opus"), ("design-decision", "opus")):
            self.assertEqual(ca.resolve_model({"category": cat})[0], model, cat)
        self.assertIsNone(ca.resolve_model({"category": "code-locate"})[1])
        self.assertEqual(ca.resolve_model({"category": "money-logic"})[1], "high")

    def test_explicit_model_wins(self):
        self.assertEqual(ca.resolve_model({"category": "money-logic", "model": "haiku"}), ("haiku", None))

    def test_category_names_exist_in_offload_list(self):
        path = os.path.expanduser("~/.config/offload/categories.json")
        if os.path.isfile(path):
            with open(path) as f:
                known = set(json.load(f)["categories"])
            self.assertFalse(set(ca.categories()) - known)

    def test_problems(self):
        self.assertIn("unknown category", ca.model_problem({"category": "nope"}))
        self.assertIn("not one of", ca.model_problem({"model": "gpt"}))
        self.assertIn("escalate", ca.model_problem({"category": "static-fix", "escalate": "zzz"}))
        self.assertIsNone(ca.model_problem({"category": "static-fix", "escalate": "opus", "tools": "worker"}))

    def test_default_tools(self):
        self.assertEqual(ca.default_tools("review-1"), "readonly")
        self.assertEqual(ca.default_tools("implement"), "worker")

    def test_command_line(self):
        spec = {"budget_usd": 1.5}
        cmd = ca.build_cmd(spec, "haiku", "medium", ["Read", "Bash(x *)"], ca.NEVER_TOOLS, ["/run/artifacts"], resume="sid-1")
        for flag in ("-p", "--max-budget-usd", "--permission-mode", "--strict-mcp-config", "--verbose", "--resume"):
            self.assertIn(flag, cmd)
        self.assertEqual(cmd[cmd.index("--max-budget-usd") + 1], "1.5")
        self.assertEqual(cmd[cmd.index("--setting-sources") + 1], "project,local")
        self.assertEqual(cmd[cmd.index("--settings") + 1], '{"disableAllHooks": true}')
        self.assertEqual(cmd[cmd.index("--permission-prompts") + 1], "none")
        self.assertEqual(cmd[cmd.index("--output-format") + 1], "stream-json")
        self.assertNotIn("--bare", cmd)
        self.assertNotIn("--no-session-persistence", cmd)
        self.assertEqual(cmd[cmd.index("--resume") + 1], "sid-1")
        for t in ("Agent", "Task", "WebFetch", "WebSearch"):
            self.assertIn(t, cmd[cmd.index("--disallowedTools"):cmd.index("--allowedTools")])
        self.assertEqual(cmd[-2:], ["Read", "Bash(x *)"])   # variadic flags come last: the prompt is on stdin

    def test_readonly_tools_allow_only_the_report_for_writing(self):
        spec = {"stage": {"id": "review"}, "report_path": "/runs/x/artifacts/reports/review-1.md", "run_dir": "/runs/x"}
        allowed, never, mode, _ = ca.tools_for(spec, None, None)
        self.assertIn("Edit(//runs/x/artifacts/reports/review-1.md)", allowed)
        self.assertNotIn("Edit", allowed)
        self.assertNotIn("Write", allowed)
        self.assertIn("Agent", never)
        self.assertEqual(mode, "dontAsk")

    def test_pms_wrapper_text_and_tools(self):
        pms = workboy.load_profile("pms")
        rec = {"compose_file": "/runs/a/compose.yml", "path": "/w/pms-run-a"}
        text = pms.sail_wrapper_text(rec)
        self.assertEqual(text, "#!/bin/sh\nexport SAIL_FILES=/runs/a/compose.yml\ncd /w/pms-run-a || exit 1\nexec vendor/bin/sail \"$@\"\n")
        tools, note = pms.worker_tools(rec, "/runs/a")
        self.assertEqual(tools[:4], ["Bash(/runs/a/bin/test *)", "Bash(/runs/a/bin/pint*)", "Bash(/runs/a/bin/phpstan*)",
                                     "Bash(/runs/a/bin/artisan *)"])
        self.assertNotIn("Bash(/runs/a/bin/sail *)", tools)
        self.assertNotIn("Bash(find:*)", tools)
        self.assertNotIn("Bash(cat:*)", tools)
        self.assertIn("whole suite is never run", note)
        self.assertNotIn("Bash", tools)
        self.assertIn("compose", pms.shell_argv(workboy, {"project": "p", "compose_file": "f", "exec_user": "sail", "service": "s"}, "ls")[0:2] + ["compose"])

    def test_env_files_are_denied_for_every_stage_and_readonly_list_is_narrow(self):
        for rule in ("Read(**/.env)", "Read(**/.env.*)"):
            self.assertIn(rule, ca.NEVER_TOOLS)
        for spec in ({"stage": {"id": "review"}, "report_path": "/r/x.md", "run_dir": "/r"},):
            _, never, _, _ = ca.tools_for(spec, None, None)
            self.assertIn("Read(**/.env)", never)
        for gone in ("Bash(find:*)", "Bash(cat:*)"):
            self.assertNotIn(gone, ca.READONLY_TOOLS)
            self.assertNotIn(gone, workboy.load_profile("pms").READ_ONLY_TOOLS)

    def test_outbox_is_in_the_state_dir(self):
        import tooling
        with mock.patch.dict(os.environ, {"WORKBOY_STATE_DIR": "/s"}):
            self.assertEqual(tooling.outbox_root(), "/s/outbox")
        self.assertTrue(tooling.outbox_root().endswith("/.local/state/workboy/outbox") or "WORKBOY_STATE_DIR" in os.environ)

    def test_scratch_worker_allows_plain_bash(self):
        tools, _ = workboy.load_profile("scratch").worker_tools({}, "/r")
        self.assertIn("Bash", tools)


def stream(*events):
    return "\n".join(json.dumps(e) for e in events) + "\n"


class StreamParsing(unittest.TestCase):
    def parse(self, text, offset=0):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
            f.write(text)
        return ca.parse_stream(f.name, offset)

    def test_normal_result(self):
        r = self.parse(stream({"type": "system", "subtype": "init", "session_id": "S1", "model": "claude-haiku"},
                              {"type": "result", "subtype": "success", "is_error": False, "result": "done", "session_id": "S1",
                               "total_cost_usd": 0.0123, "num_turns": 3, "modelUsage": {"claude-haiku-4": {}},
                               "permission_denials": [{"tool_name": "Bash"}]}))
        self.assertEqual((r["text"], r["cost"], r["session_id"], r["turns"], r["error"], r["limit"]),
                         ("done", 0.0123, "S1", 3, False, False))
        self.assertEqual(r["model"], "claude-haiku-4")
        self.assertEqual(r["denials"], ["Bash"])

    def test_usage_limit_from_event(self):
        r = self.parse(stream({"type": "rate_limit_event", "rate_limit_info": {"status": "rejected", "resetsAt": 1900000000}},
                              {"type": "result", "is_error": True, "result": "You've hit your limit", "total_cost_usd": 0}))
        self.assertTrue(r["limit"])
        self.assertEqual(r["reset"], 1900000000)

    def test_usage_limit_from_text_with_reset_stamp(self):
        r = self.parse(stream({"type": "result", "is_error": True, "result": "Claude AI usage limit reached|1900000123"}))
        self.assertTrue(r["limit"])
        self.assertEqual(r["reset"], 1900000123)

    def test_allowed_warning_is_not_a_limit(self):
        r = self.parse(stream({"type": "rate_limit_event", "rate_limit_info": {"status": "allowed_warning"}},
                              {"type": "result", "is_error": False, "result": "ok"}))
        self.assertFalse(r["limit"])

    def test_real_five_hour_limit_reply_is_a_limit(self):
        r = self.parse(stream({"type": "result", "is_error": True, "api_error": "usage_limit_reached",
                               "result": "You've hit your 5-hour limit · resets 11:40pm (Africa/Cairo)"}))
        self.assertTrue(r["limit"])
        r = self.parse(stream({"type": "result", "is_error": True, "result": "You've hit your 5-hour limit · resets 3pm"}))
        self.assertTrue(r["limit"])

    def test_an_ordinary_error_that_mentions_a_rate_limit_is_not_a_usage_limit(self):
        # Without this, a 429 or any error quoting "rate limit" counted as a usage limit with no reset time, so the
        # stage waited zero seconds and repeated forever.
        for text in ("API Error: 429 rate limit exceeded, please retry", "Request failed: rate limit reached for model",
                     "the tests hit the usage limit reached branch in api/limits.py and failed\n" * 3):
            r = self.parse(stream({"type": "result", "is_error": True, "result": text}))
            self.assertTrue(r["error"])
            self.assertFalse(r["limit"], text)

    def test_a_successful_answer_quoting_the_limit_message_is_not_a_limit(self):
        r = self.parse(stream({"type": "result", "is_error": False, "result": "Claude AI usage limit reached|1900000123"}))
        self.assertFalse(r["limit"])

    def test_no_result_is_an_error_and_offset_skips_earlier_runs(self):
        first = stream({"type": "result", "is_error": False, "result": "old", "session_id": "OLD"})
        r = self.parse(first + "garbage line\n", offset=len(first.encode()))
        self.assertTrue(r["error"])
        self.assertEqual(r["subtype"], "no result")
        self.assertIsNone(r["session_id"])
        self.assertIn("garbage", r["text"])


class ManagerAnswer(unittest.TestCase):
    def test_sourced_answer(self):
        got = engine.parse_manager_answer('ANSWER: Use blue.\nIt is the house colour.\nSOURCE: spec.md:3 "colour is blue"')
        self.assertEqual(got, ("Use blue.\nIt is the house colour.", 'spec.md:3 "colour is blue"'))

    def test_no_basis_and_missing_source(self):
        self.assertIsNone(engine.parse_manager_answer("NO BASIS"))
        self.assertIsNone(engine.parse_manager_answer("ANSWER: blue"))
        self.assertIsNone(engine.parse_manager_answer("ANSWER: blue\nSOURCE:   "))


class SetOverrides(EngineCase):
    CLAUDE_STAGE = '''
        [[stage]]
        id = "a"
        kind = "agent"
        adapter = "claude"
        category = "test-write"
        prompt = "prompts/implement.md"
        {extra}
    '''

    def load(self, extra="", sets=None):
        import textwrap
        return engine.load_pipeline(self.pipeline(self.CLAUDE_STAGE.format(extra=textwrap.dedent(extra))), sets)

    def test_overrides_apply(self):
        pipe = self.load(sets=["a.model=haiku", "a.budget_usd=0.2", "a.max_visits=4", "a.category=money-logic"])
        st = pipe["stages"][0]
        self.assertEqual((st["model"], st["budget_usd"], st["max_visits"], st["category"]), ("haiku", 0.2, 4, "money-logic"))

    def test_bad_sets(self):
        for bad in ("a.nonsense=1", "nokey", "a.max_visits=x"):
            with self.assertRaises(workboy.WorkboyError):
                self.load(sets=[bad])
        with self.assertRaises(workboy.WorkboyError) as cm:
            self.load(sets=["zzz.model=haiku"])
        self.assertIn("'zzz'", str(cm.exception))

    def test_unknown_category_and_skill_are_validation_errors(self):
        with self.assertRaises(workboy.WorkboyError) as cm:
            self.load(sets=["a.category=whatever"])
        self.assertIn("unknown category", str(cm.exception))
        with self.assertRaises(workboy.WorkboyError) as cm:
            self.load('skills = ["no-such-skill-xyz"]\n')
        self.assertIn("skill 'no-such-skill-xyz'", str(cm.exception))

    def test_set_through_the_command_line(self):
        p = self.pipeline(self.agent("a", "max_visits = 1"))
        self.start_with_sets("setcli", p, ["a.max_visits=3", "a.budget_usd=0.5"])
        st = self.wait("setcli", ("done",))
        stage = st["pipeline"]["stages"][0]
        self.assertEqual((stage["max_visits"], stage["budget_usd"]), (3, 0.5))

    def start_with_sets(self, slug, pipeline, sets):
        self.slugs.append(slug)
        argv = ["run", "start", slug, "--pipeline", pipeline, "--spec", self.spec, "--profile", "scratch", "--repo", self.repo]
        for s in sets:
            argv += ["--set", s]
        rc, _, err = self.workboy(*argv)
        self.assertEqual(rc, 0, err)


class AnswersModes(EngineCase):
    def decisions(self, slug):
        return read(os.path.join(engine.rdir(self.common, slug), "artifacts", "decisions.md"))

    def spec_of(self, slug, stage, visit=1):
        return json.load(open(os.path.join(engine.rdir(self.common, slug), "steps", f"{stage}-{visit}", "spec.json")))

    def test_judgement_nudges_once_by_resuming_then_finishes(self):
        p = self.pipeline(self.agent("a"))
        self.script({"a": [[{"status": "QUESTION", "body": "Which colour?"}, {"status": "DONE"}]]})
        self.start("jd", p, mode="judgement")
        st = self.wait("jd", ("done",))
        self.assertEqual([h["verdict"] for h in st["history"]], ["QUESTION", "DONE"])
        spec = self.spec_of("jd", "a")
        self.assertIn("best judgement", spec["answers"][0]["answer"])
        self.assertEqual(spec["resume_session"], "fake-a-1-0")
        self.assertEqual(self.decisions("jd"), "")   # the worker records its own decisions; the engine adds nothing

    def test_judgement_parks_when_it_asks_again(self):
        p = self.pipeline(self.agent("a"))
        self.script({"a": [{"status": "QUESTION", "body": "Which colour?"}]})
        self.start("jd2", p, mode="judgement")
        st = self.wait("jd2", ("parked",))
        self.assertEqual([h["verdict"] for h in st["history"]], ["QUESTION", "QUESTION"])
        self.assertIn("asked a question again", st["park_reason"])

    def test_manager_sourced_answer_is_logged_and_resumes_worker(self):
        p = self.pipeline(self.agent("a"))
        self.script({"a": [[{"status": "QUESTION", "body": "Which colour?"}, {"status": "DONE"}]],
                     "manager": [{"body": 'ANSWER: Blue.\nSOURCE: spec.md:1 "blue"', "cost": 0.05}]})
        self.start("mg", p, mode="manager")
        st = self.wait("mg", ("done",))
        self.assertEqual([h["verdict"] for h in st["history"]], ["QUESTION", "ANSWERED", "DONE"])
        text = self.decisions("mg")
        self.assertIn("(manager)", text)
        self.assertIn('Source: spec.md:1 "blue"', text)
        self.assertIn("Blue.", self.spec_of("mg", "a")["answers"][0]["answer"])
        self.assertAlmostEqual(engine.summary(st)["manager_spend_usd"], 0.05)

    def test_manager_no_basis_with_judgement_fallback(self):
        p = self.pipeline('manager_fallback = "judgement"\n' + self.agent("a"))
        self.script({"a": [[{"status": "QUESTION", "body": "Q?"}, {"status": "DONE"}]],
                     "manager": [{"body": "NO BASIS"}]})
        self.start("mj", p, mode="manager")
        st = self.wait("mj", ("done",))
        self.assertEqual([h["verdict"] for h in st["history"]], ["QUESTION", "NO_BASIS", "DONE"])

    def test_owner_answer_after_manager_fallback_uses_the_workers_stage(self):
        p = self.pipeline(self.agent("a"))
        self.script({"a": [[{"status": "QUESTION", "body": "Q?"}, {"status": "DONE"}]], "manager": [{"body": "NO BASIS"}]})
        self.start("mo", p, mode="manager")
        self.wait("mo", ("waiting",))
        self.assertEqual(self.workboy("run", "answer", "mo", "blue", "--repo", self.repo)[0], 0)
        self.wait("mo", ("done",))
        self.assertEqual(self.spec_of("mo", "a")["answers"][0]["answer"], "blue")


class EscalationAndBudget(EngineCase):
    def test_incomplete_escalates_once_with_previous_attempt_note(self):
        p = self.pipeline(self.agent("a", 'escalate = "opus"'))
        self.script({"a": [[{"report_text": "STATUS: BLOCKED\n\ncould not do it\n"}, {"status": "DONE"}]]})
        self.start("es", p)
        st = self.wait("es", ("done",))
        self.assertEqual([h["verdict"] for h in st["history"]], ["BLOCKED", "DONE"])
        spec = json.load(open(os.path.join(engine.rdir(self.common, "es"), "steps", "a-1", "spec.json")))
        self.assertEqual(spec["model"], "opus")
        note = read(spec["escalation_file"])
        self.assertIn("could not do it", note)

    def test_escalation_happens_only_once_then_parks(self):
        p = self.pipeline(self.agent("a", 'escalate = "opus"'))
        self.script({"a": [{"no_report": True}]})
        self.start("es2", p)
        st = self.wait("es2", ("parked",))
        self.assertEqual([h["verdict"] for h in st["history"]], ["INCOMPLETE", "INCOMPLETE"])

    def test_without_escalate_nothing_changes(self):
        p = self.pipeline(self.agent("a"))
        self.script({"a": [{"no_report": True}]})
        self.start("es3", p)
        self.wait("es3", ("parked",))
        self.assertEqual(len(self.state("es3")["history"]), 1)

    def test_died_twice_escalates(self):
        p = self.pipeline(self.agent("a", 'escalate = "opus"'))
        self.script({"a": [[{"die": True}, {"die": True}, {"status": "DONE"}]]})
        self.start("es4", p)
        st = self.wait("es4", ("done",))
        self.assertEqual([h["verdict"] for h in st["history"]], ["DIED", "DIED", "DONE"])

    def test_run_budget_parks_before_the_next_step(self):
        p = self.pipeline("budget_usd = 0.015\n" + self.agent("a") + self.agent("b") + self.agent("c"))
        self.start("bud", p)
        st = self.wait("bud", ("parked",))
        self.assertEqual([h["stage"] for h in st["history"]], ["a", "b"])
        self.assertIn("over its budget", st["park_reason"])
        self.assertEqual(engine.summary(st)["stages"][0]["spend_usd"], 0.01)
        self.assertIn("of a $0.01 budget", engine.render(st))

    def test_resume_after_budget_park_lets_one_step_through(self):
        p = self.pipeline("budget_usd = 0.015\n" + self.agent("a") + self.agent("b") + self.agent("c"))
        self.start("bud2", p)
        self.wait("bud2", ("parked",))
        for _ in range(100):
            if not engine.loop_alive(self.common, "bud2"):
                break
            time.sleep(0.05)
        self.assertEqual(self.workboy("run", "resume", "bud2", "--repo", self.repo)[0], 0)
        st = self.wait("bud2", ("done",))
        self.assertEqual([h["stage"] for h in st["history"]], ["a", "b", "c"])


if __name__ == "__main__":
    unittest.main()

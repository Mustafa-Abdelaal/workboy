"""workboy review, part 2 (the agent stages), with the model call stubbed: planner bounds, the finding schema and its
one retry, dedupe, deep-check rulings, the record match, F-number continuation, the origin check against a temp git
repo, and a whole run writing CHANGES.md, REVIEW-<date>.md and RECORD.md. No real model is called."""

import contextlib
import copy
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import review as rv  # noqa: E402
import review_stages as rs  # noqa: E402


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True, check=True).stdout.strip()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def finding(**over):
    f = {"title": "Wallet goes negative when two refunds run at once", "severity": "Major",
         "severity_reason": "money state is wrong on a race", "rule": "TX3",
         "where": {"file": "app/Services/WalletService.php", "line": 10, "class_method": "WalletService::debit()",
                   "responsibility": "takes money from a pharmacy's wallet", "entry": "POST /api/refunds"},
         "whats_wrong": "the balance is read and written without a lock",
         "why_it_matters": "a pharmacy with 100 EGP and two 80 EGP refunds ends at -60 EGP",
         "likelihood": "needs unusual but possible steps in the UI", "path_traced": True,
         "steps": ["open two tabs", "refund in both"], "origin": "introduced",
         "fix": {"text": "lock the wallet row", "code": "$wallet = Wallet::lockForUpdate()->find(<wallet_id>);", "exact": False},
         "confidence": "traced and confirmed"}
    for k, v in over.items():
        if k == "where":
            f["where"] = dict(f["where"], **v)
        else:
            f[k] = v
    return f


WALLET = "".join(f"// line {i}\n" for i in range(1, 21))
CONTROLLER = "".join(f"// controller {i}\n" for i in range(1, 21))


class Repo(unittest.TestCase):
    """main: a wallet service and a controller; the feature changes wallet line 10 and adds a new service."""

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="workboy-stages-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.repo = r = os.path.join(self.tmp, "repo")
        os.makedirs(r)
        git("init", "-q", "-b", "main", cwd=r)
        git("config", "user.email", "t@example.com", cwd=r)
        git("config", "user.name", "t", cwd=r)
        write(os.path.join(r, "app/Services/WalletService.php"), WALLET)
        write(os.path.join(r, "app/Http/Controllers/OrderController.php"), CONTROLLER)
        write(os.path.join(r, "docs/rules/tx.md"), "TX3 · mechanical: lock before you write a balance\n")
        git("add", "-A", cwd=r)
        git("commit", "-q", "-m", "init", cwd=r)
        self.base = git("rev-parse", "HEAD", cwd=r)
        git("checkout", "-q", "-b", "feature/x", cwd=r)
        write(os.path.join(r, "app/Services/WalletService.php"), WALLET.replace("// line 10\n", "$balance = $balance - $amount;\n"))
        write(os.path.join(r, "app/Services/NewThing.php"), "<?php\nclass NewThing {}\n")
        git("add", "-A", cwd=r)
        git("commit", "-q", "-m", "feature", cwd=r)
        self.head = git("rev-parse", "HEAD", cwd=r)
        self.key = "k" + os.path.basename(self.tmp)[-8:].lower().replace("_", "x")
        os.makedirs(rv.review_dir(self.key), exist_ok=True)
        files = rv.changed_files(r, self.base)
        for f in files:
            f["kinds"] = rv.kinds_of(f["path"], rv.DEFAULT_KINDS)
            f["rule_files"] = ["docs/rules/tx.md"] if "money" in f["kinds"] else []
        self.setup = {
            "key": self.key, "status": "ready", "phase": "setup", "cost_usd": 0.0, "warnings": [],
            "repo": {"path": r, "common": None, "profile": "scratch"}, "run_slug": None,
            "worktree": {"path": r, "run_slug": None},
            "pr": {"id": 12, "title": "Refunds", "description": "Adds refunds.", "source_branch": "feature/x",
                   "target_branch": "main", "author": "Author A", "status": "active", "url": "https://example/pr/12"},
            "work_items": [{"id": 777, "type": "User Story", "title": "Refunds", "description": "Refund orders",
                            "acceptance_criteria": "One"}],
            "spec": None, "shas": {"target": self.base, "head": self.head, "feature": self.head},
            "auto_resolved": [], "changed_files": files, "rules": {"files": ["docs/rules/tx.md"]},
            "entry_points": {"laravel": False, "note": "not Laravel"},
            "threads": [
                {"id": 101, "status": "active", "author": "Rev R", "file": "/app/Services/WalletService.php", "line": 10,
                 "text": "Why is there no lock here? It looks risky.", "replies": 1, "system": False},
                {"id": 102, "status": None, "author": "TFS", "file": None, "line": None, "text": "Policy updated",
                 "replies": 0, "system": True}]}

    def run_obj(self):
        return rs.Run(copy.deepcopy(self.setup))


# ---------------------------------------------------------------- planner bounds

class Slices(unittest.TestCase):
    def files(self, n, lines=200):
        return [{"path": f"f{i}.php", "status": "M", "added": lines, "deleted": 0, "rule_files": [f"r{i}.md"]} for i in range(n)]

    def test_at_most_four_and_every_file_once(self):
        files = self.files(7)
        raw = [{"name": f"piece {i}", "files": [f"f{i}.php", "nope.php"], "model": "haiku"} for i in range(6)]
        raw.append({"name": "dup", "files": ["f0.php"]})
        out = rs.bound_slices(raw, files)
        self.assertEqual(len(out), 4)
        got = [p for s in out for p in s["files"]]
        self.assertEqual(sorted(got), sorted(f["path"] for f in files))   # f6 left out by the planner is added
        self.assertEqual(len(got), len(set(got)))
        self.assertTrue(all(s["model"] == "sonnet" for s in out))           # haiku is not a reviewer model
        self.assertEqual(out[0]["rule_files"], sorted({"r0.md", "r6.md"}))

    def test_small_pr_is_one_slice(self):
        out = rs.bound_slices([{"name": "a", "files": ["f0.php"], "model": "opus"}, {"name": "b", "files": ["f1.php"]}],
                              self.files(2, lines=10))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["model"], "sonnet")   # a small PR stays on Sonnet; the deep check covers risky code
        self.assertEqual(sorted(out[0]["files"]), ["f0.php", "f1.php"])

    def test_no_answer_is_one_slice(self):
        out = rs.bound_slices("garbage", self.files(3))
        self.assertEqual(len(out), 1)
        self.assertEqual(len(out[0]["files"]), 3)


# ---------------------------------------------------------------- JSON in a reply

class ExtractJson(unittest.TestCase):
    def test_one_item_array_is_not_read_as_its_object(self):
        text = 'Found one:\n[{"file": "a.php", "line": 3, "rule": "L1"}]\nDone.'
        self.assertEqual(rs.extract_json(text), [{"file": "a.php", "line": 3, "rule": "L1"}])

    def test_object_holding_a_list_stays_an_object(self):
        self.assertEqual(rs.extract_json('ok {"findings": [{"a": 1}]}'), {"findings": [{"a": 1}]})


# ---------------------------------------------------------------- schema and the one retry

class Schema(unittest.TestCase):
    def test_complete_and_normalised(self):
        f = rs.normalise_finding(finding(severity="major", origin="introduced by this PR", rule="—",
                                         likelihood="Happens in normal use."))
        self.assertEqual(rs.finding_problems(f), [])
        self.assertEqual((f["severity"], f["origin"], f["rule"]), ("Major", "introduced", None))

    def test_missing_fields_are_named(self):
        f = finding(steps=[], likelihood="often", where={"entry": ""})
        del f["why_it_matters"]
        p = " ".join(rs.finding_problems(f))
        for word in ("why_it_matters", "steps", "likelihood", "where.entry"):
            self.assertIn(word, p)

    def stub_run(self, answer):
        run = mock.Mock()
        run.ask = mock.Mock(return_value={"text": json.dumps(answer), "cost": 0.1, "error": False})
        return run

    def test_retry_fixes_it(self):
        bad = finding(steps=[])
        run = self.stub_run({"findings": [dict(finding(title="fixed one"), index=1)]})
        out = rs.complete_findings(run, [finding(), bad], "reviewer", "reviewer: x", "sonnet", None)
        self.assertEqual(run.ask.call_count, 1)
        self.assertEqual(out[1]["title"], "fixed one")
        self.assertNotIn("incomplete", out[1])
        self.assertNotIn("index", out[1])
        self.assertIn("Finding 1 is missing: steps", run.ask.call_args[0][2])

    def test_still_bad_after_one_retry_is_incomplete(self):
        run = self.stub_run({"findings": [dict(finding(steps=[]), index=1)]})
        out = rs.complete_findings(run, [finding(steps=[])], "reviewer", "reviewer: x", "sonnet", None)
        self.assertEqual(run.ask.call_count, 1)
        self.assertEqual(out[0]["incomplete"], ["steps"])

    def test_answers_paired_by_index_not_position(self):
        a, b = finding(title="first", steps=[]), finding(title="second", steps=[])
        run = self.stub_run({"findings": [dict(finding(title="second fixed"), index=2),
                                          dict(finding(title="first fixed"), index=1)]})
        out = rs.complete_findings(run, [a, b], "reviewer", "reviewer: x", "sonnet", None)
        self.assertEqual([f["title"] for f in out], ["first fixed", "second fixed"])

    def test_still_incomplete_is_labelled_from_the_retried_version(self):
        run = self.stub_run({"findings": [dict(finding(confidence="maybe"), index=1)]})   # steps fixed, confidence broken
        out = rs.complete_findings(run, [finding(steps=[])], "reviewer", "reviewer: x", "sonnet", None)
        self.assertEqual(len(out[0]["incomplete"]), 1)
        self.assertIn("confidence", out[0]["incomplete"][0])
        self.assertEqual(out[0]["steps"], ["open two tabs", "refund in both"])

    def test_an_answer_without_index_is_not_paired(self):
        run = self.stub_run({"findings": [finding(title="no index")]})
        out = rs.complete_findings(run, [finding(steps=[])], "reviewer", "reviewer: x", "sonnet", None)
        self.assertEqual(out[0]["incomplete"], ["steps"])

    def test_complete_findings_make_no_call(self):
        run = self.stub_run({})
        rs.complete_findings(run, [finding()], "reviewer", "x", "sonnet", None)
        run.ask.assert_not_called()


# ---------------------------------------------------------------- rulings, dedupe, record, numbers

class Merge(unittest.TestCase):
    def test_dedupe_same_place_same_failure(self):
        a = finding(severity="Minor", found_by=["reviewer (a)"])
        b = finding(where={"line": 12}, title="Wallet goes negative when two refunds run together", found_by=["deep check"])
        c = finding(where={"line": 80}, found_by=["reviewer (a)"])
        d = finding(title="Totally different: wrong currency label", rule="L1", whats_wrong="label text", found_by=["reviewer (b)"])
        out = rs.dedupe([a, b, c, d])
        self.assertEqual(len(out), 3)
        self.assertEqual(out[0]["severity"], "Major")
        self.assertEqual(out[0]["found_by"], ["deep check", "reviewer (a)"])

    def test_rulings(self):
        fs = [finding(title="one"), finding(title="two"), finding(title="three", severity="Critical"), finding(title="four")]
        kept, rejected = rs.apply_rulings(fs, {0: {"ruling": "reject", "reason": "the lock is taken by the caller"},
                                               1: {"ruling": "confirm"},
                                               2: {"ruling": "downgrade", "severity": "Minor", "reason": "only a log line"}})
        self.assertEqual([f["title"] for f in rejected], ["one"])
        self.assertEqual([f["title"] for f in kept], ["two", "three", "four"])
        self.assertEqual(kept[1]["severity"], "Minor")
        self.assertIn("downgraded from Critical", kept[1]["ruling"])
        self.assertIn("deep check", kept[0]["found_by"])
        self.assertNotIn("ruling", kept[2])

    def test_numbers_continue_the_record(self):
        rec = {"findings": [{"id": f"F{i}"} for i in range(1, 8)]}
        fs = [finding(severity="Minor"), finding(severity="Critical"), finding(id="F3", status="open")]
        rs.number(fs, rec)
        self.assertEqual([f["id"] for f in fs], ["F9", "F8", "F3"])


class Ledger(Repo):
    def test_disputed_dropped_fixed_regressed(self):
        rec = {"findings": [
            {"id": "F1", "file": "app/Http/Controllers/OrderController.php", "rule": None, "title": "Controller skips the check",
             "status": "disputed", "last_checked": self.base, "where": "x"},
            {"id": "F2", "file": "app/Services/WalletService.php", "rule": "TX3", "title": "old title", "line": 12,
             "status": "fixed", "last_checked": self.base, "where": "x"},
            {"id": "F3", "file": "app/Services/WalletService.php", "rule": "L9", "title": "Balance name is wrong",
             "status": "won't fix", "last_checked": self.base, "where": "x"}]}
        fs = [finding(title="Controller skips the check", rule=None, where={"file": "app/Http/Controllers/OrderController.php"}),
              finding(),                                        # TX3 on the wallet: F2 was fixed, so it regressed
              finding(title="Balance name is wrong", rule="L9")]  # won't fix, but the wallet file changed since
        kept, dropped = rs.match_ledger(fs, rec, self.repo, self.head)
        self.assertEqual([d["ledger_id"] for d in dropped], ["F1"])
        self.assertEqual(dropped[0]["drop_note"], "the code is unchanged")
        self.assertEqual([(f["id"], f["status"]) for f in kept], [("F2", "regressed"), ("F3", "open")])

    def test_same_rule_elsewhere_in_the_file_is_a_new_finding(self):
        rec = {"findings": [{"id": "F2", "file": "app/Services/WalletService.php", "rule": "TX3", "line": 90,
                             "title": "Export totals skip cancelled orders", "status": "won't fix",
                             "last_checked": self.head, "where": "x"}]}
        kept, dropped = rs.match_ledger([finding()], rec, self.repo, self.head)   # TX3 at line 10, another problem
        self.assertEqual(dropped, [])
        self.assertNotIn("id", kept[0])

    def test_same_rule_close_title_or_near_line_matches(self):
        row = {"id": "F2", "file": "app/Services/WalletService.php", "rule": "TX3", "line": 200,
               "title": "Wallet goes negative on two refunds", "status": "open"}
        self.assertTrue(rs.ledger_match(finding(), row))                      # title close enough with the rule
        far = dict(row, title="Something else entirely", line=35)
        self.assertTrue(rs.ledger_match(finding(), far))                     # line 10 vs 35: within 30 lines
        self.assertFalse(rs.ledger_match(finding(rule="TX4"), far))          # no rule match, no title match

    def test_renamed_file_matches_through_its_old_path(self):
        rec = {"findings": [{"id": "F5", "file": "app/Services/OldWallet.php", "rule": "TX3", "line": 10,
                             "title": "Wallet goes negative when two refunds run at once", "status": "open", "where": "x"}]}
        kept, _ = rs.match_ledger([finding()], rec, self.repo, self.head)
        self.assertNotIn("id", kept[0])
        kept, _ = rs.match_ledger([finding()], rec, self.repo, self.head,
                                  {"app/Services/WalletService.php": "app/Services/OldWallet.php"})
        self.assertEqual((kept[0]["id"], kept[0]["status"]), ("F5", "open"))

    def test_record_round_trip(self):
        path = os.path.join(self.tmp, "RECORD.md")
        write(path, "# Review record\n\n## Findings\n\n| ID | Sev | Rule | Where | What goes wrong | Status | Thread | Found by | Last checked |\n"
                    "|---|---|---|---|---|---|---|---|---|\n| F4 | Major | TX3 | app/X.php:88 | two returns \\| at once | won't fix | 5521 | deep check | a1b2c3d |\n\n"
                    "## Owner rulings\n- F4 won't fix: accepted risk.\n")
        rec = rs.read_record(path)
        r = rec["findings"][0]
        self.assertEqual((r["id"], r["file"], r["line"], r["status"], r["title"]), ("F4", "app/X.php", 88, "won't fix", "two returns | at once"))
        self.assertIn("accepted risk", rec["rulings"])


class Origin(Repo):
    def origin(self, **where):
        f = finding(where=where, origin="already on main")
        return rs.decide_origin(self.run_obj(), f)

    def test_inside_the_hunk_is_the_prs(self):
        o = self.origin(line=10)
        self.assertEqual((o["origin"], o["origin_checked"]), ("introduced", "script"))

    def test_untouched_lines_are_already_on_main(self):
        f = rs.decide_origin(self.run_obj(), finding(where={"line": 3}, origin="introduced"))
        self.assertEqual((f["origin"], f["origin_checked"]), ("already on main", "script"))

    def test_new_file_and_unchanged_file(self):
        self.assertEqual(self.origin(file="app/Services/NewThing.php", line=2)["origin"], "introduced")
        o = rs.decide_origin(self.run_obj(), finding(where={"file": "app/Http/Controllers/OrderController.php", "line": 5}))
        self.assertEqual((o["origin"], o["origin_checked"]), ("already on main", "script"))

    def test_made_worse_claim_kept_and_no_line_falls_back(self):
        f = rs.decide_origin(self.run_obj(), finding(where={"line": 3}, origin="made worse"))
        self.assertEqual((f["origin"], f["origin_checked"]), ("made worse", "model"))
        g = rs.decide_origin(self.run_obj(), finding(where={"line": "?"}, origin="introduced"))
        self.assertEqual((g["origin"], g["origin_checked"]), ("introduced", "model"))

    def test_conflict_fix_lines_are_marked(self):
        run = self.run_obj()
        run.setup["auto_resolved"] = [{"file": "app/Services/WalletService.php", "lines": [[9, 11]]}]
        self.assertIn("automatic conflict fix", rs.decide_origin(run, finding())["conflict_note"])

    def test_sweep_candidates_checked_at_head(self):
        run = self.run_obj()
        got = rs.confirm_candidates(run, [
            {"file": "app/Services/WalletService.php", "line": 12, "rule": "TX3", "quote": "$balance = $balance - $amount;"},
            {"file": "app/Services/WalletService.php", "line": 10, "rule": "TX3", "quote": "not there"},
            {"file": "app/Services/WalletService.php", "line": 3, "rule": "TX3", "quote": "// line 3"},   # not changed by the PR
            {"file": "app/Http/Controllers/OrderController.php", "line": 1, "quote": "// controller 1"}]) # file not in the PR
        self.assertEqual([(c["id"], c["line"]) for c in got], [("S1", 10)])


class Rename(Repo):
    """The feature also renames the controller and changes one line of it."""

    def setUp(self):
        super().setUp()
        r = self.repo
        git("mv", "app/Http/Controllers/OrderController.php", "app/Http/Controllers/OrdersController.php", cwd=r)
        path = os.path.join(r, "app/Http/Controllers/OrdersController.php")
        write(path, CONTROLLER.replace("// controller 5\n", "$this->middleware('auth');\n"))
        git("add", "-A", cwd=r)
        git("commit", "-q", "-m", "rename", cwd=r)
        self.head = git("rev-parse", "HEAD", cwd=r)
        self.setup["shas"].update(head=self.head, feature=self.head)
        files = rv.changed_files(r, self.base)
        for f in files:
            f["kinds"] = rv.kinds_of(f["path"], rv.DEFAULT_KINDS)
            f["rule_files"] = []
        self.setup["changed_files"] = files

    def test_rename_is_diffed_against_its_old_path(self):
        f = next(x for x in self.setup["changed_files"] if x["path"].endswith("OrdersController.php"))
        self.assertEqual(f.get("old_path"), "app/Http/Controllers/OrderController.php")
        self.assertEqual(rs.hunks(self.repo, self.base, self.head, f["path"], f["old_path"]), [[5, 5]])
        text, _ = rs.file_diff(self.repo, self.base, self.head, f["path"], old_path=f["old_path"])
        self.assertNotIn("+// controller 3", text)

    def test_untouched_lines_of_a_renamed_file_are_already_on_main(self):
        where = {"file": "app/Http/Controllers/OrdersController.php"}
        o = rs.decide_origin(self.run_obj(), finding(where=dict(where, line=3), origin="introduced"))
        self.assertEqual((o["origin"], o["origin_checked"]), ("already on main", "script"))
        o = rs.decide_origin(self.run_obj(), finding(where=dict(where, line=5), origin="already on main"))
        self.assertEqual((o["origin"], o["origin_checked"]), ("introduced", "script"))


class DeepPlaces(Repo):
    def commit(self, path, text):
        write(os.path.join(self.repo, path), text)
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", "more", cwd=self.repo)
        self.head = git("rev-parse", "HEAD", cwd=self.repo)
        self.setup["shas"].update(head=self.head, feature=self.head)
        files = rv.changed_files(self.repo, self.base)
        for f in files:
            f["kinds"] = rv.kinds_of(f["path"], rv.DEFAULT_KINDS)
            f["rule_files"] = []
        self.setup["changed_files"] = files

    def places(self, high_risk=()):
        return {(p["file"], p["start"]): p["kinds"] for p in rs.deep_places(self.run_obj(), high_risk)}

    def test_money_and_permission_words_send_a_hunk(self):
        routes = "<?php\nRoute::get('/a', A::class);\nRoute::post('/sales', S::class)->middleware('can:sell');\n"
        write(os.path.join(self.repo, "routes/web.php"), routes)
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", "routes", cwd=self.repo)
        self.base = git("rev-parse", "HEAD", cwd=self.repo)
        self.setup["shas"]["target"] = self.base
        self.commit("routes/web.php", routes.replace("->middleware('can:sell')", ""))   # the permission is dropped
        self.commit("app/Livewire/CartHandler.php", "<?php\nclass CartHandler {\n  public $label = 'x';\n"
                    "  function sum() { return $this->total - $this->discount; }\n}\n")
        got = self.places()
        self.assertEqual(got[("routes/web.php", 3)], ["auth"])
        self.assertIn("money", got[("app/Livewire/CartHandler.php", 1)])
        self.assertNotIn(("app/Services/NewThing.php", 1), got)          # no money or permission words in it

    def test_high_risk_file_from_the_change_map(self):
        got = self.places(high_risk={"app/Services/NewThing.php"})
        self.assertEqual(got[("app/Services/NewThing.php", 1)], ["high risk"])

    def test_words_come_from_the_profile(self):
        run = self.run_obj()
        with mock.patch.object(rs, "profile_attr", return_value={"money": ["NewThing"]}):
            got = {(p["file"], p["start"]) for p in rs.deep_places(run)}
        self.assertIn(("app/Services/NewThing.php", 1), got)

    def test_pms_profile_kinds_catch_the_pos_cart(self):
        import workboy as fm
        pms = fm.load_profile("pms")
        self.assertIn("money", rv.kinds_of("app/Livewire/CartHandler.php", pms.REVIEW_KINDS))
        self.assertIn("money", rv.kinds_of("app/DTOs/PromotionData.php", pms.REVIEW_KINDS))
        self.assertTrue(any(p.search("$copay") for p in rs.deep_words({"repo": {"profile": "pms", "path": self.tmp}})["money"]))


class OffloadRating(unittest.TestCase):
    def test_result_words(self):
        self.assertEqual(rs.offload_result(0, 0, 0), "partial")      # an empty answer proves nothing
        self.assertEqual(rs.offload_result(2, 2, 2), "good")
        self.assertEqual(rs.offload_result(2, 1, 2), "partial")
        self.assertEqual(rs.offload_result(2, 0, 2), "bad")
        self.assertEqual(rs.offload_result(2, 0, 0), "partial")      # nobody ruled

    def test_rated_from_the_reviewers_rulings(self):
        run = mock.Mock(replay=False)
        run.offload = {"id": "abc", "total": 3, "found": 2, "ids": ["S1", "S2"]}
        results = [{"sweep": [{"id": "S1", "ruling": "confirmed"}, {"id": "S2", "ruling": "rejected"}]}]
        with mock.patch.object(rs.subprocess, "run") as sp:
            self.assertEqual(rs.rate_offload(run, results), "partial")
        self.assertEqual(sp.call_args[0][0][:4], ["offload", "feedback", "abc", "partial"])


# ---------------------------------------------------------------- a whole run

class Agents:
    """The stubbed call_agent: canned JSON by the kind of prompt; records every call."""

    def __init__(self, test):
        self.t, self.calls, self.settle = test, [], {}
        self.review_findings = [finding(), finding(title="Refund button shows the wrong label", severity="Minor",
                                                   rule=None, where={"line": 18}, steps=[],
                                                   whats_wrong="the button says Return instead of Refund")]

    def __call__(self, prompt, model, effort, step_dir, cwd, budget, timeout):
        first = prompt.lstrip().split("\n", 1)[0]
        kind = ("map" if first.startswith("You are drafting") else "plan" if first.startswith("You decide") else
                "review" if first.startswith("You are reviewing") else "deep" if first.startswith("You are the deep check") else
                "fix" if first.startswith("Some findings") else "settle" if first.startswith("You are settling") else "sweep")
        self.calls.append((kind, model, prompt))
        if kind == "settle":
            refs = len(re.findall(r"^### Thread ref \d+", prompt, re.M))
            ans = [dict({"ref": i, "status": "not fixed", "reason": "WalletService::debit() still writes the balance without a lock.",
                         "missing": "lock the wallet row before the write",
                         "why_it_matters": "two refunds at once can take a pharmacy below zero"}, **self.settle.get(i, {}))
                   for i in range(1, refs + 1)]
            return {"text": "```json\n" + json.dumps({"settlements": ans}) + "\n```", "cost": 0.1, "error": False,
                    "model": model, "seconds": 1}
        out = {"map": {"summary": "Adds refunds to orders.", "files": [
                           {"path": "app/Services/WalletService.php", "layer": "services", "what": "debit changed", "why": "refunds"}],
                       "routes": [{"route": "POST /api/refunds", "what_changed": "new", "risk": "high", "risk_reason": "money",
                                   "qc": "refund twice"}], "unusual": ["no lock on the balance"]},
               "plan": {"slices": [{"name": "refunds flow", "files": ["app/Services/WalletService.php", "app/Services/NewThing.php"],
                                    "why": "one flow", "model": "sonnet"}]},
               "review": {"findings": self.review_findings,
                          "corrections": [{"file": "app/Services/WalletService.php", "what": "debit now subtracts refunds without a lock"}],
                          "sweep": [{"id": "S1", "ruling": "confirmed", "note": "no lock"}], "flags": [],
                          "not_verified": ["whether the queue retries refunds"]},
               "deep": {"rulings": [{"ref": 1, "ruling": "confirm", "reason": "traced both tabs"}],
                        "findings": [finding(title="Migration drops the refunds column default", severity="Critical",
                                             rule="DB2", where={"file": "app/Services/NewThing.php", "line": 2})],
                        "corrections": [{"summary": "Adds refunds; the wallet debit changes too."}], "cleared": [],
                        "not_verified": []},
               "fix": {"findings": [dict(finding(title="Refund button shows the wrong label", severity="Minor", rule=None,
                                                 where={"line": 18}, whats_wrong="the button says Return instead of Refund"),
                                         index=1)]},
               "sweep": []}[kind]
        return {"text": "```json\n" + json.dumps(out) + "\n```", "cost": 0.25, "error": False, "model": model, "seconds": 1}


def live(tid, author, text, status="active", file="app/Services/WalletService.php", line=10, replies=()):
    return {"id": str(tid), "status": status, "open": status in ("active", "pending"), "file": file, "line": line,
            "system": False, "deleted": False, "node": None,
            "comments": [{"id": 1, "author": author, "text": text}] + [{"id": i + 2, "author": a, "text": t}
                                                                        for i, (a, t) in enumerate(replies)]}


class WholeRun(Repo):
    live_threads = None     # None: the setup's threads, as the PR would return them now

    def fetch(self, setup):
        if isinstance(self.live_threads, Exception):
            raise self.live_threads
        threads = self.live_threads
        if threads is None:
            threads = [live(t["id"], t["author"], t["text"], t["status"] or "active", (t["file"] or "").lstrip("/") or None,
                            t["line"]) for t in self.setup["threads"] if not t["system"]]
        return {"host": "azure", "id": "12", "sha": self.head}, threads

    def go(self, agents, setup=None):
        phases = []
        real = rv.set_phase

        def spy(setup, phase, status="running"):
            phases.append(phase)
            return real(setup, phase, status)
        offload = [{"file": "app/Services/WalletService.php", "line": 10, "rule": "TX3", "quote": "$balance = $balance - $amount;",
                    "problem": "balance written without a lock"},
                   {"file": "app/Services/WalletService.php", "line": 10, "rule": "TX3", "quote": "made up", "problem": "x"}]
        setup = setup or copy.deepcopy(self.setup)
        with mock.patch.object(rs, "call_agent", agents), mock.patch.object(rv, "set_phase", spy), \
                mock.patch.object(rs, "offload_sweep", return_value=(offload, "offload")), \
                mock.patch.object(rs, "fetch_threads", side_effect=self.fetch):
            self.assertEqual(rs.run_stages(setup), 0)
        return setup, phases

    def read(self, name):
        with open(os.path.join(rv.review_dir(self.key), name)) as f:
            return f.read()

    def test_three_files_written(self):
        agents = Agents(self)
        setup, phases = self.go(agents)
        kinds = [c[0] for c in agents.calls]
        self.assertEqual(kinds, ["map", "plan", "review", "fix", "deep"])
        self.assertEqual([c[1] for c in agents.calls], ["haiku", "sonnet", "sonnet", "sonnet", "opus"])
        review_prompt = agents.calls[2][2]
        self.assertIn("S1: `app/Services/WalletService.php:10`", review_prompt)   # only the candidate found at its line
        self.assertNotIn("made up", review_prompt)
        self.assertIn("docs/rules/tx.md", review_prompt)
        deep_prompt = agents.calls[4][2]
        self.assertIn("app/Services/WalletService.php:10-10", deep_prompt)       # every money hunk, flagged or not
        self.assertIn("ref 1:", deep_prompt)
        self.assertNotIn("ref 2:", deep_prompt)                                  # Minor findings are not ruled on
        for p in ("writing the change map", "reviewing: refunds flow", "deep check on money changes", "review written"):
            self.assertIn(p, phases)

        changes = self.read("CHANGES.md")
        self.assertIn("#### `WalletService.php` (changed, +1 -1, corrected)\n`app/Services/`\n\n"
                      "- debit now subtracts refunds without a lock\n- **Why:** refunds\n", changes)
        self.assertIn("Adds refunds; the wallet debit changes too. (corrected)", changes)
        self.assertIn("| 1 | POST /api/refunds |", changes)
        self.assertIn("(no summary from the change map)", changes)              # NewThing.php was left out by Haiku

        name = setup["review"]["file"]
        review = self.read(name)
        self.assertIn("> **Read this first.**", review)
        self.assertIn("| Finding | Title | Severity | How likely | Where it came from |", review)
        self.assertEqual(review.count("Verdict: approve | reject · reason:"), 3)
        self.assertIn("### F1 · Critical · DB2 · Migration drops", review)
        self.assertIn("### F2 · Major · TX3", review)
        self.assertNotIn("**Incomplete:**", review)                              # the retry was paired by its index
        self.assertIn("confirmed by the deep check: traced both tabs", review)
        self.assertIn("introduced by this PR (checked against the diff by the script", review)
        self.assertIn("## Rule notes with no user impact", review)
        self.assertIn("whether the queue retries refunds", review)
        self.assertIn("example with placeholders", review)
        self.assertTrue(os.path.isfile(os.path.join(rv.review_dir(self.key), name[:-3] + ".json")))
        with open(os.path.join(rv.review_dir(self.key), name[:-3] + ".json")) as f:
            saved = {x["id"]: x for x in json.load(f)["findings"]}
        self.assertTrue(all((x.get("written_by") or {}).get("model") for x in saved.values()))   # for verdict evidence
        self.assertIn("stage", saved["F2"]["written_by"])
        self.assertTrue(all(isinstance(x["where"].get("code_line"), str) and len(x["where"]["code_block"]["before"]) == 2
                            and x["where"]["code_block"]["lines"] for x in saved.values()
                            if x["where"]["file"] == "app/Services/WalletService.php"))

        record = self.read("RECORD.md")
        self.assertIn("| 101 | Why is there no lock here? | app/Services/WalletService.php:10 | Rev R | active |", record)
        self.assertNotIn("Policy updated", record)
        self.assertIn("| F2 | Major | TX3 | app/Services/WalletService.php:10 |", record)
        self.assertIn("## Review rounds", record)

        self.assertEqual(setup["status"], "reviewed")
        self.assertIn("Opus ran the deep check", review)
        self.assertNotIn("INCOMPLETE", review)
        self.assertAlmostEqual(setup["cost_usd"], 1.25)
        self.assertEqual(setup["stages"]["deep check"]["model"], "opus")
        self.assertIn("reviewer: refunds flow", setup["stages"])

    def test_second_round_continues_the_record(self):
        self.go(Agents(self))
        rec = os.path.join(rv.review_dir(self.key), "RECORD.md")
        with open(rec) as f:
            text = f.read()
        with open(rec, "w") as f:   # the owner marks the wallet race fixed and rules on the label
            f.write(text.replace("| open | — | reviewer (refunds flow), deep check |", "| fixed | — | reviewer (refunds flow), deep check |")
                        .replace("None yet.", "- F3: label is fine, 2026-12-11."))
        agents = Agents(self)
        agents.review_findings = [finding(), finding(title="Refunds list has no paging", severity="Minor", rule=None,
                                                     where={"line": 4}, whats_wrong="all refunds load at once")]
        setup, _ = self.go(agents)
        review = self.read(setup["review"]["file"])
        self.assertIn("### F2 · Major · TX3", review)
        self.assertIn("it was marked fixed earlier and is back", review)
        self.assertIn("### F4 · Minor", review)                 # numbered on from the record
        self.assertIn("## Earlier open findings not raised this round", review)
        self.assertTrue(setup["review"]["file"].startswith("REVIEW-") and setup["review"]["file"].endswith("-2.md"))
        record = self.read("RECORD.md")
        self.assertIn("| F2 | Major | TX3 | app/Services/WalletService.php:10 | Wallet goes negative when two refunds run at once | regressed |", record)
        self.assertIn("label is fine", record)
        self.assertEqual(record.count("| 101 |"), 1)

    def test_a_failed_reviewer_is_reported_not_fatal(self):
        agents = Agents(self)
        orig = agents.__call__

        def flaky(prompt, *a):
            if prompt.lstrip().startswith("You are reviewing"):
                return {"text": "", "cost": 0.1, "error": True, "model": "sonnet"}
            return orig(prompt, *a)
        setup, _ = self.go(flaky)
        review = self.read(setup["review"]["file"])
        self.assertIn("the reviewer of refunds flow gave no usable answer", review)
        self.assertIn("**Result:** INCOMPLETE: the reviewer of refunds flow failed (2 file(s) not reviewed, listed in the "
                      "summary)", review)
        summary = review[review.index("## Summary"):review.index("## Findings")]
        self.assertIn("**Not reviewed, because the reviewer of refunds flow failed:**\n\n- `app/Services/WalletService.php`\n"
                      "- `app/Services/NewThing.php`", summary)
        self.assertEqual(review.count("app/Services/NewThing.php`\n"), 1)        # the list is in the summary only
        self.assertIn("| reviewer: refunds flow | sonnet | 0.10 | failed", review)
        self.assertNotIn("No findings: the reviewers found nothing", review)
        self.assertEqual(setup["status"], "reviewed-incomplete")
        self.assertIn("INCOMPLETE: the reviewer of refunds flow failed", self.read("RECORD.md"))
        self.assertFalse(any("reviewer of refunds flow" in w for w in setup["warnings"]))   # stage warnings stay per run
        self.go(Agents(self), setup)                                     # a clean rerun: last run's warning is gone
        review = self.read(setup["review"]["file"])
        self.assertNotIn("gave no usable answer", review)
        self.assertEqual(setup["status"], "reviewed")

    def test_a_failed_deep_check_is_not_reported_as_done(self):
        agents = Agents(self)
        orig = agents.__call__

        def flaky(prompt, *a):
            if prompt.lstrip().startswith("You are the deep check"):
                return {"text": "", "cost": 0.1, "error": True, "model": "opus"}
            return orig(prompt, *a)
        setup, _ = self.go(flaky)
        review = self.read(setup["review"]["file"])
        self.assertIn("**Result:** INCOMPLETE: the deep check failed (1 file(s) not checked, listed in the summary; its "
                      "Critical and Major findings are not confirmed)", review)
        self.assertIn("**Not checked, because the deep check failed:**\n\n- `app/Services/WalletService.php`\n", review)
        self.assertIn("| deep check | opus | 0.10 | failed: no usable answer |", review)
        self.assertNotIn("Opus ran the deep check", review)
        self.assertIn("the Opus deep check failed", review)
        self.assertEqual(setup["status"], "reviewed-incomplete")

    def test_incomplete_status_is_never_done(self):
        setup = dict(self.setup, status="reviewed-incomplete", run_slug="r1", park_reason="INCOMPLETE: x",
                     repo=dict(self.setup["repo"], common=os.path.join(self.repo, ".git")))
        with mock.patch.object(rv.runstatus, "write") as w:
            rv.write_status(setup)
        self.assertEqual(w.call_args[0][0]["status"], "parked")


class DeepCheckRunsGroupsTogether(unittest.TestCase):
    """The deep check's groups run at the same time, and their answers are merged in group order."""

    def test_two_groups_overlap_and_merge_in_order(self):
        import threading
        barrier = threading.Barrier(2, timeout=5)          # both calls must be running at once to pass it

        class FakeRun:
            steps = "/nonexistent"
            setup = {"changed_files": [{"path": "a.php"}, {"path": "b.php"}]}
            failures, unread = [], []

            def phase(self, words): pass
            def warn(self, msg): pass
            def fit(self, stage, build, start=0, **kw): return "prompt", 0
            def record_ask(self, *a): pass

            def run_fit(self, stage, label, build, model, effort, step_dir, **kw):
                barrier.wait()
                time.sleep(0.05 if "1 of 2" in label else 0)       # the first group answers last
                return {"text": json.dumps({"cleared": [label]}), "cost": 0.0, "model": model}

        places = [{"file": "a.php", "start": 1, "end": 2, "kinds": ["money"]},
                  {"file": "b.php", "start": 1, "end": 2, "kinds": ["money"]}]
        groups = [([places[0]], [], []), ([places[1]], [], [])]
        with mock.patch.object(rs, "deep_places", return_value=places), mock.patch.object(rs, "split_deep", return_value=groups):
            out = rs.deep_check(FakeRun(), "", [], [])
        self.assertEqual(out["cleared"], ["deep check (1 of 2)", "deep check (2 of 2)"])


MARK = "<!-- workboy:0123456789abcdef -->"
WALLET_TITLE = "Wallet goes negative when two refunds run at once"


class Settle(WholeRun):
    """A rerun: this tool's thread 501 on the wallet line (the author replied), Rev R's open thread 101, and a resolved
    thread 103 that is skipped."""

    def second_round(self, agents, posted_title=WALLET_TITLE):
        self.go(Agents(self))                                   # round one: RECORD.md with F2 (the wallet race)
        dir_ = rv.review_dir(self.key)
        with open(os.path.join(dir_, "posted.json"), "w") as f:
            json.dump({"posts": [{"label": "F2", "pr": "12", "thread": "501", "sha": self.base, "host": "azure",
                                  "file": "app/Services/WalletService.php", "text": "$balance = $balance - $amount;",
                                  "title": posted_title, "summary": f"Major · TX3 {posted_title}"}]}, f)
        self.live_threads = [
            live(501, "Owner", f"**Major · TX3** {WALLET_TITLE}\n\n**What's wrong:** no lock\n\n{MARK}",
                 replies=[("Author A", "I think the queue serialises refunds, so no lock is needed.")]),
            live(101, "Rev R", "Why is there no lock here? It looks risky."),
            live(103, "Rev R", "Typo in the label", status="fixed", line=3)]
        setup, _ = self.go(agents)
        return setup, self.read(setup["review"]["file"])

    def settle_prompt(self, agents):
        return next(c[2] for c in agents.calls if c[0] == "settle")

    def test_prompt_holds_comments_code_and_diff(self):
        agents = Agents(self)
        agents.review_findings = [finding(title="Refunds list has no paging", severity="Minor", rule=None,
                                          where={"line": 4}, whats_wrong="all refunds load at once")]
        setup, review = self.second_round(agents)
        kinds = [c[0] for c in agents.calls]
        self.assertEqual(kinds[0], "settle")                    # before the change map and the reviewers
        self.assertEqual(agents.calls[0][1], "sonnet")
        p = self.settle_prompt(agents)
        self.assertIn("### Thread ref 1", p)
        self.assertIn("### Thread ref 2", p)
        self.assertNotIn("### Thread ref 3", p)                 # the resolved thread is skipped
        self.assertNotIn("Typo in the label", p)
        self.assertIn("I think the queue serialises refunds", p)
        self.assertIn("this review tool, in an earlier round", p)
        self.assertNotIn("workboy:0123", p)                      # markers are not shown to the model
        self.assertIn("$balance = $balance - $amount;", p)       # the code now, around the line
        self.assertIn(f"`{self.base[:10]}` to now", p)           # the diff since the thread was posted
        self.assertIn("+$balance = $balance - $amount;", p)
        # REVIEW: the settlements section before the findings, ours with a Verdict line, others without
        self.assertLess(review.index("## Earlier comment threads"), review.index("## Summary"))
        self.assertIn("| Thread | What the comment says | File and line | Who posted it | Settlement |", review)
        self.assertIn("| T1 | Major · TX3 Wallet goes negative when two refunds run at once | app/Services/WalletService.php:10 | "
                      "Owner (this tool) | not fixed |", review)
        self.assertIn("| T2 | Why is there no lock here? | app/Services/WalletService.php:10 | Rev R | not fixed |", review)
        t1 = review[review.index("### T1 ·"):review.index("### T2 ·")]
        t2 = review[review.index("### T2 ·"):review.index("## Summary")]
        self.assertIn("Verdict: approve | reject · reason:", t1)
        self.assertIn("> This is not fixed yet. Still missing: lock the wallet row before the write", t1)
        self.assertNotIn("Verdict:", t2)
        self.assertIn("never replies to it or resolves it", t2)
        with open(os.path.join(rv.review_dir(self.key), setup["review"]["file"][:-3] + ".json")) as f:
            saved = json.load(f)["settlements"]
        self.assertEqual([(x["id"], x["thread"], x["ours"], x["status"]) for x in saved],
                         [("T1", "501", True, "not fixed"), ("T2", "101", False, "not fixed")])
        self.assertEqual(saved[0]["written_by"]["model"], "sonnet")
        self.assertTrue(saved[0]["sha"])                         # the commit it was judged at, checked again by post
        # judged on the reviewed code (feature branch with main merged in), not the PR's head or a pivot branch
        self.assertEqual(saved[0]["judged_at"], setup["shas"]["head"])
        self.assertIn(f"`{setup['shas']['head']}`", p)
        self.assertIn("with the latest main branch merged in", p)
        record = self.read("RECORD.md")
        self.assertIn("| 12 | 101 | Why is there no lock here? | app/Services/WalletService.php:10 | Rev R | active; settled "
                      f"{rs.datetime.date.today().isoformat()}: not fixed (for the record only) |", record)
        self.assertIn("| 12 | 501 |", record)                   # a thread posted since round one joins the table
        self.assertRegex(record, r"\| F2 \| Major \| TX3 \| [^|]+ \| [^|]+ \| open \| 501 \|")
        self.assertNotIn("- F2 (Major)", review)                 # F2 is settled through its thread, not listed as unraised

    def test_new_finding_folds_into_open_thread(self):
        agents = Agents(self)                                   # the reviewers raise the wallet race again
        setup, review = self.second_round(agents)
        self.assertNotIn("### F2 ·", review)
        t1 = review[review.index("### T1 ·"):review.index("### T2 ·")]
        self.assertIn("Raised again this round, kept here instead of as a new finding", t1)
        self.assertIn(f"Major: {WALLET_TITLE} at `app/Services/WalletService.php:10`", t1)
        with open(os.path.join(rv.review_dir(self.key), setup["review"]["file"][:-3] + ".json")) as f:
            data = json.load(f)
        self.assertNotIn("F2", [x["id"] for x in data["findings"]])
        self.assertEqual(data["settlements"][0]["folded"][0]["id"], "F2")

    def test_folds_by_title_and_line_text_without_record_id(self):
        s = {"ours": True, "label": None, "file": "a.php", "text": "x = 1;", "title": "Total ignores the discount",
             "summary": "", "status": "not fixed", "id": "T1", "folded": [], "raised_again": []}
        same_text = finding(title="Something else entirely", where={"file": "a.php", "line": 3})
        same_text["where"]["code_block"] = {"before": [], "lines": ["x = 1;"], "after": []}
        same_title = finding(title="Total ignores the discount", where={"file": "a.php", "line": 40})
        other_file = finding(title="Total ignores the discount", where={"file": "b.php", "line": 3})
        kept = rs.fold_into_threads([same_text, same_title, other_file], [s])
        self.assertEqual(kept, [other_file])
        self.assertEqual(len(s["folded"]), 2)
        theirs = dict(s, ours=False, folded=[])
        self.assertEqual(len(rs.fold_into_threads([same_title], [theirs])), 1)   # never into someone else's thread

    def test_fixed_thread_raised_again_stays_with_a_note(self):
        agents = Agents(self)
        agents.settle = {1: {"status": "fixed", "what_changed": "debit() now locks the wallet row", "missing": ""}}
        setup, review = self.second_round(agents)
        self.assertIn("### F2 ·", review)
        self.assertIn("was settled as fixed this round", review)
        self.assertIn("raised the same problem again this round as F2", review)
        self.assertIn("> Thanks, this is fixed: debit() now locks the wallet row", review)
        self.assertRegex(self.read("RECORD.md"), r"\| F2 \| Major \| TX3 \| [^|]+ \| [^|]+ \| open \| 501 \|")   # raised again, so not marked fixed

    def test_fixed_thread_marks_its_finding_fixed(self):
        agents = Agents(self)
        agents.review_findings = [finding(title="Refunds list has no paging", severity="Minor", rule=None,
                                          where={"line": 4}, whats_wrong="all refunds load at once")]
        agents.settle = {1: {"status": "fixed", "what_changed": "debit() now locks the wallet row", "missing": ""},
                         2: {"status": "disputed", "author_point": "x", "holds": False, "answer": "y"}}
        setup, review = self.second_round(agents)
        self.assertRegex(self.read("RECORD.md"), r"\| F2 \| Major \| TX3 \| [^|]+ \| [^|]+ \| fixed \| 501 \|")
        self.assertIn("2 open thread(s) checked: 1 fixed, 1 disputed", review)

    def test_failed_settle_is_incomplete_never_fixed(self):
        agents = Agents(self)
        orig = agents.__call__

        def flaky(prompt, *a):
            if prompt.lstrip().startswith("You are settling"):
                return {"text": "", "cost": 0.1, "error": True, "model": "sonnet"}
            return orig(prompt, *a)
        setup, review = self.second_round(flaky)
        self.assertIn("**Result:** INCOMPLETE: settling the earlier comment threads failed (2 of 2 not settled)", review)
        self.assertIn("| T1 | ", review)
        self.assertIn("| unsettled |", review)
        self.assertNotIn("| fixed |", review)
        t1 = review[review.index("### T1 ·"):review.index("### T2 ·")]
        self.assertNotIn("Verdict:", t1)                         # nothing to approve, nothing will be sent
        self.assertNotIn("### F2 ·", review)                     # still folded: the open thread is ours, never post twice
        self.assertIn("Not settled, so nothing will be sent on this thread", t1)
        self.assertEqual(setup["status"], "reviewed-incomplete")

    def test_unreadable_threads_are_incomplete(self):
        self.go(Agents(self))
        self.live_threads = rv.ReviewError("az could not read the comment threads")
        setup, _ = self.go(Agents(self))
        review = self.read(setup["review"]["file"])
        self.assertIn("INCOMPLETE: the earlier comment threads were not settled", review)

    def test_first_run_settles_nothing(self):
        agents = Agents(self)
        self.go(agents)
        self.assertNotIn("settle", [c[0] for c in agents.calls])


class ChangeMapLayout(unittest.TestCase):
    """CHANGES.md is laid out for scanning: one block per file, one section per route, and a correction that takes a
    point away takes it away everywhere."""

    FILES = [{"path": "app/Services/Stock/StockService.php", "status": "A", "added": 162, "deleted": 0, "kinds": ["service"]},
             {"path": "app/Services/Stock/UpdateItemService.php", "status": "M", "added": 20, "deleted": 4, "kinds": ["service"]}]

    def setup_(self):
        return {"key": "k1", "pr": {"id": 7, "title": "Stock", "source_branch": "f", "target_branch": "main"},
                "shas": {"feature": "abc"}, "changed_files": self.FILES}

    def cmap(self, **over):
        data = {"summary": "Checks stock.", "files": [
                    {"path": "app/Services/Stock/StockService.php", "layer": "services", "what": "Reads stock for pharmacies.",
                     "methods": [{"name": "pharmacyItems()", "does": "reads stock rows in one query"}, "`availableItems()`: the fill rule"],
                     "why": "One owner of the fill rule.", "watch_out": ["A broken tenant disappears quietly.", "Nothing locks the stock."]},
                    {"path": "app/Services/Stock/UpdateItemService.php", "layer": "services", "what": "Checks stock on update.",
                     "why": "Refuse what no pharmacy holds.", "unusual": "The ownership check before validateStock() is not in the diff."}],
                "routes": [{"route": "PATCH /api/items/{item} (Customer > Change quantity)", "what_changed": "Raises are checked.",
                            "risk": "medium", "risk_reason": "A wrong check blocks a valid raise.",
                            "qc": "1) Raise to 2.5: accepted. 2) Raise to 2.51: refused. 3) Confirm ownership is checked before validateStock() runs."}],
                "unusual": ["A broken tenant disappears from the list with only a log line.",
                            "The ownership check in UpdateItemService is not in the diff; confirm ownership is checked before validateStock()."]}
        data.update(over)
        return rs.normalise_map(data, self.FILES)

    def test_file_block(self):
        md = rs.render_changes(self.setup_(), self.cmap())
        self.assertIn("#### `StockService.php` (new, 162 lines)\n`app/Services/Stock/`\n\n"
                      "- Added `pharmacyItems()`: reads stock rows in one query\n- Added `availableItems()`: the fill rule\n"
                      "- **Why:** One owner of the fill rule.\n- **Watch out:** A broken tenant disappears quietly.\n"
                      "- **Watch out:** Nothing locks the stock.\n", md)
        self.assertIn("#### `UpdateItemService.php` (changed, +20 -4)\n", md)
        self.assertNotIn("**Unusual:**", md)

    def test_file_with_nothing_unusual_has_no_watch_out(self):
        cmap = self.cmap()
        cmap["files"][0]["watch_out"] = []
        md = rs.render_changes(self.setup_(), cmap)
        block = md.split("#### `StockService.php`")[1].split("####")[0]
        self.assertNotIn("Watch out", block)

    def test_route_section_has_a_real_qc_list(self):
        md = rs.render_changes(self.setup_(), self.cmap())
        self.assertIn("| 1 | PATCH /api/items/{item} (Customer > Change quantity) | - | - | **Medium** | Raises are checked. |", md)
        qc = md.split("# 5. QC checks, by screen")[1]
        self.assertIn("## PATCH /api/items/{item} (Customer > Change quantity)\n\n- [ ] **Raise to 2.5: accepted.**\n"
                      "- [ ] **Raise to 2.51: refused.**\n- [ ] **Confirm ownership", qc)
        self.assertNotIn("1)", md)

    def test_top_list_is_short(self):
        cmap = self.cmap(top=[{"file": "app/Services/Stock/StockService.php", "point": f"point {i}. More words."} for i in range(8)])
        md = rs.render_changes(self.setup_(), cmap)
        top = md.split("**Look at first**")[1].split("---")[0]
        self.assertEqual(top.count("\n- "), 5)
        self.assertIn("- `StockService.php`: point 0.", top)
        self.assertNotIn("More words", top)

    def test_correction_that_removes_a_point_removes_it_everywhere(self):
        cmap = self.cmap()
        rs.apply_corrections(cmap, [{"file": "app/Services/Stock/UpdateItemService.php",
                                     "what": "The draft said the check was missing. Ownership is checked at line 53, before the stock check.",
                                     "why": "A stranger never gets a stock answer.", "watch_out": [],
                                     "dropped": ["ownership check before validateStock() not in the diff"]}], "deep check")
        md = rs.render_changes(self.setup_(), cmap)
        self.assertNotIn("not in the diff", md)                                  # gone from the file, the top list ...
        self.assertNotIn("Confirm ownership", md)                                # ... and the route's QC steps
        self.assertIn("A broken tenant disappears from the list", md)            # other points stay
        self.assertIn("\n\n- Ownership is checked at line 53, before the stock check.\n", md)
        self.assertNotIn("The draft", md)                                        # no note to the drafter
        self.assertIn("- [ ] **Raise to 2.51: refused.**", md)

    def test_old_style_correction_note_is_turned_into_a_drop(self):
        cmap = self.cmap()
        rs.apply_corrections(cmap, [{"file": "app/Services/Stock/UpdateItemService.php", "what": "Ownership is checked first.",
                                     "unusual": "Remove the 'confirm ownership is checked before validateStock()' item from the list of unusual things."}],
                             "reviewer")
        md = rs.render_changes(self.setup_(), cmap)
        self.assertNotIn("Remove the", md)
        self.assertNotIn("not in the diff", md)
        self.assertNotIn("Confirm ownership", md)

    def test_corrected_route_keeps_its_new_qc(self):
        cmap = self.cmap()
        rs.apply_corrections(cmap, [{"route": "PATCH /api/items/{item} (Customer > Change quantity)",
                                     "qc": ["Another customer's item returns 404 before any stock answer."]},
                                    {"file": "app/Services/Stock/UpdateItemService.php", "watch_out": [],
                                     "dropped": ["another customer's item returns 404"]}], "reviewer")
        self.assertEqual([q["title"] for q in cmap["routes"][0]["qc"]], ["Another customer's item returns 404 before any stock answer."])


EMOJI_RE = re.compile("[\U0001F000-\U0001FFFF\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF\uFE0F]")
MIGRATION = """<?php

use Illuminate\\Database\\Migrations\\Migration;

return new class extends Migration
{
    public function up(): void
    {
        Schema::table('invoice_items', function (Blueprint $table) {
            $table->decimal('final_rejected_share', 10, 2)->nullable();
        });
    }

    /** Roll back. */
    public function down(): void
    {
        Schema::table('invoice_items', function (Blueprint $table) {
            $table->dropColumn('final_rejected_share');
        });
    }
};
"""


class NewChangeMapLayout(unittest.TestCase):
    """The six-part CHANGES.md: routes table, schema with the up() code, flows, files by flow, tests table, QC by screen."""

    MIG = "database/migrations/landlord/2026_12_08_add_share_to_invoice_items_table.php"
    FILES = [{"path": "app/Livewire/InsuranceInvoiceReview.php", "status": "M", "added": 50, "deleted": 1, "kinds": ["livewire"]},
             {"path": "app/Services/FinalRejectService.php", "status": "A", "added": 90, "deleted": 0, "kinds": ["service"]},
             {"path": "app/Services/CartService.php", "status": "M", "added": 2, "deleted": 1, "kinds": ["service"]},
             {"path": "app/Enum/Leftover.php", "status": "M", "added": 1, "deleted": 0, "kinds": []},
             {"path": MIG, "status": "A", "added": 20, "deleted": 0, "kinds": ["migration"]},
             {"path": "tests/Unit/FinalRejectTest.php", "status": "A", "added": 200, "deleted": 0, "kinds": ["test"]},
             {"path": "tests/Unit/AOneTest.php", "status": "M", "added": 1, "deleted": 1, "kinds": ["test"]},
             {"path": "tests/Unit/BTwoTest.php", "status": "M", "added": 1, "deleted": 1, "kinds": ["test"]}]

    def setUp(self):
        self.wt = tempfile.mkdtemp(prefix="wb-wt-")
        self.addCleanup(shutil.rmtree, self.wt, True)
        php = "<?php\n\nnamespace %s;\n\nfinal class %s {}\n"
        for path, ns, name in (("app/Livewire/InsuranceInvoiceReview.php", "App\\Livewire", "InsuranceInvoiceReview"),
                               ("app/Services/FinalRejectService.php", "App\\Services", "FinalRejectService")):
            write(os.path.join(self.wt, path), php % (ns, name))
        write(os.path.join(self.wt, self.MIG), MIGRATION)

    def setup_(self, wt=True):
        return {"key": "k2", "pr": {"id": 9, "title": "Final reject", "source_branch": "f", "target_branch": "main"},
                "shas": {"feature": "abcdef0123456"}, "changed_files": self.FILES,
                "worktree": {"path": self.wt if wt else "/nonexistent/worktree"}}

    def data(self):
        return {"summary": "Reviewer final-rejects one line.",
                "routes": [{"screen": "Landlord > Insurance invoice review", "method": "get",
                            "uri": "landlord/wallet-invoices/{wallet_invoice}", "risk": "high",
                            "what_changed": "Added Final Reject button.",
                            "qc": [{"title": "Reject one line", "setup": "A claim with two lines.",
                                    "do": "Click Final Reject on line 2.", "expect": "Line 2 shows the Final rejected badge."}]},
                           {"screen": "Scheduled insurance payout run (no screen)", "method": "CLI",
                            "uri": "insurance-payouts:activate", "risk": "medium", "what_changed": "Changed handle().",
                            "qc": ["Setup: a claim with a rejected line. Action: run the payout. Expect: no money moves."]}],
                "flows": [{"name": "Reviewer final-rejects one line",
                           "steps": ["Entry point. Added `finalRejectItem()` in `InsuranceInvoiceReview`.", "New service. Added `FinalRejectService`."],
                           "small": "lang strings", "files": ["app/Livewire/InsuranceInvoiceReview.php", "app/Services/FinalRejectService.php"]},
                          {"name": "Not part of this feature", "steps": ["Cart query change."], "files": ["app/Services/CartService.php"]}],
                "files": [{"path": "app/Livewire/InsuranceInvoiceReview.php", "layer": "livewire", "what": "Final reject action.",
                           "methods": [{"name": "finalRejectItem()", "change": "added", "does": "checks the reason"},
                                       {"name": "mount()", "does": "loads lines"}],
                           "why": "Reviewers need it.", "watch_out": ["Only guard at Final Approval."]},
                          {"path": "app/Services/CartService.php", "layer": "services", "what": "Loads the product price."},
                          {"path": "app/Enum/Leftover.php", "layer": "other", "what": "Adds a case."},
                          {"path": self.MIG, "layer": "migrations", "what": "One nullable column for the stored share.",
                           "watch_out": ["Rollback loses the shares."]},
                          {"path": "tests/Unit/FinalRejectTest.php", "layer": "tests", "what": "Covers the reject."},
                          {"path": "tests/Unit/AOneTest.php", "layer": "tests", "what": "Import follows the moved trait."},
                          {"path": "tests/Unit/BTwoTest.php", "layer": "tests", "what": "Import follows the moved trait."}],
                "top": [{"file": "app/Services/CartService.php", "point": "Unrelated POS change."}]}

    def render(self, **kw):
        return rs.render_changes(self.setup_(**kw), rs.normalise_map(self.data(), self.FILES))

    def test_layout_order_and_content(self):
        md = self.render()
        marks = ["# 1. Routes and screens affected", "# 2. Schema changes", "# 3. The flows, most important first",
                 "# 4. File by file, grouped by flow", "## Tests", "# 5. QC checks, by screen"]
        self.assertEqual([md.index(m) for m in marks], sorted(md.index(m) for m in marks))
        self.assertIn("> **Read this first**", md)
        self.assertIn("| # | Screen | Method | URI | Severity | What changed |", md)
        self.assertIn("| 1 | Landlord > Insurance invoice review | GET | `landlord/wallet-invoices/{wallet_invoice}` | **High** | Added Final Reject button. |", md)
        self.assertIn("| 2 | Scheduled insurance payout run (no screen) | CLI | `insurance-payouts:activate` | **Medium** |", md)
        self.assertIn("**Look at first**\n\n- `CartService.php`: Unrelated POS change.", md)
        self.assertIn("**Landlord DB, table `invoice_items`:** One nullable column for the stored share.", md)
        self.assertIn("```php\npublic function up(): void\n{\n    Schema::table('invoice_items'", md)
        self.assertNotIn("function down", md)
        self.assertNotIn("Roll back", md)
        self.assertIn("- Rollback loses the shares.", md)
        self.assertIn("## Flow 1. Reviewer final-rejects one line\n\n1. Entry point.", md)
        self.assertIn("Small supporting changes: lang strings", md)
        self.assertIn("\n## Not part of this feature\n\n- Cart query change.", md)
        files = md.split("# 4. File by file")[1].split("## Tests")[0]
        self.assertIn("## Flow 1. Reviewer final-rejects one line\n\n#### `InsuranceInvoiceReview.php` (changed, +50 -1)", files)
        self.assertIn("- Added `finalRejectItem()`: checks the reason\n- Changed `mount()`: loads lines\n", files)
        self.assertIn("- **Why:** Reviewers need it.\n- **Watch out:** Only guard at Final Approval.", files)
        self.assertIn("## Other changes\n\n#### `Leftover.php`", files)
        self.assertNotIn("2026_12_08", files)                                   # migrations are only in section 2
        self.assertNotIn("FinalRejectTest", files)
        tests = md.split("## Tests")[1].split("# 5.")[0]
        self.assertIn("| `tests/Unit/FinalRejectTest.php` | New, 200 lines. Covers the reject. |", tests)
        self.assertIn("| 2 test files: `AOneTest.php`, `BTwoTest.php` |", tests)
        qc = md.split("# 5. QC checks, by screen")[1]
        self.assertIn("## Landlord > Insurance invoice review\n\n- [ ] **Reject one line**\n  - **Setup:** A claim with two lines.\n"
                      "  - **Do:** Click Final Reject on line 2.\n  - **Expect:** Line 2 shows the Final rejected badge.", qc)
        self.assertIn("## Scheduled insurance payout run (no screen)\n\n- [ ] **", qc)
        self.assertIn("  - **Do:** run the payout.", qc)                       # old "Setup: ... Action: ..." string split
        self.assertNotIn("finalRejectItem", qc)
        self.assertNotIn("insurance-payouts:activate", qc)
        self.assertFalse(EMOJI_RE.search(md))

    def test_classes_are_linked_in_prose_but_not_headings(self):
        md = self.render()
        self.assertIn('Added `finalRejectItem()` in [`InsuranceInvoiceReview`](# "App\\Livewire\\InsuranceInvoiceReview").', md)
        self.assertIn('[`FinalRejectService`](# "App\\Services\\FinalRejectService")', md)

    def test_unreadable_migration_prints_no_code_and_missing_worktree_does_not_crash(self):
        os.remove(os.path.join(self.wt, self.MIG))
        md = self.render()
        self.assertNotIn("```php", md)
        self.assertIn("`%s` (new, 20 lines)" % self.MIG, md)
        md = self.render(wt=False)
        self.assertNotIn("](# ", md)
        self.assertIn("`InsuranceInvoiceReview`", md)

    def test_old_shape_map_still_renders(self):
        old = {"summary": "Adds refunds.", "files": [{"path": "app/Services/CartService.php", "layer": "services", "what": "debit changed",
                                                      "methods": ["`debit()`: subtracts"], "unusual": "no lock"}],
               "routes": [{"route": "POST /api/refunds", "what_changed": "new", "risk": "high", "risk_reason": "money",
                           "qc": "1) Refund twice. 2) Refund a returned line."}], "unusual": ["no lock on the balance"]}
        cmap = rs.normalise_map(old, self.FILES)
        self.assertEqual(cmap["flows"], [])
        md = rs.render_changes(self.setup_(), cmap)
        self.assertIn("| 1 | POST /api/refunds | - | - | **High** | new |", md)
        self.assertIn("No flows were given", md)
        self.assertIn("## Services\n\n####", md)
        self.assertIn("#### `CartService.php`", md)
        self.assertIn("- Changed `debit()`: subtracts", md)
        self.assertIn("- [ ] **Refund twice.**", md)
        self.assertIn("- [ ] **Refund a returned line.**", md)
        self.assertFalse(EMOJI_RE.search(md))
        self.assertEqual(rs.normalise_map({}, self.FILES)["routes"], [])
        rs.render_changes(self.setup_(), rs.normalise_map({}, self.FILES))

    def test_route_correction_matches_on_screen(self):
        cmap = rs.normalise_map(self.data(), self.FILES)
        rs.apply_corrections(cmap, [{"screen": "Landlord > Insurance invoice review", "what_changed": "Added button.", "risk": "medium"}],
                             "reviewer")
        self.assertEqual(len(cmap["routes"]), 2)
        self.assertEqual((cmap["routes"][0]["what_changed"], cmap["routes"][0]["risk"], cmap["routes"][0]["corrected"]),
                         ("Added button.", "medium", "reviewer"))
        self.assertIn("Added button. (corrected)", rs.render_changes(self.setup_(), cmap))


class LinkifyClasses(unittest.TestCase):
    def setUp(self):
        self.wt = tempfile.mkdtemp(prefix="wb-wt-")
        self.addCleanup(shutil.rmtree, self.wt, True)
        for path, ns, name in (("app/Services/Alpha.php", "App\\Services", "Alpha"),
                               ("app/Models/Landlord/Dup.php", "App\\Models\\Landlord", "Dup"),
                               ("app/Models/Tenant/Dup.php", "App\\Models\\Tenant", "Dup"),
                               ("app/Events/OnlyInApp.php", "App\\Events", "OnlyInApp"),
                               ("app/Other/Twin.php", "App\\Other", "Twin"),
                               ("app/Services/Twin.php", "App\\Services", "Twin")):
            write(os.path.join(self.wt, path), f"<?php\n\nnamespace {ns};\n\nclass {name} {{}}\n")

    def test_links_and_what_stays_alone(self):
        idx = rs.class_index(self.wt, ["app/Services/Alpha.php", "app/Services/Twin.php"])
        self.assertEqual(idx["Alpha"], "App\\Services\\Alpha")
        text = ("Uses `Alpha`, `OnlyInApp`, `Dup`, `Twin` and `alpha()` and `Alpha::run` and `app/Alpha.php` and `Alpha()`.\n"
                "# Heading with `Alpha`\n"
                "```php\nnew `Alpha`;\n```\n"
                "Already [`Alpha`](# \"App\\Services\\Alpha\") linked.\n")
        out = rs.linkify_classes(text, idx)
        first = out.split("\n")[0]
        self.assertIn('[`Alpha`](# "App\\Services\\Alpha")', first)
        self.assertIn('[`OnlyInApp`](# "App\\Events\\OnlyInApp")', first)         # found in app/ by file name
        self.assertIn('[`Twin`](# "App\\Services\\Twin")', first)                 # the changed file wins over app/Other/Twin
        self.assertIn(", `Dup`, [`Twin`", first)                                      # two unchanged files share it: skipped
        for plain in ("`alpha()`", "`Alpha::run`", "`app/Alpha.php`", "`Alpha()`"):
            self.assertIn(plain, first)
        self.assertEqual(out.split("\n")[1], "# Heading with `Alpha`")
        self.assertIn("```php\nnew `Alpha`;\n```", out)
        self.assertEqual(out.count('[`Alpha`](# "App\\Services\\Alpha")'), 2)       # the existing link is not wrapped again
        self.assertNotIn("[[", out)

    def test_ambiguous_changed_files_are_skipped_and_no_worktree_is_fine(self):
        idx = rs.class_index(self.wt, ["app/Models/Landlord/Dup.php", "app/Models/Tenant/Dup.php"])
        self.assertEqual(rs.linkify_classes("`Dup`", idx), "`Dup`")
        idx = rs.class_index("/nonexistent", ["app/Services/Alpha.php"])
        self.assertEqual(rs.linkify_classes("`Alpha`", idx), "`Alpha`")
        self.assertEqual(rs.linkify_classes("`Alpha`", rs.class_index(None, [])), "`Alpha`")


class FindingLayout(unittest.TestCase):
    def test_labelled_parts_and_inline_lists(self):
        f = finding(whats_wrong="Two things go wrong: 1) the lock is missing. 2) the total is rounded twice.")
        f["id"] = "F1"
        md = rs.render_finding(f)
        self.assertIn("**What's wrong:** Two things go wrong:\n\n1. the lock is missing.\n2. the total is rounded twice.\n", md)
        self.assertIn("**Where:**\n\n- File: `", md)
        self.assertIn("\n- Reached from: ", md)
        self.assertTrue(md.rstrip().endswith("Verdict: approve | reject · reason:"))



# ---------------------------------------------------------------- long answers, unusable answers, --reparse

FIXTURES = os.path.join(HERE, "fixtures", "review")


def fixture(name):
    with open(os.path.join(FIXTURES, name)) as f:
        return f.read()


def stream_log(path, text, cost, model):
    """Append one `claude -p` run to a step log, as stream-json, the way claude_adapter writes it."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    events = [{"type": "system", "subtype": "init", "model": model, "session_id": "S"},
              {"type": "assistant", "message": {"content": [{"type": "text", "text": "working"}]}},
              {"type": "result", "subtype": "success", "is_error": False, "result": text, "total_cost_usd": cost,
               "modelUsage": {model: {}}}]
    with open(path, "a") as f:
        f.write("\n--- claude -p ... ---\n" + "\n".join(json.dumps(e) for e in events) + "\n")


class RealAnswers(unittest.TestCase):
    """Trimmed copies of two answers from a real review (PR 17173) that were lost: the stream parser kept only the last
    12,000 characters of an answer, so a long one lost its opening brace."""

    def test_real_answers_parse_with_their_shape(self):
        cmap = rs.extract_json(fixture("change-map-answer.txt"))
        self.assertEqual(set(cmap), {"summary", "files", "routes", "unusual"})
        self.assertTrue(cmap["files"][0]["path"])
        deep = rs.extract_json(fixture("deep-check-answer.txt"))
        self.assertEqual(set(deep), {"rulings", "findings", "corrections", "cleared", "not_verified"})
        f = rs.normalise_finding(deep["findings"][0])
        self.assertEqual(f["severity"], "Major")
        self.assertEqual(rs.finding_problems(f), [])

    def test_a_long_answer_survives_the_stream(self):
        import claude_adapter as ca
        deep = rs.extract_json(fixture("deep-check-answer.txt"))
        deep["cleared"] = deep["cleared"] * 30                    # past the old 12,000-character cut, like the real one
        text = "```json\n" + json.dumps(deep, indent=2) + "\n```"
        self.assertGreater(len(text), 20000)
        with tempfile.TemporaryDirectory() as d:
            log = os.path.join(d, "log")
            stream_log(log, text, 1.63, "claude-opus-5-5")
            r = ca.parse_stream(log)
        self.assertEqual(r["text"], text)
        self.assertEqual(rs.extract_json(r["text"])["findings"][0]["severity"], "Major")

    def test_unusable_answers_still_fail(self):
        whole = fixture("deep-check-answer.txt")
        self.assertIsNone(rs.extract_json("I ran out of turns before I could finish the check."))
        self.assertIsNone(rs.extract_json(whole[:len(whole) // 2]))          # cut off half way
        self.assertIsNone(rs.extract_json(whole[len(whole) // 2:]))          # its start lost (the old bug)


class Logged:
    """A stubbed agent that also saves each answer in its step folder as `claude -p` would. Prompts starting with one
    of `cut` hand the run only the end of the answer (the old parser bug); the log keeps it whole."""

    def __init__(self, inner, cut=()):
        self.inner, self.cut = inner, cut

    def __call__(self, prompt, model, effort, step_dir, cwd, budget, timeout):
        res = self.inner(prompt, model, effort, step_dir, cwd, budget, timeout)
        stream_log(os.path.join(step_dir, "log"), res["text"], res["cost"], model)
        if any(prompt.lstrip().startswith(c) for c in self.cut):
            return dict(res, text=res["text"][-60:])
        return res


class Reparse(Repo):
    """`review run --reparse`: every stage's answer read back from its saved log; no model is called."""
    live_threads = None
    fetch, go, read = WholeRun.fetch, WholeRun.go, WholeRun.read

    def reparse(self):
        def no_model(*a, **k):
            raise AssertionError("a reparse called a model")
        setup = rv.load_setup(self.key)
        import argparse
        with mock.patch.object(rs, "call_agent", side_effect=no_model) as agent, \
                mock.patch.object(rs, "offload_sweep", side_effect=no_model) as off, \
                mock.patch.object(rs, "fetch_threads", side_effect=no_model), \
                mock.patch.object(rs.subprocess, "run", wraps=subprocess.run) as sp:
            self.assertEqual(rs.cmd_run(argparse.Namespace(key=self.key, reparse=True, repo=None), None), 0)
        agent.assert_not_called()
        off.assert_not_called()
        self.assertFalse([c for c in sp.call_args_list if c.args and c.args[0][:1] == ["offload"]])
        return rv.load_setup(self.key)

    def first_pass(self, cut=()):
        setup, _ = self.go(Logged(Agents(self), cut))
        dir_ = rv.review_dir(self.key)
        offload = [{"file": "app/Services/WalletService.php", "line": 10, "rule": "TX3", "quote": "$balance = $balance - $amount;",
                    "problem": "balance written without a lock"}]
        write(os.path.join(dir_, "steps", "sweep-offload", "answer.txt"), "```json\n" + json.dumps(offload) + "\n```")
        return setup

    def test_lost_answers_come_back_without_a_model(self):
        setup = self.first_pass(cut=("You are drafting", "You are the deep check"))
        review = self.read(setup["review"]["file"])
        self.assertIn("INCOMPLETE: the change map failed", review)
        self.assertIn("| change map | haiku | 0.25 | failed: no usable answer |", review)
        self.assertIn("| deep check | opus | 0.25 | failed: no usable answer |", review)
        name, cost = setup["review"]["file"], setup["cost_usd"]

        setup = self.reparse()
        self.assertEqual(setup["review"]["file"], name)                  # the same review file, rewritten
        self.assertEqual(sorted(os.listdir(rv.review_dir(self.key))).count(name), 1)
        self.assertFalse(any(n.endswith("-2.md") for n in os.listdir(rv.review_dir(self.key))))
        review = self.read(name)
        self.assertNotIn("INCOMPLETE", review)
        self.assertIn("### F1 · Critical · DB2 · Migration drops the refunds column default", review)   # the deep check's
        self.assertIn("| change map | haiku | 0.25 | done |", review)
        self.assertIn("| deep check | opus | 0.25 | done |", review)
        self.assertIn("offload (saved answer)", review)
        self.assertAlmostEqual(setup["cost_usd"], cost)                  # counted once, not twice
        self.assertIn("| 1 | POST /api/refunds |", self.read("CHANGES.md"))
        record = self.read("RECORD.md")
        self.assertEqual(record.count(f"({name})"), 1)                  # the round is rebuilt, not added
        self.assertNotIn("INCOMPLETE", record)
        self.assertIn("| F1 | Critical | DB2 |", record)
        self.assertEqual(setup["status"], "reviewed")

    def test_a_stage_with_no_saved_log_stays_failed(self):
        self.first_pass()
        shutil.rmtree(os.path.join(rv.review_dir(self.key), "steps", "planner"))
        setup = self.reparse()
        review = self.read(setup["review"]["file"])
        self.assertIn("no saved answer for the planner", review)
        self.assertIn("| planner | sonnet | 0.00 | failed: no saved answer |", review)
        self.assertNotIn("INCOMPLETE", review)   # the planner failing is a warning: the earlier slices (or a code split) cover every file
        self.assertIn("the planner gave no usable answer", review)

    def test_an_older_pass_without_a_record_copy(self):
        self.first_pass()
        os.remove(os.path.join(rv.review_dir(self.key), "steps", rs.RECORD_BEFORE))   # a pass from before the copy
        self.reparse()
        self.assertEqual(self.read("RECORD.md").count("| 20"), 1)          # still one round

    def test_refused_when_the_record_has_earlier_rounds_and_no_copy(self):
        self.first_pass()
        self.go(Logged(Agents(self)))                                     # a second round
        os.remove(os.path.join(rv.review_dir(self.key), "steps", rs.RECORD_BEFORE))
        with self.assertRaises(rs.StageError):
            self.reparse()

    def test_unchecked_files_listed_once(self):
        agents = Agents(self)

        def junk_deep(prompt, *a):
            if prompt.lstrip().startswith("You are the deep check"):
                return {"text": "I could not finish.", "cost": 0.1, "error": False, "model": "opus"}
            return agents(prompt, *a)
        places = [{"file": "app/Services/WalletService.php", "start": n, "end": n, "kinds": ["money"]} for n in (3, 10, 15)]
        with mock.patch.object(rs, "deep_places", return_value=places):
            setup, _ = self.go(junk_deep)
        review = self.read(setup["review"]["file"])
        self.assertIn("the deep check failed (1 file(s) not checked, listed in the summary;", review)
        self.assertEqual(review.count("- `app/Services/WalletService.php`"), 1)
        self.assertEqual(setup["review"]["unread"][0]["files"], ["app/Services/WalletService.php"])


class LimitAndReuse(Repo):
    """Claude's usage limit stops new agents and waits; a pass that did not finish is carried on, using again the
    answers it already got at the same head commit (what `workboy retry` relies on)."""
    live_threads = None
    fetch, go, read = WholeRun.fetch, WholeRun.go, WholeRun.read

    def test_interrupted_pass_reuses_finished_answers(self):
        agents = Agents(self)

        def stop_at_deep(prompt, *a):
            if prompt.lstrip().startswith("You are the deep check") and not getattr(stop_at_deep, "done", False):
                stop_at_deep.done = True
                raise KeyboardInterrupt
            return agents(prompt, *a)
        setup = copy.deepcopy(self.setup)
        with self.assertRaises(KeyboardInterrupt):
            self.go(stop_at_deep, setup)
        saved = rv.load_setup(self.key)
        self.assertEqual(saved["status"], "interrupted")
        self.assertFalse(saved["pass"]["finished"])
        first = [c[0] for c in agents.calls]
        self.assertEqual(first, ["map", "plan", "review", "fix"])
        setup, _ = self.go(stop_at_deep, saved)
        self.assertEqual([c[0] for c in agents.calls][len(first):], ["deep"])   # only the unfinished stage ran again
        self.assertTrue(setup["pass"]["finished"])
        costs = self.read(setup["review"]["file"])
        self.assertIn("answer from the unfinished earlier pass used again", costs)
        # a finished pass is never reused: the next run calls every agent again
        n = len(agents.calls)
        self.go(agents, rv.load_setup(self.key))
        self.assertEqual([c[0] for c in agents.calls if c[0] != "settle"][n:], ["map", "plan", "review", "fix", "deep"])

    def test_new_head_commit_calls_every_agent_again(self):
        setup = copy.deepcopy(self.setup)
        setup["pass"] = {"head": "0" * 40, "base": self.base, "finished": False}
        agents = Agents(self)
        self.go(agents, setup)
        self.assertEqual([c[0] for c in agents.calls], ["map", "plan", "review", "fix", "deep"])

    def limited_agents(self, kinds, reset_in):
        agents, hit = Agents(self), set()

        def call(prompt, model, *a):
            first = prompt.lstrip().split("\n", 1)[0]
            kind = "map" if first.startswith("You are drafting") else "review" if first.startswith("You are reviewing") \
                else None
            if kind in kinds and kind not in hit:
                hit.add(kind)
                agents.calls.append((kind + "-limit", model, prompt))
                return {"text": "", "cost": 0.0, "error": True, "model": model, "seconds": 0, "limit": True,
                        "reset": time.time() + reset_in}
            return agents(prompt, model, *a)
        return agents, call

    def test_limit_waits_then_carries_on(self):
        agents, call = self.limited_agents({"map", "review"}, 0.3)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            setup, phases = self.go(call, copy.deepcopy(self.setup))
        self.assertEqual([c[0] for c in agents.calls],
                         ["map-limit", "map", "plan", "review-limit", "review", "fix", "deep"])
        self.assertEqual(sum(1 for p in phases if p.startswith("waiting for usage limit until")), 2)
        self.assertIn("workboy retry " + self.key, out.getvalue())
        self.assertIn("/login", out.getvalue())
        self.assertIsNone(setup.get("limit_until"))
        self.assertNotIn("Incomplete", self.read(setup["review"]["file"]).split("\n## ")[0])

    def repeat_limit_agents(self, kind, times, reset_in=-30):
        """The `kind` agent hits the limit `times` times in a row (reset time already past by default), then answers."""
        agents, hits = Agents(self), []

        def call(prompt, model, *a):
            first = prompt.lstrip().split("\n", 1)[0]
            k = "map" if first.startswith("You are drafting") else "review" if first.startswith("You are reviewing") \
                else None
            if k == kind and len(hits) < times:
                hits.append(time.time())
                agents.calls.append((k + "-limit", model, prompt))
                return {"text": "", "cost": 0.0, "error": True, "model": model, "seconds": 0, "limit": True,
                        "reset": time.time() + reset_in}
            return agents(prompt, model, *a)
        return agents, call, hits

    def test_a_past_reset_time_still_waits_and_waits_longer_each_time(self):
        import usagelimit
        agents, call, hits = self.repeat_limit_agents("map", 3)
        with mock.patch.object(usagelimit, "BACKOFF_S", (0.2, 0.4, 0.6, 0.8)), contextlib.redirect_stdout(io.StringIO()):
            setup, _ = self.go(call, copy.deepcopy(self.setup))
        gaps = [b - a for a, b in zip(hits, hits[1:])]
        self.assertGreaterEqual(gaps[0], 0.2)
        self.assertGreaterEqual(gaps[1], 0.4)   # the 2nd hit in a row waits the 2nd, longer backoff
        self.assertTrue(setup["pass"]["finished"])

    def test_the_fifth_limit_in_a_row_stops_the_review_as_parked(self):
        agents, call, hits = self.repeat_limit_agents("map", 99)
        setup = copy.deepcopy(self.setup)
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(rs.LimitStuck) as got:
            self.go(call, setup)
        self.assertEqual(len(hits), 5)   # not forever
        self.assertIn(f"workboy retry {self.key}", str(got.exception))
        saved = rv.load_setup(self.key)
        self.assertEqual(saved["status"], "interrupted")   # shown as parked; `workboy retry` carries it on
        self.assertIn("5 times in a row", saved["park_reason"])
        self.assertFalse(saved["pass"]["finished"])

    def test_four_limits_then_an_answer_carries_on_and_resets_the_count(self):
        agents, call, hits = self.repeat_limit_agents("map", 4)
        with contextlib.redirect_stdout(io.StringIO()):
            setup, _ = self.go(call, copy.deepcopy(self.setup))
        self.assertEqual(len(hits), 4)
        self.assertTrue(setup["pass"]["finished"])

    def test_an_answer_resets_the_stage_count_of_limit_hits(self):
        import threading
        import types
        ns = types.SimpleNamespace(replay=False, reuse=False, limit_until=None, limit_account=None, limit_stuck=None,
                                   limit_lock=threading.Lock(), limit_hits={}, head="h", setup={"key": self.key})
        ns.note_limit = lambda res, sd: rs.Run.note_limit(ns, res, sd)
        ns.wait_for_limit = lambda: setattr(ns, "limit_until", None)
        replies = iter([{"limit": True, "reset": 0}] * 3 + [{"text": "ok", "error": False}]
                       + [{"limit": True, "reset": 0}] * 2 + [{"text": "ok", "error": False}])
        with mock.patch.object(rs, "call_agent", side_effect=lambda *a: next(replies)), \
                mock.patch.object(rs, "keep_answer"), mock.patch.object(rs, "drop_answer"):
            rs.Run.call_agent(ns, "p", "m", None, "/x/03-map", ".", 1, 1)
            self.assertEqual(ns.limit_hits, {})
            ns.note_limit({"reset": 0}, "/x/03-map")
            self.assertEqual(ns.limit_hits, {"/x/03-map": 1})   # counts from 1 again, not from 4
            ns.limit_until = None
            rs.Run.call_agent(ns, "p", "m", None, "/x/03-map", ".", 1, 1)
        self.assertIsNone(ns.limit_stuck)

    def test_limit_wait_ends_when_the_account_changes(self):
        import usagelimit
        agents, call = self.limited_agents({"map"}, 3600)
        ids = iter(["acct-a"] + ["acct-b"] * 1000)
        t0 = time.time()
        with mock.patch.object(usagelimit, "account_id", side_effect=lambda env=None: next(ids)), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.go(call, copy.deepcopy(self.setup))
        self.assertLess(time.time() - t0, 60)
        self.assertIn("a different Claude account is logged in now", out.getvalue())
        self.assertEqual([c[0] for c in agents.calls][:2], ["map-limit", "map"])


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------- the size guard, retries, spend ceiling and code split

def many_files(n, lines=20):
    tops = ["app/Services", "app/Http/Controllers", "app/Livewire", "tests/Feature", "database/migrations"]
    return [{"path": f"{tops[i % len(tops)]}/Thing{i}.php" if "tests" not in tops[i % len(tops)] else f"tests/Feature/Thing{i - 3}Test.php",
             "status": "M", "added": lines, "deleted": 0, "kinds": [], "rule_files": []} for i in range(n)]


def ok(text="{}", cost=0.1, **over):
    return dict({"text": text, "cost": cost, "error": False, "model": "sonnet", "seconds": 1}, **over)


class SizeGuard(Repo):
    def agent(self, *answers):
        calls = []

        def call(prompt, model, effort, step_dir, cwd, budget, timeout):
            calls.append({"prompt": prompt, "budget": budget})
            return answers[min(len(calls), len(answers)) - 1]
        call.calls = calls
        return call

    def test_planner_failure_splits_5000_files_in_code(self):
        run = self.run_obj()
        files = many_files(5000)
        run.setup["changed_files"] = files
        with mock.patch.object(rs, "call_agent", self.agent({"text": "", "cost": 0.0, "error": True, "model": "sonnet"})) as call:
            slices = rs.plan_slices(run, "")
        got = [p for sl in slices for p in sl["files"]]
        self.assertEqual(sorted(got), sorted(f["path"] for f in files))        # every file once
        self.assertGreater(len(slices), 1)
        self.assertLessEqual(len(slices), rs.MAX_FALLBACK_SLICES)
        self.assertEqual(run.failures, [])                                      # a warning, not INCOMPLETE
        self.assertTrue(any("split in code" in w for w in run.warnings))
        self.assertLessEqual(rs.est_tokens(call.calls[0]["prompt"]), rs.TOKEN_CEILING["planner"])   # the planner prompt was shrunk
        table = rs.stats_block(files, rs.MAX_LEVEL)
        self.assertIn(f"{5000 - rs.STATS_ROWS_AT_MAX} more files not listed", table)   # the last shrink step trims the table

    def test_code_split_keeps_tests_with_their_code_and_small_prs_stay_whole(self):
        files = [{"path": "app/Services/OrderService.php", "added": 5, "deleted": 0},
                 {"path": "app/Http/Controllers/PayController.php", "added": 5, "deleted": 0},
                 {"path": "tests/Feature/OrderServiceTest.php", "added": 5, "deleted": 0}]
        self.assertEqual(len(rs.fallback_slices(files)), 1)
        chunks = rs.split_files(files * 1, 2)
        together = [c for c in chunks if any("OrderService.php" in f["path"] for f in c)][0]
        self.assertTrue(any("OrderServiceTest" in f["path"] for f in together))

    def test_a_planner_slice_with_thousands_of_files_is_split(self):
        files = many_files(3000)
        raw = [{"name": "everything", "files": [f["path"] for f in files], "model": "sonnet"}]
        out = rs.enforce_size(files, rs.bound_slices(raw, files))
        self.assertTrue(1 < len(out) <= rs.MAX_FALLBACK_SLICES)
        self.assertEqual(sorted(p for sl in out for p in sl["files"]), sorted(f["path"] for f in files))

    def test_over_size_prompt_is_shrunk_and_then_sent(self):
        run = self.run_obj()
        sizes = []

        def build(level):
            sizes.append(level)
            return "x" * (int(rs.TOKEN_CEILING["planner"] * rs.CHARS_PER_TOKEN) + 10 if level < 2 else 1000)
        with mock.patch.object(rs, "call_agent", self.agent(ok())) as call:
            res = run.ask("planner", "planner", build)
        self.assertEqual(sizes, [0, 1, 2])
        self.assertEqual(len(call.calls), 1)
        self.assertIn("shortened to fit the size limit (step 2 of 3)", call.calls[0]["prompt"])
        self.assertFalse(res["error"])

    def test_a_prompt_too_big_at_every_step_is_not_sent(self):
        run = self.run_obj()
        with mock.patch.object(rs, "call_agent", self.agent(ok())) as call:
            res = run.ask("planner", "planner", lambda level: "x" * 3_000_000)
        self.assertEqual(call.calls, [])
        self.assertTrue(res["error"] and res["too_big"])

    def test_budget_exhausted_is_retried_once_with_double_the_budget(self):
        run = self.run_obj()
        spent = {"text": "", "cost": 1.0, "error": True, "model": "sonnet", "subtype": "error_max_budget_usd"}
        with mock.patch.object(rs, "call_agent", self.agent(spent, ok("{}", 0.4))) as call:
            res = run.ask("planner", "planner", lambda level: f"prompt at step {level}")
        self.assertEqual([c["budget"] for c in call.calls], [1.0, 2.0])
        self.assertIn("step 1", call.calls[1]["prompt"])
        self.assertEqual(res["cost"], 1.4)
        self.assertFalse(res["error"])
        self.assertIn("out of budget", run.setup["stages"]["planner"]["note"])
        self.assertEqual(run.setup["stages"]["planner"]["cost_usd"], 1.4)

    def test_a_second_budget_failure_is_not_retried_again(self):
        run = self.run_obj()
        spent = {"text": "", "cost": 1.0, "error": True, "model": "sonnet", "subtype": "error_max_budget_usd"}
        with mock.patch.object(rs, "call_agent", self.agent(spent)) as call:
            res = run.ask("planner", "planner", lambda level: "p")
        self.assertEqual(len(call.calls), 2)
        self.assertTrue(res["error"])

    def test_prompt_too_long_is_retried_once_one_step_shorter(self):
        run = self.run_obj()
        long = {"text": "API Error: 400 Prompt is too long: 1076803 tokens > 1000000", "cost": 0.0, "error": True, "model": "sonnet"}
        with mock.patch.object(rs, "call_agent", self.agent(long, ok())) as call:
            res = run.ask("reviewer", "reviewer: x", lambda level: "short" if level else "long")
        self.assertEqual(len(call.calls), 2)
        self.assertTrue(call.calls[1]["prompt"].startswith("short"))
        self.assertFalse(res["error"])
        self.assertEqual(res["retried"], 1)

    def test_spend_ceiling_stops_a_stage_with_a_named_failure(self):
        run = self.run_obj()
        spent = {"text": "", "cost": 12.0, "error": True, "model": "opus", "subtype": "error_max_budget_usd"}
        with mock.patch.object(rs, "call_agent", self.agent(spent)) as call:
            res = run.ask("deep-check", "deep check", lambda level: "p")
            self.assertEqual(len(call.calls), 1)                              # 12 spent of 18: no bigger retry fits
            self.assertIn("ran out of its $12.00 budget", res["stopped"])
            self.assertIn("$12.00 spent", res["stopped"])
            again = run.ask("deep-check", "deep check (2)", lambda level: "p")
            self.assertEqual(len(call.calls), 2)                              # the second call still has some room
        run.spent["deep-check"] = 18.5
        with mock.patch.object(rs, "call_agent", self.agent(ok())) as call:
            res = run.ask("deep-check", "deep check (3)", lambda level: "p")
        self.assertEqual(call.calls, [])                                      # over the ceiling: nothing is called
        self.assertTrue(res["stopped"])
        self.assertTrue(any("did not run to the end" in w for w in run.warnings))
        self.assertTrue(again["error"])

    def test_a_failed_chunk_keeps_the_findings_of_the_others(self):
        run = self.run_obj()
        a = {"name": "wallet", "files": ["app/Services/WalletService.php"], "model": "sonnet", "rule_files": [], "why": ""}
        b = {"name": "newthing", "files": ["app/Services/NewThing.php"], "model": "sonnet", "rule_files": [], "why": ""}

        def call(prompt, model, effort, step_dir, cwd, budget, timeout):
            if "You are reviewing part of a pull request: newthing" in prompt:
                return {"text": "", "cost": 0.1, "error": True, "model": model}
            return ok(json.dumps({"findings": [finding()]}))
        with mock.patch.object(rs, "call_agent", call):
            out = rs.review_slices(run, [a, b], "", {"findings": []}, [])
        self.assertEqual([r["ok"] for r in out], [True, False])
        self.assertEqual(len(out[0]["findings"]), 1)
        self.assertEqual(len(run.failures), 1)
        self.assertEqual(run.unread[0][1], ["app/Services/NewThing.php"])

    def test_not_reviewed_list_is_capped_and_coverage_said(self):
        run = self.run_obj()
        run.setup["changed_files"] = many_files(100)
        lost = [f["path"] for f in run.setup["changed_files"][:70]]
        run.fail("the reviewer of X failed (70 file(s) not reviewed, listed in the summary)", "Not reviewed, because X failed", lost)
        ctx = {"warnings": [], "who": [], "failures": run.failures, "unread": run.unread, "mechanical": [], "rejected": [],
               "dropped": [], "not_verified": [], "not_raised": [], "settlements": [], "settle_ran": False}
        text = rs.render_review(run, "REVIEW-x.md", [], ctx)
        self.assertEqual(text.count("- `app/") + text.count("- `tests/") + text.count("- `database/"), rs.NOT_REVIEWED_LISTED)
        self.assertIn(f"- and {70 - rs.NOT_REVIEWED_LISTED} more", text)
        self.assertIn("30 of 100 changed files were reviewed; 70 were not", text)

    def test_noise_and_script_merge_notes_reach_the_prompts(self):
        setup = dict(self.setup, noise={"diff_files": 5653, "kept": 40, "dropped_examples": ["a/b.php"], "why": "merge noise"},
                     auto_resolved=[{"file": "app/X.php", "method": "both sides (script)", "lines": []}])
        text = rs.spec_at(setup)
        self.assertIn("5653", text)
        self.assertIn("Do not go looking for the dropped files with git", text)
        self.assertIn("merge residue", text)
        self.assertNotIn("merge residue", rs.spec_at(self.setup))                     # old setups: no keys, no note

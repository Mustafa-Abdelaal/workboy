"""workboy review, part 2 (the agent stages), with the model call stubbed: planner bounds, the finding schema and its
one retry, dedupe, deep-check rulings, the record match, F-number continuation, the origin check against a temp git
repo, and a whole run writing CHANGES.md, REVIEW-<date>.md and RECORD.md. No real model is called."""

import copy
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
        self.assertEqual(out[0]["model"], "opus")
        self.assertEqual(sorted(out[0]["files"]), ["f0.php", "f1.php"])

    def test_no_answer_is_one_slice(self):
        out = rs.bound_slices("garbage", self.files(3))
        self.assertEqual(len(out), 1)
        self.assertEqual(len(out[0]["files"]), 3)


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
        run = self.stub_run({"findings": [finding(title="fixed one")]})
        out = rs.complete_findings(run, [finding(), bad], "reviewer", "reviewer: x", "sonnet", None)
        self.assertEqual(run.ask.call_count, 1)
        self.assertEqual(out[1]["title"], "fixed one")
        self.assertNotIn("incomplete", out[1])
        self.assertIn("Finding 1 is missing: steps", run.ask.call_args[0][2])

    def test_still_bad_after_one_retry_is_incomplete(self):
        run = self.stub_run({"findings": [finding(steps=[])]})
        out = rs.complete_findings(run, [finding(steps=[])], "reviewer", "reviewer: x", "sonnet", None)
        self.assertEqual(run.ask.call_count, 1)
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
            {"id": "F2", "file": "app/Services/WalletService.php", "rule": "TX3", "title": "old title",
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


# ---------------------------------------------------------------- a whole run

class Agents:
    """The stubbed call_agent: canned JSON by the kind of prompt; records every call."""

    def __init__(self, test):
        self.t, self.calls = test, []
        self.review_findings = [finding(), finding(title="Refund button shows the wrong label", severity="Minor",
                                                   rule=None, where={"line": 18}, steps=[],
                                                   whats_wrong="the button says Return instead of Refund")]

    def __call__(self, prompt, model, effort, step_dir, cwd, budget, timeout):
        first = prompt.lstrip().split("\n", 1)[0]
        kind = ("map" if first.startswith("You are drafting") else "plan" if first.startswith("You decide") else
                "review" if first.startswith("You are reviewing") else "deep" if first.startswith("You are the deep check") else
                "fix" if first.startswith("Some findings") else "sweep")
        self.calls.append((kind, model, prompt))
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
                                                 where={"line": 18}, whats_wrong="the button says Return instead of Refund"))]},
               "sweep": []}[kind]
        return {"text": "```json\n" + json.dumps(out) + "\n```", "cost": 0.25, "error": False, "model": model, "seconds": 1}


class WholeRun(Repo):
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
                mock.patch.object(rs, "offload_sweep", return_value=(offload, "offload")):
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
        self.assertIn("debit now subtracts refunds without a lock Why: refunds *(corrected)*", changes)
        self.assertIn("Adds refunds; the wallet debit changes too. *(corrected)*", changes)
        self.assertIn("| POST /api/refunds |", changes)
        self.assertIn("(no summary from the change map)", changes)              # NewThing.php was left out by Haiku

        name = setup["review"]["file"]
        review = self.read(name)
        self.assertIn("> **Read this first.**", review)
        self.assertIn("| Finding | Title | Severity | How likely | Where it came from |", review)
        self.assertEqual(review.count("Verdict: approve | reject · reason:"), 3)
        self.assertIn("### F1 · Critical · DB2 · Migration drops", review)
        self.assertIn("### F2 · Major · TX3", review)
        self.assertIn("confirmed by the deep check: traced both tabs", review)
        self.assertIn("introduced by this PR (checked against the diff by the script", review)
        self.assertIn("## Rule notes with no user impact", review)
        self.assertIn("whether the queue retries refunds", review)
        self.assertIn("example with placeholders", review)
        self.assertTrue(os.path.isfile(os.path.join(rv.review_dir(self.key), name[:-3] + ".json")))

        record = self.read("RECORD.md")
        self.assertIn("| 101 | Why is there no lock here? | app/Services/WalletService.php:10 | Rev R | active |", record)
        self.assertNotIn("Policy updated", record)
        self.assertIn("| F2 | Major | TX3 | app/Services/WalletService.php:10 |", record)
        self.assertIn("## Review rounds", record)

        self.assertEqual(setup["status"], "reviewed")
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


if __name__ == "__main__":
    unittest.main()

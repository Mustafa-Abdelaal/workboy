"""rulemap.py: the per-repo list of which rule files go with which paths. The parser on a copy of PMS's real rules
index, globs and folders, always rules, the .workboy.toml [rules] table, no list (old behaviour), review setup using
the list, and a queue ticket's brief naming the matched rule files. Temp repos only."""

import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import claude_adapter  # noqa: E402
import engine  # noqa: E402
import repoconfig  # noqa: E402
import review  # noqa: E402
import rulemap  # noqa: E402
import workqueue  # noqa: E402

FIX = os.path.join(HERE, "fixtures", "rules")
PMS_RULES = ["general", "php-layers", "models-queries", "api", "security", "schema-migrations", "transactions-locking",
             "jobs-queues", "tenancy-sync", "frontend-blade-livewire", "frontend-react", "tests", "e2e", "exemplars"]


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def fixture(name):
    with open(os.path.join(FIX, name)) as f:
        return f.read()


def names(matches):
    return [os.path.basename(m["file"])[:-3] for m in matches]


class Repo(unittest.TestCase):
    """A temp repo holding PMS's real rules index (with its Paths column) and empty rule files."""

    def setUp(self):
        self.repo = os.path.realpath(tempfile.mkdtemp(prefix="workboy-rulemap-"))
        self.addCleanup(shutil.rmtree, self.repo, True)
        write(os.path.join(self.repo, "docs/rules/index.md"), fixture("pms-index.md"))
        for n in PMS_RULES:
            write(os.path.join(self.repo, f"docs/rules/{n}.md"), "# rules\n")


class ParsePmsIndex(unittest.TestCase):
    def test_every_row_parses(self):
        rules, warnings = rulemap.parse_index(fixture("pms-index.md"), "docs/rules/index.md")
        self.assertEqual(warnings, [])
        self.assertEqual([os.path.basename(r["file"])[:-3] for r in rules], PMS_RULES)
        by = {os.path.basename(r["file"])[:-3]: r for r in rules}
        self.assertEqual(by["general"]["file"], "docs/rules/general.md")
        self.assertTrue(by["general"]["always"])
        self.assertEqual(by["tests"]["globs"], ["tests/**"])
        self.assertEqual(by["tests"]["exclude"], ["tests/e2e/**"])
        self.assertEqual(by["exemplars"]["new"], ["app/**/*.php"])
        self.assertEqual(by["transactions-locking"]["words"], ["DB::transaction", "lockForUpdate", "Cache::lock"])
        self.assertIn("**/*Sync*", by["tenancy-sync"]["globs"])

    def test_load_when_only_index_is_no_list(self):
        rules, warnings = rulemap.parse_index(fixture("pms-index-load-when-only.md"), "docs/rules/index.md")
        self.assertIsNone(rules)
        self.assertIn("Paths", warnings[0])

    def test_unreadable_cells_warn(self):
        text = ("| File | Paths |\n|---|---|\n| [a.md](a.md) | `src/**` and the API |\n| [b.md](b.md) | |\n"
                "| no file | `x/**` |\n| [c.md](c.md) | `some words here` |\n")
        rules, warnings = rulemap.parse_index(text, "R.md")
        self.assertEqual([r["file"] for r in rules], ["a.md", "b.md", "c.md"])
        self.assertEqual(rules[0]["globs"], ["src/**"])
        self.assertEqual(len(warnings), 5, warnings)


class Globs(unittest.TestCase):
    def test_files(self):
        self.assertTrue(rulemap.glob_match("database/migrations/**", "database/migrations/a/b.php"))
        self.assertTrue(rulemap.glob_match("routes/api*.php", "routes/api_v2.php"))
        self.assertFalse(rulemap.glob_match("routes/api*.php", "routes/web.php"))
        self.assertTrue(rulemap.glob_match("**/Auth*", "app/Services/AuthService.php"))
        self.assertTrue(rulemap.glob_match("app/", "app/X.php"))

    def test_folders(self):
        self.assertTrue(rulemap.could_match_below("app/**/*.php", "app/Models/"))
        self.assertTrue(rulemap.could_match_below("app/Models/Landlord/**", "app/Models/"))
        self.assertTrue(rulemap.could_match_below("database/migrations/**", "database/"))
        self.assertTrue(rulemap.could_match_below("resources/js/**", "resources/js/pos/"))
        self.assertFalse(rulemap.could_match_below("tests/**", "app/"))
        self.assertFalse(rulemap.could_match_below("app/Models/**", "app/Jobs/"))
        self.assertFalse(rulemap.could_match_below("**/*Sync*", "app/"))   # name patterns only match files
        self.assertTrue(rulemap.covers_folder("tests/e2e/**", "tests/e2e/pos/"))
        self.assertFalse(rulemap.covers_folder("tests/e2e/**", "tests/"))


class RulesFor(Repo):
    def test_changed_files(self):
        write(os.path.join(self.repo, "app/Livewire/Cart.php"), "<?php DB::transaction(fn () => 1);\n")
        got = rulemap.rules_for(self.repo, paths=["database/migrations/2026_add.php", "tests/Feature/ATest.php",
                                                  "tests/e2e/a.spec.js", "app/Livewire/Cart.php", "app/Jobs/New.php"],
                                added=["app/Jobs/New.php"], read=rulemap.file_reader(self.repo))
        self.assertEqual(names(got), ["general", "php-layers", "schema-migrations", "transactions-locking", "jobs-queues",
                                      "frontend-blade-livewire", "tests", "e2e", "exemplars"])
        by = {os.path.basename(m["file"])[:-3]: m for m in got}
        self.assertEqual(by["tests"]["paths"], ["tests/Feature/ATest.php"])   # e2e ruled out of tests.md
        self.assertEqual(by["transactions-locking"]["reasons"], ["`app/Livewire/Cart.php` contains `DB::transaction`"])
        self.assertEqual(by["exemplars"]["paths"], ["app/Jobs/New.php"])
        self.assertEqual(by["general"]["reasons"], ["always"])

    def test_always_only(self):
        self.assertEqual(names(rulemap.rules_for(self.repo, paths=["README.md"])), ["general"])
        self.assertEqual(names(rulemap.rules_for(self.repo)), ["general"])   # nothing changed yet: always rules still

    def test_run_without_scope_gets_always_rules(self):
        git("init", "-q", "-b", "main", cwd=self.repo)
        git("-c", "user.email=t@x", "-c", "user.name=t", "add", "-A", cwd=self.repo)
        git("-c", "user.email=t@x", "-c", "user.name=t", "commit", "-q", "-m", "init", cwd=self.repo)
        st = {"base_head": git("rev-parse", "HEAD", cwd=self.repo), "slug": "r", "common": os.path.join(self.repo, ".git")}
        self.assertEqual(names(engine.rule_matches(st, self.repo)), ["general"])

    def test_scope_folders(self):
        got = rulemap.rules_for(self.repo, scope=["database/migrations/", "app/Models/"])
        self.assertEqual(names(got), ["general", "php-layers", "models-queries", "schema-migrations", "tenancy-sync",
                                      "exemplars"])
        self.assertTrue(got[-1]["reasons"][0].startswith("if you add a file in `app/Models/`"))
        self.assertNotIn("tests", names(rulemap.rules_for(self.repo, scope=["tests/e2e/"])))

    def test_no_list_is_none(self):
        write(os.path.join(self.repo, "docs/rules/index.md"), fixture("pms-index-load-when-only.md"))
        self.assertIsNone(rulemap.load(self.repo))
        self.assertIsNone(rulemap.rules_for(self.repo, paths=["app/X.php"]))
        os.remove(os.path.join(self.repo, "docs/rules/index.md"))
        self.assertIsNone(rulemap.rules_for(self.repo, paths=["app/X.php"]))


class WorkboyTomlRules(Repo):
    def test_table_and_index_merge(self):
        write(os.path.join(self.repo, ".workboy.toml"),
              '[rules]\nindex = "docs/rules/index.md"\nalways = ["docs/rules/extra.md"]\nlater = 1\n'
              '[rules.paths]\n"docs/rules/e2e.md" = ["pw/**"]\n[rules.words]\n"docs/rules/api.md" = ["Route::"]\n')
        rl = rulemap.load(self.repo)
        self.assertIn(".workboy.toml [rules] + docs/rules/index.md", rl["source"])
        self.assertTrue(any("unknown key 'later'" in w for w in rl["warnings"]))
        got = names(rulemap.rules_for(self.repo, paths=["pw/a.ts"], rule_list=rl))
        self.assertEqual(got, ["general", "e2e", "extra"])

    def test_table_alone_and_checks(self):
        write(os.path.join(self.repo, "src/a.py"), "x\n")
        write(os.path.join(self.repo, "RULES/py.md"), "x\n")
        write(os.path.join(self.repo, ".workboy.toml"),
              '[rules]\n[rules.paths]\n"RULES/py.md" = ["src/**/*.py", "nowhere/**"]\n"RULES/gone.md" = ["src/"]\n')
        rl = rulemap.load(self.repo)
        self.assertEqual(rl["source"], ".workboy.toml [rules]")
        self.assertEqual(names(rulemap.rules_for(self.repo, paths=["src/a.py"], rule_list=rl)), ["py", "gone"])
        warns = rulemap.check(self.repo, rl, files=["src/a.py"])
        self.assertTrue(any("`nowhere/**` matches no file" in w for w in warns), warns)
        self.assertTrue(any("RULES/gone.md: the rule file does not exist" in w for w in warns), warns)

    def test_a_table_with_no_rules_is_no_list(self):
        write(os.path.join(self.repo, "docs/rules/index.md"), fixture("pms-index-load-when-only.md"))
        for body in ('[rules]\n', '[rules]\nlater = 1\n', '[rules]\nindex = "docs/rules/index.md"\n'):
            write(os.path.join(self.repo, ".workboy.toml"), body)
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertIsNone(rulemap.load(self.repo), body)
            self.assertIn("gives no rule files", err.getvalue())
            self.assertIn("the old rule matching is used", err.getvalue())
        files = [{"path": "database/migrations/2026_add.php", "status": "A"}]
        with contextlib.redirect_stderr(io.StringIO()):
            info = review.pick_rule_files(self.repo, files, ReviewSetup.conf)
        self.assertNotIn("reasons", info)                 # the old "Load when" keyword matching ran
        self.assertIn("docs/rules/schema-migrations.md", files[0]["rule_files"])

    def test_bad_types_are_errors(self):
        for body in ('[rules]\npaths = "x"\n', '[rules]\nalways = "x"\n', '[rules]\nindex = "../x.md"\n', 'rules = 3\n'):
            write(os.path.join(self.repo, ".workboy.toml"), body)
            with self.assertRaises(repoconfig.ConfigError, msg=body):
                repoconfig.load(self.repo)
        self.assertIsNone(rulemap.load(self.repo))   # a broken config is no list


class ReviewSetup(Repo):
    conf = {"kinds": review.DEFAULT_KINDS, "rule_keywords": review.DEFAULT_RULE_KEYWORDS,
            "rules_index": "docs/rules/index.md"}

    def test_pick_rule_files_uses_the_list(self):
        files = [{"path": "database/migrations/2026_add.php", "status": "A"}, {"path": "tests/e2e/a.spec.js", "status": "M"},
                 {"path": "app/Old.php", "status": "D"}]
        info = review.pick_rule_files(self.repo, files, self.conf)
        self.assertEqual(info["source"], "rule list")
        self.assertEqual(info["index"], "docs/rules/index.md")
        self.assertEqual([os.path.basename(x) for x in files[0]["rule_files"]], ["general.md", "schema-migrations.md"])
        self.assertEqual([os.path.basename(x) for x in files[1]["rule_files"]], ["general.md", "e2e.md"])
        self.assertEqual(files[2]["rule_files"], [])
        self.assertEqual(files[0]["kinds"], ["migration"])
        self.assertEqual(info["reasons"]["docs/rules/schema-migrations.md"],
                         ["`database/migrations/2026_add.php` matches `database/migrations/**`"])
        self.assertIsNone(info["warning"])
        setup = {"key": "rl-1", "feature_branch": "f", "status": "ready", "changed_files": files, "rules": info}
        os.makedirs(review.review_dir("rl-1"), exist_ok=True)
        review.write_setup_md(setup)
        with open(os.path.join(review.review_dir("rl-1"), "SETUP.md")) as f:
            md = f.read()
        self.assertIn("- `docs/rules/schema-migrations.md`: `database/migrations/2026_add.php` matches", md)

    def test_without_a_list_the_old_keyword_matching_runs(self):
        write(os.path.join(self.repo, "docs/rules/index.md"), fixture("pms-index-load-when-only.md"))
        files = [{"path": "database/migrations/2026_add.php", "status": "A"}]
        info = review.pick_rule_files(self.repo, files, self.conf)
        self.assertNotIn("reasons", info)
        self.assertIn("docs/rules/schema-migrations.md", files[0]["rule_files"])


class TicketBrief(Repo):
    def test_work_paths(self):
        write(os.path.join(self.repo, "app/Models/A.php"), "x")
        t = workqueue.Ticket(os.path.join(self.repo, "t/01-x.md"),
                             "---\nstatus: open\nmay-edit: [composer.lock]\n---\n# X\n\nChange `app/Models/` and "
                             "`app/Models/A.php`, see `docs/nope.md` and `not a path`.\n")
        self.assertEqual(workqueue.work_paths(self.repo, t), ["app/Models/", "app/Models/A.php", "composer.lock"])
        t = workqueue.Ticket("t/02.md", "---\ntouches: [database/migrations/, app/Models/]\nmay-edit: [x.lock]\n---\n"
                             "# Y\n`app/Models/A.php`\n")
        self.assertEqual(workqueue.work_paths(self.repo, t), ["database/migrations/", "app/Models/", "x.lock"])

    def test_brief_names_matched_rules(self):
        git("init", "-q", "-b", "main", cwd=self.repo)
        git("-c", "user.email=t@x", "-c", "user.name=t", "add", "-A", cwd=self.repo)
        git("-c", "user.email=t@x", "-c", "user.name=t", "commit", "-q", "-m", "init", cwd=self.repo)
        common = os.path.join(self.repo, ".git")
        st = {"base_head": git("rev-parse", "HEAD", cwd=self.repo), "slug": "r", "common": common,
              "scope": ["database/migrations/", "app/Models/"]}
        os.makedirs(engine.rdir(common, "r"), exist_ok=True)
        matches = engine.rule_matches(st, self.repo)
        self.assertEqual(names(matches), ["general", "php-layers", "models-queries", "schema-migrations", "tenancy-sync",
                                          "exemplars"])
        ctx = engine.rules_context(st, types.SimpleNamespace(), self.repo, matches)
        self.assertEqual(len(ctx), 6)
        text = claude_adapter.rules_block(matches)
        self.assertIn("## Rule files: read these before editing", text)
        self.assertIn("- `docs/rules/schema-migrations.md`: `database/migrations/` holds files matching", text)
        spec = {"run_dir": self.repo, "report_path": "/r.md", "role": "worker", "rule_list": matches}
        self.assertIn("read these before editing", claude_adapter.build_prompt(spec, self.repo, "do it"))
        self.assertNotIn("read these before editing", claude_adapter.build_prompt(dict(spec, rule_list=[]), self.repo, "x"))

    def test_no_list_keeps_the_profile_hook(self):
        write(os.path.join(self.repo, "docs/rules/index.md"), fixture("pms-index-load-when-only.md"))
        git("init", "-q", "-b", "main", cwd=self.repo)
        git("-c", "user.email=t@x", "-c", "user.name=t", "add", "-A", cwd=self.repo)
        git("-c", "user.email=t@x", "-c", "user.name=t", "commit", "-q", "-m", "init", cwd=self.repo)
        common = os.path.join(self.repo, ".git")
        st = {"base_head": git("rev-parse", "HEAD", cwd=self.repo), "slug": "r", "common": common, "scope": ["app/"]}
        os.makedirs(engine.rdir(common, "r"), exist_ok=True)
        self.assertIsNone(engine.rule_matches(st, self.repo))
        got = engine.rules_context(st, types.SimpleNamespace(rule_files=lambda c, a: ["docs/rules/general.md"]), self.repo)
        self.assertEqual([os.path.basename(g) for g in got], ["general.md"])


if __name__ == "__main__":
    unittest.main()

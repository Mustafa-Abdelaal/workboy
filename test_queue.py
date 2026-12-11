"""workboy queue: ticket parsing, the frontier, slugs, stop conditions, env and category threading. Scratch repos, fake adapter."""

import contextlib
import io
import os
import shutil
import sys
import textwrap
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import claude_adapter  # noqa: E402
import engine  # noqa: E402
import workboy  # noqa: E402
import workqueue as wq  # noqa: E402
from test_engine import EngineCase, git, read  # noqa: E402


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def ticket_text(status="open", mode="afk", category="pattern-feature", assignee="", blocked="[]", extra="", title="A ticket"):
    return (f"---\nlabel: wayfinder:task\nstatus: {status}\nmode: {mode}\ncategory: {category}\nassignee: {assignee}\n"
            f"blocked-by: {blocked}\n{extra}---\n# {title}\n\nBody.\n")


class Frontmatter(unittest.TestCase):
    def test_inline_lists_quotes_and_comments(self):
        fmt = wq.parse_frontmatter("---\nstatus: open  # still\nblocked-by: [a, \"b\", 'c']\nmay-edit: [scripts/, Cargo.lock]\n---\nbody")
        self.assertEqual(fmt["status"], "open")
        self.assertEqual(fmt["blocked-by"], ["a", "b", "c"])
        self.assertEqual(fmt["may-edit"], ["scripts/", "Cargo.lock"])

    def test_empty_list_and_empty_value(self):
        fmt = wq.parse_frontmatter("---\nassignee:\nblocked-by: []\nmay-edit:\n---\n")
        self.assertEqual((fmt["assignee"], fmt["blocked-by"], fmt["may-edit"]), ("", [], []))

    def test_block_list(self):
        fmt = wq.parse_frontmatter("---\nblocked-by:\n  - 01-a\n  - 02-b.md\n---\n")
        self.assertEqual(wq.Ticket("/x/t.md", "---\nblocked-by:\n  - 01-a\n  - 02-b.md\n---\n").blocked_by, ["01-a", "02-b"])
        self.assertEqual(fmt["blocked-by"], ["01-a", "02-b.md"])

    def test_no_frontmatter_and_crlf(self):
        self.assertEqual(wq.parse_frontmatter("# just text\n"), {})
        self.assertEqual(wq.parse_frontmatter("---\r\nstatus: closed\r\n---\r\n")["status"], "closed")

    def test_missing_keys_get_safe_defaults(self):
        t = wq.Ticket("/x/05-thing.md", "---\nlabel: x\n---\n# Thing\n")
        self.assertEqual((t.status, t.mode, t.assignee, t.blocked_by, t.may_edit, t.slug, t.title),
                         ("open", "hitl", "", [], [], "05-thing", "Thing"))   # unknown mode = never unattended


class TicketBody(unittest.TestCase):
    def test_rules_inside_the_body_are_kept(self):
        text = "---\nstatus: open\n---\n# Real title\n\nFirst part `a/b.py`.\n\n---\n\n# a\nSecond part.\n"
        t = wq.Ticket("/x/01-t.md", text)
        self.assertEqual(t.title, "Real title")
        self.assertIn("First part", t.body)
        self.assertIn("Second part", t.body)
        self.assertEqual(wq.split_frontmatter("# no header\n---\nx")[1], "# no header\n---\nx")

    def test_close_ticket_file(self):
        d = os.path.realpath(__import__("tempfile").mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        p = os.path.join(d, "t.md")
        write(p, "---\nstatus: open\nmode: afk\n---\n# T\n\n---\nstatus: open in the body stays\n")
        self.assertTrue(wq.close_ticket_file(p))
        self.assertEqual(read(p), "---\nstatus: closed\nmode: afk\n---\n# T\n\n---\nstatus: open in the body stays\n")
        self.assertFalse(wq.close_ticket_file(p))
        write(p, "---\nmode: afk\n---\n# T\n")
        self.assertTrue(wq.close_ticket_file(p))
        self.assertEqual(wq.Ticket(p, read(p)).status, "closed")
        self.assertTrue(wq.map_outside_repo("/a/repo", "/a/other/map"))
        self.assertFalse(wq.map_outside_repo("/a/repo", "/a/repo/docs/map"))


class Tickets(unittest.TestCase):
    def setUp(self):
        self.d = os.path.join(os.path.realpath(__import__("tempfile").mkdtemp()), "map")
        self.addCleanup(shutil.rmtree, os.path.dirname(self.d), True)

    def add(self, name, **kw):
        write(os.path.join(self.d, "tickets", name + ".md"), ticket_text(**kw))

    def front(self):
        return [t.slug for t in wq.frontier(wq.load_tickets(self.d))]

    def test_frontier_rules_and_order(self):
        self.add("01-a", status="closed")
        self.add("02-b", blocked="[01-a]")
        self.add("03-c", blocked="[02-b]")                 # blocker still open
        self.add("04-hitl", mode="hitl")
        self.add("05-claimed", assignee="someone")
        self.add("06-d")
        self.add("00-first", blocked="[01-a]")
        self.assertEqual(self.front(), ["00-first", "02-b", "06-d"])

    def test_missing_blocker_is_an_error_listing_it(self):
        self.add("02-b", blocked="[01-a, 09-ghost]")
        with self.assertRaises(wq.QueueError) as cm:
            self.front()
        self.assertIn("01-a", str(cm.exception))
        self.assertIn("09-ghost", str(cm.exception))

    def test_closed_ticket_with_dead_blocker_is_ignored(self):
        self.add("02-b", status="closed", blocked="[ghost]")
        self.assertEqual(self.front(), [])

    def test_hitl_ready_and_counts(self):
        self.add("01-a")
        self.add("02-owner", mode="hitl")
        self.add("03-owner-blocked", mode="hitl", blocked="[01-a]")
        self.add("04-done", status="closed")
        ts = wq.load_tickets(self.d)
        self.assertEqual([t.slug for t in wq.hitl_ready(ts)], ["02-owner"])
        self.assertEqual(wq.counts(ts), {"open": 3, "closed": 1, "pushed": 0, "afk": 2, "hitl": 2})


class Slugs(EngineCase):
    def test_derivation(self):
        self.assertEqual(wq.derive_slug("15-sync"), "15-sync")
        self.assertEqual(wq.derive_slug("T15_Sync Engine!"), "t15-sync-engine")
        long = wq.derive_slug("21-engine-api-with-a-very-long-name")
        self.assertLessEqual(len(long), 24)
        self.assertRegex(long, workboy.SLUG_RE)
        self.assertRegex(wq.derive_slug("..."), workboy.SLUG_RE)

    def test_suffix_when_a_run_with_that_slug_exists(self):
        self.assertEqual(wq.pick_run_slug(self.common, "15-sync"), "15-sync")
        write(engine.state_path(self.common, "15-sync"), "{}")
        self.assertEqual(wq.pick_run_slug(self.common, "15-sync"), "15-sync-2")
        write(engine.state_path(self.common, "15-sync-2"), "{}")
        self.assertEqual(wq.pick_run_slug(self.common, "15-sync"), "15-sync-3")

    def test_suffix_keeps_the_slug_valid_at_max_length(self):
        base = wq.derive_slug("x" * 40)
        write(engine.state_path(self.common, base), "{}")
        s = wq.pick_run_slug(self.common, "x" * 40)
        self.assertRegex(s, workboy.SLUG_RE)
        self.assertNotEqual(s, base)

    def test_not_ending_in_test(self):
        self.assertFalse(wq.pick_run_slug(self.common, "01-run-test").endswith("-test"))

    def test_env_and_vars(self):
        t = wq.Ticket("/r/map/tickets/02-x.md", ticket_text(extra="may-edit: [scripts/, Cargo.lock]\n"))
        self.assertEqual(wq.run_env(t), {"WORKBOY_RUN": "1", "WORKBOY_MAY_EDIT": "scripts/:Cargo.lock"})
        t2 = wq.Ticket("/r/map/tickets/02-x.md", ticket_text())
        self.assertEqual(wq.run_env(t2)["WORKBOY_MAY_EDIT"], "")
        self.assertEqual(wq.run_vars("/r", "/r/map", t2),
                         {"ticket": "map/tickets/02-x.md", "ticket_slug": "02-x", "map": "map", "category": "pattern-feature"})


class QueueBase(EngineCase):
    """Real runs: a fake worker, a shell stage that closes the ticket, publish mode land onto local main."""

    def setUp(self):
        super().setUp()
        self.parked = os.path.join(self.tmp, "parked")
        os.environ["WORKBOY_PARKED_DIR"] = self.parked
        os.environ["WORKBOY_STATE_DIR"] = os.path.join(self.tmp, "state")
        os.environ["WORKBOY_QUEUE_POLL"] = "0.05"
        self.map = "map"
        write(os.path.join(self.repo, ".workboy.toml"), 'profile = "scripts"\npipeline = "p.toml"\nland_push = false\n')
        self.pipe = self.pipeline('''
            [[stage]]
            id = "a"
            kind = "agent"
            adapter = "fake"
            category = "{category}"
            escalate = "opus"
            prompt = "prompts/implement.md"
            budget_usd = 50

            [[stage]]
            id = "close"
            kind = "shell"
            cmd = "sed -i 's/^status: open/status: closed/' {ticket}"

            [[stage]]
            id = "pub"
            kind = "publish"
            mode = "land"
        ''', cleanup=True)
        shutil.copy(self.pipe, os.path.join(self.repo, "p.toml"))
        self.script({"a": [{"dump_env": "{run}/env.txt", "dump_category": "{run}/cat.txt", "cost": 2.0}]})

    def tearDown(self):
        d = os.path.dirname(engine.state_path(self.common, "x"))
        for slug in os.listdir(d) if os.path.isdir(d) else []:
            self.slugs.append(slug)
        super().tearDown()

    def tickets(self, **named):
        for name, kw in named.items():
            write(os.path.join(self.repo, self.map, "tickets", name.replace("_", "-") + ".md"), ticket_text(**kw))
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", "tickets", cwd=self.repo)

    def run_queue(self, **kw):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = wq.run_queue(self.repo, self.map, say=lambda m: print(m), **kw)
        return rc, out.getvalue()

    def status_of(self, name):
        return wq.load_tickets(os.path.join(self.repo, self.map))[name].status


class QueueRuns(QueueBase):
    def test_runs_the_chain_in_order_and_stops_when_nothing_is_left(self):
        self.tickets(t01_a=dict(extra="may-edit: [scripts/, Cargo.lock]\n", category="test-write"),
                     t02_b=dict(blocked="[t01-a]"), t03_owner=dict(mode="hitl", blocked="[t02-b]", title="Owner picks"))
        rc, out = self.run_queue()
        self.assertEqual(rc, 0, out)
        self.assertEqual((self.status_of("t01-a"), self.status_of("t02-b")), ("closed", "closed"))
        self.assertIn("Owner picks", out)                                  # the hitl ticket waiting for the owner
        self.assertEqual(git("log", "--format=%s", cwd=self.repo).split("\n")[:2], ["chore(t02-b): land run t02-b", "chore(t01-a): land run t01-a"])
        rd = os.path.join(engine.rdir(self.common, "t01-a"))
        env = read(os.path.join(rd, "env.txt"))                            # a fake worker sees both variables
        self.assertIn("WORKBOY_RUN=1\n", env)
        self.assertIn("WORKBOY_MAY_EDIT=scripts/:Cargo.lock\n", env)
        self.assertIn("WORKBOY_MAY_EDIT=\n", read(os.path.join(engine.rdir(self.common, "t02-b"), "env.txt")))
        self.assertEqual(read(os.path.join(rd, "cat.txt")), "test-write")  # {category} expanded for the worker
        self.assertEqual(read(os.path.join(engine.rdir(self.common, "t02-b"), "cat.txt")), "pattern-feature")

    def test_shell_stage_sees_the_env_too(self):
        p = self.pipeline('''
            [[stage]]
            id = "sh"
            kind = "shell"
            cmd = "echo $WORKBOY_RUN:$WORKBOY_MAY_EDIT > {run}/shell-env.txt; sed -i 's/^status: open/status: closed/' {ticket}"
            [[stage]]
            id = "pub"
            kind = "publish"
            mode = "land"
        ''', cleanup=True)
        shutil.copy(p, os.path.join(self.repo, "p.toml"))
        self.tickets(t01_a=dict(extra="may-edit: [a/, b]\n"))
        rc, out = self.run_queue()
        self.assertEqual(rc, 0, out)
        self.assertEqual(read(os.path.join(engine.rdir(self.common, "t01-a"), "shell-env.txt")).strip(), "1:a/:b")

    def test_max_stops_after_n_runs(self):
        self.tickets(t01_a={}, t02_b={})
        rc, out = self.run_queue(max_runs=1)
        self.assertEqual(rc, 0)
        self.assertEqual((self.status_of("t01-a"), self.status_of("t02-b")), ("closed", "open"))
        self.assertIn("--max 1", out)

    def test_budget_cap_stops_the_queue(self):
        self.tickets(t01_a={}, t02_b={})
        rc, out = self.run_queue(budget_usd=1.0)    # each run costs 2.0
        self.assertEqual(rc, 0)
        self.assertEqual(self.status_of("t02-b"), "open")
        self.assertIn("budget", out)

    def test_parked_run_stops_and_writes_the_note(self):
        self.script({"a": [{"status": "BLOCKED", "body": "cannot go on"}]})
        self.tickets(t01_a={}, t02_b={})
        rc, out = self.run_queue()
        self.assertEqual(rc, 1, out)
        self.assertEqual(self.status_of("t02-b"), "open")
        note = read(os.path.join(self.parked, "repo-t01-a.md"))
        self.assertIn("t01-a", note)
        self.assertIn("stage 'a'", note)
        self.assertIn("workboy run resume t01-a --repo", note)
        self.assertIn("artifacts/reports/a-1.md", note)

    def test_done_but_ticket_not_closed_is_an_error(self):
        p = self.pipeline('''
            [[stage]]
            id = "touch"
            kind = "shell"
            cmd = "echo x >> notes.txt"
            [[stage]]
            id = "pub"
            kind = "publish"
            mode = "land"
        ''', cleanup=True)
        shutil.copy(p, os.path.join(self.repo, "p.toml"))
        self.tickets(t01_a={})
        rc, out = self.run_queue()
        self.assertEqual(rc, 1)
        self.assertIn("not closed", out)

    def test_map_outside_the_repo_is_closed_by_the_queue(self):
        p = self.pipeline('''
            [[stage]]
            id = "touch"
            kind = "shell"
            cmd = "echo x >> notes.txt"
            [[stage]]
            id = "pub"
            kind = "publish"
            mode = "land"
        ''', cleanup=True)
        shutil.copy(p, os.path.join(self.repo, "p.toml"))
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", "pipe", cwd=self.repo)
        outside = os.path.realpath(__import__("tempfile").mkdtemp(prefix="workboy-outside-map-"))
        self.addCleanup(shutil.rmtree, outside, True)
        write(os.path.join(outside, "tickets", "t01-a.md"), ticket_text())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = wq.run_queue(self.repo, outside, say=lambda m: print(m))
        self.assertEqual(rc, 0, out.getvalue())
        self.assertEqual(wq.load_tickets(outside)["t01-a"].status, "closed")
        self.assertIn("the queue set `status: closed`", out.getvalue())
        self.assertIn("the queue set `status: closed`", read(os.path.join(engine.rdir(self.common, "t01-a"), "events.log")))
        self.assertNotIn("branch:", read(os.path.join(outside, "tickets", "t01-a.md")))   # a landing run never writes pushed

    def test_closed_run_slug_gets_a_suffix(self):
        self.tickets(t01_a={})
        self.run_queue()
        write(os.path.join(self.repo, self.map, "tickets", "t01-a.md"), ticket_text())   # reopened by the owner
        git("commit", "-qam", "reopen", cwd=self.repo)
        rc, out = self.run_queue()
        self.assertEqual(rc, 0, out)
        self.assertIn("t01-a-2", out)

    def test_only_one_queue_per_repo(self):
        self.tickets(t01_a={})
        fd = wq.take_lock(self.repo)
        self.addCleanup(os.close, fd)
        with self.assertRaises(wq.QueueError):
            self.run_queue()

    def test_missing_blocker_stops_with_an_error(self):
        self.tickets(t01_a=dict(blocked="[ghost]"))
        with self.assertRaises(wq.QueueError) as cm:
            self.run_queue()
        self.assertIn("ghost", str(cm.exception))

    def test_dry_run_starts_nothing_and_lists_in_order(self):
        self.tickets(t01_a={}, t02_b=dict(blocked="[t01-a]"), t03_c=dict(blocked="[t09-x]"), t09_x=dict(mode="hitl"))
        rc, out = self.run_queue(dry=True)
        self.assertEqual(rc, 0)
        self.assertLess(out.index("t01-a"), out.index("t02-b"))
        self.assertNotIn("t03-c  (", out)
        self.assertFalse(os.path.isdir(engine.rdir(self.common, "t01-a")))
        self.assertEqual(self.status_of("t01-a"), "open")

    def test_push_mode_refuses_a_dirty_or_wrong_branch_checkout(self):
        write(os.path.join(self.repo, ".workboy.toml"), 'profile = "scripts"\npipeline = "p.toml"\n')
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", "p", cwd=self.repo)
        git("push", "-q", "-u", "origin", "main", cwd=self.repo)
        self.tickets(t01_a={})
        git("push", "-q", "origin", "main", cwd=self.repo)
        write(os.path.join(self.repo, "dirty.txt"), "x")
        git("add", "dirty.txt", cwd=self.repo)
        with self.assertRaises(wq.QueueError) as cm:
            self.run_queue()
        self.assertIn("uncommitted", str(cm.exception))
        git("reset", "-q", "dirty.txt", cwd=self.repo)
        os.remove(os.path.join(self.repo, "dirty.txt"))
        git("switch", "-q", "-c", "other", cwd=self.repo)
        with self.assertRaises(wq.QueueError) as cm:
            self.run_queue()
        self.assertIn("not main", str(cm.exception))
        git("switch", "-q", "main", cwd=self.repo)
        write(os.path.join(self.repo, "local.txt"), "x")
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", "unpushed", cwd=self.repo)
        with self.assertRaises(wq.QueueError) as cm:
            self.run_queue()
        self.assertIn("not on origin/main", str(cm.exception))


class QueuePushed(QueueBase):
    """A run whose publish only pushes a branch: the ticket becomes `pushed`, and the tickets it blocks wait until that
    branch is in origin/main."""

    def setUp(self):
        super().setUp()
        p = self.pipeline('''
            [[stage]]
            id = "touch"
            kind = "shell"
            cmd = "echo x >> notes.txt"
            [[stage]]
            id = "pub"
            kind = "publish"
        ''', cleanup=True)
        shutil.copy(p, os.path.join(self.repo, "p.toml"))
        git("add", "-A", cwd=self.repo)
        git("commit", "-q", "-m", "pipe", cwd=self.repo)
        git("push", "-q", "-u", "origin", "main", cwd=self.repo)
        self.outside = os.path.realpath(__import__("tempfile").mkdtemp(prefix="workboy-outside-map-"))
        self.addCleanup(shutil.rmtree, self.outside, True)
        write(os.path.join(self.outside, "tickets", "t01-a.md"), ticket_text())
        write(os.path.join(self.outside, "tickets", "t02-b.md"), ticket_text(blocked="[t01-a]"))

    def go(self, **kw):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = wq.run_queue(self.repo, self.outside, say=lambda m: print(m), **kw)
        return rc, out.getvalue()

    def ticket(self, slug):
        return wq.load_tickets(self.outside)[slug]

    def test_pushed_blocker_not_merged_makes_the_dependent_wait_and_never_reruns(self):
        rc, out = self.go()
        self.assertEqual(rc, 0, out)
        t = self.ticket("t01-a")
        self.assertEqual(t.status, "pushed")
        self.assertTrue(t.branch)
        self.assertIn(t.branch, git("ls-remote", "--heads", "origin", cwd=self.repo))
        self.assertIn("waiting for merge", out)
        self.assertEqual(self.ticket("t02-b").status, "open")
        self.assertFalse(os.path.isdir(engine.rdir(self.common, "t02-b")))
        rc, out = self.go()                                              # again: nothing starts, t01-a is not re-run
        self.assertEqual(rc, 0, out)
        self.assertFalse(os.path.isdir(engine.rdir(self.common, "t01-a-2")))
        self.assertFalse(os.path.isdir(engine.rdir(self.common, "t02-b")))
        rc, sout, err = self.workboy("queue", "status", "--repo", self.repo, "--map", self.outside)
        self.assertEqual(rc, 0, err)
        self.assertIn(f"pushed: t01-a  branch {t.branch}  waiting for merge", sout)
        self.assertIn("1 open, 0 closed, 1 pushed", sout)

    def test_merged_blocker_lets_the_dependent_start_and_is_closed(self):
        self.go(max_runs=1)
        branch = self.ticket("t01-a").branch
        git("merge", "-q", "--no-ff", "-m", "PR merged", branch, cwd=self.repo)
        git("push", "-q", "origin", "main", cwd=self.repo)
        rc, out = self.go()
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.ticket("t01-a").status, "closed")
        self.assertIn("is merged into origin/main", out)
        self.assertTrue(os.path.isdir(engine.rdir(self.common, "t02-b")))
        self.assertEqual(self.ticket("t02-b").status, "pushed")

    def test_fetch_failure_keeps_the_dependent_waiting(self):
        self.go(max_runs=1)
        branch = self.ticket("t01-a").branch
        git("merge", "-q", "--no-ff", "-m", "PR merged", branch, cwd=self.repo)
        git("push", "-q", "origin", "main", cwd=self.repo)
        git("remote", "set-url", "origin", os.path.join(self.tmp, "no-such-remote"), cwd=self.repo)
        rc, out = self.go()
        self.assertEqual(rc, 0, out)
        self.assertIn("git fetch origin failed", out)
        self.assertEqual(out.count("git fetch origin failed"), 1)
        self.assertEqual(self.ticket("t01-a").status, "pushed")
        self.assertFalse(os.path.isdir(engine.rdir(self.common, "t02-b")))

    def test_push_ticket_file_and_parser(self):
        p = os.path.join(self.outside, "tickets", "t01-a.md")
        self.assertTrue(wq.push_ticket_file(p, "run/t01-a"))
        self.assertFalse(wq.push_ticket_file(p, "run/t01-a"))
        t = self.ticket("t01-a")
        self.assertEqual((t.status, t.branch, t.is_open), ("pushed", "run/t01-a", False))
        self.assertEqual([x.slug for x in wq.frontier(wq.load_tickets(self.outside))], [])
        self.assertEqual([x.slug for x in wq.frontier(wq.load_tickets(self.outside), {"t01-a"})], ["t02-b"])


class QueueCli(QueueBase):
    def test_status_output(self):
        self.tickets(t01_a={}, t02_b=dict(blocked="[t01-a]"), t03_o=dict(mode="hitl", title="Owner thing"))
        rc, out, err = self.workboy("queue", "status", "--repo", self.repo, "--map", self.map)
        self.assertEqual(rc, 0, err)
        self.assertIn("3 open, 0 closed, 0 pushed; 2 afk, 1 hitl", out)
        self.assertIn("1. t01-a", out)
        self.assertNotIn("t02-b", out)
        self.assertIn("t03-o  Owner thing", out)

    def test_status_reports_missing_blocker(self):
        self.tickets(t01_a=dict(blocked="[ghost]"))
        rc, out, err = self.workboy("queue", "status", "--repo", self.repo, "--map", self.map)
        self.assertEqual(rc, 1)
        self.assertIn("ghost", out)

    def test_run_dry_run_through_the_cli(self):
        self.tickets(t01_a={})
        rc, out, err = self.workboy("queue", "run", "--repo", self.repo, "--map", self.map, "--dry-run")
        self.assertEqual(rc, 0, err)
        self.assertIn("[dry-run] 1. t01-a", out)

    def test_detach_prints_the_log_path(self):
        self.tickets(t01_a={})
        rc, out, err = self.workboy("queue", "run", "--repo", self.repo, "--map", self.map, "--dry-run", "--max", "0")
        self.assertEqual(rc, 0, err)
        rc, out, err = self.workboy("queue", "run", "--repo", self.repo, "--map", self.map, "--max", "1", "--detach")
        self.assertEqual(rc, 0, err)
        self.assertIn("log:", out)
        log = out.split("log:")[1].strip()
        import time
        end = time.time() + 30
        while time.time() < end and self.status_of("t01-a") != "closed":
            time.sleep(0.2)
        self.assertEqual(self.status_of("t01-a"), "closed", read(log) if os.path.exists(log) else "no log")


class CategoryVar(EngineCase):
    def test_category_placeholder_and_escalate_load(self):
        p = self.pipeline('''
            [[stage]]
            id = "a"
            kind = "agent"
            adapter = "claude"
            category = "{category}"
            escalate = "opus"
            prompt = "prompts/implement.md"
        ''')
        pipe = engine.load_pipeline(p)
        self.assertEqual(pipe["stages"][0]["category"], "{category}")
        self.assertEqual(pipe["stages"][0]["escalate"], "opus")
        self.assertIsNone(claude_adapter.model_problem({"category": "{category}", "escalate": "opus"}))
        self.assertIn("not one of", claude_adapter.model_problem({"category": "{category}", "escalate": "gpt"}))
        self.assertIn("unknown category", claude_adapter.model_problem({"category": "nope"}))

    def test_start_rejects_a_value_that_is_not_a_category(self):
        p = self.pipeline(self.agent("a", 'category = "{category}"').replace('category = "implement"\n', ""))
        rc, out, err = self.workboy("run", "start", "c1", "--pipeline", p, "--spec", self.spec, "--profile", "scratch",
                                    "--repo", self.repo, "--var", "category=bogus")
        self.assertEqual(rc, 1)
        self.assertIn("bogus", err)

    def test_env_flag_reaches_the_worker(self):
        p = self.pipeline(self.agent("a"))
        self.script({"a": [{"dump_env": "{run}/env.txt"}]})
        self.slugs.append("e1")
        rc, out, err = self.workboy("run", "start", "e1", "--pipeline", p, "--spec", self.spec, "--profile", "scratch",
                                    "--repo", self.repo, "--env", "WORKBOY_RUN=1", "--env", "WORKBOY_MAY_EDIT=a:b")
        self.assertEqual(rc, 0, err)
        self.wait("e1", ("done",))
        self.assertIn("WORKBOY_MAY_EDIT=a:b", read(os.path.join(engine.rdir(self.common, "e1"), "env.txt")))

    def test_bad_env_flag(self):
        p = self.pipeline(self.agent("a"))
        rc, out, err = self.workboy("run", "start", "e2", "--pipeline", p, "--spec", self.spec, "--profile", "scratch",
                                    "--repo", self.repo, "--env", "no-equals")
        self.assertEqual(rc, 1)

    def test_prompts_resolve_next_to_the_pipeline_file(self):
        d = os.path.join(self.tmp, "mypipe")
        write(os.path.join(d, "prompts", "mine.md"), "Do it.\n")
        write(os.path.join(d, "pipeline.toml"), textwrap.dedent('''
            [[stage]]
            id = "a"
            kind = "agent"
            adapter = "fake"
            category = "pattern-feature"
            prompt = "prompts/mine.md"
        '''))
        pipe = engine.load_pipeline(os.path.join(d, "pipeline.toml"))
        self.assertEqual(pipe["stages"][0]["prompt"], os.path.realpath(os.path.join(d, "prompts", "mine.md")))
        # a prompt that only exists in the workboy folder still resolves
        write(os.path.join(d, "pipeline.toml"), read(os.path.join(d, "pipeline.toml")).replace("mine.md", "implement.md"))
        pipe = engine.load_pipeline(os.path.join(d, "pipeline.toml"))
        self.assertTrue(pipe["stages"][0]["prompt"].endswith("prompts/implement.md"))


if __name__ == "__main__":
    unittest.main()


class IsupplyMailPipeline(unittest.TestCase):
    ROOT = os.path.expanduser("~/Projects/isupply-mail")

    @unittest.skipUnless(os.path.isfile(os.path.join(ROOT, ".workboy", "pipeline.toml")), "isupply-mail not checked out")
    def test_repo_pipeline_and_config_load(self):
        import repoconfig
        pipe = engine.load_pipeline(os.path.join(self.ROOT, ".workboy", "pipeline.toml"), repo_dir=self.ROOT)
        ids = [s["id"] for s in pipe["stages"]]
        self.assertEqual(ids[0], "write-tests")
        self.assertEqual(ids[-1], "land")
        self.assertEqual(engine.category_problems(pipe, {"category": "pattern-feature"}), [])
        self.assertEqual(len(engine.category_problems(pipe, {"category": "nope"})), 1)
        cfg = repoconfig.load(self.ROOT)
        self.assertEqual(cfg["profile"], "scripts")
        self.assertEqual(cfg["pipeline"], os.path.join(self.ROOT, ".workboy", "pipeline.toml"))
        self.assertTrue(cfg["worker_hooks"])
        self.assertLess(ids.index("finalize"), ids.index("protected-paths"))
        self.assertEqual(ids.index("protected-paths") + 1, ids.index("land"))


class WorkerHooks(EngineCase):
    def test_default_is_false_and_validated(self):
        import repoconfig
        d = self.make_dir() if hasattr(self, "make_dir") else __import__("tempfile").mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        self.assertFalse(repoconfig.empty()["worker_hooks"])
        write(os.path.join(d, ".workboy.toml"), "profile = \"scripts\"\n")
        self.assertFalse(repoconfig.load(d)["worker_hooks"])
        write(os.path.join(d, ".workboy.toml"), "worker_hooks = true\n")
        self.assertTrue(repoconfig.load(d)["worker_hooks"])
        write(os.path.join(d, ".workboy.toml"), 'worker_hooks = "yes"\n')
        with self.assertRaises(repoconfig.ConfigError):
            repoconfig.load(d)

    def _settings(self, **spec):
        cmd = claude_adapter.build_cmd(spec, "sonnet", None, [], [], [], home="/h")
        return __import__("json").loads(cmd[cmd.index("--settings") + 1])

    def test_hooks_disabled_by_default(self):
        self.assertTrue(self._settings(slim_start=True)["disableAllHooks"])
        self.assertTrue(self._settings(slim_start=False)["disableAllHooks"])

    def test_worker_hooks_keeps_the_repos_hooks_on(self):
        s = self._settings(slim_start=True, worker_hooks=True)
        self.assertFalse(s["disableAllHooks"])
        self.assertIn("claudeMdExcludes", s)            # the other slim settings stay
        self.assertFalse(self._settings(slim_start=False, worker_hooks=True)["disableAllHooks"])


PP = os.path.join(os.path.expanduser("~/Projects/isupply-mail"), ".workboy", "bin", "protected-paths")
RULES = os.path.join(os.path.expanduser("~/Projects/isupply-mail"), ".claude", "hooks", "protected-paths.txt")


@unittest.skipUnless(os.path.isfile(PP) and os.path.isfile(RULES), "isupply-mail not checked out")


def G(d, *a):
    return git(*a, cwd=d)


class ProtectedPathsScript(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, True)
        G(self.d, "init", "-q", "-b", "main")
        G(self.d, "config", "user.email", "t@t")
        G(self.d, "config", "user.name", "t")
        write(os.path.join(self.d, ".claude/hooks/protected-paths.txt"), read(RULES))
        write(os.path.join(self.d, "docs/decisions/0001-a.md"), "# A\n\n- **Status:** Accepted\n- **Date:** 1\n")
        write(os.path.join(self.d, "docs/decisions/0002-b.md"), "# B\n\n- **Status:** Proposed\n")
        write(os.path.join(self.d, "fixtures/email/one.eml"), "x\r\n")
        write(os.path.join(self.d, "fixtures/email/manifest.json"), '{\n"one": 1\n}\n')
        write(os.path.join(self.d, "src.txt"), "a\n")
        G(self.d, "add", "-A")
        G(self.d, "commit", "-qm", "base")
        self.base = G(self.d, "rev-parse", "HEAD").strip()
        G(self.d, "checkout", "-qb", "work")

    def run_pp(self, files, may="", edit=None):
        for rel, text in files.items():
            write(os.path.join(self.d, rel), text)
        if edit:
            edit(self.d)
        G(self.d, "add", "-A")
        G(self.d, "commit", "-qm", "work")
        import subprocess
        env = dict(os.environ, WORKBOY_MAY_EDIT=may)
        r = subprocess.run([sys.executable, PP, self.base], cwd=self.d, env=env, capture_output=True, text=True)
        return r.returncode, r.stderr

    def test_plain_change_and_wayfinder_pass(self):
        rc, err = self.run_pp({"src.txt": "b\n", "docs/wayfinder/t/01.md": "x\n", "docs/decisions/0003-c.md": "- **Status:** Accepted\n"})
        self.assertEqual(rc, 0, err)

    def test_lockfile_denied_unless_may_edit(self):
        rc, err = self.run_pp({"app/pnpm-lock.yaml": "l\n"})
        self.assertEqual(rc, 1)
        self.assertIn("app/pnpm-lock.yaml", err)

    def test_lockfile_allowed_by_may_edit_prefix(self):
        rc, err = self.run_pp({"app/pnpm-lock.yaml": "l\n", "Cargo.lock": "l\n"}, may="app:Cargo.lock")
        self.assertEqual(rc, 0, err)

    def test_ask_glob_hooks_and_githooks_never_allowed(self):
        rc, err = self.run_pp({".claude/hooks/x.sh": "x\n", ".githooks/pre-commit": "x\n", ".claude/settings.json": "{}\n"},
                              may=".claude:.githooks:.claude/hooks")
        self.assertEqual(rc, 1)
        for p in (".claude/hooks/x.sh", ".githooks/pre-commit", ".claude/settings.json"):
            self.assertIn(p, err)

    def test_workflows_ask_glob_blocked(self):
        rc, err = self.run_pp({".github/workflows/ci.yml": "x\n"})
        self.assertEqual(rc, 1)
        self.assertIn(".github/workflows/ci.yml", err)

    def test_accepted_adr_changed_is_violation_even_with_may_edit(self):
        rc, err = self.run_pp({"docs/decisions/0001-a.md": "# A changed\n\n- **Status:** Accepted\n"}, may="docs")
        self.assertEqual(rc, 1)
        self.assertIn("0001-a.md", err)

    def test_accepted_adr_status_line_only_is_ok(self):
        rc, err = self.run_pp({"docs/decisions/0001-a.md": "# A\n\n- **Status:** Superseded by ADR-0003\n- **Date:** 1\n"})
        self.assertEqual(rc, 0, err)

    def test_proposed_adr_can_change(self):
        rc, err = self.run_pp({"docs/decisions/0002-b.md": "# B2\n\n- **Status:** Accepted\n"})
        self.assertEqual(rc, 0, err)

    def test_existing_fixture_blocked_new_fixture_ok(self):
        rc, err = self.run_pp({"fixtures/email/one.eml": "y\r\n"}, may="fixtures")
        self.assertEqual(rc, 1)
        self.assertIn("one.eml", err)

    def test_manifest_line_rewritten_is_flagged(self):
        rc, err = self.run_pp({"fixtures/email/two.eml": "z\r\n", "fixtures/email/manifest.json": '{\n"one": 1,\n"two": 2\n}\n'})
        self.assertEqual(rc, 1)   # appending after "one": 1 rewrites that line (adds a comma), so it is flagged
        self.assertIn("manifest.json", err)

    def test_manifest_pure_addition_ok(self):
        rc, err = self.run_pp({"fixtures/email/manifest.json": '{\n"one": 1\n,"two": 2\n}\n'})
        self.assertEqual(rc, 0, err)

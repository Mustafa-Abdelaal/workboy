"""workboy worktrees report|clean: facts from git, verdicts, the owner's hand edits, and a careful clean.

Every test builds its own git repos with a local bare remote in a temp folder (no network), stubs Docker and the
model, and points the repo list, the scanned folders and the data folder at that temp folder.
"""

import io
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
import worktrees  # noqa: E402
import workboy  # noqa: E402

# a default config built by mistake in a test must find nothing real either
os.environ["WORKBOY_REPOS_FILE"] = os.path.join(testenv.DATA_DIR, "no-repos.md")
os.environ["WORKBOY_PROJECTS_DIR"] = os.path.join(testenv.DATA_DIR, "no-projects")
os.environ["WORKBOY_WORKTREE_SCAN"] = ""


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True, check=True).stdout.strip()


def write(path, text="x\n"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


class FakeModel:
    """Stands in for ask_model: records each prompt and answers every id with a fixed why and changes."""

    def __init__(self):
        self.prompts = []

    def __call__(self, prompt, model=worktrees.MODEL, timeout=600):
        self.prompts.append(prompt)
        items = json.loads(prompt[len(worktrees.PROMPT):])
        ans = {k: {"why": f"made for {v['branch']}", "changes": "some edits"} for k, v in items.items()}
        return json.dumps(ans), 0.001, None

    def items(self, i=-1):
        return json.loads(self.prompts[i][len(worktrees.PROMPT):])


class WorktreesCase(unittest.TestCase):
    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="workboy-wt-"))
        self.projects = os.path.join(self.tmp, "Projects")
        self.data = os.path.join(self.tmp, "data")
        os.makedirs(self.projects)
        os.makedirs(self.data)
        self.remote = os.path.join(self.tmp, "remote.git")
        seed = os.path.join(self.tmp, "seed")
        os.makedirs(seed)
        git("init", "-q", "-b", "main", cwd=seed)
        self.ident(seed)
        write(os.path.join(seed, "README"), "hello\n")
        git("add", "-A", cwd=seed)
        git("commit", "-q", "-m", "init", cwd=seed)
        git("init", "-q", "--bare", "-b", "main", self.remote)
        git("push", "-q", self.remote, "main", cwd=seed)
        self.main = os.path.join(self.projects, "repo")
        git("clone", "-q", self.remote, self.main)
        self.ident(self.main)
        self.repos_file = os.path.join(self.tmp, "repos.local.md")
        write(self.repos_file, f"# Local repo paths\n\n- my-repo: {self.main}\n- other: not cloned\n")
        self.cfg = {"repos_file": self.repos_file, "projects_dir": self.projects, "scan_roots": [self.projects],
                    "data_dir": self.data}
        self.model = FakeModel()
        self.containers = []
        self.patches = [mock.patch.object(worktrees, "ask_model", self.model),
                        mock.patch.object(worktrees, "running_containers", lambda: list(self.containers))]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    # ---- helpers
    def ident(self, repo):
        git("config", "user.email", "t@example.com", cwd=repo)
        git("config", "user.name", "t", cwd=repo)

    def wt(self, name, branch, commit=False, push=False):
        path = os.path.join(self.projects, name)
        git("worktree", "add", "-q", "-b", branch, path, "main", cwd=self.main)
        if commit:
            write(os.path.join(path, f"{name}.txt"), "work\n")
            git("add", "-A", cwd=path)
            git("commit", "-q", "-m", f"work on {name}", cwd=path)
        if push:
            git("push", "-q", "origin", branch, cwd=path)
        return path

    def report(self, **kw):
        out = io.StringIO()
        kw.setdefault("out", out)
        return worktrees.report(self.cfg, **kw)

    def by_path(self, res):
        return {e["path"]: e for e in res["entries"]}

    def md(self):
        with open(os.path.join(self.data, "worktrees.md")) as f:
            return f.read()

    def set_md_verdict(self, path, new):
        text = self.md()
        lines = []
        for line in text.splitlines():
            if line.startswith(f"| `{path}` |"):
                cells = worktrees.split_row(line)
                cells[2] = new
                line = "| " + " | ".join(cells) + " |"
            lines.append(line)
        with open(os.path.join(self.data, "worktrees.md"), "w") as f:
            f.write("\n".join(lines) + "\n")

    def sidecar(self):
        with open(os.path.join(self.data, ".worktrees-state.json")) as f:
            return json.load(f)

    def clean(self, **kw):
        out = io.StringIO()
        kw.setdefault("out", out)
        rc = worktrees.clean(self.cfg, **kw)
        return rc, out.getvalue()


class Verdicts(WorktreesCase):
    def test_verdict_per_kind_of_worktree(self):
        merged = self.wt("merged", "feat/merged")
        pushed = self.wt("pushed", "feat/pushed", commit=True, push=True)
        unpushed = self.wt("unpushed", "feat/unpushed", commit=True)
        dirty = self.wt("dirty", "feat/dirty")
        write(os.path.join(dirty, "README"), "changed\n")
        leftover = self.wt("leftover", "feat/leftover")
        write(os.path.join(leftover, "notes.md"))
        vendored = self.wt("vendored", "feat/vendored")
        write(os.path.join(vendored, "vendor", "lib.php"))
        write(os.path.join(vendored, "graphify-out", "graph.json"))
        gone = self.wt("gone", "feat/gone")
        shutil.rmtree(gone)
        local_only = self.wt("localonly", "feat/local-only")   # at main's commit, but merged: delete

        e = self.by_path(self.report(use_model=False))
        self.assertEqual(e[merged]["verdict"], "delete")
        self.assertTrue(e[merged]["merged"])
        self.assertEqual(e[pushed]["verdict"], "delete")
        self.assertFalse(e[pushed]["merged"])
        self.assertEqual(e[pushed]["ahead"], 1)
        self.assertEqual(e[unpushed]["verdict"], "keep")
        self.assertIn("1 commit never pushed", e[unpushed]["short"])
        self.assertEqual(e[dirty]["verdict"], "keep")
        self.assertEqual(e[leftover]["verdict"], "check first")
        self.assertEqual(e[vendored]["verdict"], "delete")
        self.assertEqual(e[vendored]["files"], [])
        self.assertEqual(e[gone]["verdict"], "delete")
        self.assertTrue(e[gone]["prunable"])
        self.assertEqual(e[local_only]["verdict"], "delete")
        self.assertNotIn(self.main, e)
        md = self.md()
        self.assertIn(f"| `{merged}` | `feat/merged` | delete | Merged, nothing uncommitted |", md)
        self.assertIn("**5 to delete**, 1 to check first, 2 to keep", md)
        self.assertNotIn("Safe to delete", md)
        self.assertEqual(worktrees.parse_md(md)[unpushed], "keep")

    def test_active_run_parked_note_and_container(self):
        running = self.wt("pms-run-x", "feat/run-x", commit=True, push=True)
        done = self.wt("pms-run-y", "feat/run-y", commit=True, push=True)
        parked = self.wt("parkedwt", "feat/parked-thing", commit=True, push=True)
        boxed = self.wt("boxed", "feat/boxed")
        runs = os.path.join(self.main, ".git", "workboy", "runs")
        for slug, path, status in (("x", running, "running"), ("y", done, "done")):
            write(os.path.join(runs, slug, "run.json"), json.dumps({"slug": slug, "status": "running", "path": path,
                                                                     "profile": "scratch"}))
            write(os.path.join(runs, slug, "state.json"), json.dumps({"status": status}))
        write(os.path.join(self.data, "parked", "note.md"), "Resume in `feat/parked-thing` tomorrow.\n")
        self.containers = ["boxed-laravel.test-1", "unrelated"]
        e = self.by_path(self.report(use_model=False))
        self.assertEqual(e[running]["verdict"], "keep")
        self.assertIn("Workboy run still open", e[running]["short"])
        self.assertEqual(e[done]["verdict"], "delete")
        self.assertEqual(e[parked]["verdict"], "keep")
        self.assertEqual(e[parked]["parked"], ["note.md"])
        self.assertEqual(e[boxed]["verdict"], "check first")
        self.assertEqual(e[boxed]["containers"], ["boxed-laravel.test-1"])

    def test_stale_remote_is_check_first(self):
        merged = self.wt("merged", "feat/merged")
        git("remote", "set-url", "origin", os.path.join(self.tmp, "missing.git"), cwd=self.main)
        res = self.report(use_model=False)
        e = self.by_path(res)[merged]
        self.assertTrue(e["stale"])
        self.assertEqual(e["verdict"], "check first")
        self.assertIn("except my-repo", self.md())

    def test_stray_worktree_of_an_unlisted_repo_is_found(self):
        other = os.path.join(self.tmp, "elsewhere", "other")
        os.makedirs(other)
        git("init", "-q", "-b", "main", cwd=other)
        self.ident(other)
        write(os.path.join(other, "a"))
        git("add", "-A", cwd=other)
        git("commit", "-q", "-m", "a", cwd=other)
        stray = os.path.join(self.projects, "nested", "stray")
        git("worktree", "add", "-q", "-b", "s", stray, cwd=other)
        e = self.by_path(self.report(use_model=False))
        self.assertIn(stray, e)
        self.assertEqual(e[stray]["repo"], "other")
        self.assertIn("## other (not in the repo list)", self.md())

    def test_escaped_pipe_in_a_branch_survives_parsing(self):
        line = "| `/a/b` | `x\\|y` | delete (set by you) | Why |"
        self.assertEqual(worktrees.split_row(line), ["`/a/b`", "`x|y`", "delete (set by you)", "Why"])
        self.assertEqual(worktrees.parse_md(line), {"/a/b": "delete (set by you)"})
        self.assertEqual(worktrees.normalize("**Delete** (set by you)"), "delete")
        self.assertIsNone(worktrees.normalize("maybe"))


class Leftovers(unittest.TestCase):
    def test_what_counts_as_a_leftover(self):
        for line in ("?? notes.md", " M docker-compose.yml", "?? .agents/x/__pycache__/", "?? .env.local", "?? run.log"):
            self.assertTrue(worktrees.is_leftover(line), line)
        for line in (" M app/Foo.php", "?? app/New.php", " M README.md", "?? src/"):
            self.assertFalse(worktrees.is_leftover(line), line)


class Model(WorktreesCase):
    def test_one_batched_call_then_cached_until_the_worktree_changes(self):
        a = self.wt("a", "feat/a")
        b = self.wt("b", "feat/b")
        res = self.report()
        self.assertEqual(res["calls"], 1)
        self.assertEqual(len(self.model.items()), 2)
        self.assertEqual(self.by_path(res)[a]["why"], "made for feat/a")
        self.assertEqual(self.by_path(res)[a]["changes"], "none")
        self.assertEqual(self.report()["calls"], 0)
        write(os.path.join(b, "new.py"))
        res = self.report()
        self.assertEqual(res["calls"], 1)
        self.assertEqual([v["folder"] for v in self.model.items().values()], [b])
        self.assertEqual(self.by_path(res)[b]["changes"], "some edits")

    def test_no_model_writes_unknown(self):
        a = self.wt("a", "feat/a")
        res = self.report(use_model=False)
        self.assertEqual(res["calls"], 0)
        self.assertEqual(self.model.prompts, [])
        self.assertEqual(self.by_path(res)[a]["why"], "unknown")
        self.assertIn("Why it was probably created: unknown", self.md())


class OwnerOverrides(WorktreesCase):
    def test_owner_verdict_kept_then_dropped_when_the_worktree_changes(self):
        left = self.wt("left", "feat/left")
        write(os.path.join(left, "notes.md"))
        self.report(use_model=False)
        self.set_md_verdict(left, "delete")
        e = self.by_path(self.report(use_model=False))[left]
        self.assertEqual(e["verdict"], "delete")
        self.assertEqual(e["script_verdict"], "check first")
        self.assertIn(f"| `{left}` | `feat/left` | delete (set by you) |", self.md())
        # kept on a further report too
        self.assertEqual(self.by_path(self.report(use_model=False))[left]["verdict"], "delete")
        write(os.path.join(left, "more.md"))
        e = self.by_path(self.report(use_model=False))[left]
        self.assertEqual(e["verdict"], "check first")
        self.assertIn("You had set this to `delete`", self.md())
        self.assertIn(f"| `{left}` | `feat/left` | check first | Your `delete` dropped: it changed since; ", self.md())

    def test_owner_sets_keep_on_a_delete_row(self):
        a = self.wt("a", "feat/a")
        self.report(use_model=False)
        self.set_md_verdict(a, "keep")
        self.report(use_model=False)
        self.assertEqual(worktrees.parse_md(self.md())[a], "keep (set by you)")
        rc, out = self.clean(yes=True)
        self.assertTrue(os.path.isdir(a))
        self.assertIn("no worktree is marked", out)


class Clean(WorktreesCase):
    def test_recheck_skips_new_work_deletes_the_rest_and_updates_the_list(self):
        a = self.wt("a", "feat/a")
        b = self.wt("b", "feat/b", commit=True, push=True)
        k = self.wt("k", "feat/k", commit=True)
        gone = self.wt("gone", "feat/gone")
        shutil.rmtree(gone)
        self.report(use_model=False)
        write(os.path.join(b, "fresh.py"))   # uncommitted work after the report
        rc, out = self.clean(yes=True)
        self.assertIn(f"skipped {b}", out)
        self.assertIn("uncommitted work", out)
        self.assertFalse(os.path.exists(a))
        self.assertTrue(os.path.isdir(b))
        self.assertTrue(os.path.isdir(k))
        self.assertNotIn(gone, git("worktree", "list", cwd=self.main))
        self.assertIn("feat/a", git("branch", "--list", "feat/a", cwd=self.main))   # branches are never deleted
        md, side = self.md(), self.sidecar()
        self.assertNotIn(f"`{a}`", md)
        self.assertNotIn(f"`{gone}`", md)
        self.assertIn(f"`{b}`", md)
        self.assertEqual(sorted(side["entries"]), sorted([b, k]))
        self.assertIn("**1 to delete**, 0 to check first, 1 to keep", md)
        self.assertIn("deleted 2 worktrees", md)

    def test_confirmation_required(self):
        a = self.wt("a", "feat/a")
        self.report(use_model=False)
        rc, out = self.clean(interactive=False)
        self.assertEqual(rc, 1)
        self.assertIn("--yes", out)
        self.assertTrue(os.path.isdir(a))
        asked = []
        rc, out = self.clean(interactive=True, ask=lambda n, o: asked.append(n) or False)
        self.assertEqual((rc, asked), (1, [1]))
        self.assertTrue(os.path.isdir(a))
        rc, out = self.clean(interactive=True, ask=lambda n, o: True)
        self.assertEqual(rc, 0)
        self.assertFalse(os.path.exists(a))

    def test_confirm_prompt_reads_yes(self):
        out = io.StringIO()
        with mock.patch("builtins.input", return_value="yes"):
            self.assertTrue(worktrees.confirm(3, out))
        self.assertIn("Delete these 3 worktrees? Type yes:", out.getvalue())
        with mock.patch("builtins.input", return_value="y"):
            self.assertFalse(worktrees.confirm(3, out))

    def test_owner_delete_of_unpushed_work_but_never_with_uncommitted_files(self):
        k = self.wt("k", "feat/k", commit=True)
        d = self.wt("d", "feat/d", commit=True)
        write(os.path.join(d, "x.py"))
        self.report(use_model=False)
        self.set_md_verdict(k, "delete")
        self.set_md_verdict(d, "delete")
        rc, out = self.clean(yes=True)
        self.assertFalse(os.path.exists(k))
        self.assertTrue(os.path.isdir(d))
        self.assertIn(f"skipped {d}", out)
        self.assertIn("feat/k", git("branch", "--list", "feat/k", cwd=self.main))

    def test_script_delete_that_gained_unpushed_commits_is_skipped(self):
        a = self.wt("a", "feat/a")
        self.report(use_model=False)
        write(os.path.join(a, "n.txt"))
        git("add", "-A", cwd=a)
        git("commit", "-q", "-m", "more", cwd=a)
        rc, out = self.clean(yes=True)
        self.assertTrue(os.path.isdir(a))
        self.assertIn("no longer safe", out)

    def test_running_container_blocks(self):
        a = self.wt("a-box", "feat/a")
        self.report(use_model=False)
        self.containers = ["a-box-web-1"]
        rc, out = self.clean(yes=True)
        self.assertTrue(os.path.isdir(a))
        self.assertIn("Docker container", out)

    def test_a_finished_run_is_closed_through_rm(self):
        path = self.wt("run-z", "feat/z", commit=True, push=True)
        common = os.path.join(self.main, ".git")
        rec = {"slug": "z", "status": "running", "path": path, "branch": "feat/z", "profile": "scratch",
               "repo": self.main, "git_common_dir": common}
        workboy.save_run(common, rec)
        write(os.path.join(common, "workboy", "runs", "z", "state.json"), json.dumps({"status": "done"}))
        self.report(use_model=False)
        with mock.patch("workboy.say"):
            rc, out = self.clean(yes=True)
        self.assertEqual(rc, 0, out)
        self.assertFalse(os.path.exists(path))
        self.assertEqual(workboy.load_run(common, "z")["status"], "closed")


class SafetyGaps(WorktreesCase):
    def detached(self, name, commits=1):
        path = os.path.join(self.projects, name)
        git("worktree", "add", "-q", "--detach", path, "main", cwd=self.main)
        for i in range(commits):
            write(os.path.join(path, f"{name}{i}.txt"), "work\n")
            git("add", "-A", cwd=path)
            git("commit", "-q", "-m", f"detached work {i}", cwd=path)
        return path, git("rev-parse", "HEAD", cwd=path)

    def test_owner_delete_of_a_detached_worktree_keeps_its_commits_on_a_rescue_branch(self):
        path, head = self.detached("lone", commits=2)
        short = git("rev-parse", "--short", head, cwd=self.main)
        git("branch", f"workboy/rescued-{short}", "main", cwd=self.main)   # the plain name is taken
        self.report(use_model=False)
        self.assertIn("workboy/rescued-<commit>", self.md())
        self.set_md_verdict(path, "delete")
        rc, out = self.clean(yes=True)
        self.assertEqual(rc, 0, out)
        self.assertFalse(os.path.exists(path))
        name = f"workboy/rescued-{short}-2"
        self.assertIn("will be kept on a new branch", out)
        self.assertIn(f"on new branch {name}", out)
        self.assertEqual(git("rev-parse", name, cwd=self.main), head)
        self.assertIn(f"`{name}`", self.md())

    def test_detached_worktree_whose_commits_are_on_a_branch_gets_no_rescue_branch(self):
        path, head = self.detached("lone2", commits=1)
        git("branch", "feat/has-it", head, cwd=self.main)
        self.report(use_model=False)
        self.set_md_verdict(path, "delete")
        rc, out = self.clean(yes=True)
        self.assertEqual(rc, 0, out)
        self.assertFalse(os.path.exists(path))
        self.assertEqual(git("branch", "--list", "workboy/rescued-*", cwd=self.main), "")

    def test_docker_that_cannot_be_asked_blocks(self):
        a = self.wt("a", "feat/a")
        self.report(use_model=False)
        with mock.patch.object(worktrees, "running_containers", lambda: None):
            rc, out = self.clean(yes=True)
        self.assertTrue(os.path.isdir(a))
        self.assertIn("could not ask Docker whether a container is still using it", out)

    def test_the_run_container_is_matched_by_its_recorded_name(self):
        path = self.wt("pms-run-z", "feat/z")
        common = os.path.join(self.main, ".git")
        runs = os.path.join(common, "workboy", "runs")
        write(os.path.join(runs, "z", "run.json"), json.dumps({
            "slug": "z", "status": "running", "path": path, "profile": "pms", "project": "rx-run-z",
            "container": "rx-run-z-laravel.test-1"}))
        write(os.path.join(runs, "z", "state.json"), json.dumps({"status": "done"}))
        self.report(use_model=False)
        self.containers = ["rx-run-z-laravel.test-1", "rx-run-other-laravel.test-1"]
        rc, out = self.clean(yes=True)
        self.assertTrue(os.path.isdir(path))
        self.assertIn("Docker container is running for it: rx-run-z-laravel.test-1", out)
        self.assertEqual(worktrees.containers_for(path, ["rx-run-z_mysql_1", "x"], {"project": "rx-run-z"}),
                         ["rx-run-z_mysql_1"])

    def test_prune_runs_only_when_it_clears_nothing_else(self):
        gone = self.wt("gone", "feat/gone")
        kept = self.wt("kept", "feat/kept")
        self.report(use_model=False)
        shutil.rmtree(gone)
        shutil.rmtree(kept)
        self.set_md_verdict(kept, "keep")
        rc, out = self.clean(yes=True)
        self.assertIn(f"skipped {gone}", out)
        self.assertIn(f"`{kept}` is not marked delete", out)
        listed = git("worktree", "list", cwd=self.main)
        self.assertIn(gone, listed)
        self.assertIn(kept, listed)
        # once the other one is marked delete too, both go in one prune, shown before asking
        self.report(use_model=False)
        self.set_md_verdict(kept, "delete")
        rc, out = self.clean(yes=True)
        self.assertEqual(rc, 0, out)
        self.assertIn("`git worktree prune` in", out)
        line = next(x for x in out.splitlines() if "will clear:" in x)
        self.assertIn(gone, line)
        self.assertIn(kept, line)
        listed = git("worktree", "list", cwd=self.main)
        self.assertNotIn(gone, listed)
        self.assertNotIn(kept, listed)

    def test_prune_never_drops_a_detached_record_with_lost_commits(self):
        gone = self.wt("gone", "feat/gone")
        lone, head = self.detached("lone", commits=1)
        self.report(use_model=False)
        shutil.rmtree(gone)
        shutil.rmtree(lone)
        self.report(use_model=False)
        self.set_md_verdict(lone, "delete")
        rc, out = self.clean(yes=True)
        self.assertIn(f"`{lone}` has no branch and 1 commit on no branch or remote", out)
        listed = git("worktree", "list", cwd=self.main)
        self.assertIn(gone, listed)
        self.assertIn(lone, listed)


if __name__ == "__main__":
    unittest.main()

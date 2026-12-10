"""Publish mode "land": squash the run into one commit, put it on main, optionally push.

Plain git, no model. Every git call is in the run's worktree unless it names the main checkout. On any failure
the run branch is put back exactly as it was, so the worktree is clean and the stage can be run again.
"""

import os
import subprocess

TAIL = 1500


def _git(cwd, *args, input=None, env=None):
    return subprocess.run(["git", "-C", cwd, *args], text=True, input=input, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def _tail(text):
    text = (text or "").strip()
    return text if len(text) <= TAIL else "..." + text[-TAIL:]


class LandError(Exception):
    pass


def _ok(cwd, *args, **kw):
    p = _git(cwd, *args, **kw)
    if p.returncode != 0:
        raise LandError(f"git {' '.join(args[:3])} failed:\n{_tail(p.stdout)}")
    return p.stdout.strip()


def message_for(run_dir, slug, trailers):
    msg = ""
    path = os.path.join(run_dir or "", "commit-message.md")
    if run_dir and os.path.isfile(path):
        with open(path, errors="replace") as f:
            msg = f.read().strip()
    if not msg:
        msg = f"chore({slug}): land run {slug}"
    if trailers:
        msg += "\n\n" + "\n".join(trailers)
    return msg + "\n"


def current_branch(repo):
    p = _git(repo, "symbolic-ref", "-q", "--short", "HEAD")
    return p.stdout.strip() if p.returncode == 0 else ""


def rebase_onto(wt, target):
    """Rebase HEAD onto `target`. Raises LandError naming the conflicting paths (after aborting)."""
    p = _git(wt, "rebase", target)
    if p.returncode == 0:
        return
    paths = _git(wt, "diff", "--name-only", "--diff-filter=U").stdout.split()
    _git(wt, "rebase", "--abort")
    if paths:
        raise LandError(f"rebase onto {target} hit conflicts in: {', '.join(paths)}. The rebase was aborted.")
    raise LandError(f"rebase onto {target} failed:\n{_tail(p.stdout)}")


def fast_forward_local_main(main_dir, sha):
    """Move the local `main` branch to `sha`, only as a fast-forward. Returns a sentence for the report."""
    if _git(main_dir, "rev-parse", "--verify", "-q", "refs/heads/main").returncode != 0:
        raise LandError("there is no local branch 'main' to fast-forward")
    if _git(main_dir, "merge-base", "--is-ancestor", "main", sha).returncode != 0:
        raise LandError("local main is not an ancestor of the run's commit; refusing to move it (not a fast-forward)")
    if current_branch(main_dir) == "main":
        dirty = _git(main_dir, "status", "--porcelain").stdout.strip()
        if dirty:
            raise LandError(f"the main checkout ({main_dir}) has main checked out with uncommitted changes; "
                            f"not touching it:\n{_tail(dirty)}")
        _ok(main_dir, "merge", "--ff-only", sha)
        return f"local main fast-forwarded to {sha[:10]} in the main checkout"
    _ok(main_dir, "branch", "-f", "main", sha)
    return f"local main moved to {sha[:10]} (main is not checked out in {main_dir})"


def land(worktree, main_dir, slug, base, run_dir, trailers=(), push=True):
    """Returns (ok, report text)."""
    notes = []
    try:
        orig = _ok(worktree, "rev-parse", "HEAD")
    except LandError as e:
        return False, str(e)
    try:
        _ok(worktree, "rev-parse", "--verify", f"{base}^{{commit}}")
        _ok(worktree, "add", "-A")
        _ok(worktree, "reset", "--soft", base)
        if _git(worktree, "diff", "--cached", "--quiet").returncode == 0:
            raise LandError(f"nothing to land: the run changed nothing since {base[:10]}")
        env = dict(os.environ)
        if not _git(worktree, "config", "user.email").stdout.strip():
            env.update(GIT_AUTHOR_NAME="workboy", GIT_AUTHOR_EMAIL="workboy@localhost",
                       GIT_COMMITTER_NAME="workboy", GIT_COMMITTER_EMAIL="workboy@localhost")
        p = _git(worktree, "commit", "-q", "-F", "-", input=message_for(run_dir, slug, list(trailers)), env=env)
        if p.returncode != 0:
            raise LandError(f"the commit was refused (the repo's hooks ran):\n{_tail(p.stdout)}")
        notes.append("squashed the run into one commit")
        if push:
            _ok(worktree, "fetch", "origin")
            rebase_onto(worktree, "origin/main")
            p = _git(worktree, "push", "origin", "HEAD:main")
            if p.returncode != 0:
                notes.append("push was rejected; fetching and rebasing once more")
                _ok(worktree, "fetch", "origin")
                rebase_onto(worktree, "origin/main")
                p = _git(worktree, "push", "origin", "HEAD:main")
                if p.returncode != 0:
                    raise LandError(f"push to origin main failed twice:\n{_tail(p.stdout)}")
            sha = _ok(worktree, "rev-parse", "HEAD")
            notes.append(f"pushed {sha[:10]} to origin/main")
            main_branch = current_branch(main_dir)
            if main_branch == "main" and not _git(main_dir, "status", "--porcelain").stdout.strip():
                p = _git(main_dir, "merge", "--ff-only", "origin/main")
                notes.append("main checkout fast-forwarded to origin/main" if p.returncode == 0
                             else f"main checkout left alone (fast-forward failed: {_tail(p.stdout)})")
            elif main_branch == "main":
                notes.append(f"main checkout {main_dir} has uncommitted changes; left alone (run git pull there)")
            else:
                notes.append(f"main checkout {main_dir} does not have main checked out; left alone")
        else:
            rebase_onto(worktree, "main")
            sha = _ok(worktree, "rev-parse", "HEAD")
            notes.append(fast_forward_local_main(main_dir, sha))
            notes.append("nothing was fetched or pushed (push is off)")
    except LandError as e:
        _git(worktree, "reset", "--hard", orig)
        return False, "LAND FAILED: " + str(e) + "\n(the run branch was put back as it was)"
    return True, "LANDED: " + "; ".join(notes)

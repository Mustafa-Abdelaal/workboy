"""Static checks on the branches of a review. Pure git, no model, and they never stop a review: a check that cannot run
becomes a flag saying so.

The owner's three kinds of branches: the FEATURE branch (taken from main; this is what gets reviewed), the TARGET the PR
goes into (development, staging, sometimes main), and an optional PIVOT (the feature merged with the target to resolve a
conflict; the PR is usually opened from it and it is thrown away after merging).

Everything is read from `origin/<branch>`, which the caller has fetched. Nothing here changes a branch or a worktree; the
content check writes temporary git objects only (`merge-tree`, `commit-tree`).

A flag is {"kind", "level": "info" | "warn", "text": a plain sentence, "details": [str]}.
"""

import os
import subprocess

DEFAULT_MAIN = ("main", "master")                    # then origin/HEAD
DEFAULT_DEVELOPMENT = ("development", "develop", "dev")
DEFAULT_STAGING = ("staging", "stg")
DEV_BRANCHES = DEFAULT_DEVELOPMENT + DEFAULT_STAGING  # the default; the repo settings development_branch and staging_branch replace it
EXAMPLES = 5            # example lines per file and per side in the content check
DETAILS = 20            # commits or files listed under one flag


class CheckError(Exception):
    pass


def _run(repo, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME="workboy", GIT_AUTHOR_EMAIL="workboy@localhost",
               GIT_COMMITTER_NAME="workboy", GIT_COMMITTER_EMAIL="workboy@localhost")   # commit-tree needs an identity
    return subprocess.run(["git", "-C", repo, "-c", "core.quotepath=off", *args], text=True, capture_output=True,
                          errors="replace", env=env)


def _out(repo, *args):
    p = _run(repo, *args)
    if p.returncode != 0:
        raise CheckError(f"git {args[0]} failed: {(p.stderr or p.stdout).strip()[-300:]}")
    return p.stdout


def _lines(repo, *args):
    return [l for l in _out(repo, *args).splitlines() if l]


def _ref(branch):
    return f"refs/remotes/origin/{branch}"


def _is_ancestor(repo, a, b):
    return _run(repo, "merge-base", "--is-ancestor", a, b).returncode == 0


def remote_heads(repo):
    """The branch names origin has now."""
    return {l.split("\t", 1)[1][len("refs/heads/"):] for l in _lines(repo, "ls-remote", "--heads", "origin")
            if "\trefs/heads/" in l}


def default_branch(repo, heads, names=None):
    """The main branch. `names` (the repo setting main_branch): the first of them that origin has; when none is there, the
    first one, so the caller can say which name it did not find. Without `names`: main when origin has it, else master,
    else what origin/HEAD points to; None when none of them is on origin. origin/HEAD comes last: a repo whose default
    branch is `development` must not have development taken as main."""
    if names:
        return next((n for n in names if n in heads), names[0])
    for n in DEFAULT_MAIN:
        if n in heads:
            return n
    p = _run(repo, "symbolic-ref", "-q", "refs/remotes/origin/HEAD")
    name = p.stdout.strip().removeprefix("refs/remotes/origin/") if p.returncode == 0 else None
    return name if name and name in heads else None


def dev_branches(heads, main, development=None, staging=None):
    """The development and staging branches origin has, development ones first. `development` and `staging` are the
    repo settings (lists of names); unset, the defaults are used."""
    names = [*(development or DEFAULT_DEVELOPMENT), *(staging or DEFAULT_STAGING)]
    return [n for n in dict.fromkeys(names) if n in heads and n != main]


def real_tip(repo, tip, main, dev=()):
    """The newest non-merge commit of `tip` (a ref like origin/feature) that is authored work: not in main and not in
    any of the development or staging branches, so commits that only came in by merging those into the feature branch
    do not count. None when there is none. A rebase makes new commit ids, so a rebased branch counts as new."""
    refs = [_ref(b) for b in dict.fromkeys([main, *dev]) if b]
    p = _run(repo, "log", "--no-merges", "-1", "--format=%H", tip, "--not", *refs)
    return p.stdout.strip() or None if p.returncode == 0 else None


def merges_after(repo, real, tip, main, dev=()):
    """(number of merge commits between `real` and `tip`, the names of the branches they merged in)."""
    if not real:
        return 0, []
    commits = _lines(repo, "rev-list", "--merges", "--parents", f"{real}..{tip}")
    names = []
    for l in commits:
        for parent in l.split()[2:]:
            for b in dict.fromkeys([main, *dev]):
                if b and b not in names and _is_ancestor(repo, parent, _ref(b)):
                    names.append(b)
    return len(commits), names


def merge_tree(repo, ours, theirs):
    """(tree of merging the two commits, set of conflicted files). Conflicted files hold conflict markers in the tree."""
    p = _run(repo, "merge-tree", "--write-tree", "--name-only", "--no-messages", "-z", ours, theirs)
    if p.returncode not in (0, 1):
        raise CheckError(f"git merge-tree failed: {(p.stderr or p.stdout).strip()[-300:]}")
    parts = p.stdout.split("\0")
    return parts[0].strip(), {x for x in parts[1:] if x.strip()}


def _flag(kind, level, text, details=()):
    details = list(details)
    if len(details) > DETAILS:
        details = details[:DETAILS] + [f"and {len(details) - DETAILS} more"]
    return {"kind": kind, "level": level, "text": text, "details": details}


def _subject(repo, sha):
    return _out(repo, "log", "-1", "--format=%h %s", sha).strip()


def markdown(flags):
    """The flags as list lines, for SETUP.md and the review file."""
    if not flags:
        return ["Nothing to flag."]
    out = []
    for f in flags:
        out.append(f"- {'**Check this:** ' if f.get('level') == 'warn' else ''}{f.get('text')}")
        out += [f"  - {d}" for d in f.get("details") or []]
    return out


# ---------------------------------------------------------------- the checks

def check(repo, feature, main, target=None, pivot=None, dev=(), missing=(), dev_names=None, noise_guard=True):
    """The list of flags. `target`, `pivot`: None when there is none; `dev`: the development/staging branches origin has;
    `missing`: [role, branch] pairs that are not on origin; `dev_names`: every development and staging name the repo
    uses, for telling a pivot from them (default DEV_BRANCHES). `noise_guard`: the review leaves out files that only came
    in through merges of development or staging (review.py), so carrying them is not a problem for the review: those
    flags are then info. Without it they are a warning unless the merged branch is the PR's target."""
    flags = []

    def attempt(what, fn, *args):
        try:
            flags.extend(fn(repo, *args))
        except Exception as e:
            flags.append(_flag("error", "warn", f"The check for {what} could not run, so check it by hand: {e}"))

    gone = {role for role, _ in missing}
    for role, name in missing:
        flags.append(_flag("missing", "warn", f"The {role} branch `{name}` is not on origin, so the checks that need it "
                                              "did not run. Push it, or name the right one with `--" + role + "`."))
    target = None if "target" in gone else target
    pivot = None if "pivot" in gone else pivot
    if feature.startswith("pivot/"):
        attempt("which feature branch this pivot was made from", _looks_like_pivot, feature, main, target, dev,
                dev_names or DEV_BRANCHES)
    attempt("commits on main that the feature branch lacks", _behind, feature, main)
    if target:
        attempt("conflicts with the target", _target_conflicts, feature, target, pivot)
    attempt("work from development or staging in the feature branch", _carried, feature, main,
            [b for b in dict.fromkeys([target, *dev]) if b and b != main and b != feature], target, noise_guard)
    if target == main:
        attempt("what goes to production", _production, feature, main)
    if pivot:
        attempt("feature commits missing from the pivot", _missing_from_pivot, feature, main, pivot)
        attempt("commits that are only on the pivot", _only_on_pivot, feature, main, target, pivot)
        if target:
            attempt("what the pivot's files hold", _pivot_content, feature, main, target, pivot)
    return flags


def _looks_like_pivot(repo, feature, main, target, dev, dev_names=DEV_BRANCHES):
    skip = {feature, main, target, *dev, *dev_names}
    tips = {}
    for l in _lines(repo, "for-each-ref", "--format=%(objectname) %(refname)", "refs/remotes/origin"):
        sha, name = l.split(" ", 1)
        name = name.removeprefix("refs/remotes/origin/")
        if name != "HEAD" and name not in skip and not name.startswith("pivot/"):
            tips.setdefault(sha, []).append(name)
    found = []
    for l in _lines(repo, "rev-list", "--merges", "--topo-order", "--parents", f"{_ref(main)}..{_ref(feature)}"):
        for p in l.split()[1:]:
            found += [n for n in tips.get(p, []) if n not in found]
    hint = (f"The likely feature branch is `{found[0]}`: review that one with `workboy review start {found[0]} <PR>`."
            if found else "Review the branch it was made from instead.")
    return [_flag("looks-like-pivot", "info", f"`{feature}` looks like a pivot (a throwaway merge branch made to settle "
                                              "a conflict), not the feature branch. That is fine when the PR is opened "
                                              "from it: the review uses the PR's own changes (the branch's own commits "
                                              f"and conflict fixes, not what was merged in). {hint}", found[1:])]


def _behind(repo, feature, main):
    n = int(_out(repo, "rev-list", "--count", f"{_ref(feature)}..{_ref(main)}").strip())
    return [_flag("behind-main", "info", f"`{feature}` is {n} commit(s) behind `{main}` (the review merges them in).")] \
        if n else []


def _target_conflicts(repo, feature, target, pivot):
    _, files = merge_tree(repo, _ref(feature), _ref(target))
    if not files:
        return []
    need = "" if pivot else " A pivot will be needed."
    return [_flag("target-conflict", "warn", f"`{feature}` conflicts with `{target}` in {len(files)} file(s).{need}",
                  sorted(files))]


def _carried(repo, feature, main, branches, target=None, noise_guard=True):
    """Work from a development or staging branch that is in the feature branch but not in main."""
    if not branches:
        return []
    m, f = _ref(main), _ref(feature)
    lines = {b: set(_lines(repo, "rev-list", "--first-parent", f"{m}..{_ref(b)}")) for b in branches}
    merged, shared = {}, {}
    for l in _lines(repo, "rev-list", "--merges", "--parents", f"{m}..{f}"):
        commit, _, *others = l.split()
        for p in others:
            names = tuple(b for b in branches if p in lines[b])
            if names:
                merged.setdefault(names, []).append(commit)
    for c in _lines(repo, "rev-list", "--first-parent", f"{m}..{f}"):
        names = tuple(b for b in branches if c in lines[b])
        if names:
            shared.setdefault(names, []).append(c)

    def words(names):
        return " / ".join(f"`{n}`" for n in names)
    def level(names):
        return "info" if noise_guard or target in names else "warn"

    def fine(names):
        return (" The review only looks at the branch's own changes, not at what came in from there, so this is fine."
                if level(names) == "info" else "")
    out = []
    for names, commits in merged.items():
        out.append(_flag("merged-dev", level(names), f"Someone merged {words(names)} into the feature branch, so it carries "
                                                     f"work that is not in `{main}`. That work reaches `{main}` with this "
                                                     f"branch.{fine(names)}",
                         [_subject(repo, c) for c in commits]))
    for names, commits in shared.items():
        out.append(_flag("from-dev", level(names), f"`{feature}` was branched from {words(names)} or fast-forwarded into "
                                                   f"it: {len(commits)} commit(s) are shared and not in `{main}`."
                                                   f"{fine(names)}",
                         [_subject(repo, c) for c in commits]))
    return out


def _production(repo, feature, main):
    files = added = deleted = 0
    migrations = []
    for l in _lines(repo, "diff", "--numstat", "--no-renames", f"{_ref(main)}...{_ref(feature)}"):
        a, d, path = l.split("\t", 2)
        files += 1
        added += int(a) if a.isdigit() else 0
        deleted += int(d) if d.isdigit() else 0
        if "database/migrations/" in path or path.startswith("migrations/"):
            migrations.append(path)
    return [_flag("production", "warn", f"This goes straight to production: the target is `{main}`. {files} file(s), "
                                        f"+{added} -{deleted} lines, {len(migrations)} migration file(s).", migrations)]


def _missing_from_pivot(repo, feature, main, pivot):
    got = [l[2:] for l in _lines(repo, "cherry", "-v", _ref(pivot), _ref(feature), _ref(main)) if l.startswith("+")]
    if not got:
        return []
    return [_flag("pivot-missing", "warn", f"The pivot `{pivot}` is missing {len(got)} commit(s) of `{feature}`, so the PR "
                                           "does not hold everything that was reviewed. Update the pivot.",
                  [f"{l[:10]}{l[40:]}" for l in got])]


def _pivot_only(repo, feature, main, others, pivot):
    """Non-merge commits on the pivot that none of the other branches has, not even as the same patch."""
    refs = [_ref(feature), _ref(main), *others]
    only = _lines(repo, "rev-list", "--no-merges", _ref(pivot), *[f"^{r}" for r in refs])
    if only:
        same = {l[2:].strip() for r in refs for l in _lines(repo, "cherry", r, _ref(pivot)) if l.startswith("-")}
        only = [c for c in only if c not in same]
    return only


def _only_on_pivot(repo, feature, main, target, pivot):
    only = _pivot_only(repo, feature, main, [_ref(target)] if target else [], pivot)
    if not only:
        return []
    return [_flag("pivot-only", "warn", f"{len(only)} commit(s) exist only on the pivot `{pivot}`. They are lost when the "
                                        f"pivot is thrown away: move them to `{feature}`.",
                  [_subject(repo, c) for c in only])]


def merged_target_commit(repo, feature, main, target, pivot):
    """The target commit the pivot merged: the parent, on the target's first-parent history, of the pivot's last such
    merge; else where the two branches meet."""
    f, m, t, p = _ref(feature), _ref(main), _ref(target), _ref(pivot)
    history = set(_lines(repo, "rev-list", "--first-parent", t))
    for l in _lines(repo, "rev-list", "--merges", "--topo-order", "--parents", f"{m}..{p}"):
        for parent in reversed(l.split()[1:]):
            if parent in history and not _is_ancestor(repo, parent, f) \
                    and (target == main or not _is_ancestor(repo, parent, m)):
                return parent
    return _out(repo, "merge-base", p, t).strip()


def _file_lines(repo, tree, path):
    p = _run(repo, "cat-file", "-p", f"{tree}:{path}")
    return p.stdout.splitlines() if p.returncode == 0 else []


def _added(repo, old, new, path):
    """[(line number in `new`, text)] of the lines added between two commits to one file."""
    out, n = [], 0
    for line in _out(repo, "diff", "-U0", "--no-color", "--no-renames", old, new, "--", path).splitlines():
        if line.startswith("@@"):
            n = int(line.split("+", 1)[1].split()[0].split(",")[0])
        elif n and line.startswith("+"):
            out.append((n, line[1:]))
            n += 1
        elif line.startswith("diff "):
            n = 0
    return out


def _telling(line):
    """A line worth comparing: not a blank line, a lone bracket or the like."""
    s = line.strip()
    return len(s) >= 3 and any(c.isalnum() for c in s)


def _pivot_content(repo, feature, main, target, pivot):
    """Conflict resolutions hide changes inside merge commits, so the pivot's files are compared with what a plain merge
    of the feature and the target commit it merged would give."""
    f, m, p = _ref(feature), _ref(main), _ref(pivot)
    t = merged_target_commit(repo, feature, main, target, pivot)
    base, conflicted = f, set()
    from_main = _out(repo, "merge-base", p, m).strip()
    if not _is_ancestor(repo, from_main, f):   # the pivot has newer main than the feature: add it to the base
        tree, conflicted = merge_tree(repo, f, from_main)
        base = _out(repo, "commit-tree", tree, "-p", f, "-p", from_main, "-m", "workboy branch check").strip()
    expected, more = merge_tree(repo, base, t)
    conflicted |= more
    touched = set(_lines(repo, "diff", "--name-only", "--no-renames", f"{m}...{f}"))
    for c in _pivot_only(repo, feature, main, [t], pivot):
        touched |= set(_lines(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "--no-renames", c))
    differing = set(_lines(repo, "diff", "--name-only", "--no-renames", expected, p))
    flags = []
    since = _out(repo, "merge-base", m, f).strip()
    for path in sorted(touched & (differing | conflicted)):
        if path not in conflicted:
            stat = _out(repo, "diff", "--numstat", "--no-renames", expected, p, "--", path).split("\t")
            flags.append(_flag("pivot-differs", "warn", f"`{path}` on the pivot is not what a plain merge gives "
                                                        f"(+{stat[0]} -{stat[1]} lines): it was changed on the pivot."))
            continue
        ours = _file_lines(repo, p, path)
        have = {l.strip() for l in ours}
        sides = {l.strip() for tree in (base, t) for l in _file_lines(repo, tree, path)}
        lost = [(n, l) for n, l in _added(repo, since, f, path) if _telling(l) and l.strip() not in have]
        new = [(i, l) for i, l in enumerate(ours, 1) if _telling(l) and l.strip() not in sides]
        if lost:
            flags.append(_flag("pivot-dropped", "warn", f"`{path}` conflicted, and {len(lost)} line(s) the feature added "
                                                        "are not in the pivot's copy.",
                               [f"feature line {n}: `{l.strip()[:150]}`" for n, l in lost[:EXAMPLES]]))
        if new:
            flags.append(_flag("pivot-new-lines", "warn", f"`{path}` conflicted, and the pivot's copy has {len(new)} "
                                                          "line(s) that are in neither side.",
                               [f"pivot line {n}: `{l.strip()[:150]}`" for n, l in new[:EXAMPLES]]))
    return flags

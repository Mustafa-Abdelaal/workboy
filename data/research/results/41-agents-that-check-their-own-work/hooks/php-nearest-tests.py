#!/usr/bin/env python3
"""Claude Code Stop / SubagentStop hook: run the tests nearest to the PHP files changed.

When the agent tries to finish, this finds the PHP files changed since the last commit
(plus new files), picks the test files that belong to them, and runs only those.
If they fail it exits 2 with a short summary on stderr, so the agent keeps working
and fixes them. Passing tests stay silent. Full output goes to a log inside .git/.

Tests can drop every table in the connected database, so this hook runs nothing unless
  PHP_CHECK_TEST_CMD   is set: the command that runs tests, split on spaces, test files are
                       appended. Example for a workboy worker: "<run>/bin/test"
                       Example for Laravel Sail: "vendor/bin/sail artisan test --compact"
and the database guard passes:
  PHP_CHECK_DB_GUARD   "env-files" (default): .env.testing must exist, name a DB_DATABASE
                       that matches PHP_CHECK_TEST_DB_RE (default (^|_)test(ing)?$|_test_)
                       and differs from the one in .env. This checks files only; it cannot
                       see variables a container sets, so prefer a wrapper that checks the
                       live database.
                       "wrapper": the test command checks the database itself (workboy's
                       bin/test does); the hook trusts it.
Other settings:
  PHP_CHECK_TEST_MAX   most test files to run (default 8); more than that, it runs none and
                       says so, because a big run is the slow full-suite run we want to avoid.
  PHP_CHECK_TRIES      how many times it may send the agent back (default 3). It also never
                       re-runs tests on code that is byte-for-byte the code that just failed.
  PHP_CHECK_MAX        most characters of failure text sent to Claude (default 2000).
  PHP_CHECK_TEST_TIMEOUT seconds for the test run (default 900).
"""
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys


def env_int(name, default):
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


MAX = env_int("PHP_CHECK_MAX", 2000)


def git(root, *args):
    p = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=30)
    return p.stdout if p.returncode == 0 else ""


def changed_php(root):
    names = set(git(root, "diff", "--name-only", "HEAD").split())
    names |= set(git(root, "ls-files", "--others", "--exclude-standard").split())
    return sorted(n for n in names if n.endswith(".php") and os.path.isfile(os.path.join(root, n)))


def fqcn(root, rel):
    try:
        src = open(os.path.join(root, rel), encoding="utf-8", errors="replace").read(20000)
    except OSError:
        return None
    ns = re.search(r"^\s*namespace\s+([^;\s]+)\s*;", src, re.M)
    cls = re.search(r"^\s*(?:final\s+|abstract\s+|readonly\s+)*(?:class|interface|trait|enum)\s+(\w+)", src, re.M)
    if not cls:
        return None
    return (ns.group(1) + "\\" + cls.group(1)) if ns else cls.group(1)


def nearest_tests(root, files):
    all_tests = [t for t in git(root, "ls-files", "--cached", "--others", "--exclude-standard",
                                "tests").split() if t.endswith("Test.php")]
    picked = []
    for f in files:
        if f.startswith("tests/") and f.endswith("Test.php"):
            picked.append(f)
            continue
        base = os.path.basename(f)[:-4]
        picked += [t for t in all_tests if os.path.basename(t) == base + "Test.php"]
        name = fqcn(root, f)
        if name:
            # tests that import or mention the class by its full name
            hits = git(root, "grep", "-l", "-F", name, "--", "tests").split()
            picked += [h for h in hits if h.endswith("Test.php")]
    seen, out = set(), []
    for t in picked:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out


def env_value(path, key):
    try:
        for line in open(path, encoding="utf-8", errors="replace"):
            m = re.match(rf"\s*{key}\s*=\s*\"?([^\"#\s]*)", line)
            if m:
                return m.group(1)
    except OSError:
        return None
    return None


def db_guard(root):
    mode = os.environ.get("PHP_CHECK_DB_GUARD", "env-files")
    if mode == "wrapper":
        return None
    test_db = env_value(os.path.join(root, ".env.testing"), "DB_DATABASE")
    main_db = env_value(os.path.join(root, ".env"), "DB_DATABASE")
    pattern = os.environ.get("PHP_CHECK_TEST_DB_RE", r"(^|_)test(ing)?$|_test_")
    if not test_db:
        return ".env.testing is missing or names no DB_DATABASE"
    if test_db == main_db:
        return f".env.testing and .env name the same database ({test_db})"
    if not re.search(pattern, test_db):
        return f"test database name {test_db!r} does not look like a test database"
    return None


def summarize(out, root):
    lines = [l for l in out.splitlines() if l.strip()]
    # PHPUnit and Pest both list each failure in a numbered or FAILED block, then a summary line.
    keep = []
    for i, l in enumerate(lines):
        if re.match(r"\s*(\d+\)|FAILED|FAIL\b|✕|⨯)", l) or re.search(
                r"Failed asserting|Error:|Exception:|FAILURES!|ERRORS!|Tests:\s", l):
            keep += range(i, min(i + 4, len(lines)))
    text = "\n".join(lines[i] for i in sorted(set(keep))) or "\n".join(lines[-25:])
    text = text.replace(root.rstrip(os.sep) + os.sep, "")
    return text if len(text) <= MAX else text[:MAX] + "\n[... cut; full output in the log below]"


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return
    cmd = os.environ.get("PHP_CHECK_TEST_CMD", "").strip()
    if not cmd:
        return
    root = data.get("cwd") or os.getcwd()
    top = git(root, "rev-parse", "--show-toplevel").strip()
    root = top or root
    logs = os.path.join(git(root, "rev-parse", "--absolute-git-dir").strip() or "/tmp", "agent-checks")
    os.makedirs(logs, exist_ok=True)
    tries_file = os.path.join(logs, f"tries-{data.get('session_id', 'x')}-{data.get('agent_id', 'main')}")
    tries = int(open(tries_file).read() or 0) if os.path.exists(tries_file) else 0
    if tries >= env_int("PHP_CHECK_TRIES", 3):
        return  # let it finish; the pipeline's own checks stage still runs

    changed = changed_php(root)
    tests = nearest_tests(root, changed)
    if not tests:
        return
    # Same code as the last failed run: do not run the same tests again.
    state = hashlib.sha1(git(root, "diff", "HEAD").encode() + "".join(
        open(os.path.join(root, f), "rb").read().hex() for f in changed).encode()).hexdigest()
    last_file = os.path.join(logs, f"last-failed-{data.get('session_id', 'x')}-{data.get('agent_id', 'main')}")
    if os.path.exists(last_file) and open(last_file).read() == state:
        return
    if len(tests) > env_int("PHP_CHECK_TEST_MAX", 8):
        print(f"{len(tests)} test files match your changes; not running them here. "
              f"Run the most relevant ones yourself with the test command.", file=sys.stderr)
        return  # exit 0: information only, do not hold the agent
    problem = db_guard(root)
    if problem:
        print(f"Nearest tests not run: {problem}. Confirm an isolated test database first.",
              file=sys.stderr)
        return
    log_path = os.path.join(logs, "last-tests.log")
    try:
        p = subprocess.run(shlex.split(cmd) + tests, cwd=root, capture_output=True, text=True,
                           timeout=env_int("PHP_CHECK_TEST_TIMEOUT", 900))
        code, out = p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        code, out = 124, "test run timed out"
    with open(log_path, "w") as f:
        f.write(f"$ {cmd} {' '.join(tests)}  (exit {code})\n{out}\n")
    if code == 0:
        if os.path.exists(tries_file):
            os.remove(tries_file)
        return
    with open(tries_file, "w") as f:
        f.write(str(tries + 1))
    with open(last_file, "w") as f:
        f.write(state)
    print(f"Nearest tests failed ({len(tests)} files: {', '.join(tests)}). Fix them before you finish.\n"
          f"{summarize(out, root)}\nFull output: {log_path}", file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    main()

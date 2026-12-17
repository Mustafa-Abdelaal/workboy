#!/usr/bin/env python3
"""Claude Code PostToolUse hook: quick checks on one PHP file right after an edit.

Reads the hook's JSON from stdin. For an Edit/Write/MultiEdit of a *.php file it runs
  1. a syntax check  (php -l FILE)
  2. PHPStan on that one file (uses the project's phpstan.neon / phpstan.neon.dist)
and stays silent when both pass. When one fails it exits 2 and prints a short summary on
stderr, which Claude Code shows to Claude next to the edit's result. The full output goes
to a log file inside .git/ so it never fills the conversation.

It never runs tests, migrations or seeders, so it cannot touch a database.

Settings (environment variables, all optional):
  PHP_CHECK_RUN     command prefix that runs PHP where PHP lives, split on spaces.
                    Empty = PHP on this machine. Laravel Sail example:
                    "docker compose exec -T -u sail laravel.test"
                    (the container's working folder must be the project root, as Sail's is).
  PHP_CHECK_STEPS   which checks to run: "lint", "phpstan" or "lint,phpstan" (default).
                    Split them to run PHPStan as a second, background hook (asyncRewake).
  PHP_CHECK_PHPSTAN 0 = skip PHPStan (same as PHP_CHECK_STEPS=lint).
  PHP_CHECK_PHPSTAN_CMD  how to start PHPStan. Default "vendor/bin/phpstan".
  PHP_CHECK_PHPSTAN_ARGS what goes between that and the file. Default
                    "analyse --error-format=raw --no-progress --memory-limit=1G".
                    For workboy's bin/phpstan (which adds analyse and memory itself): "--error-format=raw".
  PHP_CHECK_MAX     most characters of failure text sent to Claude. Default 1500.
  PHP_CHECK_TIMEOUT seconds per step. Default 90.
"""
import hashlib
import json
import re
import os
import shlex
import subprocess
import sys
import time


def env_int(name, default):
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


MAX = env_int("PHP_CHECK_MAX", 1500)
TIMEOUT = env_int("PHP_CHECK_TIMEOUT", 90)


def project_root(cwd):
    try:
        out = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=cwd,
                             capture_output=True, text=True, timeout=10)
        if out.returncode == 0:
            return out.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        pass
    return cwd


def log_dir(root):
    try:
        out = subprocess.run(["git", "rev-parse", "--absolute-git-dir"], cwd=root,
                             capture_output=True, text=True, timeout=10)
        base = out.stdout.strip() if out.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        base = ""
    d = os.path.join(base or os.environ.get("TMPDIR", "/tmp"), "agent-checks")
    os.makedirs(d, exist_ok=True)
    return d


def run(cmd, root, stdin=None):
    prefix = shlex.split(os.environ.get("PHP_CHECK_RUN", ""))
    start = time.monotonic()
    try:
        p = subprocess.run(prefix + cmd, cwd=root, capture_output=True, timeout=TIMEOUT,
                           input=None if stdin is None else stdin.encode("utf-8", errors="surrogateescape"))
        p.stdout = p.stdout.decode("utf-8", errors="replace")
        p.stderr = p.stderr.decode("utf-8", errors="replace")
        code, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        code, out, err = 124, "", f"timed out after {TIMEOUT}s"
    except OSError as e:
        code, out, err = 127, "", f"could not start {(prefix + cmd)[0]}: {e}"
    return code, out, err, time.monotonic() - start


def changed_lines(root, rel):
    """Line numbers changed in this file since the last commit; None = whole file is new."""
    try:
        p = subprocess.run(["git", "diff", "-U0", "HEAD", "--", rel], cwd=root,
                           capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if p.returncode != 0 or not p.stdout:
        tracked = subprocess.run(["git", "ls-files", "--error-unmatch", rel], cwd=root,
                                 capture_output=True, text=True).returncode == 0
        return set() if tracked else None
    lines = set()
    for m in re.finditer(r"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", p.stdout, re.M):
        start, count = int(m.group(1)), int(m.group(2) or 1)
        lines.update(range(start, start + max(count, 1)))
    return lines


def shorten(text):
    text = "\n".join(line for line in text.splitlines() if line.strip())
    return text if len(text) <= MAX else text[:MAX] + "\n[... cut; full output in the log below]"


def tell_once(logs, data, key, msg):
    """Problems the agent cannot fix (no PHP, broken PHPStan): say it once per session."""
    marker = os.path.join(logs, f"{key}-{data.get('session_id', 'x')}")
    if os.path.exists(marker):
        sys.exit(1)  # non-blocking; shows only in the transcript
    open(marker, "w").close()
    print(msg, file=sys.stderr)
    sys.exit(2)


def fail(step, rel, body, log_path):
    msg = (f"{step} failed for {rel}. Fix this before you edit more files.\n"
           f"{shorten(body)}\nFull output: {log_path}")
    print(msg, file=sys.stderr)
    sys.exit(2)


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return  # not our input; never block on our own bug
    tool_input = data.get("tool_input") or {}
    path = tool_input.get("file_path") or ""
    if not path.endswith(".php"):
        return
    cwd = data.get("cwd") or os.getcwd()
    root = project_root(cwd)
    abs_path = path if os.path.isabs(path) else os.path.join(cwd, path)
    if not os.path.isfile(abs_path):
        return  # deleted or moved; nothing to check
    rel = os.path.relpath(abs_path, root)
    if rel.startswith(".."):
        return  # outside the project
    logs = log_dir(root)
    log_path = os.path.join(logs, "last-check-" + os.environ.get("PHP_CHECK_STEPS", "all").replace(",", "-") + ".log")

    # The file goes in on stdin, so the check sees exactly what the agent wrote even when
    # PHP runs in a container that mounts another checkout (a worktree, say).
    with open(abs_path, "rb") as f:
        raw = f.read()
    source = raw.decode("utf-8", errors="surrogateescape")
    steps = os.environ.get("PHP_CHECK_STEPS", "lint,phpstan").split(",")
    if os.environ.get("PHP_CHECK_PHPSTAN", "1") == "0":
        steps = [x for x in steps if x != "phpstan"]
    if "lint" not in steps:
        code, out, err, secs = 0, "", "", 0.0
    else:
        code, out, err, secs = run(["php", "-l"], root, stdin=source)
    out = (out + err).replace("Standard input code", rel)
    with open(log_path, "w") as f:
        f.write(f"$ php -l {rel}  ({secs:.2f}s, exit {code})\n{out}\n")
    if code != 0 and not re.search(r"Parse error|Fatal error|Errors parsing", out):
        # PHP did not get to the file: no PHP here, container down, wrong PHP_CHECK_RUN.
        # Tell Claude once per session, then stay out of the way.
        tell_once(logs, data, "no-php",
                  f"PHP checks are not running: {shorten(out)}. Your edits are unchecked until "
                  f"this is fixed; say so in your report.")
    if code != 0:
        fail("Syntax check (php -l)", rel, out, log_path)

    if "phpstan" not in steps:
        return
    if os.environ.get("PHP_CHECK_RUN"):
        # PHPStan reads the file from disk, so make sure PHP sees this checkout's copy.
        code, out, err, _ = run(["php", "-r", "echo md5_file($argv[1]);", rel], root)
        if out.strip() != hashlib.md5(raw).hexdigest():
            tell_once(logs, data, "other-checkout",
                      "PHPStan skipped: the PHP container does not see this checkout's files "
                      "(it mounts another folder). Syntax was checked.")
    if (os.path.exists(os.path.join(root, "phpstan.neon"))
            or os.path.exists(os.path.join(root, "phpstan.neon.dist"))):
        cmd = (shlex.split(os.environ.get("PHP_CHECK_PHPSTAN_CMD", "vendor/bin/phpstan"))
               + shlex.split(os.environ.get("PHP_CHECK_PHPSTAN_ARGS",
                                            "analyse --error-format=raw --no-progress --memory-limit=1G"))
               + [rel])
        code, out, err, secs = run(cmd, root)
        with open(log_path, "a") as f:
            f.write(f"$ {' '.join(cmd)}  ({secs:.2f}s, exit {code})\n{out}\n{err}\n")
        if code != 0:
            # Raw format puts one "file:line:message" per line on stdout. PHPStan's notes,
            # tips and agent instructions go to stderr; leave them in the log only.
            errors = [l.replace(os.path.join(root, ""), "") for l in out.splitlines()
                      if re.search(r"\.php:\d+:", l)]
            if not errors:  # PHPStan itself failed (config, memory, timeout, crash)
                tell_once(logs, data, "phpstan-broken",
                          f"PHPStan did not finish, so PHP files are only syntax-checked. "
                          f"Not your code's fault; mention it in your report. Last lines:\n"
                          f"{shorten(chr(10).join((out + err).splitlines()[-8:]))}\nFull output: {log_path}")
            # Report errors on lines this edit changed. Older errors elsewhere in the
            # file are counted, not listed, so the agent is not sent after old debt.
            # An edit can cause an error on an unchanged line (a changed signature,
            # say); the count line tells the agent to look if it suspects that.
            changed = changed_lines(root, rel)
            if changed is not None and errors:
                def line_of(e):
                    m = re.match(r".*?\.php:(\d+):", e)
                    return int(m.group(1)) if m else None
                new = [e for e in errors if line_of(e) is None or line_of(e) in changed]
                old = len(errors) - len(new)
                if not new:
                    return  # nothing on the lines just changed
                if old:
                    new.append(f"({old} more PHPStan errors on lines you did not change; "
                               f"see the log if your edit could have caused them.)")
                errors = new
            fail("PHPStan", rel, "\n".join(errors) or err, log_path)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Move model testing data, usage readings, run logs and personal per-repo files between a machine and this repo.

  sync.py collect             this machine -> data/  (then commit and push)
  sync.py restore [--force]   data/ -> this machine

restore never overwrites a live file that differs unless --force is given (the old file is backed up first).
evidence.jsonl is the exception: both directions keep every unique line. See README.md in this folder.
Secrets are replaced with __SECRET__ on the way in (redact.py).
"""
import gzip
import hashlib
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import time

LAB = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.dirname(LAB)
sys.path.insert(0, LAB)
import redact  # noqa: E402

HOME = os.path.expanduser("~")
PROJECTS = os.path.join(HOME, "Projects")
OFFLOAD = os.path.join(HOME, ".local", "share", "offload")
USAGE = os.path.join(HOME, ".local", "state", "claude-usage")
OPENCODE = os.path.join(HOME, ".config", "opencode")
STATE = os.path.join(HOME, ".local", "state", "model-lab", "state.json")
BACKUP = os.path.join(HOME, ".local", "state", "model-lab", "backups", time.strftime("%Y%m%d-%H%M%S"))
REPO_LOCAL = os.path.join(DATA, "repo-local")
RUN_LOGS = os.path.join(DATA, "run-logs")
HOST = socket.gethostname()
LIMIT = 45 * 1024 * 1024

OFFLOAD_ITEMS = ("bench-results", "ledger", "research", "rankings", "pms_cases.json", "pms_deployments.json",
                 "candidates.json")
PERSONAL = (".claude/CLAUDE.md", ".claude/settings.json", ".claude/settings.local.json", ".claude/RESUME.md",
            "RESUME.md", "CLAUDE.local.md")
SKILL_DIRS = (".claude/skills", ".agents/skills")
LOG_SUFFIXES = (".json", ".jsonl", ".md", ".log", ".txt")
SKIP_DIRS = {"__pycache__", "vendor", "node_modules", ".git", "bin", "worktree"}

state = {}
notes = []


def note(msg):
    notes.append(msg)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    with open(path, "rb") as f:
        return f.read()


def write(path, raw, mode=None):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(raw)
    if mode:
        os.chmod(path, mode)


def backup(path):
    dest = os.path.join(BACKUP, os.path.relpath(path, HOME))
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.copy2(path, dest)


def files_under(root):
    if os.path.isfile(root):
        yield ""
        return
    for d, dirs, names in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in ("__pycache__",))
        for n in sorted(names):
            if ".bak" in n or n.endswith(".pyc") or os.path.islink(os.path.join(d, n)):
                continue
            yield os.path.relpath(os.path.join(d, n), root)


def join(root, rel):
    return os.path.join(root, rel) if rel else root


# ---- one file in, one file out ------------------------------------------

def collect_file(live, repo, template=False, transform=None):
    raw = read(live)
    if transform:
        raw = transform(raw)
    raw, lines = redact.clean_bytes(raw)
    if lines:
        note(f"redacted {len(lines)} line(s) from {os.path.relpath(live, HOME)}")
    if template:
        raw = raw.replace(HOME.encode(), b"__HOME__")
    if os.path.exists(repo):
        have = read(repo)
        if have == raw:
            state[repo] = digest(raw)
            return
        # this machine has not touched it since the last sync, so the repo copy is the newer one
        if state.get(repo) == digest(raw):
            note(f"kept the repo copy (newer than this machine's, run restore): {os.path.relpath(repo, DATA)}")
            return
    if len(raw) > LIMIT:
        note(f"SKIPPED, over 45 MB: {live}")
        return
    write(repo, raw, 0o755 if os.access(live, os.X_OK) else 0o644)
    state[repo] = digest(raw)


def restore_file(repo, live, force, template=False):
    raw = read(repo)
    state_value = digest(raw)
    if template:
        raw = raw.replace(b"__HOME__", HOME.encode())
    if os.path.exists(live):
        have = read(live)
        if have == raw:
            state[repo] = state_value
            return
        if not force:
            note(f"left alone, differs from the repo (use --force): ~/{os.path.relpath(live, HOME)}")
            return
        backup(live)
    write(live, raw, 0o755 if os.access(repo, os.X_OK) else None)
    state[repo] = state_value
    if b"__SECRET__" in raw:
        note(f"fill in the __SECRET__ values by hand: ~/{os.path.relpath(live, HOME)}")


# ---- evidence and usage: append-only logs ---------------------------------

def lines_of(raw):
    return [x for x in raw.decode("utf-8", "replace").split("\n") if x.strip()]


def stamp(line):
    try:
        row = json.loads(line)
        return (str(row.get("t") or row.get("ts") or ""), line)
    except ValueError:
        return ("", line)


def union(*lists):
    return sorted({x for rows in lists for x in rows}, key=stamp)


def text_of(rows):
    return ("\n".join(rows) + "\n").encode() if rows else b""


def evidence(direction):
    live, repo = os.path.join(OFFLOAD, "evidence.jsonl"), os.path.join(LAB, "offload", "evidence.jsonl")
    old_live = read(live) if os.path.exists(live) else b""
    old_repo = read(repo) if os.path.exists(repo) else b""
    rows = union(lines_of(old_repo), lines_of(redact.clean_bytes(old_live)[0]))
    if not rows:
        return
    if direction == "collect":
        write(repo, text_of(rows))
    else:
        rows = union(lines_of(old_repo), lines_of(old_live))
        if set(rows) != set(lines_of(old_live)):
            if old_live:
                backup(live)
            write(live, text_of(rows))


def gz(raw):
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, mtime=0) as f:
        f.write(raw)
    return buf.getvalue()


def usage_files(host=None, others_than=None):
    root = os.path.join(LAB, "usage")
    for h in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        if (host and h != host) or h == others_than or not os.path.isdir(os.path.join(root, h)):
            continue
        for n in sorted(os.listdir(os.path.join(root, h))):
            yield os.path.join(root, h, n)


def usage_rows(paths):
    return [x for p in paths for x in lines_of(gzip.decompress(read(p)))]


def collect_usage():
    live = os.path.join(USAGE, "usage.jsonl")
    if os.path.exists(live):
        elsewhere = set(usage_rows(usage_files(others_than=HOST)))
        months = {}
        for line in lines_of(redact.clean_bytes(read(live))[0]):
            m = re.search(r'"ts": *"(\d{4}-\d{2})', line)
            if m and line not in elsewhere:
                months.setdefault(m.group(1), []).append(line)
        for month, rows in months.items():
            path = os.path.join(LAB, "usage", HOST, month + ".jsonl.gz")
            old = usage_rows([path]) if os.path.exists(path) else []
            if not old or set(rows) - set(old):
                write(path, gz(text_of(union(old, rows))))
    owners = os.path.join(USAGE, "owners.json")
    if os.path.exists(owners):
        collect_file(owners, os.path.join(LAB, "usage", "owners.json"))


def restore_usage(force):
    live = os.path.join(USAGE, "usage.jsonl")
    rows = union(usage_rows(usage_files()))
    if rows:
        old = lines_of(read(live)) if os.path.exists(live) else []
        if not old:
            write(live, text_of(rows), 0o600)
        elif set(rows) - set(old):
            if force:
                backup(live)
                write(live, text_of(union(old, rows)), 0o600)
            else:
                note("left alone: ~/.local/state/claude-usage/usage.jsonl (--force adds the repo's readings to it)")
    owners = os.path.join(LAB, "usage", "owners.json")
    if os.path.exists(owners):
        restore_file(owners, os.path.join(USAGE, "owners.json"), force)


# ---- workboy run logs -----------------------------------------------------

def run_dirs():
    for name in sorted(os.listdir(PROJECTS)) if os.path.isdir(PROJECTS) else []:
        runs = os.path.join(PROJECTS, name, ".git", "workboy", "runs")
        if os.path.isdir(runs) and not os.path.islink(os.path.join(PROJECTS, name)):
            for run in sorted(os.listdir(runs)):
                if os.path.isdir(os.path.join(runs, run)):
                    yield name, run, os.path.join(runs, run)


def log_files(root):
    for d, dirs, names in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
        for n in sorted(names):
            p = os.path.join(d, n)
            if not os.path.islink(p) and (n == "log" or n.endswith(LOG_SUFFIXES)):
                yield p


def collect_run_logs():
    for repo, run, root in run_dirs():
        paths = list(log_files(root))
        if not paths:
            continue
        out = os.path.join(RUN_LOGS, repo, run + ".tar.gz")
        seen = digest(json.dumps([(p, os.path.getsize(p), os.stat(p).st_mtime_ns) for p in paths]).encode())
        if state.get(out) == seen and os.path.exists(out):
            continue
        buf = io.BytesIO()
        hits = 0
        with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tar:
            for p in paths:
                raw, lines = redact.clean_bytes(read(p))
                hits += len(lines)
                info = tarfile.TarInfo(os.path.relpath(p, root))
                info.size, info.mtime, info.mode = len(raw), 0, 0o644
                tar.addfile(info, io.BytesIO(raw))
        packed = gz(buf.getvalue())
        if len(packed) > LIMIT:
            note(f"SKIPPED, over 45 MB even packed: run logs {repo}/{run}")
            continue
        write(out, packed)
        state[out] = seen
        if hits:
            note(f"redacted {hits} line(s) in run logs {repo}/{run}")


# ---- personal per-repo files ------------------------------------------------

def main_repos():
    for name in sorted(os.listdir(PROJECTS)) if os.path.isdir(PROJECTS) else []:
        path = os.path.join(PROJECTS, name)
        if name != "workboy" and not os.path.islink(path) and os.path.isdir(os.path.join(path, ".git")):
            yield name, path


def tracked(repo, rel):
    out = subprocess.run(["git", "-C", repo, "ls-files", "--", rel], capture_output=True, text=True)
    return bool(out.stdout.strip())


def personal_files(repo):
    for rel in PERSONAL:
        p = os.path.join(repo, rel)
        if os.path.isfile(p) and not os.path.islink(p) and os.path.realpath(p) == os.path.join(os.path.realpath(repo), rel) \
                and not tracked(repo, rel):
            yield rel
    for base in SKILL_DIRS:
        root = os.path.join(repo, base)
        if os.path.islink(root) or not os.path.isdir(root):
            continue
        for skill in sorted(os.listdir(root)):
            rel = f"{base}/{skill}"
            if not os.path.islink(os.path.join(repo, rel)) and not tracked(repo, rel):
                for f in files_under(os.path.join(repo, rel)):
                    yield f"{rel}/{f}" if f else rel


def collect_repo_local():
    links = {}
    for name, repo in main_repos():
        for rel in personal_files(repo):
            collect_file(os.path.join(repo, rel), os.path.join(REPO_LOCAL, name, rel), template=True)
        for rel in SKILL_DIRS:
            p = os.path.join(repo, rel)
            if os.path.islink(p):
                links.setdefault(name, {})[rel] = os.readlink(p)
    if links:
        path = os.path.join(REPO_LOCAL, "links.json")
        try:
            links = {**json.loads(read(path)), **links}
        except (OSError, ValueError):
            pass
        write(path, (json.dumps(links, indent=2, sort_keys=True) + "\n").replace(HOME, "__HOME__").encode())


def restore_repo_local(force):
    for name in sorted(os.listdir(REPO_LOCAL)) if os.path.isdir(REPO_LOCAL) else []:
        root = os.path.join(REPO_LOCAL, name)
        if not os.path.isdir(root):
            continue
        repo = os.path.join(PROJECTS, name)
        if not os.path.isdir(os.path.join(repo, ".git")):
            note(f"not cloned yet, personal files not restored: ~/Projects/{name} (run restore again after cloning)")
            continue
        for rel in files_under(root):
            restore_file(os.path.join(root, rel), os.path.join(repo, rel), force, template=True)


# ---- opencode settings without passwords ------------------------------------

def strip_secrets(raw):
    def strip(o):
        if isinstance(o, dict):
            return {k: strip(v) for k, v in o.items()
                    if not re.search(r"pass|token|secret|api.?key|auth|credential", k, re.I)}
        return [strip(x) for x in o] if isinstance(o, list) else o
    return (json.dumps(strip(json.loads(raw)), indent=2) + "\n").encode()


def opencode(direction, force=False):
    repo_dir = os.path.join(LAB, "opencode")
    if direction == "collect":
        for n in sorted(os.listdir(OPENCODE)) if os.path.isdir(OPENCODE) else []:
            if n.endswith(".json"):
                try:
                    collect_file(os.path.join(OPENCODE, n), os.path.join(repo_dir, n), template=True,
                                 transform=strip_secrets)
                except ValueError:
                    note(f"not valid JSON, skipped: ~/.config/opencode/{n}")
        return
    for n in sorted(os.listdir(repo_dir)) if os.path.isdir(repo_dir) else []:
        live = os.path.join(OPENCODE, n)
        # an existing live file holds the password this copy was stripped of: never replace it
        if not os.path.exists(live) and read(os.path.join(repo_dir, n)).strip() != b"{}":
            restore_file(os.path.join(repo_dir, n), live, force, template=True)


def main():
    args = sys.argv[1:]
    force = "--force" in args
    args = [a for a in args if a != "--force"]
    if args not in (["collect"], ["restore"]):
        print(__doc__)
        return 0 if args in (["-h"], ["--help"]) else 2
    try:
        saved = json.loads(read(STATE))
    except (OSError, ValueError):
        saved = {}
    state.update({os.path.join(DATA, k): v for k, v in saved.items()})
    if args == ["collect"]:
        for item in OFFLOAD_ITEMS:
            root = os.path.join(OFFLOAD, item)
            if os.path.exists(root):
                for rel in files_under(root):
                    collect_file(join(root, rel), join(os.path.join(LAB, "offload", item), rel))
        evidence("collect")
        collect_usage()
        collect_run_logs()
        collect_repo_local()
        opencode("collect")
    else:
        for item in OFFLOAD_ITEMS:
            root = os.path.join(LAB, "offload", item)
            if os.path.exists(root):
                for rel in files_under(root):
                    restore_file(join(root, rel), join(os.path.join(OFFLOAD, item), rel), force)
        evidence("restore")
        restore_usage(force)
        restore_repo_local(force)
        opencode("restore", force)
    write(STATE, json.dumps({os.path.relpath(k, DATA): v for k, v in state.items()}, indent=1).encode())
    for n in notes:
        print("  " + n)
    print(f"model-lab {args[0]}: done" + (f" (old files saved in {BACKUP})" if os.path.isdir(BACKUP) else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())

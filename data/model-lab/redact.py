#!/usr/bin/env python3
"""Remove secrets from text before it goes into git. Values are never printed.

  redact.py scan DIR|FILE...     list file:line of anything that looks like a secret; exit 1 if any
  redact.py redact DIR|FILE...   replace them with __SECRET__ in place

Same idea as claude-config/scripts/redact.py (this machine's real secret values), plus token shapes
and SECRET_NAME=value lines as they appear in .env files and diffs. .gz and .tar.gz files are
checked unpacked by `scan` (they are redacted when they are built, see sync.py).
"""
import gzip
import json
import os
import re
import sys
import tarfile
from urllib.parse import unquote, urlsplit

HOME = os.path.expanduser("~")
MARK = "__SECRET__"
NAME = re.compile(r"(token|key|secret|password|passwd|pass|pwd|pat|auth|credential|cookie)", re.I)

TOKENS = [re.compile(p) for p in (
    r"(?<![A-Za-z0-9])sk-(?:ant-|or-v1-|proj-)?[A-Za-z0-9_-]{24,}",
    r"gh[pousr]_[A-Za-z0-9]{30,}",
    r"github_pat_[A-Za-z0-9_]{20,}",
    r"(?<![A-Za-z0-9+/])AKIA[0-9A-Z]{16}(?![A-Za-z0-9+/])",
    r"xox[bp]-[0-9][A-Za-z0-9-]{10,}",
    r"(?<![A-Za-z0-9])AIza[0-9A-Za-z_-]{35}",
    r"(?<![A-Za-z0-9])(?:gsk|csk|nvapi)[_-][A-Za-z0-9_-]{32,}",
    r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----(?:[^-]|\\n)+-----END [A-Z ]*PRIVATE KEY-----",
)]
# group 1 is the value to replace
VALUES = [re.compile(p) for p in (
    r"Bearer +((?=[A-Za-z0-9._~+/-]*[0-9])[A-Za-z0-9._~+/-]{20,}=*)",
    # ENV_STYLE_SECRET=value, also inside diffs and JSON-escaped text
    r"(?<![A-Za-z0-9])[A-Z0-9_]*(?:PASSWORD|PASSWD|SECRET|TOKEN|API_KEY|APP_KEY|ACCESS_KEY|PRIVATE_KEY|_PASS|_PAT|_DSN)"
    r"(?:_[A-Z0-9]+)?=[\"']?((?![$<{(\[*]|__SECRET__|null\b|true\b|false\b|secret\b|password\b|your|change|xxx|\.\.\.)"
    r"[^\s\"'`\\,;&|)]{6,})",
    r"\b[a-z][a-z0-9+.-]*://[^/\s:@\"'`]+:((?!\$|__SECRET__|password@|secret@)[^@\s/\"'`{}<>]{6,})@",
    r"(?<![A-Za-z0-9])(TELESCOPE|PULSE)_[A-Z_]*(?:KEY|TOKEN)=([^\s\"'\\]{6,})",
)]


def live_values():
    vals = set()

    def load(path):
        try:
            with open(path) as f:
                return json.load(f)
        except Exception:
            return {}
    for name in ("settings.json", "settings.local.json"):
        for k, v in (load(os.path.join(HOME, ".claude", name)).get("env") or {}).items():
            if NAME.search(k) and isinstance(v, str):
                vals.add(v)
    try:
        for line in open(os.path.join(HOME, ".config", "offload", "keys.env")):
            m = re.match(r"\s*(?:export\s+)?[A-Za-z_]\w*=(.*)$", line)
            if m:
                vals.add(m.group(1).strip().strip("'\""))
    except OSError:
        pass
    try:
        for line in open(os.path.join(HOME, ".git-credentials")):
            u = urlsplit(line.strip())
            if u.password:
                vals.add(unquote(u.password))
    except OSError:
        pass
    d = load(os.path.join(HOME, ".claude.json"))
    servers = list((d.get("mcpServers") or {}).values())
    for p in (d.get("projects") or {}).values():
        servers += list((p.get("mcpServers") or {}).values())
    for s in servers:
        for section in ("env", "headers"):
            for v in (s.get(section) or {}).values():
                if isinstance(v, str):
                    vals.add(re.sub(r"^(Bearer|Basic|token)\s+", "", v, flags=re.I))

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if isinstance(v, str) and re.search(r"token|password|secret|key$", k, re.I):
                    vals.add(v)
                else:
                    walk(v)
    walk(load(os.path.join(HOME, ".claude", ".credentials.json")))
    for n in ("service.json", "service-prod.json", "cli.json"):
        walk(load(os.path.join(HOME, ".config", "opencode", n)))
    return sorted((v for v in vals if v and len(v) >= 12 and not v.startswith("${") and v != MARK),
                  key=len, reverse=True)


_LIVE = None


def clean(text):
    """(cleaned text, list of line numbers that had a secret)."""
    global _LIVE
    if _LIVE is None:
        _LIVE = live_values()
    spans = []
    for v in _LIVE:
        i = text.find(v)
        while i >= 0:
            spans.append((i, i + len(v)))
            i = text.find(v, i + 1)
    for rx in TOKENS:
        spans += [m.span() for m in rx.finditer(text)]
    for rx in VALUES:
        spans += [m.span(rx.groups) for m in rx.finditer(text)]
    if not spans:
        return text, []
    out, last, lines = [], 0, set()
    for s, e in sorted(spans):
        if s < last:
            last = max(last, e)
            continue
        out.append(text[last:s])
        out.append(MARK)
        lines.add(text.count("\n", 0, s) + 1)
        last = e
    out.append(text[last:])
    return "".join(out), sorted(lines)


def clean_bytes(raw):
    """Same for bytes; binary data is returned unchanged."""
    if b"\0" in raw[:8192]:
        return raw, []
    text, lines = clean(raw.decode("utf-8", "surrogateescape"))
    return (text.encode("utf-8", "surrogateescape") if lines else raw), lines


def walk_files(paths):
    for p in paths:
        if os.path.isfile(p):
            yield p
        for d, dirs, files in os.walk(p):
            dirs[:] = [x for x in dirs if x not in (".git", "__pycache__")]
            for f in sorted(files):
                q = os.path.join(d, f)
                if not os.path.islink(q):
                    yield q


def members(path):
    """(label, bytes) for a file, unpacking .gz and .tar.gz."""
    if path.endswith(".tar.gz"):
        with tarfile.open(path) as t:
            for m in t:
                if m.isfile():
                    yield f"{path}!{m.name}", t.extractfile(m).read()
    elif path.endswith(".gz"):
        with gzip.open(path) as f:
            yield path, f.read()
    else:
        with open(path, "rb") as f:
            yield path, f.read()


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("scan", "redact"):
        print(__doc__)
        return 2
    mode, hits = sys.argv[1], 0
    me = os.path.abspath(__file__)
    for path in walk_files(sys.argv[2:]):
        if os.path.abspath(path) == me:
            continue
        packed = path.endswith(".gz")
        for label, raw in members(path):
            new, lines = clean_bytes(raw)
            for n in lines:
                print(f"  {label}:{n}")
            hits += len(lines)
            if lines and mode == "redact" and not packed:
                with open(path, "wb") as f:
                    f.write(new)
    print(f"{hits} line(s) {'redacted' if mode == 'redact' else 'with a likely secret'}")
    return 1 if hits and mode == "scan" else 0


if __name__ == "__main__":
    sys.exit(main())

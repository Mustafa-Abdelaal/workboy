"""Which rule files go with which paths: the one place workboy decides what an agent must read before it edits or
reviews code in a repo.

A repo's rule list comes from, in this order:

1. [rules] in the repo's settings file (data/repos/<name>.toml, else `.workboy.toml`; repoconfig.where):

       [rules]
       index = "docs/rules/index.md"        # optional: also read this markdown rules index (format below)
       always = ["docs/rules/general.md"]   # read for any change
       [rules.paths]                         # rule file = path tokens (repo-relative globs)
       "docs/rules/tests.md" = ["tests/**", "!tests/e2e/**"]
       "docs/rules/exemplars.md" = ["new:app/**/*.php"]
       [rules.words]                         # rule file = words; a changed file whose text holds one pulls it in
       "docs/rules/transactions-locking.md" = ["DB::transaction", "lockForUpdate"]

2. else the repo's rules index (`[review].rules_index`, default docs/rules/index.md) when its rule table has a
   **Paths** column. The first cell links the rule file (relative to the index); the Paths cell holds backticked
   path tokens; an optional **Words** column holds backticked words:

       | File | Load when the change touches | Paths | Words |
       |---|---|---|---|
       | [`general.md`](general.md) | any code at all | `always` | |
       | [`tests.md`](tests.md) | anything under `tests/` except E2E | `tests/**` `!tests/e2e/**` | |

Path tokens: `glob` (`**` any folders, `*` within one name, a trailing `/` means everything below), `!glob` (never
for paths matching it), `new:glob` (only for files the change adds), `always`.

No list (no [rules], no index with a Paths column, or a [rules] table that yields no rule files): `rules_for`
returns None and callers keep their old behaviour. `always` rule files are returned even when no path is given.

Paths to match come in two sorts: files a change touched (`paths`, with `added` the new ones), and `scope`, the
files or folders a piece of work may touch before anything is written. A folder in the scope matches a glob when the
glob could match a file below it; globs that start with `**` (name patterns such as `**/*Sync*`) only match files.

Run `python3 rulemap.py <repo> [path ...]` to see a repo's list, its warnings, and the rule files for some paths.
"""

import os
import re
import subprocess
import sys

import repoconfig

DEFAULT_INDEX = "docs/rules/index.md"
MAX_READ = 1_000_000          # bigger files are not searched for words


# ---------------------------------------------------------------- globs

def glob_re(pat):
    if pat.endswith("/"):
        pat += "**"
    out, i = "", 0
    while i < len(pat):
        if pat.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif pat.startswith("**", i):
            out, i = out + ".*", i + 2
        elif pat[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif pat[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(pat[i]), i + 1
    return re.compile("^" + out + "$")


def glob_match(pat, path):
    return bool(glob_re(pat).match(path))


def could_match_below(pat, folder):
    """Could the glob match some file below `folder` ("app/Models/")? Globs starting with `**` never do (see above)."""
    if pat.startswith("**"):
        return False
    gs = (pat[:-1] + "/**" if pat.endswith("/") else pat).split("/")
    ds = [d for d in folder.strip("/").split("/") if d]

    def rec(i, j):
        if j == len(ds):
            return i < len(gs)
        if i == len(gs):
            return False
        if gs[i] == "**":
            return rec(i + 1, j) or rec(i, j + 1)
        return bool(glob_re(gs[i].replace("**", "*")).match(ds[j])) and rec(i + 1, j + 1)
    return rec(0, 0)


def covers_folder(pat, folder):
    """Does the glob match everything below `folder` (so a `!glob` rules the whole folder out)?"""
    base = pat[:-1] if pat.endswith("/") else (pat[:-3] if pat.endswith("/**") else None)
    if base is None:
        return False
    d = folder.rstrip("/")
    return glob_match(base, d) or glob_match(base + "/**", d)


# ---------------------------------------------------------------- reading a list

def _new_rule(file):
    return {"file": file, "always": False, "globs": [], "exclude": [], "new": [], "words": []}


def add_tokens(rule, tokens, warnings, where):
    for t in tokens:
        t = t.strip()
        if not t:
            continue
        if t.lower() == "always":
            rule["always"] = True
        elif t.startswith("!") and len(t) > 1:
            rule["exclude"].append(t[1:])
        elif t.startswith("new:") and len(t) > 4:
            rule["new"].append(t[4:])
        elif re.search(r"\s", t):
            warnings.append(f"{where}: '{t}' is not a path glob (it has spaces); ignored")
        else:
            rule["globs"].append(t)


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse_index(text, index_rel):
    """(rules, warnings) from a markdown rules index whose table has a "Paths" column, or (None, [note]) when it has
    none. Rule file names are made repo-relative (relative to the index's folder)."""
    base = os.path.dirname(index_rel)
    rules, warnings = [], []
    cols = None
    for n, line in enumerate((text or "").splitlines(), 1):
        s = line.strip()
        if not s.startswith("|"):
            if cols is not None and rules:
                break
            cols = None
            continue
        cells = _cells(s)
        if cols is None:
            low = [c.lower().strip("* ") for c in cells]
            if "paths" in low:
                cols = {"paths": low.index("paths"), "words": low.index("words") if "words" in low else None}
            continue
        if all(re.match(r"^:?-{2,}:?$", c) for c in cells if c):
            continue
        m = (re.search(r"\]\(([^)\s]+\.md)\)", cells[0]) or re.search(r"`([^`]+\.md)`", cells[0])
             or re.search(r"([\w./-]+\.md)", cells[0]))
        if not m:
            warnings.append(f"{index_rel} line {n}: no rule file in the first cell; row ignored")
            continue
        rule = _new_rule(os.path.normpath(os.path.join(base, m.group(1))))
        cell = cells[cols["paths"]] if cols["paths"] < len(cells) else ""
        toks = re.findall(r"`([^`]+)`", cell)
        rest = re.sub(r"`[^`]*`", " ", cell)
        if re.search(r"\balways\b", rest, re.I):
            toks.append("always")
            rest = re.sub(r"\balways\b", " ", rest, flags=re.I)
        if re.sub(r"[\s,;]+", "", rest):
            warnings.append(f"{index_rel} line {n}: text outside backticks in the Paths cell ignored: '{rest.strip()}'")
        add_tokens(rule, toks, warnings, f"{index_rel} line {n}")
        if cols["words"] is not None and cols["words"] < len(cells):
            rule["words"] += [w for w in re.findall(r"`([^`]+)`", cells[cols["words"]]) if w.strip()]
        if not (rule["always"] or rule["globs"] or rule["new"] or rule["words"]):
            warnings.append(f"{index_rel} line {n}: {rule['file']} has no paths or words, so it is never picked")
        rules.append(rule)
    if cols is None and not rules:
        return None, [f"{index_rel} has no rule table with a \"Paths\" column"]
    return rules, warnings


def _merge(rules, rule):
    for r in rules:
        if r["file"] == rule["file"]:
            r["always"] = r["always"] or rule["always"]
            for k in ("globs", "exclude", "new", "words"):
                r[k] += [x for x in rule[k] if x not in r[k]]
            return
    rules.append(rule)


def _read_index(repo_dir, index_rel):
    p = os.path.join(repo_dir, index_rel)
    if not os.path.isfile(p):
        return None, [f"no rules index at {index_rel}"]
    try:
        with open(p, errors="replace") as f:
            return parse_index(f.read(), index_rel)
    except OSError as e:
        return None, [f"could not read {index_rel}: {e}"]


def load(repo_dir):
    """The repo's rule list: {"source", "rules": [{file, always, globs, exclude, new, words}], "warnings"}, or None
    when the repo has none. A broken settings file counts as no list (the warning is lost; `rulemap.py` shows it)."""
    try:
        cfg = repoconfig.load(repo_dir) or {}
    except repoconfig.ConfigError:
        return None
    rc = cfg.get("rules")
    if rc:
        rules, warnings = [], list(rc.get("warnings") or [])
        name = repoconfig.label(cfg)
        source = name + " [rules]"
        if rc.get("index"):
            got, w = _read_index(repo_dir, rc["index"])
            warnings += w
            for r in got or []:
                _merge(rules, r)
            source += f" + {rc['index']}"
        for f in rc.get("always", []):
            r = _new_rule(os.path.normpath(f))
            r["always"] = True
            _merge(rules, r)
        for f, toks in (rc.get("paths") or {}).items():
            r = _new_rule(os.path.normpath(f))
            add_tokens(r, toks, warnings, f"{name} rules.paths")
            _merge(rules, r)
        for f, words in (rc.get("words") or {}).items():
            r = _new_rule(os.path.normpath(f))
            r["words"] = list(words)
            _merge(rules, r)
        if not rules:
            print(f"warning: {name} [rules] for {repo_dir} gives no rule files ("
                  + ("; ".join(warnings) or "the table is empty") + "); the old rule matching is used", file=sys.stderr)
            return None
        return {"source": source, "rules": rules, "warnings": warnings}
    index_rel = (cfg.get("review") or {}).get("rules_index") or DEFAULT_INDEX
    rules, warnings = _read_index(repo_dir, index_rel)
    if rules is None:
        return None
    return {"source": index_rel, "rules": rules, "warnings": warnings}


# ---------------------------------------------------------------- matching

def _is_folder(repo_dir, p):
    return p.endswith("/") or os.path.isdir(os.path.join(repo_dir, p))


def _file_reasons(rule, path, is_new, read):
    if any(glob_match(x, path) for x in rule["exclude"]):
        return []
    out = [f"`{path}` matches `{g}`" for g in rule["globs"] if glob_match(g, path)][:1]
    if not out and is_new:
        out = [f"`{path}` is new and matches `{g}`" for g in rule["new"] if glob_match(g, path)][:1]
    if not out and rule["words"] and read:
        text = read(path)
        if text:
            out = [f"`{path}` contains `{w}`" for w in rule["words"] if w in text][:1]
    return out


def _folder_reasons(rule, folder):
    if any(covers_folder(x, folder) for x in rule["exclude"]):
        return []
    out = [f"`{folder}` holds files matching `{g}`" for g in rule["globs"] if could_match_below(g, folder)][:1]
    if not out:
        out = [f"if you add a file in `{folder}` matching `{g}`" for g in rule["new"] if could_match_below(g, folder)][:1]
    return out


def rules_for(repo_dir, paths=(), added=(), scope=(), read=None, rule_list=None):
    """The rule files for a piece of work, or None when the repo has no rule list.

    paths: files a change touched (repo-relative); added: those of them that are new; scope: files or folders the
    work may touch (a folder ends in "/" or exists in the repo); read(path) -> text or None, for word matching.
    Returns [{"file", "reasons": [...], "paths": [...]}] in list order, each reason saying why it matched."""
    rl = rule_list if rule_list is not None else load(repo_dir)
    if rl is None:
        return None
    added = set(added or ())
    items = [(p, "file", p in added) for p in dict.fromkeys(p for p in paths or () if p)]
    items += [(p, "folder" if _is_folder(repo_dir, p) else "planned", False) for p in dict.fromkeys(scope or ()) if p]
    out = []
    for rule in rl["rules"]:
        reasons, matched = [], []
        if rule["always"]:
            reasons.append("always")
            matched = [p for p, _, _ in items]
        for p, sort, is_new in items:
            if sort == "folder":
                why = _folder_reasons(rule, p)
            elif sort == "planned":
                why = _file_reasons(rule, p, False, None) or \
                    [f"if you add `{p}` (it matches `{g}`)" for g in rule["new"] if glob_match(g, p)][:1]
            else:
                why = _file_reasons(rule, p, is_new, read)
            if why:
                reasons += why
                if p not in matched:
                    matched.append(p)
        if reasons:
            out.append({"file": rule["file"], "reasons": reasons, "paths": matched})
    return out


def file_reader(repo_dir):
    """read(path) for rules_for: the file's text, or None when missing or too big."""
    def read(path):
        p = os.path.join(repo_dir, path)
        try:
            if os.path.getsize(p) > MAX_READ:
                return None
            with open(p, errors="replace") as f:
                return f.read()
        except OSError:
            return None
    return read


def brief_lines(matches, limit=3):
    """Markdown bullets for an agent's brief: one per rule file with its first reasons."""
    out = []
    for m in matches:
        rs = m["reasons"]
        more = f" (and {len(rs) - limit} more)" if len(rs) > limit else ""
        out.append(f"- `{m['file']}`: " + "; ".join(rs[:limit]) + more)
    return out


# ---------------------------------------------------------------- checking a list

def repo_files(repo_dir):
    p = subprocess.run(["git", "-C", repo_dir, "ls-files"], text=True, capture_output=True)
    return [x for x in p.stdout.splitlines() if x] if p.returncode == 0 else []


def check(repo_dir, rule_list=None, files=None):
    """Warnings about a rule list: the loader's warnings, rule files that do not exist, globs that match no file."""
    rl = rule_list if rule_list is not None else load(repo_dir)
    if rl is None:
        return []
    files = repo_files(repo_dir) if files is None else files
    out = list(rl["warnings"])
    for r in rl["rules"]:
        if not os.path.isfile(os.path.join(repo_dir, r["file"])):
            out.append(f"{r['file']}: the rule file does not exist")
        for g in r["globs"] + r["new"] + r["exclude"]:
            if not any(glob_match(g, f) for f in files):
                out.append(f"{r['file']}: `{g}` matches no file in the repo")
    return out


def main(argv):
    if not argv:
        print("usage: python3 rulemap.py <repo> [path or folder/ ...]", file=sys.stderr)
        return 2
    repo, paths = argv[0], argv[1:]
    rl = load(repo)
    if rl is None:
        print("no rule list (no [rules] in the repo's settings file, no rules index with a Paths column)")
        return 1
    print(f"rule list: {rl['source']}, {len(rl['rules'])} rule files")
    for w in check(repo, rl):
        print(f"warning: {w}")
    if paths:
        files = [p for p in paths if not _is_folder(repo, p)]
        folders = [p for p in paths if _is_folder(repo, p)]
        for m in rules_for(repo, paths=files, scope=folders, read=file_reader(repo), rule_list=rl):
            print("\n".join(brief_lines([m], limit=99)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

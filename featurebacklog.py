"""A feature's own small backlog: where the owner drops todos and findings while working on a feature.

The file is `data/plans/<repo>/<feature>/BACKLOG.md`, next to the feature's queue and plan files. One line per item:

    - [ ] <text> (size: S|M|L|XL) [source: <where it came from>]      open (size and source are optional)
    - [x] <text> ...                                                   done by hand, never moved
    - [moved] <text> ...                                               copied to the main backlog already

When the feature is finished, `transfer(repo, feature)` appends every open item to the main backlog
(`data/backlog/BACKLOG.md`) as `- [ ] <repo>: <text>. From feature <feature>. (size: ..) [status: todo]`, then marks
those lines `[moved]` in the feature file. Running it again moves nothing: a `[moved]` line is never copied, and a line
that already sits in the main backlog is not added twice (covers a crash between the two writes). Both files are
replaced atomically (temp file, then rename). No prompts: other commands may call `transfer` directly.
"""

import fcntl
import hashlib
import os
import re
import tempfile
import threading

import runstatus

NAME = "BACKLOG.md"
SIZES = ("S", "M", "L", "XL")
DEFAULT_SIZE = "M"           # the main backlog requires a size; an unsized feature item gets this when it moves
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
ITEM_RE = re.compile(r"^- \[( |x|moved)\] (.*)$")
SIZE_RE = re.compile(r"\s*\(size: (S|M|L|XL)\)")
SOURCE_RE = re.compile(r"\s*\[source: ([^\]]*)\]")
HEADER = """# Feature backlog: {repo} / {feature}

> Todos and findings to do later, dropped here while working on the feature. When the feature is finished,
> `workboy backlog transfer {repo} {feature}` appends the open ones to the main backlog and marks them `[moved]`.
> Line: `- [ ] <text> (size: S|M|L|XL) [source: <where it came from>]`. `[x]` = done, `[moved]` = already transferred.

## Items
"""
_LOCK = threading.Lock()


class BacklogError(Exception):
    pass


def check_name(kind, value):
    if not isinstance(value, str) or not NAME_RE.match(value):
        raise BacklogError(f"bad {kind} name {value!r}: use letters, digits, dot, dash or underscore")
    return value


def data_root(root=None):
    return root or runstatus.data_dir()


def path_of(repo, feature, root=None):
    return os.path.join(data_root(root), "plans", check_name("repo", repo), check_name("feature", feature), NAME)


def main_path(root=None):
    return os.path.join(data_root(root), "backlog", "BACKLOG.md")


def _read(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return None


def _write(path, text):
    """Atomic: a temp file in the same folder, then a rename over the real file."""
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    mode = os.stat(path).st_mode & 0o777 if os.path.exists(path) else 0o644
    fd, tmp = tempfile.mkstemp(prefix=".backlog-", suffix=".tmp", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


class _Locked:
    """One writer at a time: a thread lock, and a flock on a file next to the feature backlog (other processes)."""
    def __init__(self, path):
        self.path = os.path.join(os.path.dirname(path), ".backlog.lock")

    def __enter__(self):
        _LOCK.acquire()
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        self.f = open(self.path, "w")
        fcntl.flock(self.f, fcntl.LOCK_EX)

    def __exit__(self, *exc):
        fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()
        _LOCK.release()


def item_id(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]


def parse(text):
    """The items of a feature backlog: dicts with state (open|done|moved), text, size, source, id, and the raw line."""
    items = []
    for line in (text or "").splitlines():
        m = ITEM_RE.match(line)
        if not m:
            continue
        body = m.group(2)
        size = SIZE_RE.search(body)
        src = SOURCE_RE.search(body)
        plain = SOURCE_RE.sub("", SIZE_RE.sub("", body)).strip()
        items.append({"state": {" ": "open", "x": "done", "moved": "moved"}[m.group(1)], "text": plain,
                      "size": size.group(1) if size else None, "source": src.group(1).strip() if src else None,
                      "id": item_id(plain), "line": line})
    return items


def _fmt(mark, text, size, source):
    return f"- [{mark}] {text}" + (f" (size: {size})" if size else "") + (f" [source: {source}]" if source else "")


def _clean(s):
    return " ".join(str(s).split())


def list_items(repo, feature, root=None):
    return parse(_read(path_of(repo, feature, root)))


def add(repo, feature, text, size=None, source=None, root=None):
    """Append an open item (the file is made when missing). Returns the item. An identical open item is not added twice
    (it is returned as is)."""
    path = path_of(repo, feature, root)
    text = _clean(text or "")
    if not text:
        raise BacklogError("the item text is empty")
    text = re.sub(r"\s*\((?:size: (?:S|M|L|XL))\)|\s*\[source: [^\]]*\]", "", text).strip() or text
    if size is not None:
        size = str(size).upper()
        if size not in SIZES:
            raise BacklogError(f"size must be one of {', '.join(SIZES)}")
    source = _clean(source).replace("]", ")") if source else None
    with _Locked(path):
        cur = _read(path)
        if cur is None:
            cur = HEADER.format(repo=repo, feature=feature)
        for it in parse(cur):
            if it["state"] == "open" and it["text"] == text:
                return it
        if cur and not cur.endswith("\n"):
            cur += "\n"
        line = _fmt(" ", text, size, source)
        _write(path, cur + line + "\n")
    return parse(line)[0]


def _mark(text, ident, mark):
    out, hit = [], None
    for line in text.split("\n"):
        m = ITEM_RE.match(line)
        if m and hit is None and m.group(1) == " " and parse(line)[0]["id"] == ident:
            line = f"- [{mark}] " + m.group(2)
            hit = parse(line)[0]
        out.append(line)
    return "\n".join(out), hit


def done(repo, feature, ident, root=None):
    """Mark the open item with this id (see `id` in list_items) done. Returns it, or raises when no open item has it."""
    path = path_of(repo, feature, root)
    with _Locked(path):
        cur = _read(path)
        if cur is None:
            raise BacklogError(f"no backlog for {repo}/{feature}")
        new, hit = _mark(cur, ident, "x")
        if hit is None:
            raise BacklogError(f"no open item {ident!r} in {repo}/{feature}")
        _write(path, new)
    return hit


def main_line(repo, feature, it):
    text = it["text"].rstrip(".")
    note = f"From feature {feature}" + (f" ({it['source']})" if it["source"] else "")
    return f"- [ ] {repo}: {text}. {note}. (size: {it['size'] or DEFAULT_SIZE}) [status: todo]"


def transfer(repo, feature, root=None):
    """Append the open items to the main backlog and mark them [moved]. Returns the list of main-backlog lines added
    (empty when nothing was open, or on a second run). Never prompts."""
    path = path_of(repo, feature, root)
    mpath = main_path(root)
    with _Locked(path):
        cur = _read(path)
        if cur is None:
            raise BacklogError(f"no backlog for {repo}/{feature}")
        main = _read(mpath)
        if main is None:
            raise BacklogError(f"the main backlog {mpath} does not exist")
        existing = set(main.splitlines())
        added, out = [], []
        for line in cur.split("\n"):
            m = ITEM_RE.match(line)
            if m and m.group(1) == " ":
                it = parse(line)[0]
                ml = main_line(repo, feature, it)
                if ml not in existing:
                    added.append(ml)
                    existing.add(ml)
                line = "- [moved] " + m.group(2)
            out.append(line)
        if added:
            _write(mpath, main + ("" if main.endswith("\n") else "\n") + "\n".join(added) + "\n")
        if "\n".join(out) != cur:
            _write(path, "\n".join(out))
    return added


def features(root=None):
    """Every feature folder under data/plans/<repo>/<feature>/ with its counts: [{repo, feature, open, done, moved}]."""
    base = os.path.join(data_root(root), "plans")
    out = []
    try:
        repos = sorted(os.listdir(base))
    except OSError:
        return out
    for repo in repos:
        rd = os.path.join(base, repo)
        if not NAME_RE.match(repo) or not os.path.isdir(rd):
            continue
        for feat in sorted(os.listdir(rd)):
            if not NAME_RE.match(feat) or not os.path.isdir(os.path.join(rd, feat)):
                continue
            items = parse(_read(os.path.join(rd, feat, NAME)))
            c = {s: sum(1 for i in items if i["state"] == s) for s in ("open", "done", "moved")}
            out.append({"repo": repo, "feature": feat, **c, "has_backlog": os.path.exists(os.path.join(rd, feat, NAME))})
    return out


# ---------------------------------------------------------------- command line (called from workboy.py)

def cmd_add(args, profile=None):
    try:
        it = add(args.repo, args.feature, args.text, size=args.size, source=args.source)
    except BacklogError as e:
        import workboy as fm
        raise fm.WorkboyError(str(e))
    print(f"added to {args.repo}/{args.feature}: {it['text']}")
    return 0


def cmd_list(args, profile=None):
    import workboy as fm
    try:
        if args.repo and args.feature:
            pairs = [(args.repo, args.feature)]
        elif args.repo or args.feature:
            raise BacklogError("give both the repo and the feature, or neither")
        else:
            pairs = [(f["repo"], f["feature"]) for f in features() if f["has_backlog"]]
        if not pairs:
            print("no feature backlogs yet")
        for repo, feat in pairs:
            items = list_items(repo, feat)
            print(f"{repo}/{feat}: {sum(1 for i in items if i['state'] == 'open')} open")
            for i in items:
                mark = {"open": "[ ]", "done": "[x]", "moved": "[moved]"}[i["state"]]
                print(f"  {mark} {i['text']}" + (f" (size: {i['size']})" if i["size"] else "")
                      + (f" [source: {i['source']}]" if i["source"] else ""))
    except BacklogError as e:
        raise fm.WorkboyError(str(e))
    return 0


def cmd_transfer(args, profile=None):
    import workboy as fm
    try:
        added = transfer(args.repo, args.feature)
    except BacklogError as e:
        raise fm.WorkboyError(str(e))
    if not added:
        print(f"nothing to move from {args.repo}/{args.feature} (no open items)")
    for line in added:
        print("moved: " + line)
    return 0


def add_parser(sub):
    b = sub.add_parser("backlog", help="a feature's own backlog; transfer moves the open items to the main backlog"
                       ).add_subparsers(dest="cmd", required=True)
    a = b.add_parser("add", help="add an item to a feature's backlog")
    a.add_argument("repo")
    a.add_argument("feature")
    a.add_argument("text")
    a.add_argument("--size", choices=SIZES)
    a.add_argument("--source", help="where it came from, for example a review finding")
    a.set_defaults(fn=cmd_add)
    ls = b.add_parser("list", help="the items of one feature, or of every feature that has a backlog")
    ls.add_argument("repo", nargs="?")
    ls.add_argument("feature", nargs="?")
    ls.set_defaults(fn=cmd_list)
    t = b.add_parser("transfer", help="append the open items to the main backlog and mark them [moved]")
    t.add_argument("repo")
    t.add_argument("feature")
    t.set_defaults(fn=cmd_transfer)

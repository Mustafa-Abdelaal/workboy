"""`workboy review`, parts 3a and 3b: the owner's verdicts, evidence from rejected findings and settlements, posting
approved findings, and replying on (and resolving) the old threads this tool posted.

    workboy review verdicts <key> [--date YYYY-MM-DD]      read the verdicts; rejected findings add offload evidence
    workboy review post <key> [--date YYYY-MM-DD] [--dry-run]

The owner fills each finding's `Verdict: approve | reject · reason:` line in REVIEW-<date>.md. The untouched template,
or anything unclear, is pending. Rejected findings add one `offload evidence add` line each against the model that
wrote them (verdicts.json remembers which did, so a re-run never adds a line twice). `post` prints every comment, asks
once for a typed `yes`, then posts each approved finding as an inline thread at the line it has in the PR's own source
commit (the review worktree merged the target in, so lines can differ). posted.json remembers every post, so a finding
is never posted twice, and a failed run posts only the rest when run again. Each new thread goes into RECORD.md.

Part 3b: a rerun of `review run` settles the PR's open threads (T1, T2 ... in REVIEW-<date>.md). Approved settlements
of threads this tool posted are sent by the same `post`, after the same single yes: a reply in plain language, then
for a fixed one the thread is resolved. Every reply and status change goes through `thread_action`, which re-reads the
thread live and refuses a thread this tool did not post. Each reply carries a hidden `workboy-reply` marker, so a
thread is never replied to twice for one review date.
"""

import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

import review as rv
import runstatus

EVIDENCE_CATEGORY = "pr-review"        # a key of ~/.config/offload/categories.json
NOTE_WORDS = 12
REVIEW_RE = re.compile(r"^REVIEW-(\d{4}-\d{2}-\d{2})(?:-(\d+))?\.md$")
HEADING_RE = re.compile(r"^#{2,4}\s+\W*([FT]\d+)\b", re.I)   # F: findings, T: settled old threads
AUTHOR = "workboy"


class PostError(rv.ReviewError):
    pass


def now_iso():
    return rv.now_iso()


# ---------------------------------------------------------------- which review

def review_files(dir_):
    """REVIEW-<date>[-n].md names that have their .json, oldest first."""
    out = []
    for name in os.listdir(dir_) if os.path.isdir(dir_) else []:
        m = REVIEW_RE.match(name)
        if m and os.path.isfile(os.path.join(dir_, name[:-3] + ".json")):
            out.append(((m.group(1), int(m.group(2) or 1)), name))
    return [n for _, n in sorted(out)]


def pick_review(dir_, date=None):
    """The newest review, or the newest of `date` (YYYY-MM-DD, or a full REVIEW file name)."""
    names = review_files(dir_)
    if date:
        names = [n for n in names if n == date or n[:-3] == date or REVIEW_RE.match(n).group(1) == date]
    if not names:
        raise PostError(f"no REVIEW-{date or '<date>'}.md with its .json in {dir_}")
    return names[-1]


# ---------------------------------------------------------------- verdicts

def parse_verdict_line(text):
    """(decision, reason) from one `Verdict:` line. decision: approve, reject, pending (template or blank) or
    unreadable (something written that is not clearly one of them)."""
    t = re.sub(r"[*_`]", "", text or "").strip()
    t = re.sub(r"^[>\-+\s]*", "", t)
    m = re.match(r"(?i)verdict\s*:?\s*(.*)$", t)
    if not m:
        return "unreadable", ""
    rest = m.group(1).strip()
    r = re.search(r"(?i)\breason\s*[:=\-]?\s*(.*)$", rest)
    reason = r.group(1).strip() if r else ""
    head = rest[:r.start()] if r else rest
    words = [w for w in re.split(r"[\s·|/,;:\-–—]+", head.lower()) if w]
    approve = any(w in ("approve", "approved", "approves") for w in words)
    reject = any(w in ("reject", "rejected", "rejects") for w in words)
    other = [w for w in words if w not in ("approve", "approved", "approves", "reject", "rejected", "rejects", "or")]
    if approve and reject:
        return "pending", reason            # the template's "approve | reject", untouched or with only a reason
    if not words:
        return "pending", reason
    if other or not (approve or reject):
        return "unreadable", reason
    return ("approve" if approve else "reject"), reason


VERDICT_LINE_RE = re.compile(r"(?i)^[>\-+\s]*[*_`]*\s*verdict\b")   # the line parse_verdicts reads in a section
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")


def fenced(lines):
    """The indexes of the lines inside fenced code blocks (``` or ~~~, the fence lines included). Nothing in there is a
    heading or a Verdict line: a fix's code such as `verdict = compute()` or `# comment` is code, not the review."""
    out, fence = set(), None
    for i, line in enumerate(lines):
        m = FENCE_RE.match(line)
        if fence is None:
            if m and not (m.group(1)[0] == "`" and "`" in line[m.end():]):
                fence = m.group(1)
                out.add(i)
            continue
        out.add(i)
        if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not line[m.end():].strip():
            fence = None
    return out


def parse_verdicts(md_text, labels):
    """{label: {"verdict", "reason", "line"}} for every label; "missing" when its section has no Verdict line,
    "unreadable" when the section holds verdict lines that disagree. Lines in fenced code blocks are skipped."""
    sections, cur = {}, None
    all_lines = md_text.splitlines()
    code = fenced(all_lines)
    for i, line in enumerate(all_lines):
        if i in code:
            continue
        m = HEADING_RE.match(line)
        if m:
            cur = m.group(1).upper()
            sections.setdefault(cur, [])
            continue
        if re.match(r"^#{1,3}\s", line):
            cur = None                   # a later section (rule notes, cost table) belongs to no finding
            continue
        if cur and VERDICT_LINE_RE.match(line):
            sections[cur].append(line.strip())
    out = {}
    for label in labels:
        lines = sections.get(label)
        if not lines:
            out[label] = {"verdict": "missing", "reason": "", "line": None}
            continue
        parsed = [parse_verdict_line(x) for x in lines]
        decisions = {d for d, _ in parsed}
        if len(decisions) > 1:
            out[label] = {"verdict": "unreadable", "reason": "", "line": " / ".join(lines)}
            continue
        d, reason = parsed[-1]
        out[label] = {"verdict": d, "reason": reason, "line": lines[-1]}
    return out


def load_review(dir_, name):
    with open(os.path.join(dir_, name), errors="replace") as f:
        md = f.read()
    with open(os.path.join(dir_, name[:-3] + ".json")) as f:
        data = json.load(f)
    return md, data


def settlements_of(data):
    """{T label: settlement} for the settled threads the owner gives a verdict on: this tool's threads, settled."""
    return {s["id"]: s for s in data.get("settlements") or []
            if isinstance(s, dict) and s.get("id") and s.get("ours") and s.get("status") in REPLY_STATUSES}


def read_verdicts(dir_, name):
    """(review json, findings by label, verdicts by label). The verdicts also hold the settlements' T labels."""
    md, data = load_review(dir_, name)
    findings = {f["id"]: f for f in data.get("findings") or [] if isinstance(f, dict) and f.get("id")}
    return data, findings, parse_verdicts(md, list(findings) + list(settlements_of(data)))


def verdict_lines(verdicts):
    """Plain lines for the owner: what is approved, rejected, pending, and what could not be read."""
    groups = {}
    for label, v in verdicts.items():
        groups.setdefault(v["verdict"], []).append(label)
    words = {"approve": "approved (will be posted)", "reject": "rejected (not posted)", "pending": "no verdict yet (not posted)",
             "missing": "no Verdict line found (not posted; add `Verdict: approve · reason: ...`)",
             "unreadable": "Verdict line could not be read (not posted; write approve or reject)"}
    return [f"{words[k]}: {', '.join(groups[k])}" for k in ("approve", "reject", "pending", "missing", "unreadable") if k in groups]


def verdict_text(decision, reason):
    """The one `Verdict:` line for a decision (approve or reject) and a reason, folded onto one line."""
    if decision not in ("approve", "reject"):
        raise PostError(f"a verdict is approve or reject, not {decision!r}")
    reason = " ".join((reason or "").split())
    return f"Verdict: {decision} · reason: {reason}".rstrip()


def set_verdict_text(md_text, label, decision, reason):
    """md_text with the section of `label` (F1, T2 ...) holding exactly one Verdict line: the section's last Verdict
    line is replaced, any earlier ones are dropped (two lines that disagree would read as unreadable), and a section
    without one gets it at its end. Sections are cut the way parse_verdicts cuts them, and lines in fenced code blocks
    are never touched."""
    label = (label or "").upper()
    if not re.match(r"^[FT]\d+$", label):
        raise PostError(f"bad finding label {label!r}")
    new = verdict_text(decision, reason)
    lines = md_text.split("\n")
    code = fenced(lines)
    start = None
    for i, line in enumerate(lines):
        m = HEADING_RE.match(line) if i not in code else None
        if m and m.group(1).upper() == label:
            start = i
            break
    if start is None:
        raise PostError(f"no section for {label} in the review file")
    end = len(lines)
    for i in range(start + 1, len(lines)):
        if i not in code and (HEADING_RE.match(lines[i]) or re.match(r"^#{1,3}\s", lines[i])):
            end = i
            break
    hits = [i for i in range(start + 1, end) if i not in code and VERDICT_LINE_RE.match(lines[i])]
    if hits:
        lines[hits[-1]] = new
        for i in reversed(hits[:-1]):
            del lines[i]
    else:
        last = end
        while last > start + 1 and not lines[last - 1].strip():
            last -= 1
        lines[last:last] = ["", new]
    return "\n".join(lines)


def set_verdict(dir_, name, label, decision, reason):
    """Write the owner's verdict for one finding or settlement into REVIEW-<date>.md (atomically); returns the verdict
    parse_verdicts now reads back for that label."""
    if not REVIEW_RE.match(name or "") or name not in review_files(dir_):
        raise PostError(f"no review file {name!r} with its .json in {dir_}")
    path = os.path.join(dir_, name)
    with open(path, errors="replace") as f:
        md = f.read()
    md = set_verdict_text(md, label, decision, reason)
    d = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(prefix=".review-", suffix=".tmp", dir=d)
    try:
        with os.fdopen(fd, "w") as f:
            f.write(md)
        os.chmod(tmp, os.stat(path).st_mode & 0o777)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return parse_verdicts(md, [label.upper()])[label.upper()]


# ---------------------------------------------------------------- evidence from rejected findings

def short_model(m):
    m = str(m or "").lower()
    for k in ("opus", "sonnet", "haiku"):
        if k in m:
            return k
    return m


def evidence_note(reason):
    words = re.sub(r"\s+", " ", reason or "").strip().split(" ")
    words = [w for w in words if w]
    if not words:
        return "rejected by the owner, no reason given"
    return " ".join(words[:NOTE_WORDS]) + ("…" if len(words) > NOTE_WORDS else "")


def verdicts_path(dir_):
    return os.path.join(dir_, "verdicts.json")


def load_json(path, default):
    if not os.path.isfile(path):
        return default
    with open(path) as f:
        return json.load(f)


def evidence_key(name, label):
    """F labels carry across rounds; T labels are numbered afresh in each review, so they are kept per review file."""
    return f"{name}#{label}" if label.upper().startswith("T") else label


def record_evidence(dir_, name, findings, verdicts, say=rv.say, settlements=None):
    """One `offload evidence add` per rejected finding or settlement, never twice for a label (kept in verdicts.json).
    Returns the labels that added a line now."""
    path = verdicts_path(dir_)
    state = load_json(path, {})
    done = state.setdefault("evidence", {})
    state.setdefault("reviews", {})[name] = {k: {"verdict": v["verdict"], "reason": v["reason"]} for k, v in verdicts.items()}
    items = dict(findings, **(settlements or {}))
    added = []
    for label, v in verdicts.items():
        if label not in items:
            continue
        key = evidence_key(name, label)
        if v["verdict"] == "approve" and key in done:
            say(f"note: {label} is approved now; the \"bad\" evidence line its earlier rejection added stays")
        if v["verdict"] != "reject" or key in done:
            continue
        wb = items[label].get("written_by") or {}
        model = short_model(wb.get("model"))
        if not model:
            say(f"warning: {label} does not record which model wrote it (a review from before this was kept); no evidence added")
            continue
        note = evidence_note(v["reason"])
        try:
            p = subprocess.run(["offload", "evidence", "add", "--model", model, "--category", EVIDENCE_CATEGORY,
                                "--source", "review", "--result", "bad", "--note", note],
                               text=True, capture_output=True, timeout=60)
        except (OSError, subprocess.TimeoutExpired) as e:
            say(f"warning: offload evidence for {label} failed: {e}")
            continue
        if p.returncode != 0:
            say(f"warning: offload evidence for {label} failed (exit {p.returncode}): {(p.stderr or p.stdout).strip()[-200:]}")
            continue
        done[key] = {"model": model, "stage": wb.get("stage"), "note": note, "review": name, "added": now_iso()}
        added.append(label)
        runstatus.write_atomic(path, state)   # after each line, so a crash never repeats one
    runstatus.write_atomic(path, state)
    return added


# ---------------------------------------------------------------- the comment text

def fence_for(code):
    runs = [len(m) for m in re.findall(r"`{3,}", code or "")]
    return "`" * max([3] + [n + 1 for n in runs])


# A placeholder for the author to fill in: `<...>`, `<…>` or `<wallet_id>`, `<real column name>`. Not a comparison
# (`$a < $b`) and not a generic type (`array<int>`: a word right before the `<`).
PLACEHOLDER_RE = re.compile(r"(?:^|[^\w$])<(?:\.\.\.|…|[A-Za-z_][\w .…-]*?)>", re.M)


def comment_body(f, file_level=False, exact_place=True):
    """The PR comment for one finding, in the plan's format. No internal labels: no F-number, stage or model.
    A ```suggestion block only when the fix is exact and the lines were found exactly (exact_place); else an example."""
    w = f.get("where") or {}
    fx = f.get("fix") or {}
    head = f"**{f.get('severity')}" + (f" · {f['rule']}" if f.get("rule") else "") + f"** {f.get('title')}"
    out = [head, ""]
    if file_level:
        out += [f"This comment is about `{w.get('class_method') or 'this file'}`: the line it refers to was not found in "
                "the PR's latest commit, so it is attached to the file.", ""]
    out += [f"**What's wrong:** {f.get('whats_wrong') or ''}".rstrip(),
            f"**Why it matters:** {f.get('why_it_matters') or ''}".rstrip(),
            f"**How likely:** {f.get('likelihood') or ''}".rstrip(),
            f"**How to fix:** {fx.get('text') or ''}".rstrip()]
    code = (fx.get("code") or "").rstrip("\n")
    if code.strip():
        fence = fence_for(code)
        if fx.get("exact") and exact_place and not file_level:
            out += ["", f"{fence}suggestion", code, fence]
        else:
            lang = os.path.splitext(w.get("file") or "")[1].lstrip(".")
            note = ("An example, not meant to be pasted as is: replace the parts in `<...>` with the real values."
                    if PLACEHOLDER_RE.search(code) else "An example of the fix; check it against your code before using it.")
            out += ["", note, "", f"{fence}{lang}", code, fence]
    return "\n".join(out) + "\n"


def label_leaks(body, f):
    """Internal labels that slipped into a comment from the finding's own text (shown in the preview as a warning)."""
    leaks = set(re.findall(r"\bF\d+\b", body))
    for x in ("deep check", "reviewer (", "slice", "sonnet", "opus", "haiku"):
        if x in body.lower():
            leaks.add(x)
    return sorted(leaks)


# ---------------------------------------------------------------- where the line is in the PR

KEYWORDS = {"return", "else", "elseif", "break", "continue", "end", "endif", "endforeach", "endfor", "endwhile", "try",
            "finally", "default", "do", "fi", "done", "pass", "begin", "then", "null", "true", "false", "none", "self",
            "this", "yield", "throw", "raise", "case", "catch", "except"}


def trivial(line):
    """A line too common to find by its text alone: blank, punctuation only, or one keyword (`}`, `return;`, `else {`)."""
    words = re.findall(r"[A-Za-z0-9_$]+", line or "")
    return not words or (len(words) == 1 and words[0].lstrip("$").lower() in KEYWORDS)


def find_all(src, needle, key):
    n = len(needle)
    want = [key(x) for x in needle]
    return [i for i in range(len(src) - n + 1) if [key(x) for x in src[i:i + n]] == want] if n else []


def missing():
    return {"line": None, "line_end": None, "how": "missing", "exact": False}


def relocate(src_lines, line, line_end, block):
    """Where the finding's lines are in the PR's source commit: {"line", "line_end", "how", "exact"}.
    how: "same" or "moved" (the whole range with its context matched once in the file: exact), "fuzzy" (only the range
    itself matched once), or "missing" (line None: post on the file). `block` is {"before", "lines", "after"} as the
    review saw them; an old review gives only one line's text (a string), which is never exact once it moved."""
    if src_lines is None or block is None:
        return missing()
    span = line_end - line if isinstance(line_end, int) and line_end >= line else 0
    if isinstance(block, str):                     # an old review: one line of text, no context
        if trivial(block):
            return missing()
        hits = find_all(src_lines, [block], str.strip)
        if len(hits) != 1:
            return missing()
        new = hits[0] + 1
        how = "same" if new == line else "fuzzy"
        return {"line": new, "line_end": min(new + span, len(src_lines)), "how": how, "exact": how == "same" and span == 0}
    before, lines, after = block.get("before") or [], block.get("lines") or [], block.get("after") or []
    if not lines:
        return missing()
    hits = find_all(src_lines, before + lines + after, str.rstrip)
    if len(hits) == 1:
        new = hits[0] + len(before) + 1
        return {"line": new, "line_end": new + len(lines) - 1, "how": "same" if new == line else "moved", "exact": True}
    if all(trivial(x) for x in lines):
        return missing()
    hits = find_all(src_lines, lines, str.strip)
    if len(hits) == 1:
        new = hits[0] + 1
        return {"line": new, "line_end": new + len(lines) - 1, "how": "fuzzy", "exact": False}
    return missing()


def block_text(block):
    return "\n".join(block.get("lines") or []) if isinstance(block, dict) else (block or "")


def fingerprint(f, text):
    w = f.get("where") or {}
    raw = "\n".join([re.sub(r"\s+", " ", f.get("title") or "").strip().lower(), w.get("file") or "", (text or "").strip()])
    return hashlib.sha1(raw.encode()).hexdigest()[:16]


def marker(fp):
    """Hidden at the end of every posted comment (both hosts hide HTML comments), so a lost posted.json is recovered."""
    return f"<!-- workboy:{fp} -->"


MARKER_RE = re.compile(r"<!-- workboy:([0-9a-f]{8,40}) -->")


def show_file(repo, sha, path):
    """The file's lines at a commit, or None."""
    p = rv.git(repo, "show", f"{sha}:{path}")
    return p.stdout.splitlines() if p.returncode == 0 else None


def ensure_commit(repo, sha, branch):
    if rv.git(repo, "cat-file", "-e", f"{sha}^{{commit}}").returncode == 0:
        return
    rv.git(repo, "fetch", "--quiet", "origin", branch)
    if rv.git(repo, "cat-file", "-e", f"{sha}^{{commit}}").returncode != 0:
        raise PostError(f"the PR's source commit {sha[:10]} is not in {repo} even after fetching {branch}")


def make_block(lines, line, line_end):
    """{"before", "lines", "after"}: the range's lines with up to 2 lines of context each side, or None."""
    if not isinstance(line, int) or not 1 <= line <= len(lines):
        return None
    last = min(line_end if isinstance(line_end, int) and line_end >= line else line, len(lines))
    return {"before": lines[max(0, line - 3):line - 1], "lines": lines[line - 1:last], "after": lines[last:last + 2]}


def review_block(f, repo, head):
    """The finding's lines as the review saw them: where.code_block, else the file at the review's head, else an old
    review's where.code_line (one line, no context)."""
    w = f.get("where") or {}
    if isinstance(w.get("code_block"), dict):
        return w["code_block"]
    lines = show_file(repo, head, w.get("file")) if head and w.get("file") else None
    if lines is not None:
        b = make_block(lines, w.get("line"), w.get("line_end"))
        if b:
            return b
    return w["code_line"] if isinstance(w.get("code_line"), str) else None


# ---------------------------------------------------------------- the PR, live

def pr_target(setup):
    """Where to post: host, ids and the PR's current source commit, read live (the author may have pushed since)."""
    loc = rv.pr_location(setup["pr_ref"], setup["repo"]["path"])
    if loc["host"] == "azure":
        pr = rv.az_json(rv.az_commands(loc)["pr"], f"PR {loc['id']}") or {}
        repo = pr.get("repository") or {}
        sha = (pr.get("lastMergeSourceCommit") or {}).get("commitId")
        project = (repo.get("project") or {}).get("name") or loc.get("project")
        if not (sha and repo.get("id") and project):
            raise PostError(f"PR {loc['id']} did not say its source commit, project or repository id")
        return {"host": "azure", "loc": loc, "id": str(loc["id"]), "project": project, "repo_id": repo["id"], "sha": sha,
                "branch": rv.branch_name(pr.get("sourceRefName"))}
    pr = rv.gh_json(["pr", "view", str(loc["id"]), "--repo", f"{loc['owner']}/{loc['repo']}", "--json",
                     "headRefOid,headRefName"], f"PR {loc['id']}") or {}
    if not pr.get("headRefOid"):
        raise PostError(f"PR {loc['id']} did not say its head commit")
    return {"host": "github", "loc": loc, "id": str(loc["id"]), "sha": pr["headRefOid"], "branch": pr.get("headRefName")}


def live_markers(target):
    """{fingerprint: thread id} of every comment on the PR that carries a workboy marker."""
    loc, out = target["loc"], {}
    if target["host"] == "azure":
        data = rv.az_json(rv.az_commands(loc, target["project"], target["repo_id"])["threads"],
                          f"the comment threads of PR {loc['id']}") or {}
        for t in data.get("value") or [] if isinstance(data, dict) else []:
            if t.get("isDeleted"):
                continue
            for c in t.get("comments") or []:
                for fp in MARKER_RE.findall(c.get("content") or ""):
                    out.setdefault(fp, str(t.get("id")))
        return out
    for c in rv.gh_json(rv.gh_commands(loc)["review_comments"], "the review comments") or []:
        for fp in MARKER_RE.findall(c.get("body") or ""):
            out.setdefault(fp, str(c.get("id")))
    return out


def azure_body(item):
    """The pullRequestThreads POST body: one active thread with one comment, on the right side's lines or the file."""
    ctx = {"filePath": "/" + item["file"].lstrip("/")}
    if item["line"]:
        ctx["rightFileStart"] = {"line": item["line"], "offset": 1}
        ctx["rightFileEnd"] = {"line": item["line_end"] or item["line"], "offset": 1}
    return {"comments": [{"parentCommentId": 0, "content": item["body"], "commentType": 1}], "status": 1,
            "threadContext": ctx}


def github_body(item, sha):
    b = {"body": item["body"], "commit_id": sha, "path": item["file"]}
    if not item["line"]:
        b["subject_type"] = "file"
        return b
    b.update(line=item["line_end"] or item["line"], side="RIGHT")
    if item["line_end"] and item["line_end"] != item["line"]:
        b.update(start_line=item["line"], start_side="RIGHT")
    return b


def with_body_file(body):
    fd, path = tempfile.mkstemp(prefix="workboy-post-", suffix=".json")
    with os.fdopen(fd, "w") as f:
        json.dump(body, f)
    return path


def post_one(target, item):
    """Post one thread. Returns (thread id, author name or None, author account id or None)."""
    loc = target["loc"]
    if target["host"] == "azure":
        path = with_body_file(azure_body(item))
        try:
            args = rv.az_commands(loc, target["project"], target["repo_id"])["threads"] + [
                "--http-method", "POST", "--in-file", path]
            res = rv.az_json(args, f"a new thread on PR {loc['id']}") or {}
        finally:
            os.unlink(path)
        if not res.get("id"):
            raise PostError("Azure DevOps answered without a thread id")
        first = (res.get("comments") or [{}])[0]
        author = first.get("author") or {}
        return str(res["id"]), author.get("displayName"), (str(author["id"]) if author.get("id") else None)
    path = with_body_file(github_body(item, target["sha"]))
    try:
        res = rv.gh_json(["api", f"repos/{loc['owner']}/{loc['repo']}/pulls/{loc['id']}/comments", "--method", "POST",
                          "--input", path], f"a new comment on PR {loc['id']}") or {}
    finally:
        os.unlink(path)
    if not res.get("id"):
        raise PostError("GitHub answered without a comment id")
    user = res.get("user") or {}
    return str(res["id"]), user.get("login"), (str(user["id"]) if user.get("id") is not None else None)


# ---------------------------------------------------------------- old threads: read live, reply, resolve (part 3b)

SETTLE_STATUSES = ("fixed", "not fixed", "partly fixed", "disputed")
REPLY_STATUSES = SETTLE_STATUSES                 # a settlement that failed ("unsettled") is never sent
OPEN_STATUSES = {"active", "pending", "unknown", "1", "6", ""}
AZURE_FIXED = 2                                  # Azure thread status: 1 active, 2 fixed, 3 won't fix, 4 closed, 6 pending
REPLY_MARKER_RE = re.compile(r"<!-- workboy-reply:([^:\s]+):((?:REVIEW-)?\d{4}-\d{2}-\d{2}(?:-\d+)?) -->")
GH_THREADS_QUERY = ("query($owner:String!,$repo:String!,$n:Int!){repository(owner:$owner,name:$repo){pullRequest(number:$n)"
                    "{reviewThreads(first:100){nodes{id isResolved comments(first:1){nodes{databaseId}}}}}}}")
GH_RESOLVE_QUERY = "mutation($id:ID!){resolveReviewThread(input:{threadId:$id}){thread{id isResolved}}}"


class NotOurThread(PostError):
    """A reply or status change asked for on a thread this tool did not post: always refused."""


def reply_marker(thread_id, key):
    """key: the review file name without .md (REVIEW-2026-12-11-2), so two reviews on one day never share a marker."""
    return f"<!-- workboy-reply:{thread_id}:{key} -->"


def reply_markers(marker_text):
    """The marker plus the old date-only form it replaces: a first review of the day (REVIEW-2026-12-11) once wrote
    `2026-12-11`. A later review of that day (REVIEW-2026-12-11-2) never had a date-only marker."""
    m = REPLY_MARKER_RE.search(marker_text or "")
    if not m:
        return []
    out = [m.group(0)]
    old = re.fullmatch(r"REVIEW-(\d{4}-\d{2}-\d{2})", m.group(2))
    if old:
        out.append(reply_marker(m.group(1), old.group(1)))
    return out


def is_open(status):
    return str(status if status is not None else "").strip().lower() in OPEN_STATUSES


def az_thread_args(target, resource="pullRequestThreads", thread_id=None):
    """The `az devops invoke` route of the PR's threads, for one thread (threadId) or its comments
    (pullRequestThreadComments). Same route parameters as the create."""
    args = list(rv.az_commands(target["loc"], target["project"], target["repo_id"])["threads"])
    args[args.index("--resource") + 1] = resource
    if thread_id is not None:
        i = args.index("--api-version")
        args[i:i] = [f"threadId={thread_id}"]
    return args


def azure_live(t):
    """One Azure thread with every comment, in the shape the settle stage and the guard read."""
    comments = [c for c in t.get("comments") or [] if not c.get("isDeleted")]
    ctx = t.get("threadContext") or {}
    first = comments[0] if comments else {}
    status = str(t.get("status") if t.get("status") is not None else "active")
    return {"id": str(t.get("id")), "status": status, "open": is_open(status),
            "file": (ctx.get("filePath") or "").lstrip("/") or None,
            "line": (ctx.get("rightFileStart") or {}).get("line") or (ctx.get("leftFileStart") or {}).get("line"),
            "system": first.get("commentType") == "system", "deleted": bool(t.get("isDeleted")), "node": None,
            "comments": [{"id": c.get("id"), "author": (c.get("author") or {}).get("displayName") or "",
                          "author_id": str((c.get("author") or {}).get("id") or "") or None,
                          "text": c.get("content") or ""} for c in comments]}


def gh_thread_nodes(target):
    """{first comment id: {"node", "resolved"}} from GraphQL: REST says nothing about resolved threads."""
    loc = target["loc"]
    data = rv.gh_json(["api", "graphql", "-f", f"query={GH_THREADS_QUERY}", "-f", f"owner={loc['owner']}",
                       "-f", f"repo={loc['repo']}", "-F", f"n={loc['id']}"], "the review threads") or {}
    pr = ((data.get("data") or {}).get("repository") or {}).get("pullRequest") or {}
    out = {}
    for n in (pr.get("reviewThreads") or {}).get("nodes") or []:
        first = (((n.get("comments") or {}).get("nodes")) or [{}])[0]
        if first.get("databaseId") is not None:
            out[str(first["databaseId"])] = {"node": n.get("id"), "resolved": bool(n.get("isResolved"))}
    return out


def github_live(target):
    loc = target["loc"]
    nodes = gh_thread_nodes(target)
    threads, by = [], {}
    for c in rv.gh_json(rv.gh_commands(loc)["review_comments"], "the review comments") or []:
        user = c.get("user") or {}
        entry = {"id": c.get("id"), "author": user.get("login") or "", "text": c.get("body") or "",
                 "author_id": str(user["id"]) if user.get("id") is not None else None}
        parent = c.get("in_reply_to_id")
        if parent is not None:
            if str(parent) in by:
                by[str(parent)]["comments"].append(entry)
            continue
        n = nodes.get(str(c.get("id"))) or {}
        t = {"id": str(c.get("id")), "status": "resolved" if n.get("resolved") else "active", "open": not n.get("resolved"),
             "file": c.get("path"), "line": c.get("line") or c.get("original_line"), "system": False, "deleted": False,
             "node": n.get("node"), "comments": [entry]}
        by[t["id"]] = t
        threads.append(t)
    return threads


def read_threads(target):
    """Every live thread on the PR with all its comments (GitHub: inline review threads; PR-level conversation
    comments can not be resolved or replied to in a thread, so they are left out)."""
    if target["host"] == "azure":
        data = rv.az_json(az_thread_args(target), f"the comment threads of PR {target['id']}") or {}
        return [azure_live(t) for t in (data.get("value") or [] if isinstance(data, dict) else []) if not t.get("isDeleted")]
    return github_live(target)


def read_thread(target, thread_id):
    """One thread, read live now (never from local files)."""
    if target["host"] == "azure":
        t = rv.az_json(az_thread_args(target, thread_id=thread_id), f"thread {thread_id} of PR {target['id']}")
        if not isinstance(t, dict) or str(t.get("id")) != str(thread_id) or t.get("isDeleted"):
            raise PostError(f"thread {thread_id} is not on PR {target['id']} any more")
        return azure_live(t)
    t = next((x for x in github_live(target) if x["id"] == str(thread_id)), None)
    if t is None:
        raise PostError(f"thread {thread_id} is not on PR {target['id']} any more")
    return t


def ours(target, live, posted):
    """(True, why) when this tool posted the thread. A thread id posted.json lists for this PR counts. A workboy marker
    in the first comment counts only when its fingerprint is one posted.json lists for this PR, or when the first
    comment's author is the account that posted this tool's recorded threads: anyone can paste a marker."""
    posts = [p for p in (posted or {}).get("posts") or [] if str(p.get("pr")) == str(target["id"])]
    if any(str(p.get("thread")) == str(live["id"]) for p in posts):
        return True, "posted.json lists it as posted by this tool"
    first = (live.get("comments") or [{}])[0]
    fps = MARKER_RE.findall(first.get("text") or "")
    if fps:
        if any(p.get("fingerprint") in fps for p in posts):
            return True, "its first comment carries a hidden marker this tool recorded posting on this PR"
        ids = {str(p["author_id"]) for p in (posted or {}).get("posts") or []
               if p.get("author_id") and (p.get("host") or target["host"]) == target["host"]}
        if first.get("author_id") and str(first["author_id"]) in ids:
            return True, "its first comment carries this tool's marker and was written by the account this tool posts as"
        return False, ("its first comment carries a workboy marker, but posted.json has no record of it and its author "
                       "is not the account this tool posts as, so someone else posted it")
    return False, "its first comment has no workboy marker and posted.json does not list it, so someone else posted it"


def thread_action(target, thread_id, action, posted, body=None):
    """The one door for every reply and status change on an existing thread. Reads the thread live, refuses (raises
    NotOurThread) unless this tool posted it, skips a reply whose marker is already on the thread and a resolve on a
    thread already closed. Returns "done" or a reason it was skipped."""
    if action not in ("reply", "resolve"):
        raise PostError(f"unknown thread action {action}")
    live = read_thread(target, thread_id)
    mine, why = ours(target, live, posted)
    if not mine:
        raise NotOurThread(f"refused to {action} on thread {thread_id}: {why}. This tool never replies to or resolves "
                           "a thread it did not post.")
    if action == "reply":
        marks = reply_markers(body)
        if not marks:
            raise PostError("a reply must carry its workboy-reply marker, so it is never sent twice")
        if any(mk in (c.get("text") or "") for mk in marks for c in live["comments"]):
            return "already replied (its hidden marker is on the thread)"
        send_reply(target, live, body)
        return "done"
    if not live["open"]:
        return f"already closed (status {live['status']})"
    set_fixed(target, live)
    return "done"


def azure_reply_body(live, body):
    first = (live.get("comments") or [{}])[0]
    return {"content": body, "parentCommentId": first.get("id") or 1, "commentType": 1}


def azure_status_body():
    return {"status": AZURE_FIXED}


def send_reply(target, live, body):
    """Only called by thread_action."""
    loc = target["loc"]
    if target["host"] == "azure":
        path = with_body_file(azure_reply_body(live, body))
        try:
            rv.az_json(az_thread_args(target, "pullRequestThreadComments", live["id"]) + [
                "--http-method", "POST", "--in-file", path], f"a reply on thread {live['id']}")
        finally:
            os.unlink(path)
        return
    path = with_body_file({"body": body})
    try:
        rv.gh_json(["api", f"repos/{loc['owner']}/{loc['repo']}/pulls/{loc['id']}/comments/{live['id']}/replies",
                    "--method", "POST", "--input", path], f"a reply on comment {live['id']}")
    finally:
        os.unlink(path)


def set_fixed(target, live):
    """Only called by thread_action. Azure: thread status 2 (fixed). GitHub: resolveReviewThread through GraphQL."""
    if target["host"] == "azure":
        path = with_body_file(azure_status_body())
        try:
            rv.az_json(az_thread_args(target, "pullRequestThreads", live["id"]) + [
                "--http-method", "PATCH", "--in-file", path], f"the status of thread {live['id']}")
        finally:
            os.unlink(path)
        return
    if not live.get("node"):
        raise PostError(f"GitHub did not give the review thread of comment {live['id']}, so it can not be resolved")
    rv.gh_json(["api", "graphql", "-f", f"query={GH_RESOLVE_QUERY}", "-f", f"id={live['node']}"],
               f"resolving the thread of comment {live['id']}")


def reply_text(s):
    """The reply for one settlement, in plain language: no labels, no model names."""
    def clean(x):
        return re.sub(r"\s+", " ", str(x or "")).strip()
    st, changed, missing, why = s.get("status"), clean(s.get("what_changed")), clean(s.get("missing")), clean(s.get("why_it_matters"))
    if st == "fixed":
        return f"Thanks, this is fixed: {changed or clean(s.get('reason'))}"
    tail = f"\n\nWhy it matters: {why}" if why else ""
    if st == "partly fixed":
        return (f"Thanks, this is partly fixed: {changed}\n\n" if changed else "This is partly fixed.\n\n") + f"Still missing: {missing}" + tail
    if st == "not fixed":
        return f"This is not fixed yet. Still missing: {missing}" + tail
    answer = clean(s.get("answer")) or clean(s.get("reason"))
    if s.get("holds"):
        return f"You're right, thanks for explaining: {answer}"
    return f"Thanks for explaining. The concern still stands: {answer}"


def reply_leaks(body):
    leaks = set(re.findall(r"\b[FT]\d+\b", body))
    for x in ("deep check", "settle", "sonnet", "opus", "haiku", "workboy"):
        if x in re.sub(r"<!--.*?-->", "", body).lower():
            leaks.add(x)
    return sorted(leaks)


def review_date(name):
    return REVIEW_RE.match(name).group(1)


def review_key(name):
    """REVIEW-2026-12-11-2.md -> REVIEW-2026-12-11-2: the key of replies sent for one review file."""
    return name[:-3] if name.endswith(".md") else name


def same_review_reply(r, pr_id, thread, name):
    """A posted.json reply record of this review file on this thread (older records keyed only by date carry the
    file name in "review" too)."""
    return str(r.get("pr")) == str(pr_id) and str(r.get("thread")) == str(thread) and r.get("review") == name


def plan_replies(name, settlements, verdicts, target, posted):
    """(reply items, lines about skipped ones). One item per approved settlement of a thread this tool posted."""
    key = review_key(name)
    items, skipped = [], []
    for label, s in settlements.items():
        if verdicts.get(label, {}).get("verdict") != "approve":
            continue
        thread = str(s.get("thread"))
        if not s.get("ours"):
            skipped.append(f"{label}: thread {thread} ({s.get('summary')}) was posted by {s.get('author')}, not this tool; "
                           "never replied to")
            continue
        if str(s.get("pr")) != str(target["id"]):
            skipped.append(f"{label}: thread {thread} ({s.get('summary')}) is on PR {s.get('pr')}, not PR {target['id']}; skipped")
            continue
        if not s.get("sha") or s.get("sha") != target["sha"]:
            skipped.append(f"{label}: thread {thread} ({s.get('summary')}) was settled at commit "
                           f"{(s.get('sha') or 'unknown')[:10]}, the PR is now at {target['sha'][:10]}: the PR moved since "
                           "this was settled; run the review again")
            continue
        prev = next((r for r in posted.get("replies") or [] if same_review_reply(r, target["id"], thread, name)), None)
        fixed = s.get("status") == "fixed"
        if prev and (not fixed or prev.get("resolved")):
            skipped.append(f"{label}: already replied on thread {thread} ({s.get('summary')}) for this review; skipped")
            continue
        text = reply_text(s)
        body = text + "\n\n" + reply_marker(thread, key) + "\n"
        note = f"thread {thread}: {s.get('summary')} ({s.get('status')})"
        note += "; it will be marked fixed (resolved) after the reply" if fixed else "; the thread stays open"
        if prev:
            note += ". The reply was sent earlier; only the resolve is left"
        leaks = reply_leaks(text)
        if leaks:
            note += f". Warning: the text mentions {', '.join(leaks)}; edit the settlement in the .json if that should not be posted"
        items.append({"label": label, "thread": thread, "status": s.get("status"), "body": body, "resolve": fixed,
                      "reply_sent": bool(prev), "summary": s.get("summary"), "file": s.get("file"), "line": s.get("line"),
                      "note": note})
    return items, skipped


def preview_replies(items, out):
    for i, it in enumerate(items, 1):
        where = f"{it['file']}:{it['line']}" if it.get("file") else "the whole PR"
        print(f"\n--- reply {i} of {len(items)} ({it['label']}) on {where}", file=out)
        print(f"    {it['note']}", file=out)
        print(it["body"], file=out)


def send_settlement(target, it, posted):
    """Reply, then resolve when fixed; both through thread_action. Returns (replied, resolved, notes)."""
    notes, replied, resolved = [], it.get("reply_sent", False), False
    if not it.get("reply_sent"):
        r = thread_action(target, it["thread"], "reply", posted, it["body"])
        replied = True
        if r != "done":
            notes.append(r)
    if it["resolve"]:
        r = thread_action(target, it["thread"], "resolve", posted)
        resolved = True
        if r != "done":
            notes.append(r)
    return replied, resolved, notes


def update_thread_rows(dir_, pr_id, statuses):
    """Set the Status cell of RECORD.md's PR comment thread rows: {thread id: status}."""
    import review_stages as rs
    path = os.path.join(dir_, "RECORD.md")
    if not statuses or not os.path.isfile(path):
        return False
    with open(path, errors="replace") as f:
        lines = f.read().split("\n")
    section, out = None, []
    for line in lines:
        if line.startswith("## "):
            section = line[3:].strip().lower()
        if section == "pr comment threads" and line.startswith("|"):
            cells = split_row(line)
            if len(cells) >= 6 and cells[0] == str(pr_id) and cells[1] in statuses:
                cells[5] = rs.cell(statuses[cells[1]])
                line = "| " + " | ".join(cells) + " |"
        out.append(line)
    rs.runstatus_write_text(path, "\n".join(out))
    return True


# ---------------------------------------------------------------- planning the posts

def posted_path(dir_):
    return os.path.join(dir_, "posted.json")


def already_posted(posted, pr_id, label, fp):
    return next((p for p in posted if str(p.get("pr")) == str(pr_id) and (p.get("label") == label or p.get("fingerprint") == fp)),
                None)


def looks_posted(posted, pr_id, path, text):
    """An earlier post on this PR at the same file and line text (a reworded title slips past the fingerprint)."""
    if not (text or "").strip():
        return None
    return next((p for p in posted if str(p.get("pr")) == str(pr_id) and p.get("file") == path
                 and (p.get("text") or "").strip() == text.strip()), None)


def plan_posts(setup, review, findings, verdicts, target, posted, live=None, repost=()):
    """(items to post, lines about skipped ones, recovered posts). Each item: label, file, line, line_end, body,
    fingerprint, text, note. A finding whose marker is on the PR but not in posted.json comes back as recovered."""
    repo = setup["repo"]["path"]
    if any(verdicts[k]["verdict"] == "approve" for k in findings):
        ensure_commit(repo, target["sha"], target.get("branch") or setup.get("feature_branch"))
    head = review.get("head")
    live = live or {}
    items, skipped, recovered, cache = [], [], [], {}
    for label, f in findings.items():
        if verdicts[label]["verdict"] != "approve":
            continue
        w = f.get("where") or {}
        path = w.get("file")
        block = review_block(f, repo, head)
        text = block_text(block)
        fp = fingerprint(f, text)
        old = already_posted(posted, target["id"], label, fp)
        if old:
            skipped.append(f"{label}: already posted to PR {target['id']} as thread {old.get('thread')} on {old.get('posted')}; skipped")
            continue
        if fp in live:
            skipped.append(f"{label}: already on PR {target['id']} as thread {live[fp]} (found by its hidden marker; "
                           "posted.json missed it); recorded now, skipped")
            body = comment_body(f)
            recovered.append({"label": label, "file": path, "line": w.get("line"), "line_end": w.get("line_end"),
                              "body": body, "fingerprint": fp, "text": text, "summary": rv_summary(body),
                              "thread": live[fp], "title": f.get("title")})
            continue
        like = looks_posted(posted, target["id"], path, text)
        if like and label not in repost:
            skipped.append(f"{label}: looks like an earlier comment: {like.get('summary')}, thread {like.get('thread')}; "
                           f"skipped (pass --repost {label} to post it anyway)")
            continue
        if path not in cache:
            cache[path] = show_file(repo, target["sha"], path)
        line = w.get("line") if isinstance(w.get("line"), int) else 0
        where = relocate(cache[path], line, w.get("line_end"), block)
        if where["how"] == "same":
            note = f"`{path}:{where['line']}`: same lines as in the review"
        elif where["how"] == "moved":
            note = f"`{path}`: the review's line {line} is line {where['line']} in the PR's commit; posted there"
        elif where["how"] == "fuzzy":
            note = (f"`{path}`: the review's line {line} is probably line {where['line']} in the PR's commit (the lines "
                    "match, their surroundings do not); posted there, with the fix as an example rather than a suggestion")
        elif cache[path] is None:
            note = f"`{path}` is not in the PR's commit; posted on the file with no line"
        else:
            note = f"`{path}`: line {line} was not found once in the PR's commit; posted on the file, naming the method"
        body = comment_body(f, file_level=where["line"] is None, exact_place=where["exact"])
        leaks = label_leaks(body, f)
        if leaks:
            note += f". Warning: the text mentions {', '.join(leaks)}; edit the finding in the .json if that should not be posted"
        if f.get("incomplete"):
            note += ". Warning: this finding is incomplete (" + ", ".join(f["incomplete"]) + ")"
        items.append({"label": label, "file": path, "line": where["line"], "line_end": where["line_end"],
                      "body": body + "\n" + marker(fp) + "\n", "fingerprint": fp, "text": text, "note": note,
                      "summary": rv_summary(body), "title": f.get("title")})
    return items, skipped, recovered


def rv_summary(body):
    import review_stages
    return review_stages.thread_summary(body)


def preview(items, out):
    for i, it in enumerate(items, 1):
        where = f"{it['file']}:{it['line']}" + (f"-{it['line_end']}" if it["line_end"] and it["line_end"] != it["line"] else "") \
            if it["line"] else f"{it['file']} (whole file)"
        print(f"\n--- comment {i} of {len(items)} ({it['label']}) on {where}", file=out)
        print(f"    {it['note']}", file=out)
        print(it["body"], file=out)


def confirm(n, pr_id, out):
    print(f"Post these {n} comments and replies to PR {pr_id}? Type yes: ", end="", file=out, flush=True)
    try:
        return input().strip().lower() == "yes"
    except EOFError:
        return False


# ---------------------------------------------------------------- RECORD.md and setup.json

def split_row(line):
    return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def update_record(dir_, pr_id, done):
    """Add each new thread to RECORD.md's PR comment thread table and set the thread on its finding's row."""
    import review_stages as rs
    path = os.path.join(dir_, "RECORD.md")
    if not done or not os.path.isfile(path):
        return False
    with open(path, errors="replace") as f:
        lines = f.read().split("\n")
    section, last_thread_row, out = None, None, []
    by_label = {d["label"]: d for d in done}
    for line in lines:
        if line.startswith("## "):
            section = line[3:].strip().lower()
        if section == "pr comment threads" and line.startswith("|"):
            cells = split_row(line)
            if len(cells) >= 3 and cells[2] == "no comment threads yet":
                continue
            out.append(line)
            last_thread_row = len(out)
            continue
        if section == "findings" and line.startswith("|"):
            cells = split_row(line)
            if cells and cells[0] in by_label and len(cells) >= 7:
                cells[6] = by_label[cells[0]]["thread"]
                line = "| " + " | ".join(cells) + " |"
        out.append(line)
    rows = [f"| {rs.cell(pr_id)} | {rs.cell(d['thread'])} | {rs.cell(d['summary'])} | "
            f"{rs.cell(d['file'] + (':' + str(d['line']) if d['line'] else ' (whole file)'))} | {rs.cell(d['author'])} | active |"
            for d in done]
    if last_thread_row is None:
        out += ["", "## PR comment threads", "", "| PR | Thread | What the comment says | File and line | Author | Status |",
                "|---|---|---|---|---|---|"] + rows
    else:
        out[last_thread_row:last_thread_row] = rows
    rs.runstatus_write_text(path, "\n".join(out))
    return True


def remember_threads(setup, done):
    """The new threads join setup.json's thread list, so a later `review run` keeps them in RECORD.md."""
    threads = setup.setdefault("threads", [])
    for d in done:
        threads.append({"id": d["thread"], "status": "active", "author": d["author"], "file": "/" + d["file"],
                        "line": d["line"], "text": d["body"], "replies": 0, "system": False, "posted_by_workboy": True})
    rv.save_setup(setup)


# ---------------------------------------------------------------- the commands

def cmd_verdicts(args, profile=None):
    dir_ = rv.review_dir(args.key)
    name = pick_review(dir_, getattr(args, "date", None))
    review, findings, verdicts = read_verdicts(dir_, name)
    settles = settlements_of(review)
    rv.say(f"{name}: {len(findings)} finding(s)" + (f", {len(settles)} settled thread(s) to reply on" if settles else ""))
    for line in verdict_lines(verdicts):
        rv.say(f"  {line}")
    added = record_evidence(dir_, name, findings, verdicts, settlements=settles)
    if added:
        rv.say(f"evidence added for rejected: {', '.join(added)} (category {EVIDENCE_CATEGORY})")
    return 0


POSTED_KEYS = ("label", "fingerprint", "text", "pr", "host", "thread", "file", "line", "line_end", "summary", "title",
               "author", "author_id", "sha", "posted", "review")


def cmd_post(args, profile=None, ask=None, out=None, interactive=None):
    out = out or sys.stdout
    setup = rv.load_setup(args.key)
    dir_ = rv.review_dir(args.key)
    name = pick_review(dir_, getattr(args, "date", None))
    review, findings, verdicts = read_verdicts(dir_, name)
    settles = settlements_of(review)
    print(f"{name}: {len(findings)} finding(s)" + (f", {len(settles)} settled thread(s) to reply on" if settles else ""),
          file=out)
    for line in verdict_lines(verdicts):
        print(f"  {line}", file=out)
    target = pr_target(setup)
    posted = load_json(posted_path(dir_), {"posts": []})
    posted.setdefault("posts", [])
    posted.setdefault("replies", [])
    live = live_markers(target)
    items, skipped, recovered = plan_posts(setup, review, findings, verdicts, target, posted["posts"], live,
                                           set(getattr(args, "repost", None) or []))
    replies, rskipped = plan_replies(name, settles, verdicts, target, posted)
    for s_ in skipped + rskipped:
        print(s_, file=out)
    if recovered and not args.dry_run:
        rec = [dict(r, author=AUTHOR, pr=target["id"], host=target["host"], sha=target["sha"], posted=now_iso(),
                    review=name) for r in recovered]
        posted["posts"] += [{k: d.get(k) for k in POSTED_KEYS} for d in rec]
        runstatus.write_atomic(posted_path(dir_), posted)
        update_record(dir_, target["id"], rec)
        remember_threads(setup, rec)
    if not items and not replies:
        print("nothing to post", file=out)
        if not args.dry_run:
            record_evidence(dir_, name, findings, verdicts, settlements=settles)
        return 0
    preview(items, out)
    preview_replies(replies, out)
    what = f"{len(items)} comment(s)" + (f" and {len(replies)} reply(ies) on earlier threads" if replies else "")
    print(f"\n{what} to post to PR {target['id']} at commit {target['sha'][:10]}.", file=out)
    if args.dry_run:
        print("dry run: nothing posted, no evidence added", file=out)
        return 0
    record_evidence(dir_, name, findings, verdicts, settlements=settles)
    interactive = sys.stdin.isatty() if interactive is None else interactive
    if not interactive and ask is None:
        print("workboy: not asking without a terminal; run it in a terminal", file=out)
        return 1
    if not (ask or confirm)(len(items) + len(replies), target["id"], out):
        print("nothing posted", file=out)
        return 1
    now = pr_target(setup)    # the author may have pushed while the question was open: the lines may have moved
    if now["sha"] != target["sha"]:
        print(f"the PR moved from commit {target['sha'][:10]} to {now['sha'][:10]} while you were reading; nothing "
              "posted. Run it again to see the comments at their new lines.", file=out)
        return 1
    done, failed = [], None
    try:
        for it in items:
            try:
                thread, author, author_id = post_one(target, it)
            except Exception as e:     # stop here: what is posted stays recorded, a re-run posts the rest
                failed = (it, e)
                break
            d = dict(it, thread=thread, author=f"{author} via {AUTHOR}" if author else AUTHOR, author_id=author_id, pr=target["id"],
                     host=target["host"], sha=target["sha"], posted=now_iso(), review=name)
            done.append(d)
            posted["posts"].append({k: d.get(k) for k in POSTED_KEYS})
            runstatus.write_atomic(posted_path(dir_), posted)
            print(f"posted {it['label']} as thread {thread}", file=out)
    finally:
        if done:
            update_record(dir_, target["id"], done)
            remember_threads(setup, done)
    if failed:
        it, e = failed
        print(f"posting {it['label']} failed: {e}. {len(done)} posted and recorded; run it again to post the rest.", file=out)
        return 1
    sent, rfailed = send_replies(dir_, name, setup, target, replies, posted, out)
    print(f"{len(done)} comment(s) posted" + (f", {sent} earlier thread(s) answered" if replies else "")
          + f" on PR {target['id']}; RECORD.md updated", file=out)
    return 1 if rfailed else 0


def send_replies(dir_, name, setup, target, replies, posted, out):
    """Each approved settlement: reply, then resolve when fixed, all through thread_action. Every sent one is recorded
    in posted.json's replies at once. A refused or failed one is reported and the rest go on. Returns (sent, failed)."""
    sent, failed, statuses = 0, 0, {}
    date = review_date(name)
    try:
        for it in replies:
            try:
                replied, resolved, notes = send_settlement(target, it, posted)
            except NotOurThread as e:
                failed += 1
                print(f"{it['label']}: {e}", file=out)
                continue
            except Exception as e:
                failed += 1
                print(f"replying on thread {it['thread']} ({it['label']}) failed: {e}; run it again to send the rest", file=out)
                continue
            prev = next((r for r in posted["replies"] if same_review_reply(r, target["id"], it["thread"], name)), None)
            rec = prev or {"label": it["label"], "thread": it["thread"], "pr": target["id"], "host": target["host"],
                           "review": name, "key": review_key(name), "date": date, "status": it["status"], "sha": target["sha"],
                           "replied": now_iso(), "resolved": False}
            rec["resolved"] = rec.get("resolved") or resolved
            if prev is None:
                posted["replies"].append(rec)
            runstatus.write_atomic(posted_path(dir_), posted)
            statuses[it["thread"]] = ("fixed" if resolved else "active") + f", replied: {it['status']} ({date})"
            sent += 1
            print(f"replied on thread {it['thread']} ({it['label']}, {it['status']})" + (", marked fixed" if resolved else "")
                  + (f"; note: {'; '.join(notes)}" if notes else ""), file=out)
    finally:
        if statuses:
            update_thread_rows(dir_, target["id"], statuses)
            for t in setup.get("threads") or []:
                if str(t.get("id")) in statuses and statuses[str(t.get("id"))].startswith("fixed"):
                    t["status"] = "fixed"
            rv.save_setup(setup)
    return sent, failed


def add_parsers(rvsub):
    v = rvsub.add_parser("verdicts", help="read the owner's verdicts in REVIEW-<date>.md; rejected findings add offload evidence")
    v.add_argument("key")
    v.add_argument("--date", help="the review's date (YYYY-MM-DD) or file name; default: the newest")
    v.add_argument("--repo")
    v.set_defaults(fn=lambda a, p: cmd_verdicts(a, p))
    p = rvsub.add_parser("post", help="post the approved findings as inline comments and the approved settlements as "
                                      "replies on this tool's earlier threads (asks once)")
    p.add_argument("key")
    p.add_argument("--date", help="the review's date (YYYY-MM-DD) or file name; default: the newest")
    p.add_argument("--dry-run", action="store_true", help="print every comment; post nothing")
    p.add_argument("--repost", action="append", metavar="LABEL",
                   help="post this finding (e.g. F3) even though it looks like an earlier comment at the same lines")
    p.add_argument("--repo")
    p.set_defaults(fn=lambda a, p_: cmd_post(a, p_))

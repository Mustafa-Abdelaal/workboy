"""`workboy review`, part 3a: the owner's verdicts, evidence from rejected findings, and posting approved findings.

    workboy review verdicts <key> [--date YYYY-MM-DD]      read the verdicts; rejected findings add offload evidence
    workboy review post <key> [--date YYYY-MM-DD] [--dry-run]

The owner fills each finding's `Verdict: approve | reject · reason:` line in REVIEW-<date>.md. The untouched template,
or anything unclear, is pending. Rejected findings add one `offload evidence add` line each against the model that
wrote them (verdicts.json remembers which did, so a re-run never adds a line twice). `post` prints every comment, asks
once for a typed `yes`, then posts each approved finding as an inline thread at the line it has in the PR's own source
commit (the review worktree merged the target in, so lines can differ). posted.json remembers every post, so a finding
is never posted twice, and a failed run posts only the rest when run again. Each new thread goes into RECORD.md.

Replying to or resolving old threads is the next part; nothing here touches a thread this tool did not post.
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
HEADING_RE = re.compile(r"^#{2,4}\s+\W*(F\d+)\b", re.I)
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


def parse_verdicts(md_text, labels):
    """{label: {"verdict", "reason", "line"}} for every label; "missing" when its section has no Verdict line,
    "unreadable" when the section holds verdict lines that disagree."""
    sections, cur = {}, None
    for line in md_text.splitlines():
        m = HEADING_RE.match(line)
        if m:
            cur = m.group(1).upper()
            sections.setdefault(cur, [])
            continue
        if re.match(r"^#{1,3}\s", line):
            cur = None                   # a later section (rule notes, cost table) belongs to no finding
            continue
        if cur and re.match(r"(?i)^[>\-+\s]*[*_`]*\s*verdict\b", line):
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


def read_verdicts(dir_, name):
    """(review json, findings by label, verdicts by label)."""
    md, data = load_review(dir_, name)
    findings = {f["id"]: f for f in data.get("findings") or [] if isinstance(f, dict) and f.get("id")}
    return data, findings, parse_verdicts(md, list(findings))


def verdict_lines(verdicts):
    """Plain lines for the owner: what is approved, rejected, pending, and what could not be read."""
    groups = {}
    for label, v in verdicts.items():
        groups.setdefault(v["verdict"], []).append(label)
    words = {"approve": "approved (will be posted)", "reject": "rejected (not posted)", "pending": "no verdict yet (not posted)",
             "missing": "no Verdict line found (not posted; add `Verdict: approve · reason: ...`)",
             "unreadable": "Verdict line could not be read (not posted; write approve or reject)"}
    return [f"{words[k]}: {', '.join(groups[k])}" for k in ("approve", "reject", "pending", "missing", "unreadable") if k in groups]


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


def record_evidence(dir_, name, findings, verdicts, say=rv.say):
    """One `offload evidence add` per rejected finding, never twice for a label (kept in verdicts.json). Returns the
    labels that added a line now."""
    path = verdicts_path(dir_)
    state = load_json(path, {})
    done = state.setdefault("evidence", {})
    state.setdefault("reviews", {})[name] = {k: {"verdict": v["verdict"], "reason": v["reason"]} for k, v in verdicts.items()}
    added = []
    for label, v in verdicts.items():
        if v["verdict"] == "approve" and label in done:
            say(f"note: {label} is approved now; the \"bad\" evidence line its earlier rejection added stays")
        if v["verdict"] != "reject" or label in done:
            continue
        wb = findings[label].get("written_by") or {}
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
        done[label] = {"model": model, "stage": wb.get("stage"), "note": note, "review": name, "added": now_iso()}
        added.append(label)
        runstatus.write_atomic(path, state)   # after each line, so a crash never repeats one
    runstatus.write_atomic(path, state)
    return added


# ---------------------------------------------------------------- the comment text

def fence_for(code):
    runs = [len(m) for m in re.findall(r"`{3,}", code or "")]
    return "`" * max([3] + [n + 1 for n in runs])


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
            out += ["", "An example, not meant to be pasted as is: replace the parts in `<...>` with the real values.", "",
                    f"{fence}{lang}", code, fence]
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
    """Post one thread. Returns (thread id, author name or None)."""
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
        return str(res["id"]), (first.get("author") or {}).get("displayName")
    path = with_body_file(github_body(item, target["sha"]))
    try:
        res = rv.gh_json(["api", f"repos/{loc['owner']}/{loc['repo']}/pulls/{loc['id']}/comments", "--method", "POST",
                          "--input", path], f"a new comment on PR {loc['id']}") or {}
    finally:
        os.unlink(path)
    if not res.get("id"):
        raise PostError("GitHub answered without a comment id")
    return str(res["id"]), (res.get("user") or {}).get("login")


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
    print(f"Post these {n} comments to PR {pr_id}? Type yes: ", end="", file=out, flush=True)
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
    rv.say(f"{name}: {len(findings)} finding(s)")
    for line in verdict_lines(verdicts):
        rv.say(f"  {line}")
    added = record_evidence(dir_, name, findings, verdicts)
    if added:
        rv.say(f"evidence added for rejected: {', '.join(added)} (category {EVIDENCE_CATEGORY})")
    return 0


POSTED_KEYS = ("label", "fingerprint", "text", "pr", "host", "thread", "file", "line", "line_end", "summary", "author",
               "sha", "posted", "review")


def cmd_post(args, profile=None, ask=None, out=None, interactive=None):
    out = out or sys.stdout
    setup = rv.load_setup(args.key)
    dir_ = rv.review_dir(args.key)
    name = pick_review(dir_, getattr(args, "date", None))
    review, findings, verdicts = read_verdicts(dir_, name)
    print(f"{name}: {len(findings)} finding(s)", file=out)
    for line in verdict_lines(verdicts):
        print(f"  {line}", file=out)
    target = pr_target(setup)
    posted = load_json(posted_path(dir_), {"posts": []})
    live = live_markers(target)
    items, skipped, recovered = plan_posts(setup, review, findings, verdicts, target, posted["posts"], live,
                                           set(getattr(args, "repost", None) or []))
    for s_ in skipped:
        print(s_, file=out)
    if recovered and not args.dry_run:
        rec = [dict(r, author=AUTHOR, pr=target["id"], host=target["host"], sha=target["sha"], posted=now_iso(),
                    review=name) for r in recovered]
        posted["posts"] += [{k: d[k] for k in POSTED_KEYS} for d in rec]
        runstatus.write_atomic(posted_path(dir_), posted)
        update_record(dir_, target["id"], rec)
        remember_threads(setup, rec)
    if not items:
        print("nothing to post", file=out)
        if not args.dry_run:
            record_evidence(dir_, name, findings, verdicts)
        return 0
    preview(items, out)
    print(f"\n{len(items)} comment(s) to post to PR {target['id']} at commit {target['sha'][:10]}.", file=out)
    if args.dry_run:
        print("dry run: nothing posted, no evidence added", file=out)
        return 0
    record_evidence(dir_, name, findings, verdicts)
    interactive = sys.stdin.isatty() if interactive is None else interactive
    if not interactive and ask is None:
        print("workboy: not asking without a terminal; run it in a terminal", file=out)
        return 1
    if not (ask or confirm)(len(items), target["id"], out):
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
                thread, author = post_one(target, it)
            except Exception as e:     # stop here: what is posted stays recorded, a re-run posts the rest
                failed = (it, e)
                break
            d = dict(it, thread=thread, author=f"{author} via {AUTHOR}" if author else AUTHOR, pr=target["id"],
                     host=target["host"], sha=target["sha"], posted=now_iso(), review=name)
            done.append(d)
            posted["posts"].append({k: d[k] for k in POSTED_KEYS})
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
    print(f"{len(done)} comment(s) posted to PR {target['id']}; RECORD.md updated", file=out)
    return 0


def add_parsers(rvsub):
    v = rvsub.add_parser("verdicts", help="read the owner's verdicts in REVIEW-<date>.md; rejected findings add offload evidence")
    v.add_argument("key")
    v.add_argument("--date", help="the review's date (YYYY-MM-DD) or file name; default: the newest")
    v.add_argument("--repo")
    v.set_defaults(fn=lambda a, p: cmd_verdicts(a, p))
    p = rvsub.add_parser("post", help="post the approved findings to the PR as inline comments (asks once)")
    p.add_argument("key")
    p.add_argument("--date", help="the review's date (YYYY-MM-DD) or file name; default: the newest")
    p.add_argument("--dry-run", action="store_true", help="print every comment; post nothing")
    p.add_argument("--repost", action="append", metavar="LABEL",
                   help="post this finding (e.g. F3) even though it looks like an earlier comment at the same lines")
    p.add_argument("--repo")
    p.set_defaults(fn=lambda a, p_: cmd_post(a, p_))

"""WORKBOY-RUNS.md: one file at the root of the main checkout that lists every run and where it stands.

Rewritten whole on every state change (`refresh`). Never committed: `/WORKBOY-RUNS.md` goes into the repo's
.git/info/exclude. A failure here never reaches the run: `refresh` catches everything and logs one line.
"""

import datetime
import json
import os
import sys

DOC_NAME = "WORKBOY-RUNS.md"
EXCLUDE_LINE = "/" + DOC_NAME
FINISHED_SHOWN = 10
REASON_MAX = 140
ACTIVE_STATES = ("running", "waiting", "paused", "parked", "stopped")   # a run in one of these still has work or a question


# ---------------------------------------------------------------- reading the run folders

def _load(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def collect(common):
    """[{'rec', 'state', 'updated'}] for every run folder under <common>/workboy/runs (run.json is required)."""
    base = os.path.join(common, "workboy", "runs")
    out = []
    for slug in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        d = os.path.join(base, slug)
        rec = _load(os.path.join(d, "run.json"))
        if not isinstance(rec, dict):
            continue
        state = _load(os.path.join(d, "state.json"))
        times = []
        for n in ("state.json", "run.json"):
            try:
                times.append(os.path.getmtime(os.path.join(d, n)))
            except OSError:
                pass
        out.append({"rec": rec, "state": state if isinstance(state, dict) else None, "updated": max(times or [0])})
    return out


# ---------------------------------------------------------------- pure helpers

def when(epoch):
    """Local time as YYYY-MM-DD HH:MM ('' when unknown)."""
    if not epoch:
        return ""
    return datetime.datetime.fromtimestamp(float(epoch)).strftime("%Y-%m-%d %H:%M")


def money(x):
    return f"${x:.2f}"


def cost_of(entry):
    st = entry["state"]
    return sum((h.get("cost") or 0.0) for h in (st or {}).get("history", []))


def one_line(text, limit=REASON_MAX):
    text = " ".join(str(text or "").split()).replace("|", "/")
    return text if len(text) <= limit else text[:limit - 3].rstrip() + "..."


def started_of(entry):
    st = entry["state"]
    if st and st.get("created"):
        return st["created"]
    created = entry["rec"].get("created_at")
    if created:
        try:
            return datetime.datetime.strptime(created, "%Y-%m-%dT%H:%M:%S%z").timestamp()
        except ValueError:
            pass
    return 0


def finished_at(entry):
    """When a run ended: the end of its last stage, else when it was removed, else the file time."""
    ends = [h.get("end") for h in ((entry["state"] or {}).get("history") or []) if h.get("end")]
    if ends:
        return max(ends)
    closed = entry["rec"].get("closed_at")
    if closed:
        try:
            return datetime.datetime.strptime(closed, "%Y-%m-%dT%H:%M:%S%z").timestamp()
        except ValueError:
            pass
    return entry["updated"]


def is_closed(entry):
    return entry["rec"].get("status") == "closed"


def is_active(entry):
    st = entry["state"]
    return not is_closed(entry) and bool(st) and st.get("status") in ACTIVE_STATES


def status_words(entry):
    """The run's status in plain words."""
    st = entry["state"]
    if not st:
        return "worktree only, no pipeline started"
    s = st.get("status")
    wf = st.get("waiting_for") or {}
    if s == "running":
        return "running"
    if s == "waiting":
        return "waiting for your approval" if wf.get("kind") == "approve" else "waiting for your answer"
    if s == "paused":
        until = when(st.get("pause_until"))
        return f"paused until {until} (usage limit)" if until else "paused (usage limit)"
    if s == "parked":
        return "paused: " + one_line(st.get("park_reason") or "stopped and needs a decision")
    if s == "stopped":
        return "stopped by you"
    if s == "done":
        return "finished"
    return str(s or "unknown")


def stage_words(entry):
    st = entry["state"]
    if not st:
        return "none"
    stage = st.get("stage")
    if not stage:
        return "none"
    visit = (st.get("visits") or {}).get(stage)
    return f"{stage}, round {visit}" if visit else stage


def outcome_words(entry):
    st = entry["state"]
    if is_closed(entry) and (not st or st.get("status") != "done"):
        return "removed" + (" (" + status_words(entry) + ")" if st else "")
    if st and st.get("status") == "done":
        return "finished, every stage passed"
    return status_words(entry)


def question_text(wf, limit=300):
    """The first lines of a waiting question's file, without the STATUS line ('' when unreadable)."""
    try:
        with open(wf["file"], errors="replace") as f:
            lines = [l.strip() for l in f.read().splitlines()]
    except (OSError, KeyError, TypeError):
        return ""
    lines = [l for l in lines if l and not l.upper().startswith("STATUS:")]
    return one_line(" ".join(lines), limit)


def waiting_items(entries):
    """[(slug, what is wanted, command)] for every active run that needs the owner."""
    items = []
    for e in entries:
        if not is_active(e):
            continue
        st, slug = e["state"], e["rec"]["slug"]
        s, wf = st.get("status"), st.get("waiting_for") or {}
        if s == "waiting" and wf.get("kind") == "approve":
            items.append((slug, "It is waiting for your approval at a gate.", f"workboy run approve {slug}"))
        elif s == "waiting":
            q = question_text(wf) or "A stage asked a question."
            items.append((slug, f"Stage {wf.get('stage', '?')} asks: {q}", f'workboy run answer {slug} "..."'))
        elif s == "parked":
            items.append((slug, "It stopped by itself: " + one_line(st.get("park_reason") or "no reason recorded"),
                          f"workboy run resume {slug}"))
        elif s == "stopped":
            items.append((slug, "You stopped it.", f"workboy run resume {slug}"))
    return items


# ---------------------------------------------------------------- rendering

def render(entries):
    """The whole file as text."""
    active = sorted((e for e in entries if is_active(e)), key=lambda e: -e["updated"])
    waiting = waiting_items(entries)
    finished = sorted((e for e in entries if not is_active(e) and (is_closed(e) or (e["state"] or {}).get("status") == "done")),
                      key=lambda e: -finished_at(e))
    kept = [e for e in entries if not is_closed(e) and not is_active(e) and os.path.isdir(e["rec"].get("path", ""))]

    if waiting:
        nxt = f"Next step: {waiting[0][2]}"
    elif active:
        nxt = "Next step: nothing, the runs are working. Check again later."
    else:
        nxt = "Next step: nothing is running. Start one with `workboy run start`."
    out = ["# Workboy runs", "",
           "> **Read this first**",
           "> This file lists every workboy run in this repo, where its worktree is and where it stands.",
           f"> Active runs: {len(active)}. Waiting for you: {len(waiting)}.",
           f"> {nxt}", ""]

    out += ["## Waiting for you", ""]
    if waiting:
        for slug, what, cmd in waiting:
            out += [f"- **{slug}**: {what}", f"  Run: `{cmd}`"]
    else:
        out.append("Nothing is waiting for you.")
    out.append("")

    out += ["## Active runs", ""]
    if active:
        out += ["| Name | Branch | Worktree | Stage | Status | Cost so far | Started | Last update |",
                "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for e in active:
            r = e["rec"]
            out.append(f"| {r['slug']} | {r.get('branch', '')} | {r.get('path', '')} | {stage_words(e)} | {status_words(e)} | "
                       f"{money(cost_of(e))} | {when(started_of(e))} | {when(e['updated'])} |")
    else:
        out.append("No active runs.")
    out.append("")

    out += [f"## Finished runs (last {FINISHED_SHOWN})", ""]
    if finished:
        out += ["| Name | Outcome | Cost | Finished | Full report |", "| --- | --- | --- | --- | --- |"]
        for e in finished[:FINISHED_SHOWN]:
            slug = e["rec"]["slug"]
            report = f"`workboy run report {slug}`" if e["state"] else "none (no pipeline ran)"
            out.append(f"| {slug} | {outcome_words(e)} | {money(cost_of(e))} | {when(finished_at(e))} | {report} |")
    else:
        out.append("No finished runs yet.")
    out.append("")

    out += ["## Kept worktrees", ""]
    if kept:
        out.append("These worktrees still exist but no pipeline is running in them. Remove one with its command, which also "
                   "drops its containers and databases.")
        out.append("")
        for e in kept:
            r = e["rec"]
            out.append(f"- {r['slug']}: {r.get('path', '')} (branch {r.get('branch', '')}). Remove: `workboy worktree rm {r['slug']}`")
    else:
        out.append("No kept worktrees.")
    out += ["", "---", f"Workboy rewrites this file on every stage, so any edit you make here is lost. Written {when(datetime.datetime.now().timestamp())}.", ""]
    return "\n".join(out)


# ---------------------------------------------------------------- writing

def main_checkout(common):
    """The main checkout of a git common dir (its parent), or None when the layout is unusual."""
    common = os.path.abspath(common)
    if os.path.basename(common) != ".git":
        return None
    return os.path.dirname(common)


def ensure_excluded(common):
    """Add /WORKBOY-RUNS.md to <common>/info/exclude once. Returns True when the line was added."""
    path = os.path.join(common, "info", "exclude")
    try:
        with open(path) as f:
            text = f.read()
    except FileNotFoundError:
        text = ""
    if EXCLUDE_LINE in [l.strip() for l in text.splitlines()]:
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a") as f:
        f.write(("" if not text or text.endswith("\n") else "\n") + EXCLUDE_LINE + "\n")
    return True


def write_atomic(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        f.write(text)
    os.replace(tmp, path)


def write_doc(common):
    """Regenerate the file in the main checkout. Returns its path, or None when there is no main checkout."""
    root = main_checkout(common)
    if not root or not os.path.isdir(root):
        return None
    ensure_excluded(common)
    path = os.path.join(root, DOC_NAME)
    write_atomic(path, render(collect(common)))
    return path


def refresh(common, err=sys.stderr):
    """write_doc that never raises: a problem becomes one log line."""
    try:
        return write_doc(common)
    except Exception as e:   # the doc is a convenience; it must never stop a run
        try:
            print(f"workboy: could not write {DOC_NAME}: {e}", file=err)
        except Exception:
            pass
        return None

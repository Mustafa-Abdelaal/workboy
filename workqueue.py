"""`workboy queue`: work through a repo's ticket roadmap, one pipeline run per ticket, unattended.

(Named workqueue.py, not queue.py: a file called queue.py in this folder would shadow Python's own `queue` module.)

Tickets are markdown files `<map dir>/tickets/*.md` with a small frontmatter block:

    ---
    label: wayfinder:task
    status: open            open | closed | pushed (built and pushed on `branch`, waiting for its PR to merge)
    mode: afk               afk (the queue may build it) | hitl (waits for the owner)
    category: pattern-feature
    assignee:               empty = nobody has claimed it
    blocked-by: [01-bootstrap-workspace]     slugs = file names without .md
    may-edit: [scripts/, Cargo.lock]         optional, paths a worker may touch although they are protected
    touches: [src/store/, migrations/]       optional, the files or folders the ticket's work is in
    ---

The run's scope (the paths the repo's rule list is matched on, so the brief names the rule files to read; see
rulemap.py) is `touches` when set, else every backticked path in the body that exists in the repo; `may-edit` is
always added.

The frontier is every open afk ticket nobody has claimed whose blockers all exist and are done, in file name order.
A blocker is done when it is closed, or pushed and its branch head is already in origin/main (the queue fetches once
per invocation to know; a pushed ticket found merged is set to closed). A pushed ticket never runs again.
"""

import fcntl
import hashlib
import os
import re
import subprocess
import sys
import time
import argparse

import engine
import repoconfig
import runstatus
import tooling
import workboy as fm

TERMINAL = engine.TERMINAL
STOP_STATES = ("waiting",)          # a run that waits for an answer or an approval has no one to answer it
LIST_KEYS = ("blocked-by", "may-edit", "touches")
SLUG_MAX = 24


class QueueError(fm.WorkboyError):
    pass


# ---------------------------------------------------------------- tickets

def _unquote(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def _strip_comment(v):
    if v[:1] in "\"'":
        return v
    return re.sub(r"\s+#.*$", "", v)


def _split_list(v):
    v = v.strip()
    if v.startswith("["):
        v = v[1:]
        if v.endswith("]"):
            v = v[:-1]
    return [x for x in (_unquote(p) for p in v.split(",")) if x]


def parse_frontmatter(text):
    """The `key: value` pairs between the leading `---` lines. Lists (`[a, b]`, `[]`, or `- item` lines) come back as
    lists for blocked-by and may-edit; everything else is a string. Unknown keys are kept; nothing raises."""
    lines = text.replace("\r\n", "\n").split("\n")
    if not lines or lines[0].strip() != "---":
        return {}
    out = {}
    key = None
    for line in lines[1:]:
        if line.strip() == "---":
            break
        m = re.match(r"^\s+-\s*(.*)$", line)
        if m and key in LIST_KEYS and isinstance(out.get(key), list):
            item = _unquote(_strip_comment(m.group(1)))
            if item:
                out[key].append(item)
            continue
        m = re.match(r"^([A-Za-z][A-Za-z0-9_-]*)\s*:\s*(.*)$", line)
        if not m:
            continue
        key = m.group(1).lower()
        val = _strip_comment(m.group(2)).strip()
        out[key] = _split_list(val) if key in LIST_KEYS else _unquote(val)
    return out


def split_frontmatter(text):
    """(frontmatter lines, body): the frontmatter is the first `---` ... `---` block only; the body is everything after
    it, `---` rules included. Text without a leading `---` line is all body."""
    lines = text.replace("\r\n", "\n").split("\n")
    if not lines or lines[0].strip() != "---":
        return [], text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return lines[1:i], "\n".join(lines[i + 1:])
    return lines[1:], ""


def set_ticket_fields(path, fields):
    """Set frontmatter keys (in order; added when missing) in the ticket file. Returns True when the file changed."""
    with open(path, errors="replace") as f:
        text = f.read()
    lines = text.replace("\r\n", "\n").split("\n")
    if not lines or lines[0].strip() != "---":
        lines = ["---"] + [f"{k}: {v}" for k, v in fields.items()] + ["---"] + lines
    else:
        end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
        if end is None:
            return False
        for k, v in fields.items():
            want = f"{k}: {v}"
            for i in range(1, end):
                if re.match(rf"^{re.escape(k)}\s*:", lines[i]):
                    if not re.match(rf"^{re.escape(k)}\s*:\s*{re.escape(str(v))}(\s|#|$)", lines[i]):
                        lines[i] = want
                    break
            else:
                lines.insert(end, want)
                end += 1
    new = "\n".join(lines)
    if new == text.replace("\r\n", "\n"):
        return False
    with open(path, "w") as f:
        f.write(new)
    return True


def close_ticket_file(path):
    """Set `status: closed` in the ticket's frontmatter (added when missing). Returns True when the file changed."""
    return set_ticket_fields(path, {"status": "closed"})


def push_ticket_file(path, branch):
    """Set `status: pushed` and `branch: <name>`: built and pushed, not on main yet. Returns True when it changed."""
    return set_ticket_fields(path, {"status": "pushed", "branch": branch})


def map_outside_repo(main_dir, map_dir):
    """Is the ticket map outside the repo (so no run's commit can close its tickets)?"""
    a, b = os.path.realpath(main_dir), os.path.realpath(map_dir)
    return os.path.commonpath([a, b]) != a


def _slug_of(name):
    name = name.strip()
    name = name.split("/")[-1]
    return name[:-3] if name.endswith(".md") else name


class Ticket:
    def __init__(self, path, text):
        fmt = parse_frontmatter(text)
        self.path = path
        self.slug = _slug_of(os.path.basename(path))
        self.status = (fmt.get("status") or "open").lower()
        self.branch = fmt.get("branch") or ""
        self.mode = (fmt.get("mode") or "hitl").lower()          # unknown mode: never run it unattended
        self.category = fmt.get("category") or ""
        self.assignee = fmt.get("assignee") or ""
        self.label = fmt.get("label") or ""
        self.blocked_by = [_slug_of(b) for b in fmt.get("blocked-by", [])]
        self.may_edit = list(fmt.get("may-edit", []))
        self.touches = list(fmt.get("touches", []))
        self.body = split_frontmatter(text)[1]
        m = re.search(r"^#\s+(.+)$", self.body, re.M)
        self.title = m.group(1).strip() if m else self.slug

    @property
    def is_open(self):
        return self.status not in ("closed", "pushed")


def tickets_dir(map_dir):
    return os.path.join(map_dir, "tickets")


def load_tickets(map_dir):
    """{slug: Ticket} in file name order."""
    d = tickets_dir(map_dir)
    if not os.path.isdir(d):
        raise QueueError(f"no tickets folder: {d}")
    out = {}
    for name in sorted(os.listdir(d)):
        if name.endswith(".md"):
            p = os.path.join(d, name)
            with open(p, errors="replace") as f:
                t = Ticket(p, f.read())
            out[t.slug] = t
    return out


def missing_blockers(tickets):
    """{ticket slug: [blocker slugs with no file]} for open tickets."""
    out = {}
    for t in tickets.values():
        if t.is_open:
            gone = [b for b in t.blocked_by if b not in tickets]
            if gone:
                out[t.slug] = gone
    return out


MAIN_REF = "origin/main"


def _done(t, merged):
    return t.status == "closed" or (t.status == "pushed" and t.slug in merged)


def _ready(t, tickets, merged=()):
    return t.is_open and not t.assignee and all(_done(tickets[b], merged) for b in t.blocked_by)


def frontier(tickets, merged=()):
    """Open afk tickets, unclaimed, every blocker done (closed, or pushed and in `merged`). Raises QueueError naming
    blockers that have no file."""
    gone = missing_blockers(tickets)
    if gone:
        raise QueueError("tickets blocked by a ticket that does not exist: "
                         + "; ".join(f"{s} needs {', '.join(b)}" for s, b in gone.items()))
    return [t for t in tickets.values() if t.mode == "afk" and _ready(t, tickets, merged)]


def hitl_ready(tickets, merged=()):
    """Open hitl tickets whose blockers are done: the ones the owner can pick up now."""
    gone = missing_blockers(tickets)
    return [t for t in tickets.values() if t.mode == "hitl" and not gone.get(t.slug) and _ready(t, tickets, merged)]


def counts(tickets):
    ts = list(tickets.values())
    return {"open": sum(t.is_open for t in ts), "closed": sum(t.status == "closed" for t in ts),
            "pushed": sum(t.status == "pushed" for t in ts),
            "afk": sum(t.mode == "afk" for t in ts), "hitl": sum(t.mode == "hitl" for t in ts)}


def pushed_tickets(tickets):
    return [t for t in tickets.values() if t.status == "pushed"]


def fetch_origin(main_dir):
    """`git fetch origin` in the main checkout. Returns None when it worked, else the error text."""
    p = _git(main_dir, "fetch", "-q", "origin")
    return None if p.returncode == 0 else ((p.stderr or p.stdout).strip()[-500:] or f"exit code {p.returncode}")


def branch_merged(main_dir, branch):
    """Is the head of `branch` (the local branch, else origin/<branch>) an ancestor of origin/main?"""
    if not branch:
        return False
    for ref in (f"refs/heads/{branch}", f"refs/remotes/origin/{branch}"):
        head = _git(main_dir, "rev-parse", "--verify", "-q", ref + "^{commit}").stdout.strip()
        if head:
            return _git(main_dir, "merge-base", "--is-ancestor", head, MAIN_REF).returncode == 0
    return False


def merged_pushed(main_dir, tickets):
    """Slugs of pushed tickets whose branch is already in origin/main (as last fetched)."""
    return {t.slug for t in pushed_tickets(tickets) if branch_merged(main_dir, t.branch)}


def publish_mode(st):
    """How the run published: "land" when a publish stage with mode = "land" passed, "push" when only push-mode publish
    stages passed, None when no publish stage passed."""
    stages = {s["id"]: s for s in st.get("pipeline", {}).get("stages", [])}
    modes = {stages[h["stage"]].get("mode", "push") for h in st.get("history", [])
             if h.get("verdict") == "PASS" and stages.get(h.get("stage"), {}).get("kind") == "publish"}
    return "land" if "land" in modes else ("push" if modes else None)


# ---------------------------------------------------------------- slugs, environment, run variables

def derive_slug(ticket_slug):
    """A run slug from a ticket file name: lower-case letters, digits, dashes; at most 24 characters."""
    s = re.sub(r"[^a-z0-9]+", "-", ticket_slug.lower()).strip("-")[:SLUG_MAX].strip("-") or "ticket"
    return s


def pick_run_slug(common, ticket_slug):
    """derive_slug, plus -2, -3 ... when a run (closed or not) already uses that name."""
    base = derive_slug(ticket_slug)
    n = 1
    while True:
        suffix = "" if n == 1 else f"-{n}"
        cand = base[:SLUG_MAX - len(suffix)].rstrip("-") + suffix
        try:
            fm.validate_slug(cand)
        except fm.WorkboyError:
            n += 1
            continue
        if not os.path.exists(engine.state_path(common, cand)) and not os.path.exists(fm.run_json_path(common, cand)):
            return cand
        n += 1


def run_env(ticket):
    return {"WORKBOY_RUN": "1", "WORKBOY_MAY_EDIT": ":".join(ticket.may_edit)}


BODY_PATH_RE = re.compile(r"`([A-Za-z0-9_.][^`\s]*/[^`\s]*|[A-Za-z0-9_-][^`\s/]*\.[A-Za-z0-9]+)`")


def work_paths(main_dir, ticket):
    """The paths the ticket's work is in: `touches`, else backticked paths in its body that exist in the repo
    (folders get a trailing /); plus `may-edit`. Order kept, no repeats."""
    if ticket.touches:
        found = list(ticket.touches)
    else:
        found = []
        for m in BODY_PATH_RE.finditer(ticket.body):
            p = m.group(1).rstrip(".,:;")
            full = os.path.join(main_dir, p)
            if os.path.isdir(full):
                found.append(p.rstrip("/") + "/")
            elif os.path.isfile(full):
                found.append(p)
    return list(dict.fromkeys(found + list(ticket.may_edit)))


def rel_to(main_dir, path):
    r = os.path.relpath(path, main_dir)
    return path if r.startswith("..") else r


def run_vars(main_dir, map_dir, ticket):
    return {"ticket": rel_to(main_dir, ticket.path), "ticket_slug": ticket.slug, "map": rel_to(main_dir, map_dir),
            "category": ticket.category}


# ---------------------------------------------------------------- git preflight

def _git(repo, *args):
    return subprocess.run(["git", "-C", repo, *args], text=True, capture_output=True)


def preflight(main_dir):
    """Before each run when pushing: fetch, then make sure the main checkout can follow origin/main. Raises QueueError."""
    p = _git(main_dir, "fetch", "origin")
    if p.returncode != 0:
        raise QueueError(f"git fetch origin failed:\n{(p.stderr or p.stdout).strip()[-500:]}")
    branch = _git(main_dir, "symbolic-ref", "-q", "--short", "HEAD").stdout.strip()
    if branch != "main":
        raise QueueError(f"the main checkout {main_dir} is on '{branch or 'a detached HEAD'}', not main; switch it with `git switch main`")
    dirty = _git(main_dir, "status", "--porcelain").stdout.strip()
    if dirty:
        raise QueueError(f"the main checkout {main_dir} has uncommitted changes; commit or stash them:\n{dirty[:400]}")
    if _git(main_dir, "merge-base", "--is-ancestor", "HEAD", "origin/main").returncode != 0:
        raise QueueError("local main has commits that are not on origin/main (or has diverged); push or rebase it so it "
                         "can fast-forward to origin/main")
    p = _git(main_dir, "merge", "--ff-only", "-q", "origin/main")
    if p.returncode != 0:
        raise QueueError(f"cannot fast-forward main to origin/main:\n{(p.stderr or p.stdout).strip()[-500:]}")


# ---------------------------------------------------------------- locking, notes

def lock_path(main_dir):
    tag = hashlib.sha1(os.path.realpath(main_dir).encode()).hexdigest()[:8]
    return os.path.join(tooling.state_dir(), f"queue-{os.path.basename(main_dir)}-{tag}.lock")


def log_path(main_dir):
    return lock_path(main_dir)[:-5] + ".log"


def take_lock(main_dir):
    p = lock_path(main_dir)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fd = os.open(p, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        raise QueueError(f"another queue is already running for {main_dir} (lock {p})")
    return fd


def parked_dir():
    return os.environ.get("WORKBOY_PARKED_DIR") or os.path.join(runstatus.data_dir(), "parked")


def last_report(common, slug, st):
    for h in reversed(st.get("history") or []):
        p = engine.report_file(engine.rdir(common, slug), h["stage"], h["visit"], h.get("package"))
        if os.path.isfile(p):
            return p
    return os.path.join(engine.rdir(common, slug), "artifacts", "reports")


def write_park_note(main_dir, common, ticket, slug, st):
    """A short note in the workboard's parked folder so the next session knows what stopped and how to resume."""
    d = parked_dir()
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, f"{os.path.basename(main_dir)}-{ticket.slug}.md")
    reason = st.get("park_reason") or (st.get("waiting_for") or {}).get("text") or "no reason recorded"
    with open(path, "w") as f:
        f.write(f"# Parked: {ticket.slug} ({os.path.basename(main_dir)})\n\n"
                f"- Ticket: {rel_to(main_dir, ticket.path)} ({ticket.title})\n"
                f"- Run: {slug}, status {st['status']}, stopped at stage '{st.get('stage')}'\n"
                f"- Why: {reason}\n"
                f"- Last report: {last_report(common, slug, st)}\n"
                f"- Resume: workboy run resume {slug} --repo {main_dir}\n"
                f"- Then restart the queue: workboy queue run --repo {main_dir}\n")
    return path


# ---------------------------------------------------------------- the loop

def poll_seconds():
    return float(os.environ.get("WORKBOY_QUEUE_POLL", "30"))


def start_ticket(args_repo, main_dir, map_dir, ticket, cfg, answers, say):
    """Start a run for the ticket exactly as `workboy run start` would. Returns the run slug."""
    common = fm.resolve_repo(main_dir)[1]
    slug = pick_run_slug(common, ticket.slug)
    if not ticket.category:
        raise QueueError(f"ticket {ticket.slug} has no category; set `category:` in its frontmatter")
    profile = fm.load_profile(fm.pick_profile(None, main_dir))
    ns = argparse.Namespace(slug=slug, pipeline=None, spec=[ticket.path], answers=answers, no_push=False,
                            no_evidence=False, set=None, base=None if cfg["land_push"] else "main",
                            branch=None, repo=main_dir,
                            var=[f"{k}={v}" for k, v in run_vars(main_dir, map_dir, ticket).items()],
                            env=[f"{k}={v}" for k, v in run_env(ticket).items()],
                            scope=work_paths(main_dir, ticket))
    engine.cmd_start(ns, profile)
    say(f"queue: started run '{slug}' for ticket {ticket.slug}")
    return slug


def wait_for_run(common, slug, say, sleep=time.sleep):
    """Poll the run's state file until it is done, parked, stopped or waiting. Returns the state."""
    dead = 0
    while True:
        st = engine.load_state(common, slug)
        if st["status"] in TERMINAL or st["status"] in STOP_STATES:
            return st
        if st.get("loop") and not engine.loop_alive(common, slug):
            dead += 1
            if dead >= 3:
                st["status"] = "stopped"
                st["park_reason"] = "the run's loop process died; `workboy run resume` starts it again"
                return st
        else:
            dead = 0
        sleep(poll_seconds())


def check_merged(main_dir, tickets, fetched, say):
    """Pushed tickets whose branch is in origin/main. `fetched` is a one-item list holding the fetch result of this queue
    invocation (None: not fetched yet); the fetch happens once, and only when some ticket is pushed. A failed fetch
    counts every pushed ticket as not merged and says so once."""
    if not pushed_tickets(tickets):
        return set()
    if fetched[0] is None:
        err = fetch_origin(main_dir)
        fetched[0] = "ok" if err is None else "failed"
        if err is not None:
            say(f"queue: git fetch origin failed, so pushed tickets count as not merged and the tickets they block "
                f"wait:\n{err}")
    return merged_pushed(main_dir, tickets) if fetched[0] == "ok" else set()


def dry_run(main_dir, map_dir, tickets, max_runs, say):
    """Print which tickets would run, in order, assuming each one closes. Starts nothing."""
    sim = {s: t for s, t in tickets.items()}
    merged = check_merged(main_dir, sim, [None], say)
    n = 0
    while max_runs is None or n < max_runs:
        front = frontier(sim, merged)
        if not front:
            break
        t = front[0]
        n += 1
        say(f"[dry-run] {n}. {t.slug}  ({t.title})  category={t.category or '(missing!)'}")
        say(f"           run {derive_slug(t.slug)}  vars {run_vars(main_dir, map_dir, t)}  env {run_env(t)}")
        t.status = "closed"
    waiting = hitl_ready(sim, merged)
    if not n:
        say("[dry-run] nothing to run")
    if waiting:
        say("waiting for the owner:\n" + "\n".join(f"  - {t.slug}: {t.title}" for t in waiting))
    return 0


def run_queue(repo, map_dir, max_runs=None, budget_usd=None, dry=False, answers="judgement", say=print,
              sleep=time.sleep):
    """The loop. Returns 0 when it stopped normally (nothing left, --max, budget), 1 when it stopped on a problem."""
    main_dir, common = fm.resolve_repo(repo)
    map_dir = os.path.abspath(os.path.join(main_dir, map_dir))
    cfg = fm.repo_config(main_dir)
    if not cfg:
        raise QueueError(f"{main_dir} has no workboy settings; add {repoconfig.places(main_dir)}")
    if dry:
        return dry_run(main_dir, map_dir, load_tickets(map_dir), max_runs, say)
    lock = take_lock(main_dir)
    fetched = [None]
    try:
        spent, started = 0.0, 0
        while True:
            if max_runs is not None and started >= max_runs:
                say(f"queue: stopped, {started} run(s) done (--max {max_runs}); ${spent:.2f} spent")
                return 0
            if budget_usd is not None and spent >= budget_usd:
                say(f"queue: stopped, ${spent:.2f} spent has reached the budget of ${budget_usd:.2f}")
                return 0
            if cfg["land_push"]:
                preflight(main_dir)
            tickets = load_tickets(map_dir)
            merged = check_merged(main_dir, tickets, fetched, say)
            if merged and map_outside_repo(main_dir, map_dir):
                for s_ in sorted(merged):
                    if close_ticket_file(tickets[s_].path):
                        say(f"queue: ticket {s_} is merged into {MAIN_REF} (branch {tickets[s_].branch}); "
                            f"set `status: closed` in {tickets[s_].path}")
                tickets = load_tickets(map_dir)
            front = frontier(tickets, merged)
            if not front:
                say(f"queue: no ticket left to build; {started} run(s) done, ${spent:.2f} spent")
                for t in pushed_tickets(tickets):
                    if t.slug not in merged:
                        say(f"  - {t.slug}: pushed on branch {t.branch or '(no branch recorded)'}, waiting for merge")
                waiting = hitl_ready(tickets, merged)
                if waiting:
                    say("waiting for the owner:\n" + "\n".join(f"  - {t.slug}: {t.title}" for t in waiting))
                return 0
            ticket = front[0]
            slug = start_ticket(repo, main_dir, map_dir, ticket, cfg, answers, say)
            started += 1
            st = wait_for_run(common, slug, say, sleep)
            spent += engine.spend(st)
            if st["status"] != "done":
                note = write_park_note(main_dir, common, ticket, slug, st)
                say(f"queue: run '{slug}' is {st['status']} at stage '{st.get('stage')}': {st.get('park_reason') or ''}\n"
                    f"queue: stopped. Note written to {note}")
                return 1
            pushed_only = publish_mode(st) == "push"
            if map_outside_repo(main_dir, map_dir) and os.path.isfile(ticket.path) and pushed_only:
                # the branch is pushed for a PR, not on main: the tickets it blocks must wait until it is merged
                branch = fm.load_run(common, slug)["branch"]
                push_ticket_file(ticket.path, branch)
                msg = (f"queue: ticket {ticket.slug} pushed on branch {branch} by run '{slug}' "
                       f"(${engine.spend(st):.2f}); set `status: pushed` in {ticket.path}. Tickets it blocks wait "
                       f"until the branch is merged into {MAIN_REF}")
                say(msg)
                try:
                    engine.event(st, msg)
                except (OSError, KeyError, TypeError):
                    pass
                continue
            if map_outside_repo(main_dir, map_dir) and os.path.isfile(ticket.path):
                # the run works in a worktree of the repo and cannot close a ticket kept outside it: the queue does
                if close_ticket_file(ticket.path):
                    msg = f"queue: ticket {ticket.slug} lives outside the repo; the queue set `status: closed` in {ticket.path}"
                    say(msg)
                    try:
                        engine.event(st, msg)
                    except (OSError, KeyError, TypeError):
                        pass
            again = None
            if os.path.isfile(ticket.path):
                with open(ticket.path, errors="replace") as f:
                    again = Ticket(ticket.path, f.read())
            if again is None or again.is_open:
                say(f"queue: run '{slug}' is done but ticket {ticket.slug} is not closed in {main_dir}. "
                    f"The resolve stage should have set `status: closed`. Stopped.")
                return 1
            say(f"queue: ticket {ticket.slug} closed by run '{slug}' (${engine.spend(st):.2f})")
    finally:
        os.close(lock)


# ---------------------------------------------------------------- commands

def cmd_status(args, profile):
    main_dir, _ = fm.resolve_repo(args.repo)
    map_dir = os.path.abspath(os.path.join(main_dir, args.map))
    tickets = load_tickets(map_dir)
    c = counts(tickets)
    fm.say(f"tickets: {c['open']} open, {c['closed']} closed, {c['pushed']} pushed; {c['afk']} afk, {c['hitl']} hitl")
    merged = merged_pushed(main_dir, tickets)   # as of the last fetch; `queue run` fetches first
    for t in pushed_tickets(tickets):
        state = (f"merged into {MAIN_REF} (the next `queue run` closes it)" if t.slug in merged
                 else "waiting for merge")
        fm.say(f"  pushed: {t.slug}  branch {t.branch or '(none recorded)'}  {state}")
    try:
        front = frontier(tickets, merged)
    except QueueError as e:
        fm.say(f"ERROR: {e}")
        return 1
    fm.say("next in the queue:" if front else "next in the queue: nothing")
    for i, t in enumerate(front, 1):
        fm.say(f"  {i}. {t.slug}  ({t.category or 'no category'})  {t.title}")
    waiting = hitl_ready(tickets, merged)
    fm.say("ready for the owner:" if waiting else "ready for the owner: nothing")
    for t in waiting:
        fm.say(f"  - {t.slug}  {t.title}")
    return 0


def cmd_run(args, profile):
    if args.detach:
        main_dir, _ = fm.resolve_repo(args.repo)
        p = lock_path(main_dir)
        if os.path.exists(p):
            fd = os.open(p, os.O_RDWR)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                raise QueueError(f"another queue is already running for {main_dir}")
            finally:
                os.close(fd)
        argv = [sys.executable, os.path.join(fm.HERE, "workboy.py"), "queue", "run", "--repo", main_dir, "--map", args.map,
                "--answers", args.answers]
        if args.max is not None:
            argv += ["--max", str(args.max)]
        if args.budget_usd is not None:
            argv += ["--budget-usd", str(args.budget_usd)]
        log = log_path(main_dir)
        os.makedirs(os.path.dirname(log), exist_ok=True)
        engine.spawn(argv, main_dir, log, double=True)
        fm.say(f"queue started in the background; log: {log}")
        return 0
    return run_queue(args.repo, args.map, args.max, args.budget_usd, args.dry_run, args.answers, say=fm.say)

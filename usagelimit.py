"""Claude usage limits: when a limit resets, which Claude account is logged in, and waiting for either.

Used by build runs (engine.py: a run "paused" by a limit) and by reviews (review_stages.py: a review waits in its
terminal). A wait ends on the first of:
  - the reset time Claude gave (or 30 minutes when it gave none);
  - a change of Claude account: the owner logged in to another account (`claude`, then `/login`), so the account
    identity in Claude's settings file changed;
  - `workboy retry <id>`, which stops the waiting process and starts a new one from the owner's shell (so a new
    CLAUDE_CONFIG_DIR in that shell counts too).

The account identity is read ONLY from `oauthAccount.accountUuid` and `oauthAccount.organizationUuid` in
$CLAUDE_CONFIG_DIR/.claude.json (else ~/.claude.json), and only a short hash of the two is kept or compared. Nothing
else in that file (tokens, email, names) is read into a variable, copied or logged.
"""

import datetime
import hashlib
import json
import os
import time

FALLBACK_S = 1800      # Claude named no reset time: try again after 30 minutes
POLL_S = 5             # WORKBOY_LIMIT_POLL: how often a waiting review looks at the clock and the account
# The shortest wait after the 1st, 2nd, 3rd and 4th limit hit in a row of the same stage. A reset time already past
# (or an error that only looks like a limit) would otherwise end the wait at once and call Claude again in a tight loop.
BACKOFF_S = (60, 120, 300, 600)
if os.environ.get("WORKBOY_LIMIT_BACKOFF"):   # tests only: e.g. "0.05,0.1,0.2,0.3"
    BACKOFF_S = tuple(float(x) for x in os.environ["WORKBOY_LIMIT_BACKOFF"].split(","))
MAX_HITS = 5           # the 5th limit hit in a row of one stage stops (parks) the run or review instead of waiting again

_cache = {}            # account file path -> ((mtime_ns, size), identity hash or "")


def now():
    return time.time()


def poll_seconds():
    try:
        return max(0.01, float(os.environ.get("WORKBOY_LIMIT_POLL") or POLL_S))
    except ValueError:
        return POLL_S


def reset_epoch(value, t=None):
    """The reset time as epoch seconds: a number, a numeric string or an ISO time; None or garbage gives now + 30
    minutes. A time already past is kept as it is (the wait ends at once)."""
    t = now() if t is None else t
    out = None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        out = float(value)
    elif isinstance(value, str) and value.strip():
        v = value.strip()
        try:
            out = float(v)
        except ValueError:
            try:
                out = datetime.datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp()
            except ValueError:
                out = None
    if out is not None and out > 1e12:   # milliseconds
        out /= 1000.0
    if out is None:
        return t + FALLBACK_S
    return out


def wait_until(reset, hits, t=None):
    """When the wait after a limit ends: Claude's reset time, but never sooner than the backoff for the `hits`-th limit
    hit in a row of the same stage (1st: 60 seconds, 2nd: 2 minutes, 3rd: 5 minutes, later: 10 minutes)."""
    t = now() if t is None else t
    n = max(1, int(hits or 1))
    return max(reset_epoch(reset, t), t + BACKOFF_S[min(n, len(BACKOFF_S)) - 1])


def too_many(hits):
    """True when this many limit hits in a row of one stage means: stop and park instead of waiting again."""
    return int(hits or 0) >= MAX_HITS


def stuck_words(who, hits, retry_command):
    """Why a run or review stopped after hitting the limit again and again, and what to do."""
    return (f"Claude's usage limit stopped {who} {hits} times in a row, even after waiting longer each time, so it "
            f"stopped here instead of trying again forever. Nothing finished is lost. When your usage limit has reset "
            f"(or after you log in to a different Claude account: run `claude`, then `/login`), carry on with: "
            f"{retry_command}")


def account_file(env=None):
    env = os.environ if env is None else env
    base = env.get("CLAUDE_CONFIG_DIR")
    if base:
        return os.path.join(os.path.expanduser(base), ".claude.json")
    return os.path.join(os.path.expanduser("~"), ".claude.json")


def account_id(env=None):
    """A short hash of the logged-in Claude account (account and organization ids), or "" when it cannot be read.
    Re-reads the file only when its size or modification time changed."""
    path = account_file(env)
    try:
        s = os.stat(path)
    except OSError:
        return ""
    key = (s.st_mtime_ns, s.st_size)
    got = _cache.get(path)
    if got and got[0] == key:
        return got[1]
    ident = ""
    try:
        with open(path) as f:
            data = json.load(f)
        acct = data.get("oauthAccount") if isinstance(data, dict) else None
        if isinstance(acct, dict):
            a, o = acct.get("accountUuid"), acct.get("organizationUuid")
            if a or o:
                ident = hashlib.sha256(f"{a or ''}|{o or ''}".encode()).hexdigest()[:16]
        del data, acct
    except (OSError, ValueError):
        ident = ""
    _cache[path] = (key, ident)
    return ident


def account_changed(before, env=None):
    """True when a different Claude account is logged in now than `before` (an account_id value). `before` None means
    "not recorded" (an older state file): never counts as a change."""
    if before is None:
        return False
    cur = account_id(env)
    return bool(cur) and cur != before


def wake_reason(until, before, t=None):
    """Why a wait is over, in plain words, or None while it goes on."""
    t = now() if t is None else t
    if until is not None and t >= float(until):
        return "the usage limit's reset time has passed"
    if account_changed(before):
        return "a different Claude account is logged in now"
    return None


def clock(epoch):
    """`14:05` today, `Mon 14:05` another day."""
    d = datetime.datetime.fromtimestamp(float(epoch))
    return d.strftime("%H:%M") if d.date() == datetime.date.today() else d.strftime("%a %d %b %H:%M")


def duration(sec):
    sec = int(max(0, sec))
    h, r = divmod(sec, 3600)
    m = r // 60
    return f"{h}h{m:02d}m" if h else f"{max(1, m)} min"


def waiting_words(until, retry_command):
    """The plain-English lines shown while waiting: until when, and the two ways to go on sooner."""
    return (f"Claude's usage limit was reached. Waiting until {clock(until)} (in {duration(until - now())}); it carries "
            f"on by itself then. To go on sooner: log in to a different Claude account (run `claude`, then `/login`), "
            f"and it notices within a few seconds; or run `{retry_command}`, which starts it again from your shell "
            f"(so a different CLAUDE_CONFIG_DIR set there is used).")


def short_status(until):
    return f"waiting for usage limit until {clock(until)}"


def wait(until, before, should_stop=None, on_tick=None, sleep=time.sleep):
    """Block until the reset time or an account change. Returns the reason in plain words, or None when
    `should_stop()` said to stop first."""
    while True:
        why = wake_reason(until, before)
        if why:
            return why
        if should_stop and should_stop():
            return None
        if on_tick:
            on_tick()
        sleep(min(poll_seconds(), max(0.01, float(until) - now())))

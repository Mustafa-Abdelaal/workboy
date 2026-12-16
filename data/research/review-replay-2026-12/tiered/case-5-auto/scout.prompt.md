## Task the change was meant to accomplish

Review the uncommitted diff in these files only (other staged/modified files in the tree belong to other work, ignore them): scripts/night.py, scripts/night/test_night.py, docs/plans/overnight-v2.md, .claude/skills/night/SKILL.md. Use `git diff -- <those files>`.

Task it was meant to accomplish: overnight-v2 plan section 11 says the overnight scheduler must count free-model requests per provider and stop handing out OpenRouter models at 900 per day (OpenRouter's account limit is 1,000/day, resets 00:00 UTC; on 2026-11-12 the free agents made 1,015). Implementation: `openrouter_requests_today()` counts assistant messages with model.providerID 'openrouter' since 00:00 UTC in OpenCode's local SQLite DB (~/.local/share/opencode/opencode.db, opened read-only; table session_message, JSON column data) and returns None when unreadable (cap then not applied, status says so). `rank_models()` drops openrouter/ models at or past the cap and keeps the even/odd provider rotation. `model_env()` turns an empty list into a lone newline because scripts/free-agent-run.sh treats an empty FREE_AGENT_MODEL as "use docs/plans/free-models.txt" (which would bypass the cap), while a blank list makes it exit 13 (no model available; night.py then makes the item wait). Status line and morning report show the count.

Check in particular: correctness of the UTC-day boundary, the empty-list path through free-agent-run.sh (lines ~196-215) and night.py's exit-13 handling (~line 1780) and the free review step's handling of exit 13, any test that could pass without the change, whether reading OpenCode's DB can block or harm a running OpenCode (memory rule: never disturb a running OpenCode; read-only URI with timeout is used), and whether the docs edits are accurate. Verification so far: `python3 scripts/night/test_night.py` 77 OK; a live call returned 250 for today. verify.sh is n/a (no backend/frontend/e2e code changed). This is a workflow (scripts/) change; product part n/a.

## Changed files

- `.claude/skills/night/SKILL.md` (+1 −1)
- `docs/plans/overnight-v2.md` (+2 −2)
- `scripts/night.py` (+56 −6)
- `scripts/night/test_night.py` (+32 −0)

The change is the working tree against HEAD, plus untracked files.

## The diff

```diff
diff --git a/.claude/skills/night/SKILL.md b/.claude/skills/night/SKILL.md
index afdf65a7..5af3a7fe 100644
--- a/.claude/skills/night/SKILL.md
+++ b/.claude/skills/night/SKILL.md
@@ -14,7 +14,7 @@ lane cut from `main` → plan (Sonnet, skipped when `docs/plans/<id>.md` exists)
 
 Lanes never edit the shared docs (`README.md`, `docs/handbook/`, `docs/sync-state.md`, `docs/product/`, the phase document, `docs/stale-screenshots.md`, `docs/backlog.md`): each writes a docs note, the squash takes any shared-doc edit out of the item's commit, and a Sonnet docs writer updates the shared docs on `main` in its own commit (after every 3 landings while items run, or as soon as nothing is in flight, and at close).
 
-At most 2 Claude runs at a time, each with a hard budget cap. Lanes: up to `--lanes` (default 4, at most 6), fewer when free memory or load says so. A usage limit pauses only the Claude steps until the reset time; free and mechanical steps keep going.
+At most 2 Claude runs at a time, each with a hard budget cap. Lanes alternate which free provider they start with (OpenCode or OpenRouter); once this machine has made 900 OpenRouter requests since 00:00 UTC (its daily limit is 1,000), no new step gets an OpenRouter model, and `status` shows the count. Lanes: up to `--lanes` (default 4, at most 6), fewer when free memory or load says so. A usage limit pauses only the Claude steps until the reset time; free and mechanical steps keep going.
 
 ## Commands
 
diff --git a/docs/plans/overnight-v2.md b/docs/plans/overnight-v2.md
index cefcd65e..2e52b31d 100644
--- a/docs/plans/overnight-v2.md
+++ b/docs/plans/overnight-v2.md
@@ -149,7 +149,7 @@ Sessions stay short: each batch is 2–3 commits, started in a fresh session (`C
 - The push sends exactly the checked closing commit (`git push origin <close commit>:refs/heads/main`) and is refused when local `main` has moved past it; the closing commit is skipped (so nothing is pushed) when something the run did not stage is staged in the main checkout. A land whose re-check fails after its rebase is parked, never retried (a retry would land it unchecked). Every run gets `--add-dir` for the run's state folder and the lane's runner folder, because plans, findings and progress files live under the git dir, outside a lane's tree.
 - Overlap between items is checked on code files only (`backend/`, `frontend/`, `e2e/`): every plan lists the shared docs, so counting them would serialise every item. Shared-doc conflicts at landing park the item until package F's resolver exists.
 - A queue that runs out closes the run by itself (full run, UI walk, closing commit, housekeeping, report) but never pushes; `finish` then only pushes. A build whose agent has already committed is not stopped by `finish`: the runner is only checking that commit.
-- Not built yet: the per-provider request count that stops handing out OpenRouter models at 900 (section 11); the docs writer, conflict resolver, test-must-fail check, free review round and per-item product verdict (Batch 3). Until package G, the squash commit's `product:` field says "pending end-of-run walk".
+- The OpenRouter cap (section 11) was added 2026-11-13 after Batch 3: the script counts the assistant messages OpenCode stored for OpenRouter since 00:00 UTC in its local database (`~/.local/share/opencode/opencode.db`, read-only; on 2026-11-12 it shows 1,015, over the 1,000 limit), and from 900 on no new step gets an OpenRouter model; `status` and the report show the count. It counts this machine only, the owner's own OpenCode sessions included. When the database can't be read the cap is not applied and `status` says so. Not built in Batch 2: the docs writer, conflict resolver, test-must-fail check, free review round and per-item product verdict (Batch 3). Until package G, the squash commit's `product:` field says "pending end-of-run walk".
 - **D. `scripts/night.py` core:** state folders, the loop, `start`, `status`, `resume`, `stop`, the step wrappers for `lane.sh`, `free-agent-run.sh` and `claude -p` (check `claude --help` first: `--max-budget-usd`, `--permission-mode`, `--allowedTools`, `--output-format json`, `--agent`/`--agents` and `--resume` exist in 2.1.323), usage-limit pause, lane count from memory and load, and a fake-runner test mode (`NIGHT_FAKE=1`) with unit tests of the state machine (restart after a killed step, pause and resume, finish while a lane is mid-build). **First thing to verify before building on it:** a `claude -p` run started by the script obeys the project's hooks and settings and can use the Task/Agent tool for the reviewer.
 - **E. `finish`, the report and the `night` skill.** `finish` as specified above, the push gate, the report with the "Run these yourself" block, `/night status|finish|resume|stop` as a skill that calls the script.
 
@@ -182,6 +182,6 @@ A map-then-reduce pipeline, so the expensive model reads findings, not code.
 ## 11. Risks and what to watch
 
 - **`claude -p` runs may behave differently from interactive ones** (hooks, permission mode, agent tool). Package D verifies this first and stops the plan if it fails.
-- **Rate limits:** OpenRouter allows 20 requests per minute across the whole account and 1,000 per day with the owner's purchased credit; last night used about 750 turns. A 5-lane night would exceed the daily cap on OpenRouter alone, so the provider rotation in section 5 is required, and the script counts requests per provider and stops handing out OpenRouter models at 900.
+- **Rate limits:** OpenRouter allows 20 requests per minute across the whole account and 1,000 per day with the owner's purchased credit; last night used about 750 turns. A 5-lane night would exceed the daily cap on OpenRouter alone, so the provider rotation in section 5 is required, and the script counts requests per provider and stops handing out OpenRouter models at 900 (built 2026-11-13, see Batch 2). The 20-requests-per-minute limit is not counted: a model that hits it is skipped for 45 minutes like any provider error.
 - **A free review that is too chatty** costs the builder fix rounds. The quote filter, the one-round limit and the owner-visible count of "free findings fixed versus Opus findings" in the report let us tune or drop that round after the first nights.
 - **The unmeasured numbers** (agent memory per lane, Vitest with fewer workers, free-model requests per item) are assumptions until the test night; the plan treats them as such.
diff --git a/scripts/night.py b/scripts/night.py
index 871e633d..11e0840e 100755
--- a/scripts/night.py
+++ b/scripts/night.py
@@ -57,6 +57,7 @@ import re
 import shlex
 import shutil
 import signal
+import sqlite3
 import string
 import subprocess
 import sys
@@ -78,6 +79,7 @@ STEP_TRIES = 3                            # a step that dies without a result is
 BACKOFF_MIN = (10, 20, 40, 60)            # usage-limit pause when the reset time can't be read
 LIMIT_WAIT_S, LIMIT_WAITS = 1800, 2       # every free model at its limit and the tree clean: wait, then retry
 LAND_RETRY_S = 120
+OPENROUTER_DAY_CAP = 900                  # stop handing out OpenRouter models here; its daily limit is 1,000
 
 WORKER_TOOLS = ','.join(['Bash(git add *)', 'Bash(git commit *)', 'Bash(git rm *)', 'Bash(git mv *)',
                          'Bash(git restore *)', 'Bash(scripts/lane.sh run *)', 'Bash(graphify *)'])
@@ -174,6 +176,54 @@ def load5():
     return os.getloadavg()[1]
 
 
+def openrouter_requests_today(db=None):
+    """OpenRouter requests made from this machine since 00:00 UTC (when its daily free limit resets), counted as
+    the assistant messages OpenCode stored for that provider, owner's own sessions included: the limit is per
+    account. None when OpenCode's database can't be read (missing, locked, schema changed): the cap then can't
+    apply, and status says so."""
+    if FAKE:
+        v = os.environ.get('NIGHT_FAKE_OPENROUTER')
+        return int(v) if v else None
+    db = Path(db or os.environ.get('NIGHT_OPENCODE_DB') or Path.home() / '.local/share/opencode/opencode.db')
+    since_ms = int(now() // 86400 * 86400 * 1000)
+    try:
+        con = sqlite3.connect(f'file:{db}?mode=ro', uri=True, timeout=5)
+        try:
+            return con.execute("SELECT count(*) FROM session_message WHERE type = 'assistant' AND time_created >= ?"
+                               " AND json_extract(data, '$.model.providerID') = 'openrouter'",
+                               (since_ms,)).fetchone()[0]
+        finally:
+            con.close()
+    except sqlite3.Error:
+        return None
+
+
+def rank_models(models, ordinal, openrouter_used=None):
+    """The ranked free models, starting with one provider on even lanes and the other on odd ones, so one
+    provider's outage or rate limit doesn't stall every lane (overnight-v2 section 5). Past OPENROUTER_DAY_CAP
+    requests today, OpenRouter models are left out: the account's daily limit is 1,000 (section 11)."""
+    if openrouter_used is not None and openrouter_used >= OPENROUTER_DAY_CAP:
+        models = [m for m in models if not m.startswith('openrouter/')]
+    first = 'openrouter/' if ordinal % 2 else 'opencode/'
+    return [m for m in models if m.startswith(first)] + [m for m in models if not m.startswith(first)]
+
+
+def model_env(models):
+    """FREE_AGENT_MODEL for a list of models. An empty list becomes a lone newline, never '': the runner reads ''
+    as "use docs/plans/free-models.txt" (every model, OpenRouter's past the cap too), and a blank list as "no
+    model available" (exit 13, the item waits)."""
+    return '\n'.join(models) or '\n'
+
+
+def openrouter_line(used):
+    if used is None:
+        return "OpenRouter requests today: unknown (OpenCode's database can't be read), so its daily cap isn't applied."
+    if used >= OPENROUTER_DAY_CAP:
+        return f'OpenRouter: {used} requests today (UTC), past the cap of {OPENROUTER_DAY_CAP}: no new step gets an ' \
+               f'OpenRouter model until 00:00 UTC.'
+    return f'OpenRouter: {used} of {OPENROUTER_DAY_CAP} requests today (UTC).'
+
+
 def spawn(argv, cwd):
     """Start argv detached (own session, so one killpg stops it and everything it started; no terminal, no
     pipes). Returns its pid; reap() collects it when it exits."""
@@ -547,12 +597,10 @@ class RealEnv:
         return done, done + len(re.findall(r'^\s*- \[ \]', text, re.M))
 
     def free_models(self, ordinal):
-        """The ranked free models, starting with one provider on even lanes and the other on odd ones, so one
-        provider's outage or rate limit doesn't stall every lane (overnight-v2 section 5)."""
+        """The ranked free models for a lane (rank_models), one per line."""
         path = self.root / 'docs' / 'plans' / 'free-models.txt'
         models = [m for m in (re.sub(r'#.*', '', l).strip() for l in path.read_text().splitlines()) if m]
-        first = 'openrouter/' if ordinal % 2 else 'opencode/'
-        return '\n'.join([m for m in models if m.startswith(first)] + [m for m in models if not m.startswith(first)])
+        return model_env(rank_models(models, ordinal, openrouter_requests_today()))
 
     def claude_cmd(self, step):
         model, cap, mode, extra = CLAUDE[step]
@@ -1452,7 +1500,7 @@ class Night:
             out.unlink(missing_ok=True)
             return {'kind': 'free', 'cwd': d,
                     'cmd': ['scripts/free-agent-run.sh', it['id'], '--review', str(out), '--base', it['start']],
-                    'env': {'FREE_AGENT_LANE': it['lane'], 'FREE_AGENT_MODEL': '\n'.join(self.reviewer_models(it))}}
+                    'env': {'FREE_AGENT_LANE': it['lane'], 'FREE_AGENT_MODEL': model_env(self.reviewer_models(it))}}
         if step == 'prefix':
             it['fix_base'] = it['prefix_base'] = self.env.lane_head(d)
             return {'kind': 'free', 'cwd': d,
@@ -2070,7 +2118,8 @@ class Night:
         out += models or ['- No item went through the free agent.']
         peak = r.get('peak', {})
         out += ['', '## Machine', '', f'- Most lanes at once: {peak.get("max_lanes", 0)} (limit '
-                f'{r["settings"]["lanes"]}). Lowest free memory seen: {peak.get("min_avail_mb", "?")} MB.']
+                f'{r["settings"]["lanes"]}). Lowest free memory seen: {peak.get("min_avail_mb", "?")} MB.',
+                f'- {openrouter_line(openrouter_requests_today())}']
         decided = [f'- {it["id"]}: {d}' for it in landed for d in self.decisions(it['commit'])]
         out += ['', '## Decisions made without asking', ''] + (decided or ['- None recorded.'])
         if r.get('notes'):
@@ -2111,6 +2160,7 @@ class Night:
                  f' free now (lowest {peak.get("min_avail_mb", "?")} MB), load {load5():.1f}.')
         if self.paused(t):
             line += f' Claude steps paused until {hhmm(self.run["pause_until"])} (usage limit).'
+        line += ' ' + openrouter_line(openrouter_requests_today())
         if (self.dir / 'STOP').exists():
             line += ' Stopping: no new steps start.'
         line += f' Spend ${sum(spend.values()):.2f}' + (
diff --git a/scripts/night/test_night.py b/scripts/night/test_night.py
index 05925f06..c6159f15 100644
--- a/scripts/night/test_night.py
+++ b/scripts/night/test_night.py
@@ -11,11 +11,13 @@ import json
 import os
 import shutil
 import signal
+import sqlite3
 import subprocess
 import tempfile
 import time
 import unittest
 from pathlib import Path
+from unittest import mock
 
 os.environ['NIGHT_FAKE'] = '1'
 os.environ.setdefault('NIGHT_FAKE_MEM_MB', '64000')
@@ -823,6 +825,36 @@ class Parsing(unittest.TestCase):
         self.assertEqual(night.rule_candidates('Rule candidates: none\n'), [])
         self.assertEqual(night.product_verdict('**Product:** **SHIP WITH CHANGES**'), 'SHIP WITH CHANGES')
 
+    def test_openrouter_cap_leaves_its_models_out(self):
+        roster = ['opencode/a-free', 'openrouter/x/b:free', 'opencode/c-free', 'openrouter/y/d:free']
+        self.assertEqual(night.rank_models(roster, 1, 899),
+                         ['openrouter/x/b:free', 'openrouter/y/d:free', 'opencode/a-free', 'opencode/c-free'])
+        self.assertEqual(night.rank_models(roster, 0, None), ['opencode/a-free', 'opencode/c-free',
+                                                              'openrouter/x/b:free', 'openrouter/y/d:free'])
+        self.assertEqual(night.rank_models(roster, 1, 900), ['opencode/a-free', 'opencode/c-free'])
+        self.assertEqual(night.rank_models(roster[1::2], 0, 950), [])
+        self.assertEqual(night.model_env([]), '\n')              # never '' (the runner would use the whole file)
+
+    def test_openrouter_requests_counted_from_opencode_db(self):
+        with tempfile.TemporaryDirectory() as d:
+            db = Path(d) / 'opencode.db'
+            con = sqlite3.connect(db)
+            con.execute('CREATE TABLE session_message (id TEXT, type TEXT, time_created INTEGER, data TEXT)')
+            today = int(time.time() // 86400 * 86400 * 1000)
+            rows = [('assistant', today + 1000, 'openrouter'), ('assistant', today + 2000, 'openrouter'),
+                    ('assistant', today + 3000, 'opencode'), ('user', today + 4000, 'openrouter'),
+                    ('assistant', today - 1000, 'openrouter')]           # yesterday (UTC) doesn't count
+            con.executemany('INSERT INTO session_message VALUES (?, ?, ?, ?)',
+                            [(str(i), t, at, json.dumps({'model': {'providerID': p}}))
+                             for i, (t, at, p) in enumerate(rows)])
+            con.commit()
+            con.close()
+            with mock.patch.object(night, 'FAKE', False):
+                self.assertEqual(night.openrouter_requests_today(db), 2)
+                self.assertIsNone(night.openrouter_requests_today(Path(d) / 'missing.db'))
+        self.assertIn('unknown', night.openrouter_line(None))
+        self.assertIn('past the cap', night.openrouter_line(900))
+
     def test_claude_log_success_is_not_a_limit(self):
         with tempfile.NamedTemporaryFile('w', suffix='.jsonl', delete=False) as f:
             f.write(json.dumps({'type': 'rate_limit_event', 'rate_limit_info': {'status': 'allowed'}}) + '\n')

```

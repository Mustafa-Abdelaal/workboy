## Review: a daily cap of 900 OpenRouter requests in the overnight scheduler (overnight-v2 plan, section 11)

Code: CHANGES REQUESTED
Product: n/a — this is a workflow script change; nothing in the app changes for users.

**Summary:** the counting and the cap work, and reading OpenCode's database is safe. One Important finding: no test checks that the cap is actually applied where models are handed out, so undoing that one-line change still passes every test.

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|
| 1 | Important | TST-06 (a fix must be tested through the code that actually changed) | scripts/night.py:603, scripts/night/test_night.py:828-856 | The tests cover `rank_models`, `model_env` and the database count on their own. Nothing tests `RealEnv.free_models`, the only place a build, fix or review step gets its model list. The fake hook `NIGHT_FAKE_OPENROUTER` (night.py:185-187) was added for this but no test uses it. The fake environment's `free_models` returns a fixed list and never calls `rank_models`. | Line 603 is reverted to the old ranking without the cap, or the `openrouter_requests_today()` argument is dropped. All 77 tests still pass, and the overnight run goes past 1,000 requests again. | Add one test: write a `docs/plans/free-models.txt` with one `opencode/…-free` and one `openrouter/…:free` model under a temp root, set `NIGHT_FAKE_OPENROUTER=900`, and assert `night.RealEnv({'main_root': tmp, 'common': tmp}).free_models(1)` equals `'opencode/…-free'`. With the hook set to `899`, assert the OpenRouter model comes first. Also assert that a roster of only OpenRouter models gives `'\n'`. |
| 2 | Suggestion | — | scripts/night.py:190-193 | `json_extract` raises an error when a row's `data` is not valid JSON. The query only checks rows created today, but one bad row from OpenCode makes the whole count fail. The function then returns None and the cap is off for the rest of the UTC day. Status does say "unknown" when this happens. | OpenCode writes one truncated row (for example after a crash mid-write). The cap stops working until midnight UTC. | Add `AND json_valid(data)` before the `json_extract` term. |
| 3 | Suggestion | — | scripts/night.py:2122 | The morning report shows the count "since 00:00 UTC" at the moment the report is written. A night run spans midnight UTC, so the report gives the next day's count (usually small), not what the night used. The label is technically right but reads as the night's usage. | A night makes 950 requests before midnight UTC and 40 after. The report says "40 of 900", and the owner can't tell the cap nearly ran out. | Also record the highest count seen while the run was on, next to the existing peak memory and lanes figures, and show both. Or just state that the number is the current UTC day only. |
| 4 | Suggestion | — | scripts/night/test_night.py:843 | The test computes "today" from `time.time()`, and the function computes its own start of day from `now()`. If the test runs within about a second of midnight UTC, the two can disagree and the expected count of 2 fails. | A rare flaky failure. | Patch `night.now` to a fixed time in the test. |
| 5 | Suggestion | — | scripts/free-agent-run.sh:215 | When the list is empty because of the cap, the runner's exit-13 message (exit 13 means no model is available) says "every free model in the list failed recently". That is not why. night.py doesn't read the message, so behavior is fine, but the lane log misleads. | Someone reading the log after the cap was reached looks for failing models that don't exist. | Optional: when the model list is blank, print "no model handed out (the OpenRouter cap or an empty list)". |

## What I checked and found correct

**The UTC day boundary is right.**
- `now() // 86400 * 86400` is midnight UTC, because `now()` is `time.time()` and Unix time is UTC.
- `time_created` is stored in milliseconds. Real rows end around 1794571048219, which is 2026-11-13.
- The count is the real request count. A read-only query of the actual database for 2026-11-12 UTC gives exactly 1,015 OpenRouter assistant messages, the same as the number in the task. So the "on 2026-11-12 it shows 1,015" line in the plan is accurate.
- Messages with several tool parts are parallel tool calls inside one request, so counting one per message is correct.

**The empty list reaches exit 13 as intended.**
- night.py saves `'\n'` in the step's JSON file, and `cmd_step` (night.py:423) passes it on as the `FREE_AGENT_MODEL` environment variable.
- In free-agent-run.sh, `[ -n "${FREE_AGENT_MODEL:-}" ]` is true for a newline, so the runner does not fall back to `docs/plans/free-models.txt`.
- `mapfile <<<` reads two empty lines, the loop skips both, and the runner exits 13 at line 215. That happens before preflight and before `rm -f "$SESSION_FILE"`, so nothing is lost.

**Each step handles exit 13 sensibly.**
- **Build** (night.py:1796): the item waits up to two times, 30 minutes each, while the lane is clean and still at the start commit, and no new free item starts meanwhile. After that, a Sonnet worker takes it.
- **Fix** (`after_fix`): a Sonnet worker applies the findings.
- **Fix before the Opus review** (`after_prefix`): nothing changed, so it goes on to the Opus review.
- **Free review** (`after_freereview`): the review is recorded as not done, any findings from the test-must-fail check still go to the builder, and the Opus review follows.
- The free review is only scheduled when `reviewer_models` is not empty (night.py:1908). `reviewer_models` drops the `''` that `splitlines()` returns for `'\n'`, so a capped list correctly means "no free review".
- If the cap is crossed between scheduling and starting the free review, the step now exits 13. Before this change it would have fallen back to the whole file, including the builder's own model. The new behavior is better.

**Reading OpenCode's database cannot harm a running OpenCode.**
- The database is in WAL mode (write-ahead logging). In that mode a reader never blocks OpenCode's writes.
- The connection is `mode=ro` (read-only) and does not use `immutable`, which is right because the file changes while we read.
- `timeout=5` limits any wait.
- There is an index on `time_created`. The live query took 14 ms.
- The only side effect is that SQLite may create or update the `-shm` and `-wal` files next to the database. That is normal for any reader and does no harm.
- The cap check runs only when a step starts, on `status`, and when the report is written. It never starts OpenCode.

**Docs edits.**
- `.claude/skills/night/SKILL.md` is accurate.
- `docs/plans/overnight-v2.md` (the Batch 2 notes and section 11) is accurate. Two small points:
  - The new section 11 sentence says a model that hits the 20-requests-per-minute limit "is skipped for 45 minutes". That only happens when the agent's run ends on that error without a commit, because OpenCode often retries by itself. Close enough.
  - The older clause "Until package G, the squash commit's `product:` field says 'pending end-of-run walk'" is now history, since package G has shipped. This diff didn't write it.

**A known gap, documented as intended.** The cap stops new steps only. Up to 4 lanes can all see a count of 899 and each start a step on an OpenRouter model. When OpenRouter then refuses requests past 1,000, those runs report provider errors, the model is marked bad and the run moves to the next model. The 100 requests of headroom are a design choice, and the docs describe it correctly.

Checklist coverage: the test rules (TST) were walked. This diff touches no backend, frontend, contract or accessibility code, so those parts of the checklist don't apply. Violations: TST-06 (finding 1).

Not reviewed / uncertain: I did not re-run the test suite; the author's result of 77 passing tests is the record. I did not check how OpenCode stores a request that OpenRouter rejected (a 429 "too many requests"). The exact match for 2026-11-12 suggests those rows either don't exist or are counted the same way OpenRouter counts them.

Rule candidates:
- Suggestion: a test-only switch added to production code (here a fake environment variable) that no test uses, which leaves the code it was meant to test untested. Example: scripts/night.py:185-187.

Files:
- /home/mustafa/Projects/api-workspace/scripts/night.py
- /home/mustafa/Projects/api-workspace/scripts/night/test_night.py
- /home/mustafa/Projects/api-workspace/scripts/free-agent-run.sh
- /home/mustafa/Projects/api-workspace/docs/plans/overnight-v2.md
- /home/mustafa/Projects/api-workspace/.claude/skills/night/SKILL.md
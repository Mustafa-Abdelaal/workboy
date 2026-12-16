## Review: OpenRouter daily cap in `scripts/night.py`

Verdict: APPROVE

I found no Critical or Important problems. I read the code and ran nothing. `scripts/verify.sh` is n/a for this change, and Part 2 (product fit) is n/a because it is a workflow script change.

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|
| 1 | Suggestion | tests | `scripts/night/test_night.py:828-856` | The new tests cover `rank_models`, `model_env`, `openrouter_requests_today` and `openrouter_line` in isolation. Nothing covers the wiring: `RealEnv.free_models` passing the count into `rank_models`, the status line, or the report line. | Someone drops `openrouter_requests_today()` from `RealEnv.free_models` (so it passes `None`) and all 77 tests still pass. The cap silently stops working. | Add one test that patches `night.openrouter_requests_today` to return 900 and checks that `RealEnv.free_models(1)` has no `openrouter/` line. |
| 2 | Suggestion | correctness | `scripts/night.py:187-200` | The count is the number of assistant messages. OpenRouter also counts requests that failed with 429 or a provider error, and any retried calls. | The account limit is hit before this count reaches 900. The 100-request margin (900 against 1,000) is the only protection. The 2026-11-12 figure of 1,015 against 1,000 is within that margin. | Keep 900, but say in the docstring that the count is a lower bound. |
| 3 | Suggestion | docs | `docs/plans/overnight-v2.md:152` | "Not built in Batch 2: the docs writer, conflict resolver … (Batch 3)" sits next to a line saying the cap was "added after Batch 3". Batch 3 is already built (see the Batch 3 paragraph just below). | A reader can't tell whether the docs writer exists. | Drop the "Not built" sentence, or say those items were built in Batch 3. |

### What I checked

**UTC-day boundary.** `now() // 86400 * 86400 * 1000` is the start of the UTC day in milliseconds, because epoch days are UTC. That matches OpenRouter's 00:00 UTC reset. The test puts one row 1 second before the boundary and asserts it is excluded.

**Empty-list path.** I traced this end to end.
- `model_env([])` returns `'\n'`.
- In `free-agent-run.sh:202`, `${FREE_AGENT_MODEL:-}` is non-empty, so the `docs/plans/free-models.txt` fallback is skipped.
- `mapfile` yields blank lines, `[ -n "$m" ] || continue` skips them, and `CANDIDATES` ends up empty. The script exits 13 at line 215, so the cap cannot be bypassed this way.

**Exit 13 in `night.py`.**
- A build gets exit 13 with a clean tree. It waits 30 minutes, twice, then goes to a Sonnet pickup (`after_build`, about line 1796).
- `reviewer_models` strips the blank line from `'\n'` with `if m`, so it returns `[]`. Line 1908 then skips the free review.
- If the count crosses 900 between that check and the `freereview` spec, the runner exits 13 and `after_freereview` records `free_reviewed=False`. It carries on to the Opus review, and the mustfail findings still reach the builder because of `(rc == 0 or p != free)`. This is handled correctly.
- Before this change, an empty reviewer list became `''`, which the runner read as the whole `free-models.txt`. That would have let the reviewer be the builder's own model. The change fixes that.

**Fix rounds.** The `prefix` step now uses the capped list. If the builder's model is an OpenRouter one and the cap has been reached, the fix round continues the builder's session on another model. That looks acceptable because the session is stored by id, not tied to a model. It is a behavior change worth knowing about.

**Reading OpenCode's DB.**
- It opens with `mode=ro` and `timeout=5`, runs a single `SELECT count(*)`, and closes in `finally`.
- In WAL mode a reader doesn't block OpenCode's writer, and it holds a read transaction only for the length of one query.
- Every failure mode I could think of (missing file, locked, changed schema, malformed JSON, no `json_extract`) raises `sqlite3.Error`, which maps to `None` ("cap not applied", and status says so).
- It never writes, and it is called only at step spec build, status and report.

**Docs accuracy.**
- The `SKILL.md` line (900, 00:00 UTC, 1,000 limit, `status` shows the count) matches the code.
- The §11 line about the 20-requests-per-minute limit matches `is_bad`'s 45-minute skip in the runner.
- The §11 and Batch 2 text correctly says the count covers this machine, owner sessions included.

**Text budget.** The status line grows by one sentence. That is CLI output, not UI, so it doesn't count as a finding.

Checklist coverage: scripts/workflow area, tests, docs (Rule 11) — violations: none beyond the Suggestions above.
Not reviewed / uncertain: the unit of `time_created` (ms) and the `type` / `providerID` fields in OpenCode's schema. I took these from the author's live result (250) and could not see the DB here. The `free-agent-run.sh:561` exit-13 path and the step retry wrapper are unread. The `RealEnv` vs `FakeEnv` split means `RealEnv` is only exercised live.
Rule candidates:
- Suggestion: a new cap or limit is unit-tested only as pure functions, with no test that the production call site passes the real input into them — e.g. `scripts/night.py:603` (`RealEnv.free_models`).
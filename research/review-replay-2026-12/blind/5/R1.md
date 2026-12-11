> **Summary:** The cap logic is sound: the UTC day boundary is right, the empty-list path reaches the runner as a blank list (exit 13), and the tests would fail without the change. One Important finding: the morning report reads the count after midnight UTC, so a night that crosses midnight shows the new day's count. Verdict is CHANGES REQUESTED for that one item.

## What I checked

- **UTC boundary.** `openrouter_requests_today()` in `scripts/night.py` (~line 183) computes `now() // 86400 * 86400 * 1000`. `now()` is `time.time()`, so this is the start of the current UTC day in epoch milliseconds. That is right. The live result of 250 (non-zero) also suggests `time_created` is in milliseconds, since seconds would have matched nothing. I did not open the database myself, so the JSON path `$.model.providerID` is confirmed only by that live call.
- **Empty list through the runner.** `model_env([])` returns `'\n'`. In `scripts/free-agent-run.sh` (~lines 196–215), `[ -n "${FREE_AGENT_MODEL:-}" ]` is true for `'\n'`, so the script never reads `free-models.txt`. `mapfile` gives one empty entry, the `[ -n "$m" ] || continue` skips it, and `CANDIDATES` is empty, so it exits 13. The cap cannot be bypassed this way.
- **Exit 13 in `night.py`.** The build path (~line 1796) waits 30 minutes, twice, and then falls through to Sonnet pickup. The free review path (`after_freereview`, ~line 1913) treats 13 as "no free review" and goes on to the Opus review. Neither path is broken by this change.
- **Reviewer list.** `reviewer_models()` runs `splitlines()` on `'\n'`, which yields `['']`, and the `if m` filter removes it. Correct.
- **Provider split.** `docs/plans/free-models.txt` lists 5 OpenCode and 2 OpenRouter models, so hitting the cap leaves OpenCode models available. Exit 13 from the cap alone is rare.
- **DB access.** Read-only URI, 5-second busy timeout, and a `sqlite3.Error` fallback to `None`. A read-only reader does not block OpenCode's writes. Reads happen per step launch, not per tick, so the coordinator's exposure is small.
- **Tests.** The `rank_models` 900 case and the `model_env([])` case would fail without the change. The DB test uses real rows on both sides of the day boundary and a non-OpenRouter row, so it checks the counting logic.
- **Docs.** `SKILL.md` and the section 11 change are accurate. The Batch 2 bullet has a wording problem (see finding 3).

## Findings

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|
| 1 | Important | none (see candidates) | `scripts/night.py` report "## Machine" (~line 2121) and `status` line (~line 2163) | The OpenRouter count is read when the report or status is written, not when the requests were made. | The night runs 22:00–06:00 local time. For a UTC+2 owner that is 20:00–04:00 UTC, so the report is usually written after 00:00 UTC. The report then says "OpenRouter: 3 of 900 requests today" when the night used 900 before midnight. The owner cannot see that the cap was hit. | Record the count in the run state as steps launch (the same way `peak` is kept), and have the report print that recorded value with "during this run". Keep `status` reading live. |
| 2 | Suggestion | none | `scripts/night.py` `after_build`, rc 13 branch (~line 1796) | When the cap leaves only exhausted OpenCode models too, the item waits 30 minutes, twice, then falls to Sonnet pickup. The cap resets at 00:00 UTC, which may be hours away. | A night that hits the cap late spends Claude tokens on items that could have waited. This is pre-existing, but the cap makes it reachable. | Let the wait run until 00:00 UTC when the cap is the cause, or keep the item queued until then. |
| 3 | Suggestion | none | `docs/plans/overnight-v2.md` Batch 2 bullet (~line 152) | The bullet says the cap was "added 2026-11-13 after Batch 3", but it sits under Batch 2, and it says the database "shows 1,015" on 2026-11-12. The brief gives 1,015 as the free agents' total that day, not as a database reading. | A reader cannot tell whether the cap belongs to Batch 2 or 3. The 1,015 figure may be read as something the database showed. | Reword to: "built 2026-11-13, in Batch 2; the free agents made 1,015 OpenRouter requests on 2026-11-12, which is over the 1,000 limit." |
| 4 | Suggestion | none | `scripts/night/test_night.py` (new cap tests) | No test covers the wiring: `RealEnv.free_models` turning an empty ranking into `'\n'` in the env, or `openrouter_line` for a normal count. The `model_env` test checks the helper, not the call site. | If a later edit put `''` back in `free_models`, all tests would still pass. | Add a test that calls `RealEnv.free_models` (or the step builder) with the cap hit and checks that `FREE_AGENT_MODEL` is `'\n'`. |
| 5 | Suggestion | none | `scripts/night.py` `openrouter_requests_today()` (~line 192) | Undercount risk: if a rate-limited request fails before OpenCode stores an assistant message with `providerID`, it is not counted, but OpenRouter may still count it. | The cap could be too lenient on a bad night. I cannot check OpenCode's error storage from here. | State this limit in the docs, or check how OpenCode stores errored requests. |

## Checklist coverage

Workflow change under `scripts/`, so the product-side and backend/frontend blocks do not apply. I walked the rule-checking and test-quality points that apply to Python scripts and the shell runner. Violations: none that map to an existing ID.

Product: n/a — this changes only the scheduler's internal cap and the owner-facing morning report, with no product-level decision.

## Not reviewed / uncertain

- I did not open `opencode.db`, so the table and JSON schema is confirmed only by the live count of 250.
- Whether OpenCode stores failed or rate-limited requests as assistant messages with `providerID` (finding 5).
- Whether OpenRouter counts failed requests against the 1,000 limit.
- I did not run the tests (per the brief); the author's 77 passing tests are taken as the record.

Verdict: CHANGES REQUESTED (finding 1 is Important).

Rule candidates:
- Important: a status or report figure that reads live state after the period it describes (here, a UTC day that rolls over mid-run) shows the wrong number. Example: `scripts/night.py` report "## Machine" (~line 2121).
- Suggestion: a helper test that passes without the call site being wired (here, `model_env([])` tested alone, not the `free_models` path). Example: `scripts/night/test_night.py` cap test.
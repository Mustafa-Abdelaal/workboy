## Review: OpenRouter daily cap in the overnight scheduler (night.py, test_night.py, overnight-v2.md, night SKILL.md)

Verdict: CHANGES REQUESTED

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|
| 1 | Important | — (no rule) | scripts/night.py:179-197 (with opencode.json:7) | The count misses OpenCode's own background calls to OpenRouter, and those calls go on after the cap. `opencode.json` sets `"small_model": "openrouter/nvidia/nemotron-3.5-super-vl:free"`. OpenCode uses `small_model` for side tasks such as session and message titles. Those results are saved on the session, not as `session_message` rows of type `assistant`, so `openrouter_requests_today()` never sees them. They also happen on runs whose main model is `opencode/…`, so leaving `openrouter/` out of `FREE_AGENT_MODEL` does not stop them. The docstring ("OpenRouter requests made from this machine") and the docs ("from 900 on no new step gets an OpenRouter model") promise more than the code does. | A busy night runs dozens of free build, review and fix sessions. Each one makes at least one title request to OpenRouter that is not counted. The real total can pass 1,000 while the counter still shows less than 900, which is the 2026-11-12 overrun the cap exists to prevent. After the cap, every new free step still sends requests to OpenRouter. | Move OpenRouter traffic out of `small_model` for night runs: point `small_model` at an `opencode/` free model, or have `free-agent-run.sh` pass a non-OpenRouter small model for the run, e.g. through `OPENCODE_CONFIG_CONTENT`. Otherwise keep a known headroom for it and say in section 11 and the Batch 2 note that title calls are not counted. |
| 2 | Suggestion | — | scripts/night/test_night.py:828-856 | No test runs the two lines that wire the cap in. These are `RealEnv.free_models` → `model_env(rank_models(..., openrouter_requests_today()))` (night.py:603) and the free review's `model_env(self.reviewer_models(it))` (night.py:1503). `FakeEnv.free_models` replaces the first, and the fake env never returns an empty reviewer list. | If either line went back to `'\n'.join(...)`, all 77 tests would still pass. The free review would then get `''`, and the runner would fall back to the whole `free-models.txt`, OpenRouter and the builder's own model included. | Add one test that calls `RealEnv.free_models` on a temporary roster with `NIGHT_FAKE_OPENROUTER=950`. Add one `spec('freereview')` test whose reviewer list is empty and that asserts `FREE_AGENT_MODEL == '\n'`. |
| 3 | Suggestion | — | scripts/free-agent-run.sh:215 | When the cap empties the list, the runner exits 13 with "every free model in the list failed recently ($BAD_FILE)". That is the wrong reason, and the item's event log and the report repeat it. | The owner reads that models failed when the real cause was the OpenRouter cap and a roster with no usable `opencode/` model. | When `ALL_MODELS` has no non-blank entry, print a separate LIMIT message, e.g. "no model handed out". |

Checked and correct:
- UTC day start: `now() // 86400 * 86400 * 1000` is 00:00 UTC in milliseconds.
- Empty list: `model_env([])` gives `'\n'`. It reaches the runner untouched through `dict(os.environ, **spec['env'])` (night.py:423). The runner's `-n` test passes, `mapfile` gives blank entries, these are skipped, and the runner exits 13.
- `after_build` exit 13 (night.py:1796): it waits up to 2 times. After that the `else` branch hands the item to the Sonnet pickup.
- `after_freereview`: exit 13 sets `free_reviewed=False` and goes on to the Opus review without parking.
- Exit 13 from the prefix and fix steps: the existing paths handle it.
- This change also fixes an older bug: an empty reviewer list used to become `''`, so the reviewer could run on the whole roster, the builder's own model included.
- DB reads happen only when a step starts and on the `status`/`report` CLI calls, not on every tick. A read-only WAL reader neither blocks nor writes OpenCode's data.
- The "2026-11-13" doc dates match the HEAD commit dates.

Checklist coverage: swept by the rule sweeper (see its blocks) — violations: none kept
Sweep findings dropped: #1 UI-13 dropped: UI-13 covers the product UI, and this is the terminal status line of a workflow script, which already puts several sentences on one line. #2 DOC-02 dropped: in "(…opencode.db, read-only; on 2026-11-12 it shows 1,015…)", "it" refers to the database, not the script's today-only count, so the sentence is accurate as written.
Not reviewed / uncertain:
- I could not query the live OpenCode DB or run a scratch SQLite check (permission denied). How many uncounted `small_model` calls a night makes, and whether the 1,015 figure for 2026-11-12 came from the DB or from OpenRouter's dashboard, are unverified.
- Finding 1 depends on OpenCode's documented use of `small_model` for titles, not on its source code.
- Running steps can still push the count past 900; the plan accepts that, so it is not flagged.

Rule candidates:
- Important: a quota or rate cap that counts only one channel of use (main-model messages) while the same provider is also reached through config (small_model, title or summary calls), so the cap does not hold — e.g. scripts/night.py:179 vs opencode.json:7
- Suggestion: a behaviour wired through a production-only method that the test fake overrides, so no test fails when the wiring is reverted — e.g. scripts/night.py:603 / scripts/night.py:743

---
Tiered review: small path · 4 files, 100 lines · scout haiku $0.03 · sweep haiku $0.02 · logic opus $0.61 · total $0.66 · /tmp/claude-1000/s/232923934500/scratchpad/run-5

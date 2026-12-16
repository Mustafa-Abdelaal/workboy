> **Verdict: CHANGES REQUESTED.** The docs-note fix and the salvage command mostly do what the brief asks, but one path can push unverified code to production, and the reply parser silently loses notes in a common format. I found one Critical and three Important issues. I did not run the tests, because the brief said to review by reading only.

## What I checked

- **Docs note (fix B1):** the worker note path, the copy into the runner's path, the "Docs note" reply extraction, and the rule that a fixer whose only change is the note counts as done.
- **Salvage (B2):** the refusal reasons, the step each item is re-queued at, the reopen of a closed run, the second close, and the push.
- **Tests:** `scripts/night/test_night.py` (new classes `ClaudeDocsNote` and `Salvage`).

## Findings

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|
| 1 | Critical | Restart command must handle every run phase | `scripts/night.py:2685`, `2710-2715`; close state kept at `1034-1052`; `full` recorded as done at `1267` | `salvage` only reopens a run whose phase is `closed`. A run in phase `closing` (its close sequence is running) keeps its old `close` record, so its `full` and `walk` steps count as done. | The owner stops a run during its close, or the loop crashes there. A parked item is salvaged, and the run is not reopened. When the salvaged item lands, the close goes on to the closing commit and the push (which deploys production) with no full check and no walk of that item. | Treat `closing` like `closed`: reset the close record the way `reopen_run` does. Or refuse the salvage with a message that says to finish the run first. Add a test that salvages during `closing`. |
| 2 | Important | Parser tests must cover every documented input format | `scripts/night.py:320-331` (the `break` at `325-326`); test at `test_night.py:883-892` | A blank line right after the heading is a problem. The first blank line sets `body = ['']`, and the next prose line then breaks the loop. The note becomes `''`, so it is treated as "no note". | A worker follows `worker.md` and writes `## Docs note`, a blank line, then `The badge shows on the Endpoints tab.` The note is dropped without any event. The docs writer gets "none written", and salvage's recovery (`recover_docs_note`) misses it too. | Skip blank lines before the note starts (only count blank lines after the first text). Add the case `'## Docs note\n\nText.\n\nDONE: a'` → `'Text.'`. |
| 3 | Important | A per-attempt flag must be cleared on every exit path | `scripts/night.py:1952-1953` sets `note_updated`; the limit branch returns at `1959-1968` before `after_worker`; the only pop is at `2112`; used at `2116-2117` | When a worker hits a usage limit after it wrote its note, `note_updated` stays `True`. On the retry, a fixer that says `DONE` with no commit and no note change passes `note_only`, so the "one clean commit" guard is skipped. | A fixer runs, writes a note, and hits the limit. On the retry it claims `DONE` and commits nothing. The round is accepted and goes on to the re-review, which covers an empty range. | Clear the flag at the start of `on_result` (next to the `stopping` pop at `1945`). Add a test: limit after a note write, then `DONE` with no commit, must park. |
| 4 | Important | Walk record must list only items actually walked | `scripts/night.py:1077-1080` (skipped walk), `1398` (`walked_before` is every landed UI item) | When the first close's walk is skipped because of a usage limit, the item still goes into `walked_before`. The reopened close then never walks it either. | An item that changes the UI lands during a limit pause. Its walk is skipped. A later salvage closes the run, and that item is never walked. | Record the ids only when the walk step actually launches. Add a test: skipped walk, then salvage, then the item is walked. |
| 5 | Suggestion | Refuse by lane state, not only by reason text | `scripts/night.py:1321-1345` | The mid-rebase refusal depends on regexes over the park reason. `RealEnv.rebasing` already exists (used at `1692`). | A future park reason that does not match leaves a half-rebased lane to be re-queued. | Add `if self.env.rebasing(d): refuse` in `salvage_refusal`. |
| 6 | Suggestion | Extraction must not accept sentences that describe a write | `scripts/night.py:317-318` | The exclusion list covers `written`, `saved`, `could not` and `denied`. A line such as `Docs note: I wrote it into the file` is accepted. | `collect_docs_note` (`1783-1787`) overwrites the good runner note with that sentence. | Also exclude inline text starting with `I (wrote|saved|updated)`. |
| 7 | Suggestion | Salvage must not drop the record of an earlier stash, and messages must follow the work | `scripts/night.py:2706` (stash overwritten), `2695` (prints "back to …" before `preflight` at `2699` can exit) | If restoring the earlier stash failed, `run.json` loses its only pointer to it. The "salvage X: back to …" lines print even when `preflight` then refuses the run. | The owner reads "back to pickup" for an item that was not re-queued. | Keep the old stash entry in a list. Print the lines after `preflight` and the stash step. |
| 8 | Suggestion | Least write access | `scripts/night.py:1555-1557` | `--add-dir` gives each worker the whole shared `.docs-notes` folder, not only its own note. | A worker could overwrite another item's note. Low risk. | Accept, or pass a per-item file path if the CLI allows it. |

## Notes on the tests

- Nothing covers a heading followed by a blank line (finding 2), a limit pause after a note write (finding 3), or a salvage during `closing` (finding 1).
- The closed-run salvage tests use `fake` runs, so the real `preflight` and owner-stash path (`stash_owner_work`) is never exercised. I could only check that path by reading it.
- The refusal test (`test_items_that_cannot_be_salvaged…`) checks each reason's text, which is good. It would not catch a new reason that falls outside the regexes.

## Not reviewed or uncertain

- I did not run any tests, following the brief.
- I did not read `CLAUDE.md` §1–§2 or all of `docs/rules/review-checklist.md`. A grep found only DOC-01 as relevant, and the README and skill docs match the code, except that the salvage text claims a run in `closing` "continues". That claim is false until finding 1 is fixed.
- `.git/free-agent` was not available to me, so I did not check the free-agent note path against real runs.
- The `night.py` file is 2,768 lines. I read every salvage, close, worker-note and extraction path, and only skimmed the unchanged parts.

Rule candidates:
- Important: a flag set in an event handler must be cleared on every exit, including early returns such as a usage-limit pause. — `scripts/night.py:1952`, `2112`
- Important: a command that reopens or restarts a run must handle every phase value (`running`, `closing`, `closed`), not only the terminal one. — `scripts/night.py:2685`
- Important: a parser's tests must cover each format the prompt asks for, including a blank line after a heading. — `scripts/night/test_night.py:883`
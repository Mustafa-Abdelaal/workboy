## Narrow re-review (round 2): the fixes to the docs-note handling and `night.py salvage`

**Verdict: CHANGES REQUESTED.** All nine earlier findings are fixed. Two new Important problems come from the fix's own lines: one in the `--no-push` change, one in the change that reopens a run stopped during its close. I read the unstaged diff only (`scripts/night.py`, `scripts/night/test_night.py`, `.claude/skills/night/SKILL.md`; no new files). I probed the new parsing with a few sample replies and did not re-run the test suite.

### The nine earlier findings

| # | Finding | Status | Note |
|---|---------|--------|------|
| 1 | `--no-push` ignored when a stopped run already had a `finish` request (the `FINISH` file) | Fixed | `FINISH` is now written when the run is reopened, when an earlier `FINISH` exists, or when `--no-push` is given. `no_push` is the earlier value OR the flag. Tested. |
| 2 | A run stopped during its close skipped the full check run and pushed | Fixed | A run in phase `closing`, or holding a `close` record, is now reopened, so the full run happens again. Tested: `full` runs twice and the closing commit is made twice. A new problem on these lines is row A below. |
| 3 | A reply line like "Docs note: unchanged" overwrote a real note | Fixed | A note read from the reply replaces an existing note only if `substantive_note()` passes. Both tests (the kept free-agent note, and the fixer that is no longer "done") would fail without the fix. |
| 4 | The parser dropped notes after a blank line, and the bare `Docs note` heading the prompt asks for | Fixed | A blank line only counts once the note has content, and a bare heading (optionally with `(for …)`) is accepted. Tested. |
| 5 | Notes from the earlier close repeated in the new report | Fixed | `notes` and `docs_failures` move into `earlier_closes`. |
| 6 | Retry counters of later steps carried over a salvage | Fixed | The tries of every step from the worker on are cleared. |
| 7 | Items whose earlier walk was skipped were marked as walked | Fixed | Only items from a walk that actually ran are added, and the list builds up across salvages. |
| 8 | Commit title and report file name counted salvages differently | Fixed | Both now count earlier closes, and the title says "N landed in this close, M in all". |
| 9 | A usage-limit reply left `note_updated` set for the retry | Fixed | It is cleared in the limit branch. |

### Your three choices, judged
- **A plain salvage never turns an earlier `finish --no-push` into a push.** Correct; it is the safe default.
- **`sudo` and "run yourself" lines stay owed across a reopen.** Correct; they are still owed.
- **A reply note replaces an existing note only if it has several lines or 40+ characters, and doesn't start with unchanged/kept/updated.** Acceptable. Its edges are Suggestions S2 and S3 below.

### New findings on the fix's lines

| # | Severity | File:line | Problem | Failure scenario | Fix |
|---|----------|-----------|---------|------------------|-----|
| A | Important | `scripts/night.py:1414-1420`, with the reopen condition at `:2709` | Reopening a run stopped during its close now drops `rules_changed` and `rules_dirty_before`, and adds the candidates to `rules_seen`. If the stop came after the rule-feedback step but before the rule-commit step, the rule-file edits are left uncommitted in the main checkout. `scripts/lane.sh:120` refuses to land onto a main checkout with uncommitted tracked edits ("nothing landed"). | The stop happens while the Opus review of the rule edits runs (several minutes), then the owner salvages. Every salvaged item fails to land twice and is parked with "land failed". The rule edits are left uncommitted, and those candidates are marked handled, so no later close picks them up. | When reopening an unfinished close that has a non-empty `rules_changed` and no `rules` outcome yet: either restore those files (`self.drop_rules(r['rules_changed'], 'the close was cut short by a salvage')`, which keeps the diff as a proposal), or leave those candidates out of `rules_seen`. Add a test. |
| B | Important | `scripts/night.py:2737` (`finishing = reopen or bool(old) or args.no_push`) | `--no-push` alone now writes a `FINISH` file into a run that was only stopped mid-night. `finishing()` is then true, and `wind_down` parks every queued item as "not started: the run was finishing". This is not needed: a run that closes without `FINISH` never pushes anyway. The README tells the owner to "use `--no-push` unless you want the deploy", so the recommended command triggers it. | The owner stops a run with 10 items still queued, then runs `salvage X --no-push` as the README advises. X goes through, all 10 queued items are parked, and the night ends early. | Drop `args.no_push` from the condition: `finishing = reopen or bool(old)`. Keep the `no_push` merge for when `FINISH` is written. Update the night skill's sentence "`--no-push`, an earlier `finish` or either of those cases makes the run finish by itself". |

### Suggestions (not blocking)
- **S1.** `reopen_run` drops `run['close']` even when its `running` step may still be alive, for example after a loop crash rather than a `stop`. A detached `verify.sh --full` then overlaps the new close's full run. You could refuse the salvage while `close.running` is alive.
- **S2.** A body under a heading isn't checked by the "written / saved / denied" filter. "## Docs note" followed by "Written to `/x/.docs-notes/A.docs-note.md` (unchanged)." has 40+ characters, so it would replace a pre-filled note the worker left alone.
- **S3.** `substantive_note` rejects a short `none — <reason>`. A Sonnet worker that decides the free agent's note is wrong and the change is invisible cannot replace it from its reply. It can still write the file.

### Checklist coverage
Test quality (`TST`) and docs sync (`DOC`). Violations: a missing test for row A, and the night skill wording for row B.

### Not reviewed / uncertain
Row A is confirmed by reading only: `after_rules` leaves the edits uncommitted for `rulesapply`, and `lane.sh` line 120 refuses a dirty main checkout. I did not reproduce it in the fake environment. Row B follows from `wind_down` parking queued items whenever `FINISH` exists (`night.py:1008-1010`).

### Rule candidates
- Important: a reset or reopen of run state that throws away the record of uncommitted edits a step left in the shared checkout, so later steps run into that dirty tree. Example: `scripts/night.py:1414-1420`.

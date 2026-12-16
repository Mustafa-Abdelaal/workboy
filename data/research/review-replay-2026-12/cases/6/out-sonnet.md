> Code review: **CHANGES REQUESTED**, with two Important findings. I read the code only and ran nothing. Both findings come from tracing the code against the diff, and I didn't run `extract_docs_note` on the failing input. The rest of the state handling looks right, and the Product part is n/a.

## Review: overnight run, Claude-worker docs note (B1) and `night.py salvage` (B2)

Code: CHANGES REQUESTED
Product: n/a — workflow tooling for the overnight script; nothing a user sees in the app changed

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|
| 1 | Important | Tests prove behaviour / robustness | `scripts/night.py:320-327` (`extract_docs_note`) | A blank line right after the `Docs note` heading makes the body `['']`. `body` is then truthy and `gap` is True, so the next non-list line hits the "paragraph that is no list" break. The note comes out empty and the function returns `None`. Only a bullet list directly after the heading works. All the new tests use bullets or inline `Docs note: …`. | A Sonnet worker replies `## Docs note\n\nThe badge shows on the Endpoints tab.\n\nDONE: abc`. This prose-after-blank shape is the most natural one. `collect_docs_note` saves nothing, and the docs writer gets "none written". The item no longer parks, but the note this fix exists to deliver is silently lost. `recover_docs_note` has the same blind spot when salvaging the 7 parked items. | Ignore leading blank lines before the first body line, so `gap` only counts after the body has real text. Add tests for heading, blank line, prose paragraph, and for a two-paragraph note. |
| 2 | Important | Correctness: state transitions | `scripts/night.py:2685`, `1388-1410` | `closed` is only `phase == 'closed'`. A run that was stopped or crashed while `phase == 'closing'` is treated as "just stopped". `apply_salvage` re-queues the items, but `run['close']` is kept, with `done` holding `full`, `walk` and maybe `closecommit` or `push`, plus a stale `run['full']`. | Owner runs `stop` during the close, after the full run went green. Salvaged items then land. The close resumes, skips `full` and `closecommit` because they are in `done`, and either never re-checks main after the new landings or pushes only the old closing commit. The skipped full run is a guard the owner expects before `finish`'s push. | Treat `phase in ('closing', 'closed')` as a reopen. `reopen_run` already clears `close`, `full` and the rest. Alternatively, refuse with "let the close finish, then salvage". Add a test. |
| 3 | Suggestion | Correctness | `scripts/night.py:2116-2122`, `collect_docs_note` 1773-1790 | `note_updated` is also set when the note was only extracted from the reply. Every worker is told to end with a `Docs note` section, so a fixer that changed nothing and wrote `DONE` now counts as a finished fix round instead of parking. | A fixer ignores the findings but includes a note. It goes to the Opus narrow re-review, which repeats the findings. That costs a round and about $3, then the item parks with "findings still open". No bad code lands, since the re-review catches it. | Count the note-only exemption only when the note file's mtime changed (the worker wrote the file). Or require that the findings mention the note. |
| 4 | Suggestion | Correctness | `scripts/night.py:1776-1790` | When the file is unchanged, any extractable reply text overwrites the runner note, even when a free agent already left a fuller one. The skip filter only knows "written / saved / could not / denied". | Reply ends `**Docs note:** unchanged, the free agent's covers it`. That sentence replaces the free agent's detailed note. | Skip extraction when the runner note is already non-empty and the file's mtime shows no write. Or add `unchanged|kept|same` to the skip words. |
| 5 | Suggestion | Correctness (stash) | `scripts/night.py:2692-2713` | The owner's stash is taken before `apply_salvage` and `save()`. If `apply_salvage` or `reopen_run` raises, the owner's work is stashed, `run.json` was never saved, and nothing restores it. | An unexpected `KeyError` in `apply_salvage` leaves a `night keep … salvage` stash with no run to pop it. | Plan and apply the salvage first, then stash and save. Or wrap the call so a failure pops the stash. |
| 6 | Suggestion | Correctness | `scripts/night.py:1398` | `walked_before` lists every landed UI item, including ones the earlier close never walked (walk skipped because Claude was paused, or the full run was red). Salvage then never walks them. | Earlier close printed "walk: not run (usage limit)". A salvage close walks only the new item. | Take only the items the earlier close really walked, for example when `run['walk']` doesn't start with `not run`. |
| 7 | Suggestion | Correctness | `scripts/night.py:1362` and `close_message` | `salvages` is also appended when the run wasn't closed. The first normal close of a merely stopped run is then titled "after salvage 1". | Salvage while the run is only stopped, then `finish`. The closing commit message says "after salvage 1" although it is the first close. | Append to `salvages` only for a reopened run, or reword the message. |
| 8 | Suggestion | Correctness | `scripts/night.py:2241-2258` (`salvage_refusal`) | A worker's own `pickup worker PARKED: <needs the owner>` is salvageable. The docs promise that things the owner has to decide are refused, but the worker's `PARKED` text isn't checked. | A worker parked because the spec is ambiguous gets re-queued with the same question and parks again, wasting a $4 run. | Mention in the output that a worker `PARKED` reason is replayed to the worker as "not a verdict". Optionally refuse `PARKED` replies that don't mention the note or writing. |

## Verified OK (no finding)

- The reopen keeps `close.seq` through `close_seq`, so result and prompt file names aren't reused.
- `rules_seen` filters old candidates. `walked_before` limits the walk to new items.
- `REPORT.before-salvage-N.md` is saved before the rename.
- The `FINISH` file written on salvage makes the loop call `wind_down`. For salvaged pickup, fixer and review items it only sets `finish_decided`. An item that stopped at the pickup step always has `start` set, so it isn't re-parked as "not started".
- `fix_base` is kept through `keep_fix_base`, so the narrow re-review covers the first worker's work. `pickup` soft-resets to `start` and keeps the work.
- The stash gets a fresh `start_head` and no `restored` flag, which fits restoring after the new landings.
- Item ids are `[A-Za-z0-9._-]`, so `.docs-notes/<id>.docs-note.md` can't escape its folder.
- The refusal regexes match the `park()` reasons the script itself writes.

Checklist coverage: walked the test-proof, state-transition, path-safety and docs blocks, plus the text-budget block. Violations: none beyond the findings above.

Not reviewed / uncertain:
- The real run `.git/night/20261114-024036` and `.git/free-agent/lanes` aren't in this checkout, so I couldn't check how the 7 parked items' actual reply text matches `extract_docs_note`. Finding 1 suggests a risk that some won't match.
- I couldn't confirm that `acceptEdits` plus `--add-dir <lanes>/.docs-notes` lets a real `claude -p` write there. The unit tests only simulate the write.

Record:
- features.md: none
- feedback.md: none
- backlog proposals: none

Rule candidates:
- Important: a text-extraction helper whose tests cover only one input shape (a bullet list), so a blank-line variant silently returns nothing — e.g. `scripts/night.py:320`.
- Important: a "resume or reopen a closed run" command that checks `phase == 'closed'` but not the intermediate `closing` phase, so stale per-phase state (`done`, `full`) carries into the new close — e.g. `scripts/night.py:2685`.
- Suggestion: a side effect on the owner's checkout (the stash) done before the fallible state change that depends on it — e.g. `scripts/night.py:2692`.
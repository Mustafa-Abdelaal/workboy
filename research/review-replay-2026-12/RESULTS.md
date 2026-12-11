# Review replay: can a cheaper model replace Opus as api-workspace's pre-commit reviewer?

> **Read this first.** 8 past Opus reviews from api-workspace were re-run with Sonnet, Haiku and the free Gemini 4 Hydrogen, then graded blind by two Opus graders that checked every finding in the code.
> **Result:** Opus found all 9 serious problems with no false alarms. Haiku found 7, Sonnet found 6. Haiku cost about 4% of Opus.
> **Next:** the owner decides the reviewer policy (my pick: Opus while the weekly budget is relaxed, Haiku first when it is tight).

## The test

- Cases: 8 api-workspace reviews from 28 Oct to 25 Nov 2026 (`cases/<n>/`). Each has the original brief, the exact change, the Opus reference report and the challengers' reports.
- Challengers ran the repo's own `reviewer` agent through `claude -p`, with the same brief, in a separate worktree of the same code, and were told not to run tests.
- Grading: blind copies in `blind/<n>/` (reviews renamed R1-R4); the answer key is kept outside the repo at `~/.local/share/offload/ledger/replay/review-replay-key.json`. Grades are in `grades/case-<n>.json`.
- Case 6 is left out of the totals: the Opus reference had reviewed a later version of that change than the one rebuilt, so it could not be compared fairly.

## Results over the 7 comparable cases

32 real problems in total: 1 critical, 8 important, 23 minor.

| Reviewer | Real problems found | Serious (critical + important) found | False alarms | Cosmetic points | Grader's usefulness score (0-3, mean) | Cost for the 7 |
|---|---|---|---|---|---|---|
| Opus (original) | 25 of 32 | 9 of 9 | 0 | 5 | 2.86 | $7.20 |
| Haiku | 22 of 32 | 7 of 9 | 2 | 11 | 2.00 | $0.31 |
| Sonnet | 17 of 32 | 6 of 9 | 2 | 6 | 1.86 | $1.96 |
| Gemini 4 Hydrogen (free) | answered 1 of 8 | n/a | n/a | n/a | n/a | $0 |

Sonnet and Haiku together found 8 of the 9 serious problems.

## The serious problems the cheaper models missed

- Case 2: text faded with opacity, which the repo's contrast rule `A11Y-02` forbids. Missed by Sonnet; Haiku found it.
- Case 3: an end-to-end test whose divider lookup also matches the sidebar dividers. Missed by Sonnet; Haiku found it. The Opus reviewer ran the test and saw it fail; the challengers were not allowed to run tests.
- Case 3: the response body shrinks to a strip at the minimum pane height. Missed by both.
- Case 4: endpoints moving between folders when environments with different endpoint sets push in turn. Missed by Haiku; Sonnet found it.

The two missed by Haiku are reasoning about layout and about how pushes interact, not a forgotten rule. A skill is unlikely to close that gap.

## Limits of this test

- Seven cases is a small sample. One case changes a percentage by more than 10 points.
- The Opus reviews were the originals: Opus could run tests and could see plan files that three of the briefs mention, which the challengers could not.
- Opus graded the reviews. The grading was blind, but a grader of the same family may favour that family's style.
- Sonnet ran at its default effort and was faster than Haiku (median 68 s against 134 s). It may have stopped early. A Sonnet run at high effort was not tested.
- Free models cannot sustain a reviewer that runs on every commit: Hydrogen was rate-limited after one case, and the NVIDIA fallback timed out or returned junk.

## Round 2 (2026-12-07): the tiered review

The owner proposed a split review: Haiku does the reading and the rule checks, Opus gets a summary and reasons about the logic. Built as `tiered-review` (`~/.claude/tools/tiered-review/`), run on the same 7 cases.

How it works:
- Small change (up to 600 lines and 20 files): a Haiku **scout** writes a change map and pastes the callers and consumers it finds with `graphify affected`, and a Haiku **sweeper** checks the written rules, both at the same time. Opus then gets the raw diff plus both reports, skips the checklist, reasons about the logic and confirms or drops each sweeper finding.
- Big change: one Haiku per chunk of about 400 lines, then a Sonnet **merger** writes one briefing (where chunks meet, a risk rank per file), then Opus. A script does the dispatching, not a Sonnet agent: subagents cannot start subagents, and dispatching needs no judgment.
- Opus still reads the raw diff, not a summary. A summary drops exactly the detail where bugs hide; the diff is a small share of Opus's cost, and the expensive part is the exploring turns.

Results (one Opus grader per case, not blind to the method, checked against the round 1 answer key):

| Case | Original Opus: real found, serious found, cost | Tiered: real found, serious found, cost |
|---|---|---|
| 1 | 5/7, 1/1, $1.28 | 2/7, 0/1, $0.76 |
| 2 | 5/5, 1/1, $0.70 | 3/5, 1/1, $0.60 |
| 3 | 5/5, 2/2, $1.47 | 4/5, 2/2, $0.77 |
| 4 | 6/8, 4/4, $1.56 | 6/8, 4/4, $1.45 |
| 5 | 2/3, 0/0, $0.96 | 1/3, 0/0, $0.66 |
| 7 | 0/0, 0/0, $0.53 | 0/0, 0/0, $0.78 |
| 8 | 2/4, 1/1, $0.70 | 3/4, 1/1, $0.91 |
| Total | 25/32, 9/9, $7.20 | 19/32 (+4 partly), 8/9, $5.93 |

- The tiered review kept the two serious problems Haiku and Sonnet missed in round 1 (case 3 layout at minimum height, case 4 pushes from different environments).
- The one serious miss (case 1) was a judgment call: Opus found the code that drops masked headers when an Example is reopened and called it acceptable (Suggestion); the original called it Important.
- It found fewer minor problems (19 against 25).
- It saved 18% overall. It saves 40-48% where the original Opus explored a lot (cases 1 and 3) and costs more on small changes (7 and 8): the Opus stage starts at about 36k tokens (Claude Code's tool definitions and instruction files) plus the diff and reports, which puts a floor of about $0.55 under it.
- Forcing the big path on cases 3 and 4 found every serious problem (6 of 6) but cost more ($1.19 and $1.46), as expected on small changes.

Problems found and fixed while building it:
- Headless runs picked up the owner's output style; fixed with `--setting-sources project,local` and a preamble that tells each stage its reader is a model.
- Cases 1 and 2 are October checkouts whose project settings had a Stop hook that runs `verify.sh`. The stages tried to run the suite (it failed at once: no container, no `node_modules`; no test and no database was touched). Every headless stage now runs with `disableAllHooks`.
- In case 8, Opus found a later commit in the shared git history and reviewed that instead. Every stage is now told to review only the change given; the case was rerun.

Spend for round 2: about $13 of Claude at API prices (runs, reruns and grading).

Verdict: at api-workspace's usual change size (100-300 lines), the tiered review is not clearly better than the plain Opus reviewer: a fifth cheaper, slightly weaker. It is not wired into the repo's skills. Raw outputs: `tiered/case-<n>-<auto|big>/`.

# Lab for brief 45: which signals predict rework in a repo's history

Read `../45-predicting-task-difficulty.md` section 7 first. These three scripts read git metadata only (commit
messages, dates, file names, line counts, `git blame`). They never check out code, run tests or touch a database,
and send nothing anywhere. They need Python 3 and numpy.

| Script | What it does |
|---|---|
| `extract.py <bare-repo> <out.jsonl> [branch]` | One row per change on the main line (a merged PR or a direct commit): files, lines, commits in the PR |
| `szz.py <bare-repo> <units.jsonl> <out.json>` | For each fix, blames the lines it changed back to the change that wrote them (SZZ, first-parent) |
| `analyse.py <units.jsonl> <szz.json> <name>` | Computes the signals from the past only, tests them on the later 40% of history, prints JSON |

Edit the patterns at the top of `analyse.py` (and `FIX` in `szz.py`) to match the repo's folders and commit naming
before trusting the numbers.

Measured on 17 Dec 2026, on public Laravel repos (see the report, section 2): Akaunting (4,845 changes) and
Bagisto (5,933 changes).

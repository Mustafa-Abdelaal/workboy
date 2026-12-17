# 24. Why workboy reviews take 30 minutes and features take hours

Status: done (17 Dec 2026). Written by Claude for brief `data/research/queue/24-why-workboy-is-slow-and-costly.md`.

> **Read this first**
> 1. A review round takes 25 to 36 minutes mostly because setup rebuilds the code graph (8 to 19 minutes) that no agent ever reads, and because every stage waits for the one before it. The Opus deep check (about $3 per group) is the costly part, but it is also the part that finds the serious problems.
> 2. About half of every dollar goes on writing the prompt cache with the 1-hour lifetime. Switching review calls to the 5-minute lifetime should cut spend by about a sixth, with no change to what the agents see.
> 3. Do Plan A below (drop the graph from review setup, run the cheap first steps side by side, 5-minute cache): expected 11 to 16 minutes and about $6 per round instead of 25 to 36 minutes and $6.40 to $10. Keep Opus on the deep check. The Sonnet-coordinator idea saves little and risks missing serious findings.

## How to read this report

- **Measured** means I counted it myself from workboy's own call logs (`meta.json`, `activity.jsonl`, `stream.jsonl` under each run's log folder) or from the code at commit `0d2088a` (main, 17 Dec 2026 13:56 UTC).
- **Source says** means a document said it. Each one has a link or path and the date I read it.
- **Guess** means my own estimate. Every guess says what it rests on.
- Costs are **list-price equivalents**. You pay by subscription, so these dollars measure how much of the plan's usage a run eats, not money spent. The prices in `models.toml` (calibrated 10 Dec 2026) match the logged costs: my own sum from token counts came within 1% of the logged total on every run I checked.
- I kept company code, file names and business words out of this report. Pull requests are named only by number, and the code they touch only by the kind of risk ("money", "migration").

Names used below:

- **Round**: one full review pass over one pull request (setup, then the stages, then merging the results).
- **Stage**: one step inside a round. Each stage is one or more `claude -p` calls, each a fresh Claude Code session with no memory of the others.
- **Cache write / cache read**: Claude Code stores the start of the prompt so the next turn can reuse it. Writing costs more than plain input (2× input for the 1-hour lifetime, 1.25× for the 5-minute one); reading costs a tenth of input.
- **Deep check**: the Opus stage that looks again at the riskiest changed places. It runs in **groups** (batches of places), now in parallel.
- **Flag**: a spot a Sonnet reviewer marked "Opus should look at this" without raising it as a finding.

## 1. What I measured

### Rounds used

All are real rounds from 13 and 14 Dec 2026, read from `logs/` (measured).

| Round | When (Cairo) | Changed places sent to deep check | Note |
|---|---|---|---|
| PR 17703, round A | 13 Dec 23:25 | 2,735 | broken: compared against the wrong base, 5,653 files instead of 76 (fixed on 14 Dec, commit `7621491`) |
| PR 17703, round B | 14 Dec 09:11 | 196 | clean |
| PR 17703, round C | 14 Dec 12:34 | 203 | the "28 minute" round the brief describes |
| PR 17704 | 13 Dec 22:58 | 32 | clean, one deep-check group |
| PR 17707 (review inside the feature run) | 14 Dec 12:36 | 70 | clean |

No round has run since the 16 Dec change that made deep-check groups parallel, so every "today" figure for that change is a guess built from these logs.

### Time and cost per stage, review round

Times are wall-clock seconds of each call. Where a stage had two calls, both are shown. Measured.

| Stage | What it does | 17703 C | 17703 B | 17704 | 17707 |
|---|---|---|---|---|---|
| Setup: worktree, containers, test database | script | ~0.8 min | ~0.9 min | ~0.9 min | ~0.7 min |
| Setup: **code graph refresh** (`graphify update`) | script | **579 s** | **471 s** | **1,122 s** | **582 s** |
| Settle old threads (Sonnet, batches of 15, one after another) | agent | 32 + 18 s, $0.47 | 33 + 26 s, $0.48 | 59 s, $0.31 | none |
| Change map (Haiku) | agent | 96 s, $0.20 | 192 s, $0.26 | 122 s, $0.03 | 135 s, $0.03 |
| Planner (Sonnet) | agent | 15 s, $0.18 | 19 s, $0.19 | 17 s, $0.14 | 11 s, $0.13 |
| Sweep, free model through `offload` | agent | 0.3 s, gave up | 0.3 s, gave up | 0.3 s, gave up | 0.3 s, gave up |
| Sweep, Haiku fallback | agent | 143 s, $0.13 | 195 s, $0.20 | 202 s, $0.25 | 154 s, $0.08 |
| Reviewers (Sonnet, in parallel) | agent | 27 / 43 s, $0.75 | 37 / 57 s, $0.84 | 159 / 194 s, $2.76 (two first tries failed) | 23–40 s Sonnet $0.74 + one Opus slice 299 s $2.14 |
| **Deep check** (Opus, effort high) | agent | **1,382 s $3.29 + 350 s $2.87** | **443 s $3.88 + 514 s $4.21** | **348 s $2.94** (one group) | **350 s $2.95 + 423 s $3.24** |
| Apply rulings, merge | script | seconds | seconds | seconds | seconds |
| **Setup total** | | 10.4 min | 8.5 min | 19.1 min | 10.3 min |
| **Stages total** | | 18.2 min | 24.9 min | 16.8 min | 23.0 min |
| **Round total** | | **28.6 min, $7.88** | **33.4 min, $10.05** | **35.9 min, $6.42** | **33.3 min, $9.32** |
| Deep check share of cost | | 78% | 80% | 46% | 66% |

What the table shows:

- **The graph refresh is a third of every round.** It took 8 to 19 minutes in every round I have (measured from setup logs). In the broken round A it took 523 s, and tracing entry points with `git grep` took another 469 s because of the 5,653 wrong files.
- **The free sweep never works.** In all five logged rounds the `offload` call exited with code 12 in 0.3 s and Haiku ran instead (measured). It costs nothing, but it is dead weight.
- **Each stage waits for the one before it.** The order in `review_stages.py` (function `_run`, commit `0d2088a`) is: settle, change map, planner, sweep, reviewers, deep check, apply, merge. But the sweep only reads the changed files, the rule files and the diff; it does not need the change map. Settle does not need anything after it either. Both could run alongside the change map.
- **The deep check was serial until 16 Dec.** Round C's two groups ran one after the other (1,382 s then 350 s). Commit `9757356` (16 Dec 23:54) now runs groups in parallel. So the brief's point 1 ("parallel deep check may never have landed") is out of date: it landed, but no round has used it yet.

### Where the money goes inside a call

I split each call's cost by kind of token, using the cumulative `model_usage` block in `meta.json` (the plain `usage` block only holds the last turn and undercounts). Measured.

| Run | Total | Cache writes | Cache reads | Output | Plain input |
|---|---|---|---|---|---|
| PR 17703, all rounds | $42.15 | $23.26 (55%) | 24–34% | 13–27% | ~0% |
| PR 17704 | $6.42 | 53% | | | |
| PR 17707 review | $9.32 | 42% | | | |
| Feature run 13–14 Dec | $92.53 (logged $92.90) | $42.56 (46%) | | | |

Every cache write in every call I checked used the **1-hour** lifetime (the logs split writes into 1-hour and 5-minute; the 5-minute count was zero everywhere).

**Source says** (Claude Code docs, "Prompt caching", https://code.claude.com/docs/en/prompt-caching, read 17 Dec 2026): on a Claude subscription, inside the plan's usage, the main session, including non-interactive `claude -p` runs, gets the 1-hour lifetime by default; subagents get 5 minutes; past the plan's limit it drops to 5 minutes. You can set it with the `promptCacheTtl` setting or the `CLAUDE_CODE_PROMPT_CACHE_TTL` environment variable (`5m` or `1h`), and for subagents with `subagentPromptCacheTtl` / `CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL`. This needs Claude Code 2.1.242 or newer. Each model, and on most models each effort level, has its own cache, and the cache is tied to the machine and folder.

**What that means (measured arithmetic, guessed effect):** a 1-hour write costs 2× input, a 5-minute write 1.25×. If the same tokens had been written with the 5-minute lifetime, writes would cost 37.5% less: PR 17703 $14.54 instead of $23.26, the feature run $26.60 instead of $42.56. That is **16 to 21% off total spend**. The risk is a call that pauses more than 5 minutes between turns (for example while a long test suite runs); then the cache expires and must be written again. Review calls only run `git` and `grep`, so they never pause that long. Build stages that run tests can, so measure there before switching them.

## 2. Answers to the brief's questions

### Q1. What has been fixed since the brief was written

From `git log` on main up to `0d2088a` (measured):

| Problem the brief names | State | Where |
|---|---|---|
| Deep-check groups run one after another | **Fixed 16 Dec**: groups run in parallel; a group that hits the usage limit reruns; a group too big is split; one crash no longer loses the others | commit `9757356` |
| Review compared against the wrong base (5,653 files) | **Fixed 14 Dec**: diff against the PR's target, merge noise dropped, size guard, fallback split | `7621491` |
| A new round ran when nothing had changed | **Fixed 13 Dec**: round skipped when nothing new | `57d710c` |
| Feature run stopped for hours on questions | **Partly fixed 14 Dec**: agents now pick the recommended option, list the question in `open-questions.md`, and only stop when nothing sensible can be built | `ecdc147` |
| Resuming an old session re-wrote the whole cache | **Fixed 14 Dec**: a session idle more than 50 minutes starts fresh with a short note | `ecdc147` (`COLD_RESUME_S = 50*60` in `claude_adapter.py`) |
| Code graph rebuilt at every review setup | **Not fixed** | `review.py` `refresh_graph`, called during setup |
| All cache writes at the 1-hour price | **Not fixed** | no TTL setting anywhere in the repo |
| Settle batches run one after another | **Not fixed** | `review_stages.py` settle loop |
| Sweep waits for the change map | **Not fixed** | `_run` order |
| Deep check waits for the reviewers | **Not fixed** (by design: it uses their flags) | `_run` order |
| Feature packages built one at a time | **Not fixed** | the feature pipeline file, engine |
| Every feature agent gets the whole feature document and ledger | **Not fixed** | `{feature_doc}` and `{ledger}` in each stage's context |
| 70% of feature cost on Opus | **Not changed** | `models.toml` categories |

No feature run has happened since 14 Dec, so I could not measure how much the 14 Dec fixes saved.

### Q2. Each review stage: what it adds and whether to keep it

"Manual flow" means what you did by hand with `/pr-review` and `/rx-code-review` before workboy (from the 14 Dec transcripts in `data/history/` and `data/plans/stage-routing-brainstorm.md`, read 17 Dec): an open session, reading only the touched rule files, no worktree, no containers, no graph, one pass, Sonnet reviewers, a Haiku sweep, Opus only on spots the reviewers flagged.

| Stage | Time | Cost | What it adds over the manual flow | Verdict |
|---|---|---|---|---|
| Worktree and merge | seconds | $0 | a clean copy, so a review never touches your working tree | keep |
| Containers and test database | ~11 s | $0 | lets an agent run a test safely; manual had none | keep (cheap) |
| **Code graph refresh** | **8–19 min** | $0 | nothing: no review or feature agent has ever queried it, `graphify` is not on the agents' allowed commands, and its only output is a line in `SETUP.md` (measured: searched every logged call's tool use) | **remove from review setup** |
| Entry-point tracing (`git grep`) | ~14 s now | $0 | tells the change map where changed code is called from | keep |
| Settle threads | 30–60 s | $0.3–0.5 | closes review comments that are already dealt with; manual did this by eye | keep, run batches in parallel and alongside the change map |
| Change map (Haiku) | 1.5–3 min | $0.03–0.26 | lists every changed place with a risk label; feeds the planner, the deep check and `CHANGES.md` | keep |
| Planner (Sonnet) | 11–19 s | $0.13–0.19 | splits the change into slices for the reviewers | keep (cheap, fast) |
| Free sweep via `offload` | 0.3 s | $0 | nothing: it has never answered (exit code 12 in all five rounds) | remove, or fix before relying on it |
| Haiku sweep | 2.5–3.5 min | $0.08–0.25 | checks the diff against the written rules | keep, but start it at the same time as the change map |
| Reviewers (Sonnet) | 0.5–3 min | $0.7–2.8 | the first real read of the code | keep |
| Deep check (Opus) | 6–23 min per group | $2.9–4.2 per group | found 11 of the 17 serious problems on its own (Q3) | keep |
| Apply rulings, merge | seconds | $0 | one report | keep |

### Q3. Would a cheaper first screen miss things the deep check finds?

Today the deep check gets every changed place the change map listed, grouped, plus the reviewers' findings and flags. The idea is to let a cheaper model screen first and send only the flagged places to Opus.

I took the four clean rounds (17703 B and C, 17704, 17707) and matched every serious finding (Critical or Major) against what the deep check was given (my script `q3.py`, matching a finding to a place or flag within 15 lines). Measured:

| Who found the serious problem | Count of 17 |
|---|---|
| A Sonnet reviewer raised it as a finding (Opus confirmed it) | 6 |
| Opus alone, at a spot within 15 lines of a reviewer's flag | 8 |
| Opus alone, at a place the change map marked "high risk" (migration, money), no flag near | 2 |
| Opus alone, in a file not in the place list at all (it followed the code there) | 1 |

The broken round A added one more Major that Opus found with no flag near it.

So:

- **"Opus only on reviewer findings and flags"** keeps 14 of 17 (misses 18%, all three in the riskiest areas).
- **Adding the change map's "high risk" places** keeps 16 of 17. The 17th was found by following code into another file, which any screen based on a place list can miss.
- Sonnet reviewers alone raised 6 of 17 (35%). Where you have recorded verdicts (PR 17703 F29 to F33, PR 17705 F1), you approved every one of the deep check's serious findings, so these are not false alarms.
- **The saving is small.** High-risk places were 65% of all places in 17703 C (132 of 203), 69% in 17707 and 72% in 17704, so screening drops about 30% of places. But an Opus group costs $2.9 to $4.2 whether it holds 32 places or 100 (measured: the 32-place group cost $2.94, the ~100-place groups $2.87 to $4.21), because the cost is Opus exploring the code, not reading the list. A screen only saves money when it removes a whole group: about $3 on a big PR, nothing on a small one.

**Source says** (`data/research/review-replay-2026-12/RESULTS.md`, your own replay of 7 earlier cases, read 17 Dec): Opus found 25 of 32 real problems and 9 of 9 serious ones with no false alarms for $7.20; Haiku 22/32, 7/9 serious, 2 false alarms, $0.31; Sonnet 17/32, 6/9, 2 false alarms, $1.96. A tiered version (Haiku scout and sweeper, then Opus) found 19/32 and 8/9 serious for $5.93, 18% cheaper, and was more expensive than plain Opus on small changes. That replay agrees with what I measured: cheaper models miss serious problems, and screening saves less than it looks.

### Q4. Your idea: a Sonnet coordinator handing each part to the cheapest model, in parallel, with minimal context

What it would change compared with today:

| Part of the idea | Today | What it would save |
|---|---|---|
| A coordinator that splits the work | The planner already is a cheap Sonnet splitter (11–19 s, $0.13–0.19) and a script does the dispatching | Nothing. A coordinator session would add $0.5–1 and 3–6 minutes, because it has to read the change first and its own turns are serial (guess, from Sonnet session costs in these logs) |
| Cheapest model per part | Haiku already does the change map and sweep, Sonnet the plan and reviews, Opus only the deep check | Only by moving the deep check down, which loses serious findings (Q3: Sonnet raised 6 of 17) |
| In parallel | Reviewers and deep-check groups are already parallel; settle and sweep are not | Same as Plan A below, no coordinator needed |
| Minimal context | Deep-check prompts are small next to what Opus reads while exploring | About $0.20 per Opus call (~6%) even if the prompt were halved: a clean deep-check prompt is 50 to 72 KB (roughly 13,000 to 18,000 tokens, measured), while one call reads 1 to 6 million cached tokens as it explores |

Your replay notes say the same thing about the dispatcher (`RESULTS.md`): "A script does the dispatching, not a Sonnet agent: subagents cannot start subagents, and dispatching needs no judgment."

**Expected numbers (guess):** about $5 to $7 and 13 to 18 minutes per round, with a real chance of missing 1 to 3 of every 17 serious problems. Plan A gets the same time and cost without that risk.

### Q5. Compared with running `/pr-review` and `/rx-code-review` by hand

**I could not measure this.** The manual runs in your history were never timed, the commands themselves and the code they review are not in this repo, and I am not allowed to run `claude` or paid services here.

What I can say:

- **Source says** (`data/ledger/backfill-2026-10-21-to-2026-12-06.md`, generated 16 Dec, read 17 Dec): over 46 days, 366 Claude Code runs were labelled `pr-review`, costing $750.67 at list price (20% of all spend), median **$1.30 per run**, 85% Opus. That counts each session separately (69 main sessions, 297 subagent runs), so one full manual review was probably several runs: guess $2 to $4 per review.
- The manual flow sends Opus only to spots the reviewers flagged. That is the same as the "flags only" screen in Q3, which kept 14 of 17 serious problems.
- **Guess:** a manual review takes 8 to 12 minutes of waiting, costs $2 to $4, and misses about 1 in 6 serious problems that today's deep check catches. Workboy's round costs more mainly because Opus checks every risky place, and that is where the extra findings come from.

To get real numbers, run both on the next PR (see "What to do next").

## 3. Feature run: where the 26 hours and $92.90 went

The run started 13 Dec 14:24 and ended 14 Dec 16:48 (Cairo): 26.4 hours wall clock, 46 calls, 413 agent-minutes (6.9 hours), $92.90 logged ($65.26 Opus, 70%; $27.12 Sonnet; $0.53 Haiku). Measured from the run's logs.

| Phase | Calls | Agent time | Cost | Note |
|---|---|---|---|---|
| Harvest | 1 | 0.8 min | $0.39 | |
| Write tests | 14 | 46 min | $25.52 | 4 risky packages on Opus ≈ $4.56 each; 7 on Sonnet ≈ $1.00 each |
| Implement | 16 | 190 min | $45.65 | 3 risky packages on Opus cost $38.37; one Opus call ran 176 turns for $10.30 |
| Fix checks | 4 | 36 min | $2.05 | |
| Review (sweep, map, two Opus reviews) | 4 | 18 min | $8.00 | |
| Fix review | 7 | 122 min | $11.29 | |
| **Total** | 46 | 413 min | $92.90 | |

Where the other 19.5 hours went (measured):

- **Waiting for your answers:** about 6.9 hours (15:48 to 22:40) and 8.8 hours (23:30 to 08:16). Since 14 Dec (`ecdc147`) agents pick the recommended option and carry on instead of stopping, so most of this should be gone. Not yet seen in a real run.
- **Resuming cold sessions after your answers:** three resumes re-wrote and re-read the whole context, $14.41 together. Fixed 14 Dec (`ecdc147`).
- **Budget stops:** the run parked at $50.63, $52.07, $54.18 and $64.48, each time waiting for you to resume it (the pipeline's limit is $50).
- **Usage-limit hits:** 5 calls hit the plan's limit ($8.47 wasted between them); the account switch was quick.
- **One package at a time:** every package waited for the one before it, though most packages touch different files.

## 4. Redesign with expected numbers

All "expected" figures below are **guesses** built from the measured stage times above. Critical path means the longest chain of stages that must wait for each other.

### Plan A for reviews (recommended, low risk)

1. **Stop refreshing the code graph in review setup.** Delete the call, or run it in the background after setup and never wait for it. Saves 8 to 19 minutes per round. No agent uses it. (If brief 54 decides the graph is worth giving to agents, refresh it once per day on main, not per round.)
2. **Start settle, sweep and change map at the same time.** The sweep needs only the diff and the rule files; settle needs only the open threads. Also run settle's batches in parallel. Saves 1.5 to 3.5 minutes.
3. **Use the 5-minute cache for review calls.** Set `CLAUDE_CODE_PROMPT_CACHE_TTL=5m` in the environment of review `claude -p` calls (needs Claude Code 2.1.242 or newer), then check `usage.cache_creation` in `meta.json` shows `ephemeral_5m` tokens. Saves about 16 to 21% of cost.
4. **Drop the free `offload` sweep** until it answers at least once.

Expected critical path = 0.8 min setup + the longest of (change map, sweep, settle) + planner + the longest reviewer + the longest deep-check group:

| Round | Today (measured) | Today with parallel deep check (guess) | Plan A (guess) |
|---|---|---|---|
| 17703 C | 28.6 min, $7.88 | 22.8 min | **10.6 min, ~$6.3** (this round's 1,382 s group dominates) |
| 17703 B | 33.4 min, $10.05 | 26.0 min | **14 min, ~$8.1** |
| 17704 | 35.9 min, $6.42 | 35.9 min | **13.5 min, ~$5.2** |
| 17707 | 33.3 min, $9.32 | 27.5 min | **15.6 min, ~$7.6** |

Findings should not change: every agent sees the same prompt and the same code.

### Plan B (try only after a replay)

Start the deep check straight after the change map instead of after the reviewers, and add a short Opus "ruling" call for the reviewers' serious findings and flags. Expected 10 to 15 minutes, about $1 more per round. Risk: 8 of the 17 serious problems were found near a reviewer's flag, so the deep check would lose those hints. Test it with the replay set in `data/research/review-replay-2026-12/` before using it.

### Plan C (small saving, optional)

Send Opus only the "high risk" places plus reviewer findings and flags. Kept 16 of 17 serious problems. Saves about $3 on a big PR when a whole group drops, nothing on small ones. Worth it only if usage limits bite.

### Feature runs

| Change | Expected effect (guess) | Basis |
|---|---|---|
| The 14 Dec fixes (no stopping for questions, no cold resumes) | wall time from 26 h to about 10–11 h when no question truly blocks; cost about $80 | measured agent time 6.9 h plus checks; measured $14.41 of cold resumes |
| 5-minute cache for steps that never pause long (harvest, review, map, sweep) | 3–5% of a feature run | review-type calls are about $8–9 of the $92.90 |
| Sonnet instead of Opus for writing tests on risky packages | about −$10 per run | 4 Opus test packages at ~$4.56 against ~$1.00 on Sonnet; risk of weaker tests |
| Build risky packages on Sonnet and keep Opus for the review | −$15 to −$20, maybe more fix rounds | Opus build packages cost $38.37; review already on Opus |
| Build independent packages side by side | wall time −30 to −50% on the build phase | packages touch mostly different files; needs separate worktrees and test databases |
| Give each package only its own part of the feature document | small | same reason as Q4: exploration, not the prompt, is the cost |

**Expected after the first three rows: about $55 to $70 and 9 to 11 hours per feature** (guess, no post-fix run to check against).

## 5. What to do next

1. **Remove the graph refresh from review setup** (or move it to a daily job). Biggest time win, no quality risk.
2. **Set the 5-minute cache lifetime for review calls** and check one round's `meta.json` for `ephemeral_5m` writes. Then try it on one feature run and compare cache writes per call; keep 1-hour for any step whose log shows gaps of more than 5 minutes between turns.
3. **Run settle, sweep and the change map side by side**, and drop the `offload` sweep until it works.
4. **Time the next real PR both ways:** a workboy round, and `/pr-review` plus `/rx-code-review` by hand in a fresh session. Write down minutes, the cost from `/cost` or the ledger, and the serious findings each found. That settles Q5.
5. **Keep Opus on the deep check.** Revisit Plan B or C only after a replay shows no serious problem lost.
6. After the next feature run, compare against section 3 to see what the 14 Dec fixes actually saved.

## 6. What I could not find or check

- **Manual review time and cost on the same change.** Never timed, and I may not run `claude` here.
- **A round since the parallel deep check (16 Dec).** None has run; the "today" column is a guess.
- **A feature run since the 14 Dec fixes.** None has run.
- **The 5-minute cache on build steps.** Untested; long test runs inside a call may make it cost more there.
- **Which Claude Code version workboy runs.** The TTL switch needs 2.1.242 or newer; check `claude --version` on the machine.
- **How long `graphify` takes with fewer features switched on.** Its README (https://github.com/safishamsi/graphify, stored copy dated 10 Dec 2026) lists `--no-viz`, `--code-only` and `--cluster-only` but gives no timings, and I did not install it. Irrelevant if review stops calling it.
- **Why the free sweep exits with code 12.** The log has only the exit code.

## 7. Other briefs that should know

- **54, code maps and search:** no workboy agent has ever used the graph; review setup spends 8 to 19 minutes building it.
- **21, caching and session shape:** every call writes the cache at the 1-hour price; about half of all spend is cache writes.
- **23, why tests are slow:** feature checks run only the new feature's suite; any change there feeds the feature run's wall time.

## Sources

Internal (all read 17 Dec 2026, at commit `0d2088a` unless noted):

- Call logs for the five rounds and the 13–14 Dec feature run: `meta.json`, `activity.jsonl`, `stream.jsonl` per call.
- `review_stages.py` (`_run`, `BUDGET`, `TIMEOUT`), `review.py` (`refresh_graph`), `engine.py` (`STALL_S`, `STALL_WITH_CHILD_S`), `claude_adapter.py` (`COLD_RESUME_S`), `models.toml`, the feature pipeline file under `pipelines/`.
- Commits `9757356` (16 Dec), `ecdc147`, `7621491` (14 Dec), `57d710c` (13 Dec).
- `data/reviews/*/REVIEW-*.json`, `verdicts.json`, `RECORD.md` for PRs 17703, 17704, 17705, 17707.
- `data/research/review-replay-2026-12/RESULTS.md`.
- `data/ledger/backfill-2026-10-21-to-2026-12-06.md` (commit `3e18a8f`, 16 Dec).
- `data/plans/workboy-v2.md` (agreed 10 Dec), `data/plans/stage-routing-brainstorm.md`, `data/history/` transcripts of 14 Dec.

External:

- Claude Code docs, Prompt caching: https://code.claude.com/docs/en/prompt-caching (read 17 Dec 2026).
- graphify README: https://github.com/safishamsi/graphify (stored copy dated 10 Dec 2026, read 17 Dec 2026).

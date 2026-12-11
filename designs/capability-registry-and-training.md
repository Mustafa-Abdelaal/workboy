# Capability registry and training candidates

> **Read this first.** The design for a system that knows what every model can do per kind of task, sends each task to the cheapest model that does it right, and teaches cheaper models the tasks we repeat often.
> **State:** decisions taken 2026-12-06; phase 1 (measure) in progress. It extends `offload` and the Claude Code agents; it adds no new framework.
> **Next:** phases 1 and 2 are done (2026-12-07). Phase 3 (pilot: baseline trials on the top training candidates) waits for the owner.

## Decisions (owner, 2026-12-06)

1. **Cost when deciding to train:** Claude tokens are priced by the weekly budget level (`offload budget`), paid models in dollars. Training sessions run out of weekly allowance that would otherwise go unused at the end of the week.
2. **Where learned PMS skills live:** personal first (`~/.claude/skills/learned-<category>/`); moved into the team repo through a PR only after proving themselves on real work for a few weeks.
3. **Phase 1 approved.** Session labelling runs on Haiku inside Anthropic, never on outside models, because session prompts can hold pasted production logs with customer data.

## Phase 1 results (2026-12-06)

Ledger: `~/Projects/workboard/ledger/backfill-2026-10-21-to-2026-12-06.md`, from `work-ledger --days 46` (1,367 runs, $3,847 at API prices; Opus 63%, Sonnet 24%, Fable 13%, Haiku under 1%).

- **PR review is the biggest category:** 366 runs, $751 (20% of everything). 85% of it is Opus, mostly the PMS `reviewer` agent on Opus (165 runs, $239) and Opus main sessions ($207).
- **Pattern features ($414) and known-cause bug fixes ($178) are mostly a routing problem.** `general-purpose` agents did much of the building instead of `implementer`, and `implementer-hard` ran on fixes whose subject may not have needed it.
- **`sql-report` is small:** about 12 runs a month at a $1.79 median, about $15 a month at most. The worked example above overstated it.
- **`other` (59 runs, $335) is mostly long batch and audit runs** (integration audit, UX audit, backlog batch workers). It needs its own category.
- **The correction counter does not work:** 2 hits in 1,367 runs. Needs a better signal.
- **Script gap:** labels are saved only at the end of a run, so an interrupted run loses them.

- **Review replay (api-workspace pre-commit reviewer, 7 comparable cases):** Opus found 9 of 9 serious problems with no false alarms; Haiku 7 of 9 at about 4% of the cost; Sonnet 6 of 9. Free models could not keep up. Details: `~/Projects/workboard/research/review-replay-2026-12/RESULTS.md`.

## The idea in one story

Every week or two you ask for a "sales report for pharmacy X from the tenant database". Today an Opus session does it for about $3: it finds the right database connection, remembers that money columns are stored in a particular way, writes the SQL, checks the totals.

Nothing about that job needs Opus's reasoning after the first time. It needs to know four or five facts and one checking step. If those facts were written down as a skill, DeepSeek V4.1 Flash could do the job for about three cents, with Sonnet glancing at the result.

The system has to answer three questions cheaply:
- **Who should do this task right now?** The cheapest model that has shown it does this kind of task correctly.
- **Is this task worth teaching to a cheaper model?** Only if it repeats often enough to pay back the teaching.
- **Who teaches whom?** The cheapest model that already does it reliably teaches the cheapest model that might learn it.

## What we already have

The system builds on these; none of them is replaced.

| Piece | What it does today |
|---|---|
| `offload` model registry (`~/.config/offload/config.json`) | 32 models with price, host, speed, and a 0-3 score for five coarse tasks: read, extract, review, code, web |
| `offload bench` and the PMS hard bench | Measures models on 8 real PMS bug cases, graded blind |
| `offload feedback` and `offload ranking` | Every answer is rated good, partial, bad or harmful; ranking suggests promotions and demotions |
| `offload candidates` | Watchlist of untested models |
| `offload budget` and `usage-plan` | Weekly-limit forecast and the level (`claude`, `shift`, `cheap`, `full`) that decides when paid models are worth it |
| Claude agents in `~/.claude/agents/` | `finder`, `test-runner` (Haiku); `researcher`, `implementer` (Sonnet); `implementer-hard`, `code-reviewer` (Opus) |
| `offload agent` | Runs OpenCode with any OpenRouter model in a folder, read-only or writing |

What is missing:
- The five coarse tasks are too coarse. "code" does not say whether a model can write tenant SQL or keep a 40-step tool loop on track.
- Claude models (Haiku, Sonnet, Opus, Fable) are not in the registry, so nothing tells Sonnet when to hand down or up.
- Nobody counts how often each kind of task comes back, or what it costs, so there is no way to tell whether teaching would pay.
- There is no way to record "this model can do it, but only with skill X".

## Phase 2 results (2026-12-07)

- `categories.json` v2: every category has a default `route` (who does it before any evidence says a cheaper model is proven).
- Evidence log `~/.local/share/offload/evidence.jsonl`: `offload evidence add|list`; `offload feedback` writes a rating line; the global `code-reviewer` agent writes one line per review.
- Routing map `~/.claude/skills/offload/MAP.md` from `offload map --write` (about 2,800 characters): route, proven cheaper models, and the last 30 days' runs and cost per category.
- Global rules in `~/.claude/CLAUDE.md` (Subagents section): building goes to `implementer`, never `general-purpose`; read the map once per session that hands out work; every judged result adds an evidence line.
- Review experiment: the owner's tiered review (Haiku reads, Opus reasons) was built as `tiered-review` and replayed on the 7 cases. It kept 8 of 9 serious problems at 18% less cost, but found fewer minor ones; not wired into api-workspace. See `~/Projects/workboard/research/review-replay-2026-12/RESULTS.md`, round 2.

## Part 1: task categories, the shared vocabulary

A **task category** is a kind of work we repeat, named the same way by every model and every file. Everything else in the system is keyed on it.

A first draft, from the six-week session analysis. Phase 1 replaces this list with one mined from real sessions.

| Category | Risk | What it is |
|---|---|---|
| `git-chore` | low | push, branch, pivot, cherry-pick, delete backup branches |
| `merge-conflict` | medium | merge `origin/main` and resolve conflicts |
| `static-fix` | low | PHPStan, Pint, composer audit errors |
| `pr-comment-post` | low | write and post review comments or replies |
| `log-explain` | low | explain one log line or stack trace |
| `code-locate` | low | where is X, who calls Y |
| `test-run-triage` | low | run the suite, report and group failures |
| `test-write` | medium | add tests that follow existing patterns |
| `docs-update` | low | update docs, handoffs, backlog |
| `pattern-feature` | medium | a feature that copies an existing pattern (controller, service, DataTable) |
| `bug-fix-known-cause` | medium | the cause is known, write the fix and a regression test |
| `bug-investigation` | medium | find the cause of a reproducible bug |
| `sql-report` | medium | read-only SQL against tenant or landlord databases |
| `pr-review-sweep` | medium | the mechanical rule sweep of a PR |
| `money-logic` | high | wallets, insurance math, balances, invoices |
| `auth-permissions` | high | auth, roles, Spatie permissions |
| `migration` | high | schema changes and backfills |
| `concurrency-sync` | high | queues, retries, locks, landlord/tenant sync |
| `prod-investigation` | high | production incidents, especially money |
| `design-decision` | never below Opus | architecture and trade-off calls |

Risk sets two things: the minimum checking a result needs, and whether the category may be taught down at all. High-risk categories can still be taught, but the student's work always gets an independent review by a stronger model.

## Part 2: the capability registry

The **capability registry** is one record per model and category: how well that model does that kind of task, and the evidence behind it. A model is never "good" or "bad" in general.

Each record has one of seven states:

| State | Meaning |
|---|---|
| `unknown` | never tried |
| `claimed` | people online say it is good at this; not measured by us |
| `fails` | tried without a skill and failed |
| `with-skill` | passes with skill X version N: 3 of 3 trials plus at least one task it had not seen |
| `reliable` | does it without a skill; several real tasks rated good |
| `supervised` | gets it right, but every result needs a stronger model's review |
| `never` | the category's risk forbids this model, whatever it scores |

Evidence comes from things that already happen, so profiles build up at almost no extra cost:
- `offload feedback` ratings on real work (already logged).
- `code-reviewer` verdicts on what `implementer` and `implementer-hard` wrote: one line per review appended to the evidence log.
- Training trials (part 5).
- Your corrections, counted by the weekly ledger (part 4).
- Web reputation (part 6), which can only raise a record to `claimed`, never further.

Files:
- `~/.config/offload/categories.json`: the category list with risk and checks. You edit it.
- `~/.local/share/offload/evidence.jsonl`: append-only log of every trial, rating and claim.
- The registry itself is computed from the evidence log, never hand-edited, so it cannot drift from what happened.

## Part 3: the map, the cheap glance

The **map** is a generated file, `~/.claude/skills/offload/MAP.md`, of at most about 1,200 tokens: one row per category. A model reads it once per session to decide where a task goes and whether it is a training candidate. It is filtered by the paid mode that is on (free only; free and cheap; everything).

An example row, with made-up numbers:

| Category | Risk | Per month | Cost now | Free | Cheap | Claude | Training |
|---|---|---|---|---|---|---|---|
| `sql-report` | medium | 6 | $3.00 on Opus | none | DeepSeek, with skill v2 | Sonnet reliable | done |
| `static-fix` | low | 9 | $2.20 on Opus | Hydrogen, claimed | unknown | Haiku unknown, Sonnet reliable | baseline wanted |

## Part 4: the work ledger, how often each task repeats

The **work ledger** is a weekly table: for every session and subagent, its category, model, cost, number of turns, and whether you had to correct it. A script builds it once a week from the transcripts:

1. The script lists the week's sessions with their model, cost and first prompts (the data `agent-costs` and `cs` already read).
2. Haiku, through `claude -p --model haiku`, labels each one with a category. About 400 sessions cost roughly 5 cents.
3. The script adds up runs and cost per category and model, and writes `~/Projects/workboard/ledger/week-ending-<date>.md`.

It also flags **training candidates automatically**: a category that repeats at least about 4 times a month, runs on a model more expensive than the cheapest one that might do it, and is not `never`. No model has to remember to flag anything during the session.

The ledger also gives us something the training loop needs: **past examples of the same category**, which become the unseen test tasks that show whether a skill generalises.

## Part 5: training candidates and the training loop

### Capture during work: small and cheap

At the end of a task, the model that did it checks the map. If the category is marked "training wanted" and the model is about to lose context that the transcript will not show clearly, it writes a **candidate note**: about 10 lines with the session id, the category, and the things that were not obvious (for example, which database connection the report must use, or a unit that money columns are stored in). That costs a few hundred tokens.

The full write-up you described (reference, context, verification, metadata) is still produced, but later, in the training session, from the transcript. That moves the expensive writing out of the Opus session and into a cheaper teacher session.

Candidates go to `~/Projects/workboard/training/candidates/<category>/`.

### Is it worth teaching?

Teaching costs a teacher session plus several trials. It pays back only through repetition.

1. **Try without a skill first.** Run the cheapest plausible student on the original task, three times. If it passes, nothing needs teaching: mark it `reliable` and change the routing. This step alone will settle many categories.
2. **Estimate the payback.** Saving per run = cost today minus (student cost plus checking cost plus the chance of escalating times the cost of escalating). Teach when the expected runs in the next 90 days times the saving per run are at least three times the teaching cost.
3. **Skip** one-off tasks, `never` categories, and categories whose result can't be checked by tests, queries or a quick diff read.

A worked example with made-up but realistic numbers, `sql-report`:

| Item | Cost |
|---|---|
| Today, per run, on Opus | $3.00 |
| Runs per month | 6 |
| Baseline: DeepSeek without a skill, 3 trials | $0.06, passes 1 of 3 (picks the landlord connection) |
| Teaching: Sonnet teacher session, 3 skill versions of 3 trials, 2 unseen tasks, Sonnet final check | about $2.25 |
| After, per run: DeepSeek $0.03, Sonnet checks totals $0.30, 10% escalated to Opus $0.30 | $0.63 |
| Saving per month: 6 × ($3.00 − $0.63) | $14.20 |
| Payback | about 5 days of normal use |

Note from the web research (2026-12-06): one 10-case SQL benchmark scored DeepSeek V4.1 Flash poorly (20% / 60%) and Haiku 5.5 (80% / 80%) and the free Gemini 4 Hydrogen (100% / 90%) well. The example keeps DeepSeek only to show the arithmetic; the baseline trials decide the real student.

Two counter-examples:
- **`pr-comment-post`** costs $3.60 on Opus, but almost all of that is the Opus session's startup context. Running it on Sonnet fixes it; teaching adds nothing.
- **A Docker PHP rebuild** happens once a quarter. It never pays back.

### Who teaches whom

- **Teacher:** the cheapest model that is `reliable` on the category. Opus teaches only what nobody cheaper can do yet.
- **Student:** the cheapest model in an allowed paid tier whose state is `unknown`, `claimed` or `fails`, and whose limits fit the task (Groq's 5k-token input rules it out of most code work). Students are tried cheapest first.
- **Shared skill plus small additions per model.** The skill holds the facts and steps; a model that needs extra hand-holding (DeepSeek wanting explicit checkpoints, say) gets a short section of its own, added only when the trials show it is needed.

### The loop

This borrows the rules of skill-distill (https://github.com/sybil-solutions/skill-distill) without installing it, because its OpenCode adapter is untested and its Claude Code adapter targets open models behind a proxy. Phase 3 checks whether its bookkeeping script is worth reusing.

1. The student gets the original prompt word for word, the skill, and a clean git worktree at the starting commit. Nothing else.
2. The skill may not contain the finished answer. It teaches steps, decisions, traps and checks.
3. Checks are run on the reference result first. A check that fails on the reference is a broken check.
4. Three trials per skill version. One lucky run proves nothing.
5. The teacher finds the first place the student went wrong and fixes the skill there.
6. Once the original task passes 3 of 3, the student gets at least two unseen tasks from the same category, taken from the ledger, and one unrelated task to check the skill stays quiet when it doesn't apply.
7. You accept or reject the skill. Only accepted skills change the registry.

Students run through tools we already have: `offload agent --model <id> --write` for OpenRouter models, and `claude -p --model haiku` (or `sonnet`) for Claude students.

**Test database safety.** Trials run in worktrees, unattended. A PMS trial that runs tests must load `.env.testing` and use the `testing` database, never the one in `.env`. The trial runner checks the effective `DB_DATABASE` before every test command and refuses to run otherwise. This is the same failure that wiped the local database on 2026-11-29.

## Part 6: web reputation as a starting point

People online have used every model we run. Their reports become `claimed` evidence, each tagged by source:

| Tag | Meaning |
|---|---|
| `measured` | a published benchmark or study with its method |
| `expert` | a well-known practitioner writing from hands-on use |
| `anecdotal` | forums, social posts, blogs; repeated claims count for more |
| `vendor` | the model maker's own claims |

Reputation only decides **what to test first**. It never sends real work to a model on its own. The first research pass is in `~/Projects/workboard/research/model-reputation-2026-12-06.md`.

## Part 7: a day with Sonnet as the front door

1. You start a session on Sonnet (already the default in `settings.json`).
2. Sonnet names the task's category and reads its row in the map.
3. If the category is high risk, or `design-decision`, or `prod-investigation`, Sonnet tells you to switch to Opus (`/model opus`) or, if the design is already settled, hands the building to `implementer-hard`. This is a fixed list, so Sonnet never has to judge how hard a money bug is.
4. If the map shows a cheaper model is `reliable` or `with-skill` for this category, Sonnet hands it down (a Haiku agent, or `offload`), and checks the result the way the category says.
5. Otherwise Sonnet does the task.
6. At the end, if the map marks the category "training wanted", Sonnet writes the candidate note.
7. Every result that a review or a rating judged adds one line to the evidence log.

Fable sits above Opus on the same ladder. It is the teacher of last resort, and never the default for a subagent.

## Build phases

| Phase | What | Rough cost | Done when |
|---|---|---|---|
| 1. Measure | Category list, Haiku session labelling, first ledger for the past six weeks, web reputation imported as `claimed` | $3-5 of Claude, under $0.10 Haiku | We have a ranked list of categories by runs × cost, with the top 3 training candidates |
| 2. Route | `categories.json`, evidence log, map generator (`offload map`), Sonnet front-door rule in `~/.claude/CLAUDE.md`, `code-reviewer` writing an evidence line | $5-8 of Claude | Sonnet picks the route from the map in real sessions |
| 3. Pilot | Baseline trials on the top 3 candidates, then the full loop on one category, $2 paid budget | about $2 paid, $5 of Claude in leftover weekly allowance | One skill accepted or rejected, with the trial ledger |
| 4. Routine | Candidate notes during work; a training session in the last days of each limit week, sized by `usage-plan` | spare weekly allowance | The ledger shows Opus's share of work going down week over week |

## What this design leaves out on purpose

- **No fine-tuning.** Skills change what a model is told, not the model.
- **No Opus review of every cheap result.** Tests, queries and the diff come first; a stronger model reviews only failures, uncertainty, high-risk categories, and a small random sample of the rest.
- **No universal ranking.** A model's place is per category.
- **No targets forced.** The 50 / 35 / 15 split across Haiku-level, Sonnet-level and Opus is something to watch in the ledger, not a quota.

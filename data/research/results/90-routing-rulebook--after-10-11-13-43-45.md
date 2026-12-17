# 90. The rulebook for picking model and effort per stage

Brief: `data/research/queue/90-routing-rulebook--after-10-11-13-43-45.md`. Written 17 Dec 2026 by Claude (Opus 5.5).

> **Read this first**
> 1. Make Sonnet the default worker for tests, building and fixing in every run, and keep Opus for planning, for packages in money, auth, permissions, migration or sync code, and for the extra look in review. In your own data an Opus session costs three to five times a Sonnet session for the same kind of work, Opus wrote mechanical tests in your December run, and your weekly limit was nearly or fully used in 7 of the last 10 weekly windows.
> 2. A run gets one of four tiers (light, standard, risky, heavy) from the header that planning writes, and a second check after the first build can move it up one tier. The table in section 6 is the file workboy would read; a scratch script gave the expected answer in all 12 test cases.
> 3. Two things need you: confirm the six picks in section 3, and allow one small workboy change, because workboy cannot set effort per stage today.

**Important limits of this report.** Briefs 10, 11, 13, 43 and 45 had not reported when I wrote this (checked on main and in the shared research folder on 17 Dec). So the table rests on your own run history, Anthropic's current pages and the plans in `data/plans/stage-routing-brainstorm.md`. Section 9 lists which cells each of those briefs may change. Every rule below is marked as **measured** (from your saved data), **source** (a vendor page, with link and date) or **guess** (my judgment, to be tested).

## 1. How workboy picks models today (measured, from the code on main, commit 0d2088a)

- Each pipeline stage has a `category` or a `model`. `models.toml` maps categories to Haiku, Sonnet or Opus, and sets one effort per model: Haiku none, Sonnet `medium`, Opus `high`.
- A stage's own `model` wins over its category, and then the category's effort is ignored (`claude_adapter.py`, `resolve_model`).
- Split stages (write-tests, implement, review) let a lead agent pick Haiku, Sonnet or Opus per package, capped by the stage's `escalate` model. A failed package moves up once to that cap.
- You can change `category`, `model`, `escalate`, `max_visits`, `budget_usd`, `timeout_s`, `tools` and `split` per run with `--set`. **Effort is not one of them.** I checked: workboy rejects `--set implement.effort=high` with "bad --set". So effort per stage needs a code change (section 7).
- In `pms-feature.toml` today: tests and building start on Sonnet and may move up to Opus; fixing is Sonnet with Opus as the cap; **the review stage runs on Opus in every run** (its category maps to Opus). The pipeline's own comment says to move money, auth, migration and sync runs up by hand (building on the money category, which is Opus, and both fix stages on Opus). Nothing does this automatically.

## 2. What your runs show (measured)

From the saved state of every workboy run in `data/run-logs/` (13 runs; most of the volume is one money feature run in December, so the numbers are thin):

| Stage | Model | Steps | Cost (API prices) | Time | Finished (DONE or PASS) |
|---|---|---|---|---|---|
| write-tests | Opus | 6 | $18.24 | | 4 of 6 |
| write-tests | Sonnet | 11 | $12.36 | | 10 of 11 |
| implement | Opus | 14 | $48.11 | 388 min | 4 of 14 (3 hit the budget limit, 3 stopped with a question, 2 blocked, 2 incomplete) |
| implement | Sonnet | 10 | $9.66 | 123 min | 5 of 10 (2 limit, 2 blocked, 1 planned) |
| fix-review | Sonnet | 6 | $10.11 | 116 min | |
| review | Opus | 3 | $8.48 | | 1 pass, 2 with findings |
| review-sweep, review-map | Haiku | 4 | $0.56 | | all done |

These are not fair head-to-head tests: Opus got the harder steps. What they do show is where the money and time went. The earlier transcripts in `data/history/` add:

- In the December money run, Opus wrote tests for 4 packages for $18.20 although the transcript judged that work mechanical, and the run as a whole was about 70% Opus by cost ($92.90 at that point).
- A review round took about 28 minutes: about 10 minutes rebuilding the code graph and about 12 minutes for two Opus deep checks that ran one after the other. Those deep checks go to places that match keywords, not only places a Sonnet reviewer flagged, so your "Opus only on flagged spots" rule is not enforced in code.
- The two longest waits in that run were waiting for your answers (about 7 and 9 hours), not model time.

From your work ledger (`data/model-lab/offload/ledger/`, the Claude sessions it recorded since mid-November, about $3,850 at API prices): Opus is 63% of the total and Fable 13%. For the same kind of work, the middle Opus session cost three to five times the middle Sonnet session (for example new features $5.44 against $1.82, bug fixes $4.40 against $0.83). Opus's price per token is only twice Sonnet's, so most of the gap is Opus doing more per task, or getting the harder tasks. The ledger's "corrections" field is almost always 0, so it can't tell us which model needed rescuing.

From your weekly-limit readings (`data/model-lab/usage/`): across three accounts and 10 weekly windows since late November, 7 reached 92% to 100% of the weekly limit. **The weekly limit is binding most weeks**, so a rule that saves limit matters more right now than one that spends leftover limit. I could not measure how much limit each model uses per stage: workboy's `claude -p` runs don't write limit readings, and interactive sessions overlap too much to separate (see "What I could not find").

## 3. Your picks to confirm

You did not answer the six questions at the end of the routing brainstorm. These are the picks I used. Each is a one-word answer for you.

1. **Planning ends with a fixed header.** The spec ends with: areas touched, money yes/no, auth or permissions yes/no, migration yes/no, sync yes/no, landlord, tenant or both, size S/M/L/XL, and (new) kind: feature, fix or upgrade, plus the number of tables moved if any. Checkpoint 1 reads only this. *Confirm or change the fields.*
2. **Priority order:** your time, then the weekly limit, then dollars. Never go cheap in a risky area when a bad result would need you to rescue the run. *Confirm.*
3. **Free models only read and review until they prove themselves.** In this table they are off except as an extra reviewer on light and standard runs, and never in risky areas. *Confirm.*
4. **Fable only when you pick it.** The table never chooses Fable. This matters because Claude Code bills Fable in `-p` runs without asking (source below). *Confirm.*
5. **You see the picks after the spec; checkpoint 2 runs alone** and tells you only when it moves a run up. *Confirm.*
6. **Review rounds by risk:** light 2, standard 3, risky 4, heavy 5. *Confirm or change the numbers.*

## 4. The default table

Effort words are Anthropic's levels: low, medium, high, xhigh, max. "Up to Opus" means a failed package or step may move up to Opus once.

| Stage (workboy stage) | Light | Standard | Risky | Heavy |
|---|---|---|---|---|
| Planning (your spec session) | Opus medium | Opus high | Opus high | Opus xhigh |
| Scenarios (ledger-check) | Sonnet medium | Sonnet high | Opus medium | Opus high |
| Tests (write-tests) | Sonnet medium | Sonnet medium, up to Opus | Sonnet high, up to Opus | Sonnet high, up to Opus |
| Building (implement) | Sonnet medium | Sonnet medium, up to Opus | Sonnet high, up to Opus | Opus high |
| Fixing tests (fix-checks) | Sonnet medium, up to Opus | Sonnet medium, up to Opus | Sonnet high, up to Opus | Opus medium |
| Review (review) | Sonnet medium, 2 rounds, Opus on flagged spots | Sonnet high, 3 rounds, Opus on flagged spots | Sonnet high, 4 rounds, Opus on every risky slice | Opus high, 5 rounds, Opus on everything |
| Fixing findings (fix-review) | Sonnet medium, up to Opus | Sonnet medium, up to Opus | Opus medium | Opus high |

In every tier the small fixed jobs stay as they are: Haiku medium for the review sweep, the review map and the checkpoint's fixed-choice questions; Sonnet medium for harvest. Inside split stages a package that touches a risky area or a high-risk folder goes to Opus with a one-line reason; Haiku is allowed only for renames, static-check fixes and docs.

Why these cells:

- **Sonnet for building and tests** (measured and source). Your runs above, plus Anthropic: "Sonnet 5.5: Speed and capability for well-scoped coding… Bug fixes, targeted code generation" ([choosing a model](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model), read 17 Dec 2026), and "[Opus] uses meaningfully more of your quota, so consider switching to Sonnet for routine work" ([Models, usage and limits in Claude Code](https://support.claude.com/en/articles/14552983-models-usage-and-limits-in-claude-code), page says updated this week, read 17 Dec 2026). After planning and scenarios, test writing and building are well specified work.
- **Sonnet medium, not high, for routine work** (source). The effort page says Sonnet 5.5 should use medium for well-specified agentic coding and high for harder or longer work ([effort](https://platform.claude.com/docs/en/build-with-claude/effort), read 17 Dec 2026), and Anthropic's model notes say Sonnet 5.5 at low sometimes skips checking its work. So risky runs use high, and nothing uses low.
- **Opus medium where Opus is only a fixer** (source, needs measuring). Anthropic's default for Opus 5.5 is medium, and its notes say Opus 5.5 at medium matched or beat the previous Opus at high on agentic coding with about half the tokens (Anthropic's model notes in its Claude API reference, cached 3 Nov 2026; the effort page confirms medium is the default). workboy runs Opus at high everywhere today. I kept high where Opus writes or judges risky code and used medium for fixing. Brief 43's test should confirm this before you trust it.
- **Risky building stays on Sonnet high, with Opus for the risky packages** (guess, a change from today). Your current habit puts the whole implement stage on Opus for money work. The transcript on why workboy is slow judged much of the December run's Opus work routine and proposed Opus only for packages in risky areas; Opus on whole stages is why that run was 70% Opus. The lead agent already picks a model per package, so the risky part still gets Opus.
- **Opus for scenarios in risky runs** (guess). A scenario missed in a money or migration change is the most expensive kind of miss, because the tests and the review then follow the same blind spot. Scenarios are short, so Opus costs little here.
- **xhigh only for heavy planning** (source). The effort page describes xhigh as the level for long-running agentic and coding work, and for Fable it advises xhigh only where a gain is measured.
- **Haiku only for fixed jobs** (source and measured). Haiku 5.5 at low skips checks and stops early in long agent prompts (effort page). In your runs Haiku did the sweep and map well and failed the one implement step it was given.

## 5. The rules that move a run up or down

**Checkpoint 1, after the spec (reads only the header).** First match wins:

1. **Heavy** if kind is upgrade (for example a Laravel version upgrade), or size is XL, or 5 or more tables move, or a migration touches both landlord and tenant databases, or sync work comes with a migration. *Example: moving 11 tables into the central database is heavy on two counts (5 or more tables, and a migration across both databases).*
2. **Risky** if money, auth, permissions, migration or sync is yes.
3. **Light** if size is S, one area, and only one side (landlord or tenant). *Example: adding two filters to a report is light.*
4. Otherwise **standard**.

**Checkpoint 2, after building and the first checks (reads the real change).** It runs alone.

- **Up one tier**, and tell you, if any of these is true: the change is more than twice the size limit the header gave (S 200 lines, M 600, L 1,500); it touches a folder the risk map marks high-risk while the header said no risky area; migration files appear while the header said no migration; 10 or more tests fail after the first checks.
- **Down from standard to light** only if the change is under 150 lines, touches no high-risk folder, and the checks passed the first time.
- **Never down from risky or heavy.** That is your "never cheap in a risky area" rule.

**Weekly limit guard** (guess on the numbers; the logic follows your priority order):

- If 80% or more of the weekly limit is used and more than a day remains, light and standard runs lose their Opus escalation for that run. A risky or heavy run never steps down to save limit: it pauses and asks you.
- If less than 50% is used and less than a day remains, a standard run may use Opus for building and review, because unused limit is waste. Given section 2, this will rarely fire.

**Inside review.** Opus deep checks should run only on places a Sonnet reviewer flagged or the risk map marked high-risk, except in risky runs (every risky slice) and heavy runs (everything). Today they also run on keyword matches. Running the two deep checks side by side instead of one after the other would save about 6 minutes a round (worked out from the times in the slow-review transcript; brief 23 or 21 may cover this).

## 6. The machine-readable table

This is the table a checkpoint script in workboy would read. It is TOML, the format workboy already uses. Copy the block into its own file when you build the checkpoint.

```toml
# workboy routing table, version 1. Source: brief 90 results file, 17 Dec 2026.
# Read by a checkpoint script: checkpoint 1 after the spec, checkpoint 2 after the first build and checks.
# Models are workboy's aliases (haiku, sonnet, opus = Claude 5.5 models). Fable is never picked by this table.
version = 1
status = "draft until the owner confirms the picks in section 3 and briefs 10, 13, 43, 45 report"

[stage_map]            # rulebook stage -> stage names in pipelines/pms-feature.toml
planning     = []      # the interactive spec session before workboy starts
scenarios    = ["ledger-check"]
tests        = ["write-tests"]
building     = ["implement"]
fix-tests    = ["fix-checks", "fix-checks-2"]
review       = ["review"]
fix-findings = ["fix-review"]

[helpers]              # fixed small jobs, the same in every tier
harvest              = { model = "sonnet", effort = "medium" }
review-sweep         = { model = "haiku",  effort = "medium" }
review-map           = { model = "haiku",  effort = "medium" }
checkpoint-questions = { model = "haiku",  effort = "medium" }   # fixed-choice answers only

# ceiling = the strongest model a package or a failed step may move up to (workboy's `escalate`).
# rounds  = review passes allowed (review.max_visits); fix-findings gets rounds - 1.
# deep_check = when Opus looks again at single places: "flagged" = only places a Sonnet reviewer or the
#              risk map marked; "risky-slices" = also every slice in a risky folder; "all" = whole change.
[tiers.light]
planning     = { model = "opus",   effort = "medium" }
scenarios    = { model = "sonnet", effort = "medium" }
tests        = { model = "sonnet", effort = "medium", ceiling = "sonnet" }
building     = { model = "sonnet", effort = "medium", ceiling = "sonnet" }
fix-tests    = { model = "sonnet", effort = "medium", ceiling = "opus" }
review       = { model = "sonnet", effort = "medium", rounds = 2, deep_check = "flagged", ceiling = "opus" }
fix-findings = { model = "sonnet", effort = "medium", ceiling = "opus" }

[tiers.standard]
planning     = { model = "opus",   effort = "high" }
scenarios    = { model = "sonnet", effort = "high" }
tests        = { model = "sonnet", effort = "medium", ceiling = "opus" }
building     = { model = "sonnet", effort = "medium", ceiling = "opus" }
fix-tests    = { model = "sonnet", effort = "medium", ceiling = "opus" }
review       = { model = "sonnet", effort = "high",   rounds = 3, deep_check = "flagged", ceiling = "opus" }
fix-findings = { model = "sonnet", effort = "medium", ceiling = "opus" }

[tiers.risky]          # money, auth, permissions, migrations, sync
planning     = { model = "opus",   effort = "high" }
scenarios    = { model = "opus",   effort = "medium" }
tests        = { model = "sonnet", effort = "high",   ceiling = "opus" }
building     = { model = "sonnet", effort = "high",   ceiling = "opus" }
fix-tests    = { model = "sonnet", effort = "high",   ceiling = "opus" }
review       = { model = "sonnet", effort = "high",   rounds = 4, deep_check = "risky-slices", ceiling = "opus" }
fix-findings = { model = "opus",   effort = "medium", ceiling = "opus" }

[tiers.heavy]          # framework upgrades, moving tables between landlord and tenant databases, large sync work
planning     = { model = "opus",   effort = "xhigh" }
scenarios    = { model = "opus",   effort = "high" }
tests        = { model = "sonnet", effort = "high",   ceiling = "opus" }
building     = { model = "opus",   effort = "high",   ceiling = "opus" }
fix-tests    = { model = "opus",   effort = "medium", ceiling = "opus" }
review       = { model = "opus",   effort = "high",   rounds = 5, deep_check = "all" }
fix-findings = { model = "opus",   effort = "high",   ceiling = "opus" }

[packages]             # inside split stages (tests, building): the lead agent picks per package, capped by ceiling
default = "sonnet"
risky_package = "opus"          # a package touching a risky area or a high-risk folder, with a one-line reason
haiku_allowed_for = ["rename", "static-fix", "docs-update"]   # mechanical packages only

# Checkpoint 1: reads the header that planning writes at the end of the spec.
# Rules run top to bottom; the first match sets the tier; no match = "standard".
[[checkpoint1]]
tier = "heavy"
any = [ { kind = "upgrade" }, { size = "XL" }, { tables_min = 5 },
        { all = [ { migration = true }, { side = "both" } ] },
        { all = [ { sync = true }, { migration = true } ] } ]
[[checkpoint1]]
tier = "risky"
any = [ { money = true }, { auth = true }, { permissions = true }, { migration = true }, { sync = true } ]
[[checkpoint1]]
tier = "light"
all = [ { size_in = ["S"] }, { areas_max = 1 }, { side_not = "both" } ]

# Checkpoint 2: reads the real change after building and the first checks. Runs without asking.
# It may move a run up one tier (and says so), or move standard down to light. It never moves risky or heavy down.
[checkpoint2]
size_lines = { S = 200, M = 600, L = 1500 }      # changed lines; more than L counts as XL
up_if_lines_over_size_by = 2.0                   # diff more than twice the declared size's limit
up_if_risky_folder_not_declared = true           # a high-risk folder in the risk map was touched but the header said no
up_if_migration_files_not_declared = true
up_if_failing_tests_at_least = 10                # after the first checks
down_if_lines_under = 150                        # standard -> light, only with every condition below
down_requires = ["no_risky_folder", "checks_passed_first_time"]
notify_owner_on = ["up"]

[weekly_limit]         # reading of the Claude weekly limit when a stage starts
save_from_used_pct = 80          # and more than 24 h to reset: no Opus escalation in light/standard runs
risky_when_short = "pause"       # risky and heavy runs never step down to save limit; they pause and ask
spend_below_used_pct = 50        # and under 24 h to reset: standard building and review may use Opus
reset_hours = 24

[outside]              # other providers; off unless evidence and the owner say so
free_models = { role = "extra-reviewer", tiers = ["light", "standard"], never_in = ["money", "auth", "permissions", "migration", "sync"], status = "trial until briefs 13 and 43 report" }
openai = { role = "second-opinion", tiers = [], status = "off until brief 11 reports" }
fable = { status = "only when the owner picks it for a run" }
```

**How I tested it (measured, scratch only).** I wrote a small script outside the repo (standard Python only, nothing installed) that reads this table, a header and optional change numbers, and prints the tier, each stage's model and effort, and the `--set` flags for `pipelines/pms-feature.toml`. Results:

| Test case | Result |
|---|---|
| Two filters on a report (size S, one area, tenant only) | light |
| Money feature with a migration (size L) | risky |
| Framework upgrade | heavy |
| Move 11 tables, both databases | heavy |
| Two areas, size M, no risky flags | standard |
| Standard run whose change touched a high-risk folder | moved up to risky, with the reason |
| Light run whose change was 900 lines | moved up to standard |
| Standard run, 90 lines, checks passed first time | moved down to light |
| Risky run, 90 lines | stayed risky |
| Standard run, weekly limit 86% used, 70 hours to reset | Opus escalation off |
| Risky run, same limit reading | "pause and ask", no step down |
| Standard run, 30% used, 10 hours to reset | building and review on Opus |

I then loaded `pms-feature.toml` with the script's `--set` flags using workboy's own loader on a scratch copy of the code. workboy accepted every flag (the only errors were prompt and skill files that exist on your machine but not in the repo). It rejected the effort flags, as expected.

## 7. What workboy needs before it can follow this table

These are suggestions for you; I changed no workboy code.

1. **Effort per stage.** Add `effort` to the keys a stage and `--set` accept, and let a stage's effort win over the model's default in `resolve_model`. Without this, only the model column of the table can be applied, and Opus stays at high everywhere.
2. **The header.** The spec session writes the fixed header from section 3, and workboy refuses to start a run without it.
3. **Checkpoint 2.** After implement and the first checks, a small step counts changed lines, migration files and failing tests, and reads the high-risk folders from a folder-risk map, one per repo, as the routing brainstorm proposes. Until that map exists, it can borrow the review map's marking (`workboy review` already marks files with `risk: high`), run early. Haiku answers only the fixed-choice questions; the script looks up the table.
4. **Deep checks only on flagged places** in `workboy review`'s deep check, as section 5 says, and run side by side.
5. **Log the weekly limit** at the start and end of every stage. Then the weekly limit cost of each model per stage can be measured instead of guessed (brief 45's log fields).

## 8. OpenAI and free models: where the evidence is

The brief says to add these columns only where evidence supports them. It mostly doesn't yet.

- **Free models (via offload):** your November test of 8 hard cases had the best free model find 7.5 of 8 bugs, and the evidence log shows free models doing badly at finding files. That supports an extra reviewer on light and standard runs at most, and nothing else. Your own rule (`data/workflows/model-routing.md`) already keeps money, auth, permissions, migrations and the final review with Claude. Status in the table: trial, until briefs 13 and 43 report.
- **OpenAI:** your workflow notes use one OpenAI model as a hard-case second opinion at about $0.03 a task with no false alarms on that small test. Eight cases are too few to build a column on. Status: off until brief 11 reports.
- **Fable:** never picked by the table, per pick 4. Claude Code charges Fable to usage credits and, in `-p` runs, does so without asking ([model configuration](https://code.claude.com/docs/en/model-config), read 17 Dec 2026).

## 9. Which parts depend on the other briefs

| Brief | Parts of this report it may change |
|---|---|
| 10 (Claude model and effort per task) | every effort cell, above all Opus medium versus high, and whether any stage can run at low |
| 11 (OpenAI and Codex) | the OpenAI second-opinion status |
| 13 (cheap model shortlist) | the free-model status and which free model, if any |
| 43 (test plan for routing) | whether the Sonnet-by-default cells hold quality on your hard cases; the 80% and 50% limit thresholds |
| 45 (scoring table and log fields) | checkpoint 2's numbers (200/600/1,500 lines, 10 failing tests, 150 lines) and the weekly-limit logging |

## What to do next

1. Answer the six picks in section 3.
2. Allow the effort change in section 7, item 1. It is small and unlocks half the table.
3. Until the checkpoint exists, start runs by hand with the tier's `--set` flags. The script prints them; the two most useful are:
   - Standard (differs from today mainly in review on Sonnet with Opus only where needed): `--set review.model=sonnet --set review.escalate=opus` (the other standard cells match the pipeline's defaults).
   - Risky: `--set ledger-check.model=opus --set write-tests.model=sonnet --set implement.model=sonnet --set fix-checks.model=sonnet --set review.model=sonnet --set review.escalate=opus --set review.max_visits=4 --set fix-review.model=opus --set fix-review.max_visits=3` (the escalate flags already default to Opus).
4. When briefs 10, 13, 43 and 45 report, re-run the table against their numbers and drop the "draft" status.

## What I could not find

- How much of the weekly limit each model uses per stage. workboy's runs don't record limit readings, and interactive sessions overlap. Anthropic says only that Opus uses "meaningfully more" than Sonnet; it publishes no ratio.
- Whether Opus or Sonnet would have done the same steps better. Your runs gave Opus the harder work, so the finish rates in section 2 are not a fair comparison. Brief 43's test is the way to find out.
- `~/.claude/skills/offload/MAP.md`, which the brief names. It lives on your machine and is not in the repo.
- Real folder risk from git history. The main company repo is not in this workspace, so the high-risk folder list must come from the review map or your own list.

## Which other brief should know

- **10, 13, 43, 45:** section 9 lists the cells they decide.
- **21 (caching and session shape):** changing effort at the top level of a session throws away the prompt cache; Anthropic's per-message effort keeps it ([effort](https://platform.claude.com/docs/en/build-with-claude/effort), read 17 Dec 2026). If workboy ever resumes a session at a new effort, this matters.
- **23 (why tests are slow):** the review round timing in section 2 and the side-by-side deep checks.

## Sources

Vendor pages, all read on 17 Dec 2026:

- Anthropic, Pricing: https://platform.claude.com/docs/en/about-claude/pricing (Fable 5.2 $8/$40, Opus 5.5 $4/$20, Sonnet 5.5 $2/$10, Haiku 5.5 $0.10/$0.50 per million input/output tokens; these match workboy's `models.toml`).
- Anthropic, Effort: https://platform.claude.com/docs/en/build-with-claude/effort
- Anthropic, Choosing a model: https://platform.claude.com/docs/en/about-claude/models/choosing-a-model (no page date shown)
- Claude Code, Model configuration: https://code.claude.com/docs/en/model-config (Claude Code's default effort is medium for all four models; `CLAUDE_CODE_EFFORT_LEVEL` beats the `--effort` flag, which workboy uses, so a value set in your shell would override workboy)
- Claude Help Center, Models, usage and limits in Claude Code: https://support.claude.com/en/articles/14552983-models-usage-and-limits-in-claude-code (says "updated this week")
- Anthropic's model notes in its Claude API reference (cached 3 Nov 2026): Opus 5.5 at medium against the previous Opus at high; Sonnet 5.5 at medium against Sonnet 5 at high.

Your own data in this repo, read on 17 Dec 2026 at commit 0d2088a: `models.toml`, `pipelines/pms-feature.toml`, `engine.py`, `claude_adapter.py`, `review_stages.py`, `data/plans/stage-routing-brainstorm.md`, `data/history/2026-12-14-*.md`, `data/workflows/model-routing.md`, `data/run-logs/`, `data/model-lab/offload/` and `data/model-lab/usage/`.

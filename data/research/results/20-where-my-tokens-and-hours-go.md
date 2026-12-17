# 20. Where my tokens and hours go

> **Read this first**
> 1. In the 3 weeks to 6 Dec, Claude Code did about **$2,390** of work at API prices. Opus was 62% of it, subagents 52%, and one unattended Fable session alone was **$340** (14%), mostly because its 73 helper subagents also ran on Fable.
> 2. The biggest savings I can size are: keep helper subagents off Fable and Opus (about **$200 per 3 weeks**), move the mechanical task types to Sonnet (about **$120**), and run workboy's headless calls on the 5-minute cache (about **14% of workboy's cost**). Trimming start-up context matters less than the 27 Nov note thought: each 1,000 always-loaded tokens costs about **$10 per 3 weeks**.
> 3. Time is lost mostly to waiting, not to the model: in workboy's runs from 8 to 17 Dec, waiting for your answers took **17 h**, tests **9 h**, usage limits **4.7 h**. Across your three accounts, sessions sat at a usage limit for about **19 h** between 27 Nov and today.

Status: finished 2026-12-17. Written by Claude from the data in this repository. The 4 GB of session files on the laptop were not reachable, so every number that needs them comes from the script in this brief, run on the laptop (see "What to do next").

## How to read this

- **API prices / "$"**: what the same tokens would cost on Anthropic's pay-per-token API. Your subscription does not charge these dollars. They are used because they show where usage goes, and they line up with what drains the 5-hour and weekly limits (that link is not published, see "What couldn't be found out").
- **Main session**: the conversation you type into. **Subagent**: a helper session the main one starts (implementer, reviewer, general-purpose and so on).
- **Cache write / cache read**: Claude Code stores the conversation so far on Anthropic's side. Storing new text (a write) costs 1.25x the normal input price if it is kept 5 minutes, or 2x if kept 1 hour. Re-using stored text on the next turn (a read) costs 0.1x. Almost all the cost of a long session is writes and reads, not plain input.
- **Starting context**: everything loaded before your first message: Claude Code's own instructions, the tool list, the list of skills, CLAUDE.md files, MEMORY.md and the output style.
- Labels on each fact: **[measured]** = I computed it from files in this repo, **[source]** = a document says so (link and the date I checked it), **[guess]** = my estimate, with the reasoning.

## What data there was

| Data | Covers | What it holds |
|---|---|---|
| `data/model-lab/offload/ledger/items.jsonl` + `labels.jsonl` (work-ledger output) | 21 Oct to 6 Dec 2026, 1,369 sessions and subagent runs | cost per session or subagent run, model, agent type, project, task category |
| `data/model-lab/usage/mustafa-Latitude-7390/2026-1{1,2}.jsonl.gz` (status-line readings) | 27 Nov to 17 Dec 15:48, 202,261 readings | 5-hour and weekly limit % per account, every few seconds while a session is open |
| `data/run-logs/*` (workboy runs) | 8 to 17 Dec, 147 model calls; 96 of them (13 to 17 Dec) with full token records | per-call tokens, cost, model, effort, timings, events such as "usage limit" and "asks a question" |
| `~/.claude/projects` (raw transcripts) | not available here | needed for rereads, tool output sizes, exact start-up context and interactive waiting time |

The brief asked for "the last 3 weeks". The ledger stops on 6 Dec, so the cost breakdown below is **15 Nov to 6 Dec**. Limit readings and workboy runs go up to today.

## Q1. The breakdown, 15 Nov to 6 Dec

Total **$2,390** across 848 session and subagent runs [measured, from the ledger]. That is about $110 a day, but uneven: $893 before 27 Nov 15:00 (12.6 days, $71 a day) and $1,496 after (9.4 days, $159 a day). 2 Dec alone was $514.

**By model** (what each call ran on) [measured]

| Model | Cost | Share |
|---|---:|---:|
| Opus | $1,488 | 62% |
| Sonnet | $466 | 20% |
| Fable | $435 | 18% |
| Haiku | under $1 | 0% |

**Main session or subagent** [measured]

| | Cost | Share |
|---|---:|---:|
| Subagents | $1,246 | 52% |
| Main sessions | $1,144 | 48% |

Subagents were 38% before 27 Nov 15:00 and 61% after it. 27 Nov is when the "hand work to subagents" rule and the Haiku/Sonnet/Opus agents went into `~/.claude` (your memory note `agent-cost-system-plan`). Total spend per day also went up after that date, but the work mix changed too (two unattended Fable sessions, see Q3), so this does not prove the rule costs more. [measured shares; the cause is not known]

**By agent type** [measured]

| Agent type | Cost | Runs | Median per run |
|---|---:|---:|---:|
| main | $1,144 | 375 | $1.70 |
| general-purpose (built-in helper) | $610 | 159 | $2.68 |
| implementer-hard (Opus) | $238 | 37 | $5.05 |
| reviewer (repo's own) | $109 | 68 | $0.97 |
| code-reviewer (Opus) | $107 | 29 | $3.40 |
| researcher (Sonnet) | $64 | 85 | $0.73 |
| fork | $53 | 10 | $4.86 |
| implementer (Sonnet) | $47 | 45 | $0.78 |
| everything else | $18 | 70 | |

The built-in general-purpose helper is the biggest subagent cost. It ran on: Fable $276, Sonnet $183, Opus $151 [measured]. Split by date:

- Before 27 Nov: general-purpose helpers under an Opus main session ran on Opus ($150).
- After 27 Nov (when `CLAUDE_CODE_SUBAGENT_MODEL=sonnet` was set): helpers under Opus mains ran on Sonnet ($72), so the setting worked there. But helpers under **Fable** main sessions still ran on **Fable** ($276). [measured]

Why the setting did not apply under Fable is not known. Claude Code picks a subagent's model in this order: the model the main session passes when it starts the helper, then the agent file's `model:`, then `CLAUDE_CODE_SUBAGENT_MODEL`, then the main session's own model [source: [Subagents, "Choose a model"](https://code.claude.com/docs/en/sub-agents.md), checked 2026-12-17]. So either the Fable session passed a model itself, or it ran without your settings file (for example started from a script). One look at session `db8ef197` would tell (see "What to do next").

**By project** [measured]: pms $1,450 (61%), isupply $480 (20%), api-workspace $207 (9%), the Projects folder itself $113 (5%), everything else $139.

**By task category** (work-ledger's Haiku labels; subagents take their parent's label) [measured]

| Category | Cost | Share | Mostly on |
|---|---:|---:|---|
| pr-review | $430 | 18% | Opus $360 |
| money-logic | $423 | 18% | Opus $209, Fable $191 |
| pattern-feature | $194 | 8% | Opus $125 |
| other (mostly the unattended audit queue) | $166 | 7% | Fable $115 |
| bug-fix-known-cause | $139 | 6% | Opus $128 |
| docs-update | $128 | 5% | Sonnet $68, Opus $60 |
| migration | $126 | 5% | Opus $119 |
| prod-investigation | $125 | 5% | Opus $73 |
| code-locate | $113 | 5% | Sonnet $76 |
| the remaining 14 categories | $546 | 23% | |

**By effort**: the ledger does not record effort, and neither do the transcripts as far as I can tell. In workboy runs, where it is recorded: Opus at high effort $112 (73%), Sonnet at medium $38 (25%), Haiku $3 [measured]. Your `settings.json` sets effort to high for every model, and the agent files set their own (Opus agents high, Sonnet agents medium, Haiku agents low) [measured, from claude-config].

**What the money paid for** (cache writes, reads, output). The ledger does not split this. Two other measurements:

- Your 19 to 27 Nov baseline: writes 41%, reads 38%, output 21% [your memory note, made with agent-costs].
- Workboy headless calls, 13 to 17 Dec, from Claude Code's own exact token counts: 1-hour cache writes 49%, cache reads 32%, output 20%, plain input under 0.1%, 5-minute writes 0% [measured; my prices reproduce Claude Code's own cost figure to within 2%: $150.2 against $152.6].

### The ledger and agent-costs numbers are a little off

Both `agent-costs` and `work-ledger` (in claude-config) share two counting mistakes [measured, by reading the code]:

1. **They keep the first row of each response.** One API response is written as several rows with the same message id, and rows written before the response ends can carry a placeholder output count. Claude Code's own documentation says the per-step output numbers in the stream are placeholders [source: [Agent SDK, cost tracking](https://code.claude.com/docs/en/agent-sdk/cost-tracking), checked 2026-12-17]. In workboy's streams the first rows held 41 thousand output tokens against a true 2.19 million [measured]. Transcript files are better (the final row has the final count since Claude Code 2.1.98), but subagent transcripts were unreliable until 2.1.307 [source: claude-code issues [#84223](https://github.com/anthropics/claude-code/issues/84223), [#93620](https://github.com/anthropics/claude-code/issues/93620), [#100381](https://github.com/anthropics/claude-code/issues/100381), [#100830](https://github.com/anthropics/claude-code/issues/100830), checked 2026-12-17]. So **output is probably undercounted**, by an unknown amount. ccusage and claude-monitor both switched to "keep the final or largest row" [source: [ccusage](https://github.com/ryoppippi/ccusage) v20.1.3 of 2026-12-09, [Claude-Code-Usage-Monitor](https://github.com/Maciek-roboblog/Claude-Code-Usage-Monitor) v4.0.2 of 2026-12-16, checked 2026-12-17].
2. **They price every cache write at 2x input.** On a subscription, Claude Code keeps the main conversation 1 hour but subagents only 5 minutes (1.25x) [source: [Prompt caching in Claude Code](https://code.claude.com/docs/en/prompt-caching.md), checked 2026-12-17]. So **subagents are overstated**. If subagent writes are about 45% of subagent cost, the overstatement is about $210 of the $1,246, and the true subagent share is nearer 48% than 52% [guess].

Also small: Haiku 5.5 costs 5x more per token when one request's prompt is over 100K tokens, which both tools ignore, and agent-costs mixes UTC and local time when it picks the date window [measured, from the code].

The new script fixes all of these. Running it next to agent-costs on the same week shows how big mistake 1 really is.

## Q2. What is in the starting context

**Measured totals.**

- Interactive main session: about 68k tokens, subagent about 55k [your own measurement on 27 Nov, in memory note `agent-cost-system-plan`; I could not re-measure without the laptop].
- Workboy headless call (no MCP servers, your user CLAUDE.md left out, 5 to 7 tools): about **20k tokens before the task prompt** [measured: the smallest prompts, 5 to 8k characters, start at 22.3k to 22.8k tokens; the slope across 96 calls is about 2.4 characters per token for these code-heavy prompts]. Median first request including the task prompt: 48k.

**The pieces I can size from claude-config.** I used 2.8 characters per token for prose [measured calibration: the pms MEMORY.md is 17,601 characters and your 27 Nov note says 6.2k tokens; code-heavy text is nearer 2.4].

| Piece | Size | Loaded in | Notes |
|---|---:|---|---|
| `~/.claude/CLAUDE.md` | 15,158 chars, about 5.4k tokens | main, every subagent except finder, test-runner, Explore, Plan, web-fetch | [measured size; who loads it: source, [Subagents](https://code.claude.com/docs/en/sub-agents.md), checked 2026-12-17] |
| pms project CLAUDE.md (team file) | about 10.7k tokens | main and subagents in pms | [your 27 Nov note; file not in this repo] |
| pms MEMORY.md | 17,601 chars, 115 lines, about 6.3k tokens | main only | [measured] |
| api-workspace MEMORY.md | 3,229 chars, about 1.2k | main only | [measured] |
| "Easy Read" output style | 8,702 chars, about 3.1k | main **and workboy's headless calls** | [measured: every workboy stream's start-up record shows output style "Easy Read"] |
| Skills list | 62 to 64 skills listed in pms | main, headless calls | [measured from workboy start-up records]; the listing is capped at 1% of the context window [source: [Context window](https://code.claude.com/docs/en/context-window.md), checked 2026-12-17] |
| Agents list | 11 agents | main | [measured] |
| MCP tools (azure-devops, phpstorm) | names only until used | main | MCP tool search is on by default [source: [Context window](https://code.claude.com/docs/en/context-window.md), checked 2026-12-17] |
| Claude Code's own system prompt and built-in tools | the rest, roughly 10k to 20k | everywhere | [guess: what is left of the totals] |
| Skills when used | graphify 47.5k chars (about 17k tokens), humanizer 33.6k (about 12k) | when invoked | [measured sizes] |

`/context all` in a fresh session gives the exact split on the laptop [source: [Context window](https://code.claude.com/docs/en/context-window.md), checked 2026-12-17]. Brief 22 should use it.

**What start-up context costs.** Each extra 1,000 tokens loaded in every session and subagent cost about **$9.70 over the 3 weeks** [measured from the ledger's 32,729 turns and model mix: one write per run plus one cached read per turn]. So cutting 10k tokens everywhere would save about $100 per 3 weeks, about 4% [guess built on that measurement]. That is real but smaller than the 27 Nov note's "biggest untouched lever". Cache writes are large because conversations grow (tool output, file reads, long runs), not mainly because of the start.

## Q3. The 10 most expensive sessions (with their subagents), 15 Nov to 6 Dec

[measured from the ledger; "waste" is what the ledger can show. Rereads, huge tool outputs and cache rebuilds need the transcripts and the script.]

| # | Session | Cost | Of which subagents | What it was | What looks wasted |
|---:|---|---:|---:|---|---|
| 1 | db8ef197 (isupply, 2 Dec) | $340 | $292 (74 runs) | unattended audit queue, Fable main, 13 h | 73 general-purpose helpers on **Fable** ($255). On Sonnet they would have cost about a quarter. 14% of the 3 weeks in one night |
| 2 | 9f7c0531 (pms, 29 Nov) | $58 | $51 (5) | wallet fixes from a hand-off document | implementer-hard (Opus) $46; fits its job (money logic) |
| 3 | a401fdb5 (pms, 18 Nov) | $57 | $50 (7) | wallet sync safety fixes | one "fork" helper $46: a fork copies the whole parent conversation |
| 4 | e0bb351c (pms, 30 Nov) | $55 | $52 (10) | overnight build from a hand-off | Sonnet main, Opus implementer-hard $43 |
| 5 | 253e59c9 (api-workspace, 1 Dec) | $54 | $45 (31) | "continue building from prior session" | a restart (fresh context); 31 helpers |
| 6 | 77d7deb9 (isupply, 3 Dec) | $46 | $24 (7) | "continue audit queue" | a restart of #1, again Fable helpers ($20) |
| 7 | f7ea0706 (pms, 1 Dec) | $45 | $40 (7) | re-review of a pull request | second full review of the same pull request |
| 8 | 45d8bb1b (pms, 2 Dec) | $44 | $30 (9) | review and reply wording | implementer-hard (Opus, $23) used inside a review session |
| 9 | 4727c8ad (isupply, 2 Dec) | $43 | $35 (14) | design of an automated sync | design work; fits Opus |
| 10 | 424175fc (pms, 19 Nov) | $40 | $20 (3) | merge conflicts | merge-conflict is mechanical, ran on Opus |

The pattern: one unattended Fable session dwarfs the rest, then a long tail of $40 to $60 Opus sessions where the subagent bill is most of the cost.

**Opus or Fable on mechanical work** (docs-update, code-locate, static-fix, merge-conflict, pr-comment-post, test-run-triage, sql-report): $235 of the $433 spent on those categories ran on Opus or Fable [measured]. On Sonnet that would have been about $112, saving about **$123 per 3 weeks** [guess: Sonnet costs half of Opus and a quarter of Fable per token; assumes the labels are right and Sonnet does the job].

**Restarts in workboy** [measured, 96 calls]. 41% of workboy's $153 went to calls that a later call of the same stage replaced. Most of that is wanted (a second review round after fixes). Clear waste:

- Two calls ran until the usage limit cut them off ($4.70 and $5.60) and their work was thrown away; the stage started over in a new session.
- After an answer to a question, workboy resumed the old session twice but started fresh once.

Brief 24 covers workboy, so this is only flagged here.

## Q4. Where the clock time went

**Usage limits, all sessions, 27 Nov to 17 Dec** [measured from status-line readings; counts only time a session was open, gaps between readings capped at 15 minutes]

| Account | Session time | At a limit (5-hour or weekly) | Worst days, minutes at a limit |
|---|---:|---:|---|
| max | 250 h | 9.9 h | 3 Dec 261, 17 Dec 237, 10 Dec 45 |
| team | 77 h | 4.1 h | 8 Dec 95, 29 Nov 77 |
| personal | 50 h | 4.6 h (2.4 h at the 5-hour limit, 2.2 h at the weekly one) | 1 Dec 268 |

Weekly peaks: max 92%, 98%, 96 to 97%; personal 100% then 24%; team 100%, 44%, 99% [measured]. So all three accounts get near or to their weekly limit most weeks. Which account a reading belongs to is uncertain around 09:00 when the max and personal weeks both reset.

**Workboy runs, 8 to 17 Dec** (9 runs that did anything, 89 h from start to finish added together; 147 model calls) [measured]

| Waiting on | Time |
|---|---:|
| your answers to its questions | 17.0 h |
| the model working (inside calls) | 17.5 h, of which the API itself 8.5 h |
| tests run by the agent inside a call (13 to 17 Dec only) | 4.3 h |
| tests run by workboy between calls | 4.8 h |
| usage limit pauses | 4.7 h |
| git and containers | 0.7 h |

Most of the rest of the 89 h is parked time (one isupply-mail run sat 38 h) (over budget, blocked, waiting for a resume). Tests are about 9 h, so brief 23 (slow pms tests) is worth doing. No extra money was spent at the limits: the stream records show paid overflow is switched off for the organisation ("overage rejected") [measured].

**Interactive sessions**: waiting for your replies and for tests in normal sessions needs the transcripts. The script reports it (tests, other commands, subagents, your replies under and over 30 minutes, usage-limit hours).

## Ranked savings

Sizes are per 3 weeks at the 15 Nov to 6 Dec rate ($2,390), unless said otherwise. They overlap a little.

| # | Change | Size | Confidence |
|---:|---|---:|---|
| 1 | Stop general-purpose helpers inheriting Fable (and Opus). First find out why `CLAUDE_CODE_SUBAGENT_MODEL=sonnet` did not apply in session db8ef197, then either tell main sessions to pass `model: sonnet` when they start a helper, or give unattended prompts a named Sonnet agent | about $200 (8%) if unattended Fable nights recur | high for the measured $276; medium that Sonnet does that audit work well enough |
| 2 | Route the mechanical categories (docs-update, code-locate, static-fix, merge-conflict, pr-comment-post, test-run-triage, sql-report) to Sonnet or the Haiku agents | about $120 (5%) | medium: depends on label accuracy |
| 3 | Workboy headless calls: use the 5-minute cache (`FORCE_PROMPT_CACHING_5M=1` in the environment of `claude -p` [source: [Prompt caching in Claude Code](https://code.claude.com/docs/en/prompt-caching.md), checked 2026-12-17]). Only 8 of 1,872 gaps between requests were over 5 minutes | about 14% of workboy's cost ($22 of $153 over 13 to 17 Dec) | high on dollars [measured by re-pricing every request]; unknown on the subscription limit |
| 4 | Trim always-loaded context: leave the Easy Read style out of headless calls, move rarely-needed parts of `~/.claude/CLAUDE.md` into skills, slim the pms CLAUDE.md and MEMORY.md | about $10 per 1k tokens removed; 10k removed is about $100 (4%) | high on the rate, the amount removable is brief 22's job |
| 5 | Workboy: resume the session after a usage-limit stop or an answer instead of starting over | about 7% of workboy's cost | medium; brief 24 |
| 6 | Fix agent-costs and work-ledger counting (or replace them with the new script) | no direct saving; the subagent share is overstated by about 4 points today | high |
| 7 | Use "fork" helpers sparingly: one fork cost $46 because it copies the whole parent conversation | small, about $50 | medium |

Not on the list on purpose: lowering effort. The data has no effort column for interactive work, so there is nothing to size. Brief 10 covers effort.

## The monthly script

`20-where-my-tokens-and-hours-go.py`, next to this file. Python 3.9 or newer, standard library only, reads local files and sends nothing anywhere.

```
python3 data/research/results/20-where-my-tokens-and-hours-go.py --month 2026-12 --out ~/usage-2026-12.md
python3 data/research/results/20-where-my-tokens-and-hours-go.py --days 21 \
    --usage ~/.local/state/claude-usage/usage.jsonl --labels ~/.local/share/offload/ledger/labels.jsonl
python3 data/research/results/20-where-my-tokens-and-hours-go.py --selftest
```

What it reports: cost by part (writes 5m and 1h, reads, output, input), by main or subagent, agent type, model, project, task category (if labels exist), category and model, and effort where recorded; starting context per main session and per agent type (median, smallest, largest); the 10 costliest sessions with waste signals (the same file section read again, tool output over 40k characters, cache rebuilt after a pause, compaction, usage-limit hits, API errors, interruptions, Opus or Fable on a mechanical category); and clock time (tests, other commands, waiting on subagents, waiting for your reply, hours at a usage limit).

How it was tested [measured]: the self-test builds a made-up session with a response split over three rows, a 5-minute subagent on Haiku's long-prompt price, a slow test command and an expired cache, and checks every number. It also ran on the 91 workboy streams turned into transcript shape (under 1 second) and on the real status-line readings, where it gives the same limit hours as above. It has not run on real `~/.claude/projects` files, which is the first thing to do.

## What to do next

1. On the laptop, run `--selftest`, then `--days 30` and `agent-costs 30` side by side. The output-token difference shows how far the old numbers were off.
2. Open session db8ef197 (`cs db8ef197`) and look at one Agent tool call: if it passes `"model"`, the Fable main chose Fable for its helpers; if not, that run did not load `settings.json`. Then apply saving 1.
3. Set `FORCE_PROMPT_CACHING_5M=1` for workboy's `claude -p` calls on one run and compare that run's limit use with a similar run (brief 24).
4. Run `/context all` in a fresh pms session and hand the numbers to brief 22.
5. Add the script to the monthly routine (for example the first working day of each month), and keep its reports in `data/ledger/`.

## What couldn't be found out

- **Anything that needs the raw transcripts**: rereads, tool output sizes, cache rebuilds, interactive waiting time, exact start-up context per agent type, and the true size of the output undercount. The laptop was not connected, and I did not create test transcripts by running Claude, because that would use your limits.
- **How dollars map to the 5-hour and weekly limits.** Anthropic does not publish a formula; the docs say limits are shared across models and that cached reads count at the cached rate. A rough reading of workboy's limit events suggests one account's week holds at least $190 to $630 of API-price work, but other sessions on the same account moved the meter at the same time, so this is a lower bound and per account it is unclear [guess].
- **Whether the 5-minute cache saves limit, not just dollars** (saving 3).
- **Effort per interactive session**: not recorded in the data I had.
- **Why general-purpose helpers ran on Fable** after `CLAUDE_CODE_SUBAGENT_MODEL=sonnet` was set (see next step 2). Also unchecked: whether a user agent file named `general-purpose` would replace the built-in one.
- The ledger's task labels come from Haiku and were not checked by hand.

## Which other briefs should know

- **21 caching and session shape**: 1-hour writes are 49% of workboy cost; 5-minute caching for headless calls; cache rebuilds after pauses.
- **22 context minimisation**: the start-up pieces above, and the $10 per 1k tokens rate.
- **23 slow pms tests**: about 9 h of test time in workboy runs between 8 and 17 Dec.
- **24 workboy slow and costly**: restarts after limits and answers, 17 h waiting for answers, 5-minute cache.
- **33 unattended runs**: the $340 Fable night.
- **55 audit of my instructions**: `~/.claude/CLAUDE.md` is about 5.4k tokens and loads in nearly every subagent.
- **91 workflow redesign**: subagents rose from 38% to 61% of spend after 27 Nov; check whether that bought anything.
- **62 what leaves my machine**: on 17 Dec GitHub showed both the workboy repository and claude-config as public, while workboy's CLAUDE.md says data/ holds company code and must stay private.

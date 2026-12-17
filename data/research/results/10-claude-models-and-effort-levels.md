Status: done (17 Dec 2026)

# Claude models and effort levels: what each is really good for

Brief 10. Researched and written on 17 Dec 2026. Every web page below was read on 17 Dec 2026 unless a different date is given. "Measured" means I computed it from your own files in `data/`. "Source says" means a page says it, with its link and date. "Guess" means my own judgement.

> **Read this first**
> 1. Keep Opus 5.5 for money, auth, permissions, migrations, sync and review, at **high** (never low: on Anthropic's own bug-hunting test, Opus at low found far fewer planted bugs than Sonnet). For the rest, **Sonnet 5.5 at high is as good as Opus 5.5 at low for coding at the same price**, and Sonnet at **medium** loses 7 to 15 points, so `sonnet = medium` in `models.toml` is the weakest default you have.
> 2. Your Max 5x account gives about **$12 of list-price Opus/Sonnet use per 1% of its weekly limit** (about $1,200 a week). Fable burns it about **1.7 times faster per dollar** (about $7 per 1%). Anthropic publishes no per-model rate, so this is measured from your own usage and cost logs (one machine, 30 Nov to 6 Dec).
> 3. Effort mostly decides how much the model checks its own work. Use it per step: default effort for most steps, high where a missed edge case is costly, and a re-run at high when a cheaper run fails its tests (Anthropic: same pass rate, about 40% cheaper than running everything at high). `max` is almost never worth it.

---

## 1. The models today (question 1)

Source says: [Models overview](https://platform.claude.com/docs/en/about-claude/models/overview), [Pricing](https://platform.claude.com/docs/en/about-claude/pricing), [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching), all read 17 Dec 2026.

Prices are US dollars per million tokens. "Cache write" is what it costs to store a prompt prefix for reuse: 5 minutes or 1 hour. "Cache read" is the price of reusing it.

| Model | Input | Output | Cache write 5 min | Cache write 1 hour | Cache read | Context | Max output | API default effort | Anthropic's one-line description |
|---|---|---|---|---|---|---|---|---|---|
| Fable 5.2 | 8 | 40 | 10 | 16 | 0.20 | 1M | 128K | high | "demanding reasoning and long-horizon agentic work" |
| Opus 5.5 | 4 | 20 | 5 | 8 | 0.20 | 1M | 128K | medium | "long-running agentic coding and knowledge work"; "most workloads start" here |
| Sonnet 5.5 | 2 | 10 | 2.50 | 4 | 0.10 | 1M | 128K | high | "best combination of speed and intelligence" |
| Haiku 5.5, prompt up to 100K tokens | 0.10 | 0.50 | 0.125 | 0.20 | 0.01 | 1M | 128K | medium | "high-volume, latency-sensitive tasks such as classification, extraction, and routing" |
| Haiku 5.5, prompt over 100K tokens | 0.50 | 2.50 | 0.625 | 1 | 0.05 | | | | the whole request is charged at this rate, output too |

Your notes from 27 Nov are right: Opus 5.5 is $4/$20 and Haiku 5.5 is $0.10/$0.50. They leave out Haiku's second price band.

Other facts that matter for you:

- **Thinking is on by default on all four.** It is "adaptive": the model decides how much to think, and effort is the main control. Thinking tokens are billed as output. (Sonnet 5.5 can skip up-front thinking with a special setting at high effort or below; Claude Code does not use it for your steps.) Source: [Adaptive thinking](https://platform.claude.com/docs/en/build-with-claude/adaptive-thinking).
- **Claude Code uses a different default effort from the API.** In Claude Code all four models default to **medium**; on the API, Fable and Sonnet default to high. Source: [Claude Code model configuration](https://code.claude.com/docs/en/model-config), section "Adjust effort level". This matters because workboy's Haiku steps send no `--effort`, so they run at medium.
- **Claude Code compacts a conversation at about 367K tokens** on these 1M-context models unless you change it with `/autocompact`. Source: same page, "Compaction near 400K on a 1M model".
- **Cache writes in `claude -p` runs on a subscription use the 1-hour cache**, which costs 2 times the input price instead of 1.25 times. You can switch with `CLAUDE_CODE_PROMPT_CACHE_TTL=5m`. Source: [Claude Code prompt caching](https://code.claude.com/docs/en/prompt-caching), "Which TTL each request gets".
- **Changing effort mid-session keeps the cache** on Fable 5.1 and later, Opus 5.5, Sonnet 5.5 and Haiku 5.5. **Changing model does not**: the next request re-reads the whole conversation at full price. Source: same page.
- **The smallest prompt that can be cached is 512 tokens** on all four. Source: [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching), "Cache limitations".
- **Fast mode** (same model, up to 2.5 times faster output) costs $8/$40 on Opus 5.5 and $16/$80 on Fable 5.2. Source: [Pricing](https://platform.claude.com/docs/en/about-claude/pricing).
- **Fable on your plans.** On Max, Ultra and premium Team seats, Fable can use up to 50% of the weekly limit "at no extra cost". On Pro and standard Team seats it runs on paid usage credits from the start. Source: [Claude Fable models on your plan](https://support.claude.com/en/articles/15424964), dated 9 Nov 2026. In `claude -p` runs Claude Code bills Fable to usage credits without asking when your plan sends it there. Source: [Claude Code model configuration](https://code.claude.com/docs/en/model-config), "Fable and usage credits".
- **The earliest retirement dates** are September to November 2027 for all four. Source: [Models overview](https://platform.claude.com/docs/en/about-claude/models/overview).

### What I found in your setup

Measured from `models.toml` and the run logs in `data/run-logs/` (13 runs on 13 and 14 Dec; 147 Claude calls logged, 91 of them with full usage records, which are the ones used here):

- `models.toml` prices match the official ones, but **Haiku's over-100K price band is not modelled**. In 10 of your 12 logged Haiku calls the prompt passed 100K tokens (the largest was 924K). Claude Code's own cost for those calls was **2 to 8 times** what the low band would give. In money it is small: the 12 calls cost $3.20 in total, 2% of the cost of the 91 calls. One review-sweep call stopped at its $0.50 budget because of it.
- **Opus was 70% of the cost of your most expensive logged feature run** ($92.90 in total), as you said. Across the 91 calls ($152.58) Opus was 73% of the cost, Sonnet 25% and Haiku 2%.
- **In Opus calls, output (including thinking) was only 19% of the cost.** Cache writes were 45% and cache reads 36%. In Sonnet calls the split was 24% output, 54% writes and 22% reads. So effort changes only part of the bill directly. It works mostly by changing how many turns and tool calls a step takes, which drives the cache costs.
- Thinking was 46% of Opus output tokens at high, 28% of Sonnet output tokens at medium and 65% of Haiku output tokens at Claude Code's default medium.

---

## 2. What effort changes (question 2)

### What effort is

Source says: [Effort](https://platform.claude.com/docs/en/build-with-claude/effort), read 17 Dec 2026. Effort sets how many output tokens the model spends overall: thinking, text and tool calls. Lower effort means fewer and terser tool calls as well as less thinking. The scale is set per model, so "high" on Haiku is not "high" on Opus.

Source says: [Using Claude Code: Spending your effort](https://claude.dev/blog/spending-your-effort/), Anthropic engineering blog, 25 Sep 2026. Effort mainly changes **how much the model checks its own work and tests edge cases**. On Terminal-Bench 3.0 with Fable 5.1, failures from "missed a case" fell from 59 to 24 out of 370 attempts between low and max, but higher effort did not help when the model had picked the wrong approach. The gain from effort was largest on security (64% to 87%) and hardware (34% to 75%), and smallest on general software (43% to 56%) and operations tasks (12% to 22%). Median tokens per attempt went from 73K at low to 222K at max.

### Effort against quality, tokens and waiting time

Source says: Artificial Analysis, read 17 Dec 2026: its [Anthropic models page](https://artificialanalysis.ai/providers/anthropic) and the per-model pages it links to, plus its launch articles on [Opus 5.5](https://artificialanalysis.ai/articles/claude-opus-5-5) (22 Sep 2026) and [Sonnet 5.5](https://artificialanalysis.ai/articles/claude-sonnet-5-5) (28 Sep 2026). The "Intelligence Index" is their mixed score across reasoning, knowledge, coding and agent tests. Higher is better. "First answer" is the wait in seconds before the model starts writing its answer.

| Model | Effort | Index | Output tokens per task | First answer (s) | Output cost per task (my sum: tokens × output price) |
|---|---|---|---|---|---|
| Fable 5.2 | low | 54 | 36K | 10 | $1.44 |
| Fable 5.2 | medium | 56 | 43K | 12 | $1.72 |
| Fable 5.2 | high | 62 | 98K | 33 | $3.91 |
| Fable 5.2 | xhigh | 62 | 162K | 91 | $6.48 |
| Fable 5.2 | max | 65 | 274K | 303 | $10.96 |
| Opus 5.5 | low | 35 | 19K | 7 | $0.38 |
| Opus 5.5 | medium | 48 | 44K | 18 | $0.88 |
| Opus 5.5 | high | 52 | 60K | 39 | $1.20 |
| Opus 5.5 | xhigh | 58 | 103K | 95 | $2.06 |
| Opus 5.5 | max | 59 | 173K | 384 | $3.46 |
| Sonnet 5.5 | low | 26 | 21K | 6 | $0.21 |
| Sonnet 5.5 | medium | 31 | 31K | 7 | $0.31 |
| Sonnet 5.5 | high | 41 | 58K | 11 | $0.58 |
| Sonnet 5.5 | xhigh | 50 | 122K | 41 | $1.22 |
| Sonnet 5.5 | max | 55 | 285K | 270 | $2.85 |
| Haiku 5.5 | low | 19 | 28K | 9 | $0.01 |
| Haiku 5.5 | medium | 25 | 53K | 11 | $0.03 |
| Haiku 5.5 | high | 30 | 88K | 25 | $0.04 |
| Haiku 5.5 | xhigh | 35 | 136K | 58 | $0.07 |
| Haiku 5.5 | max | 37 | 226K | 225 | $0.11 or more (long prompts hit the higher band) |

The output cost column leaves out input and cache costs, so it shows the effort effect, not a full bill. Artificial Analysis's own article on Sonnet 5.5 (28 Sep 2026) gives Sonnet at max as 56 points and 193K tokens; the model page I read today says 55 and 285K. I used the page.

### Coding results from Anthropic

Source says: [Optimizing for cost and intelligence](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence), read 17 Dec 2026. Runs were in September and October 2026. These are Anthropic's own measurements, and most are single runs.

| Test | Model and effort | Result | Cost |
|---|---|---|---|
| SWE-bench Pro (real repository bug fixes, 478 problems) | Sonnet 5.5 high | 87.6% solved | $0.11 per solved task |
| same | Opus 5.5 low | 87.4% | $0.12 |
| same | Opus 5.5 medium | 92.8% | $0.21 |
| same | Opus 5.5 high | 95.3% | $0.29 |
| same | Opus 5.5 xhigh | 96.7% | $0.74 |
| same | Opus 5.5 low, then failures re-run at high | about 97% | about $0.17 |
| Anthropic's 370 internal repository tasks, graded by each repository's own tests | Sonnet 5.5 medium | 62.7% | $0.16 per attempt |
| same | Sonnet 5.5 high | 77.8% | $0.33 |
| same | Opus 5.5 low | 74.8% | $0.35 |
| same | Opus 5.5 medium | 86.6% | $0.84 |
| same | Opus 5.5 high | 88.4% | $1.38 |
| same | Opus 5.5 xhigh | 91.1% | $4.11 |
| Finding 130 planted bugs in a large codebase (score 0 to 1, higher finds more with fewer false alarms) | Haiku 5.5 | 0.577 | $25 per run |
| same | Sonnet 5.5 | 0.760 | $103 |
| same | Opus 5.5 low | **0.489** | $38 |
| same | Opus 5.5 medium | 0.827 | $200 |
| same | Opus 5.5 high | 0.850 | $236 |
| same | Fable 5.2 low / medium / high | 0.866 / 0.877 / 0.909 | $357 / $378 / $563 |
| same | Opus 5.5 leading Haiku 5.5 helpers | 0.677 | $47 |
| same | Opus 5.5 leading Sonnet 5.5 helpers | 0.831 | $139 |

The same page also says:

- Giving Opus 5.5 at medium Haiku 5.5 helpers on coding cut the cost by 32% and the pass rate by about 4 points, "about what" lowering effort does. So lower effort first, before adding a cheaper helper model.
- On Opus 5.5, an output cap of 16,384 tokens per turn ended 25% of attempts (57.6% solved against 75.6% at 64,000). Leave Claude Code's default output cap alone.
- Opus 5.5 at its default (medium) solved about as many SWE-bench Pro problems as Opus 5 at its default (high), 92.8% against 91.9%, for 78% less per solved task.

### Is a cheaper model at high effort ever better than a stronger one at low effort?

Yes, sometimes, and it depends on the kind of work.

- **Coding with tests: Sonnet 5.5 at high is as good as Opus 5.5 at low, at the same price.** It matches on SWE-bench Pro (87.6% against 87.4%) and is slightly ahead on Anthropic's internal tasks (77.8% against 74.8%). Source: Anthropic, above.
- **Bug-hunting and review: Opus at low is clearly worse than Sonnet at its default.** It scores 0.489 against 0.760. Low effort makes Opus skip checking. Source: Anthropic, above.
- **General reasoning: Haiku at max scores about the same as Opus at low** (37 against 35) for about a third of the output cost, but it takes about 225 seconds to start answering against 7. Source: Artificial Analysis, above. Guess: for your workflow, where your time comes first, that trade is bad.
- **The other way round, a stronger model at low beating a weaker one at high:** Fable 5.2 at low (54 points) beats Opus at high (52) on Artificial Analysis for a similar output cost. On Anthropic's coding tests, Opus at high beats Fable 5.2 at low (95.5% against 94.6% on SWE-bench Pro) and costs less per solved task ($0.30 against $0.39). Source: Anthropic cost page, runs on 463 problems.
- **Gains above xhigh are small:** Opus max is 1 point above xhigh for 1.7 times the tokens and 4 times the wait. Independent testers report max runs that think for 20 minutes or more and return nothing. Source: [The New Stack, 26 Sep 2026](https://thenewstack.io/claude-opus-5-5-vs-opus-5/) (Opus 5.5 at default effort ran 19 minutes on one puzzle and returned no answer); `data/research/model-reputation-2026-12-06.md` has more reports of this.

---

## 3. Token prices against your subscription limit (question 3)

### What Anthropic publishes

Source says ([How do usage and length limits work?](https://support.claude.com/en/articles/11647753); [Use Claude Code with your Pro, Max, or Ultra plan](https://support.claude.com/en/articles/11145838); [What is the Max plan?](https://support.claude.com/en/articles/11049741); [Models, usage, and limits in Claude Code](https://support.claude.com/en/articles/14552983); all read 17 Dec 2026, none shows an exact update date):

- Usage depends on "which Claude model you're chatting with, and the effort level you've selected", conversation length, tools, and so on. Higher effort "uses more tokens".
- Claude, Claude Code and Claude Desktop share one limit. There is a 5-hour limit and a weekly limit. Max is "five times the Pro plan's usage every five hours and every week".
- Opus "uses meaningfully more of your quota" and costs "several times more per turn" than Sonnet. Fable uses the weekly limit "faster than other Claude models".
- **No page gives a number per model or per token.** I found none from Anthropic.

### What I measured on your accounts

Method: `data/model-lab/usage/` holds your limit readings, a reading every few seconds while Claude Code ran (202,261 readings, 27 Nov to 17 Dec). `data/model-lab/offload/ledger/items.jsonl` holds the list-price cost of each session by model family (up to 6 Dec). I joined them by session id, spread each session's cost evenly over its run time, and compared how much each account's weekly percentage rose with the money spent in the same 6-hour and 12-hour windows. I fitted the rise against spend with a straight line and checked it with 2,000 resamples. Only the Max 5x account had session ids in its readings for the overlapping days (30 Nov to 6 Dec: its weekly figure rose 111 points while $1,100 of list-price use was logged against it: $538 Opus, $215 Sonnet, $347 Fable).

| Account | What was used | List-price spend per 1% of the **weekly** limit | per 1% of the **5-hour** limit | Full week, at list price |
|---|---|---|---|---|
| Max 5x | Opus + Sonnet (mostly Opus) | **$11 to $13** (90% range $10.40 to $14.00) | $1.80 to $2.00 | about $1,200 |
| Max 5x | Fable 5.2 | **$6.80 to $7.10** (90% range $5.70 to $7.80) | about $1.10 | about $700 if a whole week were Fable (but Fable is capped at 50% of the week) |
| Team seat + personal account together | Opus + Sonnet | about $2.60 per point per account, if the two limits are the same size | not measured | about $260 each |

What this means:

- **Fable 5.2 uses your Max weekly limit about 1.7 times faster per list-price dollar than Opus/Sonnet.** Its tokens also cost twice Opus's, so per token Fable draws roughly 3.5 times what Opus does. Use Fable only where it earns that.
- **I could not separate Opus from Sonnet.** You always used them together in similar shares, so the line fit could not tell them apart (Sonnet's estimate swung from $8.70 to $31.50 per point). Guess: since Sonnet's token prices are exactly half of Opus's, each Sonnet token probably costs about half the limit an Opus token does.
- The full 5-hour window is about $190 of list-price use, so a full week is about 6.3 full 5-hour windows.
- About $260 a week on the other accounts fits a Pro-sized limit, since Max 5x is five times Pro. Guess: the team seat may be a standard seat of similar size. Brief 17 should check this.

Limits of this measurement: one machine; costs are at list price as your ledger computes them; any use not in the ledger (claude.ai chat, another machine) would make Opus/Sonnet look more expensive than it is, though the fitted line's starting value was near zero (minus 0.4 points per 6-hour window), which suggests little was missing; the Fable figure rests on about 18 hours of use on 2 and 3 Dec. Anthropic may change limits at any time; it says so on the same pages.

---

## 4. What Anthropic recommends for each model (question 4)

Source says: [Choosing the right model](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model), [Effort](https://platform.claude.com/docs/en/build-with-claude/effort), [Claude Code model configuration](https://code.claude.com/docs/en/model-config), [Choosing a Claude model and effort level in Claude Code](https://claude.com/blog/claude-model-and-effort-level-in-claude-code) (blog, 7 Jul 2026), [Spending your effort](https://claude.dev/blog/spending-your-effort/) (blog, 25 Sep 2026). Read 17 Dec 2026.

| Model | Anthropic says use it for | Effort advice from Anthropic |
|---|---|---|
| Fable 5.2 | Sessions that run for hours, deep research, ambiguous problems: root-cause investigations, outage debugging, architecture decisions. "Describe the outcome, not the steps." Move up to it only if Opus at xhigh or max still falls short. | Start at high on the API. Use xhigh only where you have measured a gain, and max rarely. |
| Opus 5.5 | The starting point for most coding and complex multi-step work: long autonomous coding, large refactors, complex systems engineering. | Start at medium. Raise it for work where checking matters. Give it a large output cap at xhigh and max. |
| Sonnet 5.5 | "Lighter, well-scoped tasks": bug fixes, targeted code generation, agentic tool use. | High is the API default. For agentic coding, start at medium for well-specified tasks and use high for harder or longer ones. Use xhigh or max only where tests show a gain. |
| Haiku 5.5 | High-volume, low-latency work whose output you can check: classification, extraction, routing, helper agents, quick lookups, simple edits. | Medium, agentic coding included. Low for chat and short tool tasks; at low it may skip a search or a check in long agent prompts. High for longer agent tasks and strict instruction following. |

Effort levels in Claude Code, in Anthropic's words: **low** for "quick exchanges where you review each result" (brainstorm, sketch, rename); **medium** for "day-to-day engineering work with a clear scope, such as implementing a new feature"; **high** for "work where verification matters or edge cases are likely, such as fixing a bug in an existing codebase"; **max** for hard problems you want solved without you, though it "may show diminishing returns and is prone to overthinking". The blog's loop for new features: have Claude interview you for a spec, build and iterate at low, then verify and test at high.

---

## 5. The table you asked for: model and effort against task type

Rows marked **(opinion)** have no measurement on that kind of task. They rest on Anthropic's advice and my judgement. The other rows rest on the measurements above, though none of them was run on your code. The workboy category names are the ones in `models.toml`.

| Task type (workboy categories) | Use | Evidence | Today in `models.toml` |
|---|---|---|---|
| Find code, explain a log, sort test output (`code-locate`, `log-explain`, `test-run-triage`) | Haiku 5.5, medium. Keep the prompt under 100K tokens. | Anthropic's suggested use for Haiku. Haiku scored 85% on hard science questions against 91% for Opus and Sonnet, at about a twentieth of Opus's cost per right answer (Anthropic cost page). On your own 8-case bug bench (27 Nov) it found 7 bugs and partly found 1, but raised 12 false alarms, at $0.006 a task (measured, your 27 Nov bench in `data/model-lab/offload/bench-results/`). | Haiku with no effort set, which means medium in Claude Code. Fine. |
| First-pass review sweep and change map (`sweep`, `change-map`) | Haiku 5.5, medium, as a first filter only, with a stronger reviewer after it. | On bug-hunting, Haiku 0.577 against Sonnet 0.760 and Opus at medium 0.827; Opus leading Haiku helpers scored 0.677, worse than Opus alone (Anthropic cost page). Your Haiku sweeps often passed 100K-token prompts (measured). | Haiku. Fine as long as a Sonnet or Opus reviewer always follows. |
| Mechanical refactors, docs, static-analysis fixes, tooling (`refactor-mechanical`, `docs-update`, `static-fix`, `tooling-meta`) | Sonnet 5.5, medium. | **(opinion)** Anthropic advises medium for well-specified work. No test measures these task types. | Sonnet medium. Keep. |
| Writing tests, features that copy an existing pattern (`test-write`, `pattern-feature`) | Sonnet 5.5, high, or medium with a re-run at high when the tests fail. | Sonnet at medium was 15 points lower than high on Anthropic's 370 repository tasks (62.7% against 77.8%) and about 7 points lower on SWE-bench Pro, at about half the cost. | Sonnet medium. **Change to high, or add the re-run.** |
| Bug fix with a known cause, merge conflicts (`bug-fix-known-cause`, `merge-conflict`) | Sonnet 5.5, high. | Anthropic's effort table names "fixing a bug in an existing codebase" as high-effort work. Sonnet high equals Opus low on coding at the same cost (Anthropic cost page). | Sonnet medium. **Change to high.** |
| Money logic, auth and permissions, migrations, concurrency and sync (`money-logic`, `auth-permissions`, `migration`, `concurrency-sync`) | Opus 5.5, high. Use xhigh only for a re-run after a failure. | Opus high beats medium by 1.8 to 2.5 points on coding (88.4% against 86.6%; 95.3% against 92.8%). Higher effort cuts missed edge cases more than anything else (Anthropic blog, 25 Sep). xhigh adds 2.7 points for about 3 times the cost. | Opus high. Keep. |
| PR review, deep checks (`pr-review`, `deep-check`) | Opus 5.5, high. **Never low.** Fable 5.2 at medium only for the riskiest changes, if limit allows. | Opus on bug-hunting: low 0.489, medium 0.827, high 0.850; Fable 5.2: 0.877 at medium for 1.6 times the cost of Opus high (Anthropic cost page). Fable burns your weekly limit about 1.7 times faster per dollar (measured). | Opus high. Keep. |
| Design decisions, unclear problems, root causes (`design-decision`) | Opus 5.5, high; Fable 5.2, high, when Opus has already failed. | **(opinion)** Anthropic says to hand Fable "ambiguous problems". There is no head-to-head test on design work. | Opus high. Keep. |
| Planning and spec interviews with you in the loop (`planner`) | Opus 5.5 or Sonnet 5.5 at low or medium. | **(opinion)** The 25 Sep blog recommends low effort while you steer: at low, Opus started answering in about 7 seconds against 39 at high (Artificial Analysis). | Sonnet planner. Fine. |
| Long unattended runs on hard problems | Opus 5.5, high, or Fable 5.2, high. Avoid max. | Max adds 1 point over xhigh for 1.7 times the tokens and 4 times the wait (Artificial Analysis). Reports of max runs that return nothing after 20 minutes or more (The New Stack, 26 Sep). | |
| Any step with a pass/fail check (tests, linters) | Run once at the cheaper setting; if the check fails, re-run at high. | Anthropic: Opus low with failures re-run at high solved about 97% for $0.17, against 95.3% for $0.29 with everything at high. | workboy does not do this yet. |

---

## What to do next

1. **Raise `sonnet` effort to high for `bug-fix-known-cause`, `merge-conflict`, `test-write` and `pattern-feature`,** or add a "re-run at high on failed checks" rule for Sonnet and Opus steps. This is the change most likely to save you rescue time. Test it on a few past steps first, since all the evidence is Anthropic's, not yours.
2. **Never let a review or deep-check step run Opus below medium.** Today it runs at high, so this is a guard to keep.
3. **Add Haiku's over-100K price band to `models.toml`**, or cap Haiku prompts under 100K. The cost is small, but today's estimates are wrong by 2 to 8 times on those calls, and one sweep failed on its budget because of it.
4. **Use Fable only when Opus has failed, or for the riskiest review.** On Max it counts about 1.7 times against your week per dollar and is capped at 50% of the week.
5. **Try `CLAUDE_CODE_PROMPT_CACHE_TTL=5m` on short workboy steps** in a test run. Cache writes were 45% of your Opus step cost, and your steps mostly finish in a few minutes, where the 1-hour cache's double write price buys nothing. Whether the subscription limit counts cache writes the way the API bills them is unknown. Brief 21 owns this.
6. **Keep measuring the limit rate.** Use the same usage readings, with the ledger kept up past 6 Dec and Sonnet-only days, to separate Opus from Sonnet. The script I used is short, and I can add it if you want.

## What I could not find out

- **Any official rate of tokens to subscription limit, per model.** Anthropic publishes none. My numbers are measured on one account over a few days.
- **Opus against Sonnet in limit terms**, separately. Your use mixed them too evenly.
- **Whether the subscription limit counts cache reads and writes at the API's price ratios.** My fit uses list-price dollars, which include them.
- **Effort against quality on your own code.** Your logs have each model at only one effort (Opus high, Sonnet medium, Haiku default), so they cannot show the effect of effort. Brief 43 could test it.
- **Haiku 5.5 at low or high on your bug bench.** The bench run did not record its effort.
- **The exact size of the team seat's limit** and whether the personal account is Pro.
- The support pages show no exact update dates, only "updated this week" or "over a week ago".

## Which other briefs should know

- **17 (which subscriptions):** Max 5x is about $1,200 of list-price Opus/Sonnet a week; the other two accounts about $260 each; Fable counts about 1.7 times faster per dollar and is capped at 50% of the week on Max.
- **20 (where my tokens and hours go):** in Opus steps, output is 19% of cost and cache writes 45%; Haiku long-prompt pricing.
- **21 (caching and session shape):** the 1-hour cache in `claude -p` runs on a subscription and the `CLAUDE_CODE_PROMPT_CACHE_TTL` switch; changing effort keeps the cache, changing model does not.
- **43 (testing models on my own code):** the bug bench has Haiku results but no Opus or Sonnet runs and no effort sweep; that is the missing evidence for the table above.
- **45 (predicting task difficulty) and 90 (routing rulebook):** the table in section 5 and the re-run-at-high rule.

## Sources

Anthropic documentation, all read 17 Dec 2026:
[Models overview](https://platform.claude.com/docs/en/about-claude/models/overview) ·
[Pricing](https://platform.claude.com/docs/en/about-claude/pricing) ·
[Choosing the right model](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model) ·
[Effort](https://platform.claude.com/docs/en/build-with-claude/effort) ·
[Adaptive thinking](https://platform.claude.com/docs/en/build-with-claude/adaptive-thinking) ·
[Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) ·
[Optimizing for cost and intelligence](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence) ·
[Claude Code model configuration](https://code.claude.com/docs/en/model-config) ·
[Claude Code costs](https://code.claude.com/docs/en/costs) ·
[Claude Code prompt caching](https://code.claude.com/docs/en/prompt-caching)

Anthropic help centre, read 17 Dec 2026:
[How do usage and length limits work?](https://support.claude.com/en/articles/11647753) ·
[Use Claude Code with your Pro, Max, or Ultra plan](https://support.claude.com/en/articles/11145838) ·
[What is the Max plan?](https://support.claude.com/en/articles/11049741) ·
[Models, usage, and limits in Claude Code](https://support.claude.com/en/articles/14552983) ·
[Claude Fable models on your plan](https://support.claude.com/en/articles/15424964) (9 Nov 2026)

Anthropic blogs:
[Choosing a Claude model and effort level in Claude Code](https://claude.com/blog/claude-model-and-effort-level-in-claude-code) (7 Jul 2026) ·
[Using Claude Code: Spending your effort](https://claude.dev/blog/spending-your-effort/) (25 Sep 2026)

Independent:
Artificial Analysis: [Anthropic models page](https://artificialanalysis.ai/providers/anthropic) and its per-model pages, [Opus 5.5 article](https://artificialanalysis.ai/articles/claude-opus-5-5) (22 Sep 2026), [Sonnet 5.5 article](https://artificialanalysis.ai/articles/claude-sonnet-5-5) (28 Sep 2026), read 17 Dec 2026 ·
[The New Stack: Opus 5.5 vs Opus 5 on reasoning tasks](https://thenewstack.io/claude-opus-5-5-vs-opus-5/) (26 Sep 2026) ·
earlier collection in `data/research/model-reputation-2026-12-06.md`

Your own data (measured 17 Dec 2026): `models.toml`, `data/run-logs/` (13 runs), `data/model-lab/usage/` (limit readings, 27 Nov to 17 Dec), `data/model-lab/offload/ledger/items.jsonl` (session costs to 6 Dec), `data/model-lab/offload/bench-results/` (27 Nov bench).

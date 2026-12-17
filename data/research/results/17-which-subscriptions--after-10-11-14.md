# 17. Which subscriptions give the most for my money

> **Read this first**
> 1. Claude Pro, Max and Ultra all cost the same per unit of usage (about $20 per "Pro's worth" a week). By your own readings, one Pro-sized unit does about **$210 of work a week at API prices**, so the question is how many units you need and how much account-switching hurts, not which tier is a bargain. In the last full week you used **about 90–97% of all three accounts**, so do not cut Claude yet.
> 2. Best next step: try OpenAI cheaply. First run your existing benchmark and some real tasks on your **existing OpenAI API key** (a few dollars). Then buy **one month of ChatGPT Plus ($20, plus Egyptian VAT if charged)** and cancel renewal on day one. Measure how many accepted tasks a Plus week holds.
> 3. Decision after two weeks: if Plus holds at least Pro's ~$210 a week of accepted work, **swap Pro for Plus** (same $120 a month). If not, and you still run out by Tuesday, the step up is **Ultra in place of Pro + Max** ($200 instead of $120, about +55% Claude, no 5-hour cap). The biggest saving of all is asking your employer for a **Premium team seat**, which would let you drop Max.

Written 17 Dec 2026. Briefs 10, 11 and 14 had no results yet when this was written (11 was claimed, 10 and 14 not started). The parts that rest on them are marked **[needs 10/11/14]**.

## Terms used here

- **Unit:** the usage of one Claude Pro plan for one week. Anthropic describes every other plan as a multiple of Pro (sources below).
- **API-equivalent dollars:** what the same work would cost at Anthropic's pay-per-token list prices. Your work ledger already prices every session this way. It is a measure of how much work a plan holds, not money you pay.
- **Weekly use %:** the weekly-limit percentage that Claude Code's status line logs. Readings come from `data/model-lab/usage/` (synced from your laptop up to 17 Dec 15:48 Cairo time).
- Your accounts as labelled in the logs: **team** (resets Wednesday 18:00), **personal** (resets Thursday 09:00), **max** (resets Thursday 16:00). I assumed the personal account is **Pro** and the team seat is **Standard**. The measurements below agree with both assumptions, but please confirm.

## 1. What each plan gives, in real work

### Claude (vendor facts, checked 17 Dec 2026)

| Plan | Price per month (USD, before tax) | Usage, as Anthropic words it | Fable | 5-hour cap |
|---|---|---|---|---|
| Pro | $20 (or $17 billed yearly) | 1x (the baseline) | Only through paid usage credits | Yes |
| Max | $100 | "5x Pro usage every 5 hours and every week" | Up to half the weekly limit | Yes |
| Ultra (was "Max 20x" until 30 Oct 2026) | $200 | "10x Pro usage every week" | Up to half the weekly limit | **None for verified accounts** |
| Team Standard seat | $25 (or $20 billed yearly), at least 2 seats | "1.25x the Pro plan's per-session usage allowance" | Through usage credits | Yes |
| Team Premium seat | $125 (or $100 billed yearly) | "5x more usage than standard seats" (6.25x Pro per session) | Up to half the weekly limit | Yes |
| Usage credits (pay past a limit) | Pay as you go | "billed at standard API rates"; prepaid bundles 10–30% off | n/a | n/a |

Sources: [claude.com/pricing](https://claude.com/pricing) (no page date; checked 17 Dec 2026), [Ultra changelog, 30 Oct 2026](https://claude.com/changelog/ultra-plan), [What is the Ultra plan](https://support.claude.com/en/articles/17728952-what-is-the-ultra-plan), [What is the Max plan](https://support.claude.com/en/articles/11049741-what-is-the-max-plan) (updated 16 Dec 2026), [What is the Team plan](https://support.claude.com/en/articles/9266767-what-is-the-team-plan), [Usage credits](https://support.claude.com/en/articles/12429409-manage-usage-credits-for-paid-claude-plans) (10 Nov 2026), [Usage bundles](https://support.claude.com/en/articles/14246112-buy-usage-bundles) (6 Nov 2026). All checked 17 Dec 2026.

Notes on the vendor facts:
- One help page, [About Claude's Max plan usage](https://support.claude.com/en/articles/11014257-about-claude-s-max-plan-usage), still says "20x". It is older than the 30 Oct Ultra change and contradicts the pricing page, so I ignored it.
- Anthropic publishes **no hours or prompts per week** for any plan. The "per-session" wording for Team means the 5-hour window. The Team weekly multiple is not stated, so I assumed the same 1.25x.
- Claude Code weekly limits have been "25% higher than before the promotion" since 14 Sep 2026 ([source](https://support.claude.com/en/articles/15910845), checked 17 Dec 2026).
- Prices exclude tax. Egypt has charged 14% VAT on electronic services sold by foreign providers to consumers since 2022 ([vatcalc](https://www.vatcalc.com/egypt/egypt-vat-on-digital-services-foreign-providers/), checked 17 Dec 2026). Whether Anthropic or OpenAI actually adds it at checkout for Egypt is not shown on their pages. **Check your last invoice.**

### Claude, measured on your own work

**How I measured.** Between 1 Dec 22:57 and 6 Dec 19:09, every reading with a session id belonged to the Max account. Your work ledger prices those same sessions, subagents included.
- 121 sessions on Max cost **$1,054 at API prices**.
- In the same period the Max weekly use rose **101 percentage points** (one full week plus 18% of the next).
- So **one Max week ≈ $1,040 of API-priced work**, or about **$210 per Pro unit per week**.

**Cross-check, a separate method.** In the team week before you bought Max (25 Nov 18:00 to 1 Dec 22:49), both the team seat and the personal account went from about 0% to 96–100%. The ledger shows **$486** of API-priced work in that window. Pro (1 unit) plus Standard seat (1.25 units) is 2.25 units, so that is **$216 per unit**.

The two methods agree within 4%. This is also why I believe the personal account is Pro and the team seat is Standard.

| Plan | Units a week | API-equivalent work a week | API-equivalent a month (×4.33) | Your price a month | Price per unit |
|---|---|---|---|---|---|
| Pro | 1 | ~$210 | ~$910 | $20 | $20 |
| Team Standard | 1.25 | ~$260 | ~$1,140 | $25 (employer?) | $20 |
| Max | 5 | ~$1,040 (measured) | ~$4,500 | $100 | $20 |
| Ultra | 10 | ~$2,100 (from "10x Pro"; not measured) | ~$9,100 | $200 | $20 |
| Team Premium | 6.25 | ~$1,300 (not measured) | ~$5,700 | $125 | $20 |
| Usage credits | — | $210 buys one unit | — | $210 per unit | **~$210** |

What this table shows:
- **Pro, Max and Ultra cost the same per unit.** Moving between them changes how much you get and how many logins you juggle, not the rate.
- **Usage credits cost about 10 times more per unit** than any subscription. Use them only to finish something urgent.

Caveats:
- The early-December mix on Max was about 49% Opus, 31% Fable and 20% Sonnet by cost. Anthropic may not weight models in the limit exactly as their API prices do, so with a more Sonnet-heavy week (as in mid-December) the dollar figure per unit may differ.
- The sample is five days on one account.

### ChatGPT / Codex (vendor facts, checked 17 Dec 2026)

| Plan | Price per month | Codex | Published limits |
|---|---|---|---|
| Free | $0 | "limited trial", GPT-6 Luna, desktop app only | none published |
| Go | $8 (US; "varies by market") | light tasks, GPT-6 Luna only | none published |
| Plus | $20 | Full: CLI, IDE, cloud, code review | Local messages per 5 hours (estimates): GPT-6.3 Astra 18–150, GPT-6.2 Sol 17–180, GPT-6.1 Terra 35–285, GPT-6 Luna 350–3,000. "Weekly limits may also apply." |
| Pro | $100 / $200 / $500 | Full | "Pro plans currently have no five-hour limit"; weekly size not published |
| Business seat | $25 monthly ($20 yearly), at least 2 seats | Full | same table as Plus |
| API key | per token: GPT-6.3 Astra $8 / $40, GPT-6.2 Sol $2 / $10, GPT-6.1 Terra $1 / $5 per million in/out | CLI and IDE only, no cloud tasks | $5 minimum prepay |

Sources:
- [Codex pricing](https://learn.chatgpt.com/docs/pricing.md) (no page date; stored copy 17 Dec 2026)
- [ChatGPT pricing](https://chatgpt.com/pricing/)
- [OpenAI API pricing](https://developers.openai.com/api/docs/pricing) (copy dated 16 Dec 2026)
- [Refund policy](https://help.openai.com/en/articles/7232895-how-do-i-request-a-refund-for-a-chatgpt-subscription) (updated about 16 Dec 2026)
- [Codex changelog](https://learn.chatgpt.com/docs/changelog) (entries to 15 Dec 2026)

All checked 17 Dec 2026.

Notes:
- **Since 14 Dec 2026, ChatGPT chat and Codex share one allowance** on Plus, Pro and Business. Chatting in ChatGPT now eats into coding time.
- **No free trial** of Plus, Pro or Business could be confirmed. A "Plus one month free" promo page exists, but it blocks automated readers, so I could not verify it.
- Refunds: "Payments are generally non-refundable". A refund request for an unused subscription is possible within 7 days, and Egypt has no special rule. Cancelling just stops the renewal, so **a two-week test costs a full month**.
- **What a Plus week is worth in your work is unknown.** OpenAI publishes only the 5-hour message ranges above. One community post says OpenAI support will not disclose the weekly units. This is the number the trial must measure.
- **[needs 11]** How good each GPT model is on your code. Your own 27 Nov review benchmark (`data/model-lab/offload/bench-results/2026-11-27-pms-hard`, 8 cases) is the only evidence so far:
  - GPT-6.1 Terra: 7.5 of 8 found, 0 false alarms, $0.22 for the run
  - GPT-6 Luna: 7.5 of 8, 1 false alarm, $0.02
  - GPT-6.2 Sol: 4.5 of 8
  - GPT-6.3 Astra (the new Codex default) was not tested.

**[needs 10]** How effort levels and the Opus/Sonnet/Fable mix change the work a unit holds.
**[needs 14]** Whether free routes can take some of the overflow before you pay for anything.

## 2. What you actually used (Nov 27 to Dec 17)

The usage logs start on 27 Nov, so this covers about 3 weeks rather than 4. The work ledger, which has dollar costs per session, stops at 6 Dec. That is when it was last synced.

How to read the table:
- "Peak" is the 98th percentile of the readings in that week. Several status lines write at once and sometimes repeat an old value, so this filters out stray highs.
- "Raw max" is the single highest reading.

| Account | Week ends (Cairo) | Readings from | Peak | Raw max | 5-hour windows seen / hit 100% | Main models |
|---|---|---|---|---|---|---|
| personal (assumed Pro) | Thu 3 Dec 09:00 | Fri 27 Nov | 100% | 100% | 16 / 3 | Opus 63%, Sonnet 36% |
| personal | Thu 10 Dec 09:00 | Tue 8 Dec | 46% | 61% | 5 / 0 | Sonnet 95% |
| personal | Thu 17 Dec 09:00 | Thu 10 Dec | 95% | 96% | 11 / 2 | Sonnet 86%, Opus 13% |
| max | Thu 3 Dec 16:00 | Tue 1 Dec 22:49 (first ever reading, at 0%) | 86% | 92% | 10 / 3 | Opus 80% |
| max | Thu 10 Dec 16:00 | Thu 3 Dec | 88% | 98% | 28 / 0 | Sonnet 61%, Opus 36% |
| max | Thu 17 Dec 16:00 | Thu 10 Dec | 89% | 97% | 18 / 2 | Sonnet 79%, Opus 16% |
| team (assumed Standard) | Wed 2 Dec 18:00 | Fri 27 Nov | 96% | 100% | 7 / 2 | Opus 73% |
| team | Wed 9 Dec 18:00 | Tue 8 Dec | 42% | 44% | 3 / 3 | Sonnet 84% |
| team | Wed 16 Dec 18:00 | Wed 9 Dec | 82% | 99% | 10 / 2 | Sonnet 80% |
| team | Wed 23 Dec 18:00 (current) | Thu 17 Dec | 4% so far | 4% | 1 / 0 | Sonnet 92% |

What this shows (measured, from the table and the ledger):
- **Week to 2–3 Dec:** the personal account hit 100% and the team seat 96–99% on **Tuesday 1 Dec**, about 42 and 27 hours before they reset. The Max account's first reading is that evening at 0%, so **Max seems to have been bought on 1 Dec**. That week's API-priced work was ~$486 before Max and ~$1,054 on Max in the following five days.
- **Week to 9–10 Dec:** Max carried the load (88–98%). The team seat (~44%) and personal account (~46–61%) were **under-used, roughly 2 units, or ~$400 of API-equivalent work, left on the table**.
- **Week to 16–17 Dec:** all three ended at **about 82–99%**. That is about 6.5 of 7.25 units, or ~$1,350–1,500 API-equivalent. The 5-hour cap was hit 2 times on each account.
- The model mix moved from Opus to Sonnet after early December (Sonnet is 79–86% of readings in the latest week), which stretches each unit further.

Your own money on Claude now: Max $100 plus Pro $20, so **$120 a month**, plus 14% VAT if charged ($137). Your team seat is $25 a month, which I assume your employer pays. The ledger does not record which account each pre-December session used, so I could not split dollars per account before 1 Dec.

**A data problem to check.** From 9 Dec 11:56 on, the logger labels the Thursday-09:00 account as "max" (with `seen_as` = personal). That is the same moment the "personal" label stops. I grouped readings by reset time instead of by label.
- If you upgraded the personal account to Max that day, then you have two Max accounts and the unit counts below are too low.
- Otherwise it is a labelling bug in the status-line logger, which lives in claude-config, not here.

## 3. The options, with monthly cost

Assumptions for this table:
- Prices are monthly billing, USD, before VAT.
- Units are Claude units per week. "~$/wk" is API-equivalent work per week at ~$210 per unit.
- The team seat is counted in every option but not in your cost.

| Option | Your cost a month | Claude units | ~$/wk of Claude work | Plus side | Hassle |
|---|---|---|---|---|---|
| A. Stay as is (team + Pro + Max) | $120 | 7.25 | ~$1,520 | — | 3 logins; 5-hour caps on all three |
| B. Swap Pro for ChatGPT Plus | $120 | 6.25 (−14%) | ~$1,310 | Codex Plus (size unknown) | 3 logins, 2 tools |
| C. Add ChatGPT Plus on top | $140 | 7.25 | ~$1,520 | Codex Plus | 4 logins, 2 tools |
| D. Pro + Max → Ultra | $200 | 11.25 (+55%) | ~$2,360 | — | **2 logins; no 5-hour cap on Ultra** (verified accounts) |
| E. Max → Ultra, keep Pro | $220 | 12.25 | ~$2,570 | — | 3 logins |
| F. Drop Pro | $100 | 6.25 (−14%) | ~$1,310 | — | 2 logins |
| G. Max → Pro (go down) | $40 (two Pros) | 3.25 (−55%) | ~$680 | — | 3 logins; would have run out every week since 1 Dec |
| H. Employer upgrades team seat to Premium; you drop Max | $20 | 7.25 (same) | ~$1,520 | — | 2 logins |
| H2. Premium team seat and keep Max | $120 | 12.25 | ~$2,570 | — | 3 logins |

Reading the options:
- **A** is fine on value, because everything costs $20 a unit, and you used ~90% of it last week. Its cost is your time: you hit 5-hour caps and switch logins several times a week.
- **B** pays off only if a Plus week does **at least ~$210 of your accepted work**, the same as the Pro it replaces. That is unknown until the trial.
- **C** costs $20 for overflow capacity. That is the cheapest add-on if Plus turns out to be useful.
- **D** costs $80 more for 4 more units ($20 a unit, the same rate) and removes the 5-hour cap that interrupts you. Pick it if you keep running out by Tuesday or Wednesday *after* the trial.
- **F and G**: your logs show no week with that much spare. In the one under-used week (9–10 Dec), Max was brand new.
- **H** is the largest money lever, because Anthropic sells the Premium seat at the same $20 a unit and it would be the employer's spend. It also keeps work code on the work account. **Whether the employer agrees is not something I can find out.**

Monthly cost per option, if VAT is added: multiply your cost by 1.14 (A $137, B $137, C $160, D $228, E $251, F $114).

## 4. The cheapest way to try OpenAI for two weeks

**Step 0. About $0–5, starting today.** You already reach OpenAI through `offload` with an API key: the 27 Nov benchmark ran three GPT models for well under $1.
- Add GPT-6.3 Astra and GPT-6.2 Sol to that benchmark and to the review replay (`data/research/review-replay-2026-12`). This tests **quality** on your own code without any subscription.
- You can also point Codex CLI at the API key for 3–5 real tasks, with a spend cap of $10–20. API-key Codex has no cloud tasks.
- This step only spends on the key you already have. Switching on offload's paid modes is your call, not mine.

**Step 1. $20 (plus VAT if charged).** Buy one month of ChatGPT Plus, then cancel renewal the same day. Cancelling only stops the renewal, so you keep the month. There is no refund after 7 days anyway.

**For two weeks**, give Codex a fixed share of real low- and medium-risk work from your ledger's busiest categories:
- PR-review first pass
- pattern-feature
- docs-update
- tooling-meta
- test-write

Keep money, auth, permissions, migrations and sync on Claude, as the read-first file says.

**Log each task:**
- Codex's 5-hour and weekly usage before and after, from its usage display
- tokens, from the Codex session logs
- accepted or rescued
- minutes of your attention

Put the results into `evidence.jsonl` in the same format as today.

**What to compute at the end:**
1. **Plus weekly allowance in API-equivalent dollars**: the tokens used up to 100% of a week, priced at OpenAI API rates. Compare this with Pro's ~$210.
2. **Accepted tasks per Plus week**, against accepted tasks per Claude unit for the same categories (from your ledger).
3. **Rescue rate.** A run you have to rescue costs more than the plan saves.

## 5. The measurement that would change the answer

| If you measure… | …then |
|---|---|
| Plus holds ≥ ~$210 a week of accepted work at a rescue rate no worse than Sonnet's | **B: swap Pro for Plus** (same $120) |
| Plus is useful but holds less, and you still run out of Claude before the reset | **C** ($140) if what you need is overflow; **D** ($200) if the 5-hour cap and switching cost you more time than $80 |
| Claude weekly use stays under ~80% on two of the three accounts for two weeks | **F: drop Pro** ($100) |
| Your employer agrees to a Premium seat | **H: drop Max** ($20) |
| The "personal" account is actually a second Max | All unit counts change; redo section 3 |
| Brief 11 shows GPT-6.3 Astra clearly beats Sonnet on your review or feature work | Lean to B or C even at a smaller allowance |

## 6. What I could not find out

- The weekly size of any Claude or ChatGPT plan in hours or tasks. Neither vendor publishes it, so this report uses your own readings instead.
- Whether the team seat is Standard or Premium, and who pays for it. The measurements fit Standard.
- Whether the "personal" account was changed on 9 Dec (see section 2).
- Per-session dollar costs after 6 Dec, because the ledger was last synced then. Running `agent-costs 30` or `work-ledger` on the laptop and syncing would fill 7–17 Dec.
- Whether Anthropic or OpenAI add Egyptian VAT at checkout, and any local-currency prices. Neither vendor lists them. Check an invoice.
- Whether a ChatGPT Plus free-month offer exists for you. The promo page blocks automated readers.
- How Anthropic weights each model inside the weekly limit, which affects the $210-per-unit figure.
- **[needs 10, 11, 14]** Model quality per plan, effort-level effects, and free alternatives. Revisit sections 1 and 5 when those results land.

## 7. Which other briefs should know

- **20 (where my tokens and hours go):** the $210-per-unit calibration and the 9 Dec account-label problem.
- **90 (routing rulebook):** usage credits cost ~10× a subscription unit, so routing should never spill onto credits.
- **93 (roadmap):** the trial plan in section 4 and the decision table in section 5.
- **11:** please test GPT-6.3 Astra on the existing benchmark. It is the new Codex default and has no result on your code yet.

## How this was measured (repeatable)

- Readings: `data/model-lab/usage/mustafa-Latitude-7390/2026-11.jsonl.gz` and `2026-12.jsonl.gz`, 202,261 readings, 27 Nov 17:53 to 17 Dec 15:48 (UTC+2). Accounts are grouped by weekly reset time (`week_reset mod 604800`: 576000 = team, 25200 = Thu 09:00, 50400 = Thu 16:00).
- Costs: `data/model-lab/offload/ledger/items.jsonl` (1,369 sessions and subagents, 21 Oct to 6 Dec). Subagent costs are added to their parent session, and sessions are matched to readings by the `sid` field.
- Calibration window: 1 Dec 20:57 to 6 Dec 19:09 UTC. 126 sessions matched, of which 121 were complete and all on the Max account.
- Plan facts: vendor pages listed above, read on 17 Dec 2026, with a second check of the Claude pricing page and the Codex pricing page.

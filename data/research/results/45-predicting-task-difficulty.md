# 45. Choosing a model before knowing how hard the task is

> **Read this first**
> 1. Nothing predicts difficulty well from the spec alone (published results are near chance), but the size and spread of the real diff do: on about 9,000 changes in two public Laravel repos, lines added alone ranked later rework at AUC 0.72 and 0.80, and adding folder history moved it by only 0.01.
> 2. So use two separate scores: an **impact** flag (money, auth, migrations, sync: a fixed rule that sets floors) and a **likelihood** score (size, spread, recent fixes: points from a script). Mixing them made my test score worse than size alone. Haiku should only answer yes/no/unsure impact questions, never "how hard is this?".
> 3. Building stages should start on Sonnet and escalate on a hard signal (workboy already does this once on BLOCKED or INCOMPLETE). Spend Opus up front only where impact is high and the likelihood score is mid or high. Log why each model was picked, plus outcomes linked back to the stage. Too few runs exist to learn rules yet, so calibrate the likelihood points on your own PMS history with the scripts in `45-predicting-task-difficulty-lab/`.

Written 17 Dec 2026. Every source was accessed on 17 Dec 2026. Three kinds of statement are kept apart:
- **Measured**: I ran it.
- **Source**: a paper or vendor page says it, with the date.
- **Guess**: my judgement.

---

## 0. What I could and couldn't test

- **The PMS repo was not reachable from here.** It isn't on your GitHub account, so I did not test signals on your own git history. In its place:
  - **Two public Laravel apps with long histories** (measured, section 2):
    - Akaunting, accounting software (money-heavy): 4,845 changes on its main line, Sep 2017 to Dec 2026.
    - Bagisto, e-commerce (orders, payments, multiple channels): 5,933 changes, 5,477 of them merged pull requests, Jun 2018 to Dec 2026.
  - **Your own review records** in `data/reviews/` (4 reviewed PRs, 127 changed non-test files; measured, section 3).
  - **The one fully logged feature run** in `data/run-logs/` (13 to 14 Dec; section 3).
- **The scripts are ready to run on PMS** (section 7). They read only git metadata and never run tests, so no database is touched.
- **No company code, names or paths are in this report.** All searches were general.

---

## 1. Q1: What research says works for routing and difficulty prediction

### 1a. Guessing difficulty before running is close to chance on software tasks (source)

- **SWE-Router** (Son et al., arXiv 2607.00053, 30 Jun 2026).
  - Routers that read only the issue text scored a Route-AUC of about 0.52 to 0.57 against the best model, and 0.37 to 0.48 for another model pair. On their scale, 0.5 means no better than mixing the two models blindly.
  - The authors' reason: a similar-looking issue can hide either a one-line typo or a multi-module refactor.
  - Letting the cheap model work for 1 to 2 turns first raised it to 0.70 to 0.78.
  - On another dataset (SWE-Smith) their method did not beat simple baselines.
  - I confirmed the paper and its method from the abstract. A research helper read the numbers in the paper body; I could not re-open the body because the hourly fetch limit ran out.
- **What makes issue-resolution tasks hard for agents** (Al-Haque and Johnson, arXiv 2608.18280, Aug 2026; 45,769 tasks).
  - Features from the task text alone reached AUC 0.599, which they call "near chance".
  - Repository features reached 0.839.
  - Features from the finished patch reached 0.863.
- **LLMs as judges of difficulty** (Tabib and Deedar, arXiv 2511.18597, Nov 2025). GPT-4o labelled LeetCode problems Easy, Medium or Hard correctly 37.75% of the time. A simple model on explicit features (LightGBM) got 86%.
- **TwinRouterBench** (arXiv 2605.18859, May to Oct 2026). A frontier model used as a step-by-step router called "high difficulty" on only 7 of 147 truly hard steps. That was one prompt, so it is not a general law.
- **Agent Psychometrics** (arXiv 2604.00594, Apr 2026) is the exception.
  - An LLM reading the problem statement predicted pooled success across many agents at AUC 0.786.
  - On a benchmark it hadn't seen, that fell to 0.70 to 0.74.
  - This predicts "is this task hard for agents in general", not "will Sonnet manage it".
- **Disentangling task difficulty from run-level failure** (arXiv 2610.05572, 4 Oct 2026; abstract confirmed).
  - Failure predictors with an impressive AUROC of 0.85 to 0.94 mostly just recognise hard tasks.
  - Within one task they are near chance early in a run.
  - Under a fixed token budget, "task-level allocation" beat "abort-only" strategies.

**What this means for you:** a spec-stage pick will be coarse whatever you do. That is fine, because the expensive decisions (review depth, Opus on fixes) come at checkpoint 2, after the diff exists.

### 1b. Learned routers rarely beat simple rules, and they need data you don't have (source)

- **RouteLLM** (LMSYS, arXiv 2406.18665, Jun 2024). Trained on about 80,000 human preference battles plus about 120,000 judge-labelled samples, which cost "around $700" to label. Claimed "over 2 times" cost reduction without quality loss, on chat benchmarks.
- **LLMRouterBench** (arXiv 2601.07206, Jan 2026).
  - "Several recent approaches, including commercial routers, fail to reliably outperform a simple baseline."
  - The best routers gained up to 4% accuracy over the best single model.
- **RouterArena** (arXiv 2510.00202, ICLR 2026). Most routers "cluster near" always picking the strongest model, and are "inefficient at recognizing when smaller models are sufficient".
- **When simple kNN beats complex learned routers** (arXiv 2505.12601, v2 May 2026). A nearest-neighbour router tied learned ones (AUC 52.7 against 53.1) and held up best on new kinds of queries.

**What this means for you:** with roughly one feature run a week, you will never have RouteLLM-scale labels. A fixed table plus a cascade is the evidence-backed choice.

### 1c. Try cheap first and escalate on a hard signal: the best-supported pattern for code (source)

- **Model cascading for code** (arXiv 2405.15842, v2 Feb 2025).
  - The model writes its own tests and escalates to a bigger model when they fail.
  - Cost fell 26% on average, and up to 70%, at the same accuracy.
  - The catch: weak models write wrong tests that pass, so they recommend excluding models below 10% accuracy.
- **Timeout cascades for coding agents** (Zhou et al., arXiv 2611.24324, 19 Nov 2026; abstract confirmed).
  - Small model first, large model on failure or timeout, on SWE-bench Verified.
  - GPU cost fell 16.4% overall (up to 33% on easy tasks) "with no loss in accuracy".
  - It nearly matched a router that knew the true difficulty in advance.
  - Per the paper body (helper-read), average wall-clock time per task roughly doubled, from 41.6 to 84.5 minutes.
  - Small and large models' success by task size (helper-read):

| Task size | Small model | Large model |
|---|---|---|
| Under 15 minutes | 62% | 77% |
| 15 minutes to 1 hour | 36% | 68% |
| Over 1 hour | 2% | 36% |

- **Relay-Router** (arXiv 2612.10269, 8 Dec 2026).
  - Within 0.5% of the strong model's pass rate at about 42% lower cost.
  - Only 3% better than random routing at matched cost.
  - It deliberately allows at most one model switch, because switching models loses the prompt cache.
- **The advisor pattern: a cheap main model consults a strong one at decision points.**
  - Claude Code's advisor tool (docs, undated, read 17 Dec 2026):
    - It is "experimental".
    - It works with subscription accounts, with `--advisor opus` or `/advisor opus`, also with `-p`.
    - "Sonnet main + Opus advisor" is a listed pairing.
    - Claude decides when to consult: before committing to an approach, when an error keeps recurring, and before declaring done.
    - Toggling it "does not invalidate your main model's prompt cache".
  - Anthropic's blog (9 Apr 2026, vendor numbers) reports Sonnet plus an Opus advisor at +2.7 points on SWE-bench Multilingual and 11.9% cheaper per task than Sonnet alone. It gives no comparison against Opus alone.

### 1d. What predicts rework in a change: decades of software-engineering research (source)

- **Size and spread carry most of the signal.**
  - "Deep just-in-time defect prediction: how far are we?" (Zeng et al., ISSTA 2021; numbers confirmed in the PDF): lines added alone (AUC 0.7246) beat two deep-learning models (0.7065, 0.7055) and the classic 14-feature model (0.6726).
  - Kamei et al. (IEEE TSE 2013): files touched and relative churn were top risk factors across 11 projects and more than 250,000 changes.
- **Recent fixes predict more fixes.**
  - FixCache (Kim et al., ICSE 2007): 10% of files held 73 to 95% of later faults.
  - A replication (Rahman et al., FSE 2011) found those files were about 20% of the code. Simply ranking files by past bug-fix count did about as well.
- **History metrics beat code metrics** (Moser et al., ICSE 2008, 75 to 80% against 62 to 70% correct; Rahman and Devanbu, ICSE 2013).
- **Schema migrations are unproven as a risk signal.** No peer-reviewed study shows commits with migrations are more defect-prone (helper's search; indirect evidence only).
- **Effort predicted from issue text is near noise.**
  - Tawosi et al. (TSE 2022): the best deep model beat a "predict the median" baseline in only 8 of 42 cases.
  - LLM story-point estimates correlate only about 0.4 with the real values (arXiv 2603.06276, 2026).
- **AI-agent pull requests (2026 studies).**
  - Failed CI checks and size predict rejection (arXiv 2601.15195; each extra failed check lowers the odds of merging by about 15%).
  - More commits per PR predicts follow-up fixes: 10 times the commits means 6.1 times the odds (arXiv 2609.26847).
- **Labels are noisy.** The standard "which change caused this bug" method (SZZ: blame the lines a fix changed) is only about 40 to 60% precise on the Linux kernel (Lyu et al., 2023). About 12% of fix commits mix unrelated changes (Herzig and Zeller, MSR 2013).

---

## 2. Q2: Which signals predicted rework in real Laravel history (measured)

### How I tested it

- **Unit:** one change on the main branch. For Bagisto that is almost always a merged PR, which is close to your "one feature".
- **Rework label 1 (SZZ):** a later fix's changed lines trace back by `git blame` to this change.
- **Rework label 2 ("fix within 30 days"):** a later fix touched one of the same files within 30 days. This is the cheap version a weekly script could compute.
- **Signals:** computed only from the change itself and the history before it.
- **Split:** the first 60% of changes by date are the "past" and the rest the "future". The last year is left out of the SZZ test, so every tested change had time to be found.
- **Scale:** AUC 0.5 = coin flip, 1.0 = perfect ranking.

### Results, label 1 (SZZ)

Akaunting: 1,264 test changes from Mar 2022 on, 21% reworked. Bagisto: 1,620 test changes from Jul 2023 on, 43% reworked.

| Signal | Available at | Akaunting AUC | Bagisto AUC |
|---|---|---|---|
| Lines added | diff | **0.72** | **0.80** |
| Files touched (source, not tests) | diff | 0.69 | 0.76 |
| Folders touched | diff | 0.68 | 0.75 |
| A touched file was fixed in the last 90 days | diff + history | 0.63 | 0.69 |
| Fixes in the touched folders in the last year | spec (folders) + history | 0.65 | 0.57 |
| Folder fix rate (fixes ÷ changes, last year) | spec (folders) + history | 0.64 | 0.60 |
| Commits in the PR (proxy for fix rounds) | after build | 0.57 | 0.61 |
| Path mentions money words (pay, invoice, price, order…) | spec/diff | 0.56 | 0.60 |
| Path mentions auth/permission words | spec/diff | 0.53 | 0.56 |
| Path mentions queue/job/lock/sync words | spec/diff | 0.55 | 0.54 |
| Touches a migration | spec/diff | **0.51** | **0.53** |
| Includes tests | diff | 0.51 | 0.50 |
| The change is itself a fix | spec | 0.50 | 0.42 |

### Combined models

| Combination | Akaunting | Bagisto |
|---|---|---|
| Logistic regression, diff signals only | 0.72 | 0.79 |
| … plus folder and file history | 0.73 | 0.80 |
| … plus commits per PR | 0.74 | 0.80 |
| My first score table (size, spread, history, migration +1, money/auth/sync +2) | 0.67 | 0.75 |
| Likelihood-only score table (section 5) | 0.68 | 0.77 |

### Tiers from the likelihood score

| Repo | Score 0 | Score 1–2 | Score 3+ |
|---|---|---|---|
| Akaunting: share of changes / rework rate | 47% / 12% | 44% / 25% | 9% / 53% |
| Bagisto: share of changes / rework rate | 16% / 15% | 59% / 35% | 25% / 79% |

### What the numbers say

1. **Size wins, as the literature predicts.** Nothing beat lines added by more than 0.01 to 0.02 AUC.
2. **History helps more on the cheap label.** Under "fix within 30 days", history signals mattered more (Bagisto: 0.67 diff-only, 0.78 with history). Part of that is circular: files that get fixed often get fixed again.
3. **Migration and "risky area" words barely predict whether rework happens.** That doesn't make them unimportant. They predict how expensive a mistake is, not how likely it is. Adding them as points diluted the ranking (0.67 against 0.72). Keep them as a separate impact rule.
4. **No sign that the signal fades over time.** Lines added held AUC 0.67 to 0.83 in every test year.
5. **The cheap label is noisy.** On Akaunting, "fix within 30 days" caught 56% of the SZZ-labelled changes, and 45% of what it flagged wasn't SZZ-labelled. On Bagisto it flagged 64% of all changes. Use SZZ for calibration and the 30-day label only as a quick weekly signal.
6. **A caveat on size.** Part of the size effect is built into SZZ itself: bigger changes have more lines a later fix can blame. When I ranked by risk per changed line instead (the right view for "how much review per line"), folder fix rate and spread came out best. That's why both are in the score.

---

## 3. Your own data (measured, small)

### Review records: 4 reviewed PRs, 127 changed non-test files, 28 with at least one finding

I matched findings to files by file name, so a few matches may be wrong.

| Signal | AUC for "this file got a finding" |
|---|---|
| Lines changed in the file | 0.66 |
| Money/auth/sync word in the path | 0.55 |
| Landlord path | 0.56 |
| Tenant path | 0.56 |

- The largest 20% of files held 39% of the files with findings, and 67% of the changed lines.
- **By kind of file:**

| Kind of file | Files with a finding |
|---|---|
| Migrations | 4 of 9 |
| Services | 14 of 43 |
| Controllers | 1 of 4 |
| Views | 0 of 11 |
| Models | 0 of 8 |
| Config | 0 of 5 |

  Too few to trust, but the pattern matches section 2: size matters, keywords barely do. Migrations may matter more in PMS than in the public repos; that's worth re-checking once more reviews exist.

### The one fully logged feature run (13 to 14 Dec)

- **Escalation is already built in.** Workboy logs model, effort, cost, seconds, turns, verdict, attempt and package for every step. Each stage has an `escalate` model. A step that ends BLOCKED or INCOMPLETE, or dies twice, gets one more try on that model with a handoff note (`engine.py`, `escalate()`).
- **The lead agent already picks a model per package.** It can pick anything up to the stage's "ceiling".
- **The ceiling is a loophole.** It is the `escalate` model, so with `escalate = "opus"` the lead may start any package on Opus. That is how the test-writing packages ended up on Opus (about $18 in that run, per the 14 Dec follow-up transcript).
- **The run can't tell you which model was better.** Opus packages needed more attempts (BLOCKED or QUESTION, then DONE) than Sonnet packages, which mostly finished first time apart from usage-limit stops. But Opus was given the harder packages. With one run and no random assignment, you can't tell model quality from task difficulty. This is the core data problem (section 6).

---

## 4. Q3: Fixed table, small-model judge, or cascade, per stage

| Stage | Decide with | Why |
|---|---|---|
| Ledger and test scenarios | **Fixed table on impact** (spec header + Haiku yes/no/unsure). Sonnet high by default, Opus high when impact is high. | You read the ledger anyway, so there's no automatic check to escalate on. A missed scenario on money is the most expensive miss in the whole run. |
| Write tests | **Fixed table, with escalation on BLOCKED only.** Sonnet; high effort when impact is high or likelihood is 3+. Never Haiku or free models. | The tests become the verifier for every later cascade. Weak models write wrong tests that pass (2405.15842). The run's Opus test packages were mechanical work. |
| Implement (per package) | **Cascade, with a floor from the table.** Start on Sonnet. Escalate on BLOCKED or INCOMPLETE (already built), and also when the same test still fails after 2 fix visits. Start on Opus only when impact is high and the package likelihood is 1+. | This is the best-supported pattern for code: 16 to 26% cheaper with the same quality. Starting cheap on big high-impact work wastes an attempt and risks a run you have to rescue (small models: 2% on 1-hour+ tasks). Your time comes first. |
| Fix failed checks | **Cascade.** Haiku summarises the failure; Sonnet fixes; Opus after 2 failed visits on the same failure. | Tests are a hard, cheap signal. |
| Review | **Checkpoint 2 table on the real diff** (likelihood + impact) sets the number of rounds and whether Opus deep-check runs. Haiku sweep/map; Sonnet reviewers always; Opus only on places that are impact-flagged *and* flagged by a reviewer. | Size and spread from the real diff are the strongest signals measured. In the 14 Dec follow-up, about 200 of the places sent to Opus were keyword matches, and only 4 had been flagged by a reviewer. |
| Fix review findings | **Fixed rule on the finding:** Critical or Major in an impact-flagged file → Opus; otherwise Sonnet with escalation. | The reviewer already judged severity, so reuse that judgement. |

### Where Haiku fits

- **Haiku answers only questions about facts.** Ask it things a person could check, each with yes, no or unsure:
  1. Does this change how an amount of money is calculated, stored or moved?
  2. Does it change who can see or do something (roles, permissions, login)?
  3. Does it add or change a database table or column?
  4. Does it touch both landlord and tenant data, or sync between them?
  5. Does it involve queued jobs, locks or two things happening at once?
- **The script combines Haiku's answers with the path map** using "either says yes", and unsure counts as yes.
- **Never ask Haiku "how hard is this?" or "which model?".** That is exactly what the evidence says models do badly (37.75% on Easy/Medium/Hard; 7 of 147 hard steps caught).

### A middle tier worth one experiment

Sonnet with `--advisor opus` (guess at the value; vendor numbers only).
- It could replace many "start on Opus" picks.
- It keeps the prompt cache, unlike switching models.
- It is experimental, and the docs say it needs feature-flag fetching. Test it on 5 to 10 packages first (see brief 43).

---

## 5. Deliverable: a draft scoring table

**This is a draft.** The likelihood points come from the measured public-repo results. The cut-offs are not yet calibrated on PMS. The impact rules are your existing ones.

### Axis A: Impact (a rule, not points)

Impact is **high** if any of these is true:
- The spec header says money, auth/permissions, migration/schema, sync/concurrency/queues, or "landlord and tenant both".
- Haiku answers yes or unsure to the matching question in section 4.
- The diff (at checkpoint 2) touches a folder on the per-repo high-impact path list. You write that list once; it is about 10 folder patterns.

Otherwise impact is **normal**.

### Axis B: Likelihood of rework (points)

| Signal | Checkpoint 1 (after spec) | Checkpoint 2 (after build, real diff) | Points |
|---|---|---|---|
| Size | Ledger rows: ≤8 → 0, 9–20 → 1, 21–40 → 2, >40 → 3 *(guess; calibrate)* | Source lines changed, not tests: <50 → 0, 50–199 → 1, 200–799 → 2, ≥800 → 3 | 0–3 |
| Spread | Folders named in spec header ≥3 → +1 | Source files ≥10 → +1 | 0–1 |
| Recent fixes | — (file list not known yet) | Any touched file fixed in the last 90 days → +1 | 0–1 |
| Folder history | Any named folder in the repo's top 20% by fix rate over the last year → +1 | Same, on the diff's folders → +1 | 0–1 |
| Fix rounds already needed | — | Checks failed 2+ times, or the PR has more commits than the repo's 80th percentile → +1 *(weak signal: AUC 0.57–0.61)* | 0–1 |

**Likelihood tier:** 0 = low, 1–2 = mid, 3+ = high.

### Picks per stage

| | Low likelihood | Mid | High |
|---|---|---|---|
| **Normal impact** | Tests: Sonnet medium. Build: Sonnet medium, escalate to Opus. Review: 1 round (2 if a Major finding). | Tests: Sonnet medium. Build: Sonnet high, escalate (advisor trial). Review: 2 rounds. | Tests: Sonnet high. Build: Sonnet high, escalate (advisor trial). Review: 3 rounds, Opus deep-check on reviewer-flagged places. |
| **High impact** | Tests: Sonnet high. Build: Sonnet high, escalate, one-line reason if Opus. Review: 2 rounds, Opus deep-check on flagged places. | Tests: Sonnet high. Build: **Opus high**. Review: 3 rounds, Opus deep-check. | Ledger: Opus. Tests: Sonnet high. Build: **Opus high**. Review: up to 5 rounds, Opus deep-check. |

**Rules in every cell:**
- Stop review rounds early when a round finds only Minor issues.
- Fable only when you pick it (unchanged).
- The lead agent may not start a package above the cell's model. Split "start ceiling" from "escalation model" in `engine.py`; today they are the same setting (section 3).

**On the public repos, the likelihood score sorted changes like this:**
- Akaunting: low 47% of changes (12% reworked), mid 44% (25%), high 9% (53%).
- Bagisto: low 16% (15% reworked), mid 59% (35%), high 25% (79%).
- So the "high" column should be roughly the top 10 to 25% of features, where rework is 3 to 5 times as likely as in "low".

---

## 6. Q4: Fields each run must record so the rules can learn

**What `activity.jsonl` already has per step:** stage, package, visit, attempt, model, effort, cost, seconds, turns, verdict, head before and after, session id.

**What is missing:**

### Per run, at each checkpoint (one line, `routing.jsonl`)
1. `router_version` (which table produced the picks).
2. `checkpoint` (1 or 2).
3. The spec header fields as written, and Haiku's answer to each impact question, including "unsure".
4. Every signal value (sections 2 and 5): source lines added and deleted, files, folders, ledger rows, recent-fix count, folder fix rate, commits.
5. `impact` and `likelihood_points`, broken down per signal.
6. Per stage: `picked_model`, `picked_effort`, `rule_id` (the table cell), and `owner_override` (what you changed it to, and your one-line reason).
7. `exploration: true/false` (see below).

### Per step, added to the existing record
8. `start_model` vs `ceiling` vs `escalated_to`, and the `escalation_trigger`: BLOCKED, INCOMPLETE, died, same test failing twice, or a cap reached.
9. Verdict excluding usage-limit stops. A LIMIT verdict is not a failure, so record it separately or it pollutes the data.
10. Owner time: minutes the run waited on a question, and whether you had to step in (`rescue: true`) and why.

### Outcomes, linked back to the stage and package that wrote the code
11. **Checks:** passed on the first visit (yes/no); fix-check visits needed.
12. **Review findings:** count by severity, mapped to the package that wrote each file. Use the package's own files from `head_before..head_after`.
13. **After merge, from a weekly job:**
    - fixes that touch the feature's files within 30 and 90 days, using the SZZ script on PMS;
    - reverts;
    - production incidents you tag by hand.

### Exploration, so the data can tell model quality apart from task difficulty
- In about 1 in 10 low or mid-likelihood packages with normal impact only, start one tier lower than the table says (Opus → Sonnet, or Sonnet high → Sonnet medium). Log it as `exploration: true`.
- Never do this on high-impact work.
- Without it, as section 3 showed, the data only says "Opus got the hard packages".

### How much data that needs (measured arithmetic + guess)
- Telling a 20% failure rate from a 40% one, with the usual confidence (5% false alarm, 80% power), needs about **80 packages per group**.
- At a few feature runs a week, that is months per table cell. So:
  - calibrate the **likelihood axis** from git history, where PMS has thousands of changes, using the lab scripts;
  - keep the **per-stage model picks** as hand rules;
  - adjust a cell only when the logged outcomes clearly disagree with it.

---

## 7. The lab scripts: run them on PMS

These are in `data/research/results/45-predicting-task-difficulty-lab/`. They read git metadata only, with no file contents sent anywhere. They need Python 3 and numpy.

```bash
git clone --bare ~/Projects/pharmacy-management-system /tmp/pms.git   # a bare copy: nothing is checked out or run
python3 -I extract.py /tmp/pms.git /tmp/pms.jsonl main   # use the branch your features land on
python3 -I szz.py     /tmp/pms.git /tmp/pms.jsonl /tmp/pms-szz.json
python3 -I analyse.py /tmp/pms.jsonl /tmp/pms-szz.json pms > /tmp/pms-result.json
```

Before trusting the PMS numbers, edit the keyword patterns at the top of `analyse.py`:
- `MONEY`, `AUTH`, `SYNC` and `MIG` should match your real high-impact folders;
- add a landlord/tenant pattern;
- `FIX` should match your commit and branch naming, for example `bugfix/` and ticket prefixes.

`pms-result.json` then gives:
- the AUC per signal;
- the tier rework rates;
- whether your fix-within-30-days proxy agrees with SZZ.

Use the tier cut-offs where PMS's own rework rates step up. On the public repos, the cut-offs in section 5 put about 10 to 25% of changes in "high".

**Timing on these two repos (measured, this machine):**
- extract: 42 s for 4,800 changes and 2 min 14 s for 5,900;
- SZZ: 36 s and 79 s on 4 cores;
- analyse: a few seconds.

---

## 8. What to do next

1. **Run the lab scripts on PMS** (about 5 minutes). Fix the keyword patterns, check that lines added and recent fixes also lead there, and set the tier cut-offs.
2. **Close the ceiling loophole in workboy.** Add a per-stage "start ceiling" separate from `escalate`. This is the one change that would have stopped the Opus test packages.
3. **Add the spec header and the five Haiku impact questions to planning.** Keep the either-says-yes rule with the path list.
4. **Add the routing log fields** (section 6) before building any learning. Exclude LIMIT verdicts from failure counts.
5. **Add one escalation trigger:** "same failing test after 2 fix-check visits → Opus".
6. **Try Sonnet + `--advisor opus`** on 5 to 10 mid packages as a tracked experiment (brief 43).
7. **Re-score the review records monthly.** Whether migration files really get more findings in PMS is still open, at 4 of 9 so far.

## 9. What I could not find out

- **How the signals behave on PMS itself.** The repo wasn't reachable; section 7 is how to find out.
- **Whether the PMS cut-offs differ.** Both test repos are open-source Laravel apps with different commit habits; PMS may not match them.
- **Whether a cheaper model's review misses defects that would cost you later.** No study measures this; brief 42 should.
- **Effort levels (low, medium, high).** I found no evidence on when a higher effort level pays for itself; brief 10 covers it.
- **Cursor's "Auto" mode.** Its docs redirected to an unrelated domain, so I didn't use them.
- **Some numbers I couldn't re-check myself.** The page-body numbers for SWE-Router, the timeout cascade's latency, and the 37.75% difficulty-labelling result were read by a research helper. I confirmed only the abstracts: the web-fetch hourly limit ran out.

## 10. Which other briefs should know

- **90 (routing rulebook):** use section 5 as the starting table, and keep impact and likelihood as separate axes.
- **42 (how much review):** review rounds per tier, and Opus deep-check only on places that are both impact-flagged and reviewer-flagged.
- **43 (testing models on my own code):** the exploration rule (1 in 10) and the advisor experiment.
- **24 and 91 (why workboy is slow; workflow redesign):** the ceiling loophole, and the LIMIT verdicts that inflate failure counts.
- **20 (where tokens go):** the routing log fields.

## Sources (all accessed 17 Dec 2026)

Papers on arXiv are cited by their ID: https://arxiv.org/abs/ followed by the ID.

**LLM routing and cascades**
1. SWE-Router, Son et al., 2607.00053, 30 Jun 2026. Abstract confirmed by me; numbers helper-read.
2. What makes software issue resolution tasks difficult for agents?, Al-Haque and Johnson, 2608.18280, Aug 2026. Helper-read.
3. LLMs as judges of difficulty in programming, Tabib and Deedar, 2511.18597, Nov 2025. Helper-read.
4. TwinRouterBench, Yang et al., 2605.18859, v5 Oct 2026. Helper-read.
5. Agent Psychometrics, Ge et al., 2604.00594, v2 Jul 2026. Helper-read.
6. Disentangling task difficulty from run-level failure, 2610.05572, 4 Oct 2026. Abstract confirmed by me.
7. RouteLLM, Ong et al., 2406.18665, 2024; repo https://github.com/lm-sys/RouteLLM. Helper-read.
8. LLMRouterBench, 2601.07206, 12 Jan 2026. Helper-read.
9. RouterArena, 2510.00202, ICLR 2026. Helper-read.
10. When simple kNN beats complex learned routers, 2505.12601, v2 May 2026. Helper-read.
11. Model cascading for code, 2405.15842, v2 Feb 2025. Helper-read.
12. Reducing inference cost of coding agents with timeout cascades, Zhou et al., 2611.24324, 19 Nov 2026. Abstract confirmed by me.
13. Relay-Router, 2612.10269, 8 Dec 2026. Helper-read.
14. Claude Code advisor tool docs, https://code.claude.com/docs/en/advisor.md, undated. Read by me.
15. The advisor strategy, Anthropic blog, https://claude.com/blog/the-advisor-strategy, 9 Apr 2026. Helper-read.

**Software-engineering rework research**

16. Deep just-in-time defect prediction: how far are we?, Zeng et al., ISSTA 2021, https://zhangyuqun.github.io/publications/issta2021.pdf. Numbers confirmed by me.
17. A large-scale empirical study of just-in-time quality assurance, Kamei et al., IEEE TSE 2013. Helper-read.
18. Predicting faults from cached history, Kim et al., ICSE 2007; and BugCache for inspections, Rahman et al., FSE 2011. Helper-read.
19. Moser et al., ICSE 2008; Rahman and Devanbu, ICSE 2013. Helper-read.
20. Evaluating SZZ implementations, Lyu et al., arXiv 2308.05060, 2023; Herzig and Zeller, MSR 2013. Helper-read.
21. Agile effort estimation: have we solved the problem yet?, Tawosi et al., IEEE TSE 2022, 2201.05401; story points with LLMs, 2603.06276, 2026. Helper-read.
22. Where do AI coding agents fail?, 2601.15195, MSR 2026; Who finishes the job?, 2609.26847, 2026. Helper-read.

**Internal sources (read by me)**
- `data/plans/stage-routing-brainstorm.md`
- `data/history/2026-12-14-*.md`
- `models.toml`
- `pipelines/pms-feature.toml`
- `engine.py`, specifically `escalate()`, `stage_ceiling()` and `package_model()`
- `data/reviews/*` and `data/run-logs/*/eta-stmt2.tar.gz`, used for aggregate counts only

**Test repositories:** https://github.com/akaunting/akaunting and https://github.com/bagisto/bagisto, cloned 17 Dec 2026.

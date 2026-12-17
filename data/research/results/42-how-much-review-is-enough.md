# 42. Review design: most real findings per dollar

> **Read this first**
> 1. Your 7-case replay cannot tell Opus, Haiku or the tiered review apart yet. 9 serious problems is too few (Opus 9 of 9 vs Haiku 7 of 9 is a coin-flip difference, p = 0.5). What it does show: Haiku and Sonnet together found more real problems than Opus (28 of 32 against 25) for about a third of the cost.
> 2. The money is in the Opus deep check, not the cheap layers. In workboy's own PR reviews it wrote 19 of the 26 serious findings alone and took 46-80% of the cost; the Sonnet reviewers added no serious finding of their own. So: rule checks become scripts, the Sonnet layer becomes two cheap, different "finders", Opus stays on risky files and checks the finders' claims, and the fix loop re-reviews only what the fix changed.
> 3. Nothing here is proven on your code yet. Section 8 gives the replay that would prove or kill it: about 40 cases with at least 40 serious problems, each design run twice, graded blind by a panel from two vendors.

Written 2026-12-17. Sources accessed 2026-12-17 unless a line says otherwise.

How to read the labels:
- **[measured]** I computed it here from files in this repo or from my own test in a scratch folder.
- **[source]** A web page or paper says it. The link and its date are in section 12.
- **[guess]** My judgement. Treat it as a hypothesis to test.

---

## 1. What your own data already says (re-analysed)

### 1a. The api-workspace replay (`data/research/review-replay-2026-12/`)

I matched the blind reviews (R1-R4) to the models by comparing file contents with `cases/<n>/`. Then I re-scored the grades for every combination of reviewers. **[measured]** The script is described in section 11.

| Reviewer set | Real problems found (of 32) | Serious found (of 9) | False alarms | Cost for the 7 cases | Cost per serious found |
|---|---|---|---|---|---|
| Opus (original) | 25 | 9 | 0 | $7.20 | $0.80 |
| Haiku | 22 | 7 | 2 | $0.31 | $0.04 |
| Sonnet | 17 | 6 | 2 | $1.96 | $0.33 |
| **Haiku + Sonnet, anything either found** | **28** | **8** | 4 | $2.27 | $0.28 |
| Haiku + Sonnet, only what both found | 11 | 5 | 0 | $2.27 | $0.45 |
| All three | 32 | 9 | 4 | $9.47 | $1.05 |

What this means:
- **Two cheap reviewers beat Opus on total real problems (28 against 25), at 32% of the cost.** They found one serious problem fewer. **[measured]**
- **Voting ("keep only what both found") throws away most of the gain.** It kept 11 of 28 real problems. Taking everything either found and then checking it is the better shape. **[measured]**
- **Each reviewer found problems the others missed:** Opus 4 real problems alone, Haiku 3, Sonnet 3. Only one serious problem was found by Opus alone: case 3, the response body shrinking at the minimum pane height. That is a layout-reasoning bug. **[measured]**
- **The sample is too small to rank the models.** **[measured]**
  - 95% ranges for the share of serious problems found:
    - Opus, 9 of 9: 66-100%.
    - Haiku, 7 of 9: 40-97%.
    - Haiku + Sonnet, 8 of 9: 52-100%.
  - On the serious problems, Opus found 2 that Haiku missed and Haiku found none that Opus missed. The exact McNemar test (the standard test for two reviewers on the same items) gives p = 0.5.
  - On all real problems the split is 7 against 4 (p = 0.55).
  - 4 of the 9 serious problems come from one case (case 4). Resampling the cases puts Haiku anywhere from 62% to 100% of the serious problems.
- **The answer key is only the union of what these reviewers found, checked by graders.** A problem that every reviewer missed is invisible. So "9 of 9" means "found everything the others found", not "found every bug". **[measured]**
- **Two built-in advantages for Opus** (already noted in RESULTS.md): the Opus reviews were the originals, which could run tests and see plan files, and an Opus model graded. Studies find same-family graders score their own family a few points higher (section 3c). **[source]**

### 1b. workboy's own PR reviews (`data/reviews/*/REVIEW-*.json`, `data/run-logs/`)

I read 10 review reports holding 47 findings, which record which stage found each finding. I also read the per-call costs in the run logs. **[measured]**

- **Who found what:**
  - 33 findings were found only by the Opus deep check, 11 by the deep check and a Sonnet reviewer, and 4 only by a Sonnet reviewer.
  - All 4 Sonnet-only findings were Minor.
  - Of the 26 Critical or Major findings: 19 deep check only, 7 both, 0 Sonnet only.
- **Where the money went:**

  | Review run | Total cost | Deep check (Opus) | Sonnet reviewers | Haiku sweep |
  |---|---|---|---|---|
  | Review A, 3 runs | $43.95 | 80% | 4% | 2% |
  | Review B | $6.42 | 46% | 43% | 4% |
  | Review C | $9.32 | 66% | 31% | 1% |

  The first run of Review A alone cost $26.01, including a failed planner and a failed deep-check call.
- **The deep check is not repeatable run to run.** Review A was run twice on the same commit:
  - The first run's deep check reported 1 Major and 4 Minor. The second reported 2 Majors and 6 Minors.
  - No Major appeared in both runs. Only 2 findings overlapped.
  - Caveat: the first run was incomplete (its planner and whole-PR reviewer failed), so the deep check got different inputs.
  - Still, it is direct evidence that one pass of even the strongest reviewer leaves real problems on the table. A second, different pass finds more. **[measured]**
- **The fix loop on a real feature run** (pipeline `pms-feature`, one run in the logs):
  - Round 1 review: 1 Critical, 5 Major, 3 Minor.
  - After the fixes, round 2 found:
    - 6 fixed, 1 partly fixed, 2 Minors not fixed;
    - **1 new Major that the round-1 fixes introduced.**
  - Review plus fixes cost $19.28 of the run's $92.90.
  - The round-2 fixes alone cost about $8.90. They ran as 5 parallel packages, one of them 52 minutes long. **[measured]**
- **The mechanical sweep:**
  - 68 unique rule items in total (96 before removing repeats across re-reviews).
  - About 30% were one rule: closures and arrow functions without a return type.
  - About 30% were another: a plain-words comment on each test step.
  - 2-3 of the "missing return type" items quoted lines that were not closures at all. The Haiku sweep misquoted them. **[measured]**

---

## 2. Question 1: what do published code review systems do?

All rows are **[source]**. Dates and links are in section 12.

| System | Passes | Specialists | False-alarm filter | Deterministic tools | Published numbers |
|---|---|---|---|---|---|
| **GitHub Copilot code review** (Nov 2026) | 3-8 independent generalist reviewers, then aggregation | No; same prompt and tools, different models | Vote threshold (Lite) or an aggregator agent that drops wrong findings, plus a separate severity agent | CodeQL, ESLint, PMD surfaced in reviews (Nov 2025) | Lite (4 small models) precision 69%, recall 57%, $0.19/review. Balanced (3 strong) 75%/61%, $1.18. Max (8 mixed, including 2 Opus 5.5) 73%/67%, $7.90. **Mixing model families raised critical-bug recall from 61.3% to 66.2% at equal cost.** Diminishing returns after the third run. 29% of reviews post nothing. |
| **Cursor Bugbot** | Early: 8 parallel passes, each with the diff in a different random order, then majority vote, merge and a validator model. Later: one agentic reviewer that picks where to dig. | No | Validator model; drops bugs seen by only one pass; dedupes against earlier runs | Not stated | Resolution rate (an AI judges whether the author fixed it) rose from 52% to over 70% across 40 experiments. |
| **Claude Code `code-review` plugin** (open source) | Haiku gate (skip trivial or draft PRs), Sonnet summary, then 4 parallel reviewers: 2 Sonnet for written rules, 2 Opus for bugs (one diff-only, one security and logic) | Split by rules vs bugs | A separate validation agent per finding: Opus for bugs, Sonnet for rule issues. Failed findings are dropped. The README's 0-100 score with threshold 80 is no longer in the command file. | **None. Explicitly "do not run the linter"; anything a linter catches is listed as a false positive.** | n/a |
| **Anthropic's managed Code Review** (Mar 2026) | Team of agents in parallel, depth scales with PR size | Not detailed | Verification step, then severity ranking | Not stated | Substantive comments on 54% of PRs (was 16%). Under 1% marked incorrect by users. **$15-25 and about 20 minutes per review.** Re-reviews look only at what changed and skip when nothing did. |
| **OpenAI Codex review** | One model trained for the job, with repo access and the ability to run code | No | Trained for precision; "accept modestly lower recall"; only P0/P1 issues by default | Lint and format left to CI | 52.7% of comments lead to a code change. |
| **CodeRabbit** | Parallel agents including a verification agent | Some | Each finding checked for evidence before posting | **50+ linters and security scanners in a sandbox** | None published |
| **Atlassian RovoDev** (paper) | Strong model generates | No | Cheap model fact-check (little effect), then a small trained classifier predicting "will this lead to a code change" (+15-20 points) | Not stated | 38.7% of bot comments resolved, against 44.5% for human comments. |
| **Greptile** | One pass | No | Asking the model to score itself 1-10 was "nearly random". What worked: blocking comments similar to ones the team down-voted before. | Not stated | Address rate rose from 19% to over 55%. |
| **Qodo PR-Agent** (open source) | Generate, then a self-reflection call scoring 0-10 | No | Score threshold (default 0, off). Self-reflection was later removed from `/improve`. | Optional risk checks on sensitive paths | n/a |
| **Google** (AutoCommenter 2024; Tricorder 2018) | Model comments only on changed lines | Per best-practice rule | Per-rule confidence thresholds; a check is disabled once over 10% of its comments are "not useful" | Tricorder: analyzers come first; code review is "the sweet spot" for showing their results | AutoCommenter useful ratio 54-66%; about 40% of comments resolved. |
| **SWR-Bench** (academic, FSE 2026) | Run the same reviewer n times, then merge with one call | No | Merge step | No | Cheap model with 5 runs beat a single-pass top model on F1 (a combined precision-and-recall score). Diminishing returns after about 5 runs. Absolute precision on real PRs is low (about 15-30%). |

**Patterns that recur** **[source, my summary]**
1. **Several passes, then aggregation.** Copilot, Bugbot, Claude, Ellipsis and SWR-Bench all do this. Repeated or mixed passes buy recall; a vote or verifier buys precision back.
2. **A per-finding verifier before anything is shown,** answering yes or no with evidence. Numeric self-scores are fading: Greptile found them near-random, and Claude's plugin and PR-Agent dropped theirs.
3. **Cheap model for triage, strong model for judgement.** Claude uses Haiku to gate and Opus to validate. RovoDev uses a strong generator and a small judge.
4. **Deterministic tools are either run first or kept out entirely,** never re-done by a model. Copilot and CodeRabbit run them; Claude and Codex leave them to CI.
5. **Silence is a feature.** Copilot posts nothing on 29% of reviews; Codex flags P0/P1 only.

Your current workboy review already has most of this: a Haiku sweep, Sonnet slice reviewers and an Opus deep check that confirms or rejects. **[measured, from `review_stages.py`]** The gaps against the field:
- **Rule checks are done by a model.** The field runs a tool or skips them.
- **There is no second independent pass.** Your own data shows one deep-check pass misses Majors that a second pass finds.
- **Re-reviews and fix rounds re-read the whole change.** Anthropic's managed review looks only at the delta.

---

## 3. Question 2: would two cheap reviewers from different vendors beat one Opus?

**Short answer [guess, from the evidence below]:**
- On how many real problems are found: probably yes, at 10-35% of the cost, if their findings are then checked.
- On the rare hard-reasoning serious bug: not reliably.
- For company code: only after brief 62 says code may go to that vendor.

### 3a. Evidence for
- **Your replay:** two cheap reviewers from one vendor already found 28 real problems against Opus's 25, at 32% of the cost. **[measured]**
- **Copilot's offline test:** mixing model families raised critical-bug recall 4.9 points over repeating one model, at the same $3 per PR. Its Max tier includes two Opus 5.5 reviewers among GPT models. **[source]**
- **A single-author case study** (one organisation, 154 confirmed issues):
  - Adding a second model from a different provider raised coverage from 34% to 57%.
  - 57% of defects were found by exactly one model.
  - Not peer-reviewed, and no false-alarm data. **[source]**

### 3b. Evidence against
- **Errors are correlated, and more so as models get stronger.** When two models are both wrong, they give the same wrong answer 60% of the time (350+ models studied). Being from the same company adds only about 2-7 points to that. So "different vendor" buys less independence than it sounds. **[source]**
- **Repeated sampling of one good model plus a merge step is a strong, cheaper baseline.** In the "Rethinking Mixture-of-Agents" study, mixing in weaker models hurt more than diversity helped. **[source]**
- **More false alarms.** Your union had 4 false alarms against Opus's 0. Copilot's mixed Max tier had slightly lower precision than Balanced (73% against 75%). **[measured, source]**
- **No study compares head-to-head** two cheap cross-vendor reviewers against one top model on real code review with precision reported. **[source: none found]**

### 3c. Prices that matter (USD per million tokens, vendors' own pages, page dates not shown)

| Model | Input | Output | Note |
|---|---|---|---|
| Claude Haiku 5.5 (prompt ≤100k) | 0.10 | 0.50 | 5x price above 100k tokens |
| Claude Sonnet 5.5 | 2.00 | 10.00 | |
| Claude Opus 5.5 | 4.00 | 20.00 | |
| OpenAI GPT-6 Luna (cheapest) | 0.05-0.10 | 0.25-0.50 | OpenAI's two pages disagree |
| Gemini 3.1 Flash-Lite | 0.25 | 1.50 | Free tier **uses your data to improve products**: not for company code |
| DeepSeek Flash | 0.15-0.30 | 0.60-1.20 | Half price off-peak |
| GLM-5.3-Flash | 0.15 | 0.50 | |

All **[source]**; links in section 12. A cheap second reviewer from another vendor costs about the same as Haiku: roughly $0.05 per review at your replay's sizes. **[guess, from token counts in the replay meta files]**

### 3d. The privacy line
- api-workspace is your own project. A second vendor there is a cost-and-quality question only.
- The company project (PMS) is company code. The READ-FIRST rules say company code must not go to an outside model. So for the PMS, the "second vendor" can only be another Claude model or a second Haiku pass with a different diff order (Bugbot's trick), until brief 62 decides otherwise. **[guess]**

---

## 4. Question 3: when should the fix-and-review loop stop?

### Evidence
- **Most of the gain comes in round 1:**
  - Self-Refine's code optimisation scores went 22.0 → 27.0 → 27.9 → 28.8 over 4 rounds.
  - A 2026 study of repair loops (3 models, up to 10 rounds) found the first 3-4 rounds give most of the gain, and the gain is near zero after rounds 5-7. **[source]**
- **Fix rounds introduce new problems.** Iterative "improvement" rounds raised critical security vulnerabilities by 37.6% after five rounds in one study. Your own run: round 2 found a new Major that round 1's fixes caused. **[source, measured]**
- **Self-correction works only with outside feedback** (tests, linters, a different checker). Without it, models often make things worse. **[source]**
- **Humans:** at Google, over 80% of changes need at most one round of resolving comments. **[source]**
- **What tools do:** Anthropic's managed review re-reviews only what changed, and skips when nothing changed and no Important finding is open. Aider caps lint-and-test repair at 3 tries. Sourcery caps automatic re-reviews at 5. **[source]**

### The stop rule I propose (pipeline loop, not your manual PR reviews) **[guess, to be tested in section 8]**
1. **Scripts and tests run in every round** before any model reads the change. This is your `checks-2` stage plus the rule scripts from section 5.
2. **Only Critical and Major findings go into the loop.** Minors are fixed once, at the end, in one cheap pass with no re-review, or listed for you.
3. **Round 2 reviews the fix's diff plus every open finding,** not the whole feature again. That is where the new Major in your run came from. Opus looks at the whole feature again only if the fix touched a risky file (money, auth, migrations, sync) that the first review had not flagged.
4. **Stop when any of these is true:**
   - no Critical or Major is open;
   - the same finding comes back after being marked fixed (the loop is going back and forth);
   - the fix diff grows past the original change's size;
   - 2 rounds are done.
   Then park with a one-screen summary. The cap of 2 is what you have now; keep it.
5. **Stop early when nothing changed** (same diff hash). Anthropic's review does this. Today `review` can be revisited 3 times.

**This conflicts with one of your own decisions.** Your memory notes say a re-review means "verify threads then re-review the whole feature" (decided 2026-11-29 for PR reviews). Rule 3 above applies only to workboy's internal build loop, not to the PR reviews you post. The replay in section 8 should test both before you change either.

---

## 5. Question 4: which checks should be scripts, not models?

### What I tested **[measured]**
I wrote about 80 lines of prototype checks in a scratch folder:
- a PHP script that uses PHP's own tokenizer to find closures and arrow functions without a return type;
- about 12 one-line pattern checks.

I ran them on the exact lines your Haiku sweep had flagged in past reviews.

- **Caught 39 of the 68 recorded rule findings (57%).**
  - My first version caught 32. I then fixed two checks after seeing what they missed (the tenant-migration rule and bare integers in tests).
  - So 39 is tuned on the same data and somewhat optimistic.
- **0 false flags on 18 rule-following lines I wrote.** A small, self-made test; precision on your real code is not yet measured.
- **Speed:** the closure check read 99 real PHP files in 0.04 seconds. A Haiku sweep took 20-290 seconds per review.
- **What stays with a model:**
  - "every test step has a plain-words comment" (20 of the 68 items);
  - "a model is queried directly where a service method exists";
  - "a test fakes a real-looking row";
  - the forbidden-vocabulary rule, unless you turn it into a word list.

I could not run PHPStan or Rector here: auto mode blocked running the downloaded tools, and Composer could not download through the proxy. I checked by reading their source that the rules below exist.

| Rule (plain words) | Tool that enforces it | Verified how |
|---|---|---|
| Closures and arrow functions declare a return type | Detect: my tokenizer script, or a PHPStan custom rule. Fix: Rector `ClosureReturnTypeRector` and `AddArrowFunctionReturnTypeRector` (they only add types they can infer, so they are fixers, not full detectors). Methods: PHPStan `missingType.return`. | Rule files read in Rector's repo, commit `db2ce40e` (2026-12-17) |
| Tenant migrations use plain `Schema::`, not `Schema::connection('tenant')` | `spaze/phpstan-disallowed-calls`: `disallowedStaticCalls` with `allowExceptIn` / `disallowIn` on the migrations path | Docs read in its repo, commit `c4be58ea` (2026-12-09) |
| No `app()` or `resolve()` to get a service (Livewire actions, services) | Same package, `disallowedFunctionCalls`, `allowIn` for providers | Same |
| No `Log` facade in tests; no faking `Gate::before` in tests | Same package, `disallowedStaticCalls` with `allowExceptIn: tests/*` | Same |
| Status, type and source set as enum cases, not bare integers; enum columns cast to the enum class; enum validation via `Rule::enum` | Semgrep custom rules, or my regex prototype (caught 6 of 6, 1 of 1, 2 of 2) | Prototype run **[measured]** |
| Eager loads list their columns | Semgrep or regex (caught 2 of 3) | Prototype run **[measured]** |
| Test classes carry a group tag | 10-line file-level script | Not run on real files |
| Secrets, vulnerable dependencies | gitleaks, `composer audit`, `npm audit` | **[source]**, not run |
| Only changed lines | PHPStan baseline, Semgrep `SEMGREP_BASELINE_REF`, reviewdog `added` filter, or passing `git diff --name-only` | **[source]** |

**Why scripts first, beyond cost** **[source, measured]**
- Google's rule for checks shown at code review: under 10% "not useful". A check that stays above that is switched off until fixed.
- Your notes record why a flat rule checklist hurts: "a flat rule checklist makes an agent find whatever is cheapest to check... cheap checks crowd out real ones".
- Scripts take that work off the model, return the same answer every run, and can block before review starts. The fix agent then gets them as outside feedback, which is the kind that makes fix rounds work.

The money saved is small: the sweep is 1-4% of review cost. The gains are:
- one model stage fewer;
- no misquoted items;
- rule breaks fixed before any reviewer spends tokens on them.

This keeps your rule that the mechanical sweep always runs. It just stops being a model.

---

## 6. The design

### 6a. workboy's PR review and the feature pipeline's review stage
1. **Rule scripts and tests** (no model).
   - Block on failures in changed lines; report counts in the appendix, as you do today.
   - The Haiku sweep stays only for the rules no script covers: test-step comments, vocabulary, direct model queries.
2. **Two cheap finders per slice, different from each other.**
   - Replace each Sonnet slice reviewer with Haiku + Haiku. The second pass gets the files in a different order and a "look for what a careful reviewer would miss" brief (Bugbot's random-order trick).
   - Once brief 62 allows it, use Haiku + one other vendor's cheap model for non-company repos.
   - Keep every candidate either finder raises. Do not vote.
3. **Opus deep check, the same scope as today.**
   - It still reads every hunk in money, auth, permission, migration and sync files. Your quality rule allows no cut there.
   - For other files it does not explore freely; it **verifies** each finder candidate yes or no, with evidence.
   - It **down-ranks** a doubtful serious finding instead of deleting it. Verifier studies show 12-25% of true bugs wrongly dropped otherwise.
4. **A second, cheap Opus look only on risky files when the change is large.** Your own data shows one deep pass misses Majors. Run it only above a size threshold; Copilot saw diminishing returns after the third pass.
5. **Merge, dedupe and record:** your merge script, unchanged.

Expected effect **[guess]**:
- Sonnet reviewer spend (4-43% of a review) drops to about a tenth.
- Deep-check exploring on non-risky files drops.
- Serious recall should hold or rise, because the second pass adds diversity. The replay has to show that.

### 6b. api-workspace's pre-commit reviewer
| Weekly limit | Reviewer |
|---|---|
| Relaxed | Opus, as today. Unused limit is waste. |
| Tight | Haiku + Sonnet in parallel (or Haiku + another vendor's cheap model), then one short Opus verify call on their serious candidates only. Opus explores only when a risky path is touched. |

The tiered review's main loss came from Opus re-reading everything with a fixed ~36k-token start-up cost on small changes. A verify-only call is much shorter. **[guess, from RESULTS.md round 2]**

### 6c. The loop
Section 4's stop rule.

---

## 7. What this costs and saves (rough) **[guess, from your logs]**

| Item | Today | Design |
|---|---|---|
| PR review, medium change (Reviews B and C above) | $6-9 | Sweep about $0. Finders about $0.20 instead of $2-3 of Sonnet. Deep check about the same on risky files, less elsewhere. **About $4-6.** |
| PR review, large and risky (Review A, first run) | $26 | Mostly deep check on risky files. Savings come from fewer failed calls and the verify-only mode: maybe 20-30%. |
| Feature run's review and fix loop (the logged run) | $19 of $93 | Round 2 reviews the fix diff only; Minors fixed once without re-review: maybe $12-14. |

These are guesses until section 8 runs.

---

## 8. The replay runs that would prove it

**Goal:** decide, with your own code, whether the design finds at least as many serious problems as today's Opus, for less money and time.

### The cases
**Target: at least 40 serious problems,** so that only clear differences are trusted; see "Size" below.
1. **The 7 api-workspace cases you have.**
2. **The PMS reviews in `data/reviews/`.**
   - 47 findings are on record. 26 are Critical or Major, and you approved all 6 you ruled on.
   - Rebuild each reviewed commit in a worktree, as `run_replay.sh` does.
   - Keep these runs on your machine and Claude models only (company code).
3. **Seeded cases, which grow the sample cheaply.**
   - Take past commits that fixed a review finding or a bug, in api-workspace and the PMS.
   - Revert just the fix, so the known bug comes back.
   - Each such case has a known serious problem, with no grader judgement needed.
   - Aim for 20-30.

### The designs to compare (each run twice, to see run-to-run variation)

| | Design |
|---|---|
| A | Today: Opus reviewer for api-workspace; the full workboy pipeline for PMS |
| B | Haiku + Haiku in a different file order, everything either finds |
| C | Haiku + one other vendor's cheap model (api-workspace only) |
| D | B or C, then an Opus verify-only call on their serious candidates |
| E | Section 6: scripts, two finders, Opus deep check on risky files plus verification |

### Grading (fixes the biases in round 1)
1. **Blind, with a panel from two vendors:** Opus and one other vendor's strong model, for api-workspace cases.
2. **Each review graded twice,** with the order of findings swapped.
3. **You rule on every serious problem that one design found and another missed.**
   - These "discordant" findings are the only ones that decide the comparison.
   - Expect about 10-20 per run; about 2 minutes each.

### Size
- The comparison rests only on discordant findings.
- If designs disagree on about a third of serious problems, a 2-to-1 advantage needs about 200 serious problems to reach the usual 5% significance. Fewer than 50 serious problems can detect only a large gap. **[source: McNemar sample-size formulas; numbers computed by the research helper]**
- So do not wait for significance. Decide by this rule, written down before running:
  > Adopt D or E if, over all cases, it misses at most 1 serious problem that A found, finds at least as many real problems, has at most 1 false alarm per 5 reviews, and costs at most 60% of A.

### Cost of the replay
About **$250-300 at API prices**, or the equivalent share of the weekly limit:
- 40 cases × 5 designs × 2 runs;
- A at about $1-3 per case, the cheap designs at $0.05-0.70;
- grading at about $0.15 per review. **[guess, from your round-1 and round-2 costs]**

Run it in a week when the weekly limit would otherwise go unused.

### Tools
Reuse `tiered/run_replay.sh`, `grade.py` and `score.py`. The changes are:
- a `--design` switch;
- a second grader command;
- an order-swap flag;
- a discordant-findings sheet for you.

---

## 9. What to do next
1. **Now, no risk:** add the rule scripts (PHPStan + disallowed-calls + Rector in dry-run, or my prototype checks) as a step before review in the PMS pipeline. Measure their false-flag rate on the next 5 reviews. Retire the Haiku sweep for the rules they cover.
2. **Now:** change the fix loop as in section 4: Critical and Major only; round 2 reviews the fix diff plus open findings; oscillation and size stops.
3. **This week:** build the seeded cases and run the replay in section 8, starting with designs A, B and D (no outside vendor needed).
4. **After brief 62:** add design C for non-company repos.
5. **After the replay:** if E holds up, replace the Sonnet slice reviewers in `review_stages.py` and update `commands.md`. Workboy's rules say a stage change must update that file in the same commit.

## 10. What I could not find out
- **Whether a second vendor's cheap model catches the reasoning bugs Haiku misses.** No published head-to-head exists, and I could not run models here: no paid API calls, and no Claude CLI on your account.
- **PHPStan and Rector on real code:** not run here. Auto mode blocked running the downloaded tools and Composer could not download. Their false-flag rate on your code is unknown.
- **Precision of my prototype on your real code:** tested only on 18 lines I wrote.
- **Some web pages:** the web fetch hourly limit ran out. Several vendor pages were read by research helpers; I re-checked only Copilot's numbers myself. Unverified: Kimi prices, Graphite's design, the Slevomat and Pint docs.
- **Price page dates:** most vendor price pages show no date. OpenAI's two pages disagree on its cheapest model.

## 11. Which other briefs should know
- **24 (why workboy is slow and costly):** the deep check is 46-80% of review cost, and failed planner or deep-check calls added to one $26 run.
- **41 (agents that check their own work), 52 (skill, hook, script or agent):** the rule scripts and the "outside feedback makes fix rounds work" evidence.
- **43 (testing models on my own code):** the replay method, the seeded-bug idea and the sample-size warning.
- **62 (what leaves my machine):** cross-vendor review needs its answer for company code. Gemini's free tier uses your data.
- **90 (routing rulebook), 91 (workflow redesign):** sections 4 and 6.
- **15 (benchmarks):** published review benchmarks show 15-30% precision on real PRs, far below vendors' own numbers.

How I measured, so it can be redone:
- Blind reviews were mapped to models by matching file hashes against `cases/<n>/*.md`.
- Every stage combination was re-scored from `grades/case-<n>.json`. Bootstrap ranges come from 5,000 resamples of the 7 cases; exact intervals are Clopper-Pearson; tests are exact McNemar.
- Stage attribution comes from the `found_by` field in `REVIEW-*.json`. Costs come from `calls/*/meta.json` in the run logs.
- The prototype rule checks ran against the `quote` and `file` of each unique `mechanical` item.
- The scripts were kept in a scratch folder outside the repo and are not part of this commit.

## 12. Sources (all accessed 2026-12-17)
- GitHub, "More agents, fewer blind spots: inside GitHub Copilot code review", 2026-11-30 (the page copy served was stored 2026-12-01; I read this one myself): https://blog.github.com/ai-and-ml/github-copilot/more-agents-fewer-blind-spots-inside-github-copilot-code-review/
- GitHub, "60 million Copilot code reviews and counting", 2026-03-05: https://blog.github.com/ai-and-ml/github-copilot/60-million-copilot-code-reviews-and-counting/
- GitHub changelog, linter integration in Copilot code review, 2025-11-20: https://github.blog/changelog/2025-11-20-linter-integration-with-copilot-code-review-now-in-public-preview/
- Cursor, "Building Bugbot", 2026-01-15: https://cursor.com/blog/building-bugbot
- Anthropic, code-review plugin command file (main branch, undated): https://raw.githubusercontent.com/anthropics/claude-plugins-official/main/plugins/code-review/commands/code-review.md
- Anthropic, "Code Review" blog, 2026-03-09: https://claude.com/blog/code-review
- Claude Code docs, Code Review for pull requests (undated): https://code.claude.com/docs/en/code-review-pull-requests.md
- OpenAI, "Scaling code verification", 2025-12-01: https://alignment.openai.com/scaling-code-verification/
- CodeRabbit, agentic code validation, 2026-10-05: https://coderabbit.ai/blog/how-coderabbits-agentic-code-validation-helps-with-code-reviews
- Atlassian RovoDev paper, 2026-01-20: https://arxiv.org/html/2601.01129v2
- Greptile, "Make LLMs shut up", 2024-12-18: https://greptile.com/blog/make-llms-shut-up
- Qodo PR-Agent source, tag v0.31 and main configuration: https://raw.githubusercontent.com/qodo-ai/pr-agent/main/pr_agent/settings/configuration.toml
- Google AutoCommenter, 2024-05-22: https://arxiv.org/html/2405.13565v1
- Google, "Lessons from building static analysis tools", CACM April 2018: https://cacm.acm.org/magazines/2018/4/226371-lessons-from-building-static-analysis-tools-at-google/pdf
- Tricorder, ICSE 2015: https://www.cs.umd.edu/class/spring2019/cmsc414/papers/tricorder-building-a-program-analysis-ecosystem.pdf
- SWR-Bench, accepted 2026-03-24: https://arxiv.org/pdf/2509.01494
- Kim et al., "Correlated Errors in Large Language Models", ICML 2025: https://arxiv.org/abs/2506.07962v1
- Goel et al., "Great Models Think Alike", ICML 2025: https://arxiv.org/pdf/2502.04313
- Li et al., "Rethinking Mixture-of-Agents", 2025-02-02: https://arxiv.org/abs/2502.00674
- Stone, multi-model code review case study (preprint), 2026-06-03: https://zenodo.org/records/20519585
- Du et al., LLM filtering of static-analysis alarms, 2026-01-26: https://arxiv.org/html/2601.18844v1
- Xiong & Zhang, "Sifting the Noise", 2026-01-30: https://arxiv.org/html/2601.22952v1
- Awuni et al., "Who Judges Matters", 2026-09-15: https://arxiv.org/pdf/2609.17857
- Self-Refine, NeurIPS 2023: https://ar5iv.labs.arxiv.org/html/2303.17651
- Huang et al., "LLMs Cannot Self-Correct Reasoning Yet", ICLR 2024: https://arxiv.org/abs/2310.01798
- Kamoi et al., self-correction survey, TACL 2024: https://arxiv.org/abs/2406.01297
- "Is Three the Magic Number?" repair loops, 2026: https://huggingface.co/papers/2607.05197.md
- "Security Degradation in Iterative AI Code Generation", 2025: https://arxiv.org/abs/2506.11022v2
- Sadowski et al., "Modern Code Review: A Case Study at Google", 2018: https://storage.googleapis.com/gweb-research2023-media/pubtools/4476.pdf
- Aider, lint and test docs (undated): https://aider.chat/docs/usage/lint-test.html
- Sourcery, anatomy of a review (undated): https://docs.sourcery.ai/reviews/anatomy-of-a-review.md
- Dietterich, statistical tests for comparing learners, Neural Computation 1998: https://web.engr.oregonstate.edu/~tgd/publications/dietterich-approximate-statistical-tests-nc1998.pdf
- SAS, McNemar power formulas (undated): https://support.sas.com/documentation/cdl/en/statug/68162/HTML/default/statug_power_details57.htm
- Prices: Anthropic https://platform.claude.com/docs/en/about-claude/pricing ; OpenAI https://developers.openai.com/api/docs/models/compare and https://developers.openai.com/api/docs/pricing ; Google https://ai.google.dev/gemini-api/docs/pricing ; DeepSeek https://api-docs.deepseek.com/quick_start/pricing/ ; Z.ai https://docs.z.ai/guides/overview/pricing (all undated pages)
- Rector rules: `rules/TypeDeclaration/Rector/Closure/ClosureReturnTypeRector.php` and `rules/TypeDeclaration/Rector/ArrowFunction/AddArrowFunctionReturnTypeRector.php` in https://github.com/rectorphp/rector (commit db2ce40e, 2026-12-17)
- phpstan-disallowed-calls docs, `docs/allow-in-paths.md`: https://github.com/spaze/phpstan-disallowed-calls (commit c4be58ea, 2026-12-09)

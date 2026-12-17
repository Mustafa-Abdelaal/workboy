# 43. Testing models and agents properly on my own work

> **Read this first**
> - **Eight cases can't tell two models apart.** On 8 shared cases, a difference only counts when one model wins at least 6 cases and the other wins none. To detect a 20-point gap (90% against 70%) you need about 50 shared cases. A 10-point gap needs 150 to 250.
> - **Your current benches already show this:** none of the gaps in the review replay is statistically real. Half the PMS hard bench's cases were solved by every model. The keyword grader agreed with the blind grades barely better than chance (kappa 0.15). Offload's promote rule would promote a 70%-good model about 1 time in 5.
> - **What to do next:** build a small harness of your own. Mine cases from merged PRs and from your review records. Test every pair of models on the same cases and compare them with a paired test. Grade fixes by running tests. Grade reviews with a blind judge from a third model family, which must quote file and line. Replace the promote and demote thresholds with the rule in section 4. No existing tool covers everything. Inspect AI comes closest and is worth adopting for agent runs later.

Written 17 Dec 2026 by a research agent. "Measured" means I computed or ran it in a scratch copy. "Source" means a published page; the link and its date are given, and I checked each one on 17 Dec 2026. "Guess" means my judgment.

No company code, names or data went to any web search or outside model. Everything was run on copies, with no database, no paid API and no model calls. Throughout, **case** means one task with a known right answer. **Paired** means both models get the same cases, so you compare them case by case.

---

## Contents

1. How many cases do you need? The statistics, plainly
2. Building cases from your fixed bugs and merged PRs
3. Grading blind and cheaply, and when a model can grade
4. When to promote or demote a model
5. Is there an existing tool that fits?
6. The eval plan
7. The harness to build
8. What to do next, what I could not find out, and which briefs should know

---

## 1. How many cases do you need?

### 1.1 Why a gap on a few cases means little

Two models are mostly right or wrong on the same cases: easy cases are easy for both. Only the cases where they disagree carry information. A case is **discordant** when one model got it and the other did not. The right test for "is A better than B on the same cases" is **McNemar's exact test**. It looks only at the discordant cases and asks: if the models were equally good, how surprising is this split?

- Source: McNemar, "Note on the sampling error of the difference between correlated proportions or percentages", *Psychometrika* 12(2), 153-157, June 1947, https://doi.org/10.1007/BF02295996. The exact version of the test is a binomial (sign) test on the discordant cases alone. That part is textbook statistics, and my script computes it.

**Measured.** This is the smallest split that counts as a real difference (two-sided, p < 0.05):

| Cases where the models disagreed | Smallest split that counts |
|---|---|
| 1 to 5 | none; no result is enough |
| 6 | 6 to 0 |
| 7 | 7 to 0 |
| 8 | 8 to 0 |
| 9 | 8 to 1 |
| 10 | 9 to 1 |
| 12 | 10 to 2 |

A bench of 8 cases usually has 2 or 3 discordant cases between two decent models, so it can never show a real difference.

### 1.2 How many cases a real comparison needs

**Measured** by simulation, 20,000 runs per row. The test is the exact paired test, aiming for an 80% chance of detecting a gap that really exists, with a 5% false-alarm rate. "Disagree" is the share of cases where exactly one of the two models succeeds. Typical values are 20-35%.

| True success rates | Disagree | Paired cases needed |
|---|---|---|
| 90% vs 60% | 35% | about 30 |
| 90% vs 70% | 25% | about 55 |
| 85% vs 70% | 25% | about 95 |
| 80% vs 70% | 20-30% | 175 to 250 |
| 90% vs 85% | 10% | about 350 |

**Measured.** How often your bench sizes would detect a real 20-point gap:

| Cases | 90% vs 70% | 80% vs 60% |
|---|---|---|
| 8 | 0% | 0% |
| 20 | 20% | 20% |
| 30 | 48% | 41% |
| 50 | 81% | 70% |

Comparison with a published formula:
- Source: Evan Miller (Anthropic), "Adding Error Bars to Evals" (arXiv 2411.00640, 1 Nov 2024; Anthropic page 19 Nov 2024). https://arxiv.org/abs/2411.00640 and https://www.anthropic.com/research/statistical-approach-to-model-evals
- It gives five recommendations: use standard errors, cluster them when questions come in groups, reduce noise within a question by sampling it several times, analyse paired differences, and do a power analysis.
- Its sample-size formula gives somewhat smaller numbers than my exact test: 41 instead of 55, 149 instead of 175. That is because it uses the normal approximation, which is optimistic at small sizes.

For small evals, use exact or Bayesian methods instead of the normal approximation:
- Source: Bowyer, Aitchison & Ivanova, "Position: Don't use the CLT in LLM evals with fewer than a few hundred datapoints" (arXiv 2503.01747, v3 28 May 2025). They found that normal-approximation error bars badly understate uncertainty at small sizes. They recommend Wilson or Bayesian intervals for one model and Bayesian intervals for comparing two. https://arxiv.org/abs/2503.01747
- They publish a small library, `bayes_evals`, with `paired_comparisons`. https://github.com/sambowyer/bayes_evals

### 1.3 How close the true rate can be, for one model

Often the routing question is not "A against B". It is "is this cheap model good enough for this category?" Then you need a lower bound on its true success rate.

**Measured.** Wilson 95% intervals, and one-sided 95% lower bounds (exact):

| Observed | Range the true rate is probably in | You can say it is at least |
|---|---|---|
| 3 of 3 | 44% to 100% | 37% |
| 5 of 5 | 57% to 100% | 55% |
| 7 of 8 | 53% to 98% | 53% |
| 10 of 10 | 72% to 100% | 74% |
| 18 of 20 | 70% to 97% | 72% |
| 28 of 30 | 79% to 98% | 80% |
| 45 of 50 | 79% to 96% | 80% |

This matters for the "with-skill" state in the capability-registry design, which is reached by passing "3 of 3 trials plus at least one task it had not seen". Three of three only shows the true rate is above about 37%. It is fine for deciding "worth teaching further", but not for "safe to route work to".

### 1.4 Run each case more than once

The same model can pass a case on one run and fail it on the next.
- Source: Bjarnason, Silva & Monperrus, "On Randomness in Agentic Evals" (arXiv 2602.07150, 6 Feb 2026). On SWE-bench Verified, a single run's score moved by 2.2 to 6.0 percentage points depending on which run was picked. Detecting a 2-point improvement needed about 9 runs per agent, and a 1-point one about 36. https://arxiv.org/abs/2602.07150
- Source: Miller (above). Sampling each question several times shrinks the noise in each question's score.
- Source: Yao et al., τ-bench (arXiv 2406.12045, 17 Jun 2024). It defines **pass^k**, the chance that all k tries succeed. pass@k only needs one of k to succeed. The best agent then succeeded on under half of the retail tasks, and its chance of succeeding on all 8 of 8 tries was under 25%. https://arxiv.org/abs/2406.12045
- Source: Anthropic, "Demystifying evals for AI agents" (9 Jan 2026): "Because model outputs vary between runs, we run multiple trials." https://anthropic.com/engineering/demystifying-evals-for-ai-agents

For unattended work (workboy), **pass^3** is the number that matters: does it get this right every time? A model that solves a case 1 time in 3 will need rescuing.

### 1.5 Your existing benches, re-read with these tools

**Measured** from the files in `data/research/review-replay-2026-12/` and `data/model-lab/offload/bench-results/2026-11-27-pms-hard/`.

**Review replay.** I paired each real problem (7 comparable cases) across the three reviewers:

| Comparison | Only the first found it | Only the second found it | Exact paired p |
|---|---|---|---|
| Opus vs Haiku, all 32 problems | 7 | 4 | 0.55 |
| Opus vs Sonnet, all 32 | 12 | 4 | 0.08 |
| Haiku vs Sonnet, all 32 | 11 | 6 | 0.33 |
| Opus vs Haiku, 9 serious | 2 | 0 | 0.50 |
| Opus vs Sonnet, 9 serious | 3 | 0 | 0.25 |

None of these clears the usual 0.05 bar. "Opus found all 9 serious problems, Haiku 7" is consistent with Opus being better. It is also consistent with the two being equal, so the decision still rests on judgment.
- Opus vs Sonnet comes closest (0.08).
- The problem list was built from what the reviewers raised, and the original Opus review could run tests. Both of these favour Opus.

**PMS hard bench.** It was run on 16 deployments; 13 have all 8 cases.

| Case | Answers that found it | Partial | Missed |
|---|---|---|---|
| C1, C5, C6, C7 | all | 0 | 0 |
| C2 | 14 | 2 | 0 |
| C3 | 13 | 0 | 2 |
| C8 | 12 | 0 | 1 |
| C4 | 1 | 14 | 1 |

- Four of the eight cases were solved by every model, so they cannot separate anyone.
- C4 was "partial" for 14 of 16 answers. Almost every model failed the same way, which points to an unclear expected answer or rubric, not to the models.
- 9 of the 13 full runs scored exactly 7.5 of 8.
- The prompts also name the business rule that was broken. That makes the bug much easier to spot than in a real review. This is a guess about why the bench is saturated, not something I measured.
- In short, the bench says these models can all find a described bug in a short file. It cannot rank them.

**Keyword auto-grading against the blind grades.** 118 answers had both a keyword pass/fail and a blind grade:
- They agreed on 92 (78%).
- Cohen's kappa is **0.15**. Kappa measures agreement beyond what chance would give.
  - Source: McHugh (2012) puts 0 to 0.20 at "none" and says "any kappa below 0.60 indicates inadequate agreement". https://pmc.ncbi.nlm.nih.gov/articles/PMC3900052
- The keyword grader failed 11 answers that the blind grader judged correct, and passed 15 that were only partial.
- This confirms your experience: keywords are fine as a cheap first filter, never as the grade.

**Same model, three providers.** The same DeepSeek model scored 7.5, 7.5 and 5.0 of 8 depending on the host. On the weak host, three answers (C3, C4, C8) stopped at the 64,000-token output limit before giving a verdict (`stage1-D.log`). Two lessons:
- A model's record should be per deployment, not per model name.
- Every recorded result needs the finish reason: stop, length or error.

**The evidence log** (`evidence.jsonl`, 135 lines, 7 to 16 Dec 2026): 88 good, 45 partial, 2 bad. That is useful, but it is not a sample of how often each model fails:
- You rate what you notice.
- The `code-reviewer` lines come from a Claude reviewer judging Claude implementers, and a judge tends to favour its own family (see 3.2).
- The same model appears under several spellings. For Sonnet alone: `sonnet` (72 lines), `sonnet-implementer`, `implementer-sonnet`, `claude-sonnet-5.5` and `claude-sonnet-5-5`. They will not add up until the names are normalised.

---

## 2. Building cases from your fixed bugs and merged PRs

Two kinds of case are worth building:
- **Fix cases:** "make this change", graded by tests.
- **Review cases:** "review this diff", graded against a known bug.

### 2.1 What others do

**SWE-bench** is the standard recipe.
- Source: Jimenez et al., arXiv 2310.06770, v3 11 Nov 2024. https://arxiv.org/abs/2310.06770
- They kept merged PRs that resolve an issue and change test files, starting from about 90,000 PRs in 12 Python repos.
- They then ran the tests before and after the code change. A PR stays only if at least one test goes from failing to passing (**FAIL_TO_PASS**).
- They also record tests that passed before and after (**PASS_TO_PASS**), to catch breakage.
- About 90,000 PRs became 2,294 cases.

Human screening still threw most of them out:
- Source: OpenAI, "Introducing SWE-bench Verified" (13 Aug 2024). 93 developers screened 1,699 cases, and 68.3% were removed as underspecified or as having unfair tests. https://openai.com/index/introducing-swe-bench-verified/
- Source: OpenAI, "Why we no longer evaluate SWE-bench Verified" (23 Feb 2026). Even the kept set had problems in 59.4% of the hard cases they audited. Tests were "narrow" (only accept one way of fixing) or "wide" (check things the task never asked for), and models had memorised the public fixes. OpenAI now recommends privately written benchmarks. https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/
- Source: Wang, Pradel & Liu (arXiv 2503.15223, ICSE 2026). "29.6% plausible patches induce different behavior than the ground truth patches". Weak tests inflate scores by 6.4 points. https://arxiv.org/pdf/2503.15223

Automated pipelines keep a small share of what they start with:

| Pipeline | Kept | Source |
|---|---|---|
| SWE-rebench | a working build recipe for 31% of repos; re-runs tests and drops flaky ones | https://arxiv.org/html/2505.20411v2 (May 2025) |
| SWE-rebench V2 | about 20% of repos set up on the first try | https://arxiv.org/html/2602.23866v1 (27 Feb 2026) |
| SWE-Bench++ | 8.1% of candidates; includes PHP with PHPUnit; checks flakiness with 3 runs of the reference fix | https://arxiv.org/html/2512.17419v1 (Dec 2025) |
| SWE-bench Multilingual | 43 PHP cases, including laravel/framework | https://swebench.com/multilingual (no date on page) |
| SetUpAgent | on applications rather than libraries, agents did "up to 40% lower" | https://arxiv.org/abs/2503.07701 (10 Mar 2025) |

The last row matters because your PMS is an application.

I found no benchmark built on Laravel applications, as opposed to the framework.
- Source: Laravel's own model benchmark (18 Mar 2026) used 17 greenfield tasks graded by Pest tests. Its follow-up (24 Jul 2026) says models now score near 100% there, and that passing the tests does not show the code is idiomatic Laravel. https://laravel.com/blog/which-ai-model-is-best-for-laravel and https://laravel.com/blog/idiomatic-laravel-ai-coding-agents

**Review cases from real bugs.** The usual trick is to walk from a fix back to the commit that introduced the bug, using blame on the lines the fix changed. That commit's diff becomes the "review this" case. This is the SZZ method.
- Source: Śliwerski, Zimmermann & Zeller, MSR 2005. https://www.st.cs.uni-saarland.de/papers/msr2005/msr2005.pdf
- It is often wrong. Source: Lyu et al. (arXiv 2308.05060), on developer-labelled fix and introducer pairs from the Linux kernel: SZZ variants reach only 0.46 to 0.51 F1, and in 17.47% of fixes no line could be traced back at all. https://arxiv.org/html/2308.05060v2
- Source: CR-Bench (arXiv 2603.11078, 10 Mar 2026) built review cases from SWE-bench fixes this way, by tracing each fix back to its introducing change. It reports no check of its judge against people. https://arxiv.org/html/2603.11078v1
- Source: SWR-Bench (arXiv 2509.01494, 1 Sep 2025) built PR review cases with human checks. Its LLM judge agreed with humans about 90% of the time. The best reviewer reached only 19.38% F1. https://arxiv.org/html/2509.01494v1

**Contamination.** Public fixes may be in a model's training data; your private, recent fixes are not.
- Source: LiveCodeBench (arXiv 2403.07974) shows scores dropping on problems published after a model's cutoff. https://arxiv.org/abs/2403.07974
- Source: SWE-bench-Live plans monthly refreshes. https://arxiv.org/html/2505.23419v1
- So date-stamp every case and keep the newest ones as the held-back set.

### 2.2 What I measured on your own history

I wrote two prototype miners, standard-library Python only, and ran them on a copy of the workboy repo's history. Workboy's tests need no Docker, model or network. The PMS needs PHP, Composer and an isolated test database, which this sandbox does not have.

**Fix cases** (`mine_cases.py`):
- For each commit that changed both code and tests, it checks out the parent and lays the new test files on top. It runs them, expecting some to fail.
- It then runs the same files at the commit three times. A test is kept if it failed before and passed all three times after.
- Workboy's history has 28 commits that change both code and tests. In the time I had, the miner finished the first 6 (newest first). Each took about 2 to 5 minutes, because it runs the test files once before the change and three times after it.
  - All 6 had at least one test that failed before the change and passed after it.
  - One of the 6 (case a135aedbc2) is not a real case: its whole test file failed to load at the parent, so every test in it counted as fail-to-pass (71 tests). The miner needs a rule that the test file must load at the parent.
  - One case lost 3 of its tests as flaky: they did not pass all three runs.
  - So about 5 of 6 (83%) were usable on this repo. That is far higher than the 8-31% reported for public repos, because workboy's tests need no services.
  - **Guess:** the PMS will yield much less, because its tests need a database and a working setup. Most workboy commits are new features with their tests, not bug fixes. They are still good "make this change" cases, as long as the task text is written from the PR or plan, not from the tests.
  - The case files record the commit, parent, date, changed files, fail-to-pass and pass-to-pass tests, and run times. They are in the project files with the scripts.

**Review cases** (`szz_lite.py`):
- It found 6 commits whose subject reads like a fix.
- All 6 traced back to a candidate introducing commit, and 5 traced to a single clear one (over 60% of the blamed lines).
- But 2 of those 5 pointed at the commit that imported workboy as its own repo. Blame cannot see past a move like that.
- So about 4 of 6 were usable, and each still needs a person to confirm it.
- Several "fix" commits also bundle unrelated changes, which makes the ground truth muddy.

### 2.3 The ready-made source you already have: your review records

`data/reviews/*/RECORD.md` already lists every finding with:
- severity;
- file and line;
- what goes wrong;
- who found it;
- the commit it was reviewed at;
- what became of it (fixed, won't fix, disputed, regressed).

That is labelled ground truth:
- A finding that ended **fixed** is a confirmed real problem at a known commit.
- One you ruled **won't fix** or **disputed** is a labelled non-problem, which is what you need to count false alarms.

There are 11 records today. Every review workboy runs adds more at no extra cost. **Guess:** this will produce review cases faster, and with cleaner labels, than mining git history. Review cases built this way are closer to your real work than the PMS hard bench, because the model gets the whole change, not one file with the rule spelled out.

### 2.4 Recipe for your repos

1. **Where cases come from, in order of value:**
   - review records (review cases);
   - merged PRs whose change adds or edits tests (fix cases);
   - fix commits traced back by blame (review cases, after a person confirms them).
2. **What the task text says:** write it from the ticket or PR description, never the commit message or the test names. Those name the bug. Your PMS bench spec already says this ("Do not give the model the fix commit, commit message, tests or docs/backlog files").
3. **Which tests are hidden:** the new tests are hidden from the model and used only for grading.
4. **What a kept case must have:**
   - at least one failing-to-passing test;
   - that test file must load at the parent (not just fail to import, as in case a135aedbc2 above);
   - three clean runs of the reference fix;
   - a time limit.
5. **Test-database safety for the PMS:** every grading run loads `.env.testing` and refuses to start unless the database in effect is the test one. This is the rule from your capability-registry design.
6. **Labels on every case:**
   - category (the same list as `categories.json`);
   - risk;
   - date;
   - size (lines changed);
   - source.
   These let you compare models per category and keep a time-based held-back set.
7. **A person signs off:** before a case counts, you or a strong model reading the case answers one question: "Could a careful engineer solve this from the task text alone, and would any correct fix pass these tests?" SWE-bench Verified threw out two thirds of its cases on exactly this question.

---

## 3. Grading blind and cheaply, and when a model can grade

### 3.1 Grade with code first

- **Fix cases:** grade by running the hidden tests (fail-to-pass and pass-to-pass), plus your linters and PHPStan. No judge is needed.
- Source: Crupi et al. (arXiv 2507.16587, 22 Jul 2025). A strong model judging whether code is correct by reading it agreed with the test results at a kappa of only 0.21 (Java) and 0.10 (Python). https://arxiv.org/pdf/2507.16587
- Source: Anthropic's guide (9 Jan 2026) says the same: use "deterministic graders where possible".

### 3.2 When a model can grade

A model is a good grader when it is **matching an answer against a known right answer**. It is a poor grader when it has to **decide correctness on its own**.

| Job | Model as grader? | Evidence |
|---|---|---|
| Did this review mention the known bug (right place, right reason)? | **Yes**, with checks below | Source: SWR-Bench judge about 90% agreement with humans. Source: Zheng et al. (arXiv 2306.05685): giving the judge a reference answer cut its failure rate on math from 70% to 15%. https://arxiv.org/abs/2306.05685 |
| Is this extra finding a real problem or a false alarm? | **Only if it can open the code**, and you check a sample | Source: Agent-as-a-Judge (arXiv 2410.10934, Oct 2024): a judge that can inspect the workspace came close to human evaluators. Your review replay used this design: Opus graders that checked every finding in the code. |
| Is this fix correct, by reading it? | **No.** Run tests | Crupi et al. above |
| Which of two answers is better overall? | Only for wording or style, and with both orders | Source: Zheng et al.: GPT-4 gave the same verdict only 65% of the time when the two answers were swapped |

### 3.3 Biases to design out

- **Own-family bias.** Source: Panickssery et al. (arXiv 2404.13076, Apr 2024): a judge recognises and favours its own outputs. https://arxiv.org/abs/2404.13076
  - Fix: the judge comes from a different family from both contestants where possible. For Claude against Claude, use a GPT or Gemini judge. Hide model names.
  - Source: "Bias in the Loop" (arXiv 2604.16790, Apr 2026) reports that just showing the model's name in the prompt changed a judge's accuracy (from 77% to 63% in one setting). My helper noted that some of the paper's figures do not agree with each other, so treat the size as rough. https://arxiv.org/pdf/2604.16790
- **Order bias.** Shuffle the answers per case, as your `make_grading.py` already does.
- **Leniency and scales.** Use yes/no verdicts with a short reason, not 0-3 or 1-5 scores.
  - Source: Hamel Husain, "Creating a LLM-as-a-Judge That Drives Business Results" (first posted 29 Oct 2024): use pass/fail with a written critique. https://hamel.dev/blog/posts/llm-judge/
  - Source: OpenAI's evaluation best practices: "Use pairwise comparison or pass/fail for more reliability". https://developers.openai.com/api/docs/guides/evaluation-best-practices

### 3.4 A cheap blind grading design for review cases

1. **Script first.** For each known bug, did the review name the right file within a few lines? Did it use any of the case's key terms? This is the keyword grader, but only as a pre-filter.
2. **Judge second.** A cheap model from a third family gets the known bug (with the fix diff) and the review, with the reviewer's name hidden. It answers per bug: hit, partial or miss. It must quote the review sentence it relied on.
3. **Script checks the judge.** The quoted sentence must really appear in the review. A "hit" whose file is not mentioned anywhere is sent to you.
4. **You:** look at every case where the script and the judge disagree, plus a random 1 in 10 of the rest. Record your verdicts.
5. **Grade the grader.** Once you have about 50 to 100 of your own verdicts, compute the judge's agreement with you, kappa, and how often it misses real hits and how often it accepts false ones.
   - Source: Husain (above) suggests about 100 labelled examples per failure mode, and warns that fewer than about 60 give intervals too wide to trust.
   - Source: Lee et al. (arXiv 2511.21140, v2 4 Jan 2026) show how to correct a judge's raw pass rate using its measured error rates. https://arxiv.org/html/2511.21140v2
   - Keep using the cheap judge only while kappa stays at or above 0.6 (McHugh's floor). If it falls below, switch to a stronger judge.

Extra findings, the ones not in the ground truth, go to a judge that can open the repo. That is the expensive part, so do it only for models still in the running.

**Guess at cost:** a cheap judge reading one review and one fix diff is a few thousand tokens. That is a fraction of a cent on cheap API models, or close to nothing out of the weekly limit with Haiku.

---

## 4. When to promote or demote a model

### 4.1 What offload does today

Read from `offload/bin/offload` in claude-config, `cmd_ranking` and `model_score`:
- Each rating counts as good 1, partial 0.5, bad 0.
- The score is smoothed toward a prior of 0.8 or 0.5, weighted like 2 extra ratings.
- **Promote** at 10 or more ratings with a score of 0.9 or more and nothing harmful.
- **Demote** at 5 or more ratings with a score under 0.6, or 2 harmful answers, or more than 30% failed calls.
- Only the last 30 days of ratings count (`score_window_days`).

**Measured** by simulating a model rated after every answer, up to 40 answers, 4,000 runs per row:

| True quality | Promoted | Demoted | Never decided |
|---|---|---|---|
| Weak: 50% good, 30% partial | 1% | 54% | 45% |
| Middling: 70% good, 20% partial | **22%** | 9% | 69% |
| Good: 85% good, 10% partial | 78% | 1% | 21% |
| Excellent: 95% good | 100% | 0% | 0% |

Two problems:
- A middling model gets promoted about 1 time in 5. Checking again and again is what drives this: each look is another chance for a lucky streak to cross 0.9.
- A weak model (1 bad answer in 5) is never demoted almost half the time.

### 4.2 A better rule

Pick a **bar per category**: the share of "good" answers the work needs. For example, 80% for docs and tests, and 95% for money logic, where a cheap model also always gets a stronger reviewer, as your design already says. Then apply this rule.

**Promote or demote with a Beta posterior.** This sounds technical but is just counting:
- Count k good out of n rated in this category.
- The chance the true rate is above the bar is a standard formula. It is `scipy.stats.beta`, or about 15 lines of standard-library Python, as in my scratch script.
- **Promote** when that chance is at least 95%, with at least 10 ratings.
- **Demote** when the chance it is *below* the bar is at least 95%.
- **Measured** with an 80% bar:

| True quality | Promoted | Demoted |
|---|---|---|
| Middling (70% good) | 1% | 66% |
| Weak | 0% | 100% |
| Excellent | 93% | 0% |

- The price is patience: a good model (85%) needs more than 33 ratings on average, and is still undecided two thirds of the time after 40. That is honest. With 30 to 40 ratings you cannot be sure an 85% model clears an 80% bar.

**Or a sequential test (SPRT).** Use this when you want fewer ratings and are choosing between two named levels, say 70% against 90% good.
- Source: Wald, *Annals of Mathematical Statistics* 16(2), 1945, DOI 10.1214/aoms/1177731118.
- Source: Johari, Pekelis & Walsh, "Always Valid Inference" (arXiv 1512.04922, Dec 2015). Watching an ordinary test continuously and stopping when it looks good makes false results far more likely. Sequential tests are built for continuous watching. https://arxiv.org/abs/1512.04922
- **Measured:** it settles a weak model in about 7 ratings and an excellent one in about 16. It promotes a 70% model only 4% of the time. It does not handle a model between the two levels well: an 85% model is promoted only 56% of the time.

**Plus four practical rules (guess, from the findings above):**

1. **Count only "good" as a success.** Partial means you had to fix it, and that is what costs your time. Keep the three-level rating for notes.
2. **Rate a random sample, not what you notice.** For delegated work, have offload ask for a rating on a random 1 in 4 answers. Unasked ratings are kept but not used for promotion, because people rate the surprises.
3. **One harmful answer in a high-risk category (money, auth, permissions, migrations, sync) puts that model into "supervised" at once.** Wait for a second one only in low-risk categories.
4. **Re-check on any change:** a new model version, a different provider, a different harness. Re-run that category's held-back cases before trusting the old record. Your DeepSeek runs show the same model can score 7.5 or 5 of 8 depending on the host. Store results per deployment.

Bench cases and live ratings answer different questions; keep them apart:
- **Bench cases:** controlled, paired, repeatable. Use them to decide between models and to re-check after changes.
- **Live ratings:** real work, but not random and not paired. Use them for the sequential rule above, and to spot drift.

---

## 5. Is there an existing tool that fits?

Checked on each tool's own pages and on the PyPI and npm registries, 17 Dec 2026. I confirmed the versions and dates myself from the registries; the feature columns come from the tools' docs.

| Tool | Licence, latest release | Runs locally, no account | Claude Code / Codex CLI as the agent | Docker + test grading | LLM judge | Repeats + error bars | Paired A-vs-B test |
|---|---|---|---|---|---|---|---|
| **Inspect AI** (UK AI Security Institute) + `inspect_swe` | MIT, 0.3.298 (16 Dec 2026); inspect-swe 0.3.6 (15 Dec) | Yes | Yes, through inspect_swe (runs them inside its sandbox) | Yes | Yes | Yes (epochs, pass@k, standard error, Wilson interval) | No |
| **Harbor** (Terminal-Bench's harness) | Apache-2.0, 0.28.0 (3 Dec 2026) | Yes (Docker) | Yes (claude-code, codex, aider, opencode, mini-swe-agent and more) | Yes; task = Dockerfile + instructions + tests/test.sh | Optional | Repeats (`-k`); no statistics documented | No |
| **promptfoo** | MIT, 0.128.0 (13 Dec 2026); now owned by OpenAI | Yes | Some agent SDKs as providers; not `claude -p` with a subscription, as far as I could see | No sandbox (its docs say so) | Yes | `--repeat`; no statistics | No |
| DeepEval | Apache-2.0, 4.3.7 (1 Dec 2026) | Yes | No | No | Yes | No | No |
| Braintrust / autoevals | autoevals MIT; platform hosted | Platform: no | No | No | Yes | — | No |
| Langfuse, Arize Phoenix | MIT core / Elastic-2.0 | Self-host | No | No | Yes | — | No |
| SWE-bench harness, mini-swe-agent | MIT, 5.0.2 / 2.4.6 | Yes | mini-swe-agent *is* an agent | Yes, for SWE-bench datasets | No | No | No |
| OpenAI Evals | — | — | — | — | — | — | — |

Notes:
- **OpenAI Evals:** the hosted product shut down. Source: OpenAI's evals guide says "The OpenAI Evals API and dashboard shut down on November 30, 2026" and points to promptfoo. https://developers.openai.com/api/docs/guides/evals
- **promptfoo ownership:** source: OpenAI, "OpenAI to acquire Promptfoo" (9 Mar 2026). https://openai.com/index/openai-to-acquire-promptfoo/
- **Inspect AI:** source: https://inspect.aisi.org.uk/ and https://meridianlabs-ai.github.io/inspect_swe/
- **Harbor:** source: https://github.com/harbor-framework/harbor and https://docs.harborframework.com/

**Measured:**
- I installed Inspect AI 0.3.298 in a scratch virtual environment and ran a toy "review this diff" task. It used made-up cases and Inspect's built-in fake model, so no real model was called.
- It ran fully locally, with repeats per case, a scorer written in code (does the answer cite the right file and line?), and standard errors and Wilson intervals in the results.
- A 25-line script read two runs' logs and did the paired exact test (7 to 0, p = 0.016). So the missing paired test is easy to add on top.
- One snag: on its first run Inspect tried to download a tokenizer file from an OpenAI host and failed in this sandbox. On your machine this happens once and is cached. In a locked-down container, pre-load the cache, or give the fake model token counts as I did.

**Verdict:** no tool does the whole job.
- Paired comparison, case mining and the promotion rule are yours to write in every option.
- **Inspect AI** is the best base if you want a framework. It is local, actively released, has real statistics, and can drive Claude Code and Codex CLI in Docker.
- One thing I could not confirm: whether its Claude Code agent can use your **subscription login** rather than a paid API key. Its docs describe proxying the agent's model calls through Inspect, which suggests API billing. Since your cheapest Claude capacity is the weekly subscription limit, this matters. Test it before committing.
- **Harbor's task layout** (Dockerfile + instruction + `tests/test.sh` writing a 0-1 score) is the most widely shared format for fix cases. Both Harbor and Inspect (through `inspect_harbor`) can run it.
- **Recommendation (guess):** store your fix cases in Harbor's layout. Then you can switch runners later without rewriting cases.

---

## 6. The eval plan

**Goal:** for each category in `categories.json`, know which models are good enough, at what cost, with stated certainty, and re-check that cheaply when something changes.

| Step | What | Size | Done when |
|---|---|---|---|
| 1 | Normalise model names in the evidence log; store results per deployment with the finish reason | small script | one name per model and host |
| 2 | Build the **review set** from `data/reviews/*/RECORD.md`: one case per reviewed change, with confirmed findings as the known bugs and "won't fix"/"disputed" findings as non-bugs | about 20 cases now, growing with every review | 30+ cases, each signed off |
| 3 | Build the **fix set** by mining merged PRs that add tests: PMS (PHP, in the test container), workboy, api-workspace | aim for 30-50 per main category | each case passes the reference fix 3 times and fails without it |
| 4 | **Retire** PMS hard cases that every model solves (C1, C5, C6, C7). Re-write C4's expected answer or drop it | — | — |
| 5 | **Validate the grader** on the review set: cheap third-family judge against your own verdicts on 50+ items | about 1 hour of your time | kappa ≥ 0.6, or switch judge |
| 6 | **Head-to-head runs:** challenger and incumbent on the same cases, 3 runs each; report the paired p-value, P(A better), pass^3, cost per solved case and time | per decision | a decision with stated certainty, or "can't tell yet, need N more cases" |
| 7 | **Live ratings:** random 1-in-4 rating prompts in offload; promotion and demotion by the rule in section 4 | continuous | — |
| 8 | **Re-check** a category's held-back newest 10 cases whenever a model, provider or harness changes, and monthly | small | — |

Hold-out: keep the newest 20% of cases (by date) out of any skill or prompt tuning. Teaching to the test makes a skill look better than it is.

---

## 7. The harness to build

A small tool. **Guess:** about 400 to 600 lines of standard-library Python, next to offload or inside workboy. It needs four parts and one file format.

**Case folder:** `data/model-lab/cases/<case-id>/`. This is private; it holds company code.
- `case.json` holds:
  - id, kind (review or fix), repo, base commit, category, risk, date, source (PR, record or commit), size;
  - the task text;
  - for review cases: the known bugs (file, lines, one-sentence statement, severity) and the labelled non-bugs;
  - sign-off: who and when.
- `environment/Dockerfile` and `tests/test.sh`, following Harbor's layout, for fix cases. `test.sh` refuses to run unless the test database is in effect.
- `solution.diff`: the reference fix. Never shown to models.

**1. Miner** (`cases mine`). Extends my prototype:
- reads merged PRs or commits;
- builds before/after worktrees with the existing `worktrees.py`;
- runs tests in the existing container setup;
- keeps fail-to-pass cases that pass 3 times;
- writes draft cases for sign-off;
- `cases from-records` turns review records into review cases.

**2. Runner** (`cases run --models a,b --cases <filter> --repeats 3`). Uses what you have:
- offload's providers and budget ledger for API and free models;
- `claude -p` with `--setting-sources project,local` for Claude, as the review replay learned, so runs use the subscription;
- optionally Inspect AI or Harbor for agent runs in Docker.
- One line per attempt goes to `results.jsonl`: case, deployment, harness, effort, attempt, finish reason, cost, seconds, tokens, path to the transcript.
- Every challenger is run on exactly the cases the incumbent has, or the pairing is lost.

**3. Grader** (`cases grade`):
- fix cases: tests;
- review cases: script pre-filter, then a blind third-family judge with quoted evidence, then a script check of the quotes, then a queue of disagreements and a 10% random sample for you;
- your verdicts are stored and used to score the judge.

**4. Reporter** (`cases compare a b`, `cases status`):
- per category: n, Wilson interval, pass^3, cost per solved case;
- for pairs: discordant counts, exact paired p and P(A better);
- a plain sentence: "Haiku is not distinguishable from Opus on review cases yet (2 to 0 on 9); 40 more cases would settle a 20-point gap."
- `cases status` feeds offload's map and replaces the thresholds in `cmd_ranking` with the rule in section 4.

The prototypes are in the project files at `research/workboy-43/scratch/`. They are not in this repo, which only gets this report:
- `stats43.py`: exact paired test, Wilson, power simulation;
- `rules43.py`: promotion-rule simulation;
- `real43.py`: re-analysis of your benches;
- `mine_cases.py` and `szz_lite.py`: the miners;
- the Inspect AI demo.

---

## 8. What to do next, what I could not find out, and which briefs should know

### Next (in order)

1. Change offload's ranking rule:
   - count only "good";
   - use the Beta-posterior rule with a bar per category;
   - record per deployment;
   - normalise model names.
   This is about an hour's work and stops the 1-in-5 false promotions.
2. Turn the 11 review records into review cases and validate a cheap judge against your verdicts.
3. Mine PMS PRs with tests into fix cases, in the test container with the database guard. Start with one category (money logic or concurrency) and aim for 30 cases.
4. Re-run the review replay question (Haiku or Sonnet against Opus as the reviewer) on 30+ review cases with 3 runs each, and decide with the paired test.
5. Try Inspect AI's Claude Code agent once with your subscription login. If it works, use Inspect as the runner for agent fix cases; if not, keep the `claude -p` runner.

### What I could not find out

- Whether Inspect AI's or Harbor's Claude Code agent works with a Claude subscription login instead of an API key.
- How well the PMS's tests mine into fix cases. I could not run PHP tests here (no isolated test database), so the yield figures above come from workboy, which is Python.
- The exact paired model in Bowyer et al.'s library. I read its README, not its code.
- How the vendor review benchmarks (Greptile, Augment, Qodo and others) matched comments to bugs in detail. Their published scores disagree with each other, and none uses Laravel or PHP application code.
- Several papers were read through a fetch tool that summarises pages. The quotes should be exact, but I did not read every PDF line by line. My own fetches hit an hourly limit, so some figures and links come from a helper's reading. I spot-checked the Anthropic demystifying page, the OpenAI evals page and all registry versions myself. I did not open the OpenAI SWE-bench Verified retirement post or the Promptfoo acquisition post myself; their links are as my helper reported them.

### Which other briefs should know

- **90 (routing rulebook):** route only on categories with a stated certainty; use the section 4 rule; record per deployment and harness.
- **42 (how much review is enough):** the review replay gaps are not yet statistically real. The review records are a ready case source for that brief too.
- **44 (teaching cheap models):** 3 of 3 trials only shows a true rate above about 37%. Accepting a skill needs held-back cases and more trials.
- **45 (predicting task difficulty):** the case labels for size and category are the data it needs.
- **15 (benchmarks worth trusting):** OpenAI's Feb 2026 audit of SWE-bench Verified (59.4% of hard cases flawed, contamination). Laravel's own benchmark is now saturated.
- **62 (what leaves my machine):**
  - the PMS hard bench sent real PMS code to several outside providers on 27 Nov;
  - the `claude-config` repo is **public** on GitHub, and it holds `offload/share/evidence.jsonl` with short notes about company work;
  - this workboy repo is also **public** today, though its CLAUDE.md says it must stay private because `data/` holds company code.
  Both repos should be checked.
- **24 (why workboy is slow and costly):** the miner reuses workboy's worktrees and containers.

---

### Sources (all checked 17 Dec 2026)

- Miller, Adding Error Bars to Evals, arXiv 2411.00640 (1 Nov 2024); Anthropic page (19 Nov 2024)
- Bowyer, Aitchison & Ivanova, arXiv 2503.01747 (v3 28 May 2025); github.com/sambowyer/bayes_evals
- Bjarnason, Silva & Monperrus, On Randomness in Agentic Evals, arXiv 2602.07150 (6 Feb 2026)
- Yao et al., τ-bench, arXiv 2406.12045 (17 Jun 2024)
- Anthropic, Demystifying evals for AI agents (9 Jan 2026)
- McNemar 1947; McHugh 2012 (kappa)
- Wald 1945 (SPRT); Johari, Pekelis & Walsh, arXiv 1512.04922
- Jimenez et al., SWE-bench, arXiv 2310.06770; OpenAI SWE-bench Verified (13 Aug 2024) and its retirement post (23 Feb 2026); Wang, Pradel & Liu, arXiv 2503.15223
- SWE-rebench (arXiv 2505.20411), SWE-rebench V2 (2602.23866), SWE-Bench++ (2512.17419), SWE-bench Multilingual, SetUpAgent (2503.07701), SWE-bench-Live (2505.23419), LiveCodeBench (2403.07974)
- Śliwerski et al. MSR 2005; Lyu et al. arXiv 2308.05060; CR-Bench arXiv 2603.11078; SWR-Bench arXiv 2509.01494
- Laravel blog, 18 Mar 2026 and 24 Jul 2026
- Zheng et al. arXiv 2306.05685; Panickssery et al. arXiv 2404.13076; Crupi et al. arXiv 2507.16587; Bias in the Loop arXiv 2604.16790; Zhuge et al. arXiv 2410.10934; Lee et al. arXiv 2511.21140
- Husain, hamel.dev/blog/posts/llm-judge (29 Oct 2024, updated 1 Sep 2026); OpenAI evaluation best practices; OpenAI evals guide (shutdown notice)
- OpenAI to acquire Promptfoo (9 Mar 2026); Inspect AI docs; inspect_swe docs; Harbor repo and docs; PyPI and npm registry entries for each tool

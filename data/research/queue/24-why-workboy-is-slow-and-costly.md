# Why workboy reviews take 30 minutes and features take hours

> Read `00-READ-FIRST.md` before this.
> Needs: this machine. Suggested model: Opus, high. Depends on no other brief.

## Why I'm asking

My manual review command is far faster. workboy exists to save me time and money, so it must be cheaper than doing it by hand. Measured on 14 Dec: a review is about 10 minutes of setup (mostly rebuilding the code graph even with 92% cache hits), 5 of cheap calls, 1 of reviewers and 12 of two Opus "deep check" calls run one after the other; about $7.50 a round. One feature run had cost $92.90 (70% Opus) and was still going, with waits of 7 and 9 hours on my answers.

## Questions to answer

1. Which of these are fixed since? Check the git log first (the parallel deep-check change may never have landed).
2. Per stage, what does each one add that the manual flow lacks, and which stages should go?
3. The deep check sends places to Opus on keyword matches. What would it miss if a cheaper model screened first and Opus only saw flagged ones?
4. My idea: a Sonnet coordinator that hands each part to the cheapest suitable model, in parallel, with only the context it needs. Cost it against today's pipeline.
5. Compare with `/pr-review` and `/rx-code-review` run by hand on the same change: time, cost, findings.

## Where to look

`~/Projects/workboy` (`review_stages.py`, `engine.py`, `pipelines/`), run logs, `data/reviews/`.

Also read the saved brainstorm: `data/plans/stage-routing-brainstorm.md`, and the transcripts in `data/history/`
(`2026-12-14-why-workboy-is-slow.md`, `2026-12-14-model-routing-brainstorm.md`,
`2026-12-14-slow-review-follow-up.md`).

## What to deliver

A table of time and cost per stage, and a redesign with expected numbers.

Write it to `../results/24-why-workboy-is-slow-and-costly.md`.

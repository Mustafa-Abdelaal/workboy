# Review design: most real findings per dollar

> Read `00-READ-FIRST.md` before this.
> Needs: web, this machine. Suggested model: Opus, high. Depends on no other brief.

## Why I'm asking

I replayed 7 real review cases: Opus found 9 of 9 serious problems, Haiku 7 of 9 at about 4% of the cost, Sonnet 6 of 9. A layered design found 8 of 9 but fewer real findings overall (19 of 32 against 25) and saved only 18%.

## Questions to answer

1. What do published code review systems do (several passes, specialists, a verifier that rejects false alarms)?
2. Would two cheap reviewers from different vendors beat one Opus?
3. When should the fix and review loop stop?
4. Which checks should be scripts and not models at all?

## Where to look

`data/research/review-replay-2026-12/RESULTS.md`, `~/.claude/tools/tiered-review/`, review skills.

## What to deliver

A design plus the replay runs that would prove it.

Write it to `../results/42-how-much-review-is-enough.md`.

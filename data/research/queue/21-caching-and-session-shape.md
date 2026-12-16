# Fresh session, long session or fork: the break-even

> Read `00-READ-FIRST.md` before this.
> Needs: web, this machine. Suggested model: Sonnet, high. Depends on no other brief.

## Why I'm asking

workboy starts a new cold process for every step (12 to 15 per review), believing fresh sessions are cheaper. For small steps that may be false.

## Questions to answer

1. How does prompt caching work today (lifetime, price of writing and reading, what breaks it)?
2. For a chain of N steps with S tokens of shared context, when is one long session cheaper than N fresh ones? Give the formula and worked examples.
3. Can separate headless runs share a cached prefix, and how must prompts be ordered for that?
4. Check the answer against real workboy runs: how much of each prompt was repeated and re-written to cache?

## Where to look

Anthropic caching docs, `.git/workboy/runs/*/activity.jsonl` in the PMS checkouts, `data/runs/`.

## What to deliver

A simple rule workboy can apply, plus a list of prompt-order fixes.

Write it to `../results/21-caching-and-session-shape.md`.

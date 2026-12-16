# Parallel work: worktrees, containers and databases

> Read `00-READ-FIRST.md` before this.
> Needs: web, this machine. Suggested model: Sonnet, medium. Depends on no other brief.

## Why I'm asking

I have dozens of PMS worktrees on one laptop, a memory freeze has happened before, and agents that cannot run PHP write code blind.

## Questions to answer

1. Cheapest safe way for several agents to each run tests at once.
2. Cleanup rules so worktrees and containers do not pile up.
3. What should run on this laptop versus a cloud machine or CI?
4. Is cloud agent execution worth the price for me?

## Where to look

`data/worktrees.md`, `containers.py`, `worktrees.py`, `testenv.py`.

## What to deliver

A setup recommendation with resource numbers.

Write it to `../results/34-parallel-work-isolation.md`.

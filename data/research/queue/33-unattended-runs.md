# Runs that never sit waiting or loop for hours

> Read `00-READ-FIRST.md` before this.
> Needs: web, this machine. Suggested model: Sonnet, high. Depends on no other brief.

## Why I'm asking

My runs have waited 7 and 9 hours on one question, hit usage limits, passed a $50 cost cap, and have no overall time limit.

## Questions to answer

1. How do good systems ask questions without stopping: park one piece and continue, defaults with a deadline, one list of open questions?
2. Time, cost and turn caps, and stall detection.
3. Resuming after a limit or crash without paying again.
4. How to notify me on my phone and take an answer back.

## Where to look

Agent framework docs, workflow engines, `engine.py`, `usagelimit.py`, `retry.py` in workboy.

## What to deliver

A design note with what to build first.

Write it to `../results/33-unattended-runs.md`.

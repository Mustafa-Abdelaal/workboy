# Coordinating several agents without wasting work

> Read `00-READ-FIRST.md` before this.
> Needs: web. Suggested model: Sonnet, high. Depends on no other brief.

## Why I'm asking

My main session should plan and coordinate while agents do the work, but agents start cold and reread the same rules.

## Questions to answer

1. Patterns: coordinator and workers, pipelines, reviewer loops, parallel attempts, shared task list. When does each pay off?
2. When is one agent simply better?
3. How big should one job be? My rule of thumb is 40 to 60 turns.
4. How should results come back so the coordinator stays small and can still check them?
5. What fails most often and how is it caught?

## Where to look

Vendor engineering posts, multi-agent papers with real measurements, framework docs.

## What to deliver

Decision rules I can put in my global instructions, short.

Write it to `../results/31-orchestration-and-handoffs.md`.

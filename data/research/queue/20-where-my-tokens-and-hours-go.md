# Where my tokens and hours actually went

> Read `00-READ-FIRST.md` before this.
> Needs: this machine. Suggested model: Sonnet, high. Depends on no other brief.

## Why I'm asking

On 19 to 27 Nov I used about $400 of API-equivalent usage in 8 days: cache writes 41%, cache reads 38%, output 21%, subagents 38% of spend. A fresh main session started at about 68k tokens before doing anything. That is weeks old.

## Questions to answer

1. Redo the breakdown for the last 3 weeks: by project, model, effort, task type and main versus subagent.
2. What is in the starting context of a main session and of each agent type today (instructions, memory, skills list, tool list)? Token count for each piece.
3. Which 10 sessions cost most, and what was wasted in each (rereading, huge outputs, Opus on mechanical work, restarts)?
4. How much clock time went to waiting: tests, my answers, usage limits?

## Where to look

`agent-costs`, `work-ledger`, `cs`, the session files under `~/.claude/projects` (4 GB, so write a script, do not read them by hand).

## What to deliver

A ranked list of savings with the estimated size of each, and the script used, so it can be rerun monthly.

Write it to `../results/20-where-my-tokens-and-hours-go.md`.

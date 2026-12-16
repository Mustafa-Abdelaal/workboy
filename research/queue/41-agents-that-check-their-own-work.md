# Letting building agents run what they write

> Read `00-READ-FIRST.md` before this.
> Needs: web, this machine. Suggested model: Sonnet, high. Depends on no other brief.

## Why I'm asking

On 16 Dec my agents could not run PHP, so mistakes showed up only in long test runs later: one run had 83 failures.

## Questions to answer

1. Why could they not run it, and what is the safest fix?
2. Which fast checks should run after every edit (syntax, static analysis, the nearest tests) and by which mechanism (hook, script, instruction)?
3. How do others keep this from filling the context with output?

## Where to look

Agent definitions in `~/.claude/agents/`, the PMS repo's rules and Docker setup. Same database safety rule as brief 23.

## What to deliver

A concrete setup, tested on one file.

Write it to `../results/41-agents-that-check-their-own-work.md`.

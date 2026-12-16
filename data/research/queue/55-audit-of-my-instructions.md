# Audit what I already load into every session

> Read `00-READ-FIRST.md` before this.
> Needs: this machine. Suggested model: Opus, high. Depends on no other brief.

## Why I'm asking

My global instructions have grown with many dated rules. Some may contradict each other.

## Questions to answer

1. Read the global, repo and agent instruction files. Where do they contradict, repeat or go stale?
2. What does each section cost in tokens, and how often does it matter?
3. Which rules do sessions break most?
4. Propose a slimmer version. Do not apply it.

## Where to look

`~/.claude/CLAUDE.md`, `~/.claude/agents/`, output styles, repo `CLAUDE.md` files.

## What to deliver

A diff proposal with the token saving.

Write it to `../results/55-audit-of-my-instructions.md`.

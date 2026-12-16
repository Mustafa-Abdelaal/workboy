# Claude Code, Codex CLI, OpenCode and other harnesses

> Read `00-READ-FIRST.md` before this.
> Needs: web. Suggested model: Sonnet, high. Depends on no other brief.

## Why I'm asking

The harness (the program that gives the model its tools and context) may matter as much as the model. If I add OpenAI and free models, I need to know which program runs them and what carries over.

## Questions to answer

1. Compare Claude Code, Codex CLI, OpenCode, Gemini CLI, Aider, Cursor's agent and any strong newcomer: headless mode, per-run model choice, subagents, hooks, skills, permissions, usage reporting, starting context size.
2. Which instruction files, skills and MCP servers are portable between them (for example `AGENTS.md`)?
3. Can one harness drive other vendors' models without losing quality, and is that allowed by each subscription's terms?
4. What would workboy need so a stage can run on any of them?

## Where to look

Official docs and repositories, hands-on comparisons.

## What to deliver

A feature table and a recommendation for what workboy should support first.

Write it to `../results/16-harnesses-compared.md`.

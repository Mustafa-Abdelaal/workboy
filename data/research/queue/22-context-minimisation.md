# Giving each agent only what it needs

> Read `00-READ-FIRST.md` before this.
> Needs: web. Suggested model: Sonnet, high. Depends on no other brief.

## Why I'm asking

I want separate sessions per stage (planning, scenarios, tests, building, fixing, review), each holding only what it needs. Today prompts run 39 to 230 KB.

## Questions to answer

1. What techniques do serious agent builders use: retrieval, summaries, file references instead of pasting, structured handoffs, compaction, tool-output limits?
2. What goes wrong when context is cut too far? Any measurements?
3. What should the handoff file between two of my stages contain? Propose a template per stage.

## Where to look

Engineering posts from model vendors and agent companies, papers on context engineering.

Also read the saved brainstorm: `data/plans/stage-routing-brainstorm.md`, and the transcripts in `data/history/`
(`2026-12-14-why-workboy-is-slow.md`, `2026-12-14-model-routing-brainstorm.md`,
`2026-12-14-slow-review-follow-up.md`).

## What to deliver

Rules plus handoff templates.

Write it to `../results/22-context-minimisation.md`.

# Choosing a model before knowing how hard the task is

> Read `00-READ-FIRST.md` before this.
> Needs: web, this machine. Suggested model: Sonnet, high. Depends on no other brief.

## Why I'm asking

My idea has two checkpoints. After the spec, pick models for scenarios, tests and building. After building, look at the real diff and pick models for review and fixing. A script counts what it can (folders touched, size, migrations, landlord and tenant code) and Haiku answers only fixed-choice questions. Folder risk would come from past review findings and bug fixes.

## Questions to answer

1. What does research on model routing and task-difficulty prediction say works?
2. Which signals available from a spec or diff predict rework in git history? Test a few on my PMS history.
3. Fixed scoring table, a small model judging, or try cheap first and escalate on failure: which is best for each stage?
4. What must each run record so the rules can learn from it?

## Where to look

Routing papers and open routers, git history of the PMS repo, `models.toml` and `pipelines/pms-feature.toml` in workboy.

Also read the saved brainstorm: `data/plans/stage-routing-brainstorm.md`, and the transcripts in `data/history/`
(`2026-12-14-why-workboy-is-slow.md`, `2026-12-14-model-routing-brainstorm.md`,
`2026-12-14-slow-review-follow-up.md`).

## What to deliver

A scoring table draft and a list of fields to log. Note where the data is too thin.

Write it to `../results/45-predicting-task-difficulty.md`.

# The rulebook for picking model and effort per stage

> Read `00-READ-FIRST.md` before this.
> Needs: results files. Suggested model: Opus, high. Start only after results exist for briefs 10, 11, 13, 43, 45.

## Why I'm asking

This is the thing I most want to apply: a default model and effort for each stage (planning, scenarios, tests, building, fixing tests, review, fixing findings), adjusted by feature size and risk, simple enough for Haiku and a script to apply.

## Questions to answer

1. Build the default table from the results of 10, 11, 13, 43 and 45.
2. Write the rules that move a stage up or down. A laravel upgrade or an 11-table move to the central database differs from adding two filters to a page.
3. My picks when I did not answer: planning ends by writing a fixed header (areas, money, auth, migration or sync yes/no, landlord/tenant/both, size); order of priority is my time, then weekly limit, then dollars, and never cheap in a risky area if I might have to rescue the run; free models only read and review until proven; Fable only when I pick it; I see the picks after the spec, the second checkpoint runs alone and tells me if it moves up; review rounds 2 to 5 by risk. List these for me to confirm.
4. Include an OpenAI and free-model column only where evidence supports it.

## Where to look

Results of the named briefs, `~/.claude/skills/offload/MAP.md`.

Also read the saved brainstorm: `data/plans/stage-routing-brainstorm.md`, and the transcripts in `data/history/`
(`2026-12-14-why-workboy-is-slow.md`, `2026-12-14-model-routing-brainstorm.md`,
`2026-12-14-slow-review-follow-up.md`).

## What to deliver

A short rulebook doc plus the machine-readable table workboy would read.

Write it to `../results/90-routing-rulebook--after-10-11-13-43-45.md`.

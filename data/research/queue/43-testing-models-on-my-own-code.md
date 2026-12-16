# Testing models and agents properly on my own work

> Read `00-READ-FIRST.md` before this.
> Needs: web, this machine. Suggested model: Sonnet, high. Depends on no other brief.

## Why I'm asking

I rate delegations and run small benches. 7 or 8 cases is very few, and keyword auto-grading failed.

## Questions to answer

1. How many cases are needed to tell two models apart? Show the statistics plainly.
2. How to build cases from my fixed bugs and merged pull requests automatically?
3. How to grade blind and cheaply, and when can a model be the grader?
4. When should a model be promoted or demoted?
5. Is there an existing eval tool that fits?

## Where to look

`~/.local/share/offload/` (`bench_pms.py`, `bench-results/`, `evidence.jsonl`), `data/research/`.

## What to deliver

An eval plan and a description of the harness to build.

Write it to `../results/43-testing-models-on-my-own-code.md`.

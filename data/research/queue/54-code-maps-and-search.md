# Do code graphs and indexes earn their cost?

> Read `00-READ-FIRST.md` before this.
> Needs: web, this machine. Suggested model: Sonnet, medium. Depends on no other brief.

## Why I'm asking

graphify (builds a knowledge graph of a codebase) costs about 8 to 10 minutes on every workboy review.

## Questions to answer

1. Compare plain search, language-server tools, PhpStorm's tools, embeddings and graphs for agent work.
2. Did any review or build agent actually use the graph? Check the run logs.
3. If kept, how to keep it fresh cheaply?

## Where to look

Run logs, `graphify` skill, `review.py` (`refresh_graph`).

## What to deliver

Keep, change or drop, with numbers.

Write it to `../results/54-code-maps-and-search.md`.

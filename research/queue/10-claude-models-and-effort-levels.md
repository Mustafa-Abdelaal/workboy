# Claude models and effort levels: what each is really good for

> Read `00-READ-FIRST.md` before this.
> Needs: web, this machine. Suggested model: Sonnet, high. Depends on no other brief.

## Why I'm asking

I pick between Fable, Opus, Sonnet and Haiku and between effort levels mostly by feel. Opus was 70% of the cost of my most expensive feature run.

## Questions to answer

1. What are the current models, prices (input, output, cache write, cache read), context sizes and limits? Check Anthropic's own pages; my notes from 27 Nov say Opus 5.5 is $4/$20 per million tokens and Haiku 5.5 is $0.10/$0.50.
2. What does each effort level change in practice (thinking tokens, latency, quality)? Is a cheaper model at high effort ever better than a stronger one at low effort, for coding?
3. How do prices per token translate into my subscription limit? Is there any published or measured rate per model?
4. Which tasks does Anthropic itself recommend for each model?

## Where to look

Anthropic docs and engineering posts. On this machine: `agent-costs`, `usage-plan`, and `~/.local/state/claude-usage/usage.jsonl`.

## What to deliver

A table of model and effort level against task type, with the evidence behind each row and a mark on the rows that are only opinion.

Write it to `../results/10-claude-models-and-effort-levels.md`.

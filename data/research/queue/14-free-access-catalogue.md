# Every free way to run a coding model, with its limits

> Read `00-READ-FIRST.md` before this.
> Needs: web, this machine. Suggested model: Sonnet, medium. Depends on no other brief.

## Why I'm asking

I want to use free capacity fully. A first search says OpenCode currently offers DeepSeek V4.1 Flash free for a limited time (200k context, 32k output, reportedly no training on prompts).

## Questions to answer

1. List every free route: OpenCode, OpenRouter free models, Groq, Cerebras, NVIDIA, Google, GitHub, free chat apps, trial credits, and anything newer.
2. For each: model, limits, context, training and retention terms, and whether a script can call it.
3. Which free routes can run as an agent that edits files, and which only answer one question?
4. Which routes that `offload` already uses are dead or changed? Check with `offload limits` and `offload models` if they exist (see `offload --help`).
5. How long is the OpenCode DeepSeek offer likely to last, and what else was free there recently?

## Where to look

Provider docs and terms pages. On this machine: `~/.config/offload/config.json`, `~/.config/offload/chat_relay.json`. Never print `keys.env`.

## What to deliver

A catalogue table sorted by usefulness, and the list of changes to make to `offload`.

Write it to `../results/14-free-access-catalogue.md`.

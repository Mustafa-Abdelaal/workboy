# Where should each behaviour live?

> Read `00-READ-FIRST.md` before this.
> Needs: web, this machine. Suggested model: Sonnet, medium. Depends on no other brief.

## Why I'm asking

I put behaviour in instructions, skills, hooks, scripts and agents without a clear rule. Anything a script can do should not cost tokens.

## Questions to answer

1. Give a decision rule for each mechanism with examples.
2. Which of my written instructions should become hooks or scripts, because they are being ignored or cost tokens each time?
3. What can deterministic code do in my workflow that a model does today?

## Where to look

`~/.claude/CLAUDE.md`, `settings.json`, hooks, skills.

## What to deliver

A move list.

Write it to `../results/52-skill-hook-script-or-agent.md`.

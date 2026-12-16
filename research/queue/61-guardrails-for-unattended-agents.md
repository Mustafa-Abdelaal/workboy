# Stopping an agent from doing damage

> Read `00-READ-FIRST.md` before this.
> Needs: web, this machine. Suggested model: Opus, high. Depends on no other brief.

## Why I'm asking

On 29 Nov a test run that saw only `.env` wiped my local database, which had no backup. Agents also run unattended and reach Azure DevOps and Grafana.

## Questions to answer

1. Which dangers does my setup have today: databases, secrets, pushes, production access, prompt injection from pull request text or web pages?
2. What blocks them mechanically (permissions, sandbox, hooks, separate credentials, backups)?
3. What is the smallest set worth doing now?

## Where to look

Settings, hooks, workboy permissions handling, agent definitions. Report secrets by file and line only, never their value.

## What to deliver

A risk table and fixes in priority order.

Write it to `../results/61-guardrails-for-unattended-agents.md`.

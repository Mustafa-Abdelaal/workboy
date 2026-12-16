# Shared rules for every product drift subagent (2026-12-08 session)

Read this, then `PLAN.md` and `PROGRESS.md` beside it (PLAN §1, §3, §4 and the part of §5 you are assigned).
You are one slice of a chain; the main session orchestrates.

## Owner instructions on 2026-12-08 (override PLAN.md where they differ)

- Scope now: catalog-hub (MF) first, then rx-backend (RX). Marketplace (MP) is not part of this run.
- Done = the whole cycle works end to end locally with real data, ready for the owner to try. No drift PRs yet: commit and push feature branches only. Never merge, deploy, force-push or commit to main.
- The resolver screen should look far better in React than the old mock. Keep its behaviour and intent, not its looks.
- The owner is tight on RAM. Start only the containers you need. MF: `laravel.test mysql redis`. RX: `laravel.test` only (it uses the running `rx-main` MySQL and Redis). Anything else (meilisearch, node, a browser): start it, use it, stop it.
- Other agents are working on this machine. Never stop, restart or exec into containers you did not start (`rx-main-*`, `rx-feature*`, `rx-e2e*`, `rx-run-*`, `isupply-*`, `api-workspace*`, `gallant_*`, `romantic_*`). Never edit `/home/mustafa/Projects/catalog-hub` or `/home/mustafa/Projects/pharmacy-management-system*` (owner's and other agents' checkouts).

## Worktrees

- MF: `/home/mustafa/Projects/mf-product-drift`, branch `feature/product-drift`, compose project `mf-drift` (app port 8093). Its `.env` sets `COMPOSE_FILE` so MySQL uses its own volume `mf-drift_sail-mysql`, never the owner's `sail-mysql-catalog-hub`. After starting, check with `docker inspect mf-drift-mysql-1` that `/var/lib/mysql` is the `mf-drift` volume.
- RX: `/home/mustafa/Projects/rx-product-drift`.
- Leave the MF containers running when you finish if you started them; say so in your report. The main session stops them.

## Database safety (a test run once wiped the owner's database)

- Before your first test run, print the effective database name with `APP_ENV=testing` and confirm it is a test database (MF `testing`). If you cannot confirm it, do not run tests; report that.
- Never run migrations, seeders or `migrate:fresh` against a database named in any `.env` unless the task says that database is a throwaway copy made for this build.

## Working

- Read the repo's `CLAUDE.md` / `AGENTS.md` and the rule files and skills for your task before the first edit (MF: `.ai/rules/`, `.claude/agents/catalog-reviewer.md`, feature-development skill; RX: `AGENTS.md`, `docs/rules/index.md`).
- One test run at a time; run targeted tests while building.
- Commit your finished slice in the repo's commit style. MF forbids AI co-author trailers. Push the feature branch.
- Add one short entry to `PROGRESS.md` (what is done, commit hash, checks run with results, decisions, what the next slice must know) and set your row in its table.
- If you are running short of turns, commit what is green, write down exactly what is left, and stop.
- Final report to the main session: under 30 lines. What changed, commits, check results (real ones, say what did not run), decisions you took, anything unverified or broken, what the next slice must know. No diffs or logs.

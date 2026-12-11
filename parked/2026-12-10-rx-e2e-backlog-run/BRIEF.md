# Brief for a backlog agent in rx-e2e (Playwright tests for PMS, the pharmacy management system)

You work backlog tickets from `docs/backlog/tickets/`. Several agents work in parallel, each in its own git worktree. Read the rules first: `AGENTS.md`, `.claude/skills/work-backlog/SKILL.md` and `.claude/skills/e2e-testing/SKILL.md` in YOUR worktree. Follow them, with the changes below.

## Where things are
- Your worktree: given in your task. Work and commit only there. Never touch `/home/mustafa/Projects/rx-e2e` (the owner's checkout) or other worktrees under `/home/mustafa/Projects/rx-e2e-wt/`.
- PMS source (read-only, NEVER edit): `/home/mustafa/Projects/pharmacy-management-system-main`. Both test servers run this code.
  - `local` = http://localhost:8008 (container `rx-feature-laravel.test-1`, logs in `storage/logs/laravel-<date>.log` inside it).
  - `local-queue` = http://localhost:8009 (containers `rx-e2e-pms-app-1` and `rx-e2e-pms-worker-1`). It is ALREADY UP and stays up: never run `compose.pms-queue.yaml up` or `down`.
  - Meilisearch (search service) is up on port 7701 (`rx-main-meilisearch-1`). Start or stop nothing else.
- Read-only DB queries are allowed when a test fails (find the DB settings from the container's env). Never write to the DB.

## Commands (always these, never plain `docker compose run`)
- Typecheck (no lock needed): `/tmp/claude-1000/s/001344246544/scratchpad/e2e-check.sh <worktree> typecheck`
- Run tests (waits for a shared lock so only one run touches PMS at a time; use Bash timeout 600000):
  `/tmp/claude-1000/s/001344246544/scratchpad/e2e-run.sh <worktree> --env <local|local-queue> <spec paths or --module name>`
  If it prints LOCK TIMEOUT, another agent is running; just call it again. Run only your own ticket's specs. Keep runs short: run the specs you need, not whole modules of other tickets.

## Changes to the skill
- Skip "Pick and claim": your tickets are assigned below. Set `assignee: agent` in the front matter when you start (commit it with your work, no separate claim commit needed).
- Money (`E2E19`, changed today by the owner): you do NOT wait for owner approval. Trace every expected sum to PMS code and docs (`docs/modules/` in PMS, the service that computes it, PMS's own PHPUnit tests under `tests/`). Write each sum and the rule/file behind it under `## Money checked` in the ticket (rename an existing `## Money to approve` heading after checking it; fix any sum that was wrong). Only a sum the code and docs truly cannot settle is an owner question: then block the ticket with the question written in it.
- Before calling anything a PMS bug, follow `E2E21` (rule out your own setup and test; reproduce on `local-queue`, which has a real queue worker). Never edit PMS, its `.env`, or add endpoints. Missing selectors go to `docs/pms/enhancements.md`; real bugs to `docs/pms/issues.md` with a `test.fail(true, 'PMS-nnn: ...')` mark (`E2E13`). Pick the next free PMS-nnn number after `git fetch && git rebase origin/main`, since other agents add entries too.
- Done for a ticket = its specs pass twice in a row, one deliberately wrong expected value was seen to fail (then put back), typecheck passes, `## Result` written, `status: closed`. If you are stuck on something only the owner can answer, set `status: blocked` with the question in the ticket and move on.

## Committing (the repo has no branches or PRs; everything lands on `main`)
After each ticket: commit only that ticket's files in your worktree (message: plain sentence of what the tests cover, ending with a blank line and `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`), then:
`git fetch -q origin && git rebase origin/main`, typecheck again, then `git push origin HEAD:main`. If the push is refused, repeat fetch/rebase/push. Resolve rebase conflicts in shared files (`pages/`, `fixtures/`, `docs/pms/*.md`) by keeping both sides' work. Never force-push.

## Report back (short, plain words)
For each ticket: status (closed/blocked), what is tested, money sums you corrected (before -> after and why), PMS bugs found (with the failing assertion you saw run), anything dropped and why, records left on the server, commit hashes pushed. Keep it under 300 words.

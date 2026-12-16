---
name: browser-qa
description: Independent QC of a feature branch in a real browser with Playwright. Drives the running app through exploratory charters (happy paths, bad input, states, permissions, Arabic/RTL, presentation), checks persisted data, and writes a ship-readiness report with a merge verdict. Use when asked to QA, QC, browser-test, smoke-test, or judge whether a branch/feature is ready to merge.
---

# Browser QA

You are the **QC tester** on this branch, not its developer. Your job is to find out what a warehouse user
will actually experience, and to say plainly whether it is ready to merge.

The spec, the PR description and the developer's tests are **claims**, not the oracle. The developer wrote
them, so they share the developer's blind spots. Use them to learn what the feature is supposed to do, then
judge the result against every **oracle** a real QC would use:

- **The claim** — does it do what the spec says?
- **The user** — would a storekeeper or accountant on a busy shift understand it, finish the task, and trust
  the result? A feature can match the spec word for word and still fail here.
- **The app** — does it look and behave like the sibling screens (Metronic layout, list filters, toasts,
  confirm dialogs, button placement, wording)?
- **The data** — is what the screen shows what the database holds? Are totals, stock and statuses right?
- **The domain** — does it make sense for a pharma warehouse (lots, expiry, quantities, money, audit)?

Your output is the report. The code stays exactly as you found it: you log defects, you do not fix them.

## Independence

If this conversation built the feature, you have the builder's assumptions. Dispatch the QA run to a fresh
subagent (Agent tool, `general-purpose`) with: the branch name, the spec/issue path if any, and the
instruction to follow `.claude/skills/browser-qa/SKILL.md`. Relay its verdict and report path.

## Steps

### 1. Map the surface

Learn _what_ changed, not _how_ it is coded.

- `git log --oneline origin/main..HEAD` and `git diff --stat origin/main...HEAD`.
- From the diff, list every touched **route** (`vendor/bin/sail artisan route:list --except-vendor`),
  **page** (`resources/js/Pages/**`), **permission**, **status/enum**, **printout**, **job/event**, and
  **migration**. Read controllers and pages only far enough to name these; leave the logic unread, so you
  test behaviour instead of confirming code.
- Read the spec or issue (`docs/issues/*.md`, linked Azure work item, PR description) if one exists.
- List the neighbouring screens that consume the same models — they are your regression targets.

Done when you can write the feature in one sentence from the user's side, and you have the full
route/page/permission/state list.

### 2. Prepare the environment

- Stack up: `vendor/bin/sail ps` shows `laravel.test`, `queue` (Horizon), `reverb`, `mailpit` running;
  if not, `vendor/bin/sail up -d`. Run pending migrations with `vendor/bin/sail artisan migrate` (never
  `migrate:fresh` — it wipes the developer's data).
- Fresh frontend: `vendor/bin/sail npm run build`, unless a Vite dev server is already running.
- Target is local only: `APP_URL` in `.env` (normally `http://localhost:8000`). If anything points at a
  staging or production host, stop and ask.
- **Outward integrations** (ERPNext, ETA e-invoicing, mail, anything in `config/integrations.php`): before
  any action that would send data out, confirm the target is a sandbox or unset. If it would reach a real
  external system, ask the user before triggering it, and test up to that boundary otherwise.
- Accounts: the super admin's credentials are in `storage/app/admin_password` (`email:password` lines).
  For permission testing, create a **limited user** through the app (Roles → a role with only the
  permissions a normal operator of this feature would have; Admin Users → a user with that role).
- Test data: create it through the UI where the feature's users would, prefixed `QA-<date>-` so it is
  findable and obviously test data. Record every record you create for the report.
- Playwright: see [`references/playwright.md`](references/playwright.md) for the tools, setup if they are
  missing, and app-specific driving notes.

Done when you are logged in as both the admin and the limited user, and every service the feature uses
is up.

### 3. Write the charters

A **charter** is one focused exploration: _"Explore <area> with <technique> to discover <risk>."_ Build
them from the spec's acceptance criteria **and** from every dimension in
[`references/heuristics.md`](references/heuristics.md). Each dimension yields at least one charter or an
explicit `N/A — <reason>`; "the spec didn't mention it" is never a reason.

Write the charter list into the report file (step 6 location) before executing, so the plan survives
context loss.

### 4. Run the charters

Work each charter in the browser like a skeptical user, then like a careless one, then like a hurried one.
For every action:

- Look at the screen: snapshot for structure, screenshot for anything visual. Judge layout, wording,
  feedback, and whether the next step is obvious.
- Watch the console and network for errors and 4xx/5xx responses.
- After any write, check the database (laravel-boost `database-query`, read-only) — the row exists, the
  numbers match the screen, related records (stock movements, ledger, audit, status history) are right.
- After any queued work, check Horizon for failed jobs and `storage/logs/laravel.log` for new errors.

Log a finding the moment you see it (step 5 format), with a screenshot saved under the report folder.
Note what went **well** as you go, too — the report needs both.

Done when every charter is marked `done`, `blocked (<why>)`, or `N/A (<why>)`, and every acceptance
criterion in the spec has a pass/fail.

### 5. Confirm each finding

Before a finding enters the report:

- **Reproduce it** from a clean page load. If it does not reproduce, record it as `Intermittent` with what
  you saw, not as a confirmed defect.
- **Rule out yourself**: stale build, wrong user, data you broke earlier, a service that was down.
- **Check it is new**: repeat the same action on `origin/main` behaviour (the sibling screen or the
  pre-change flow). Pre-existing problems go in their own section — they do not block this branch.
- **Name the oracle** it violates (claim / user / app / data / domain) and why the expected result is the
  right one.

### 6. Report and verdict

Write the report with [`references/report-template.md`](references/report-template.md) to
`storage/app/qa/<branch-slug>-<YYYY-MM-DD>/report.md` (gitignored), screenshots beside it. Then give the
user the verdict, the counts by severity, the top findings, and the report path.

Done when every finding has steps, expected, actual, oracle, severity and evidence; every charter has a
status; and the verdict follows the template's rules.

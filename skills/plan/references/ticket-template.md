# Ticket template

One ticket is one file: `~/Projects/workboy/data/plans/<repo>/<feature>/tickets/NN-short-name.md`.
`workboy queue` reads every `.md` file in that `tickets/` folder, in file name order, so the two-digit number sets the
order when two tickets are ready at the same time. The file name without `.md` is the ticket's slug: the name other
tickets use in `blocked-by` and the name of the run.

## Frontmatter: every field, and the values workboy accepts

| Field | Values | Notes |
|---|---|---|
| `label` | free text | `plan:<feature>`; workboy keeps it, nothing checks it. |
| `status` | `open`, `closed` or `pushed` | Always `open` in a new plan. The run's last stage sets `closed`. |
| `branch` | set by the queue | With `pushed`: the queue pushed this branch for a PR; tickets blocked by it wait until it is merged into origin/main, then the queue sets `closed`. Never write it in a new plan. |
| `mode` | `afk` or `hitl` | `afk`: the queue builds it unattended. `hitl`: waits for the owner (a decision, a credential, a manual test). Anything else is read as `hitl` without a warning. |
| `category` | one of workboy's known categories (below) | Picks the model that builds it. Required: the queue refuses an afk ticket without one. |
| `assignee` | empty | A ticket with an assignee never runs. |
| `blocked-by` | `[]` or `[01-a, 02-b]` | Slugs of tickets that must be `closed` first. A slug with no file stops the whole queue. |
| `may-edit` | `[]` or `[path/, file]` | Only the protected paths (files the repo's hooks normally refuse, such as `composer.lock` or `Cargo.lock`) this ticket truly must change. Ordinary files go in `## Files`, not here. |

Lists can also be written as `- item` lines under the key. A `# comment` after a value is ignored.

Known categories (from `~/Projects/workboy/models.toml`; `scripts/check_tickets.py` prints the live list):
`pattern-feature`, `test-write`, `bug-fix-known-cause`, `refactor-mechanical`, `static-fix`, `docs-update`,
`tooling-meta`, `code-locate`, `test-run-triage`, `log-explain`, `merge-conflict`, `pr-review`, `other`, and the
high-risk ones that go to the stronger model: `money-logic`, `auth-permissions`, `migration`, `concurrency-sync`,
`design-decision`. Offload's own list has more (`git-chore`, `sql-report`, `bug-investigation`, ...) that workboy
refuses: never use those in a ticket.

## Body sections (all required; the checker looks for each heading)

```
---
label: plan:<feature>
status: open
mode: afk
category: <category>
assignee:
blocked-by: []
may-edit: []
---
# <What this ticket delivers, in plain words>

## Goal
<One or two sentences: what works after this ticket that did not before, and for whom.>

## Context
<What the builder must know and cannot guess: the business rule (with who decided it), the existing code it plugs into
(repo:path:line), other systems involved and the edge in docs/integration-map.md. Say when a fact comes only from the
archive record of a repo that is not cloned, with the record's date.>

## Files
- <path>: <what changes there>

## Steps
1. <Concrete step a builder can follow without asking.>

## Rules to follow
- <The repo's rule files for this kind of change, by path.>

## How to check
- <The exact command(s): the narrowest tests, the linter. Use the repo's standard test command so .env.testing loads.>

## Done when
- <Checkable outcome, one per line. These are the acceptance criteria the review judges.>

## Out of scope
- <What this ticket must not do, so the builder does not wander.>
```

`## Out of scope` is optional but recommended.

## Filled-in example

Feature: show a pharmacy's open insurance claims count on the rx-backend tenant dashboard (made up for illustration;
paths are examples, confirm them against the code when planning a real one).

File: `~/Projects/workboy/data/plans/rx-backend/claims-count-widget/tickets/02-dashboard-widget.md`

```
---
label: plan:claims-count-widget
status: open
mode: afk
category: pattern-feature
assignee:
blocked-by: [01-open-claims-query]
may-edit: []
---
# Show the number of open insurance claims on the tenant dashboard

## Goal
A pharmacy manager opening the dashboard sees how many insurance claims are still open, so they know what to chase
before the insurance company's monthly cut-off.

## Context
- Owner's rule (planning session 2026-12-11): "open" means submitted and not yet settled or rejected.
- Ticket 01-open-claims-query adds `OpenClaimsCount` (the query that counts them per branch); this ticket only shows it.
- The dashboard widgets live in the tenant Livewire dashboard; copy the shape of the existing sales-today widget.
- No other system is touched: the count is read from the tenant database only.

## Files
- app/Livewire/Tenant/Dashboard/OpenClaimsWidget.php: new widget
- resources/views/livewire/tenant/dashboard/open-claims-widget.blade.php: its view
- resources/views/livewire/tenant/dashboard/index.blade.php: place the widget after sales-today
- lang/en/dashboard.php, lang/ar/dashboard.php: the label "Open insurance claims"
- tests/Feature/Tenant/Dashboard/OpenClaimsWidgetTest.php: new test

## Steps
1. Create the widget, calling OpenClaimsCount for the current branch.
2. Add the view and both translations.
3. Place it on the dashboard.
4. Test: two open claims and one settled claim show "2"; a branch with none shows "0".

## Rules to follow
- docs/rules/index.md, then the rule files it lists for Livewire and tests.

## How to check
- vendor/bin/sail artisan test --filter=OpenClaimsWidgetTest
- The repo's static check command from its CLAUDE.md.

## Done when
- The dashboard shows the open claims count for the current branch.
- Settled and rejected claims are not counted.
- The label exists in English and Arabic.
- The new test passes.

## Out of scope
- Clicking through to a claims list (a later ticket).
```

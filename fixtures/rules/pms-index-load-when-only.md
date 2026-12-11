# Rules index

> **Read this first.** This is the only list of where coding rules live. Every rule lives in exactly one file below; skills and agents point here and never restate rule text.
> **How to use it:** find the rows whose "Load when" matches the files you are changing or reviewing, read only those files, then the domain docs for the business area you touch.
> **Next step:** writing code? Read the matching files before the first edit and walk their rules again before saying "done". Reviewing? Cite rules by their ID.

## Rule files

| File | Load when the change touches | Rule ID prefixes |
|---|---|---|
| [`general.md`](general.md) | any code at all (always load) | G, SN |
| [`php-layers.md`](php-layers.md) | any PHP under `app/` (controllers, services, DTOs, policies, routes, exceptions) | L, D, M, CT, E, R |
| [`models-queries.md`](models-queries.md) | models, Eloquent queries, scopes, Scout search, media, translatable columns, soft deletes | Q, S, SR, T, ML |
| [`api.md`](api.md) | `routes/api*.php`, API controllers, API Resources, mobile or desktop clients | A, MA, API |
| [`security.md`](security.md) | policies, permissions, Form Requests, uploads, Blade output, secrets, auth | AZ, SEC |
| [`schema-migrations.md`](schema-migrations.md) | `database/migrations/**`, new or changed columns, indexes, backfills | DB |
| [`transactions-locking.md`](transactions-locking.md) | `DB::transaction`, `lockForUpdate`, `Cache::lock`, counters, anything two users can do at once | TX |
| [`jobs-queues.md`](jobs-queues.md) | jobs, listeners, events, schedulers, commands that dispatch work, Horizon config | J, OB |
| [`tenancy-sync.md`](tenancy-sync.md) | anything that reads or writes both landlord and tenant data, Kafka, `SyncWithTenants`, base model choice | TN, K |
| [`frontend-blade-livewire.md`](frontend-blade-livewire.md) | `resources/views/**`, Livewire components, Filament resources, translations shown in the UI | FC, UX, I |
| [`frontend-react.md`](frontend-react.md) | `resources/js/**` (React islands) | FR |
| [`tests.md`](tests.md) | anything under `tests/` except E2E | TS |
| [`e2e.md`](e2e.md) | `tests/e2e/**` (Playwright) | E2E |
| [`exemplars.md`](exemplars.md) | writing or reviewing a new class: one approved example file per class type, copied for shape | — |

Rule IDs are stable: a reviewer cites `DB7`, and an author searches for it. Never renumber; a retired rule keeps its ID with "(retired)" so old review comments still resolve.

## Domain docs (business knowledge, not code rules)

Load these when the change touches the business area, in addition to the rule files above.

| Area | Docs |
|---|---|
| Insurance claims, copay, returns, review cycle | `docs/modules/insurance-invoice-lifecycle-guide.md`, `docs/modules/insurance-copay-calculation-rules.md`, `docs/modules/insurance.md` |
| Wallets, payouts, payments | `docs/modules/wallet-and-payments.md`, `docs/matching-numbers.md` |
| Numbers two screens must agree on | `docs/matching-numbers.md` |
| Landlord to tenant sync | `docs/modules/tenant-synchronization.md`, `docs/modules/kafka-integration.md` |
| Any other module | `docs/module-map.md` (grep one row) |

## Who reads what

| Agent | Reads |
|---|---|
| Planner (main session) | `CLAUDE.md`, this index, domain docs. Not the rule files, unless a design question needs one. |
| Implementer | this index, then the matching rule files and `exemplars.md` before the first edit; walks those rules again before "done". |
| Test writer or runner | `tests.md` (and `e2e.md` for Playwright), `docs/testing-strategy.md`. |
| Reviewer | the rule files matching the diff, `exemplars.md`, the domain docs, and the review process in `.claude/skills/rx-code-review/SKILL.md`. |

## Adding or changing a rule

- **One home.** Put the rule in the single file whose "Load when" matches it. If two seem to fit, pick the one an author would open while writing that code.
- **Next free ID** in that file's prefix. Never reuse a number.
- **Shape:** the rule in one line, why it matters in one line, an optional tiny example. No essays.
- **After a review** that found a repeatable mistake, add the rule here the same day so the next author sees it before writing code.

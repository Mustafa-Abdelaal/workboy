# Review setup: feature-17707-customer-order-lifecycle

PR 17225: Consumer App [17707] |  Customer order lifecycle Actions (DEV) (https://dev.azure.com/milesegyptdt/RX/_git/rx-backend/pullrequest/17225)
Feature branch `feature/17707-customer-order-lifecycle` into `development`. Status: **ready**.

Reviewed: `feature/17707-customer-order-lifecycle` with the latest `development` merged in; changes are counted against `development`. Pivot (the throwaway merge branch): `pivot/dev/17707-customer-order-lifecycle`.

## Branch checks
- `feature/17707-customer-order-lifecycle` is 12 commit(s) behind `main` (the review merges them in).
- **Check this:** `feature/17707-customer-order-lifecycle` conflicts with `development` in 3 file(s).
  - app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php
  - app/Models/Tenant/Invoice.php
  - resources/views/pos/components/_actions.blade.php
- **Check this:** `app/Models/Tenant/Invoice.php` conflicted, and the pivot's copy has 1 line(s) that are in neither side.
  - pivot line 103: `* @return BelongsTo<OrderRequest, $this>`
- **Check this:** `resources/views/pos/components/_actions.blade.php` conflicted, and 3 line(s) the feature added are not in the pivot's copy.
  - feature line 74: `@if (authHasPermission(\App\Enum\PermissionEnum::INVOICE_PUBLISH->value)  && $model->isDraft() && !$customerOrderCancelled && !$model->isRetailPosInsu`
  - feature line 86: `@if (authHasPermission(\App\Enum\PermissionEnum::INVOICES_CANCEL->value) && $model->isDraft() && (int) $model->source === \App\Enum\AppSources::RX_CON`
  - feature line 96: `@if (authHasPermission(\App\Enum\PermissionEnum::INVOICE_DRAFT->value) && $draftEditUrl && $model->isDraft() && !$customerOrderCancelled && !isDesktop`
- **Check this:** `resources/views/pos/components/_actions.blade.php` conflicted, and the pivot's copy has 3 line(s) that are in neither side.
  - pivot line 72: `@if (authHasPermission(\App\Enum\PermissionEnum::INVOICE_PUBLISH->value)  && $model->isDraft() && !$customerOrderCancelled && !$model->isRetailPosInsu`
  - pivot line 84: `@if (authHasPermission(\App\Enum\PermissionEnum::INVOICES_CANCEL->value) && $model->isDraft() && (int) $model->source === \App\Enum\AppSources::RX_CON`
  - pivot line 94: `@if (authHasPermission(\App\Enum\PermissionEnum::INVOICE_DRAFT->value) && $draftEditUrl && $model->isDraft() && !$customerOrderCancelled)`

## Work items
- none linked

## Comment threads
6 threads from people (6 still open).

## Worktree
- Path: /home/mustafa/Projects/pms-run-rv-feature-17707-custome
- Local branch `review/feature-17707-customer-order-lifecycle`, no upstream (it never pushes).
- Merge: the latest base branch merged in; conflicts were resolved automatically (listed below).
  - app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php: both sides kept by a script (a file this branch changed itself: read it with care)
  - app/Models/Tenant/Invoice.php: both sides kept by a script (a file this branch changed itself: read it with care)
  - resources/views/pos/components/_actions.blade.php: both sides kept by a script (a file this branch changed itself: read it with care)
- Environment: ready, test database `rx_run_rv_feature_17707_custome_test`
- Code graph: updated

## Changed files
37 files, +1393 -11 lines.
By kind: money 14, service 10, api 7, view 4, test 4, other 2, auth 2, model 2, job 1, config 1, migration 1.
Rule files picked: `docs/rules/general.md`, `docs/rules/php-layers.md`, `docs/rules/transactions-locking.md`, `docs/rules/security.md`, `docs/rules/api.md`, `docs/rules/exemplars.md`, `docs/rules/jobs-queues.md`, `docs/rules/models-queries.md`, `docs/rules/tenancy-sync.md`, `docs/rules/schema-migrations.md`, `docs/rules/frontend-blade-livewire.md`, `docs/rules/frontend-react.md`, `docs/rules/tests.md`.

## Entry points
7 changed directly (routes, screens, jobs, commands, schedules), 308 reached through callers of changed services and models.

## Checks
skipped (CI runs these)

Warning: tests/Support/PreparesTestTenantDatabase.php changed and the worktree's patch no longer applies to the new version; tests share the common tenant test database

Warning: A merge conflict in app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php, app/Models/Tenant/Invoice.php, resources/views/pos/components/_actions.blade.php was settled by a script that keeps both sides, so these files may hold doubled lines or code that does not belong together. A finding there may come from the script, not the author

Everything above, in full: `setup.json` in this folder. Next: the agent stages (change map, planner, reviewers), not built yet.

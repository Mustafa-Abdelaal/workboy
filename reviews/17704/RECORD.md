# Review record: 17704 Customer App | Create Draft Order and assign customer to the Pharmacy

> **Read this first.** The review ledger for work item 17704 (customer app order request handed to a tenant pharmacy as a draft) across every PR and pass.
> **State:** 0 Critical, 5 Major open (F2, F8, F14, F15, F16), 8 Minor open · last reviewed through 941e68738.
> **Next step:** owner picks what to post (pass 2 candidates below), then re-review after the author's next push.

## PRs
| PR | Source → target | Status |
|---|---|---|
| 16914 | feature/customer-create-order-rebuilt → development | active |

## Passes
| Date | Reviewed through | Outcome |
|---|---|---|
| 2026-12-08 | a0fc50e0d | BLOCKED + TESTS MISSING: 1 Critical, 7 Major, 3 Minor posted (threads 114489-114500) plus a scope note |
| 2026-12-10 | 941e68738 | CONDITIONAL + TESTS MISSING: F1, F3, F5, F6, F9, F10, F11, F13 fixed by 07532ec4a; F2, F8 still open; 3 new Major (F14-F16), 7 new Minor. Range measured from main (f8896ea42) because development lags main. Reviewer C2-1 (print 500 on null user) rejected by deep check. Rami's 115026-115028 not duplicated |

## Findings
| ID | Sev | Rule | Where | What goes wrong | Status | Thread | Found by | Last checked |
|---|---|---|---|---|---|---|---|---|
| F1 | Critical | SN7, spec | CreateTenantOrderService.php | order became a tenant `orders` row nobody reads | fixed (07532ec4a: real POS insurance draft) | 114489 | both reviewers | 941e68738 |
| F2 | Major | spec | (missing) | AC2 source column/filter/permission, AC3 tenant display, AC5 landlord dashboard, AC6 permission strings still missing; nullable user and source done | open (partly fixed) | 114490 | both reviewers, deep check | 941e68738 |
| F3 | Major | SN7, DB17 | landlord orders migrations | landlord orders/order_items copied order_requests | fixed (dropped) | 114491 | C1 reviewer | 941e68738 |
| F4 | Scope | DC3 | OrderRequestService.php | cancel/reject after submit | won't fix (author agreed in 114509) | 114492 | C1 reviewer | 941e68738 |
| F5 | Major | TX9, J1 | SubmitOrderRequestService.php | failed hand-over lost | fixed (log not rethrow, 5 tries, sweep); never-deliverable loop is Rami 115026 | 114493 | both reviewers | 941e68738 |
| F6 | Major | DC7 | CreateTenantOrderService.php:111 | separate customers: other pharmacy's customer attached | fixed (pharmacy filter, phone uniqueness relaxed, doc + tests) | 114494 | C2 reviewer | 941e68738 |
| F7 | Minor (was Major) | DC7 | CreateTenantOrderService.php:108-113 | no landlord customer link; match is phone + exact name; shared-customers tenants reuse another pharmacy's customer (owner to confirm vs ruling) | open (partly fixed: concurrency handled) | 114495 | C2 reviewer, deep check | 941e68738 |
| F8 | Major | DC2 | CreateTenantOrderService.php:101 | product replace never moves order_request_items (FK on masterfile_id, not id), so a replaced product fails delivery for good; now fails fast, then loops via sweep | open (partly fixed: withTrashed + fail fast) | 114496 | deep check | 941e68738 |
| F9 | Minor | DC9 | CreateTenantOrderService.php:94 | CASH/VISA only on request DTO | fixed | 114498 | C1 + C2 | 941e68738 |
| F10 | Minor | DC1 | CreateTenantOrderService.php:170 | is_chronic dropped | fixed (no test asserts it) | 114499 | deep check | 941e68738 |
| F11 | Minor | DB1, DB5, DB21 | new tables | schema of new tables | fixed (tables dropped; new migration issues are F16, F19) | 114500 | all three | 941e68738 |
| F12 | Minor | SN6 | UpdateOrderRequestDTO.php:95 | pickup option not in story | won't fix | not posted | C1 reviewer | a0fc50e0d |
| F13 | Major | DC8 | AppSources.php:10 | source 4 sendable/overwritable | fixed (request rule, update keeps 4, test) | 114497 | C1 reviewer | 941e68738 |
| F14 | Major | OB2, J1 | CreateTenantOrderService.php:177-179 | strict equality of draft vs quoted totals, retryable LogicException: on PHP 8.5 ~0.6% of orders differ by 0.01 (landlord rounds copay before adding fee), and any rate change after submit; order stuck forever | open | — | C1 reviewer, deep check re-scoped | 941e68738 |
| F15 | Major | L6, J9 | app/Console/Kernel.php:47-57 | sweep queries OrderRequest directly in a scheduler closure, unbounded pluck (indexed, small today) | open | — | C1 reviewer, deep check | 941e68738 |
| F16 | Major (rule floor) | TN3, TN9 | database/migrations/2026_12_09_100000_*.php, 2026_12_09_110000_*.php | tenant migrations use Schema::connection('tenant'); link column named landlord_order_request_id, not *_landlord_id. No runtime harm | open | — | sweep, deep check | 941e68738 |
| F17 | Minor | DC3 | CreateTenantOrderService.php:120 | no ACTIVE filter on tenant insurance company (submit has one) | open | — | deep check | 941e68738 |
| F18 | Minor | J8, TX11 | CreateTenantOrderJob.php:16 | job not ShouldBeUnique; sweep stacks ~4 live copies of a failing request | open | — | C1 reviewer, deep check | 941e68738 |
| F19 | Minor | DB3 | 2026_12_09_110000_make_user_id_nullable_on_invoices_table.php:18-23 | down() fails once a null-user draft exists | open | — | deep check | 941e68738 |
| F20 | Minor | TX1 | CreateTenantOrderService.php:106,112; CustomersService.php:229-231 | pharmacies lock held through the whole draft build, extra customer FOR UPDATE and MAX(code) FOR UPDATE (adds to Rami 115028; no deadlock) | open | — | C1 + C2 reviewers, deep check | 941e68738 |
| F21 | Minor | L6, D6 | CreateTenantOrderService.php:132-137,151 | cart via firstOrCreate on a fresh ULID with raw array; forceFill pharmacy_id per cart item | open | — | C1 reviewer | 941e68738 |
| F22 | Minor | TS11 | tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php; tests/Landlord/Services/.../CreateCustomerOrderServiceTest.php | landlord job tested on tenant base; test named after a deleted service | open | — | C1 + C2 reviewers | 941e68738 |
| C2-1 | — | SN9 | InvoiceResource.php:38 | print 500 on null user | rejected (framework nulls a resource over null; tinker confirmed) | — | C2 reviewer | 941e68738 |

Status: open · fixed · disputed · won't fix · regressed.

## Other reviewer's live threads (Rami, not duplicated)
- 115026 Kernel.php:47: never-deliverable request resent every 5 minutes forever. F8 and F14 feed it.
- 115027 CreateTenantOrderService.php:155: draft takes tenant-wide max invoice number.
- 115028 CustomersService.php:97: every customer create locks the tenant's first pharmacies row. F20 adds to it.

## Open finding details

### F2 · Major · acceptance criteria still missing
Nullable `user_id` and source 4 landed. Still nothing for: AC2 source column + filter on invoices list and its permission; AC3 payment type on tenant details/list (only landlord `OrderRequestResource` gained it); AC5 landlord dashboard of order requests; AC6 permission labels. Fix: build them or state the split into follow-up stories on the PR.

### F8 · Major · replaced product fails delivery for good
`order_request_items.product_masterfile_id` references `products.masterfile_id`; `ReplaceProductReferencesService::getItemForeignKeys()` rewrites only FKs on `id`, so lines are never moved. After the replace soft-deletes the old item, `:101` throws `UnexpectedValueException` every run; the sweep resends forever. A trashed product with a live item passes. Fix: follow the replacement, or a terminal "undeliverable" state (with 115026).

### F14 · Major · strict totals check strands orders
Landlord quote: `round(round(copay,2)+fee,2)`, line base `round(price*qty,2)`; tenant: `round(copay+fee,2)`, base `price*qty`. PHP 8.2: 0 mismatches in 200k random orders. PHP 8.5 (Laravel 13 image): 1,180 (0.6%); e.g. lines 944.78, 377.30, 650.62, 25% copay, fee 25: quote 518.17, draft 518.18. Also any payout-plan/commission/contribution change between submit and job. LogicException retries 5x then the sweep loops. Fix: tolerance of 0.01 and `UnexpectedValueException`, plus the terminal state from 115026. Owner decision needed: accept a cent gap, or always create the draft and let the pharmacist re-price.

### F15 · Major · sweep in a Kernel closure
Move to `OrderRequestService` (`chunkById(500)`) and an artisan command like its siblings.

### F16 · Major (rule floor) · tenant migration conventions
`Schema::connection('tenant')` → `Schema::` (TN3). Rename `landlord_order_request_id` → `order_request_landlord_id` (TN9), cheap while unmerged.

## Owner rulings
- 2026-12-08 · F4 won't fix: cancel and reject propagation out of scope.
- 2026-12-08 · F6: several customers with the same phone allowed; create in the order's pharmacy rather than reuse another pharmacy's.
- 2026-12-08 · F2 responsible user: draft `user_id` nullable; the pharmacist who continues it becomes its user.
- 2026-12-08 · F12 won't fix: pickup option approved, not posted.
- 2026-12-08 · F13: source 4 = created from a landlord order request; never sent by POS clients, never changed; order request gets `tenant_id` and `tenant_invoice_id` on hand-over.

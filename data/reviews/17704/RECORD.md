# Review record: 17704 Feature/customer create order rebuilt

> **Read this first.** The review record of this work across every PR and review round: which findings were raised, what became of them, and the PR's comment threads.
> **State:** 21 open findings (1 Critical, 11 Major, 8 Minor) · last reviewed through `12bfd94ba7`.
> **Next step:** give your verdict on each finding in REVIEW-2026-12-13-2.md.

## PRs

| PR | Branches | Status | Link |
|---|---|---|---|
| 16914 | feature/customer-create-order-rebuilt into main | active | https://dev.azure.com/milesegyptdt/RX/_git/rx-backend/pullrequest/16914 |

## Review rounds

| Date | Reviewed through | Outcome |
|---|---|---|
| 2026-12-08 | a0fc50e0d | BLOCKED + TESTS MISSING: 1 Critical, 7 Major, 3 Minor posted (threads 114489-114500) plus a scope note |
| 2026-12-10 | 941e68738 | CONDITIONAL + TESTS MISSING: F1, F3, F5, F6, F9, F10, F11, F13 fixed by 07532ec4a; F2, F8 still open; 3 new Major (F14-F16), 7 new Minor. Range measured from main (f8896ea42) because development lags main. Reviewer C2-1 (print 500 on null user) rejected by deep check. Rami's 115026-115028 not duplicated |
| 2026-12-13 | `c739ac7bf6` | 6 finding(s): 6 Major (REVIEW-2026-12-13.md) |
| 2026-12-13 | `12bfd94ba7` | 6 finding(s): 1 Critical, 3 Major, 2 Minor (REVIEW-2026-12-13-2.md) |

## Findings

Status: open, fixed, disputed, won't fix or regressed (fixed earlier and back again).

| ID | Severity | Rule | Where | What goes wrong | Status | Thread | Found by | Last checked |
|---|---|---|---|---|---|---|---|---|
| F1 | Critical | SN7, spec | CreateTenantOrderService.php | order became a tenant `orders` row nobody reads | fixed (07532ec4a: real pos insurance draft) | 114489 | both reviewers | 941e68738 |
| F2 | Major | spec | (missing) | AC2 source column/filter/permission, AC3 tenant display, AC5 landlord dashboard, AC6 permission strings still missing; nullable user and source done | open (partly fixed) | 114490 | both reviewers, deep check | 941e68738 |
| F3 | Major | SN7, DB17 | landlord orders migrations | landlord orders/order_items copied order_requests | fixed (dropped) | 114491 | C1 reviewer | 941e68738 |
| F4 | Scope | DC3 | OrderRequestService.php | cancel/reject after submit | won't fix (author agreed in 114509) | 114492 | C1 reviewer | 941e68738 |
| F5 | Major | TX9, J1 | SubmitOrderRequestService.php | failed hand-over lost | fixed (log not rethrow, 5 tries, sweep); never-deliverable loop is rami 115026 | 114493 | both reviewers | 941e68738 |
| F6 | Major | DC7 | CreateTenantOrderService.php:111 | separate customers: other pharmacy's customer attached | fixed (pharmacy filter, phone uniqueness relaxed, doc + tests) | 114494 | C2 reviewer | 941e68738 |
| F7 | Minor (was Major) | DC7 | CreateTenantOrderService.php:108-113 | no landlord customer link; match is phone + exact name; shared-customers tenants reuse another pharmacy's customer | won't fix on the reuse part: owner ruled 2026-12-17 it is intended (the link and exact-name match stay open); concurrency handled | 114495 | C2 reviewer, deep check | 941e68738 |
| F8 | Major | DC2 | CreateTenantOrderService.php:101 | product replace never moves order_request_items (FK on masterfile_id, not id), so a replaced product fails delivery for good; now fails fast, then loops via sweep | open (partly fixed: withtrashed + fail fast) | 114496 | deep check | 941e68738 |
| F9 | Minor | DC9 | CreateTenantOrderService.php:94 | CASH/VISA only on request DTO | fixed | 114498 | C1 + C2 | 941e68738 |
| F10 | Minor | DC1 | CreateTenantOrderService.php:170 | is_chronic dropped | fixed (no test asserts it) | 114499 | deep check | 941e68738 |
| F11 | Minor | DB1, DB5, DB21 | new tables | schema of new tables | fixed (tables dropped; new migration issues are f16, f19) | 114500 | all three | 941e68738 |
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
| F23 | Major | — | app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:108 | A Customer App delivery order from a customer who is new to the pharmacy cannot be published | open | — | deep check | c739ac7bf6 |
| F24 | Major | — | app/Http/Resources/Landlord/Api/V1/OrderRequestResource.php:42 | The landlord order list, order source column and filter, payment labels and assigned user from the story are not built | open | — | deep check | c739ac7bf6 |
| F25 | Major | TN8 | app/Services/Landlord/BusinessServices/Customer/OrderRequest/CancelOrderRequestService.php:23 | Cancelling a submitted Customer App order leaves a live draft at the pharmacy that staff can still publish | open | — | deep check | c739ac7bf6 |
| F26 | Major | TN3 | database/migrations/2026_12_09_110000_make_user_id_nullable_on_invoices_table.php:13 | Tenant migrations use Schema::connection('tenant') instead of plain Schema:: | open | — | reviewer (customer order handover to pharmacy draft), deep check | c739ac7bf6 |
| F27 | Major | — | app/Jobs/Landlord/CreateTenantOrderJob.php:54 | Order whose handover fails for good stays 'awaiting pharmacy acceptance' with nobody told | open | — | reviewer (customer order handover to pharmacy draft), deep check | c739ac7bf6 |
| F28 | Major | TN9 | database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php:18 | New tenant column linking to the landlord order request is named landlord_order_request_id instead of order_request_landlord_id | open | — | deep check | c739ac7bf6 |
| F29 | Critical | — | app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:65 | A cancelled Customer App order leaves a live draft in the pharmacy that a cashier can still publish | open | — | reviewer (customer order submit and handover to tenant), deep check | 12bfd94ba7 |
| F30 | Major | — | app/Services/Tenant/CrudServices/CustomersService.php:156 | Cashiers can now save a second customer with a phone number that already exists, with no warning | open | — | reviewer (tenant draft, invoice numbering and customer phone changes), deep check | 12bfd94ba7 |
| F31 | Major | — | app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:107 | A Customer App home delivery order reaches the pharmacy without the delivery address, so a new customer's draft cannot be published as delivery | open | — | deep check | 12bfd94ba7 |
| F32 | Major | — | app/Jobs/Landlord/CreateTenantOrderJob.php:52 | A tenant outage of about 21 minutes permanently drops the order, and the 5-minute retry never picks it up again | open | — | reviewer (customer order submit and handover to tenant), deep check | 12bfd94ba7 |
| F33 | Minor | TX7 | app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php:704 | A cashier's sale can fail with a duplicate invoice number while a Customer App order is being turned into a draft | open | — | reviewer (tenant draft, invoice numbering and customer phone changes) | 12bfd94ba7 |
| F34 | Minor | — | app/DataTransferObjects/Tenants/POSInvoice/CreatePOSInvoiceDTO.php:252 | The new user_id rule in the invoice validation never lets an empty user through, so it reads like a relaxation that does not exist | open | — | deep check | 12bfd94ba7 |
| C2-1 | — | SN9 | InvoiceResource.php:38 | print 500 on null user | rejected (framework nulls a resource over null; tinker confirmed) | — | C2 reviewer | 941e68738 |

## PR comment threads

Azure DevOps does not show thread ids, so each is listed with what its first comment says.

| PR | Thread | What the comment says | File and line | Author | Status |
|---|---|---|---|---|---|
| 16914 | 114489 | Critical The confirmed order lands in a new tenant orders table that no screen reads, instead of a draft invo… | app/Services/Tenant/BusinessServices/Order/CreateOrderFromLandlordService.php:51 | Mustafa | active; settled 2026-12-13: fixed (for the record only) |
| 16914 | 114490 | Major Story acceptance criteria 2 to 6 have no code in this PR | the whole PR | Mustafa | active; settled 2026-12-13: partly fixed (for the record only) |
| 16914 | 114491 | Major · SN7 The landlord orders and orderitems tables are a second copy of orderrequests | database/migrations/landlord/2026_10_18_115656_create_orders_table.php:15 | Mustafa | active; settled 2026-12-13: fixed (for the record only) |
| 16914 | 114492 | Scope Cancel and reject after submit are out of scope for this story | app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php:49 | Mustafa | active; settled 2026-12-13: fixed (for the record only) |
| 16914 | 114493 | Major · TX9, J1 A failed hand-over is lost, and the customer gets an error for an order that was saved | app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php:56 | Mustafa | active; settled 2026-12-13: fixed (for the record only) |
| 16914 | 114494 | Major · DC7 With separate customers on, the phone lookup attaches another pharmacy's customer to this order | app/Services/Tenant/BusinessServices/Order/CreateOrderFromLandlordService.php:45 | Mustafa | active; settled 2026-12-13: partly fixed (for the record only) |
| 16914 | 114495 | Major · DC7 No templatecustomerid link, so a phone number decides who the customer is | app/Services/Tenant/BusinessServices/Order/CreateOrderFromLandlordService.php:45 | Mustafa | active; settled 2026-12-13: not fixed (for the record only) |
| 16914 | 114496 | Major · DC2 A product replace before delivery crashes the hand-over on every try | app/DataTransferObjects/Tenants/Orders/OrderItemDTO.php:26 | Mustafa | active; settled 2026-12-13: partly fixed (for the record only) |
| 16914 | 114497 | Major Source 4 must mean "created from a landlord order request" and never change, but POS can both send it a… | app/Enum/AppSources.php:10 | Mustafa | active; settled 2026-12-13: partly fixed (for the record only) |
| 16914 | 114498 | Minor The cash-or-visa rule lives in one place only | app/DataTransferObjects/Landlord/OrderRequests/UpdateOrderRequestDTO.php:95 | Mustafa | active; settled 2026-12-13: not fixed (for the record only) |
| 16914 | 114499 | Minor The chronic or acute choice is dropped in the hand-over | app/Services/Landlord/BusinessServices/Customer/Order/CreateCustomerOrderService.php:30 | Mustafa | active; settled 2026-12-13: fixed (for the record only) |
| 16914 | 114500 | Minor · DB21, DB5, DB1 Schema problems in the new tables | database/migrations/landlord/2026_10_18_115656_create_orders_table.php:17 | Mustafa | active; settled 2026-12-13: fixed (for the record only) |
| 16914 | 114506 | 🟠 Major — A failed tenant dispatch strands a committed order | app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php:61 | rami.amro.ahmed | fixed |
| 16914 | 114507 | 🟠 Major (question for the author) — Responsible user is not implemented | app/Models/Tenant/Order.php:15 | rami.amro.ahmed | wontFix |
| 16914 | 114508 | 🟠 Major — Customer lookup ignores the pharmacy when separatecustomers is on | app/Services/Tenant/BusinessServices/Order/CreateOrderFromLandlordService.php:45 | rami.amro.ahmed | fixed |
| 16914 | 114509 | 🟠 Major (question for the author) — Cancelling after submit leaves the order alive | the whole PR | rami.amro.ahmed | wontFix |
| 16914 | 115026 | Major · J An order request that can never hand over is resent every 5 minutes, forever | app/Console/Kernel.php:47 | rami.amro.ahmed | active; settled 2026-12-13: partly fixed (for the record only) |
| 16914 | 115027 | Major · DC9 The customer-app draft takes the highest invoice number in the whole tenant, so the branch's numb… | app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:155 | rami.amro.ahmed | active; settled 2026-12-13: fixed (for the record only) |
| 16914 | 115028 | Major · TX1 Every customer create now locks the tenant's first pharmacies row, which blocks that pharmacy's w… | app/Services/Tenant/CrudServices/CustomersService.php:97 | rami.amro.ahmed | active; settled 2026-12-13: fixed (for the record only) |

## Owner rulings

- 2026-12-08 · F4 won't fix: cancel and reject propagation out of scope.
- 2026-12-08 · F6: several customers with the same phone allowed; create in the order's pharmacy rather than reuse another pharmacy's.
- 2026-12-08 · F2 responsible user: draft `user_id` nullable; the pharmacist who continues it becomes its user.
- 2026-12-08 · F12 won't fix: pickup option approved, not posted.
- 2026-12-08 · F13: source 4 = created from a landlord order request; never sent by POS clients, never changed; order request gets `tenant_id` and `tenant_invoice_id` on hand-over.
- 2026-12-17 · F7 (PR 17323): a tenant with `separate_customers` off reuses an existing customer row even from another pharmacy, preferring the target pharmacy's own copy; with it on, only the order's pharmacy is matched (F6 still holds there). The test `test_shared_customers_reuses_a_match_from_another_pharmacy` is the intended behaviour.

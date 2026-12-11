# Review record: general-fixes/livewire-refresh-page-listener (no work item)

> **Read this first.** The review ledger for the "General fixes" branch (production log errors, landlord Pharmacies page, purchase invoice branch switch, plus POS cart and tenant DB tooling the PR description doesn't mention).
> **State:** 1 Critical, 11 Major, 18 Minor open · last reviewed through 02bcb3d01 (pushed tip cf95a7429 + local merge of origin/main d547fd613).
> **Next step (2026-12-02):** fixes applied locally, uncommitted. Owner to decide F11 approach, F7, F15 part 2, Admin whole-invoice delete; then commit and re-review.

## PRs
| PR | Source → target | Status |
|---|---|---|
| 16857 | general-fixes/livewire-refresh-page-listener → staging (reviewed against origin/main at the owner's request) | active |

## Passes
| Date | Reviewed through | Outcome |
|---|---|---|
| 2026-12-02 | 02bcb3d01 | BLOCKED + TESTS MISSING: 1 Critical, 11 Major, 18 Minor. Nothing posted yet. |

## Earlier threads (posted by another reviewer, not by this tool; never resolve them from here)
| Thread | Topic | Status at 02bcb3d01 |
|---|---|---|
| 111913 | request-chosen pipeline_filters | fixed (guard untested: F12) |
| 111914 | viewPharmacies permission | fixed |
| 111915 | row lock re-checks pending | fixed |
| 111916 | row written vs page invoice | fixed, author's Livewire model claim holds |
| 111917 | Meilisearch inside the lock | partly: the afterCommit replacement causes F2 |
| 111918 | header save pending check | partly: no lock (F3) |
| 111919 | failed row left on screen | fixed (F2 reaches that catch after commit) |
| 111920 | V2 delete no policy | fixed; side effect F8 |
| 111922 | backup registry after rename | fixed; follow-ups F6, F23 |
| 111933 | two pharmacy lists | fixed |
| 112275 (active) | V2 add-row lock before prepare | fixed; follow-up F19 |
| 112276 (active) | full cart refuses edits | fixed as reported; gaps F16, F17 |
| 112277 (active) | customer pick vs cart plan | fixed as reported; new problem F4 on restore |
| 112278 (won't fix) | V2 PATCH client totals | unchanged, not worse |

## Findings
| ID | Sev | Rule | Where | What goes wrong | Status | Thread | Found by | Last checked |
|---|---|---|---|---|---|---|---|---|
| F1 | Critical | SEC4 | TenantDatabaseUserService.php:36 | typed tenant DB name runs stacked SQL as tenant_admin (proven) | open | — | reviewer + deep | 02bcb3d01 |
| F2 | Major | TX12 | PurchaseInvoiceItemService.php:247-254 | post-commit reindex throws, row saved but hidden, re-add doubles it | open | — | reviewer + deep | 02bcb3d01 |
| F3 | Major | TX3 | CreatePurchaseInvoice.php:279, PurchaseInvoiceSummary.php:116-123 | header/summary saves unlocked next to Confirm, totals drift from vendor wallet | open | — | reviewer + deep | 02bcb3d01 |
| F4 | Major | — | PosHandlerForm.php:553-567 | retail POS restore pairs cart plan with saved card's number | open | — | deep | 02bcb3d01 |
| F5 | Major | — | CreateTenantDatabase.php:51-64 | X_2 collides with tenants_database_unique, tenant stays on foreign DB | open | — | deep | 02bcb3d01 |
| F6 | Major | — | TenantService.php:145-155 | tenant cache keeps old connection 60 min after move (pre-existing) | open | — | reviewer + deep | 02bcb3d01 |
| F7 | Major | — | SessionContext.jsx:277-280 | insurance POS draft overwrites unsaved claim edits on reload | open, owner call | — | deep | 02bcb3d01 |
| F8 | Major | AZ7 | V2/PurchaseInvoiceItemController.php:97 | row removal now needs PURCHASE_INVOICES_DELETE, Admin role lacks it | open, owner call | — | reviewer + deep | 02bcb3d01 |
| F9 | Major | L11 | PurchaseInvoiceItemService.php:48-207 | CrudService holds invoice lock/status/recalc rules | open | — | reviewer + deep | 02bcb3d01 |
| F10 | Major | TS8 | CreatePurchaseInvoiceTest | no success test for row removal or V2 PATCH | open | — | reviewer + deep | 02bcb3d01 |
| F11 | Major | TS8, G30 | CreateTenantDatabase.php:36-41 + provisioning | rename/save, createUser, updateDatabaseConnection, command untested; test-only branch | open | — | reviewer + deep | 02bcb3d01 |
| F12 | Major | TS8 | BaseService.php:28-36 | string-pipe guard has no test that fails on revert | open | — | reviewer + deep | 02bcb3d01 |
| F13 | Minor | — | SessionContext.jsx:96-111 | reload rebuilds customer from cart, unsaved local_ addresses lost | open | — | reviewer (downgraded) | 02bcb3d01 |
| F14 | Minor | — | PosHandlerForm.php:768-786 | updateCart blanks cart insurance company/rate/type/delivery fee | open | — | reviewer | 02bcb3d01 |
| F15 | Minor | — | InsurancePortalPOS.jsx:175-188 | card number not filled after restore; typed number blocks saved card | open, owner call | — | reviewer | 02bcb3d01 |
| F16 | Minor | E4 | PosHandler.php:360-370 | service add on full cart shows generic error | open | — | reviewer | 02bcb3d01 |
| F17 | Minor | — | PosHandlerForm bulk add, AddItemToCartService:122-152 | bulk/prefix add past limit saves part, then errors | open | — | reviewer | 02bcb3d01 |
| F18 | Minor | — | CreatePurchaseInvoiceItemService.php:41-67 | fixed discount subtracted per V2 add (pre-existing) | open | — | reviewer + deep | 02bcb3d01 |
| F19 | Minor | TX1 | CreatePurchaseInvoiceItemService.php:35-39 | prepare still inside the open transaction | open | — | reviewer | 02bcb3d01 |
| F20 | Minor | AZ4 | V2/PurchaseInvoiceItemController.php:53-92 | item routes not branch-scoped, show leaks other branch rows (pre-existing) | open | — | reviewer + deep | 02bcb3d01 |
| F21 | Minor | E4 | V2/PurchaseInvoiceItemController.php:48 | store returns raw exception text | open | — | reviewer | 02bcb3d01 |
| F22 | Minor | — | MigrateTenantConnectionCommand.php:178-269 | dry run then real run renames DB, leaves privileged orphan user | open | — | reviewer (downgraded) | 02bcb3d01 |
| F23 | Minor | — | TenantService.php:151-153 | old DB name stays active in backup registry | open | — | reviewer + deep | 02bcb3d01 |
| F24 | Minor | AZ10 | PharmacyService.php:168 | withoutGlobalScope('tenant') no-op on TenantScoped model | open, owner call | — | reviewer + deep | 02bcb3d01 |
| F25 | Minor | — | SideLockedPermissionRegistrar.php | permission-cache change not described, no reset step | open | — | reviewer + deep | 02bcb3d01 |
| F26 | Minor | — | PR description | POS and tenant DB naming changes not described | open | — | reviewer | 02bcb3d01 |
| F27 | Minor | TS21 | UnknownTenantUrlTest.php:41-46 | failed assert leaves a tenant current | open | — | reviewer | 02bcb3d01 |
| F28 | Minor | TN1 | WalletInvoiceActionReason.php:11 | sibling still extends plain Model | open | — | reviewer | 02bcb3d01 |
| F29 | Minor | G1 | SavedCartResource.php:21-26 | copies InsurancePosDraftResource mapping | open | — | reviewer | 02bcb3d01 |
| F30 | Minor | G7, I2 | 7 touched PHP files; 4 new "Error" popups | no strict_types; untranslated title | open | — | sweep | 02bcb3d01 |

## Owner rulings
- 2026-12-02: fix F1-F6 and every open PR thread (112913-112917).
- 2026-12-02: F8 Option B. Keep the purchase-invoices delete permission on row removal and grant it to the Admin role (RoleService plus a tenant data migration). Making destroy depend on edit is wrong.
- 2026-12-02: F7 parked to backlog (owner believed it was main's behaviour; it is new on this branch, flagged back to owner).
- 2026-12-02: everything else: fix what this branch introduced or made worse; log what was already on main (F18, F20, F24, F28, Livewire removeRow permission) to the workboard backlog.

## Fix pass 2026-12-02 (uncommitted)
- Fixed: F1-F6, F8 (Option B), F9, F10, F12, F13, F14, F15 part 1, F16, F17, F19, F21, F22, F23, F27, F29, F30 (strict types, 4 popup titles), threads 112913-112917.
- Not done: F11 (blocked on shared test base `TenantAware`, owner call), F7 (backlog per owner), F15 part 2 (owner call), F25/F26 (PR description, owner to approve text).
- Final Opus review found two strict-types crashes in the retail POS (cart DTO discount type, simplified-address setting) plus a ULID object on the tenant create page; all fixed and covered.
- Checks: 253 covering tests run, all green after fixes (146 rerun after the last edits); PHPStan clean on changed files, baseline 8 entries smaller; Pint clean.

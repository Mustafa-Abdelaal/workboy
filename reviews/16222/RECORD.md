# Review record: 16222 Customer App pharmacy selection and checkout summary

> **Read this first.** The review ledger for this work item across every PR and pass.
> **State:** 3 Major open (F30 default card/address paths, F41 stale-state tests, F32 migration) · pivot pushed at 4ba79eac7 (feature ba6dc819f) · Pint fixed by us.
> **Next step:** author fixes F30, F41, F32 on the feature branch; then re-review PR 16859 threads 113108-113110.

## PRs
| PR | Source → target | Status |
|---|---|---|
| 16706 | feature/customer-checkout-summary → development | merge conflict; superseded by 16859 on 2026-12-02 evening |
| 16859 | pivot/customer-checkout-summary → development | active, canonical again; head 6fe5480ca (pivot-only commit not on the feature branch) |

## Passes
| Date | Reviewed through | Outcome |
|---|---|---|
| 2026-11-30 | f172fc17d | BLOCKED + TESTS MISSING: 22 findings posted to PR 16859 |
| 2026-12-01 | 8c3d0d605 (pivot) | BLOCKED + TESTS MISSING: F1, F15 fixed; 6 new; all reposted inline on 16859 |
| 2026-12-02 | 01f0f5e90 (base e737e8e7b) | BLOCKED + TESTS MISSING: 15 earlier findings fixed; owner rulings 2, 3, 4 not followed (F29-F31); 7 new. 13 threads posted on PR 16706; 16 fixed threads resolved on PR 16859; F20 doc fixed by us (2b168e354) |
| 2026-12-02 late | 4ba79eac7 (pivot) | Owner chose A for F30; F40 settled (keep refusal, doc 82052c1c6). Posted 113108-113110 on 16859, 113111 + replies on 16706; F32 reopened (DB5: my default(false) was wrong). Rami's 8 fixed threads replied, 111058 still open. We cherry-picked 6fe5480ca to feature (2e4caeeb9), merged main, Pint (ba6dc819f), merged into pivot keeping main-only wallet files out, merged development |
| 2026-12-02 eve | 6fe5480ca (pivot) | CONDITIONAL: all but F30 fixed; 11 threads resolved on 16706, 4 on 16859; CI fails only Pint (2 files); tests and PHPStan pass |

## Findings
| ID | Sev | Rule | Where (at 01f0f5e90) | What goes wrong | Status | Thread | Last checked |
|---|---|---|---|---|---|---|---|
| F1 | Critical | G-reach | InsuranceCommissionCalculator | engine namespaces broke POS | fixed | 112232 resolved | 8c3d0d605 |
| F2 | Critical | G1, G12 | CalculateOrderRequestInsuranceService.php:56-68 | ceiling list read as 1.00 | fixed (5c0c6f2fe), tested | 112267 resolved | 01f0f5e90 |
| F3 | Major | S7, G12 | UpdateOrderRequestDTO.php:47 | is_chronic wiped: absent key fixed on PATCH, but submit (toArray carries null key) and explicit null store false | fixed (31d37344e) | 112268 → 16706:112938 resolved | 6fe5480ca |
| F4 | Major | G1, G12, Q19 | CalculateOrderRequestCheckoutService.php:149-156 | raw category rate | fixed (0bab05071), tested | 112269 resolved | 01f0f5e90 |
| F5 | Major | — | CalculateOrderRequestCheckoutService.php:120 | inactive tenant insurance company priced | fixed (0bab05071), tested | 112270 resolved | 01f0f5e90 |
| F6, F14, F16, F18 | — | — | development | out of diff (PR 16878) | closed | 112237/47/49/51 | 8c3d0d605 |
| F7 | Major | A6, Q19 | OrderRequestResource.php:33-36 | delivery_address never loads; duplicate insurance_company key with admin counter; history list has other shape | fixed (31d37344e, 6c641b9dc) | 112271 → 16706:112939 resolved | 6fe5480ca |
| F8 | Major | TS8, TS9 | CustomerOrderRequestTest.php | money rules now tested; rulings 2 and 3, testing tenant, response blocks untested; 5 tests assert the old behaviour | fixed (ae12fc603, 6c641b9dc) | 112756 → 16706:112941 resolved | 6fe5480ca |
| F9 | Minor | DB5 | migration 2026_11_17_000001:14 | subtotal limit column | fixed (column removed) | 112757 resolved | 01f0f5e90 |
| F10 | Minor | — | PharmacyService.php:198-205 | testing tenants at checkout | fixed (04491f775), no test (in F8) | 112758 resolved | 01f0f5e90 |
| F11 | Minor | — | CalculateOrderRequestCheckoutService.php:175-177 | stopped items priced | fixed as asked; superseded by F29 | 112759 resolved | 01f0f5e90 |
| F12 | Minor | — | DeleteOrderRequestItemService.php:76-78 | outage blocks removal | fixed (a4c7f94d2) | 112760 resolved | 01f0f5e90 |
| F13 | Minor | — | UpdateOrderRequestItemService.php:67 | deleted product blocks edits | fixed (2317515cd), tested | 112761 resolved | 01f0f5e90 |
| F15 | Minor | — | pharmacy list prev cursor | fixed | 112248 resolved | 8c3d0d605 |
| F17 | Minor | TS11 | CustomerOrderRequestTest.php:59-61 | landlord tests on tenant base | fixed | 112762 resolved | 01f0f5e90 |
| F19 | Minor | TN13 | — | BaseService on business services | closed by someone else | 112763 | 01f0f5e90 |
| F20 | Minor | — | docs/modules/customer-app.md | doc stale, now contradicts rulings | fixed by us (2b168e354) | 112253 resolved | 01f0f5e90 |
| F21 | Minor | D7, SN1 | — | leftovers | fixed except duplicate key (moved into F7) | 112764 resolved | 01f0f5e90 |
| F22 | — | — | — | moot | closed | 112255 | 8c3d0d605 |
| F23 | Major | G1 | CalculateOrderRequestCheckoutService.php:99-101,141-147 | category overrides ignored | fixed (450c2e103), tested | 112754 resolved | 01f0f5e90 |
| F24 | Major | SN9 | CalculateOrderRequestCheckoutService.php:72-78 | price before pharmacy vs tests | fixed; follows ruling 1 | 112755 resolved | 01f0f5e90 |
| F25 | Minor | G1 | CalculateOrderRequestCheckoutService.php:159-160 | catches report on pharmacy_id | fixed | 112765 resolved | 01f0f5e90 |
| F26 | Minor | TX | UpdateOrderRequestService.php:48 | locks before ownership check | fixed (2317515cd) | 112766 resolved | 01f0f5e90 |
| F27 | Minor | G32, G17 | PharmacyService.php:217; CustomerOrderRequestTest.php:638,702 | untyped closure, "catalog price" test names | fixed (tests renamed) | 112767 → 16706:112942 resolved | 6fe5480ca |
| F28 | Minor | G28 | — | unrelated edits | fixed | 112768 resolved | 01f0f5e90 |
| F29 | Critical | SN9 | CalculateOrderRequestCheckoutService.php:112-117,172-204 | ruling 2: lines with no PharmacyItem priced at landlord price, no stock check, all lines in totals (63.00 quoted vs 39.00) | fixed (ae12fc603) | 16706:112935 resolved | 6fe5480ca |
| F30 | Major | G12, G1 | UpdateOrderRequestService.php:69 | PATCH path fixed (417b13d49). Default card/address paths (f758a6649) only null pharmacy_id/tenant_id: totals keep old delivery fee and pharmacy prices; card path no longer moves the open request to the new card (reverses dev PR 16942); tests assert the stale state | open; owner ruling A | 16706:112936 (reply), 16859:113108 | 6fe5480ca |
| F31 | Major | SN1, G28 | Shared/Insurance/InsuranceSubtotalCappingService.php; Tenant POSInvoice/InsuranceSubtotalCappingService.php | ruling 4: POS capping refactor and test leftovers still in PR | fixed (0957bea89) | 16706:112937 resolved | 6fe5480ca |
| F32 | Major | SN9 | tests/Landlord/Traits/CreatesOrderRequests.php:48-60; CustomerInsuranceCardTest.php:422-434 | default(false) breaks DB5; NOT NULL without default breaks old-code inserts pre-deploy (DB11); unguarded add (DB25); file name stale | regressed (our wrong suggestion), reopened | 16706:112943 reopened, 16859:113110 | 4ba79eac7 |
| F33 | Minor | — | DeleteOrderRequestItemService.php:81-84 | delete refused because another line is stopped | fixed (ae12fc603) | 16706:112944 resolved | 6fe5480ca |
| F34 | Minor | — | UpdateOrderRequestService.php:76 | submit reprices lines the summary showed at captured prices | dropped: owner disagrees (prices are estimates until the invoice, always re-price) | — | 01f0f5e90 |
| F35 | Minor | SN9 | CreateOrderRequestItemService.php:215-217; CalculateOrderRequestCheckoutService.php:72-78; CustomerOrderRequestTest.php:425,897 | coverage-lost line blocks new adds (restore development test); deleted product line overwritten to 0 (keep row and price, leave out of totals) | fixed (ae12fc603, 567b52ac1) | 16706:112946, 112947 resolved | 6fe5480ca |
| F36 | Minor | TS10, TS16, TS17 | CustomerOrderRequestTest.php | 3,191 lines, untagged, duplicate pair, mixed provider | dropped by owner (no specific test-logic issue) | — | 01f0f5e90 |
| F37 | Minor | G28 | PR level | splash zone: card/payment-type hardening ~160 lines, composer.lock bumps 108 lines | dropped by owner (noise: already on development or unrelated lock bumps) | — | 01f0f5e90 |
| F38 | Minor | SN1, Q1, G1 | OrderRequest.php:10; CalculateOrderRequestCheckoutService.php:119-120 | same-namespace import; hand-chained tenant insurance company lookup. invalid_cursor key and raw-table inserts dropped (already on development) | fixed (567b52ac1) | 16706:112948, 112949 resolved | 6fe5480ca |
| F39 | Major | CI | CalculateOrderRequestCheckoutService.php:130; CustomerOrderRequestTest.php | Pint fails (FQCN in docblock, import order); CI Linting red | fixed by us (ba6dc819f) | — | 6fe5480ca |
| F40 | Minor | SN9 | CalculateOrderRequestCheckoutService.php:125-129 | selecting a pharmacy that can fill no line answers 422; doc (2b168e354) says zero estimate, no fee | settled: owner keeps the refusal; doc updated (82052c1c6) | — | 6fe5480ca |
| F41 | Major | TS8, SN9 | CustomerOrderRequestTest.php:1877,1900; CustomerInsuranceCardTest.php:182-211 (pivot) | tests assert stale state after default change; card test reverses PR 16942 | open; posted | 16859:113109, 16706:113111 | 4ba79eac7 |

Rami's threads on PR 16706 (not ours, never resolve): 110369, 110371, 110693, 110694 fixed or moot at 01f0f5e90; 110376, 110377, 110697 partly fixed; 111057 = F3; 111058 (cancel after submit) not fixed, file outside the diff.

## Owner rulings
- 2026-12-02 F30 option A: a new default card or address moves the open order request to it, then clears the pharmacy and re-prices to estimates (as PATCH).
- 2026-12-02 F40: selecting a pharmacy that can fill no line is refused (422) and doesn't set the pharmacy; preferred design.
- F2, 2026-12-01: ceiling = highest value in `copay_ceiling_limit`; empty = no ceiling; acute capped too.
- 2026-12-02 ruling 1: before a pharmacy, lines priced at landlord `consumer_price` as an estimate.
- 2026-12-02 ruling 2: after a pharmacy, the estimate counts only lines with a PharmacyItem and enough stock; others ignored (rows kept), not refused, not landlord-priced. Checkout later drops or flags them.
- 2026-12-02 ruling 3: area or card change on the open order request clears the pharmacy and goes back to estimates (including the default address/card paths).
- 2026-12-02 ruling 4: subtotal limit is out of scope (pharmacy sets it in the POS later); remove from migration and all logic.
- 2026-12-02: author's replies were discussed in person; do not argue them in threads.
- 2026-12-02 ruling 2 details: a PharmacyItem that is stopped, inactive or priced at 0 is also left out of the quote, not refused.
- 2026-12-02: a request with no line the pharmacy can fill is a checkout-story concern (no order without at least one item); this story only updates totals after pharmacy selection.
- 2026-12-02: re-price only on pharmacy selection (last step before checkout); submit re-pricing at the current pharmacy price is fine, prices are estimates until the invoice is printed (F34 dropped).
- 2026-12-02: F35 left to our judgment: coverage-lost line must not block adds (restore development test); deleted-product line keeps its row and price and is left out of totals.
- Sweep: "use a translation key" hits on the NotSupportedByInsuranceException handling are false alarms.

# Review record: 17703 Medical Insurance | Apply final Reject on item after Final Approval

> **Read this first.** The review ledger for this work item across every PR and pass.
> **State:** 13 Major, 15 Minor open · last reviewed through dd2f83346.
> **Next step:** waiting on owner rulings (F9, F11, F6 item path, F21, F23, F25) and the posting decision.

## PRs
| PR | Source → target | Status |
|---|---|---|
| 17140 | pivot/dev/17703-final-reject-item-after-final-approval → development | abandoned 2026-12-10 (moved to staging) |
| 17174 | pivot/stg/17703-final-reject-item-after-final-approval → staging | active; pivot head = feature head dd2f83346 |

Feature branch reviewed: `feature/17703-final-reject-item-after-final-approval`, base f8f29e152 (main).

## Threads already on PR 17174 (copied from 17140, posted by others)
| Thread | Topic | Status on PR |
|---|---|---|
| 115066 | payout racing last-item reject with a returned line | fixed (resolved) |
| 115067 | return sync reading amounts before the claim lock | fixed (resolved) |
| 115068 | last-item share leaves residue in rejected_balance | active, fix claimed in 28d0a8c26 |
| 115070 | partly returned / sub-total cap leaves money in pending | active, fix claimed in 28d0a8c26 |
| 115072 | reason required (AC1) | fixed (resolved) |
| 115073 | dedicated permission (AC4) | fixed (resolved) |
| 115074 | final-rejected badge (AC5) | fixed (resolved) |
| 115075 | ceiling/sub-total claim never reaches Fully Returned | active, fix claimed in 28d0a8c26 |

## Passes
| Date | Reviewed through | Outcome |
|---|---|---|
| 2026-12-10 | dd2f83346 | CONDITIONAL + TESTS MISSING: 0 Critical, 13 Major, 15 Minor; not posted yet. Threads 115068/115075 fixed for named shapes, 115070 fixed on pharmacy side only (F4) |

## Findings
Origin: new = introduced by branch · worse = made worse · main = existing gap on main.
| ID | Sev | Rule | Where (head) | What goes wrong | Origin | Status | Thread | Found by | Last checked |
|---|---|---|---|---|---|---|---|---|---|
| F1 | Major | TX | ActivatePendingBalance.php:74, RejectActivatedBalance.php:56 | checklist whole-claim reject inside payout window: pending stuck +X, balance −X, MP withdraws undeposited X | new | open | — | C2 + deep | dd2f83346 |
| F2 | Major | TX | UpdateInsuranceInvoiceService.php:223-246, SyncInsuranceWalletInvoiceToLandlordService.php:342 | return synced inside payout window then item reject: share taken from one bucket, pending stuck | new | open | — | deep A+B | dd2f83346 |
| F3 | Major | G1 | InsuranceWalletInvoiceService.php:676-678→728 | item reject re-prices other lines at today's RX rate; removed category blocks the reject | worse | open | — | C2 + deep | dd2f83346 |
| F4 | Major | — | UpdateInsuranceInvoiceService.php:222 | sub-total limit: landlord share ignores other lines' landlord return rows → insurance company over-billed | new | open | — | deep A | dd2f83346 |
| F5 | Major | — | FinalRejectInsuranceItemService.php:196-198 | last-item share skips earlier-flagged lines' return rows → residue stuck in rejected | new | open | — | deep A | dd2f83346 |
| F6 | Major | S5 | SyncInsuranceWalletInvoiceToLandlordService.php:466-474, InsuranceAmountCalculatorService.php:693-717 | partial return of last-item line under sub-total limit uses straight per-unit math | new | open (item path: owner) | — | C2 + deep | dd2f83346 |
| F7 | Major | — | SyncInsuranceWalletInvoiceToLandlordService.php:382 | landlord give-back gated on pharmacy amount; 0 pharmacy share → rejected_items_amount never given back | new | open | — | deep B | dd2f83346 |
| F8 | Major | — | InsuranceAmountCalculatorService.php:693-717 | unrounded per-unit give-back leaves 0.01 after thirds | new | open | — | deep B | dd2f83346 |
| F9 | Major | S9 | FinalRejectInsuranceItemService.php:106-116, UpdateInsuranceInvoiceService.php:231-240 | collected statements: own statement rewritten, return statements zeroed but not recalculated; filter untested | new + main | open (owner) | — | C1 + C3 + deep | dd2f83346 |
| F10 | Major | AC5 | FinalRejectInsuranceItemService.php:213-216 | history row has no money amounts or bucket | new | open | — | C1 + C3 + deep | dd2f83346 |
| F11 | Major | — | RejectActivatedBalance.php:51-67, doc decision 6 | landlord insurance company wallet skipped on item path, raised by last-item return | worse | open (owner) | — | C3 + deep | dd2f83346 |
| F12 | Major | TS8 | InsuranceFinalRejectItemTest.php | no test with mismatched calculation modes | new | open | — | C3 | dd2f83346 |
| F13 | Major | TS8 | InsuranceFinalRejectItemTest.php | no test with two item-path rejects on one claim | new | open | — | C3 | dd2f83346 |
| F14 | Minor | E4 | InsuranceInvoiceReview.php:1161 | reason >1000 chars fails silently | new | open | — | C1 | dd2f83346 |
| F15 | Minor | API | WalletInvoiceDetailsResource.php:71-83 | API lacks final_rejected | new | open | — | C1 | dd2f83346 |
| F16 | Minor | L27 | InsuranceInvoiceService.php:207-217, share math in two services | duplicated logic | new | open | — | C1 | dd2f83346 |
| F17 | Minor | DB5 | landlord migration :21 | default(0) on new column | new | open (owner) | — | C1 + sweep | dd2f83346 |
| F18 | Minor | TX4 | UpdateInsuranceInvoiceService::update | long landlord transaction | main | open | — | C1 | dd2f83346 |
| F19 | Minor | SN9 | BackfillReturnedInsuranceItemStatus.php:42 | final-rejected returned lines re-counted forever | new | open | — | C2 | dd2f83346 |
| F20 | Minor | G28 | CartService.php:141-147 | unrelated POS cart change, makes product consumer_price fallback live | new | open (owner) | — | C2 + deep | dd2f83346 |
| F21 | Minor | TS11 | tests/Tenant/InsurancePayout/* | landlord Livewire action tested on tenant base | new (main pattern) | open (owner) | — | C3 | dd2f83346 |
| F22 | Minor | doc | docs/feature/insurance-final-reject-item.md | wrong permission rollout command, "once" job count, stale lines, rejected-options §4, open §7 | new | open | — | C1 + C3 | dd2f83346 |
| F23 | Minor | CLAUDE.md | docs/rules/php-layers.md:103 (L27) + 3 docs with old AssertsMatchingNumbers path | general doc change on feature branch | new | open | — | C3 | dd2f83346 |
| F24 | Minor | G21 | test comments | scenario IDs with no ledger, two point at wrong test | new | open | — | C3 | dd2f83346 |
| F25 | Minor | TS10/TS9 | L5, Z1, C1; A13, C10/C11/C13, R6 | redundant tests; production steps copied by hand | new | open | — | C3 | dd2f83346 |
| F26 | Minor | TS8 | H3/H1 | reason length, Arabic keys, pharmacy page render untested | new | open | — | C3 | dd2f83346 |
| F27 | Minor | G7/G32/L10/G11 | sweep appendix | strict_types missing on touched files, untyped closures, blanket withoutGlobalScopes in loadTenantClaim | new | open | — | sweep | dd2f83346 |
| F28 | Minor | — | lock guard | removing lockForUpdate in finalRejectUnderClaimLock fails no test | new | open | — | C3 | dd2f83346 |

Existing on main, inherited (not findings against this PR): checklist reject racing payout on a claim with a waiting return (pending +r, balance −r); return math ignores return unit (raw qty/quantity); whole-claim reject recalculates a collected statement.
Not verified: does the Marketplace de-duplicate wallet updates on reference_id/reference_type (item withdrawals reuse the claim id).

## Owner rulings

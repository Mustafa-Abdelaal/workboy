# Review record: bugfix/wallet-sync-job-and-row-kinds (no work item) Insurance wallet sync job, claim/return rule, vendor partial payments

> **Read this first.** The review ledger for this branch across every PR and pass: our reviews (F1 to F44) and a teammate's 12 comments on PR 16925 (T1 to T12).
> **State (2026-12-02, pass 3):** open: 1 Critical (carried from main, owner to rule), 9 Major, 18 Minor. Three thread replies (T3, T8, T12) say more than the code backs. Every F1 to F17 fix still holds. Last reviewed: feature `555009246`, pivot `84fcf4539`.
> **Next step:** wait for QC on bugs 17244-17249 and the teammate's answers on the 8 threads; re-review only what they raise. Deploy note: the `vendor_transactions` drop migration runs with this PR.

## Fixes the branch claims (pass 3: all still hold)
Parallel returns take turns under the claim lock (W-39, W-33) · a return waits for its claim (W-32) · claim/return/settlement row told apart by link (W-38; backfill 2026-12-02) · zero, capped and copay-ceiling claims can close (W-38, except F3) · prior status read from the DB · reviewer locks pharmacy claim first, refuses return rows · statement totals in a unique queued job (but see F21) · half-finished sync fails loudly (T3) · landlord audits pinned for three models (but see F23) · pure profit by link (T10) · vendor remainder sign, lock, overpay and non-positive refusal, Form Requests (W-34) · bulk settle route, one-time money move, permission, one vendor (W-41) · row Settle posts to settle route (F17) · Filament screen deleted (W-36) · operator command deleted (F2).

## PRs
| PR | Source → target | Status |
|---|---|---|
| 16925 | pivot/stg/wallet-sync-job-and-row-kinds → staging | Active. Staging merged in `792359776` (one conflict in landlord `WalletInvoiceService::listQuery()`, resolved cleanly: staging's eager loads plus our `linkedReturnsTotals()` join). Feature commits arrive by cherry-pick (`358b9c971`, `84fcf4539`, identical to `8d2424647`, `555009246`). Pivot carries no `main` commit staging lacks. Pivot delta vs staging = feature delta vs main, except staging's extra test that ran the deleted command (dropped in the pivot) and one import staging already had. |
| none yet | bugfix/wallet-sync-job-and-row-kinds → main | after staging QC; F24 must be fixed first |

## Passes
| Date | Reviewed through | Outcome |
|---|---|---|
| 2026-11-30 | 90e867441 | CONDITIONAL: 5 Major, 9 Minor (F1 to F16) |
| 2026-12-01 | pivot iteration 11 | teammate: 2 Critical, 8 Major (T1 to T12); all answered by `3848629e0` |
| 2026-12-02 | 555009246 | F17 found and fixed while writing QC |
| 2026-12-02 | round 4 fixes, local `76572ea3c` | F18-F20, F35-F38 closed by removing the vendor page; F21-F24, F27-F34, F39-F42 fixed; F25 = W-40 and F26 = W-45 logged; F43, F44 fixed in docs and the PR draft. 656 covering tests pass (2 fixed after the first run), PHPStan clean on changed files, baseline -36 entries. Not yet pushed |
| 2026-12-02 | pushed: feature `e854ed09b` (adds `9e53b8729` VendorTransaction model/table/permissions removal, `daaeaae5b` W-46/W-47, merge of main), pivot `abba62e3e` | Main merge: 1 conflict in `WalletInvoiceService::listQuery` (kept main's company eager loads + branch's `linkedReturnsTotals`), 100 wallet invoice tests pass; 78 vendor/role tests pass. Pivot diff vs staging equals feature diff vs main, file by file; baseline shrinks only. PR description updated, 8 thread replies posted, QC bugs 17244-17249 created Resolved, related to 16609 and linked to the PR |
| 2026-12-02 | feature `555009246`, pivot `84fcf4539` | CONDITIONAL + TESTS MISSING. Opus chunks (4) and Opus deep checks (2), no-post. New: 1 Critical carried from main (F25), 9 Major, 18 Minor; 3 replies overclaim; PR QC list has wrong labels (F44) |

## Findings: earlier passes (all re-checked 2026-12-02 at `555009246`)
| ID | Sev | What | Status | Test that goes red on revert |
|---|---|---|---|---|
| F1 | Major | unlinked returns read as claims | ✅ backfilled prod; staging DB never counted | `WalletInvoiceServiceClaimRowKindsTest::test_claims_are_picked_by_their_links…`, `MedicalInsuranceCompanyServiceTest` pending pair |
| F2 | Major | command wrote unlinked returns | ✅ deleted; one test still calls it on the feature branch (F24) | n/a |
| F3 | Major | float compare on 1/6-strip returns | won't fix now (W-44) | n/a |
| F4 | Major | vendor invoice paid twice | ✅ | `SettleMultiVendorTransactionServiceTest::test_a_bulk_settled_invoice_cannot_be_paid_again…` |
| F5 | Major | no settle permission | ✅ | `VendorTransactionControllerTest::test_only_a_user_with_the_settle_permission…` (both) |
| F6 | Minor | reviewer action on a return row | ✅ | `…ReturnCascadeTest::test_a_return_row_can_not_be_approved_or_rejected…` |
| F7 | Minor | lock-order comments | ✅ (one wording slip, in F42) | n/a |
| F8 | Minor | job settings untested | ✅ | `SyncInsuranceWalletInvoiceToLandlordJobTest`, release test in `…ServiceTest` |
| F9 | Minor | sign-to-link switches untested | ✅ except the observer (F31) | `ClaimRowKindsTest`, `ZeroClaimFullyReturnedTest` |
| F10 | Minor | old rows' `current_balance` | pre-existing (W-43) | n/a |
| F11 | Minor | no READ COMMITTED | ✅ | none possible under `TenantAware` |
| F12 | Minor | NotProductionController by sign | ✅ | none (dev tool, TS27) |
| F13 | Minor | hand-rolled tenant transaction | ✅ | n/a |
| F14 | Minor | unrelated docs on branch | ✅ | n/a |
| F15 | Major | bulk settle moved money twice | ✅ | `SettleMulti…Test::test_a_bulk_settled_invoice…` :179-182 |
| F16 | Minor | `subTransactions` unauthorized | pre-existing (W-42) | n/a |
| F17 | Major | row Settle had no `data-url` | ✅ | `VendorTransactionControllerTest::test_an_unsettled_vendor_invoice_row_points…` |

## Findings: pass 3 (2026-12-02), all open
| ID | Sev | Where | What goes wrong | New or carried | Found by |
|---|---|---|---|---|---|
| F18 | Major | `vendor-transaction/index.blade.php:132-138`, modal `:23-33` | row Settle popup ignores its own register picker and bank-transfer switch; money leaves the top bar's register | made reachable by F17 | C4, deep A |
| F19 | Major | `vendor-transaction/index.blade.php:167` | after any refused payment the popup's Settle button stays disabled until reload (QC 3 step 3 can't be followed) | made reachable by F17 | C4, deep A |
| F20 | Major | `SettleMultiVendorTransactionService.php:53-64` | bulk total of 0 or below accepted: stale paid invoice plus a purchase return deposits into the register and raises the vendor balance | made reachable by bulk fix | C4, deep A |
| F21 | Major | `InsuranceWalletInvoicesActionsService.php:165-171` | totals job's unique lock taken at dispatch inside the landlord tx; a rolled-back action blocks that statement's totals 10 min | new | C2, deep B |
| F22 | Major | `UpdateInsuranceInvoiceService.php:91-123` vs sync | reviewer item edit and a return sync wait on each other across DBs (undetected, 50 s); timeout leaves landlord insurance company wallet off | new (sync now holds landlord parent) | deep B |
| F23 | Major | `Landlord/Wallet.php:11`, `Landlord/InsuranceInvoice.php:15` | still package `Auditable`: reviewer reject and every sync audit landlord rows into the pharmacy DB; PR text "landlord audits stay on the landlord" over-claims (T5) | behavior from main, claim new | C2, deep B |
| F24 | Major | feature `ContractedCategoryOverrideResolutionTest.php:569-596` | still runs the deleted `invoices:sync-missing-insurance`; PR into main goes red (pivot already dropped it) | new | C1, coordinator |
| F25 | Critical | `SyncInsuranceWalletInvoiceToLandlordService.php:703-710` (+ `UpdateInsuranceInvoiceService.php:214`) | partial return line `rx_amount` subtracts the whole line's copay, commission and cap; export, totals card and statement `sum_amount` over-bill the insurance company (2×100, copay 10, comm 5, return 1: −85 not −92.5) | carried unchanged from main | C1, deep B |
| F26 | Major | `InsuranceAmountCalculatorService.php:782-795` | landlord company excess for a return counts later returns; two returns before the sync give back too little | carried; wait-for-claim widens one case | C1, deep B |
| F27 | Minor | `WalletInvoicesService.php:352`, `InsuranceWalletInvoiceService.php:478` | production docblocks name deleted sync methods | new | C1 |
| F28 | Minor | `InsuranceWalletInvoicesActionsService.php:72-76` | mismatch check only when landlord ended on the clicked status; T3 reply over-claims | new | C2, deep B |
| F29 | Minor | sync `:257-336` vs `docs/rules/transactions-locking.md` TX4 | wallets move inside the landlord tx, TX4 says after; owner picks which changes | new | C1, deep B |
| F30 | Minor | `docs/matching-numbers.md:23` | still defines a claim by sign | stale | C3, deep A |
| F31 | Minor | `InsuranceInvoiceObserver.php:30`, `ClaimRowKindsTest:170-196` | cascade never matches real return lines; test builds a shape the sync never writes | observer from main, test new | C3, C2, deep A |
| F32 | Minor | `WalletInvoicesFilter::amount_from`, `WalletInvoice::originalInvoice/returns`, `InsuranceInvoice::originalItem/returns` | dead code the branch edited instead of deleting | new | C3, C2 |
| F33 | Minor | `InsuranceInvoice.php:93-114` | `returnLines()` by `invoice_return_id`; pre-Sep-2025 return lines lack it (local: 73 of 157) | new rule, old data | C2 |
| F34 | Minor | `scopeClaimRows` vs `MedicalInsuranceCompanyService::listedRowsCondition` | claim rule written twice (same SQL today) | carried | C3 |
| F35 | Minor | both vendor Form Requests `:29` | `has('is_bank_transfer')` treats "0" as true | new | C4 |
| F36 | Minor | `_action-menu.blade.php:3` | row Settle shown without `settle` ability | new | C4 |
| F37 | Minor | `SettleVendorInvoiceService.php:55-71`, controller `:131,:152` | missing, non-vendor or unseen-wallet id gives 500 (plain `\Exception` or uncaught `Error`) | new | C4, deep A |
| F38 | Minor | both vendor Form Requests `:21-22` | no register and no bank transfer accepted server-side | carried | deep A |
| F39 | Minor | `RecalculateInsuranceStatementTotalsJob.php` | no queue, no backoff (exemplar J1) | new | C2 |
| F40 | Minor | `InsuranceWalletInvoicesActionsService.php:205-213` | repeat-click path doesn't restore the landlord context on failure | new | C2 |
| F41 | Minor | `LandlordInsuranceWalletInvoiceFinalApproved::$afterCommit` | property ignored in v10; instant payout listener runs inline | carried | deep B |
| F42 | Minor | many | loose ends: "platform"/"insurer" in ~31 new lines incl. a test name; stale comments (sync `:49,:118,:216`, test docblocks naming the listener, `findListRow`, vendor services); `SettleVendorTransactionDTO` dead `toArray`/`rules`; vendor business services extend `BaseTenantService`; `AuditsToLandlord` and `BuildsReviewedInsuranceClaims` in the wrong folders; blanket `withoutGlobalScopes()` | new | all |
| F43 | Minor | docs | payout-activation doc :471 says nothing credits the landlord wallet (code does); W-34 in wallet-issues.md describes unreachable ❌ and the rejected `abs` fix; wallet-issues.md has 4 dead links and branch-progress sections; staging's general-wallet-invoices doc names the deleted Filament class | new | C4, C3 |
| F44 | Minor | PR description QC | menu is "Contracts > Insurance Companies"; "Wallet Invoices List" is the blue icon's tooltip; filter is "Settled Status", needs "Search", no "All"; "FULLY RETURNED" stamp shows on staging too; QC 3 step 3 blocked by F19; QC 3 needs `wallet_invoices_settle`; step 4 should say where balances show; QC 1 doesn't say where to set the 100% contribution | new | C3, C4 |

## Teammate threads (never reply or resolve; checked 2026-12-02)
| ID | Thread | Our answer | Pass 3 check |
|---|---|---|---|
| T1 | 112506 | fixed `96691f2ae` | ✅ backed |
| T2 | 112507 | declined, follow main | ✅ all three claims hold; another branch's invoice alone ends in a 500 (F37) |
| T3 | 112508 | fixed `3848629e0` | ⚠️ over-claims: "names both statuses" only on an exact repeat (F28); `failed_jobs` only after 5 tries |
| T4 | 112509 | backfill done | ⚠️ count covered rows ≤ 0 only; staging DB never counted |
| T5 | 112510 | fixed | ⚠️ Wallet and InsuranceInvoice still audit to the pharmacy (F23) |
| T6 | 112511 | fixed | ✅ backed for typed amounts; bulk total ≤ 0 open (F20) |
| T7 | 112512 | fixed | ⚠️ push waits for commit, unique lock does not (F21) |
| T8 | 112513 | declined, "a line always has a unit" | ❌ reason false: `unit_landlord_id` nullable, DTO `nullable`; real guarantee is product `packaging_id` (also nullable). Count prod before keeping the decline |
| T9 | 112514 | follow-up ticket | ✅ "staging had it too" true; ticket unchecked |
| T10 | 112515 | fixed | ✅ backed |
| T11 | 112516 | fixed | ✅ backed per figure |
| T12 | 112517 | covered by `InsurancePayoutLifecycleTest` | ❌ "asserts … the landlord wallet" false: it checks the pharmacy-side insurance company wallet; landlord mirror is off |

## Owner rulings
- F1: repair old unlinked rows outside the code (2026-11-30); prod backfill done 2026-12-02. F2: delete the command (2026-11-30).
- F3 won't fix now (W-44). F10, F16 pre-existing (W-43, W-42). F4, F5: `wallet_invoices_settle` (2026-11-30).
- T2: follow main (2026-12-01). T8: no guard for data that doesn't exist (2026-12-01; pass 3 says the premise is wrong). T9: follow-up ticket (2026-12-01).
- Pivot takes only the feature's own commits, never main's.
- 2026-12-02: F25 and F26 are carried from main and not made worse here: log both in `docs/backlog/wallet-issues.md` for later, no fix in this PR.
- 2026-12-02: `/vendor/transactions` is a deprecated page with no menu entry (owner asked the team). Confirm it is unused, then remove the page and every piece of logic only it uses. That closes F18, F19, F20, F35 to F38 and the vendor parts of F42. New doc rule: when validating a bug, check the page is reachable from the UI; unreachable pages are deprecated and get removed or left alone, not fixed. Backlog task to audit other unreachable pages (example: loyalty setup).
- 2026-12-02: F21, F22, F23, F24 fixed as suggested. F29: wallets keep moving inside the transaction (money correctness comes first); rewrite TX4 to match; every wallet write is an increment or decrement, never a balance assignment. Minors F27 to F44 fixed unless one needs the owner.
- 2026-12-02 (T3): restructure every landlord+tenant write as `tenant->transaction(fn () => landlord->transaction(fn () => …))` so the two commits run back to back with no code between; document it as the required shape. New doc rule: logging is never error handling. The reviewer repeat-click path must fail visibly in every mismatch case (F28), not rely on a log line.
- 2026-12-02 (T8): take the teammate's fix (B: `originalQuantityLU()`/`returnedQuantityLU()` return 0 on a null unit; cancel refuses an order with a unit-less line) and also C: find exactly what is wrong with the ~12 catalog products with no packaging unit (read-only, subagent).
- 2026-12-02 (T12): post a one-line correction: the test checks the pharmacy-side insurance company wallet, not the landlord one.

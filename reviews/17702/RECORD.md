# Review record: 17702 Medical Insurance | pharmacy amount in the export, month filter

> **Read this first.** The review ledger for this work item across every PR and pass; every open finding is explained in full under "Finding details".
> **State:** 14 of our 16 posted findings fixed in 8002b15f9; F6 partly fixed (one false sentence left in the doc), F4 open with no change asked · last reviewed through 8002b15f9.
> **Next step:** author corrects the one doc sentence (thread 114265), then re-check and resolve it. Still unanswered: whether to run the production query for wallets main may have short-changed.

## Words used below

- **Claim:** one insured sale, as the landlord sees it (`wallet_invoices`). A return on that sale is its own row, linked to the claim.
- **Pharmacy wallet:** the pharmacy group's insurance wallet. A claim's money goes into its **pending** balance when the claim syncs, and **payout** later moves it to the paid balance.
- **Sub-total limit (capped sale):** the insurance company pays on at most this much of a sale; the customer pays what is over it.
- **Approval ID:** the new screen label for the `claim_form` column.
- **Accounting export:** the new `insurance_details_accounting.xlsx` from the all-companies Wallet Invoices tab. The **old export** is the insurance company page's `insurance_details.xlsx`.

## PRs
| PR | Source → target | Status |
|---|---|---|
| 17080 | pivot/dev/17702-landlord-wallet-invoices-accounting-export (c4cea7c58) → development | active; 5 threads by rami.amro.ahmed, all answered by the author, still Active; 16 threads of ours posted 2026-12-08; CI build 39940 queued, not started at the 2026-12-08 check |
| none | feature/17702-landlord-wallet-invoices-accounting-export → main | not opened yet |

## Passes
| Date | Reviewed through | Outcome |
|---|---|---|
| 2026-12-07 | d4b6091fb | CONDITIONAL + TESTS MISSING: 9 Major, 8 Minor, nothing posted |
| 2026-12-08 | 9e06b2228 | CONDITIONAL + TESTS MISSING: F1, F10 fixed; no local test run |
| 2026-12-08 | 9e06b2228 | owner rulings applied, F20 re-checked with the real calculator: 3 Major, 15 Minor, nothing posted |
| 2026-12-08 | 9e06b2228 | posted 3 Major and 13 Minor on PR 17080 (threads 114262, 114264-114278); F23, F25 won't fix |
| 2026-12-08 | 8002b15f9 | author replied on all 16: 14 fixed, F6 partly, F4 no change; checked by reading, no tests run; whole diff not re-reviewed |
| 2026-12-08 | 8002b15f9 | replied on all 16 threads: 14 set Fixed, 114271 set Closed, 114265 left Active |

## PR threads (not ours: never resolve)
| Thread | About | Ruling at 9e06b2228 |
|---|---|---|
| 114072 | deposit on capped invoice with return | fixed, reply true |
| 114073 | cancelled return read as a sale | not fixed; reply true (cancel is blocked), same as F4 |
| 114074 | export company filter vs table | fixed, reply true (also changes Settle, F23) |
| 114075 | export row building in controller | fixed, reply true |
| 114076 | E2E fills hidden month input | fixed for that test; the other E2E test is still broken (F7) |

## Findings
"Main" column: "branch" = only on this branch; "main" = same on main; "worse" = on main, branch makes it worse; "fixes" = main is wrong and the branch corrects it.

| ID | Sev | Main | Where | What goes wrong | Status | Thread | Last checked |
|---|---|---|---|---|---|---|---|
| F2 | Major | worse | InsuranceInvoiceService.php:188 | approval ID edit leaves the returns on the old ID | fixed | 114264 | 8002b15f9 |
| F6 | Major | branch | feature doc + PR text | statements that are not true | open (partly fixed) | 114265 | 8002b15f9 |
| F7 | Major | branch | tests/e2e/pages/WalletInvoicesPage.js:15 | browser test selects an element that does not exist | fixed | 114262 | 8002b15f9 |
| F20 | Minor (was Major) | fixes | InsuranceCappedReturnCalculatorService.php:130 | capped return pricing change is not in the PR description | fixed | 114266 | 8002b15f9 |
| F11 | Minor | branch | CalculatePharmacyWalletDepositService.php:83 | some rejected claims show a deposit | fixed | 114267 | 8002b15f9 |
| F22 | Minor | branch | CalculatePharmacyWalletDepositService.php:51 | deleted pharmacy group shows deposit 0 | fixed | 114268 | 8002b15f9 |
| F21 | Minor | branch | CalculatePharmacyWalletDepositService.php:55 | one failing pharmacy group fails the whole export | fixed | 114269 | 8002b15f9 |
| F5 | Minor | branch (deposit cell) | InsuranceItemsFormatOneExportSheet.php:32 | two claims sharing a number show one deposit | fixed | 114270 | 8002b15f9 |
| F4 | Minor | main | InsuranceInvoiceService.php:85 | cancelled return would be read as a sale | open (no change asked in this PR) | 114271 | 8002b15f9 |
| F12 | Minor | main | InsuranceInvoiceReview.php:860 | failed save leaves landlord and pharmacy with different IDs | fixed | 114272 | 8002b15f9 |
| F24 | Minor | worse | _filters.blade.php:76, InsuranceInvoiceReview.php:855 | rename is partial | fixed | 114273 | 8002b15f9 |
| F8 | Minor (was Major) | branch | WalletInvoiceAccountingExportTest.php:84 | nothing pins the old export | fixed | 114274 | 8002b15f9 |
| F9 | Minor (was Major) | branch | WalletInvoiceAccountingExportDepositTest.php:19 | every deposit test has one claim | fixed | 114275 | 8002b15f9 |
| F15 | Minor | branch | InsuranceInvoiceReviewApprovalIdTest.php:248 | fully returned lock test cannot fail | fixed | 114276 | 8002b15f9 |
| F16 | Minor | branch | InsuranceInvoiceReviewApprovalIdTest.php:295 | Arabic heading test reads the wrong sheet | fixed | 114277 | 8002b15f9 |
| F17 | Minor | branch | WalletInvoicesPage.js:97 | browser save test passes on an error popup | fixed | 114278 | 8002b15f9 |
| F23 | - | branch | InsuranceInvoiceFilter.php:64 | company filter change also reaches Settle, untested | won't fix (owner) | - | 9e06b2228 |
| F25 | - | main | wallet-invoice/list.blade.php:94 | Reset breaks the company picker's search box | won't fix (owner) | - | 9e06b2228 |
| F3 | - | branch | month-or-date-range-component.blade.php:42 | no month preselected | won't fix (owner) | - | 9e06b2228 |
| F18 | - | branch | CalculatePharmacyWalletDepositService.php:71 | unfiltered export likely times out | won't fix (owner) | - | 9e06b2228 |
| F19 | - | main | wallet-invoice/components/_filters.blade.php:30 | company page has no month filter | won't fix (owner) | - | 9e06b2228 |
| F1, F10 | - | branch | deposit service | capped partial return deposit; excess from RX copay | fixed | - | 9e06b2228 |
| F13, F14 | - | - | - | unprojected load; company page filter untested | dropped / superseded | - | 9e06b2228 |

## Finding details

### F6 · Major · One sentence in the feature doc is still false (the rest is fixed)
- **Where:** `docs/feature/landlord-wallet-invoices-accounting-export.md`, section "Out of scope"
- **On main:** branch only.
- **Flow:** a tester or the next developer reads the doc to learn what changed.
- **Example:** "Out of scope" still lists "Renaming `claim_form` anywhere outside the review screen's labels", while decision 9 now says the Wallet Invoices tab's filter and column were renamed too.
- **Why it happens:** decision 9 was updated for the rename and this line was not.
- **Why it matters:** the owner ruled that a wrong doc is worse than none.
- **Fix:** delete the line, or say "outside the review screen and the tab".
- **Fixed at 8002b15f9:** the "byte for byte" and "tests pass" claims, the company filter reaching the old export, and the capped-return change in the doc and PR description.

### F4 · Minor · A cancelled return would be read as a new sale
- **Where:** `app/Services/Landlord/CrudServices/InsuranceInvoiceService.php:85`
- **On main:** same.
- **Flow:** a cashier cancels a return that was made by mistake, then accounting exports.
- **Example:** sale 300, return 100, return cancelled. Cancelling writes a +100 row. The export would treat that row as another sale line instead of undoing the return.
- **Why it happens:** the export tells sales from returns by the sign of the amount.
- **How often:** not possible today. Cancelling an insurance return is blocked (`InvoiceReturnService.php:341`), and the local pharmacy groups hold no such rows.
- **Why it matters:** it becomes a wrong file the day the block is removed.
- **Fix:** handle it together with unblocking cancellation. The author's replies on threads 114073 and 114271 agree.
- **Added at 8002b15f9 (read from code, not run):** a row now adds up the deposits of every distinct wallet invoice among its lines. A reversal line carries its own wallet invoice id, and if that invoice is also linked to the claim as a return, its amount would be counted once inside the claim's deposit and again on its own. Check this when unblocking cancellation.

## Outside this PR: main may already have short-changed pharmacy wallets

Live on main: cancelling a New POS insurance order under a sub-total limit, with two or more lines, takes back more than the claim (on a claim of 450 it takes back 720, because each return is priced as if all the others came first). Deploying this branch stops new cases and repairs nothing. Not checked on production. Locally, 16 claims had returns larger than the claim, but the 3 I could trace to a local pharmacy group were not capped, and the other 13 belong to groups not imported. To list candidates on the landlord database (read-only):

```sql
SELECT c.tenant_id, c.invoice_number, c.amount AS claim, SUM(r.amount) AS returned, c.created_at
FROM wallet_invoices c
JOIN wallet_invoices r ON r.parent_wallet_invoice_id = c.id
GROUP BY c.id, c.tenant_id, c.invoice_number, c.amount, c.created_at
HAVING SUM(r.amount) + c.amount < -1;
```

## Notes from the 8002b15f9 check (no finding)
- The accounting file's sheet one now writes every zero as 0, in all columns, where the company page's file leaves it empty. Documented in the doc and PR description.
- The browser test's save step has never run: it skipped on dev for lack of a finally approved claim with an approval ID.
- F8's test pins all old headings and 8 money cells of one claim; the old-against-new row comparison was removed.

## Appendix (no consequence)
Hard-coded English (InsuranceInvoiceReview.php:1476, "Update" button) · untyped closure (calculator :140) · made-up ULIDs in BuildsInsuranceStatementClaims.php · deposit test sits under tests/Tenant for a landlord route (TS11).

## Owner spec (2026-12-07, no story text)
Two exports (company page old and unchanged; all-companies new with the pharmacy wallet amount) · filtering by month of statements · claim form editable after final approval · rename claim form/id to approval_id. The "both pages default to a month" point was withdrawn by the rulings below.

## Owner rulings (2026-12-08)
- F19 won't fix: the company page doesn't need a month filter, it already has a statements filter.
- F3 won't fix: the all-companies tab may open with no filters applied.
- F18 won't fix: an export with no month timing out is not in scope.
- F2 valid. F7 valid.
- F8 and F9 valid but Minor.
- F6 valid: the author updates the doc or removes it; a wrong doc is worse than none.
- F20: no code change; ask for the docs only. Leave the POS cancel case out of the PR comments, since it is already broken on main.
- F23 won't fix: Settle isn't used.
- F25 won't fix: already on main.
- Post F2, F4, F5, F6, F7, F11, F12, F20, F21, F22, F24 and the five test findings (F8, F9, F15, F16, F17).

You are reviewing part of a pull request: pharmacy wallets, payout and returns. Your job is to find what would really go wrong for the
people who use this code, prove it from the code, and write it up so the owner can judge it without opening the code.

You may read anything in the worktree (the current directory) and run read-only git commands. You may not change any
file. The change you review is `git diff 7663c9618fd3110dcadb9e2689c110d528292087...dc6f4df0401e1d358fe2acd52324606f3ff18253`; read one file's change with
`git diff 7663c9618fd3110dcadb9e2689c110d528292087...dc6f4df0401e1d358fe2acd52324606f3ff18253 -- <path>`, and the base version of a line with `git blame` or `git show 7663c9618fd3110dcadb9e2689c110d528292087:<path>`.

## How to write (every sentence you write is read by the owner)

The owner usually has not read the code. Every line you write must make sense without looking anything up.

- Talk like a normal person. Plain words, full sentences. No filler ("delve", "crucial", "robust", "not just X but Y").
- Never use a bare reference. No chunk numbers, no internal stage or step names, no bare comment-thread ids, no
  labels the reader cannot look up. Rule codes from the repo's rules folder (like `TX3`) are fine: they can be looked up.
- Explain any name you make up, the first time you use it, in one plain sentence.
- Give full context for code: which class and method, what that class and method are responsible for, what the
  specific part does, and why it is wrong. Quote the line when that helps.
- Use the repo's own domain words (from its glossary, CONTEXT.md and code), never a generic synonym.
- When money is involved, give a worked example with real numbers.

## How to review

Use your own judgement, following the steps below.

- Answer, in this order: does it work (are the routes, permissions, views and calls it adds wired up and reachable)?
  Is it what was asked for (the spec below)? Does it fit how the codebase already does the same thing? Is it in the
  right place?
- A finding names who gets hurt and how, has a `file:line`, and comes with the concrete input or order of events that
  triggers it. Trace before you claim.
- Do not run a mechanical style sweep: a separate step did that. Rule on its candidates below instead.
- Where something touches money, permissions, landlord-tenant sync, migrations, concurrency or shared code with many
  callers and you could not trace it to the end, put it in `flags`: a stronger model checks every flag.

## The pull request and what it was asked to do

PR 17174: feat(insurance) [17703] |  final reject an item after final approval (STG) (pivot/stg/17703-final-reject-item-after-final-approval into staging, by Ahmed Bakr)

PR description:
A reviewer can now final-reject one line of a claim that already passed final approval, from the claim review screen.

What it does
- Moves the line's share out of pending (or out of the paid balance once the payout ran) into rejected, on both wallets and both claims, and recalculates the statement totals.
- Stores what was booked (landlord `wallet_invoices.rejected_items_amount`, tenant `invoice_items.final_rejected_*_share`) so a later return of the line takes back exactly that share.
- Payout activation locks the claim and recomputes the amount under the lock, and stops for a claim whose every line is rejected.
- The Marketplace wallet sync is queued after commit and skips a payout that already went out, so a rollback or a second fire sends nothing.

Migrations: one landlord, one tenant, both additive.

Design: `docs/feature/insurance-final-reject-item.md`
Tests: `tests/Tenant/InsurancePayout/InsuranceFinalRejectItemTest.php`, `InsuranceFinalRejectItemRaceConditionsTest.php`

Follow-up (not in this PR): refuse item final reject once the claim's statement is partially collected or collected.

Work item 17703 (User Story): Medical Insurance | Apply final Reject on item after Final Approval
Description:
As an authorized user,
I want to perform a final rejection on individual items within an already approved insurance invoice,
so that rejected items are excluded from the invoice's financial calculations and the updated amounts are reflected correctly in Landlord and the Pharmacy Credit Wallet.
Acceptance criteria:
Problem Statement
Currently, once an insurance invoice is approved, users cannot reject individual items within it. There is a need to allow authorized users to perform a final rejection on specific items even after invoice approval, with the invoice being recalculated accordingly. The financial impact must be reflected correctly in both Landlord and the Pharmacy Credit Wallet, regardless of whether the pharmacy has already received the payment or the invoice is still approved but awaiting payout according to its Payout Plan.

Acceptance Criteria
1. Final Item Rejection
- Allow authorized users to select and perform a Final Reject on individual items within an already approved insurance invoice.

- Allow rejection of one or multiple items without rejecting the entire invoice.

- Require the user to provide a rejection reason to be displayed in the tenant.

- Keep the rejection final and prevent the rejected items from being included in subsequent approved invoice calculations.

- Prevent double subtraction if the admin finally rejects an item and then finally rejects the invoice.

2. Invoice Recalculation
- Automatically recalculate the invoice after an item is finally rejected.

- Update the invoice totals and all related financial calculations based on the remaining approved items of insurance share in landlord and tenant wallet (invoice amount).

- Ensure rejected item amounts are excluded from the invoice's eligible amount.

3. Landlord and Pharmacy Credit Wallet Synchronization
- Reflect the updated invoice amounts and rejection details in Landlord.

- Update the Pharmacy Credit Wallet according to the invoice's recalculated financial entitlement.

- Apply the required financial adjustments in both scenarios:
- Already Paid Out: If the pharmacy has already received the payment, record the necessary adjustment against the amount previously credited.

- Approved but Not Yet Paid Out: If the invoice is still awaiting payout according to its Payout Plan, adjust the pending amount before the payout takes place.

- Ensure the same rejected amount is not deducted or adjusted more than once.

4. Permissions
- Introduce a dedicated permission for performing Final Reject on items within approved invoices.

- Restrict this action to users with the dedicated permission, independently of existing invoice rejection permissions.

5. Audit Trail and Localization
- Record the rejected items, rejection reason, user, date, and resulting financial adjustments.

- Display the updated item and invoice statuses consistently across Landlord and the Pharmacy Credit Wallet.

- Support Arabic and English localization for the action, statuses, confirmation messages, and rejection reasons.

6. Validation and Regression
- Test both paid-out and approved-but-not-paid-out invoice scenarios.

- Verify invoice recalculation, wallet balances, pending payouts, and Landlord financial records.

- Ensure historical transactions remain traceable and no duplicate financial adjustments occur.

The owner's spec and what to look at:
So this was already reviewed before so check the current open comments and make sure they're all resolved, and then review the new changes to make sure they didn't cause any new issues. Also update our feature/branch summary with the new changes

## The change map (drafted by a smaller model; correct it where it is wrong or shallow)

# What changed: feat(insurance) [17703] |  final reject an item after final approval (STG)

> **Read this first.** The map of PR 17174 (pivot/stg/17703-final-reject-item-after-final-approval into staging): 60 files, 4419 lines added and 158 removed, up to commit `dc6f4df040`.
> Drafted by claude-haiku-5-5 from the diff. Entries marked *corrected* were fixed by a reviewer or the deep check after reading the code.

## What this PR does

This PR lets a landlord reviewer final-reject one line of a claim that already reached Final Approval. The line's money moves out of pending or balance and into rejected on the pharmacy side and the landlord side, and a later return of that line takes back the same amount. I drafted this from the diff only: I did not see the open review comments, so I have not checked which are resolved, and the largest hunks (UpdateInsuranceInvoiceService and the two new test files) were cut in the diff I was given.

## Top things to look at

- `FinalRejectInsuranceItemService.php`: When the last approved line is rejected, the landlord insurance company balance is not decremented, which differs from the checklist's whole-claim reject.
- `InsurancePayoutActivated.php`: Listeners now pass the settled amount and the paid-out flag through this mutable event.
- `Invoice.php`: areInsuredItemsFullyReturned() now requires an argument.
- `CartService.php`: This POS cart change has nothing to do with insurance final rejects.
- `php-layers.md`: This general rules edit sits on the feature branch, while CLAUDE.md says general doc changes go in their own PR off main.

## Files, by layer

### Controllers

#### `RxCreditInsuranceInvoicesController.php` · changed · +1 / -1 lines
`app/Http/Controllers/Tenants/`

The pharmacy's claim history now includes the new item final reject rows by default.

- `insuranceApprovalActionsHistory()`: Lists the history actions shown for a claim. The default list now adds FINAL_REJECT_ITEM.

**Why:** The pharmacy needs to see which line was rejected and why.

### Resources

#### `WalletInvoiceDetailsResource.php` · changed · +1 / -0 lines
`app/Http/Resources/Landlord/Api/V1/`

Each item in the landlord wallet invoice API now has a final_rejected field.

- `toArray()`: Copies the final_rejected value from the item details into the API response.

**Why:** API clients need to tell a final-rejected line apart from a plain rejection.

### Livewire

#### `InsuranceInvoiceReview.php` · changed · +50 / -1 lines
`app/Livewire/Landlord/`

Adds the Livewire action that final-rejects one line from the review page, with a required reason. It also loads which lines sit on statements that already took money, so the button is hidden for them.

- `mount()`: Loads the list of lines whose statements already took money, when the claim is at Final Approval.
- `prepareInvoiceItems()`: Passes the final_rejected flag into each line shown on the page.
- `finalRejectItem()`: Checks the permission and the claim's status, requires a reason up to 1000 characters, then calls FinalRejectInsuranceItemService. A lost race returns 403. Any other failure shows an error and rolls back.

**Why:** This is the only screen where the reviewer can start an item final reject.

**Watch out:**

- finalRejectItem() reads the claim's status again from the database and does not use the usual action guard, because that guard refuses Final Approval. The status check in this method is the only guard at that stage.

### Views

#### `insurance-invoice-review.blade.php` · changed · +40 / -1 lines
`resources/views/livewire/Landlord/`

Adds a Final Reject button per eligible line, a badge for final-rejected lines, and the confirm dialog that asks for a reason.

**Why:** The reviewer needs a control on each line.

**Watch out:**

- The view hides the button, but the real guard is the permission and status check inside finalRejectItem(). The view check alone is not enough.

#### `index.blade.php` · changed · +8 / -2 lines
`resources/views/rx-credit-insurance-invoices/`

Free-text notes and item names on the pharmacy's history page are now escaped before display. The new action code is shown in red.

- `escapeHtml()`: Escapes the characters that would let note text act as HTML.
- `getActionBadge()`: Gives action 27 the danger badge colour.

**Why:** Reviewers type the reason, and the pharmacy sees it, so it must be shown as plain text.

### Services

#### `FinalRejectInsuranceItemService.php` · new · 292 lines
`app/Services/Landlord/BusinessServices/InsuranceInvoices/`

New service that runs one line's final reject. If the line is the last approved one, the whole claim is final-rejected. Otherwise the line's share moves into the rejected figures on both sides.

- `canFinalReject()`: Read-only check that the line is pending, not returned, and not on a statement that took money.
- `itemIdsOnStatementsThatTookMoney()`: Lists the lines that the review page must not offer a button for.
- `handle()`: Opens the pharmacy and landlord transactions and runs the reject. After commit it queues statement total recalculations and, for a paid-out claim, the Marketplace event.
- `finalRejectUnderClaimLock()`: Locks the pharmacy's copy of the claim, checks the status, then either final-rejects the whole claim (last line) or updates the sale with the line flagged.
- `lastItemPharmacyShare()`: Works out what the whole-claim reject books into rejected for the last line, scaled to the line's full quantity.
- `statementTookMoney()`: Checks the claim's statement and the statements of the line's return rows for money already taken.

**Why:** The reviewer's one-line reject has to move the money once, on the same lock order as the other money actions.

**Watch out:**

- When the last approved line is rejected, the whole-claim path runs with fromItemFinalReject set, so the landlord insurance company balance is not decremented. The checklist's own whole-claim reject does decrement it. The doc calls that column legacy, so this difference needs an explicit decision before merge.

#### `InsuranceWalletInvoicesActionsService.php` · changed · +15 / -12 lines
`app/Services/Landlord/BusinessServices/InsuranceInvoices/`

The approve and reject path gets a flag that says the reject came from an item final reject. The flag is passed down to the pharmacy sync.

- `finalReject()`: Final-rejects a claim, with an optional flag for an item final reject.
- `approveAndSync()`: Runs the status change under the pharmacy and landlord transactions.
- `approveAndSyncUnderClaimLock()`: Does the locked landlord status change and passes the flag to the pharmacy sync.
- `syncToTenant()`: Writes the status to the pharmacy's copy of the claim and its return rows.
- `settleReturnsOnTenant()`: Moves the pharmacy's return rows to the same status as the claim.

**Why:** The flag decides whether the landlord insurance company balance moves, so it must reach the listener unchanged.

**Watch out:**

- The flag travels through five methods. If one pass-through is missed, the balance move changes silently, with no error.

#### `UpdateInsuranceInvoiceService.php` · changed · +218 / -50 lines
`app/Services/Landlord/BusinessServices/`

The claim update service gets a path for an item final reject. On that path it moves only the line's share, not the whole claim's difference, and it stores the landlord share as the claim's rejected_items_amount.

- `update()`: Runs the claim update in both transactions. It now returns the moved shares when the call is an item final reject.
- `updateUnderClaimLock()`: Locks the pharmacy's claim first, reads the line's state before the edit, applies the edit, then works out the pharmacy and landlord shares.
- `loadTenantClaim()`: Loads the pharmacy's claim with its sale, lines, returns and wallets.
- `bookedBeforeItemFinalReject()`: Reads the amounts before the edit so the shares can be worked out afterwards.

**Why:** The reject must move exactly the line's share from the claim and from the wallets, and nothing else.

**Watch out:**

- The diff for this file was cut, so I could not read the share arithmetic in full. It deserves a line-by-line read before merge.

#### `GetWalletInvoiceReviewDetailsService.php` · changed · +4 / -1 lines
`app/Services/Landlord/BusinessServices/WalletInvoiceReview/`

Each item in the review details now reports whether it was final-rejected.

- `itemDetails()`: Adds final_rejected, which is true when the line's status is FINAL_REJECTED.

**Why:** The review page and the API must show the same status.

#### `InsuranceInvoiceService.php` · changed · +12 / -0 lines
`app/Services/Landlord/CrudServices/`

Adds a lookup that says whether the claim still has a sale line for a given item.

- `hasSaleLineForItem()`: True when the claim holds a sale line, not a return line, for that item.

**Why:** A return of a final-rejected line needs to know whether its share is still inside the claim's amount.

#### `InsuranceStatementService.php` · changed · +29 / -2 lines
`app/Services/Landlord/CrudServices/`

Statement totals now add the rejected_items_amount of every claim on the statement. Moving a claim between statements now queues the totals recalculation for both statements.

- `recalculateBalance()`: Sets rejected_balance to the rejected claims' amounts plus the sum of rejected_items_amount on the statement.
- `moveWalletInvoiceToAnotherStatement()`: Moves a claim's amount between statements, then queues totals for both statements after commit.
- `getUncollectedIds()`: Returns the statements that have not taken money yet.

**Why:** The statement totals must count the items final-rejected from a claim, which the claim's own amount no longer shows.

**Watch out:**

- moveWalletInvoiceToAnotherStatement() moves only the claim's amount. The totals figure is corrected later by the queued job, so the statement can be briefly off in between.

#### `WalletInvoiceService.php` · changed · +11 / -2 lines
`app/Services/Landlord/CrudServices/`

The fully-returned check now also loads each line's landlord status and the claim's own sale lines.

- `isFullyReturned()`: Decides whether a claim is fully returned by checking its sale's lines and its return rows.

**Why:** A line final-rejected on its own has left the claim, so it must not hold the claim open.

**Watch out:**

- The method calls app() to get InsuranceInvoiceService, which is a service locator call inside a service.

#### `InsuranceAmountCalculatorService.php` · changed · +108 / -4 lines
`app/Services/Tenant/BusinessServices/Insurance/`

The amount calculator gets the arithmetic for item final rejects, returns of final-rejected lines, and scaling a share to a line's full quantity.

- `calculateReturnRowsPending()`: Adds up the pending amount on a set of pharmacy return rows.
- `calculateReturnRowsLandlordAmounts()`: Works out the landlord amount of each return row, keyed by the pharmacy row.
- `calculateFinalRejectedItemPharmacyShare()`: Pharmacy share of an item reject: the drop in the claim's pending plus the drop in its return rows.
- `calculateFinalRejectedItemLandlordShare()`: Landlord share of an item reject: the drop in the claim's amount plus the line's return rows and the change in the other lines' return rows.
- `calculateReturnedQuantity()`: Units a return row gives back, negative for a cancellation reversal.
- `scaleShareToWholeLine()`: Stretches a share booked for the units still sold to the line's full quantity. Returns null when nothing is left to scale from.
- `calculateReturnedFinalRejectedPharmacyShare()`: Pharmacy amount a return takes back from a final-rejected line, using the stored share.
- `calculateReturnedFinalRejectedLandlordShare()`: Landlord amount a return takes back from a final-rejected line, using the stored share.

**Why:** Every money figure for the feature comes from this one class, so the same sum is not copied into several services.

**Watch out:**

- I could not find a caller for calculateFinalRejectedItemPharmacyShare() or calculateFinalRejectedItemLandlordShare() in the visible diff. Check whether UpdateInsuranceInvoiceService uses them, or whether they are dead code.

#### `InsuranceItemStatusService.php` · changed · +69 / -6 lines
`app/Services/Tenant/BusinessServices/Insurance/`

Adds the item final reject steps: claim the status, flag the line after the claim's reject, and check whether the line is the last approved one.

- `markItemFinalRejected()`: Claims the status change and flags the line in one call.
- `claimItemForFinalReject()`: Moves the line to FINAL_REJECTED first, so a second tab is refused.
- `flagItemFinalRejected()`: Sets rejected_from_insurance and stores the pharmacy share on the line, then recalculates the line counts.
- `isLastApprovedItem()`: True when every other line is rejected or returned.
- `recomputeItemComposition()`: Recounts the rejected and returned lines and may try a whole-claim reject.
- `isRejectedLine()`: True for a line rejected in review or final-rejected.
- `isReturnedLine()`: True for a fully returned line, now public for other services.

**Why:** The line's status must change before the money moves, and the flag must wait until the claim's reject has read the line.

**Watch out:**

- recomputeItemComposition() can still attempt a whole-claim reject that the claim refuses. The refusal is swallowed, so a real failure would not show in logs.

#### `SyncInsuranceWalletInvoiceToLandlordService.php` · changed · +109 / -17 lines
`app/Services/Tenant/BusinessServices/Insurance/`

The sync from pharmacy to landlord reads a return's amounts under the claim lock. It gives back a final-rejected line's share from the rejected figures on both sides.

- `handle()`: Runs the sync, then queues totals for the return's statement and for the claim's old statement if that one has not taken money.
- `readSync()`: Reads the parts that do not change under the lock: wallets, statement, eligibility.
- `readAmountsUnderClaimLock()`: Reads the return's line again under the lock, then works out the amounts.
- `rejectedReturnAmount()`: Pharmacy amount a return takes back from a rejected line. A final-rejected line uses its stored share.
- `syncUnderClaimLock()`: Runs the sync inside both transactions.
- `syncUnderLandlordLock()`: Copies the return to the landlord side and moves money for it.
- `reverseReturn()`: Takes the return's money out of the bucket where its claim sits, moves the claim's rejected figures back, and checks whether the claim is fully returned.
- `landlordWalletInvoiceDTO()`: Builds the landlord row. A return of a final-rejected line carries a negative amount when the claim still holds the share.
- `isFinalRejectedLine()`: True when the line has the FINAL_REJECTED status.
- `finalRejectedShareStaysInClaim()`: True when the claim still holds a sale line for the item, so its share is in the claim's amount.

**Why:** A return of a final-rejected line must take back exactly the share that was booked, once.

**Watch out:**

- reverseReturn() gives back the pharmacy's figure and the landlord's figure with separate formulas. If they drift, the two sides will stop matching on a statement.

#### `InsuranceWalletInvoiceService.php` · changed · +24 / -11 lines
`app/Services/Tenant/BusinessServices/WalletInvoice/`

Adds the final-reject branch to the line update. It also casts several rate and amount values to float, and it limits the re-pricing of other lines to those whose capped part moved.

- `updateInvoiceItemAndRecalculate()`: Updates one line. A final_rejected input takes the final-reject path instead of the in-review reject.
- `recalculateInvoiceItemsInsurance()`: Recalculates insurance figures for the sale's lines. With onlyLinesWhoseCapChanged, lines whose capped part did not move keep their sold values.
- `calculateCommission()`: Works out commission from the company's and the group's rates, now cast to float.

**Why:** A final reject must leave the other lines priced as they were sold, but the cap can still move on a sub-total limit.

**Watch out:**

- With onlyLinesWhoseCapChanged, lines whose cap did not move are skipped. Any figure on those lines that depends on something other than the cap is not recalculated. Check that no other field depends on sub-total.

#### `CartService.php` · changed · +7 / -1 lines
`app/Services/Tenant/CrudServices/`

The POS cart query now also loads each line's product consumer price.

- `firstOrCreateCart()`: Loads the cart with its lines, now including the product's consumer price for the fallback.

**Why:** The diff does not say. It looks like a separate POS fix that rode along.

**Watch out:**

- This change is about the POS cart, not about insurance final rejects. Confirm it belongs in this PR.

#### `InvoiceItemsService.php` · changed · +13 / -0 lines
`app/Services/Tenant/CrudServices/`

Adds a lookup for one line of an invoice, across pharmacies.

- `findOfInvoice()`: Returns one line of an invoice, or null when the id belongs to another invoice.

**Why:** The item reject must check the line belongs to that claim's sale.

#### `WalletInvoicesService.php` · changed · +5 / -4 lines
`app/Services/Tenant/CrudServices/`

The payout target load now also loads each line's returns and product. The pharmacy's finalReject passes the item flag to the event.

- `findManyPayoutActivationTargets()`: Loads the claims due for payout with their sale's lines, returns and products.
- `finalReject()`: Final-rejects the pharmacy's claim and fires the event with the item flag.

**Why:** The payout needs to know whether a claim's remaining lines are all rejected or returned.

**Watch out:**

- The nightly payout run now loads more related rows for every claim, so it gets heavier. Check the cost on a large pharmacy.

### Models

#### `InsuranceStatement.php` · changed · +8 / -0 lines
`app/Models/Landlord/`

Adds a check for whether a statement has already taken money.

- `hasTakenMoney()`: True when the statement is partially collected or collected.

**Why:** The item reject must not change a statement that has taken money.

#### `WalletInvoice.php` · changed · +1 / -0 lines
`app/Models/Landlord/`

Adds rejected_items_amount to the list of columns that can be mass-assigned.

**Why:** The new landlord column stores the part of a claim's amount that item rejects took out.

#### `Invoice.php` · changed · +8 / -2 lines
`app/Models/Tenant/`

AreInsuredItemsFullyReturned() now needs the list of lines that still have a sale line on the landlord claim, and it counts a final-rejected line only while that sale line exists.

- `areInsuredItemsFullyReturned()`: Decides whether every insured line came back in full. A final-rejected line counts only while its share is still in the claim.

**Why:** A claim with a copay ceiling should become FULLY_RETURNED once its remaining lines come back, even after an item was final-rejected.

**Watch out:**

- The method now requires an argument. The diff shows one caller, so search for any other call that passes no argument.

#### `InvoiceItem.php` · changed · +3 / -1 lines
`app/Models/Tenant/`

Adds two decimal fields for the pharmacy's and landlord's shares booked when a line was final-rejected.

**Why:** A later return of the line must take back exactly the share that was booked.

### Migrations

#### `2026_12_08_110000_add_final_rejected_shares_to_invoice_items_table.php` · new · 44 lines
`database/migrations/`

Adds two nullable decimal columns to the tenant invoice_items table, for the pharmacy and landlord shares of a final-rejected line.

**Why:** A later return needs the stored share.

**Watch out:**

- The down() method drops both columns. A rollback after items were final-rejected loses the stored shares, and returns would then fall back to the line's own value.

#### `2026_12_08_100000_add_rejected_items_amount_to_wallet_invoices_table.php` · new · 37 lines
`database/migrations/landlord/`

Adds rejected_items_amount, a decimal that defaults to 0, to the landlord wallet_invoices table.

**Why:** The claim's amount shrinks on an item reject, so the removed part is stored here for the statement totals.

**Watch out:**

- The down() method drops the column and every stored amount in it.

### Config

#### `landlordPermissionList.php` · changed · +1 / -0 lines
`config/`

Adds the new permission to the list the permission sync reads.

**Why:** Existing environments get the permission only through this sync.

**Watch out:**

- Check which roles the sync grants the new permission to. It must match the roles that have the whole-claim final reject.

### Tests

#### `WalletInvoiceReviewApiTest.php` · changed · +28 / -1 lines
`tests/Landlord/Http/Api/V1/`

Adds a test that the API tells a final-rejected line apart from a plain rejection. It also switches to the moved number-matching trait.

**Why:** The API must match the review page.

#### `InsuranceStatementControllerTest.php` · changed · +1 / -1 lines
`tests/Landlord/Http/`

Import changed to the moved AssertsMatchingNumbers trait.

**Why:** The trait moved to tests/Support.

#### `WalletInvoiceControllerTest.php` · changed · +1 / -1 lines
`tests/Landlord/Http/`

Import changed to the moved AssertsMatchingNumbers trait.

**Why:** The trait moved to tests/Support.

#### `InsuranceStatementTest.php` · changed · +1 / -1 lines
`tests/Landlord/Models/`

Import order changed for the moved AssertsMatchingNumbers trait.

**Why:** The trait moved to tests/Support.

#### `MedicalInsuranceCompanyServiceTest.php` · changed · +1 / -1 lines
`tests/Landlord/Services/`

Import changed to the moved AssertsMatchingNumbers trait.

**Why:** The trait moved to tests/Support.

#### `WalletInvoiceServiceZeroClaimFullyReturnedTest.php` · changed · +1 / -1 lines
`tests/Landlord/Services/`

Import changed to the moved AssertsMatchingNumbers trait.

**Why:** The trait moved to tests/Support.

#### `CompanyChargeSettingsFormTest.php` · changed · +1 / -1 lines
`tests/Landlord/StatementChargeBases/`

Import order changed for the moved AssertsMatchingNumbers trait.

**Why:** The trait moved to tests/Support.

#### `SettledStatementChargesTest.php` · changed · +1 / -1 lines
`tests/Landlord/StatementChargeBases/`

Import order changed for the moved AssertsMatchingNumbers trait.

**Why:** The trait moved to tests/Support.

#### `StatementChargeCalculationTest.php` · changed · +1 / -1 lines
`tests/Landlord/StatementChargeBases/`

Import order changed for the moved AssertsMatchingNumbers trait.

**Why:** The trait moved to tests/Support.

#### `StatementChargeScreensTest.php` · changed · +1 / -1 lines
`tests/Landlord/StatementChargeBases/`

Import order changed for the moved AssertsMatchingNumbers trait.

**Why:** The trait moved to tests/Support.

#### `AssertsMatchingNumbers.php` · renamed · +1 / -1 lines
`tests/Support/`

Shared number-matching trait moved from tests/Landlord/Traits to tests/Support, with the namespace changed to match.

**Why:** Tests in both the landlord and tenant suites need it.

#### `InsuranceFinalRejectItemRaceConditionsTest.php` · new · 657 lines
`tests/Tenant/InsurancePayout/`

New race-condition tests for the item final reject: two actions at once, and an action racing the payout.

**Why:** The money moves depend on locks, so the races need their own tests.

**Watch out:**

- Only the file header was in the diff. I did not read the test bodies, so I cannot say what they cover.

#### `InsuranceFinalRejectItemTest.php` · new · 2011 lines
`tests/Tenant/InsurancePayout/`

New tests for the item final reject: paid-out and not-yet-paid-out claims, returns of final-rejected lines, and the last-line case.

**Why:** The story asks for both payout paths to be tested.

**Watch out:**

- Only the file header was in the diff. I did not read the test bodies, so I cannot confirm the assertions match the design doc.

#### `ActivatePendingBalanceTest.php` · changed · +3 / -1 lines
`tests/Tenant/Listeners/Wallet/`

One existing test's fixture now links the pharmacy's claim to its sale invoice, and one assertion message was reworded.

**Why:** The new payout code loads the sale through that link.

**Watch out:**

- The fixture changed and the assertion text was reworded in the same test. Confirm the link is needed by the new lookup and that the test still checks the same amount.

#### `FinalRejectsInsuranceItems.php` · new · 197 lines
`tests/Tenant/Traits/`

New shared helper trait that opens a claim, approves it and final-rejects lines for the item final reject tests.

**Why:** Both new test files need the same setup.

#### `InsurancePayoutLifecycle.php` · changed · +7 / -5 lines
`tests/Tenant/Traits/`

Shared payout test helpers changed in two places.

- `sweepPayouts()`: Runs the payout sweep used by the payout tests.
- `openClaim()`: Opens a claim for the payout tests.

**Why:** The helpers were updated for the new payout behavior.

**Watch out:**

- Many payout tests use this trait. Only hunk headers were in the diff, so I did not read the changes.

#### `InsuranceItemStatusEnumTest.php` · changed · +38 / -2 lines
`tests/Unit/Enum/`

Tests for the new status: terminal set, only PENDING can reach it, and nothing leads out of it.

- `test_is_terminal_matches_only_returned_and_final_rejected()`: Checks that only RETURNED and FINAL_REJECTED are terminal.
- `test_final_rejected_is_reachable_only_from_pending()`: Checks that PENDING is the only way into FINAL_REJECTED.
- `test_nothing_leads_out_of_final_rejected()`: Checks that no status can be reached from FINAL_REJECTED.

**Why:** The state machine is the rule that keeps a final-rejected line final.

### Other

#### `WalletInvoiceReviewDetailsDTO.php` · changed · +1 / -1 lines
`app/DataTransferObjects/Landlord/WalletInvoiceReview/`

Only the docblock changed. The shape of one item in the review details now lists a final_rejected flag.

**Why:** The review screen needs to tell a line final-rejected after approval apart from one rejected during review.

#### `InsuranceItemStatusEnum.php` · changed · +7 / -2 lines
`app/Enum/`

Adds the FINAL_REJECTED status (value 4) for an invoice line. Its only way in is from PENDING, and no status can be reached from it.

- `legalPredecessorsOf()`: Lists the statuses a line may move from. FINAL_REJECTED is reachable only from PENDING.
- `isTerminal()`: Now returns true for FINAL_REJECTED as well as RETURNED.

**Why:** A final-rejected line must never be restored, edited or rejected again.

**Watch out:**

- isTerminal() now also returns true for FINAL_REJECTED, so any existing caller that asks an item whether it is terminal will see a different answer. Search for those callers.

#### `InsuranceStatementStatus.php` · changed · +10 / -0 lines
`app/Enum/`

Adds a helper that lists the statement statuses where the insurance company already paid some or all of the money.

- `moneyTakenValues()`: Returns the values for partially_collected and collected.

**Why:** A statement that has taken money must keep its figures, so the code needs one list of such statuses.

#### `LandlordInsuranceInvoiceActions.php` · changed · +5 / -0 lines
`app/Enum/`

Adds action code 27, FINAL_REJECT_ITEM, for the claim's history. It gets a label from the translation files.

- `label()`: Returns the translated name of the new history action.

**Why:** Each item final reject needs its own row in the claim's history, with the reviewer's reason.

#### `LandlordPermissionEnum.php` · changed · +1 / -0 lines
`app/Enum/`

Adds the permission final_reject_insurance_invoice_item, separate from the whole-claim final reject permission.

**Why:** The story asks for a dedicated permission for item final rejects.

#### `InsurancePayoutActivated.php` · changed · +21 / -3 lines
`app/Events/Landlord/WalletInvoice/`

The payout event now carries a settled amount and an already-paid-out flag. Both are set by the listener that moves the money, so later listeners can read the figure that was really moved.

- `settleAmount()`: Replaces the amount with the figure the payout listener actually moved under the claim lock.
- `markAlreadyPaidOut()`: Marks the event as a repeat for a claim whose money already moved.
- `isAlreadyPaidOut()`: Tells the Marketplace listener to skip the event.

**Why:** The payout amount can change between the job that works it out and the listener that moves it, so both listeners need one shared figure.

**Watch out:**

- Listeners pass data to each other by changing this event object. A later listener sees the change only if it runs after the listener that makes it.

#### `LandlordInsuranceWalletInvoiceFinalRejected.php` · changed · +29 / -1 lines
`app/Events/Landlord/WalletInvoice/`

The final-reject event gets a flag for item rejects and a settled amount and paid-out value written by the reject listener.

- `__construct()`: Takes a new third argument, fromItemFinalReject, which defaults to false.
- `settle()`: Stores the amount moved and whether the claim had been paid out.
- `isPaidOut()`: Returns the stored paid-out value, or null when nothing settled it.
- `getAmount()`: Returns the stored amount, or null when nothing settled it.

**Why:** The Marketplace needs to know what the wallets really moved, not what the claim said before the move.

**Watch out:**

- A null from isPaidOut() means nothing settled the event. The Marketplace listener then falls back to the claim's own payout flag, so null has a different meaning from false.

#### `InsuranceItemFinalRejectedFromBalance.php` · new · 50 lines
`app/Events/Tenants/WalletInvoice/`

New event. It is fired when one line of an already paid-out claim is final-rejected, so the Marketplace can take back that line's share.

- `broadcastOn()`: Returns a channel named channel-name, a placeholder string.
- `getAmount()`: Returns the share the pharmacy's balance gave up.

**Why:** Money the Marketplace was already given for a paid-out claim has to be taken back when a line leaves the claim.

**Watch out:**

- broadcastOn() returns the placeholder channel name channel-name. If this event is ever broadcast, it goes to a wrong channel. Check whether it broadcasts at all.

#### `ActivatePendingBalance.php` · changed · +44 / -4 lines
`app/Listeners/Tenants/Wallet/`

Moves a claim's money from pending to balance when its payout runs. It now locks the pharmacy's claim first and works out the amount under that lock.

- `handle()`: Skips a claim that was already paid out. For a claim whose every line is rejected or returned, it stamps the claim paid out without moving money. Otherwise it recomputes the amount under the lock, moves it from pending_balance to balance, and writes the figure back to the event.

**Why:** An item final reject can commit while the payout is waiting, and the payout must not move a stale figure.

**Watch out:**

- The pharmacy's claim is locked before the amount is worked out, so an item reject that committed during the wait is counted. The two database commits are not atomic, which the code's own comment already names as an open gap.

#### `RejectActivatedBalance.php` · changed · +14 / -4 lines
`app/Listeners/Tenants/Wallet/`

Takes money back out of pending or balance when a claim is final-rejected. For an item reject it reads the bucket from the pharmacy's claim and leaves the landlord insurance company's balance alone.

- `handle()`: Chooses pending_balance or balance from the claim's payout flag. For an item reject it settles the released amount on the event, and it skips the landlord insurance company balance decrement.

**Why:** The payout flag on the pharmacy's claim is stamped in the same transaction that moves the money, so it is the reliable signal for an item reject.

**Watch out:**

- For item rejects the bucket comes from the pharmacy's claim, while the existing rule uses the landlord's claim. The change is commented but is a real behavior change.

#### `SyncInsuranceWalletBalanceToMarketplace.php` · changed · +22 / -6 lines
`app/Listeners/Tenants/WalletInvoice/`

Now also handles the new item final reject event and runs only after the database commit, so a rolled-back action never reaches the Marketplace.

- `shouldQueue()`: Decides whether the Marketplace call is queued. It skips an already-paid-out payout and a final reject that settled as not paid out.
- `handle()`: Sends the reversal or the payout amount to the Marketplace. A final reject that moved nothing from the marketplace's point of view is skipped.

**Why:** The Marketplace must see the same money the wallets moved.

**Watch out:**

- shouldQueue() reads isAlreadyPaidOut(), which only becomes true if the payout listener ran first. The result depends on listener order in EventServiceProvider.

#### `WalletInvoicePolicy.php` · changed · +8 / -0 lines
`app/Policies/Landlord/`

Adds the policy check for the item final reject.

- `finalRejectItem()`: Allows the action only when the user can view the claim and holds the new item permission.

**Why:** The server must refuse the action to users who lack the permission, whatever the screen shows.

#### `EventServiceProvider.php` · changed · +6 / -0 lines
`app/Providers/`

Registers the new item final reject event to the Marketplace sync listener.

**Why:** The Marketplace should hear about the item's share when a paid-out claim loses that line.

**Watch out:**

- The Marketplace listener's position relative to the payout listener decides whether the already-paid-out flag works. Check the order of the InsurancePayoutActivated entries in this file.

#### `insurance-final-reject-item.md` · new · 107 lines
`docs/feature/`

The feature doc. It explains the design, the payout paths, the Marketplace event and the statement totals.

**Why:** Reviewers need the design to read the code.

**Watch out:**

- CLAUDE.md asks that only one feature doc in its shipped form be pushed. This doc has a decision table and an open question, which may count as working material.

#### `php-layers.md` · changed · +1 / -0 lines
`docs/rules/`

Adds rule L27: a CrudService returns models or collections, and money figures are worked out in the calculator.

**Why:** The feature put figure arithmetic in several places, and the rule was written from that.

**Watch out:**

- CLAUDE.md says general doc changes go in their own branch off main, not in a feature PR.

#### `app.php` · changed · +12 / -0 lines
`lang/ar/`

Adds the Arabic strings for the item final reject: button, badges, confirm dialog, reason prompt and messages.

**Why:** Arabic and English must both be shown.

#### `app.php` · changed · +12 / -0 lines
`lang/en/`

Adds the English strings for the item final reject: button, badges, confirm dialog, reason prompt and messages.

**Why:** Arabic and English must both be shown.

## Routes and screens affected

| Route or screen | Risk |
|---|---|
| Livewire action finalRejectItem (Landlord > Insurance invoice review, claim at Final Approval) | high |
| GET /api/v1/wallet-invoices/{id} (Landlord API > Wallet invoice details) | low |
| Route to RxCreditInsuranceInvoicesController::insuranceApprovalActionsHistory (routes/tenant.php line 167) (Pharmacy > Credit insurance invoices > claim history) | medium |
| Scheduled payout run: ActivatePayoutJob and the ActivatePendingBalance listener (Landlord scheduled job: insurance payouts) | high |
| Invoice return of an insurance sale, synced to the landlord (Pharmacy > Returns > insurance sale) | high |

### Livewire action finalRejectItem (Landlord > Insurance invoice review, claim at Final Approval)

**What changed:** The reviewer sees a Final Reject button on each eligible line while the claim is at Final Approval. Clicking it asks for a reason, then moves that line's money out of the claim.

**Risk: high.** It moves insurance money between pending or balance and rejected, on both wallets, and a wrong move cannot be undone from the screen.

**QC should test:**

1. Setup: a claim with two lines at Final Approval, paid out later under a delayed payout plan. Action: final reject line 2 with a reason. Expect: the claim stays Final Approved at the smaller amount, line 2 shows Final rejected, and the pharmacy's pending balance drops by line 2's share.
2. Setup: the same claim with a user who lacks the item permission. Action: call the action directly. Expect: 403 and no money moves.
3. Setup: a claim at Final Approval. Action: submit the confirm dialog with an empty reason. Expect: the server refuses it and nothing changes.
4. Setup: a claim whose only pending line is line 2. Action: final reject line 2. Expect: the whole claim becomes FINAL_REJECTED, the landlord insurance company balance is unchanged, and the history shows the item action and the claim's own reject with the same reason.

### GET /api/v1/wallet-invoices/{id} (Landlord API > Wallet invoice details)

**What changed:** Each item in the response has a final_rejected field, true only for a line final-rejected after approval.

**Risk: low.** It adds a field and changes no existing values.

**QC should test:**

1. Setup: a claim with one line final-rejected and one kept. Action: fetch the claim as a reviewer with list permission. Expect: final_rejected is true for the first line and false for the second.

### Route to RxCreditInsuranceInvoicesController::insuranceApprovalActionsHistory (routes/tenant.php line 167) (Pharmacy > Credit insurance invoices > claim history)

**What changed:** The claim history lists item final reject rows, and the notes are now shown as escaped text.

**Risk: medium.** The notes are free text typed by a reviewer and shown to the pharmacy, so escaping must work.

**QC should test:**

1. Setup: a claim with an item final reject whose reason is a string containing angle brackets and a script tag. Action: open the claim history as the pharmacy. Expect: the reason shows as typed text and no script runs.

### Scheduled payout run: ActivatePayoutJob and the ActivatePendingBalance listener (Landlord scheduled job: insurance payouts)

**What changed:** The payout recomputes the amount under the claim lock, so a line final-rejected while waiting is left out. A claim whose every line is rejected is stamped paid out without moving money.

**Risk: high.** A stale amount here would credit or debit the pharmacy's balance by the wrong figure.

**QC should test:**

1. Setup: a claim approved under a delayed payout plan with two lines, then line 2 final-rejected before the payout runs. Action: run the payout. Expect: the pharmacy's balance is credited with line 1's share only, and the Marketplace receives one deposit.
2. Setup: the same claim, with every line final-rejected or returned. Action: run the payout. Expect: no money moves and the claim is stamped paid out.

### Invoice return of an insurance sale, synced to the landlord (Pharmacy > Returns > insurance sale)

**What changed:** Returning a final-rejected line takes back only the share booked when the line was rejected, from both sides.

**Risk: high.** A return that takes back the wrong share changes the pharmacy's and the landlord's money.

**QC should test:**

1. Setup: a line final-rejected after a paid-out claim, with the shares stored. Action: return half of that line. Expect: half of the stored pharmacy share and half of the stored landlord share come back, and the Marketplace receives a withdrawal for the pharmacy part only.
2. Setup: the same line returned in full. Expect: the whole stored share is taken back once, with no double count when the sync runs twice.

The diff of 5 large file(s) was cut short for the draft: `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php`, `tests/Tenant/InsurancePayout/InsuranceFinalRejectItemRaceConditionsTest.php`, `tests/Tenant/InsurancePayout/InsuranceFinalRejectItemTest.php`, `tests/Tenant/Traits/FinalRejectsInsuranceItems.php`, `tests/Tenant/Traits/InsurancePayoutLifecycle.php`.


## Your files

- `app/Enum/InsuranceItemStatusEnum.php` (changed, +7 -2, kinds: money)
- `app/Events/Landlord/WalletInvoice/InsurancePayoutActivated.php` (changed, +21 -3, kinds: money, job)
- `app/Events/Landlord/WalletInvoice/LandlordInsuranceWalletInvoiceFinalRejected.php` (changed, +29 -1, kinds: money, job)
- `app/Events/Tenants/WalletInvoice/InsuranceItemFinalRejectedFromBalance.php` (new, +50 -0, kinds: money, job)
- `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php` (changed, +44 -4, kinds: money, job)
- `app/Listeners/Tenants/Wallet/RejectActivatedBalance.php` (changed, +14 -4, kinds: money, job)
- `app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php` (changed, +22 -6, kinds: money, job)
- `app/Models/Tenant/Invoice.php` (changed, +8 -2, kinds: money, model)
- `app/Models/Tenant/InvoiceItem.php` (changed, +3 -1, kinds: money, model)
- `app/Providers/EventServiceProvider.php` (changed, +6 -0, kinds: other)
- `app/Services/Tenant/BusinessServices/Insurance/InsuranceAmountCalculatorService.php` (changed, +108 -4, kinds: money, service)
- `app/Services/Tenant/BusinessServices/Insurance/InsuranceItemStatusService.php` (changed, +69 -6, kinds: money, service)
- `app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php` (changed, +109 -17, kinds: money, service)
- `app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php` (changed, +24 -11, kinds: money, service)
- `app/Services/Tenant/CrudServices/CartService.php` (changed, +7 -1, kinds: money, service)
- `app/Services/Tenant/CrudServices/InvoiceItemsService.php` (changed, +13 -0, kinds: money, service)
- `app/Services/Tenant/CrudServices/WalletInvoicesService.php` (changed, +5 -4, kinds: money, service)
- `database/migrations/2026_12_08_110000_add_final_rejected_shares_to_invoice_items_table.php` (new, +44 -0, kinds: migration)
- `tests/Tenant/InsurancePayout/InsuranceFinalRejectItemRaceConditionsTest.php` (new, +657 -0, kinds: test)
- `tests/Tenant/InsurancePayout/InsuranceFinalRejectItemTest.php` (new, +2011 -0, kinds: test)
- `tests/Tenant/Listeners/Wallet/ActivatePendingBalanceTest.php` (changed, +3 -1, kinds: test)
- `tests/Tenant/Traits/FinalRejectsInsuranceItems.php` (new, +197 -0, kinds: test)
- `tests/Tenant/Traits/InsurancePayoutLifecycle.php` (changed, +7 -5, kinds: test)
- `tests/Unit/Enum/InsuranceItemStatusEnumTest.php` (changed, +38 -2, kinds: test)

## Rule files for your files (read them before judging; cite their rule codes)

- `docs/rules/exemplars.md`
- `docs/rules/general.md`
- `docs/rules/jobs-queues.md`
- `docs/rules/models-queries.md`
- `docs/rules/php-layers.md`
- `docs/rules/schema-migrations.md`
- `docs/rules/tenancy-sync.md`
- `docs/rules/tests.md`
- `docs/rules/transactions-locking.md`

## Earlier findings on your files (from the review record, with their status)

None.

A finding the owner marked disputed or won't fix is settled: raise it again only if the code there has changed.

## Mechanical candidates on your files (a cheap model found them; the script checked the line exists)

- S4: `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:55` rule G32: closure has no explicit return type (line: `DB::connection('landlord')->transaction(function () use ($event, $walletInvoice, $landlordWalletInvoice, $tenantInsuranceCompanyWallet, &$amount, $paidOutAt) {`)
- S5: `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:56` rule G32: closure has no explicit return type (line: `DB::connection('tenant')->transaction(function () use ($event, $walletInvoice, $landlordWalletInvoice, $tenantInsuranceCompanyWallet, &$amount, $paidOutAt) {`)
- S6: `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:74` rule G32: closure parameter $item is not type-hinted (line: `if ((int) $freshClaim->insurance_approval_status === InsuranceWalletInvoiceStatusEnum::FINAL_REJECTED->value && $invoice instanceof Invoice && $invoice->items->every(fn ($item): bool => (bool) $item->`)
- S7: `app/Services/Tenant/CrudServices/CartService.php:143` rule G32: closure has no explicit return type (line: `'item.itemable' => function (MorphTo $morphTo) {`)
- S8: `app/Services/Tenant/CrudServices/CartService.php:145` rule G32: arrow function parameter $query is not type-hinted and has no return type (line: `Product::class => fn ($query) => $query->select(['id', 'consumer_price']),`)
- S9: `app/Services/Tenant/CrudServices/WalletInvoicesService.php:272` rule Q3: eager load uses bare relation names, not 'relation:fk_id,col' with project columns (line: `Invoice::class => ['items.itemReturns', 'items.item.itemable'],`)
- S10: `app/Events/Tenants/WalletInvoice/InsuranceItemFinalRejectedFromBalance.php:31` rule G32: method has no explicit return type (line: `public function broadcastOn()`)

For each candidate say whether it really breaks the rule (`confirmed`) or not (`rejected`). A confirmed candidate
with a real consequence for users also becomes a full finding.

## The finding format (a script checks every field; a finding missing one is sent back)

A finding is one JSON object with exactly these fields:

```json
{
  "title": "one line, plain words: what goes wrong",
  "severity": "Critical | Major | Minor",
  "severity_reason": "why this severity, in one or two sentences",
  "rule": "the repo's rule code (like TX3) when one applies, else null",
  "where": {
    "file": "path relative to the repo root",
    "line": 88,
    "line_end": 92,
    "class_method": "OrderService::create()",
    "responsibility": "what that class and that method are each responsible for",
    "entry": "the route or screen a user reaches it from (like `POST /api/orders` or the Orders > New order screen); say so plainly when only a job or command reaches it"
  },
  "whats_wrong": "what is wrong, with full context: what the method does, what this part does, why it is wrong",
  "why_it_matters": "who gets hurt and what happens to them; a worked example with real numbers when money is involved",
  "likelihood": "happens in normal use | needs unusual but possible steps in the UI | only through a hand-made request or browser dev tools | only in theory: no path found",
  "path_traced": true,
  "steps": ["numbered steps in the UI, or the exact request, that make it happen"],
  "origin": "introduced | made worse | already on main",
  "fix": {
    "text": "the recommendation in plain words",
    "code": "the code",
    "exact": true
  },
  "confidence": "traced and confirmed | read only"
}
```

- `likelihood`: copy one of the four phrases exactly. Trace the path before you claim one: many "might go wrong"
  findings fall apart once traced. `path_traced` says whether you actually followed it through the code.
- `origin`: introduced by this PR, made worse by this PR, or already on main. Check against the base with
  `git blame` or the diff. A script re-checks this from the diff, so be honest when you are not sure.
- `fix.exact`: true only when `fix.code` is a ready-to-apply replacement for the lines at `where`. Otherwise false, and
  `fix.code` is an example with clear placeholders such as `<pharmacy_id>`.
- `confidence`: "traced and confirmed" only when you read every step of the path; otherwise "read only".
- Severity is by what happens to users: Critical = data lost or corrupted, one customer sees or changes another's
  data, money or stock is wrong on a normal path, or the feature does not work at all. Major = works today but breaks
  on a path nobody walked yet, or is not what was asked for; any wrong change to money or data-integrity state is at
  least Major. Minor = real maintenance cost with no user-facing consequence. A thing with no consequence at all is
  not a finding. When the repo's review skill or a rule file gives a different scale or a severity floor, it wins.
- Never assert behaviour you have not verified. A clean change gets no findings; never manufacture one.

## The change of your files

### app/Enum/InsuranceItemStatusEnum.php (+7 -2)
```diff
diff --git a/app/Enum/InsuranceItemStatusEnum.php b/app/Enum/InsuranceItemStatusEnum.php
index e56b38195..a7087ce08 100644
--- a/app/Enum/InsuranceItemStatusEnum.php
+++ b/app/Enum/InsuranceItemStatusEnum.php
@@ -1,5 +1,7 @@
 <?php
 
+declare(strict_types=1);
+
 namespace App\Enum;
 
 /**
@@ -17,6 +19,7 @@ enum InsuranceItemStatusEnum: int
     case PENDING = 1;
     case REJECTED = 2;
     case RETURNED = 3;
+    case FINAL_REJECTED = 4;
 
     /**
      * Single source of truth for the item-level state machine, mirroring
@@ -26,9 +29,10 @@ enum InsuranceItemStatusEnum: int
      *   PENDING  -> REJECTED  (reject)
      *   REJECTED -> PENDING   (unreject)
      *   PENDING | REJECTED -> RETURNED (return, legal from either prior state)
+     *   PENDING  -> FINAL_REJECTED (final reject after the claim's final approval)
      *
      * RETURNED has no legal outgoing edge: nothing left to reject, and unreject would resurrect
-     * a claim on units the customer no longer has.
+     * a claim on units the customer no longer has. FINAL_REJECTED has none either: its money has already left the claim.
      *
      * @return array<int, self>
      */
@@ -38,12 +42,13 @@ public static function legalPredecessorsOf(self $target): array
             self::REJECTED => [self::PENDING],
             self::PENDING => [self::REJECTED],
             self::RETURNED => [self::PENDING, self::REJECTED],
+            self::FINAL_REJECTED => [self::PENDING],
             default => [],
         };
     }
 
     public function isTerminal(): bool
     {
-        return $this === self::RETURNED;
+        return $this === self::RETURNED || $this === self::FINAL_REJECTED;
     }
 }
```

### app/Events/Landlord/WalletInvoice/InsurancePayoutActivated.php (+21 -3)
```diff
diff --git a/app/Events/Landlord/WalletInvoice/InsurancePayoutActivated.php b/app/Events/Landlord/WalletInvoice/InsurancePayoutActivated.php
index 1daf90af7..a6bba3194 100644
--- a/app/Events/Landlord/WalletInvoice/InsurancePayoutActivated.php
+++ b/app/Events/Landlord/WalletInvoice/InsurancePayoutActivated.php
@@ -21,14 +21,17 @@ class InsurancePayoutActivated
 {
     use Dispatchable, InteractsWithSockets, SerializesModels;
 
+    // ActivatePendingBalance sets this when the claim was already paid out, so the Marketplace listener skips the event.
+    private bool $alreadyPaidOut = false;
+
     /**
-     * $amount is what this payout moves: the claim plus any returns still waiting on it. It is worked out once, by the job, so the wallets and the marketplace can never be told
-     * two different figures — after the move the same sum can no longer be recovered from the rows, because a return filed a moment later looks identical to one the payout carried.
+     * $amount is what this payout moves: the claim plus any returns still waiting on it. The job works it out and fires this event; the listener that moves the money works it out again
+     * under the claim's lock and settles it here, so the wallets and the marketplace are told one figure even when the claim changed in between.
      */
     public function __construct(
         private readonly WalletInvoice $walletInvoice,
         private readonly \App\Models\Landlord\WalletInvoice $landlordWalletInvoice,
-        private readonly float $amount,
+        private float $amount,
     ) {}
 
     /**
@@ -54,6 +57,21 @@ public function getLandlordWalletInvoice(): \App\Models\Landlord\WalletInvoice
         return $this->landlordWalletInvoice;
     }
 
+    public function settleAmount(float $amount): void
+    {
+        $this->amount = $amount;
+    }
+
+    public function markAlreadyPaidOut(): void
+    {
+        $this->alreadyPaidOut = true;
+    }
+
+    public function isAlreadyPaidOut(): bool
+    {
+        return $this->alreadyPaidOut;
+    }
+
     public function getAmount(): float
     {
         return $this->amount;
```

### app/Events/Landlord/WalletInvoice/LandlordInsuranceWalletInvoiceFinalRejected.php (+29 -1)
```diff
diff --git a/app/Events/Landlord/WalletInvoice/LandlordInsuranceWalletInvoiceFinalRejected.php b/app/Events/Landlord/WalletInvoice/LandlordInsuranceWalletInvoiceFinalRejected.php
index 7d28b45cc..5f2bff5d3 100755
--- a/app/Events/Landlord/WalletInvoice/LandlordInsuranceWalletInvoiceFinalRejected.php
+++ b/app/Events/Landlord/WalletInvoice/LandlordInsuranceWalletInvoiceFinalRejected.php
@@ -1,5 +1,7 @@
 <?php
 
+declare(strict_types=1);
+
 namespace App\Events\Landlord\WalletInvoice;
 
 use App\Models\Tenant\Pharmacy;
@@ -14,6 +16,11 @@ class LandlordInsuranceWalletInvoiceFinalRejected
 {
     use Dispatchable, InteractsWithSockets, SerializesModels;
 
+    // RejectActivatedBalance settles these for an item's final reject, before the item is flagged, so the queued Marketplace listener reports what the wallets really moved.
+    private ?float $amount = null;
+
+    private ?bool $paidOut = null;
+
     /**
      * Create a new event instance.
      *
@@ -22,7 +29,7 @@ class LandlordInsuranceWalletInvoiceFinalRejected
     public function __construct(
         private readonly WalletInvoice $walletInvoice,
         private readonly \App\Models\Landlord\WalletInvoice $landlordWalletInvoice,
-
+        private readonly bool $fromItemFinalReject = false,
     ) {}
 
     /**
@@ -49,4 +56,25 @@ public function getLandlordWalletInvoice(): \App\Models\Landlord\WalletInvoice
     {
         return $this->landlordWalletInvoice;
     }
+
+    public function isFromItemFinalReject(): bool
+    {
+        return $this->fromItemFinalReject;
+    }
+
+    public function settle(float $amount, bool $paidOut): void
+    {
+        $this->amount = $amount;
+        $this->paidOut = $paidOut;
+    }
+
+    public function getAmount(): ?float
+    {
+        return $this->amount;
+    }
+
+    public function isPaidOut(): ?bool
+    {
+        return $this->paidOut;
+    }
 }
```

### app/Events/Tenants/WalletInvoice/InsuranceItemFinalRejectedFromBalance.php (+50 -0)
```diff
diff --git a/app/Events/Tenants/WalletInvoice/InsuranceItemFinalRejectedFromBalance.php b/app/Events/Tenants/WalletInvoice/InsuranceItemFinalRejectedFromBalance.php
new file mode 100644
index 000000000..f8e494575
--- /dev/null
+++ b/app/Events/Tenants/WalletInvoice/InsuranceItemFinalRejectedFromBalance.php
@@ -0,0 +1,50 @@
+<?php
+
+declare(strict_types=1);
+
+namespace App\Events\Tenants\WalletInvoice;
+
+use App\Models\Tenant\Pharmacy;
+use App\Models\Tenant\WalletInvoice;
+use Illuminate\Broadcasting\Channel;
+use Illuminate\Broadcasting\InteractsWithSockets;
+use Illuminate\Broadcasting\PrivateChannel;
+use Illuminate\Foundation\Events\Dispatchable;
+use Illuminate\Queue\SerializesModels;
+
+/**
+ * One item of a paid-out claim was final-rejected, so its share left the paid balance. Fired from where that money moves, and only when the claim had already been paid out, so the
+ * Marketplace is told to take back what it was given.
+ */
+class InsuranceItemFinalRejectedFromBalance
+{
+    use Dispatchable, InteractsWithSockets, SerializesModels;
+
+    public function __construct(
+        private readonly WalletInvoice $walletInvoice,
+        private readonly float $amount,
+    ) {}
+
+    /**
+     * @return Channel|array
+     */
+    public function broadcastOn()
+    {
+        return new PrivateChannel('channel-name');
+    }
+
+    public function getSyncedModel(): WalletInvoice
+    {
+        return $this->walletInvoice;
+    }
+
+    public function getCurrentPharmacy(): Pharmacy
+    {
+        return $this->walletInvoice->pharmacy ?? $this->walletInvoice->wallet->pharmacy;
+    }
+
+    public function getAmount(): float
+    {
+        return $this->amount;
+    }
+}
```

### app/Listeners/Tenants/Wallet/ActivatePendingBalance.php (+44 -4)
```diff
diff --git a/app/Listeners/Tenants/Wallet/ActivatePendingBalance.php b/app/Listeners/Tenants/Wallet/ActivatePendingBalance.php
index 08f30e0af..f0bdd0bbd 100644
--- a/app/Listeners/Tenants/Wallet/ActivatePendingBalance.php
+++ b/app/Listeners/Tenants/Wallet/ActivatePendingBalance.php
@@ -1,11 +1,16 @@
 <?php
 
+declare(strict_types=1);
+
 namespace App\Listeners\Tenants\Wallet;
 
+use App\Enum\InsuranceWalletInvoiceStatusEnum;
 use App\Events\Landlord\WalletInvoice\InsurancePayoutActivated;
 use App\Listeners\Tenants\Wallet\Concerns\AdjustsPendingInsuranceBalance;
+use App\Models\Tenant\Invoice;
 use App\Services\Landlord\CrudServices\WalletInvoiceService as LandlordWalletInvoiceService;
 use App\Services\Tenant\BusinessServices\Insurance\InsuranceAmountCalculatorService;
+use App\Services\Tenant\BusinessServices\Insurance\InsuranceItemStatusService;
 use App\Services\Tenant\CrudServices\WalletInvoicesService;
 use App\Services\Tenant\CrudServices\WalletService;
 use Illuminate\Support\Facades\DB;
@@ -19,6 +24,7 @@ public function __construct(
         private readonly InsuranceAmountCalculatorService $insuranceAmountCalculatorService,
         private readonly WalletInvoicesService $walletInvoicesService,
         private readonly LandlordWalletInvoiceService $landlordWalletInvoiceService,
+        private readonly InsuranceItemStatusService $insuranceItemStatusService,
     ) {
         //
     }
@@ -34,19 +40,48 @@ public function handle(InsurancePayoutActivated $event): void
         // previous attempt where the landlord CAS was rolled back but the tenant balance increment
         // committed), skip to prevent double-crediting the wallet.
         if (! is_null($walletInvoice->payout_activated_at)) {
+            $event->markAlreadyPaidOut();
+
             return;
         }
 
         $tenantInsuranceCompanyWallet = $walletInvoice->wallet;
         $landlordWalletInvoice = $event->getLandlordWalletInvoice();
-        $amount = $event->getAmount();
-        $paidOutReturns = $this->insuranceAmountCalculatorService->returnsWaitingOnPayout($landlordWalletInvoice);
         $paidOutAt = now();
+        $amount = null;
 
         // Both databases are wrapped together so a failure in either one rolls back the whole payout. The tenant side commits first, so the one case left open — a crash in the instant between the
         // two commits — leaves the pharmacy paid with the landlord's copy of its returns unstamped, rather than the reverse. Closing that last gap needs a lock spanning both databases.
-        DB::connection('landlord')->transaction(function () use ($walletInvoice, $tenantInsuranceCompanyWallet, $amount, $paidOutReturns, $paidOutAt) {
-            DB::connection('tenant')->transaction(function () use ($walletInvoice, $tenantInsuranceCompanyWallet, $amount, $paidOutReturns, $paidOutAt) {
+        DB::connection('landlord')->transaction(function () use ($event, $walletInvoice, $landlordWalletInvoice, $tenantInsuranceCompanyWallet, &$amount, $paidOutAt) {
+            DB::connection('tenant')->transaction(function () use ($event, $walletInvoice, $landlordWalletInvoice, $tenantInsuranceCompanyWallet, &$amount, $paidOutAt) {
+                // The claim is locked first, the same order as every other money action on it, so an item final reject that committed while this waited is counted in the amount below.
+                $this->walletInvoicesService->find($walletInvoice->id, ['id'], should_lock_for_update: true, withoutScopes: true);
+
+                $freshClaim = $this->walletInvoicesService->findManyPayoutActivationTargets([$walletInvoice->id])->get($walletInvoice->id);
+
+                if (! $freshClaim || ! is_null($freshClaim->payout_activated_at)) {
+                    $event->markAlreadyPaidOut();
+
+                    return;
+                }
+
+                $paidOutReturns = $this->insuranceAmountCalculatorService->returnsWaitingOnPayout($landlordWalletInvoice);
+
+                // The last item's final reject already took this claim's money out of pending; stamp it paid out without moving money, so nothing is taken twice. A line returned in full
+                // counts as gone, the same as for the last-item rule, because a return never flags its line rejected.
+                $invoice = $freshClaim->invoiceable;
+
+                if ((int) $freshClaim->insurance_approval_status === InsuranceWalletInvoiceStatusEnum::FINAL_REJECTED->value && $invoice instanceof Invoice && $invoice->items->every(fn ($item): bool => (bool) $item->rejected_from_insurance || $this->insuranceItemStatusService->isReturnedLine($item))) {
+                    $walletInvoice->update(['payout_activated_at' => $paidOutAt]);
+                    $this->walletInvoicesService->markPaidOut($paidOutReturns->pluck('tenant_wallet_invoice_id')->filter()->all(), $paidOutAt);
+                    $this->landlordWalletInvoiceService->markPaidOut($paidOutReturns->pluck('id')->all(), $paidOutAt);
+                    $event->markAlreadyPaidOut();
+
+                    return;
+                }
+
+                $amount = $this->insuranceAmountCalculatorService->calculatePayoutBalanceAmount($freshClaim, $landlordWalletInvoice);
+
                 // Mark tenant wallet invoice as activated so the UI can show "collected at".
                 $walletInvoice->update(['payout_activated_at' => $paidOutAt]);
 
@@ -66,5 +101,10 @@ public function handle(InsurancePayoutActivated $event): void
                 $pharmacyWallet->decrement('pending_balance', $amount);
             });
         });
+
+        // The Marketplace listener runs after this one and is queued from this same event, so it reports the amount settled here.
+        if ($amount !== null) {
+            $event->settleAmount($amount);
+        }
     }
 }
```

### app/Listeners/Tenants/Wallet/RejectActivatedBalance.php (+14 -4)
```diff
diff --git a/app/Listeners/Tenants/Wallet/RejectActivatedBalance.php b/app/Listeners/Tenants/Wallet/RejectActivatedBalance.php
index 39da4b536..d4144e972 100644
--- a/app/Listeners/Tenants/Wallet/RejectActivatedBalance.php
+++ b/app/Listeners/Tenants/Wallet/RejectActivatedBalance.php
@@ -1,5 +1,7 @@
 <?php
 
+declare(strict_types=1);
+
 namespace App\Listeners\Tenants\Wallet;
 
 use App\Events\Landlord\WalletInvoice\LandlordInsuranceWalletInvoiceFinalRejected;
@@ -46,14 +48,22 @@ public function handle(LandlordInsuranceWalletInvoiceRejected|LandlordInsuranceW
 
         $landlordInsuranceCompanyWallet = $landlordWalletInvoice->wallet;
 
+        $fromItemFinalReject = $event instanceof LandlordInsuranceWalletInvoiceFinalRejected && $event->isFromItemFinalReject();
+
         // FINAL_APPROVAL no longer guarantees the money reached `balance` — a delayed Payout Plan
         // leaves it in `pending_balance` until activation. Decrement whichever bucket holds it.
-        $payoutActivated = $landlordWalletInvoice->hasPayoutActivated();
+        // An item's final reject follows the pharmacy's claim, whose payout date is stamped with the money move and locked here; the landlord's batch can be stamped a moment earlier.
+        $payoutActivated = $fromItemFinalReject ? $walletInvoice->hasPayoutActivated() : $landlordWalletInvoice->hasPayoutActivated();
         $sourceBucket = $payoutActivated ? 'balance' : 'pending_balance';
 
-        // The landlord wallet has no pending_balance bucket, so an unactivated claim has nothing here to reverse.
-        if ($payoutActivated) {
-            $landlordInsuranceCompanyWallet->decrement('balance', $landlordWalletInvoice->amount);
+        // The item is flagged only after this runs, so what the claim holds is worked out now and the queued Marketplace listener reports it instead of recomputing it later.
+        if ($fromItemFinalReject) {
+            $event->settle($payoutActivated ? $this->insuranceAmountCalculatorService->calculateReleasedBalanceAmount($walletInvoice, $landlordWalletInvoice) : 0.0, $payoutActivated);
+        }
+
+        // The landlord wallet has no pending_balance bucket, so an unactivated claim has nothing here to reverse. The last item's final reject leaves that wallet alone.
+        if ($payoutActivated && ! $fromItemFinalReject) {
+            $landlordInsuranceCompanyWallet->decrement('balance', (float) $landlordWalletInvoice->amount);
         }
 
         DB::connection('tenant')->transaction(function () use ($walletInvoice, $tenantInsuranceCompanyWallet, $amount, $sourceBucket) {
```

### app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php (+22 -6)
```diff
diff --git a/app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php b/app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php
index 3d239b40e..8cdf13c70 100644
--- a/app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php
+++ b/app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php
@@ -1,5 +1,7 @@
 <?php
 
+declare(strict_types=1);
+
 namespace App\Listeners\Tenants\WalletInvoice;
 
 use App\DataTransferObjects\Tenants\SyncStatus\SyncResult;
@@ -9,6 +11,7 @@
 use App\Enum\WalletInvoicesExternalTypesEnum;
 use App\Events\Landlord\WalletInvoice\InsurancePayoutActivated;
 use App\Events\Landlord\WalletInvoice\LandlordInsuranceWalletInvoiceFinalRejected;
+use App\Events\Tenants\WalletInvoice\InsuranceItemFinalRejectedFromBalance;
 use App\Events\Tenants\WalletInvoice\InsuranceReturnDeductedFromBalance;
 use App\Events\Tenants\WalletInvoice\WalletInvoiceCreated;
 use App\Exceptions\BadRequestException;
@@ -31,6 +34,9 @@ class SyncInsuranceWalletBalanceToMarketplace implements ShouldQueue, TenantAwar
 
     public int $tries = 5;
 
+    // Queued only once the wallet change commits, so a rolled-back final reject or payout never reaches the Marketplace.
+    public bool $afterCommit = true;
+
     // retries after: 1m, 5m, 15m, 30m
     public array $backoff = [60, 300, 900, 1800];
 
@@ -43,7 +49,7 @@ public function __construct(public SyncInsuranceWalletBalanceService $syncInsura
 
     public ?string $queue = 'sync-wallet-invoices';
 
-    public function shouldQueue(InsuranceReturnDeductedFromBalance|InsurancePayoutActivated|LandlordInsuranceWalletInvoiceFinalRejected $event): bool
+    public function shouldQueue(InsuranceReturnDeductedFromBalance|InsuranceItemFinalRejectedFromBalance|InsurancePayoutActivated|LandlordInsuranceWalletInvoiceFinalRejected $event): bool
     {
         $walletInvoice = $event->getSyncedModel();
 
@@ -54,8 +60,18 @@ public function shouldQueue(InsuranceReturnDeductedFromBalance|InsurancePayoutAc
             return false;
         }
 
+        // Another run already paid this claim and sent its deposit
+        if ($event instanceof InsurancePayoutActivated && $event->isAlreadyPaidOut()) {
+            return false;
+        }
+
         // A rejected claim reports the whole of what it was holding, returns included, so a return of its own would take the same money away twice.
         if ($event instanceof LandlordInsuranceWalletInvoiceFinalRejected) {
+            // Settled as not paid out by the reject listener: nothing reached the marketplace to take back
+            if ($event->isPaidOut() === false) {
+                return false;
+            }
+
             return $walletInvoice->invoiceable_type !== (new InvoiceReturn)->getMorphClass();
         }
 
@@ -66,7 +82,7 @@ public function shouldQueue(InsuranceReturnDeductedFromBalance|InsurancePayoutAc
      * @throws BindingResolutionException
      * @throws BadRequestException|MarketPlaceException
      */
-    public function handle(WalletInvoiceCreated|InsuranceReturnDeductedFromBalance|InsurancePayoutActivated|LandlordInsuranceWalletInvoiceFinalRejected $event): void
+    public function handle(WalletInvoiceCreated|InsuranceReturnDeductedFromBalance|InsuranceItemFinalRejectedFromBalance|InsurancePayoutActivated|LandlordInsuranceWalletInvoiceFinalRejected $event): void
     {
         $walletInvoice = $event->getSyncedModel();
         $walletInvoice->refresh();
@@ -74,11 +90,11 @@ public function handle(WalletInvoiceCreated|InsuranceReturnDeductedFromBalance|I
 
         $carriesLandlordClaim = $event instanceof InsurancePayoutActivated || $event instanceof LandlordInsuranceWalletInvoiceFinalRejected;
         $landlordWalletInvoice = $carriesLandlordClaim ? $event->getLandlordWalletInvoice() : null;
-        $isReversal = $event instanceof LandlordInsuranceWalletInvoiceFinalRejected;
+        $isReversal = $event instanceof LandlordInsuranceWalletInvoiceFinalRejected || $event instanceof InsuranceItemFinalRejectedFromBalance;
 
         // Rejecting a claim whose payout has not run yet takes its money back out of pending, where the marketplace never saw it. Reporting that as a withdrawal would take money the
-        // pharmacy was never paid there.
-        if ($isReversal && ! $landlordWalletInvoice->hasPayoutActivated()) {
+        // pharmacy was never paid there. An item's event is only fired once the claim was paid out, so it carries no landlord claim to check.
+        if ($event instanceof LandlordInsuranceWalletInvoiceFinalRejected && ! ($event->isPaidOut() ?? $landlordWalletInvoice->hasPayoutActivated())) {
             return;
         }
 
@@ -88,7 +104,7 @@ public function handle(WalletInvoiceCreated|InsuranceReturnDeductedFromBalance|I
                 pharmacy: $pharmacy,
                 landlordWalletInvoice: $landlordWalletInvoice,
                 isReversal: $isReversal,
-                amount: $event instanceof InsurancePayoutActivated ? $event->getAmount() : null,
+                amount: $event instanceof InsurancePayoutActivated || $event instanceof InsuranceItemFinalRejectedFromBalance || $event instanceof LandlordInsuranceWalletInvoiceFinalRejected ? $event->getAmount() : null,
             );
         } catch (NotFoundHttpException|UnauthorizedException|SyncMarketPlaceCartException $e) {
             tenant_logger('error', message: sprintf('%s: %s on file %s line %s ', __METHOD__, $e->getMessage(), $e->getFile(), $e->getLine()));
```

### app/Models/Tenant/Invoice.php (+8 -2)
```diff
diff --git a/app/Models/Tenant/Invoice.php b/app/Models/Tenant/Invoice.php
index 78f996a8c..ab27c6aa4 100644
--- a/app/Models/Tenant/Invoice.php
+++ b/app/Models/Tenant/Invoice.php
@@ -4,6 +4,7 @@
 
 namespace App\Models\Tenant;
 
+use App\Enum\InsuranceItemStatusEnum;
 use App\Enum\InvoiceStatusEnum;
 use App\Enum\InvoiceType;
 use App\Enum\PaymentType;
@@ -250,10 +251,15 @@ public function isOrderSource(): bool
     /**
      * Whether every line the insurance company still covers came back in full. Rejected lines are skipped, and a line with no catalog product to convert its units counts as not returned, so it
      * keeps the claim open instead of slipping through. Needs the lines loaded with their returns and their catalog product.
+     *
+     * @param  list<string>  $itemIdsWithSaleLine  the lines the landlord claim still holds a sale line for
      */
-    public function areInsuredItemsFullyReturned(): bool
+    public function areInsuredItemsFullyReturned(array $itemIdsWithSaleLine): bool
     {
-        $insuredItems = $this->items->reject(fn (InvoiceItem $item): bool => (bool) $item->rejected_from_insurance);
+        // A final-rejected line counts only while its share still sits in the claim, which is while the landlord claim keeps its sale line (the whole claim was final-rejected). An
+        // item-path final reject drops that line and moves the share out, so it no longer counts; a line rejected in review never was insured.
+        $insuredItems = $this->items->reject(fn (InvoiceItem $item): bool => (bool) $item->rejected_from_insurance
+            && ((int) $item->insurance_item_status !== InsuranceItemStatusEnum::FINAL_REJECTED->value || ! in_array((string) $item->id, $itemIdsWithSaleLine, true)));
 
         return $insuredItems->isNotEmpty() && $insuredItems->every(fn (InvoiceItem $item): bool => $item->item !== null && $item->isFullyReturned());
     }
```

### app/Models/Tenant/InvoiceItem.php (+3 -1)
```diff
diff --git a/app/Models/Tenant/InvoiceItem.php b/app/Models/Tenant/InvoiceItem.php
index 7d50c3e5f..f3bcf1d8b 100644
--- a/app/Models/Tenant/InvoiceItem.php
+++ b/app/Models/Tenant/InvoiceItem.php
@@ -31,6 +31,8 @@
  * @property bool $received_as_e_invoice
  * @property string|null $barcode_id
  * @property bool $rejected_from_insurance
+ * @property string|null $final_rejected_pharmacy_share
+ * @property string|null $final_rejected_landlord_share
  */
 class InvoiceItem extends BaseTenantUlidModel
 {
@@ -42,7 +44,7 @@ class InvoiceItem extends BaseTenantUlidModel
         'unit_landlord_id', 'barcode_id', 'pharmacy_id', 'external_source_commission', 'qty_in_large_unit', 'contracted_category_commission_rate', 'contracted_category_id',
         'insurance_co_payment', 'insurance_commission', 'received_as_e_invoice', 'tax', 'rx_insurance_co_payment', 'rx_insurance_commission', 'insurance_profit', 'insurance_profit_percentage',
         'wac', 'profit_margin', 'rejected_from_insurance', 'rx_quantity', 'rx_unit_landlord_id', 'invoice_discount', 'contracted_category_landlord_id', 'capped_amount',
-        'insurance_item_status',
+        'insurance_item_status', 'final_rejected_pharmacy_share', 'final_rejected_landlord_share',
     ];
 
     public function barcode(): BelongsTo
```

### app/Providers/EventServiceProvider.php (+6 -0)
```diff
diff --git a/app/Providers/EventServiceProvider.php b/app/Providers/EventServiceProvider.php
index 97e9102e6..db66230ea 100644
--- a/app/Providers/EventServiceProvider.php
+++ b/app/Providers/EventServiceProvider.php
@@ -1,5 +1,7 @@
 <?php
 
+declare(strict_types=1);
+
 namespace App\Providers;
 
 use App\Events\Landlord\ActiveIngredient\ActiveIngredientCreated as LandlordActiveIngredientCreated;
@@ -108,6 +110,7 @@
 use App\Events\Tenants\Wallet\WalletDeleted;
 use App\Events\Tenants\Wallet\WalletUpdated;
 use App\Events\Tenants\Wallet\WalletUpserted;
+use App\Events\Tenants\WalletInvoice\InsuranceItemFinalRejectedFromBalance;
 use App\Events\Tenants\WalletInvoice\InsuranceReturnDeductedFromBalance;
 use App\Events\Tenants\WalletInvoice\WalletInvoiceCreated;
 use App\Events\Tenants\WalletInvoice\WalletInvoiceSettled;
@@ -455,6 +458,9 @@ class EventServiceProvider extends ServiceProvider
         InsuranceReturnDeductedFromBalance::class => [
             SyncInsuranceWalletBalanceToMarketplace::class,
         ],
+        InsuranceItemFinalRejectedFromBalance::class => [
+            SyncInsuranceWalletBalanceToMarketplace::class,
+        ],
         // final rejection here is applied only after final approval to revert final approved balance activate and
         // move the approved balance into rejected one in rx and MP and seal the invoice forever
         LandlordInsuranceWalletInvoiceFinalRejected::class => [
```

### app/Services/Tenant/BusinessServices/Insurance/InsuranceAmountCalculatorService.php (+108 -4)
```diff
diff --git a/app/Services/Tenant/BusinessServices/Insurance/InsuranceAmountCalculatorService.php b/app/Services/Tenant/BusinessServices/Insurance/InsuranceAmountCalculatorService.php
index b77fa3122..258bc36d8 100644
--- a/app/Services/Tenant/BusinessServices/Insurance/InsuranceAmountCalculatorService.php
+++ b/app/Services/Tenant/BusinessServices/Insurance/InsuranceAmountCalculatorService.php
@@ -70,10 +70,86 @@ private function sumWithLinkedReturns(TenantWalletInvoice $walletInvoice, Collec
         /** @var Collection<int, TenantWalletInvoice> $returns */
         $returns = $this->walletInvoicesService->findByIds($linkedReturns->pluck('tenant_wallet_invoice_id')->filter()->all());
 
-        return $returns->reduce(
-            fn (float $total, TenantWalletInvoice $return): float => $total + $this->calculatePendingInsuranceBalanceAmount($return),
-            $this->calculatePendingInsuranceBalanceAmount($walletInvoice),
-        );
+        return $this->calculatePendingInsuranceBalanceAmount($walletInvoice) + $this->calculateReturnRowsPending($returns);
+    }
+
+    /**
+     * What these pharmacy return rows hold in pending together, each valued on its own the way every money move values it.
+     *
+     * @param  iterable<TenantWalletInvoice>  $returnRows
+     */
+    public function calculateReturnRowsPending(iterable $returnRows): float
+    {
+        $total = 0.0;
+
+        foreach ($returnRows as $returnRow) {
+            $total += $this->calculatePendingInsuranceBalanceAmount($returnRow);
+        }
+
+        return $total;
+    }
+
+    /**
+     * What the landlord row of each pharmacy return row is worth now, keyed by the pharmacy row's id, the same figure the sync writes on it.
+     *
+     * @param  iterable<TenantWalletInvoice>  $returnRows
+     * @return array<string, float>
+     */
+    public function calculateReturnRowsLandlordAmounts(iterable $returnRows): array
+    {
+        $amounts = [];
+
+        foreach ($returnRows as $returnRow) {
+            $amounts[(string) $returnRow->id] = round((float) $this->calculateLandLordRxInsuranceAmount($returnRow), 2);
+        }
+
+        return $amounts;
+    }
+
+    /**
+     * What an item final reject moves into the pharmacy's rejected figures: the drop in the claim's pending plus the drop in what its return rows hold. The return rows still count the
+     * copay and company excess they stored, and on a sub-total-cap claim they re-price, so both are valued before and after the line is flagged.
+     *
+     * @param  iterable<TenantWalletInvoice>  $returnRowsAfter
+     */
+    public function calculateFinalRejectedItemPharmacyShare(float $claimPendingBefore, TenantWalletInvoice $claimAfter, float $returnsPendingBefore, iterable $returnRowsAfter): float
+    {
+        return round($claimPendingBefore - $this->calculatePendingInsuranceBalanceAmount($claimAfter) + $returnsPendingBefore - $this->calculateReturnRowsPending($returnRowsAfter), 2);
+    }
+
+    /**
+     * Landlord counterpart of calculateFinalRejectedItemPharmacyShare(): the drop in the claim's amount, plus the line's own return rows (which drop to 0), plus the change in the other
+     * lines' return rows when the claim's sub-total cap moves.
+     */
+    public function calculateFinalRejectedItemLandlordShare(float $claimAmountBefore, float $claimAmountAfter, float $lineReturnsBefore, float $otherReturnsBefore, float $otherReturnsAfter): float
+    {
+        return round($claimAmountBefore - $claimAmountAfter + $lineReturnsBefore + $otherReturnsBefore - $otherReturnsAfter, 2);
+    }
+
+    /**
+     * How many units a pharmacy return row gives back; the reversal row of a canceled return puts them back, so it counts as minus.
+     */
+    public function calculateReturnedQuantity(TenantWalletInvoice $returnRow): float
+    {
+        $invoiceReturn = $returnRow->invoiceable;
+
+        if (! $invoiceReturn instanceof InvoiceReturn) {
+            return 0.0;
+        }
+
+        return $returnRow->is_return_cancellation_reversal ? -(float) $invoiceReturn->qty : (float) $invoiceReturn->qty;
+    }
+
+    /**
+     * A share booked for the units of a line still sold, stretched to the line's whole quantity, which is how a final-rejected line keeps it so a later return takes back its fraction.
+     * Null when every unit was already returned and nothing is left to scale from.
+     */
+    public function scaleShareToWholeLine(float $share, InvoiceItem $invoiceItem, float $returnedQuantity): ?float
+    {
+        $quantity = (float) $invoiceItem->quantity;
+        $soldQuantity = $quantity - $returnedQuantity;
+
+        return $soldQuantity > 0 ? round($share * $quantity / $soldQuantity, 2) : null;
     }
 
     /**
@@ -648,6 +724,34 @@ public function calculateReturnedLandlordRxItemInsuranceAmount(InvoiceReturn $in
         return $this->calculateLandlordRxItemInsuranceAmount($invoiceItem) * $this->returnedQuantityShare($invoiceReturn, $invoiceItem);
     }
 
+    /**
+     * What returning a final-rejected line takes back of the pharmacy's share booked when it was rejected, which is stored for the whole quantity. Lines without a stored share fall back to the line's own value.
+     */
+    public function calculateReturnedFinalRejectedPharmacyShare(InvoiceReturn $invoiceReturn): float
+    {
+        $invoiceItem = $invoiceReturn->invoiceItem;
+
+        if ($invoiceItem->final_rejected_pharmacy_share === null) {
+            return $this->calculateReturnedPharmacyRxItemInsuranceAmount($invoiceReturn);
+        }
+
+        return (float) $invoiceItem->final_rejected_pharmacy_share * $this->returnedQuantityShare($invoiceReturn, $invoiceItem);
+    }
+
+    /**
+     * Landlord counterpart of calculateReturnedFinalRejectedPharmacyShare().
+     */
+    public function calculateReturnedFinalRejectedLandlordShare(InvoiceReturn $invoiceReturn): float
+    {
+        $invoiceItem = $invoiceReturn->invoiceItem;
+
+        if ($invoiceItem->final_rejected_landlord_share === null) {
+            return $this->calculateReturnedLandlordRxItemInsuranceAmount($invoiceReturn);
+        }
+
+        return (float) $invoiceItem->final_rejected_landlord_share * $this->returnedQuantityShare($invoiceReturn, $invoiceItem);
+    }
+
     /**
      * The part of an item's insurance company commission a return takes back, stored for the whole quantity like the pharmacy's commission.
      */
```

### app/Services/Tenant/BusinessServices/Insurance/InsuranceItemStatusService.php (+69 -6)
```diff
diff --git a/app/Services/Tenant/BusinessServices/Insurance/InsuranceItemStatusService.php b/app/Services/Tenant/BusinessServices/Insurance/InsuranceItemStatusService.php
index a68226828..fc7b7bd6f 100644
--- a/app/Services/Tenant/BusinessServices/Insurance/InsuranceItemStatusService.php
+++ b/app/Services/Tenant/BusinessServices/Insurance/InsuranceItemStatusService.php
@@ -14,6 +14,7 @@
 use App\Models\Tenant\WalletInvoice as TenantWalletInvoice;
 use App\Services\Concerns\TransitionsInsuranceItemStatus;
 use App\Services\Landlord\BusinessServices\InsuranceInvoices\InsuranceWalletInvoicesActionsService;
+use Illuminate\Database\Eloquent\Collection;
 
 /**
  * Owns the per-item insurance state machine (InsuranceItemStatusEnum) and the invoice-level
@@ -46,6 +47,49 @@ public function markItemRejected(InvoiceItem $item): void
         $this->recomputeItemComposition($item->invoice_id);
     }
 
+    /**
+     * @throws IllegalInsuranceItemTransitionException
+     */
+    public function markItemFinalRejected(InvoiceItem $item): void
+    {
+        $this->claimItemForFinalReject($item);
+        $this->flagItemFinalRejected($item);
+    }
+
+    /**
+     * The status change alone, for the last item: it must be taken first so a second tab is refused, while the rejected flag has to wait until the claim's own final reject has
+     * worked out the amount from the items not yet flagged.
+     *
+     * @throws IllegalInsuranceItemTransitionException
+     */
+    public function claimItemForFinalReject(InvoiceItem $item): void
+    {
+        $this->transitionInsuranceItemStatus($item, InsuranceItemStatusEnum::FINAL_REJECTED);
+    }
+
+    /**
+     * $pharmacyShare is what the line's final reject booked into rejected when it rejected the whole claim, kept so a later return takes back exactly that, company excess included.
+     */
+    public function flagItemFinalRejected(InvoiceItem $item, ?float $pharmacyShare = null): void
+    {
+        $item->update([
+            'rejected_from_insurance' => true,
+            ...($pharmacyShare === null ? [] : ['final_rejected_pharmacy_share' => $pharmacyShare]),
+        ]);
+
+        $this->recomputeItemComposition($item->invoice_id);
+    }
+
+    /**
+     * Whether every other line on the sale is already rejected or returned, so rejecting this one leaves nothing approved.
+     */
+    public function isLastApprovedItem(InvoiceItem $item): bool
+    {
+        return $this->itemsOfInvoice($item->invoice_id)
+            ->reject(fn (InvoiceItem $other): bool => $other->getKey() === $item->getKey())
+            ->every(fn (InvoiceItem $other): bool => $this->isRejectedLine($other) || $this->isReturnedLine($other));
+    }
+
     /**
      * @throws IllegalInsuranceItemTransitionException
      */
@@ -114,19 +158,16 @@ private function recomputeItemComposition(string $invoiceId): void
             return;
         }
 
-        $items = InvoiceItem::query()
-            ->with(['itemReturns', 'item.itemable'])
-            ->where('invoice_id', $invoiceId)
-            ->get();
+        $items = $this->itemsOfInvoice($invoiceId);
 
         $total = $items->count();
         $rejected = 0;
         $returned = 0;
 
         foreach ($items as $item) {
-            if ($item->rejected_from_insurance || (int) $item->insurance_item_status === InsuranceItemStatusEnum::REJECTED->value) {
+            if ($this->isRejectedLine($item)) {
                 $rejected++;
-            } elseif ((int) $item->insurance_item_status === InsuranceItemStatusEnum::RETURNED->value || ($item->item !== null && $item->isFullyReturned())) {
+            } elseif ($this->isReturnedLine($item)) {
                 $returned++;
             }
         }
@@ -142,6 +183,28 @@ private function recomputeItemComposition(string $invoiceId): void
         }
     }
 
+    /**
+     * @return Collection<int, InvoiceItem>
+     */
+    private function itemsOfInvoice(string $invoiceId): Collection
+    {
+        return InvoiceItem::query()
+            ->with(['itemReturns', 'item.itemable'])
+            ->where('invoice_id', $invoiceId)
+            ->get();
+    }
+
+    private function isRejectedLine(InvoiceItem $item): bool
+    {
+        return $item->rejected_from_insurance
+            || in_array((int) $item->insurance_item_status, [InsuranceItemStatusEnum::REJECTED->value, InsuranceItemStatusEnum::FINAL_REJECTED->value], true);
+    }
+
+    public function isReturnedLine(InvoiceItem $item): bool
+    {
+        return (int) $item->insurance_item_status === InsuranceItemStatusEnum::RETURNED->value || ($item->item !== null && $item->isFullyReturned());
+    }
+
     /**
      * Safe to call landlord models here (even from inside a tenant-side context) — both bind
      * their queries via Spatie's UsesLandlordConnection, the same way the claim sync from the pharmacy writes landlord rows directly.
```

### app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php (+109 -17)
```diff
diff --git a/app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php b/app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php
index 516b2a3d8..855b99619 100644
--- a/app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php
+++ b/app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php
@@ -9,6 +9,7 @@
 use App\DataTransferObjects\Tenants\Wallet\WalletDTO;
 use App\Enum\CreditEligibility;
 use App\Enum\InsuranceCompanySupportTypes;
+use App\Enum\InsuranceItemStatusEnum;
 use App\Enum\InsuranceWalletInvoiceStatusEnum;
 use App\Enum\PayoutAnchor;
 use App\Events\Tenants\WalletInvoice\InsuranceReturnDeductedFromBalance;
@@ -112,6 +113,11 @@ public function handle(string $walletInvoiceId): void
 
         $this->recalculateStatementTotals($synced['statementId']);
 
+        // The claim this return came off may sit on an earlier statement; one that already took money keeps its figures
+        if ($synced['parentStatementId'] && $synced['parentStatementId'] !== $synced['statementId'] && $this->insuranceStatementService->getUncollectedIds([$synced['parentStatementId']]) !== []) {
+            $this->recalculateStatementTotals($synced['parentStatementId']);
+        }
+
         // Sent only after both sides committed, so the marketplace never hears about a deduction that was rolled back.
         if ($synced['notifyMarketplace']) {
             event(new InsuranceReturnDeductedFromBalance($walletInvoice));
@@ -120,9 +126,10 @@ public function handle(string $walletInvoiceId): void
 
     /**
      * Everything the sync needs that another action on the claim can't change in a way that matters, gathered before the transactions open. The two wallets and the month's statement are
-     * created here when missing, each safe to repeat. Null when the insurance company isn't linked to a landlord one, so the row has nowhere to go.
+     * created here when missing, each safe to repeat. The amounts are not here: an item final reject can flag the return's line meanwhile, so they are read under the claim's lock.
+     * Null when the insurance company isn't linked to a landlord one, so the row has nowhere to go.
      *
-     * @return array{walletInvoice: WalletInvoice, pharmacy: Pharmacy, isClaim: bool, parentClaim: ?WalletInvoice, medicalInsuranceCompany: MedicalInsuranceCompany, landlordWallet: LandlordWallet, statement: InsuranceStatement, meta: array{invoice_number: ?string, claim_form: ?string, service_date: ?Carbon, collected_at: mixed}, payoutEligibleAt: Carbon, creditEligibility: CreditEligibility, landlordAmount: float, landlordReturnExcess: ?float, returnPendingAmount: float, rejectedReturnAmount: float, pharmacyWallet: Wallet}|null
+     * @return array{walletInvoice: WalletInvoice, pharmacy: Pharmacy, isClaim: bool, parentClaim: ?WalletInvoice, medicalInsuranceCompany: MedicalInsuranceCompany, landlordWallet: LandlordWallet, statement: InsuranceStatement, meta: array{invoice_number: ?string, claim_form: ?string, service_date: ?Carbon, collected_at: mixed}, payoutEligibleAt: Carbon, creditEligibility: CreditEligibility, pharmacyWallet: Wallet}|null
      */
     private function readSync(WalletInvoice $walletInvoice): ?array
     {
@@ -158,6 +165,22 @@ private function readSync(WalletInvoice $walletInvoice): ?array
             'meta' => $meta,
             'payoutEligibleAt' => $this->computePayoutEligibleAt($this->resolvePayoutAnchorDate($meta), $payoutSnapshot['calendar_days'], $payoutSnapshot['payout_anchor']),
             'creditEligibility' => currentTenant()->credit_eligibility,
+            'pharmacyWallet' => $this->findOrCreatePharmacyWallet($pharmacy),
+        ];
+    }
+
+    /**
+     * What the row is worth, read under the claim's lock. A return's figures follow its line's rejected flag and the share stored when the line was final-rejected, and a reviewer's
+     * item final reject can commit while this sync waits for the lock; the line is read again so that reject is counted once.
+     *
+     * @return array{landlordAmount: float, landlordReturnExcess: ?float, returnPendingAmount: float, rejectedReturnAmount: float}
+     */
+    private function readAmountsUnderClaimLock(WalletInvoice $walletInvoice): array
+    {
+        $invoiceReturn = $walletInvoice->invoiceable instanceof InvoiceReturn ? $walletInvoice->invoiceable : null;
+        $invoiceReturn?->invoiceItem?->refresh();
+
+        return [
             // What the landlord row records, between the landlord and the insurance company.
             'landlordAmount' => (float) $this->insuranceAmountCalculatorService->calculateLandLordRxInsuranceAmount(model: $walletInvoice),
             'landlordReturnExcess' => $this->resolveLandlordReturnExcess($walletInvoice, $invoiceReturn),
@@ -165,16 +188,32 @@ private function readSync(WalletInvoice $walletInvoice): ?array
             // company excess the sync recalculates, so it is worked out later; a return's own excess was set when the return was made, so its figure is final here.
             'returnPendingAmount' => $invoiceReturn ? $this->insuranceAmountCalculatorService->calculatePendingInsuranceBalanceAmount(walletInvoice: $walletInvoice) : 0.0,
             // Rejected lines are skipped by the normal calculation, so returning one works its money out here, for the quantity being returned rather than the whole line.
-            'rejectedReturnAmount' => $invoiceReturn?->invoiceItem?->rejected_from_insurance ? $this->insuranceAmountCalculatorService->calculateReturnedPharmacyRxItemInsuranceAmount($invoiceReturn) : 0.0,
-            'pharmacyWallet' => $this->findOrCreatePharmacyWallet($pharmacy),
+            'rejectedReturnAmount' => $this->rejectedReturnAmount($walletInvoice, $invoiceReturn),
         ];
     }
 
+    /**
+     * A final-rejected line takes back the share booked when it was rejected; a line rejected in review takes back its own value. A cancelled return gives it back the other way.
+     */
+    private function rejectedReturnAmount(WalletInvoice $walletInvoice, ?InvoiceReturn $invoiceReturn): float
+    {
+        if (! $invoiceReturn?->invoiceItem?->rejected_from_insurance) {
+            return 0.0;
+        }
+
+        $amount = $this->isFinalRejectedLine($invoiceReturn)
+            ? $this->insuranceAmountCalculatorService->calculateReturnedFinalRejectedPharmacyShare($invoiceReturn)
+            : $this->insuranceAmountCalculatorService->calculateReturnedPharmacyRxItemInsuranceAmount($invoiceReturn);
+
+        // Cancelling a return on an insurance sale is refused today (InvoiceReturnService::delete()); this branch waits for that feature.
+        return $walletInvoice->is_return_cancellation_reversal ? -$amount : $amount;
+    }
+
     /**
      * Runs inside both transactions, so everything it writes on either side commits or rolls back together.
      *
-     * @param  array{walletInvoice: WalletInvoice, pharmacy: Pharmacy, isClaim: bool, parentClaim: ?WalletInvoice, medicalInsuranceCompany: MedicalInsuranceCompany, landlordWallet: LandlordWallet, statement: InsuranceStatement, meta: array{invoice_number: ?string, claim_form: ?string, service_date: ?Carbon, collected_at: mixed}, payoutEligibleAt: Carbon, creditEligibility: CreditEligibility, landlordAmount: float, landlordReturnExcess: ?float, returnPendingAmount: float, rejectedReturnAmount: float, pharmacyWallet: Wallet}  $sync
-     * @return array{statementId: ?string, notifyMarketplace: bool}
+     * @param  array{walletInvoice: WalletInvoice, pharmacy: Pharmacy, isClaim: bool, parentClaim: ?WalletInvoice, medicalInsuranceCompany: MedicalInsuranceCompany, landlordWallet: LandlordWallet, statement: InsuranceStatement, meta: array{invoice_number: ?string, claim_form: ?string, service_date: ?Carbon, collected_at: mixed}, payoutEligibleAt: Carbon, creditEligibility: CreditEligibility, pharmacyWallet: Wallet}  $sync
+     * @return array{statementId: ?string, notifyMarketplace: bool, parentStatementId: ?string}
      *
      * @throws ParentWalletInvoiceNotSyncedException
      * @throws \Throwable
@@ -189,6 +228,8 @@ private function syncUnderClaimLock(array $sync): array
         /** @var WalletInvoice $lockedClaim */
         $lockedClaim = $this->walletInvoicesService->findById($parentClaim?->id ?? $walletInvoice->id, should_lock_for_update: true);
 
+        $sync = [...$sync, ...$this->readAmountsUnderClaimLock($walletInvoice)];
+
         // A second copy of this job that waited on the lock finds the first one's landlord row here and moves nothing.
         $alreadySynced = $this->landlordWalletInvoiceService->findByTenantWalletInvoice(currentTenantId(), $walletInvoice->id);
 
@@ -199,7 +240,7 @@ private function syncUnderClaimLock(array $sync): array
                 throw WalletInvoiceSyncedToLandlordOnlyException::forWalletInvoice($walletInvoice->id, currentTenantId());
             }
 
-            return ['statementId' => $alreadySynced->insurance_statement_id, 'notifyMarketplace' => false];
+            return ['statementId' => $alreadySynced->insurance_statement_id, 'notifyMarketplace' => false, 'parentStatementId' => null];
         }
 
         $landlordParent = $parentClaim ? $this->landlordWalletInvoiceService->findByTenantWalletInvoice(currentTenantId(), $lockedClaim->id) : null;
@@ -213,20 +254,21 @@ private function syncUnderClaimLock(array $sync): array
         // tell a finished sync from one that died between the two commits, so it must stay written here, in the pharmacy transaction, for every row.
         $walletInvoice->update(['payout_eligible_at' => $sync['payoutEligibleAt']->toDateTimeString()]);
 
-        $notifyMarketplace = $this->syncUnderLandlordLock($sync, $lockedClaim, $landlordParent?->id);
+        $reversed = $this->syncUnderLandlordLock($sync, $lockedClaim, $landlordParent?->id);
 
-        return ['statementId' => $sync['statement']->id, 'notifyMarketplace' => $notifyMarketplace];
+        return ['statementId' => $sync['statement']->id, ...$reversed];
     }
 
     /**
-     * Returns true when a return came out of money the pharmacy was already paid, which the marketplace must then be told about.
+     * Says whether a return came out of money the pharmacy was already paid, which the marketplace must then be told about, and which statement's totals the return changed besides its own.
      *
      * @param  array{walletInvoice: WalletInvoice, pharmacy: Pharmacy, isClaim: bool, parentClaim: ?WalletInvoice, medicalInsuranceCompany: MedicalInsuranceCompany, landlordWallet: LandlordWallet, statement: InsuranceStatement, meta: array{invoice_number: ?string, claim_form: ?string, service_date: ?Carbon, collected_at: mixed}, payoutEligibleAt: Carbon, creditEligibility: CreditEligibility, landlordAmount: float, landlordReturnExcess: ?float, returnPendingAmount: float, rejectedReturnAmount: float, pharmacyWallet: Wallet}  $sync
+     * @return array{notifyMarketplace: bool, parentStatementId: ?string}
      *
      * @throws IllegalInsuranceApprovalTransitionException
      * @throws ValidationException
      */
-    private function syncUnderLandlordLock(array $sync, WalletInvoice $lockedClaim, ?string $landlordParentId): bool
+    private function syncUnderLandlordLock(array $sync, WalletInvoice $lockedClaim, ?string $landlordParentId): array
     {
         $walletInvoice = $sync['walletInvoice'];
 
@@ -259,12 +301,12 @@ private function syncUnderLandlordLock(array $sync, WalletInvoice $lockedClaim,
             // The wallets move inside both transactions, last, so a failure anywhere before the commits rolls them back with everything else.
             $this->moveWallets($walletInvoice, $sync['pharmacyWallet'], 'pending_balance', $this->insuranceAmountCalculatorService->calculatePendingInsuranceBalanceAmount(walletInvoice: $walletInvoice));
 
-            return false;
+            return ['notifyMarketplace' => false, 'parentStatementId' => null];
         }
 
         // A row that is neither a sale's claim nor a return, such as a canceled return whose return can no longer be found, is copied without moving any money.
         if (! $landlordParent) {
-            return false;
+            return ['notifyMarketplace' => false, 'parentStatementId' => null];
         }
 
         return $this->reverseReturn($sync, $lockedClaim, $landlordParent, $landlordWalletInvoice);
@@ -272,16 +314,18 @@ private function syncUnderLandlordLock(array $sync, WalletInvoice $lockedClaim,
 
     /**
      * Takes a return's money out of the bucket its claim's money sits in right now, moves the return to its claim's status, and checks whether the claim is now fully returned.
-     * Returns true when the return came out of money the pharmacy was already paid.
+     * Says whether the return came out of money the pharmacy was already paid, and gives the claim's statement when the return lowered the claim's rejected_items_amount there.
      *
      * @param  array{walletInvoice: WalletInvoice, pharmacy: Pharmacy, isClaim: bool, parentClaim: ?WalletInvoice, medicalInsuranceCompany: MedicalInsuranceCompany, landlordWallet: LandlordWallet, statement: InsuranceStatement, meta: array{invoice_number: ?string, claim_form: ?string, service_date: ?Carbon, collected_at: mixed}, payoutEligibleAt: Carbon, creditEligibility: CreditEligibility, landlordAmount: float, landlordReturnExcess: ?float, returnPendingAmount: float, rejectedReturnAmount: float, pharmacyWallet: Wallet}  $sync
+     * @return array{notifyMarketplace: bool, parentStatementId: ?string}
      *
      * @throws IllegalInsuranceApprovalTransitionException
      */
-    private function reverseReturn(array $sync, WalletInvoice $lockedClaim, LandlordWalletInvoice $landlordParent, LandlordWalletInvoice $landlordWalletInvoice): bool
+    private function reverseReturn(array $sync, WalletInvoice $lockedClaim, LandlordWalletInvoice $landlordParent, LandlordWalletInvoice $landlordWalletInvoice): array
     {
         $walletInvoice = $sync['walletInvoice'];
         $notifyMarketplace = false;
+        $parentStatementId = null;
         $bucket = 'pending_balance';
         $amount = $sync['returnPendingAmount'];
         $parentStatus = (int) $lockedClaim->insurance_approval_status;
@@ -332,9 +376,31 @@ private function reverseReturn(array $sync, WalletInvoice $lockedClaim, Landlord
             $this->moveWallets($walletInvoice, $sync['pharmacyWallet'], 'rejected_balance', -$sync['rejectedReturnAmount']);
         }
 
+        // A line final-rejected after Final Approval is counted on its claim's own rejected figures too, so returning it takes its share back off both claims.
+        // A line rejected during review has nothing on the claim rows.
+        $invoiceReturn = $walletInvoice->invoiceable;
+
+        // The pharmacy and landlord shares come from different formulas (a line can be worth 0 to the pharmacy and not to the landlord), so each side is given back on its own.
+        if ($invoiceReturn instanceof InvoiceReturn && $this->isFinalRejectedLine($invoiceReturn)) {
+            if ($sync['rejectedReturnAmount'] != 0) {
+                $lockedClaim->decrement('rejected_balance', $sync['rejectedReturnAmount']);
+            }
+
+            // When the line's share still sits in the claim's own amount, the return row offsets it, so rejected_items_amount has nothing to give back.
+            $landlordShare = $this->finalRejectedShareStaysInClaim($invoiceReturn, $landlordParent)
+                ? 0.0
+                : $this->insuranceAmountCalculatorService->calculateReturnedFinalRejectedLandlordShare($invoiceReturn);
+
+            if ($landlordShare != 0) {
+                // Cancelling a return on an insurance sale is refused today (InvoiceReturnService::delete()); this branch waits for that feature.
+                $landlordParent->decrement('rejected_items_amount', $walletInvoice->is_return_cancellation_reversal ? -$landlordShare : $landlordShare);
+                $parentStatementId = $landlordParent->insurance_statement_id;
+            }
+        }
+
         $this->moveWallets($walletInvoice, $sync['pharmacyWallet'], $bucket, $amount);
 
-        return $notifyMarketplace;
+        return ['notifyMarketplace' => $notifyMarketplace, 'parentStatementId' => $parentStatementId];
     }
 
     /**
@@ -380,6 +446,20 @@ private function recalculateStatementTotals(?string $statementId): void
         RecalculateInsuranceStatementTotalsJob::dispatch($statementId)->delay(10)->afterCommit();
     }
 
+    private function isFinalRejectedLine(InvoiceReturn $invoiceReturn): bool
+    {
+        return (int) $invoiceReturn->invoiceItem?->insurance_item_status === InsuranceItemStatusEnum::FINAL_REJECTED->value;
+    }
+
+    /**
+     * The item path moves a line's share into rejected_items_amount and drops the line from the landlord claim; the whole-claim final reject and the checklist reject leave the line in place.
+     * So a sale line still on the landlord claim means the share is in the claim's own amount. Read under the claim's lock.
+     */
+    private function finalRejectedShareStaysInClaim(InvoiceReturn $invoiceReturn, ?LandlordWalletInvoice $landlordParent): bool
+    {
+        return $landlordParent && $this->insuranceInvoiceService->hasSaleLineForItem($landlordParent->id, (string) $invoiceReturn->invoice_item_id);
+    }
+
     /**
      * @param  array{walletInvoice: WalletInvoice, pharmacy: Pharmacy, isClaim: bool, parentClaim: ?WalletInvoice, medicalInsuranceCompany: MedicalInsuranceCompany, landlordWallet: LandlordWallet, statement: InsuranceStatement, meta: array{invoice_number: ?string, claim_form: ?string, service_date: ?Carbon, collected_at: mixed}, payoutEligibleAt: Carbon, creditEligibility: CreditEligibility, landlordAmount: float, landlordReturnExcess: ?float, returnPendingAmount: float, rejectedReturnAmount: float, pharmacyWallet: Wallet}  $sync
      */
@@ -391,9 +471,21 @@ private function landlordWalletInvoiceDTO(array $sync, ?LandlordWalletInvoice $l
         // Marks a return filed after its claim's statement was collected, so it points back at the statement that was paid.
         $postCollectionReversalFields = $this->insuranceStatementService->resolvePostCollectionReversalFields($landlordParent);
 
+        $landlordAmount = $sync['landlordAmount'];
+
+        // A flagged line's return is worth 0 to the landlord, except when the line's share still sits in the claim's own amount (the whole claim was final-rejected, or rejected at the checklist): the row then offsets it.
+        if ($walletInvoice->invoiceable instanceof InvoiceReturn && $this->isFinalRejectedLine($walletInvoice->invoiceable) && $this->finalRejectedShareStaysInClaim($walletInvoice->invoiceable, $landlordParent)) {
+            $landlordAmount = -$this->insuranceAmountCalculatorService->calculateReturnedLandlordRxItemInsuranceAmount($walletInvoice->invoiceable);
+
+            // Cancelling a return on an insurance sale is refused today (InvoiceReturnService::delete()); this branch waits for that feature.
+            if ($walletInvoice->is_return_cancellation_reversal) {
+                $landlordAmount = -$landlordAmount;
+            }
+        }
+
         /** @var WalletInvoiceDTO $dto */
         $dto = WalletInvoiceDTO::fromArray([
-            'amount' => $sync['landlordAmount'],
+            'amount' => $landlordAmount,
             'settled' => false,
             'wallet_id' => $sync['landlordWallet']->id,
             'insurance_statement_id' => $sync['statement']->id,
```

### app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php (+24 -11)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -1,5 +1,7 @@
@@ -106,7 +108,7 @@ public function calculateCommissionFromSimulatedInvoice(Invoice $invoice, array
@@ -245,7 +247,7 @@ public function calculateCommission(Invoice $invoice, float $amount): array
@@ -444,7 +446,7 @@ private function resolveItemPricing(InvoiceItem $invoiceItem): array
@@ -501,14 +503,14 @@ public function createReversalWalletInvoiceForCanceledReturn(InvoiceReturn $invo
@@ -519,7 +521,7 @@ public function createReversalWalletInvoiceForCanceledReturn(InvoiceReturn $invo
@@ -632,7 +634,7 @@ private function calculateRegularMode(float $baseAmount, Invoice $invoice, $comm
@@ -671,7 +673,9 @@ public function updateInvoiceItemAndRecalculate(string $invoiceItemId, array $in
@@ -721,7 +725,8 @@ public function updateInvoiceItemAndRecalculate(string $invoiceItemId, array $in
@@ -757,10 +762,11 @@ public function updateInvoiceItemAndRecalculate(string $invoiceItemId, array $in
@@ -811,7 +817,10 @@ public function recalculateInvoiceItemsInsurance(string $invoiceId): void
@@ -862,6 +871,10 @@ public function recalculateInvoiceItemsInsurance(string $invoiceId): void
@@ -927,7 +940,7 @@ private function calculateItemValues(
```

### app/Services/Tenant/CrudServices/CartService.php (+7 -1)
```diff
diff --git a/app/Services/Tenant/CrudServices/CartService.php b/app/Services/Tenant/CrudServices/CartService.php
index 9c3834eca..7ccd93dd1 100755
--- a/app/Services/Tenant/CrudServices/CartService.php
+++ b/app/Services/Tenant/CrudServices/CartService.php
@@ -138,7 +138,13 @@ public function firstOrCreateCart(string $session_id, $customer_id = null): Mode
             'items' => function ($builder) {
                 $builder->with([
                     'barcode.batch',
-                    'item:id,itemable_type',
+                    'item:id,itemable_type,itemable_id',
+                    // CartItem's consumer_price falls back to the product's consumer price, so it reads item.itemable on every line.
+                    'item.itemable' => function (MorphTo $morphTo) {
+                        $morphTo->constrain([
+                            Product::class => fn ($query) => $query->select(['id', 'consumer_price']),
+                        ]);
+                    },
                     'pharmacyItem.item.itemable' => function (MorphTo $morphTo) {
                         $morphTo->morphWith([
                             Product::class => ['packaging', 'subPackaging', 'dosageForm'],
```

### app/Services/Tenant/CrudServices/InvoiceItemsService.php (+13 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -1,5 +1,7 @@
@@ -63,6 +65,17 @@ public function getOfInvoiceForCommission(string $invoiceId): Collection
```

### app/Services/Tenant/CrudServices/WalletInvoicesService.php (+5 -4)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -268,7 +268,8 @@ public function findManyPayoutActivationTargets(array $ids, array $columns = ['*
@@ -287,14 +288,14 @@ public function markPaidOut(array $ids, Carbon $paidOutAt): void
```

### database/migrations/2026_12_08_110000_add_final_rejected_shares_to_invoice_items_table.php (+44 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,44 @@
```

### tests/Tenant/InsurancePayout/InsuranceFinalRejectItemRaceConditionsTest.php (+657 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,657 @@
@@ -0,0 +1,657 @@
```

### tests/Tenant/InsurancePayout/InsuranceFinalRejectItemTest.php (+2011 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,2011 @@
@@ -0,0 +1,2011 @@
```

### tests/Tenant/Listeners/Wallet/ActivatePendingBalanceTest.php (+3 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -324,6 +324,8 @@ public function test_st20_final_approval_credit_includes_item_with_a_return_regr
@@ -341,7 +343,7 @@ public function test_st20_final_approval_credit_includes_item_with_a_return_regr
```

### tests/Tenant/Traits/FinalRejectsInsuranceItems.php (+197 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,197 @@
```

### tests/Tenant/Traits/InsurancePayoutLifecycle.php (+7 -5)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -439,13 +439,14 @@ protected function sweepPayouts(): void
@@ -456,17 +457,18 @@ protected function openClaim(PaymentType $paymentType = PaymentType::CASH, bool
```

### tests/Unit/Enum/InsuranceItemStatusEnumTest.php (+38 -2)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -116,17 +116,53 @@ public function test_no_status_is_a_legal_predecessor_of_itself(): void
```


## What to return

When you are done, reply with one JSON object and nothing else (a ```json block is fine):

```json
{
  "findings": [ <finding objects as above> ],
  "corrections": [
    {"file": "path of a change-map entry that is wrong or shallow", "what": "the corrected text", "why": "the corrected reason",
     "methods": [{"name": "create()", "does": "..."}], "watch_out": ["the file's full list of watch-out points after your correction"],
     "dropped": ["each point of the map that turned out wrong, in a few words, so it is removed everywhere it appears"]},
    {"route": "a route or screen of the change map", "what_changed": "...", "risk": "high | medium | low", "risk_reason": "...",
     "qc": ["the full list of QC tests for the route after your correction, one per item"]},
    {"summary": "a corrected summary of the whole PR, only when the map's summary is wrong"}
  ],
  "sweep": [{"id": "S1", "ruling": "confirmed | rejected", "note": "why, in a few words"}],
  "flags": [{"file": "path", "line": 120, "why": "the condition that worries you, or what you could not trace"}],
  "not_verified": ["what you could not check and what would settle it"]
}
```

Leave a list empty when there is nothing for it. A clean change has no findings.

## How to write a correction to the change map

- Write the corrected text as the final, correct description, for a reader who never saw the draft. Never write
  about the draft or the earlier text: no "the draft says", "this concern is wrong", "remove the note", "drop QC
  step 5", "no change needed".
- Give the full new list for `watch_out` (an empty list when nothing unusual is left) and for a route's `qc`.
- Put every point the map got wrong in `dropped`, a few words each, so the script takes it out of every place that
  repeats it (the top list, other routes' QC tests). Leave out what you only confirmed: a correction is only for an
  entry that is wrong or shallow.
- Keep it short: one or two sentences for `what`, one for `why`, one sentence per list item.

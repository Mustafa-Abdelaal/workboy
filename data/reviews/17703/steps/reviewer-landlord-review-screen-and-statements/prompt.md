You are reviewing part of a pull request: landlord review screen and statements. Your job is to find what would really go wrong for the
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

- `app/DataTransferObjects/Landlord/WalletInvoiceReview/WalletInvoiceReviewDetailsDTO.php` (changed, +1 -1, kinds: money)
- `app/Enum/InsuranceStatementStatus.php` (changed, +10 -0, kinds: money)
- `app/Enum/LandlordInsuranceInvoiceActions.php` (changed, +5 -0, kinds: money)
- `app/Enum/LandlordPermissionEnum.php` (changed, +1 -0, kinds: auth)
- `app/Http/Controllers/Tenants/RxCreditInsuranceInvoicesController.php` (changed, +1 -1, kinds: money, api)
- `app/Http/Resources/Landlord/Api/V1/WalletInvoiceDetailsResource.php` (changed, +1 -0, kinds: money, api)
- `app/Livewire/Landlord/InsuranceInvoiceReview.php` (changed, +50 -1, kinds: money, livewire)
- `app/Models/Landlord/InsuranceStatement.php` (changed, +8 -0, kinds: money, model)
- `app/Models/Landlord/WalletInvoice.php` (changed, +1 -0, kinds: money, model)
- `app/Policies/Landlord/WalletInvoicePolicy.php` (changed, +8 -0, kinds: money, auth)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php` (new, +292 -0, kinds: money, service)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php` (changed, +15 -12, kinds: money, service)
- `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php` (changed, +218 -50, kinds: money, service)
- `app/Services/Landlord/BusinessServices/WalletInvoiceReview/GetWalletInvoiceReviewDetailsService.php` (changed, +4 -1, kinds: money, service)
- `app/Services/Landlord/CrudServices/InsuranceInvoiceService.php` (changed, +12 -0, kinds: money, service)
- `app/Services/Landlord/CrudServices/InsuranceStatementService.php` (changed, +29 -2, kinds: money, service)
- `app/Services/Landlord/CrudServices/WalletInvoiceService.php` (changed, +11 -2, kinds: money, service)
- `config/landlordPermissionList.php` (changed, +1 -0, kinds: auth, config)
- `database/migrations/landlord/2026_12_08_100000_add_rejected_items_amount_to_wallet_invoices_table.php` (new, +37 -0, kinds: migration)
- `docs/feature/insurance-final-reject-item.md` (new, +107 -0, kinds: other)
- `docs/rules/php-layers.md` (changed, +1 -0, kinds: other)
- `lang/ar/app.php` (changed, +12 -0, kinds: view)
- `lang/en/app.php` (changed, +12 -0, kinds: view)
- `resources/views/livewire/Landlord/insurance-invoice-review.blade.php` (changed, +40 -1, kinds: livewire, view)
- `resources/views/rx-credit-insurance-invoices/index.blade.php` (changed, +8 -2, kinds: view)
- `tests/Landlord/Http/Api/V1/WalletInvoiceReviewApiTest.php` (changed, +28 -1, kinds: test)
- `tests/Landlord/Http/InsuranceStatementControllerTest.php` (changed, +1 -1, kinds: test)
- `tests/Landlord/Http/WalletInvoiceControllerTest.php` (changed, +1 -1, kinds: test)
- `tests/Landlord/Models/InsuranceStatementTest.php` (changed, +1 -1, kinds: test)
- `tests/Landlord/Services/MedicalInsuranceCompanyServiceTest.php` (changed, +1 -1, kinds: test)
- `tests/Landlord/Services/WalletInvoiceServiceZeroClaimFullyReturnedTest.php` (changed, +1 -1, kinds: test)
- `tests/Landlord/StatementChargeBases/CompanyChargeSettingsFormTest.php` (changed, +1 -1, kinds: test)
- `tests/Landlord/StatementChargeBases/SettledStatementChargesTest.php` (changed, +1 -1, kinds: test)
- `tests/Landlord/StatementChargeBases/StatementChargeCalculationTest.php` (changed, +1 -1, kinds: test)
- `tests/Landlord/StatementChargeBases/StatementChargeScreensTest.php` (changed, +1 -1, kinds: test)
- `tests/Support/AssertsMatchingNumbers.php` (renamed, +1 -1, kinds: test)

## Rule files for your files (read them before judging; cite their rule codes)

- `docs/rules/api.md`
- `docs/rules/exemplars.md`
- `docs/rules/frontend-blade-livewire.md`
- `docs/rules/frontend-react.md`
- `docs/rules/general.md`
- `docs/rules/jobs-queues.md`
- `docs/rules/models-queries.md`
- `docs/rules/php-layers.md`
- `docs/rules/schema-migrations.md`
- `docs/rules/security.md`
- `docs/rules/tenancy-sync.md`
- `docs/rules/tests.md`
- `docs/rules/transactions-locking.md`

## Earlier findings on your files (from the review record, with their status)

None.

A finding the owner marked disputed or won't fix is settled: raise it again only if the code there has changed.

## Mechanical candidates on your files (a cheap model found them; the script checked the line exists)

- S1: `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:217` rule Q3: eager load uses bare relation names, not 'relation:fk_id,col' with project columns (line: `$saleReturnRows = $this->walletInvoicesService->findBy('invoiceable_id', $sale->itemReturns->modelKeys(), ['invoiceable.invoiceItem']);`)
- S2: `app/Livewire/Landlord/InsuranceInvoiceReview.php:1170` rule FC3: app() resolves a service inside a Livewire action instead of boot() or method injection (line: `$service = app(FinalRejectInsuranceItemService::class);`)
- S3: `app/Services/Landlord/CrudServices/WalletInvoiceService.php:488` rule Q5: app() used for a dependency instead of constructor injection (line: `$claimLines = app(InsuranceInvoiceService::class)->findBy('wallet_invoice_id', $claim->id);`)
- S11: `database/migrations/landlord/2026_12_08_100000_add_rejected_items_amount_to_wallet_invoices_table.php:21` rule DB5: new column has a default value (line: `$table->decimal('rejected_items_amount', 10, 2)->default(0)->after('amount');`)
- S12: `resources/views/rx-credit-insurance-invoices/index.blade.php:325` rule L18: bare integer literal for a closed action set instead of an enum value (low confidence, JS switch) (line: `case 27:`)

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

### app/DataTransferObjects/Landlord/WalletInvoiceReview/WalletInvoiceReviewDetailsDTO.php (+1 -1)
```diff
diff --git a/app/DataTransferObjects/Landlord/WalletInvoiceReview/WalletInvoiceReviewDetailsDTO.php b/app/DataTransferObjects/Landlord/WalletInvoiceReview/WalletInvoiceReviewDetailsDTO.php
index c1d81c2d0..6ac05f706 100644
--- a/app/DataTransferObjects/Landlord/WalletInvoiceReview/WalletInvoiceReviewDetailsDTO.php
+++ b/app/DataTransferObjects/Landlord/WalletInvoiceReview/WalletInvoiceReviewDetailsDTO.php
@@ -23,7 +23,7 @@ final class WalletInvoiceReviewDetailsDTO
      * @param  WalletInvoiceMatchStatusEnum|null  $matchStatus  as stored now, null when the external review system hasn't reported on the row
      * @param  string|null  $matchNote  the external review system's note on its match report, null when it sent none
      * @param  array{id: string, title: mixed, percentage: float}|null  $insuranceContribution  the patient's coverage tier on the sale and the copay share it carries
-     * @param  array<string, array{id: string, name: mixed, unit_id: ?string, unit: mixed, rx_unit_id: ?string, rx_unit: mixed, units: array<int, array{id: mixed, name: mixed}>, quantity: mixed, rx_quantity: mixed, total_price: mixed, contracted_category_id: ?string, rejected: bool, fully_returned: bool}>  $items  keyed by the sold line's id
+     * @param  array<string, array{id: string, name: mixed, unit_id: ?string, unit: mixed, rx_unit_id: ?string, rx_unit: mixed, units: array<int, array{id: mixed, name: mixed}>, quantity: mixed, rx_quantity: mixed, total_price: mixed, contracted_category_id: ?string, rejected: bool, final_rejected: bool, fully_returned: bool}>  $items  keyed by the sold line's id
      * @param  array<string, list<string>>  $attachments  links that expire, grouped by what each file is (prescription, claim form, ...)
      * @param  Collection<int, WalletInvoiceAction>  $actionsHistory  newest first
      * @param  list<string>  $availableActions
```

### app/Enum/InsuranceStatementStatus.php (+10 -0)
```diff
diff --git a/app/Enum/InsuranceStatementStatus.php b/app/Enum/InsuranceStatementStatus.php
index 420183be4..b2e47c70e 100644
--- a/app/Enum/InsuranceStatementStatus.php
+++ b/app/Enum/InsuranceStatementStatus.php
@@ -9,6 +9,16 @@ enum InsuranceStatementStatus: string
     case PARTIALLY_COLLECTED = 'partially_collected';
     case COLLECTED = 'collected';
 
+    /**
+     * The statuses of a statement the insurance company already paid part or all of. Its claims and figures stay as they were paid against.
+     *
+     * @return list<string>
+     */
+    public static function moneyTakenValues(): array
+    {
+        return [self::PARTIALLY_COLLECTED->value, self::COLLECTED->value];
+    }
+
     /**
      * Get human-readable label for the status.
      */
```

### app/Enum/LandlordInsuranceInvoiceActions.php (+5 -0)
```diff
diff --git a/app/Enum/LandlordInsuranceInvoiceActions.php b/app/Enum/LandlordInsuranceInvoiceActions.php
index a2e1917ea..027ab2efe 100644
--- a/app/Enum/LandlordInsuranceInvoiceActions.php
+++ b/app/Enum/LandlordInsuranceInvoiceActions.php
@@ -1,5 +1,7 @@
 <?php
 
+declare(strict_types=1);
+
 namespace App\Enum;
 
 enum LandlordInsuranceInvoiceActions: int
@@ -49,6 +51,8 @@ enum LandlordInsuranceInvoiceActions: int
 
     case UPDATE_INVOICE_COPAY_CEILING = 26;
 
+    case FINAL_REJECT_ITEM = 27;
+
     public function label(): string
     {
         return match ($this) {
@@ -78,6 +82,7 @@ public function label(): string
             self::UPDATE_PRESCRIPTION_DETAILS => __('app.landlord_insurance_invoice_actions.update_prescription_details'),
             self::UPDATE_ITEM_ALTERNATIVE_DISPENSED => __('app.landlord_insurance_invoice_actions.update_item_alternative_dispensed'),
             self::UPDATE_INVOICE_COPAY_CEILING => __('app.landlord_insurance_invoice_actions.update_invoice_copay_ceiling'),
+            self::FINAL_REJECT_ITEM => __('app.landlord_insurance_invoice_actions.final_reject_item'),
         };
     }
 }
```

### app/Enum/LandlordPermissionEnum.php (+1 -0)
```diff
diff --git a/app/Enum/LandlordPermissionEnum.php b/app/Enum/LandlordPermissionEnum.php
index 8714cdbdc..489169ef1 100644
--- a/app/Enum/LandlordPermissionEnum.php
+++ b/app/Enum/LandlordPermissionEnum.php
@@ -85,6 +85,7 @@ enum LandlordPermissionEnum: string
     case ACCOUNTANT_APPROVAL = 'accountant_approval';
     case REJECT_INSURANCE_INVOICE = 'reject_insurance_invoice';
     case FINAL_REJECT_INSURANCE_INVOICE = 'final_reject_insurance_invoice';
+    case FINAL_REJECT_INSURANCE_INVOICE_ITEM = 'final_reject_insurance_invoice_item';
     case PRINT_INSURANCE_INVOICE = 'print_insurance_invoice';
     case REJECT_INSURANCE_INVOICE_ITEM = 'reject_insurance_invoice_item';
     case UPDATE_INSURANCE_INVOICE_ITEM = 'update_insurance_invoice_item';
```

### app/Http/Controllers/Tenants/RxCreditInsuranceInvoicesController.php (+1 -1)
```diff
diff --git a/app/Http/Controllers/Tenants/RxCreditInsuranceInvoicesController.php b/app/Http/Controllers/Tenants/RxCreditInsuranceInvoicesController.php
index a1c241285..ae6c364a1 100644
--- a/app/Http/Controllers/Tenants/RxCreditInsuranceInvoicesController.php
+++ b/app/Http/Controllers/Tenants/RxCreditInsuranceInvoicesController.php
@@ -59,7 +59,7 @@ public function insuranceApprovalActionsHistory(Request $request, WalletInvoice
             // in case no certain action required get the default ones
             $actionTypes = $action_type
                 ? [$action_type]
-                : [LandlordInsuranceInvoiceActions::REJECT_ITEM->value, LandlordInsuranceInvoiceActions::REJECT->value, LandlordInsuranceInvoiceActions::FINAL_REJECT->value];
+                : [LandlordInsuranceInvoiceActions::REJECT_ITEM->value, LandlordInsuranceInvoiceActions::REJECT->value, LandlordInsuranceInvoiceActions::FINAL_REJECT->value, LandlordInsuranceInvoiceActions::FINAL_REJECT_ITEM->value];
 
             // get landlord wallet invoice
             $landlordWalletInvoice = $this->walletInvoiceService->getWalletInvoiceByTenantWalletInvoiceId(tenantWalletInvoiceId: $wallet_invoice->id, select: ['id']);
```

### app/Http/Resources/Landlord/Api/V1/WalletInvoiceDetailsResource.php (+1 -0)
```diff
diff --git a/app/Http/Resources/Landlord/Api/V1/WalletInvoiceDetailsResource.php b/app/Http/Resources/Landlord/Api/V1/WalletInvoiceDetailsResource.php
index 86102919c..bbfbe2c89 100644
--- a/app/Http/Resources/Landlord/Api/V1/WalletInvoiceDetailsResource.php
+++ b/app/Http/Resources/Landlord/Api/V1/WalletInvoiceDetailsResource.php
@@ -79,6 +79,7 @@ public function toArray(Request $request): array
                 'total_price' => $item['total_price'],
                 'contracted_category_id' => $item['contracted_category_id'],
                 'rejected' => $item['rejected'],
+                'final_rejected' => $item['final_rejected'],
                 'fully_returned' => $item['fully_returned'],
             ], $details->items)),
             'attachments' => $details->attachments,
```

### app/Livewire/Landlord/InsuranceInvoiceReview.php (+50 -1)
```diff
diff --git a/app/Livewire/Landlord/InsuranceInvoiceReview.php b/app/Livewire/Landlord/InsuranceInvoiceReview.php
index c14c7df70..7aaca4c47 100644
--- a/app/Livewire/Landlord/InsuranceInvoiceReview.php
+++ b/app/Livewire/Landlord/InsuranceInvoiceReview.php
@@ -11,6 +11,7 @@
 use App\Enum\LandlordInsuranceInvoiceActions;
 use App\Enum\LandlordInsuranceInvoiceRejectReasons;
 use App\Enum\WalletInvoiceMatchStatusEnum;
+use App\Exceptions\IllegalInsuranceApprovalTransitionException;
 use App\Exceptions\IllegalInsuranceItemTransitionException;
 use App\Exceptions\InvalidActionException;
 use App\Exceptions\NotSupportedByInsurancePayoutPlanException;
@@ -24,6 +25,7 @@
 use App\Models\Tenant\Settings\GeneralSettings;
 use App\Models\Tenant\Settings\SalesInvoiceSetting;
 use App\Models\Tenant\WalletInvoice as TenantWalletInvoice;
+use App\Services\Landlord\BusinessServices\InsuranceInvoices\FinalRejectInsuranceItemService;
 use App\Services\Landlord\BusinessServices\UpdateInsuranceInvoiceService;
 use App\Services\Landlord\BusinessServices\UpdateInvoiceCopayCeilingService;
 use App\Services\Landlord\BusinessServices\WalletInvoiceReview\GetWalletInvoiceReviewDetailsService;
@@ -86,6 +88,9 @@ class InsuranceInvoiceReview extends Component
 
     public array $showRejectNotes = [];
 
+    /** @var list<string> lines whose final reject would change a statement that already took money */
+    public array $finalRejectLockedItemIds = [];
+
     public array $reasons = [];
 
     public ?Tenant $tenant = null;
@@ -187,7 +192,7 @@ public function boot(WalletInvoiceService $walletInvoiceService, MedicalSpecialt
         $this->insuranceInvoiceService = $insuranceInvoiceService;
     }
 
-    public function mount(WalletInvoice $walletInvoice, GetWalletInvoiceReviewDetailsService $detailsService, ?MedicalInsuranceCompany $medicalInsuranceCompany = null): void
+    public function mount(WalletInvoice $walletInvoice, GetWalletInvoiceReviewDetailsService $detailsService, FinalRejectInsuranceItemService $finalRejectInsuranceItemService, ?MedicalInsuranceCompany $medicalInsuranceCompany = null): void
     {
         // ST-10: isTerminal() is the single source of truth for "review UI locked" — using the
         // hardcoded 3-status list this used to be would silently exclude FULLY_RETURNED (a status
@@ -232,6 +237,10 @@ public function mount(WalletInvoice $walletInvoice, GetWalletInvoiceReviewDetail
         $this->matchNote = $details->matchNote;
         $this->mediaItems = collect($details->attachments)->map(fn (array $links, string $collectionName): array => array_map(fn (string $url): array => ['url' => $url, 'collection_name' => $collectionName], $links))->all();
         $this->prepareInvoiceItems($details->items);
+
+        if ((int) $walletInvoice->insurance_approval_status === InsuranceWalletInvoiceStatusEnum::FINAL_APPROVAL->value) {
+            $this->finalRejectLockedItemIds = $finalRejectInsuranceItemService->itemIdsOnStatementsThatTookMoney($walletInvoice, array_map('strval', array_keys($this->invoiceItems)));
+        }
         $this->tenantWalletInvoice = $details->tenantWalletInvoice->toArray();
         $this->loadContractedCategories();
         $this->loadInsuranceContributions($details->tenantWalletInvoice);
@@ -359,6 +368,7 @@ private function prepareInvoiceItems(array $items): void
                 'total_price' => $item['total_price'],
                 'contracted_category_landlord_id' => $item['contracted_category_id'],
                 'rejected_from_insurance' => $item['rejected'],
+                'final_rejected' => $item['final_rejected'],
                 'fully_returned' => $item['fully_returned'],
                 'is_alternative_dispensed' => $this->toYesNoChoice($alternativeDispensedByItem[$itemId] ?? null),
             ];
@@ -1139,6 +1149,45 @@ public function rejectItem(string $itemId, ?string $notes = null, bool $unreject
         $this->originalInvoiceItems[$itemId] = $this->invoiceItems[$itemId];
     }
 
+    /**
+     * Final-reject one approved line after the claim reached Final Approval. The screen is locked at that stage,
+     * so this skips ensureActionsAreAllowed() and checks the claim is still in Final Approval itself.
+     * $reason is the reviewer's own words, shown to the pharmacy in the claim's rejection history.
+     */
+    #[On('finalRejectItem')]
+    public function finalRejectItem(string $itemId, ?string $reason = null): void
+    {
+        abort_if(Gate::denies('finalRejectItem', $this->walletInvoice), 403);
+        abort_if($this->walletInvoice->isReturn(), 403);
+
+        // Re-read the status like ensureActionsAreAllowed(): this component's copy can be stale after another tab acted.
+        $currentStatus = (int) $this->walletInvoice->newQuery()->whereKey($this->walletInvoice->getKey())->value('insurance_approval_status');
+        abort_unless($currentStatus === InsuranceWalletInvoiceStatusEnum::FINAL_APPROVAL->value, 403);
+
+        $reason = trim((string) $reason);
+        validator(['reason' => $reason], ['reason' => ['required', 'string', 'max:1000']], ['reason.required' => __('app.landlord_insurance_invoice_actions.final_reject_item_reason_required')])->validate();
+
+        $service = app(FinalRejectInsuranceItemService::class);
+        abort_unless($service->canFinalReject($this->walletInvoice, $itemId), 403);
+
+        $itemName = (string) ($this->invoiceItems[$itemId]['item_name'] ?? '');
+
+        try {
+            $service->handle($this->walletInvoice, $itemId, $reason);
+        } catch (IllegalInsuranceItemTransitionException|IllegalInsuranceApprovalTransitionException|WalletInvoiceNotReviewableException) {
+            // Another reviewer or the payout got there first under the lock.
+            abort(403);
+        } catch (\Throwable $e) {
+            logger()->error(sprintf('%s: %s on file %s line %s ', __METHOD__, $e->getMessage(), $e->getFile(), $e->getLine()));
+            $this->dispatch('swal:error', ['message' => __('app.landlord_insurance_invoice_actions.final_reject_item_failed')]);
+
+            return;
+        }
+
+        $this->dispatch('swal:success', ['message' => __('app.landlord_insurance_invoice_actions.final_reject_item_success', ['name' => $itemName])]);
+        $this->dispatch('reload-page');
+    }
+
     public function print(string $invoiceId)
     {
         // ensure tenant is loaded
```

### app/Models/Landlord/InsuranceStatement.php (+8 -0)
```diff
diff --git a/app/Models/Landlord/InsuranceStatement.php b/app/Models/Landlord/InsuranceStatement.php
index 41ba6d384..17c74438c 100644
--- a/app/Models/Landlord/InsuranceStatement.php
+++ b/app/Models/Landlord/InsuranceStatement.php
@@ -148,6 +148,14 @@ public function isReadyForReview(): bool
         return $this->status === InsuranceStatementStatus::READY_FOR_REVIEW->value;
     }
 
+    /**
+     * True once the insurance company paid part or all of this statement, so the claims and figures it was paid against stay as they are.
+     */
+    public function hasTakenMoney(): bool
+    {
+        return in_array($this->status, InsuranceStatementStatus::moneyTakenValues(), true);
+    }
+
     /**
      * Check if the statement can be marked as collected.
      */
```

### app/Models/Landlord/WalletInvoice.php (+1 -0)
```diff
diff --git a/app/Models/Landlord/WalletInvoice.php b/app/Models/Landlord/WalletInvoice.php
index 7edde020c..dea4260c4 100644
--- a/app/Models/Landlord/WalletInvoice.php
+++ b/app/Models/Landlord/WalletInvoice.php
@@ -24,6 +24,7 @@ class WalletInvoice extends BaseLandlordUlidModel implements Auditable, HasMedia
 
     protected $fillable = [
         'amount',
+        'rejected_items_amount',
         'settled',
         'wallet_id',
         'insurance_statement_id',
```

### app/Policies/Landlord/WalletInvoicePolicy.php (+8 -0)
```diff
diff --git a/app/Policies/Landlord/WalletInvoicePolicy.php b/app/Policies/Landlord/WalletInvoicePolicy.php
index 8925646cc..1e9440a10 100644
--- a/app/Policies/Landlord/WalletInvoicePolicy.php
+++ b/app/Policies/Landlord/WalletInvoicePolicy.php
@@ -70,4 +70,12 @@ public function updateReviewDetails(User $user, WalletInvoice $model): bool
     {
         return $this->view($user, $model) && $user->hasPermissionTo(LandlordPermissionEnum::UPDATE_INSURANCE_INVOICE_ITEM->value);
     }
+
+    /**
+     * Determine whether the user can final-reject one item line of a claim that reached Final Approval. Its own permission, granted apart from the whole-claim final reject.
+     */
+    public function finalRejectItem(User $user, WalletInvoice $model): bool
+    {
+        return $this->view($user, $model) && $user->hasPermissionTo(LandlordPermissionEnum::FINAL_REJECT_INSURANCE_INVOICE_ITEM->value);
+    }
 }
```

### app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php (+292 -0)
```diff
diff --git a/app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php b/app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php
new file mode 100644
index 000000000..8ff2ea9da
--- /dev/null
+++ b/app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php
@@ -0,0 +1,292 @@
+<?php
+
+declare(strict_types=1);
+
+namespace App\Services\Landlord\BusinessServices\InsuranceInvoices;
+
+use App\Enum\InsuranceItemStatusEnum;
+use App\Enum\InsuranceWalletInvoiceStatusEnum;
+use App\Enum\LandlordInsuranceInvoiceActions;
+use App\Enum\WalletInvoicesExternalTypesEnum;
+use App\Events\Tenants\WalletInvoice\InsuranceItemFinalRejectedFromBalance;
+use App\Exceptions\IllegalInsuranceApprovalTransitionException;
+use App\Exceptions\IllegalInsuranceItemTransitionException;
+use App\Exceptions\WalletInvoiceNotReviewableException;
+use App\Jobs\Landlord\RecalculateInsuranceStatementTotalsJob;
+use App\Models\Landlord\InsuranceStatement;
+use App\Models\Landlord\Tenant;
+use App\Models\Landlord\User;
+use App\Models\Landlord\WalletInvoice;
+use App\Models\Tenant\Invoice;
+use App\Models\Tenant\InvoiceItem;
+use App\Models\Tenant\InvoiceReturn;
+use App\Models\Tenant\Scopes\BelongsToPharmacyScope;
+use App\Models\Tenant\WalletInvoice as TenantWalletInvoice;
+use App\Services\Concerns\RecordsWalletInvoiceActions;
+use App\Services\Landlord\BusinessServices\UpdateInsuranceInvoiceService;
+use App\Services\Landlord\CrudServices\InsuranceInvoiceService;
+use App\Services\Landlord\CrudServices\InsuranceStatementService;
+use App\Services\Landlord\CrudServices\TenantService;
+use App\Services\Landlord\CrudServices\WalletInvoiceService;
+use App\Services\Tenant\BusinessServices\Insurance\InsuranceAmountCalculatorService;
+use App\Services\Tenant\BusinessServices\Insurance\InsuranceItemStatusService;
+use App\Services\Tenant\BusinessServices\WalletInvoice\InsuranceWalletInvoiceService;
+use App\Services\Tenant\CrudServices\InvoiceItemsService;
+use App\Services\Tenant\CrudServices\WalletInvoicesService;
+use Closure;
+use Illuminate\Database\Eloquent\Collection;
+use Illuminate\Database\Eloquent\ModelNotFoundException;
+use Illuminate\Database\Eloquent\Relations\BelongsTo;
+use Illuminate\Database\Eloquent\Relations\MorphOne;
+use Illuminate\Database\Eloquent\SoftDeletingScope;
+use Illuminate\Foundation\Bus\PendingDispatch;
+use Illuminate\Support\Facades\DB;
+
+/**
+ * A landlord reviewer final-rejects one item of a claim at Final Approval. The claim stays Final Approved at a smaller amount and only the item's share moves; when the item is the last
+ * approved one, the whole claim is final-rejected instead. Runs inside the claim's pharmacy and puts the caller's pharmacy back afterwards.
+ */
+class FinalRejectInsuranceItemService
+{
+    use RecordsWalletInvoiceActions;
+
+    public function __construct(
+        private readonly TenantService $tenantService,
+        private readonly WalletInvoicesService $walletInvoicesService,
+        private readonly InvoiceItemsService $invoiceItemsService,
+        private readonly InsuranceItemStatusService $insuranceItemStatusService,
+        private readonly InsuranceWalletInvoiceService $insuranceWalletInvoiceService,
+        private readonly UpdateInsuranceInvoiceService $updateInsuranceInvoiceService,
+        private readonly InsuranceWalletInvoicesActionsService $insuranceWalletInvoicesActionsService,
+        private readonly InsuranceInvoiceService $insuranceInvoiceService,
+        private readonly InsuranceStatementService $insuranceStatementService,
+        private readonly InsuranceAmountCalculatorService $insuranceAmountCalculatorService,
+        private readonly WalletInvoiceService $walletInvoiceService,
+    ) {}
+
+    /**
+     * Whether the item is a line of this claim's sale that has not been rejected, returned or final-rejected yet. Reads only.
+     */
+    public function canFinalReject(WalletInvoice $landlordWalletInvoice, string $invoiceItemId): bool
+    {
+        return $this->inClaimsPharmacy($landlordWalletInvoice, function () use ($landlordWalletInvoice, $invoiceItemId): bool {
+            /** @var TenantWalletInvoice $tenantClaim */
+            $tenantClaim = $this->walletInvoicesService->findById($landlordWalletInvoice->tenant_wallet_invoice_id, ['id', 'invoiceable_id']);
+
+            $item = $this->invoiceItemsService->findOfInvoice($tenantClaim->invoiceable_id, $invoiceItemId);
+
+            return $item !== null
+                && (int) $item->insurance_item_status === InsuranceItemStatusEnum::PENDING->value
+                && ! $this->insuranceItemStatusService->isReturnedLine($item)
+                && ! $this->statementTookMoney($landlordWalletInvoice, $invoiceItemId);
+        });
+    }
+
+    /**
+     * The lines among $invoiceItemIds that a final reject would change on a statement that already took money, for the review page to offer no button on. Reads only.
+     *
+     * @param  list<string>  $invoiceItemIds
+     * @return list<string>
+     */
+    public function itemIdsOnStatementsThatTookMoney(WalletInvoice $landlordWalletInvoice, array $invoiceItemIds): array
+    {
+        return array_values(array_filter($invoiceItemIds, fn (string $invoiceItemId): bool => $this->statementTookMoney($landlordWalletInvoice, $invoiceItemId)));
+    }
+
+    /**
+     * @throws IllegalInsuranceItemTransitionException when the item was rejected, returned or final-rejected by someone else in the meantime
+     * @throws IllegalInsuranceApprovalTransitionException when the claim is no longer at Final Approval
+     * @throws WalletInvoiceNotReviewableException when the item was the last one and the landlord and the pharmacy hold different statuses for the claim
+     */
+    public function handle(WalletInvoice $landlordWalletInvoice, string $invoiceItemId, string $reason): void
+    {
+        $this->inClaimsPharmacy($landlordWalletInvoice, function () use ($landlordWalletInvoice, $invoiceItemId, $reason): void {
+            $tenantConnection = DB::connection('tenant');
+            $landlordConnection = DB::connection('landlord');
+
+            // Applies only to the next transaction on each connection. Changing it while a transaction is already open fails, which is the case in tests and for callers already inside one.
+            if ($tenantConnection->transactionLevel() === 0) {
+                $tenantConnection->statement('SET TRANSACTION ISOLATION LEVEL READ COMMITTED');
+            }
+
+            if ($landlordConnection->transactionLevel() === 0) {
+                $landlordConnection->statement('SET TRANSACTION ISOLATION LEVEL READ COMMITTED');
+            }
+
+            $outcome = $tenantConnection->transaction(fn (): array => $landlordConnection->transaction(fn (): array => $this->finalRejectUnderClaimLock($landlordWalletInvoice, $invoiceItemId, $reason)));
+
+            // The last item went through the whole-claim final reject, which already queued its own statement totals and told the Marketplace
+            if ($outcome['share'] === null) {
+                return;
+            }
+
+            // Built only once nothing can roll back, so a rolled-back action never keeps the job's unique lock
+            if ($landlordWalletInvoice->insurance_statement_id) {
+                $landlordConnection->afterCommit(fn (): PendingDispatch => RecalculateInsuranceStatementTotalsJob::dispatch($landlordWalletInvoice->insurance_statement_id));
+            }
+
+            // The line's returns may sit on other statements; one that already took money keeps its figures
+            $returnStatementIds = array_values(array_diff($outcome['share']['return_statement_ids'], [$landlordWalletInvoice->insurance_statement_id]));
+
+            foreach ($this->insuranceStatementService->getUncollectedIds($returnStatementIds) as $statementId) {
+                $landlordConnection->afterCommit(fn (): PendingDispatch => RecalculateInsuranceStatementTotalsJob::dispatch($statementId));
+            }
+
+            if ($outcome['share']['paid_out'] && $outcome['share']['pharmacy_share'] !== 0.0) {
+                event(new InsuranceItemFinalRejectedFromBalance($outcome['claim'], $outcome['share']['pharmacy_share']));
+            }
+        });
+    }
+
+    /**
+     * Runs inside both transactions with the pharmacy's copy of the claim locked first, the same order as the other money actions on a claim. share is null when the item was the last
+     * approved one and the whole claim was final-rejected.
+     *
+     * @return array{claim: TenantWalletInvoice, share: array{pharmacy_share: float, landlord_share: float, paid_out: bool, return_statement_ids: list<string>}|null}
+     */
+    private function finalRejectUnderClaimLock(WalletInvoice $landlordWalletInvoice, string $invoiceItemId, string $reason): array
+    {
+        /** @var TenantWalletInvoice $tenantClaim */
+        $tenantClaim = $this->walletInvoicesService->findById($landlordWalletInvoice->tenant_wallet_invoice_id, withRelation: [
+            'wallet' => fn (BelongsTo $wallet): BelongsTo => $wallet->withoutGlobalScope(BelongsToPharmacyScope::class),
+            'pharmacy' => fn (BelongsTo $pharmacy): BelongsTo => $pharmacy->withoutGlobalScope(SoftDeletingScope::class),
+            'pharmacy.wallet' => fn (MorphOne $wallet): MorphOne => $wallet->withoutGlobalScope(BelongsToPharmacyScope::class),
+        ], should_lock_for_update: true);
+
+        if ((int) $tenantClaim->insurance_approval_status !== InsuranceWalletInvoiceStatusEnum::FINAL_APPROVAL->value) {
+            throw IllegalInsuranceApprovalTransitionException::forTransition($tenantClaim->id, $tenantClaim->insurance_approval_status, InsuranceWalletInvoiceStatusEnum::FINAL_REJECTED);
+        }
+
+        $item = $this->invoiceItemsService->findOfInvoice($tenantClaim->invoiceable_id, $invoiceItemId) ?? throw (new ModelNotFoundException)->setModel(InvoiceItem::class, [$invoiceItemId]);
+
+        // A line fully returned before this feature can still read as pending
+        if ($this->insuranceItemStatusService->isReturnedLine($item)) {
+            throw IllegalInsuranceItemTransitionException::forTransition($item->id, $item->insurance_item_status, InsuranceItemStatusEnum::FINAL_REJECTED);
+        }
+
+        // The statement could have been paid while the screen was open
+        if ($this->statementTookMoney($landlordWalletInvoice->refresh(), $item->id)) {
+            throw IllegalInsuranceItemTransitionException::forTransition($item->id, $item->insurance_item_status, InsuranceItemStatusEnum::FINAL_REJECTED);
+        }
+
+        // The item is claimed first so a second tab is refused, but flagged only once the claim's final reject has worked out its amount from the lines not yet flagged
+        if ($this->insuranceItemStatusService->isLastApprovedItem($item)) {
+            $this->insuranceItemStatusService->claimItemForFinalReject($item);
+            $this->recordItemFinalReject($landlordWalletInvoice, $item, $reason);
+            $pharmacyShare = $this->lastItemPharmacyShare($tenantClaim, $item);
+            $this->insuranceWalletInvoicesActionsService->finalReject($landlordWalletInvoice, $reason, fromItemFinalReject: true);
+            $this->insuranceItemStatusService->flagItemFinalRejected($item, $pharmacyShare);
+
+            return ['claim' => $tenantClaim, 'share' => null];
+        }
+
+        // Read before the claim's insurance lines are rebuilt, because the rebuild drops the answer of a rejected line
+        $alternativeDispensed = $this->insuranceInvoiceService->getAlternativeDispensedByItem($landlordWalletInvoice->id)[$invoiceItemId] ?? null;
+
+        $this->recordItemFinalReject($landlordWalletInvoice, $item, $reason);
+
+        if ($alternativeDispensed !== null) {
+            $this->recordWalletInvoiceAction($landlordWalletInvoice, LandlordInsuranceInvoiceActions::UPDATE_ITEM_ALTERNATIVE_DISPENSED->value, $this->causerId(), meta: [
+                'item_name' => $item->name,
+                'old_alternative_dispensed' => $alternativeDispensed ? 'Yes' : 'No',
+                'new_alternative_dispensed' => '-',
+            ]);
+        }
+
+        $share = $this->updateInsuranceInvoiceService->update(
+            $landlordWalletInvoice,
+            editSale: fn (): array => $this->insuranceWalletInvoiceService->updateInvoiceItemAndRecalculate($invoiceItemId, ['final_rejected' => true]),
+            finalRejectedItemId: $invoiceItemId,
+        );
+
+        return ['claim' => $tenantClaim, 'share' => $share];
+    }
+
+    /**
+     * What the claim's final reject books into rejected for this line, scaled to its whole quantity. The reject moves the claim row's pending and each return row's own pending
+     * (RejectActivatedBalance runs once per row), so the units still sold are worth the claim's pending plus the pending of every insurance company return row of the sale, synced to
+     * the landlord or not. That includes the rows of a line final-rejected earlier on the item path: the reject still moves them. Only this line's rows give the returned quantity.
+     * Read before the claim is final-rejected and before the line is flagged.
+     */
+    private function lastItemPharmacyShare(TenantWalletInvoice $tenantClaim, InvoiceItem $item): float
+    {
+        /** @var Invoice $sale */
+        $sale = $tenantClaim->invoiceable;
+
+        /** @var Collection<int, TenantWalletInvoice> $saleReturnRows */
+        $saleReturnRows = $this->walletInvoicesService->findBy('invoiceable_id', $sale->itemReturns->modelKeys(), ['invoiceable.invoiceItem']);
+
+        $returnRows = $saleReturnRows
+            ->where('external_type', WalletInvoicesExternalTypesEnum::INSURANCE_COMPANY->value)
+            ->filter(fn (TenantWalletInvoice $returnRow): bool => $returnRow->invoiceable instanceof InvoiceReturn);
+
+        $soldShare = $this->insuranceAmountCalculatorService->calculatePendingInsuranceBalanceAmount($tenantClaim) + $this->insuranceAmountCalculatorService->calculateReturnRowsPending($returnRows);
+
+        $returnedQuantity = $returnRows
+            ->filter(fn (TenantWalletInvoice $returnRow): bool => $returnRow->invoiceable instanceof InvoiceReturn && $returnRow->invoiceable->invoice_item_id === $item->id)
+            ->sum(fn (TenantWalletInvoice $returnRow): float => $this->insuranceAmountCalculatorService->calculateReturnedQuantity($returnRow));
+
+        // The line is never fully returned here (handle() refuses that), so there is always a unit left to scale from
+        return $this->insuranceAmountCalculatorService->scaleShareToWholeLine($soldShare, $item, (float) $returnedQuantity) ?? round($soldShare, 2);
+    }
+
+    /**
+     * Whether the statement holding the claim, or one holding a return row of this line, already took money. The final reject rewrites the claim's amount and zeroes the line's return
+     * rows, so either statement would stop matching the money collected on it. Each landlord return row carries an insurance line naming the sale line it gives back.
+     */
+    private function statementTookMoney(WalletInvoice $landlordWalletInvoice, string $invoiceItemId): bool
+    {
+        $lineReturnRowIds = $this->insuranceInvoiceService->findBy('invoice_item_id', $invoiceItemId)->whereNotNull('invoice_return_id')->pluck('wallet_invoice_id')->all();
+
+        $statementIds = $this->walletInvoiceService->findByIds($lineReturnRowIds, ['id', 'insurance_statement_id'])
+            ->pluck('insurance_statement_id')
+            ->push($landlordWalletInvoice->insurance_statement_id)
+            ->filter()
+            ->unique()
+            ->all();
+
+        /** @var Collection<int, InsuranceStatement> $statements */
+        $statements = $this->insuranceStatementService->findByIds($statementIds, ['id', 'status']);
+
+        return $statements->contains(fn (InsuranceStatement $statement): bool => $statement->hasTakenMoney());
+    }
+
+    /**
+     * The reason sits in the history row's notes, which the pharmacy reads in the claim's rejection history.
+     */
+    private function recordItemFinalReject(WalletInvoice $landlordWalletInvoice, InvoiceItem $item, string $reason): void
+    {
+        $this->recordWalletInvoiceAction($landlordWalletInvoice, LandlordInsuranceInvoiceActions::FINAL_REJECT_ITEM->value, $this->causerId(), $reason, ['item_name' => $item->name]);
+    }
+
+    private function causerId(): ?string
+    {
+        $user = auth()->user();
+
+        return $user instanceof User ? $user->id : null;
+    }
+
+    /**
+     * @template TResult
+     *
+     * @param  Closure(): TResult  $callback
+     * @return TResult
+     */
+    private function inClaimsPharmacy(WalletInvoice $landlordWalletInvoice, Closure $callback): mixed
+    {
+        /** @var Tenant $tenant */
+        $tenant = $this->tenantService->find($landlordWalletInvoice->tenant_id);
+        $originalTenant = Tenant::current();
+
+        try {
+            return $tenant->execute($callback);
+        } finally {
+            // execute() only switches back when the work succeeds, so a refused action would otherwise leave this pharmacy current for the rest of the request
+            if ($originalTenant) {
+                $originalTenant->makeCurrent();
+            } else {
+                Tenant::forgetCurrent();
+            }
+        }
+    }
+}
```

### app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php (+15 -12)
```diff
diff --git a/app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php b/app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php
index d51c2a898..566074172 100755
--- a/app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php
+++ b/app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php
@@ -51,9 +51,12 @@ public function accountantApproval(WalletInvoice $walletInvoice, ?string $notes
         $this->approveAndSync($walletInvoice, InsuranceWalletInvoiceStatusEnum::ACCOUNTANT_APPROVAL, LandlordInsuranceInvoiceActions::ACCOUNTANT_APPROVE, $notes);
     }
 
-    public function finalReject(WalletInvoice $walletInvoice, ?string $notes = null): void
+    /**
+     * $fromItemFinalReject is set when the last item's final reject brings the claim down: the landlord insurance company's wallet balance is then left alone, as on every item final reject.
+     */
+    public function finalReject(WalletInvoice $walletInvoice, ?string $notes = null, bool $fromItemFinalReject = false): void
     {
-        $this->approveAndSync($walletInvoice, InsuranceWalletInvoiceStatusEnum::FINAL_REJECTED, LandlordInsuranceInvoiceActions::FINAL_REJECT, $notes);
+        $this->approveAndSync($walletInvoice, InsuranceWalletInvoiceStatusEnum::FINAL_REJECTED, LandlordInsuranceInvoiceActions::FINAL_REJECT, $notes, $fromItemFinalReject);
     }
 
     /**
@@ -62,7 +65,7 @@ public function finalReject(WalletInvoice $walletInvoice, ?string $notes = null)
      * @throws WalletInvoiceNotReviewableException when the row is a return, which is decided together with its claim, or when the landlord and the pharmacy's copy hold different statuses
      * @throws IllegalInsuranceApprovalTransitionException when the claim's current status can't legally move to the target status
      */
-    public function approveAndSync(WalletInvoice $walletInvoice, InsuranceWalletInvoiceStatusEnum $targetStatus, LandlordInsuranceInvoiceActions $action, ?string $notes = null): void
+    public function approveAndSync(WalletInvoice $walletInvoice, InsuranceWalletInvoiceStatusEnum $targetStatus, LandlordInsuranceInvoiceActions $action, ?string $notes = null, bool $fromItemFinalReject = false): void
     {
         // A return's status follows its claim and is set when the claim is reviewed. The review screens never offer a return, but its page can still be opened by URL, and acting on it there
         // would lock the return's pharmacy row before the landlord rows, while the claim's review locks the landlord rows before it reaches that same return, so the two could deadlock.
@@ -78,7 +81,7 @@ public function approveAndSync(WalletInvoice $walletInvoice, InsuranceWalletInvo
         $originalTenant = Tenant::current();
 
         try {
-            $statementId = $tenant->execute(function () use ($walletInvoice, $approvalStatus, $action, $notes): ?string {
+            $statementId = $tenant->execute(function () use ($walletInvoice, $approvalStatus, $action, $notes, $fromItemFinalReject): ?string {
                 $tenantConnection = DB::connection('tenant');
                 $landlordConnection = DB::connection('landlord');
 
@@ -91,7 +94,7 @@ public function approveAndSync(WalletInvoice $walletInvoice, InsuranceWalletInvo
                     $landlordConnection->statement('SET TRANSACTION ISOLATION LEVEL READ COMMITTED');
                 }
 
-                return $tenantConnection->transaction(fn (): ?string => $landlordConnection->transaction(fn (): ?string => $this->approveAndSyncUnderClaimLock($walletInvoice, $approvalStatus, $action, $notes)));
+                return $tenantConnection->transaction(fn (): ?string => $landlordConnection->transaction(fn (): ?string => $this->approveAndSyncUnderClaimLock($walletInvoice, $approvalStatus, $action, $notes, $fromItemFinalReject)));
             });
         } finally {
             // The switch back to the caller's pharmacy only happens when the work succeeds, so a refused action would otherwise leave this pharmacy current for the rest of the request.
@@ -115,7 +118,7 @@ public function approveAndSync(WalletInvoice $walletInvoice, InsuranceWalletInvo
      *
      * @throws \Throwable
      */
-    private function approveAndSyncUnderClaimLock(WalletInvoice $walletInvoice, string $approvalStatus, LandlordInsuranceInvoiceActions $action, ?string $notes): ?string
+    private function approveAndSyncUnderClaimLock(WalletInvoice $walletInvoice, string $approvalStatus, LandlordInsuranceInvoiceActions $action, ?string $notes, bool $fromItemFinalReject): ?string
     {
         // Same order as the claim's sync from the pharmacy: the pharmacy's copy of the claim is locked first and the landlord is changed after it, so the two take turns instead of deadlocking.
         // The landlord transaction is already open, but it takes no lock before its first statement, so this is still the first lock taken.
@@ -171,7 +174,7 @@ private function approveAndSyncUnderClaimLock(WalletInvoice $walletInvoice, stri
         $this->walletInvoiceService->markFullyReturnedIfOffset($walletInvoice, $returnWalletInvoices);
 
         // The pharmacy follows the status the landlord ended on, last, so no landlord write comes after it.
-        $this->syncToTenant($tenantWalletInvoice, $walletInvoice, (string) $walletInvoice->insurance_approval_status, $returnWalletInvoices);
+        $this->syncToTenant($tenantWalletInvoice, $walletInvoice, (string) $walletInvoice->insurance_approval_status, $returnWalletInvoices, $fromItemFinalReject);
 
         return $walletInvoice->insurance_statement_id;
     }
@@ -230,13 +233,13 @@ private function validateRefusedClick(WalletInvoice $walletInvoice, TenantWallet
      *
      * @throws \Throwable
      */
-    private function syncToTenant(TenantWalletInvoice $tenantWalletInvoice, WalletInvoice $walletInvoice, string $approvalStatus, Collection $returnWalletInvoices): void
+    private function syncToTenant(TenantWalletInvoice $tenantWalletInvoice, WalletInvoice $walletInvoice, string $approvalStatus, Collection $returnWalletInvoices, bool $fromItemFinalReject): void
     {
         // Delegated to the CAS-guarded finalReject()/reject() below rather than writing
         // status here first — that would make the row already equal its target by the
         // time those methods run, defeating their CAS guard.
         if ((int) $approvalStatus === InsuranceWalletInvoiceStatusEnum::FINAL_REJECTED->value) {
-            $this->walletInvoicesService->finalReject($tenantWalletInvoice, $walletInvoice);
+            $this->walletInvoicesService->finalReject($tenantWalletInvoice, $walletInvoice, $fromItemFinalReject);
         } elseif ((int) $approvalStatus === InsuranceWalletInvoiceStatusEnum::REJECTED->value) {
             $this->walletInvoicesService->reject($tenantWalletInvoice, $walletInvoice);
         } else {
@@ -255,7 +258,7 @@ private function syncToTenant(TenantWalletInvoice $tenantWalletInvoice, WalletIn
 
         // Returns still parked at PENDING (parent was mid-review when they synced) settle
         // now that the parent has landed on its resulting status.
-        $this->settleReturnsOnTenant($returnWalletInvoices, (int) $tenantWalletInvoice->insurance_approval_status);
+        $this->settleReturnsOnTenant($returnWalletInvoices, (int) $tenantWalletInvoice->insurance_approval_status, $fromItemFinalReject);
     }
 
     /**
@@ -265,7 +268,7 @@ private function syncToTenant(TenantWalletInvoice $tenantWalletInvoice, WalletIn
      *
      * @param  Collection<int, WalletInvoice>  $returnWalletInvoices  landlord return rows
      */
-    private function settleReturnsOnTenant(Collection $returnWalletInvoices, int $parentStatus): void
+    private function settleReturnsOnTenant(Collection $returnWalletInvoices, int $parentStatus, bool $fromItemFinalReject): void
     {
         if ($returnWalletInvoices->isEmpty()) {
             return;
@@ -296,7 +299,7 @@ private function settleReturnsOnTenant(Collection $returnWalletInvoices, int $pa
             match ($parentStatus) {
                 InsuranceWalletInvoiceStatusEnum::FINAL_APPROVAL->value => $this->walletInvoicesService->finalApproval($tenantReturnWalletInvoice),
                 InsuranceWalletInvoiceStatusEnum::REJECTED->value => $this->walletInvoicesService->reject($tenantReturnWalletInvoice, $landlordReturnWalletInvoice),
-                InsuranceWalletInvoiceStatusEnum::FINAL_REJECTED->value => $this->walletInvoicesService->finalReject($tenantReturnWalletInvoice, $landlordReturnWalletInvoice),
+                InsuranceWalletInvoiceStatusEnum::FINAL_REJECTED->value => $this->walletInvoicesService->finalReject($tenantReturnWalletInvoice, $landlordReturnWalletInvoice, $fromItemFinalReject),
             };
         }
     }
```

### app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php (+218 -50)
```diff
(diff of 336 lines cut: 6 changed places; the first 100 lines, then the hunk headers)
diff --git a/app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php b/app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php
index b518255ce..4a3fe553d 100644
--- a/app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php
+++ b/app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php
@@ -31,8 +31,13 @@ public function __construct(
     /**
      * Brings the landlord claim and both sides' wallets in line with the pharmacy's sale after a reviewer's edit. $editSale makes that edit to the sale first, under the same lock and
      * transactions, so the edit, the new amounts and the wallet moves commit or roll back together. Must run with the claim's pharmacy current.
+     *
+     * $finalRejectedItemId marks the edit as the final reject of that sale line on a Final Approved claim: only the line's share moves, out of pending before payout and out of the paid balance
+     * after it, into the rejected figures, and the landlord insurance company's wallet and the credit eligibility rules are left alone. That share is returned; any other edit returns null.
+     *
+     * @return array{pharmacy_share: float, landlord_share: float, paid_out: bool, return_statement_ids: list<string>}|null
      */
-    public function update(LandlordWalletInvoice $landlordWalletInvoice, bool $ceilingChanged = false, ?Closure $editSale = null): void
+    public function update(LandlordWalletInvoice $landlordWalletInvoice, bool $ceilingChanged = false, ?Closure $editSale = null, ?string $finalRejectedItemId = null): ?array
     {
         $tenantConnection = DB::connection('tenant');
         $landlordConnection = DB::connection('landlord');
@@ -46,70 +51,30 @@ public function update(LandlordWalletInvoice $landlordWalletInvoice, bool $ceili
             $landlordConnection->statement('SET TRANSACTION ISOLATION LEVEL READ COMMITTED');
         }
 
-        $tenantConnection->transaction(function () use ($landlordConnection, $landlordWalletInvoice, $ceilingChanged, $editSale): void {
-            $landlordConnection->transaction(function () use ($landlordWalletInvoice, $ceilingChanged, $editSale): void {
-                $this->updateUnderClaimLock($landlordWalletInvoice, $ceilingChanged, $editSale);
-            });
-        });
+        return $tenantConnection->transaction(fn (): ?array => $landlordConnection->transaction(fn (): ?array => $this->updateUnderClaimLock($landlordWalletInvoice, $ceilingChanged, $editSale, $finalRejectedItemId)));
     }
 
     /**
      * Runs inside both transactions. Everything the money differences are worked out from is read after the claim's lock, so a change another action committed while this one waited
      * is counted once.
+     *
+     * @return array{pharmacy_share: float, landlord_share: float, paid_out: bool, return_statement_ids: list<string>}|null
      */
-    private function updateUnderClaimLock(LandlordWalletInvoice $landlordWalletInvoice, bool $ceilingChanged, ?Closure $editSale): void
+    private function updateUnderClaimLock(LandlordWalletInvoice $landlordWalletInvoice, bool $ceilingChanged, ?Closure $editSale, ?string $finalRejectedItemId): ?array
     {
         // Every money action on one claim locks the pharmacy's copy of the claim first, the same order as the claim's sync from the pharmacy, so a return syncing meanwhile takes its
         // turn instead of each side waiting on a row the other holds. The landlord transaction is already open, but it takes no lock before its first statement.
         $this->walletInvoicesService->find($landlordWalletInvoice->tenant_wallet_invoice_id, ['id'], should_lock_for_update: true, withoutScopes: true);
 
+        $bookedBefore = $finalRejectedItemId ? $this->bookedBeforeItemFinalReject($landlordWalletInvoice, $finalRejectedItemId) : null;
+
         if ($editSale) {
             $editSale();
         }
 
         $landlordWalletInvoice->refresh();
 
-        $tenantWalletInvoice = TenantWalletInvoice::withoutGlobalScopes()
-            ->with([
-                'pharmacy' => fn ($q) => $q->withoutGlobalScopes()->with([
-                    'wallet' => fn ($q) => $q->withoutGlobalScopes(),
-                ]),
-                'wallet' => fn ($q) => $q->withoutGlobalScopes(),
-                'wallet.walletable' => fn ($q) => $q->withoutGlobalScopes(),
-                // A sale invoice and a return have different links, so each loads its own; a return has no items of its own, only its line and the invoice it came from
-                'invoiceable' => fn (MorphTo $morphTo) => $morphTo->withoutGlobalScopes()->morphWith([
-                    Invoice::class => [
-                        'items' => fn ($q) => $q->withoutGlobalScopes()->with([
-                            'contractedCategory' => fn ($q) => $q->withoutGlobalScopes(),
-                            'barcode' => fn ($q) => $q->withoutGlobalScopes(),
-                        ]),
-                        'customer' => fn ($q) => $q->withoutGlobalScopes(),
-                        'insuranceCompany' => fn ($q) => $q->withoutGlobalScopes(),
-                        'insurancePaymentContribution' => fn ($q) => $q->withoutGlobalScopes(),
-                        'itemReturns' => fn ($q) => $q->withoutGlobalScopes()->with([
-                            'invoiceItem' => fn ($q) => $q->withoutGlobalScopes(),
-                            'invoice' => fn ($q) => $q->withoutGlobalScopes()->with([
-                                'items' => fn ($q) => $q->withoutGlobalScopes(),
-                                'customer' => fn ($q) => $q->withoutGlobalScopes(),
-                                'insuranceCompany' => fn ($q) => $q->withoutGlobalScopes(),
-                                'insurancePaymentContribution' => fn ($q) => $q->withoutGlobalScopes(),
-                            ]),
-                        ]),
-                    ],
-                    InvoiceReturn::class => [
-                        'invoiceItem' => fn ($q) => $q->withoutGlobalScopes()->with([
-                            'contractedCategory' => fn ($q) => $q->withoutGlobalScopes(),
-                        ]),
-                        'invoice' => fn ($q) => $q->withoutGlobalScopes()->with([
-                            'items' => fn ($q) => $q->withoutGlobalScopes(),
-                            'customer' => fn ($q) => $q->withoutGlobalScopes(),
-                            'insuranceCompany' => fn ($q) => $q->withoutGlobalScopes(),
-                            'insurancePaymentContribution' => fn ($q) => $q->withoutGlobalScopes(),
-                        ]),
-                    ],
-                ]),
-            ])
-            ->find($landlordWalletInvoice->tenant_wallet_invoice_id);
+        $tenantWalletInvoice = $this->loadTenantClaim($landlordWalletInvoice->tenant_wallet_invoice_id);
 
         if (! $tenantWalletInvoice) {
             throw new \Exception("Tenant Wallet Invoice not found for Landlord Wallet Invoice #{$landlordWalletInvoice->id}");
@@ -154,11 +119,12 @@ private function updateUnderClaimLock(LandlordWalletInvoice $landlordWalletInvoi
         // get old rejecetd balance to subtract from pahrmacy wallet before add new one
         $pharmacyWalletOldRejectedBalance = $tenantWalletInvoice->rejected_balance;
...
@@ -31,8 +31,13 @@ public function __construct(
@@ -46,70 +51,30 @@ public function update(LandlordWalletInvoice $landlordWalletInvoice, bool $ceili
@@ -154,11 +119,12 @@ private function updateUnderClaimLock(LandlordWalletInvoice $landlordWalletInvoi
@@ -170,6 +136,10 @@ private function updateUnderClaimLock(LandlordWalletInvoice $landlordWalletInvoi
@@ -182,6 +152,204 @@ private function updateUnderClaimLock(LandlordWalletInvoice $landlordWalletInvoi
@@ -229,7 +397,7 @@ private function getInsuranceInvoicesData(TenantWalletInvoice $walletInvoice, Ph
```

### app/Services/Landlord/BusinessServices/WalletInvoiceReview/GetWalletInvoiceReviewDetailsService.php (+4 -1)
```diff
diff --git a/app/Services/Landlord/BusinessServices/WalletInvoiceReview/GetWalletInvoiceReviewDetailsService.php b/app/Services/Landlord/BusinessServices/WalletInvoiceReview/GetWalletInvoiceReviewDetailsService.php
index bb19f95c5..20cb13d20 100644
--- a/app/Services/Landlord/BusinessServices/WalletInvoiceReview/GetWalletInvoiceReviewDetailsService.php
+++ b/app/Services/Landlord/BusinessServices/WalletInvoiceReview/GetWalletInvoiceReviewDetailsService.php
@@ -5,6 +5,7 @@
 namespace App\Services\Landlord\BusinessServices\WalletInvoiceReview;
 
 use App\DataTransferObjects\Landlord\WalletInvoiceReview\WalletInvoiceReviewDetailsDTO;
+use App\Enum\InsuranceItemStatusEnum;
 use App\Exceptions\WalletInvoiceNotReviewableException;
 use App\Models\Landlord\Tenant;
 use App\Models\Landlord\Unit;
@@ -150,7 +151,7 @@ private function returnDetails(WalletInvoice $walletInvoice, WalletInvoice $list
     }
 
     /**
-     * @return array{id: string, name: mixed, unit_id: ?string, unit: mixed, rx_unit_id: ?string, rx_unit: mixed, units: array<int, array{id: mixed, name: mixed}>, quantity: mixed, rx_quantity: mixed, total_price: mixed, contracted_category_id: ?string, rejected: bool, fully_returned: bool}
+     * @return array{id: string, name: mixed, unit_id: ?string, unit: mixed, rx_unit_id: ?string, rx_unit: mixed, units: array<int, array{id: mixed, name: mixed}>, quantity: mixed, rx_quantity: mixed, total_price: mixed, contracted_category_id: ?string, rejected: bool, final_rejected: bool, fully_returned: bool}
      */
     private function itemDetails(InvoiceItem $item): array
     {
@@ -167,6 +168,8 @@ private function itemDetails(InvoiceItem $item): array
             'total_price' => $item->total_price,
             'contracted_category_id' => $item->contracted_category_landlord_id,
             'rejected' => (bool) $item->rejected_from_insurance,
+            // Final-rejected after Final Approval, for good, as opposed to a line rejected during review
+            'final_rejected' => (int) $item->insurance_item_status === InsuranceItemStatusEnum::FINAL_REJECTED->value,
             'fully_returned' => $item->returnedQuantityLU() >= $item->originalQuantityLU() && $item->originalQuantityLU() > 0, // todo fix false positive when broken unit
         ];
     }
```

### app/Services/Landlord/CrudServices/InsuranceInvoiceService.php (+12 -0)
```diff
diff --git a/app/Services/Landlord/CrudServices/InsuranceInvoiceService.php b/app/Services/Landlord/CrudServices/InsuranceInvoiceService.php
index e05eac1eb..af775b3a7 100755
--- a/app/Services/Landlord/CrudServices/InsuranceInvoiceService.php
+++ b/app/Services/Landlord/CrudServices/InsuranceInvoiceService.php
@@ -204,6 +204,18 @@ public function getAlternativeDispensedByItem(string $walletInvoiceId): array
         return $this->getQuery()->where('wallet_invoice_id', $walletInvoiceId)->pluck('is_alternative_dispensed', 'invoice_item_id')->all();
     }
 
+    /**
+     * Whether the claim still holds its own sale line for the item, which means the item's share sits in the claim's amount.
+     */
+    public function hasSaleLineForItem(string $walletInvoiceId, string $invoiceItemId): bool
+    {
+        return $this->getQuery()
+            ->where('wallet_invoice_id', $walletInvoiceId)
+            ->where('invoice_item_id', $invoiceItemId)
+            ->whereNull('invoice_return_id')
+            ->exists();
+    }
+
     public function updateAlternativeDispensed(string $walletInvoiceId, string $invoiceItemId, ?bool $isAlternativeDispensed): int
     {
         return $this->getQuery()->where('wallet_invoice_id', $walletInvoiceId)->where('invoice_item_id', $invoiceItemId)->update(['is_alternative_dispensed' => $isAlternativeDispensed]);
```

### app/Services/Landlord/CrudServices/InsuranceStatementService.php (+29 -2)
```diff
diff --git a/app/Services/Landlord/CrudServices/InsuranceStatementService.php b/app/Services/Landlord/CrudServices/InsuranceStatementService.php
index 22dfe718e..cc258699e 100644
--- a/app/Services/Landlord/CrudServices/InsuranceStatementService.php
+++ b/app/Services/Landlord/CrudServices/InsuranceStatementService.php
@@ -1,9 +1,12 @@
 <?php
 
+declare(strict_types=1);
+
 namespace App\Services\Landlord\CrudServices;
 
 use App\Enum\InsuranceStatementStatus;
 use App\Enum\InsuranceWalletInvoiceStatusEnum;
+use App\Jobs\Landlord\RecalculateInsuranceStatementTotalsJob;
 use App\Models\Landlord\Filters\InsuranceStatementFilter;
 use App\Models\Landlord\InsuranceStatement;
 use App\Models\Landlord\MedicalInsuranceCompany;
@@ -13,6 +16,7 @@
 use Illuminate\Database\Eloquent\Builder;
 use Illuminate\Database\QueryException;
 use Illuminate\Database\UniqueConstraintViolationException;
+use Illuminate\Foundation\Bus\PendingDispatch;
 use Illuminate\Support\Collection;
 use Illuminate\Support\Facades\DB;
 
@@ -190,7 +194,12 @@ public function recalculateBalance(InsuranceStatement $statement): InsuranceStat
 
         $statement->approved_balance = $totals->approved_sum ?? 0;
         $statement->pending_balance = $totals->pending_sum ?? 0;
-        $statement->rejected_balance = $totals->rejected_sum ?? 0;
+        // Final-rejected item lines leave an approved claim's amount and sit in rejected_items_amount instead, whatever the claim's status is now (a fully returned claim keeps them).
+        $rejectedItemsSum = $this->walletInvoiceService->getQuery()
+            ->where('insurance_statement_id', $statement->id)
+            ->sum('rejected_items_amount');
+
+        $statement->rejected_balance = ($totals->rejected_sum ?? 0) + $rejectedItemsSum;
 
         // save computed balances (balance is a virtual column based on approved_balance)
         $statement->save();
@@ -292,7 +301,7 @@ public function moveWalletInvoiceToAnotherStatement(
             throw new Exception('Cannot move a fully-returned claim to another statement — it carries no balance in any statement.');
         }
 
-        $amount = $walletInvoice->rx_amount_with_beneficiary_co_payment;
+        $amount = (float) $walletInvoice->rx_amount_with_beneficiary_co_payment;
 
         // Determine which balance column to update
         [$column] = match ($walletInvoice->insurance_approval_status) {
@@ -305,6 +314,8 @@ public function moveWalletInvoiceToAnotherStatement(
             ),
         };
 
+        $oldStatementId = $walletInvoice->insurance_statement_id;
+
         // Update wallet_invoice record first
         $walletInvoice->update([
             'insurance_statement_id' => $insuranceStatementId,
@@ -313,5 +324,21 @@ public function moveWalletInvoiceToAnotherStatement(
         // Use direct increment/decrement queries to reduce locks and transaction time
         $this->getQuery()->where('id', $oldStatement->id)->decrement($column, $amount);
         $this->getQuery()->where('id', $newStatement->id)->increment($column, $amount);
+
+        // The moves above carry only the claim's own amount; the totals job also counts the amount final-rejected items took out of it
+        foreach ([$oldStatementId, $insuranceStatementId] as $statementId) {
+            DB::connection('landlord')->afterCommit(fn (): PendingDispatch => RecalculateInsuranceStatementTotalsJob::dispatch($statementId));
+        }
+    }
+
+    /**
+     * Of the given statements, the ids of those that have not taken money yet, so their totals can still be recalculated.
+     *
+     * @param  list<string>  $statementIds
+     * @return list<string>
+     */
+    public function getUncollectedIds(array $statementIds): array
+    {
+        return $this->getQuery()->whereIn('id', $statementIds)->whereNotIn('status', InsuranceStatementStatus::moneyTakenValues())->pluck('id')->all();
     }
 }
```

### app/Services/Landlord/CrudServices/WalletInvoiceService.php (+11 -2)
```diff
diff --git a/app/Services/Landlord/CrudServices/WalletInvoiceService.php b/app/Services/Landlord/CrudServices/WalletInvoiceService.php
index e8996ba3c..9f2706643 100755
--- a/app/Services/Landlord/CrudServices/WalletInvoiceService.php
+++ b/app/Services/Landlord/CrudServices/WalletInvoiceService.php
@@ -475,7 +475,7 @@ private function isFullyReturned(WalletInvoice $claim, Collection $linkedReturns
 
             // Only the columns the line check reads, because this runs while the claim's status change waits on it.
             $sale->load([
-                'items' => fn (HasMany $items): HasMany => $items->select(['id', 'invoice_id', 'item_landlord_id', 'unit_landlord_id', 'quantity', 'rejected_from_insurance']),
+                'items' => fn (HasMany $items): HasMany => $items->select(['id', 'invoice_id', 'item_landlord_id', 'unit_landlord_id', 'quantity', 'rejected_from_insurance', 'insurance_item_status']),
                 'items.item' => fn (BelongsTo $item): BelongsTo => $item->select(['id', 'itemable_type', 'itemable_id']),
                 'items.item.itemable' => fn (MorphTo $itemable): MorphTo => $itemable->constrain([
                     Product::class => fn (Builder $product): Builder => $product->select(['id', 'packaging_id', 'sub_packaging_id', 'sub_packaging_count', 'dosage_form_id', 'dosage_form_count']),
@@ -483,8 +483,17 @@ private function isFullyReturned(WalletInvoice $claim, Collection $linkedReturns
                 'items.itemReturns' => fn (HasMany $itemReturns): HasMany => $itemReturns->select(['id', 'invoice_item_id', 'unit_landlord_id', 'qty']),
             ]);
 
+            // The claim's own sale lines; its return rows' lines carry an invoice_return_id
+            /** @var Collection<int, InsuranceInvoice> $claimLines */
+            $claimLines = app(InsuranceInvoiceService::class)->findBy('wallet_invoice_id', $claim->id);
+            $itemIdsWithSaleLine = $claimLines
+                ->whereNull('invoice_return_id')
+                ->map(fn (InsuranceInvoice $saleLine): string => (string) $saleLine->invoice_item_id)
+                ->values()
+                ->all();
+
             // Comparing counts is enough only because a return on an insurance sale can't be canceled; once it can, a canceled return and its reversal must be matched one by one.
-            return $sale->areInsuredItemsFullyReturned() && $linkedReturns->count() === app(WalletInvoicesService::class)->countInsuranceReturnClaims($sale->id);
+            return $sale->areInsuredItemsFullyReturned($itemIdsWithSaleLine) && $linkedReturns->count() === app(WalletInvoicesService::class)->countInsuranceReturnClaims($sale->id);
         });
     }
 
```

### config/landlordPermissionList.php (+1 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -79,6 +79,7 @@
```

### database/migrations/landlord/2026_12_08_100000_add_rejected_items_amount_to_wallet_invoices_table.php (+37 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,37 @@
```

### docs/feature/insurance-final-reject-item.md (+107 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,107 @@
```

### docs/rules/php-layers.md (+1 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -100,3 +100,4 @@ ## Shape and configuration (`L`, continued)
```

### lang/ar/app.php (+12 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -3319,6 +3319,7 @@
@@ -3587,6 +3588,17 @@
```

### lang/en/app.php (+12 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -2413,6 +2413,7 @@
@@ -3724,6 +3725,17 @@
```

### resources/views/livewire/Landlord/insurance-invoice-review.blade.php (+40 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -404,13 +404,18 @@ class="scroll-container"
@@ -527,6 +532,19 @@ class="form-control form-control-sm"
@@ -735,6 +753,27 @@ function initServiceDatePicker() {
```

### resources/views/rx-credit-insurance-invoices/index.blade.php (+8 -2)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -236,7 +236,7 @@
@@ -262,7 +262,7 @@
@@ -302,6 +302,11 @@ function formatDate(dateStr) {
@@ -317,6 +322,7 @@ function getActionBadge(action) {
```

### tests/Landlord/Http/Api/V1/WalletInvoiceReviewApiTest.php (+28 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -15,12 +15,13 @@
@@ -354,6 +355,32 @@ public function test_claim_details_show_everything_the_review_page_shows_and_off
```

### tests/Landlord/Http/InsuranceStatementControllerTest.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -8,9 +8,9 @@
```

### tests/Landlord/Http/WalletInvoiceControllerTest.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -22,9 +22,9 @@
```

### tests/Landlord/Models/InsuranceStatementTest.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -6,8 +6,8 @@
```

### tests/Landlord/Services/MedicalInsuranceCompanyServiceTest.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -16,7 +16,7 @@
```

### tests/Landlord/Services/WalletInvoiceServiceZeroClaimFullyReturnedTest.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -30,8 +30,8 @@
```

### tests/Landlord/StatementChargeBases/CompanyChargeSettingsFormTest.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -18,9 +18,9 @@
```

### tests/Landlord/StatementChargeBases/SettledStatementChargesTest.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -12,9 +12,9 @@
```

### tests/Landlord/StatementChargeBases/StatementChargeCalculationTest.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -14,8 +14,8 @@
```

### tests/Landlord/StatementChargeBases/StatementChargeScreensTest.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -18,9 +18,9 @@
```

### tests/Support/AssertsMatchingNumbers.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -2,7 +2,7 @@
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

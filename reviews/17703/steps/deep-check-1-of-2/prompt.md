You are the deep check of a pull request review. Other reviewers have read the change; your job is the part where
mistakes cost the most: every changed place in code that touches money, permissions, landlord-tenant sync or
migrations, every spot a reviewer flagged, and every Critical or Major finding, which you confirm, downgrade or
reject.

You may read anything in the worktree (the current directory) and run read-only git commands. You may not change any
file. The change is `git diff cfd6a3db23f672c22c1d1e070ff5f5436a21f0d8...4f6c76833b54570ecaa436c9ea73c34e7c17f9a9`.

## How to write (every sentence you write is read by the owner)

The owner usually has not read the code. Every line you write must make sense without looking anything up.

- Talk like a normal person. Short, plain words. No filler ("delve", "crucial", "robust", "not just X but Y").
- Keyword first, one fact per sentence, so a skimming eye catches "added event X", "new event is in createOrder()",
  "event does Y". Say who does what. No emojis.
- Never use a bare reference. No chunk numbers, no internal stage or step names, no bare comment-thread ids, no
  labels the reader cannot look up. Rule codes from the repo's rules folder (like `TX3`) are fine: they can be looked up.
- Explain any name you make up, the first time you use it, in one plain sentence.
- Give full context for code: which class and method, what that class and method are responsible for, what the
  specific part does, and why it is wrong. Quote the line when that helps.
- Use the repo's own domain words (from its glossary, CONTEXT.md and code), never a generic synonym (landlord, tenant,
  insurance company, product).
- When money is involved, spell the figures out in plain steps with real numbers.
- Write a class name alone in backticks (`InsuranceInvoiceReview`): the script turns it into a hover link.

Before and after:

- Bad: "Changes createOrder() to also dispatch a new event X that does Y."
  Good: "Added event X in createOrder(). It does Y."
- Bad: "The listener was refactored so that it now recomputes the amount while holding the claim lock."
  Good: "Changed handle() in ActivatePendingBalance. It locks the claim first. Then it recomputes the amount."
- Bad: "Validation of the request is made stricter with respect to the reason field."
  Good: "Reason is now required. An empty reason is refused."

## How to check

This repo has its own review skill: read `.claude/skills/rx-code-review/SKILL.md` first and follow its "Deep check" section. Two exceptions: skip its mechanical sweep, and do not use its output format: return findings in the JSON format below, which carries every field its finding record asks for and a few more.

For each changed place and flag below:
1. List what could break it: the inputs, orders of events and data shapes (quantity above 1, partial operations,
   empty sets, 0% and 100%, nulls on old rows, two users at once, a retried job) under which it could go wrong.
2. Trace it end to end: every caller and every consumer of every value it produces, across files and databases. Read
   the code; do not reason from names.
3. Prove or rule out each case. A case you cannot settle goes in `not_verified` with what would settle it.
4. Check a test covers the risky condition. A risky condition with no test is a finding even when the code is right.

Docs and specs this PR changes are under review too: never treat one as true just because it is committed. Check that the code, the changed docs and specs, and the new or updated tests all match the owner's spec (above) and each other. A mismatch is a finding: say which side looks wrong and why. This comes on top of the normal correctness review, not instead of it.

For each finding to rule on: `confirm` it, `downgrade` it (give the new severity), or `reject` it, and say why in a
sentence the owner can follow.

## The pull request and what it was asked to do

PR 17174: feat(insurance) [17703] |  final reject an item after final approval (DEV) (pivot/stg/17703-final-reject-item-after-final-approval into development, by Ahmed Bakr)

Under review: the branch pivot/stg/17703-final-reject-item-after-final-approval with the latest main merged in; the change is what it adds to main.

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

## The change map

# What changed: feat(insurance) [17703] |  final reject an item after final approval (DEV)

> **Read this first**
> PR 17174, `pivot/stg/17703-final-reject-item-after-final-approval` into development. 77 files, +6089 -271, up to commit `4f6c76833b`.
> Order: routes table, schema, the flows (most important first), file by file, then QC checks written in screen names.
> Drafted by claude-haiku-5-5 from the diff. "(corrected)" means a reviewer or the deep check fixed the entry after reading the code.

**What the PR does:** Adds a final reject for one line of a claim that already passed Final Approval. The line's share leaves pending (or the paid balance, if the payout ran) and goes into rejected figures on both wallets, the claim and the statement. A later return of that line takes back exactly the booked share. Payout activation now locks the claim and recomputes under the lock. The Marketplace sync is queued after commit. This map is from the diff only: no tests were run here, and the open PR comments were not checked.

---

# 1. Routes and screens affected

| # | Screen | Method | URI | Severity | What changed |
|---|--------|--------|-----|----------|--------------|
| 1 | Landlord > Insurance invoice review (Livewire component [`InsuranceInvoiceReview`](# "App\Livewire\Landlord\InsuranceInvoiceReview"), route file not opened) | POST | `Livewire action `finalRejectItem` (sent through the Livewire update endpoint)` | **High** | Added the `finalRejectItem` action. It checks the permission, the claim status and the reason, then calls [`FinalRejectInsuranceItemService`](# "App\Services\Landlord\BusinessServices\InsuranceInvoices\FinalRejectInsuranceItemService"). |
| 2 | Landlord > Rx credit insurance invoices (action history for a claim) | GET | `rx-credit-insurance-invoices/{wallet_invoice}/approval-actions-history/{action_type?}` | **Medium** | Added the new action type to the default history list. The history now includes item final rejects. |
| 3 | Landlord > Rx credit insurance invoices (index list) | GET | `rx-credit-insurance-invoices` | **Low** | Added a badge label and colour for the new action. Changed the action badge text in the index view. |
| 4 | Scheduled insurance payout run (no screen) | CLI | `insurance-payouts:activate (command [`ActivateEligibleInsurancePayouts`](# "App\Console\Commands\ActivateEligibleInsurancePayouts"))` | **High** | Payout activation now locks the claim and recalculates the amount under the lock. A claim whose every line is rejected is stamped paid without moving money. |
| 5 | Customer app > Pharmacy list | GET | `/customer/pharmacies` | **Low** | Changed the list. When the open request has lines, only pharmacies that can fill at least one line are listed. Each one gets a stock block. |
| 6 | Customer app > Add item to order request | POST | `/customer/order-requests/items` | **Low** | Added a stock check. A new line or a higher quantity is refused when the chosen pharmacy, or any serving pharmacy, cannot fill it. |
| 7 | Customer app > Change item quantity on order request | PATCH | `/customer/order-requests/items/{item}` | **Low** | Added the same stock check for a raised quantity. Lowering a quantity is never refused. |

**Look at first**

- `FinalRejectInsuranceItemService.php`: `canFinalReject()` already refuses a statement that took money, but the PR says that refusal is a follow-up.
- `SyncInsuranceWalletBalanceToMarketplace.php`: `$afterCommit = true` also changes the existing wallet-created and return paths.
- `ActivatePendingBalance.php`: The Marketplace copy reads the settled payout amount.
- `2026_12_14_100000_backfill_contracted_rx_commission_rate_on_final_approval_invoice_items.php`: The migration calls live app services.
- `landlordPermissionList.php`: The new permission is listed but not granted to existing roles in this diff.

---

# 2. Schema changes

**Tenant DB, table `invoice_items`:** Adds `final_rejected_pharmacy_share` and `final_rejected_landlord_share` (decimal 10,2, nullable) to the tenant `invoice_items` table. They keep the share booked at the item reject.
`database/migrations/2026_12_08_110000_add_final_rejected_shares_to_invoice_items_table.php` (new, 44 lines)

```php
public function up(): void
{
    // Pre-deploy, additive: the pharmacy's and the landlord's share booked when a line was final-rejected after final approval, scaled to the line's whole quantity.
    // Only such lines carry them, so a later return takes back exactly what was booked.
    if (! Schema::hasColumn('invoice_items', 'final_rejected_pharmacy_share')) {
        Schema::table('invoice_items', function (Blueprint $table): void {
            $table->decimal('final_rejected_pharmacy_share', 10, 2)->nullable()->after('insurance_item_status');
        });
    }

    if (! Schema::hasColumn('invoice_items', 'final_rejected_landlord_share')) {
        Schema::table('invoice_items', function (Blueprint $table): void {
            $table->decimal('final_rejected_landlord_share', 10, 2)->nullable()->after('final_rejected_pharmacy_share');
        });
    }
}
```

**Tenant DB, table `invoice_items`:** Adds `contracted_rx_commission_rate` (decimal 5,2, nullable) to `invoice_items`. It keeps the RX commission rate each line was priced at.
`database/migrations/2026_12_13_100000_add_contracted_rx_commission_rate_to_invoice_items_table.php` (new, 36 lines)

```php
public function up(): void
{
    // Pre-deploy, additive: the insurance company's RX commission rate the line was last priced at. Every pricing writes it; only an item final reject reads it, when it
    // re-prices the other lines of a sub-total-limit claim, so a rate change since then is not booked as a rejection. Lines priced before stay null and take the current rate.
    if (! Schema::hasColumn('invoice_items', 'contracted_rx_commission_rate')) {
        Schema::table('invoice_items', function (Blueprint $table): void {
            $table->decimal('contracted_rx_commission_rate', 5, 2)->nullable()->after('contracted_category_commission_rate');
        });
    }
}
```

**Tenant DB:** Fills `contracted_rx_commission_rate` on lines of claims still at Final Approval. It works the rate back from stored money.
`database/migrations/2026_12_14_100000_backfill_contracted_rx_commission_rate_on_final_approval_invoice_items.php` (new, 60 lines)

```php
public function up(): void
{
    $insuranceWalletInvoiceService = app(InsuranceWalletInvoiceService::class);
    $filled = 0;
    $skipped = 0;

    InvoiceItem::query()
        ->withoutGlobalScopes()
        ->whereNull('contracted_rx_commission_rate')
        ->whereHas('invoice', fn (Builder $invoice): Builder => $invoice->withoutGlobalScopes()
            ->whereHas('insuranceCompany', fn (Builder $company): Builder => $company->withoutGlobalScopes()->whereNotNull('template_insurance_company_id'))
            ->whereHas('walletInvoices', fn (Builder $claim): Builder => $claim->withoutGlobalScopes()->where('insurance_approval_status', InsuranceWalletInvoiceStatusEnum::FINAL_APPROVAL->value)))
        ->with(['invoice' => fn (Relation $invoice): Relation => $invoice->withoutGlobalScopes()->with([
            'insuranceCompany' => fn (Relation $company): Relation => $company->withoutGlobalScopes(),
            'insurancePaymentContribution' => fn (Relation $contribution): Relation => $contribution->withoutGlobalScopes(),
        ])])
        ->chunkById(500, function (Collection $invoiceItems) use ($insuranceWalletInvoiceService, &$filled, &$skipped): void {
            foreach ($invoiceItems as $invoiceItem) {
                $soldRxRate = $insuranceWalletInvoiceService->soldRxRate($invoiceItem);

                if (is_null($soldRxRate)) {
                    $skipped++;

                    continue;
                }

                DB::connection('tenant')->table('invoice_items')->where('id', $invoiceItem->id)->update(['contracted_rx_commission_rate' => $soldRxRate]);
                $filled++;
            }
        });

    if (! app()->runningUnitTests()) {
        logger()->info(sprintf('Sold RX commission rate backfilled: %d lines filled, %d lines left empty.', $filled, $skipped));
    }
}
```

**Landlord DB, table `landlord`:** Adds `rejected_items_amount` (decimal 10,2, default 0) to the landlord `wallet_invoices` table. It holds the share item final rejects took out of an approved claim.
`database/migrations/landlord/2026_12_08_100000_add_rejected_items_amount_to_wallet_invoices_table.php` (new, 37 lines)

```php
public function up(): void
{
    // Pre-deploy, additive: the part of an approved claim's amount that final-rejected item lines took
    // out after final approval. The claim's `amount` keeps only what is still approved.
    // The default of 0 is deliberate: old code keeps inserting claims during the zero-downtime deploy and never writes this column, and increment() on NULL stays NULL.
    if (! Schema::connection('landlord')->hasColumn('wallet_invoices', 'rejected_items_amount')) {
        Schema::connection('landlord')->table('wallet_invoices', function (Blueprint $table): void {
            $table->decimal('rejected_items_amount', 10, 2)->default(0)->after('amount');
        });
    }
}
```

**Watch out**

- Additive and nullable. Lines without a value fall back to their own figures in the calculator.
- Additive. Lines priced before this migration stay empty until the backfill runs.
- The migration calls live app services and models. Any later change to those classes changes what this migration does on a re-run.
- Lines whose rate cannot be read stay empty and take today's rate later. The log line gives the count, so check it on staging.
- Additive and safe to deploy. The default 0 is what keeps old code working during the deploy.

---

# 3. The flows, most important first

1 flow. Each one says how the pieces connect. Method-level detail is in section 4.

## Flow 1. Reviewer final-rejects one line after final approval

1. Entry point. Added `finalRejectItem()` in [`InsuranceInvoiceReview`](# "App\Livewire\Landlord\InsuranceInvoiceReview"). It checks the item permission, that the claim is still at Final Approval, and that the reason is filled in. Then it calls the new service.
2. Service. Added `FinalRejectInsuranceItemService::handle()`, which runs inside the pharmacy's claim lock. It moves the line's status to final rejected and books its share into the rejected figures.
3. Money move, pharmacy side. Changed [`InsuranceWalletInvoicesActionsService`](# "App\Services\Landlord\BusinessServices\InsuranceInvoices\InsuranceWalletInvoicesActionsService") and `UpdateInsuranceInvoiceService::update()`. A paid claim's share comes out of the paid balance. An unpaid claim's share comes out of pending.
4. Money move, landlord side. Changed [`SyncInsuranceWalletInvoiceToLandlordService`](# "App\Services\Tenant\BusinessServices\Insurance\SyncInsuranceWalletInvoiceToLandlordService"). A later return of the line takes back the booked share on both claims and the statement.
5. Marketplace. [`RejectActivatedBalance`](# "App\Listeners\Tenants\Wallet\RejectActivatedBalance") settles the amount before the line is flagged. [`SyncInsuranceWalletBalanceToMarketplace`](# "App\Listeners\Tenants\WalletInvoice\SyncInsuranceWalletBalanceToMarketplace") then reports it, only after commit.

Small supporting changes: New permission in [`LandlordPermissionEnum`](# "App\Enum\LandlordPermissionEnum") and `landlordPermissionList`, a policy method in [`WalletInvoicePolicy`](# "App\Policies\Landlord\WalletInvoicePolicy"), action label in [`LandlordInsuranceInvoiceActions`](# "App\Enum\LandlordInsuranceInvoiceActions"), and lang strings.

## Not part of this feature

- Customer stock check. Added [`PharmacyStockAvailabilityService`](# "App\Services\Landlord\BusinessServices\Customer\OrderRequest\PharmacyStockAvailabilityService") as the one rule for whether a pharmacy can fill an order line. The customer pharmacy list, the add and change item writes, and checkout now use it.
- POS cart speed-up. `CartService::firstOrCreateCart()` now eager-loads only the product's consumer price. It has no link to insurance final reject.

Small supporting changes: Rule doc change in `docs/rules/php-layers.md` (rule L28) and a 2026-12-10 customer feature doc. Both belong on their own branch under CLAUDE.md.

---

# 4. File by file, grouped by flow

Each file: status and size, its folder, then one line per method (Added or Changed), then why and watch-outs.

## Flow 1. Reviewer final-rejects one line after final approval

#### `InsuranceInvoiceReview.php` (changed, +53 -1)
`app/Livewire/Landlord/`

- Added `finalRejectItem()`: Checks permission, the claim's live status and the reason, then calls the service and refuses on a lock conflict.
- Changed `mount()`: Also loads the lines that cannot be final rejected, when the claim is at Final Approval.
- Changed `prepareInvoiceItems()`: Copies the `final_rejected` flag into each line's state.
- **Why:** The reviewer needs a button on the screen.
- **Watch out:** Any Livewire exception other than the three listed is logged and shown as a generic failure. Check that the message is right for a second tab that acted first.

#### `FinalRejectInsuranceItemService.php` (new, 310 lines)
`app/Services/Landlord/BusinessServices/InsuranceInvoices/`

- Added `canFinalReject()`: Says whether the line is still pending, not returned, and its statement has not taken money. Reads only.
- Added `itemIdsOnStatementsThatTookMoney()`: Returns all line ids when the statement took money, so the screen offers no button. Reads only.
- Added `handle()`: Runs the item final reject under the lock and moves the share between buckets.
- **Why:** The owner asked for an item-level final reject on an approved claim, with the wallets and statement kept in step.
- **Watch out:** The file is 310 lines and the diff was cut, so I did not read `handle()` in full; check the bucket moves there first.
- **Watch out:** `canFinalReject()` already refuses a statement that took money. The PR says that refusal is a follow-up, so the scope note and the code disagree.

#### `InsuranceWalletInvoicesActionsService.php` (changed, +34 -17)
`app/Services/Landlord/BusinessServices/InsuranceInvoices/`

- Changed `finalReject()`: Takes a flag that says the claim came from an item final reject.
- Changed `approveAndSync()`: Returns the claim's statement and the statements of its returns, then queues recalculation after commit.
- Changed `approveAndSyncUnderClaimLock()`: Locks the claim, updates the landlord row, then syncs the pharmacy copy.
- **Why:** Returns can sit on other statements, so their totals must be recalculated too.
- **Watch out:** Recalculation for return statements is skipped for any statement that took money. The other paths do the same check, so this is consistent.

#### `UpdateInsuranceInvoiceService.php` (changed, +218 -50)
`app/Services/Landlord/BusinessServices/`

- Changed `update()`: Runs the edit inside both database transactions and returns the item's booked share when it was an item final reject.
- Changed `updateUnderClaimLock()`: Reads the claim's booked figures before the edit, then the figures after it, and works out the moves.
- Added `bookedBeforeItemFinalReject()`: Reads the claim's figures before the line is flagged.
- Added `loadTenantClaim()`: Loads the pharmacy's claim with its sale, returns and line relations.
- **Why:** One place moves the money for any claim edit, so the item reject goes through the same lock.
- **Watch out:** The claim-loading query was moved into `loadTenantClaim()`. Check that nothing else still uses the old inline version.

#### `InsuranceStatementService.php` (changed, +29 -2)
`app/Services/Landlord/CrudServices/`

- Changed `recalculateBalance()`: Adds the claims' `rejected_items_amount` to the statement's rejected balance.
- Changed `moveWalletInvoiceToAnotherStatement()`: Casts the amount to float and queues a totals recalculation for both statements after commit.
- Added `getUncollectedIds()`: Returns the statements that have not taken money yet.
- **Why:** Item final rejects change the rejected figure, so the statement total must include them.
- **Watch out:** `moveWalletInvoiceToAnotherStatement()` queues recalculation for both statements, even ones that already took money. The other paths skip those, so this is inconsistent.

#### `WalletInvoiceService.php` (changed, +11 -2)
`app/Services/Landlord/CrudServices/`

- Changed `isFullyReturned()`: Passes the claim's sale line ids into the invoice's fully-returned check. It also loads each line's status.
- **Why:** A final-rejected line that left the claim must not block the claim being marked fully returned.
- **Watch out:** `isFullyReturned()` calls `app(InsuranceInvoiceService::class)` inline, not through the constructor. This is a service locator; the file has no constructor injection for it.

#### `InsuranceInvoiceService.php` (changed, +12 -0)
`app/Services/Landlord/CrudServices/`

- Added `hasSaleLineForItem()`: Says whether the claim still holds its own sale line for the item. That line means the share is still in the claim's amount.
- **Why:** The return path needs to know where the share sits.

#### `GetWalletInvoiceReviewDetailsService.php` (changed, +4 -1)
`app/Services/Landlord/BusinessServices/WalletInvoiceReview/`

- Changed `itemDetails()`: Adds a `final_rejected` flag. It is true only when the line's status is final rejected.
- **Why:** The screen needs to tell a final reject apart from a review reject.

#### `InsuranceItemStatusService.php` (changed, +69 -6)
`app/Services/Tenant/BusinessServices/Insurance/`

- Added `markItemFinalRejected()`: Changes the line to final rejected and sets its rejected flag.
- Added `claimItemForFinalReject()`: Changes only the status first, so a second tab is refused.
- Added `flagItemFinalRejected()`: Sets the rejected flag and stores the pharmacy share. It runs after the claim has worked out its amount.
- Added `isLastApprovedItem()`: Says whether every other line is already rejected or returned.
- Changed `isReturnedLine()`: Made public. It is true for a returned status or a fully returned line.
- Changed `recomputeItemComposition()`: Counts final rejected lines as rejected.
- **Why:** The status must change before the claim's amount is worked out, and the flag after.
- **Watch out:** The order is status first, flag later. A reorder in a caller would count the line twice or not at all.

#### `InsuranceAmountCalculatorService.php` (changed, +108 -4)
`app/Services/Tenant/BusinessServices/Insurance/`

- Added `calculateReturnRowsPending()`: Adds up the pending amount of the given return rows.
- Added `calculateReturnRowsLandlordAmounts()`: Gives each return row's landlord amount, rounded to 2 decimals.
- Added `calculateFinalRejectedItemPharmacyShare()`: Gives the pharmacy share as the drop in the claim's pending plus the drop in the return rows.
- Added `calculateFinalRejectedItemLandlordShare()`: Gives the landlord share from the claim's amount and the return amounts before and after.
- Added `calculateReturnedQuantity()`: Gives the units a return row gives back. A cancellation reversal counts as minus.
- Added `scaleShareToWholeLine()`: Stretches a share booked for the sold units up to the whole line. Returns null when nothing is left sold.
- Added `calculateReturnedFinalRejectedPharmacyShare()`: Gives back the stored pharmacy share for a returned final rejected line, scaled to the units returned.
- Added `calculateReturnedFinalRejectedLandlordShare()`: Landlord counterpart of the pharmacy share above.
- Changed `calculatePendingInsuranceBalanceAmount()`: Used by the return-row sums. Its formula is not changed in the diff.
- **Why:** The same share must be given back on a return that was taken out on the item reject.
- **Watch out:** `scaleShareToWholeLine()` returns null when every unit was returned. Check that every caller handles null before using the result.
- **Watch out:** Pharmacy and landlord shares come from different formulas. A line can be worth 0 to one side and not the other, so each side is handled on its own.

#### `SyncInsuranceWalletInvoiceToLandlordService.php` (changed, +110 -17)
`app/Services/Tenant/BusinessServices/Insurance/`

- Added `readAmountsUnderClaimLock()`: Reads the return's line again under the lock, then works out the amounts.
- Added `rejectedReturnAmount()`: Gives the amount a return takes back. A final rejected line gives back its stored share. A review-rejected line gives back its own value.
- Changed `reverseReturn()`: For a final rejected line, takes its share off the claim's rejected figure and its statement's rejected figure.
- Changed `landlordWalletInvoiceDTO()`: Gives a final rejected line's return a landlord amount that offsets the claim's share.
- Added `finalRejectedShareStaysInClaim()`: Says whether a sale line still sits on the landlord claim, which means the share is still in its amount.
- **Why:** A return of a final rejected line must give back the same share that the reject booked.
- **Watch out:** `readAmountsUnderClaimLock()` refreshes the return's line after the claim's lock. Check that no other read of the amounts happens before the lock.
- **Watch out:** A cancelled return reverses the sign of its rejected amount. The code says cancellation is refused today, so this branch is not tested live.

#### `InsuranceWalletInvoiceService.php` (changed, +77 -14)
`app/Services/Tenant/BusinessServices/WalletInvoice/`

- Added `soldRxRate()`: Works back the rate a line was sold at, from its stored money, by pricing it at 0% and 100%.
- Added `rxRate()`: Gives the rate to price with. An item final reject keeps the rate the line was last priced at.
- Changed `updateInvoiceItemAndRecalculate()`: Routes the `final_rejected` input to the final reject marker.
- Changed `recalculateInvoiceItemsInsurance()`: With the flag set, re-prices only the lines whose capped part moved.
- Changed `calculateCommission() and calculateItemValues()`: Stores the RX commission rate used on each line.
- **Why:** An item final reject must not re-price the other lines at today's rate.
- **Watch out:** `soldRxRate()` works the rate back out of rounded money, so it can be off by a rounding step. The backfill migration stores its result.

#### `WalletInvoicesService.php` (changed, +5 -4)
`app/Services/Tenant/CrudServices/`

- Changed `finalReject()`: Takes the item flag and passes it on to the landlord final reject event.
- Changed `findManyPayoutActivationTargets()`: Also loads each sale line's returns and catalog product, so the payout can tell a fully returned line.
- **Why:** The payout and the reject listeners need to know the source of the reject.

#### `InvoiceItemsService.php` (changed, +13 -0)
`app/Services/Tenant/CrudServices/`

- Added `findOfInvoice()`: Gives one line of the invoice, whichever pharmacy sold it, or null.
- **Why:** The item reject must find the line from any pharmacy.

#### `ActivatePendingBalance.php` (changed, +44 -4)
`app/Listeners/Tenants/Wallet/`

- Changed `handle()`: Locks the claim, reads the fresh claim, then stamps it paid without moving money when the last line was final rejected. Otherwise it works out the amount under the lock.
- **Why:** The amount must count an item final reject that committed while the payout waited.
- **Watch out:** The payout amount is settled on the event only after both transactions commit. The Marketplace copy is queued from the same event, so check that the queue copy is serialised after this listener runs.
- **Watch out:** The stamp-without-money branch uses the event's claim, not the locked fresh claim. Check that both read the same row.

#### `RejectActivatedBalance.php` (changed, +14 -4)
`app/Listeners/Tenants/Wallet/`

- Changed `handle()`: For an item final reject, reads the paid state from the pharmacy claim and settles the amount before the line is flagged. It skips the landlord balance decrement for item rejects.
- **Why:** An item reject must not lower the landlord insurance company's balance.
- **Watch out:** The paid state comes from the pharmacy claim for item rejects and from the landlord batch for whole-claim rejects. The two can disagree for a moment, as the code comment says.

#### `SyncInsuranceWalletBalanceToMarketplace.php` (changed, +22 -6)
`app/Listeners/Tenants/WalletInvoice/`

- Changed `shouldQueue()`: Skips payouts that already went out and rejects that moved no money. Also accepts the new item event.
- Changed `handle()`: Treats an item final reject as a reversal, using the amount settled by the reject listener.
- **Why:** The Marketplace must hear only about money that really moved.
- **Watch out:** `$afterCommit = true` applies to every event this listener handles, including the existing [`WalletInvoiceCreated`](# "App\Events\Tenants\WalletInvoice\WalletInvoiceCreated") and return events. Those paths now wait for commit too.

#### `InsurancePayoutActivated.php` (changed, +21 -3)
`app/Events/Landlord/WalletInvoice/`

- Added `settleAmount()`: Stores the amount worked out under the lock.
- Added `markAlreadyPaidOut() and isAlreadyPaidOut()`: Record that the claim was already paid, so the Marketplace copy is skipped.
- **Why:** The Marketplace must be told the amount that really moved.
- **Watch out:** The amount was `readonly` and is now mutable. Check that nothing else changes it after the event is built.

#### `LandlordInsuranceWalletInvoiceFinalRejected.php` (changed, +29 -1)
`app/Events/Landlord/WalletInvoice/`

- Added `settle() and getAmount() and isPaidOut()`: Store and read the amount and the paid state, set by the reject listener.
- Added `isFromItemFinalReject()`: Says whether the event came from a last-line item reject.
- **Why:** The Marketplace copy must report the amount that really moved.

#### `InsuranceItemFinalRejectedFromBalance.php` (new, 50 lines)
`app/Events/Tenants/WalletInvoice/`

- Added `__construct()`: Holds the claim and the amount that left the paid balance.
- **Why:** The Marketplace must take back the paid share of a rejected line.
- **Watch out:** `broadcastOn()` returns a placeholder channel named `channel-name`. Check whether the copied pattern is meant to stay.

#### `EventServiceProvider.php` (changed, +4 -0)
`app/Providers/`

- Registers the event-to-listener map.
- **Why:** The new event must reach the Marketplace listener.

#### `Invoice.php` (changed, +8 -2)
`app/Models/Tenant/`

- Changed `areInsuredItemsFullyReturned()`: Now takes the sale line ids. A final rejected line counts only while its share still sits in the claim.
- **Why:** A final rejected line that left the claim must not block a fully returned claim.
- **Watch out:** The method now needs an argument. Any caller that does not pass the list is broken. I only saw the one in [`WalletInvoiceService`](# "App\Services\Landlord\CrudServices\WalletInvoiceService").

#### `InvoiceItem.php` (changed, +4 -2)
`app/Models/Tenant/`

- Tenant sale line model. Adds the stored share columns and the rate column.
- **Why:** Returns need the booked shares and the rate the line was sold at.

#### `InsuranceStatement.php` (changed, +8 -0)
`app/Models/Landlord/`

- Added `hasTakenMoney()`: Says whether the statement is partially collected or collected.
- **Why:** Once money is taken, the statement's figures must not change.

#### `WalletInvoice.php` (changed, +1 -0)
`app/Models/Landlord/`

- Landlord claim model. Adds `rejected_items_amount` to the fillable list.
- **Why:** The new column must be writable.

#### `InsuranceItemStatusEnum.php` (changed, +7 -2)
`app/Enum/`

- Changed `legalPredecessorsOf()`: Final rejected can only follow pending.
- Changed `isTerminal()`: Final rejected is terminal, like returned.
- **Why:** The state machine must allow only the new move.

#### `InsuranceStatementStatus.php` (changed, +10 -0)
`app/Enum/`

- Added `moneyTakenValues()`: Lists the statuses that mean money was taken.
- **Why:** The statement checks need one list.

#### `LandlordInsuranceInvoiceActions.php` (changed, +5 -0)
`app/Enum/`

- Changed `label()`: Gives the new action its translated label.
- **Why:** The history must record the new action.

#### `LandlordPermissionEnum.php` (changed, +1 -0)
`app/Enum/`

- Landlord permission names. Adds the item final reject permission.
- **Why:** The action needs its own permission.

#### `WalletInvoicePolicy.php` (changed, +8 -0)
`app/Policies/Landlord/`

- Added `finalRejectItem()`: Needs view access to the claim and the new permission.
- **Why:** The screen and the action must check the same permission.

#### `WalletInvoiceReviewDetailsDTO.php` (changed, +1 -1)
`app/DataTransferObjects/Landlord/WalletInvoiceReview/`

- Review details data object. The docblock now lists `final_rejected`.
- **Why:** Keeps the docs in step with the shape.

#### `RxCreditInsuranceInvoicesController.php` (changed, +1 -1)
`app/Http/Controllers/Tenants/`

- Changed `insuranceApprovalActionsHistory()`: Adds the item final reject to the default action types.
- **Why:** The history must show the new action.

#### `WalletInvoiceDetailsResource.php` (changed, +1 -0)
`app/Http/Resources/Landlord/Api/V1/`

- Changed `toArray()`: Adds the `final_rejected` flag to each line.
- **Why:** API clients must see the flag.

#### `landlordPermissionList.php` (changed, +1 -0)
`config/`

- Lists the landlord permissions. Adds the new one.
- **Why:** The permission must exist for the roles that need it.
- **Watch out:** Nothing in the diff gives the permission to existing roles. Check whether a seeder or migration does that.

#### `insurance-invoice-review.blade.php` (changed, +40 -1)
`resources/views/livewire/Landlord/`

- Review screen markup. Adds the final reject button and its reason dialog for each line.
- **Why:** The reviewer needs a control on the screen.

#### `index.blade.php` (changed, +8 -2)
`resources/views/rx-credit-insurance-invoices/`

- Claims list. Adds the badge for the new action.
- **Why:** The history needs a label.

#### `app.php` (changed, +14 -0)
`lang/en/`

- English strings for the item final reject, its statuses and messages.
- **Why:** The screen needs its text in English.

#### `app.php` (changed, +14 -0)
`lang/ar/`

- Arabic strings for the item final reject, its statuses and messages.
- **Why:** The screen needs its text in Arabic.

## Not part of this feature

#### `PharmacyStockAvailabilityService.php` (new, 162 lines)
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

- Added `handle()`: Walks serving pharmacies tenant by tenant and stops at the first that can fill the line.
- Added `availableItems()`: Checks that the pharmacy item is active, sold at a price, and holds enough stock.
- Added `pharmacyItems()`: Reads stock for several pharmacies of one tenant in one query.
- Added `fillableItemsByPharmacy()`: Visits one tenant, checks its insurance support, and returns the fillable lines per pharmacy.
- **Why:** The list, the item writes and checkout must agree on one fill rule.
- **Watch out:** A refusal visits every serving tenant, so its wait grows with the number of tenants. The TODO in `handle()` says so.

#### `CalculateOrderRequestCheckoutService.php` (changed, +4 -32)
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

- Changed `pharmacyPrices() and loadAvailability()`: Read stock through the shared service.
- **Why:** One rule for checkout and the list.

#### `CreateOrderRequestItemService.php` (changed, +25 -0)
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

- Added `validateStock()`: Refuses a new line or a higher quantity that no pharmacy can fill.
- **Why:** A line that no pharmacy can fill must not be saved.

#### `UpdateOrderRequestItemService.php` (changed, +24 -0)
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

- Added `validateStock()`: Refuses a raised quantity that no pharmacy can fill. Lowering is never refused.
- **Why:** The same rule as adding a line.

#### `ListServingPharmaciesForCustomerService.php` (changed, +46 -40)
`app/Services/Landlord/BusinessServices/Customer/Pharmacy/`

- Changed `handle()`: Visits each tenant once and attaches the lines each pharmacy can fill.
- Added `requestProducts()`: Loads the request's products, deleted ones included, keyed by masterfile id.
- **Why:** Customers must see only pharmacies that can fill their request.
- **Watch out:** A deleted product's name falls back to its masterfile id, which customers can see.

#### `PharmacyResource.php` (changed, +25 -0)
`app/Http/Resources/Landlord/Api/V1/`

- Added `stock()`: Gives the available and requested line counts and the missing lines.
- **Why:** The customer must see what is missing.
- **Watch out:** Quantities are kept back from the customer, as the design doc says.

#### `CartService.php` (changed, +8 -1)
`app/Services/Tenant/CrudServices/`

- Changed `firstOrCreateCart()`: Also loads each line's product consumer price.
- **Watch out:** This is an unrelated performance change in a feature PR. Consider moving it to its own PR.

#### `customer-pharmacy-stock-validation.md` (new, 87 lines)
`docs/feature/`

- Design doc for the customer stock check. It says the feature is shipped, but it is in this PR.
- **Watch out:** The doc says shipped on 2026-12-10, but the code is in this branch. Fix the status line or move the doc.

#### `php-layers.md` (changed, +1 -0)
`docs/rules/`

- Coding rules for the layers. Adds rule L28 on CrudService reads and where money figures are worked out.
- **Why:** The rule was added while building the amount calculator.
- **Watch out:** This is a general doc change on the feature branch. CLAUDE.md says general docs go in their own branch and PR.

## Other changes

#### `insurance-final-reject-item.md` (new, 115 lines)
`docs/feature/`

- Design doc for this feature. The map did not read its text.

## Tests

| File | Change |
|---|---|
| `tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php` | Changed, +381 -28. (no summary from the change map) |
| `tests/Landlord/Http/Api/V1/CustomerPharmacyListTest.php` | Changed, +54 -0. (no summary from the change map) |
| `tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php` | New, 369 lines. (no summary from the change map) |
| `tests/Landlord/Http/Api/V1/WalletInvoiceReviewApiTest.php` | Changed, +27 -1. (no summary from the change map) |
| `tests/Landlord/Http/InsuranceStatementControllerTest.php` | Changed, +1 -1. (no summary from the change map) |
| `tests/Landlord/Http/WalletInvoiceControllerTest.php` | Changed, +1 -1. (no summary from the change map) |
| `tests/Landlord/Livewire/InsuranceInvoiceReviewPrescriptionDetailsTest.php` | Changed, +2 -1. (no summary from the change map) |
| `tests/Landlord/Models/InsuranceStatementTest.php` | Changed, +1 -1. (no summary from the change map) |
| `tests/Landlord/Services/MedicalInsuranceCompanyServiceTest.php` | Changed, +1 -1. (no summary from the change map) |
| `tests/Landlord/Services/WalletInvoiceServiceZeroClaimFullyReturnedTest.php` | Changed, +1 -1. (no summary from the change map) |
| `tests/Landlord/StatementChargeBases/CompanyChargeSettingsFormTest.php` | Changed, +1 -1. (no summary from the change map) |
| `tests/Landlord/StatementChargeBases/SettledStatementChargesTest.php` | Changed, +1 -1. (no summary from the change map) |
| `tests/Landlord/StatementChargeBases/StatementChargeCalculationTest.php` | Changed, +1 -1. (no summary from the change map) |
| `tests/Landlord/StatementChargeBases/StatementChargeScreensTest.php` | Changed, +1 -1. (no summary from the change map) |
| `tests/Landlord/Traits/CreatesOrderRequests.php` | Changed, +49 -0. (no summary from the change map) |
| `tests/Landlord/Traits/SetsUpCustomerPharmacyPool.php` | Changed, +5 -2. (no summary from the change map) |
| `tests/Landlord/Traits/StocksPharmacyItems.php` | New, 114 lines. (no summary from the change map) |
| `tests/Support/AssertsMatchingNumbers.php` | Renamed, +1 -1. (no summary from the change map) |
| `tests/Tenant/InsurancePayout/InsuranceFinalRejectItemRaceConditionsTest.php` | New, 710 lines. Race tests for the item final reject and the payout lock. |
| `tests/Tenant/InsurancePayout/InsuranceFinalRejectItemTest.php` | New, 2083 lines. Tests for the item final reject, paid and unpaid claims. |
| `tests/Tenant/Listeners/Wallet/ActivatePendingBalanceTest.php` | Changed, +3 -1. (no summary from the change map) |
| `tests/Tenant/Traits/FinalRejectsInsuranceItems.php` | New, 197 lines. (no summary from the change map) |
| `tests/Tenant/Traits/InsurancePayoutClaimActions.php` | Changed, +2 -1. (no summary from the change map) |
| `tests/Tenant/Traits/InsurancePayoutLifecycle.php` | Changed, +7 -5. (no summary from the change map) |
| `tests/Unit/Enum/InsuranceItemStatusEnumTest.php` | Changed, +33 -2. (no summary from the change map) |

**Draft limit:** the diff of 32 large file(s) was cut short for the draft: `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php`, `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php`, `docs/feature/insurance-final-reject-item.md`, `lang/ar/app.php`, `lang/en/app.php`, `resources/views/livewire/Landlord/insurance-invoice-review.blade.php`, `resources/views/rx-credit-insurance-invoices/index.blade.php`, `tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php`, `tests/Landlord/Http/Api/V1/CustomerPharmacyListTest.php`, `tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php`, `tests/Landlord/Http/Api/V1/WalletInvoiceReviewApiTest.php`, `tests/Landlord/Http/InsuranceStatementControllerTest.php`, `tests/Landlord/Http/WalletInvoiceControllerTest.php`, `tests/Landlord/Livewire/InsuranceInvoiceReviewPrescriptionDetailsTest.php`, `tests/Landlord/Models/InsuranceStatementTest.php`, `tests/Landlord/Services/MedicalInsuranceCompanyServiceTest.php`, `tests/Landlord/Services/WalletInvoiceServiceZeroClaimFullyReturnedTest.php`, `tests/Landlord/StatementChargeBases/CompanyChargeSettingsFormTest.php`, `tests/Landlord/StatementChargeBases/SettledStatementChargesTest.php`, `tests/Landlord/StatementChargeBases/StatementChargeCalculationTest.php`. Their entries are less certain.

---

# 5. QC checks, by screen

Written to send to QC as is. Screens are in the same order as the routes table. Tick a box when it passes.

## Landlord > Insurance invoice review (Livewire component `InsuranceInvoiceReview`, route file not opened)

- [ ] **Final reject one line after final approval**
  - **Setup:** A claim is at Final Approval. The user has the Final reject insurance invoice item permission.
  - **Do:** Open the claim review screen. Click the final reject button on one line. Type a reason and confirm.
  - **Expect:** A success message shows the item name. The line shows as final rejected. The claim total goes down by that line's share.
- [ ] **Reason is required**
  - **Setup:** A claim is at Final Approval with the item final reject permission.
  - **Do:** Open the final reject dialog for a line. Leave the reason empty and confirm.
  - **Expect:** The screen refuses the action and asks for a reason. Nothing changes.
- [ ] **No button on a statement that already took money**
  - **Setup:** A claim sits on an insurance statement that is partially collected or collected.
  - **Do:** Open the claim review screen.
  - **Expect:** No final reject button is offered on any line of that claim.

## Landlord > Rx credit insurance invoices (action history for a claim)

- [ ] **History shows the item final reject**
  - **Setup:** A line on a claim was final rejected with a reason.
  - **Do:** Open the approval history for that claim.
  - **Expect:** An entry for the item final reject appears, with the reason, the user and the date.

## Landlord > Rx credit insurance invoices (index list)

- [ ] **Action badge reads correctly**
  - **Setup:** A claim has an item final reject in its history.
  - **Do:** Open the rx credit insurance invoices list.
  - **Expect:** The action badge shows the English label for the item final reject.

## Scheduled insurance payout run (no screen)

- [ ] **Payout after a line was final rejected**
  - **Setup:** A claim at Final Approval with a payout plan that is due. One line was final rejected before the payout date.
  - **Do:** Run the scheduled payout run.
  - **Expect:** The pharmacy receives only the remaining lines' share. The pending balance falls to zero for that claim, with no second deduction.

## Customer app > Pharmacy list

- [ ] **List only pharmacies that can fill the request**
  - **Setup:** An open order request has three lines. One pharmacy holds all three, another holds none.
  - **Do:** Open the pharmacy list in the customer app.
  - **Expect:** Only the pharmacy that holds stock is listed. Its stock block shows 3 of 3 available.

## Customer app > Add item to order request

- [ ] **Refuse a quantity the pharmacy cannot fill**
  - **Setup:** A pharmacy holds 1 large unit of a product.
  - **Do:** Add that product with quantity 2 in the customer app.
  - **Expect:** The app shows the out-of-stock message with the product name. The line is not added.

## Customer app > Change item quantity on order request

- [ ] **Lowering a quantity still works**
  - **Setup:** An open order request has a line of quantity 3, and the pharmacy can fill only 1.
  - **Do:** Change that line to quantity 1.
  - **Expect:** The change saves with no error.


## Rule files (read the ones that match the places you check)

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
- `docs/rules/transactions-locking.md`

## Changed places in money, permission, sync and migration code (check every one, flagged or not)

- `app/DataTransferObjects/Landlord/WalletInvoiceReview/WalletInvoiceReviewDetailsDTO.php:26-26` (money)
- `app/Enum/InsuranceItemStatusEnum.php:3-4` (money)
- `app/Enum/InsuranceItemStatusEnum.php:22-22` (money)
- `app/Enum/InsuranceItemStatusEnum.php:32-32` (money)
- `app/Enum/InsuranceItemStatusEnum.php:35-35` (money)
- `app/Enum/InsuranceItemStatusEnum.php:45-45` (money)
- `app/Enum/InsuranceItemStatusEnum.php:51-51` (money)
- `app/Enum/InsuranceStatementStatus.php:12-21` (money)
- `app/Enum/LandlordInsuranceInvoiceActions.php:3-4` (money, sync)
- `app/Enum/LandlordInsuranceInvoiceActions.php:54-55` (money, sync)
- `app/Enum/LandlordInsuranceInvoiceActions.php:85-85` (money, sync)
- `app/Enum/LandlordPermissionEnum.php:88-88` (auth, high risk, money, sync)
- `app/Events/Landlord/WalletInvoice/InsurancePayoutActivated.php:24-26` (high risk, money)
- `app/Events/Landlord/WalletInvoice/InsurancePayoutActivated.php:28-29` (high risk, money)
- `app/Events/Landlord/WalletInvoice/InsurancePayoutActivated.php:34-34` (high risk, money)
- `app/Events/Landlord/WalletInvoice/InsurancePayoutActivated.php:60-74` (high risk, money)
- `app/Events/Landlord/WalletInvoice/LandlordInsuranceWalletInvoiceFinalRejected.php:3-4` (high risk, money, sync)
- `app/Events/Landlord/WalletInvoice/LandlordInsuranceWalletInvoiceFinalRejected.php:19-23` (high risk, money, sync)
- `app/Events/Landlord/WalletInvoice/LandlordInsuranceWalletInvoiceFinalRejected.php:32-32` (high risk, money, sync)
- `app/Events/Landlord/WalletInvoice/LandlordInsuranceWalletInvoiceFinalRejected.php:59-79` (high risk, money, sync)
- `app/Events/Tenants/WalletInvoice/InsuranceItemFinalRejectedFromBalance.php:1-50` (money)
- `app/Http/Controllers/Tenants/RxCreditInsuranceInvoicesController.php:62-62` (money)
- `app/Http/Resources/Landlord/Api/V1/WalletInvoiceDetailsResource.php:82-82` (money)
- `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:3-4` (high risk, money)
- `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:7-7` (high risk, money)
- `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:10-10` (high risk, money)
- `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:13-13` (high risk, money)
- `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:27-27` (high risk, money)
- `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:43-44` (high risk, money)
- `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:49-50` (high risk, money)
- `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:51-51` (high risk, money)
- `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:55-84` (high risk, money)
- `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:104-108` (high risk, money)
- `app/Listeners/Tenants/Wallet/RejectActivatedBalance.php:3-4` (high risk, money)
- `app/Listeners/Tenants/Wallet/RejectActivatedBalance.php:51-52` (high risk, money)
- `app/Listeners/Tenants/Wallet/RejectActivatedBalance.php:55-56` (high risk, money)
- `app/Listeners/Tenants/Wallet/RejectActivatedBalance.php:59-66` (high risk, money)
- `app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php:3-4` (high risk, money, sync)
- `app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php:14-14` (high risk, money, sync)
- `app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php:37-39` (high risk, money, sync)
- `app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php:52-52` (high risk, money, sync)
- `app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php:63-67` (high risk, money, sync)
- `app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php:70-74` (high risk, money, sync)
- `app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php:85-85` (high risk, money, sync)
- `app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php:93-93` (high risk, money, sync)
- `app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php:96-97` (high risk, money, sync)
- `app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php:107-107` (high risk, money, sync)
- `app/Livewire/Landlord/InsuranceInvoiceReview.php:14-14` (high risk, money)
- `app/Livewire/Landlord/InsuranceInvoiceReview.php:28-28` (high risk, money)
- `app/Livewire/Landlord/InsuranceInvoiceReview.php:81-82` (high risk, money)
- `app/Livewire/Landlord/InsuranceInvoiceReview.php:93-95` (high risk, money)
- `app/Livewire/Landlord/InsuranceInvoiceReview.php:190-190` (high risk, money)
- `app/Livewire/Landlord/InsuranceInvoiceReview.php:195-195` (high risk, money)
- `app/Livewire/Landlord/InsuranceInvoiceReview.php:243-246` (high risk, money)
- `app/Livewire/Landlord/InsuranceInvoiceReview.php:374-374` (high risk, money)
- `app/Livewire/Landlord/InsuranceInvoiceReview.php:1155-1193` (auth, high risk, money)
- `app/Models/Landlord/InsuranceStatement.php:160-167` (money)
- `app/Models/Landlord/WalletInvoice.php:28-28` (money)
- `app/Models/Tenant/Invoice.php:7-7` (money)
- `app/Models/Tenant/Invoice.php:311-312` (money)
- `app/Models/Tenant/Invoice.php:314-314` (money)
- `app/Models/Tenant/Invoice.php:316-319` (money)
- `app/Models/Tenant/InvoiceItem.php:32-33` (money)
- `app/Models/Tenant/InvoiceItem.php:42-42` (money)
- `app/Models/Tenant/InvoiceItem.php:45-45` (money)
- `app/Policies/Landlord/WalletInvoicePolicy.php:73-80` (auth, high risk, money)
- `app/Providers/EventServiceProvider.php:56-56` (money)
- `app/Providers/EventServiceProvider.php:397-399` (money)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php:112-112` (money)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php:222-222` (money)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php:250-250` (money)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php:260-261` (money)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php:183-205` (money)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php:1-162` (money)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php:122-143` (money)
- `app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php:18-18` (money)
- `app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php:27-27` (money)
- `app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php:34-35` (money)
- `app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php:78-78` (money)
- `app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php:83-86` (money)
- `app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php:139-145` (money)
- `app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php:156-158` (money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:1-310` (high risk, money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:24-24` (high risk, money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:43-43` (high risk, money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:56-59` (high risk, money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:61-61` (high risk, money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:70-70` (high risk, money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:86-86` (high risk, money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:99-99` (high risk, money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:112-120` (high risk, money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:126-128` (high risk, money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:132-132` (high risk, money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:149-149` (high risk, money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:188-188` (high risk, money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:190-193` (high risk, money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:250-250` (high risk, money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:256-256` (high risk, money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:275-275` (high risk, money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:285-285` (high risk, money)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:316-316` (high risk, money)
- `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:34-38` (high risk, money)
- `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:40-40` (high risk, money)
- `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:54-54` (high risk, money)
- `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:60-61` (high risk, money)
- `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:63-63` (high risk, money)
- `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:69-70` (high risk, money)
- `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:77-77` (high risk, money)
- `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:122-122` (high risk, money)
- `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:127-127` (high risk, money)
- `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:139-142` (high risk, money)
- `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:155-352` (high risk, money)
- `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:400-400` (high risk, money)

## Spots reviewers flagged

- `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:175`: Open F39 still stands: the last-line path throws when any return row has `payout_eligible_at === null`. I did not check whether old rows are really null in production data.
- `app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php:38`: `$afterCommit = true` now applies to the wallet-created and return events too, not just the new ones. I did not trace whether any caller relies on the job being queued before its transaction commits.
- `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:105`: The Marketplace amount depends on this listener settling the event before the queued listener runs. This holds with Laravel's listener order and `afterCommit`, but I did not run it. The race tests are the evidence.

## Findings to rule on (each has a `ref` number you use in `rulings`)

None.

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

## What to return

When you are done, reply with one JSON object and nothing else (a ```json block is fine):

```json
{
  "rulings": [{"ref": 1, "ruling": "confirm | downgrade | reject", "severity": "the new severity when downgraded", "reason": "why"}],
  "findings": [ <new finding objects the reviewers missed, in the format above> ],
  "corrections": [ <corrections to the change map: {"file", "what", "why", "methods", "watch_out", "dropped"}, {"screen", "what_changed", "risk", "risk_reason", "qc"} or {"summary"}> ],
  "cleared": ["file:lines · why it is safe, one line each"],
  "not_verified": ["what you could not settle and what would settle it"]
}
```

## How to write a correction to the change map

- Write the corrected text as the final, correct description, for a reader who never saw the draft. Never write
  about the draft or the earlier text: no "the draft says", "this concern is wrong", "remove the note", "drop QC
  step 5", "no change needed". Same style as the draft: keyword first ("Added ...", "Changed ..."), one fact per
  sentence, no emojis.
- Give the full new list for `watch_out` (an empty list when nothing unusual is left) and for a route's `qc`. A
  route is named by its `screen` (the same text as in the map). Its `qc` is a list of
  `{"title", "setup", "do", "expect"}` written in screen names and button labels, never method or class names.
- Flows are not corrected here.
- Put every point the map got wrong in `dropped`, a few words each, so the script takes it out of every place that
  repeats it (the top list, other routes' QC tests). Leave out what you only confirmed: a correction is only for an
  entry that is wrong or shallow.
- Keep it short: one or two sentences for `what`, one for `why`, one sentence per list item.

You are reviewing part of a pull request: item final reject flow. Your job is to find what would really go wrong for the
people who use this code, prove it from the code, and write it up so the owner can judge it without opening the code.

You may read anything in the worktree (the current directory) and run read-only git commands. You may not change any
file. The change you review is `git diff cfd6a3db23f672c22c1d1e070ff5f5436a21f0d8...4f6c76833b54570ecaa436c9ea73c34e7c17f9a9`; read one file's change with
`git diff cfd6a3db23f672c22c1d1e070ff5f5436a21f0d8...4f6c76833b54570ecaa436c9ea73c34e7c17f9a9 -- <path>`, and the base version of a line with `git blame` or `git show cfd6a3db23f672c22c1d1e070ff5f5436a21f0d8:<path>`.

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

## How to review

This repo has its own review skill: read `.claude/skills/rx-code-review/SKILL.md` first and follow its checking steps (the questions, the bar for a finding, the deep-check triggers, the severity scale). Two exceptions: skip its mechanical sweep, and do not use its output format: return findings in the JSON format below, which carries every field its finding record asks for and a few more.

- Answer, in this order: does it work (are the routes, permissions, views and calls it adds wired up and reachable)?
  Is it what was asked for (the spec below)? Does it fit how the codebase already does the same thing? Is it in the
  right place?
- A finding names who gets hurt and how, has a `file:line`, and comes with the concrete input or order of events that
  triggers it. Trace before you claim.
- Docs and specs this PR changes are under review too: never treat one as true just because it is committed. Check that the code, the changed docs and specs, and the new or updated tests all match the owner's spec (above) and each other. A mismatch is a finding: say which side looks wrong and why. This comes on top of the normal correctness review, not instead of it.
- Do not run a mechanical style sweep: a separate step did that. Rule on its candidates below instead.
- Where something touches money, permissions, landlord-tenant sync, migrations, concurrency or shared code with many
  callers and you could not trace it to the end, put it in `flags`: a stronger model checks every flag.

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

## The change map (drafted by a smaller model; correct it where it is wrong or shallow)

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


## Your files

- `app/DataTransferObjects/Landlord/WalletInvoiceReview/WalletInvoiceReviewDetailsDTO.php` (changed, +1 -1, kinds: money)
- `app/Enum/InsuranceItemStatusEnum.php` (changed, +7 -2, kinds: money)
- `app/Enum/InsuranceStatementStatus.php` (changed, +10 -0, kinds: money)
- `app/Enum/LandlordInsuranceInvoiceActions.php` (changed, +5 -0, kinds: money)
- `app/Enum/LandlordPermissionEnum.php` (changed, +1 -0, kinds: auth)
- `app/Events/Landlord/WalletInvoice/InsurancePayoutActivated.php` (changed, +21 -3, kinds: money, job)
- `app/Events/Landlord/WalletInvoice/LandlordInsuranceWalletInvoiceFinalRejected.php` (changed, +29 -1, kinds: money, job)
- `app/Events/Tenants/WalletInvoice/InsuranceItemFinalRejectedFromBalance.php` (new, +50 -0, kinds: money, job)
- `app/Http/Controllers/Tenants/RxCreditInsuranceInvoicesController.php` (changed, +1 -1, kinds: money, api)
- `app/Http/Resources/Landlord/Api/V1/WalletInvoiceDetailsResource.php` (changed, +1 -0, kinds: money, api)
- `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php` (changed, +44 -4, kinds: money, job)
- `app/Listeners/Tenants/Wallet/RejectActivatedBalance.php` (changed, +14 -4, kinds: money, job)
- `app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php` (changed, +22 -6, kinds: money, job)
- `app/Livewire/Landlord/InsuranceInvoiceReview.php` (changed, +53 -1, kinds: money, livewire)
- `app/Models/Landlord/InsuranceStatement.php` (changed, +8 -0, kinds: money, model)
- `app/Models/Landlord/WalletInvoice.php` (changed, +1 -0, kinds: money, model)
- `app/Models/Tenant/Invoice.php` (changed, +8 -2, kinds: money, model)
- `app/Models/Tenant/InvoiceItem.php` (changed, +4 -2, kinds: money, model)
- `app/Policies/Landlord/WalletInvoicePolicy.php` (changed, +8 -0, kinds: money, auth)
- `app/Providers/EventServiceProvider.php` (changed, +4 -0, kinds: other)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php` (new, +310 -0, kinds: money, service)
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php` (changed, +34 -17, kinds: money, service)
- `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php` (changed, +218 -50, kinds: money, service)
- `app/Services/Landlord/BusinessServices/WalletInvoiceReview/GetWalletInvoiceReviewDetailsService.php` (changed, +4 -1, kinds: money, service)
- `app/Services/Landlord/CrudServices/InsuranceInvoiceService.php` (changed, +12 -0, kinds: money, service)
- `app/Services/Landlord/CrudServices/InsuranceStatementService.php` (changed, +29 -2, kinds: money, service)
- `app/Services/Landlord/CrudServices/WalletInvoiceService.php` (changed, +11 -2, kinds: money, service)
- `app/Services/Tenant/BusinessServices/Insurance/InsuranceAmountCalculatorService.php` (changed, +108 -4, kinds: money, service)
- `app/Services/Tenant/BusinessServices/Insurance/InsuranceItemStatusService.php` (changed, +69 -6, kinds: money, service)
- `app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php` (changed, +110 -17, kinds: money, service)
- `app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php` (changed, +77 -14, kinds: money, service)
- `app/Services/Tenant/CrudServices/InvoiceItemsService.php` (changed, +13 -0, kinds: money, service)
- `app/Services/Tenant/CrudServices/WalletInvoicesService.php` (changed, +5 -4, kinds: money, service)
- `config/landlordPermissionList.php` (changed, +1 -0, kinds: auth, config)
- `database/migrations/2026_12_08_110000_add_final_rejected_shares_to_invoice_items_table.php` (new, +44 -0, kinds: migration)
- `database/migrations/2026_12_13_100000_add_contracted_rx_commission_rate_to_invoice_items_table.php` (new, +36 -0, kinds: migration)
- `database/migrations/2026_12_14_100000_backfill_contracted_rx_commission_rate_on_final_approval_invoice_items.php` (new, +60 -0, kinds: migration)
- `database/migrations/landlord/2026_12_08_100000_add_rejected_items_amount_to_wallet_invoices_table.php` (new, +37 -0, kinds: migration)
- `docs/feature/insurance-final-reject-item.md` (new, +115 -0, kinds: other)
- `lang/ar/app.php` (changed, +14 -0, kinds: view)
- `lang/en/app.php` (changed, +14 -0, kinds: view)
- `resources/views/livewire/Landlord/insurance-invoice-review.blade.php` (changed, +40 -1, kinds: livewire, view)
- `resources/views/rx-credit-insurance-invoices/index.blade.php` (changed, +8 -2, kinds: view)
- `tests/Landlord/Http/Api/V1/WalletInvoiceReviewApiTest.php` (changed, +27 -1, kinds: test)
- `tests/Landlord/Http/InsuranceStatementControllerTest.php` (changed, +1 -1, kinds: test)
- `tests/Landlord/Http/WalletInvoiceControllerTest.php` (changed, +1 -1, kinds: test)
- `tests/Landlord/Livewire/InsuranceInvoiceReviewPrescriptionDetailsTest.php` (changed, +2 -1, kinds: test)
- `tests/Landlord/Models/InsuranceStatementTest.php` (changed, +1 -1, kinds: test)
- `tests/Landlord/Services/MedicalInsuranceCompanyServiceTest.php` (changed, +1 -1, kinds: test)
- `tests/Landlord/Services/WalletInvoiceServiceZeroClaimFullyReturnedTest.php` (changed, +1 -1, kinds: test)
- `tests/Landlord/StatementChargeBases/CompanyChargeSettingsFormTest.php` (changed, +1 -1, kinds: test)
- `tests/Landlord/StatementChargeBases/SettledStatementChargesTest.php` (changed, +1 -1, kinds: test)
- `tests/Landlord/StatementChargeBases/StatementChargeCalculationTest.php` (changed, +1 -1, kinds: test)
- `tests/Landlord/StatementChargeBases/StatementChargeScreensTest.php` (changed, +1 -1, kinds: test)
- `tests/Support/AssertsMatchingNumbers.php` (renamed, +1 -1, kinds: test)
- `tests/Tenant/InsurancePayout/InsuranceFinalRejectItemRaceConditionsTest.php` (new, +710 -0, kinds: test)
- `tests/Tenant/InsurancePayout/InsuranceFinalRejectItemTest.php` (new, +2083 -0, kinds: test)
- `tests/Tenant/Listeners/Wallet/ActivatePendingBalanceTest.php` (changed, +3 -1, kinds: test)
- `tests/Tenant/Traits/FinalRejectsInsuranceItems.php` (new, +197 -0, kinds: test)
- `tests/Tenant/Traits/InsurancePayoutClaimActions.php` (changed, +2 -1, kinds: test)
- `tests/Tenant/Traits/InsurancePayoutLifecycle.php` (changed, +7 -5, kinds: test)
- `tests/Unit/Enum/InsuranceItemStatusEnumTest.php` (changed, +33 -2, kinds: test)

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

- F29 (fixed, Major): An item final reject can rewrite another line's return row on a statement the insurance company already paid against at `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:237`
- F30 (fixed, Major): An item final reject can rewrite another line's landlord return row that sits on a statement the insurance company already paid at `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:244`
- F31 (fixed, Minor): The feature doc and PR description disagree with the code about claims whose statement has already taken money at `docs/feature/insurance-final-reject-item.md:12`
- F32 (fixed, Minor): The Livewire final reject action pulls its service from the container inside the action at `app/Livewire/Landlord/InsuranceInvoiceReview.php:1170`
- F33 (fixed, Minor): The feature doc and the PR description no longer describe what the latest commits do at `docs/feature/insurance-final-reject-item.md:54`
- F35 (open, Minor): The PR description calls the statement-collected refusal a follow-up, but this PR already ships it at `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:257`
- F38 (open, Minor): Feature doc names the wrong command for how the new landlord permission reaches existing environments at `docs/feature/insurance-final-reject-item.md:23`
- F39 (open, Major): The last line of an older claim can never be final-rejected: return rows synced before late August 2026 look 'not synced' forever at `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:175`
- F40 (open, Major): Returning a final-rejected line reads the claim's statement status without a lock, so a payment saved at the same moment lets rejected_items_amount drop under a paid statement at `app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php:389`
- F41 (open, Minor): Refusals a reviewer hits in normal use show a bare 403 page instead of a message at `app/Livewire/Landlord/InsuranceInvoiceReview.php:1180`
- F42 (open, Minor): The PR description is out of date: it lists the paid-statement refusal as a follow-up and counts one tenant migration at `docs/feature/insurance-final-reject-item.md:21`
- F43 (open, Minor): PR description is out of date: the refusal it calls a follow-up is already in the code, and there are two tenant migrations, not one at `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:257`

A finding the owner marked disputed or won't fix is settled: raise it again only if the code there has changed.

## Mechanical candidates on your files (a cheap model found them; the script checked the line exists)

- S1: `app/Events/Tenants/WalletInvoice/InsuranceItemFinalRejectedFromBalance.php:31` rule G32: method has no explicit return type (line: `public function broadcastOn()`)
- S2: `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:55` rule G32: closure has no explicit return type (line: `DB::connection('landlord')->transaction(function () use ($event, $walletInvoice, $landlordWalletInvoice, $tenantInsuranceCompanyWallet, &$amount, $paidOutAt) {`)
- S3: `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:56` rule G32: closure has no explicit return type (line: `DB::connection('tenant')->transaction(function () use ($event, $walletInvoice, $landlordWalletInvoice, $tenantInsuranceCompanyWallet, &$amount, $paidOutAt) {`)
- S4: `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:74` rule G32: closure parameter $item is not type-hinted (line: `if ((int) $freshClaim->insurance_approval_status === InsuranceWalletInvoiceStatusEnum::FINAL_REJECTED->value && $invoice instanceof Invoice && $invoice->items->every(fn ($item): bool => (bool) $item->`)
- S7: `app/Services/Tenant/CrudServices/WalletInvoicesService.php:279` rule Q3: eager loads use bare relation names with no column projection (line: `Invoice::class => ['items.itemReturns', 'items.item.itemable'],`)
- S8: `app/Services/Tenant/CrudServices/WalletInvoicesService.php:300` rule G32: closure has no explicit return type (line: `DB::connection('tenant')->transaction(function () use ($walletInvoice, $landlordWalletInvoice, $fromItemFinalReject) {`)
- S9: `app/Services/Landlord/CrudServices/WalletInvoiceService.php:492` rule Q5: app() resolves a service inline instead of constructor injection (line: `$claimLines = app(InsuranceInvoiceService::class)->findBy('wallet_invoice_id', $claim->id);`)
- S10: `app/Livewire/Landlord/InsuranceInvoiceReview.php:1176` rule Q6: nested array read without Arr::get() (line: `$itemName = (string) ($this->invoiceItems[$itemId]['item_name'] ?? '');`)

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

### app/Enum/InsuranceItemStatusEnum.php (+7 -2)
```diff
diff --git a/app/Enum/InsuranceItemStatusEnum.php b/app/Enum/InsuranceItemStatusEnum.php
index f9697ebb2..d0c5318cf 100644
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
@@ -38,11 +42,12 @@ public static function legalPredecessorsOf(self $target): array
             self::REJECTED => [self::PENDING],
             self::PENDING => [self::REJECTED],
             self::RETURNED => [self::PENDING, self::REJECTED],
+            self::FINAL_REJECTED => [self::PENDING],
         };
     }
 
     public function isTerminal(): bool
     {
-        return $this === self::RETURNED;
+        return $this === self::RETURNED || $this === self::FINAL_REJECTED;
     }
 }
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

### app/Livewire/Landlord/InsuranceInvoiceReview.php (+53 -1)
```diff
diff --git a/app/Livewire/Landlord/InsuranceInvoiceReview.php b/app/Livewire/Landlord/InsuranceInvoiceReview.php
index b26d90f72..31fc402e7 100644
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
@@ -76,6 +78,8 @@ class InsuranceInvoiceReview extends Component
 
     protected MedicalSpecialtyService $medicalSpecialtyService;
 
+    protected FinalRejectInsuranceItemService $finalRejectInsuranceItemService;
+
     public array $invoiceItems = [];   // editable items
 
     public array $originalInvoiceItems = []; // snapshot for change detection
@@ -86,6 +90,9 @@ class InsuranceInvoiceReview extends Component
 
     public array $showRejectNotes = [];
 
+    /** @var list<string> lines whose final reject would change a statement that already took money */
+    public array $finalRejectLockedItemIds = [];
+
     public array $reasons = [];
 
     public ?Tenant $tenant = null;
@@ -180,11 +187,12 @@ class InsuranceInvoiceReview extends Component
         'updateInsuranceNumber' => 'updateInsuranceNumber',
     ];
 
-    public function boot(WalletInvoiceService $walletInvoiceService, MedicalSpecialtyService $medicalSpecialtyService, InsuranceInvoiceService $insuranceInvoiceService): void
+    public function boot(WalletInvoiceService $walletInvoiceService, MedicalSpecialtyService $medicalSpecialtyService, InsuranceInvoiceService $insuranceInvoiceService, FinalRejectInsuranceItemService $finalRejectInsuranceItemService): void
     {
         $this->walletInvoiceService = $walletInvoiceService;
         $this->medicalSpecialtyService = $medicalSpecialtyService;
         $this->insuranceInvoiceService = $insuranceInvoiceService;
+        $this->finalRejectInsuranceItemService = $finalRejectInsuranceItemService;
     }
 
     public function mount(WalletInvoice $walletInvoice, GetWalletInvoiceReviewDetailsService $detailsService, ?MedicalInsuranceCompany $medicalInsuranceCompany = null): void
@@ -232,6 +240,10 @@ public function mount(WalletInvoice $walletInvoice, GetWalletInvoiceReviewDetail
         $this->matchNote = $details->matchNote;
         $this->mediaItems = collect($details->attachments)->map(fn (array $links, string $collectionName): array => array_map(fn (string $url): array => ['url' => $url, 'collection_name' => $collectionName], $links))->all();
         $this->prepareInvoiceItems($details->items);
+
+        if ((int) $walletInvoice->insurance_approval_status === InsuranceWalletInvoiceStatusEnum::FINAL_APPROVAL->value) {
+            $this->finalRejectLockedItemIds = $this->finalRejectInsuranceItemService->itemIdsOnStatementsThatTookMoney($walletInvoice, array_map('strval', array_keys($this->invoiceItems)));
+        }
         $this->tenantWalletInvoice = $details->tenantWalletInvoice->toArray();
         $this->loadContractedCategories();
         $this->loadInsuranceContributions($details->tenantWalletInvoice);
@@ -359,6 +371,7 @@ private function prepareInvoiceItems(array $items): void
                 'total_price' => $item['total_price'],
                 'contracted_category_landlord_id' => $item['contracted_category_id'],
                 'rejected_from_insurance' => $item['rejected'],
+                'final_rejected' => $item['final_rejected'],
                 'fully_returned' => $item['fully_returned'],
                 'is_alternative_dispensed' => $this->toYesNoChoice($alternativeDispensedByItem[$itemId] ?? null),
             ];
@@ -1139,6 +1152,45 @@ public function rejectItem(string $itemId, ?string $notes = null, bool $unreject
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
+        $service = $this->finalRejectInsuranceItemService;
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
index 1f4fb7594..107df20e8 100644
--- a/app/Models/Landlord/InsuranceStatement.php
+++ b/app/Models/Landlord/InsuranceStatement.php
@@ -157,6 +157,14 @@ public function isReadyForReview(): bool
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
index 5574b4d29..9d94cba93 100644
--- a/app/Models/Landlord/WalletInvoice.php
+++ b/app/Models/Landlord/WalletInvoice.php
@@ -25,6 +25,7 @@ class WalletInvoice extends BaseLandlordUlidModel implements Auditable, HasMedia
 
     protected $fillable = [
         'amount',
+        'rejected_items_amount',
         'settled',
         'wallet_id',
         'insurance_statement_id',
```

### app/Models/Tenant/Invoice.php (+8 -2)
```diff
diff --git a/app/Models/Tenant/Invoice.php b/app/Models/Tenant/Invoice.php
index d14c68ae1..aa82af162 100644
--- a/app/Models/Tenant/Invoice.php
+++ b/app/Models/Tenant/Invoice.php
@@ -4,6 +4,7 @@
 
 namespace App\Models\Tenant;
 
+use App\Enum\InsuranceItemStatusEnum;
 use App\Enum\InvoiceStatusEnum;
 use App\Enum\InvoiceType;
 use App\Enum\PaymentType;
@@ -307,10 +308,15 @@ public function isOrderSource(): bool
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

### app/Models/Tenant/InvoiceItem.php (+4 -2)
```diff
diff --git a/app/Models/Tenant/InvoiceItem.php b/app/Models/Tenant/InvoiceItem.php
index 4527c40a9..6430fd1c9 100644
--- a/app/Models/Tenant/InvoiceItem.php
+++ b/app/Models/Tenant/InvoiceItem.php
@@ -29,6 +29,8 @@
  * @property bool $received_as_e_invoice
  * @property string|null $barcode_id
  * @property bool $rejected_from_insurance
+ * @property string|null $final_rejected_pharmacy_share
+ * @property string|null $final_rejected_landlord_share
  */
 class InvoiceItem extends BaseTenantUlidModel
 {
@@ -37,10 +39,10 @@ class InvoiceItem extends BaseTenantUlidModel
 
     protected $fillable = [
         'name', 'quantity', 'discount', 'discount_type', 'price', 'total_price', 'invoice_id', 'item_landlord_id', 'original_consumer_price', 'dosage_form_count', 'sub_packaging_count',
-        'unit_landlord_id', 'barcode_id', 'pharmacy_id', 'qty_in_large_unit', 'contracted_category_commission_rate', 'contracted_category_id',
+        'unit_landlord_id', 'barcode_id', 'pharmacy_id', 'qty_in_large_unit', 'contracted_category_commission_rate', 'contracted_rx_commission_rate', 'contracted_category_id',
         'insurance_co_payment', 'insurance_commission', 'received_as_e_invoice', 'tax', 'rx_insurance_co_payment', 'rx_insurance_commission', 'insurance_profit', 'insurance_profit_percentage',
         'wac', 'profit_margin', 'rejected_from_insurance', 'rx_quantity', 'rx_unit_landlord_id', 'invoice_discount', 'contracted_category_landlord_id', 'capped_amount',
-        'insurance_item_status',
+        'insurance_item_status', 'final_rejected_pharmacy_share', 'final_rejected_landlord_share',
     ];
 
     /**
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

### app/Providers/EventServiceProvider.php (+4 -0)
```diff
diff --git a/app/Providers/EventServiceProvider.php b/app/Providers/EventServiceProvider.php
index 3ca2b7168..b58e9a705 100644
--- a/app/Providers/EventServiceProvider.php
+++ b/app/Providers/EventServiceProvider.php
@@ -53,6 +53,7 @@
 use App\Events\Tenants\TransferOrder\TransferOrderStatusChanged;
 use App\Events\Tenants\Trip\TripCreated;
 use App\Events\Tenants\Vendor\VendorCreatedFromTenant;
+use App\Events\Tenants\WalletInvoice\InsuranceItemFinalRejectedFromBalance;
 use App\Events\Tenants\WalletInvoice\InsuranceReturnDeductedFromBalance;
 use App\Events\Tenants\WalletInvoice\WalletInvoiceCreated;
 use App\Events\Tenants\WalletInvoice\WalletInvoiceSettled;
@@ -393,6 +394,9 @@ class EventServiceProvider extends ServiceProvider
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

### app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php (+310 -0)
```diff
(diff of 316 lines cut: 1 changed places; the first 100 lines, then the hunk headers)
diff --git a/app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php b/app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php
new file mode 100644
index 000000000..b6300f118
--- /dev/null
+++ b/app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php
@@ -0,0 +1,310 @@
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
+                && ! $this->statementTookMoney($landlordWalletInvoice);
+        });
+    }
+
+    /**
+     * The lines among $invoiceItemIds that a final reject would change on a statement that already took money, for the review page to offer no button on. Any line's reject can
+     * re-price every return row of the claim, so it is all of them or none. Reads only.
+     *
+     * @param  list<string>  $invoiceItemIds
+     * @return list<string>
+     */
+    public function itemIdsOnStatementsThatTookMoney(WalletInvoice $landlordWalletInvoice, array $invoiceItemIds): array
+    {
+        return $this->statementTookMoney($landlordWalletInvoice) ? $invoiceItemIds : [];
...
@@ -0,0 +1,310 @@
```

### app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php (+34 -17)
```diff
diff --git a/app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php b/app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php
index d51c2a898..6537cf9af 100755
--- a/app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php
+++ b/app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php
@@ -21,6 +21,7 @@
 use App\Services\BaseService;
 use App\Services\Concerns\RecordsWalletInvoiceActions;
 use App\Services\Concerns\TransitionsInsuranceApprovalStatus;
+use App\Services\Landlord\CrudServices\InsuranceStatementService;
 use App\Services\Landlord\CrudServices\WalletInvoiceService;
 use App\Services\Tenant\CrudServices\WalletInvoicesService;
 use Illuminate\Database\Eloquent\Collection;
@@ -39,6 +40,7 @@ class InsuranceWalletInvoicesActionsService extends BaseService
     public function __construct(
         protected readonly WalletInvoicesService $walletInvoicesService,
         protected readonly WalletInvoiceService $walletInvoiceService,
+        protected readonly InsuranceStatementService $insuranceStatementService,
     ) {}
 
     public function getModel(): Model
@@ -51,9 +53,12 @@ public function accountantApproval(WalletInvoice $walletInvoice, ?string $notes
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
@@ -62,7 +67,7 @@ public function finalReject(WalletInvoice $walletInvoice, ?string $notes = null)
      * @throws WalletInvoiceNotReviewableException when the row is a return, which is decided together with its claim, or when the landlord and the pharmacy's copy hold different statuses
      * @throws IllegalInsuranceApprovalTransitionException when the claim's current status can't legally move to the target status
      */
-    public function approveAndSync(WalletInvoice $walletInvoice, InsuranceWalletInvoiceStatusEnum $targetStatus, LandlordInsuranceInvoiceActions $action, ?string $notes = null): void
+    public function approveAndSync(WalletInvoice $walletInvoice, InsuranceWalletInvoiceStatusEnum $targetStatus, LandlordInsuranceInvoiceActions $action, ?string $notes = null, bool $fromItemFinalReject = false): void
     {
         // A return's status follows its claim and is set when the claim is reviewed. The review screens never offer a return, but its page can still be opened by URL, and acting on it there
         // would lock the return's pharmacy row before the landlord rows, while the claim's review locks the landlord rows before it reaches that same return, so the two could deadlock.
@@ -78,7 +83,7 @@ public function approveAndSync(WalletInvoice $walletInvoice, InsuranceWalletInvo
         $originalTenant = Tenant::current();
 
         try {
-            $statementId = $tenant->execute(function () use ($walletInvoice, $approvalStatus, $action, $notes): ?string {
+            $statementIds = $tenant->execute(function () use ($walletInvoice, $approvalStatus, $action, $notes, $fromItemFinalReject): array {
                 $tenantConnection = DB::connection('tenant');
                 $landlordConnection = DB::connection('landlord');
 
@@ -91,7 +96,7 @@ public function approveAndSync(WalletInvoice $walletInvoice, InsuranceWalletInvo
                     $landlordConnection->statement('SET TRANSACTION ISOLATION LEVEL READ COMMITTED');
                 }
 
-                return $tenantConnection->transaction(fn (): ?string => $landlordConnection->transaction(fn (): ?string => $this->approveAndSyncUnderClaimLock($walletInvoice, $approvalStatus, $action, $notes)));
+                return $tenantConnection->transaction(fn (): array => $landlordConnection->transaction(fn (): array => $this->approveAndSyncUnderClaimLock($walletInvoice, $approvalStatus, $action, $notes, $fromItemFinalReject)));
             });
         } finally {
             // The switch back to the caller's pharmacy only happens when the work succeeds, so a refused action would otherwise leave this pharmacy current for the rest of the request.
@@ -104,18 +109,27 @@ public function approveAndSync(WalletInvoice $walletInvoice, InsuranceWalletInvo
 
         // Built only once nothing can roll back: the job's unique lock is taken when the dispatch is built, and a rolled-back action would keep it and drop every later recalculation of
         // this statement for ten minutes. A caller still inside its own transaction gets the job when that transaction commits.
-        if ($statementId) {
-            DB::connection('landlord')->afterCommit(fn (): PendingDispatch => RecalculateInsuranceStatementTotalsJob::dispatch($statementId));
+        if ($statementIds['claim']) {
+            DB::connection('landlord')->afterCommit(fn (): PendingDispatch => RecalculateInsuranceStatementTotalsJob::dispatch($statementIds['claim']));
+        }
+
+        // The claim's returns may sit on later statements and their status just changed with it; one that already took money keeps its figures
+        $returnStatementIds = array_values(array_diff($statementIds['returns'], [$statementIds['claim']]));
+
+        foreach ($this->insuranceStatementService->getUncollectedIds($returnStatementIds) as $returnStatementId) {
+            DB::connection('landlord')->afterCommit(fn (): PendingDispatch => RecalculateInsuranceStatementTotalsJob::dispatch($returnStatementId));
         }
     }
 
     /**
      * Runs inside both transactions, so the landlord's new status, the pharmacy rows that follow it and the wallet moves commit or roll back together. Returns the statement whose totals
-     * need recalculating, or null when the click had nothing left to do.
+     * need recalculating, or null when the click had nothing left to do, and the statements its return rows sit on.
+     *
+     * @return array{claim: ?string, returns: list<string>}
      *
      * @throws \Throwable
      */
-    private function approveAndSyncUnderClaimLock(WalletInvoice $walletInvoice, string $approvalStatus, LandlordInsuranceInvoiceActions $action, ?string $notes): ?string
+    private function approveAndSyncUnderClaimLock(WalletInvoice $walletInvoice, string $approvalStatus, LandlordInsuranceInvoiceActions $action, ?string $notes, bool $fromItemFinalReject): array
     {
         // Same order as the claim's sync from the pharmacy: the pharmacy's copy of the claim is locked first and the landlord is changed after it, so the two take turns instead of deadlocking.
         // The landlord transaction is already open, but it takes no lock before its first statement, so this is still the first lock taken.
@@ -132,7 +146,7 @@ private function approveAndSyncUnderClaimLock(WalletInvoice $walletInvoice, stri
         } catch (IllegalInsuranceApprovalTransitionException $refusal) {
             $this->validateRefusedClick($walletInvoice, $tenantWalletInvoice, (int) $approvalStatus, $refusal);
 
-            return null;
+            return ['claim' => null, 'returns' => []];
         }
 
         $returnWalletInvoices = $walletInvoice->linkedReturns()->get();
@@ -171,9 +185,12 @@ private function approveAndSyncUnderClaimLock(WalletInvoice $walletInvoice, stri
         $this->walletInvoiceService->markFullyReturnedIfOffset($walletInvoice, $returnWalletInvoices);
 
         // The pharmacy follows the status the landlord ended on, last, so no landlord write comes after it.
-        $this->syncToTenant($tenantWalletInvoice, $walletInvoice, (string) $walletInvoice->insurance_approval_status, $returnWalletInvoices);
+        $this->syncToTenant($tenantWalletInvoice, $walletInvoice, (string) $walletInvoice->insurance_approval_status, $returnWalletInvoices, $fromItemFinalReject);
 
-        return $walletInvoice->insurance_statement_id;
+        return [
+            'claim' => $walletInvoice->insurance_statement_id,
+            'returns' => $returnWalletInvoices->pluck('insurance_statement_id')->filter()->unique()->values()->all(),
+        ];
     }
 
     /**
@@ -230,13 +247,13 @@ private function validateRefusedClick(WalletInvoice $walletInvoice, TenantWallet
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
@@ -255,7 +272,7 @@ private function syncToTenant(TenantWalletInvoice $tenantWalletInvoice, WalletIn
 
         // Returns still parked at PENDING (parent was mid-review when they synced) settle
         // now that the parent has landed on its resulting status.
-        $this->settleReturnsOnTenant($returnWalletInvoices, (int) $tenantWalletInvoice->insurance_approval_status);
+        $this->settleReturnsOnTenant($returnWalletInvoices, (int) $tenantWalletInvoice->insurance_approval_status, $fromItemFinalReject);
     }
 
     /**
@@ -265,7 +282,7 @@ private function syncToTenant(TenantWalletInvoice $tenantWalletInvoice, WalletIn
      *
      * @param  Collection<int, WalletInvoice>  $returnWalletInvoices  landlord return rows
      */
-    private function settleReturnsOnTenant(Collection $returnWalletInvoices, int $parentStatus): void
+    private function settleReturnsOnTenant(Collection $returnWalletInvoices, int $parentStatus, bool $fromItemFinalReject): void
     {
         if ($returnWalletInvoices->isEmpty()) {
             return;
@@ -296,7 +313,7 @@ private function settleReturnsOnTenant(Collection $returnWalletInvoices, int $pa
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
(not shown: the total size limit was reached; hunk headers only)
@@ -31,8 +31,13 @@ public function __construct(
@@ -46,70 +51,30 @@ public function update(LandlordWalletInvoice $landlordWalletInvoice, bool $ceili
@@ -154,11 +119,12 @@ private function updateUnderClaimLock(LandlordWalletInvoice $landlordWalletInvoi
@@ -31,8 +31,13 @@ public function __construct(
@@ -46,70 +51,30 @@ public function update(LandlordWalletInvoice $landlordWalletInvoice, bool $ceili
@@ -154,11 +119,12 @@ private function updateUnderClaimLock(LandlordWalletInvoice $landlordWalletInvoi
@@ -170,6 +136,10 @@ private function updateUnderClaimLock(LandlordWalletInvoice $landlordWalletInvoi
@@ -182,6 +152,204 @@ private function updateUnderClaimLock(LandlordWalletInvoice $landlordWalletInvoi
@@ -229,7 +397,7 @@ private function getInsuranceInvoicesData(TenantWalletInvoice $walletInvoice, Ph
```

### app/Services/Landlord/BusinessServices/WalletInvoiceReview/GetWalletInvoiceReviewDetailsService.php (+4 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -5,6 +5,7 @@
@@ -150,7 +151,7 @@ private function returnDetails(WalletInvoice $walletInvoice, WalletInvoice $list
@@ -167,6 +168,8 @@ private function itemDetails(InvoiceItem $item): array
```

### app/Services/Landlord/CrudServices/InsuranceInvoiceService.php (+12 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -204,6 +204,18 @@ public function getAlternativeDispensedByItem(string $walletInvoiceId): array
```

### app/Services/Landlord/CrudServices/InsuranceStatementService.php (+29 -2)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -1,9 +1,12 @@
@@ -12,6 +15,7 @@
@@ -189,7 +193,12 @@ public function recalculateBalance(InsuranceStatement $statement): InsuranceStat
@@ -291,7 +300,7 @@ public function moveWalletInvoiceToAnotherStatement(
@@ -304,6 +313,8 @@ public function moveWalletInvoiceToAnotherStatement(
@@ -312,5 +323,21 @@ public function moveWalletInvoiceToAnotherStatement(
```

### app/Services/Landlord/CrudServices/WalletInvoiceService.php (+11 -2)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -479,7 +479,7 @@ private function isFullyReturned(WalletInvoice $claim, Collection $linkedReturns
@@ -487,8 +487,17 @@ private function isFullyReturned(WalletInvoice $claim, Collection $linkedReturns
```

### app/Services/Tenant/BusinessServices/Insurance/InsuranceAmountCalculatorService.php (+108 -4)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -70,10 +70,86 @@ private function sumWithLinkedReturns(TenantWalletInvoice $walletInvoice, Collec
@@ -648,6 +724,34 @@ public function calculateReturnedLandlordRxItemInsuranceAmount(InvoiceReturn $in
```

### app/Services/Tenant/BusinessServices/Insurance/InsuranceItemStatusService.php (+69 -6)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -14,6 +14,7 @@
@@ -46,6 +47,49 @@ public function markItemRejected(InvoiceItem $item): void
@@ -114,19 +158,16 @@ private function recomputeItemComposition(string $invoiceId): void
@@ -142,6 +183,28 @@ private function recomputeItemComposition(string $invoiceId): void
```

### app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php (+110 -17)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -9,6 +9,7 @@
@@ -112,6 +113,11 @@ public function handle(string $walletInvoiceId): void
@@ -120,9 +126,10 @@ public function handle(string $walletInvoiceId): void
@@ -158,6 +165,22 @@ private function readSync(WalletInvoice $walletInvoice): ?array
@@ -165,16 +188,32 @@ private function readSync(WalletInvoice $walletInvoice): ?array
@@ -189,6 +228,8 @@ private function syncUnderClaimLock(array $sync): array
@@ -199,7 +240,7 @@ private function syncUnderClaimLock(array $sync): array
@@ -213,20 +254,21 @@ private function syncUnderClaimLock(array $sync): array
@@ -259,12 +301,12 @@ private function syncUnderLandlordLock(array $sync, WalletInvoice $lockedClaim,
@@ -272,16 +314,18 @@ private function syncUnderLandlordLock(array $sync, WalletInvoice $lockedClaim,
@@ -332,9 +376,32 @@ private function reverseReturn(array $sync, WalletInvoice $lockedClaim, Landlord
@@ -380,6 +447,20 @@ private function recalculateStatementTotals(?string $statementId): void
@@ -391,9 +472,21 @@ private function landlordWalletInvoiceDTO(array $sync, ?LandlordWalletInvoice $l
```

### app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php (+77 -14)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -1,5 +1,7 @@
@@ -106,7 +108,7 @@ public function calculateCommissionFromSimulatedInvoice(Invoice $invoice, array
@@ -245,7 +247,7 @@ public function calculateCommission(Invoice $invoice, float $amount): array
@@ -327,6 +329,7 @@ public function calculateCommission(Invoice $invoice, float $amount): array
@@ -417,6 +420,52 @@ private function bookedOrCurrentRate(InvoiceItem $invoiceItem, string $landlordC
@@ -444,7 +493,7 @@ private function resolveItemPricing(InvoiceItem $invoiceItem): array
@@ -501,14 +550,14 @@ public function createReversalWalletInvoiceForCanceledReturn(InvoiceReturn $invo
@@ -612,7 +661,7 @@ private function calculateRegularMode(float $baseAmount, Invoice $invoice, $comm
@@ -651,7 +700,9 @@ public function updateInvoiceItemAndRecalculate(string $invoiceItemId, array $in
@@ -701,7 +752,8 @@ public function updateInvoiceItemAndRecalculate(string $invoiceItemId, array $in
@@ -737,10 +789,11 @@ public function updateInvoiceItemAndRecalculate(string $invoiceItemId, array $in
@@ -791,14 +844,17 @@ public function recalculateInvoiceItemsInsurance(string $invoiceId): void
@@ -842,12 +898,17 @@ public function recalculateInvoiceItemsInsurance(string $invoiceId): void
@@ -875,7 +936,8 @@ private function calculateItemValues(
@@ -907,7 +969,7 @@ private function calculateItemValues(
@@ -969,6 +1031,7 @@ private function calculateItemValues(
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
@@ -275,7 +275,8 @@ public function findManyPayoutActivationTargets(array $ids, array $columns = ['*
@@ -294,14 +295,14 @@ public function markPaidOut(array $ids, Carbon $paidOutAt): void
```

### config/landlordPermissionList.php (+1 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -79,6 +79,7 @@
```

### database/migrations/2026_12_08_110000_add_final_rejected_shares_to_invoice_items_table.php (+44 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,44 @@
```

### database/migrations/2026_12_13_100000_add_contracted_rx_commission_rate_to_invoice_items_table.php (+36 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,36 @@
```

### database/migrations/2026_12_14_100000_backfill_contracted_rx_commission_rate_on_final_approval_invoice_items.php (+60 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,60 @@
```

### database/migrations/landlord/2026_12_08_100000_add_rejected_items_amount_to_wallet_invoices_table.php (+37 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,37 @@
```

### docs/feature/insurance-final-reject-item.md (+115 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,115 @@
```

### lang/ar/app.php (+14 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -104,6 +104,8 @@
@@ -3309,6 +3311,7 @@
@@ -3531,6 +3534,17 @@
```

### lang/en/app.php (+14 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -107,6 +107,8 @@
@@ -2402,6 +2404,7 @@
@@ -3667,6 +3670,17 @@
```

### resources/views/livewire/Landlord/insurance-invoice-review.blade.php (+40 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -400,13 +400,18 @@ class="scroll-container"
@@ -523,6 +528,19 @@ class="form-control form-control-sm"
@@ -731,6 +749,27 @@ function initServiceDatePicker() {
```

### resources/views/rx-credit-insurance-invoices/index.blade.php (+8 -2)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -222,7 +222,7 @@
@@ -248,7 +248,7 @@
@@ -288,6 +288,11 @@ function formatDate(dateStr) {
@@ -303,6 +308,7 @@ function getActionBadge(action) {
```

### tests/Landlord/Http/Api/V1/WalletInvoiceReviewApiTest.php (+27 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -15,13 +15,14 @@
@@ -345,6 +346,31 @@ public function test_claim_details_show_everything_the_review_page_shows_and_off
```

### tests/Landlord/Http/InsuranceStatementControllerTest.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -9,9 +9,9 @@
```

### tests/Landlord/Http/WalletInvoiceControllerTest.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -23,9 +23,9 @@
```

### tests/Landlord/Livewire/InsuranceInvoiceReviewPrescriptionDetailsTest.php (+2 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -11,6 +11,7 @@
@@ -39,7 +40,7 @@ protected function setUp(): void
```

### tests/Landlord/Models/InsuranceStatementTest.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -7,8 +7,8 @@
```

### tests/Landlord/Services/MedicalInsuranceCompanyServiceTest.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -16,7 +16,7 @@
```

### tests/Landlord/Services/WalletInvoiceServiceZeroClaimFullyReturnedTest.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -31,8 +31,8 @@
```

### tests/Landlord/StatementChargeBases/CompanyChargeSettingsFormTest.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -19,9 +19,9 @@
```

### tests/Landlord/StatementChargeBases/SettledStatementChargesTest.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -14,9 +14,9 @@
```

### tests/Landlord/StatementChargeBases/StatementChargeCalculationTest.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -15,8 +15,8 @@
```

### tests/Landlord/StatementChargeBases/StatementChargeScreensTest.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -20,9 +20,9 @@
```

### tests/Support/AssertsMatchingNumbers.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -2,7 +2,7 @@
```

### tests/Tenant/InsurancePayout/InsuranceFinalRejectItemRaceConditionsTest.php (+710 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,710 @@
@@ -0,0 +1,710 @@
```

### tests/Tenant/InsurancePayout/InsuranceFinalRejectItemTest.php (+2083 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,2083 @@
@@ -0,0 +1,2083 @@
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

### tests/Tenant/Traits/InsurancePayoutClaimActions.php (+2 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -27,6 +27,7 @@
@@ -273,7 +274,7 @@ protected function reviewScreenFor(WalletInvoice $claim): InsuranceInvoiceReview
```

### tests/Tenant/Traits/InsurancePayoutLifecycle.php (+7 -5)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -430,13 +430,14 @@ protected function sweepPayouts(): void
@@ -447,17 +448,18 @@ protected function openClaim(PaymentType $paymentType = PaymentType::CASH, bool
```

### tests/Unit/Enum/InsuranceItemStatusEnumTest.php (+33 -2)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -3,6 +3,7 @@
@@ -116,17 +117,47 @@ public function test_no_status_is_a_legal_predecessor_of_itself(): void
```


## What to return

When you are done, reply with one JSON object and nothing else (a ```json block is fine):

```json
{
  "findings": [ <finding objects as above> ],
  "corrections": [
    {"file": "path of a change-map entry that is wrong or shallow", "what": "the corrected text", "why": "the corrected reason",
     "methods": [{"name": "create()", "change": "added | changed", "does": "..."}], "watch_out": ["the file's full list of watch-out points after your correction"],
     "dropped": ["each point of the map that turned out wrong, in a few words, so it is removed everywhere it appears"]},
    {"screen": "the screen label of a route of the change map", "what_changed": "...", "risk": "high | medium | low", "risk_reason": "...",
     "qc": [{"title": "...", "setup": "...", "do": "...", "expect": "..."}]  (the full list of QC checks for the screen after your correction)},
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

You are reviewing part of a pull request: customer pharmacy stock check. Your job is to find what would really go wrong for the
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

- `app/Http/Resources/Landlord/Api/V1/PharmacyResource.php` (changed, +25 -0, kinds: api)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php` (changed, +4 -32, kinds: service)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php` (changed, +25 -0, kinds: service)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php` (new, +162 -0, kinds: service)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php` (changed, +24 -0, kinds: service)
- `app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php` (changed, +46 -40, kinds: service)
- `app/Services/Tenant/CrudServices/CartService.php` (changed, +8 -1, kinds: money, service)
- `docs/feature/customer-pharmacy-stock-validation.md` (new, +87 -0, kinds: other)
- `docs/rules/php-layers.md` (changed, +1 -0, kinds: other)
- `tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php` (changed, +381 -28, kinds: test)
- `tests/Landlord/Http/Api/V1/CustomerPharmacyListTest.php` (changed, +54 -0, kinds: test)
- `tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php` (new, +369 -0, kinds: test)
- `tests/Landlord/Traits/CreatesOrderRequests.php` (changed, +49 -0, kinds: test)
- `tests/Landlord/Traits/SetsUpCustomerPharmacyPool.php` (changed, +5 -2, kinds: test)
- `tests/Landlord/Traits/StocksPharmacyItems.php` (new, +114 -0, kinds: test)

## Rule files for your files (read them before judging; cite their rule codes)

- `docs/rules/api.md`
- `docs/rules/exemplars.md`
- `docs/rules/general.md`
- `docs/rules/php-layers.md`
- `docs/rules/tests.md`
- `docs/rules/transactions-locking.md`

## Earlier findings on your files (from the review record, with their status)

- F34 (open, Major): The DEV pull request carries another story's unreviewed customer-app work into development at `app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php:1`
- F36 (open, Minor): A general coding-rules change (rule L28) rides the 17703 feature branch at `docs/rules/php-layers.md:104`
- F37 (open, Minor): A general coding rule (L27 in php-layers.md) was committed on the feature branch at `docs/rules/php-layers.md:103`
- F44 (open, Minor): New eager-load closure and arrow function in the POS cart read have no types at `app/Services/Tenant/CrudServices/CartService.php:144`

A finding the owner marked disputed or won't fix is settled: raise it again only if the code there has changed.

## Mechanical candidates on your files (a cheap model found them; the script checked the line exists)

- S5: `app/Services/Tenant/CrudServices/CartService.php:144` rule G32: closure has no explicit return type (line: `'item.itemable' => function (Relation $morphTo) {`)
- S6: `app/Services/Tenant/CrudServices/CartService.php:147` rule G32: closure parameter $query is not type-hinted (line: `Product::class => fn ($query) => $query->select(['id', 'consumer_price']),`)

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

### app/Http/Resources/Landlord/Api/V1/PharmacyResource.php (+25 -0)
```diff
diff --git a/app/Http/Resources/Landlord/Api/V1/PharmacyResource.php b/app/Http/Resources/Landlord/Api/V1/PharmacyResource.php
index b090a1d57..626183b0a 100644
--- a/app/Http/Resources/Landlord/Api/V1/PharmacyResource.php
+++ b/app/Http/Resources/Landlord/Api/V1/PharmacyResource.php
@@ -4,8 +4,10 @@
 
 namespace App\Http\Resources\Landlord\Api\V1;
 
+use App\Models\Landlord\OrderRequestItem;
 use App\Models\Landlord\Pharmacy as PharmacyModel;
 use App\Models\Landlord\PharmacyLocationFee;
+use Illuminate\Database\Eloquent\Collection;
 use Illuminate\Http\Request;
 use Illuminate\Http\Resources\Json\JsonResource;
 
@@ -34,6 +36,29 @@ public function toArray(Request $request): array
             'delivery_fee' => $this->whenLoaded('deliveryFee', fn (PharmacyLocationFee $fee) => PharmacyLocationFeeResource::make($fee), null),
             'logo' => MediaResource::make($logo),
             'banner' => MediaResource::make($banner),
+            // Set only by the customer pharmacy list when the open order request has lines
+            'stock' => $this->when($this->resource->relationLoaded('availableItems'), fn (): array => $this->stock()),
+        ];
+    }
+
+    /**
+     * @return array{available_items_count: int, requested_items_count: int, missing_items: list<array{id: string, product_id: string|null, name: string}>}
+     */
+    private function stock(): array
+    {
+        /** @var Collection<int, OrderRequestItem> $availableItems */
+        $availableItems = $this->resource->getRelation('availableItems');
+        /** @var Collection<int, OrderRequestItem> $missingItems */
+        $missingItems = $this->resource->getRelation('missingItems');
+
+        return [
+            'available_items_count' => $availableItems->count(),
+            'requested_items_count' => $availableItems->count() + $missingItems->count(),
+            'missing_items' => $missingItems->map(fn (OrderRequestItem $item): array => [
+                'id' => $item->id,
+                'product_id' => $item->product?->id,
+                'name' => (string) ($item->product->name ?? $item->product_masterfile_id),
+            ])->all(),
         ];
     }
 }
```

### app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php (+4 -32)
```diff
diff --git a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php
index 2ff517e47..ca5a7aef8 100644
--- a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php
+++ b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php
@@ -17,7 +17,6 @@
 use App\Models\Tenant\ContractedCategorySource;
 use App\Models\Tenant\InsuranceCompany;
 use App\Models\Tenant\PharmacyItem;
-use App\Models\Tenant\Scopes\BelongsToPharmacyScope;
 use App\Services\BaseService;
 use App\Services\Landlord\CrudServices\LocationService;
 use App\Services\Landlord\CrudServices\PharmacyLocationFeeService;
@@ -28,7 +27,6 @@
 use App\Services\Tenant\BusinessServices\Insurance\InsuranceCommissionCalculator;
 use App\Services\Tenant\CrudServices\ContractedCategoryService;
 use App\Services\Tenant\CrudServices\InsuranceCompanyService;
-use App\Services\Tenant\CrudServices\PharmacyItemService;
 use Illuminate\Database\Eloquent\Collection;
 use Illuminate\Validation\ValidationException;
 
@@ -43,7 +41,6 @@ public function __construct(
         private readonly PharmacyLocationFeeService $pharmacyLocationFeeService,
         private readonly TenantService $tenantService,
         private readonly ProductService $productService,
-        private readonly PharmacyItemService $pharmacyItemService,
         private readonly InsuranceCompanyService $insuranceCompanyService,
         private readonly ContractedCategoryService $contractedCategoryService,
         private readonly ContractedCategoryOverrideResolver $contractedCategoryOverrideResolver,
@@ -51,6 +48,7 @@ public function __construct(
         private readonly CalculateOrderRequestItemService $calculateItemService,
         private readonly CalculateOrderRequestInsuranceService $calculateInsuranceService,
         private readonly CalculateOrderRequestTotalsService $calculateTotalsService,
+        private readonly PharmacyStockAvailabilityService $stockAvailabilityService,
     ) {}
 
     /**
@@ -111,7 +109,7 @@ public function handle(
             $tenant->makeCurrent();
 
             $pharmacyPrices = $this->pharmacyPrices($pharmacy->tenant_pharmacy_id, $itemIds);
-            $availableItems = $this->availableItems($items, $products, $pharmacyPrices);
+            $availableItems = $this->stockAvailabilityService->availableItems($items, $products, $pharmacyPrices);
             $this->setAvailability($items, $availableItems);
             if (($isSubmission && $availableItems->count() !== $items->count())
                 || ($productMasterfileIdsToPrice === null && $items->isNotEmpty() && $availableItems->isEmpty())) {
@@ -221,7 +219,7 @@ public function loadAvailability(OrderRequest $orderRequest): OrderRequest
             try {
                 $tenant->makeCurrent();
                 $pharmacyPrices = $this->pharmacyPrices($pharmacy->tenant_pharmacy_id, $products->pluck('item.id')->filter()->values()->all());
-                $availableItems = $this->availableItems($items, $products, $pharmacyPrices);
+                $availableItems = $this->stockAvailabilityService->availableItems($items, $products, $pharmacyPrices);
             } finally {
                 $previousTenant === null ? Tenant::forgetCurrent() : $previousTenant->makeCurrent();
             }
@@ -249,15 +247,7 @@ private function setAvailability(Collection $items, Collection $availableItems):
      */
     private function pharmacyPrices(string $pharmacyId, array $itemIds): Collection
     {
-        /** @var Collection<string, PharmacyItem> $prices */
-        $prices = $this->pharmacyItemService->getQuery()
-            ->withoutGlobalScope(BelongsToPharmacyScope::class)
-            ->where('pharmacy_id', $pharmacyId)
-            ->whereIn('item_landlord_id', $itemIds)
-            ->get(['item_landlord_id', 'consumer_price', 'stop_selling', 'status', 'stock'])
-            ->keyBy('item_landlord_id');
-
-        return $prices;
+        return $this->stockAvailabilityService->pharmacyItems([$pharmacyId], $itemIds)->get($pharmacyId, new Collection);
     }
 
     /**
@@ -268,22 +258,4 @@ private function availableCatalogItems(Collection $items): Collection
     {
         return $items->filter(fn (OrderRequestItem $item): bool => $item->product !== null && ! $item->product->trashed());
     }
-
-    /**
-     * @param  Collection<int, OrderRequestItem>  $items
-     * @param  Collection<string, Product>  $products
-     * @param  Collection<string, PharmacyItem>  $pharmacyPrices
-     * @return Collection<int, OrderRequestItem>
-     */
-    private function availableItems(Collection $items, Collection $products, Collection $pharmacyPrices): Collection
-    {
-        return $items->filter(function (OrderRequestItem $item) use ($products, $pharmacyPrices): bool {
-            $product = $products->get($item->product_masterfile_id);
-            $pharmacyItem = $product?->item?->id === null ? null : $pharmacyPrices->get($product->item->id);
-
-            return $pharmacyItem !== null && ! $pharmacyItem->stop_selling && (int) $pharmacyItem->status === Status::ACTIVE->value
-                && (float) $pharmacyItem->consumer_price > 0 && (int) $product->dosage_form_count > 0
-                && convertStockToLargeUnit((float) $pharmacyItem->getRawOriginal('stock'), (int) $product->dosage_form_count) >= (float) $item->quantity;
-        });
-    }
 }
```

### app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php (+25 -0)
```diff
diff --git a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php
index f51786cf7..c4693b9fb 100644
--- a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php
+++ b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php
@@ -37,6 +37,7 @@ public function __construct(
         private readonly CalculateOrderRequestItemService $calculateItemService,
         private readonly CalculateOrderRequestCheckoutService $calculateCheckoutService,
         private readonly ContractedCategoryOverrideResolver $contractedCategoryOverrideResolver,
+        private readonly PharmacyStockAvailabilityService $stockAvailabilityService,
     ) {}
 
     public function handle(Customer $customer, CreateOrderRequestItemDTO $dto): OrderRequest
@@ -80,6 +81,7 @@ public function handle(Customer $customer, CreateOrderRequestItemDTO $dto): Orde
         }
 
         $this->validateProduct($dto, $product, $card);
+        $this->validateStock($dto, $product, $card, $openRequest, $defaultAddress?->location_id);
 
         $productIds = $openRequest === null ? [] : $this->orderRequestItemService->getProductMasterfileIds($openRequest->id);
         $existingProductRelations = [
@@ -178,6 +180,29 @@ private function validateProduct(CreateOrderRequestItemDTO $dto, Product $produc
         }
     }
 
+    /**
+     * Refuse a new line, or a higher quantity on an existing one, that the selected pharmacy, or with none selected every serving pharmacy, can't fill. Runs before the order request lock, so tenants are never visited while it's held.
+     *
+     * @throws ValidationException
+     */
+    private function validateStock(CreateOrderRequestItemDTO $dto, Product $product, CustomerInsuranceCard $card, ?OrderRequest $openRequest, ?string $defaultLocationId): void
+    {
+        $savedQuantity = $openRequest === null ? null : $this->orderRequestItemService->getQuery(['order_request_id' => $openRequest->id])
+            ->where('product_masterfile_id', $product->masterfile_id)
+            ->value('quantity');
+        if ($savedQuantity !== null && $dto->quantity <= (float) $savedQuantity) {
+            return;
+        }
+
+        $locationId = (string) ($openRequest->location_id ?? $defaultLocationId);
+        $insuranceCompanyId = (string) ($openRequest->insurance_company_id ?? $card->insurance_company_id);
+        $pharmacyId = $openRequest?->pharmacy_id;
+        if (! $this->stockAvailabilityService->handle($product, $dto->quantity, $locationId, $insuranceCompanyId, $pharmacyId)) {
+            $message = $pharmacyId === null ? 'app.order_requests.product_out_of_stock' : 'app.order_requests.product_out_of_stock_at_selected_pharmacy';
+            throw ValidationException::withMessages(['quantity' => [__($message, ['product_name' => $product->name])]]);
+        }
+    }
+
     /**
      * @param  Collection<array-key, Product>  $products
      */
```

### app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php (+162 -0)
```diff
diff --git a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php
new file mode 100644
index 000000000..89ece3e3f
--- /dev/null
+++ b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php
@@ -0,0 +1,162 @@
+<?php
+
+declare(strict_types=1);
+
+namespace App\Services\Landlord\BusinessServices\Customer\OrderRequest;
+
+use App\Enum\Status;
+use App\Models\Landlord\OrderRequestItem;
+use App\Models\Landlord\Pharmacy;
+use App\Models\Landlord\Product;
+use App\Models\Landlord\Tenant;
+use App\Models\Tenant\PharmacyItem;
+use App\Models\Tenant\Scopes\BelongsToPharmacyScope;
+use App\Services\BaseService;
+use App\Services\Landlord\CrudServices\LocationService;
+use App\Services\Landlord\CrudServices\PharmacyService;
+use App\Services\Landlord\CrudServices\TenantService;
+use App\Services\Tenant\CrudServices\InsuranceCompanyService;
+use App\Services\Tenant\CrudServices\PharmacyItemService;
+use Illuminate\Database\Eloquent\Builder;
+use Illuminate\Database\Eloquent\Collection;
+use Illuminate\Support\Collection as SupportCollection;
+use Throwable;
+
+/**
+ * The one owner of "a pharmacy can fill an order request line": item writes call handle(), and checkout and the customer pharmacy list share the other public methods, so all three apply one fill rule.
+ */
+class PharmacyStockAvailabilityService extends BaseService
+{
+    public function __construct(
+        private readonly LocationService $locationService,
+        private readonly PharmacyService $pharmacyService,
+        private readonly TenantService $tenantService,
+        private readonly InsuranceCompanyService $insuranceCompanyService,
+        private readonly PharmacyItemService $pharmacyItemService,
+    ) {}
+
+    /**
+     * Read the stock of several pharmacies of the current tenant in one query, grouped by tenant pharmacy id and keyed by landlord item id.
+     *
+     * @param  array<int, string>  $tenantPharmacyIds
+     * @param  array<int, string>  $itemIds
+     * @return SupportCollection<string, Collection<string, PharmacyItem>>
+     */
+    public function pharmacyItems(array $tenantPharmacyIds, array $itemIds): SupportCollection
+    {
+        /** @var SupportCollection<string, Collection<string, PharmacyItem>> $stock */
+        $stock = $this->pharmacyItemService->getQuery()
+            ->withoutGlobalScope(BelongsToPharmacyScope::class)
+            ->whereIn('pharmacy_id', $tenantPharmacyIds)
+            ->whereIn('item_landlord_id', $itemIds)
+            ->get(['pharmacy_id', 'item_landlord_id', 'consumer_price', 'stop_selling', 'status', 'stock'])
+            ->groupBy('pharmacy_id')
+            ->map(fn (Collection $pharmacyItems): Collection => $pharmacyItems->keyBy('item_landlord_id'));
+
+        return $stock;
+    }
+
+    /**
+     * The lines one pharmacy can fill: its item exists, is active and sold at a price, and its stock in large units covers the quantity.
+     *
+     * @param  Collection<int, OrderRequestItem>  $items
+     * @param  Collection<string, Product>  $products
+     * @param  Collection<string, PharmacyItem>  $pharmacyItems
+     * @return Collection<int, OrderRequestItem>
+     */
+    public function availableItems(Collection $items, Collection $products, Collection $pharmacyItems): Collection
+    {
+        return $items->filter(function (OrderRequestItem $item) use ($products, $pharmacyItems): bool {
+            $product = $products->get($item->product_masterfile_id);
+            $pharmacyItem = $product === null || $product->trashed() || $product->item?->id === null ? null : $pharmacyItems->get($product->item->id);
+
+            return $pharmacyItem !== null && ! $pharmacyItem->stop_selling && (int) $pharmacyItem->status === Status::ACTIVE->value
+                && (float) $pharmacyItem->consumer_price > 0 && (int) $product->dosage_form_count > 0
+                && convertStockToLargeUnit((float) $pharmacyItem->getRawOriginal('stock'), (int) $product->dosage_form_count) >= (float) $item->quantity;
+        });
+    }
+
+    /**
+     * Visit one tenant and return, per landlord pharmacy id, the lines that pharmacy can fill. Null when the tenant doesn't support the insurance company or can't be reached (logged with the tenant id).
+     *
+     * @param  SupportCollection<int, Pharmacy>  $pharmacies  pharmacies of this tenant, with id and tenant_pharmacy_id
+     * @param  Collection<int, OrderRequestItem>  $items
+     * @param  Collection<string, Product>  $products
+     * @return array<string, Collection<int, OrderRequestItem>>|null
+     */
+    public function fillableItemsByPharmacy(string $tenantId, string $insuranceCompanyId, SupportCollection $pharmacies, Collection $items, Collection $products): ?array
+    {
+        /** @var Tenant|null $tenant */
+        $tenant = $this->tenantService->getQuery()->where('id', $tenantId)->first([
+            'id', 'database', 'database_host', 'database_port', 'database_username', 'database_password',
+        ]);
+
+        if ($tenant === null) {
+            return null;
+        }
+
+        $previousTenant = Tenant::current();
+
+        try {
+            $tenant->makeCurrent();
+
+            $supportsInsurance = $this->insuranceCompanyService->getQuery([
+                'template_insurance_company_id' => $insuranceCompanyId,
+                'status' => Status::ACTIVE->value,
+            ])->exists();
+
+            if (! $supportsInsurance) {
+                return null;
+            }
+
+            $itemIds = $products->pluck('item.id')->filter()->values()->all();
+            $stock = $items->isEmpty() || $itemIds === []
+                ? collect()
+                : $this->pharmacyItems($pharmacies->pluck('tenant_pharmacy_id')->filter()->values()->all(), $itemIds);
+
+            $fillable = [];
+            foreach ($pharmacies as $pharmacy) {
+                $fillable[(string) $pharmacy->id] = $this->availableItems($items, $products, $stock->get((string) $pharmacy->tenant_pharmacy_id, new Collection));
+            }
+
+            return $fillable;
+        } catch (Throwable $e) {
+            logger()->error(sprintf('%s: %s on file %s line %s', __METHOD__, $e->getMessage(), $e->getFile(), $e->getLine()), ['tenant_id' => $tenant->id]);
+
+            return null;
+        } finally {
+            $previousTenant === null ? Tenant::forgetCurrent() : $previousTenant->makeCurrent();
+        }
+    }
+
+    /**
+     * Whether the selected pharmacy, or with none selected any pharmacy serving the location, can fill the quantity of the product; only tenants that support the insurance company count.
+     * Tenants are visited one at a time and the walk stops at the first that can.
+     */
+    public function handle(Product $product, float $quantity, string $locationId, string $insuranceCompanyId, ?string $pharmacyId = null): bool
+    {
+        $locationIds = $this->locationService->getAncestorsAndSelfIds($locationId);
+        if ($locationIds === []) {
+            return false;
+        }
+
+        $line = (new OrderRequestItem)->forceFill(['product_masterfile_id' => $product->masterfile_id, 'quantity' => $quantity]);
+        $items = new Collection([$line]);
+        $products = new Collection([$product->masterfile_id => $product]);
+        // TODO: a refusal visits every serving tenant one by one, so its wait grows with the tenants in the area; cap the walk or cache each tenant's insurance check once areas have many tenants.
+        $pharmaciesByTenant = $this->pharmacyService->getPharmaciesServingLocations($locationIds)
+            ->when($pharmacyId !== null, fn (Builder $query): Builder => $query->where('id', $pharmacyId))
+            ->orderBy('id')
+            ->get(['id', 'tenant_id', 'tenant_pharmacy_id'])
+            ->groupBy('tenant_id');
+
+        foreach ($pharmaciesByTenant as $tenantId => $pharmacies) {
+            $fillable = $this->fillableItemsByPharmacy((string) $tenantId, $insuranceCompanyId, $pharmacies, $items, $products);
+            if ($fillable !== null && collect($fillable)->contains(fn (Collection $lines): bool => $lines->isNotEmpty())) {
+                return true;
+            }
+        }
+
+        return false;
+    }
+}
```

### app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php (+24 -0)
```diff
diff --git a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php
index ec1349c33..7f8161bff 100644
--- a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php
+++ b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php
@@ -40,6 +40,7 @@ public function __construct(
         private readonly CalculateOrderRequestItemService $calculateItemService,
         private readonly CalculateOrderRequestCheckoutService $calculateCheckoutService,
         private readonly ContractedCategoryOverrideResolver $contractedCategoryOverrideResolver,
+        private readonly PharmacyStockAvailabilityService $stockAvailabilityService,
     ) {}
 
     /**
@@ -65,6 +66,7 @@ public function handle(Customer $customer, OrderRequestItem $item, UpdateOrderRe
         ];
         /** @var Collection<array-key, Product> $products */
         $products = $this->productService->findBy('masterfile_id', $productIds, $productRelations, withTrashed: true)->keyBy('masterfile_id');
+        $this->validateStock($dto, $openRequest, $item, $products);
 
         return DB::connection('landlord')->transaction(function () use ($openRequest, $item, $dto, $productIds, $products, $productRelations): OrderRequest {
             /** @var OrderRequest $orderRequest */
@@ -117,6 +119,28 @@ public function handle(Customer $customer, OrderRequestItem $item, UpdateOrderRe
         });
     }
 
+    /**
+     * Refuse raising the quantity when the selected pharmacy, or with none selected every serving pharmacy, can't fill it; keeping or lowering it is never refused, and a request that isn't open is left to the 404 under the lock.
+     * Runs before the order request lock, so tenants are never visited while it's held.
+     *
+     * @param  Collection<array-key, Product>  $products
+     *
+     * @throws ValidationException
+     */
+    private function validateStock(UpdateOrderRequestItemDTO $dto, OrderRequest $openRequest, OrderRequestItem $item, Collection $products): void
+    {
+        $product = $products->get($item->product_masterfile_id);
+        if ($openRequest->status !== OrderRequestStatus::OPEN || $dto->quantity <= (float) $item->quantity || $product === null || $product->trashed()) {
+            return;
+        }
+
+        $pharmacyId = $openRequest->pharmacy_id;
+        if (! $this->stockAvailabilityService->handle($product, $dto->quantity, (string) $openRequest->location_id, (string) $openRequest->insurance_company_id, $pharmacyId)) {
+            $message = $pharmacyId === null ? 'app.order_requests.product_out_of_stock' : 'app.order_requests.product_out_of_stock_at_selected_pharmacy';
+            throw ValidationException::withMessages(['quantity' => [__($message, ['product_name' => $product->name])]]);
+        }
+    }
+
     /**
      * Validate ownership and the eligibility needed to recalculate an existing item.
      *
```

### app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php (+46 -40)
```diff
diff --git a/app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php b/app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php
index 573c488bf..2e45da3e5 100644
--- a/app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php
+++ b/app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php
@@ -4,25 +4,27 @@
 
 namespace App\Services\Landlord\BusinessServices\Customer\Pharmacy;
 
-use App\Enum\Status;
 use App\Models\Landlord\Customer;
+use App\Models\Landlord\OrderRequestItem;
 use App\Models\Landlord\Pharmacy;
-use App\Models\Landlord\Tenant;
+use App\Models\Landlord\Product;
 use App\Services\BaseService;
+use App\Services\Landlord\BusinessServices\Customer\OrderRequest\PharmacyStockAvailabilityService;
 use App\Services\Landlord\CrudServices\LocationService;
 use App\Services\Landlord\CrudServices\MedicalInsuranceCompanyService;
 use App\Services\Landlord\CrudServices\OrderRequestService;
 use App\Services\Landlord\CrudServices\PharmacyLocationFeeService;
 use App\Services\Landlord\CrudServices\PharmacyService;
-use App\Services\Landlord\CrudServices\TenantService;
-use App\Services\Tenant\CrudServices\InsuranceCompanyService;
+use App\Services\Landlord\CrudServices\ProductService;
 use Illuminate\Contracts\Pagination\CursorPaginator as CursorPaginatorContract;
 use Illuminate\Database\Eloquent\Builder;
+use Illuminate\Database\Eloquent\Collection;
+use Illuminate\Database\Eloquent\Relations\MorphOne;
+use Illuminate\Database\Eloquent\SoftDeletingScope;
 use Illuminate\Pagination\CursorPaginator;
 use Illuminate\Validation\ValidationException;
-use Throwable;
 
-/** Filters serving pharmacies by insurance support, querying each visited Tenant database once per request. */
+/** Filters serving pharmacies by insurance support and, when the open request has lines, by the lines they can fill, visiting each Tenant database once per request. */
 class ListServingPharmaciesForCustomerService extends BaseService
 {
     public function __construct(
@@ -30,9 +32,9 @@ public function __construct(
         private readonly PharmacyService $pharmacyService,
         private readonly PharmacyLocationFeeService $pharmacyLocationFeeService,
         private readonly LocationService $locationService,
-        private readonly InsuranceCompanyService $insuranceCompanyService,
-        private readonly TenantService $tenantService,
         private readonly MedicalInsuranceCompanyService $medicalInsuranceCompanyService,
+        private readonly ProductService $productService,
+        private readonly PharmacyStockAvailabilityService $stockAvailabilityService,
     ) {}
 
     /**
@@ -62,22 +64,30 @@ public function handle(Customer $customer, int $perPage): CursorPaginatorContrac
         $cursor = CursorPaginator::resolveCurrentCursor('cursor');
         $cursorId = $cursor?->parameter('id');
         $previous = $cursor !== null && ! $cursor->pointsToNextItems();
-        $tenantSupport = [];
+        $visitedTenantIds = [];
+        $fillableItems = [];
         $supportedIds = [];
+        /** @var Collection<int, OrderRequestItem> $items */
+        $items = $openRequest->items()->orderBy('id')->get(['id', 'order_request_id', 'product_masterfile_id', 'quantity']);
+        $products = $this->requestProducts($items);
+        $items->each(fn (OrderRequestItem $item): OrderRequestItem => $item->setRelation('product', $products->get($item->product_masterfile_id)));
         $servingQuery = $this->pharmacyService->getPharmaciesServingLocations($locationIds);
         $insuranceActive = $this->medicalInsuranceCompanyService->getQuery()->whereKey($insuranceCompanyId)->where('is_active', true)->exists();
 
         if ($insuranceActive) {
-            // Scan serving pharmacies until this page has enough insured matches; each visited Tenant database is queried once per request.
+            // Scan serving pharmacies until this page has enough matches; on first meeting a Tenant, its insurance support and the stock of all its serving pharmacies are read in one visit.
             $candidates = (clone $servingQuery)->select(['id', 'tenant_id'])->when($cursorId !== null, fn (Builder $query): Builder => $query->where('id', $previous ? '<' : '>', $cursorId));
             foreach ($previous ? $candidates->lazyByIdDesc(100) : $candidates->lazyById(100) as $pharmacy) {
                 $tenantId = (string) $pharmacy->tenant_id;
 
-                if (! array_key_exists($tenantId, $tenantSupport)) {
-                    $tenantSupport[$tenantId] = $this->tenantSupportsInsurance($tenantId, $insuranceCompanyId);
+                if (! array_key_exists($tenantId, $visitedTenantIds)) {
+                    $visitedTenantIds[$tenantId] = true;
+                    $tenantPharmacies = (clone $servingQuery)->where('tenant_id', $tenantId)->get(['id', 'tenant_id', 'tenant_pharmacy_id']);
+                    $fillableItems += $this->stockAvailabilityService->fillableItemsByPharmacy($tenantId, $insuranceCompanyId, $tenantPharmacies, $items, $products) ?? [];
                 }
 
-                if ($tenantSupport[$tenantId]) {
+                $lines = $fillableItems[(string) $pharmacy->id] ?? null;
+                if ($lines !== null && ($items->isEmpty() || $lines->isNotEmpty())) {
                     $supportedIds[] = $pharmacy->id;
                 }
 
@@ -115,42 +125,38 @@ public function handle(Customer $customer, int $perPage): CursorPaginatorContrac
                 'deliveryFee',
                 $fees->get($pharmacy->id)
             );
+
+            if ($items->isNotEmpty()) {
+                $availableItems = $fillableItems[(string) $pharmacy->id];
+                $pharmacy->setRelation('availableItems', $availableItems);
+                $pharmacy->setRelation('missingItems', $items->diffKeys($availableItems)->values());
+            }
         }
 
         return $pharmacies;
     }
 
-    private function tenantSupportsInsurance(string $tenantId, string $insuranceCompanyId): bool
+    /**
+     * The request's products keyed by masterfile id, deleted ones included so a missing line keeps its product's name.
+     *
+     * @param  Collection<int, OrderRequestItem>  $items
+     * @return Collection<string, Product>
+     */
+    private function requestProducts(Collection $items): Collection
     {
-        /** @var Tenant|null $tenant */
-        $tenant = $this->tenantService->getQuery()->where('id', $tenantId)->first([
-            'id',
-            'database',
-            'database_host',
-            'database_port',
-            'database_username',
-            'database_password',
-        ]);
-
-        if ($tenant === null) {
-            return false;
+        if ($items->isEmpty()) {
+            return new Collection;
         }
 
-        $previousTenant = Tenant::current();
-
-        try {
-            $tenant->makeCurrent();
+        /** @var Collection<string, Product> $products */
+        $products = $this->productService->findBy('masterfile_id', $items->pluck('product_masterfile_id')->all(), [
+            'item' => function (MorphOne $relation): MorphOne {
+                $relation->getQuery()->withoutGlobalScope(SoftDeletingScope::class);
 
-            return $this->insuranceCompanyService->getQuery([
-                'template_insurance_company_id' => $insuranceCompanyId,
-                'status' => Status::ACTIVE->value,
-            ])->exists();
-        } catch (Throwable $e) {
-            logger()->error(sprintf('%s: %s on file %s line %s', __METHOD__, $e->getMessage(), $e->getFile(), $e->getLine()), ['tenant_id' => $tenant->id]);
+                return $relation->select(['id', 'itemable_id', 'itemable_type']);
+            },
+        ], withTrashed: true)->keyBy('masterfile_id');
 
-            return false;
-        } finally {
-            $previousTenant === null ? Tenant::forgetCurrent() : $previousTenant->makeCurrent();
-        }
+        return $products;
     }
 }
```

### app/Services/Tenant/CrudServices/CartService.php (+8 -1)
```diff
diff --git a/app/Services/Tenant/CrudServices/CartService.php b/app/Services/Tenant/CrudServices/CartService.php
index 0bafb96ad..5b71d638e 100755
--- a/app/Services/Tenant/CrudServices/CartService.php
+++ b/app/Services/Tenant/CrudServices/CartService.php
@@ -139,7 +139,14 @@ public function firstOrCreateCart(string $session_id, $customer_id = null): Mode
             'items' => function ($builder) {
                 $builder->with([
                     'barcode.batch',
-                    'item:id,itemable_type',
+                    'item:id,itemable_type,itemable_id',
+                    // CartItem's consumer_price falls back to the product's consumer price, so it reads item.itemable on every line.
+                    'item.itemable' => function (Relation $morphTo) {
+                        /** @var MorphTo<Model, Model> $morphTo */
+                        $morphTo->constrain([
+                            Product::class => fn ($query) => $query->select(['id', 'consumer_price']),
+                        ]);
+                    },
                     'pharmacyItem.item.itemable' => function (Relation $morphTo) {
                         /** @var MorphTo<Model, Model> $morphTo */
                         $morphTo->morphWith([
```

### docs/feature/customer-pharmacy-stock-validation.md (+87 -0)
```diff
diff --git a/docs/feature/customer-pharmacy-stock-validation.md b/docs/feature/customer-pharmacy-stock-validation.md
new file mode 100644
index 000000000..9dc48dbfa
--- /dev/null
+++ b/docs/feature/customer-pharmacy-stock-validation.md
@@ -0,0 +1,87 @@
+# Customer app: pharmacy stock on the pharmacy list and item writes
+
+> **Read this first.** Story 17705: the customer's pharmacy list and item writes check pharmacy stock.
+> Status: shipped on `feature/17705-customer-pharmacy-stock-validation`, 2026-12-10.
+> The rule lives in `PharmacyStockAvailabilityService`; the tests are tagged `@group pharmacy-stock`.
+
+**Azure work item:** Story 17705
+**Context:** Landlord. Every write stays in the landlord DB. Stock is read, never written, from each tenant's `pharmacy_items` by switching into the tenant (`$tenant->makeCurrent()`), the same way `CalculateOrderRequestCheckoutService` already does. No migration, no Kafka event, no `whereHas` across connections (ADR 0005).
+
+## What the feature does
+
+An insurance customer builds an **order request** in the app, then picks a pharmacy that serves the request's area. Today the pharmacy list doesn't know whether a pharmacy has any of the products, and an item can be added even when no pharmacy can fill it. After this story:
+
+1. `GET /customer/pharmacies` lists only pharmacies that can fill at least one line of the customer's open order request, and each one shows how many lines it can fill and which are missing.
+2. Adding an item, or raising its quantity, is refused when the selected pharmacy can't fill that line, or, with no pharmacy selected yet, when no serving pharmacy can.
+
+`GET /pharmacies` (the general list, `Api\V1\Landlord\PharmacyController`) is out of scope and doesn't change.
+
+## The rule: a pharmacy can fill a line
+
+The rule is checkout's existing one, unchanged, now owned by `PharmacyStockAvailabilityService::availableItems`. A pharmacy can fill a line when its `PharmacyItem` for the product's landlord `Item`:
+
+- exists, is active (`status`), and isn't `stop_selling`,
+- has `consumer_price` above 0, the product has `dosage_form_count` above 0,
+- and `convertStockToLargeUnit(stock, dosage_form_count)` covers the line's quantity.
+
+A line whose product was deleted from the landlord catalog can't be filled anywhere.
+
+**Decision: one owner for the rule.** The list, the item writes and checkout must agree (a pharmacy shown as able to fill a line must also pass `PATCH` with that `pharmacy_id`). So the stock query (`pharmacyItems`) and the predicate (`availableItems`) live in `PharmacyStockAvailabilityService` (`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`), and `CalculateOrderRequestCheckoutService` delegates to it with unchanged behavior. Its read runs one tenant query per tenant: `pharmacy_items` where `pharmacy_id` is in that tenant's candidate pharmacies and `item_landlord_id` is in the request's items.
+
+## Serving pharmacies
+
+"Nearest" means **serving**: an active pharmacy of a default tenant with an active delivery fee on the request's area or one of its ancestors (`PharmacyService::getPharmaciesServingLocations`). There's no distance logic and this story adds none. The list and the item check both also require the tenant to support the request's insurance company (`PharmacyStockAvailabilityService::fillableItemsByPharmacy` checks it during the same tenant visit as the stock read).
+
+## 1. Pharmacy list: `GET /customer/pharmacies`
+
+Owner: `ListServingPharmaciesForCustomerService` (`Customer\PharmacyController::index`).
+
+- **Filter.** When the open request has items, a pharmacy is kept only if it can fill at least one line. When it has no items, the list is exactly as today, with no stock filter and no `stock` block.
+- **One tenant visit.** The existing scan already visits each tenant once for the insurance check. The stock read joins that visit: on first meeting a tenant, take every candidate pharmacy of that tenant and read their stock in one query. The number of tenant connections stays the same.
+- **Order and pagination** stay as they are: cursor pagination ordered by `id`.
+- **Unreachable tenant.** Its pharmacies count as unable to fill anything, and the error is logged with the tenant id (as the insurance check does now).
+- **Nothing fillable anywhere.** 200 with an empty list, not a 422.
+- **Response.** Each pharmacy in `PharmacyResource` gets a `stock` block, present only when the request has items:
+
+  ```json
+  "stock": {
+    "available_items_count": 2,
+    "requested_items_count": 3,
+    "missing_items": [{ "id": "<order request item id>", "product_id": "<product id>", "name": "Panadol 500" }]
+  }
+  ```
+
+  Stock quantities themselves are not shown to the customer.
+
+## 2. Item writes
+
+Owners: `CreateOrderRequestItemService` (`POST /customer/order-requests/items`) and `UpdateOrderRequestItemService` (`PATCH /customer/order-requests/items/{item}`).
+
+- **Rule.** Before saving, the line at the requested quantity must be fillable (same filter as the list, insurance support included) by:
+  - the request's selected pharmacy, when it has one. Otherwise 422 on `quantity` with `app.order_requests.product_out_of_stock_at_selected_pharmacy` (en and ar) naming the product. The check runs at add time so a line the pharmacy can't fill never gets saved and then fails at submit.
+  - at least one serving pharmacy, when none is selected yet. Otherwise 422 on `quantity` with `app.order_requests.product_out_of_stock` (en and ar) naming the product.
+  Both messages say "in this quantity", because a pharmacy holding 1 large unit refuses a line of 2 but would take 1.
+- **One entry point.** Both item writes call `PharmacyStockAvailabilityService::handle()`. Its other public methods are the pieces checkout and the pharmacy list share, so all three use one fill rule.
+- **Walk cost.** The check walks serving pharmacies tenant by tenant and stops at the first that can fill the line. A refusal therefore visits every serving tenant, one database switch plus an insurance check and a stock query each, so its wait grows with the number of tenants in the area. That is fine while an area has a handful of tenants. When it grows, cap the walk or cache each tenant's insurance check per request (marked `TODO` in `handle()`).
+- **A request that isn't open.** Raising a line on a submitted or cancelled request skips the stock check and answers 404, like every other write on a request that isn't open.
+- **Which area and insurance company.** The open request's `location_id` and `insurance_company_id`. When adding the first item creates the request, they're the customer's default address area and default card's insurance company (what `CreateOrderRequestItemService` already uses).
+- **Lowering a quantity is never refused.** A customer must never get stuck with an item (`docs/modules/customer-app.md` → items). Only a new line or a higher quantity is checked.
+- **A selected pharmacy narrows the check to itself.** Counting every serving pharmacy let a quantity through that the selected pharmacy couldn't fill, and it then failed at submit with `pharmacy_item_unavailable`. A customer who wants more than their pharmacy holds can pick another pharmacy first.
+- **Removing an item** is unchanged.
+
+## Out of scope
+
+- `GET /pharmacies` (general list).
+- `PATCH /customer/order-requests/{id}` and submit: picking a pharmacy that fills none of the lines is already refused (`CalculateOrderRequestCheckoutService.php:117`), and submit already needs every line fillable.
+- Reserving stock. Stock can change between the list and submit; submit's existing check is the last word.
+
+## Files
+
+| Layer | File |
+|---|---|
+| New service | `app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php` |
+| Delegates to it | `CalculateOrderRequestCheckoutService.php` (no behavior change) |
+| List | `ListServingPharmaciesForCustomerService.php`, `app/Http/Resources/Landlord/Api/V1/PharmacyResource.php` |
+| Item writes | `CreateOrderRequestItemService.php`, `UpdateOrderRequestItemService.php` |
+| Messages | `lang/en/app.php`, `lang/ar/app.php` |
+| Tests | `tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php`, `CustomerPharmacyListTest.php`, `CustomerOrderRequestTest.php`; helpers in `tests/Landlord/Traits/StocksPharmacyItems.php` |
```

### docs/rules/php-layers.md (+1 -0)
```diff
diff --git a/docs/rules/php-layers.md b/docs/rules/php-layers.md
index 61af9ba0c..096feb645 100644
--- a/docs/rules/php-layers.md
+++ b/docs/rules/php-layers.md
@@ -101,3 +101,4 @@ ## Shape and configuration (`L`, continued)
 - **`L25` Never `Log::error(...)`, never `response()->json(...)` in a controller; use the log helpers and response helpers.** · mechanical
 - **`L26` A wallet invoice for a purchase is always created, even when the purchase cannot be found:** the invoice takes a null `invoiceable_id` and its note is prefixed `[unlinked|mp_shipment_id:X]`, so the audit trail is never broken and the id stays queryable. Never return early from `createWalletInvoiceForPurchase` when the purchase is missing. (floor: Major)
 - **`L27` Code must survive a long-running worker (Horizon, a Kafka consumer) reusing one booted app across jobs: never inject the request, the container or the config repository into a singleton's constructor (resolve them inside a closure, or register with `scoped()` or `bind()`), and never append to a static property.** Why: a worker keeps singletons and statics in memory between jobs, so captured context hands one tenant's or user's data to the next job and a growing static array leaks memory until the worker restarts.
+- **`L28` A CrudService read returns models or collections, and a `BaseService` helper (`findBy`, `findByIds`, `firstBy`, `valueBy`) is used before a new query method is added.** The caller filters or maps the collection it gets back (`findBy('wallet_invoice_id', $id)->whereNull('invoice_return_id')`). Money figures are worked out from those models in the owning calculator (`InsuranceAmountCalculatorService` for insurance amounts), never inside the CrudService or repeated in each business service. Why: a method that returns one computed number serves one caller, and the same sum or scaling ends up copied in several services.
```

### tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php (+381 -28)
```diff
(diff of 542 lines cut: 16 changed places; the first 100 lines, then the hunk headers)
diff --git a/tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php b/tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php
index 4c348a8e7..dd28a2782 100644
--- a/tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php
+++ b/tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php
@@ -56,7 +56,9 @@
 use Laravel\Sanctum\Sanctum;
 use Mockery;
 use PHPUnit\Framework\Attributes\DataProvider;
+use PHPUnit\Framework\Attributes\Group;
 use Tests\Landlord\BaseLandlordTestCase;
+use Tests\Landlord\Traits\StocksPharmacyItems;
 use Tests\Landlord\Traits\WithTenantDatabase;
 
 /**
@@ -64,6 +66,7 @@
  */
 class CustomerOrderRequestTest extends BaseLandlordTestCase
 {
+    use StocksPharmacyItems;
     use WithTenantDatabase;
 
     private const URL = '/api/v1/customer/order-requests/items';
@@ -84,6 +87,9 @@ class CustomerOrderRequestTest extends BaseLandlordTestCase
 
     private Tenant $testTenant;
 
+    /** A pharmacy serving the request's area that stocks every covered product the test creates, so item writes pass the stock check unless a test opts out. */
+    private Pharmacy $backgroundPharmacy;
+
     protected function setUp(): void
     {
         parent::setUp();
@@ -176,6 +182,9 @@ protected function setUp(): void
             'grand_total' => 0,
             'is_chronic' => false,
         ]);
+
+        // A pharmacy in the request's area holds every covered product, so adding items isn't refused for stock
+        $this->backgroundPharmacy = $this->createPharmacy();
     }
 
     /**
@@ -457,6 +466,8 @@ public function test_customer_can_add_product_when_existing_item_loses_coverage(
 
         $secondProduct->contractedCategories()->attach($secondCategory->id);
 
+        $this->setPharmacyPrice($this->backgroundPharmacy, $secondProduct, 50);
+
         $this->postJson(self::URL, $this->createItemPayload($secondProduct, 1))
             ->assertCreated()
             ->assertJsonCount(2, 'items');
@@ -552,24 +563,334 @@ public function test_unauthenticated_customer_cannot_add_order_request_item(): v
     }
 
     /**
-     * Create an active global product covered by the insurance company.
+     * @group pharmacy-stock
+     * @group pharmacy-stock-w
+     * @group pharmacy-stock-w1
+     * @group pharmacy-stock-w3
+     */
+    public function test_add_item_accepts_a_quantity_up_to_the_stock_in_large_units_and_refuses_above_it(): void
+    {
+        // Only the background pharmacy holds Panadol: 50 small units, which is 2.5 large units of 20
+        Sanctum::actingAs($this->customer);
+        $panadol = $this->createUnstockedPanadol();
+        $this->setPharmacyPrice($this->backgroundPharmacy, $panadol, 50, stock: 50);
+
+        // 2.51 is more than any serving pharmacy holds: refused on quantity, and no line is written
+        $this->postJson(self::URL, $this->createItemPayload($panadol, 2.51))->assertUnprocessable()->assertJsonPath('errors.0.key', 'quantity');
+        $this->assertDatabaseMissing('order_request_items', ['order_request_id' => $this->orderRequest->id], 'landlord');
+
+        // Exactly 2.5 is accepted and saved at the landlord consumer price of 50
+        $this->postJson(self::URL, $this->createItemPayload($panadol, 2.5))->assertCreated()
+            ->assertJsonPath('items.0.quantity', 2.5)->assertJsonPath('totals.subtotal', 125);
+        $this->assertDatabaseHas('order_request_items', ['order_request_id' => $this->orderRequest->id, 'product_masterfile_id' => $panadol->masterfile_id, 'quantity' => 2.5, 'unit_price' => 50, 'subtotal' => 125], 'landlord');
+    }
+
+    /**
+     * @group pharmacy-stock
+     * @group pharmacy-stock-w
+     * @group pharmacy-stock-w2
+     * @group pharmacy-stock-w11
+     */
+    public function test_add_item_checks_coverage_before_stock_and_names_the_product_that_is_out_of_stock_in_both_languages(): void
+    {
+        // Panadol is covered but held by no pharmacy; a second product is held by none and isn't covered either
+        Sanctum::actingAs($this->customer);
+        $panadol = $this->createUnstockedPanadol();
+        $uncovered = $this->createCoveredProduct(30, stockedInBackground: false);
+        $uncovered->contractedCategories()->detach();
+
+        // The uncovered product is refused for coverage, the check that needs no tenant, before stock is looked at
+        $this->withHeader('Accept-Language', 'en')->postJson(self::URL, $this->createItemPayload($uncovered, 1))
+            ->assertUnprocessable()->assertJsonPath('errors.0.key', 'product_id')
+            ->assertJsonPath('errors.0.errors.0', 'This product is not covered by the selected insurance plan.');
+
+        // Panadol is refused on quantity with the out-of-stock message in English
+        $this->withHeader('Accept-Language', 'en')->postJson(self::URL, $this->createItemPayload($panadol, 1))
+            ->assertUnprocessable()->assertJsonPath('errors.0.key', 'quantity')
...
@@ -56,7 +56,9 @@
@@ -64,6 +66,7 @@
@@ -84,6 +87,9 @@ class CustomerOrderRequestTest extends BaseLandlordTestCase
@@ -176,6 +182,9 @@ protected function setUp(): void
@@ -457,6 +466,8 @@ public function test_customer_can_add_product_when_existing_item_loses_coverage(
@@ -552,24 +563,334 @@ public function test_unauthenticated_customer_cannot_add_order_request_item(): v
@@ -845,6 +1166,9 @@ public static function ineligibleOrderRequestStates(): array
@@ -854,7 +1178,17 @@ public function test_catalog_is_fetched_before_the_order_request_lock_for_item_m
@@ -876,6 +1210,14 @@ public function test_catalog_is_fetched_before_the_order_request_lock_for_item_m
@@ -1279,6 +1621,7 @@ public function test_unavailable_pharmacy_item_is_excluded_and_blocks_submission
@@ -1290,6 +1633,9 @@ public function test_unavailable_pharmacy_item_is_excluded_and_blocks_submission
@@ -3410,10 +3756,13 @@ private function createOtherCustomer(): Customer
@@ -3432,7 +3781,11 @@ private function createPharmacy(bool $isActive = true, int $deliveryFee = 0): Ph
@@ -3453,7 +3806,7 @@ private function createPharmacy(bool $isActive = true, int $deliveryFee = 0): Ph
@@ -3466,25 +3819,12 @@ private function createPharmacy(bool $isActive = true, int $deliveryFee = 0): Ph
@@ -3519,6 +3859,19 @@ private function setPharmacyInsuranceMode(InsuranceCalculationModes $mode): void
```

### tests/Landlord/Http/Api/V1/CustomerPharmacyListTest.php (+54 -0)
```diff
diff --git a/tests/Landlord/Http/Api/V1/CustomerPharmacyListTest.php b/tests/Landlord/Http/Api/V1/CustomerPharmacyListTest.php
index c57077645..efb899af2 100644
--- a/tests/Landlord/Http/Api/V1/CustomerPharmacyListTest.php
+++ b/tests/Landlord/Http/Api/V1/CustomerPharmacyListTest.php
@@ -12,6 +12,7 @@
 use App\Services\Landlord\CrudServices\MediaService;
 use Illuminate\Http\UploadedFile;
 use Illuminate\Support\Facades\DB;
+use Illuminate\Support\Facades\Log;
 use Illuminate\Support\Facades\Queue;
 use Illuminate\Support\Facades\Storage;
 use Laravel\Sanctum\Sanctum;
@@ -274,4 +275,57 @@ public function test_customer_cursor_list_has_no_next_page_when_all_serving_tena
             ->assertJsonPath('meta.next_cursor', null)
             ->assertJsonMissingPath('pagination');
     }
+
+    /**
+     * @group pharmacy-stock
+     * @group pharmacy-stock-u
+     * @group pharmacy-stock-u1
+     */
+    public function test_customer_list_with_lines_stays_an_empty_page_and_logs_the_tenant_when_its_database_is_unreachable(): void
+    {
+        // The customer's open request in Smouha has two lines, and every pharmacy serving Smouha belongs to the pool's tenant, whose database doesn't exist
+        Queue::fake();
+        $orderRequest = $this->createOrderRequest($this->customer, OrderRequestStatus::OPEN, $this->locations['Smouha']['key']);
+        $this->addOrderRequestLine($orderRequest, $this->createCatalogProduct(english: 'Panadol 500', arabic: 'بنادول 500'));
+        $this->addOrderRequestLine($orderRequest, $this->createCatalogProduct(english: 'Augmentin 1g', arabic: 'أوجمنتين 1 جم'));
+        $log = Log::spy();
+
+        // The list is an empty last page, not a server error
+        Sanctum::actingAs($this->customer);
+        $this->getJson(self::CUSTOMER_URL)
+            ->assertOk()
+            ->assertJsonCount(0, 'data')
+            ->assertJsonPath('links.next', null)
+            ->assertJsonPath('meta.next_cursor', null);
+
+        // The unreachable tenant is logged as an error with its id
+        $log->shouldHaveReceived('error')->withArgs(fn (string $message, array $context = []): bool => (string) ($context['tenant_id'] ?? '') === (string) $this->tenant->id)->atLeast()->once();
+    }
+
+    /**
+     * @group pharmacy-stock
+     * @group pharmacy-stock-u
+     * @group pharmacy-stock-u2
+     */
+    public function test_add_item_is_refused_as_out_of_stock_and_logs_the_tenant_when_its_database_is_unreachable(): void
+    {
+        // The customer's open request in Smouha and a product its insurance company covers; every pharmacy serving Smouha belongs to the unreachable tenant
+        Queue::fake();
+        $orderRequest = $this->createOrderRequest($this->customer, OrderRequestStatus::OPEN, $this->locations['Smouha']['key']);
+        $product = $this->createCatalogProduct(english: 'Panadol 500', arabic: 'بنادول 500');
+        $this->coverProductFor($orderRequest, $product);
+        $log = Log::spy();
+
+        // The item is refused on quantity with the out-of-stock message, not a server error
+        Sanctum::actingAs($this->customer);
+        $this->withHeader('Accept-Language', 'en')
+            ->postJson('/api/v1/customer/order-requests/items', ['product_id' => $product->id, 'quantity' => 1])
+            ->assertUnprocessable()
+            ->assertJsonPath('errors.0.key', 'quantity')
+            ->assertJsonPath('errors.0.errors.0', 'Panadol 500 is not available in this quantity at any pharmacy that delivers to your area.');
+
+        // No line is written, and the unreachable tenant is logged as an error with its id
+        $this->assertDatabaseMissing('order_request_items', ['order_request_id' => $orderRequest->id], 'landlord');
+        $log->shouldHaveReceived('error')->withArgs(fn (string $message, array $context = []): bool => (string) ($context['tenant_id'] ?? '') === (string) $this->tenant->id)->atLeast()->once();
+    }
 }
```

### tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php (+369 -0)
```diff
(diff of 375 lines cut: 1 changed places; the first 100 lines, then the hunk headers)
diff --git a/tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php b/tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php
new file mode 100644
index 000000000..1d0be84d4
--- /dev/null
+++ b/tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php
@@ -0,0 +1,369 @@
+<?php
+
+declare(strict_types=1);
+
+namespace Tests\Landlord\Http\Api\V1;
+
+use App\Enum\OrderRequestStatus;
+use App\Enum\Status;
+use App\Models\Landlord\Customer;
+use App\Models\Landlord\OrderRequest;
+use App\Models\Landlord\OrderRequestItem;
+use App\Models\Landlord\Product;
+use App\Models\Landlord\Tenant;
+use App\Models\Tenant\InsuranceCompany;
+use Illuminate\Support\Facades\Queue;
+use Illuminate\Testing\TestResponse;
+use Laravel\Sanctum\Sanctum;
+use Tests\Landlord\BaseLandlordTestCase;
+use Tests\Landlord\Traits\CreatesOrderRequests;
+use Tests\Landlord\Traits\SetsUpCustomerPharmacyPool;
+use Tests\Landlord\Traits\StocksPharmacyItems;
+use Tests\Landlord\Traits\WithTenantDatabase;
+
+/**
+ * The customer's pharmacy list reads pharmacy stock: a pharmacy is listed only when it can fill at least one line of the customer's open order request, with a stock block per pharmacy.
+ *
+ * Every test starts from the location and pharmacy pool of SetsUpCustomerPharmacyPool. Three pharmacies of one tenant serve Smouha: main (Egypt fee 500), falls_back (Alexandria fee 80)
+ * and free_delivery (Smouha fee 0), in that id order. The pool's tenant uses the shared test tenant database, so the stock saved for it rolls back with each test.
+ * The customer has an open request in Smouha, and the tenant supports its insurance company. Stock is in small units; a line's quantity is in large units (stock ÷ dosage_form_count).
+ */
+class CustomerPharmacyStockTest extends BaseLandlordTestCase
+{
+    use CreatesOrderRequests;
+    use SetsUpCustomerPharmacyPool;
+    use StocksPharmacyItems;
+    use WithTenantDatabase;
+
+    private const CUSTOMER_URL = '/api/v1/customer/pharmacies';
+
+    private const GENERAL_URL = '/api/v1/pharmacies';
+
+    private Customer $customer;
+
+    private OrderRequest $orderRequest;
+
+    private InsuranceCompany $tenantInsuranceCompany;
+
+    /** @var array<string, string> tenant pharmacy ids of the serving pool pharmacies, by short name */
+    private array $tenantPharmacies = [];
+
+    private Product $panadol;
+
+    private Product $augmentin;
+
+    private Product $brufen;
+
+    protected function setUp(): void
+    {
+        parent::setUp();
+        Queue::fake();
+
+        // The pool hangs on the test tenant itself, so its stock rows roll back with the test
+        $testTenant = Tenant::current();
+        $this->assertInstanceOf(Tenant::class, $testTenant);
+        $this->setUpCustomerPharmacyPool(tenant: $testTenant);
+
+        // Each of the three pharmacies that serve Smouha gets its own tenant pharmacy
+        foreach (['main', 'falls_back', 'free_delivery'] as $name) {
+            $this->tenantPharmacies[$name] = $this->linkTenantPharmacy($this->tenant, $this->pharmacies[$name]);
+        }
+
+        // The customer has an open request in Smouha, and the tenant supports its insurance company
+        $this->customer = $this->createCustomer();
+        $this->orderRequest = $this->createOrderRequest($this->customer, OrderRequestStatus::OPEN, $this->locations['Smouha']['key']);
+        $this->tenantInsuranceCompany = InsuranceCompany::factory()->active()->create(['template_insurance_company_id' => $this->orderRequest->insurance_company_id]);
+
+        // The three products of the scenarios, with the small units in one large unit
+        $this->panadol = $this->createCatalogProduct(english: 'Panadol 500', arabic: 'بنادول 500', dosageFormCount: 20);
+        $this->augmentin = $this->createCatalogProduct(english: 'Augmentin 1g', arabic: 'أوجمنتين 1 جم', dosageFormCount: 14);
+        $this->brufen = $this->createCatalogProduct(english: 'Brufen 400', arabic: 'بروفين 400', dosageFormCount: 30);
+
+        // Names in the stock block follow the request's language
+        $this->withHeader('Accept-Language', 'en');
+    }
+
+    /**
+     * @group pharmacy-stock
+     * @group pharmacy-stock-l
+     * @group pharmacy-stock-l1
+     * @group pharmacy-stock-l9
+     * @group pharmacy-stock-l10
+     * @group pharmacy-stock-l11
+     */
+    public function test_customer_list_shows_each_pharmacys_stock_and_drops_pharmacies_that_fill_no_line(): void
...
@@ -0,0 +1,369 @@
```

### tests/Landlord/Traits/CreatesOrderRequests.php (+49 -0)
```diff
diff --git a/tests/Landlord/Traits/CreatesOrderRequests.php b/tests/Landlord/Traits/CreatesOrderRequests.php
index 3262a483b..9098e3cdb 100644
--- a/tests/Landlord/Traits/CreatesOrderRequests.php
+++ b/tests/Landlord/Traits/CreatesOrderRequests.php
@@ -5,13 +5,17 @@
 namespace Tests\Landlord\Traits;
 
 use App\Enum\OrderRequestStatus;
+use App\Models\Landlord\ContractedCategory;
 use App\Models\Landlord\Customer;
 use App\Models\Landlord\CustomerInsuranceCard;
 use App\Models\Landlord\InsurancePaymentContribution;
 use App\Models\Landlord\InsurancePaymentType;
 use App\Models\Landlord\MedicalInsuranceCompany;
 use App\Models\Landlord\OrderRequest;
+use App\Models\Landlord\OrderRequestItem;
 use App\Models\Landlord\Pharmacy;
+use App\Models\Landlord\Product;
+use Illuminate\Support\Str;
 
 /**
  * Builds customers and order requests (with the insurance card and company every request needs) in the landlord database.
@@ -62,4 +66,49 @@ protected function createOrderRequest(Customer $customer, OrderRequestStatus $st
 
         return $orderRequest;
     }
+
+    /**
+     * An active global product priced 50, with its English and Arabic names and the number of small units in one large unit.
+     */
+    protected function createCatalogProduct(string $english, string $arabic, int $dosageFormCount = 20): Product
+    {
+        /** @var Product $product */
+        $product = Product::factory()->active()->create([
+            'masterfile_id' => (string) Str::ulid(),
+            'name' => ['en' => $english, 'ar' => $arabic],
+            'consumer_price' => 50,
+            'dosage_form_count' => $dosageFormCount,
+            'tenant_id' => null,
+        ]);
+
+        return $product;
+    }
+
+    /**
+     * Puts the product in a new contracted category of the request's insurance company, so the request's card covers it.
+     */
+    protected function coverProductFor(OrderRequest $orderRequest, Product $product): void
+    {
+        /** @var ContractedCategory $category */
+        $category = ContractedCategory::factory()->create(['is_active' => true, 'tenant_id' => null]);
+        MedicalInsuranceCompany::query()->findOrFail($orderRequest->insurance_company_id)->contractedCategories()->attach($category->id, ['ulid' => (string) Str::ulid(), 'commission_rate' => 10, 'rx_commission_rate' => 5]);
+        $product->contractedCategories()->attach($category->id);
+    }
+
+    /**
+     * Adds a line priced 50 a unit to the request. Lines keep the order they are added in.
+     */
+    protected function addOrderRequestLine(OrderRequest $orderRequest, Product $product, float $quantity = 1): OrderRequestItem
+    {
+        /** @var OrderRequestItem $line */
+        $line = OrderRequestItem::query()->create([
+            'order_request_id' => $orderRequest->id,
+            'product_masterfile_id' => $product->masterfile_id,
+            'quantity' => $quantity,
+            'unit_price' => 50,
+            'subtotal' => round(50 * $quantity, 2),
+        ]);
+
+        return $line;
+    }
 }
```

### tests/Landlord/Traits/SetsUpCustomerPharmacyPool.php (+5 -2)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -29,14 +29,17 @@ trait SetsUpCustomerPharmacyPool
```

### tests/Landlord/Traits/StocksPharmacyItems.php (+114 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,114 @@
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

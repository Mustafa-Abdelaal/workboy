# What changed: feat(insurance) [17703] |  final reject an item after final approval (DEV)

> **Read this first**
> PR 17174, `pivot/stg/17703-final-reject-item-after-final-approval` into development. 77 files, +6089 -271, up to commit `4f6c76833b`.
> Order: routes table, schema, the flows (most important first), file by file, then QC checks written in screen names.
> Drafted by claude-haiku-5-5 from the diff. "(corrected)" means a reviewer or the deep check fixed the entry after reading the code.

**What the PR does:** Adds a final reject for one line of a claim that already passed Final Approval. The line's share leaves pending (or the paid balance, if the payout ran) and goes into rejected figures on both wallets, the claim and the statement. A later return of that line takes back exactly the booked share. The action is refused once the claim's statement, or a statement holding one of its return rows, took money. Payout activation now locks the claim and recalculates the amount under the lock. The Marketplace sync is queued after commit. Since the last review, three changes landed: a backfill of the sold RX rate on lines of claims at Final Approval, recalculation of the return rows' statements when the last line's reject rejects the whole claim, and test fixes for PHPUnit 13. One open comment remains: the return sync reads the statement's status without a lock. The customer stock-check files in this diff came from PR 17173 through the staging merge and are reviewed there. Tests were not run for this review. (corrected)

---

# 1. Routes and screens affected

| # | Screen | Method | URI | Severity | What changed |
|---|--------|--------|-----|----------|--------------|
| 1 | Landlord > Insurance invoice review (Livewire component [`InsuranceInvoiceReview`](# "App\Livewire\Landlord\InsuranceInvoiceReview"), route file not opened) | POST | `Livewire action `finalRejectItem` (sent through the Livewire update endpoint)` | **High** | Added a final reject button on each line of a claim at Final Approval. It asks for a reason and moves only that line's share. On the last remaining line it final-rejects the whole claim. (corrected) |
| 2 | Landlord > Rx credit insurance invoices (action history for a claim) | GET | `rx-credit-insurance-invoices/{wallet_invoice}/approval-actions-history/{action_type?}` | **Medium** | Added the new action type to the default history list. The history now includes item final rejects. |
| 3 | Landlord > Rx credit insurance invoices (index list) | GET | `rx-credit-insurance-invoices` | **Low** | Added a badge label and colour for the new action. Changed the action badge text in the index view. |
| 4 | Scheduled insurance payout run (no screen) | CLI | `insurance-payouts:activate (command [`ActivateEligibleInsurancePayouts`](# "App\Console\Commands\ActivateEligibleInsurancePayouts"))` | **High** | Payout activation now locks the claim and recalculates the amount under the lock. A claim whose every line is rejected is stamped paid without moving money. |
| 5 | Customer app > Pharmacy list | GET | `/customer/pharmacies` | **Low** | Changed the list. When the open request has lines, only pharmacies that can fill at least one line are listed. Each one gets a stock block. |
| 6 | Customer app > Add item to order request | POST | `/customer/order-requests/items` | **Low** | Added a stock check. A new line or a higher quantity is refused when the chosen pharmacy, or any serving pharmacy, cannot fill it. |
| 7 | Customer app > Change item quantity on order request | PATCH | `/customer/order-requests/items/{item}` | **Low** | Added the same stock check for a raised quantity. Lowering a quantity is never refused. |

**Look at first**

- `FinalRejectInsuranceItemService.php`: `canFinalReject()` already refuses a statement that took money, but the PR says that refusal is a follow-up.
- `ActivatePendingBalance.php`: The Marketplace copy reads the settled payout amount.
- `2026_12_14_100000_backfill_contracted_rx_commission_rate_on_final_approval_invoice_items.php`: The migration calls live app services.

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

**Tenant DB:** Added a one-off tenant backfill. It fills contracted_rx_commission_rate on lines of claims at Final Approval by working the rate back from each line's stored RX money.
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
- Claims still in review at deploy are skipped, so their lines take today's rate once they reach Final Approval.
- The migration calls live app services, so a later change to InsuranceWalletInvoiceService changes what it does on a fresh database.
- Lines whose rate cannot be read stay empty. Check the logged counts on staging.
- The read-back rate can differ from the true rate by a rounding step, worth at most about one cent on the line.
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

#### `FinalRejectInsuranceItemService.php` (new, 310 lines, corrected)
`app/Services/Landlord/BusinessServices/InsuranceInvoices/`

- Added canFinalReject(): Says whether the line is still pending, not returned, and no statement holding the claim or its return rows took money. Reads only.
- Added itemIdsOnStatementsThatTookMoney(): Returns every line id when a statement took money, so the screen shows no button. Reads only.
- Added handle(): Runs the reject under the claim lock, then queues statement recalculations and the Marketplace withdrawal after commit.
- **Why:** The owner asked for an item-level final reject on an approved claim, with the wallets and statement kept in step.
- **Watch out:** The PR description still lists the statement-took-money refusal as a follow-up, but this file already does it.

#### `InsuranceWalletInvoicesActionsService.php` (changed, +34 -17, corrected)
`app/Services/Landlord/BusinessServices/InsuranceInvoices/`

- Changed finalReject(): Passes fromItemFinalReject down to the reject listener.
- Changed approveAndSync(): Queues recalculation for the claim's statement and for its return rows' statements that have not taken money.
- Changed approveAndSyncUnderClaimLock(): Returns the claim's statement and its return rows' statements.
- **Why:** A whole-claim action changes the return rows' status too, and those rows can sit on later statements.
- **Watch out:** The return-statement recalculation runs on every whole-claim action, not only the item path. That fixes a gap that already existed on main.

#### `UpdateInsuranceInvoiceService.php` (changed, +218 -50)
`app/Services/Landlord/BusinessServices/`

- Changed `update()`: Runs the edit inside both database transactions and returns the item's booked share when it was an item final reject.
- Changed `updateUnderClaimLock()`: Reads the claim's booked figures before the edit, then the figures after it, and works out the moves.
- Added `bookedBeforeItemFinalReject()`: Reads the claim's figures before the line is flagged.
- Added `loadTenantClaim()`: Loads the pharmacy's claim with its sale, returns and line relations.
- **Why:** One place moves the money for any claim edit, so the item reject goes through the same lock.
- **Watch out:** The claim-loading query was moved into `loadTenantClaim()`. Check that nothing else still uses the old inline version.

#### `InsuranceStatementService.php` (changed, +29 -2, corrected)
`app/Services/Landlord/CrudServices/`

- Changed recalculateBalance(): Adds the claims' rejected_items_amount to the rejected balance, whatever the claim's status.
- Changed moveWalletInvoiceToAnotherStatement(): Queues a recalculation for both statements after commit. Both statements are already locked and refused when they took money.
- Added getUncollectedIds(): Returns the statements that have not taken money yet.
- **Why:** Item final rejects change the rejected figure, so the statement total must include them.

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

#### `SyncInsuranceWalletInvoiceToLandlordService.php` (changed, +110 -17, corrected)
`app/Services/Tenant/BusinessServices/Insurance/`

- Added readAmountsUnderClaimLock(): Re-reads the return's line under the claim lock, then works out the amounts.
- Added rejectedReturnAmount(): A final-rejected line gives back its stored share. A line rejected in review gives back its own value.
- Changed reverseReturn(): Takes the share off the claim's rejected figures. It leaves the landlord figure alone when the claim's statement took money.
- Added finalRejectedShareStaysInClaim(): Says whether the line's sale line is still on the landlord claim.
- **Why:** A return of a final-rejected line must give back the same share the reject booked.
- **Watch out:** reverseReturn() reads the claim's statement status without a lock, so a statement payment committing at the same moment is not waited for. This comment is still open.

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

#### `ActivatePendingBalance.php` (changed, +44 -4, corrected)
`app/Listeners/Tenants/Wallet/`

- Changed handle(): Locks the claim, recalculates the amount, moves it, then settles it on the event for the Marketplace listener.
- **Why:** The amount must count an item final reject that committed while the payout waited.

#### `RejectActivatedBalance.php` (changed, +14 -4)
`app/Listeners/Tenants/Wallet/`

- Changed `handle()`: For an item final reject, reads the paid state from the pharmacy claim and settles the amount before the line is flagged. It skips the landlord balance decrement for item rejects.
- **Why:** An item reject must not lower the landlord insurance company's balance.
- **Watch out:** The paid state comes from the pharmacy claim for item rejects and from the landlord batch for whole-claim rejects. The two can disagree for a moment, as the code comment says.

#### `SyncInsuranceWalletBalanceToMarketplace.php` (changed, +22 -6, corrected)
`app/Listeners/Tenants/WalletInvoice/`

- Changed shouldQueue(): Skips a payout already paid out, and a final reject that was not paid out. Also accepts the new item event.
- Changed handle(): Treats an item final reject as a reversal and reports the amount the reject listener settled.
- **Why:** The Marketplace must hear only about money that really moved and committed.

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

#### `landlordPermissionList.php` (changed, +1 -0, corrected)
`config/`

- Adds the item final reject permission to the landlord permission list. [`SyncPermissionsCommand`](# "App\Console\Commands\SyncPermissionsCommand") creates it in each environment.
- **Why:** Acceptance criterion 4 asks for a dedicated permission.
- **Watch out:** Only super admins pass it after deploy. Every other role must be granted it by hand.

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

#### `PharmacyStockAvailabilityService.php` (new, 162 lines, corrected)
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

- Added `handle()`: Walks serving pharmacies tenant by tenant and stops at the first that can fill the line.
- Added `availableItems()`: Checks that the pharmacy item is active, sold at a price, and holds enough stock.
- Added `pharmacyItems()`: Reads stock for several pharmacies of one tenant in one query.
- Added `fillableItemsByPharmacy()`: Visits one tenant, checks its insurance support, and returns the fillable lines per pharmacy.
- **Why:** The branch merged staging after PR 17173 landed there, so the diff against main carries it.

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

#### `php-layers.md` (changed, +1 -0, corrected)
`docs/rules/`

- Adds rule L28 on CrudService reads and on working out money figures in the calculator. It sits on the 17703 feature branch.
- **Why:** The rule was written while building the amount calculator.
- **Watch out:** CLAUDE.md says general rule changes go in their own PR off main.

## Other changes

#### `insurance-final-reject-item.md` (new, 115 lines, corrected)
`docs/feature/`

- Design doc for the item final reject: decisions, money paths, payout race, Marketplace and statement rules. It matches the code, including the paid-statement refusal, the unsynced-return refusal and the sold RX rate backfill.
- **Why:** It is the feature doc that ships with the code.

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

- [ ] **Final reject one line before payout**
  - **Setup:** A claim is at Final Approval on a delayed payout plan, and its payout has not run. The user has the Final reject insurance invoice item permission.
  - **Do:** Open the claim, click Final reject on one line, type a reason and confirm.
  - **Expect:** The line shows Final rejected. The claim total drops by the line's share. The pharmacy credit wallet's pending balance drops and its rejected balance rises by the same amount.
- [ ] **Final reject one line after payout**
  - **Setup:** A claim at Final Approval whose payout already ran.
  - **Do:** Final-reject one line with a reason.
  - **Expect:** The share leaves the pharmacy credit wallet's balance, not pending. The Marketplace wallet shows one withdrawal of that share.
- [ ] **Last remaining line rejects the whole claim**
  - **Setup:** A claim at Final Approval where every other line is already rejected or returned.
  - **Do:** Final-reject the last line with a reason.
  - **Expect:** The claim becomes Final rejected. The money moves once, and the history shows both the item reject and the claim reject with the same reason.
- [ ] **Reason is required**
  - **Setup:** A claim at Final Approval and a user with the permission.
  - **Do:** Open the final reject dialog, leave the reason empty and confirm.
  - **Expect:** The screen asks for a reason and nothing changes.
- [ ] **No button without the permission**
  - **Setup:** A user who has the whole-claim final reject permission but not the item one.
  - **Do:** Open a claim at Final Approval.
  - **Expect:** No final reject button shows on any line.
- [ ] **No button on a statement that took money**
  - **Setup:** A claim, or one of its returns, sits on a statement that is Partially collected or Collected.
  - **Do:** Open the claim.
  - **Expect:** No final reject button shows on any line.
- [ ] **Returning a final-rejected line**
  - **Setup:** A line was final-rejected and its statement has not taken money.
  - **Do:** Return that line from the pharmacy POS.
  - **Expect:** The pharmacy credit wallet's rejected balance drops by the line's share. The statement's rejected total drops by the same landlord share after a short delay.
- [ ] **Arabic screen**
  - **Setup:** Switch the landlord to Arabic.
  - **Do:** Open the final reject dialog and complete a reject.
  - **Expect:** The button, dialog, badge, messages and history label all show in Arabic.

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

You are reviewing part of a pull request: final reject of an approved claim line. Your job is to find what would really go wrong for the
people who use this code, prove it from the code, and write it up so the owner can judge it without opening the code.

You may read anything in the worktree (the current directory) and run read-only git commands. You may not change any
file. The change you review is `git diff e936ba0af28ddf55f26ba6f1812ed4959c156c65...3ad7b4dd191df608b30536120f4b714aedbb7cb9`; read one file's change with
`git diff e936ba0af28ddf55f26ba6f1812ed4959c156c65...3ad7b4dd191df608b30536120f4b714aedbb7cb9 -- <path>`, and the base version of a line with `git blame` or `git show e936ba0af28ddf55f26ba6f1812ed4959c156c65:<path>`.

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
> PR 17174, `pivot/stg/17703-final-reject-item-after-final-approval` into development. 76 files, +5944 -266, up to commit `3ad7b4dd19`.
> Order: routes table, schema, the flows (most important first), file by file, then QC checks written in screen names.
> Drafted by claude-haiku-5-5 from the diff. "(corrected)" means a reviewer or the deep check fixed the entry after reading the code.

**What the PR does:** Adds a per-line final reject for a claim (one insurance sale's wallet invoice) that already reached Final Approval. The line's share moves from pending, or from the paid balance if the payout ran, into rejected on both the landlord and the pharmacy side, and a later return of that line takes back the same share. The branch also carries story 17705 (pharmacy stock checks in the customer app), which the PR text does not mention, and the code already refuses item final rejects on paid statements even though the PR text lists that as a follow-up.

---

# 1. Routes and screens affected

| # | Screen | Method | URI | Severity | What changed |
|---|--------|--------|-----|----------|--------------|
| 1 | Landlord > Insurance invoice review, Final Reject button on each line | POST | `/livewire/update, Livewire action finalRejectItem on [`InsuranceInvoiceReview`](# "App\Livewire\Landlord\InsuranceInvoiceReview") (the page's own URI is not in this diff)` | **High** | Added finalRejectItem() in [`InsuranceInvoiceReview`](# "App\Livewire\Landlord\InsuranceInvoiceReview"). It checks the permission, that the claim is still at Final Approval, and that a reason was typed. Then it calls [`FinalRejectInsuranceItemService`](# "App\Services\Landlord\BusinessServices\InsuranceInvoices\FinalRejectInsuranceItemService"). |
| 2 | Pharmacy > Rx credit insurance invoices > approval history panel | GET | `rx-credit-insurance-invoices/{wallet_invoice}/approval-actions-history/{action_type?} (routes/tenant.php)` | **Medium** | The default history now includes action 27, the item final reject. The history text (notes and item name) is now escaped before it is shown. |
| 3 | Pharmacy > Rx credit insurance invoices (list) | GET | `rx-credit-insurance-invoices (routes/tenant.php)` | **Low** | Notes and item names in the history panel are escaped. The action badge colour list includes action 27. |
| 4 | Scheduled insurance payout run (no screen) | CLI | `app/Console/Commands/ActivateEligibleInsurancePayouts.php (command signature not read; it reaches ActivatePendingBalance through the payout job)` | **High** | Payout activation now locks the claim and recalculates the amount under the lock. A claim whose lines are all rejected is stamped paid without moving money. |
| 5 | Pharmacy > Insurance sale return (return sync to the landlord, no screen of its own) | CLI | `queued job app/Jobs/Tenant/SyncInsuranceWalletInvoiceToLandlordJob.php (no screen)` | **High** | A return of a final rejected line takes back the share booked at the reject, not the line's recalculated value. The landlord claim's rejected figure is reduced when the statement has not taken money yet. |
| 6 | Customer app > Pharmacy list | GET | `/customer/pharmacies (from docs/feature/customer-pharmacy-stock-validation.md; not found by grep in routes/, so unverified)` | **Medium** | When the open order request has lines, the list keeps only pharmacies that can fill at least one line. Each pharmacy gets a stock block with the count of lines it can fill and the missing lines. |
| 7 | Customer app > Add or change an item in the order request | POST | `/customer/order-requests/items (POST) and /customer/order-requests/items/{item} (PATCH), from the feature doc; not verified in routes/` | **Medium** | A new line, or a higher quantity, is refused when the selected pharmacy cannot fill it at that quantity. With no pharmacy selected, it is refused when no serving pharmacy can fill it. |

**Look at first**

- `FinalRejectInsuranceItemService.php`: The PR text says refusing item rejects on paid statements is a follow-up, but statementTookMoney() already refuses them.
- `PharmacyStockAvailabilityService.php`: Story 17705 (customer pharmacy stock) is bundled into this PR, and the PR text does not mention it.
- `SyncInsuranceWalletBalanceToMarketplace.php`: The queued Marketplace listener serialises the event when it is queued. settle() and settleAmount() must run first, which depends on listener order in EventServiceProvider.
- `UpdateInsuranceInvoiceService.php`: I did not read the share and wallet-move code in this file, only its signature and hunk headers.
- `InsuranceStatementService.php`: The statement's rejected figure now includes rejected_items_amount for every claim, including fully returned ones.

---

# 2. Schema changes

**Tenant DB, table `invoice_items`:** Tenant database. Adds two nullable decimal columns to invoice_items: the pharmacy share and the landlord share booked on a final reject.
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

**Tenant DB, table `invoice_items`:** Tenant database. Adds nullable decimal(5,2) contracted_rx_commission_rate to invoice_items: the RX commission rate each line was last priced at.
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

**Landlord DB, table `landlord`:** Landlord database. Adds decimal(10,2) rejected_items_amount, default 0, to wallet_invoices: the part of an approved claim's amount that item final rejects took out.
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

- The PR text says one tenant migration. There are two tenant migrations, this one and the one below.
- Shares are stored to cents, so a later return takes back the stored cents.
- I did not check the unit of the rate column against the calculator. Lines priced before this migration stay null and take today's rate.
- The default of 0 is on purpose, for the zero-downtime deploy, as the migration comment says. Old code never writes this column.

---

# 3. The flows, most important first

5 flows. Each one says how the pieces connect. Method-level detail is in section 4.

## Flow 1. Reviewer final-rejects one line of an approved claim

1. Entry point. Added finalRejectItem() in [`InsuranceInvoiceReview`](# "App\Livewire\Landlord\InsuranceInvoiceReview"). It checks the permission, that the claim is still at Final Approval, and that a reason was typed. Then it calls the new service.
2. Service. Added handle() in [`FinalRejectInsuranceItemService`](# "App\Services\Landlord\BusinessServices\InsuranceInvoices\FinalRejectInsuranceItemService"). It opens the pharmacy's database, locks the pharmacy's copy of the claim, and refuses when a statement already took money.
3. Last-line branch. In finalRejectUnderClaimLock(), a line that is the last approved one makes the whole claim final rejected through [`InsuranceWalletInvoicesActionsService`](# "App\Services\Landlord\BusinessServices\InsuranceInvoices\InsuranceWalletInvoicesActionsService"). Its share is stored on the line.
4. Money move. Changed update() in [`UpdateInsuranceInvoiceService`](# "App\Services\Landlord\BusinessServices\UpdateInsuranceInvoiceService"). The line's share leaves the claim's pending amount, or the paid balance if paid out, and goes into rejected. The landlord claim keeps the rejected figure in rejected_items_amount.
5. Pharmacy side. Changed handle() in [`RejectActivatedBalance`](# "App\Listeners\Tenants\Wallet\RejectActivatedBalance"). For an item reject it takes the share from the pharmacy's pending or balance bucket, and it does not touch the landlord insurance company's balance.
6. Marketplace. If the claim was already paid out, [`InsuranceItemFinalRejectedFromBalance`](# "App\Events\Tenants\WalletInvoice\InsuranceItemFinalRejectedFromBalance") is fired after commit. [`SyncInsuranceWalletBalanceToMarketplace`](# "App\Listeners\Tenants\WalletInvoice\SyncInsuranceWalletBalanceToMarketplace") is queued after commit and takes the amount back on the Marketplace.

Small supporting changes: Permission enum and its list, the policy method, status and action enums, lang strings, the Livewire view, and the design doc.

## Flow 2. Payout activation after a final reject

1. Entry point. handle() in [`ActivatePendingBalance`](# "App\Listeners\Tenants\Wallet\ActivatePendingBalance") runs from the scheduled payout run.
2. Lock. It locks the pharmacy's copy of the claim first, then reloads the claim. This is the same lock order as the item reject, so a reject that committed while it waited is counted.
3. Stop cases. If the claim is already stamped paid, it stops. If every line is rejected or returned, it stamps the claim and its return rows paid without moving money, because the reject already took the money out of pending.
4. Amount. Otherwise it recalculates the payout amount under the lock with calculatePayoutBalanceAmount() and moves that amount from pending to balance.
5. Event. [`InsurancePayoutActivated`](# "App\Events\Landlord\WalletInvoice\InsurancePayoutActivated") keeps the settled amount, so the Marketplace listener sends the same figure.

Small supporting changes: Tenant CRUD service loads the extra return and product relations for payout targets.

## Flow 3. Returning a final rejected line and statement totals

1. Entry point. handle() in [`SyncInsuranceWalletInvoiceToLandlordService`](# "App\Services\Tenant\BusinessServices\Insurance\SyncInsuranceWalletInvoiceToLandlordService") runs for a return row. It reads the amounts under the claim lock in readAmountsUnderClaimLock().
2. Pharmacy side. rejectedReturnAmount() gives back the share stored when the line was final rejected, through calculateReturnedFinalRejectedPharmacyShare().
3. Landlord side. reverseReturn() lowers rejected_items_amount on the landlord claim, unless the statement already took money. The share is taken back on each side with its own formula.
4. Statements. The statement is recalculated. The old statement is recalculated too when the claim sat on it and that statement has not taken money. recalculateBalance() adds rejected_items_amount to the rejected balance.

Small supporting changes: Helper flags on the claim and statement models, and the helper that tells if a sale line is still on the claim.

## Flow 4. Item pricing kept when a line is final rejected

1. Entry point. updateInvoiceItemAndRecalculate() in [`InsuranceWalletInvoiceService`](# "App\Services\Tenant\BusinessServices\WalletInvoice\InsuranceWalletInvoiceService") gets a final_rejected flag.
2. Re-pricing. recalculateInvoiceItemsInsurance() re-prices only the lines whose capped part moved, and keeps the RX commission rate each line was priced at.
3. Storage. Every pricing now saves the rate it used in contracted_rx_commission_rate. Shares are stored on the line for returns.

Small supporting changes: Casts to float in commission and reversal code.

## Flow 5. Review screen and history show the rejected line

1. Entry point. Changed details() in [`GetWalletInvoiceReviewDetailsService`](# "App\Services\Landlord\BusinessServices\WalletInvoiceReview\GetWalletInvoiceReviewDetailsService"). Each line gets a final_rejected flag, true only for a line final rejected after Final Approval.
2. API. [`WalletInvoiceDetailsResource`](# "App\Http\Resources\Landlord\Api\V1\WalletInvoiceDetailsResource") returns the flag. The review DTO documents it.
3. History. [`RxCreditInsuranceInvoicesController`](# "App\Http\Controllers\Tenants\RxCreditInsuranceInvoicesController") includes action 27 in the default history.

Small supporting changes: Badge and escaping changes in the history view.

## Not part of this feature (story 17705, customer pharmacy stock, and other unrelated edits)

- Customer stock. A new [`PharmacyStockAvailabilityService`](# "App\Services\Landlord\BusinessServices\Customer\OrderRequest\PharmacyStockAvailabilityService") owns the rule 'a pharmacy can fill this line'. The pharmacy list, the item writes and checkout all call it.
- Customer list. [`ListServingPharmaciesForCustomerService`](# "App\Services\Landlord\BusinessServices\Customer\Pharmacy\ListServingPharmaciesForCustomerService") filters and annotates pharmacies with stock. [`PharmacyResource`](# "App\Http\Resources\Landlord\Api\V1\PharmacyResource") adds the stock block.
- Item writes. [`CreateOrderRequestItemService`](# "App\Services\Landlord\BusinessServices\Customer\OrderRequest\CreateOrderRequestItemService") and [`UpdateOrderRequestItemService`](# "App\Services\Landlord\BusinessServices\Customer\OrderRequest\UpdateOrderRequestItemService") refuse lines the selected pharmacy cannot fill.
- Checkout. [`CalculateOrderRequestCheckoutService`](# "App\Services\Landlord\BusinessServices\Customer\OrderRequest\CalculateOrderRequestCheckoutService") now calls the shared service.
- Other. [`CartService`](# "App\Services\Tenant\CrudServices\CartService") eager-loads product prices for POS carts. `docs/rules/php-layers.md` adds rule L28. Neither is tied to the final reject story.

Small supporting changes: Lang strings for stock messages and the story 17705 design doc.

---

# 4. File by file, grouped by flow

Each file: status and size, its folder, then one line per method (Added or Changed), then why and watch-outs.

## Flow 1. Reviewer final-rejects one line of an approved claim

#### `InsuranceInvoiceReview.php` (changed, +53 -1)
`app/Livewire/Landlord/`

- Added `finalRejectItem()`: Checks permission, claim status and reason. Calls the service. Maps lost races to a 403, and other errors to an error message.
- Changed `mount()`: At Final Approval, finds the lines whose statement already took money.
- Changed `boot()`: Injects the new service.
- **Why:** The reviewer acts on one line from this screen.
- **Watch out:** A lost race returns a bare 403 page rather than a message the reviewer can act on.

#### `FinalRejectInsuranceItemService.php` (new, 310 lines)
`app/Services/Landlord/BusinessServices/InsuranceInvoices/`

- Added `canFinalReject()`: Read only. True when the line is pending, not returned, and its statement has not taken money.
- Added `itemIdsOnStatementsThatTookMoney()`: Lists the lines the review screen must lock.
- Added `handle()`: Runs the reject. Records the action after the claim is final rejected or its share is worked out. Fires the paid-out event after commit.
- Added `finalRejectUnderClaimLock()`: Checks status, line, statement and return sync under the lock. Runs the last-line branch or the normal path.
- Added `lastItemPharmacyShare()`: Works out the pharmacy's share of the last line.
- Added `statementTookMoney()`: True if the claim's statement or a return's statement has taken money.
- **Why:** A reviewer must reject one line without changing a statement already paid.
- **Watch out:** The PR text lists refusing item rejects on paid statements as a follow-up. This code already refuses them in statementTookMoney(). The PR text is out of date, or the follow-up is a duplicate.
- **Watch out:** A return row not yet synced to the landlord (payout_eligible_at is null) makes the last-line reject refuse. That check is the only guard for the sync gap.

#### `UpdateInsuranceInvoiceService.php` (changed, +218 -50)
`app/Services/Landlord/BusinessServices/`

- Changed `update()`: Takes an item id. Returns the booked shares, or null for other edits.
- Changed `updateUnderClaimLock()`: Reads before-figures, runs the edit, reloads the claim, and works out the shares.
- Added `loadTenantClaim()`: Loads the pharmacy's claim with its relations.
- **Why:** The claim amount, both wallets and the statement must move together.
- **Watch out:** I read only the signature and the hunk headers of this file. The share and wallet-move code is not checked here. Read it before approving.

#### `InsuranceWalletInvoicesActionsService.php` (changed, +15 -12)
`app/Services/Landlord/BusinessServices/InsuranceInvoices/`

- Changed `finalReject()`: Takes the item flag.
- Changed `approveAndSync(), approveAndSyncUnderClaimLock(), syncToTenant(), settleReturnsOnTenant()`: Pass the flag through to the pharmacy's final reject.
- **Why:** The pharmacy must know the reject came from one line, so the wallet move is not repeated.

#### `InsuranceItemStatusService.php` (changed, +69 -6)
`app/Services/Tenant/BusinessServices/Insurance/`

- Added `markItemFinalRejected()`: Claims the status, then flags the line.
- Added `claimItemForFinalReject()`: Changes the status only, so a second tab is refused.
- Added `flagItemFinalRejected()`: Sets the rejected flag and stores the pharmacy share when given.
- Added `isLastApprovedItem()`: True when every other line is rejected or returned.
- Changed `isReturnedLine()`: Now public, and used by the payout and the item service.
- Changed `recomputeItemComposition()`: Counts rejected lines with the same helper as before, plus final rejected lines.
- **Why:** A final rejected line counts as rejected in every total.
- **Watch out:** The status is claimed first and the flag is set last, so the claim's amount is worked out without that line. The caller must keep this order.

#### `InvoiceItemsService.php` (changed, +13 -0)
`app/Services/Tenant/CrudServices/`

- Added `findOfInvoice()`: Returns the line if it belongs to this sale, whichever pharmacy sold it.
- **Why:** The reject checks the line belongs to the claim's sale.

#### `RejectActivatedBalance.php` (changed, +14 -4)
`app/Listeners/Tenants/Wallet/`

- Changed `handle()`: For an item reject, reads paid-out status from the pharmacy's claim. Settles the amount. Skips the landlord insurance company's balance.
- **Why:** The item reject follows the pharmacy's payout date, which is stamped together with the money move.
- **Watch out:** Paid-out status comes from the pharmacy's claim for item rejects and from the landlord batch for claim rejects. The PR text does not say why there are two sources.

#### `SyncInsuranceWalletBalanceToMarketplace.php` (changed, +22 -6)
`app/Listeners/Tenants/WalletInvoice/`

- Changed `shouldQueue()`: Skips a payout already sent, and a reject settled as not paid out. Accepts the item event.
- Changed `handle()`: Treats the item event as a reversal. Takes the amount from the event.
- Added `afterCommit`: Queues the listener only after the database commits.
- **Why:** A rolled back reject must never reach the Marketplace.
- **Watch out:** The event is serialised when the listener is queued. settle() must run before that, which depends on listener order in EventServiceProvider. I did not check the order.

#### `LandlordInsuranceWalletInvoiceFinalRejected.php` (changed, +29 -1)
`app/Events/Landlord/WalletInvoice/`

- Changed `__construct()`: Adds fromItemFinalReject, default false.
- Added `settle()`: Stores the amount and whether the claim was paid out.
- Added `getAmount() and isPaidOut()`: Return the settled values, or null when nothing settled them.
- **Why:** The Marketplace listener needs the real figures when it runs later.
- **Watch out:** Both getters return null when no listener settled them. The Marketplace listener treats null as 'not known'.

#### `InsuranceItemFinalRejectedFromBalance.php` (new, 50 lines)
`app/Events/Tenants/WalletInvoice/`

- Added `__construct()`: Takes the pharmacy's claim and the amount moved.
- Added `broadcastOn()`: Returns the channel 'channel-name'.
- Added `getSyncedModel(), getCurrentPharmacy(), getAmount()`: Give the listener the claim, pharmacy and amount.
- **Why:** Paid-out claims need the Marketplace told about the reject. Unpaid ones do not.
- **Watch out:** broadcastOn() uses the placeholder channel 'channel-name' copied from a template. It is harmless only while the event never broadcasts.

#### `WalletInvoicePolicy.php` (changed, +8 -0)
`app/Policies/Landlord/`

- Added `finalRejectItem()`: Allows a user who can view the claim and has the item final reject permission.
- **Why:** This permission is separate from the whole-claim final reject.

#### `EventServiceProvider.php` (changed, +4 -0)
`app/Providers/`

- Maps the new item event to the Marketplace listener.
- **Why:** The item event must reach the Marketplace.
- **Watch out:** Listener order decides whether settle() runs before the queued Marketplace listener. Not checked here.

#### `InsuranceItemStatusEnum.php` (changed, +7 -2)
`app/Enum/`

- Changed `legalPredecessorsOf()`: FINAL_REJECTED can only be reached from PENDING.
- Changed `isTerminal()`: FINAL_REJECTED is terminal, like RETURNED.
- **Why:** A final rejected line is done for good, because its money has already left the claim.
- **Watch out:** No status can leave FINAL_REJECTED, so a second tab cannot undo the reject.

#### `LandlordInsuranceInvoiceActions.php` (changed, +5 -0)
`app/Enum/`

- Changed `label()`: Returns the translated label for action 27.
- **Why:** The reviewer's reason and item name are stored in the claim's history under this action.

#### `LandlordPermissionEnum.php` (changed, +1 -0)
`app/Enum/`

- Adds the permission case final_reject_insurance_invoice_item, separate from the whole-claim final reject.
- **Why:** The PR text asks for a permission that is independent of the existing invoice reject permissions.
- **Watch out:** Existing roles do not get this permission automatically. I did not check the seeding path.

#### `landlordPermissionList.php` (changed, +1 -0)
`config/`

- Lists the new item final reject permission in the landlord permission list.
- **Why:** So the permission exists in the landlord role setup.
- **Watch out:** Whether existing roles receive the permission depends on the seeding path. I did not check it.

#### `insurance-invoice-review.blade.php` (changed, +40 -1)
`resources/views/livewire/Landlord/`

- Claim review screen. Adds the Final Reject button, the confirm dialog, the reason box, and the badges.
- **Watch out:** I read only the hunk headers. Check that the button is hidden on lines in finalRejectLockedItemIds and that the reason box is required.

#### `app.php` (changed, +14 -0)
`lang/en/`

- English strings. Adds the same keys as the Arabic file.

#### `app.php` (changed, +14 -0)
`lang/ar/`

- Arabic strings. Adds the stock messages, the permission label, the item action label, and the item final reject texts and badges.
- **Watch out:** I did not check the Arabic wording.

#### `insurance-final-reject-item.md` (new, 115 lines)
`docs/feature/`

- Design doc for this feature, 115 lines. I did not read it, so I cannot say what it claims.
- **Watch out:** Check that it does not list the paid-statement refusal as a follow-up, because the code already does it.

## Flow 2. Payout activation after a final reject

#### `ActivatePendingBalance.php` (changed, +44 -4)
`app/Listeners/Tenants/Wallet/`

- Changed `handle()`: Locks the pharmacy's copy of the claim. Stops when already paid. Recalculates the amount. Moves it from pending to balance.
- Added `The all-rejected branch inside handle()`: Stamps the claim and its return rows as paid without moving money.
- **Why:** The line's final reject already moved its money, so the payout must not move it again.
- **Watch out:** A line returned in full counts as gone only through isReturnedLine(), because a return never flags its line as rejected.

#### `InsurancePayoutActivated.php` (changed, +21 -3)
`app/Events/Landlord/WalletInvoice/`

- Added `settleAmount()`: Replaces the amount with the figure worked out under the claim lock.
- Added `markAlreadyPaidOut() and isAlreadyPaidOut()`: Mark and read a flag that stops the Marketplace from being told twice.
- Changed `__construct()`: The amount is no longer readonly.
- **Why:** The claim can change between the job that fires the event and the listener that moves the money.
- **Watch out:** The Marketplace listener reads the settled amount only if ActivatePendingBalance ran first. That depends on listener order, which I did not check.

#### `WalletInvoicesService.php` (changed, +5 -4)
`app/Services/Tenant/CrudServices/`

- Changed `finalReject()`: Takes the item flag and passes it on in the event.
- Changed `findManyPayoutActivationTargets()`: Also loads return lines and product data for each sale line.
- **Why:** The payout must count a final rejected line as gone, which needs the product data.
- **Watch out:** The extra relations run on every payout target read. Check the query count in the payout run.

## Flow 3. Returning a final rejected line and statement totals

#### `SyncInsuranceWalletInvoiceToLandlordService.php` (changed, +110 -17)
`app/Services/Tenant/BusinessServices/Insurance/`

- Added `readAmountsUnderClaimLock()`: Reads the amounts after the lock, so a reject that committed meanwhile is counted once.
- Added `rejectedReturnAmount()`: Uses the stored share for a final rejected line, else the line's own value.
- Changed `reverseReturn()`: Lowers the claim's rejected figures for a final rejected line. Returns the parent statement to recalculate.
- Changed `landlordWalletInvoiceDTO()`: Gives a flagged line's return a landlord amount that offsets the claim, when the share is still in the claim.
- Added `finalRejectedShareStaysInClaim()`: True when the line still has its sale line on the landlord claim.
- **Why:** Returning a final rejected line must take back exactly the share that was booked.
- **Watch out:** The landlord amount's sign rule is in two places, landlordWalletInvoiceDTO() and reverseReturn(). Keep them in step.

#### `InsuranceAmountCalculatorService.php` (changed, +108 -4)
`app/Services/Tenant/BusinessServices/Insurance/`

- Changed `sumWithLinkedReturns()`: Now calls calculateReturnRowsPending().
- Added `calculateReturnRowsPending(), calculateReturnRowsLandlordAmounts()`: Sum the pending or landlord amount of return rows.
- Added `calculateFinalRejectedItemPharmacyShare(), calculateFinalRejectedItemLandlordShare()`: Work out the shares booked by an item reject.
- Added `calculateReturnedQuantity(), scaleShareToWholeLine()`: Count returned units, and scale a share to the whole line.
- Added `calculateReturnedFinalRejectedPharmacyShare(), calculateReturnedFinalRejectedLandlordShare()`: Give back the stored share on return, or fall back to the line's own value.
- **Why:** The same money formulas must be used everywhere an item final reject is counted.
- **Watch out:** calculateFinalRejectedItemPharmacyShare() and calculateFinalRejectedItemLandlordShare() are defined here. I did not confirm where they are called. Check they are used, or remove them.

#### `InsuranceStatementService.php` (changed, +29 -2)
`app/Services/Landlord/CrudServices/`

- Changed `recalculateBalance()`: Adds the sum of rejected_items_amount to the rejected balance.
- Changed `moveWalletInvoiceToAnotherStatement()`: Queues totals recalculation for both statements after commit.
- Added `getUncollectedIds()`: Returns the statements that have not taken money.
- **Why:** Statement totals must include the rejected items.
- **Watch out:** The rejected figure now includes rejected_items_amount for every claim on the statement, including fully returned ones. This is intended per the code comment.

#### `InsuranceInvoiceService.php` (changed, +12 -0)
`app/Services/Landlord/CrudServices/`

- Added `hasSaleLineForItem()`: True when the claim still holds its own sale line for this item.
- **Why:** The line's share sits in the claim's amount only while this line exists.

#### `WalletInvoiceService.php` (changed, +11 -2)
`app/Services/Landlord/CrudServices/`

- Changed `isFullyReturned()`: Also loads the line status and the claim's sale lines, and passes them on.
- **Why:** A final rejected line must not block a full return from counting.
- **Watch out:** Uses app() to get the insurance line service instead of constructor injection.

#### `InsuranceStatement.php` (changed, +8 -0)
`app/Models/Landlord/`

- Added `hasTakenMoney()`: True when the statement is partially collected or collected.
- **Why:** Callers ask this before changing a statement's figures.

#### `WalletInvoice.php` (changed, +1 -0)
`app/Models/Landlord/`

- Landlord claim model. Adds rejected_items_amount to the mass-assignable columns.
- **Why:** The rejected share of an item final reject is stored on the claim.

#### `Invoice.php` (changed, +8 -2)
`app/Models/Tenant/`

- Changed `areInsuredItemsFullyReturned()`: Takes a list of line ids. A final rejected line counts only while its share is still on the claim.
- **Why:** A line final rejected through the item path no longer counts toward a full return.
- **Watch out:** The signature changed. I saw one caller (WalletInvoiceService::isFullyReturned). I did not search for others.

#### `InsuranceStatementStatus.php` (changed, +10 -0)
`app/Enum/`

- Added `moneyTakenValues()`: Returns partially collected and collected, so callers ask one place whether money was taken.
- **Why:** Several checks need the same answer: did the insurance company pay this statement?

## Flow 4. Item pricing kept when a line is final rejected

#### `InsuranceWalletInvoiceService.php` (changed, +41 -14)
`app/Services/Tenant/BusinessServices/WalletInvoice/`

- Added `rxRate()`: Returns the saved rate for a final reject, else the current rate.
- Changed `updateInvoiceItemAndRecalculate()`: Takes a final_rejected flag, and passes it on to the status and re-pricing steps.
- Changed `recalculateInvoiceItemsInsurance()`: With the flag, skips lines whose cap did not move.
- Changed `calculateItemValues()`: Uses the kept rate when asked.
- Changed `calculateCommission() and calculateItemValues()`: Save contracted_rx_commission_rate on each line.
- **Why:** A reject must not reprice lines it does not touch, or a changed rate would be booked as a rejection.
- **Watch out:** A line priced before the rate was saved has no rate and takes today's rate.

#### `InvoiceItem.php` (changed, +4 -2)
`app/Models/Tenant/`

- Sale line model. Adds three columns to the mass-assignable list: the RX commission rate, and the pharmacy and landlord shares.
- **Why:** The line remembers the rate it was priced at and the share booked when it was final rejected.

## Flow 5. Review screen and history show the rejected line

#### `WalletInvoiceReviewDetailsDTO.php` (changed, +1 -1)
`app/DataTransferObjects/Landlord/WalletInvoiceReview/`

- (no summary from the change map)

#### `GetWalletInvoiceReviewDetailsService.php` (changed, +4 -1)
`app/Services/Landlord/BusinessServices/WalletInvoiceReview/`

- Changed `itemDetails()`: Sets final_rejected when the line status is FINAL_REJECTED.
- **Why:** The screen must tell a line final rejected after approval from one rejected in review.

#### `WalletInvoiceDetailsResource.php` (changed, +1 -0)
`app/Http/Resources/Landlord/Api/V1/`

- Claim review API. Returns the final_rejected flag for each line.
- **Why:** The review screen can tell an item final reject from a line rejected in review.

#### `RxCreditInsuranceInvoicesController.php` (changed, +1 -1)
`app/Http/Controllers/Tenants/`

- Changed `insuranceApprovalActionsHistory()`: Adds action 27 to the default action types.
- **Why:** So the item final reject shows in the history panel.

#### `index.blade.php` (changed, +8 -2)
`resources/views/rx-credit-insurance-invoices/`

- Pharmacy history panel. Escapes the notes and item name before showing them, and adds the badge colour for action 27.
- **Why:** Reviewer notes are free text and were printed without escaping.
- **Watch out:** This also fixes an existing HTML injection path in the notes, not only the new action.

## Not part of this feature (story 17705, customer pharmacy stock, and other unrelated edits)

#### `PharmacyResource.php` (changed, +25 -0)
`app/Http/Resources/Landlord/Api/V1/`

- Changed `toArray()`: Adds the stock key, present only when the available-items relation is loaded.
- Added `stock()`: Counts available and requested lines and lists missing lines by name.
- **Why:** The customer needs to see which lines a pharmacy can fill.
- **Watch out:** The stock key appears only for some requests, so the app must handle its absence.

#### `CalculateOrderRequestCheckoutService.php` (changed, +4 -32)
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

- Changed `pharmacyPrices()`: Reads the pharmacy's stock through the shared service.
- Removed `availableItems()`: Moved to PharmacyStockAvailabilityService.
- **Why:** One rule for the list, item writes and checkout.
- **Watch out:** The shared predicate now refuses trashed products. The doc says checkout is unchanged. Checkout already drops trashed products earlier, so the effect is probably nil. I did not trace every path.

#### `CreateOrderRequestItemService.php` (changed, +25 -0)
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

- Changed `handle()`: Calls the stock check before saving.
- Added `validateStock()`: Refuses the line if the pharmacy cannot fill it at this quantity.
- **Why:** A line that no pharmacy can fill is never saved.
- **Watch out:** Stock is read before the order request lock, so a change between check and save is not caught here. Submit is the last check.

#### `PharmacyStockAvailabilityService.php` (new, 162 lines)
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

- Added `pharmacyItems()`: Reads stock for several pharmacies of one tenant in one query.
- Added `availableItems()`: Returns the lines a pharmacy can fill.
- Added `fillableItemsByPharmacy()`: Visits one tenant and returns fillable lines per pharmacy.
- Added `handle()`: Walks serving tenants until one can fill the line.
- **Why:** The list, item writes and checkout must agree.
- **Watch out:** A refusal visits every serving tenant in turn. This is marked TODO in handle().

#### `UpdateOrderRequestItemService.php` (changed, +24 -0)
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

- Changed `handle()`: Runs the stock check before the lock.
- Added `validateStock()`: Refuses only a higher quantity the pharmacy cannot fill.
- **Why:** A customer can raise a quantity only when a pharmacy can fill it.
- **Watch out:** Lowering a quantity is never refused, by design.

#### `ListServingPharmaciesForCustomerService.php` (changed, +46 -40)
`app/Services/Landlord/BusinessServices/Customer/Pharmacy/`

- Changed `handle()`: Visits each tenant once and reads its stock with the insurance check.
- Added `requestProducts()`: Loads the request's products, deleted ones included.
- Removed `tenantSupportsInsurance()`: Its work moved into the shared stock service.
- **Why:** The customer should see only pharmacies that can fill the order.

#### `CartService.php` (changed, +8 -1)
`app/Services/Tenant/CrudServices/`

- Changed `firstOrCreateCart()`: Loads the product price on each cart line in the same query.
- **Why:** Not stated in the PR. It is for a cart price fallback.
- **Watch out:** I could not tie this to either story. Confirm it belongs in this PR.

#### `customer-pharmacy-stock-validation.md` (new, 87 lines)
`docs/feature/`

- Design doc for story 17705. It states the stock rule, the list and item-write behaviour, and the files.
- **Watch out:** The doc says checkout is unchanged. The shared predicate now refuses trashed products. See the checkout watch-out above.
- **Watch out:** The doc is for another story. CLAUDE.md says a feature PR carries only its own feature doc.

#### `php-layers.md` (changed, +1 -0)
`docs/rules/`

- Coding rules. Adds rule L28: a CrudService read returns models, and money figures are worked out in the owning calculator.
- **Why:** Money figures were copied across several services.
- **Watch out:** CLAUDE.md says general docs and rules changes go on their own branch off main, not in a feature PR.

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
| `tests/Tenant/InsurancePayout/InsuranceFinalRejectItemRaceConditionsTest.php` | New, 710 lines. (no summary from the change map) |
| `tests/Tenant/InsurancePayout/InsuranceFinalRejectItemTest.php` | New, 2053 lines. (no summary from the change map) |
| `tests/Tenant/Listeners/Wallet/ActivatePendingBalanceTest.php` | Changed, +3 -1. (no summary from the change map) |
| `tests/Tenant/Traits/FinalRejectsInsuranceItems.php` | New, 197 lines. (no summary from the change map) |
| `tests/Tenant/Traits/InsurancePayoutClaimActions.php` | Changed, +2 -1. (no summary from the change map) |
| `tests/Tenant/Traits/InsurancePayoutLifecycle.php` | Changed, +7 -5. (no summary from the change map) |
| `tests/Unit/Enum/InsuranceItemStatusEnumTest.php` | Changed, +33 -2. (no summary from the change map) |

**Draft limit:** the diff of 29 large file(s) was cut short for the draft: `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php`, `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php`, `docs/feature/insurance-final-reject-item.md`, `resources/views/livewire/Landlord/insurance-invoice-review.blade.php`, `tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php`, `tests/Landlord/Http/Api/V1/CustomerPharmacyListTest.php`, `tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php`, `tests/Landlord/Http/Api/V1/WalletInvoiceReviewApiTest.php`, `tests/Landlord/Http/InsuranceStatementControllerTest.php`, `tests/Landlord/Http/WalletInvoiceControllerTest.php`, `tests/Landlord/Livewire/InsuranceInvoiceReviewPrescriptionDetailsTest.php`, `tests/Landlord/Models/InsuranceStatementTest.php`, `tests/Landlord/Services/MedicalInsuranceCompanyServiceTest.php`, `tests/Landlord/Services/WalletInvoiceServiceZeroClaimFullyReturnedTest.php`, `tests/Landlord/StatementChargeBases/CompanyChargeSettingsFormTest.php`, `tests/Landlord/StatementChargeBases/SettledStatementChargesTest.php`, `tests/Landlord/StatementChargeBases/StatementChargeCalculationTest.php`, `tests/Landlord/StatementChargeBases/StatementChargeScreensTest.php`, `tests/Landlord/Traits/CreatesOrderRequests.php`, `tests/Landlord/Traits/SetsUpCustomerPharmacyPool.php`. Their entries are less certain.

---

# 5. QC checks, by screen

Written to send to QC as is. Screens are in the same order as the routes table. Tick a box when it passes.

## Landlord > Insurance invoice review, Final Reject button on each line

- [ ] **Final reject one line of an approved claim**
  - **Setup:** A claim is at Final Approval with at least two lines. The tester's user has the permission 'Final Reject Insurance Invoice Item'.
  - **Do:** Open the claim review screen. Click 'Final Reject' on one line. Type a reason. Click 'Yes, final reject it!'.
  - **Expect:** A success message says the item was final rejected. That line shows the badge 'Final rejected'. The claim total goes down.
- [ ] **Reason is required**
  - **Setup:** Same claim as above, with a line that is still approved.
  - **Do:** Click 'Final Reject' on the line. Leave the reason box empty. Confirm.
  - **Expect:** The message 'Enter the reason for rejecting this item.' appears. The line does not change.
- [ ] **No button once the insurance company has paid**
  - **Setup:** A claim whose statement is partially collected or collected.
  - **Do:** Open the claim review screen.
  - **Expect:** No 'Final Reject' button is shown on its lines.
- [ ] **Rejecting the last approved line**
  - **Setup:** A claim where every line but one is already rejected or returned.
  - **Do:** Final reject the last approved line.
  - **Expect:** The whole claim becomes final rejected. No line is left approved.

## Pharmacy > Rx credit insurance invoices > approval history panel

- [ ] **History shows an item final reject**
  - **Setup:** A claim with one final rejected line, entered with a reason.
  - **Do:** Open the claim's approval history.
  - **Expect:** A row for the item final reject shows the item name and the reason exactly as typed. Angle brackets or quotes in the reason show as plain text.

## Pharmacy > Rx credit insurance invoices (list)

- [ ] **Notes with HTML characters display as text**
  - **Setup:** A claim whose approval note contains the characters < and >.
  - **Do:** Open the claim's history from the list.
  - **Expect:** The note shows the characters as typed. No formatting or hidden text appears.

## Scheduled insurance payout run (no screen)

- [ ] **Payout after an item final reject**
  - **Setup:** A claim with one line final rejected after Final Approval, and its payout date reached.
  - **Do:** Let the scheduled payout run.
  - **Expect:** The pharmacy receives only the share that was still pending. The rejected line's share is not paid or deducted twice.

## Pharmacy > Insurance sale return (return sync to the landlord, no screen of its own)

- [ ] **Return a final rejected line**
  - **Setup:** An insurance sale with one line final rejected after Final Approval. Its claim is not yet paid.
  - **Do:** Create a return for that line.
  - **Expect:** The pharmacy's rejected balance goes down by the amount stored at the reject. The landlord claim's rejected figure goes down by the stored landlord share.

## Customer app > Pharmacy list

- [ ] **Pharmacies that hold none of the products are hidden**
  - **Setup:** An open order request with two products. Pharmacy A holds neither. Pharmacy B holds one.
  - **Do:** Open the pharmacy list in the customer app.
  - **Expect:** Pharmacy A does not appear. Pharmacy B appears and shows one available line and one missing line by name.

## Customer app > Add or change an item in the order request

- [ ] **Quantity above the selected pharmacy's stock**
  - **Setup:** The selected pharmacy holds one unit of a product.
  - **Do:** Add two units of that product to the order request.
  - **Expect:** The app shows '<product name> is not available in this quantity at the selected pharmacy.' The line is not added.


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
- `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php` (changed, +15 -12, kinds: money, service)
- `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php` (changed, +218 -50, kinds: money, service)
- `app/Services/Landlord/BusinessServices/WalletInvoiceReview/GetWalletInvoiceReviewDetailsService.php` (changed, +4 -1, kinds: money, service)
- `app/Services/Landlord/CrudServices/InsuranceInvoiceService.php` (changed, +12 -0, kinds: money, service)
- `app/Services/Landlord/CrudServices/InsuranceStatementService.php` (changed, +29 -2, kinds: money, service)
- `app/Services/Landlord/CrudServices/WalletInvoiceService.php` (changed, +11 -2, kinds: money, service)
- `app/Services/Tenant/BusinessServices/Insurance/InsuranceAmountCalculatorService.php` (changed, +108 -4, kinds: money, service)
- `app/Services/Tenant/BusinessServices/Insurance/InsuranceItemStatusService.php` (changed, +69 -6, kinds: money, service)
- `app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php` (changed, +110 -17, kinds: money, service)
- `app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php` (changed, +41 -14, kinds: money, service)
- `app/Services/Tenant/CrudServices/InvoiceItemsService.php` (changed, +13 -0, kinds: money, service)
- `app/Services/Tenant/CrudServices/WalletInvoicesService.php` (changed, +5 -4, kinds: money, service)
- `config/landlordPermissionList.php` (changed, +1 -0, kinds: auth, config)
- `database/migrations/2026_12_08_110000_add_final_rejected_shares_to_invoice_items_table.php` (new, +44 -0, kinds: migration)
- `database/migrations/2026_12_13_100000_add_contracted_rx_commission_rate_to_invoice_items_table.php` (new, +36 -0, kinds: migration)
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
- `tests/Tenant/InsurancePayout/InsuranceFinalRejectItemTest.php` (new, +2053 -0, kinds: test)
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
- F31 (open, Minor): The feature doc and PR description disagree with the code about claims whose statement has already taken money at `docs/feature/insurance-final-reject-item.md:12`
- F32 (fixed, Minor): The Livewire final reject action pulls its service from the container inside the action at `app/Livewire/Landlord/InsuranceInvoiceReview.php:1170`
- F33 (open, Minor): The feature doc and the PR description no longer describe what the latest commits do at `docs/feature/insurance-final-reject-item.md:54`
- F35 (open, Minor): The PR description calls the statement-collected refusal a follow-up, but this PR already ships it at `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:257`
- F38 (open, Minor): The design doc names the wrong command for creating the new landlord permission at `docs/feature/insurance-final-reject-item.md:23`

A finding the owner marked disputed or won't fix is settled: raise it again only if the code there has changed.

## Mechanical candidates on your files (a cheap model found them; the script checked the line exists)

- S1: `app/Events/Tenants/WalletInvoice/InsuranceItemFinalRejectedFromBalance.php:31` rule G32: method has no explicit native return type, only a docblock (line: `public function broadcastOn()`)
- S2: `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:55` rule G32: closure has no return type (line: `DB::connection('landlord')->transaction(function () use ($event, $walletInvoice, $landlordWalletInvoice, $tenantInsuranceCompanyWallet, &$amount, $paidOutAt) {`)
- S3: `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:56` rule G32: closure has no return type (line: `DB::connection('tenant')->transaction(function () use ($event, $walletInvoice, $landlordWalletInvoice, $tenantInsuranceCompanyWallet, &$amount, $paidOutAt) {`)
- S4: `app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:74` rule G32: arrow function parameter $item is not type-hinted (line: `if ((int) $freshClaim->insurance_approval_status === InsuranceWalletInvoiceStatusEnum::FINAL_REJECTED->value && $invoice instanceof Invoice && $invoice->items->every(fn ($item): bool => (bool) $item->`)
- S8: `app/Livewire/Landlord/InsuranceInvoiceReview.php:1167` rule Q10: newQuery() on a model instance skips global scopes; reviewer to confirm the model has scopes that matter (line: `$currentStatus = (int) $this->walletInvoice->newQuery()->whereKey($this->walletInvoice->getKey())->value('insurance_approval_status');`)
- S9: `app/Services/Landlord/CrudServices/WalletInvoiceService.php:492` rule Q5: service resolved with app() instead of constructor injection (line: `$claimLines = app(InsuranceInvoiceService::class)->findBy('wallet_invoice_id', $claim->id);`)
- S10: `app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php:903` rule G32: parameter added on a changed line has no type hint (line: `$landlordMedicalInsuranceCompany = null,`)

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
diff --git a/app/Services/Landlord/BusinessServices/WalletInvoiceReview/GetWalletInvoiceReviewDetailsService.php b/app/Services/Landlord/BusinessServices/WalletInvoiceReview/GetWalletInvoiceReviewDetailsService.php
index 9b5eb5e25..bd53a087e 100644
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

### app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php (+41 -14)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -1,5 +1,7 @@
@@ -106,7 +108,7 @@ public function calculateCommissionFromSimulatedInvoice(Invoice $invoice, array
@@ -245,7 +247,7 @@ public function calculateCommission(Invoice $invoice, float $amount): array
@@ -327,6 +329,7 @@ public function calculateCommission(Invoice $invoice, float $amount): array
@@ -417,6 +420,16 @@ private function bookedOrCurrentRate(InvoiceItem $invoiceItem, string $landlordC
@@ -444,7 +457,7 @@ private function resolveItemPricing(InvoiceItem $invoiceItem): array
@@ -501,14 +514,14 @@ public function createReversalWalletInvoiceForCanceledReturn(InvoiceReturn $invo
@@ -612,7 +625,7 @@ private function calculateRegularMode(float $baseAmount, Invoice $invoice, $comm
@@ -651,7 +664,9 @@ public function updateInvoiceItemAndRecalculate(string $invoiceItemId, array $in
@@ -701,7 +716,8 @@ public function updateInvoiceItemAndRecalculate(string $invoiceItemId, array $in
@@ -737,10 +753,11 @@ public function updateInvoiceItemAndRecalculate(string $invoiceItemId, array $in
@@ -791,14 +808,17 @@ public function recalculateInvoiceItemsInsurance(string $invoiceId): void
@@ -842,12 +862,17 @@ public function recalculateInvoiceItemsInsurance(string $invoiceId): void
@@ -875,7 +900,8 @@ private function calculateItemValues(
@@ -907,7 +933,7 @@ private function calculateItemValues(
@@ -969,6 +995,7 @@ private function calculateItemValues(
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

### tests/Tenant/InsurancePayout/InsuranceFinalRejectItemTest.php (+2053 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,2053 @@
@@ -0,0 +1,2053 @@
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

You are reviewing part of a pull request: customer pharmacy stock checks (story 17705). Your job is to find what would really go wrong for the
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
- F36 (open, Minor): A general rule-file change rides on the feature branch at `docs/rules/php-layers.md:1`
- F37 (open, Minor): A general coding rule (L27 in php-layers.md) was committed on the feature branch at `docs/rules/php-layers.md:103`

A finding the owner marked disputed or won't fix is settled: raise it again only if the code there has changed.

## Mechanical candidates on your files (a cheap model found them; the script checked the line exists)

- S5: `app/Services/Tenant/CrudServices/CartService.php:144` rule G32: eager-load closure has no return type (line: `'item.itemable' => function (Relation $morphTo) {`)
- S6: `app/Services/Tenant/CrudServices/CartService.php:147` rule G32: arrow function parameter $query is not type-hinted and has no return type (line: `Product::class => fn ($query) => $query->select(['id', 'consumer_price']),`)
- S7: `app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php:104` rule CT2: template_*_id column reference, the grep hit for the pre-ADR-0006 template pattern; reviewer to confirm it is a plain lookup (line: `'template_insurance_company_id' => $insuranceCompanyId,`)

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

You are drafting the change map of a pull request: the first thing the owner reads, so they know where to start in a
PR they have not opened yet. Smarter reviewers will read your map as background and correct it, so be accurate and
say what you saw, not what you guess.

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

Docs, specs and tests the PR changes are part of the change under review, not proof of what is right. Map them like
code, say what a changed doc or spec claims, and put in `watch_out` any place where code, docs or specs and tests seem
to disagree.

## The pull request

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

## Changed files (from git: status, lines added and removed, kinds the script sorted them into)

| File | Status | + | - | Kinds | Rule files |
|---|---|---|---|---|---|
| app/DataTransferObjects/Landlord/WalletInvoiceReview/WalletInvoiceReviewDetailsDTO.php | changed | 1 | 1 | money | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Enum/InsuranceItemStatusEnum.php | changed | 7 | 2 | money | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Enum/InsuranceStatementStatus.php | changed | 10 | 0 | money | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Enum/LandlordInsuranceInvoiceActions.php | changed | 5 | 0 | money | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Enum/LandlordPermissionEnum.php | changed | 1 | 0 | auth | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/security.md |
| app/Events/Landlord/WalletInvoice/InsurancePayoutActivated.php | changed | 21 | 3 | money, job | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md, docs/rules/jobs-queues.md |
| app/Events/Landlord/WalletInvoice/LandlordInsuranceWalletInvoiceFinalRejected.php | changed | 29 | 1 | money, job | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md, docs/rules/jobs-queues.md |
| app/Events/Tenants/WalletInvoice/InsuranceItemFinalRejectedFromBalance.php | new | 50 | 0 | money, job | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md, docs/rules/jobs-queues.md, docs/rules/exemplars.md |
| app/Http/Controllers/Tenants/RxCreditInsuranceInvoicesController.php | changed | 1 | 1 | money, api | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/api.md, docs/rules/transactions-locking.md |
| app/Http/Resources/Landlord/Api/V1/PharmacyResource.php | changed | 25 | 0 | api | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/api.md |
| app/Http/Resources/Landlord/Api/V1/WalletInvoiceDetailsResource.php | changed | 1 | 0 | money, api | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/api.md, docs/rules/transactions-locking.md |
| app/Listeners/Tenants/Wallet/ActivatePendingBalance.php | changed | 44 | 4 | money, job | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md, docs/rules/jobs-queues.md |
| app/Listeners/Tenants/Wallet/RejectActivatedBalance.php | changed | 14 | 4 | money, job | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md, docs/rules/jobs-queues.md |
| app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php | changed | 22 | 6 | money, job | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md, docs/rules/jobs-queues.md |
| app/Livewire/Landlord/InsuranceInvoiceReview.php | changed | 53 | 1 | money, livewire | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md, docs/rules/tenancy-sync.md, docs/rules/frontend-blade-livewire.md |
| app/Models/Landlord/InsuranceStatement.php | changed | 8 | 0 | money, model | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/models-queries.md, docs/rules/transactions-locking.md, docs/rules/tenancy-sync.md |
| app/Models/Landlord/WalletInvoice.php | changed | 1 | 0 | money, model | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/models-queries.md, docs/rules/transactions-locking.md, docs/rules/tenancy-sync.md |
| app/Models/Tenant/Invoice.php | changed | 8 | 2 | money, model | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/models-queries.md, docs/rules/transactions-locking.md, docs/rules/tenancy-sync.md |
| app/Models/Tenant/InvoiceItem.php | changed | 4 | 2 | money, model | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/models-queries.md, docs/rules/transactions-locking.md, docs/rules/tenancy-sync.md |
| app/Policies/Landlord/WalletInvoicePolicy.php | changed | 8 | 0 | money, auth | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/security.md, docs/rules/transactions-locking.md |
| app/Providers/EventServiceProvider.php | changed | 4 | 0 | other | docs/rules/general.md, docs/rules/php-layers.md |
| app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php | changed | 4 | 32 | service | docs/rules/general.md, docs/rules/php-layers.md |
| app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php | changed | 25 | 0 | service | docs/rules/general.md, docs/rules/php-layers.md |
| app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php | new | 162 | 0 | service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/exemplars.md |
| app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php | changed | 24 | 0 | service | docs/rules/general.md, docs/rules/php-layers.md |
| app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php | changed | 46 | 40 | service | docs/rules/general.md, docs/rules/php-layers.md |
| app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php | new | 310 | 0 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md, docs/rules/exemplars.md |
| app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php | changed | 34 | 17 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php | changed | 218 | 50 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Landlord/BusinessServices/WalletInvoiceReview/GetWalletInvoiceReviewDetailsService.php | changed | 4 | 1 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Landlord/CrudServices/InsuranceInvoiceService.php | changed | 12 | 0 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Landlord/CrudServices/InsuranceStatementService.php | changed | 29 | 2 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Landlord/CrudServices/WalletInvoiceService.php | changed | 11 | 2 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/BusinessServices/Insurance/InsuranceAmountCalculatorService.php | changed | 108 | 4 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/BusinessServices/Insurance/InsuranceItemStatusService.php | changed | 69 | 6 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php | changed | 110 | 17 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php | changed | 77 | 14 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/CrudServices/CartService.php | changed | 8 | 1 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/CrudServices/InvoiceItemsService.php | changed | 13 | 0 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/CrudServices/WalletInvoicesService.php | changed | 5 | 4 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| config/landlordPermissionList.php | changed | 1 | 0 | auth, config | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/security.md, docs/rules/jobs-queues.md |
| database/migrations/2026_12_08_110000_add_final_rejected_shares_to_invoice_items_table.php | new | 44 | 0 | migration | docs/rules/general.md, docs/rules/schema-migrations.md |
| database/migrations/2026_12_13_100000_add_contracted_rx_commission_rate_to_invoice_items_table.php | new | 36 | 0 | migration | docs/rules/general.md, docs/rules/schema-migrations.md |
| database/migrations/2026_12_14_100000_backfill_contracted_rx_commission_rate_on_final_approval_invoice_items.php | new | 60 | 0 | migration | docs/rules/general.md, docs/rules/schema-migrations.md |
| database/migrations/landlord/2026_12_08_100000_add_rejected_items_amount_to_wallet_invoices_table.php | new | 37 | 0 | migration | docs/rules/general.md, docs/rules/schema-migrations.md |
| docs/feature/customer-pharmacy-stock-validation.md | new | 87 | 0 | other | docs/rules/general.md |
| docs/feature/insurance-final-reject-item.md | new | 115 | 0 | other | docs/rules/general.md |
| docs/rules/php-layers.md | changed | 1 | 0 | other | docs/rules/general.md |
| lang/ar/app.php | changed | 14 | 0 | view | docs/rules/general.md, docs/rules/security.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| lang/en/app.php | changed | 14 | 0 | view | docs/rules/general.md, docs/rules/security.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| resources/views/livewire/Landlord/insurance-invoice-review.blade.php | changed | 40 | 1 | livewire, view | docs/rules/general.md, docs/rules/security.md, docs/rules/tenancy-sync.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| resources/views/rx-credit-insurance-invoices/index.blade.php | changed | 8 | 2 | view | docs/rules/general.md, docs/rules/security.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php | changed | 381 | 28 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Http/Api/V1/CustomerPharmacyListTest.php | changed | 54 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php | new | 369 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Http/Api/V1/WalletInvoiceReviewApiTest.php | changed | 27 | 1 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Http/InsuranceStatementControllerTest.php | changed | 1 | 1 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Http/WalletInvoiceControllerTest.php | changed | 1 | 1 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Livewire/InsuranceInvoiceReviewPrescriptionDetailsTest.php | changed | 2 | 1 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Models/InsuranceStatementTest.php | changed | 1 | 1 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Services/MedicalInsuranceCompanyServiceTest.php | changed | 1 | 1 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Services/WalletInvoiceServiceZeroClaimFullyReturnedTest.php | changed | 1 | 1 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/StatementChargeBases/CompanyChargeSettingsFormTest.php | changed | 1 | 1 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/StatementChargeBases/SettledStatementChargesTest.php | changed | 1 | 1 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/StatementChargeBases/StatementChargeCalculationTest.php | changed | 1 | 1 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/StatementChargeBases/StatementChargeScreensTest.php | changed | 1 | 1 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Traits/CreatesOrderRequests.php | changed | 49 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Traits/SetsUpCustomerPharmacyPool.php | changed | 5 | 2 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Traits/StocksPharmacyItems.php | new | 114 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Support/AssertsMatchingNumbers.php | renamed | 1 | 1 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Tenant/InsurancePayout/InsuranceFinalRejectItemRaceConditionsTest.php | new | 710 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Tenant/InsurancePayout/InsuranceFinalRejectItemTest.php | new | 2083 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Tenant/Listeners/Wallet/ActivatePendingBalanceTest.php | changed | 3 | 1 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Tenant/Traits/FinalRejectsInsuranceItems.php | new | 197 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Tenant/Traits/InsurancePayoutClaimActions.php | changed | 2 | 1 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Tenant/Traits/InsurancePayoutLifecycle.php | changed | 7 | 5 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Unit/Enum/InsuranceItemStatusEnumTest.php | changed | 33 | 2 | test | docs/rules/general.md, docs/rules/tests.md |

## Entry points the script found (routes, screens, jobs, commands the change reaches)

- controller: app/Http/Controllers/Tenants/RxCreditInsuranceInvoicesController.php routes: {'file': 'routes/tenant.php', 'line': 69, 'text': 'use App\\Http\\Controllers\\Tenants\\RxCreditInsuranceInvoicesController;'}, {'file': 'routes/tenant.php', 'line': 160, 'text': "Route::get('rx-credit-insurance-invoices', [RxCreditInsuranceInvoicesController::class, 'index'])"}, {'file': 'routes/tenant.php', 'line': 163, 'text': "[RxCreditInsuranceInvoicesController::class, 'insuranceApprovalActionsHistory']"}
- listener: app/Listeners/Tenants/Wallet/ActivatePendingBalance.php
- listener: app/Listeners/Tenants/Wallet/RejectActivatedBalance.php
- listener: app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletBalanceToMarketplace.php
- livewire: app/Livewire/Landlord/InsuranceInvoiceReview.php
- app/Models/Landlord/InsuranceStatement.php is reached from: controller app/Http/Controllers/Api/V1/Landlord/NotProductionController.php, controller app/Http/Controllers/Landlord/InsuranceStatementController.php, livewire app/Livewire/Landlord/InsuranceStatementCollection.php, livewire app/Livewire/Landlord/InsuranceStatementFinancials.php, livewire app/Livewire/Landlord/InsuranceStatementPayments.php, livewire app/Livewire/Landlord/InsuranceStatementSubmission.php, livewire app/Livewire/PickerSources/Landlord/InsuranceStatementPickerSource.php, controller app/Http/Controllers/Api/V1/Landlord/WalletInvoiceController.php, controller app/Http/Controllers/Landlord/WalletInvoiceController.php, controller app/Http/Controllers/Tenants/BankTransfersController.php
- app/Models/Landlord/WalletInvoice.php is reached from: controller app/Http/Controllers/Api/V1/Landlord/NotProductionController.php, controller app/Http/Controllers/Api/V1/Landlord/WalletInvoiceController.php, controller app/Http/Controllers/Landlord/WalletInvoiceController.php, controller app/Http/Controllers/Tenants/BankTransfersController.php, controller app/Http/Controllers/Tenants/RxCreditInsuranceInvoicesController.php, controller app/Http/Controllers/Tenants/RxCreditInsuranceSalesController.php, controller app/Http/Controllers/Tenants/WalletInvoicesController.php, job app/Jobs/Landlord/ActivatePayoutJob.php, job app/Jobs/Tenant/SyncInsuranceWalletBalanceJob.php, listener app/Listeners/Landlord/WalletInvoice/DispatchInstantPayout.php
- app/Models/Tenant/Invoice.php is reached from: command app/Console/Commands/ResetTenantDatabase.php, controller app/Http/Controllers/Api/V1/Landlord/NotProductionController.php, controller app/Http/Controllers/Api/V1/NotProductionController.php, controller app/Http/Controllers/Api/V1/Pos/InvoicesController.php, controller app/Http/Controllers/Landlord/WalletInvoiceController.php, controller app/Http/Controllers/Tenants/Pos/V1/POSController.php, controller app/Http/Controllers/Tenants/PurchaseInvoice/V2/PurchaseInvoiceController.php, controller app/Http/Controllers/Tenants/RoleController.php, controller app/Http/Controllers/Tenants/WalletInvoicesController.php, job app/Jobs/ProcessETASubmissionDocumentsJob.php
- app/Models/Tenant/InvoiceItem.php is reached from: command app/Console/Commands/BackfillReturnedInsuranceItemStatus.php, controller app/Http/Controllers/Api/V1/NotProductionController.php, listener app/Listeners/Tenants/WalletInvoice/InvoiceReturn/CreateInvoiceReturnWalletInvoice.php, controller app/Http/Controllers/Tenants/RxCreditInsuranceSalesController.php, controller app/Http/Controllers/Api/V1/InvoiceReturn/InvoiceReturnController.php, livewire app/Livewire/InvoiceReturnHandler.php, livewire app/Livewire/Landlord/InsuranceInvoiceReview.php, command app/Console/Commands/CheckProductExpiryCommand.php, job app/Jobs/Tenant/GetETASubmissionDetails.php, job app/Jobs/Tenant/ProcessOpeningStockChunk.php
- app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php is reached from: controller app/Http/Controllers/Api/V1/Landlord/Customer/OrderRequestController.php, controller app/Http/Controllers/Api/V1/Landlord/Customer/OrderRequestItemController.php, controller app/Http/Controllers/Api/V1/Landlord/Customer/CustomerAddressController.php, controller app/Http/Controllers/Api/V1/Landlord/Customer/CustomerInsuranceCardController.php
- app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php is reached from: controller app/Http/Controllers/Api/V1/Landlord/Customer/OrderRequestItemController.php
- app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php is reached from: controller app/Http/Controllers/Api/V1/Landlord/Customer/OrderRequestController.php, controller app/Http/Controllers/Api/V1/Landlord/Customer/OrderRequestItemController.php, controller app/Http/Controllers/Api/V1/Landlord/Customer/PharmacyController.php
- app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php is reached from: controller app/Http/Controllers/Api/V1/Landlord/Customer/OrderRequestItemController.php
- app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php is reached from: controller app/Http/Controllers/Api/V1/Landlord/Customer/PharmacyController.php
- app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php is reached from: livewire app/Livewire/Landlord/InsuranceInvoiceReview.php
- app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php is reached from: controller app/Http/Controllers/Tenants/RxCreditInsuranceInvoicesController.php, livewire app/Livewire/Landlord/InsuranceInvoiceReviewChecklist.php, livewire app/Livewire/Landlord/InsuranceInvoiceReview.php, controller app/Http/Controllers/Api/V1/Landlord/WalletInvoiceController.php, command app/Console/Commands/BackfillReturnedInsuranceItemStatus.php, listener app/Listeners/Tenants/Wallet/ActivatePendingBalance.php, listener app/Listeners/Tenants/WalletInvoice/InvoiceReturn/CreateInvoiceReturnWalletInvoice.php, controller app/Http/Controllers/Api/V1/Landlord/NotProductionController.php, controller app/Http/Controllers/Landlord/WalletInvoiceController.php, controller app/Http/Controllers/Tenants/BankTransfersController.php
- app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php is reached from: livewire app/Livewire/Landlord/InsuranceInvoiceReview.php
- app/Services/Landlord/BusinessServices/WalletInvoiceReview/GetWalletInvoiceReviewDetailsService.php is reached from: controller app/Http/Controllers/Api/V1/Landlord/WalletInvoiceController.php, livewire app/Livewire/Landlord/InsuranceInvoiceReview.php
- app/Services/Landlord/CrudServices/InsuranceInvoiceService.php is reached from: controller app/Http/Controllers/Landlord/WalletInvoiceController.php, livewire app/Livewire/Landlord/InsuranceInvoiceReview.php, controller app/Http/Controllers/Tenants/BankTransfersController.php, controller app/Http/Controllers/Tenants/RxCreditInsuranceInvoicesController.php, controller app/Http/Controllers/Tenants/RxCreditInsuranceSalesController.php, controller app/Http/Controllers/Tenants/WalletInvoicesController.php, command app/Console/Commands/ActivateEligibleInsurancePayouts.php, command app/Console/Commands/ScanInsuranceEInvoiceChanges.php, controller app/Http/Controllers/Api/V1/Landlord/WalletInvoiceController.php, controller app/Http/Controllers/Landlord/InsuranceStatementController.php
- app/Services/Landlord/CrudServices/InsuranceStatementService.php is reached from: command app/Console/Commands/RotateInsuranceStatements.php, controller app/Http/Controllers/Api/V1/Landlord/NotProductionController.php, controller app/Http/Controllers/Landlord/InsuranceStatementController.php, controller app/Http/Controllers/Landlord/WalletInvoiceController.php, job app/Jobs/Landlord/RecalculateInsuranceStatementTotalsJob.php, livewire app/Livewire/Landlord/InsuranceInvoiceReview.php, livewire app/Livewire/PickerSources/Landlord/InsuranceStatementPickerSource.php, controller app/Http/Controllers/Tenants/RxCreditInsuranceInvoicesController.php, livewire app/Livewire/Landlord/InsuranceInvoiceReviewChecklist.php, livewire app/Livewire/Landlord/InsuranceStatementPayments.php
- app/Services/Landlord/CrudServices/WalletInvoiceService.php is reached from: command app/Console/Commands/ActivateEligibleInsurancePayouts.php, command app/Console/Commands/ScanInsuranceEInvoiceChanges.php, controller app/Http/Controllers/Api/V1/Landlord/WalletInvoiceController.php, controller app/Http/Controllers/Landlord/InsuranceStatementController.php, controller app/Http/Controllers/Landlord/WalletInvoiceController.php, controller app/Http/Controllers/Tenants/RxCreditInsuranceInvoicesController.php, job app/Jobs/Landlord/ActivatePayoutJob.php, listener app/Listeners/Landlord/WalletInvoice/DispatchInstantPayout.php, listener app/Listeners/Tenants/Wallet/ActivatePendingBalance.php, listener app/Listeners/Tenants/WalletInvoice/InvoiceReturn/CreateInvoiceReturnWalletInvoice.php
- app/Services/Tenant/BusinessServices/Insurance/InsuranceAmountCalculatorService.php is reached from: job app/Jobs/Landlord/ActivatePayoutJob.php, listener app/Listeners/Tenants/CashRegister/UpdateCashRegisterReturnBalance.php, listener app/Listeners/Tenants/InvoiceReturn/UpdateInvoiceReturnPaymentProviderBalance.php, listener app/Listeners/Tenants/Transaction/CreateReturnTransaction.php, listener app/Listeners/Tenants/Wallet/ActivatePendingBalance.php, listener app/Listeners/Tenants/Wallet/Concerns/AdjustsPendingInsuranceBalance.php, listener app/Listeners/Tenants/Wallet/RejectActivatedBalance.php, listener app/Listeners/Tenants/Wallet/RejectPendingBalance.php, listener app/Listeners/Tenants/WalletInvoice/InvoiceReturn/CreateInvoiceReturnWalletInvoice.php, controller app/Http/Controllers/Landlord/Manage/RxCreditInsuranceInvoicesManageController.php
- app/Services/Tenant/BusinessServices/Insurance/InsuranceItemStatusService.php is reached from: command app/Console/Commands/BackfillReturnedInsuranceItemStatus.php, listener app/Listeners/Tenants/Wallet/ActivatePendingBalance.php, listener app/Listeners/Tenants/WalletInvoice/InvoiceReturn/CreateInvoiceReturnWalletInvoice.php, controller app/Http/Controllers/Api/V1/Landlord/NotProductionController.php, controller app/Http/Controllers/Api/V1/Landlord/WalletInvoiceController.php, controller app/Http/Controllers/Landlord/WalletInvoiceController.php, controller app/Http/Controllers/Tenants/BankTransfersController.php, controller app/Http/Controllers/Tenants/RxCreditInsuranceInvoicesController.php, controller app/Http/Controllers/Tenants/RxCreditInsuranceSalesController.php, controller app/Http/Controllers/Tenants/WalletInvoicesController.php
- app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php is reached from: job app/Jobs/Tenant/SyncInsuranceWalletInvoiceToLandlordJob.php, listener app/Listeners/Tenants/CashRegister/UpdateCashRegisterBalance.php, listener app/Listeners/Tenants/Transaction/CreateTransaction.php, listener app/Listeners/Tenants/WalletInvoice/CreateWalletInvoice.php, livewire app/Livewire/Landlord/InsuranceInvoiceReview.php, controller app/Http/Controllers/Api/V1/Landlord/NotProductionController.php, controller app/Http/Controllers/Tenants/BankTransfersController.php, controller app/Http/Controllers/Tenants/RxCreditInsuranceInvoicesController.php, controller app/Http/Controllers/Tenants/RxCreditInsuranceSalesController.php, controller app/Http/Controllers/Tenants/WalletInvoicesController.php
- app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php is reached from: listener app/Listeners/Tenants/CashRegister/UpdateCashRegisterBalance.php, listener app/Listeners/Tenants/Transaction/CreateTransaction.php, listener app/Listeners/Tenants/WalletInvoice/CreateWalletInvoice.php, livewire app/Livewire/Landlord/InsuranceInvoiceReview.php, command app/Console/Commands/BackfillReturnedInsuranceItemStatus.php, listener app/Listeners/Tenants/Wallet/ActivatePendingBalance.php, listener app/Listeners/Tenants/WalletInvoice/InvoiceReturn/CreateInvoiceReturnWalletInvoice.php, controller app/Http/Controllers/Api/V1/Pos/InvoicesController.php, controller app/Http/Controllers/Api/V1/Pos/PosCartController.php, controller app/Http/Controllers/Api/V1/Pos/PosCartItemController.php
- app/Services/Tenant/CrudServices/CartService.php is reached from: controller app/Http/Controllers/Api/V1/Pos/InvoicesController.php, controller app/Http/Controllers/Api/V1/Pos/PosCartController.php, controller app/Http/Controllers/Api/V1/Pos/PosCartItemController.php, controller app/Http/Controllers/Tenants/PosInsurance/CartController.php, controller app/Http/Controllers/Tenants/PosInsurance/CartItemController.php, controller app/Http/Controllers/Tenants/PosInsurance/CartMediaController.php, controller app/Http/Controllers/Tenants/PosInsurance/CheckoutController.php, controller app/Http/Controllers/Tenants/PosInsurance/DraftController.php, controller app/Http/Controllers/Tenants/PosInsurance/ScreenController.php, listener app/Listeners/Tenants/Cart/ClearCustomerCartListener.php
- app/Services/Tenant/CrudServices/InvoiceItemsService.php is reached from: controller app/Http/Controllers/Api/V1/InvoiceReturn/InvoiceReturnController.php, controller app/Http/Controllers/Api/V1/NotProductionController.php, livewire app/Livewire/Landlord/InsuranceInvoiceReview.php, controller app/Http/Controllers/Tenants/DemandPlanningController.php, job app/Jobs/Tenant/GenerateDemandForecastingJob.php, controller app/Http/Controllers/Landlord/WalletInvoiceController.php, controller app/Http/Controllers/Tenants/Pos/V1/POSController.php, controller app/Http/Controllers/Api/V1/Pos/InvoicesController.php, controller app/Http/Controllers/Api/V1/Pos/PosCartController.php, controller app/Http/Controllers/Api/V1/Pos/PosCartItemController.php
- app/Services/Tenant/CrudServices/WalletInvoicesService.php is reached from: controller app/Http/Controllers/Api/V1/Landlord/NotProductionController.php, controller app/Http/Controllers/Tenants/BankTransfersController.php, controller app/Http/Controllers/Tenants/RxCreditInsuranceInvoicesController.php, controller app/Http/Controllers/Tenants/RxCreditInsuranceSalesController.php, controller app/Http/Controllers/Tenants/WalletInvoicesController.php, job app/Jobs/Landlord/ActivatePayoutJob.php, listener app/Listeners/Tenants/Wallet/ActivatePendingBalance.php, listener app/Listeners/Tenants/WalletInvoice/CreateWalletInvoice.php, listener app/Listeners/Tenants/WalletInvoice/InvoiceReturn/CreateInvoiceReturnWalletInvoice.php, livewire app/Livewire/Forms/CreateWalletInvoiceForm.php

## The diff, per file

Large files are cut short: for those you see their size and the list of changed places (hunk headers) only. You may
read any file in the worktree (the current directory) if you need more, but keep it short.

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
(diff of 336 lines cut: 6 changed places; the first 100 lines, then the hunk headers)
diff --git a/app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php b/app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php
index 3bafc1af8..fae2f6a8f 100644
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
index 60aac462a..4bed90530 100644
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
@@ -12,6 +15,7 @@
 use Exception;
 use Illuminate\Database\Eloquent\Builder;
 use Illuminate\Database\QueryException;
+use Illuminate\Foundation\Bus\PendingDispatch;
 use Illuminate\Support\Collection;
 use Illuminate\Support\Facades\DB;
 
@@ -189,7 +193,12 @@ public function recalculateBalance(InsuranceStatement $statement): InsuranceStat
 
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
@@ -291,7 +300,7 @@ public function moveWalletInvoiceToAnotherStatement(
             throw new Exception('Cannot move a fully-returned claim to another statement — it carries no balance in any statement.');
         }
 
-        $amount = $walletInvoice->rx_amount_with_beneficiary_co_payment;
+        $amount = (float) $walletInvoice->rx_amount_with_beneficiary_co_payment;
 
         // Determine which balance column to update
         [$column] = match ($walletInvoice->insurance_approval_status) {
@@ -304,6 +313,8 @@ public function moveWalletInvoiceToAnotherStatement(
             ),
         };
 
+        $oldStatementId = $walletInvoice->insurance_statement_id;
+
         // Update wallet_invoice record first
         $walletInvoice->update([
             'insurance_statement_id' => $insuranceStatementId,
@@ -312,5 +323,21 @@ public function moveWalletInvoiceToAnotherStatement(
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
index 4f0610680..e357fa842 100755
--- a/app/Services/Landlord/CrudServices/WalletInvoiceService.php
+++ b/app/Services/Landlord/CrudServices/WalletInvoiceService.php
@@ -479,7 +479,7 @@ private function isFullyReturned(WalletInvoice $claim, Collection $linkedReturns
 
             // Only the columns the line check reads, because this runs while the claim's status change waits on it.
             $sale->load([
-                'items' => fn (HasMany $items): HasMany => $items->select(['id', 'invoice_id', 'item_landlord_id', 'unit_landlord_id', 'quantity', 'rejected_from_insurance']),
+                'items' => fn (HasMany $items): HasMany => $items->select(['id', 'invoice_id', 'item_landlord_id', 'unit_landlord_id', 'quantity', 'rejected_from_insurance', 'insurance_item_status']),
                 'items.item' => fn (BelongsTo $item): BelongsTo => $item->select(['id', 'itemable_type', 'itemable_id']),
                 'items.item.itemable' => fn (MorphTo $itemable): MorphTo => $itemable->constrain([
                     Product::class => fn (Builder $product): Builder => $product->select(['id', 'packaging_id', 'sub_packaging_id', 'sub_packaging_count', 'dosage_form_id', 'dosage_form_count']),
@@ -487,8 +487,17 @@ private function isFullyReturned(WalletInvoice $claim, Collection $linkedReturns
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

### app/Services/Tenant/BusinessServices/Insurance/InsuranceAmountCalculatorService.php (+108 -4)
```diff
diff --git a/app/Services/Tenant/BusinessServices/Insurance/InsuranceAmountCalculatorService.php b/app/Services/Tenant/BusinessServices/Insurance/InsuranceAmountCalculatorService.php
index c28317484..4c3351bc3 100644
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

### app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php (+110 -17)
```diff
diff --git a/app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php b/app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php
index 0e467c602..ebb30377b 100644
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
-     * @return array{walletInvoice: WalletInvoice, pharmacy: Pharmacy, isClaim: bool, parentClaim: ?WalletInvoice, medicalInsuranceCompany: MedicalInsuranceCompany, landlordWallet: LandlordWallet, statement: InsuranceStatement, meta: array{invoice_number: int|string|null, claim_form: ?string, service_date: ?Carbon, collected_at: mixed}, payoutEligibleAt: Carbon, creditEligibility: CreditEligibility, landlordAmount: float, landlordReturnExcess: ?float, returnPendingAmount: float, rejectedReturnAmount: float, pharmacyWallet: Wallet}|null
+     * @return array{walletInvoice: WalletInvoice, pharmacy: Pharmacy, isClaim: bool, parentClaim: ?WalletInvoice, medicalInsuranceCompany: MedicalInsuranceCompany, landlordWallet: LandlordWallet, statement: InsuranceStatement, meta: array{invoice_number: int|string|null, claim_form: ?string, service_date: ?Carbon, collected_at: mixed}, payoutEligibleAt: Carbon, creditEligibility: CreditEligibility, pharmacyWallet: Wallet}|null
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
-     * @param  array{walletInvoice: WalletInvoice, pharmacy: Pharmacy, isClaim: bool, parentClaim: ?WalletInvoice, medicalInsuranceCompany: MedicalInsuranceCompany, landlordWallet: LandlordWallet, statement: InsuranceStatement, meta: array{invoice_number: int|string|null, claim_form: ?string, service_date: ?Carbon, collected_at: mixed}, payoutEligibleAt: Carbon, creditEligibility: CreditEligibility, landlordAmount: float, landlordReturnExcess: ?float, returnPendingAmount: float, rejectedReturnAmount: float, pharmacyWallet: Wallet}  $sync
-     * @return array{statementId: ?string, notifyMarketplace: bool}
+     * @param  array{walletInvoice: WalletInvoice, pharmacy: Pharmacy, isClaim: bool, parentClaim: ?WalletInvoice, medicalInsuranceCompany: MedicalInsuranceCompany, landlordWallet: LandlordWallet, statement: InsuranceStatement, meta: array{invoice_number: int|string|null, claim_form: ?string, service_date: ?Carbon, collected_at: mixed}, payoutEligibleAt: Carbon, creditEligibility: CreditEligibility, pharmacyWallet: Wallet}  $sync
+     * @return array{statementId: ?string, notifyMarketplace: bool, parentStatementId: ?string}
      *
      * @throws ParentWalletInvoiceNotSyncedException
      * @throws \Throwable
@@ -189,6 +228,8 @@ private function syncUnderClaimLock(array $sync): array
         /** @var WalletInvoice $lockedClaim */
         $lockedClaim = $this->walletInvoicesService->findById($parentClaim->id ?? $walletInvoice->id, should_lock_for_update: true);
 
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
      * @param  array{walletInvoice: WalletInvoice, pharmacy: Pharmacy, isClaim: bool, parentClaim: ?WalletInvoice, medicalInsuranceCompany: MedicalInsuranceCompany, landlordWallet: LandlordWallet, statement: InsuranceStatement, meta: array{invoice_number: int|string|null, claim_form: ?string, service_date: ?Carbon, collected_at: mixed}, payoutEligibleAt: Carbon, creditEligibility: CreditEligibility, landlordAmount: float, landlordReturnExcess: ?float, returnPendingAmount: float, rejectedReturnAmount: float, pharmacyWallet: Wallet}  $sync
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
      * @param  array{walletInvoice: WalletInvoice, pharmacy: Pharmacy, isClaim: bool, parentClaim: ?WalletInvoice, medicalInsuranceCompany: MedicalInsuranceCompany, landlordWallet: LandlordWallet, statement: InsuranceStatement, meta: array{invoice_number: int|string|null, claim_form: ?string, service_date: ?Carbon, collected_at: mixed}, payoutEligibleAt: Carbon, creditEligibility: CreditEligibility, landlordAmount: float, landlordReturnExcess: ?float, returnPendingAmount: float, rejectedReturnAmount: float, pharmacyWallet: Wallet}  $sync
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
@@ -332,9 +376,32 @@ private function reverseReturn(array $sync, WalletInvoice $lockedClaim, Landlord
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
+            // When the line's share still sits in the claim's own amount, the return row offsets it, so rejected_items_amount has nothing to give back. A claim whose statement
+            // took money keeps the rejected figure that statement counted; the pharmacy side above still gets its share back.
+            $landlordShare = $this->finalRejectedShareStaysInClaim($invoiceReturn, $landlordParent) || $landlordParent->statement?->hasTakenMoney()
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
@@ -380,6 +447,20 @@ private function recalculateStatementTotals(?string $statementId): void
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
      * @param  array{walletInvoice: WalletInvoice, pharmacy: Pharmacy, isClaim: bool, parentClaim: ?WalletInvoice, medicalInsuranceCompany: MedicalInsuranceCompany, landlordWallet: LandlordWallet, statement: InsuranceStatement, meta: array{invoice_number: int|string|null, claim_form: ?string, service_date: ?Carbon, collected_at: mixed}, payoutEligibleAt: Carbon, creditEligibility: CreditEligibility, landlordAmount: float, landlordReturnExcess: ?float, returnPendingAmount: float, rejectedReturnAmount: float, pharmacyWallet: Wallet}  $sync
      */
@@ -391,9 +472,21 @@ private function landlordWalletInvoiceDTO(array $sync, ?LandlordWalletInvoice $l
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

### app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php (+77 -14)
```diff
diff --git a/app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php b/app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php
index c3bd4b4a8..2a319f5ea 100644
--- a/app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php
+++ b/app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php
@@ -1,5 +1,7 @@
 <?php
 
+declare(strict_types=1);
+
 namespace App\Services\Tenant\BusinessServices\WalletInvoice;
 
 use App\DataTransferObjects\Tenants\Wallet\WalletDTO;
@@ -106,7 +108,7 @@ public function calculateCommissionFromSimulatedInvoice(Invoice $invoice, array
                     throw new NotSupportedByInsuranceException(item: $invoiceItem['name'] ?? 'Unknown Item');
                 }
 
-                $companyCommissionRate = $tenantMatchedCategory->rx_commission_rate ?? 0.0;
+                $companyCommissionRate = (float) ($tenantMatchedCategory->rx_commission_rate ?? 0.0);
                 $tenantCommissionRate = (float) $tenantMatchedCategory->commission_rate;
             }
 
@@ -245,7 +247,7 @@ public function calculateCommission(Invoice $invoice, float $amount): array
                 }
 
                 // The insurance company's commission is this pharmacy group's own rate, not the landlord's
-                $companyCommissionRate = $tenantMatchedCategory->rx_commission_rate ?? 0.0;
+                $companyCommissionRate = (float) ($tenantMatchedCategory->rx_commission_rate ?? 0.0);
                 $tenantCommissionRate = (float) $tenantMatchedCategory->commission_rate;
             }
 
@@ -327,6 +329,7 @@ public function calculateCommission(Invoice $invoice, float $amount): array
                 // Assign the RX insurance commission to the update data array.
                 // This represents the commission the pharmacy or insurance company earns.
                 $updateData['rx_insurance_commission'] = $rxCommission;
+                $updateData['contracted_rx_commission_rate'] = $companyCommissionRate;
 
                 // Calculate the insurance profit to show the pharmacy owner how much they earned
                 // from RX insurance for this item.
@@ -417,6 +420,52 @@ private function bookedOrCurrentRate(InvoiceItem $invoiceItem, string $landlordC
         )->amount();
     }
 
+    /**
+     * The insurance company's RX commission rate to price the item at. Every recalculation takes the current rate, so a corrected rate reaches the claim. Only an item final reject
+     * keeps the rate the line was last priced at: it re-prices the other lines only because their capped part moved, and a rate change since then is not a rejection. A line priced
+     * before the rate was kept has none and takes the current rate.
+     */
+    private function rxRate(InvoiceItem $invoiceItem, float $currentRate, bool $keepPricedRxRate): float
+    {
+        return $keepPricedRxRate && ! is_null($invoiceItem->contracted_rx_commission_rate) ? (float) $invoiceItem->contracted_rx_commission_rate : $currentRate;
+    }
+
+    /**
+     * The RX commission rate a line priced before the rate was kept was sold at. The line's RX money moves in a straight line with the rate in every mode, so pricing it at 0% and
+     * 100% and placing its stored money between the two gives the rate back. Null when the line has nothing to read it from.
+     */
+    public function soldRxRate(InvoiceItem $invoiceItem): ?float
+    {
+        $invoice = $invoiceItem->invoice;
+        $insuranceCompany = $invoice->insuranceCompany;
+        $baseAmount = ((float) $invoiceItem->price * (float) $invoiceItem->quantity) - (float) ($invoiceItem->capped_amount ?? 0);
+
+        // The pharmacy rate is part of some copays, so a line with no booked pharmacy rate cannot be read back
+        if (is_null($insuranceCompany->template_insurance_company_id) || $invoiceItem->rejected_from_insurance || is_null($invoiceItem->contracted_category_commission_rate) || $baseAmount <= 0) {
+            return null;
+        }
+
+        $rxMoneyAt = function (float $rxRate) use ($baseAmount, $invoice, $invoiceItem, $insuranceCompany): float {
+            [$commission, $coPayment] = $invoice->insurance_payment_type == InsuranceCompanySupportTypes::CASH->value
+                ? $this->calculateForCashMode($baseAmount, $invoice, $rxRate, InsuranceCompanyType::RX)
+                : $this->calculateRegularModeForRx($baseAmount, $invoice, (float) $invoiceItem->contracted_category_commission_rate, $rxRate, $insuranceCompany);
+
+            return $commission - $coPayment;
+        };
+
+        $atZero = $rxMoneyAt(0.0);
+        $atHundred = $rxMoneyAt(100.0);
+
+        // A copay of 100% leaves nothing that moves with the rate
+        if (abs($atHundred - $atZero) < 0.0001) {
+            return null;
+        }
+
+        $rate = round(100 * ((float) $invoiceItem->rx_insurance_commission - (float) $invoiceItem->rx_insurance_co_payment - $atZero) / ($atHundred - $atZero), 2);
+
+        return $rate >= 0 && $rate <= 100 ? $rate : null;
+    }
+
     /**
      * @return array{consumer_price: float, wac: float}
      */
@@ -444,7 +493,7 @@ private function resolveItemPricing(InvoiceItem $invoiceItem): array
     public function createWalletInvoice(Invoice $invoice): void
     {
         // Logic for insurance company invoice creation
-        $amount = $invoice->grand_total; // Assuming total amount as the invoice amount
+        $amount = (float) $invoice->grand_total; // Assuming total amount as the invoice amount
         // create in case insurance has wallet and if not create wallet
         if (is_null($invoice->insuranceCompany->wallet)) {
             $walletDTO = new WalletDTO(
@@ -501,14 +550,14 @@ public function createReversalWalletInvoiceForCanceledReturn(InvoiceReturn $invo
             invoiceable_type: $invoiceReturn->getMorphClass(),
             wallet_id: $originalReturnWalletInvoice->wallet_id,
             amount: -$originalReturnWalletInvoice->amount,
-            current_balance: $originalReturnWalletInvoice->wallet->balance ?? 0,
+            current_balance: (float) ($originalReturnWalletInvoice->wallet->balance ?? 0),
             external_type: WalletInvoicesExternalTypesEnum::INSURANCE_COMPANY->value,
             pharmacy_id: $invoiceReturn->pharmacy_id,
             beneficiary_co_payment: -($originalReturnWalletInvoice->beneficiary_co_payment ?? 0),
             // A cap threshold, not a balance flow — carried unchanged, matching how the
             // original return's own row stored it (see CreateInvoiceReturnWalletInvoice::
             // calculateInsuranceReturnCopayCeilingLimit()).
-            copay_ceiling_limit: $originalReturnWalletInvoice->copay_ceiling_limit,
+            copay_ceiling_limit: $originalReturnWalletInvoice->copay_ceiling_limit === null ? null : (float) $originalReturnWalletInvoice->copay_ceiling_limit,
             company_excess_payment: -($originalReturnWalletInvoice->company_excess_payment ?? 0),
             is_return_cancellation_reversal: true,
         );
@@ -612,7 +661,7 @@ private function calculateRegularMode(float $baseAmount, Invoice $invoice, $comm
      * Update a single invoice item (price, quantity, contracted_category_landlord_id, total_price)
      * then recalculate insurance fields for that item and finally recalc invoice totals.
      *
-     * @param  array  $input  ['price' => float, 'quantity' => int, 'contracted_category_landlord_id' => int]
+     * @param  array  $input  ['price' => float, 'quantity' => int, 'contracted_category_landlord_id' => int]; `final_rejected => true` final-rejects the item instead of the in-review reject
      * @return array ['invoice_item' => InvoiceItemModel, 'totals' => array]
      *
      * Throws NotSupportedByInsuranceException if category not supported.
@@ -651,7 +700,9 @@ public function updateInvoiceItemAndRecalculate(string $invoiceItemId, array $in
             ...($categoryChanged ? ['contracted_category_commission_rate' => null] : []),
         ]);
 
-        if ($newRejectedFromInsurance !== $oldRejectedFromInsurance) {
+        if ($input['final_rejected'] ?? false) {
+            $this->insuranceItemStatusService->markItemFinalRejected($invoiceItem);
+        } elseif ($newRejectedFromInsurance !== $oldRejectedFromInsurance) {
             $newRejectedFromInsurance
                 ? $this->insuranceItemStatusService->markItemRejected($invoiceItem)
                 : $this->insuranceItemStatusService->markItemUnrejected($invoiceItem);
@@ -701,7 +752,8 @@ public function updateInvoiceItemAndRecalculate(string $invoiceItemId, array $in
         // 🔥 IMPORTANT: A change to one item can affect the global sub_total and therefore
         // the global capping logic, which may land on a totally different item.
         // We MUST recalculate all items.
-        $this->recalculateInvoiceItemsInsurance($invoice->id);
+        // A final reject keeps the other lines priced as sold: only a line whose capped part moved is re-priced, so today's RX commission rate never rewrites a line it does not touch
+        $this->recalculateInvoiceItemsInsurance($invoice->id, onlyLinesWhoseCapChanged: (bool) ($input['final_rejected'] ?? false));
 
         $invoiceItem->fresh(['invoice']);
 
@@ -737,10 +789,11 @@ public function updateInvoiceItemAndRecalculate(string $invoiceItemId, array $in
      * Recalculate insurance fields for ALL invoice items
      * then recalculate invoice totals.
      *
+     * With $onlyLinesWhoseCapChanged, a line whose capped part stayed the same keeps the values it was sold at.
      *
      * @throws NotSupportedByInsuranceException
      */
-    public function recalculateInvoiceItemsInsurance(string $invoiceId): void
+    public function recalculateInvoiceItemsInsurance(string $invoiceId, bool $onlyLinesWhoseCapChanged = false): void
     {
         /** @var Invoice $invoice */
         $invoice = Invoice::query()
@@ -791,14 +844,17 @@ public function recalculateInvoiceItemsInsurance(string $invoiceId): void
         $invoice->update(['sub_total' => $newSubTotal]);
 
         // Reset all caps first (Eloquent collection mutation)
+        $capsBefore = [];
+
         foreach ($invoice->items as $idx => $item) {
+            $capsBefore[$item->id] = (float) $item->capped_amount;
             $item->capped_amount = 0;
 
             // Prepare parallel rxCommissions for the service
             $supportedSource = $supportedCategorySources->firstWhere('contracted_category_landlord_id', $item->contracted_category_landlord_id);
 
-            // The insurance company's commission at this pharmacy group's own rate
-            $rxRate = $supportedSource->rx_commission_rate ?? 0;
+            // The insurance company's commission at this pharmacy group's own rate; an item final reject keeps the rate each line was priced at
+            $rxRate = $this->rxRate($item, (float) ($supportedSource->rx_commission_rate ?? 0), keepPricedRxRate: $onlyLinesWhoseCapChanged);
 
             // Set directly on item to be used by capping service sort
             $item->rx_commission_rate = $rxRate;
@@ -842,12 +898,17 @@ public function recalculateInvoiceItemsInsurance(string $invoiceId): void
                 continue; // skip rejected items
             }
 
+            if ($onlyLinesWhoseCapChanged && round($capsBefore[$invoiceItem->id] - (float) $invoiceItem->capped_amount, 2) == 0.0) {
+                continue;
+            }
+
             $calc = $this->calculateItemValues(
                 invoice: $invoice,
                 invoiceItem: $invoiceItem,
                 supportedCategorySources: $supportedCategorySources,
                 insuranceCompany: $insuranceCompany,
-                landlordMedicalInsuranceCompany: $landlordMedicalInsuranceCompany
+                landlordMedicalInsuranceCompany: $landlordMedicalInsuranceCompany,
+                keepPricedRxRate: $onlyLinesWhoseCapChanged,
             );
 
             $invoiceItem->update($calc['updateData']);
@@ -875,7 +936,8 @@ private function calculateItemValues(
         $invoiceItem,
         $supportedCategorySources,
         InsuranceCompany $insuranceCompany,
-        $landlordMedicalInsuranceCompany = null
+        $landlordMedicalInsuranceCompany = null,
+        bool $keepPricedRxRate = false,
     ): array {
         $contractedCategoryId = $invoiceItem->contracted_category_landlord_id ?? null;
 
@@ -907,7 +969,7 @@ private function calculateItemValues(
                 throw new NotSupportedByInsuranceException(item: $invoiceItem->name ?? 'Unknown Item');
             }
 
-            $companyCommissionRate = $tenantMatchedCategory->rx_commission_rate ?? 0.0;
+            $companyCommissionRate = $this->rxRate($invoiceItem, (float) ($tenantMatchedCategory->rx_commission_rate ?? 0.0), $keepPricedRxRate);
             $tenantCommissionRate = (float) $tenantMatchedCategory->commission_rate;
         }
 
@@ -969,6 +1031,7 @@ private function calculateItemValues(
         if (! is_null($insuranceCompany->template_insurance_company_id)) {
             $updateData['rx_insurance_co_payment'] = $rxCoPayment;
             $updateData['rx_insurance_commission'] = $rxCommission;
+            $updateData['contracted_rx_commission_rate'] = $companyCommissionRate;
 
             // profit calculations (copying your original block)
             ['consumer_price' => $consumerPrice, 'wac' => $wac] = $this->resolveItemPricing($invoiceItem);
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

### app/Services/Tenant/CrudServices/InvoiceItemsService.php (+13 -0)
```diff
diff --git a/app/Services/Tenant/CrudServices/InvoiceItemsService.php b/app/Services/Tenant/CrudServices/InvoiceItemsService.php
index c76b64dbf..bbbbe6469 100755
--- a/app/Services/Tenant/CrudServices/InvoiceItemsService.php
+++ b/app/Services/Tenant/CrudServices/InvoiceItemsService.php
@@ -1,5 +1,7 @@
 <?php
 
+declare(strict_types=1);
+
 namespace App\Services\Tenant\CrudServices;
 
 use App\Enum\DiscountType;
@@ -63,6 +65,17 @@ public function getOfInvoiceForCommission(string $invoiceId): Collection
         return $query->acrossPharmacies()->where('invoice_id', $invoiceId)->get(['id', 'quantity', 'total_price', 'capped_amount', 'rx_insurance_co_payment', 'rx_insurance_commission', 'rejected_from_insurance'])->keyBy('id');
     }
 
+    /**
+     * One line of the invoice whichever pharmacy sold it, or null when the id is not a line of that invoice.
+     */
+    public function findOfInvoice(string $invoiceId, string $invoiceItemId): ?InvoiceItem
+    {
+        /** @var Builder<InvoiceItem> $query */
+        $query = $this->getQuery();
+
+        return $query->acrossPharmacies()->where('invoice_id', $invoiceId)->whereKey($invoiceItemId)->first();
+    }
+
     public function getInvoiceItemForReturns(string $invoice_item_id): Model
     {
         return $this->getQuery()
```

### app/Services/Tenant/CrudServices/WalletInvoicesService.php (+5 -4)
```diff
diff --git a/app/Services/Tenant/CrudServices/WalletInvoicesService.php b/app/Services/Tenant/CrudServices/WalletInvoicesService.php
index dc5de5226..ec0eb0ca3 100755
--- a/app/Services/Tenant/CrudServices/WalletInvoicesService.php
+++ b/app/Services/Tenant/CrudServices/WalletInvoicesService.php
@@ -275,7 +275,8 @@ public function findManyPayoutActivationTargets(array $ids, array $columns = ['*
             'pharmacy',
             'invoiceable' => fn (MorphTo $morphTo) => $morphTo->morphWith([
                 InvoiceReturn::class => ['invoice.items', 'invoiceItem'],
-                Invoice::class => ['items'],
+                // The returns and the product are what tells a line returned in full, which the payout of a final-rejected claim counts as gone
+                Invoice::class => ['items.itemReturns', 'items.item.itemable'],
             ]),
         ])->keyBy('id');
     }
@@ -294,14 +295,14 @@ public function markPaidOut(array $ids, Carbon $paidOutAt): void
         $this->getQuery()->whereIn('id', $ids)->whereNull('payout_activated_at')->update(['payout_activated_at' => $paidOutAt]);
     }
 
-    public function finalReject(WalletInvoice $walletInvoice, \App\Models\Landlord\WalletInvoice $landlordWalletInvoice): void
+    public function finalReject(WalletInvoice $walletInvoice, \App\Models\Landlord\WalletInvoice $landlordWalletInvoice, bool $fromItemFinalReject = false): void
     {
-        DB::connection('tenant')->transaction(function () use ($walletInvoice, $landlordWalletInvoice) {
+        DB::connection('tenant')->transaction(function () use ($walletInvoice, $landlordWalletInvoice, $fromItemFinalReject) {
 
             $this->transitionInsuranceApprovalStatus($walletInvoice, InsuranceWalletInvoiceStatusEnum::FINAL_REJECTED);
 
             // Fire after everything inside transaction succeeds
-            event(new LandlordInsuranceWalletInvoiceFinalRejected($walletInvoice, $landlordWalletInvoice));
+            event(new LandlordInsuranceWalletInvoiceFinalRejected($walletInvoice, $landlordWalletInvoice, $fromItemFinalReject));
         });
     }
 
```

### config/landlordPermissionList.php (+1 -0)
```diff
diff --git a/config/landlordPermissionList.php b/config/landlordPermissionList.php
index ae5f315a0..da7f27eda 100644
--- a/config/landlordPermissionList.php
+++ b/config/landlordPermissionList.php
@@ -79,6 +79,7 @@
         LandlordPermissionEnum::ACCOUNTANT_APPROVAL->value,
         LandlordPermissionEnum::REJECT_INSURANCE_INVOICE->value,
         LandlordPermissionEnum::FINAL_REJECT_INSURANCE_INVOICE->value,
+        LandlordPermissionEnum::FINAL_REJECT_INSURANCE_INVOICE_ITEM->value,
         LandlordPermissionEnum::PRINT_INSURANCE_INVOICE->value,
         LandlordPermissionEnum::REJECT_INSURANCE_INVOICE_ITEM->value,
         LandlordPermissionEnum::UPDATE_INSURANCE_INVOICE_ITEM->value,
```

### database/migrations/2026_12_08_110000_add_final_rejected_shares_to_invoice_items_table.php (+44 -0)
```diff
diff --git a/database/migrations/2026_12_08_110000_add_final_rejected_shares_to_invoice_items_table.php b/database/migrations/2026_12_08_110000_add_final_rejected_shares_to_invoice_items_table.php
new file mode 100644
index 000000000..a0e0b82c4
--- /dev/null
+++ b/database/migrations/2026_12_08_110000_add_final_rejected_shares_to_invoice_items_table.php
@@ -0,0 +1,44 @@
+<?php
+
+declare(strict_types=1);
+
+use Illuminate\Database\Migrations\Migration;
+use Illuminate\Database\Schema\Blueprint;
+use Illuminate\Support\Facades\Schema;
+
+return new class extends Migration
+{
+    /**
+     * Run the migrations.
+     */
+    public function up(): void
+    {
+        // Pre-deploy, additive: the pharmacy's and the landlord's share booked when a line was final-rejected after final approval, scaled to the line's whole quantity.
+        // Only such lines carry them, so a later return takes back exactly what was booked.
+        if (! Schema::hasColumn('invoice_items', 'final_rejected_pharmacy_share')) {
+            Schema::table('invoice_items', function (Blueprint $table): void {
+                $table->decimal('final_rejected_pharmacy_share', 10, 2)->nullable()->after('insurance_item_status');
+            });
+        }
+
+        if (! Schema::hasColumn('invoice_items', 'final_rejected_landlord_share')) {
+            Schema::table('invoice_items', function (Blueprint $table): void {
+                $table->decimal('final_rejected_landlord_share', 10, 2)->nullable()->after('final_rejected_pharmacy_share');
+            });
+        }
+    }
+
+    /**
+     * Reverse the migrations.
+     */
+    public function down(): void
+    {
+        foreach (['final_rejected_landlord_share', 'final_rejected_pharmacy_share'] as $column) {
+            if (Schema::hasColumn('invoice_items', $column)) {
+                Schema::table('invoice_items', function (Blueprint $table) use ($column): void {
+                    $table->dropColumn($column);
+                });
+            }
+        }
+    }
+};
```

### database/migrations/2026_12_13_100000_add_contracted_rx_commission_rate_to_invoice_items_table.php (+36 -0)
```diff
diff --git a/database/migrations/2026_12_13_100000_add_contracted_rx_commission_rate_to_invoice_items_table.php b/database/migrations/2026_12_13_100000_add_contracted_rx_commission_rate_to_invoice_items_table.php
new file mode 100644
index 000000000..b72fae287
--- /dev/null
+++ b/database/migrations/2026_12_13_100000_add_contracted_rx_commission_rate_to_invoice_items_table.php
@@ -0,0 +1,36 @@
+<?php
+
+declare(strict_types=1);
+
+use Illuminate\Database\Migrations\Migration;
+use Illuminate\Database\Schema\Blueprint;
+use Illuminate\Support\Facades\Schema;
+
+return new class extends Migration
+{
+    /**
+     * Run the migrations.
+     */
+    public function up(): void
+    {
+        // Pre-deploy, additive: the insurance company's RX commission rate the line was last priced at. Every pricing writes it; only an item final reject reads it, when it
+        // re-prices the other lines of a sub-total-limit claim, so a rate change since then is not booked as a rejection. Lines priced before stay null and take the current rate.
+        if (! Schema::hasColumn('invoice_items', 'contracted_rx_commission_rate')) {
+            Schema::table('invoice_items', function (Blueprint $table): void {
+                $table->decimal('contracted_rx_commission_rate', 5, 2)->nullable()->after('contracted_category_commission_rate');
+            });
+        }
+    }
+
+    /**
+     * Reverse the migrations.
+     */
+    public function down(): void
+    {
+        if (Schema::hasColumn('invoice_items', 'contracted_rx_commission_rate')) {
+            Schema::table('invoice_items', function (Blueprint $table): void {
+                $table->dropColumn('contracted_rx_commission_rate');
+            });
+        }
+    }
+};
```

### database/migrations/2026_12_14_100000_backfill_contracted_rx_commission_rate_on_final_approval_invoice_items.php (+60 -0)
```diff
diff --git a/database/migrations/2026_12_14_100000_backfill_contracted_rx_commission_rate_on_final_approval_invoice_items.php b/database/migrations/2026_12_14_100000_backfill_contracted_rx_commission_rate_on_final_approval_invoice_items.php
new file mode 100644
index 000000000..8275618e1
--- /dev/null
+++ b/database/migrations/2026_12_14_100000_backfill_contracted_rx_commission_rate_on_final_approval_invoice_items.php
@@ -0,0 +1,60 @@
+<?php
+
+declare(strict_types=1);
+
+use App\Enum\InsuranceWalletInvoiceStatusEnum;
+use App\Models\Tenant\InvoiceItem;
+use App\Services\Tenant\BusinessServices\WalletInvoice\InsuranceWalletInvoiceService;
+use Illuminate\Database\Eloquent\Builder;
+use Illuminate\Database\Eloquent\Collection;
+use Illuminate\Database\Eloquent\Relations\Relation;
+use Illuminate\Database\Migrations\Migration;
+use Illuminate\Support\Facades\DB;
+
+/**
+ * Lines priced before the RX commission rate was kept would be re-priced at today's rate by an item final reject. This reads back the rate each line of a claim still at Final
+ * Approval was sold at. Only empty rates are filled, so a re-run after a crash picks up where it stopped.
+ */
+return new class extends Migration
+{
+    public function up(): void
+    {
+        $insuranceWalletInvoiceService = app(InsuranceWalletInvoiceService::class);
+        $filled = 0;
+        $skipped = 0;
+
+        InvoiceItem::query()
+            ->withoutGlobalScopes()
+            ->whereNull('contracted_rx_commission_rate')
+            ->whereHas('invoice', fn (Builder $invoice): Builder => $invoice->withoutGlobalScopes()
+                ->whereHas('insuranceCompany', fn (Builder $company): Builder => $company->withoutGlobalScopes()->whereNotNull('template_insurance_company_id'))
+                ->whereHas('walletInvoices', fn (Builder $claim): Builder => $claim->withoutGlobalScopes()->where('insurance_approval_status', InsuranceWalletInvoiceStatusEnum::FINAL_APPROVAL->value)))
+            ->with(['invoice' => fn (Relation $invoice): Relation => $invoice->withoutGlobalScopes()->with([
+                'insuranceCompany' => fn (Relation $company): Relation => $company->withoutGlobalScopes(),
+                'insurancePaymentContribution' => fn (Relation $contribution): Relation => $contribution->withoutGlobalScopes(),
+            ])])
+            ->chunkById(500, function (Collection $invoiceItems) use ($insuranceWalletInvoiceService, &$filled, &$skipped): void {
+                foreach ($invoiceItems as $invoiceItem) {
+                    $soldRxRate = $insuranceWalletInvoiceService->soldRxRate($invoiceItem);
+
+                    if (is_null($soldRxRate)) {
+                        $skipped++;
+
+                        continue;
+                    }
+
+                    DB::connection('tenant')->table('invoice_items')->where('id', $invoiceItem->id)->update(['contracted_rx_commission_rate' => $soldRxRate]);
+                    $filled++;
+                }
+            });
+
+        if (! app()->runningUnitTests()) {
+            logger()->info(sprintf('Sold RX commission rate backfilled: %d lines filled, %d lines left empty.', $filled, $skipped));
+        }
+    }
+
+    public function down(): void
+    {
+        // The filled rates are the ones the lines were sold at, so there is nothing to undo.
+    }
+};
```

### database/migrations/landlord/2026_12_08_100000_add_rejected_items_amount_to_wallet_invoices_table.php (+37 -0)
```diff
diff --git a/database/migrations/landlord/2026_12_08_100000_add_rejected_items_amount_to_wallet_invoices_table.php b/database/migrations/landlord/2026_12_08_100000_add_rejected_items_amount_to_wallet_invoices_table.php
new file mode 100644
index 000000000..381a68781
--- /dev/null
+++ b/database/migrations/landlord/2026_12_08_100000_add_rejected_items_amount_to_wallet_invoices_table.php
@@ -0,0 +1,37 @@
+<?php
+
+declare(strict_types=1);
+
+use Illuminate\Database\Migrations\Migration;
+use Illuminate\Database\Schema\Blueprint;
+use Illuminate\Support\Facades\Schema;
+
+return new class extends Migration
+{
+    /**
+     * Run the migrations.
+     */
+    public function up(): void
+    {
+        // Pre-deploy, additive: the part of an approved claim's amount that final-rejected item lines took
+        // out after final approval. The claim's `amount` keeps only what is still approved.
+        // The default of 0 is deliberate: old code keeps inserting claims during the zero-downtime deploy and never writes this column, and increment() on NULL stays NULL.
+        if (! Schema::connection('landlord')->hasColumn('wallet_invoices', 'rejected_items_amount')) {
+            Schema::connection('landlord')->table('wallet_invoices', function (Blueprint $table): void {
+                $table->decimal('rejected_items_amount', 10, 2)->default(0)->after('amount');
+            });
+        }
+    }
+
+    /**
+     * Reverse the migrations.
+     */
+    public function down(): void
+    {
+        if (Schema::connection('landlord')->hasColumn('wallet_invoices', 'rejected_items_amount')) {
+            Schema::connection('landlord')->table('wallet_invoices', function (Blueprint $table): void {
+                $table->dropColumn('rejected_items_amount');
+            });
+        }
+    }
+};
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

### docs/feature/insurance-final-reject-item.md (+115 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,115 @@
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

### tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php (+381 -28)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -56,7 +56,9 @@
@@ -64,6 +66,7 @@
@@ -84,6 +87,9 @@ class CustomerOrderRequestTest extends BaseLandlordTestCase
@@ -176,6 +182,9 @@ protected function setUp(): void
@@ -457,6 +466,8 @@ public function test_customer_can_add_product_when_existing_item_loses_coverage(
@@ -552,24 +563,334 @@ public function test_unauthenticated_customer_cannot_add_order_request_item(): v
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
(not shown: the total size limit was reached; hunk headers only)
@@ -12,6 +12,7 @@
@@ -274,4 +275,57 @@ public function test_customer_cursor_list_has_no_next_page_when_all_serving_tena
```

### tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php (+369 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,369 @@
@@ -0,0 +1,369 @@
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

### tests/Landlord/Traits/CreatesOrderRequests.php (+49 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -5,13 +5,17 @@
@@ -62,4 +66,49 @@ protected function createOrderRequest(Customer $customer, OrderRequestStatus $st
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

Reply with one JSON object and nothing else (a ```json block is fine):

```json
{
  "summary": "what this PR does, in two to four short sentences at feature level, keyword first",
  "routes": [
    {"screen": "the human label: Landlord > Insurance invoice review, or Scheduled insurance payout run (no screen)",
     "method": "GET | POST | PUT | PATCH | DELETE, or CLI for a console command or scheduled run",
     "uri": "the real URI from routes/*.php, or the command signature for CLI",
     "risk": "high | medium | low",
     "what_changed": "keyword first, one or two sentences: Added button X. It does Y.",
     "qc": [{"title": "short check name", "setup": "what must exist first", "do": "what the tester clicks or types",
             "expect": "what the tester must see"}]}
  ],
  "flows": [
    {"name": "Reviewer final-rejects one line",
     "steps": ["Entry point. Added finalRejectItem() in InsuranceInvoiceReview. It checks the reason, then calls the new service.",
               "Money move. Changed update() in UpdateInsuranceInvoiceService. It moves the line's share into rejected."],
     "small": "one line of small supporting changes: blade view, lang strings, a helper",
     "files": ["app/Livewire/Landlord/InsuranceInvoiceReview.php", "app/Services/Landlord/UpdateInsuranceInvoiceService.php"]}
  ],
  "files": [
    {"path": "app/Services/OrderService.php", "layer": "services",
     "what": "one short line: what the file does now, or what changed in it",
     "methods": [{"name": "create()", "change": "added | changed", "does": "what it does now, in a few words"}],
     "why": "one sentence: why, as far as the diff and the PR text show it, or null",
     "watch_out": ["one unusual thing worth a look in this file, one short sentence each (like a status check skipped for drafts)"],
     "risk": "high | medium | low: high when a mistake here could lose money, leak data or let the wrong user act"}
  ],
  "top": [{"file": "path of the file it is in", "point": "one line: the thing most worth a look"}]
}
```

- `routes`: every screen, API endpoint, console command or scheduled run a user or tester can reach that this PR changes,
  most important first. `screen` is the label a person knows, `uri` is the real route (read routes/*.php when the
  entry points above do not show it). `risk` high when money, permissions or data are involved.
- `qc`: written in the screen names and button labels a tester sees, taken from the lang files and views in the diff.
  No method names, no class names. One story per check: a setup, one thing to do, what to expect. A QC person sends
  this section on as it is.
- `flows`: the pieces that work together for one purpose, most important first. `steps` is a short numbered story of
  how the pieces connect, each step starting with a keyword ("Entry point.", "New service.", "Money move."). Changes
  that have nothing to do with the PR's purpose go in a flow named "Not part of this feature". Put every changed file
  except migrations and tests in one flow's `files`. Tests are listed by the script in one table.
- `files`: one entry for every changed file above, with its exact path. Migrations: give `what` (one line: which table,
  which columns, why), `why` and `watch_out`; the script prints the `up()` code itself.
- `layer`: one of routes, controllers, requests, resources, livewire, views, services, models, jobs, migrations,
  config, tests, other.
- `methods`: the methods added, changed or removed that matter, one per item, with `change` "added" or "changed"; an
  empty list for a file with none (config, translations, docs). `does` starts with what the method does, one fact.
  For a test file that only follows a rename or an import move, say so in `what` ("Import follows the moved trait.").
- `watch_out`: an empty list when nothing in the file is unusual. Never pad it: each point once, in one sentence.
- `top`: at most five items, the most important watch-out points across the PR, each pointing at its file. Do not
  repeat the whole watch-out text; one short line each.
- Style: keyword first, one fact per sentence, short plain words, no emojis (see "How to write" above). Write a class
  name alone in backticks and the script links it. Do not restate the file's status or size: the script adds those.

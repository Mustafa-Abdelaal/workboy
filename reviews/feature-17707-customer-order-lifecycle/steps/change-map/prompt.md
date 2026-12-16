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

PR 17225: Consumer App [17707] |  Customer order lifecycle Actions (DEV) (pivot/dev/17707-customer-order-lifecycle into development, by Ahmed Bakr)

Under review: the branch feature/17707-customer-order-lifecycle with the latest main merged in; the change is what it adds to main. The PR is opened from pivot/dev/17707-customer-order-lifecycle, a throwaway merge branch that is not reviewed.

PR description:
Brings feature/17707-customer-order-lifecycle to development through its pivot.

- Sync customer order statuses and filter by source based on permission
- Let the pharmacy reject a pending customer order and cancel a published one
- Non-production endpoint to link a customer order request to a POS draft
- Consumer-app invoice link from checkout
- PHPStan fixes in POSDraftTest and the handover endpoint

🤖 Generated with [Claude Code](https://claude.com/claude-code)

The owner's spec and what to look at:
Here's the story: https://dev.azure.com/milesegyptdt/RX/_sprints/backlog/RX%20Team/RX/Sprint%2063?workitem=17707
It's basically about adding action triggers to update landlord order request after it's been created. First we add new status for tenant invoice like rejected and cancelled. rejected is when a pharmacy gets the order (as a draft invoice) but they can choose to approve and prepare it (confirming the invoice/publishing draft) or refuse to prepare it and cancel it (rejected).
Then before the order is paid and finalized, customer or pharmacy or landlord can cancel it so we also separate those by different enums.
So now I have the additional flow of pharmacy rejecting draft invoice. the customer cancelling the order. both ofc updating tenant invoice as well as landlord order request. order being completed normally with also updating landlord order request on top of the normal flow to make sure it's completed.
Make sure also our normal POS/invoices flow still all work correctly


A script merged these files by keeping both sides of a conflict: `app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php`, `app/Models/Tenant/Invoice.php`, `resources/views/pos/components/_actions.blade.php`. Odd duplicated lines or leftover conflict-style lines in them are merge residue: ignore them, they are not findings.

## Changed files (from git: status, lines added and removed, kinds the script sorted them into)

| File | Status | + | - | Kinds | Rule files |
|---|---|---|---|---|---|
| app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php | changed | 31 | 1 | money | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/DataTables/Tenants/Reports/OrderStatementReportDatatable.php | changed | 3 | 2 | money | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Enum/AppSources.php | changed | 1 | 0 | other | docs/rules/general.md, docs/rules/php-layers.md |
| app/Enum/InvoiceStatusEnum.php | changed | 8 | 0 | money | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Enum/PermissionEnum.php | changed | 1 | 0 | auth | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/security.md |
| app/Http/Controllers/Api/V1/Landlord/NotProductionController.php | changed | 30 | 0 | api | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/api.md |
| app/Http/Controllers/Tenants/Pos/V1/POSController.php | changed | 19 | 0 | api | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/api.md |
| app/Http/Controllers/Tenants/PosInsurance/CheckoutController.php | changed | 3 | 0 | api | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/api.md |
| app/Http/Requests/Api/V1/Landlord/NotProduction/SimulateCustomerOrderHandoverRequest.php | new | 23 | 0 | api | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/api.md, docs/rules/exemplars.md |
| app/Http/Requests/Api/V1/Pos/CreateInvoiceRequest.php | changed | 2 | 0 | money, api | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/api.md, docs/rules/transactions-locking.md |
| app/Listeners/Tenants/Invoice/SyncCustomerOrderStatus.php | new | 47 | 0 | job | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/jobs-queues.md, docs/rules/exemplars.md |
| app/Models/Tenant/Filters/Invoice/InvoicesFilter.php | changed | 8 | 0 | money, model | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/models-queries.md, docs/rules/transactions-locking.md, docs/rules/tenancy-sync.md |
| app/Models/Tenant/Invoice.php | changed | 13 | 0 | money, model | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/models-queries.md, docs/rules/transactions-locking.md, docs/rules/tenancy-sync.md |
| app/Policies/Tenants/InvoicePolicy.php | changed | 15 | 0 | money, auth | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/security.md, docs/rules/transactions-locking.md |
| app/Providers/EventServiceProvider.php | changed | 4 | 0 | other | docs/rules/general.md, docs/rules/php-layers.md |
| app/Services/Landlord/BusinessServices/Customer/Order/SimulateCustomerOrderHandoverService.php | new | 70 | 0 | service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/exemplars.md |
| app/Services/Landlord/BusinessServices/Customer/Order/SyncOrderRequestFromInvoiceService.php | new | 60 | 0 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md, docs/rules/exemplars.md |
| app/Services/Landlord/CrudServices/OrderRequestService.php | changed | 25 | 0 | service | docs/rules/general.md, docs/rules/php-layers.md |
| app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php | changed | 14 | 3 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/InvoiceByIdCollectionService.php | changed | 12 | 1 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/VisaInvoiceCollectionService.php | changed | 11 | 1 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php | changed | 10 | 0 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php | changed | 4 | 0 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/BusinessServices/POSInvoice/RejectCustomerOrderDraftService.php | new | 61 | 0 | service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/exemplars.md |
| app/Services/Tenant/CrudServices/InvoiceService.php | changed | 21 | 1 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| config/permissionList.php | changed | 1 | 0 | config | docs/rules/general.md, docs/rules/jobs-queues.md |
| database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php | new | 38 | 0 | migration | docs/rules/general.md, docs/rules/schema-migrations.md |
| lang/ar/app.php | changed | 11 | 0 | view | docs/rules/general.md, docs/rules/security.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| lang/en/app.php | changed | 11 | 0 | view | docs/rules/general.md, docs/rules/security.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| resources/views/pos/components/_actions.blade.php | changed | 23 | 2 | view | docs/rules/general.md, docs/rules/security.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| resources/views/pos/components/_filters.blade.php | changed | 16 | 0 | view | docs/rules/general.md, docs/rules/security.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| routes/landlord-api.php | changed | 1 | 0 | api | docs/rules/general.md, docs/rules/api.md |
| routes/tenant.php | changed | 3 | 0 | api | docs/rules/general.md, docs/rules/api.md |
| tests/Landlord/Http/Api/V1/SimulateCustomerOrderHandoverTest.php | new | 495 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Tenant/DataTables/InvoiceDatatableTest.php | changed | 74 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Tenant/Http/CancelCustomerOrderInvoiceTest.php | new | 138 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Tenant/Http/POSDraftTest.php | changed | 86 | 0 | test | docs/rules/general.md, docs/rules/tests.md |

## Entry points the script found (routes, screens, jobs, commands the change reaches)

- controller: app/Http/Controllers/Api/V1/Landlord/NotProductionController.php routes: {'file': 'routes/api.php', 'line': 20, 'text': 'use App\\Http\\Controllers\\Api\\V1\\NotProductionController;'}, {'file': 'routes/api.php', 'line': 66, 'text': "Route::post('update-barcode/', [NotProductionController::class, 'updateBarcode']);"}, {'file': 'routes/api.php', 'line': 67, 'text': "Route::post('generate-test-barcode/', [NotProductionController::class, 'generateTestBarcode']);"}, {'file': 'routes/api.php', 'line': 68, 'text': "Route::get('find-test-barcode', [NotProductionController::class, 'findTestBarcode']);"}, {'file': 'routes/api.php', 'line': 69, 'text': "Route::get('run-expire-command', [NotProductionController::class, 'runExpireCommand']);"}, {'file': 'routes/api.php', 'line': 70, 'text': "Route::post('update-invoice-item/', [NotProductionController::class, 'updateInvoiceItem']);"}, {'file': 'routes/api.php', 'line': 71, 'text': "Route::post('update-invoice-return/', [NotProductionController::class, 'updateInvoiceReturn']);"}, {'file': 'routes/api.php', 'line': 72, 'text': "Route::post('create-opening-stock-items/', [NotProductionController::class, 'createOpeningStockItems']);"}
- controller: app/Http/Controllers/Tenants/Pos/V1/POSController.php routes: {'file': 'routes/tenant.php', 'line': 46, 'text': 'use App\\Http\\Controllers\\Tenants\\Pos\\V1\\POSController;'}, {'file': 'routes/tenant.php', 'line': 303, 'text': "Route::get('{invoice}/print', [POSController::class, 'print'])"}, {'file': 'routes/tenant.php', 'line': 306, 'text': "Route::get('{invoice}', [POSController::class, 'show'])"}, {'file': 'routes/tenant.php', 'line': 309, 'text': "Route::post('{invoice}/publish', [POSController::class, 'publish'])"}, {'file': 'routes/tenant.php', 'line': 312, 'text': "Route::post('{invoice}/status/{status}', [POSController::class, 'status'])"}, {'file': 'routes/tenant.php', 'line': 315, 'text': "Route::post('{invoice}/cancel-insurance-pos', [POSController::class, 'cancelInsurancePosOrder'])"}, {'file': 'routes/tenant.php', 'line': 318, 'text': "Route::post('{invoice}/reject-customer-order', [POSController::class, 'rejectCustomerOrder'])"}, {'file': 'routes/tenant.php', 'line': 321, 'text': "Route::delete('media/{media}', [POSController::class, 'destroyInvoiceMedia'])"}
- controller: app/Http/Controllers/Tenants/PosInsurance/CheckoutController.php routes: {'file': 'routes/tenant.php', 'line': 50, 'text': 'use App\\Http\\Controllers\\Tenants\\PosInsurance\\CheckoutController as PosInsuranceCheckoutController;'}
- listener: app/Listeners/Tenants/Invoice/SyncCustomerOrderStatus.php
- route: routes/landlord-api.php:47 Route::post('simulate-customer-order-handover', [NotProductionController::class, 'simulateCustomerOrderHandover']);
- route: routes/tenant.php:318 Route::post('{invoice}/reject-customer-order', [POSController::class, 'rejectCustomerOrder'])
- route: routes/tenant.php:319 ->name('reject-customer-order');
- app/Models/Tenant/Filters/Invoice/InvoicesFilter.php is reached from: controller app/Http/Controllers/Tenants/Pos/V1/POSController.php, controller app/Http/Controllers/Api/V1/InvoiceReturn/InvoiceReturnController.php, controller app/Http/Controllers/Api/V1/NotProductionController.php, controller app/Http/Controllers/Api/V1/Pos/InvoicesController.php, controller app/Http/Controllers/Landlord/WalletInvoiceController.php, controller app/Http/Controllers/Tenants/PosInsurance/ScreenController.php, job app/Jobs/Tenant/SyncDocumentsToETA.php, listener app/Listeners/Tenants/Invoice/PerformInvoiceReturnIfCancelled.php, livewire app/Livewire/Forms/PosHandlerForm.php, livewire app/Livewire/InvoiceReturnHandler.php
- app/Models/Tenant/Invoice.php is reached from: command app/Console/Commands/ResetTenantDatabase.php, controller app/Http/Controllers/Api/V1/Landlord/NotProductionController.php, controller app/Http/Controllers/Api/V1/NotProductionController.php, controller app/Http/Controllers/Api/V1/Pos/InvoicesController.php, controller app/Http/Controllers/Landlord/WalletInvoiceController.php, controller app/Http/Controllers/Tenants/Pos/V1/POSController.php, controller app/Http/Controllers/Tenants/PurchaseInvoice/V2/PurchaseInvoiceController.php, controller app/Http/Controllers/Tenants/RoleController.php, controller app/Http/Controllers/Tenants/WalletInvoicesController.php, job app/Jobs/ProcessETASubmissionDocumentsJob.php
- app/Services/Landlord/BusinessServices/Customer/Order/SimulateCustomerOrderHandoverService.php is reached from: controller app/Http/Controllers/Api/V1/Landlord/NotProductionController.php
- app/Services/Landlord/BusinessServices/Customer/Order/SyncOrderRequestFromInvoiceService.php is reached from: listener app/Listeners/Tenants/Invoice/SyncCustomerOrderStatus.php
- app/Services/Landlord/CrudServices/OrderRequestService.php is reached from: controller app/Http/Controllers/Api/V1/Landlord/Customer/OrderRequestController.php, controller app/Http/Controllers/Api/V1/Landlord/Customer/OrderRequestItemController.php, controller app/Http/Controllers/Landlord/OrderRequestController.php, controller app/Http/Controllers/Api/V1/Landlord/Customer/CustomerAddressController.php, controller app/Http/Controllers/Api/V1/Landlord/Customer/CustomerInsuranceCardController.php, controller app/Http/Controllers/Api/V1/Landlord/NotProductionController.php, listener app/Listeners/Tenants/Invoice/SyncCustomerOrderStatus.php, controller app/Http/Controllers/Api/V1/Landlord/PharmacyController.php, controller app/Http/Controllers/Api/V1/Landlord/Customer/PharmacyController.php, controller app/Http/Controllers/Api/V1/PharmacyController.php
- app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php is reached from: controller app/Http/Controllers/Api/V1/CourierController.php, livewire app/Livewire/CollectInvoiceMoney.php
- app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/InvoiceByIdCollectionService.php is reached from: controller app/Http/Controllers/Api/V1/CourierController.php, controller app/Http/Controllers/Api/V1/Pos/InvoicesController.php, livewire app/Livewire/CollectInvoiceMoney.php
- app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/VisaInvoiceCollectionService.php is reached from: controller app/Http/Controllers/Api/V1/Pos/InvoicesController.php, livewire app/Livewire/CollectInvoiceMoney.php
- app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php is reached from: controller app/Http/Controllers/Api/V1/Pos/InvoicesController.php, controller app/Http/Controllers/Api/V1/Pos/PosCartController.php, controller app/Http/Controllers/Api/V1/Pos/PosCartItemController.php, livewire app/Livewire/Forms/PosHandlerForm.php, controller app/Http/Controllers/Tenants/PosInsurance/CartController.php, controller app/Http/Controllers/Tenants/PosInsurance/CartItemController.php, controller app/Http/Controllers/Tenants/PosInsurance/CheckoutController.php, controller app/Http/Controllers/Tenants/Pos/V1/POSController.php, controller app/Http/Controllers/Tenants/PosInsurance/DraftController.php
- app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php is reached from: controller app/Http/Controllers/Tenants/Pos/V1/POSController.php
- app/Services/Tenant/BusinessServices/POSInvoice/RejectCustomerOrderDraftService.php is reached from: controller app/Http/Controllers/Tenants/Pos/V1/POSController.php
- app/Services/Tenant/CrudServices/InvoiceService.php is reached from: controller app/Http/Controllers/Api/V1/InvoiceReturn/InvoiceReturnController.php, controller app/Http/Controllers/Api/V1/NotProductionController.php, controller app/Http/Controllers/Api/V1/Pos/InvoicesController.php, controller app/Http/Controllers/Landlord/WalletInvoiceController.php, controller app/Http/Controllers/Tenants/Pos/V1/POSController.php, controller app/Http/Controllers/Tenants/PosInsurance/ScreenController.php, job app/Jobs/Tenant/SyncDocumentsToETA.php, listener app/Listeners/Tenants/Invoice/PerformInvoiceReturnIfCancelled.php, livewire app/Livewire/Forms/PosHandlerForm.php, livewire app/Livewire/InvoiceReturnHandler.php

## The diff, per file

Large files are cut short: for those you see their size and the list of changed places (hunk headers) only. You may
read any file in the worktree (the current directory) if you need more, but keep it short.

### app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php (+31 -1)
```diff
diff --git a/app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php b/app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php
index 5b4c1f85f..01ce47c67 100644
--- a/app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php
+++ b/app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php
@@ -3,11 +3,13 @@
 namespace App\DataTables\Tenants\POSInvoice;
 
 use App\DataTables\BaseDataTable;
+use App\Enum\AppSources;
 use App\Enum\DiscountType;
 use App\Enum\PaymentStatusEnum;
 use App\Enum\PaymentType;
 use App\Enum\PermissionEnum;
 use App\Enum\Status;
+use App\Models\Tenant\Filters\Invoice\InvoicesFilter;
 use App\Models\Tenant\Invoice;
 use App\Services\Tenant\CrudServices\InvoiceService;
 use Illuminate\Database\Eloquent\Builder;
@@ -86,6 +88,15 @@ public function dataTable($query)
                 }
             });
         $rawColumns = ['courier_id'];
+        if (authHasPermission(PermissionEnum::INVOICE_APP_SOURCE->value)) {
+            $dt->addColumn('app_source', fn (Invoice $model) => match ((int) $model->source) {
+                AppSources::RX_CLOUD_APP->value => __('app.invoices.sources.cloud'),
+                AppSources::RX_DESKTOP_APP->value => __('app.invoices.sources.desktop'),
+                AppSources::RX_DESKTOP_OFFLINE_APP->value => __('app.invoices.sources.desktop_offline'),
+                AppSources::RX_CONSUMER_APP->value => __('app.invoices.sources.mobile'),
+                default => '-',
+            });
+        }
         if (authHasPermission(PermissionEnum::INVOICE_DETAILS->value)) {
             $dt->editColumn('barcode_data', function (Invoice $model) {
                 return view('pos.components._barcodes-data', ['invoice' => $model ?? null]);
@@ -101,6 +112,10 @@ public function dataTable($query)
             });
 
         return $dt
+            ->removeColumn('source')
+            ->removeColumn('landlord_order_request_id')
+            ->removeColumn('customer_order_request')
+            ->blacklist([...config('datatables.columns.blacklist', []), 'source', 'invoices.source'])
             ->addColumn(
                 'action',
                 fn (Invoice $model) => view(
@@ -117,7 +132,17 @@ public function dataTable($query)
      */
     public function query(InvoiceService $service)
     {
-        return $service->datatable(filters: $this->filters);
+        $filters = $this->filters;
+        $source = $filters['source'] ?? null;
+        unset($filters['source']);
+
+        /** @var Builder<Invoice> $query */
+        $query = $service->datatable(filters: $filters)->with('customerOrderRequest:id,status,tenant_id,tenant_invoice_id');
+        if ($source !== null && $source !== '') {
+            $query->filter(new InvoicesFilter(['source' => $source]));
+        }
+
+        return $query;
     }
 
     /**
@@ -164,6 +189,11 @@ protected function getColumns(): array
             Column::make('grand_total')->title(__('app.invoices.grand_total'))->orderable()->searchable(false),
         ];
 
+        if (authHasPermission(PermissionEnum::INVOICE_APP_SOURCE->value)) {
+            $columns[] = Column::computed('app_source')->title(__('app.invoices.app_source'))->orderable(false)->searchable(false);
+        }
+
+        if (authHasPermission(PermissionEnum::CHANGE_PAYMENT_TYPE->value) && ! isDesktopOfflineEnabled()) {
         if (authHasPermission(PermissionEnum::CHANGE_PAYMENT_TYPE->value)) {
             $columns[] = Column::computed('payment_type_change')->title(__('app.invoices.change_payment_type'))->orderable(false)->searchable(false);
         }
```

### app/DataTables/Tenants/Reports/OrderStatementReportDatatable.php (+3 -2)
```diff
diff --git a/app/DataTables/Tenants/Reports/OrderStatementReportDatatable.php b/app/DataTables/Tenants/Reports/OrderStatementReportDatatable.php
index 28088fd0b..86b33d4c9 100644
--- a/app/DataTables/Tenants/Reports/OrderStatementReportDatatable.php
+++ b/app/DataTables/Tenants/Reports/OrderStatementReportDatatable.php
@@ -13,6 +13,7 @@
 use Yajra\DataTables\Exceptions\Exception;
 use Yajra\DataTables\Html\Column;
 
+/** @property-read array<string, mixed>|null $filters */
 class OrderStatementReportDatatable extends InvoiceDatatable
 {
     /**
@@ -56,7 +57,7 @@ public function dataTable($query): EloquentDataTable
 
     public function query(InvoiceService $service): ?Builder
     {
-        return parent::query($service)->where(['pharmacy_id' => auth()->user()->pharmacy_id]);
+        return $service->datatable(filters: $this->filters)->where(['pharmacy_id' => auth()->user()->pharmacy_id]);
     }
 
     protected function getColumns(): array
@@ -65,7 +66,7 @@ protected function getColumns(): array
 
         // Filter out unwanted columns
         $columns = array_filter($columns, function ($column) {
-            return ! in_array($column->name, ['payment_status', 'courier_id', 'courier_change', 'action', 'payment_type_change', 'barcode_data']);
+            return ! in_array($column->name, ['payment_status', 'courier_id', 'courier_change', 'action', 'payment_type_change', 'barcode_data', 'app_source']);
         });
 
         $columns[] = Column::make('customer_code')->title(__('pages.reports.order_statement.customer_code'))->orderable(false)->searchable(false);
```

### app/Enum/AppSources.php (+1 -0)
```diff
diff --git a/app/Enum/AppSources.php b/app/Enum/AppSources.php
index 2b2f64860..0e4cbb913 100644
--- a/app/Enum/AppSources.php
+++ b/app/Enum/AppSources.php
@@ -7,6 +7,7 @@ enum AppSources: int
     case RX_CLOUD_APP = 1;
     case RX_DESKTOP_APP = 2;
     case RX_DESKTOP_OFFLINE_APP = 3;
+    case RX_CONSUMER_APP = 4;
 
     public static function values(): array
     {
```

### app/Enum/InvoiceStatusEnum.php (+8 -0)
```diff
diff --git a/app/Enum/InvoiceStatusEnum.php b/app/Enum/InvoiceStatusEnum.php
index a619896ee..6bd01f732 100644
--- a/app/Enum/InvoiceStatusEnum.php
+++ b/app/Enum/InvoiceStatusEnum.php
@@ -6,6 +6,10 @@ enum InvoiceStatusEnum: int
 {
     case DRAFT = 1;
     case PUBLISHED = 2;
+    case REJECTED = 3;
+    case CANCELLED_BY_CUSTOMER = 4;
+    case CANCELLED_BY_PHARMACY = 5;
+    case CANCELLED_BY_LANDLORD = 6;
 
     public static function values(): array
     {
@@ -17,6 +21,10 @@ public function getLabel(): string
         return match ($this) {
             self::DRAFT => __('app.invoices.status.draft'),
             self::PUBLISHED => __('app.invoices.status.published'),
+            self::REJECTED => __('app.invoices.status.rejected'),
+            self::CANCELLED_BY_CUSTOMER => __('app.invoices.status.cancelled_by_customer'),
+            self::CANCELLED_BY_PHARMACY => __('app.invoices.status.cancelled_by_pharmacy'),
+            self::CANCELLED_BY_LANDLORD => __('app.invoices.status.cancelled_by_landlord'),
         };
     }
 }
```

### app/Enum/PermissionEnum.php (+1 -0)
```diff
diff --git a/app/Enum/PermissionEnum.php b/app/Enum/PermissionEnum.php
index 3179d10e5..fce51ec4a 100644
--- a/app/Enum/PermissionEnum.php
+++ b/app/Enum/PermissionEnum.php
@@ -176,6 +176,7 @@ enum PermissionEnum: string
     case INVOICES_HISTORY_ACCUMULATION = 'invoices_history_accumulation';
     case INVOICE_DETAILS = 'invoices_details';
     case INVOICE_PUBLISH = 'invoice_publish';
+    case INVOICE_APP_SOURCE = 'invoice_app_source';
     case INVOICE_DRAFT = 'invoice_draft';
     case INVOICES_ADD = 'invoices_add';
     case INSURANCE_POS_ACCESS = 'insurance_pos_access';
```

### app/Http/Controllers/Api/V1/Landlord/NotProductionController.php (+30 -0)
```diff
diff --git a/app/Http/Controllers/Api/V1/Landlord/NotProductionController.php b/app/Http/Controllers/Api/V1/Landlord/NotProductionController.php
index a9f68cf46..0a7d76e12 100644
--- a/app/Http/Controllers/Api/V1/Landlord/NotProductionController.php
+++ b/app/Http/Controllers/Api/V1/Landlord/NotProductionController.php
@@ -4,9 +4,11 @@
 
 use App\Enum\InsuranceWalletInvoiceStatusEnum;
 use App\Http\Controllers\Api\ApiController;
+use App\Http\Requests\Api\V1\Landlord\NotProduction\SimulateCustomerOrderHandoverRequest;
 use App\Models\Landlord\InsuranceStatement;
 use App\Models\Landlord\WalletInvoice;
 use App\Models\Tenant\Invoice;
+use App\Services\Landlord\BusinessServices\Customer\Order\SimulateCustomerOrderHandoverService;
 use App\Services\Landlord\CrudServices\InsuranceStatementService;
 use App\Services\Landlord\CrudServices\TenantService;
 use App\Services\Tenant\CrudServices\WalletInvoicesService as TenantWalletInvoicesService;
@@ -15,6 +17,7 @@
 use Illuminate\Http\Request;
 use Illuminate\Support\Facades\Artisan;
 use Illuminate\Support\Facades\DB;
+use Illuminate\Validation\ValidationException;
 
 // Dev-only endpoints that must not reach the published API contract; production blocks them, so analyzing them there would also fail.
 #[ExcludeAllRoutesFromDocs]
@@ -208,4 +211,31 @@ public function payoutActivationStatus(Request $request): JsonResponse
             return badRequest('Failed to get payout status: '.$e->getMessage());
         }
     }
+
+    /**
+     * POST /simulate-customer-order-handover
+     *
+     * Stands in for checkout's handover until it ships: links a submitted customer order request to a draft saved in that pharmacy's POS, so publishing and collecting the draft move the request.
+     */
+    public function simulateCustomerOrderHandover(SimulateCustomerOrderHandoverRequest $request, SimulateCustomerOrderHandoverService $service): JsonResponse
+    {
+        try {
+            $orderRequest = $service->handle($request->validated('order_request_id'), $request->validated('invoice_id'));
+
+            return ok([
+                'order_request_id' => $orderRequest->id,
+                'tenant_id' => $orderRequest->tenant_id,
+                'tenant_invoice_id' => $orderRequest->tenant_invoice_id,
+                'status' => $orderRequest->status->value,
+            ]);
+        } catch (ValidationException $e) {
+            logger()->warning(sprintf('%s: %s on file %s line %s', __METHOD__, $e->getMessage(), $e->getFile(), $e->getLine()));
+
+            return unprocessableEntity($e->getMessage(), (string) array_key_first($e->errors()), $e->errors());
+        } catch (\Throwable $e) {
+            logger()->error(sprintf('%s: %s on file %s line %s', __METHOD__, $e->getMessage(), $e->getFile(), $e->getLine()));
+
+            return badRequest('Failed to simulate the customer order handover: '.$e->getMessage());
+        }
+    }
 }
```

### app/Http/Controllers/Tenants/Pos/V1/POSController.php (+19 -0)
```diff
diff --git a/app/Http/Controllers/Tenants/Pos/V1/POSController.php b/app/Http/Controllers/Tenants/Pos/V1/POSController.php
index f299ab368..905d2e6ed 100755
--- a/app/Http/Controllers/Tenants/Pos/V1/POSController.php
+++ b/app/Http/Controllers/Tenants/Pos/V1/POSController.php
@@ -25,6 +25,7 @@
 use App\Services\Tenant\BusinessServices\Insurance\InvoiceCommissionTotalService;
 use App\Services\Tenant\BusinessServices\InsurancePos\CancelInsurancePosOrderService;
 use App\Services\Tenant\BusinessServices\POSInvoice\PublishInvoiceService;
+use App\Services\Tenant\BusinessServices\POSInvoice\RejectCustomerOrderDraftService;
 use App\Services\Tenant\CrudServices\InvoiceService;
 use App\Services\Tenant\CrudServices\MediaService;
 use Illuminate\Contracts\Foundation\Application;
@@ -223,6 +224,24 @@ public function cancelInsurancePosOrder(Invoice $invoice): JsonResponse
         }
     }
 
+    public function rejectCustomerOrder(Invoice $invoice, RejectCustomerOrderDraftService $service): JsonResponse
+    {
+        $this->authorize('rejectCustomerOrder', $invoice);
+        try {
+            $service->handle($invoice);
+
+            return ok(data: ['status' => true, 'message' => __('app.invoices.customer_order_rejected')]);
+        } catch (ValidationException $exception) {
+            tenant_logger('warning', message: sprintf('%s: %s on file %s line %s', __METHOD__, $exception->getMessage(), $exception->getFile(), $exception->getLine()));
+
+            return badRequest($exception->getMessage(), ['type' => null]);
+        } catch (\Exception $exception) {
+            tenant_logger('error', message: sprintf('%s: %s on file %s line %s', __METHOD__, $exception->getMessage(), $exception->getFile(), $exception->getLine()));
+
+            return serverError(__('app.general.server_error'));
+        }
+    }
+
     public function changeCourier(Request $request, Invoice $invoice)
     {
         try {
```

### app/Http/Controllers/Tenants/PosInsurance/CheckoutController.php (+3 -0)
```diff
diff --git a/app/Http/Controllers/Tenants/PosInsurance/CheckoutController.php b/app/Http/Controllers/Tenants/PosInsurance/CheckoutController.php
index f7c81ea78..68f734015 100644
--- a/app/Http/Controllers/Tenants/PosInsurance/CheckoutController.php
+++ b/app/Http/Controllers/Tenants/PosInsurance/CheckoutController.php
@@ -16,6 +16,7 @@
 use App\Http\Resources\Tenant\Api\V1\InvoiceResource;
 use App\Services\Tenant\BusinessServices\POSInvoice\CheckoutInsuranceCartService;
 use App\Services\Tenant\CrudServices\CartService;
+use Illuminate\Auth\Access\AuthorizationException;
 use Illuminate\Http\JsonResponse;
 use Illuminate\Support\Facades\DB;
 use Illuminate\Validation\ValidationException;
@@ -102,6 +103,8 @@ public function __invoke(CheckoutCartRequest $request, string $session_id): Json
 
                 return ok((new InvoiceResource($invoice))->resolve());
             });
+        } catch (AuthorizationException $e) {
+            throw $e;
         } catch (NotFoundException $e) {
             return notFound($e->getMessage());
         } catch (ValidationException $e) {
```

### app/Http/Requests/Api/V1/Landlord/NotProduction/SimulateCustomerOrderHandoverRequest.php (+23 -0)
```diff
diff --git a/app/Http/Requests/Api/V1/Landlord/NotProduction/SimulateCustomerOrderHandoverRequest.php b/app/Http/Requests/Api/V1/Landlord/NotProduction/SimulateCustomerOrderHandoverRequest.php
new file mode 100644
index 000000000..1f815055d
--- /dev/null
+++ b/app/Http/Requests/Api/V1/Landlord/NotProduction/SimulateCustomerOrderHandoverRequest.php
@@ -0,0 +1,23 @@
+<?php
+
+declare(strict_types=1);
+
+namespace App\Http\Requests\Api\V1\Landlord\NotProduction;
+
+use Illuminate\Foundation\Http\FormRequest;
+
+class SimulateCustomerOrderHandoverRequest extends FormRequest
+{
+    public function authorize(): bool
+    {
+        return true;
+    }
+
+    public function rules(): array
+    {
+        return [
+            'order_request_id' => ['required', 'ulid'],
+            'invoice_id' => ['required', 'ulid'],
+        ];
+    }
+}
```

### app/Http/Requests/Api/V1/Pos/CreateInvoiceRequest.php (+2 -0)
```diff
diff --git a/app/Http/Requests/Api/V1/Pos/CreateInvoiceRequest.php b/app/Http/Requests/Api/V1/Pos/CreateInvoiceRequest.php
index 3057d627a..db2df3fd8 100644
--- a/app/Http/Requests/Api/V1/Pos/CreateInvoiceRequest.php
+++ b/app/Http/Requests/Api/V1/Pos/CreateInvoiceRequest.php
@@ -2,6 +2,7 @@
 
 namespace App\Http\Requests\Api\V1\Pos;
 
+use App\Enum\AppSources;
 use App\Enum\DiscountType;
 use App\Enum\PaymentType;
 use App\Http\Requests\ApiFormRequest;
@@ -26,6 +27,7 @@ public function authorize(): bool
     public function rules(): array
     {
         return [
+            'source' => ['nullable', Rule::notIn([AppSources::RX_CONSUMER_APP->value])],
             'cart_id' => 'required|string',
             'current_cash_register_id' => 'required|string',
             'session_id' => 'required|string',
```

### app/Listeners/Tenants/Invoice/SyncCustomerOrderStatus.php (+47 -0)
```diff
diff --git a/app/Listeners/Tenants/Invoice/SyncCustomerOrderStatus.php b/app/Listeners/Tenants/Invoice/SyncCustomerOrderStatus.php
new file mode 100644
index 000000000..a9a046177
--- /dev/null
+++ b/app/Listeners/Tenants/Invoice/SyncCustomerOrderStatus.php
@@ -0,0 +1,47 @@
+<?php
+
+declare(strict_types=1);
+
+namespace App\Listeners\Tenants\Invoice;
+
+use App\DataTransferObjects\SyncMirrorDTO;
+use App\Enum\AppSources;
+use App\Events\Tenants\Invoice\InvoiceAmountReceived;
+use App\Events\Tenants\Invoice\InvoicePublished;
+use App\Events\Tenants\Invoice\InvoiceStatusChanged;
+use App\Jobs\SyncToLandlordJob;
+use App\Models\Landlord\Tenant;
+use App\Models\Tenant\Invoice;
+use App\Services\Landlord\BusinessServices\Customer\Order\SyncOrderRequestFromInvoiceService;
+use Illuminate\Support\Facades\Bus;
+use LogicException;
+
+class SyncCustomerOrderStatus
+{
+    public function handle(InvoicePublished|InvoiceAmountReceived|InvoiceStatusChanged $event): void
+    {
+        /** @var Invoice $invoice */
+        $invoice = $event instanceof InvoiceStatusChanged ? $event->model : $event->invoice;
+        if ((int) $invoice->source !== AppSources::RX_CONSUMER_APP->value || ! $invoice->landlord_order_request_id) {
+            return;
+        }
+
+        $tenant = currentTenant() ?? throw new LogicException('Customer order synchronization requires a tenant.');
+        $dto = new SyncMirrorDTO(tenant_id: (string) $tenant->getKey(), source_id: (string) $invoice->getKey(), changed_fields: ['status', 'payment_status']);
+        $job = (new SyncToLandlordJob($dto, SyncOrderRequestFromInvoiceService::class))->onQueue('sync');
+        $invoice->getConnection()->afterCommit(static function () use ($tenant, $job): void {
+            $previousTenant = Tenant::current();
+            $switchTenant = $previousTenant?->getKey() !== $tenant->getKey();
+            try {
+                if ($switchTenant) {
+                    $tenant->makeCurrent();
+                }
+                Bus::dispatch($job);
+            } finally {
+                if ($switchTenant) {
+                    $previousTenant ? $previousTenant->makeCurrent() : Tenant::forgetCurrent();
+                }
+            }
+        });
+    }
+}
```

### app/Models/Tenant/Filters/Invoice/InvoicesFilter.php (+8 -0)
```diff
diff --git a/app/Models/Tenant/Filters/Invoice/InvoicesFilter.php b/app/Models/Tenant/Filters/Invoice/InvoicesFilter.php
index e85f1b980..9fd790734 100644
--- a/app/Models/Tenant/Filters/Invoice/InvoicesFilter.php
+++ b/app/Models/Tenant/Filters/Invoice/InvoicesFilter.php
@@ -3,6 +3,7 @@
 namespace App\Models\Tenant\Filters\Invoice;
 
 use App\Abstracts\QueryFilter;
+use App\Enum\PermissionEnum;
 use Carbon\Carbon;
 use Illuminate\Database\Eloquent\Builder;
 use Illuminate\Support\Arr;
@@ -59,6 +60,13 @@ public function payment_status($term): ?Builder
         return $this->builder->where('payment_status', $term);
     }
 
+    public function source($term): ?Builder
+    {
+        abort_unless(authHasPermission(PermissionEnum::INVOICE_APP_SOURCE->value), 403);
+
+        return $this->builder->where('source', $term);
+    }
+
     public function payment_type($term): ?Builder
     {
         return $this->builder->whereIn('payment_type', Arr::wrap($term));
```

### app/Models/Tenant/Invoice.php (+13 -0)
```diff
diff --git a/app/Models/Tenant/Invoice.php b/app/Models/Tenant/Invoice.php
index d14c68ae1..a3ce63365 100644
--- a/app/Models/Tenant/Invoice.php
+++ b/app/Models/Tenant/Invoice.php
@@ -8,6 +8,7 @@
 use App\Enum\InvoiceType;
 use App\Enum\PaymentType;
 use App\Enum\PermissionEnum;
+use App\Models\Landlord\OrderRequest;
 use App\Models\Tenant\Traits\PharmacyScoped;
 use Illuminate\Database\Eloquent\Casts\Attribute;
 use Illuminate\Database\Eloquent\Factories\HasFactory;
@@ -22,6 +23,7 @@
 
 /**
  * @property int $payment_status
+ * @property string|null $landlord_order_request_id
  * @property int|null $payment_type
  * @property float $delivery_fees
  * @property string|null $eta_status
@@ -69,6 +71,7 @@ class Invoice extends BaseTenantUlidModel implements Auditable, HasMedia
         'claim_form',
         'status',
         'session_id',
+        'landlord_order_request_id',
         'collected_at',
         'beneficiary_co_payment',
         'is_chronic', // ✅ added boolean field (acute/chronic)
@@ -96,6 +99,11 @@ public function customer(): BelongsTo
         return $this->belongsTo(Customer::class);
     }
 
+    public function customerOrderRequest(): BelongsTo
+    {
+        return $this->belongsTo(OrderRequest::class, 'landlord_order_request_id');
+    }
+
     /**
      * @return BelongsTo<Customer, $this>
      */
@@ -281,6 +289,11 @@ public function isDraft(): bool
         return $this->status == InvoiceStatusEnum::DRAFT->value;
     }
 
+    public function isPublished(): bool
+    {
+        return (int) $this->status === InvoiceStatusEnum::PUBLISHED->value;
+    }
+
     public function isInsurance(): bool
     {
         return (bool) $this->is_insurance;
```

### app/Policies/Tenants/InvoicePolicy.php (+15 -0)
```diff
diff --git a/app/Policies/Tenants/InvoicePolicy.php b/app/Policies/Tenants/InvoicePolicy.php
index 0ff793b4e..e8e039592 100644
--- a/app/Policies/Tenants/InvoicePolicy.php
+++ b/app/Policies/Tenants/InvoicePolicy.php
@@ -35,4 +35,19 @@ public function publish(User $user): bool
     {
         return $user->hasPermissionTo(PermissionEnum::INVOICE_PUBLISH->value);
     }
+
+    public function rejectCustomerOrder(User $user): bool
+    {
+        return $user->hasPermissionTo(PermissionEnum::INVOICES_CANCEL->value);
+    }
+
+    public function collect(User $user): bool
+    {
+        return $user->hasPermissionTo(PermissionEnum::INVOICE_COLLECTION->value);
+    }
+
+    public function collectForCourier(User $user): bool
+    {
+        return $user->hasPermissionTo(PermissionEnum::COLLECT_ALL_INVOICES_FOR_COURIER->value);
+    }
 }
```

### app/Providers/EventServiceProvider.php (+4 -0)
```diff
diff --git a/app/Providers/EventServiceProvider.php b/app/Providers/EventServiceProvider.php
index 3ca2b7168..7dc7584a6 100644
--- a/app/Providers/EventServiceProvider.php
+++ b/app/Providers/EventServiceProvider.php
@@ -77,6 +77,7 @@
 use App\Listeners\Tenants\Invoice\PerformInvoiceReturnIfCancelled;
 use App\Listeners\Tenants\Invoice\RemoveScannedBarcodeFromInventoryAudit;
 use App\Listeners\Tenants\Invoice\SyncActualQtyWithPurchaseInvoice;
+use App\Listeners\Tenants\Invoice\SyncCustomerOrderStatus;
 use App\Listeners\Tenants\Invoice\UpdateCashierBalanceListener;
 use App\Listeners\Tenants\Invoice\UpdateInvoiceETAStatus;
 use App\Listeners\Tenants\Invoice\UpdatePaymentProviderBalance;
@@ -209,6 +210,7 @@ class EventServiceProvider extends ServiceProvider
             UpdateBatchesTable::class,
         ],
         InvoicePublished::class => [
+            SyncCustomerOrderStatus::class,
             HandleBatchQuantity::class,
             HandleBarcodeQuantity::class,
             HandlePharmacyItemStockQuantity::class,
@@ -236,6 +238,7 @@ class EventServiceProvider extends ServiceProvider
         ],
 
         InvoiceAmountReceived::class => [
+            SyncCustomerOrderStatus::class,
             UpdateCashierBalanceListener::class,
             UpdateCashRegisterBalance::class,
             UpdatePaymentProviderBalance::class,
@@ -246,6 +249,7 @@ class EventServiceProvider extends ServiceProvider
             PerformInvoiceReturnIfCancelled::class,
             UpdateInvoiceETAStatus::class,
             UpdateTrip::class,
+            SyncCustomerOrderStatus::class,
         ],
 
         BarcodeStatusChanged::class => [
```

### app/Services/Landlord/BusinessServices/Customer/Order/SimulateCustomerOrderHandoverService.php (+70 -0)
```diff
diff --git a/app/Services/Landlord/BusinessServices/Customer/Order/SimulateCustomerOrderHandoverService.php b/app/Services/Landlord/BusinessServices/Customer/Order/SimulateCustomerOrderHandoverService.php
new file mode 100644
index 000000000..2b40a48fa
--- /dev/null
+++ b/app/Services/Landlord/BusinessServices/Customer/Order/SimulateCustomerOrderHandoverService.php
@@ -0,0 +1,70 @@
+<?php
+
+declare(strict_types=1);
+
+namespace App\Services\Landlord\BusinessServices\Customer\Order;
+
+use App\Enum\AppSources;
+use App\Enum\OrderRequestStatus;
+use App\Models\Landlord\OrderRequest;
+use App\Models\Landlord\Pharmacy;
+use App\Models\Landlord\Tenant;
+use App\Models\Tenant\Invoice;
+use App\Services\Landlord\CrudServices\OrderRequestService;
+use App\Services\Landlord\CrudServices\PharmacyService;
+use App\Services\Landlord\CrudServices\TenantService;
+use App\Services\Tenant\CrudServices\InvoiceService;
+use Illuminate\Validation\ValidationException;
+
+/**
+ * Non-production stand-in for checkout's handover: links a submitted customer order request to a draft the pharmacy saved in the POS, leaving the same link the real handover leaves.
+ * Running it again with the same pair changes nothing.
+ */
+class SimulateCustomerOrderHandoverService
+{
+    public function __construct(
+        private readonly OrderRequestService $orderRequestService,
+        private readonly PharmacyService $pharmacyService,
+        private readonly TenantService $tenantService,
+        private readonly InvoiceService $invoiceService,
+    ) {}
+
+    /**
+     * @throws ValidationException when the request is not awaiting the pharmacy, or the invoice is not an open draft of the chosen pharmacy
+     */
+    public function handle(string $orderRequestId, string $invoiceId): OrderRequest
+    {
+        /** @var OrderRequest $orderRequest */
+        $orderRequest = $this->orderRequestService->getQuery()->whereKey($orderRequestId)->firstOrFail();
+        $tenant = $orderRequest->tenant_id === null ? null : $this->tenantService->getById((string) $orderRequest->tenant_id);
+        /** @var Pharmacy|null $pharmacy */
+        $pharmacy = $orderRequest->pharmacy_id === null ? null : $this->pharmacyService->firstById($orderRequest->pharmacy_id, columns: ['id', 'tenant_pharmacy_id']);
+        $invoice = $tenant?->execute(fn (): ?Invoice => $this->invoiceService->getQuery()->whereKey($invoiceId)->first(['id', 'pharmacy_id', 'status', 'landlord_order_request_id']));
+
+        $this->validateBeforeLink($orderRequest, $tenant, $pharmacy, $invoice);
+
+        $tenant->execute(fn (): bool => $invoice->update(['source' => AppSources::RX_CONSUMER_APP->value, 'landlord_order_request_id' => $orderRequest->id]));
+        $orderRequest->update(['tenant_invoice_id' => $invoice->id]);
+
+        return $orderRequest;
+    }
+
+    private function validateBeforeLink(OrderRequest $orderRequest, ?Tenant $tenant, ?Pharmacy $pharmacy, ?Invoice $invoice): void
+    {
+        if ($orderRequest->status !== OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE || ! $tenant instanceof Tenant || ! $pharmacy instanceof Pharmacy) {
+            throw ValidationException::withMessages(['order_request_id' => ['Submit the order request to a pharmacy first; it must be awaiting pharmacy acceptance.']]);
+        }
+
+        if ($orderRequest->tenant_invoice_id !== null && $orderRequest->tenant_invoice_id !== $invoice?->id) {
+            throw ValidationException::withMessages(['order_request_id' => ['This order request is already linked to another invoice.']]);
+        }
+
+        if (! $invoice instanceof Invoice || ! $invoice->isDraft() || $invoice->pharmacy_id !== $pharmacy->tenant_pharmacy_id) {
+            throw ValidationException::withMessages(['invoice_id' => ['Pick a draft saved in the POS of the pharmacy the order request was submitted to.']]);
+        }
+
+        if ($invoice->landlord_order_request_id !== null && $invoice->landlord_order_request_id !== $orderRequest->id) {
+            throw ValidationException::withMessages(['invoice_id' => ['This draft is already linked to another order request.']]);
+        }
+    }
+}
```

### app/Services/Landlord/BusinessServices/Customer/Order/SyncOrderRequestFromInvoiceService.php (+60 -0)
```diff
diff --git a/app/Services/Landlord/BusinessServices/Customer/Order/SyncOrderRequestFromInvoiceService.php b/app/Services/Landlord/BusinessServices/Customer/Order/SyncOrderRequestFromInvoiceService.php
new file mode 100644
index 000000000..8c0ae7fa9
--- /dev/null
+++ b/app/Services/Landlord/BusinessServices/Customer/Order/SyncOrderRequestFromInvoiceService.php
@@ -0,0 +1,60 @@
+<?php
+
+declare(strict_types=1);
+
+namespace App\Services\Landlord\BusinessServices\Customer\Order;
+
+use App\DataTransferObjects\SyncMirrorDTO;
+use App\Enum\AppSources;
+use App\Enum\InvoiceStatusEnum;
+use App\Enum\OrderRequestStatus;
+use App\Enum\PaymentStatusEnum;
+use App\Interfaces\SyncMirrorService;
+use App\Models\Landlord\OrderRequest;
+use App\Models\Tenant\Invoice;
+use App\Services\Landlord\CrudServices\OrderRequestService;
+use App\Services\Tenant\CrudServices\InvoiceService;
+use LogicException;
+
+class SyncOrderRequestFromInvoiceService implements SyncMirrorService
+{
+    public function __construct(
+        private readonly InvoiceService $invoices,
+        private readonly OrderRequestService $requests,
+    ) {}
+
+    public function handle(SyncMirrorDTO $dto): void
+    {
+        /** @var Invoice $invoice */
+        $invoice = $this->invoices->getQuery()->whereKey($dto->source_id)->firstOrFail();
+        if ((int) $invoice->source !== AppSources::RX_CONSUMER_APP->value || ! $invoice->landlord_order_request_id) {
+            return;
+        }
+
+        /** @var OrderRequest $request */
+        $request = $this->requests->getQuery()->whereKey($invoice->landlord_order_request_id)->where('tenant_id', $dto->tenant_id)->firstOrFail();
+        if ($request->tenant_invoice_id !== $invoice->id) {
+            throw new LogicException('Customer order invoice association is not ready.');
+        }
+
+        // An invoice the pharmacy cancelled after publishing cancels the order, unless the order already finished or was cancelled.
+        if ((int) $invoice->status === InvoiceStatusEnum::CANCELLED_BY_PHARMACY->value) {
+            $this->requests->getQuery()->whereKey($request->id)->where('tenant_id', $dto->tenant_id)->where('tenant_invoice_id', $invoice->id)
+                ->whereIn('status', [OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value, ...OrderRequestStatus::fulfillmentValues()])->update(['status' => OrderRequestStatus::CANCELLED_BY_PHARMACY->value]);
+
+            return;
+        }
+
+        if ((int) $invoice->status !== InvoiceStatusEnum::PUBLISHED->value || (int) $invoice->payment_status === PaymentStatusEnum::CANCELLED->value) {
+            return;
+        }
+
+        $paid = (int) $invoice->payment_status === PaymentStatusEnum::PAYED->value;
+        $allowed = $paid
+            ? [OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value, OrderRequestStatus::PREPARING->value, OrderRequestStatus::READY_FOR_PICKUP->value, OrderRequestStatus::OUT_FOR_DELIVERY->value]
+            : [OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value];
+
+        $this->requests->getQuery()->whereKey($request->id)->where('tenant_id', $dto->tenant_id)->where('tenant_invoice_id', $invoice->id)
+            ->whereIn('status', $allowed)->update(['status' => $paid ? OrderRequestStatus::COMPLETED->value : OrderRequestStatus::PREPARING->value]);
+    }
+}
```

### app/Services/Landlord/CrudServices/OrderRequestService.php (+25 -0)
```diff
diff --git a/app/Services/Landlord/CrudServices/OrderRequestService.php b/app/Services/Landlord/CrudServices/OrderRequestService.php
index 9638e2638..0c1dee3fe 100644
--- a/app/Services/Landlord/CrudServices/OrderRequestService.php
+++ b/app/Services/Landlord/CrudServices/OrderRequestService.php
@@ -6,6 +6,7 @@
 
 use App\DataTransferObjects\Landlord\OrderRequests\CreateOrderRequestDTO;
 use App\DataTransferObjects\Landlord\OrderRequests\UpdateOrderRequestDTO;
+use App\Enum\AppSources;
 use App\Enum\OrderRequestStatus;
 use App\Models\Landlord\Filters\OrderRequestFilter;
 use App\Models\Landlord\OrderRequest;
@@ -87,6 +88,30 @@ public function rejectAwaitingAcceptanceForPharmacy(string $pharmacyId): int
         return $this->getQuery(['pharmacy_id' => $pharmacyId, 'status' => OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value])->update(['status' => OrderRequestStatus::REJECTED_BY_PHARMACY]);
     }
 
+    /**
+     * Mark one request rejected by the pharmacy, only while it still awaits acceptance and points at this invoice (or at none yet); returns how many rows changed.
+     */
+    public function rejectAwaitingAcceptanceForInvoice(string $orderRequestId, string $tenantId, string $invoiceId): int
+    {
+        return $this->getQuery()->whereKey($orderRequestId)->where('tenant_id', $tenantId)->where('status', OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value)
+            ->where(fn (Builder $query): Builder => $query->whereNull('tenant_invoice_id')->orWhere('tenant_invoice_id', $invoiceId))->update(['status' => OrderRequestStatus::REJECTED_BY_PHARMACY]);
+    }
+
+    public function assertInvoiceNotCancelled(int $source, ?string $orderRequestId, string $invoiceId): void
+    {
+        if ($source !== AppSources::RX_CONSUMER_APP->value || $orderRequestId === null) {
+            return;
+        }
+
+        $cancelled = $this->getQuery()->whereKey($orderRequestId)->where('tenant_id', currentTenant()?->getKey())
+            ->where(fn (Builder $query) => $query->whereNull('tenant_invoice_id')->orWhere('tenant_invoice_id', $invoiceId))
+            ->whereIn('status', [OrderRequestStatus::CANCELLED_BY_CUSTOMER->value, OrderRequestStatus::CANCELLED_BY_PHARMACY->value, OrderRequestStatus::REJECTED_BY_PHARMACY->value])->exists();
+
+        if ($cancelled) {
+            throw ValidationException::withMessages(['invoice' => __('app.invoices.customer_order_unavailable')]);
+        }
+    }
+
     /**
      * Update an order request, leaving out any attribute the DTO doesn't carry.
      */
```

### app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php (+14 -3)
```diff
diff --git a/app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php b/app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php
index 77b4c07f8..4c4c6b26a 100644
--- a/app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php
+++ b/app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php
@@ -3,6 +3,7 @@
 namespace App\Services\Tenant\BusinessServices\POSInvoice\CollectInvoice;
 
 use App\DataTransferObjects\Tenants\Invoices\CollectAllPendingInvoicesForCourierDTO;
+use App\Enum\AppSources;
 use App\Enum\InvoiceStatusEnum;
 use App\Enum\PaymentStatusEnum;
 use App\Enum\PaymentType;
@@ -12,17 +13,20 @@
 use App\Jobs\Tenant\CreateBulkAuditLog;
 use App\Models\Tenant\Invoice;
 use App\Models\Tenant\Role;
+use App\Services\Landlord\CrudServices\OrderRequestService;
 use App\Services\Tenant\BaseTenantService;
 use App\Services\Tenant\CrudServices\InvoiceService;
 use App\Services\Tenant\CrudServices\UserService;
 use Illuminate\Database\Eloquent\Collection;
 use Illuminate\Support\Facades\DB;
+use Illuminate\Support\Facades\Gate;
 
 class CourierPendingInvoiceCollection extends BaseTenantService
 {
     public function __construct(
         private readonly InvoiceService $invoiceService,
-        private readonly UserService $userService
+        private readonly UserService $userService,
+        private readonly OrderRequestService $orderRequestService,
     ) {}
 
     /**
@@ -43,13 +47,20 @@ public function handle(CollectAllPendingInvoicesForCourierDTO $collectAllPending
             $pendingCourierInvoicesQuery = $this->invoiceService->getQuery($filters)
                 ->with(['insuranceCompany', 'insurancePaymentContribution', 'items', 'items.item', 'items.barcode']);
             /** @var Collection<int, Invoice> $pendingCourierInvoices */
-            $pendingCourierInvoices = $pendingCourierInvoicesQuery->get();
+            $pendingCourierInvoices = $pendingCourierInvoicesQuery->lockForUpdate()->get();
             if ($pendingCourierInvoices->isEmpty()) {
                 throw new NotFoundException(message: __('app.invoices.no_invoices_pending_and_not_visa_exists'));
             }
 
+            foreach ($pendingCourierInvoices as $invoice) {
+                if ((int) $invoice->source === AppSources::RX_CONSUMER_APP->value) {
+                    Gate::authorize('collectForCourier', Invoice::class);
+                }
+                $this->orderRequestService->assertInvoiceNotCancelled((int) $invoice->source, $invoice->landlord_order_request_id, (string) $invoice->id);
+            }
+
             $collectedAt = now();
-            $pendingCourierInvoicesQuery->update(['payment_status' => PaymentStatusEnum::PAYED->value, 'collected_at' => $collectedAt]);
+            $pendingCourierInvoicesQuery->whereIn('id', $pendingCourierInvoices->pluck('id'))->update(['payment_status' => PaymentStatusEnum::PAYED->value, 'collected_at' => $collectedAt]);
 
             // Create audits for the change
             CreateBulkAuditLog::dispatch(
```

### app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/InvoiceByIdCollectionService.php (+12 -1)
```diff
diff --git a/app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/InvoiceByIdCollectionService.php b/app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/InvoiceByIdCollectionService.php
index 562679ab8..33e1d0531 100644
--- a/app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/InvoiceByIdCollectionService.php
+++ b/app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/InvoiceByIdCollectionService.php
@@ -3,6 +3,7 @@
 namespace App\Services\Tenant\BusinessServices\POSInvoice\CollectInvoice;
 
 use App\DataTransferObjects\Tenants\Invoices\CollectInvoicesDTO;
+use App\Enum\AppSources;
 use App\Enum\PaymentStatusEnum;
 use App\Enum\PaymentType;
 use App\Events\Tenants\Invoice\InvoiceAmountReceived;
@@ -11,12 +12,14 @@
 use App\Models\Landlord\Product;
 use App\Models\Tenant\Invoice;
 use App\Models\Tenant\Role;
+use App\Services\Landlord\CrudServices\OrderRequestService;
 use App\Services\Tenant\BaseTenantService;
 use App\Services\Tenant\CrudServices\InvoiceService;
 use App\Services\Tenant\CrudServices\UserService;
 use Illuminate\Database\Eloquent\Relations\MorphTo;
 use Illuminate\Support\Collection;
 use Illuminate\Support\Facades\DB;
+use Illuminate\Support\Facades\Gate;
 use Illuminate\Validation\ValidationException;
 use Throwable;
 
@@ -24,7 +27,8 @@ class InvoiceByIdCollectionService extends BaseTenantService
 {
     public function __construct(
         private readonly InvoiceService $invoiceService,
-        private readonly UserService $userService
+        private readonly UserService $userService,
+        private readonly OrderRequestService $orderRequestService,
     ) {}
 
     /**
@@ -51,6 +55,13 @@ public function handle(CollectInvoicesDTO $collectInvoicesDTO): void
                 $invoices = $this->invoiceService->findByIds($invoices, withRelations: $withRelations, should_lock_for_update: true);
             }
 
+            foreach ($invoices as $invoice) {
+                if ((int) $invoice->source === AppSources::RX_CONSUMER_APP->value) {
+                    Gate::authorize('collect', Invoice::class);
+                }
+                $this->orderRequestService->assertInvoiceNotCancelled((int) $invoice->source, $invoice->landlord_order_request_id, (string) $invoice->id);
+            }
+
             // Already-collected invoices are treated as success (idempotent) and skipped,
             // so a retry / double-submission doesn't throw and roll back the whole batch.
             $pendingInvoices = $invoices->reject(
```

### app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/VisaInvoiceCollectionService.php (+11 -1)
```diff
diff --git a/app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/VisaInvoiceCollectionService.php b/app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/VisaInvoiceCollectionService.php
index 4208d8154..03822a1d0 100644
--- a/app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/VisaInvoiceCollectionService.php
+++ b/app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/VisaInvoiceCollectionService.php
@@ -3,22 +3,26 @@
 namespace App\Services\Tenant\BusinessServices\POSInvoice\CollectInvoice;
 
 use App\DataTransferObjects\Tenants\Invoices\CollectVisaInvoiceDTO;
+use App\Enum\AppSources;
 use App\Enum\PaymentStatusEnum;
 use App\Events\Tenants\Invoice\InvoiceAmountReceived;
 use App\Models\Tenant\Invoice;
+use App\Services\Landlord\CrudServices\OrderRequestService;
 use App\Services\Tenant\BaseTenantService;
 use App\Services\Tenant\CrudServices\InvoiceService;
 use App\Services\Tenant\CrudServices\PaymentProviderService;
 use Carbon\Carbon;
 use Illuminate\Database\Eloquent\Collection;
 use Illuminate\Support\Facades\DB;
+use Illuminate\Support\Facades\Gate;
 use Illuminate\Validation\ValidationException;
 
 class VisaInvoiceCollectionService extends BaseTenantService
 {
     public function __construct(
         private readonly PaymentProviderService $paymentProviderService,
-        private readonly InvoiceService $invoiceService
+        private readonly InvoiceService $invoiceService,
+        private readonly OrderRequestService $orderRequestService,
     ) {}
 
     /**
@@ -37,6 +41,12 @@ public function handle(CollectVisaInvoiceDTO $collectVisaInvoiceDTO): Collection
                 $collectVisaInvoiceDTO->invoice_id,
                 should_lock_for_update: true
             );
+            /** @var Invoice $customerInvoice */
+            $customerInvoice = $invoice;
+            if ((int) $customerInvoice->source === AppSources::RX_CONSUMER_APP->value) {
+                Gate::authorize('collect', Invoice::class);
+            }
+            $this->orderRequestService->assertInvoiceNotCancelled((int) $customerInvoice->source, $customerInvoice->landlord_order_request_id, (string) $customerInvoice->id);
             // Already collected — treat as success (idempotent) instead of throwing,
             // so retries / double-submissions don't surface an error.
             if ($invoice->payment_status == PaymentStatusEnum::PAYED->value) {
```

### app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php (+10 -0)
```diff
diff --git a/app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php b/app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php
index 52f0eacfc..0818a9b9d 100755
--- a/app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php
+++ b/app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php
@@ -3,6 +3,7 @@
 namespace App\Services\Tenant\BusinessServices\POSInvoice;
 
 use App\DataTransferObjects\Tenants\POSInvoice\CreatePOSInvoiceDTO;
+use App\Enum\AppSources;
 use App\Enum\InvoiceStatusEnum;
 use App\Enum\InvoiceType;
 use App\Enum\PaymentStatusEnum;
@@ -30,6 +31,7 @@
 use App\Models\Tenant\Role;
 use App\Models\Tenant\Settings\SalesInvoiceSetting;
 use App\Services\Integration\EgyptianTaxAuthority\Enums\InvoiceETAStatus;
+use App\Services\Landlord\CrudServices\OrderRequestService;
 use App\Services\Tenant\BaseTenantService;
 use App\Services\Tenant\BusinessServices\Insurance\ContractedCategoryOverrideResolver;
 use App\Services\Tenant\BusinessServices\Insurance\InsuranceCommissionCalculator;
@@ -51,6 +53,7 @@
 use Illuminate\Support\Collection as SupportCollection;
 use Illuminate\Support\Facades\Cache;
 use Illuminate\Support\Facades\DB;
+use Illuminate\Support\Facades\Gate;
 use Illuminate\Support\Facades\Validator;
 use Illuminate\Validation\Rule;
 use Illuminate\Validation\ValidationException;
@@ -81,6 +84,7 @@ public function __construct(
         public readonly InsuranceSubtotalCappingService $insuranceSubtotalCappingService,
         public readonly BarCodeService $barCodeService,
         public readonly ContractedCategoryOverrideResolver $contractedCategoryOverrideResolver,
+        public readonly OrderRequestService $orderRequestService,
     ) {}
 
     /**
@@ -147,6 +151,12 @@ private function createLockedInvoice(CreatePOSInvoiceDTO $createPOSInvoiceDTO, b
             }
 
             $existingInvoice = $this->invoiceService->getDraftInvoiceBySessionId(session_id: $createPOSInvoiceDTO->session_id, lock: true);
+            if ($existingInvoice && $createPOSInvoiceDTO->status == InvoiceStatusEnum::PUBLISHED->value) {
+                if ((int) $existingInvoice->source === AppSources::RX_CONSUMER_APP->value) {
+                    Gate::authorize('publish', $existingInvoice);
+                }
+                $this->orderRequestService->assertInvoiceNotCancelled((int) $existingInvoice->source, $existingInvoice->landlord_order_request_id, (string) $existingInvoice->id);
+            }
             $existingInvoice?->items()->delete();
 
             $orderSource = $this->getOrderSource($createPOSInvoiceDTO);
```

### app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php (+4 -0)
```diff
diff --git a/app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php b/app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php
index 4a277cc9f..7fd1649e8 100755
--- a/app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php
+++ b/app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php
@@ -24,6 +24,7 @@
 use App\Models\Tenant\Barcode;
 use App\Models\Tenant\Invoice;
 use App\Models\Tenant\Role;
+use App\Services\Landlord\CrudServices\OrderRequestService;
 use App\Services\Tenant\BaseTenantService;
 use App\Services\Tenant\CrudServices\BarCodeService;
 use App\Services\Tenant\CrudServices\ContractedCategoryService;
@@ -47,6 +48,7 @@ public function __construct(
         protected readonly BarCodeService $barCodeService,
         protected readonly CreateInvoiceService $createInvoiceService,
         protected readonly CheckoutInsuranceCartService $checkoutInsuranceCartService,
+        protected readonly OrderRequestService $orderRequestService,
     ) {}
 
     /**
@@ -78,6 +80,8 @@ public function handle(Invoice $invoice, bool $should_create_trip = false): void
             return;
         }
 
+        $this->orderRequestService->assertInvoiceNotCancelled((int) $invoice->source, $invoice->landlord_order_request_id, (string) $invoice->id);
+
         $this->refreshDraftFromCart($invoice);
 
         $invoice->loadMissing([
```

### app/Services/Tenant/BusinessServices/POSInvoice/RejectCustomerOrderDraftService.php (+61 -0)
```diff
diff --git a/app/Services/Tenant/BusinessServices/POSInvoice/RejectCustomerOrderDraftService.php b/app/Services/Tenant/BusinessServices/POSInvoice/RejectCustomerOrderDraftService.php
new file mode 100644
index 000000000..ac4112972
--- /dev/null
+++ b/app/Services/Tenant/BusinessServices/POSInvoice/RejectCustomerOrderDraftService.php
@@ -0,0 +1,61 @@
+<?php
+
+declare(strict_types=1);
+
+namespace App\Services\Tenant\BusinessServices\POSInvoice;
+
+use App\Enum\AppSources;
+use App\Enum\InvoiceStatusEnum;
+use App\Models\Tenant\Invoice;
+use App\Services\Landlord\CrudServices\OrderRequestService;
+use App\Services\Tenant\CrudServices\InvoiceService;
+use Illuminate\Support\Facades\DB;
+use Illuminate\Validation\ValidationException;
+use LogicException;
+
+/**
+ * The pharmacy declines a customer-app order it has not accepted yet: the order request and its draft both become rejected.
+ * Nothing else changes, because a draft never moved stock, cash or an insurance claim.
+ */
+class RejectCustomerOrderDraftService
+{
+    public function __construct(
+        private readonly InvoiceService $invoiceService,
+        private readonly OrderRequestService $orderRequestService,
+    ) {}
+
+    /**
+     * @throws ValidationException when the invoice is not an open customer-app draft, or its order no longer awaits the pharmacy
+     */
+    public function handle(Invoice $invoice): Invoice
+    {
+        $tenantId = currentTenant()?->getKey() ?? throw new LogicException('Rejecting a customer order needs a tenant.');
+
+        return DB::connection('tenant')->transaction(function () use ($invoice, $tenantId): Invoice {
+            /** @var Invoice $locked */
+            $locked = $this->invoiceService->getQuery()->lockForUpdate()->findOrFail($invoice->getKey());
+            $this->validateBeforeReject($locked);
+
+            // The order request decides: it changes only while it still awaits the pharmacy, so a customer cancel that landed first leaves the draft untouched.
+            if ($this->orderRequestService->rejectAwaitingAcceptanceForInvoice((string) $locked->landlord_order_request_id, (string) $tenantId, (string) $locked->id) === 0) {
+                $this->refuseRejection();
+            }
+
+            $locked->update(['status' => InvoiceStatusEnum::REJECTED->value]);
+
+            return $locked;
+        });
+    }
+
+    private function validateBeforeReject(Invoice $invoice): void
+    {
+        if ((int) $invoice->source !== AppSources::RX_CONSUMER_APP->value || $invoice->landlord_order_request_id === null || ! $invoice->isDraft()) {
+            $this->refuseRejection();
+        }
+    }
+
+    private function refuseRejection(): never
+    {
+        throw ValidationException::withMessages(['invoice' => __('app.invoices.customer_order_not_rejectable')]);
+    }
+}
```

### app/Services/Tenant/CrudServices/InvoiceService.php (+21 -1)
```diff
diff --git a/app/Services/Tenant/CrudServices/InvoiceService.php b/app/Services/Tenant/CrudServices/InvoiceService.php
index fff5a5d42..9fa781089 100755
--- a/app/Services/Tenant/CrudServices/InvoiceService.php
+++ b/app/Services/Tenant/CrudServices/InvoiceService.php
@@ -4,6 +4,7 @@
 
 use App\DataTransferObjects\Tenants\InvoiceReturn\PrepareInvoiceReturnDTO;
 use App\DataTransferObjects\Tenants\POSInvoice\CreatePOSInvoiceDTO;
+use App\Enum\AppSources;
 use App\Enum\InvoiceStatusEnum;
 use App\Enum\ItemActivityType;
 use App\Enum\PaymentStatusEnum;
@@ -198,6 +199,7 @@ public function insuranceInvoiceItemsDatatable(array $filters = []): Builder
      */
     public function getQuery(?array $filters = []): ?Builder
     {
+        unset($filters['source']);
         $filters = array_filter($filters, function ($value) {
             return $value !== [] && $value !== null && $value !== ''; // Keep 0 and false, remove only empty arrays, nulls and empty strings
         });
@@ -231,6 +233,9 @@ public function create(CreatePOSInvoiceDTO $createPOSInvoiceDTO, ?Invoice $exist
         // Check if record exists
         if (! is_null($existingInvoice)) {
             unset($data['invoice_number']); // ❌ skip updating invoice_number
+            if ((int) $existingInvoice->source === AppSources::RX_CONSUMER_APP->value) {
+                unset($data['source']);
+            }
 
             // Empty values are filtered out above, so a field the cashier cleared after saving the draft (order source, courier, card details, notes) or a collected date a draft shouldn't have has to be written back explicitly.
             $data = [...$data, ...Arr::only($createPOSInvoiceDTO->toArray(), ['courier_id', 'order_source_id', 'external_order_number', 'payment_provider_id', 'payment_transaction_number', 'payment_card_last_four_digits', 'notes', 'collected_at'])];
@@ -439,13 +444,28 @@ public function status(string|Invoice $invoice, $status): Model|Invoice
         }
         $originalInvoice = $invoice;
         DB::connection('tenant')->transaction(function () use ($invoice, $status, $originalInvoice) {
-            $invoice->update(['payment_status' => $status]);
+            $invoice->update(['payment_status' => $status, ...$this->customerOrderCancelStatus($invoice, (int) $status)]);
             event(new InvoiceStatusChanged($originalInvoice, $status));
         });
 
         return $invoice;
     }
 
+    /**
+     * A published customer-app invoice the pharmacy cancels also leaves the published status, so the customer's order reads cancelled by the pharmacy.
+     * Every other invoice keeps its status and is cancelled through its payment status only.
+     *
+     * @return array<string, int>
+     */
+    private function customerOrderCancelStatus(Invoice $invoice, int $paymentStatus): array
+    {
+        $isCustomerOrder = (int) $invoice->source === AppSources::RX_CONSUMER_APP->value && $invoice->landlord_order_request_id !== null;
+
+        return $paymentStatus === PaymentStatusEnum::CANCELLED->value && $isCustomerOrder && $invoice->isPublished()
+            ? ['status' => InvoiceStatusEnum::CANCELLED_BY_PHARMACY->value]
+            : [];
+    }
+
     public function getETAEReceiptIntegrationQuery(): Builder
     {
         $last24Hours = Carbon::now()->subHours(24);
```

### config/permissionList.php (+1 -0)
```diff
diff --git a/config/permissionList.php b/config/permissionList.php
index 19396c24c..ec80fecaa 100644
--- a/config/permissionList.php
+++ b/config/permissionList.php
@@ -246,6 +246,7 @@
         PermissionEnum::INVOICE_ATTACHMENTS->value,
         PermissionEnum::INVOICE_DRAFT->value,
         PermissionEnum::INVOICE_PUBLISH->value,
+        PermissionEnum::INVOICE_APP_SOURCE->value,
     ],
     'cashRegister' => [
         PermissionEnum::CASH_REGISTER_LIST->value,
```

### database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php (+38 -0)
```diff
diff --git a/database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php b/database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php
new file mode 100644
index 000000000..dbce95ed0
--- /dev/null
+++ b/database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php
@@ -0,0 +1,38 @@
+<?php
+
+declare(strict_types=1);
+
+use App\Database\Concerns\MigrationHelpers;
+use Illuminate\Database\Migrations\Migration;
+use Illuminate\Database\Schema\Blueprint;
+use Illuminate\Support\Facades\Schema;
+
+return new class extends Migration
+{
+    use MigrationHelpers;
+
+    public function up(): void
+    {
+        $schema = Schema::connection('tenant');
+
+        if (! $schema->hasColumn('invoices', 'landlord_order_request_id')) {
+            $schema->table('invoices', function (Blueprint $table): void {
+                $table->ulid('landlord_order_request_id')->nullable();
+            });
+        }
+
+        if (! $this->indexExists('invoices', 'invoices_landlord_order_request_id_unique')) {
+            $schema->table('invoices', function (Blueprint $table): void {
+                $table->unique('landlord_order_request_id');
+            });
+        }
+    }
+
+    public function down(): void
+    {
+        Schema::connection('tenant')->table('invoices', function (Blueprint $table): void {
+            $table->dropUnique(['landlord_order_request_id']);
+            $table->dropColumn('landlord_order_request_id');
+        });
+    }
+};
```

### lang/ar/app.php (+11 -0)
```diff
diff --git a/lang/ar/app.php b/lang/ar/app.php
index 0f76cc37c..467358197 100644
--- a/lang/ar/app.php
+++ b/lang/ar/app.php
@@ -1053,6 +1053,12 @@
     ],
 
     'invoices' => [
+        'app_source' => 'مصدر الطلب',
+        'customer_order_unavailable' => 'طلب العميل ملغي أو غير متاح.',
+        'reject_customer_order' => 'رفض طلب العميل',
+        'customer_order_rejected' => 'تم رفض طلب العميل.',
+        'customer_order_not_rejectable' => 'لا يمكن رفض طلب العميل إلا إذا كان بانتظار موافقة الصيدلية.',
+        'sources' => ['cloud' => 'النظام السحابي', 'desktop' => 'تطبيق سطح المكتب', 'desktop_offline' => 'تطبيق سطح المكتب بدون اتصال', 'mobile' => 'تطبيق الهاتف'],
         'title' => 'الفواتير',
         'add' => 'إضافة فاتورة',
         'edit' => 'تحرير فاتورة',
@@ -1239,6 +1245,10 @@
             'title' => 'الحالة',
             'draft' => 'مسودة',
             'published' => 'منشور',
+            'rejected' => 'مرفوض',
+            'cancelled_by_customer' => 'ملغي من قبل العميل',
+            'cancelled_by_pharmacy' => 'ملغي من قبل الصيدلية',
+            'cancelled_by_landlord' => 'ملغي من قبل iSupply',
             'all' => 'الجميع',
         ],
     ],
@@ -1841,6 +1851,7 @@
             ],
         ],
         'invoice' => [
+            'invoice_app_source' => 'عرض مصدر الطلب',
             'title' => 'البيع',
             'set_item_discount' => ' تحديد قيمة/نسبة خصم العنصر',
             'set_invoice_discount' => ' تحديد قيمة/نسبة خصم الفاتورة',
```

### lang/en/app.php (+11 -0)
```diff
diff --git a/lang/en/app.php b/lang/en/app.php
index db16c42ce..ca6880bbc 100644
--- a/lang/en/app.php
+++ b/lang/en/app.php
@@ -1083,6 +1083,12 @@
     ],
 
     'invoices' => [
+        'app_source' => 'Order source',
+        'customer_order_unavailable' => 'This customer order is cancelled or unavailable.',
+        'reject_customer_order' => 'Reject customer order',
+        'customer_order_rejected' => 'The customer order was rejected.',
+        'customer_order_not_rejectable' => 'Only a customer order still awaiting the pharmacy can be rejected.',
+        'sources' => ['cloud' => 'Cloud', 'desktop' => 'Desktop', 'desktop_offline' => 'Desktop offline', 'mobile' => 'Mobile App'],
         'title' => 'Invoices',
         'add' => 'Add Invoice',
         'edit' => 'Edit Invoice',
@@ -1275,6 +1281,10 @@
             'title' => 'Title',
             'draft' => 'Draft',
             'published' => 'Published',
+            'rejected' => 'Rejected',
+            'cancelled_by_customer' => 'Cancelled by Customer',
+            'cancelled_by_pharmacy' => 'Cancelled by Pharmacy',
+            'cancelled_by_landlord' => 'Cancelled by iSupply',
             'all' => 'All',
         ],
     ],
@@ -1950,6 +1960,7 @@
         ],
         // Sales  permissions
         'invoice' => [
+            'invoice_app_source' => 'View order source',
             'title' => 'Invoices',
             'set_item_discount' => 'Set Item Discount',
             'set_invoice_discount' => 'Set Invoice Discount',
```

### resources/views/pos/components/_actions.blade.php (+23 -2)
```diff
diff --git a/resources/views/pos/components/_actions.blade.php b/resources/views/pos/components/_actions.blade.php
index ca542b6f5..9d2a3d15a 100644
--- a/resources/views/pos/components/_actions.blade.php
+++ b/resources/views/pos/components/_actions.blade.php
@@ -1,4 +1,9 @@
 <div style="display: inline-flex;">
+    @php
+        $customerOrderCancelled = (int) $model->source === \App\Enum\AppSources::RX_CONSUMER_APP->value && $model->customerOrderRequest && ($model->customerOrderRequest->tenant_invoice_id === null || $model->customerOrderRequest->tenant_invoice_id === $model->id) && $model->customerOrderRequest->tenant_id === currentTenant()?->getKey() && in_array($model->customerOrderRequest->status, [\App\Enum\OrderRequestStatus::CANCELLED_BY_CUSTOMER, \App\Enum\OrderRequestStatus::CANCELLED_BY_PHARMACY, \App\Enum\OrderRequestStatus::REJECTED_BY_PHARMACY], true);
+    @endphp
+    @if (authHasPermission(\App\Enum\PermissionEnum::INVOICE_COLLECTION->value) && !isDesktopOfflineEnabled())
+        @if($model->payment_status == \App\Enum\PaymentStatusEnum::PENDING->value && $model->isPublished() && !$customerOrderCancelled)
     @if (authHasPermission(\App\Enum\PermissionEnum::INVOICE_COLLECTION->value))
         @if($model->payment_status == \App\Enum\PaymentStatusEnum::PENDING->value && !$model->isDraft())
             <button title="{{ __('app.invoices.collect') }}"
@@ -10,7 +15,7 @@ class="btn btn-sm btn-success {{ $model->payment_type == \App\Enum\PaymentType::
         @endif
     @endif
     {{--        Dedicated cancel for New POS Insurance orders: full return loop through wallet-only listeners, no stock or cash movement--}}
-    @if ($model->isInsurancePos() && !($model->payment_status ==  \App\Enum\PaymentStatusEnum::CANCELLED->value) && authHasPermission(\App\Enum\PermissionEnum::INVOICE_INSURANCE_RETURNS_ADD->value) && !$model->isDraft())
+    @if ($model->isInsurancePos() && !($model->payment_status ==  \App\Enum\PaymentStatusEnum::CANCELLED->value) && authHasPermission(\App\Enum\PermissionEnum::INVOICE_INSURANCE_RETURNS_ADD->value) && $model->isPublished())
         <a href="javascript:void(0)"
            class="btn btn-sm btn-icon btn-danger btn-active-light-primary cancel-invoice"
            data-link="{{ route('tenant.invoices.cancel-insurance-pos', ['invoice' => $model->id]) }}">
@@ -26,7 +31,7 @@ class="btn btn-sm btn-icon btn-danger btn-active-light-primary cancel-invoice"
         <div style="width: 3px;"></div>
 
         {{--        Hide cancel button if order is home delivery AND insurance--}}
-        @if (authHasPermission(\App\Enum\PermissionEnum::INVOICES_CANCEL->value) && !$model->isDraft() && !$model->isInsurancePos())
+        @if (authHasPermission(\App\Enum\PermissionEnum::INVOICES_CANCEL->value) && $model->isPublished() && !$model->isInsurancePos())
             <a href="javascript:void(0)"
                class="btn btn-sm btn-icon btn-danger btn-active-light-primary cancel-invoice"
                data-link="{{ route('tenant.invoices.status', ['invoice' => $model->id, 'status' => \App\Enum\PaymentStatusEnum::CANCELLED->value]) }}">
@@ -37,6 +42,11 @@ class="btn btn-sm btn-icon btn-danger btn-active-light-primary cancel-invoice"
 
     <div style="width: 3px;"></div>
 
+    @if (((!$model->is_insurance && authHasPermission(\App\Enum\PermissionEnum::INVOICE_RETURNS_ADD->value)) ||
+        ($model->is_insurance && authHasPermission(\App\Enum\PermissionEnum::INVOICE_INSURANCE_RETURNS_ADD->value))) &&
+            !isDesktopOfflineEnabled()
+    )
+        @if ($model->isPublished() && !$model->isInsurancePos())
     @if ((!$model->is_insurance && authHasPermission(\App\Enum\PermissionEnum::INVOICE_RETURNS_ADD->value)) ||
         ($model->is_insurance && authHasPermission(\App\Enum\PermissionEnum::INVOICE_INSURANCE_RETURNS_ADD->value)))
         @if (!$model->isDraft() && !$model->isInsurancePos())
@@ -66,6 +76,7 @@ class="btn btn-sm btn-icon btn-danger btn-active-light-primary cancel-invoice"
         </a>
     @endif
     <div style="width: 3px;"></div>
+    @if (authHasPermission(\App\Enum\PermissionEnum::INVOICE_PUBLISH->value)  && $model->isDraft() && !$customerOrderCancelled && !$model->isRetailPosInsurance() && (!$model->isInsurancePos() || auth('tenant')->user()->canOpenInsurancePos()) && !isDesktopOfflineEnabled())
     @if (authHasPermission(\App\Enum\PermissionEnum::INVOICE_PUBLISH->value)  && $model->isDraft() && !$model->isRetailPosInsurance() && (!$model->isInsurancePos() || auth('tenant')->user()->canOpenInsurancePos()))
         <a href="javascript:void(0)" class="btn btn-sm btn-icon publish-invoice"
            style="background-color: black;color: white;"
@@ -78,7 +89,17 @@ class="btn btn-sm btn-icon btn-danger btn-active-light-primary cancel-invoice"
         </a>
     @endif
     <div style="width: 3px;"></div>
+    @if (authHasPermission(\App\Enum\PermissionEnum::INVOICES_CANCEL->value) && $model->isDraft() && (int) $model->source === \App\Enum\AppSources::RX_CONSUMER_APP->value && $model->customerOrderRequest?->status === \App\Enum\OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE && !isDesktopOfflineEnabled())
+        <a href="javascript:void(0)"
+           class="btn btn-sm btn-icon btn-danger btn-active-light-primary cancel-invoice"
+           title="{{ __('app.invoices.reject_customer_order') }}"
+           data-link="{{ route('tenant.invoices.reject-customer-order', ['invoice' => $model->id]) }}">
+            <i class="fa fa-ban" title="{{ __('app.invoices.reject_customer_order') }}"></i>
+        </a>
+    @endif
+    <div style="width: 3px;"></div>
     @php($draftEditUrl = $model->isDraft() ? draftPosUrl($model, auth('tenant')->user()) : null)
+    @if (authHasPermission(\App\Enum\PermissionEnum::INVOICE_DRAFT->value) && $draftEditUrl && $model->isDraft() && !$customerOrderCancelled && !isDesktopOfflineEnabled())
     @if (authHasPermission(\App\Enum\PermissionEnum::INVOICE_DRAFT->value) && $draftEditUrl && $model->isDraft())
         <a href="{{ $draftEditUrl }}"
            class="btn btn-sm btn-icon snake-border"
```

### resources/views/pos/components/_filters.blade.php (+16 -0)
```diff
diff --git a/resources/views/pos/components/_filters.blade.php b/resources/views/pos/components/_filters.blade.php
index deedbfa87..b4dbf5290 100644
--- a/resources/views/pos/components/_filters.blade.php
+++ b/resources/views/pos/components/_filters.blade.php
@@ -32,6 +32,18 @@
         <div class="col-md-4 col-lg-4 col-sm-4">
             <x-is-insurance-component/>
         </div>
+        @if (authHasPermission(\App\Enum\PermissionEnum::INVOICE_APP_SOURCE->value))
+            <div class="col-md-4 col-lg-4 col-sm-4">
+                <label for="invoice_source">{{ __('app.invoices.app_source') }}</label>
+                <select name="source" id="invoice_source" class="form-select">
+                    <option value="">{{ __('app.invoices.status.all') }}</option>
+                    <option value="{{ \App\Enum\AppSources::RX_CLOUD_APP->value }}">{{ __('app.invoices.sources.cloud') }}</option>
+                    <option value="{{ \App\Enum\AppSources::RX_DESKTOP_APP->value }}">{{ __('app.invoices.sources.desktop') }}</option>
+                    <option value="{{ \App\Enum\AppSources::RX_DESKTOP_OFFLINE_APP->value }}">{{ __('app.invoices.sources.desktop_offline') }}</option>
+                    <option value="{{ \App\Enum\AppSources::RX_CONSUMER_APP->value }}">{{ __('app.invoices.sources.mobile') }}</option>
+                </select>
+            </div>
+        @endif
     </div>
 
     <div class="row mt-1">
@@ -66,6 +78,10 @@
                 <option value="">@lang('app.invoices.status.all')</option>
                 <option value="{{\App\Enum\InvoiceStatusEnum::PUBLISHED->value}}">@lang('app.invoices.status.published')</option>
                 <option value="{{\App\Enum\InvoiceStatusEnum::DRAFT->value}}">@lang('app.invoices.status.draft')</option>
+                <option value="{{\App\Enum\InvoiceStatusEnum::REJECTED->value}}">@lang('app.invoices.status.rejected')</option>
+                <option value="{{\App\Enum\InvoiceStatusEnum::CANCELLED_BY_CUSTOMER->value}}">@lang('app.invoices.status.cancelled_by_customer')</option>
+                <option value="{{\App\Enum\InvoiceStatusEnum::CANCELLED_BY_PHARMACY->value}}">@lang('app.invoices.status.cancelled_by_pharmacy')</option>
+                <option value="{{\App\Enum\InvoiceStatusEnum::CANCELLED_BY_LANDLORD->value}}">@lang('app.invoices.status.cancelled_by_landlord')</option>
             </select>
         </div>
         <div class="col-4">
```

### routes/landlord-api.php (+1 -0)
```diff
diff --git a/routes/landlord-api.php b/routes/landlord-api.php
index 7c69f0749..7fa37da08 100644
--- a/routes/landlord-api.php
+++ b/routes/landlord-api.php
@@ -44,6 +44,7 @@
         Route::post('run-payout-activation', [NotProductionController::class, 'runPayoutActivation']);
         Route::post('simulate-payout-delay', [NotProductionController::class, 'simulatePayoutDelay']);
         Route::get('payout-activation-status', [NotProductionController::class, 'payoutActivationStatus']);
+        Route::post('simulate-customer-order-handover', [NotProductionController::class, 'simulateCustomerOrderHandover']);
     });
 
     Route::prefix('customer/auth')->group(function () {
```

### routes/tenant.php (+3 -0)
```diff
diff --git a/routes/tenant.php b/routes/tenant.php
index 356df35d9..2039faac2 100644
--- a/routes/tenant.php
+++ b/routes/tenant.php
@@ -315,6 +315,9 @@
             Route::post('{invoice}/cancel-insurance-pos', [POSController::class, 'cancelInsurancePosOrder'])
                 ->name('cancel-insurance-pos');
 
+            Route::post('{invoice}/reject-customer-order', [POSController::class, 'rejectCustomerOrder'])
+                ->name('reject-customer-order');
+
             Route::delete('media/{media}', [POSController::class, 'destroyInvoiceMedia'])
                 ->name('media.destroy');
         });
```

### tests/Landlord/Http/Api/V1/SimulateCustomerOrderHandoverTest.php (+495 -0)
```diff
(diff of 501 lines cut: 1 changed places; the first 100 lines, then the hunk headers)
diff --git a/tests/Landlord/Http/Api/V1/SimulateCustomerOrderHandoverTest.php b/tests/Landlord/Http/Api/V1/SimulateCustomerOrderHandoverTest.php
new file mode 100644
index 000000000..d26c0115a
--- /dev/null
+++ b/tests/Landlord/Http/Api/V1/SimulateCustomerOrderHandoverTest.php
@@ -0,0 +1,495 @@
+<?php
+
+declare(strict_types=1);
+
+namespace Tests\Landlord\Http\Api\V1;
+
+use App\DataTransferObjects\SyncMirrorDTO;
+use App\Enum\AppSources;
+use App\Enum\InvoiceStatusEnum;
+use App\Enum\OrderRequestStatus;
+use App\Enum\PaymentStatusEnum;
+use App\Events\Tenants\Invoice\InvoicePublished;
+use App\Events\Tenants\Invoice\InvoiceStatusChanged;
+use App\Jobs\SyncDeletedModelWithTenantJob;
+use App\Jobs\SyncModelCreatesAndUpdatesWithTenantJob;
+use App\Jobs\SyncSharedModelDataToTenantJob;
+use App\Jobs\SyncToLandlordJob;
+use App\Listeners\Tenants\Invoice\SyncCustomerOrderStatus;
+use App\Models\Landlord\OrderRequest;
+use App\Models\Landlord\Pharmacy;
+use App\Models\Landlord\Tenant;
+use App\Models\Tenant\Invoice;
+use App\Models\Tenant\Pharmacy as TenantPharmacy;
+use App\Models\Tenant\User;
+use App\Services\Landlord\BusinessServices\Customer\Order\SyncOrderRequestFromInvoiceService;
+use App\Services\Landlord\CrudServices\OrderRequestService;
+use App\Services\Tenant\BusinessServices\POSInvoice\RejectCustomerOrderDraftService;
+use App\Services\Tenant\CrudServices\InvoiceService;
+use Illuminate\Support\Facades\Bus;
+use Illuminate\Support\Facades\DB;
+use Illuminate\Support\Facades\Event;
+use Illuminate\Support\Str;
+use Illuminate\Testing\TestResponse;
+use Illuminate\Validation\ValidationException;
+use Tests\Landlord\BaseLandlordTestCase;
+use Tests\Landlord\Traits\CreatesOrderRequests;
+use Tests\Landlord\Traits\WithTenantDatabase;
+
+/**
+ * Until checkout's handover ships, QA links a submitted customer order request to a POS draft through a non-production endpoint.
+ * Publishing and collecting that draft move the request forward; the pharmacy rejecting the draft or cancelling the published invoice ends it.
+ *
+ * @group customer-order-lifecycle
+ */
+class SimulateCustomerOrderHandoverTest extends BaseLandlordTestCase
+{
+    use CreatesOrderRequests;
+    use WithTenantDatabase;
+
+    private const URL = '/api/v1/not-production/simulate-customer-order-handover';
+
+    private Tenant $testTenant;
+
+    private string $locationKey;
+
+    private int $nextTreeBound = 1;
+
+    protected function setUp(): void
+    {
+        parent::setUp();
+
+        // Leave tenant context like a landlord request does, keeping both rollbacks open
+        $testTenant = Tenant::current();
+        $this->assertInstanceOf(Tenant::class, $testTenant);
+        $this->testTenant = $testTenant;
+        Tenant::forgetCurrent();
+        DB::setDefaultConnection('landlord');
+
+        // Keep the base's tenant-sync fakes and also hold back the tenant to landlord sync job so tests can assert it was queued
+        Bus::fake([SyncModelCreatesAndUpdatesWithTenantJob::class, SyncDeletedModelWithTenantJob::class, SyncSharedModelDataToTenantJob::class, SyncToLandlordJob::class]);
+
+        // The order request's delivery location, a single landlord location row
+        $this->locationKey = $this->createLocation('customer-order-lifecycle');
+    }
+
+    public function test_linking_a_submitted_order_request_to_a_pos_draft_marks_the_draft_as_a_customer_order_and_can_be_repeated(): void
+    {
+        // Create a pharmacy, a draft saved in its POS, and an order request submitted to it (awaiting pharmacy acceptance)
+        $pharmacy = $this->createPharmacy();
+        $draft = $this->createInvoice($pharmacy, InvoiceStatusEnum::DRAFT);
+        $orderRequest = $this->createOrderRequest($this->createCustomer(), OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE, $this->locationKey, $pharmacy);
+        $this->assertNull($orderRequest->tenant_invoice_id);
+
+        // Link them
+        $response = $this->link($orderRequest, $draft);
+
+        // Assert the response names the link and the request is still awaiting the pharmacy
+        $response->assertOk()->assertJsonPath('order_request_id', $orderRequest->id)->assertJsonPath('tenant_id', $this->testTenant->id)
+            ->assertJsonPath('tenant_invoice_id', $draft->id)->assertJsonPath('status', OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value);
+
+        // Assert both sides hold the link: the draft is now a consumer app order pointing at the request, and the request points at the draft
+        $this->assertDraftLinked($draft, $orderRequest);
+        $this->assertSame($draft->id, $orderRequest->fresh()->tenant_invoice_id);
+
...
@@ -0,0 +1,495 @@
```

### tests/Tenant/DataTables/InvoiceDatatableTest.php (+74 -0)
```diff
diff --git a/tests/Tenant/DataTables/InvoiceDatatableTest.php b/tests/Tenant/DataTables/InvoiceDatatableTest.php
index 2a3281d08..0c83abf36 100644
--- a/tests/Tenant/DataTables/InvoiceDatatableTest.php
+++ b/tests/Tenant/DataTables/InvoiceDatatableTest.php
@@ -3,7 +3,11 @@
 namespace Tests\Tenant\DataTables;
 
 use App\DataTables\Tenants\POSInvoice\InvoiceDatatable;
+use App\DataTables\Tenants\Reports\OrderStatementReportDatatable;
+use App\Enum\AppSources;
+use App\Enum\PermissionEnum;
 use App\Models\Tenant\Invoice;
+use Symfony\Component\HttpKernel\Exception\HttpException;
 use Tests\Tenant\BaseTenantTestCase;
 use Tests\Tenant\Traits\SetupsPharmacy;
 
@@ -78,4 +82,74 @@ public function test_cashier_total_sales_is_unaffected_by_pagination_or_column_e
         $this->assertEqualsWithDelta(500.0, (float) $result['total'], 0.001);
         $this->assertCount(5, $result['rows']);
     }
+
+    public function test_source_filter_returns_only_matching_invoices_for_an_authorized_user(): void
+    {
+        // Create invoices from two application sources.
+        $mobile = Invoice::factory()->create(['pharmacy_id' => $this->pharmacy->id, 'source' => AppSources::RX_CONSUMER_APP->value]);
+        $desktop = Invoice::factory()->create(['pharmacy_id' => $this->pharmacy->id, 'source' => AppSources::RX_DESKTOP_APP->value]);
+        $this->assertNotSame($mobile->id, $desktop->id);
+
+        // Filter the orders list through its existing DataTable.
+        $datatable = app(InvoiceDatatable::class);
+        $datatable->with(['filters' => ['source' => AppSources::RX_CONSUMER_APP->value]]);
+        $ids = app()->call([$datatable, 'query'])->pluck('id');
+
+        // Assert that only the Mobile App invoice matches.
+        $this->assertSame([$mobile->id], $ids->all());
+    }
+
+    public function test_source_filter_rejects_a_user_without_the_source_permission(): void
+    {
+        // Sign in as a user who can list invoices but cannot view the source.
+        $staff = $this->createStaffWithPermission(PermissionEnum::INVOICES_LIST->value);
+        $this->actingAs($staff, 'tenant');
+        $this->assertFalse(authHasPermission(PermissionEnum::INVOICE_APP_SOURCE->value));
+
+        // Assert that a forged source filter is rejected on the server.
+        $this->expectException(HttpException::class);
+        $datatable = app(InvoiceDatatable::class);
+        $datatable->with(['filters' => ['source' => AppSources::RX_CONSUMER_APP->value]]);
+        app()->call([$datatable, 'query'])->get();
+    }
+
+    public function test_table_response_does_not_reveal_mobile_source_without_permission(): void
+    {
+        // Create one invoice from each source and sign in without source permission.
+        $mobile = Invoice::factory()->create(['pharmacy_id' => $this->pharmacy->id, 'source' => AppSources::RX_CONSUMER_APP->value]);
+        $desktop = Invoice::factory()->create(['pharmacy_id' => $this->pharmacy->id, 'source' => AppSources::RX_DESKTOP_APP->value]);
+        $staff = $this->createStaffWithPermission(PermissionEnum::INVOICES_LIST->value);
+        $this->actingAs($staff, 'tenant');
+        $this->assertFalse(authHasPermission(PermissionEnum::INVOICE_APP_SOURCE->value));
+
+        // Read the actual DataTable response.
+        $rows = collect($this->fetch()['rows'])->keyBy('id');
+
+        // Assert that neither the raw association nor a separate status column reveals the source.
+        $this->assertArrayNotHasKey('source', $rows[$mobile->id]);
+        $this->assertArrayNotHasKey('landlord_order_request_id', $rows[$mobile->id]);
+        $this->assertArrayNotHasKey('customer_order_status', $rows[$mobile->id]);
+        $this->assertArrayNotHasKey('customer_order_status', $rows[$desktop->id]);
+    }
+
+    public function test_order_statement_preserves_its_existing_source_and_does_not_load_order_request(): void
+    {
+        // Create a Mobile App invoice and sign in without the source permission.
+        $invoice = Invoice::factory()->create(['pharmacy_id' => $this->pharmacy->id, 'source' => AppSources::RX_CONSUMER_APP->value]);
+        $staff = $this->createStaffWithPermission(PermissionEnum::INVOICES_LIST->value);
+        $this->actingAs($staff, 'tenant');
+        $this->assertFalse(authHasPermission(PermissionEnum::INVOICE_APP_SOURCE->value));
+
+        // Read the order statement's DataTable response.
+        $datatable = app(OrderStatementReportDatatable::class);
+        $datatable->with(['filters' => []]);
+        $query = app()->call([$datatable, 'query']);
+        $payload = app()->call([$datatable, 'dataTable'], compact('query'))->toJson()->getData(true);
+        $row = collect($payload['data'])->firstWhere('id', $invoice->id);
+
+        // Assert that the report retains its existing source field and does not load the landlord request.
+        $this->assertNotNull($row);
+        $this->assertSame(AppSources::RX_CONSUMER_APP->value, (int) $row['source']);
+        $this->assertArrayNotHasKey('customer_order_request', $row);
+    }
 }
```

### tests/Tenant/Http/CancelCustomerOrderInvoiceTest.php (+138 -0)
```diff
diff --git a/tests/Tenant/Http/CancelCustomerOrderInvoiceTest.php b/tests/Tenant/Http/CancelCustomerOrderInvoiceTest.php
new file mode 100644
index 000000000..44258daaf
--- /dev/null
+++ b/tests/Tenant/Http/CancelCustomerOrderInvoiceTest.php
@@ -0,0 +1,138 @@
+<?php
+
+declare(strict_types=1);
+
+namespace Tests\Tenant\Http;
+
+use App\Enum\AppSources;
+use App\Enum\BarCodeStatus;
+use App\Enum\InvoiceStatusEnum;
+use App\Enum\PaymentStatusEnum;
+use App\Jobs\SyncToLandlordJob;
+use App\Models\Landlord\Product;
+use App\Models\Tenant\Barcode;
+use App\Models\Tenant\CashRegister;
+use App\Models\Tenant\Invoice;
+use App\Models\Tenant\InvoiceReturn;
+use App\Models\Tenant\PharmacyItem;
+use App\Services\Tenant\CrudServices\OrderSourceService;
+use Illuminate\Support\Facades\Bus;
+use Illuminate\Support\Str;
+use Tests\Tenant\BaseTenantTestCase;
+use Tests\Tenant\Traits\PurchaseOrder;
+use Tests\Tenant\Traits\SetupsPharmacy;
+
+/**
+ * The pharmacy cancels a published invoice from the POS list. A customer-app invoice also leaves the published status, but its stock and
+ * cash register must end exactly like any other invoice's.
+ *
+ * @group customer-order-lifecycle
+ */
+class CancelCustomerOrderInvoiceTest extends BaseTenantTestCase
+{
+    use PurchaseOrder, SetupsPharmacy;
+
+    private CashRegister $cashRegister;
+
+    protected function setUp(): void
+    {
+        parent::setUp();
+        $this->setupPharmacy();
+        $orderSourceService = app(OrderSourceService::class);
+        $orderSourceService->seedOrderSources();
+        $orderSourceService->seedOrderSourcesWallets();
+
+        // Hold back the tenant to landlord sync: there is no landlord order request here, and SimulateCustomerOrderHandoverTest covers that it is queued after commit
+        Bus::fake([SyncToLandlordJob::class]);
+
+        // The cash register the cashier works on, with a known balance
+        $this->cashRegister = CashRegister::factory()->create(['balance' => 500]);
+        $this->actingAs($this->pharmacyOwner);
+    }
+
+    public function test_cancelling_a_normal_invoice_returns_its_stock_and_keeps_it_published(): void
+    {
+        // A paid cash invoice of one large unit, with stock and barcode pinned so the return can be measured
+        $invoice = $this->createPaidInvoice();
+
+        // Cancel it from the POS list
+        $this->cancel($invoice);
+
+        // Assert it is cancelled by payment status only, as before
+        $this->assertSame([InvoiceStatusEnum::PUBLISHED->value, PaymentStatusEnum::CANCELLED->value], $this->statuses($invoice));
+
+        // Assert the stock came back and the cash register is untouched
+        $this->assertStockAndCashReturned($invoice);
+    }
+
+    public function test_cancelling_a_customer_app_invoice_returns_its_stock_like_a_normal_one_and_marks_it_cancelled_by_the_pharmacy(): void
+    {
+        // The same paid invoice, published from a customer order
+        $invoice = $this->createPaidInvoice();
+        $invoice->update(['source' => AppSources::RX_CONSUMER_APP->value, 'landlord_order_request_id' => (string) Str::ulid()]);
+
+        // Cancel it from the POS list
+        $this->cancel($invoice);
+
+        // Assert it left the published status
+        $this->assertSame([InvoiceStatusEnum::CANCELLED_BY_PHARMACY->value, PaymentStatusEnum::CANCELLED->value], $this->statuses($invoice));
+
+        // Assert the stock and the cash register end exactly as for a normal invoice
+        $this->assertStockAndCashReturned($invoice);
+    }
+
+    private function cancel(Invoice $invoice): void
+    {
+        $this->withSession(['current_cash_register_id' => $this->cashRegister->id])
+            ->postJson(route('tenant.invoices.status', ['invoice' => $invoice->id, 'status' => PaymentStatusEnum::CANCELLED->value]))
+            ->assertOk()
+            ->assertJsonPath('status', true);
+    }
+
+    /**
+     * One returned large unit is 10 small units: the item's stock goes from 0 to 10 and the emptied box fills back.
+     * No cash moves: the cancel marks the invoice CANCELLED before building its returns, and a return only moves cash for a collected (paid) invoice.
+     */
+    private function assertStockAndCashReturned(Invoice $invoice): void
+    {
+        $invoiceItem = $invoice->items->first();
+
+        $invoiceReturn = InvoiceReturn::query()->where('invoice_id', $invoice->id)->sole();
+        $this->assertSame($invoiceItem->id, $invoiceReturn->invoice_item_id);
+        $this->assertEquals(1, $invoiceReturn->qty);
+        $this->assertEquals(270, $invoiceReturn->amount);
+
+        $this->assertDatabaseHas('pharmacy_items', ['item_landlord_id' => $invoiceItem->item_landlord_id, 'pharmacy_id' => $this->pharmacyOwner->pharmacy_id, 'stock' => 10]);
+        $this->assertDatabaseHas('barcodes', ['id' => $invoiceItem->barcode_id, 'quantity' => 10, 'status' => BarCodeStatus::AVAILABLE->value]);
+
+        $this->assertDatabaseMissing('transactions', ['transactionable_id' => $invoiceReturn->id]);
+        $this->assertEquals(500.0, (float) $this->cashRegister->fresh()->balance);
+    }
+
+    private function createPaidInvoice(): Invoice
+    {
+        $invoice = $this->createFakePOS();
+        $invoice->update(['status' => InvoiceStatusEnum::PUBLISHED->value, 'payment_status' => PaymentStatusEnum::PAYED->value]);
+
+        // Pin the product's units and the item's price so one large unit returns 10 small units for 270
+        Product::query()->update(['is_fridge' => false, 'dosage_form_count' => 10, 'sub_packaging_count' => 2]);
+        $invoiceItem = $invoice->items->first();
+        $invoiceItem->update(['discount' => 0]);
+
+        // Pin the stock baselines: no item stock left and an emptied box
+        PharmacyItem::query()->where('item_landlord_id', $invoiceItem->item_landlord_id)->update(['is_sell_return' => true, 'stock' => 0]);
+        Barcode::query()->whereKey($invoiceItem->barcode_id)->update(['quantity' => 0, 'status' => BarCodeStatus::ORDERED->value]);
+
+        return $invoice->load('items');
+    }
+
+    /**
+     * @return array{0: int, 1: int}
+     */
+    private function statuses(Invoice $invoice): array
+    {
+        $fresh = $invoice->fresh();
+
+        return [(int) $fresh->status, (int) $fresh->payment_status];
+    }
+}
```

### tests/Tenant/Http/POSDraftTest.php (+86 -0)
```diff
diff --git a/tests/Tenant/Http/POSDraftTest.php b/tests/Tenant/Http/POSDraftTest.php
index 3c466b291..323270e1f 100644
--- a/tests/Tenant/Http/POSDraftTest.php
+++ b/tests/Tenant/Http/POSDraftTest.php
@@ -5,7 +5,10 @@
 namespace Tests\Tenant\Http;
 
 use App\DataTransferObjects\Tenants\Invoices\CollectAllPendingInvoicesForCourierDTO;
+use App\DataTransferObjects\Tenants\Invoices\CollectInvoicesDTO;
+use App\DataTransferObjects\Tenants\Invoices\CollectVisaInvoiceDTO;
 use App\DataTransferObjects\Tenants\Wallet\WalletDTO;
+use App\Enum\AppSources;
 use App\Enum\InsuranceCompanySupportTypes;
 use App\Enum\InvoiceStatusEnum;
 use App\Enum\InvoiceType;
@@ -38,10 +41,13 @@
 use App\Models\Tenant\Wallet;
 use App\Models\Tenant\WalletInvoice;
 use App\Services\Tenant\BusinessServices\POSInvoice\CollectInvoice\CourierPendingInvoiceCollection;
+use App\Services\Tenant\BusinessServices\POSInvoice\CollectInvoice\InvoiceByIdCollectionService;
+use App\Services\Tenant\BusinessServices\POSInvoice\CollectInvoice\VisaInvoiceCollectionService;
 use App\Services\Tenant\BusinessServices\POSInvoice\CreateInvoiceService;
 use App\Services\Tenant\CrudServices\CashRegisterActivityService;
 use App\Services\Tenant\CrudServices\InvoiceService;
 use App\Services\Tenant\CrudServices\WalletService;
+use Illuminate\Auth\Access\AuthorizationException;
 use Illuminate\Support\Str;
 use Illuminate\Testing\TestResponse;
 use Livewire\Livewire;
@@ -698,6 +704,30 @@ public function test_insurance_pos_user_publishes_an_insurance_pos_draft_and_it_
         $this->assertNotNull($this->claimFor($draft));
     }
 
+    public function test_insurance_pos_checkout_requires_publish_permission_for_a_customer_app_draft(): void
+    {
+        // Create a valid insurance POS draft and mark it as a Customer App order.
+        $this->initializeInsurancePayoutLifecycle();
+        $draft = $this->saveInsurancePosDraft();
+        $draft->update(['source' => AppSources::RX_CONSUMER_APP->value]);
+        $staff = $this->createStaffWithPermission(PermissionEnum::INSURANCE_POS_ACCESS->value);
+        $this->assertTrue($staff->canOpenInsurancePos());
+        $this->assertFalse($staff->can('publish', $draft));
+
+        // Submit the existing draft through the insurance POS checkout.
+        $response = $this->actingAs($staff, 'tenant')->postJson(route('tenant.pos-insurance.checkout', ['session_id' => $draft->session_id]), [
+            'pharmacy_id' => $this->pharmacy->id,
+            'payment_type' => PaymentType::CASH->value,
+            'is_home_delivery' => false,
+            'insurance_number' => 'INS-1001',
+            'claim_form' => 'CF-1001',
+        ]);
+
+        // Assert that the existing publish permission protects the Customer App draft.
+        $response->assertForbidden();
+        $this->assertTrue($draft->fresh()->isDraft());
+    }
+
     public function test_retail_only_cashier_cannot_publish_an_insurance_pos_draft_from_the_sales_list(): void
     {
         // Set up a landlord-linked insurance company with an insured customer, product and cash register
@@ -1493,6 +1523,62 @@ public function test_collecting_from_a_courier_leaves_their_unconfirmed_draft_un
         $this->assertDatabaseHas('invoices', ['session_id' => $this->sessionId, 'status' => InvoiceStatusEnum::DRAFT->value, 'payment_status' => PaymentStatusEnum::PENDING->value, 'collected_at' => null]);
     }
 
+    public function test_customer_app_cash_collection_requires_the_existing_collection_permission(): void
+    {
+        // Create a published, unpaid Customer App invoice and a staff user without collection permission.
+        $invoice = Invoice::factory()->create(['pharmacy_id' => $this->pharmacy->id, 'source' => AppSources::RX_CONSUMER_APP->value, 'status' => InvoiceStatusEnum::PUBLISHED->value, 'payment_status' => PaymentStatusEnum::PENDING->value, 'payment_type' => PaymentType::CASH->value]);
+        $staff = $this->createStaffWithPermission(PermissionEnum::INVOICES_LIST->value);
+        $this->actingAs($staff, 'tenant');
+        $this->assertFalse($staff->can('collect', Invoice::class));
+
+        // Attempt collection through the shared service.
+        try {
+            app(InvoiceByIdCollectionService::class)->handle(new CollectInvoicesDTO(invoices: [$invoice->id], user_id: $staff->id, current_cash_register_id: session('current_cash_register_id')));
+            $this->fail('Collection without permission was accepted.');
+        } catch (AuthorizationException) {
+            // Assert that the unpaid invoice was not changed.
+            $this->assertSame(PaymentStatusEnum::PENDING->value, (int) $invoice->fresh()->payment_status);
+        }
+    }
+
+    public function test_customer_app_card_collection_requires_the_existing_collection_permission(): void
+    {
+        // Create a published, unpaid card invoice and a staff user without collection permission.
+        $invoice = Invoice::factory()->create(['pharmacy_id' => $this->pharmacy->id, 'source' => AppSources::RX_CONSUMER_APP->value, 'status' => InvoiceStatusEnum::PUBLISHED->value, 'payment_status' => PaymentStatusEnum::PENDING->value, 'payment_type' => PaymentType::VISA->value]);
+        $provider = PaymentProvider::factory()->active()->create();
+        $staff = $this->createStaffWithPermission(PermissionEnum::INVOICES_LIST->value);
+        $this->actingAs($staff, 'tenant');
+        $this->assertFalse($staff->can('collect', Invoice::class));
+
+        // Attempt card collection through the shared service.
+        try {
+            app(VisaInvoiceCollectionService::class)->handle(new CollectVisaInvoiceDTO(invoice_id: $invoice->id, user_id: $staff->id, payment_provider_id: $provider->id, payment_transaction_number: '123', payment_card_last_four_digits: '1234'));
+            $this->fail('Collection without permission was accepted.');
+        } catch (AuthorizationException) {
+            // Assert that the unpaid invoice was not changed.
+            $this->assertSame(PaymentStatusEnum::PENDING->value, (int) $invoice->fresh()->payment_status);
+        }
+    }
+
+    public function test_customer_app_courier_collection_requires_the_existing_bulk_permission(): void
+    {
+        // Create a courier invoice and a staff user without bulk collection permission.
+        $courier = $this->createStaffWithPermission(role: Role::query()->where('name', Role::COURIER)->firstOrFail());
+        $invoice = Invoice::factory()->create(['pharmacy_id' => $this->pharmacy->id, 'courier_id' => $courier->id, 'source' => AppSources::RX_CONSUMER_APP->value, 'status' => InvoiceStatusEnum::PUBLISHED->value, 'payment_status' => PaymentStatusEnum::PENDING->value, 'payment_type' => PaymentType::CASH->value]);
+        $staff = $this->createStaffWithPermission(PermissionEnum::INVOICES_LIST->value);
+        $this->actingAs($staff, 'tenant');
+        $this->assertFalse($staff->can('collectForCourier', Invoice::class));
+
+        // Attempt bulk collection through the shared service.
+        try {
+            app(CourierPendingInvoiceCollection::class)->handle(new CollectAllPendingInvoicesForCourierDTO(courier_id: $courier->id, user_id: $staff->id, current_cash_register_id: session('current_cash_register_id')));
+            $this->fail('Bulk collection without permission was accepted.');
+        } catch (AuthorizationException) {
+            // Assert that the unpaid invoice was not changed.
+            $this->assertSame(PaymentStatusEnum::PENDING->value, (int) $invoice->fresh()->payment_status);
+        }
+    }
+
     // ---- Filtering the sales list by created date ----
 
     public function test_created_at_filter_finds_an_invoice_created_during_the_last_minute_of_the_range(): void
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

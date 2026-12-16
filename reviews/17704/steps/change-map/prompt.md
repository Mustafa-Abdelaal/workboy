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

PR 16914: Feature/customer create order rebuilt (feature/customer-create-order-rebuilt into main, by Youssef Alaa)

Under review: the branch feature/customer-create-order-rebuilt with the latest main merged in; the change is what it adds to main. The PR is opened from pivot/customer-create-order-rebuilt, a throwaway merge branch that is not reviewed.

This PR goes straight to production (it targets main). Judge production safety too: migrations on live data, old rows, jobs already queued, config that must exist before the deploy.

PR description:
- add insurance support to customer pharmacy list
- handle tenant insurance checks in pharmacy list
- filter customer pharmacies by insurance support
- filter customer pharmacies by insurance support
- linting
- exclude pharmacies that don't support customer insurance
- filter customer pharmacies by insurance eligibility
- include insurance company and location in order request details
- fix pharmacy service analysis and stock audit test
- fix pharmacy service analysis and stock audit test
- fix customer pharmacy insurance filtering and regression tests
- fix Pint formatting in customer pharmacy insurance service
- never set the initial unit price to masterfile price after knowing pharmacy price
- chore: remove generated LSP file from Git
- test: remove audit queue override from stock expiration test
- test: migrate tenant database for landlord insurance tests and clarify paging fixture
- refactor: move insurance calculation engine to shared services
- Merge remote-tracking branch 'origin/feature/customer-pharmacy-selection' into feature/customer-checkout-summary
- refactor: extract insurance subtotal capping into shared service
- Implement tenant pharmacy pricing and insurance copayment calculations for customer order requests with delivery fees, chronic copayment ceilings, and insurance subtotal limits
- update order request pricing tests and static analysis
- prevent customer-controlled insurance subtotal limits
- fix: resolve customer checkout validation, pricing, and pharmacy selection issues
- merge: main into customer checkout summary
- merge: integrate customer pharmacy selection into checkout summary
- customer order creation with checkout summary

Work item 17704 (User Story): Customer App | Create Draft Order and assign customer to the Pharmacy
Description:
As a system user,
I want Customer App Home Delivery orders to be created as Drafts with their source and payment type recorded,
so that orders can be properly assigned, tracked, and managed across the Landlord, tenant, and pharmacy levels.
Acceptance criteria:
Problem Statement
When a customer places a Home Delivery order through the Customer App, the system should create the order as a Draft based on the selected payment type. The order must retain its source and payment information, and once assigned to a tenant and pharmacy, the responsible user should be identified according to the applicable customer and pharmacy scope.
The Landlord Dashboard should also provide visibility into these order requests, including their assignment details and tracking information.

Acceptance Criteria
1. Customer App Order Creation
- When a customer places a Home Delivery order through the Customer App, create the corresponding order as a Draft.

- The order should retain the selected payment type:
- Cash on Delivery.

- Visa on Delivery.

- Store the order source as Customer App to distinguish it from orders created through other channels.

2. Order Source Column and Filter
- Add a dedicated Order Source column to the orders list to identify orders created through the Customer App.

- Add an Order Source filter to allow users to retrieve Customer App orders separately.

- Control the visibility of the source column and its filter through a dedicated permission, so users without the permission cannot view them.

- Ensure existing order sources and filtering behavior remain unaffected.

3. Payment Type Display in Draft Order
- Add the Payment Type information to the relevant order details and order list.

- Display the selected payment method as Cash on Delivery or Visa on Delivery.

- Ensure the payment type is retained throughout the order lifecycle.

4. Tenant and Pharmacy Assignment
- Once the order is assigned to a tenant and pharmacy, identify and record the responsible user according to the applicable customer and pharmacy scope.

- Respect the existing customer-scoped and pharmacy-scoped user configuration when determining the responsible user.

5. Landlord Dashboard Visibility
- Display Customer App Home Delivery order requests in the Landlord Dashboard.

- Show the relevant information, including:
- Order Number

- Order Source

- Customer Name

- Tenant Name

- Pharmacy Name

- Payment Type

- Order Status

- Creation Date and Time

- Assigned User, when applicable

- Display the assignment details once the order is assigned to a tenant and pharmacy.

6. Permissions and Localization
- Apply the required permissions for viewing Customer App order source information and accessing the related Landlord order requests.

- Support Arabic and English for order source, payment types, statuses, columns, filters, and related messages.

## Changed files (from git: status, lines added and removed, kinds the script sorted them into)

| File | Status | + | - | Kinds | Rule files |
|---|---|---|---|---|---|
| app/Console/Commands/RetryCustomerOrderHandover.php | new | 34 | 0 | job | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/jobs-queues.md, docs/rules/exemplars.md |
| app/Console/Kernel.php | changed | 2 | 0 | job | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/jobs-queues.md |
| app/DataTransferObjects/Landlord/OrderRequests/UpdateOrderRequestDTO.php | changed | 9 | 0 | other | docs/rules/general.md, docs/rules/php-layers.md |
| app/DataTransferObjects/Tenants/POSInvoice/CreatePOSInvoiceDTO.php | changed | 6 | 1 | money | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Enum/AppSources.php | changed | 1 | 0 | other | docs/rules/general.md, docs/rules/php-layers.md |
| app/Http/Requests/Api/V1/Customer/SubmitOrderRequestRequest.php | changed | 2 | 0 | api | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/api.md |
| app/Http/Requests/Api/V1/Customer/UpdateOrderRequestRequest.php | changed | 2 | 0 | api | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/api.md |
| app/Http/Requests/Api/V1/Pos/CreateInvoiceRequest.php | changed | 2 | 0 | money, api | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/api.md, docs/rules/transactions-locking.md |
| app/Http/Resources/Landlord/Api/V1/OrderRequestResource.php | changed | 2 | 0 | api | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/api.md |
| app/Jobs/Landlord/CreateTenantOrderJob.php | new | 67 | 0 | job | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/jobs-queues.md, docs/rules/exemplars.md |
| app/Models/Landlord/OrderRequest.php | changed | 7 | 0 | model | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/models-queries.md, docs/rules/tenancy-sync.md |
| app/Models/Tenant/Invoice.php | changed | 1 | 0 | money, model | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/models-queries.md, docs/rules/transactions-locking.md, docs/rules/tenancy-sync.md |
| app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php | new | 182 | 0 | service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/exemplars.md |
| app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php | changed | 3 | 1 | service | docs/rules/general.md, docs/rules/php-layers.md |
| app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php | changed | 15 | 3 | service | docs/rules/general.md, docs/rules/php-layers.md |
| app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestService.php | changed | 14 | 0 | service | docs/rules/general.md, docs/rules/php-layers.md |
| app/Services/Tenant/BusinessServices/Cart/SimulateCartInsuranceService.php | changed | 2 | 2 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php | changed | 3 | 5 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php | changed | 2 | 1 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/CrudServices/CustomersService.php | changed | 26 | 24 | service | docs/rules/general.md, docs/rules/php-layers.md |
| app/Services/Tenant/CrudServices/InvoiceService.php | changed | 4 | 0 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| composer.lock | changed | 138 | 138 | config | docs/rules/general.md, docs/rules/jobs-queues.md |
| database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php | new | 38 | 0 | migration | docs/rules/general.md, docs/rules/schema-migrations.md |
| database/migrations/2026_12_09_110000_make_user_id_nullable_on_invoices_table.php | new | 24 | 0 | migration | docs/rules/general.md, docs/rules/schema-migrations.md |
| database/migrations/landlord/2026_12_07_130000_add_payment_and_delivery_to_customer_orders.php | new | 31 | 0 | migration | docs/rules/general.md, docs/rules/schema-migrations.md |
| database/migrations/landlord/2026_12_13_000001_add_handover_failure_to_order_requests_table.php | new | 40 | 0 | migration | docs/rules/general.md, docs/rules/schema-migrations.md |
| docs/modules/customer-management.md | changed | 2 | 2 | other | docs/rules/general.md |
| lang/ar/app.php | changed | 1 | 0 | view | docs/rules/general.md, docs/rules/security.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| lang/en/app.php | changed | 1 | 0 | view | docs/rules/general.md, docs/rules/security.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| phpstan-baseline.neon | changed | 0 | 10 | config | docs/rules/general.md, docs/rules/jobs-queues.md |
| resources/views/landlord/pos/components/_invoice.blade.php | changed | 1 | 1 | view | docs/rules/general.md, docs/rules/security.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| resources/views/pos/components/_invoice.blade.php | changed | 1 | 1 | view | docs/rules/general.md, docs/rules/security.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| resources/views/pos/v1/show.blade.php | changed | 1 | 1 | view | docs/rules/general.md, docs/rules/security.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| tests/Landlord/Http/Api/V1/CustomerOrderDeliveryTest.php | new | 365 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php | changed | 79 | 15 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Jobs/CreateTenantOrderJobTest.php | new | 48 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Services/BusinessServices/Customer/CreateCustomerOrderServiceTest.php | new | 30 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Tenant/Http/CustomerControllerTest.php | changed | 25 | 2 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Tenant/Http/POSDraftTest.php | changed | 50 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php | new | 143 | 0 | test | docs/rules/general.md, docs/rules/tests.md |

## Entry points the script found (routes, screens, jobs, commands the change reaches)

- command: app/Console/Commands/RetryCustomerOrderHandover.php
- schedule: app/Console/Kernel.php:44 $schedule->command('customer-order:handover')->everyFiveMinutes()->withoutOverlapping()->onOneServer();
- job: app/Jobs/Landlord/CreateTenantOrderJob.php
- app/Models/Landlord/OrderRequest.php is reached from: command app/Console/Commands/RetryCustomerOrderHandover.php, controller app/Http/Controllers/Api/V1/Landlord/Customer/OrderRequestController.php, controller app/Http/Controllers/Api/V1/Landlord/Customer/OrderRequestItemController.php, job app/Jobs/Landlord/CreateTenantOrderJob.php, command app/Console/Commands/ResetTenantDatabase.php, command app/Console/Commands/TenantMeilisearchResyncTenantIndexes.php, controller app/Http/Controllers/Api/V1/CustomerAddressController.php, controller app/Http/Controllers/Api/V1/CustomersController.php, controller app/Http/Controllers/Api/V1/Landlord/Customer/Auth/LoginController.php, controller app/Http/Controllers/Api/V1/Landlord/Customer/Auth/LogoutController.php
- app/Models/Tenant/Invoice.php is reached from: command app/Console/Commands/FixMissingPostpaidWalletInvoices.php, command app/Console/Commands/MigrateLandlordInvoiceCalculationMode.php, command app/Console/Commands/RecalculateInsuranceInvoice.php, command app/Console/Commands/RecalculateInsuranceProfit.php, command app/Console/Commands/RecalculateInvoiceItemOriginalWac.php, command app/Console/Commands/ResetTenantDatabase.php, controller app/Http/Controllers/Api/V1/Landlord/NotProductionController.php, controller app/Http/Controllers/Api/V1/NotProductionController.php, controller app/Http/Controllers/Api/V1/Pos/InvoicesController.php, controller app/Http/Controllers/Landlord/WalletInvoiceController.php
- app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php is reached from: job app/Jobs/Landlord/CreateTenantOrderJob.php
- app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php is reached from: controller app/Http/Controllers/Api/V1/Landlord/Customer/OrderRequestController.php, controller app/Http/Controllers/Api/V1/Landlord/Customer/OrderRequestItemController.php, controller app/Http/Controllers/Api/V1/Landlord/Customer/CustomerAddressController.php, controller app/Http/Controllers/Api/V1/Landlord/Customer/CustomerInsuranceCardController.php
- app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php is reached from: controller app/Http/Controllers/Api/V1/Landlord/Customer/OrderRequestController.php
- app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestService.php is reached from: controller app/Http/Controllers/Api/V1/Landlord/Customer/OrderRequestController.php, controller app/Http/Controllers/Api/V1/Landlord/Customer/CustomerAddressController.php, controller app/Http/Controllers/Api/V1/Landlord/Customer/CustomerInsuranceCardController.php
- app/Services/Tenant/BusinessServices/Cart/SimulateCartInsuranceService.php is reached from: controller app/Http/Controllers/Tenants/PosInsurance/CartController.php, controller app/Http/Controllers/Tenants/PosInsurance/CartItemController.php, controller app/Http/Controllers/Tenants/PosInsurance/CheckoutController.php, controller app/Http/Controllers/Tenants/PosInsurance/DraftController.php, controller app/Http/Controllers/Tenants/Pos/V1/POSController.php, job app/Jobs/Landlord/CreateTenantOrderJob.php
- app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php is reached from: controller app/Http/Controllers/Api/V1/Pos/InvoicesController.php, controller app/Http/Controllers/Api/V1/Pos/PosCartController.php, controller app/Http/Controllers/Api/V1/Pos/PosCartItemController.php, livewire app/Livewire/Forms/PosHandlerForm.php, controller app/Http/Controllers/Tenants/PosInsurance/CartController.php, controller app/Http/Controllers/Tenants/PosInsurance/CartItemController.php, controller app/Http/Controllers/Tenants/PosInsurance/CheckoutController.php, controller app/Http/Controllers/Tenants/Pos/V1/POSController.php, controller app/Http/Controllers/Tenants/PosInsurance/DraftController.php, job app/Jobs/Landlord/CreateTenantOrderJob.php
- app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php is reached from: controller app/Http/Controllers/Tenants/Pos/V1/POSController.php
- app/Services/Tenant/CrudServices/CustomersService.php is reached from: controller app/Http/Controllers/Api/V1/CustomersController.php, controller app/Http/Controllers/Landlord/Manage/CustomersController.php, controller app/Http/Controllers/Tenants/CustomersController.php, controller app/Http/Controllers/Tenants/PosInsurance/CartController.php, controller app/Http/Controllers/Tenants/PosInsurance/CustomerController.php, job app/Jobs/Tenant/CreateBulkAuditLogForCustomer.php, listener app/Listeners/Tenants/WalletInvoice/CreateWalletInvoice.php, livewire app/Livewire/Forms/AddressForm.php, livewire app/Livewire/Forms/CreateUpdateCustomerForm.php, livewire app/Livewire/Forms/PosHandlerForm.php
- app/Services/Tenant/CrudServices/InvoiceService.php is reached from: controller app/Http/Controllers/Api/V1/InvoiceReturn/InvoiceReturnController.php, controller app/Http/Controllers/Api/V1/NotProductionController.php, controller app/Http/Controllers/Api/V1/Pos/InvoicesController.php, controller app/Http/Controllers/Landlord/WalletInvoiceController.php, controller app/Http/Controllers/Tenants/Pos/V1/POSController.php, controller app/Http/Controllers/Tenants/PosInsurance/ScreenController.php, job app/Jobs/Tenant/SyncDocumentsToETA.php, listener app/Listeners/Tenants/Invoice/PerformInvoiceReturnIfCancelled.php, livewire app/Livewire/Forms/PosHandlerForm.php, livewire app/Livewire/InvoiceReturnHandler.php

## The diff, per file

Large files are cut short: for those you see their size and the list of changed places (hunk headers) only. You may
read any file in the worktree (the current directory) if you need more, but keep it short.

### app/Console/Commands/RetryCustomerOrderHandover.php (+34 -0)
```diff
diff --git a/app/Console/Commands/RetryCustomerOrderHandover.php b/app/Console/Commands/RetryCustomerOrderHandover.php
new file mode 100644
index 000000000..6a3341445
--- /dev/null
+++ b/app/Console/Commands/RetryCustomerOrderHandover.php
@@ -0,0 +1,34 @@
+<?php
+
+declare(strict_types=1);
+
+namespace App\Console\Commands;
+
+use App\Enum\OrderRequestStatus;
+use App\Jobs\Landlord\CreateTenantOrderJob;
+use App\Models\Landlord\OrderRequest;
+use Illuminate\Console\Command;
+use Symfony\Component\Console\Command\Command as CommandAlias;
+
+class RetryCustomerOrderHandover extends Command
+{
+    protected $signature = 'customer-order:handover';
+
+    protected $description = 'Retry pending customer order handovers';
+
+    public function handle(): int
+    {
+        $requests = OrderRequest::query()
+            ->where('status', OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value)
+            ->whereNull('tenant_invoice_id')
+            ->whereNull('handover_failed_at')
+            ->where('updated_at', '<=', now()->subMinutes(5))
+            ->pluck('id');
+
+        foreach ($requests as $requestId) {
+            CreateTenantOrderJob::dispatch($requestId);
+        }
+
+        return CommandAlias::SUCCESS;
+    }
+}
```

### app/Console/Kernel.php (+2 -0)
```diff
diff --git a/app/Console/Kernel.php b/app/Console/Kernel.php
index f5a3460fb..eac87103a 100644
--- a/app/Console/Kernel.php
+++ b/app/Console/Kernel.php
@@ -41,6 +41,8 @@ protected function schedule(Schedule $schedule): void
         $schedule->command('insurance-payouts:activate')->dailyAt('00:35')->withoutOverlapping()->onOneServer();
         $schedule->command('eta-e-invoices:scan')->everyFifteenMinutes()->withoutOverlapping()->onOneServer();
 
+        $schedule->command('customer-order:handover')->everyFiveMinutes()->withoutOverlapping()->onOneServer();
+
         // These already run once for every tenant on their own.
         $schedule->command('exports:clean')->daily();
         $schedule->command('product:expire')->monthlyOn();
```

### app/DataTransferObjects/Landlord/OrderRequests/UpdateOrderRequestDTO.php (+9 -0)
```diff
diff --git a/app/DataTransferObjects/Landlord/OrderRequests/UpdateOrderRequestDTO.php b/app/DataTransferObjects/Landlord/OrderRequests/UpdateOrderRequestDTO.php
index 45de7c64f..5b83c39c5 100644
--- a/app/DataTransferObjects/Landlord/OrderRequests/UpdateOrderRequestDTO.php
+++ b/app/DataTransferObjects/Landlord/OrderRequests/UpdateOrderRequestDTO.php
@@ -6,6 +6,7 @@
 
 use App\DataTransferObjects\BaseDTO;
 use App\Enum\OrderRequestStatus;
+use App\Enum\PaymentType;
 use Illuminate\Support\Arr;
 use Illuminate\Validation\Rule;
 
@@ -26,6 +27,8 @@ public function __construct(
         public readonly ?string $tenant_id = null,
         public readonly ?string $pharmacy_id = null,
         public readonly ?bool $is_chronic = null,
+        public readonly ?int $payment_type = null,
+        public readonly ?bool $is_delivery = null,
     ) {}
 
     /**
@@ -45,6 +48,8 @@ public static function fromArray(array $data): self
             tenant_id: Arr::get($data, 'tenant_id'),
             pharmacy_id: Arr::get($data, 'pharmacy_id'),
             is_chronic: isset($data['is_chronic']) ? filter_var($data['is_chronic'], FILTER_VALIDATE_BOOLEAN, FILTER_NULL_ON_FAILURE) : null,
+            payment_type: isset($data['payment_type']) ? (int) $data['payment_type'] : null,
+            is_delivery: isset($data['is_delivery']) ? filter_var($data['is_delivery'], FILTER_VALIDATE_BOOLEAN, FILTER_NULL_ON_FAILURE) : null,
         );
     }
 
@@ -65,6 +70,8 @@ public function toArray(): array
             'tenant_id' => $this->tenant_id,
             'pharmacy_id' => $this->pharmacy_id,
             'is_chronic' => $this->is_chronic,
+            'payment_type' => $this->payment_type,
+            'is_delivery' => $this->is_delivery,
         ];
     }
 
@@ -85,6 +92,8 @@ public static function rules(): array
             'tenant_id' => ['nullable', 'string'],
             'pharmacy_id' => ['nullable', 'ulid'],
             'is_chronic' => ['nullable', 'boolean'],
+            'payment_type' => ['nullable', Rule::enum(PaymentType::class)->only([PaymentType::CASH, PaymentType::VISA])],
+            'is_delivery' => ['nullable', 'boolean'],
         ];
     }
 }
```

### app/DataTransferObjects/Tenants/POSInvoice/CreatePOSInvoiceDTO.php (+6 -1)
```diff
diff --git a/app/DataTransferObjects/Tenants/POSInvoice/CreatePOSInvoiceDTO.php b/app/DataTransferObjects/Tenants/POSInvoice/CreatePOSInvoiceDTO.php
index 5a6558165..d7a1666d0 100644
--- a/app/DataTransferObjects/Tenants/POSInvoice/CreatePOSInvoiceDTO.php
+++ b/app/DataTransferObjects/Tenants/POSInvoice/CreatePOSInvoiceDTO.php
@@ -249,7 +249,12 @@ public static function rules(): array
             'discount' => 'nullable|numeric|min:0',
             'discount_type' => ['sometimes', Rule::in(DiscountType::values())],
             'paid_amount' => 'required|numeric',
-            'user_id' => 'required|string',
+            'user_id' => [
+                'nullable',
+                'string',
+                'required_unless:source,'.AppSources::RX_CONSUMER_APP->value,
+                'required_unless:status,'.InvoiceStatusEnum::DRAFT->value,
+            ],
             'customer_id' => 'nullable|string',
             'session_id' => 'required|string',
             'pharmacy_id' => 'required|string',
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

### app/Http/Requests/Api/V1/Customer/SubmitOrderRequestRequest.php (+2 -0)
```diff
diff --git a/app/Http/Requests/Api/V1/Customer/SubmitOrderRequestRequest.php b/app/Http/Requests/Api/V1/Customer/SubmitOrderRequestRequest.php
index bae7fc7c4..8e6fee98b 100644
--- a/app/Http/Requests/Api/V1/Customer/SubmitOrderRequestRequest.php
+++ b/app/Http/Requests/Api/V1/Customer/SubmitOrderRequestRequest.php
@@ -31,6 +31,8 @@ public function rules(): array
                 'location_id',
                 'customer_insurance_card_id',
                 'is_chronic',
+                'payment_type',
+                'is_delivery',
             ]),
             'pharmacy_id' => ['required', 'ulid'],
         ];
```

### app/Http/Requests/Api/V1/Customer/UpdateOrderRequestRequest.php (+2 -0)
```diff
diff --git a/app/Http/Requests/Api/V1/Customer/UpdateOrderRequestRequest.php b/app/Http/Requests/Api/V1/Customer/UpdateOrderRequestRequest.php
index be9c4a5da..5959ec3ba 100644
--- a/app/Http/Requests/Api/V1/Customer/UpdateOrderRequestRequest.php
+++ b/app/Http/Requests/Api/V1/Customer/UpdateOrderRequestRequest.php
@@ -32,6 +32,8 @@ public function rules(): array
                 'customer_insurance_card_id',
                 'pharmacy_id',
                 'is_chronic',
+                'payment_type',
+                'is_delivery',
             ]),
         ];
     }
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

### app/Http/Resources/Landlord/Api/V1/OrderRequestResource.php (+2 -0)
```diff
diff --git a/app/Http/Resources/Landlord/Api/V1/OrderRequestResource.php b/app/Http/Resources/Landlord/Api/V1/OrderRequestResource.php
index d975283a4..6ce074615 100644
--- a/app/Http/Resources/Landlord/Api/V1/OrderRequestResource.php
+++ b/app/Http/Resources/Landlord/Api/V1/OrderRequestResource.php
@@ -39,6 +39,8 @@ public function toArray(Request $request): array
             'tenant_id' => $orderRequest->tenant_id,
             'pharmacy_id' => $orderRequest->pharmacy_id,
             'is_chronic' => (bool) $orderRequest->is_chronic,
+            'payment_type' => $orderRequest->payment_type,
+            'is_delivery' => $orderRequest->is_delivery,
             'items' => OrderRequestItemResource::collection($this->whenLoaded('items')),
             'totals' => [
                 'subtotal' => (float) $orderRequest->subtotal,
```

### app/Jobs/Landlord/CreateTenantOrderJob.php (+67 -0)
```diff
diff --git a/app/Jobs/Landlord/CreateTenantOrderJob.php b/app/Jobs/Landlord/CreateTenantOrderJob.php
new file mode 100644
index 000000000..09a74c57e
--- /dev/null
+++ b/app/Jobs/Landlord/CreateTenantOrderJob.php
@@ -0,0 +1,67 @@
+<?php
+
+declare(strict_types=1);
+
+namespace App\Jobs\Landlord;
+
+use App\Models\Landlord\OrderRequest;
+use App\Services\Landlord\BusinessServices\Customer\Order\CreateTenantOrderService;
+use Illuminate\Bus\Queueable;
+use Illuminate\Contracts\Queue\ShouldBeUnique;
+use Illuminate\Contracts\Queue\ShouldQueue;
+use Illuminate\Foundation\Bus\Dispatchable;
+use Illuminate\Queue\InteractsWithQueue;
+use Spatie\Multitenancy\Jobs\NotTenantAware;
+use Throwable;
+
+/** Delivers a confirmed order request to its pharmacy. */
+class CreateTenantOrderJob implements NotTenantAware, ShouldBeUnique, ShouldQueue
+{
+    use Dispatchable, InteractsWithQueue, Queueable;
+
+    public int $tries = 5;
+
+    public function __construct(public readonly string $orderRequestId)
+    {
+        $this->onQueue('sync');
+    }
+
+    public function uniqueId(): string
+    {
+        return $this->orderRequestId;
+    }
+
+    /** Retry transient tenant failures with increasing delays. */
+    public function backoff(): array
+    {
+        return [10, 60, 300, 900];
+    }
+
+    /** Save the pharmacy draft and link it to the request. */
+    public function handle(CreateTenantOrderService $service): void
+    {
+        try {
+            $service->handle($this->orderRequestId);
+        } catch (\UnexpectedValueException $exception) {
+            $this->recordFailure($exception);
+            $this->fail($exception);
+        }
+    }
+
+    /** Log the source identifier after retries are exhausted. */
+    public function failed(Throwable $exception): void
+    {
+        $this->recordFailure($exception);
+        logger()->error(sprintf('%s: %s on file %s line %s', __METHOD__, $exception->getMessage(), $exception->getFile(), $exception->getLine()), [
+            'order_request_id' => $this->orderRequestId,
+        ]);
+    }
+
+    private function recordFailure(Throwable $exception): void
+    {
+        OrderRequest::query()->whereKey($this->orderRequestId)->update([
+            'handover_failed_at' => now(),
+            'handover_failure_reason' => $exception->getMessage(),
+        ]);
+    }
+}
```

### app/Models/Landlord/OrderRequest.php (+7 -0)
```diff
diff --git a/app/Models/Landlord/OrderRequest.php b/app/Models/Landlord/OrderRequest.php
index 3d79cac67..61f3dd06a 100644
--- a/app/Models/Landlord/OrderRequest.php
+++ b/app/Models/Landlord/OrderRequest.php
@@ -10,6 +10,9 @@
 
 /**
  * Customer order request stored in the landlord database.
+ *
+ * @property int|null $payment_type
+ * @property bool|null $is_delivery
  */
 class OrderRequest extends BaseLandlordUlidModel
 {
@@ -27,6 +30,8 @@ class OrderRequest extends BaseLandlordUlidModel
         'delivery_fees',
         'grand_total',
         'is_chronic',
+        'payment_type',
+        'is_delivery',
     ];
 
     protected $casts = [
@@ -36,6 +41,8 @@ class OrderRequest extends BaseLandlordUlidModel
         'delivery_fees' => 'integer',
         'grand_total' => 'decimal:2',
         'is_chronic' => 'boolean',
+        'payment_type' => 'integer',
+        'is_delivery' => 'boolean',
     ];
 
     /**
```

### app/Models/Tenant/Invoice.php (+1 -0)
```diff
diff --git a/app/Models/Tenant/Invoice.php b/app/Models/Tenant/Invoice.php
index 78f996a8c..c24e1c50f 100644
--- a/app/Models/Tenant/Invoice.php
+++ b/app/Models/Tenant/Invoice.php
@@ -69,6 +69,7 @@ class Invoice extends BaseTenantUlidModel implements Auditable, HasMedia
         'claim_form',
         'status',
         'session_id',
+        'landlord_order_request_id',
         'collected_at',
         'beneficiary_co_payment',
         'is_chronic', // ✅ added boolean field (acute/chronic)
```

### app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php (+182 -0)
```diff
diff --git a/app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php b/app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php
new file mode 100644
index 000000000..2e431942d
--- /dev/null
+++ b/app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php
@@ -0,0 +1,182 @@
+<?php
+
+declare(strict_types=1);
+
+namespace App\Services\Landlord\BusinessServices\Customer\Order;
+
+use App\DataTransferObjects\Tenants\CartItem\CreateCartItemDTO;
+use App\DataTransferObjects\Tenants\Customer\CreateCustomerDTO;
+use App\DataTransferObjects\Tenants\POSInvoice\CreatePOSInvoiceDTO;
+use App\Enum\AppSources;
+use App\Enum\InvoiceType;
+use App\Enum\OrderRequestStatus;
+use App\Enum\PaymentType;
+use App\Models\Landlord\OrderRequest;
+use App\Models\Tenant\Cart;
+use App\Models\Tenant\Customer;
+use App\Models\Tenant\InsuranceCompany;
+use App\Models\Tenant\Invoice;
+use App\Models\Tenant\Scopes\BelongsToPharmacyScope;
+use App\Services\Landlord\CrudServices\OrderRequestService;
+use App\Services\Tenant\BusinessServices\Cart\AddItemToCartService;
+use App\Services\Tenant\BusinessServices\POSInvoice\SaveInsuranceCartDraftService;
+use App\Services\Tenant\CrudServices\CartService;
+use App\Services\Tenant\CrudServices\CustomersService;
+use App\Services\Tenant\CrudServices\InsuranceCompanyService;
+use App\Services\Tenant\CrudServices\InvoiceService;
+use Illuminate\Database\UniqueConstraintViolationException;
+use Illuminate\Support\Facades\DB;
+use Illuminate\Support\Str;
+use LogicException;
+use UnexpectedValueException;
+
+class CreateTenantOrderService
+{
+    public function __construct(
+        private readonly OrderRequestService $requests,
+        private readonly CustomersService $customers,
+        private readonly CartService $carts,
+        private readonly InvoiceService $invoices,
+        private readonly InsuranceCompanyService $insuranceCompanies,
+        private readonly AddItemToCartService $addItemToCart,
+        private readonly SaveInsuranceCartDraftService $saveDraft,
+    ) {}
+
+    public function handle(string $requestId): void
+    {
+        inLandlordContext(function () use ($requestId): void {
+            /** @var OrderRequest $request */
+            $request = $this->requests->getQuery()->findOrFail($requestId);
+            if ($request->tenant_invoice_id !== null) {
+                return;
+            }
+
+            $request->load([
+                'tenant', 'pharmacy', 'customer', 'insuranceCard',
+                'items.product' => fn ($query) => $query->withTrashed(),
+                'items.product.item' => fn ($query) => $query->withTrashed(),
+            ]);
+            $tenant = $request->tenant;
+            try {
+                $invoiceId = $tenant->execute(function () use ($request): ?string {
+                    try {
+                        return DB::connection('tenant')->transaction(function () use ($request): ?string {
+                            $existing = $this->invoices->getQuery()->where('landlord_order_request_id', $request->id)->useWritePdo()->value('id');
+                            if ($existing !== null || $request->status !== OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE) {
+                                return $existing;
+                            }
+
+                            return $this->createDraft($request)->id;
+                        });
+                    } catch (UniqueConstraintViolationException $exception) {
+                        return $this->invoices->getQuery()->where('landlord_order_request_id', $request->id)->useWritePdo()->value('id') ?? throw $exception;
+                    }
+                });
+            } finally {
+                $tenant->forgetCurrent();
+            }
+
+            if ($invoiceId !== null) {
+                DB::connection('landlord')->transaction(function () use ($requestId, $invoiceId): void {
+                    /** @var OrderRequest $request */
+                    $request = $this->requests->getQuery()->lockForUpdate()->findOrFail($requestId);
+                    if ($request->tenant_invoice_id !== null && $request->tenant_invoice_id !== $invoiceId) {
+                        throw new LogicException('Order request points to a different invoice.');
+                    }
+                    $request->update(['tenant_invoice_id' => $invoiceId]);
+                });
+            }
+        });
+    }
+
+    private function createDraft(OrderRequest $request): Invoice
+    {
+        if ($request->payment_type === null || ! in_array((int) $request->payment_type, [PaymentType::CASH->value, PaymentType::VISA->value], true)) {
+            throw new UnexpectedValueException('Invalid customer order payment type.');
+        }
+        if (! $request->insuranceCard || ! $request->pharmacy?->tenant_pharmacy_id) {
+            throw new UnexpectedValueException('Customer order insurance card or pharmacy mapping is missing.');
+        }
+        foreach ($request->items as $line) {
+            if (! $line->product?->item || $line->product->item->trashed() || ! $line->product->packaging_id || (float) $line->quantity !== floor((float) $line->quantity)) {
+                throw new UnexpectedValueException('Customer order item cannot be mapped to a whole pack.');
+            }
+        }
+        $pharmacyId = $request->pharmacy->tenant_pharmacy_id;
+        /** @var Customer $customer */
+        $customer = $this->customers->getQuery(['phone_number' => $request->customer->phone_number])
+            ->withoutGlobalScope(BelongsToPharmacyScope::class)
+            ->where('name', $request->customer->name)
+            ->when(currentTenant()->separate_customers, fn ($query) => $query->where('pharmacy_id', $pharmacyId))
+            ->lockForUpdate()
+            ->first()
+            ?? $this->customers->create(new CreateCustomerDTO(
+                name: $request->customer->name,
+                phone_number: $request->customer->phone_number,
+                pharmacy_id: $pharmacyId,
+            ));
+        /** @var InsuranceCompany|null $company */
+        $company = $this->insuranceCompanies->getQuery(['template_insurance_company_id' => $request->insurance_company_id])->first();
+        if (! $company) {
+            throw new UnexpectedValueException('Customer order insurance company cannot be mapped.');
+        }
+        $contribution = $company->insurancePaymentContributions()
+            ->where('template_insurance_payment_contribution_id', $request->insuranceCard->contribution_id)
+            ->with('insurancePaymentType')->first();
+        if (! $contribution || ! $contribution->insurancePaymentType) {
+            throw new UnexpectedValueException('Customer order insurance contribution cannot be mapped.');
+        }
+        $sessionId = (string) Str::ulid();
+        /** @var Cart $cart */
+        $cart = $this->carts->getQuery()->firstOrCreate(['session_id' => $sessionId], [
+            'pharmacy_id' => $pharmacyId,
+            'customer_id' => $customer->id,
+            'insurance_contribution_id' => $contribution->id,
+            'delivery_fees' => $request->delivery_fees,
+        ]);
+
+        foreach ($request->items as $line) {
+            $product = $line->product;
+            $cartItem = $this->addItemToCart->addNewItem(new CreateCartItemDTO(
+                name: $product->item->name,
+                price: (float) $line->unit_price,
+                item_landlord_id: $product->item->id,
+                selected_unit_id: $product->packaging_id,
+                cart_id: $cart->id,
+                sub_total: null,
+                grand_total: null,
+                quantity: (int) $line->quantity,
+            ));
+            $cartItem->forceFill(['pharmacy_id' => $pharmacyId])->save();
+        }
+
+        $limits = collect($company->copay_ceiling_limit)->filter('is_numeric');
+        $invoice = $this->saveDraft->handle($cart->refresh(), new CreatePOSInvoiceDTO(
+            user_id: null,
+            customer_id: $customer->id,
+            session_id: $sessionId,
+            pharmacy_id: $pharmacyId,
+            payment_type: $request->payment_type,
+            discount_type: $cart->discount_type === null ? null : (string) $cart->discount_type,
+            is_home_delivery: $request->is_delivery,
+            delivery_fees: (float) $request->delivery_fees,
+            insurance_number: $request->insuranceCard->policy_number,
+            insurance_co_payment: (float) $contribution->percentage,
+            insurance_company_id: $company->id,
+            is_insurance: true,
+            insurance_payment_type: $contribution->insurancePaymentType->type,
+            insurance_contribution_id: $contribution->id,
+            is_chronic: $request->is_chronic,
+            source: AppSources::RX_CONSUMER_APP->value,
+            copay_ceiling_limit: $limits->isEmpty() ? null : (float) $limits->max(),
+            type: InvoiceType::INSURANCE->value,
+        ), copayCeilingPicked: true);
+        $invoice->update(['landlord_order_request_id' => $request->id]);
+
+        if (round((float) $invoice->sub_total, 2) !== (float) $request->subtotal || round((float) $invoice->grand_total, 2) !== (float) $request->grand_total) {
+            throw new LogicException("Draft invoice totals differ from confirmed order request {$request->id}.");
+        }
+
+        return $invoice;
+    }
+}
```

### app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php (+3 -1)
```diff
diff --git a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php
index 4e01ad866..83d98d626 100644
--- a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php
+++ b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php
@@ -70,6 +70,7 @@ public function handle(
         ?Collection $products = null,
         ?array $overrideCategoryIds = null,
         bool $isSubmission = false,
+        ?bool $isDelivery = null,
     ): UpdateOrderRequestDTO {
         if ($pharmacyId === null) {
             $availableItems = $this->availableCatalogItems($items);
@@ -195,7 +196,8 @@ public function handle(
             categoryRates: $categoryRates,
             insurancePaymentType: (int) $card->contribution->insurancePaymentType->type,
         );
-        $totals = $this->calculateTotalsService->handle($availableItems, (float) $card->contribution->percentage, $availableItems->isEmpty() ? 0 : (float) $fee->shipping_cost, $coPayment);
+        $deliveryFees = $availableItems->isEmpty() || ($isDelivery ?? $orderRequest->is_delivery) === false ? 0 : (float) $fee->shipping_cost;
+        $totals = $this->calculateTotalsService->handle($availableItems, (float) $card->contribution->percentage, $deliveryFees, $coPayment);
         $totals->validate();
 
         return UpdateOrderRequestDTO::fromArray([...$totals->toArray(), 'tenant_id' => $pharmacy->tenant_id, 'pharmacy_id' => $pharmacy->id, 'is_chronic' => $orderRequest->is_chronic]);
```

### app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php (+15 -3)
```diff
diff --git a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php
index 4ce0a6c18..9f0a9adae 100644
--- a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php
+++ b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php
@@ -6,12 +6,15 @@
 
 use App\DataTransferObjects\Landlord\OrderRequests\UpdateOrderRequestDTO;
 use App\Enum\OrderRequestStatus;
+use App\Jobs\Landlord\CreateTenantOrderJob;
 use App\Models\Landlord\Customer;
 use App\Models\Landlord\OrderRequest;
 use App\Models\Landlord\Pharmacy;
 use App\Services\BaseService;
 use App\Services\Landlord\CrudServices\PharmacyService;
+use Illuminate\Support\Facades\DB;
 use Illuminate\Validation\ValidationException;
+use Throwable;
 
 /**
  * Submits a populated order request to an active pharmacy for acceptance.
@@ -28,14 +31,23 @@ public function __construct(
      */
     public function handle(Customer $customer, UpdateOrderRequestDTO $dto, OrderRequest $orderRequest): OrderRequest
     {
-        $pharmacy = $dto->pharmacy_id === null ? null : $this->pharmacyService->firstById($dto->pharmacy_id, columns: ['id', 'tenant_id', 'is_active']);
+        $pharmacy = $dto->pharmacy_id === null ? null : $this->pharmacyService->firstById($dto->pharmacy_id, columns: ['id', 'tenant_id', 'tenant_pharmacy_id', 'is_active']);
 
-        if (! $pharmacy instanceof Pharmacy || ! $pharmacy->is_active) {
+        if (! $pharmacy instanceof Pharmacy || ! $pharmacy->is_active || $pharmacy->tenant_pharmacy_id === null) {
             throw ValidationException::withMessages(['pharmacy_id' => [__('app.order_requests.pharmacy_unavailable')]]);
         }
 
         $submission = UpdateOrderRequestDTO::fromArray([...$dto->toArray(), 'tenant_id' => $pharmacy->tenant_id, 'pharmacy_id' => $pharmacy->id, 'status' => OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value]);
 
-        return $this->updateOrderRequestService->handle($customer, $submission, $orderRequest);
+        $updated = $this->updateOrderRequestService->handle($customer, $submission, $orderRequest);
+        DB::connection('landlord')->afterCommit(function () use ($updated): void {
+            try {
+                CreateTenantOrderJob::dispatch($updated->id);
+            } catch (Throwable $exception) {
+                logger()->error(sprintf('%s: %s on file %s line %s', __METHOD__, $exception->getMessage(), $exception->getFile(), $exception->getLine()), ['order_request_id' => $updated->id, 'tenant_id' => $updated->tenant_id]);
+            }
+        });
+
+        return $updated;
     }
 }
```

### app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestService.php (+14 -0)
```diff
diff --git a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestService.php b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestService.php
index e4d493223..72741f6d9 100644
--- a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestService.php
+++ b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestService.php
@@ -105,6 +105,7 @@ private function updateCheckout(OrderRequest $locked, UpdateOrderRequestDTO $dto
             productMasterfileIdsToPrice: $dto->pharmacy_id === null ? [] : null,
             products: $products,
             isSubmission: $dto->status === OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value,
+            isDelivery: $dto->is_delivery ?? $locked->is_delivery,
         );
         $totals->validate();
         $this->orderRequestItemService->updatePrices($items);
@@ -120,6 +121,8 @@ private function updateCheckout(OrderRequest $locked, UpdateOrderRequestDTO $dto
             'pharmacy_id' => $totals->pharmacy_id,
             'status' => $dto->status,
             'is_chronic' => $dto->is_chronic ?? $locked->is_chronic,
+            'payment_type' => $dto->payment_type ?? $locked->payment_type,
+            'is_delivery' => $dto->is_delivery ?? $locked->is_delivery,
         ]);
         $this->orderRequestService->update($locked, $update);
     }
@@ -156,6 +159,17 @@ private function validateBeforeUpdate(Customer $customer, UpdateOrderRequestDTO
             throw ValidationException::withMessages(['order_request' => [__('app.order_requests.empty_request')]]);
         }
 
+        if ($dto->status === OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value) {
+            if ($items->contains(static fn (OrderRequestItem $item): bool => (float) $item->quantity !== floor((float) $item->quantity))) {
+                throw ValidationException::withMessages(['quantity' => [__('app.order_requests.whole_quantity_required')]]);
+            }
+
+            Validator::validate([
+                'payment_type' => $dto->payment_type ?? $orderRequest->payment_type,
+                'is_delivery' => $dto->is_delivery ?? $orderRequest->is_delivery,
+            ], ['payment_type' => ['required'], 'is_delivery' => ['required', 'boolean']]);
+        }
+
         if (! $locationIsDeliverable) {
             throw ValidationException::withMessages(['location_id' => [__('app.order_requests.invalid_delivery_location')]]);
         }
```

### app/Services/Tenant/BusinessServices/Cart/SimulateCartInsuranceService.php (+2 -2)
```diff
diff --git a/app/Services/Tenant/BusinessServices/Cart/SimulateCartInsuranceService.php b/app/Services/Tenant/BusinessServices/Cart/SimulateCartInsuranceService.php
index 0d0a170f8..714454c55 100644
--- a/app/Services/Tenant/BusinessServices/Cart/SimulateCartInsuranceService.php
+++ b/app/Services/Tenant/BusinessServices/Cart/SimulateCartInsuranceService.php
@@ -40,10 +40,10 @@ public function handle(
         $insurance_sub_total_limit = max(0, min($insurance_sub_total_limit, $cart->sub_total));
 
         $createInvoiceDTO = new CreatePOSInvoiceDTO(
-            user_id: auth()->user()->id,
+            user_id: auth()->user()?->id,
             customer_id: $cart->customer_id,
             session_id: $cart->session_id,
-            pharmacy_id: auth()->user()->pharmacy_id,
+            pharmacy_id: auth()->user()?->pharmacy_id ?? $cart->pharmacy_id,
             payment_type: PaymentType::CASH->value,
             discount_type: $cart->discount_type,
             discount: $cart->discount,
```

### app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php (+3 -5)
```diff
diff --git a/app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php b/app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php
index a861492f8..af198e3e8 100755
--- a/app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php
+++ b/app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php
@@ -241,7 +241,7 @@ private function calculateGrandTotalIfNeeded(CreatePOSInvoiceDTO $dto, $cart)
 
     private function setDtoValues(CreatePOSInvoiceDTO $dto, $cart, $orderSource, $paymentProvider): void
     {
-        $dto->invoice_number = $this->getMaxInvoiceNumber() + 1;
+        $dto->invoice_number = $this->getMaxInvoiceNumber($dto->pharmacy_id) + 1;
         $dto->sub_total = $cart->sub_total;
         $dto->discount = $cart->discount;
         $dto->discount_type = $cart->discount_type;
@@ -701,11 +701,9 @@ private function getCartItemsTotalQuantity(Cart $cart): array
         return $itemsQuantity;
     }
 
-    private function getMaxInvoiceNumber(): int
+    private function getMaxInvoiceNumber(string $pharmacyId): int
     {
-        $last_row = $this->invoice->query()->max('invoice_number');
-
-        return $last_row ?? 0;
+        return (int) $this->invoice->query()->where('pharmacy_id', $pharmacyId)->max('invoice_number');
     }
 
     public function simulateInvoiceForInsuranceMode(CreatePOSInvoiceDTO $createPOSInvoiceDTO)
```

### app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php (+2 -1)
```diff
diff --git a/app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php b/app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php
index 0b304f5b9..c7fae0f32 100755
--- a/app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php
+++ b/app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php
@@ -3,6 +3,7 @@
 namespace App\Services\Tenant\BusinessServices\POSInvoice;
 
 use App\DataTransferObjects\Tenants\POSInvoice\CreatePOSInvoiceDTO;
+use App\Enum\AppSources;
 use App\Enum\DiscountType;
 use App\Enum\InvoiceStatusEnum;
 use App\Enum\InvoiceType;
@@ -140,7 +141,7 @@ private function checkoutInsuranceDraft(Invoice $invoice, bool $should_create_tr
         $this->checkoutInsuranceCartService->handle(
             cart: $cart,
             createInvoiceDTO: new CreatePOSInvoiceDTO(
-                user_id: $invoice->user_id,
+                user_id: $invoice->user_id ?? ((int) $invoice->source === AppSources::RX_CONSUMER_APP->value ? auth('tenant')->id() : null),
                 customer_id: $cart->customer_id ?? $invoice->customer_id,
                 session_id: $invoice->session_id,
                 pharmacy_id: $invoice->pharmacy_id,
```

### app/Services/Tenant/CrudServices/CustomersService.php (+26 -24)
```diff
diff --git a/app/Services/Tenant/CrudServices/CustomersService.php b/app/Services/Tenant/CrudServices/CustomersService.php
index 56c58b90b..e2ba37cdc 100755
--- a/app/Services/Tenant/CrudServices/CustomersService.php
+++ b/app/Services/Tenant/CrudServices/CustomersService.php
@@ -22,6 +22,7 @@
 use Illuminate\Database\Eloquent\Model;
 use Illuminate\Database\Eloquent\Relations\MorphOne;
 use Illuminate\Support\Arr;
+use Illuminate\Support\Facades\DB;
 use Illuminate\Support\Facades\Validator;
 use Illuminate\Support\Str;
 use Illuminate\Validation\Rule;
@@ -92,25 +93,28 @@ public function cursorPaginate(array $filters = [], array $withRelation = []): C
      */
     public function create(CreateCustomerDTO $dto): Customer
     {
-        if (is_null($dto->code)) {
-            $max_code = $this->getMaxCode(pharmacy_id: $dto->pharmacy_id);
-            $dto->code = $max_code;
-        }
-        $this->validateBeforeCreate($dto);
-
-        if (! is_null($dto->id)) {
-            // accept ulid from desktop instead of web ulid
-            $data = $dto->toArray();
-            $customer = new Customer($data);
-            $customer->id = $dto->id; // force assign
-            $customer->save();
-        } else {
-            $customer = $this->getQuery()->create($dto->toArray());
-        }
-
-        //  event(new CustomerCreated(customer: $customer));
-
-        return $customer;
+        return DB::connection('tenant')->transaction(function () use ($dto): Customer {
+            if (is_null($dto->code)) {
+                $max_code = $this->getMaxCode(pharmacy_id: $dto->pharmacy_id);
+                $dto->code = $max_code;
+            }
+            $this->validateBeforeCreate($dto);
+
+            if (! is_null($dto->id)) {
+                // accept ulid from desktop instead of web ulid
+                $data = $dto->toArray();
+                $customer = new Customer($data);
+                $customer->id = $dto->id; // force assign
+                $customer->save();
+            } else {
+                $customer = $this->getQuery()->create($dto->toArray());
+            }
+
+            //  event(new CustomerCreated(customer: $customer));
+
+            /** @var Customer $customer */
+            return $customer;
+        });
     }
 
     /**
@@ -150,14 +154,12 @@ private function validateBeforeCreate(CreateCustomerDTO $dto): void
     {
         $dto->validate();
         Validator::validate($dto->toArray(), [
-            'phone_number' => Rule::unique('tenant.customers', 'phone_number'),
             'code' => [
                 Rule::unique('tenant.customers')->where(function ($query) use ($dto) {
                     return $query->where('pharmacy_id', $dto->pharmacy_id ?? auth()->user()->pharmacy_id);
                 }),
             ],
         ], [
-            'phone_number.unique' => __('app.customers.phone_number_already_exists'),
             'code.unique' => __('app.customers.code_already_exists'),
         ]);
     }
@@ -169,14 +171,12 @@ private function validateBeforeUpdate(Customer $customer, CreateCustomerDTO $dto
     {
         $dto->validate();
         Validator::validate($dto->toArray(), [
-            'phone_number' => Rule::unique('tenant.customers', 'phone_number')->ignore($customer->id),
             'code' => [
                 Rule::unique('tenant.customers')->where(function ($query) use ($dto) {
                     return $query->where('pharmacy_id', $dto->pharmacy_id ?? auth()->user()->pharmacy_id);
                 })->ignore($customer->id),
             ],
         ], [
-            'phone_number.unique' => __('app.customers.phone_number_already_exists'),
             'code.unique' => __('app.customers.code_already_exists'),
         ]);
     }
@@ -225,7 +225,9 @@ public function getMaxCode(?string $pharmacy_id = null)
             $filters = [];
         }
 
-        return $this->getQuery($filters)->max('code') + 1;
+        return $this->getQuery($filters)
+            ->when(DB::connection('tenant')->transactionLevel() > 0, fn (Builder $query) => $query->lockForUpdate())
+            ->max('code') + 1;
     }
 
     /**
```

### app/Services/Tenant/CrudServices/InvoiceService.php (+4 -0)
```diff
diff --git a/app/Services/Tenant/CrudServices/InvoiceService.php b/app/Services/Tenant/CrudServices/InvoiceService.php
index 9a239cb43..479ba56f3 100755
--- a/app/Services/Tenant/CrudServices/InvoiceService.php
+++ b/app/Services/Tenant/CrudServices/InvoiceService.php
@@ -4,6 +4,7 @@
 
 use App\DataTransferObjects\Tenants\InvoiceReturn\PrepareInvoiceReturnDTO;
 use App\DataTransferObjects\Tenants\POSInvoice\CreatePOSInvoiceDTO;
+use App\Enum\AppSources;
 use App\Enum\InvoiceStatusEnum;
 use App\Enum\ItemActivityType;
 use App\Enum\PaymentStatusEnum;
@@ -231,6 +232,9 @@ public function create(CreatePOSInvoiceDTO $createPOSInvoiceDTO, ?Invoice $exist
         // Check if record exists
         if (! is_null($existingInvoice)) {
             unset($data['invoice_number']); // ❌ skip updating invoice_number
+            if ((int) $existingInvoice->source === AppSources::RX_CONSUMER_APP->value) {
+                unset($data['source']);
+            }
 
             // Empty values are filtered out above, so a field the cashier cleared after saving the draft (order source, courier, card details, notes) or a collected date a draft shouldn't have has to be written back explicitly.
             $data = [...$data, ...Arr::only($createPOSInvoiceDTO->toArray(), ['courier_id', 'order_source_id', 'external_order_number', 'payment_provider_id', 'payment_transaction_number', 'payment_card_last_four_digits', 'notes', 'collected_at'])];
```

### composer.lock (+138 -138)
```diff
(diff of 784 lines cut: 50 changed places; the first 100 lines, then the hunk headers)
diff --git a/composer.lock b/composer.lock
index cd13f79ae..097e03080 100644
--- a/composer.lock
+++ b/composer.lock
@@ -8,16 +8,16 @@
     "packages": [
         {
             "name": "anourvalar/eloquent-serialize",
-            "version": "1.3.12",
+            "version": "1.3.13",
             "source": {
                 "type": "git",
                 "url": "https://github.com/AnourValar/eloquent-serialize.git",
-                "reference": "eb46e698efe7e20c311f1f93830111fcdcdabd96"
+                "reference": "b480e14806d7628f7de714a0ec995f087d6ab27e"
             },
             "dist": {
                 "type": "zip",
-                "url": "https://api.github.com/repos/AnourValar/eloquent-serialize/zipball/eb46e698efe7e20c311f1f93830111fcdcdabd96",
-                "reference": "eb46e698efe7e20c311f1f93830111fcdcdabd96",
+                "url": "https://api.github.com/repos/AnourValar/eloquent-serialize/zipball/b480e14806d7628f7de714a0ec995f087d6ab27e",
+                "reference": "b480e14806d7628f7de714a0ec995f087d6ab27e",
                 "shasum": ""
             },
             "require": {
@@ -67,10 +67,10 @@
             ],
             "support": {
                 "issues": "https://github.com/AnourValar/eloquent-serialize/issues",
-                "source": "https://github.com/AnourValar/eloquent-serialize/tree/1.3.12"
+                "source": "https://github.com/AnourValar/eloquent-serialize/tree/1.3.13"
             },
-            "time": "2026-09-13T06:25:37+00:00",
-            "published-time": "2026-09-13T06:26:57+00:00"
+            "time": "2026-12-11T07:40:49+00:00",
+            "published-time": "2026-12-11T07:41:57+00:00"
         },
         {
             "name": "apavliukov/laravel-email-smtp-validation",
@@ -195,16 +195,16 @@
         },
         {
             "name": "aws/aws-sdk-php",
-            "version": "3.412.1",
+            "version": "3.413.2",
             "source": {
                 "type": "git",
                 "url": "https://github.com/aws/aws-sdk-php.git",
-                "reference": "e9fbd996791ec73d336abbbeb5e1117e8a5b241b"
+                "reference": "3591cb25c39d7092278e232a7c16fd195efdee5a"
             },
             "dist": {
                 "type": "zip",
-                "url": "https://api.github.com/repos/aws/aws-sdk-php/zipball/e9fbd996791ec73d336abbbeb5e1117e8a5b241b",
-                "reference": "e9fbd996791ec73d336abbbeb5e1117e8a5b241b",
+                "url": "https://api.github.com/repos/aws/aws-sdk-php/zipball/3591cb25c39d7092278e232a7c16fd195efdee5a",
+                "reference": "3591cb25c39d7092278e232a7c16fd195efdee5a",
                 "shasum": ""
             },
             "require": {
@@ -286,10 +286,10 @@
             "support": {
                 "forum": "https://github.com/aws/aws-sdk-php/discussions",
                 "issues": "https://github.com/aws/aws-sdk-php/issues",
-                "source": "https://github.com/aws/aws-sdk-php/tree/3.412.1"
+                "source": "https://github.com/aws/aws-sdk-php/tree/3.413.2"
             },
-            "time": "2026-12-07T19:05:27+00:00",
-            "published-time": "2026-12-07T19:13:13+00:00"
+            "time": "2026-12-10T19:04:36+00:00",
+            "published-time": "2026-12-10T19:12:10+00:00"
         },
         {
             "name": "bacon/bacon-qr-code",
@@ -2069,7 +2069,7 @@
         },
         {
             "name": "filament/actions",
-            "version": "v3.3.61",
+            "version": "v3.3.62",
             "source": {
                 "type": "git",
                 "url": "https://github.com/filamentphp/actions.git",
@@ -2119,20 +2119,20 @@
                 "source": "https://github.com/filamentphp/filament"
             },
             "time": "2026-11-28T21:45:03+00:00",
-            "published-time": "2026-12-06T12:47:41+00:00"
+            "published-time": "2026-12-12T12:59:21+00:00"
         },
         {
             "name": "filament/filament",
-            "version": "v3.3.61",
+            "version": "v3.3.62",
             "source": {
                 "type": "git",
                 "url": "https://github.com/filamentphp/panels.git",
-                "reference": "2831dda8f9c0b73d65d2e822cbabf295442f31b7"
+                "reference": "751f805ad8ef480002b103c314c3ddf6c308f7a8"
             },
...
@@ -8,16 +8,16 @@
@@ -67,10 +67,10 @@
@@ -195,16 +195,16 @@
@@ -286,10 +286,10 @@
@@ -2069,7 +2069,7 @@
@@ -2119,20 +2119,20 @@
@@ -2185,21 +2185,21 @@
@@ -2242,12 +2242,12 @@
@@ -2295,11 +2295,11 @@
@@ -2348,11 +2348,11 @@
@@ -2408,11 +2408,11 @@
@@ -2461,11 +2461,11 @@
@@ -2506,20 +2506,20 @@
@@ -2528,7 +2528,7 @@
@@ -2578,10 +2578,10 @@
@@ -2820,16 +2820,16 @@
@@ -2858,23 +2858,23 @@
@@ -2890,7 +2890,7 @@
@@ -2899,7 +2899,7 @@
@@ -2929,10 +2929,10 @@
@@ -3254,16 +3254,16 @@
@@ -3292,10 +3292,10 @@
@@ -3407,16 +3407,16 @@
@@ -3435,7 +3435,7 @@
@@ -3515,7 +3515,7 @@
@@ -3531,8 +3531,8 @@
@@ -5212,16 +5212,16 @@
@@ -5315,8 +5315,8 @@
@@ -6349,16 +6349,16 @@
@@ -6411,22 +6411,22 @@
@@ -6508,12 +6508,12 @@
@@ -6576,12 +6576,12 @@
@@ -9422,16 +9422,16 @@
@@ -9481,7 +9481,7 @@
@@ -9489,8 +9489,8 @@
@@ -10755,16 +10755,16 @@
@@ -10800,7 +10800,7 @@
@@ -10820,8 +10820,8 @@
@@ -11144,16 +11144,16 @@
@@ -11190,7 +11190,7 @@
@@ -11210,8 +11210,8 @@
@@ -11284,16 +11284,16 @@
@@ -11334,7 +11334,7 @@
@@ -11354,8 +11354,8 @@
@@ -12825,16 +12825,16 @@
@@ -12892,7 +12892,7 @@
@@ -12912,8 +12912,8 @@
@@ -18060,16 +18060,16 @@
@@ -18112,7 +18112,7 @@
@@ -18132,8 +18132,8 @@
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

### database/migrations/2026_12_09_110000_make_user_id_nullable_on_invoices_table.php (+24 -0)
```diff
diff --git a/database/migrations/2026_12_09_110000_make_user_id_nullable_on_invoices_table.php b/database/migrations/2026_12_09_110000_make_user_id_nullable_on_invoices_table.php
new file mode 100644
index 000000000..dd2f52b49
--- /dev/null
+++ b/database/migrations/2026_12_09_110000_make_user_id_nullable_on_invoices_table.php
@@ -0,0 +1,24 @@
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
+    public function up(): void
+    {
+        Schema::connection('tenant')->table('invoices', function (Blueprint $table): void {
+            $table->ulid('user_id')->nullable()->change();
+        });
+    }
+
+    public function down(): void
+    {
+        Schema::connection('tenant')->table('invoices', function (Blueprint $table): void {
+            $table->ulid('user_id')->nullable(false)->change();
+        });
+    }
+};
```

### database/migrations/landlord/2026_12_07_130000_add_payment_and_delivery_to_customer_orders.php (+31 -0)
```diff
diff --git a/database/migrations/landlord/2026_12_07_130000_add_payment_and_delivery_to_customer_orders.php b/database/migrations/landlord/2026_12_07_130000_add_payment_and_delivery_to_customer_orders.php
new file mode 100644
index 000000000..5e3a16a25
--- /dev/null
+++ b/database/migrations/landlord/2026_12_07_130000_add_payment_and_delivery_to_customer_orders.php
@@ -0,0 +1,31 @@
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
+    public function up(): void
+    {
+        if (! Schema::connection('landlord')->hasColumn('order_requests', 'payment_type')) {
+            Schema::connection('landlord')->table('order_requests', function (Blueprint $table): void {
+                $table->tinyInteger('payment_type')->nullable();
+            });
+        }
+        if (! Schema::connection('landlord')->hasColumn('order_requests', 'is_delivery')) {
+            Schema::connection('landlord')->table('order_requests', function (Blueprint $table): void {
+                $table->boolean('is_delivery')->nullable();
+            });
+        }
+    }
+
+    public function down(): void
+    {
+        Schema::connection('landlord')->table('order_requests', function (Blueprint $table): void {
+            $table->dropColumn(['payment_type', 'is_delivery']);
+        });
+    }
+};
```

### database/migrations/landlord/2026_12_13_000001_add_handover_failure_to_order_requests_table.php (+40 -0)
```diff
diff --git a/database/migrations/landlord/2026_12_13_000001_add_handover_failure_to_order_requests_table.php b/database/migrations/landlord/2026_12_13_000001_add_handover_failure_to_order_requests_table.php
new file mode 100644
index 000000000..c39892695
--- /dev/null
+++ b/database/migrations/landlord/2026_12_13_000001_add_handover_failure_to_order_requests_table.php
@@ -0,0 +1,40 @@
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
+    public function up(): void
+    {
+        if (! Schema::connection('landlord')->hasColumn('order_requests', 'handover_failed_at')) {
+            Schema::connection('landlord')->table('order_requests', function (Blueprint $table) {
+                $table->timestamp('handover_failed_at')->nullable();
+            });
+        }
+
+        if (! Schema::connection('landlord')->hasColumn('order_requests', 'handover_failure_reason')) {
+            Schema::connection('landlord')->table('order_requests', function (Blueprint $table) {
+                $table->text('handover_failure_reason')->nullable();
+            });
+        }
+    }
+
+    public function down(): void
+    {
+        if (Schema::connection('landlord')->hasColumn('order_requests', 'handover_failure_reason')) {
+            Schema::connection('landlord')->table('order_requests', function (Blueprint $table) {
+                $table->dropColumn('handover_failure_reason');
+            });
+        }
+
+        if (Schema::connection('landlord')->hasColumn('order_requests', 'handover_failed_at')) {
+            Schema::connection('landlord')->table('order_requests', function (Blueprint $table) {
+                $table->dropColumn('handover_failed_at');
+            });
+        }
+    }
+};
```

### docs/modules/customer-management.md (+2 -2)
```diff
diff --git a/docs/modules/customer-management.md b/docs/modules/customer-management.md
index 0a5be7546..367034bc0 100644
--- a/docs/modules/customer-management.md
+++ b/docs/modules/customer-management.md
@@ -21,7 +21,7 @@ ## Out of Scope
 ## Main Entities
 
 ### Core Entities
-- **Customer**: The primary ULID-based identity. Uniqueness is enforced on `phone_number` and `code` (within a pharmacy/tenant scope).
+- **Customer**: The primary ULID-based identity. Customer codes are unique within their pharmacy scope. Multiple customers may share a phone number.
 - **Address**: A morphable entity used by Customers. Fields include GPS coordinates (`lat`, `lng`), contact info, and structural details (floor, apartment, landmark).
 - **CustomerInsuranceCardContribution**: Links a customer to a specific insurance plan and company.
 
@@ -61,7 +61,7 @@ ## Important Files
 
 ## Business Rules and Invariants
 - **Code Uniqueness**: Customer `code` must be unique within a `pharmacy_id` scope (or tenant scope if pharmacy separation is disabled).
-- **Phone Uniqueness**: `phone_number` must be unique across the entire tenant.
+- **Phone Numbers**: Multiple customers may share the same `phone_number`.
 - **Default Address**: A customer must always have exactly one `is_default = true` address if any addresses exist.
 - **Desktop Sync Constraint**: When syncing from desktop, the platform ignores any desktop-generated internal codes and replaces them with Cloud-native codes.
 - **Pharmacy Scoping**: If `separate_customers` is enabled in tenant settings, customers are strictly scoped to the `pharmacy_id` they were created in.
```

### lang/ar/app.php (+1 -0)
```diff
diff --git a/lang/ar/app.php b/lang/ar/app.php
index 74ac0703c..8af403a32 100644
--- a/lang/ar/app.php
+++ b/lang/ar/app.php
@@ -82,6 +82,7 @@
         'open_request_exists' => 'لديك بالفعل طلب شراء مفتوح.',
         'request_not_editable' => 'يمكن تعديل طلبات الشراء المفتوحة فقط.',
         'request_not_cancellable' => 'لا يمكن إلغاء طلب الشراء في حالته الحالية.',
+        'whole_quantity_required' => 'يجب أن تكون كميات جميع المنتجات أعدادًا صحيحة قبل إرسال طلب الشراء.',
         'empty_request' => 'أضف منتجًا واحدًا على الأقل قبل إرسال طلب الشراء.',
         'open_request_required' => 'أنشئ طلب شراء وحدد موقع التوصيل قبل إضافة المنتجات.',
         'product_masterfile_required' => 'هذا المنتج غير مرتبط بمعرف الملف الرئيسي ولا يمكن طلبه.',
```

### lang/en/app.php (+1 -0)
```diff
diff --git a/lang/en/app.php b/lang/en/app.php
index a0d63ee38..001dcad0d 100644
--- a/lang/en/app.php
+++ b/lang/en/app.php
@@ -85,6 +85,7 @@
         'open_request_exists' => 'You already have an open order request.',
         'request_not_editable' => 'Only open order requests can be changed.',
         'request_not_cancellable' => 'This order cannot be cancelled in its current status.',
+        'whole_quantity_required' => 'Use whole quantities for all products before submitting the order request.',
         'empty_request' => 'Add at least one product before submitting the order request.',
         'open_request_required' => 'Create an order request with a delivery location before adding products.',
         'product_masterfile_required' => 'This product has no masterfile identifier and cannot be requested.',
```

### phpstan-baseline.neon (+0 -10)
```diff
diff --git a/phpstan-baseline.neon b/phpstan-baseline.neon
index 11b6d80f1..521c2105a 100644
--- a/phpstan-baseline.neon
+++ b/phpstan-baseline.neon
@@ -10415,11 +10415,6 @@ parameters:
 			count: 1
 			path: app/Services/Tenant/CrudServices/CustomersService.php
 
-		-
-			message: "#^Method App\\\\Services\\\\Tenant\\\\CrudServices\\\\CustomersService\\:\\:create\\(\\) should return App\\\\Models\\\\Tenant\\\\Customer but returns Illuminate\\\\Database\\\\Eloquent\\\\Model\\.$#"
-			count: 1
-			path: app/Services/Tenant/CrudServices/CustomersService.php
-
 		-
 			message: "#^Method App\\\\Services\\\\Tenant\\\\CrudServices\\\\CustomersService\\:\\:update\\(\\) should return App\\\\Models\\\\Tenant\\\\Customer but returns array\\|Illuminate\\\\Database\\\\Eloquent\\\\Collection\\|Illuminate\\\\Database\\\\Eloquent\\\\Model\\|string\\|null\\.$#"
 			count: 1
@@ -12695,11 +12690,6 @@ parameters:
 			count: 5
 			path: tests/Tenant/Http/CustomerControllerTest.php
 
-		-
-			message: "#^Parameter \\$code of class App\\\\DataTransferObjects\\\\Tenants\\\\Customer\\\\CreateCustomerDTO constructor expects string\\|null, int given\\.$#"
-			count: 1
-			path: tests/Tenant/Http/CustomerControllerTest.php
-
 		-
 			message: "#^Call to method enable\\(\\) on an unknown class Spatie\\\\RayBundle\\\\Ray\\.$#"
 			count: 1
```

### resources/views/landlord/pos/components/_invoice.blade.php (+1 -1)
```diff
diff --git a/resources/views/landlord/pos/components/_invoice.blade.php b/resources/views/landlord/pos/components/_invoice.blade.php
index 848627fd2..64f5d5ef0 100755
--- a/resources/views/landlord/pos/components/_invoice.blade.php
+++ b/resources/views/landlord/pos/components/_invoice.blade.php
@@ -156,7 +156,7 @@
                 <tr>
                     <td colspan="2" class="Rate">كاشير :</td>
                     <td colspan="2" class="payment">
-                        {{$invoice->created_by->name}}
+                        {{$invoice->created_by?->name}}
                     </td>
                 </tr>
                 @if(!isset($invoice->rxCustomer))
```

### resources/views/pos/components/_invoice.blade.php (+1 -1)
```diff
diff --git a/resources/views/pos/components/_invoice.blade.php b/resources/views/pos/components/_invoice.blade.php
index 149da16fc..e6bdadf2b 100755
--- a/resources/views/pos/components/_invoice.blade.php
+++ b/resources/views/pos/components/_invoice.blade.php
@@ -161,7 +161,7 @@
                 <tr>
                     <td colspan="2" class="Rate">كاشير :</td>
                     <td colspan="2" class="payment">
-                        {{$invoice->created_by->name}}
+                        {{$invoice->created_by?->name}}
                     </td>
                 </tr>
                 @if(!isset($invoice->customer))
```

### resources/views/pos/v1/show.blade.php (+1 -1)
```diff
diff --git a/resources/views/pos/v1/show.blade.php b/resources/views/pos/v1/show.blade.php
index b7e0f7a5f..7a88555ce 100644
--- a/resources/views/pos/v1/show.blade.php
+++ b/resources/views/pos/v1/show.blade.php
@@ -94,7 +94,7 @@ class="payment">{{isset($invoice->notes)?$invoice->notes:$invoice->customer->def
                             <tr>
                                 <td colspan="2" class="Rate">@lang('app.invoices.cashier') :</td>
                                 <td colspan="2" class="payment">
-                                    {{$invoice->created_by->name}}
+                                    {{$invoice->created_by?->name}}
                                 </td>
                             </tr>
                             @if(!isset($invoice->customer))
```

### tests/Landlord/Http/Api/V1/CustomerOrderDeliveryTest.php (+365 -0)
```diff
(diff of 371 lines cut: 1 changed places; the first 100 lines, then the hunk headers)
diff --git a/tests/Landlord/Http/Api/V1/CustomerOrderDeliveryTest.php b/tests/Landlord/Http/Api/V1/CustomerOrderDeliveryTest.php
new file mode 100644
index 000000000..4f7b883f2
--- /dev/null
+++ b/tests/Landlord/Http/Api/V1/CustomerOrderDeliveryTest.php
@@ -0,0 +1,365 @@
+<?php
+
+declare(strict_types=1);
+
+namespace Tests\Landlord\Http\Api\V1;
+
+use App\Enum\AppSources;
+use App\Enum\OrderRequestStatus;
+use App\Enum\PaymentType;
+use App\Enum\PermissionEnum;
+use App\Jobs\Landlord\CreateTenantOrderJob;
+use App\Models\Landlord\ContractedCategory;
+use App\Models\Landlord\OrderRequestItem;
+use App\Models\Landlord\PayoutPlan;
+use App\Models\Landlord\Product;
+use App\Models\Landlord\Tenant;
+use App\Models\Tenant\Cart;
+use App\Models\Tenant\ContractedCategorySource;
+use App\Models\Tenant\Customer as TenantCustomer;
+use App\Models\Tenant\InsuranceCompany;
+use App\Models\Tenant\InsurancePaymentContribution;
+use App\Models\Tenant\InsurancePaymentType;
+use App\Models\Tenant\Invoice;
+use App\Models\Tenant\Pharmacy;
+use App\Models\Tenant\PharmacyItem;
+use App\Models\Tenant\User;
+use App\Services\Landlord\BusinessServices\Customer\Order\CreateTenantOrderService;
+use App\Services\Tenant\BusinessServices\Cart\AddItemToCartService;
+use Illuminate\Support\Facades\Auth;
+use Illuminate\Support\Facades\Bus;
+use Illuminate\Support\Facades\DB;
+use Illuminate\Support\Facades\Gate;
+use Illuminate\Support\Facades\URL;
+use Illuminate\Support\Str;
+use Laravel\Sanctum\Sanctum;
+use Tests\Landlord\BaseLandlordTestCase;
+use Tests\Landlord\Traits\CreatesOrderRequests;
+use Tests\Landlord\Traits\SetsUpCustomerPharmacyPool;
+use Tests\Landlord\Traits\WithTenantDatabase;
+use Tests\Support\HandlesSyncAfterCommit;
+
+class CustomerOrderDeliveryTest extends BaseLandlordTestCase
+{
+    use CreatesOrderRequests;
+    use HandlesSyncAfterCommit;
+    use SetsUpCustomerPharmacyPool;
+    use WithTenantDatabase;
+
+    protected function setUp(): void
+    {
+        parent::setUp();
+        $this->tenant = currentTenant();
+        $this->templateTenant = Tenant::factory()->template()->create();
+        $this->mainTenantPharmacyId = (string) Str::ulid();
+        $this->insertLocations(['Egypt' => ['Cairo' => ['Old Cairo' => ['Abdeen' => []], 'New Cairo' => ['Maadi' => [], 'Fifth Settlement' => []]], 'Alexandria' => ['East Alexandria' => ['Smouha' => []]]]]);
+        $this->insertPharmacyPool();
+        $this->tenant->makeCurrent();
+        Bus::fake();
+    }
+
+    public function test_submit_creates_one_order_and_the_job_creates_one_tenant_draft(): void
+    {
+        // Build an open request, a covered product, and matching tenant insurance settings.
+        [$customer, $request, $product, $tenantPharmacy] = $this->prepareCheckout();
+
+        // Submit with the existing API and repeat the same submission.
+        $url = '/api/v1/customer/order-requests/'.$request->id.'/submit';
+        $this->postJson($url, ['pharmacy_id' => $this->pharmacies['main'], 'payment_type' => PaymentType::CASH->value, 'is_delivery' => true])->assertOk();
+        $this->postJson($url, ['pharmacy_id' => $this->pharmacies['main'], 'payment_type' => PaymentType::CASH->value, 'is_delivery' => true])->assertUnprocessable();
+
+        $this->assertDatabaseHas('order_requests', ['id' => $request->id, 'status' => OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value], 'landlord');
+        Bus::assertDispatchedTimes(CreateTenantOrderJob::class, 1);
+        Bus::assertDispatched(CreateTenantOrderJob::class, fn (CreateTenantOrderJob $job): bool => $job->orderRequestId === $request->id);
+
+        Auth::forgetGuards();
+        (new CreateTenantOrderJob($request->id))->handle(app(CreateTenantOrderService::class));
+        (new CreateTenantOrderJob($request->id))->handle(app(CreateTenantOrderService::class));
+
+        $invoice = Invoice::query()->where('landlord_order_request_id', $request->id)->sole();
+        $this->assertSame($invoice->id, $request->fresh()->tenant_invoice_id);
+        $this->assertNull($invoice->user_id);
+        $this->assertSame($tenantPharmacy->id, $invoice->pharmacy_id);
+        $this->assertSame(4, (int) $invoice->source);
+        $this->assertSame(PaymentType::CASH->value, (int) $invoice->payment_type);
+        $this->assertSame((float) $request->fresh()->subtotal, (float) $invoice->sub_total);
+        $this->assertSame((float) $request->fresh()->grand_total, (float) $invoice->grand_total);
+        $this->assertTrue((bool) $invoice->is_home_delivery);
+        $this->assertSame((float) $request->fresh()->delivery_fees, (float) $invoice->delivery_fees);
+        $this->assertSame($request->insuranceCard->policy_number, $invoice->insurance_number);
+        $this->assertDatabaseHas('carts', ['session_id' => $invoice->session_id, 'customer_id' => $invoice->customer_id], 'tenant');
+        $this->assertDatabaseHas('invoice_items', ['invoice_id' => $invoice->id, 'item_landlord_id' => $product->item->id, 'quantity' => 1], 'tenant');
+        $this->assertDatabaseHas('cart_items', ['cart_id' => Cart::query()->where('session_id', $invoice->session_id)->value('id'), 'item_landlord_id' => $product->item->id, 'pharmacy_id' => $tenantPharmacy->id], 'tenant');
+
+        $this->tenant->makeCurrent();
...
@@ -0,0 +1,365 @@
```

### tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php (+79 -15)
```diff
diff --git a/tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php b/tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php
index 440f2791e..cc3dbb157 100644
--- a/tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php
+++ b/tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php
@@ -13,6 +13,7 @@
 use App\Enum\Status;
 use App\Enum\TenantType;
 use App\Http\Resources\Landlord\Api\V1\OrderRequestResource;
+use App\Jobs\Landlord\CreateTenantOrderJob;
 use App\Jobs\SyncDeletedModelWithTenantJob;
 use App\Jobs\SyncModelCreatesAndUpdatesWithTenantJob;
 use App\Jobs\SyncSharedModelDataToTenantJob;
@@ -42,6 +43,7 @@
 use App\Models\Tenant\Pharmacy as TenantPharmacy;
 use App\Models\Tenant\PharmacyItem;
 use App\Models\Tenant\Scopes\BelongsToPharmacyScope;
+use App\Services\Landlord\BusinessServices\Customer\Order\CreateTenantOrderService;
 use App\Services\Landlord\BusinessServices\Customer\OrderRequest\DeleteOrderRequestItemService;
 use App\Services\Landlord\BusinessServices\Customer\OrderRequest\UpdateOrderRequestItemService;
 use App\Services\Landlord\BusinessServices\Customer\OrderRequest\UpdateOrderRequestService;
@@ -55,6 +57,7 @@
 use Illuminate\Support\Str;
 use Laravel\Sanctum\Sanctum;
 use Mockery;
+use Mockery\MockInterface;
 use Tests\Landlord\BaseLandlordTestCase;
 use Tests\Landlord\Traits\WithTenantDatabase;
 
@@ -177,6 +180,40 @@ protected function setUp(): void
         ]);
     }
 
+    public function test_permanently_failed_handover_is_not_resent_but_pending_handover_is_retried(): void
+    {
+        // Create two awaiting requests and fail the first handover permanently.
+        $pharmacy = $this->createPharmacy();
+        $this->orderRequest->update([
+            'status' => OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE,
+            'pharmacy_id' => $pharmacy->id,
+            'tenant_id' => $pharmacy->tenant_id,
+        ]);
+        $pending = $this->orderRequest->replicate(['open_customer_id']);
+        $pending->save();
+        /** @var CreateTenantOrderService&MockInterface $service */
+        $service = Mockery::mock(CreateTenantOrderService::class);
+        $service->shouldReceive('handle')->once()->with($this->orderRequest->id)
+            ->andThrow(new \UnexpectedValueException('Customer order cannot be mapped.'));
+        (new CreateTenantOrderJob($this->orderRequest->id))->handle($service);
+
+        $this->assertDatabaseHas('order_requests', [
+            'id' => $this->orderRequest->id,
+            'handover_failure_reason' => 'Customer order cannot be mapped.',
+        ], 'landlord');
+        $this->assertNotNull($this->orderRequest->refresh()->handover_failed_at);
+
+        // Make both requests old enough for the scheduled retry scan.
+        DB::connection('landlord')->table('order_requests')
+            ->whereIn('id', [$this->orderRequest->id, $pending->id])
+            ->update(['updated_at' => now()->subMinutes(6)]);
+
+        // Only the request without a terminal failure is queued again.
+        $this->artisan('customer-order:handover')->assertSuccessful();
+        Queue::assertNotPushed(CreateTenantOrderJob::class, fn (CreateTenantOrderJob $job): bool => $job->orderRequestId === $this->orderRequest->id);
+        Queue::assertPushed(CreateTenantOrderJob::class, fn (CreateTenantOrderJob $job): bool => $job->orderRequestId === $pending->id);
+    }
+
     /**
      * Test that a customer can add a covered global product.
      */
@@ -961,11 +998,11 @@ public function test_customer_can_remove_uncovered_items_one_at_a_time_before_su
 
         // Permit repair one item at a time while keeping submission blocked for the remaining invalid item.
         $this->deleteJson(self::URL.'/'.$firstId)->assertOk()->assertJsonCount(2, 'items');
-        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['pharmacy_id' => $pharmacy->id])->assertUnprocessable()->assertJsonPath('errors.0.key', 'order_request');
+        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['payment_type' => PaymentType::CASH->value, 'is_delivery' => true, 'pharmacy_id' => $pharmacy->id])->assertUnprocessable()->assertJsonPath('errors.0.key', 'order_request');
         $this->deleteJson(self::URL.'/'.$secondId)->assertOk()->assertJsonCount(1, 'items');
 
         // Submit once every retained item still has active insurance coverage.
-        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['pharmacy_id' => $pharmacy->id])->assertOk()
+        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['payment_type' => PaymentType::CASH->value, 'is_delivery' => true, 'pharmacy_id' => $pharmacy->id])->assertOk()
             ->assertJsonPath('status', OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value)->assertJsonPath('status_label', __('app.order_request_status.awaiting_pharmacy_acceptance'))
             ->assertJsonPath('items.0.product.id', $covered->id);
     }
@@ -980,7 +1017,7 @@ public function test_customer_cannot_submit_a_product_after_it_is_deactivated():
         $pharmacy = $this->createPharmacy();
 
         // Block submission but let the customer remove the inactive line and recover the open request.
-        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['pharmacy_id' => $pharmacy->id])->assertUnprocessable()->assertJsonPath('errors.0.key', 'order_request');
+        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['payment_type' => PaymentType::CASH->value, 'is_delivery' => true, 'pharmacy_id' => $pharmacy->id])->assertUnprocessable()->assertJsonPath('errors.0.key', 'order_request');
         $this->deleteJson(self::URL.'/'.$itemId)->assertOk()->assertJsonCount(0, 'items');
         $this->assertDatabaseHas('order_requests', ['id' => $this->orderRequest->id, 'status' => OrderRequestStatus::OPEN->value], 'landlord');
     }
@@ -1066,7 +1103,7 @@ public function test_customer_can_keep_history_with_only_one_active_open_request
         $this->setPharmacyPrice($pharmacy, $product, 50);
 
         // Submit the open request and verify it remains in the customer's history.
-        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['pharmacy_id' => $pharmacy->id])->assertOk()->assertJsonPath('status', OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value)->assertJsonPath('status_label', __('app.order_request_status.awaiting_pharmacy_acceptance'));
+        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['payment_type' => PaymentType::CASH->value, 'is_delivery' => true, 'pharmacy_id' => $pharmacy->id])->assertOk()->assertJsonPath('status', OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value)->assertJsonPath('status_label', __('app.order_request_status.awaiting_pharmacy_acceptance'));
         $this->assertDatabaseMissing('order_requests', ['customer_id' => $this->customer->id, 'status' => OrderRequestStatus::OPEN->value], 'landlord');
 
         // Create another open request and reject a concurrent second open request.
@@ -1501,7 +1538,7 @@ public function test_submission_accepts_chronic_claim(): void
         $this->setPharmacyPrice($pharmacy, $product, 200);
 
         // Submit the order with a chronic claim.
-        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', [
+        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['payment_type' => PaymentType::CASH->value, 'is_delivery' => true,
             'pharmacy_id' => $pharmacy->id,
             'is_chronic' => true,
         ])->assertOk()->assertJsonPath('is_chronic', true)
@@ -1745,7 +1782,7 @@ public function test_submission_rejects_a_pharmacy_belonging_to_a_testing_tenant
         $this->testTenant->update(['type' => TenantType::TESTING->value]);
 
         // Reject the pharmacy and leave the order open.
-        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['pharmacy_id' => $pharmacy->id])->assertUnprocessable()->assertJsonPath('errors.0.key', 'pharmacy_id');
+        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['payment_type' => PaymentType::CASH->value, 'is_delivery' => true, 'pharmacy_id' => $pharmacy->id])->assertUnprocessable()->assertJsonPath('errors.0.key', 'pharmacy_id');
         $this->assertDatabaseHas('order_requests', ['id' => $this->orderRequest->id, 'status' => OrderRequestStatus::OPEN->value, 'tenant_id' => null, 'pharmacy_id' => null], 'landlord');
     }
 
@@ -1769,9 +1806,34 @@ public function test_submission_preserves_item_snapshots_and_loaded_relations():
         $product = $this->createCoveredProduct(50);
         $this->postJson(self::URL, $this->createItemPayload($product, 2))->assertCreated();
         $product->update(['consumer_price' => 75]);
-        $pharmacy = $this->createPharmacy();
+        $pharmacy = $this->createPharmacy(deliveryFee: 7);
         $this->setPharmacyPrice($pharmacy, $product, 75);
 
+        // The existing fee applies while delivery has not been selected.
+        $this->patchJson('/api/v1/customer/order-requests/'.$this->orderRequest->id, ['pharmacy_id' => $pharmacy->id])->assertOk()
+            ->assertJsonPath('is_delivery', null)->assertJsonPath('totals.delivery_fees', 7)->assertJsonPath('totals.grand_total', 37);
+
+        // Require both selections when submitting the populated request.
+        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['pharmacy_id' => $pharmacy->id])->assertUnprocessable()->assertJsonPath('errors.0.key', 'payment_type');
+
+        // Reject unsupported payment methods and invalid delivery selections.
+        $this->patchJson('/api/v1/customer/order-requests/'.$this->orderRequest->id, ['payment_type' => PaymentType::CREDIT->value])->assertUnprocessable();
+        $this->patchJson('/api/v1/customer/order-requests/'.$this->orderRequest->id, ['is_delivery' => 'invalid'])->assertUnprocessable();
+
+        // A selected payment method alone is not enough to submit.
+        $this->patchJson('/api/v1/customer/order-requests/'.$this->orderRequest->id, ['payment_type' => PaymentType::CASH->value])->assertOk()->assertJsonPath('payment_type', 2);
+        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['pharmacy_id' => $pharmacy->id])->assertUnprocessable()->assertJsonPath('errors.0.key', 'is_delivery');
+
+        // Save Visa and pickup, then preserve both when another update omits them.
+        $this->patchJson('/api/v1/customer/order-requests/'.$this->orderRequest->id, ['payment_type' => PaymentType::VISA->value, 'is_delivery' => false])->assertOk()
+            ->assertJsonPath('payment_type', 3)->assertJsonPath('is_delivery', false)->assertJsonPath('totals.delivery_fees', 0)->assertJsonPath('totals.grand_total', 30);
+        $this->patchJson('/api/v1/customer/order-requests/'.$this->orderRequest->id, ['is_delivery' => true])->assertOk()
+            ->assertJsonPath('totals.delivery_fees', 7)->assertJsonPath('totals.grand_total', 37);
+        $this->patchJson('/api/v1/customer/order-requests/'.$this->orderRequest->id, ['is_delivery' => false])->assertOk()
+            ->assertJsonPath('totals.delivery_fees', 0)->assertJsonPath('totals.grand_total', 30);
+        $this->patchJson('/api/v1/customer/order-requests/'.$this->orderRequest->id, [])->assertOk()
+            ->assertJsonPath('payment_type', 3)->assertJsonPath('is_delivery', false);
+
         // Submit the populated open request and return its insurance and product details.
         $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['pharmacy_id' => $pharmacy->id])->assertOk()
             ->assertJsonPath('status', OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value)->assertJsonPath('status_label', __('app.order_request_status.awaiting_pharmacy_acceptance'))
@@ -1782,6 +1844,8 @@ public function test_submission_preserves_item_snapshots_and_loaded_relations():
             ->assertJsonPath('insurance_card.contribution.percentage', 20)
             ->assertJsonPath('delivery_address.id', $this->customer->defaultAddress->id)
             ->assertJsonPath('pharmacy.id', $pharmacy->id)
+            ->assertJsonPath('payment_type', 3)
+            ->assertJsonPath('is_delivery', false)
             ->assertJsonMissingPath('insurance_company')
             ->assertJsonPath('totals.subtotal', 150)
             ->assertJsonPath('totals.co_payment_amount', 30);
@@ -1896,7 +1960,7 @@ public function test_submission_uses_explicit_pharmacy_with_changed_location_and
             'pharmacy_id' => $pharmacy->id, 'location_id' => $this->locationId, 'customer_insurance_card_id' => $this->insuranceCard->id,
         ])->assertOk()->assertJsonPath('pharmacy_id', $pharmacy->id)->assertJsonPath('totals.delivery_fees', 7);
 
-        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', [
+        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['payment_type' => PaymentType::CASH->value, 'is_delivery' => true,
             'pharmacy_id' => $pharmacy->id, 'location_id' => $secondLocationId, 'customer_insurance_card_id' => $card->id,
         ])->assertOk()->assertJsonPath('pharmacy_id', $pharmacy->id)->assertJsonPath('location_id', $secondLocationId)
             ->assertJsonPath('totals.delivery_fees', 11);
@@ -1919,7 +1983,7 @@ public function test_submission_rejects_explicit_pharmacy_that_does_not_serve_ch
         $this->createAddress($this->customer, $secondLocationId);
 
         // Submission rejects the ineligible pharmacy without saving the new address.
-        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', [
+        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['payment_type' => PaymentType::CASH->value, 'is_delivery' => true,
             'pharmacy_id' => $pharmacy->id, 'location_id' => $secondLocationId,
         ])->assertUnprocessable()->assertJsonPath('errors.0.key', 'pharmacy_id');
         $this->assertDatabaseHas('order_requests', [
@@ -2238,7 +2302,7 @@ public function test_submission_preserves_existing_chronic_status(): void
         ])->assertOk()->assertJsonPath('is_chronic', true);
 
         // Submit without supplying the chronic flag.
-        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', [
+        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['payment_type' => PaymentType::CASH->value, 'is_delivery' => true,
             'pharmacy_id' => $pharmacy->id,
         ])->assertOk()->assertJsonPath('is_chronic', true);
 
@@ -2695,7 +2759,7 @@ public function test_order_submit_returns_422_when_pharmacy_does_not_support_ite
         $this->removeTenantInsuranceCategorySupport();
 
         // Submission must reject the unsupported pharmacy without a server error.
-        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['pharmacy_id' => $pharmacy->id])
+        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['payment_type' => PaymentType::CASH->value, 'is_delivery' => true, 'pharmacy_id' => $pharmacy->id])
             ->assertUnprocessable()
             ->assertJsonPath('errors.0.key', 'order_request');
 
@@ -2800,7 +2864,7 @@ public function test_submission_rejects_a_deleted_product_without_changing_statu
         $pharmacy = $this->createPharmacy();
 
         // Reject submission and retain the open request and snapshot.
-        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['pharmacy_id' => $pharmacy->id])->assertUnprocessable()->assertJsonPath('errors.0.key', 'order_request');
+        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['payment_type' => PaymentType::CASH->value, 'is_delivery' => true, 'pharmacy_id' => $pharmacy->id])->assertUnprocessable()->assertJsonPath('errors.0.key', 'order_request');
         $this->assertDatabaseHas('order_requests', ['id' => $this->orderRequest->id, 'status' => OrderRequestStatus::OPEN->value, 'subtotal' => 100], 'landlord');
         $this->assertDatabaseCount('order_request_items', 1, 'landlord');
     }
@@ -3077,7 +3141,7 @@ public function test_customer_cannot_submit_with_a_location_without_a_saved_addr
         $pharmacy = $this->createPharmacy();
 
         // Submit with the unsaved location and get a location error
-        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['pharmacy_id' => $pharmacy->id, 'location_id' => $unsavedLocationId])
+        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['payment_type' => PaymentType::CASH->value, 'is_delivery' => true, 'pharmacy_id' => $pharmacy->id, 'location_id' => $unsavedLocationId])
             ->assertUnprocessable()->assertJsonPath('errors.0.key', 'location_id');
 
         // Keep the request open on its original location
@@ -3132,7 +3196,7 @@ public function test_customer_cannot_submit_with_another_customers_insurance_car
         $pharmacy = $this->createPharmacy();
 
         // Submit with that card and get not found
-        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['pharmacy_id' => $pharmacy->id, 'customer_insurance_card_id' => $foreignCard->id])->assertNotFound();
+        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['payment_type' => PaymentType::CASH->value, 'is_delivery' => true, 'pharmacy_id' => $pharmacy->id, 'customer_insurance_card_id' => $foreignCard->id])->assertNotFound();
 
         // Keep the request open on its original card
         $this->assertDatabaseHas('order_requests', ['id' => $this->orderRequest->id, 'status' => OrderRequestStatus::OPEN->value, 'customer_insurance_card_id' => $this->insuranceCard->id], 'landlord');
@@ -3203,7 +3267,7 @@ public function test_customer_cannot_submit_with_a_location_that_is_not_an_area(
         $pharmacy = $this->createPharmacy();
 
         // Submit with the governorate and get a location error
-        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['pharmacy_id' => $pharmacy->id, 'location_id' => $governorateLocationId])
+        $this->postJson('/api/v1/customer/order-requests/'.$this->orderRequest->id.'/submit', ['payment_type' => PaymentType::CASH->value, 'is_delivery' => true, 'pharmacy_id' => $pharmacy->id, 'location_id' => $governorateLocationId])
             ->assertUnprocessable()->assertJsonPath('errors.0.key', 'location_id');
 
         // Keep the request open on its original area
```

### tests/Landlord/Jobs/CreateTenantOrderJobTest.php (+48 -0)
```diff
diff --git a/tests/Landlord/Jobs/CreateTenantOrderJobTest.php b/tests/Landlord/Jobs/CreateTenantOrderJobTest.php
new file mode 100644
index 000000000..2b84b0b6b
--- /dev/null
+++ b/tests/Landlord/Jobs/CreateTenantOrderJobTest.php
@@ -0,0 +1,48 @@
+<?php
+
+declare(strict_types=1);
+
+namespace Tests\Landlord\Jobs;
+
+use App\Jobs\Landlord\CreateTenantOrderJob;
+use App\Services\Landlord\BusinessServices\Customer\Order\CreateTenantOrderService;
+use Illuminate\Support\Facades\Log;
+use Mockery;
+use Mockery\MockInterface;
+use RuntimeException;
+use Tests\Landlord\BaseLandlordTestCase;
+
+/** @group customer-order-tenant-copy */
+class CreateTenantOrderJobTest extends BaseLandlordTestCase
+{
+    /** @group customer-order-tenant-copy-o8 */
+    public function test_worker_receives_copy_failure_and_terminal_failure_logs_the_source_order(): void
+    {
+        // Fail the workflow at the job boundary without touching either database.
+        $sourceId = '01K83CX5DJGQXAHWZSGEEAZ5KY';
+        $failure = new RuntimeException('Tenant database unavailable.');
+        /** @var CreateTenantOrderService&MockInterface $service */
+        $service = Mockery::mock(CreateTenantOrderService::class);
+        $service->shouldReceive('handle')->once()->with($sourceId)->andThrow($failure);
+        $job = new CreateTenantOrderJob($sourceId);
+        $log = Log::spy();
+
+        // Confirm the exception propagates so the queue can retry it.
+        try {
+            $job->handle($service);
+            $this->fail('The worker must receive the failure.');
+        } catch (RuntimeException $exception) {
+            $this->assertSame($failure, $exception);
+        }
+        $this->assertSame(5, $job->tries);
+        $this->assertSame([10, 60, 300, 900], $job->backoff());
+        $this->assertSame('sync', $job->queue);
+
+        // Confirm exhausted retries retain a searchable source-order identifier.
+        $job->failed($failure);
+        $log->shouldHaveReceived('error')->once()->with(
+            Mockery::type('string'),
+            Mockery::on(fn (array $context): bool => $context['order_request_id'] === $sourceId),
+        );
+    }
+}
```

### tests/Landlord/Services/BusinessServices/Customer/CreateCustomerOrderServiceTest.php (+30 -0)
```diff
diff --git a/tests/Landlord/Services/BusinessServices/Customer/CreateCustomerOrderServiceTest.php b/tests/Landlord/Services/BusinessServices/Customer/CreateCustomerOrderServiceTest.php
new file mode 100644
index 000000000..0fb93e296
--- /dev/null
+++ b/tests/Landlord/Services/BusinessServices/Customer/CreateCustomerOrderServiceTest.php
@@ -0,0 +1,30 @@
+<?php
+
+declare(strict_types=1);
+
+namespace Tests\Landlord\Services\BusinessServices\Customer;
+
+use App\DataTransferObjects\Landlord\OrderRequests\UpdateOrderRequestDTO;
+use App\Enum\PaymentType;
+use Illuminate\Validation\ValidationException;
+use Tests\Landlord\BaseLandlordTestCase;
+
+class CreateCustomerOrderServiceTest extends BaseLandlordTestCase
+{
+    public function test_customer_order_accepts_cash_and_visa_payments(): void
+    {
+        foreach ([PaymentType::CASH, PaymentType::VISA] as $paymentType) {
+            $dto = UpdateOrderRequestDTO::fromArray(['payment_type' => $paymentType->value]);
+            $dto->validate();
+            $this->assertSame($paymentType->value, $dto->payment_type);
+        }
+    }
+
+    public function test_customer_order_rejects_credit_payment(): void
+    {
+        $dto = UpdateOrderRequestDTO::fromArray(['payment_type' => PaymentType::CREDIT->value]);
+
+        $this->expectException(ValidationException::class);
+        $dto->validate();
+    }
+}
```

### tests/Tenant/Http/CustomerControllerTest.php (+25 -2)
```diff
diff --git a/tests/Tenant/Http/CustomerControllerTest.php b/tests/Tenant/Http/CustomerControllerTest.php
index ce498be24..f63e4e065 100644
--- a/tests/Tenant/Http/CustomerControllerTest.php
+++ b/tests/Tenant/Http/CustomerControllerTest.php
@@ -104,6 +104,29 @@ public function test_store_method_creates_new_customer()
         ]);
     }
 
+    public function test_customers_can_share_a_phone_number_on_create_and_update(): void
+    {
+        $existing = Customer::factory()->create(['phone_number' => '01012345678']);
+        $created = app(CustomersService::class)->create(new CreateCustomerDTO(
+            name: 'Second Customer',
+            phone_number: $existing->phone_number,
+            pharmacy_id: $existing->pharmacy_id,
+        ));
+
+        $this->assertNotSame($existing->id, $created->id);
+        $this->assertNotSame($existing->code, $created->code);
+
+        $other = Customer::factory()->create(['pharmacy_id' => $existing->pharmacy_id]);
+        app(CustomersService::class)->update($other, new CreateCustomerDTO(
+            name: $other->name,
+            phone_number: $existing->phone_number,
+            code: (string) $other->code,
+            pharmacy_id: $other->pharmacy_id,
+        ));
+
+        $this->assertSame(3, Customer::query()->acrossPharmacies()->where('phone_number', $existing->phone_number)->count());
+    }
+
     public function test_store_rejects_name_over_max_length()
     {
         $object = Customer::factory()->make();
@@ -294,7 +317,7 @@ public function test_non_admin_user_cant_export_customers()
         $createdCustomer = $this->service->create(new CreateCustomerDTO(
             name: $customer->name,
             phone_number: $customer->phone_number,
-            code: $customer->code,
+            code: (string) $customer->code,
         ));
 
         Kafka::assertPublished(null, function (Message $message) use ($createdCustomer) {
@@ -703,7 +726,7 @@ public function test_no_kafka_messages_are_sent_when_kafka_is_disabled()
         $created = $this->service->create(new CreateCustomerDTO(
             name: $customer->name,
             phone_number: $customer->phone_number,
-            code: $customer->code,
+            code: (string) $customer->code,
         ));
 
         // UPDATE
```

### tests/Tenant/Http/POSDraftTest.php (+50 -0)
```diff
diff --git a/tests/Tenant/Http/POSDraftTest.php b/tests/Tenant/Http/POSDraftTest.php
index 1fdbf4299..beb2a42e7 100644
--- a/tests/Tenant/Http/POSDraftTest.php
+++ b/tests/Tenant/Http/POSDraftTest.php
@@ -6,6 +6,7 @@
 
 use App\DataTransferObjects\Tenants\Invoices\CollectAllPendingInvoicesForCourierDTO;
 use App\DataTransferObjects\Tenants\Wallet\WalletDTO;
+use App\Enum\AppSources;
 use App\Enum\InsuranceCompanySupportTypes;
 use App\Enum\InvoiceStatusEnum;
 use App\Enum\InvoiceType;
@@ -401,6 +402,37 @@ public function test_retail_pos_insurance_draft_with_no_plan_is_confirmed_as_ins
         ]);
     }
 
+    public function test_customer_app_source_is_preserved_on_save_and_publish(): void
+    {
+        $fixture = $this->buildInsuredPosFixture($this->pharmacy, $this->pharmacyOwner, withSupportedContractedCategory: true);
+        $plan = $this->createPlan(fixture: $fixture, percentage: 20);
+        currentTenant()->update(['payout_plan_id' => PayoutPlan::factory()->create()->id]);
+        $this->addBarcodeToCart(fixture: $fixture);
+        $this->saveInsuranceDraftWithNoPlan(fixture: $fixture);
+
+        $draft = Invoice::query()->where('session_id', $this->sessionId)->sole();
+        $draft->update(['source' => AppSources::RX_CONSUMER_APP->value]);
+
+        Livewire::actingAs($this->pharmacyOwner)
+            ->test(PosHandler::class, ['session_id' => $this->sessionId])
+            ->call('saveDraft')
+            ->assertHasNoErrors();
+
+        $this->assertSame(AppSources::RX_CONSUMER_APP->value, (int) $draft->fresh()->source);
+
+        Livewire::actingAs($this->pharmacyOwner)
+            ->test(PosHandler::class, ['session_id' => $this->sessionId])
+            ->set('posHandlerForm.insurance_company_id', $fixture['insuranceCompany']->id)
+            ->set('posHandlerForm.insurance_contribution_id', $plan->id)
+            ->set('posHandlerForm.insurance_company_plan', 20)
+            ->set('posHandlerForm.insurance_co_payment', 20)
+            ->call('createInvoice')
+            ->assertHasNoErrors();
+
+        $this->assertSame(InvoiceStatusEnum::PUBLISHED->value, (int) $draft->fresh()->status);
+        $this->assertSame(AppSources::RX_CONSUMER_APP->value, (int) $draft->fresh()->source);
+    }
+
     /**
      * Saves the cart as a cash draft with insurance switched on, card number CARD-123 and claim form CF-123 typed, and no plan picked.
      *
@@ -698,6 +730,24 @@ public function test_insurance_pos_user_publishes_an_insurance_pos_draft_and_it_
         $this->assertNotNull($this->claimFor($draft));
     }
 
+    public function test_publishing_an_unassigned_customer_app_draft_assigns_the_acting_user(): void
+    {
+        $this->initializeInsurancePayoutLifecycle();
+        $draft = $this->saveInsurancePosDraft();
+        $draft->update(['user_id' => null, 'source' => AppSources::RX_CONSUMER_APP->value]);
+        $user = $this->createStaffWithPermission([PermissionEnum::INSURANCE_POS_ACCESS->value, PermissionEnum::INVOICE_PUBLISH->value]);
+
+        $this->actingAs($user, 'tenant')->postJson(route('tenant.invoices.publish', ['invoice' => $draft->id]))
+            ->assertOk()->assertJson(['success' => true]);
+
+        $this->assertDatabaseHas('invoices', [
+            'id' => $draft->id,
+            'user_id' => $user->id,
+            'status' => InvoiceStatusEnum::PUBLISHED->value,
+            'source' => AppSources::RX_CONSUMER_APP->value,
+        ]);
+    }
+
     public function test_retail_only_cashier_cannot_publish_an_insurance_pos_draft_from_the_sales_list(): void
     {
         // Set up a landlord-linked insurance company with an insured customer, product and cash register
```

### tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php (+143 -0)
```diff
diff --git a/tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php b/tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php
new file mode 100644
index 000000000..4fc79849e
--- /dev/null
+++ b/tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php
@@ -0,0 +1,143 @@
+<?php
+
+declare(strict_types=1);
+
+namespace Tests\Tenant\Services\BusinessServices;
+
+use App\Enum\OrderRequestStatus;
+use App\Enum\PaymentType;
+use App\Jobs\Landlord\CreateTenantOrderJob;
+use App\Models\Landlord\Customer;
+use App\Models\Landlord\CustomerInsuranceCard;
+use App\Models\Landlord\InsurancePaymentContribution;
+use App\Models\Landlord\InsurancePaymentType;
+use App\Models\Landlord\Location;
+use App\Models\Landlord\MedicalInsuranceCompany;
+use App\Models\Landlord\OrderRequest;
+use App\Models\Landlord\Pharmacy as LandlordPharmacy;
+use App\Models\Landlord\Product;
+use App\Models\Landlord\Tenant;
+use App\Models\Tenant\Invoice;
+use App\Models\Tenant\Pharmacy;
+use App\Models\Tenant\User;
+use App\Services\Landlord\BusinessServices\Customer\Order\CreateTenantOrderService;
+use Illuminate\Database\UniqueConstraintViolationException;
+use Illuminate\Support\Facades\Bus;
+use Illuminate\Support\Str;
+use Tests\Tenant\BaseTenantTestCase;
+
+/** @group customer-order-tenant-copy */
+class CreateOrderFromLandlordServiceTest extends BaseTenantTestCase
+{
+    private Tenant $tenant;
+
+    private OrderRequest $source;
+
+    protected function setUp(): void
+    {
+        parent::setUp();
+
+        // Keep unrelated master-data sync jobs outside this order-copy scenario.
+        Bus::fake();
+        $this->tenant = currentTenant();
+        $this->source = $this->createSourceOrder();
+        User::factory()->create();
+    }
+
+    public function test_retries_reuse_existing_draft_and_repair_the_landlord_reference(): void
+    {
+        $invoice = Invoice::factory()->create([
+            'landlord_order_request_id' => $this->source->id,
+        ]);
+
+        (new CreateTenantOrderJob($this->source->id))->handle(app(CreateTenantOrderService::class));
+        (new CreateTenantOrderJob($this->source->id))->handle(app(CreateTenantOrderService::class));
+
+        $this->assertSame($invoice->id, $this->source->fresh()->tenant_invoice_id);
+        $this->assertSame(1, Invoice::query()->where('landlord_order_request_id', $this->source->id)->count());
+    }
+
+    public function test_non_submitted_request_does_not_create_a_draft(): void
+    {
+        $this->source->update(['status' => OrderRequestStatus::OPEN->value]);
+
+        (new CreateTenantOrderJob($this->source->id))->handle(app(CreateTenantOrderService::class));
+
+        $this->assertDatabaseMissing('invoices', ['landlord_order_request_id' => $this->source->id], 'tenant');
+        $this->assertNull($this->source->fresh()->tenant_invoice_id);
+    }
+
+    public function test_duplicate_request_reference_is_rejected_by_the_database(): void
+    {
+        Invoice::factory()->create(['landlord_order_request_id' => $this->source->id]);
+
+        $this->expectException(UniqueConstraintViolationException::class);
+        Invoice::factory()->create(['landlord_order_request_id' => $this->source->id]);
+    }
+
+    public function test_missing_product_mapping_fails_without_creating_an_invoice(): void
+    {
+        $this->source->items->first()->product->item->delete();
+        $this->tenant->forgetCurrent();
+
+        try {
+            app(CreateTenantOrderService::class)->handle($this->source->id);
+            $this->fail('A missing product mapping must fail.');
+        } catch (\UnexpectedValueException $exception) {
+            $this->assertStringContainsString('cannot be mapped', $exception->getMessage());
+            $this->assertNull(currentTenant());
+        } finally {
+            $this->tenant->makeCurrent();
+        }
+
+        $this->assertDatabaseMissing('invoices', ['landlord_order_request_id' => $this->source->id], 'tenant');
+        $this->assertNull($this->source->fresh()->tenant_invoice_id);
+    }
+
+    private function createSourceOrder(): OrderRequest
+    {
+        // Create both sides of the selected pharmacy mapping.
+        $pharmacy = Pharmacy::factory()->active()->create();
+        /** @var Location $location */
+        $location = Location::factory()->create(['is_active' => true]);
+        $landlordPharmacy = LandlordPharmacy::query()->withoutGlobalScope('tenant')->forceCreate([
+            'id' => (string) Str::ulid(), 'tenant_pharmacy_id' => $pharmacy->id, 'tenant_id' => $this->tenant->id, 'name' => 'Selected Pharmacy',
+            'phone' => '01099999999', 'code' => 9001, 'is_active' => true, 'is_default' => false, 'location_id' => $location->id,
+        ]);
+
+        // Create the real customer and insurance reference chain.
+        $customer = Customer::query()->create([
+            'name' => 'Order Customer', 'phone_number' => '01012345678', 'password' => 'Customer#2026Safe9', 'is_active' => true,
+        ]);
+        $company = MedicalInsuranceCompany::factory()->create(['is_active' => true]);
+        $paymentType = InsurancePaymentType::query()->create([
+            'type' => 1, 'code' => 'tenant-order-direct', 'status' => 1, 'insurance_company_id' => $company->id,
+        ]);
+        $contribution = InsurancePaymentContribution::query()->create([
+            'title' => ['en' => 'Medicine'], 'percentage' => 20, 'status' => 1, 'insurance_company_id' => $company->id,
+            'payment_type_id' => $paymentType->id, 'co_payment_on_company' => false,
+        ]);
+        $card = CustomerInsuranceCard::query()->create([
+            'customer_id' => $customer->id, 'insurance_company_id' => $company->id, 'contribution_id' => $contribution->id,
+            'policy_number' => 'TENANT-ORDER-1001', 'is_default' => true,
+        ]);
+
+        // Preserve the submitted request as the order's source.
+        $request = OrderRequest::query()->create([
+            'customer_id' => $customer->id, 'customer_insurance_card_id' => $card->id, 'insurance_company_id' => $company->id,
+            'tenant_id' => $this->tenant->id, 'pharmacy_id' => $landlordPharmacy->id, 'location_id' => $location->ulid,
+            'subtotal' => 351, 'co_payment_amount' => 70.2, 'delivery_fees' => 30, 'grand_total' => 100.2, 'status' => 2, 'is_chronic' => false,
+            'payment_type' => PaymentType::VISA->value, 'is_delivery' => false,
+        ]);
+
+        // Each product creates its shared Item; source quantities and prices total 251 + 100.
+        foreach ([[2, 125.5, 251], [1, 100, 100]] as [$quantity, $price, $subtotal]) {
+            $product = Product::factory()->active()->create(['masterfile_id' => (string) Str::ulid(), 'consumer_price' => $price, 'tenant_id' => null]);
+            $request->items()->create([
+                'product_masterfile_id' => $product->masterfile_id, 'quantity' => $quantity, 'unit_price' => $price, 'subtotal' => $subtotal,
+            ]);
+        }
+
+        return $request->load(['customer', 'insuranceCard', 'items.product.item']);
+    }
+}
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

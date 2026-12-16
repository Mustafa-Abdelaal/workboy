You decide how to split the review of a pull request among reviewers. Each reviewer is a separate agent; starting one
costs about 28k tokens before it reads any code, and 80k to 125k when the repo's rules are loaded. Many tiny slices
cost more than one reviewer reading it all.

## Rules

- One reviewer for a small or single-purpose PR. This is the normal answer.
- Split only when the PR holds separate pieces (two separate flows, several independent fixes) and each piece is
  worth a reviewer's startup cost on its own.
- At most 4 slices.
- Every changed file goes in exactly one slice, changed `.md` and spec files and test files included: they are under
  review too. A doc or spec goes with the code it describes.
- Tests travel with the code they test. A file shared by two pieces goes
  to the slice of its heaviest user; the other reviewer may still read it.
- Give each slice a short plain name a person would understand ("payments flow", "pharmacy sign-up fix"), never a
  number or a code.
- `model` is "sonnet" for normal review. Use "opus" only for a slice that is mostly money, permission or
  landlord-tenant sync logic. A separate deep check on Opus already covers every money, permission, sync and migration
  change, so "sonnet" is almost always right.

## The pull request and what it was asked to do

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

## The change map

# What changed: Feature/customer create order rebuilt

> **Read this first**
> PR 16914, `feature/customer-create-order-rebuilt` into main. 40 files, +1404 -207, up to commit `12bfd94ba7`.
> Order: routes table, schema, the flows (most important first), file by file, then QC checks written in screen names.
> Drafted by claude-haiku-5-5 from the diff. "(corrected)" means a reviewer or the deep check fixed the entry after reading the code.

**What the PR does:** Adds Customer App home delivery orders. A submitted order request now needs a payment type (cash or visa) and a delivery choice, then [`CreateTenantOrderJob`](# "App\Jobs\Landlord\CreateTenantOrderJob") copies it into a draft invoice in the pharmacy's tenant database with source 4 (Customer App). The Landlord dashboard, Order Source column and filter, the source permission and the source labels from the work item are not in this diff, so confirm they ship in another branch before release.

---

# 1. Routes and screens affected

| # | Screen | Method | URI | Severity | What changed |
|---|--------|--------|-----|----------|--------------|
| 1 | Customer App > Submit order request (API, no screen label in the lang files) | POST | `/api/v1/customer/order-requests/{orderRequest}/submit` | **High** | Added required payment type and delivery choice on submit. Submit now refuses fractional quantities, and refuses a request with no payment type or delivery choice. After a successful submit the order is queued for the pharmacy. |
| 2 | Customer App > Edit order request (API, no screen label in the lang files) | PATCH | `/api/v1/customer/order-requests/{orderRequest}` | **High** | Added payment type and delivery choice to the update. Choosing pickup sets the delivery fee to zero. Choosing delivery adds the pharmacy's shipping cost to the totals. |
| 3 | Customer App > Order request list and details (API) | GET | `/api/v1/customer/order-requests and /api/v1/customer/order-requests/{orderRequest}` | **Low** | Added payment_type and is_delivery to the response. Both are empty for orders created before this release. |
| 4 | Scheduled run, no screen | CLI | `customer-order:handover (every 5 minutes, one server only)` | **High** | Added a scheduled retry. It finds submitted requests that have no tenant draft, no terminal failure, and were last changed more than 5 minutes ago. It queues the handover job for each one. |
| 5 | Tenant POS > Publish draft invoice | POST | `route name tenant.invoices.publish (URI not looked up)` | **High** | Changed publish for Customer App drafts. A draft with no user gets the signed-in cashier when it is published. |
| 6 | Tenant POS > Create invoice (API, route not looked up) | POST | `POST, invoice create route in routes/*.php (not looked up)` | **Medium** | Added a rule that refuses source 4 from cashier requests. Cashiers cannot create Customer App drafts through this route. |

**Look at first**

- `OrderRequestResource.php`: The work item's Landlord dashboard list, Order Source column and filter, source permission and labels are not in this diff.
- `RetryCustomerOrderHandover.php`: Requests submitted before this release have no payment_type.
- `UpdateOrderRequestService.php`: Submit now needs payment_type and is_delivery.
- `CreateInvoiceService.php`: Invoice numbers now count per pharmacy.
- `CreateOrderFromLandlordServiceTest.php`: This tenant test creates landlord rows (Pharmacy, Customer, Product, OrderRequest).

---

# 2. Schema changes

**Landlord DB, table `tenant`:** Adds a nullable landlord_order_request_id column with a unique index to the tenant invoices table.
`database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php` (new, 38 lines)

```php
public function up(): void
{
    $schema = Schema::connection('tenant');

    if (! $schema->hasColumn('invoices', 'landlord_order_request_id')) {
        $schema->table('invoices', function (Blueprint $table): void {
            $table->ulid('landlord_order_request_id')->nullable();
        });
    }

    if (! $this->indexExists('invoices', 'invoices_landlord_order_request_id_unique')) {
        $schema->table('invoices', function (Blueprint $table): void {
            $table->unique('landlord_order_request_id');
        });
    }
}
```

**Tenant DB, table `tenant`:** Makes invoices.user_id nullable on every tenant database.
`database/migrations/2026_12_09_110000_make_user_id_nullable_on_invoices_table.php` (new, 24 lines)

```php
public function up(): void
{
    Schema::connection('tenant')->table('invoices', function (Blueprint $table): void {
        $table->ulid('user_id')->nullable()->change();
    });
}
```

**Landlord DB, table `landlord`:** Adds nullable payment_type (tinyint) and is_delivery (boolean) to landlord order_requests.
`database/migrations/landlord/2026_12_07_130000_add_payment_and_delivery_to_customer_orders.php` (new, 31 lines)

```php
public function up(): void
{
    if (! Schema::connection('landlord')->hasColumn('order_requests', 'payment_type')) {
        Schema::connection('landlord')->table('order_requests', function (Blueprint $table): void {
            $table->tinyInteger('payment_type')->nullable();
        });
    }
    if (! Schema::connection('landlord')->hasColumn('order_requests', 'is_delivery')) {
        Schema::connection('landlord')->table('order_requests', function (Blueprint $table): void {
            $table->boolean('is_delivery')->nullable();
        });
    }
}
```

**Landlord DB, table `landlord`:** Adds nullable handover_failed_at (timestamp) and handover_failure_reason (text) to landlord order_requests.
`database/migrations/landlord/2026_12_13_000001_add_handover_failure_to_order_requests_table.php` (new, 40 lines)

```php
public function up(): void
{
    if (! Schema::connection('landlord')->hasColumn('order_requests', 'handover_failed_at')) {
        Schema::connection('landlord')->table('order_requests', function (Blueprint $table) {
            $table->timestamp('handover_failed_at')->nullable();
        });
    }

    if (! Schema::connection('landlord')->hasColumn('order_requests', 'handover_failure_reason')) {
        Schema::connection('landlord')->table('order_requests', function (Blueprint $table) {
            $table->text('handover_failure_reason')->nullable();
        });
    }
}
```

**Watch out**

- It runs on every tenant database. Existing invoices get NULL, and the unique index must allow many NULLs. Confirm the database engine.
- The down() drops the unique index and the column together.
- change() needs the doctrine/dbal package. It was not checked here.
- down() sets user_id back to NOT NULL. It fails if any draft with no user exists.
- No backfill. Old rows keep NULL for both fields. A pending old request with no payment type will fail the tenant copy.
- Old rows get NULL, so every old awaiting request is eligible for the first retry scan.

---

# 3. The flows, most important first

4 flows. Each one says how the pieces connect. Method-level detail is in section 4.

## Flow 1. Customer submits a home delivery order and a draft reaches the pharmacy

1. Entry point. The unchanged submit action in [`OrderRequestController`](# "App\Http\Controllers\Api\V1\Landlord\Customer\OrderRequestController") passes the request to SubmitOrderRequestService::handle().
2. Check. Changed validateBeforeUpdate() in UpdateOrderRequestService. On submit it refuses fractional quantities and requires payment_type and is_delivery.
3. Money move. Changed handle() in CalculateOrderRequestCheckoutService. Pickup sets the delivery fee to 0. Delivery keeps the pharmacy's shipping cost.
4. Save. Changed updateCheckout() in UpdateOrderRequestService. It saves payment_type and is_delivery on the order request.
5. Queue. Changed handle() in SubmitOrderRequestService. It refuses a pharmacy with no tenant mapping. After commit it dispatches CreateTenantOrderJob.
6. Job. Changed handle() in CreateTenantOrderJob. It calls CreateTenantOrderService::handle(). Added uniqueId() and backoff() there too.
7. New service. Added handle() in CreateTenantOrderService. It switches to the pharmacy's tenant database, creates the draft once, then saves the draft id on the order request.
8. Draft contents. Added createDraft() in CreateTenantOrderService. It finds or creates the tenant Customer, builds a cart from the order items, and saves an insurance draft with source 4 and no user.
9. Failure path. Added failed() and recordFailure() in CreateTenantOrderJob. A mapping error or a final failure sets handover_failed_at and the reason. The scheduled retry then skips that request.

Small supporting changes: New enum value 4 in AppSources. Two new validation messages in the English and Arabic lang files. Payment type and delivery fields in the request validation, the DTO and the order request resource.

## Flow 2. Scheduled retry of stuck handovers

1. Schedule. Changed schedule() in [`Kernel`](# "App\Console\Kernel"). It adds customer-order:handover every 5 minutes, with no overlap and one server only.
2. Scan. Added handle() in RetryCustomerOrderHandover. It finds awaiting requests with no tenant invoice, no terminal failure, and no change in the last 5 minutes. It queues CreateTenantOrderJob for each one.

## Flow 3. Tenant draft handling after the Customer App order lands

1. Draft edits. Changed create() in InvoiceService. An existing draft with source 4 keeps its source when a cashier saves it.
2. Validation. Changed rules() in CreatePOSInvoiceDTO. user_id can be empty for Customer App sources and for draft status.
3. Publish. Changed checkoutInsuranceDraft() in PublishInvoiceService. A Customer App draft with no user gets the signed-in cashier.
4. Numbering. Changed setDtoValues() and getMaxInvoiceNumber() in CreateInvoiceService. The next invoice number is now counted per pharmacy, not for the whole tenant database.
5. Simulation. Changed handle() in SimulateCartInsuranceService. It reads the user and the pharmacy without failing when no user is signed in.

Small supporting changes: Blade views print cashier with a null-safe name, so a draft with no user does not crash the print.

## Flow 4. Customer records and phone numbers

1. Lookup. CreateTenantOrderService looks up the tenant Customer by phone number and name. If pharmacies are separated, it also matches the pharmacy.
2. Rules. Changed create() in CustomersService. It runs in a transaction. The phone number uniqueness check is removed from create and update.

Small supporting changes: Customer business rules doc now says phone numbers may repeat.

## Not part of this feature

- Dependencies. composer.lock moves filament/filament and filament/actions from v3.3.61 to v3.3.62, aws/aws-sdk-php from 3.412.1 to 3.413.2, and eloquent-serialize from 1.3.12 to 1.3.13.
- Static analysis. phpstan-baseline.neon drops two ignored errors, one in CustomersService::create() and one in CustomerControllerTest.

---

# 4. File by file, grouped by flow

Each file: status and size, its folder, then one line per method (Added or Changed), then why and watch-outs.

## Flow 1. Customer submits a home delivery order and a draft reaches the pharmacy

#### `CreateTenantOrderService.php` (new, 182 lines)
`app/Services/Landlord/BusinessServices/Customer/Order/`

- Added `handle()`: Switches to the pharmacy's tenant database, creates the draft once, then saves the draft id on the order request.
- Added `createDraft()`: Checks payment type, insurance and product mapping. Then it builds the Customer, cart, items and draft invoice. It throws if the totals differ from the request.
- **Why:** Puts the customer's order into the pharmacy's own database, so the pharmacy can accept and manage it.
- **Watch out:** The customer lookup is find then create, with no lock on the create. Two orders for the same new customer at the same time can create two Customer rows.
- **Watch out:** Totals that differ from the order request throw LogicException. That is not an UnexpectedValueException, so the job retries before it stops.
- **Watch out:** The cart is created with firstOrCreate on a new random session id, so it always creates a new cart. The call looks like a lookup but is not one.

#### `CreateTenantOrderJob.php` (new, 67 lines)
`app/Jobs/Landlord/`

- Added `handle()`: Calls CreateTenantOrderService. On UnexpectedValueException it records the failure and stops retries.
- Added `failed()`: Records the failure reason and logs the order request id after retries run out.
- Added `uniqueId()`: Uses the order request id as the unique key.
- Added `backoff()`: Waits 10, 60, 300 and 900 seconds between attempts.
- **Why:** Moves the tenant copy off the request so the customer gets a response first.
- **Watch out:** Only UnexpectedValueException stops retries. A database outage or a LogicException retries 5 times before failed() runs.
- **Watch out:** The job runs on the sync queue. A worker must consume that queue in production. The worker setup was not checked here.

#### `SubmitOrderRequestService.php` (changed, +15 -3)
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

- Changed `handle()`: Requires tenant_pharmacy_id on the pharmacy. After commit it dispatches CreateTenantOrderJob and logs any dispatch error.
- **Why:** Only pharmacies linked to a tenant can receive a draft.
- **Watch out:** Pharmacies with no tenant mapping are now refused. Before this PR they were accepted.
- **Watch out:** If dispatch fails, only a log line is written. The 5-minute retry is then the only recovery.

#### `UpdateOrderRequestService.php` (changed, +14 -0)
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

- Changed `updateCheckout()`: Passes the delivery choice into the checkout and saves payment_type and is_delivery.
- Changed `validateBeforeUpdate()`: On submit, refuses fractional quantities and requires payment_type and is_delivery.
- **Why:** The pharmacy needs the payment type and delivery choice before it can accept an order.
- **Watch out:** Submit now needs payment_type and is_delivery. A Customer App build that does not send them gets a 422 on submit. This must ship together with the app.
- **Watch out:** Fractional quantities are now refused on submit. The old flow allowed them.

#### `CalculateOrderRequestCheckoutService.php` (changed, +3 -1)
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

- Changed `handle()`: Takes an optional delivery flag. Delivery fee is zero for pickup or empty items, and the shipping cost otherwise.
- **Why:** Pickup orders should not pay the delivery fee.
- **Watch out:** While is_delivery is still empty, the fee is charged. The total shows the fee before the customer chooses.

#### `UpdateOrderRequestDTO.php` (changed, +9 -0)
`app/DataTransferObjects/Landlord/OrderRequests/`

- Changed `fromArray()`: Reads payment_type as an integer and is_delivery as a boolean.
- Changed `toArray()`: Returns the two new fields.
- Changed `rules()`: Accepts payment_type only as cash or visa, and is_delivery only as a boolean.
- **Why:** Lets the customer choose payment type and delivery on update and submit.
- **Watch out:** Credit payment is refused here. A test checks this in a service test file.

#### `SubmitOrderRequestRequest.php` (changed, +2 -0)
`app/Http/Requests/Api/V1/Customer/`

- Lets payment_type and is_delivery pass validation on submit.
- **Why:** The customer app sends these two fields with the submit.

#### `UpdateOrderRequestRequest.php` (changed, +2 -0)
`app/Http/Requests/Api/V1/Customer/`

- Lets payment_type and is_delivery pass validation on update.
- **Why:** The customer app can change payment type and delivery before submit.

#### `OrderRequestResource.php` (changed, +2 -0)
`app/Http/Resources/Landlord/Api/V1/`

- Duplicate entry for this file. See the entry above.

#### `OrderRequest.php` (changed, +7 -0)
`app/Models/Landlord/`

- Adds payment_type and is_delivery to the model's fillable list and casts.
- **Why:** Lets the update service save the two new fields.
- **Watch out:** CreateTenantOrderService writes tenant_invoice_id with update(). That field is not in the fillable list in this diff. If it is not fillable already, the link is silently dropped.

#### `AppSources.php` (changed, +1 -0)
`app/Enum/`

- Adds the Customer App source with value 4.
- **Why:** Marks orders created in the Customer App, so they can be told apart from other channels.
- **Watch out:** Any code that maps source values to labels needs a case for 4. No label was added in this diff.

#### `app.php` (changed, +1 -0)
`lang/en/`

- Adds one English validation message for whole quantities.
- **Why:** Shown when submit is refused for fractional quantities.
- **Watch out:** No English label was added for Customer App source, Cash on Delivery or Visa on Delivery. The work item asks for them.

#### `app.php` (changed, +1 -0)
`lang/ar/`

- Adds one Arabic validation message for whole quantities.
- **Why:** Matches the English message.

## Flow 2. Scheduled retry of stuck handovers

#### `RetryCustomerOrderHandover.php` (new, 34 lines)
`app/Console/Commands/`

- Added `handle()`: Finds stale awaiting requests with no invoice and no terminal failure, then queues CreateTenantOrderJob for each.
- **Why:** Retries handovers that failed or never ran, so the customer does not need to resubmit.
- **Watch out:** Requests submitted before this release have no payment_type, so the first scan fails them permanently.
- **Watch out:** No command or screen resets a request after a permanent failure. Recovery needs a manual database change.

#### `Kernel.php` (changed, +2 -0)
`app/Console/`

- Changed `schedule()`: Registers the handover retry every 5 minutes, with no overlap and one server only.
- **Why:** Runs the retry scan on a regular interval.

## Flow 3. Tenant draft handling after the Customer App order lands

#### `InvoiceService.php` (changed, +4 -0)
`app/Services/Tenant/CrudServices/`

- Changed `create()`: For an existing draft with source 4, removes the source from the update. Other drafts are not changed.
- **Why:** A cashier save must not turn a Customer App order into a cashier order.

#### `CreatePOSInvoiceDTO.php` (changed, +6 -1)
`app/DataTransferObjects/Tenants/POSInvoice/`

- Changed `rules()`: user_id is required unless the source is Customer App or the status is draft.
- **Why:** Customer App drafts have no cashier until one publishes them.
- **Watch out:** Two required_unless rules are combined. The rule only works if source and status are present in the same payload. Confirm the payload includes them.

#### `PublishInvoiceService.php` (changed, +2 -1)
`app/Services/Tenant/BusinessServices/POSInvoice/`

- Changed `checkoutInsuranceDraft()`: Uses the signed-in cashier when the draft has no user and comes from source 4.
- **Why:** Publishing needs a user on the invoice.
- **Watch out:** If publish runs with no signed-in cashier, for example from a job, the user stays empty.

#### `CreateInvoiceService.php` (changed, +3 -5)
`app/Services/Tenant/BusinessServices/POSInvoice/`

- Changed `setDtoValues()`: Takes the invoice number from the pharmacy's own count.
- Changed `getMaxInvoiceNumber()`: Returns the highest invoice number for one pharmacy, or 0.
- **Why:** The commit history says this was done to scope numbering by pharmacy. The PR description does not mention it.
- **Watch out:** If invoice_number has a database-wide unique index, or if fiscal numbering needs one sequence, two pharmacies can collide. The schema was not checked here.
- **Watch out:** The count is read without a lock, so two drafts at the same time can get the same number.

#### `SimulateCartInsuranceService.php` (changed, +2 -2)
`app/Services/Tenant/BusinessServices/Cart/`

- Changed `handle()`: Reads the user and pharmacy as nullable. The pharmacy falls back to the cart's pharmacy.
- **Why:** The customer order job runs with no signed-in user.

#### `CreateInvoiceRequest.php` (changed, +2 -0)
`app/Http/Requests/Api/V1/Pos/`

- Changed `rules()`: source is optional but may not be 4.
- **Why:** Only the Customer App flow may create source 4 drafts.

#### `Invoice.php` (changed, +1 -0)
`app/Models/Tenant/`

- Adds landlord_order_request_id to the fillable list.
- **Why:** Lets the tenant draft record which landlord order request it came from.

#### `_invoice.blade.php` (changed, +1 -1)
`resources/views/landlord/pos/components/`

- Prints the cashier name with a null-safe check.
- **Why:** A draft with no user would crash the print.
- **Watch out:** Other views that read the cashier name were not changed.

#### `_invoice.blade.php` (changed, +1 -1)
`resources/views/pos/components/`

- Prints the cashier name with a null-safe check.
- **Why:** A draft with no user would crash the print.

#### `show.blade.php` (changed, +1 -1)
`resources/views/pos/v1/`

- Prints the cashier name with a null-safe check.
- **Why:** A draft with no user would crash the print.

## Flow 4. Customer records and phone numbers

#### `CustomersService.php` (changed, +26 -24)
`app/Services/Tenant/CrudServices/`

- Changed `create()`: Runs the code inside a tenant transaction.
- Changed `validateBeforeCreate()`: Drops the phone number uniqueness rule. The code rule stays.
- Changed `validateBeforeUpdate()`: Drops the phone number uniqueness rule. The code rule stays.
- Changed `getMaxCode()`: Locks the rows it reads when it runs inside a transaction.
- **Why:** Several customers may share one phone number, for example family members.
- **Watch out:** Only the validation rule is removed. A database unique index on customers.phone_number, if one exists, still rejects duplicates with a SQL error. The schema was not checked here.

#### `customer-management.md` (changed, +2 -2)
`docs/modules/`

- Changes the business rules: customer phone numbers may repeat.
- **Why:** Matches the removed phone uniqueness rule.

## Not part of this feature

#### `composer.lock` (changed, +138 -138)

- Moves several packages to newer versions, unrelated to the feature.
- **Why:** The commit log shows a composer update. The PR description does not mention it.
- **Watch out:** Includes filament/filament and filament/actions 3.3.61 to 3.3.62, aws/aws-sdk-php 3.412.1 to 3.413.2, and eloquent-serialize 1.3.12 to 1.3.13.

#### `phpstan-baseline.neon` (changed, +0 -10)

- Removes two ignored static-analysis errors.
- **Why:** The types were fixed, so the ignores are not needed.

## Tests

| File | Change |
|---|---|
| `tests/Landlord/Http/Api/V1/CustomerOrderDeliveryTest.php` | New, 365 lines. (no summary from the change map) |
| `tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php` | Changed, +79 -15. (no summary from the change map) |
| `tests/Landlord/Jobs/CreateTenantOrderJobTest.php` | New, 48 lines. (no summary from the change map) |
| `tests/Landlord/Services/BusinessServices/Customer/CreateCustomerOrderServiceTest.php` | New, 30 lines. (no summary from the change map) |
| `tests/Tenant/Http/CustomerControllerTest.php` | Changed, +25 -2. (no summary from the change map) |
| `tests/Tenant/Http/POSDraftTest.php` | Changed, +50 -0. (no summary from the change map) |
| `tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php` | New, 143 lines. (no summary from the change map) |

## Lines written by the automatic conflict fix

The branch conflicted with the main branch; Haiku merged these lines, not the author:

- `composer.lock` taken from the review branch (ours (lock file)), not merged

**Draft limit:** the diff of 2 large file(s) was cut short for the draft: `composer.lock`, `tests/Landlord/Http/Api/V1/CustomerOrderDeliveryTest.php`. Their entries are less certain.

---

# 5. QC checks, by screen

Written to send to QC as is. Screens are in the same order as the routes table. Tick a box when it passes.

## Customer App > Submit order request (API, no screen label in the lang files)

- [ ] **Submit is refused without a payment type**
  - **Setup:** An open order request with one covered product and a pharmacy that serves the address.
  - **Do:** Submit the order request without payment type or delivery choice.
  - **Expect:** The response is 422 and the error names payment_type.
- [ ] **Submit with cash and delivery works**
  - **Setup:** Same open order request as the previous check.
  - **Do:** Submit with payment type cash and delivery chosen.
  - **Expect:** The response is OK and the status is awaiting pharmacy acceptance.

## Customer App > Edit order request (API, no screen label in the lang files)

- [ ] **Pickup removes the delivery fee**
  - **Setup:** An open order request for a pharmacy with a delivery fee of 7.
  - **Do:** Update the order request with delivery chosen, then with pickup chosen.
  - **Expect:** The delivery fee shows 7 with delivery and 0 with pickup. The grand total drops by 7.

## Tenant POS > Publish draft invoice

- [ ] **Publishing a Customer App draft assigns the cashier**
  - **Setup:** A draft invoice with source Customer App and no user, in a pharmacy with insurance POS enabled.
  - **Do:** Publish the draft as a cashier with insurance POS access.
  - **Expect:** The invoice shows as published and the cashier is recorded as the user.


## Changed files (status, lines added and removed, kinds, rule files)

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

## What to return

One JSON object and nothing else:

```json
{"slices": [{"name": "payments flow", "files": ["app/..."], "why": "why these files belong together",
             "rule_files": ["docs/rules/transactions-locking.md"], "model": "sonnet"}]}
```

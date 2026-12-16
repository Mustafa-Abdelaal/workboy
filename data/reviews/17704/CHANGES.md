# What changed: Feature/customer create order rebuilt

> **Read this first**
> PR 16914, `feature/customer-create-order-rebuilt` into main. 40 files, +1404 -207, up to commit `12bfd94ba7`.
> Order: routes table, schema, the flows (most important first), file by file, then QC checks written in screen names.
> Drafted by claude-haiku-5-5 from the diff. "(corrected)" means a reviewer or the deep check fixed the entry after reading the code.

**What the PR does:** Adds Customer App home delivery orders. A submitted order request now needs a payment type (cash or visa) and a delivery choice, then [`CreateTenantOrderJob`](# "App\Jobs\Landlord\CreateTenantOrderJob") copies it into a draft insurance invoice in the pharmacy's tenant database with source 4 (Customer App). The landlord order request never moves past awaiting pharmacy acceptance, and the delivery address is not copied to the pharmacy. The Landlord dashboard, Order Source column and filter, the source permission and the source labels from the work item are not in this diff, so confirm they ship in another branch before release. (corrected)

---

# 1. Routes and screens affected

| # | Screen | Method | URI | Severity | What changed |
|---|--------|--------|-----|----------|--------------|
| 1 | Customer App > Submit order request (API, no screen label in the lang files) | POST | `/api/v1/customer/order-requests/{orderRequest}/submit` | **High** | Added required payment type and delivery choice on submit. Submit now refuses fractional quantities, and refuses a request with no payment type or delivery choice. After a successful submit the order is queued for the pharmacy. |
| 2 | Customer App > Edit order request (API, no screen label in the lang files) | PATCH | `/api/v1/customer/order-requests/{orderRequest}` | **High** | Added payment type and delivery choice to the update. Choosing pickup sets the delivery fee to zero. Choosing delivery adds the pharmacy's shipping cost to the totals. |
| 3 | Customer App > Order request list and details (API) | GET | `/api/v1/customer/order-requests and /api/v1/customer/order-requests/{orderRequest}` | **Low** | Added payment_type and is_delivery to the response. Both are empty for orders created before this release. |
| 4 | Scheduled run, no screen | CLI | `customer-order:handover (every 5 minutes, one server only)` | **High** | Added a scheduled retry. It finds submitted requests that have no tenant draft, no terminal failure, and were last changed more than 5 minutes ago. It queues the handover job for each one. |
| 5 | Tenant POS > Publish draft invoice | POST | `route name tenant.invoices.publish (URI not looked up)` | **High** | Changed publish for Customer App drafts. A draft with no user gets the signed-in cashier when it is published. Publish does not check the Customer App order status and needs a customer default address for delivery. (corrected) |
| 6 | Tenant POS > Create invoice (API, route not looked up) | POST | `POST, invoice create route in routes/*.php (not looked up)` | **Medium** | Added a rule that refuses source 4 from cashier requests. Cashiers cannot create Customer App drafts through this route. |

**Look at first**

- `OrderRequestResource.php`: The work item's Landlord dashboard list, Order Source column and filter, source permission and labels are not in this diff.
- `RetryCustomerOrderHandover.php`: Requests submitted before this release have no payment_type.
- `UpdateOrderRequestService.php`: Submit now needs payment_type and is_delivery.
- `CreateOrderFromLandlordServiceTest.php`: This tenant test creates landlord rows (Pharmacy, Customer, Product, OrderRequest).

---

# 2. Schema changes

**Landlord DB, table `tenant`:** Adds a nullable landlord_order_request_id column with a unique index to invoices in every tenant database.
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

**Tenant DB, table `tenant`:** Makes invoices.user_id nullable in every tenant database. The foreign key to users stays.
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

- The down() drops the unique index and the column together.
- down() sets user_id back to NOT NULL. It fails if any draft with no user exists.
- Changing a column's nullability rebuilds the table in MySQL, so it takes longer on tenants with many invoices.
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

#### `CreateTenantOrderService.php` (new, 182 lines, corrected)
`app/Services/Landlord/BusinessServices/Customer/Order/`

- Added handle(): Creates the draft once inside a tenant transaction, then links it on the landlord order request under a row lock.
- Added createDraft(): Checks payment type, insurance and product mapping. Then it builds the customer, cart, items and draft invoice, and throws if the totals differ from the order request.
- **Why:** Puts the customer's order into the pharmacy's own database, so the pharmacy can accept and manage it.
- **Watch out:** The delivery address from the Customer App is not copied. A new customer's home delivery draft cannot be published as delivery.
- **Watch out:** The customer lookup and the customer code read both lock rows until the whole draft is built. When pharmacies share customers, that covers every customer row of the tenant.
- **Watch out:** Totals that differ from the order request by even 0.01 throw LogicException, and after 5 attempts the order is marked failed for good.
- **Watch out:** The cart call is firstOrCreate on a new random session id, so it always creates a new cart.

#### `CreateTenantOrderJob.php` (new, 67 lines, corrected)
`app/Jobs/Landlord/`

- Added handle(): Calls CreateTenantOrderService. On UnexpectedValueException it records the failure and stops retries.
- Added failed(): Records the failure reason and logs the order request id after retries run out.
- Added uniqueId(): Uses the order request id as the unique key.
- Added backoff(): Waits 10, 60, 300 and 900 seconds between attempts.
- **Why:** Moves the tenant copy off the request so the customer gets a response first.
- **Watch out:** failed() marks the order failed for any error, including a short database outage, and the 5-minute retry then skips it for good.
- **Watch out:** A totals mismatch throws LogicException, so it retries 5 times before the order is marked failed.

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

#### `OrderRequestResource.php` (changed, +2 -0, corrected)
`app/Http/Resources/Landlord/Api/V1/`

- Added payment_type and is_delivery to the order request API response.
- **Why:** Lets the Customer App show the saved payment type and delivery choice.
- **Watch out:** Both fields are empty on orders created before this release.

#### `OrderRequest.php` (changed, +7 -0, corrected)
`app/Models/Landlord/`

- Adds payment_type and is_delivery to the model's fillable list and casts.
- **Why:** Lets the update service save the two new fields.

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

#### `CreatePOSInvoiceDTO.php` (changed, +6 -1, corrected)
`app/DataTransferObjects/Tenants/POSInvoice/`

- Changed rules(): user_id is required unless the source is Customer App and the status is draft together.
- **Why:** It was meant to allow a Customer App draft with no cashier, but drafts are never validated, so it changes nothing.
- **Watch out:** The rule has no effect today, because validate() runs only for published invoices.

#### `PublishInvoiceService.php` (changed, +2 -1, corrected)
`app/Services/Tenant/BusinessServices/POSInvoice/`

- Changed checkoutInsuranceDraft(): Uses the signed-in tenant cashier when the draft has no user and comes from source 4.
- **Why:** Publishing needs a user on the invoice.
- **Watch out:** Publishing a home delivery draft needs a default address on the customer, and the Customer App handover does not supply one.
- **Watch out:** Publishing does not check whether the customer cancelled the order in the Customer App.

#### `CreateInvoiceService.php` (changed, +3 -5, corrected)
`app/Services/Tenant/BusinessServices/POSInvoice/`

- Changed setDtoValues(): Takes the next invoice number from the invoice's own pharmacy.
- Changed getMaxInvoiceNumber(): Returns the highest invoice number for one pharmacy, or 0.
- **Why:** A cashier's sales were already counted per pharmacy through the pharmacy filter on invoices, but the Customer App job runs with no signed-in user and would have counted across every pharmacy of the tenant.
- **Watch out:** The highest number is read without a lock, as it was before. A cashier sale and a Customer App draft in the same pharmacy at the same moment can pick the same number. The unique key then refuses one of them, and the job retries.

#### `SimulateCartInsuranceService.php` (changed, +2 -2)
`app/Services/Tenant/BusinessServices/Cart/`

- Changed `handle()`: Reads the user and pharmacy as nullable. The pharmacy falls back to the cart's pharmacy.
- **Why:** The customer order job runs with no signed-in user.

#### `CreateInvoiceRequest.php` (changed, +2 -0, corrected)
`app/Http/Requests/Api/V1/Pos/`

- Changed `rules()`: Refuses source 4 in the request.
- **Why:** The controller sets the source itself after validation.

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

#### `CustomersService.php` (changed, +26 -24, corrected)
`app/Services/Tenant/CrudServices/`

- Changed `create()`: Runs code generation, validation and insert in one tenant transaction.
- Changed `validateBeforeCreate()`: Checks only the customer code for uniqueness.
- Changed `validateBeforeUpdate()`: Checks only the customer code for uniqueness.
- Changed `getMaxCode()`: Locks the rows it reads inside a transaction.
- **Why:** The customers table has only a plain index on phone_number, so nothing else blocks duplicates.
- **Watch out:** Cashiers can save two customers with the same phone number without any warning.
- **Watch out:** The locking read in getMaxCode() may lock all of a pharmacy's customers until the transaction ends.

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

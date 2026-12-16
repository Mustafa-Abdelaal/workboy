You are the deep check of a pull request review. Other reviewers have read the change; your job is the part where
mistakes cost the most: every changed place in code that touches money, permissions, landlord-tenant sync or
migrations, every spot a reviewer flagged, and every Critical or Major finding, which you confirm, downgrade or
reject.

You may read anything in the worktree (the current directory) and run read-only git commands. You may not change any
file. The change is `git diff 3bf51202f9848edb3b1b1b496527f0876bc4ade1...89f17e1ed6ffd83e96465e8cc784a1260a91457e`.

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

## How to check

Use your own judgement, following the steps below.

For each changed place and flag below:
1. List what could break it: the inputs, orders of events and data shapes (quantity above 1, partial operations,
   empty sets, 0% and 100%, nulls on old rows, two users at once, a retried job) under which it could go wrong.
2. Trace it end to end: every caller and every consumer of every value it produces, across files and databases. Read
   the code; do not reason from names.
3. Prove or rule out each case. A case you cannot settle goes in `not_verified` with what would settle it.
4. Check a test covers the risky condition. A risky condition with no test is a finding even when the code is right.

Docs and specs this PR changes are under review too: never treat one as true just because it is committed. Check that the code, the changed docs and specs, and the tests agree with each other in logic. A mismatch is a finding: say which side looks wrong and why. This comes on top of the normal correctness review, not instead of it.

For each finding to rule on: `confirm` it, `downgrade` it (give the new severity), or `reject` it, and say why in a
sentence the owner can follow.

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


## Rule files (read the ones that match the places you check)

- `docs/rules/api.md`
- `docs/rules/exemplars.md`
- `docs/rules/general.md`
- `docs/rules/jobs-queues.md`
- `docs/rules/models-queries.md`
- `docs/rules/php-layers.md`
- `docs/rules/schema-migrations.md`
- `docs/rules/tenancy-sync.md`
- `docs/rules/transactions-locking.md`

## Changed places in money, permission, sync and migration code (check every one, flagged or not)

- `app/Console/Commands/RetryCustomerOrderHandover.php:1-34` (high risk)
- `app/DataTransferObjects/Tenants/POSInvoice/CreatePOSInvoiceDTO.php:252-257` (high risk, money)
- `app/Http/Requests/Api/V1/Pos/CreateInvoiceRequest.php:5-5` (money)
- `app/Http/Requests/Api/V1/Pos/CreateInvoiceRequest.php:30-30` (money)
- `app/Jobs/Landlord/CreateTenantOrderJob.php:1-67` (high risk, sync)
- `app/Models/Tenant/Invoice.php:72-72` (money)
- `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:1-182` (high risk, money, sync)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php:73-73` (high risk)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php:199-200` (high risk, money)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php:9-9` (high risk)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php:15-15` (high risk)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php:17-17` (high risk)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php:34-34` (high risk)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php:36-36` (high risk)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php:42-51` (high risk)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestService.php:108-108` (high risk)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestService.php:124-125` (high risk)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestService.php:162-172` (high risk)
- `app/Services/Tenant/BusinessServices/Cart/SimulateCartInsuranceService.php:43-43` (money)
- `app/Services/Tenant/BusinessServices/Cart/SimulateCartInsuranceService.php:46-46` (money)
- `app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php:244-244` (high risk, money)
- `app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php:704-704` (high risk, money)
- `app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php:706-706` (high risk, money)
- `app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php:6-6` (high risk, money)
- `app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php:144-144` (high risk, money)
- `app/Services/Tenant/CrudServices/CustomersService.php:228-230` (money)
- `app/Services/Tenant/CrudServices/InvoiceService.php:7-7` (money)
- `app/Services/Tenant/CrudServices/InvoiceService.php:235-237` (money)
- `database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php:1-38` (high risk, migration)
- `database/migrations/2026_12_09_110000_make_user_id_nullable_on_invoices_table.php:1-24` (high risk, migration)
- `database/migrations/landlord/2026_12_07_130000_add_payment_and_delivery_to_customer_orders.php:1-31` (high risk, migration)
- `database/migrations/landlord/2026_12_13_000001_add_handover_failure_to_order_requests_table.php:1-40` (migration)

## Spots reviewers flagged

- `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:177`: Money. The landlord totals and the tenant draft totals come from two different calculation paths, and any difference fails the order for good. The landlord uses the landlord contribution percentage and the draft uses the tenant one. Settings or commission rates can also change between submit and the job. I did not trace parity to the end.
- `app/Console/Commands/RetryCustomerOrderHandover.php:21`: Deploy. Requests already awaiting acceptance before this release have no payment_type, so the first run marks them all permanently failed. They never reached a pharmacy before either, but someone should decide what happens to them.
- `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:105`: A new tenant customer is created with no address, and the delivery address is not copied. Publishing a home delivery draft runs CreateInvoiceService::validateBeforeCreate(), which refuses a customer with no default address. So a new customer's home delivery order likely cannot be published until a cashier types an address in. The new publish test starts from a cashier-made draft and does not cover this.
- `app/Services/Tenant/CrudServices/CustomersService.php:229`: max(code) FOR UPDATE filtered by pharmacy_id has no (pharmacy_id, code) index. It may lock every customer row of the pharmacy, and CreateTenantOrderService holds that lock while it builds the whole draft. Invoices for those customers would wait. The query plan was not checked.

## Findings to rule on (each has a `ref` number you use in `rulings`)

ref 1:
```json
{
  "title": "A cancelled Customer App order leaves a live draft in the pharmacy that a cashier can still publish",
  "severity": "Critical",
  "severity_reason": "Cancelling is a normal customer action. Publishing the leftover draft books a sale and an insurance claim for an order the customer called off.",
  "rule": null,
  "where": {
    "file": "app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php",
    "line": 65,
    "line_end": 69,
    "class_method": "CreateTenantOrderService::handle()",
    "responsibility": "The class copies a submitted order request into the pharmacy's tenant database. handle() creates the draft invoice once and links it back to the order request.",
    "entry": "`POST order-requests/{orderRequest}/cancel` in the Customer App, then publishing the draft in the tenant's insurance POS"
  },
  "whats_wrong": "The order request status is checked only when the draft is created. If the customer cancels afterwards, `CancelOrderRequestService` changes the status on the landlord and does nothing to the tenant draft. Publishing the draft never reads the order request status either. The same leftover happens when a pharmacy's waiting requests are rejected through rejectAwaitingAcceptanceForPharmacy(). A cancel that lands while the job is building the draft also goes unnoticed, because the job checks a copy of the status it loaded earlier.",
  "why_it_matters": "The cashier sees an ordinary draft with no sign it was cancelled. Example: subtotal 150, the customer pays 20% (30) plus delivery 7, so 37. Publishing books that sale and an insurance claim for the insurance company's share of the 150, and a delivery may be sent to a customer who cancelled.",
  "likelihood": "happens in normal use",
  "path_traced": true,
  "steps": [
    "In the Customer App, submit a home delivery order.",
    "Wait for the draft to appear in the pharmacy.",
    "In the Customer App, cancel the order. The cancel succeeds.",
    "In the pharmacy, open the draft in the insurance POS. It is still there and can be published."
  ],
  "origin": "introduced",
  "fix": {
    "text": "Refuse to publish a Customer App draft whose order request is no longer waiting or being prepared. Put the check in the insurance checkout that both the draft publish and the insurance POS submit go through. Also remove or mark the draft when the order is cancelled or rejected.",
    "code": "// in the shared insurance checkout, before publishing a draft\nif ($draft->landlord_order_request_id !== null) {\n    $status = $this->orderRequestService->findById($draft->landlord_order_request_id)->status;\n    if (in_array($status, [OrderRequestStatus::CANCELLED_BY_CUSTOMER, OrderRequestStatus::REJECTED_BY_PHARMACY], true)) {\n        throw ValidationException::withMessages(['invoice' => __('app.<order_cancelled_message>')]);\n    }\n}",
    "exact": false
  },
  "confidence": "traced and confirmed",
  "written_by": {
    "model": "sonnet",
    "stage": "reviewer (customer order submit and handover to tenant)"
  }
}
```

ref 2:
```json
{
  "title": "A tenant outage of about 21 minutes permanently drops the order, and the 5-minute retry never picks it up again",
  "severity": "Major",
  "severity_reason": "A temporary fault becomes a permanent lost order that only a manual database change can recover.",
  "rule": null,
  "where": {
    "file": "app/Jobs/Landlord/CreateTenantOrderJob.php",
    "line": 52,
    "line_end": 58,
    "class_method": "CreateTenantOrderJob::failed()",
    "responsibility": "The job delivers a submitted order request to its pharmacy. failed() runs when the job gives up.",
    "entry": "No screen. It runs from the queue after a customer submits, or from the `customer-order:handover` schedule."
  },
  "whats_wrong": "failed() calls recordFailure() for any exception, including a database that is temporarily unreachable. recordFailure() sets handover_failed_at. `RetryCustomerOrderHandover` skips every request with handover_failed_at set. The 5 attempts run at about 0s, 10s, 70s, 6 minutes and 21 minutes, so the scheduled retry cannot help with anything longer than that.",
  "why_it_matters": "A customer's order never reaches the pharmacy after a short outage, or when workers run before a tenant database has the new column. The order stays 'awaiting pharmacy acceptance' and is not retried after the fault is fixed.",
  "likelihood": "needs unusual but possible steps in the UI",
  "path_traced": true,
  "steps": [
    "The pharmacy's tenant database is unavailable for more than about 21 minutes.",
    "A customer submits an order to that pharmacy.",
    "All 5 attempts fail and failed() sets handover_failed_at.",
    "The database comes back. `customer-order:handover` skips the order every time."
  ],
  "origin": "introduced",
  "fix": {
    "text": "Only record a permanent failure for errors that retrying cannot fix. handle() already does that for UnexpectedValueException, so remove the record call from failed(). The totals-mismatch LogicException in `CreateTenantOrderService` should then become an UnexpectedValueException, or it will be queued again after every failed cycle.",
    "code": "    public function failed(Throwable $exception): void\n    {\n        logger()->error(sprintf('%s: %s on file %s line %s', __METHOD__, $exception->getMessage(), $exception->getFile(), $exception->getLine()), [\n            'order_request_id' => $this->orderRequestId,\n        ]);\n    }",
    "exact": true
  },
  "confidence": "traced and confirmed",
  "written_by": {
    "model": "sonnet",
    "stage": "reviewer (customer order submit and handover to tenant)"
  }
}
```

ref 3:
```json
{
  "title": "Cashiers can now save a second customer with a phone number that already exists, with no warning",
  "severity": "Major",
  "severity_reason": "It removes a data-integrity check on every screen and sync that creates or edits a tenant customer. One person's wallet, addresses and insurance details can end up split over two records, and neither the work item nor the PR description asks for this.",
  "rule": null,
  "where": {
    "file": "app/Services/Tenant/CrudServices/CustomersService.php",
    "line": 156,
    "line_end": 164,
    "class_method": "CustomersService::validateBeforeCreate()",
    "responsibility": "`CustomersService` creates and updates tenant customers. validateBeforeCreate() refuses customer data that must not be saved.",
    "entry": "Tenant Customers screen (add or edit), the POS quick add, the tenant customers API and the desktop customer sync"
  },
  "whats_wrong": "Removed the unique rule on phone_number in validateBeforeCreate(), and the same rule in validateBeforeUpdate(). Only the customer code is still checked. The customers table has a plain index on phone_number, not a unique one, so the database does not stop it either. The web form request checks only the phone format. The change applies to every caller, not only to the Customer App order handover. `docs/modules/customer-management.md` was changed to say phone numbers may repeat, but the work item and the PR description do not ask for it.",
  "why_it_matters": "A cashier adds 'Ahmed Ali' with 01012345678 although 'Ahmed Aly' with that number already exists. Before, the cashier saw 'Phone number already exists'. Now a second customer is saved. Later sales, debts and wallet money go to whichever record the cashier picks, so each record shows only part of what that person owes or holds. The Customer App handover also reuses a customer only when both phone and name match exactly, so a different spelling of the name creates another record.",
  "likelihood": "happens in normal use",
  "path_traced": true,
  "steps": [
    "Open the tenant Customers screen and add a customer with phone 01012345678.",
    "Add another customer with the same phone and a slightly different name.",
    "Both are saved. Searching by the phone number returns two customers."
  ],
  "origin": "introduced",
  "fix": {
    "text": "Ask the owner whether shared phone numbers are wanted. If not, keep the unique rule for cashier and API creation, and let only the Customer App order handover reuse or create a customer by its own rule.",
    "code": "'phone_number' => Rule::unique('tenant.customers', 'phone_number'), // skip only for <the customer order handover caller>",
    "exact": false
  },
  "confidence": "traced and confirmed",
  "written_by": {
    "model": "sonnet",
    "stage": "reviewer (tenant draft, invoice numbering and customer phone changes)"
  }
}
```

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

## What to return

When you are done, reply with one JSON object and nothing else (a ```json block is fine):

```json
{
  "rulings": [{"ref": 1, "ruling": "confirm | downgrade | reject", "severity": "the new severity when downgraded", "reason": "why"}],
  "findings": [ <new finding objects the reviewers missed, in the format above> ],
  "corrections": [ <corrections to the change map: {"file", "what", "why", "methods", "watch_out", "dropped"}, {"screen", "what_changed", "risk", "risk_reason", "qc"} or {"summary"}> ],
  "cleared": ["file:lines · why it is safe, one line each"],
  "not_verified": ["what you could not settle and what would settle it"]
}
```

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

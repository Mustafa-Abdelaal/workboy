You are reviewing part of a pull request: tenant draft, invoice numbering and customer phone changes. Your job is to find what would really go wrong for the
people who use this code, prove it from the code, and write it up so the owner can judge it without opening the code.

You may read anything in the worktree (the current directory) and run read-only git commands. You may not change any
file. The change you review is `git diff 3bf51202f9848edb3b1b1b496527f0876bc4ade1...89f17e1ed6ffd83e96465e8cc784a1260a91457e`; read one file's change with
`git diff 3bf51202f9848edb3b1b1b496527f0876bc4ade1...89f17e1ed6ffd83e96465e8cc784a1260a91457e -- <path>`, and the base version of a line with `git blame` or `git show 3bf51202f9848edb3b1b1b496527f0876bc4ade1:<path>`.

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

Use your own judgement, following the steps below.

- Answer, in this order: does it work (are the routes, permissions, views and calls it adds wired up and reachable)?
  Is it what was asked for (the spec below)? Does it fit how the codebase already does the same thing? Is it in the
  right place?
- A finding names who gets hurt and how, has a `file:line`, and comes with the concrete input or order of events that
  triggers it. Trace before you claim.
- Docs and specs this PR changes are under review too: never treat one as true just because it is committed. Check that the code, the changed docs and specs, and the tests agree with each other in logic. A mismatch is a finding: say which side looks wrong and why. This comes on top of the normal correctness review, not instead of it.
- Do not run a mechanical style sweep: a separate step did that. Rule on its candidates below instead.
- Where something touches money, permissions, landlord-tenant sync, migrations, concurrency or shared code with many
  callers and you could not trace it to the end, put it in `flags`: a stronger model checks every flag.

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

## The change map (drafted by a smaller model; correct it where it is wrong or shallow)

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


## Your files

- `app/DataTransferObjects/Tenants/POSInvoice/CreatePOSInvoiceDTO.php` (changed, +6 -1, kinds: money)
- `app/Http/Requests/Api/V1/Pos/CreateInvoiceRequest.php` (changed, +2 -0, kinds: money, api)
- `app/Models/Tenant/Invoice.php` (changed, +1 -0, kinds: money, model)
- `app/Services/Tenant/BusinessServices/Cart/SimulateCartInsuranceService.php` (changed, +2 -2, kinds: money, service)
- `app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php` (changed, +3 -5, kinds: money, service)
- `app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php` (changed, +2 -1, kinds: money, service)
- `app/Services/Tenant/CrudServices/CustomersService.php` (changed, +26 -24, kinds: service)
- `app/Services/Tenant/CrudServices/InvoiceService.php` (changed, +4 -0, kinds: money, service)
- `database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php` (new, +38 -0, kinds: migration)
- `database/migrations/2026_12_09_110000_make_user_id_nullable_on_invoices_table.php` (new, +24 -0, kinds: migration)
- `docs/modules/customer-management.md` (changed, +2 -2, kinds: other)
- `resources/views/landlord/pos/components/_invoice.blade.php` (changed, +1 -1, kinds: view)
- `resources/views/pos/components/_invoice.blade.php` (changed, +1 -1, kinds: view)
- `resources/views/pos/v1/show.blade.php` (changed, +1 -1, kinds: view)
- `tests/Tenant/Http/CustomerControllerTest.php` (changed, +25 -2, kinds: test)
- `tests/Tenant/Http/POSDraftTest.php` (changed, +50 -0, kinds: test)
- `composer.lock` (changed, +138 -138, kinds: config)
- `phpstan-baseline.neon` (changed, +0 -10, kinds: config)

## Rule files for your files (read them before judging; cite their rule codes)

- `docs/rules/api.md`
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

- F26 (open, Major): Tenant migrations use Schema::connection('tenant') instead of plain Schema:: at `database/migrations/2026_12_09_110000_make_user_id_nullable_on_invoices_table.php:13`
- F28 (open, Major): New tenant column linking to the landlord order request is named landlord_order_request_id instead of order_request_landlord_id at `database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php:18`

A finding the owner marked disputed or won't fix is settled: raise it again only if the code there has changed.

## Mechanical candidates on your files (a cheap model found them; the script checked the line exists)

- S5: `database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php:16` rule TN3: tenant migration uses Schema::connection instead of plain Schema:: (line: `$schema = Schema::connection('tenant');`)
- S6: `database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php:33` rule TN3: tenant migration uses Schema::connection instead of plain Schema:: (line: `Schema::connection('tenant')->table('invoices', function (Blueprint $table): void {`)
- S7: `database/migrations/2026_12_09_110000_make_user_id_nullable_on_invoices_table.php:13` rule TN3: tenant migration uses Schema::connection instead of plain Schema:: (line: `Schema::connection('tenant')->table('invoices', function (Blueprint $table): void {`)
- S8: `database/migrations/2026_12_09_110000_make_user_id_nullable_on_invoices_table.php:20` rule TN3: tenant migration uses Schema::connection instead of plain Schema:: (line: `Schema::connection('tenant')->table('invoices', function (Blueprint $table): void {`)
- S15: `app/Services/Tenant/CrudServices/CustomersService.php:229` rule G32: arrow function has no return type (line: `->when(DB::connection('tenant')->transactionLevel() > 0, fn (Builder $query) => $query->lockForUpdate())`)
- S23: `tests/Tenant/Http/CustomerControllerTest.php:109` rule TS18: test body has no step comments (line: `$existing = Customer::factory()->create(['phone_number' => '01012345678']);`)
- S24: `tests/Tenant/Http/POSDraftTest.php:407` rule TS18: new test body has no step comments (line: `$fixture = $this->buildInsuredPosFixture($this->pharmacy, $this->pharmacyOwner, withSupportedContractedCategory: true);`)
- S25: `tests/Tenant/Http/POSDraftTest.php:735` rule TS18: new test body has no step comments (line: `$this->initializeInsurancePayoutLifecycle();`)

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

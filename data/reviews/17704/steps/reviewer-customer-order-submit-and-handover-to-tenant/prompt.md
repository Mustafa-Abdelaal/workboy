You are reviewing part of a pull request: customer order submit and handover to tenant. Your job is to find what would really go wrong for the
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

- `app/Console/Commands/RetryCustomerOrderHandover.php` (new, +34 -0, kinds: job)
- `app/Console/Kernel.php` (changed, +2 -0, kinds: job)
- `app/DataTransferObjects/Landlord/OrderRequests/UpdateOrderRequestDTO.php` (changed, +9 -0, kinds: other)
- `app/Enum/AppSources.php` (changed, +1 -0, kinds: other)
- `app/Http/Requests/Api/V1/Customer/SubmitOrderRequestRequest.php` (changed, +2 -0, kinds: api)
- `app/Http/Requests/Api/V1/Customer/UpdateOrderRequestRequest.php` (changed, +2 -0, kinds: api)
- `app/Http/Resources/Landlord/Api/V1/OrderRequestResource.php` (changed, +2 -0, kinds: api)
- `app/Jobs/Landlord/CreateTenantOrderJob.php` (new, +67 -0, kinds: job)
- `app/Models/Landlord/OrderRequest.php` (changed, +7 -0, kinds: model)
- `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php` (new, +182 -0, kinds: service)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php` (changed, +3 -1, kinds: service)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php` (changed, +15 -3, kinds: service)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestService.php` (changed, +14 -0, kinds: service)
- `database/migrations/landlord/2026_12_07_130000_add_payment_and_delivery_to_customer_orders.php` (new, +31 -0, kinds: migration)
- `database/migrations/landlord/2026_12_13_000001_add_handover_failure_to_order_requests_table.php` (new, +40 -0, kinds: migration)
- `lang/ar/app.php` (changed, +1 -0, kinds: view)
- `lang/en/app.php` (changed, +1 -0, kinds: view)
- `tests/Landlord/Http/Api/V1/CustomerOrderDeliveryTest.php` (new, +365 -0, kinds: test)
- `tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php` (changed, +79 -15, kinds: test)
- `tests/Landlord/Jobs/CreateTenantOrderJobTest.php` (new, +48 -0, kinds: test)
- `tests/Landlord/Services/BusinessServices/Customer/CreateCustomerOrderServiceTest.php` (new, +30 -0, kinds: test)
- `tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php` (new, +143 -0, kinds: test)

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

## Earlier findings on your files (from the review record, with their status)

- F15 (open, Major): sweep queries OrderRequest directly in a scheduler closure, unbounded pluck (indexed, small today) at `app/Console/Kernel.php:47-57`
- F23 (open, Major): A Customer App delivery order from a customer who is new to the pharmacy cannot be published at `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:108`
- F24 (open, Major): The landlord order list, order source column and filter, payment labels and assigned user from the story are not built at `app/Http/Resources/Landlord/Api/V1/OrderRequestResource.php:42`
- F27 (open, Major): Order whose handover fails for good stays 'awaiting pharmacy acceptance' with nobody told at `app/Jobs/Landlord/CreateTenantOrderJob.php:54`

A finding the owner marked disputed or won't fix is settled: raise it again only if the code there has changed.

## Mechanical candidates on your files (a cheap model found them; the script checked the line exists)

- S1: `database/migrations/landlord/2026_12_13_000001_add_handover_failure_to_order_requests_table.php:14` rule G32: closure has no explicit return type (line: `Schema::connection('landlord')->table('order_requests', function (Blueprint $table) {`)
- S2: `database/migrations/landlord/2026_12_13_000001_add_handover_failure_to_order_requests_table.php:20` rule G32: closure has no explicit return type (line: `Schema::connection('landlord')->table('order_requests', function (Blueprint $table) {`)
- S3: `database/migrations/landlord/2026_12_13_000001_add_handover_failure_to_order_requests_table.php:29` rule G32: closure has no explicit return type (line: `Schema::connection('landlord')->table('order_requests', function (Blueprint $table) {`)
- S4: `database/migrations/landlord/2026_12_13_000001_add_handover_failure_to_order_requests_table.php:35` rule G32: closure has no explicit return type (line: `Schema::connection('landlord')->table('order_requests', function (Blueprint $table) {`)
- S9: `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:55` rule Q3: eager loads are bare relation names with no column projection (line: `'tenant', 'pharmacy', 'customer', 'insuranceCard',`)
- S10: `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:56` rule G32: arrow function has untyped parameter and no return type (line: `'items.product' => fn ($query) => $query->withTrashed(),`)
- S11: `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:57` rule G32: arrow function has untyped parameter and no return type (line: `'items.product.item' => fn ($query) => $query->withTrashed(),`)
- S12: `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:110` rule G32: arrow function has untyped parameter and no return type (line: `->when(currentTenant()->separate_customers, fn ($query) => $query->where('pharmacy_id', $pharmacyId))`)
- S13: `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:119` rule CT2: template_ sync-copy id used for lookup; confirm it is the sanctioned sync pattern (line: `$company = $this->insuranceCompanies->getQuery(['template_insurance_company_id' => $request->insurance_company_id])->first();`)
- S14: `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:124` rule CT2: template_ sync-copy id used for lookup; confirm it is the sanctioned sync pattern (line: `->where('template_insurance_payment_contribution_id', $request->insuranceCard->contribution_id)`)
- S16: `tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php:110` rule SEC7: hard-coded password literal in test source (line: `'name' => 'Order Customer', 'phone_number' => '01012345678', 'password' => 'Customer#2026Safe9', 'is_active' => true,`)
- S17: `tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php:114` rule L18: status and type set as bare int literals instead of enum cases (line: `'type' => 1, 'code' => 'tenant-order-direct', 'status' => 1, 'insurance_company_id' => $company->id,`)
- S18: `tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php:129` rule L18: order status set as bare int literal instead of OrderRequestStatus case (line: `'subtotal' => 351, 'co_payment_amount' => 70.2, 'delivery_fees' => 30, 'grand_total' => 100.2, 'status' => 2, 'is_chronic' => false,`)
- S19: `tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php:49` rule TS18: test step has no plain-words comment (line: `$invoice = Invoice::factory()->create([`)
- S20: `tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php:80` rule TS18: test step has no plain-words comment (line: `$this->source->items->first()->product->item->delete();`)
- S21: `tests/Landlord/Services/BusinessServices/Customer/CreateCustomerOrderServiceTest.php:16` rule TS18: test body has no step comments (line: `foreach ([PaymentType::CASH, PaymentType::VISA] as $paymentType) {`)
- S22: `tests/Landlord/Services/BusinessServices/Customer/CreateCustomerOrderServiceTest.php:25` rule TS18: test step has no plain-words comment (line: `$dto = UpdateOrderRequestDTO::fromArray(['payment_type' => PaymentType::CREDIT->value]);`)
- S26: `tests/Landlord/Http/Api/V1/CustomerOrderDeliveryTest.php:98` rule TS1: test fakes Gate::before instead of using real roles (line: `Gate::before(fn ($user, string $ability) => $ability !== PermissionEnum::INVOICES_ADD->value);`)
- S27: `tests/Landlord/Http/Api/V1/CustomerOrderDeliveryTest.php:79` rule TS18: test step has no plain-words comment (line: `$invoice = Invoice::query()->where('landlord_order_request_id', $request->id)->sole();`)
- S28: `tests/Landlord/Http/Api/V1/CustomerOrderDeliveryTest.php:153` rule TS18: test step has no plain-words comment (line: `[, $request] = $this->prepareCheckout();`)
- S29: `tests/Landlord/Http/Api/V1/CustomerOrderDeliveryTest.php:188` rule TS18: test step has no plain-words comment (line: `[$customer, $request, , $pharmacy] = $this->prepareCheckout();`)
- S30: `tests/Landlord/Http/Api/V1/CustomerOrderDeliveryTest.php:304` rule TS18: test step has no plain-words comment (line: `[$customer, $request] = $this->prepareCheckout();`)
- S31: `tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php:207` rule Q4: raw DB::table query in a test where a model query would be expected (line: `DB::connection('landlord')->table('order_requests')`)
- S32: `tests/Landlord/Jobs/CreateTenantOrderJobTest.php:28` rule OB1: Log facade used; the logger() helper is the project pattern (line: `$log = Log::spy();`)
- S33: `tests/Landlord/Jobs/CreateTenantOrderJobTest.php:18` rule G22: group label with a scenario-style id suffix (o8) reads like a tracking label (line: `/** @group customer-order-tenant-copy-o8 */`)
- S34: `app/Models/Landlord/OrderRequest.php:44` rule Q29: enum-valued column cast as integer instead of the PaymentType enum class (line: `'payment_type' => 'integer',`)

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

### tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php (+143 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,143 @@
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

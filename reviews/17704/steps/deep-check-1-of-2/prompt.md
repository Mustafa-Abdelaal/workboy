You are the deep check of a pull request review. Other reviewers have read the change; your job is the part where
mistakes cost the most: every changed place in code that touches money, permissions, landlord-tenant sync or
migrations, every spot a reviewer flagged, and every Critical or Major finding, which you confirm, downgrade or
reject.

You may read anything in the worktree (the current directory) and run read-only git commands. You may not change any
file. The change is `git diff 3bf51202f9848edb3b1b1b496527f0876bc4ade1...962e51fcc13238d4996dcf9f27ed90eaed0f9907`.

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

For each finding to rule on: `confirm` it, `downgrade` it (give the new severity), or `reject` it, and say why in a
sentence the owner can follow.

## The pull request and what it was asked to do

PR 16914: Feature/customer create order rebuilt (feature/customer-create-order-rebuilt into main, by Youssef Alaa)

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
> PR 16914, `feature/customer-create-order-rebuilt` into main. 40 files, +1309 -112, up to commit `c739ac7bf6`.
> Order: routes table, schema, the flows (most important first), file by file, then QC checks written in screen names.
> Drafted by claude-haiku-5-5 from the diff. "(corrected)" means a reviewer or the deep check fixed the entry after reading the code.

**What the PR does:** Customer App home delivery orders are now copied into the pharmacy's tenant database as a draft invoice (a draft is an unfinished invoice that a cashier later publishes) after the customer submits. Submit and edit now need a payment method (Cash or Visa) and a delivery choice, and pickup removes the delivery fee. A five-minute scheduled command retries copies that have not finished. Before merging, check the composer.lock downgrades. The landlord order list parts from the acceptance criteria (Order Source column, filter, permission, payment labels) are not in this diff.

---

# 1. Routes and screens affected

| # | Screen | Method | URI | Severity | What changed |
|---|--------|--------|-----|----------|--------------|
| 1 | Customer App > Submit order request | POST | `/api/v1/customer/order-requests/{id}/submit` | **High** | Added payment_type and is_delivery to the submit body. Submit is refused when either is missing. An accepted submit now queues the pharmacy copy of the order. |
| 2 | Customer App > Checkout totals (delivery and payment choice) | PATCH | `/api/v1/customer/order-requests/{id}` | **Medium** | Added payment_type and is_delivery to the edit body. Choosing pickup removes the pharmacy delivery fee from the grand total. The saved choices stay when a later edit leaves them out. |
| 3 | Scheduled run (no screen): handover retry | CLI | `customer-order:handover` | **High** | Added a schedule that runs this command every five minutes. It queues the pharmacy copy again for submitted orders that have no draft and no permanent failure mark. |
| 4 | POS > Publish a draft | POST | `route name tenant.invoices.publish (URI not read from routes/*.php)` | **High** | Publishing a Customer App draft that has no user records the signed-in staff user on the invoice. |

**Look at first**

- `composer.lock`: Six packages move to older versions, including livewire/livewire from 3.8.14 to 3.8.13.
- `CreateTenantOrderService.php`: Customers are matched by phone and name.
- `CreateTenantOrderJob.php`: Only UnexpectedValueException is final.
- `CreateInvoiceService.php`: Invoice numbers now count per pharmacy for every sale, not only Customer App orders.
- `CreateOrderFromLandlordServiceTest.php`: This tenant test writes landlord rows (pharmacy, customer, insurance company, product).

---

# 2. Schema changes

**Landlord DB, table `tenant`:** Tenant invoices table: adds nullable landlord_order_request_id with a unique index.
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

**Tenant DB, table `tenant`:** Tenant invoices table: makes user_id nullable.
`database/migrations/2026_12_09_110000_make_user_id_nullable_on_invoices_table.php` (new, 24 lines)

```php
public function up(): void
{
    Schema::connection('tenant')->table('invoices', function (Blueprint $table): void {
        $table->ulid('user_id')->nullable()->change();
    });
}
```

**Landlord DB, table `landlord`:** Landlord order_requests table: adds payment_type (small integer) and is_delivery (boolean), both nullable.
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

**Landlord DB, table `landlord`:** Landlord order_requests table: adds handover_failed_at and handover_failure_reason.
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

- The unique index makes the database refuse a second draft for the same order.
- Rolling back sets user_id to not null again, which fails if any draft has no user.
- Both columns are nullable, so older and open requests have no value. The code treats null as not chosen.

---

# 3. The flows, most important first

5 flows. Each one says how the pieces connect. Method-level detail is in section 4.

## Flow 1. Submitted order becomes a draft in the pharmacy

1. Entry point. Changed validateBeforeUpdate() in [`UpdateOrderRequestService`](# "App\Services\Landlord\BusinessServices\Customer\OrderRequest\UpdateOrderRequestService"). On submit it refuses fractional quantities. It also requires a payment method and a delivery choice, so the order stays open without them.
2. Entry point. Changed handle() in [`SubmitOrderRequestService`](# "App\Services\Landlord\BusinessServices\Customer\OrderRequest\SubmitOrderRequestService"). It refuses a pharmacy that has no tenant mapping. After the landlord commit, it queues [`CreateTenantOrderJob`](# "App\Jobs\Landlord\CreateTenantOrderJob"). A queue error is logged and the submit still succeeds.
3. Queue. Changed handle() in [`CreateTenantOrderJob`](# "App\Jobs\Landlord\CreateTenantOrderJob"). It calls [`CreateTenantOrderService`](# "App\Services\Landlord\BusinessServices\Customer\Order\CreateTenantOrderService"). A failure is retried five times, waiting 10, 60, 300 and 900 seconds. Only UnexpectedValueException is marked as final.
4. Money move. Added handle() and createDraft() in [`CreateTenantOrderService`](# "App\Services\Landlord\BusinessServices\Customer\Order\CreateTenantOrderService"). Inside the pharmacy's tenant database it creates one cart and one draft invoice. The invoice has source 4 (Customer App, [`AppSources`](# "App\Enum\AppSources")) and no user. Its subtotal and grand total must match the landlord request, or the job throws.
5. Customer lookup. createDraft() finds the customer by phone and name, then creates one if none exists. It uses the pharmacy scope when customers are separated by pharmacy.
6. Cart step. Changed handle() in [`SimulateCartInsuranceService`](# "App\Services\Tenant\BusinessServices\Cart\SimulateCartInsuranceService"). With no signed-in user, the pharmacy comes from the cart, so the job can run in the background.
7. Link back. The draft id is written to `tenant_invoice_id` on the landlord request. A retry finds the draft by its reference, so it never creates a second one.

Small supporting changes: Added source 4 to [`AppSources`](# "App\Enum\AppSources"), the landlord reference on [`Invoice`](# "App\Models\Tenant\Invoice"), the user_id rule in [`CreatePOSInvoiceDTO`](# "App\DataTransferObjects\Tenants\POSInvoice\CreatePOSInvoiceDTO"), and the whole-quantity message in the two lang files.

## Flow 2. Payment method and delivery choice on the order

1. Entry point. Added payment_type and is_delivery to the submit and edit request rules in [`SubmitOrderRequestRequest`](# "App\Http\Requests\Api\V1\Customer\SubmitOrderRequestRequest") and [`UpdateOrderRequestRequest`](# "App\Http\Requests\Api\V1\Customer\UpdateOrderRequestRequest").
2. Value check. Changed rules() in [`UpdateOrderRequestDTO`](# "App\DataTransferObjects\Landlord\OrderRequests\UpdateOrderRequestDTO"). Payment type must be Cash (2) or Visa (3). Credit is refused. Delivery choice must be a true or false value.
3. Pricing. Changed handle() in [`CalculateOrderRequestCheckoutService`](# "App\Services\Landlord\BusinessServices\Customer\OrderRequest\CalculateOrderRequestCheckoutService"). The delivery fee is zero only when the customer chose pickup. Until a choice is saved, the fee is still added.
4. Save. Changed updateCheckout() in [`UpdateOrderRequestService`](# "App\Services\Landlord\BusinessServices\Customer\OrderRequest\UpdateOrderRequestService"). It saves payment_type and is_delivery on the landlord [`OrderRequest`](# "App\Models\Landlord\OrderRequest").
5. Output. Changed toArray() in [`OrderRequestResource`](# "App\Http\Resources\Landlord\Api\V1\OrderRequestResource"). The API now returns payment_type and is_delivery.

Small supporting changes: Added two nullable columns and their casts on the [`OrderRequest`](# "App\Models\Landlord\OrderRequest") model.

## Flow 3. Retry of handovers that did not finish

1. Schedule. Added customer-order:handover to the schedule in [`Kernel`](# "App\Console\Kernel"). It runs every five minutes, without overlap, on one server.
2. Retry scan. Changed handle() in [`RetryCustomerOrderHandover`](# "App\Console\Commands\RetryCustomerOrderHandover"). It finds requests that are awaiting acceptance, have no draft, have no failure mark, and were last updated more than five minutes ago. It queues [`CreateTenantOrderJob`](# "App\Jobs\Landlord\CreateTenantOrderJob") for each one.
3. Final failure. In [`CreateTenantOrderJob`](# "App\Jobs\Landlord\CreateTenantOrderJob"), recordFailure() writes handover_failed_at and the reason to the request. The scan then skips that request.

Small supporting changes: Adds two failure columns to landlord order_requests (migration below).

## Flow 4. Staff publish a Customer App draft

1. Entry point. Changed checkoutInsuranceDraft() in [`PublishInvoiceService`](# "App\Services\Tenant\BusinessServices\POSInvoice\PublishInvoiceService"). If the draft has no user and its source is 4, the signed-in tenant user becomes the user on the invoice.
2. Save guard. Changed create() in [`InvoiceService`](# "App\Services\Tenant\CrudServices\InvoiceService"). When a saved draft already has source 4, a later save does not overwrite the source.
3. API guard. Changed rules() in [`CreateInvoiceRequest`](# "App\Http\Requests\Api\V1\Pos\CreateInvoiceRequest"). The POS invoice API refuses source 4, so other channels cannot create Customer App orders.
4. Receipts. The three invoice receipt views now read the cashier name with null-safe access. A draft with no user prints without an error.

Small supporting changes: Three receipt views changed one line each: the cashier name is read with null-safe access.

## Flow 5. Customer records can share a phone number

1. Supporting change. Changed validateBeforeCreate() and validateBeforeUpdate() in [`CustomersService`](# "App\Services\Tenant\CrudServices\CustomersService"). The phone uniqueness check is removed. The order draft needs this so that a customer with an existing phone number can still get a record.
2. Docs. The customer module doc now says phone numbers may repeat. Code uniqueness is still required.

Small supporting changes: The docs file change is two lines.

## Not part of this feature

- Invoice numbers. Changed getMaxInvoiceNumber() in [`CreateInvoiceService`](# "App\Services\Tenant\BusinessServices\POSInvoice\CreateInvoiceService"). Numbers are now counted per pharmacy for every sale, not only Customer App orders.
- Dependency lock. composer.lock moves six packages to older versions. Nothing in the feature needs them.
- Static analysis. phpstan-baseline.neon removes two ignored warnings that were tied to the customer code change.

Small supporting changes: The baseline removal is two warnings.

---

# 4. File by file, grouped by flow

Each file: status and size, its folder, then one line per method (Added or Changed), then why and watch-outs.

## Flow 1. Submitted order becomes a draft in the pharmacy

#### `UpdateOrderRequestService.php` (changed, +14 -0)
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

- Changed `updateCheckout()`: Passes the delivery choice to pricing and saves payment_type and is_delivery.
- Changed `validateBeforeUpdate()`: On submit, refuses fractional quantities and requires a payment method and a delivery choice.
- **Why:** The customer must choose both before the order can reach the pharmacy.
- **Watch out:** The whole-quantity check runs only on submit, so an open request can still hold fractional quantities.

#### `SubmitOrderRequestService.php` (changed, +15 -3)
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

- Changed `handle()`: Refuses a pharmacy with no tenant mapping. After commit, queues CreateTenantOrderJob. A queue error is logged only.
- **Why:** Hands the order to the pharmacy as soon as the customer submits.
- **Watch out:** If queuing fails, the order is still submitted. Only the five-minute retry will pick it up.

#### `CreateTenantOrderJob.php` (new, 67 lines)
`app/Jobs/Landlord/`

- Added `handle()`: Calls CreateTenantOrderService. An UnexpectedValueException is marked as a final failure.
- Added `uniqueId()`: Uses the request id, so one request is not queued twice at once.
- Added `backoff()`: Waits 10, 60, 300, then 900 seconds between retries.
- Added `failed()`: Records the failure on the request and logs the request id.
- Added `recordFailure()`: Sets handover_failed_at and handover_failure_reason on the landlord request.
- **Why:** Moves the order into the pharmacy's POS as a draft.
- **Watch out:** Only UnexpectedValueException counts as final. A total mismatch (LogicException) is retried five times first, and a mismatch will not fix itself on retry.

#### `CreateTenantOrderService.php` (new, 182 lines)
`app/Services/Landlord/BusinessServices/Customer/Order/`

- Added `handle()`: Creates the draft once inside the tenant transaction, then writes its id to the landlord request.
- Added `createDraft()`: Checks the order, finds or creates the customer, builds a cart and saves the insurance draft.
- **Why:** Turns a Customer App order into a draft the pharmacy can publish.
- **Watch out:** Customers are matched by phone and name. Phone numbers can now repeat, so two people with the same name and phone would share one record.
- **Watch out:** The insurance copay ceiling is the highest value in the company's list. Check this matches how POS picks a ceiling.
- **Watch out:** The landlord link is written after the tenant commit. If that write fails, a retry finds the draft by its reference and repairs the link.

#### `SimulateCartInsuranceService.php` (changed, +2 -2)
`app/Services/Tenant/BusinessServices/Cart/`

- Changed `handle()`: Reads the user id and pharmacy with null-safe access. With no user, it takes the pharmacy from the cart.
- **Why:** Lets the background job run without a signed-in user.
- **Watch out:** With no user, the invoice has no user id. Only a Customer App draft is meant to be saved that way.

#### `CreatePOSInvoiceDTO.php` (changed, +6 -1)
`app/DataTransferObjects/Tenants/POSInvoice/`

- Changed `rules()`: user_id is required unless the status is draft and the source is Customer App.
- **Why:** Customer App drafts are created before any staff user is involved.
- **Watch out:** The two required_unless rules are both checked, so a null user_id is allowed only for a Customer App draft.

#### `AppSources.php` (changed, +1 -0)
`app/Enum/`

- Adds source value 4 for Customer App orders.
- **Why:** Marks orders from the Customer App so they can be told apart from other channels.
- **Watch out:** Source 4 is now valid everywhere this enum is used, including any list or report of sources. I did not check those places.

#### `Invoice.php` (changed, +1 -0)
`app/Models/Tenant/`

- Tenant invoice model, with landlord_order_request_id now fillable.
- **Why:** Stores the link from the draft back to the landlord order request.

#### `app.php` (changed, +1 -0)
`lang/en/`

- Adds the English message for fractional quantities on submit.
- **Why:** The message is shown when a submit is refused.

#### `app.php` (changed, +1 -0)
`lang/ar/`

- Adds the Arabic message for fractional quantities on submit.
- **Why:** The message is shown when a submit is refused.
- **Watch out:** This is the only new string. No Arabic or English labels for Order Source or Cash and Visa appear in this diff.

## Flow 2. Payment method and delivery choice on the order

#### `UpdateOrderRequestDTO.php` (changed, +9 -0)
`app/DataTransferObjects/Landlord/OrderRequests/`

- Changed `fromArray()`: Reads payment_type as an integer and is_delivery as a true or false value.
- Changed `rules()`: Payment type must be Cash or Visa. Delivery choice must be a boolean.
- **Why:** Carries the two customer choices into the order save.
- **Watch out:** Credit payment is refused here even though the enum includes it.

#### `SubmitOrderRequestRequest.php` (changed, +2 -0)
`app/Http/Requests/Api/V1/Customer/`

- Submit request now accepts payment_type and is_delivery.
- **Why:** The Customer App sends the two choices when it submits.

#### `UpdateOrderRequestRequest.php` (changed, +2 -0)
`app/Http/Requests/Api/V1/Customer/`

- Edit request now accepts payment_type and is_delivery.
- **Why:** The Customer App can save the two choices before submit.

#### `CalculateOrderRequestCheckoutService.php` (changed, +3 -1)
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

- Changed `handle()`: Sets the delivery fee to zero when the customer chose pickup. Otherwise it uses the pharmacy fee.
- **Why:** A pickup order should not pay the pharmacy's delivery fee.
- **Watch out:** Before any choice is saved, the fee is still added. In the tests, a fee of 7 gives a grand total of 37. Pickup gives 30.

#### `OrderRequest.php` (changed, +7 -0)
`app/Models/Landlord/`

- Landlord order request model, with payment_type and is_delivery now fillable and cast.
- **Why:** Stores the two customer choices.

#### `OrderRequestResource.php` (changed, +2 -0)
`app/Http/Resources/Landlord/Api/V1/`

- Changed `toArray()`: Adds payment_type as a raw number and is_delivery as a boolean.
- **Why:** Lets the Customer App show the saved choices.
- **Watch out:** payment_type comes back as a raw number (2 for Cash, 3 for Visa), not a label. The landlord order list in the acceptance criteria (order source, payment label) is not changed in this diff.

## Flow 3. Retry of handovers that did not finish

#### `RetryCustomerOrderHandover.php` (new, 34 lines)
`app/Console/Commands/`

- Added `handle()`: Finds awaiting requests with no draft, no failure mark and an update older than five minutes, then queues each one.
- **Why:** Stops an order from getting stuck when the first copy fails for a temporary reason.
- **Watch out:** Age is measured with updated_at, so any later save to the request restarts the five-minute wait.

#### `Kernel.php` (changed, +2 -0)
`app/Console/`

- Changed `schedule()`: Registers customer-order:handover every five minutes, without overlap, on one server.
- **Why:** Runs the retry without someone starting it by hand.

## Flow 4. Staff publish a Customer App draft

#### `PublishInvoiceService.php` (changed, +2 -1)
`app/Services/Tenant/BusinessServices/POSInvoice/`

- Changed `checkoutInsuranceDraft()`: If a Customer App draft has no user, the signed-in tenant user is used.
- **Why:** A published Customer App order needs a staff user on record.
- **Watch out:** If nobody is signed in, the user id stays null and the publish may fail the user rule.

#### `InvoiceService.php` (changed, +4 -0)
`app/Services/Tenant/CrudServices/`

- Changed `create()`: When a draft already has source 4, a save does not overwrite the source.
- **Why:** Stops a cashier save from clearing the Customer App source.

#### `CreateInvoiceRequest.php` (changed, +2 -0)
`app/Http/Requests/Api/V1/Pos/`

- Changed `rules()`: Rejects source value 4 when the field is sent.
- **Why:** Keeps other channels from creating Customer App orders.

#### `_invoice.blade.php` (changed, +1 -1)
`resources/views/landlord/pos/components/`

- Landlord receipt view. Cashier name is read with null-safe access.
- **Why:** Customer App drafts have no user, so the cashier name would otherwise fail to print.

#### `_invoice.blade.php` (changed, +1 -1)
`resources/views/pos/components/`

- POS receipt component. Cashier name is read with null-safe access.
- **Why:** Customer App drafts have no user, so the cashier name would otherwise fail to print.

#### `show.blade.php` (changed, +1 -1)
`resources/views/pos/v1/`

- POS invoice view. Cashier name is read with null-safe access.
- **Why:** Customer App drafts have no user, so the cashier name would otherwise fail to print.

## Flow 5. Customer records can share a phone number

#### `CustomersService.php` (changed, +26 -24)
`app/Services/Tenant/CrudServices/`

- Changed `create()`: Runs inside a tenant transaction. Phone numbers no longer need to be unique.
- Changed `validateBeforeCreate()`: Removes the phone number uniqueness check.
- Changed `validateBeforeUpdate()`: Removes the phone number uniqueness check.
- Changed `getMaxCode()`: Locks the rows it reads when called inside a transaction.
- **Why:** Lets two customers share a phone number, so each order matches its own customer.
- **Watch out:** No migration in this diff drops a unique index on phone_number. If one exists, inserts with a shared number fail at the database.

#### `customer-management.md` (changed, +2 -2)
`docs/modules/`

- Customer module doc. It now says phone numbers may repeat.
- **Why:** Matches the change in CustomersService.

## Not part of this feature

#### `CreateInvoiceService.php` (changed, +3 -5)
`app/Services/Tenant/BusinessServices/POSInvoice/`

- (no summary from the change map)

#### `composer.lock` (changed, +43 -43)

- Dependency lock file. Six packages move to older versions.
- **Watch out:** aws/aws-sdk-php, firebase/php-jwt, google/auth, guzzlehttp/guzzle, livewire/livewire (3.8.14 to 3.8.13) and phpmailer/phpmailer all move backwards. This is probably a stale lock from a merge, so check before merging.

#### `phpstan-baseline.neon` (changed, +0 -10)

- Static analysis baseline. Two ignored warnings are removed.
- **Watch out:** The two warnings now fail the analysis if they come back.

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

The branch conflicted with the target; Haiku merged these lines, not the author:

- `composer.lock` taken from the review branch (ours (lock file)), not merged

**Draft limit:** the diff of 1 large file(s) was cut short for the draft: `tests/Landlord/Http/Api/V1/CustomerOrderDeliveryTest.php`. Their entries are less certain.

---

# 5. QC checks, by screen

Written to send to QC as is. Screens are in the same order as the routes table. Tick a box when it passes.

## Customer App > Submit order request

- [ ] **Submit without a payment method**
  - **Setup:** An open order with one product and a pharmacy chosen. No payment method selected.
  - **Do:** Submit the order without choosing a payment method.
  - **Expect:** The order is not sent. It stays open. The error is shown on the payment field.
- [ ] **Submit with a fractional quantity**
  - **Setup:** An open order where one product has quantity 1.5.
  - **Do:** Submit the order.
  - **Expect:** The message reads: Use whole quantities for all products before submitting the order request.
- [ ] **Submit a complete order**
  - **Setup:** An open order with a product, a pharmacy, a payment method and a delivery choice.
  - **Do:** Submit the order.
  - **Expect:** The order status changes to awaiting pharmacy acceptance.

## Customer App > Checkout totals (delivery and payment choice)

- [ ] **Pickup removes the delivery fee**
  - **Setup:** An open order at a pharmacy with a delivery fee of 7. Delivery is shown as chosen, so the grand total is 37.
  - **Do:** Choose Pickup.
  - **Expect:** The delivery fee shows 0 and the grand total shows 30.
- [ ] **Switch back to delivery**
  - **Setup:** The same order, now set to Pickup.
  - **Do:** Choose Delivery.
  - **Expect:** The delivery fee shows 7 and the grand total shows 37.
- [ ] **Payment method is kept**
  - **Setup:** An open order with Cash selected.
  - **Do:** Choose Visa, then reload the order.
  - **Expect:** The payment method still shows Visa.

## Scheduled run (no screen): handover retry

- [ ] **Stalled order is copied on the next run**
  - **Setup:** QA stops the sync queue worker. Submit an order. Wait six minutes, then start the worker again.
  - **Do:** Wait for the next five-minute run.
  - **Expect:** A draft for the order appears in the pharmacy's POS drafts.
- [ ] **Permanently failed order is not retried**
  - **Setup:** An order that QA has marked as failed for good (handover_failed_at is set).
  - **Do:** Wait for a scheduled run.
  - **Expect:** No new draft is created for that order.

## POS > Publish a draft

- [ ] **Publish a Customer App draft**
  - **Setup:** A pharmacy with a draft that came from a Customer App order. Signed in as a staff user with publish permission.
  - **Do:** Open the draft and publish it.
  - **Expect:** The draft shows as published. The receipt's cashier name is the staff user who published it.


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
- `app/Services/Tenant/BusinessServices/Cart/SimulateCartInsuranceService.php:43-43` (high risk, money)
- `app/Services/Tenant/BusinessServices/Cart/SimulateCartInsuranceService.php:46-46` (high risk, money)
- `app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php:244-244` (money)
- `app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php:704-704` (money)
- `app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php:706-706` (money)
- `app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php:6-6` (high risk, money)
- `app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php:144-144` (high risk, money)
- `app/Services/Tenant/CrudServices/CustomersService.php:228-230` (money)
- `app/Services/Tenant/CrudServices/InvoiceService.php:7-7` (money)
- `app/Services/Tenant/CrudServices/InvoiceService.php:235-237` (money)
- `composer.lock:198-198` (high risk)
- `composer.lock:202-202` (high risk)
- `composer.lock:206-207` (high risk)
- `composer.lock:289-289` (high risk)
- `composer.lock:291-292` (high risk)
- `composer.lock:2513-2513` (high risk)
- `composer.lock:2517-2517` (high risk)
- `composer.lock:2521-2522` (high risk)
- `composer.lock:2581-2581` (high risk)
- `composer.lock:2583-2584` (high risk)
- `composer.lock:2868-2868` (high risk)
- `composer.lock:2872-2872` (high risk)
- `composer.lock:2876-2877` (high risk)
- `composer.lock:2932-2932` (high risk)
- `composer.lock:2934-2935` (high risk)
- `composer.lock:3410-3410` (high risk)
- `composer.lock:3414-3414` (high risk)
- `composer.lock:3418-3419` (high risk)
- `composer.lock:3425-3425` (high risk)
- `composer.lock:3518-3518` (high risk)
- `composer.lock:3534-3535` (high risk)
- `composer.lock:6005-6005` (high risk)
- `composer.lock:6009-6009` (high risk)
- `composer.lock:6013-6014` (high risk)
- `composer.lock:6069-6069` (high risk)
- `composer.lock:6077-6078` (high risk)
- `composer.lock:8137-8137` (high risk)
- `composer.lock:8141-8141` (high risk)
- `composer.lock:8145-8146` (high risk)
- `composer.lock:8207-8207` (high risk)
- `composer.lock:8215-8216` (high risk)

## Spots reviewers flagged

- `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:107`: Customer is matched by phone and name, and phone uniqueness was removed. Two different people with the same name and phone share one customer record. Two concurrent orders for a brand-new customer can create two records, because there is no unique index.
- `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:158`: Insurance copay ceiling is the highest value in the company's list. I could not confirm that this matches how POS picks a ceiling. A wrong ceiling changes the copay amount on the draft.
- `app/Services/Tenant/CrudServices/CustomersService.php:227`: getMaxCode() adds lockForUpdate on max(); on MySQL this can lock a wide range of rows under load. Not traced for other callers inside a transaction.
- `composer.lock:195`: Six packages move to older versions, including livewire/livewire 3.8.14 to 3.8.13. Nothing in the feature needs this. It looks like a stale lock from the merge and could drop security fixes.

## Findings to rule on (each has a `ref` number you use in `rulings`)

ref 2:
```json
{
  "title": "Order whose handover fails for good stays 'awaiting pharmacy acceptance' with nobody told",
  "severity": "Major",
  "severity_reason": "The customer's order is stuck with no pharmacy draft and no visible failure. The retry command then skips it forever, so the feature fails silently on that path.",
  "rule": null,
  "where": {
    "file": "app/Jobs/Landlord/CreateTenantOrderJob.php",
    "line": 54,
    "line_end": 66,
    "class_method": "CreateTenantOrderJob::failed() and recordFailure()",
    "responsibility": "The job copies a submitted order request into the pharmacy's tenant database as a draft. failed() runs when it gives up.",
    "entry": "Customer App > Submit order request, `POST /api/v1/customer/order-requests/{id}/submit`, which queues the job."
  },
  "whats_wrong": "On final failure, recordFailure() only writes handover_failed_at and the failure reason. The status stays AWAITING_PHARMACY_ACCEPTANCE. `RetryCustomerOrderHandover` filters on `whereNull('handover_failed_at')`, so it never picks the order up again. Nothing tells the customer or the landlord. Nothing moves the order to a state the pharmacy or the customer can act on. A total mismatch (`LogicException`) is not treated as final and burns five tries with 10, 60, 300 and 900 second waits first, although it cannot fix itself. A missing insurance company mapping or an inactive product has the same dead end.",
  "why_it_matters": "A customer submits a Home Delivery order with a product that was deactivated in the pharmacy's tenant database. The order shows as awaiting acceptance. No draft ever appears in the pharmacy POS. The customer waits and cannot tell the order is dead.",
  "likelihood": "needs unusual but possible steps in the UI",
  "path_traced": true,
  "steps": [
    "Submit an order whose product has no tenant mapping.",
    "CreateTenantOrderService throws UnexpectedValueException.",
    "recordFailure() sets handover_failed_at.",
    "The scheduled retry excludes it. The status never changes."
  ],
  "origin": "introduced",
  "fix": {
    "text": "On final failure, also move the request to a visible failed or cancelled state, or notify the customer and landlord. Treat LogicException as final too.",
    "code": "catch (\\UnexpectedValueException|\\LogicException $exception) { $this->recordFailure($exception); $this->fail($exception); }",
    "exact": false
  },
  "confidence": "traced and confirmed",
  "written_by": {
    "model": "sonnet",
    "stage": "reviewer (customer order handover to pharmacy draft)"
  }
}
```

ref 3:
```json
{
  "title": "Invoice numbers are now per pharmacy for all sales, with no unique index or lock",
  "severity": "Major",
  "severity_reason": "This changes numbering of every POS sale, not only Customer App orders, and it is outside the story. I found no unique index on invoice_number, so duplicates across pharmacies are not stopped.",
  "rule": null,
  "where": {
    "file": "app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php",
    "line": 704,
    "line_end": 707,
    "class_method": "CreateInvoiceService::getMaxInvoiceNumber()",
    "responsibility": "The service builds a POS invoice. This method returns the highest invoice number so the next sale gets max+1.",
    "entry": "POS > checkout or save draft, any sale."
  },
  "whats_wrong": "The query now reads `where('pharmacy_id', $pharmacyId)->max('invoice_number')`. Before, it read the maximum across the whole tenant database. The caller now passes `$dto->pharmacy_id`. A tenant with two pharmacies now gets the same invoice number in both. Any tenant-wide lookup or report keyed on invoice_number can match two invoices. Two cashiers in one pharmacy can still read the same max at the same moment, because there is no lock.",
  "why_it_matters": "Pharmacy A and pharmacy B each have invoices up to 100. Both next sales become 101. A return or search by number 101 across the tenant can open the wrong pharmacy's invoice.",
  "likelihood": "happens in normal use",
  "path_traced": false,
  "steps": [
    "In a tenant with two pharmacies, sell at both.",
    "Both invoices get the same number."
  ],
  "origin": "introduced",
  "fix": {
    "text": "Take this change out of the feature PR unless the owner decided on per-pharmacy numbering. That means restoring the tenant-wide max in getMaxInvoiceNumber() and the call without the pharmacy argument. If per-pharmacy numbering is kept, first check every tenant-wide lookup on invoice_number, then add a unique index on (pharmacy_id, invoice_number) and read the max under a lock.",
    "code": "private function getMaxInvoiceNumber(): int\n{\n    return (int) $this->invoice->query()->max('invoice_number');\n}\n\n// caller:\n$dto->invoice_number = $this->getMaxInvoiceNumber() + 1;",
    "exact": false
  },
  "confidence": "read only",
  "written_by": {
    "model": "sonnet",
    "stage": "reviewer (customer order handover to pharmacy draft)"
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

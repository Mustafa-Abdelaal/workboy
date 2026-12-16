You are reviewing part of a pull request: customer order handover to pharmacy draft. Your job is to find what would really go wrong for the
people who use this code, prove it from the code, and write it up so the owner can judge it without opening the code.

You may read anything in the worktree (the current directory) and run read-only git commands. You may not change any
file. The change you review is `git diff 3bf51202f9848edb3b1b1b496527f0876bc4ade1...962e51fcc13238d4996dcf9f27ed90eaed0f9907`; read one file's change with
`git diff 3bf51202f9848edb3b1b1b496527f0876bc4ade1...962e51fcc13238d4996dcf9f27ed90eaed0f9907 -- <path>`, and the base version of a line with `git blame` or `git show 3bf51202f9848edb3b1b1b496527f0876bc4ade1:<path>`.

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
- Do not run a mechanical style sweep: a separate step did that. Rule on its candidates below instead.
- Where something touches money, permissions, landlord-tenant sync, migrations, concurrency or shared code with many
  callers and you could not trace it to the end, put it in `flags`: a stronger model checks every flag.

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

## The change map (drafted by a smaller model; correct it where it is wrong or shallow)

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


## Your files

- `app/Console/Commands/RetryCustomerOrderHandover.php` (new, +34 -0, kinds: job)
- `app/Console/Kernel.php` (changed, +2 -0, kinds: job)
- `app/DataTransferObjects/Landlord/OrderRequests/UpdateOrderRequestDTO.php` (changed, +9 -0, kinds: other)
- `app/DataTransferObjects/Tenants/POSInvoice/CreatePOSInvoiceDTO.php` (changed, +6 -1, kinds: money)
- `app/Enum/AppSources.php` (changed, +1 -0, kinds: other)
- `app/Http/Requests/Api/V1/Customer/SubmitOrderRequestRequest.php` (changed, +2 -0, kinds: api)
- `app/Http/Requests/Api/V1/Customer/UpdateOrderRequestRequest.php` (changed, +2 -0, kinds: api)
- `app/Http/Requests/Api/V1/Pos/CreateInvoiceRequest.php` (changed, +2 -0, kinds: money, api)
- `app/Http/Resources/Landlord/Api/V1/OrderRequestResource.php` (changed, +2 -0, kinds: api)
- `app/Jobs/Landlord/CreateTenantOrderJob.php` (new, +67 -0, kinds: job)
- `app/Models/Landlord/OrderRequest.php` (changed, +7 -0, kinds: model)
- `app/Models/Tenant/Invoice.php` (changed, +1 -0, kinds: money, model)
- `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php` (new, +182 -0, kinds: service)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php` (changed, +3 -1, kinds: service)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php` (changed, +15 -3, kinds: service)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestService.php` (changed, +14 -0, kinds: service)
- `app/Services/Tenant/BusinessServices/Cart/SimulateCartInsuranceService.php` (changed, +2 -2, kinds: money, service)
- `app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php` (changed, +3 -5, kinds: money, service)
- `app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php` (changed, +2 -1, kinds: money, service)
- `app/Services/Tenant/CrudServices/CustomersService.php` (changed, +26 -24, kinds: service)
- `app/Services/Tenant/CrudServices/InvoiceService.php` (changed, +4 -0, kinds: money, service)
- `composer.lock` (changed, +43 -43, kinds: config)
- `database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php` (new, +38 -0, kinds: migration)
- `database/migrations/2026_12_09_110000_make_user_id_nullable_on_invoices_table.php` (new, +24 -0, kinds: migration)
- `database/migrations/landlord/2026_12_07_130000_add_payment_and_delivery_to_customer_orders.php` (new, +31 -0, kinds: migration)
- `database/migrations/landlord/2026_12_13_000001_add_handover_failure_to_order_requests_table.php` (new, +40 -0, kinds: migration)
- `docs/modules/customer-management.md` (changed, +2 -2, kinds: other)
- `lang/ar/app.php` (changed, +1 -0, kinds: view)
- `lang/en/app.php` (changed, +1 -0, kinds: view)
- `phpstan-baseline.neon` (changed, +0 -10, kinds: config)
- `resources/views/landlord/pos/components/_invoice.blade.php` (changed, +1 -1, kinds: view)
- `resources/views/pos/components/_invoice.blade.php` (changed, +1 -1, kinds: view)
- `resources/views/pos/v1/show.blade.php` (changed, +1 -1, kinds: view)
- `tests/Landlord/Http/Api/V1/CustomerOrderDeliveryTest.php` (new, +365 -0, kinds: test)
- `tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php` (changed, +79 -15, kinds: test)
- `tests/Landlord/Jobs/CreateTenantOrderJobTest.php` (new, +48 -0, kinds: test)
- `tests/Landlord/Services/BusinessServices/Customer/CreateCustomerOrderServiceTest.php` (new, +30 -0, kinds: test)
- `tests/Tenant/Http/CustomerControllerTest.php` (changed, +25 -2, kinds: test)
- `tests/Tenant/Http/POSDraftTest.php` (changed, +50 -0, kinds: test)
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
- `docs/rules/transactions-locking.md`

## Earlier findings on your files (from the review record, with their status)

- F15 (open, Major): sweep queries OrderRequest directly in a scheduler closure, unbounded pluck (indexed, small today) at `app/Console/Kernel.php:47-57`

A finding the owner marked disputed or won't fix is settled: raise it again only if the code there has changed.

## Mechanical candidates on your files (a cheap model found them; the script checked the line exists)

- S1: `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:55` rule Q3: eager load lists bare relation names, no column projection (line: `'tenant', 'pharmacy', 'customer', 'insuranceCard',`)
- S2: `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:56` rule G32: arrow function has untyped parameter and no return type (line: `'items.product' => fn ($query) => $query->withTrashed(),`)
- S3: `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:57` rule G32: arrow function has untyped parameter and no return type (line: `'items.product.item' => fn ($query) => $query->withTrashed(),`)
- S4: `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:110` rule G32: arrow function has untyped parameter and no return type (line: `->when(currentTenant()->separate_customers, fn ($query) => $query->where('pharmacy_id', $pharmacyId))`)
- S5: `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:119` rule CT2: template_*_id lookup hit by grep; confirm it is the sanctioned row-for-row sync copy (CT4) (line: `$company = $this->insuranceCompanies->getQuery(['template_insurance_company_id' => $request->insurance_company_id])->first();`)
- S6: `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:124` rule CT2: template_*_id lookup hit by grep; confirm it is the sanctioned row-for-row sync copy (CT4) (line: `->where('template_insurance_payment_contribution_id', $request->insuranceCard->contribution_id)`)
- S7: `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:125` rule Q3: eager load uses bare relation name, no column projection (line: `->with('insurancePaymentType')->first();`)
- S8: `app/Services/Tenant/CrudServices/CustomersService.php:229` rule G32: arrow function has typed parameter but no return type (line: `->when(DB::connection('tenant')->transactionLevel() > 0, fn (Builder $query) => $query->lockForUpdate())`)
- S9: `app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php:706` rule G3: queries the model directly with query() instead of the service's getQuery() (line: `return (int) $this->invoice->query()->where('pharmacy_id', $pharmacyId)->max('invoice_number');`)
- S10: `database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php:16` rule TN3: Schema::connection() used in a tenant migration under database/migrations/ (line: `$schema = Schema::connection('tenant');`)
- S11: `database/migrations/2026_12_09_110000_make_user_id_nullable_on_invoices_table.php:13` rule TN3: Schema::connection() used in a tenant migration under database/migrations/ (line: `Schema::connection('tenant')->table('invoices', function (Blueprint $table): void {`)
- S12: `database/migrations/2026_12_09_110000_make_user_id_nullable_on_invoices_table.php:20` rule TN3: Schema::connection() used in a tenant migration under database/migrations/ (down) (line: `Schema::connection('tenant')->table('invoices', function (Blueprint $table): void {`)
- S13: `database/migrations/landlord/2026_12_13_000001_add_handover_failure_to_order_requests_table.php:14` rule G32: closure has no return type (void) (line: `Schema::connection('landlord')->table('order_requests', function (Blueprint $table) {`)
- S14: `database/migrations/landlord/2026_12_13_000001_add_handover_failure_to_order_requests_table.php:20` rule G32: closure has no return type (void) (line: `Schema::connection('landlord')->table('order_requests', function (Blueprint $table) {`)
- S15: `database/migrations/landlord/2026_12_13_000001_add_handover_failure_to_order_requests_table.php:29` rule G32: closure has no return type (void), in down() (line: `Schema::connection('landlord')->table('order_requests', function (Blueprint $table) {`)
- S16: `database/migrations/landlord/2026_12_13_000001_add_handover_failure_to_order_requests_table.php:35` rule G32: closure has no return type (void), in down() (line: `Schema::connection('landlord')->table('order_requests', function (Blueprint $table) {`)
- S17: `app/Http/Requests/Api/V1/Pos/CreateInvoiceRequest.php:30` rule G10: backed enum validated with Rule::notIn on a value instead of Rule::enum(AppSources::class)->except([...]) (line: `'source' => ['nullable', Rule::notIn([AppSources::RX_CONSUMER_APP->value])],`)
- S18: `app/Models/Landlord/OrderRequest.php:44` rule Q29: payment_type is a PaymentType enum value, so the cast should name the enum class, not 'integer' (line: `'payment_type' => 'integer',`)
- S19: `app/Jobs/Landlord/CreateTenantOrderJob.php:26` rule J5: queue name 'sync' cannot be checked against config/horizon.php from this diff (line: `$this->onQueue('sync');`)
- S20: `tests/Landlord/Http/Api/V1/CustomerOrderDeliveryTest.php:42` rule TS16: new test class has no @group tag (line: `class CustomerOrderDeliveryTest extends BaseLandlordTestCase`)
- S21: `tests/Landlord/Http/Api/V1/CustomerOrderDeliveryTest.php:83` rule L18: literal 4 compared against the AppSources enum instead of AppSources::RX_CONSUMER_APP->value (line: `$this->assertSame(4, (int) $invoice->source);`)
- S22: `tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php:207` rule Q4: DB::table() used for a routine test query instead of the model query (line: `DB::connection('landlord')->table('order_requests')`)
- S23: `tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php:1824` rule L18: literal 2 asserted for payment_type instead of PaymentType::CASH->value (line: `$this->patchJson('/api/v1/customer/order-requests/'.$this->orderRequest->id, ['payment_type' => PaymentType::CASH->value])->assertOk()->assertJsonPath('payment_type', 2);`)
- S24: `tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php:1829` rule L18: literal 3 asserted for payment_type instead of PaymentType::VISA->value (line: `->assertJsonPath('payment_type', 3)->assertJsonPath('is_delivery', false)->assertJsonPath('totals.delivery_fees', 0)->assertJsonPath('totals.grand_total', 30);`)
- S25: `tests/Landlord/Jobs/CreateTenantOrderJobTest.php:28` rule OB1: Log:: facade used in test code where the rule asks for logger() helpers (line: `$log = Log::spy();`)
- S26: `tests/Landlord/Services/BusinessServices/Customer/CreateCustomerOrderServiceTest.php:12` rule TS16: new test class has no @group tag (line: `class CreateCustomerOrderServiceTest extends BaseLandlordTestCase`)
- S27: `tests/Landlord/Services/BusinessServices/Customer/CreateCustomerOrderServiceTest.php:14` rule TS18: test body has no step comments (line: `public function test_customer_order_accepts_cash_and_visa_payments(): void`)
- S28: `tests/Landlord/Services/BusinessServices/Customer/CreateCustomerOrderServiceTest.php:23` rule TS18: test body has no step comments (line: `public function test_customer_order_rejects_credit_payment(): void`)
- S29: `tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php:47` rule TS18: test body has no step comments (line: `public function test_retries_reuse_existing_draft_and_repair_the_landlord_reference(): void`)
- S30: `tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php:60` rule TS18: test body has no step comments (line: `public function test_non_submitted_request_does_not_create_a_draft(): void`)
- S31: `tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php:70` rule TS18: test body has no step comments (line: `public function test_duplicate_request_reference_is_rejected_by_the_database(): void`)
- S32: `tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php:78` rule TS18: test body has no step comments (line: `public function test_missing_product_mapping_fails_without_creating_an_invoice(): void`)
- S33: `tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php:110` rule SEC7: literal password in test source; confirm it is a throwaway fixture value (line: `'name' => 'Order Customer', 'phone_number' => '01012345678', 'password' => 'Customer#2026Safe9', 'is_active' => true,`)
- S34: `tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php:114` rule L18: status set as literal 1 instead of an enum case (line: `'type' => 1, 'code' => 'tenant-order-direct', 'status' => 1, 'insurance_company_id' => $company->id,`)
- S35: `tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php:117` rule L18: status set as literal 1 instead of an enum case (line: `'title' => ['en' => 'Medicine'], 'percentage' => 20, 'status' => 1, 'insurance_company_id' => $company->id,`)
- S36: `tests/Tenant/Services/BusinessServices/CreateOrderFromLandlordServiceTest.php:129` rule L18: status set as literal 2 instead of OrderRequestStatus case (line: `'subtotal' => 351, 'co_payment_amount' => 70.2, 'delivery_fees' => 30, 'grand_total' => 100.2, 'status' => 2, 'is_chronic' => false,`)
- S37: `tests/Tenant/Http/CustomerControllerTest.php:107` rule TS18: test body has no step comments (line: `public function test_customers_can_share_a_phone_number_on_create_and_update(): void`)
- S38: `tests/Tenant/Http/POSDraftTest.php:405` rule TS18: test body has no step comments (line: `public function test_customer_app_source_is_preserved_on_save_and_publish(): void`)
- S39: `tests/Tenant/Http/POSDraftTest.php:733` rule TS18: test body has no step comments (line: `public function test_publishing_an_unassigned_customer_app_draft_assigns_the_acting_user(): void`)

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

### composer.lock (+43 -43)
```diff
diff --git a/composer.lock b/composer.lock
index cd13f79ae..600b35de6 100644
--- a/composer.lock
+++ b/composer.lock
@@ -195,16 +195,16 @@
         },
         {
             "name": "aws/aws-sdk-php",
-            "version": "3.412.1",
+            "version": "3.412.0",
             "source": {
                 "type": "git",
                 "url": "https://github.com/aws/aws-sdk-php.git",
-                "reference": "e9fbd996791ec73d336abbbeb5e1117e8a5b241b"
+                "reference": "7c50a367dec51d78d3d82c0df232dc25fdf035ad"
             },
             "dist": {
                 "type": "zip",
-                "url": "https://api.github.com/repos/aws/aws-sdk-php/zipball/e9fbd996791ec73d336abbbeb5e1117e8a5b241b",
-                "reference": "e9fbd996791ec73d336abbbeb5e1117e8a5b241b",
+                "url": "https://api.github.com/repos/aws/aws-sdk-php/zipball/7c50a367dec51d78d3d82c0df232dc25fdf035ad",
+                "reference": "7c50a367dec51d78d3d82c0df232dc25fdf035ad",
                 "shasum": ""
             },
             "require": {
@@ -286,10 +286,10 @@
             "support": {
                 "forum": "https://github.com/aws/aws-sdk-php/discussions",
                 "issues": "https://github.com/aws/aws-sdk-php/issues",
-                "source": "https://github.com/aws/aws-sdk-php/tree/3.412.1"
+                "source": "https://github.com/aws/aws-sdk-php/tree/3.412.0"
             },
-            "time": "2026-12-07T19:05:27+00:00",
-            "published-time": "2026-12-07T19:13:13+00:00"
+            "time": "2026-12-04T19:04:16+00:00",
+            "published-time": "2026-12-04T19:11:50+00:00"
         },
         {
             "name": "bacon/bacon-qr-code",
@@ -2510,16 +2510,16 @@
         },
         {
             "name": "firebase/php-jwt",
-            "version": "v7.2.3",
+            "version": "v7.2.2",
             "source": {
                 "type": "git",
                 "url": "https://github.com/googleapis/php-jwt.git",
-                "reference": "ecdd27ef66427d8c2e9f143d034a0cb8618e4612"
+                "reference": "99efeb17d6def8c0295777f2d45b07ff4fdb4e40"
             },
             "dist": {
                 "type": "zip",
-                "url": "https://api.github.com/repos/googleapis/php-jwt/zipball/ecdd27ef66427d8c2e9f143d034a0cb8618e4612",
-                "reference": "ecdd27ef66427d8c2e9f143d034a0cb8618e4612",
+                "url": "https://api.github.com/repos/googleapis/php-jwt/zipball/99efeb17d6def8c0295777f2d45b07ff4fdb4e40",
+                "reference": "99efeb17d6def8c0295777f2d45b07ff4fdb4e40",
                 "shasum": ""
             },
             "require": {
@@ -2578,10 +2578,10 @@
             ],
             "support": {
                 "issues": "https://github.com/googleapis/php-jwt/issues",
-                "source": "https://github.com/googleapis/php-jwt/tree/v7.2.3"
+                "source": "https://github.com/googleapis/php-jwt/tree/v7.2.2"
             },
-            "time": "2026-12-07T23:48:04+00:00",
-            "published-time": "2026-12-08T00:02:18+00:00"
+            "time": "2026-11-17T00:25:19+00:00",
+            "published-time": "2026-11-17T19:16:00+00:00"
         },
         {
             "name": "flix-tech/avro-php",
@@ -2865,16 +2865,16 @@
         },
         {
             "name": "google/auth",
-            "version": "v1.55.5",
+            "version": "v1.55.4",
             "source": {
                 "type": "git",
                 "url": "https://github.com/googleapis/google-auth-library-php.git",
-                "reference": "d769a11254e56198cc27c45519f83167d2bca018"
+                "reference": "1e4e3c7dce5b907d3104731dc77f9f8392a91884"
             },
             "dist": {
                 "type": "zip",
-                "url": "https://api.github.com/repos/googleapis/google-auth-library-php/zipball/d769a11254e56198cc27c45519f83167d2bca018",
-                "reference": "d769a11254e56198cc27c45519f83167d2bca018",
+                "url": "https://api.github.com/repos/googleapis/google-auth-library-php/zipball/1e4e3c7dce5b907d3104731dc77f9f8392a91884",
+                "reference": "1e4e3c7dce5b907d3104731dc77f9f8392a91884",
                 "shasum": ""
             },
             "require": {
@@ -2929,10 +2929,10 @@
             "support": {
                 "docs": "https://cloud.google.com/php/docs/reference/auth/latest",
                 "issues": "https://github.com/googleapis/google-auth-library-php/issues",
-                "source": "https://github.com/googleapis/google-auth-library-php/tree/v1.55.5"
+                "source": "https://github.com/googleapis/google-auth-library-php/tree/v1.55.4"
             },
-            "time": "2026-12-07T23:48:04+00:00",
-            "published-time": "2026-12-08T00:01:08+00:00"
+            "time": "2026-12-03T00:17:29+00:00",
+            "published-time": "2026-12-03T16:36:49+00:00"
         },
         {
             "name": "google/cloud-binary-authorization",
@@ -3407,22 +3407,22 @@
         },
         {
             "name": "guzzlehttp/guzzle",
-            "version": "7.17.4",
+            "version": "7.17.2",
             "source": {
                 "type": "git",
                 "url": "https://github.com/guzzle/guzzle.git",
-                "reference": "12219cc5a3dbfa40f1795d1aefc8a610c2be2dc3"
+                "reference": "fb9a458ae0be20eb36c5d16fefdf3ee4e303f080"
             },
             "dist": {
                 "type": "zip",
-                "url": "https://api.github.com/repos/guzzle/guzzle/zipball/12219cc5a3dbfa40f1795d1aefc8a610c2be2dc3",
-                "reference": "12219cc5a3dbfa40f1795d1aefc8a610c2be2dc3",
+                "url": "https://api.github.com/repos/guzzle/guzzle/zipball/fb9a458ae0be20eb36c5d16fefdf3ee4e303f080",
+                "reference": "fb9a458ae0be20eb36c5d16fefdf3ee4e303f080",
                 "shasum": ""
             },
             "require": {
                 "ext-json": "*",
                 "guzzlehttp/promises": "^2.6.2",
-                "guzzlehttp/psr7": "^2.13.7",
+                "guzzlehttp/psr7": "^2.13.6",
                 "php": "^7.2.5 || ^8.0",
                 "psr/http-client": "^1.0",
                 "symfony/deprecation-contracts": "^2.5 || ^3.0",
@@ -3515,7 +3515,7 @@
             ],
             "support": {
                 "issues": "https://github.com/guzzle/guzzle/issues",
-                "source": "https://github.com/guzzle/guzzle/tree/7.17.4"
+                "source": "https://github.com/guzzle/guzzle/tree/7.17.2"
             },
             "funding": [
                 {
@@ -3531,8 +3531,8 @@
                     "type": "tidelift"
                 }
             ],
-            "time": "2026-12-07T03:06:33+00:00",
-            "published-time": "2026-12-07T03:08:09+00:00"
+            "time": "2026-12-01T23:28:22+00:00",
+            "published-time": "2026-12-01T23:29:35+00:00"
         },
         {
             "name": "guzzlehttp/promises",
@@ -6002,16 +6002,16 @@
         },
         {
             "name": "livewire/livewire",
-            "version": "v3.8.14",
+            "version": "v3.8.13",
             "source": {
                 "type": "git",
                 "url": "https://github.com/livewire/livewire.git",
-                "reference": "599e132a1f157990f78da0f6e482a7d29f0eff73"
+                "reference": "6071a1132d186800e8d2a1589e938c3278628755"
             },
             "dist": {
                 "type": "zip",
-                "url": "https://api.github.com/repos/livewire/livewire/zipball/599e132a1f157990f78da0f6e482a7d29f0eff73",
-                "reference": "599e132a1f157990f78da0f6e482a7d29f0eff73",
+                "url": "https://api.github.com/repos/livewire/livewire/zipball/6071a1132d186800e8d2a1589e938c3278628755",
+                "reference": "6071a1132d186800e8d2a1589e938c3278628755",
                 "shasum": ""
             },
             "require": {
@@ -6066,7 +6066,7 @@
             "description": "A front-end framework for Laravel.",
             "support": {
                 "issues": "https://github.com/livewire/livewire/issues",
-                "source": "https://github.com/livewire/livewire/tree/v3.8.14"
+                "source": "https://github.com/livewire/livewire/tree/v3.8.13"
             },
             "funding": [
                 {
@@ -6074,8 +6074,8 @@
                     "type": "github"
                 }
             ],
-            "time": "2026-12-07T16:18:29+00:00",
-            "published-time": "2026-12-07T18:49:11+00:00"
+            "time": "2026-12-01T16:03:10+00:00",
+            "published-time": "2026-12-02T16:37:11+00:00"
         },
         {
             "name": "maatwebsite/excel",
@@ -8134,16 +8134,16 @@
         },
         {
             "name": "phpmailer/phpmailer",
-            "version": "v7.5.0",
+            "version": "v7.4.1",
             "source": {
                 "type": "git",
                 "url": "https://github.com/PHPMailer/PHPMailer.git",
-                "reference": "1e4667f4341d9c084a5ab1f1cb8399f99f5a6741"
+                "reference": "4ddb1d8485a4216f8a97beaf185361669c619dc2"
             },
             "dist": {
                 "type": "zip",
-                "url": "https://api.github.com/repos/PHPMailer/PHPMailer/zipball/1e4667f4341d9c084a5ab1f1cb8399f99f5a6741",
-                "reference": "1e4667f4341d9c084a5ab1f1cb8399f99f5a6741",
+                "url": "https://api.github.com/repos/PHPMailer/PHPMailer/zipball/4ddb1d8485a4216f8a97beaf185361669c619dc2",
+                "reference": "4ddb1d8485a4216f8a97beaf185361669c619dc2",
                 "shasum": ""
             },
             "require": {
@@ -8204,7 +8204,7 @@
             "description": "PHPMailer is a full-featured email creation and transfer class for PHP",
             "support": {
                 "issues": "https://github.com/PHPMailer/PHPMailer/issues",
-                "source": "https://github.com/PHPMailer/PHPMailer/tree/v7.5.0"
+                "source": "https://github.com/PHPMailer/PHPMailer/tree/v7.4.1"
             },
             "funding": [
                 {
@@ -8212,8 +8212,8 @@
                     "type": "github"
                 }
             ],
-            "time": "2026-12-07T09:11:57+00:00",
-            "published-time": "2026-12-07T09:13:15+00:00"
+            "time": "2026-12-04T10:35:10+00:00",
+            "published-time": "2026-12-04T10:35:39+00:00"
         },
         {
             "name": "phpoffice/phpspreadsheet",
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
(not shown: the total size limit was reached; hunk headers only)
@@ -161,7 +161,7 @@
```

### resources/views/pos/v1/show.blade.php (+1 -1)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -94,7 +94,7 @@ class="payment">{{isset($invoice->notes)?$invoice->notes:$invoice->customer->def
```

### tests/Landlord/Http/Api/V1/CustomerOrderDeliveryTest.php (+365 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,365 @@
@@ -0,0 +1,365 @@
```

### tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php (+79 -15)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -13,6 +13,7 @@
@@ -42,6 +43,7 @@
@@ -55,6 +57,7 @@
@@ -177,6 +180,40 @@ protected function setUp(): void
@@ -961,11 +998,11 @@ public function test_customer_can_remove_uncovered_items_one_at_a_time_before_su
@@ -980,7 +1017,7 @@ public function test_customer_cannot_submit_a_product_after_it_is_deactivated():
@@ -1066,7 +1103,7 @@ public function test_customer_can_keep_history_with_only_one_active_open_request
@@ -1501,7 +1538,7 @@ public function test_submission_accepts_chronic_claim(): void
@@ -1745,7 +1782,7 @@ public function test_submission_rejects_a_pharmacy_belonging_to_a_testing_tenant
@@ -1769,9 +1806,34 @@ public function test_submission_preserves_item_snapshots_and_loaded_relations():
@@ -1782,6 +1844,8 @@ public function test_submission_preserves_item_snapshots_and_loaded_relations():
@@ -1896,7 +1960,7 @@ public function test_submission_uses_explicit_pharmacy_with_changed_location_and
@@ -1919,7 +1983,7 @@ public function test_submission_rejects_explicit_pharmacy_that_does_not_serve_ch
@@ -2238,7 +2302,7 @@ public function test_submission_preserves_existing_chronic_status(): void
@@ -2695,7 +2759,7 @@ public function test_order_submit_returns_422_when_pharmacy_does_not_support_ite
@@ -2800,7 +2864,7 @@ public function test_submission_rejects_a_deleted_product_without_changing_statu
@@ -3077,7 +3141,7 @@ public function test_customer_cannot_submit_with_a_location_without_a_saved_addr
@@ -3132,7 +3196,7 @@ public function test_customer_cannot_submit_with_another_customers_insurance_car
@@ -3203,7 +3267,7 @@ public function test_customer_cannot_submit_with_a_location_that_is_not_an_area(
```

### tests/Landlord/Jobs/CreateTenantOrderJobTest.php (+48 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,48 @@
```

### tests/Landlord/Services/BusinessServices/Customer/CreateCustomerOrderServiceTest.php (+30 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,30 @@
```

### tests/Tenant/Http/CustomerControllerTest.php (+25 -2)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -104,6 +104,29 @@ public function test_store_method_creates_new_customer()
@@ -294,7 +317,7 @@ public function test_non_admin_user_cant_export_customers()
@@ -703,7 +726,7 @@ public function test_no_kafka_messages_are_sent_when_kafka_is_disabled()
```

### tests/Tenant/Http/POSDraftTest.php (+50 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -6,6 +6,7 @@
@@ -401,6 +402,37 @@ public function test_retail_pos_insurance_draft_with_no_plan_is_confirmed_as_ins
@@ -698,6 +730,24 @@ public function test_insurance_pos_user_publishes_an_insurance_pos_draft_and_it_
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

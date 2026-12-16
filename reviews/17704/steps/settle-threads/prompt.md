You are settling the open comment threads of a pull request that is being reviewed again. Each thread below raised a
problem in an earlier round. The author may have pushed a fix since, replied to the thread, or both. Your job is to
say, for every thread, whether the problem is now fixed, using the reviewed code: the author's feature branch as
pushed now, with the latest main branch merged in. A fix that sits only on the PR's merge branch (a pivot branch) and not
on the feature branch does not count here; the branch checks report that separately.

You may read anything in the worktree (the current directory) and run read-only git commands. You may not change any
file. The reviewed commit is `89f17e1ed6ffd83e96465e8cc784a1260a91457e`; read a file there with `git show 89f17e1ed6ffd83e96465e8cc784a1260a91457e:<path>` when the excerpt below is
not enough. Look for the problem itself, not only the line it was attached to: code moves, and a fix can sit in
another method or file.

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

## How to settle each thread

Give every thread exactly one settlement:

- `fixed`: the problem the thread describes can no longer happen. Say what changed, in plain words.
- `not fixed`: the problem is still there. Say what is still missing and why it matters, briefly.
- `partly fixed`: some of it is fixed, some is not. Say what changed and what is still missing.
- `disputed`: someone replied on the thread disagreeing (it is not a bug, it is on purpose, it is handled
  elsewhere) and did not change the code to fix it. Weigh their argument honestly against the code: read what they
  point at. Say plainly whether it holds (`holds`: true means they are right and the concern can be dropped; false
  means the concern stands, and say why).

A reply that only says "fixed" or "done" is not proof: check the code. A thread you can not settle from the code
still gets your best settlement, with what you could not check said in `reason`.

`reason` is one paragraph for the owner, who has not read the code: which class and method, what it does now, and
why that settles the thread. `what_changed`, `missing`, `why_it_matters` and `answer` may be sent to the PR's author
as a reply, so write them as one person to another: plain, short, polite, with no internal labels, no thread ids, no
review stage or model names.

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

## The threads

### Thread ref 1

Posted by Mustafa (a person on the team), on `app/Services/Tenant/BusinessServices/Order/CreateOrderFromLandlordService.php:51`.

Comments, oldest first:

1. **Mustafa:** **Critical** The confirmed order lands in a new tenant `orders` table that no screen reads, instead of a draft invoice the POS can continue
   
   The whole feature is: customer confirms the order request, and it becomes a **draft invoice** in the tenant pharmacy, handed to the existing POS/invoices module. Right now the cashier opens retail POS, insurance POS or sales history and finds nothing, because nothing reads `App\Models\Tenant\Order`. The chosen payment type can't load on POS page load either, since both screens read it from `invoices.payment_type` (`PosHandler.php:117`, `InsurancePosDraftResource.php:33`).
   
   How the POS resumes a draft today, which this needs to plug into:
   - A draft is an `Invoice` with `status = DRAFT` plus a cart, both sharing a `session_id` (`PosHandler.php:86`, `PosInsurance/ScreenController.php:55`).
   - `CreateInvoiceService` rebuilds the draft's lines from that cart on every save (`CreateInvoiceService.php:132-165`), so a draft with no cart gets emptied or fails on the first save.
   - The insurance POS only shows a draft when `type = INSURANCE`, and needs the tenant insurance company and contribution (mapped via `template_insurance_company_id` / `template_insurance_payment_contribution_id`), `insurance_number` and `is_chronic`.
   
   Fix: drop the tenant `orders` / `order_items` models, services, DTOs, `OrderStatus` and the five tenant migrations. In one tenant transaction, find or create the customer, create a cart and cart items with a new session ULID, then create the draft through `CreateInvoiceService` the same way `SaveInsuranceCartDraftService` does, with `status = DRAFT`, `payment_type`, `is_home_delivery` (from `is_delivery`), `delivery_fees`, `source = RX_CONSUMER_APP`, `type = INSURANCE`, the mapped insurance company and contribution, `insurance_number` and `is_chronic`. Dedupe retries on a unique landlord order request id stored on the invoice. Once the draft exists, write `tenant_id` and `tenant_invoice_id` back to the landlord `order_requests` row, so the landlord always knows which tenant invoice the request became.

The code now:

`app/Services/Tenant/BusinessServices/Order/CreateOrderFromLandlordService.php` is not in the reviewed code (deleted or renamed).

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 2

Posted by Mustafa (a person on the team), on the whole PR.

Comments, oldest first:

1. **Mustafa:** **Major** Story acceptance criteria 2 to 6 have no code in this PR
   
   Nothing in the diff touches views, Livewire, Filament, routes, permissions or `lang/`. So staff can't find customer app orders, and the landlord can't see them:
   - **Order source column and filter** on the invoices index and sales history, reading `invoices.source = RX_CONSUMER_APP`, behind a new permission (users without it see neither the column nor the filter). Existing sources and filters must keep working.
   - **Payment type** label (Cash on Delivery / Visa on Delivery) on the draft's details and in the list.
   - **Responsible user:** the draft's user is **nullable** (owner's decision): the draft is created with no user, and whoever continues it in the POS becomes its user. Today `invoices.user_id` is `NOT NULL` with a cascade-delete FK, and `CreatePOSInvoiceDTO` validates it as `required|string`. So this needs a migration making the column nullable (on a populated table, so follow the migrations skill), the DTO rule relaxed for this path, and a check that screens and exports reading `$invoice->user` handle null.
   - **Landlord dashboard** page for customer app order requests: order number, source, customer, tenant, pharmacy, payment type, status, created at, and the assigned user when there is one.
   - **Arabic and English** strings for the source, payment types, statuses, columns, filters and messages.
   
   Fix: add these on top of the draft invoice from the Critical thread, or split them into follow-up stories and link them here.

The code now:

(a comment on the whole PR, not on a file)

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 3

Posted by Mustafa (a person on the team), on `database/migrations/landlord/2026_10_18_115656_create_orders_table.php:15`.

Comments, oldest first:

1. **Mustafa:** **Major · SN7** The landlord `orders` and `order_items` tables are a second copy of `order_requests`
   
   Once submitted, an order request can't change (`UpdateOrderRequestService.php:154` only edits OPEN requests). Yet submit copies its customer, card, insurance company, tenant, pharmacy, location, four totals, payment type and is_delivery into `orders`, and every line into `order_items`. The copy adds a third status lifecycle, `CustomerOrderStatusEnum`, whose only value is PENDING and never moves, and it drifts: when the customer cancels, the request says cancelled while the order still says PENDING. The landlord dashboard would then have to pick between two tables that disagree.
   
   Fix: drop the landlord `Order`, `OrderItem`, their DTOs and CRUD services, `CreateCustomerOrderService`, `CustomerOrderStatusEnum` and both landlord migrations. Dispatch the job with `order_request_id`, and keep the hand-over state on `order_requests` itself (`tenant_id`, `tenant_invoice_id`).

The code now:

`database/migrations/landlord/2026_10_18_115656_create_orders_table.php` is not in the reviewed code (deleted or renamed).

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 4

Posted by Mustafa (a person on the team), on `app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php:49`.

Comments, oldest first:

1. **Mustafa:** **Scope** Cancel and reject after submit are out of scope for this story
   
   This story covers one action only: the customer confirms the order request, and it becomes a draft invoice in the tenant pharmacy. Cancelling or rejecting a submitted request, and carrying that to the tenant, is not part of it. So please don't build it in this PR, and revert anything here that was added for actions beyond confirming.

The code now:

`app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php` lines 34-53 at `89f17e1ed6` (the thread's line may have moved since it was posted):
```
   34          $pharmacy = $dto->pharmacy_id === null ? null : $this->pharmacyService->firstById($dto->pharmacy_id, columns: ['id', 'tenant_id', 'tenant_pharmacy_id', 'is_active']);
   35  
   36          if (! $pharmacy instanceof Pharmacy || ! $pharmacy->is_active || $pharmacy->tenant_pharmacy_id === null) {
   37              throw ValidationException::withMessages(['pharmacy_id' => [__('app.order_requests.pharmacy_unavailable')]]);
   38          }
   39  
   40          $submission = UpdateOrderRequestDTO::fromArray([...$dto->toArray(), 'tenant_id' => $pharmacy->tenant_id, 'pharmacy_id' => $pharmacy->id, 'status' => OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value]);
   41  
   42          $updated = $this->updateOrderRequestService->handle($customer, $submission, $orderRequest);
   43          DB::connection('landlord')->afterCommit(function () use ($updated): void {
   44              try {
   45                  CreateTenantOrderJob::dispatch($updated->id);
   46              } catch (Throwable $exception) {
   47                  logger()->error(sprintf('%s: %s on file %s line %s', __METHOD__, $exception->getMessage(), $exception->getFile(), $exception->getLine()), ['order_request_id' => $updated->id, 'tenant_id' => $updated->tenant_id]);
   48              }
   49          });
   50  
   51          return $updated;
   52      }
   53  }
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 5

Posted by Mustafa (a person on the team), on `app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php:56`.

Comments, oldest first:

1. **Mustafa:** **Major · TX9, J1** A failed hand-over is lost, and the customer gets an error for an order that was saved
   
   If the dispatch throws, this callback runs after the landlord commit and rethrows, so the customer gets a 500 while the request is already submitted. Retrying then returns 422 "not editable". If the job itself fails, it gets 3 tries over about 40 seconds (`CreateTenantOrderJob`: backoff 10s and 30s), and `failed()` only writes a log line. Example: the tenant database is in maintenance for a minute after Mona confirms. The app shows "awaiting pharmacy" forever, the pharmacy never gets the draft, and nothing records that the hand-over failed or re-sends it.
   
   Fix:
   - Don't rethrow after the commit. Log it and let the sweep below pick it up.
   - Treat `order_requests.tenant_invoice_id` being set as "handed over".
   - Add a scheduled command that re-dispatches submitted requests with no `tenant_invoice_id` older than a few minutes (query first, then dispatch).
   - Give the job more room (for example 5 tries, backoff `[10, 60, 300, 900]`), and call `$this->fail()` straight away for errors a retry can't fix.
   
   The tenant side already dedupes, so a re-send is safe.

The code now:

`app/Services/Landlord/BusinessServices/Customer/OrderRequest/SubmitOrderRequestService.php` lines 41-53 at `89f17e1ed6` (the thread's line may have moved since it was posted):
```
   41  
   42          $updated = $this->updateOrderRequestService->handle($customer, $submission, $orderRequest);
   43          DB::connection('landlord')->afterCommit(function () use ($updated): void {
   44              try {
   45                  CreateTenantOrderJob::dispatch($updated->id);
   46              } catch (Throwable $exception) {
   47                  logger()->error(sprintf('%s: %s on file %s line %s', __METHOD__, $exception->getMessage(), $exception->getFile(), $exception->getLine()), ['order_request_id' => $updated->id, 'tenant_id' => $updated->tenant_id]);
   48              }
   49          });
   50  
   51          return $updated;
   52      }
   53  }
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 6

Posted by Mustafa (a person on the team), on `app/Services/Tenant/BusinessServices/Order/CreateOrderFromLandlordService.php:45`.

Comments, oldest first:

1. **Mustafa:** **Major · DC7** With separate customers on, the phone lookup attaches another pharmacy's customer to this order
   
   The job runs in a queue worker with no logged-in user, so `BelongsToPharmacyScope` does nothing and this lookup searches the whole tenant. Example: the tenant has `separate_customers` on, and walk-in customer 01012345678 belongs to pharmacy B. She orders from pharmacy A in the app. A's draft gets B's customer, whom A's staff can't see in the POS (`Customer::scopeOn`). Creating a new customer for A is blocked today, because `CustomersService.php:153` makes the phone number unique across the whole tenant.
   
   Owner's decision: a pharmacy may have more than one customer with the same phone number. So:
   - Look up the customer only inside the order's pharmacy, by the landlord customer link (see the `template_customer_id` thread).
   - If there's none, create a new customer in that pharmacy even when the phone is already used by another customer.
   - Relax the tenant-wide phone uniqueness in `CustomersService::validateBeforeCreate` accordingly, and update the "Phone Uniqueness" rule in `docs/modules/customer-management.md`.
   - Add a test: separate customers on, the phone already exists under another pharmacy, and the order gets a new customer in its own pharmacy.
   
   Wallets are fine here: creating a tenant customer creates no wallet, and postpaid isn't offered, so the separate-wallets flag never comes into play.

The code now:

`app/Services/Tenant/BusinessServices/Order/CreateOrderFromLandlordService.php` is not in the reviewed code (deleted or renamed).

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 7

Posted by Mustafa (a person on the team), on `app/Services/Tenant/BusinessServices/Order/CreateOrderFromLandlordService.php:45`.

Comments, oldest first:

1. **Mustafa:** **Major · DC7** No `template_customer_id` link, so a phone number decides who the customer is
   
   `landlord_customer_id` is carried on the DTO, but the match ignores it and uses the phone. This goes wrong in several ways:
   - A customer who changes their landlord phone gets a second tenant customer. If the new number already belongs to a walk-in, the order lands on the walk-in.
   - `customers.phone_number` has only a plain index, and `->first()` has no order, so legacy duplicate phones resolve to an arbitrary row.
   - Two first orders arriving together can both miss and create two customers.
   
   I know this part is still in progress. It needs to land before this ships.
   
   Fix:
   - Add `customers.template_customer_id` (an indexed ULID, no FK, since it points at the landlord).
   - Match on it, scoped to the order's pharmacy; if there's no match, create a new customer with the link set.
   - Wrap find-or-create in a short lock on the landlord customer id, so two concurrent orders can't create duplicates.

The code now:

`app/Services/Tenant/BusinessServices/Order/CreateOrderFromLandlordService.php` is not in the reviewed code (deleted or renamed).

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 8

Posted by Mustafa (a person on the team), on `app/DataTransferObjects/Tenants/Orders/OrderItemDTO.php:26`.

Comments, oldest first:

1. **Mustafa:** **Major · DC2** A product replace before delivery crashes the hand-over on every try
   
   The job reads the catalog live when it runs. Merging products runs on the same `sync` queue and ends with `DeleteOldReferencesJob` soft-deleting the old product. Example: Sara confirms an order with product P, then staff merge P into Q while the queue is busy. When her job runs, `masterfile` is null (the relation skips trashed rows), and `getRelation('item')` fails. All 3 tries fail the same way, so a re-send can't heal it and the pharmacy never gets the order. The same crash happens if the insurance card is soft-deleted before the job runs (`$card->policy_number`).
   
   Fix: freeze the item id (`item_landlord_id`) and the policy number on the request lines at submit (`UpdateOrderRequestService.php:65-67` already loads the products). At minimum, add `withTrashed()` to these eager loads, and throw a typed exception that fails the job without retrying when a line can't be mapped.

The code now:

`app/DataTransferObjects/Tenants/Orders/OrderItemDTO.php` is not in the reviewed code (deleted or renamed).

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 9

Posted by Mustafa (a person on the team), on `app/Enum/AppSources.php:10`.

Comments, oldest first:

1. **Mustafa:** **Major** Source 4 must mean "created from a landlord order request" and never change, but POS can both send it and overwrite it
   
   Two problems with the new `RX_CONSUMER_APP` value:
   - **Any POS client can now send it.** `CreatePOSInvoiceDTO.php:283` and `CashRegisterActivityDTO.php:122` validate with `Rule::in(AppSources::values())`, so a desktop or API client can post a normal sale with `source: 4`, and it will show up as a customer app order in the new filter.
   - **POS overwrites it.** Once the draft is a real invoice, continuing it in the POS saves through `CreateInvoiceService`. That calls `InvoiceService::create($dto, $existingInvoice)`, which updates the existing row from the DTO, and the DTO always defaults `source` to `RX_CLOUD_APP` (`CreatePOSInvoiceDTO.php:74-76, 128, 235`). So the first save or publish turns 4 into 1, and the order disappears from the source filter.
   
   Fix:
   - Exclude `RX_CONSUMER_APP` from those two validation rules, for example `Rule::in(array_diff(AppSources::values(), [AppSources::RX_CONSUMER_APP->value]))` or an enum helper.
   - Only the landlord hand-over sets 4.
   - In `InvoiceService::create`, when the existing invoice's source is `RX_CONSUMER_APP`, drop `source` from the update data, so draft saves, publish and payment-type changes all keep it.
   - Add a test: open the customer app draft in the POS, save and publish it, and check the source is still 4.

The code now:

`app/Enum/AppSources.php` lines 1-16 at `89f17e1ed6` (the thread's line may have moved since it was posted):
```
    1  <?php
    2  
    3  namespace App\Enum;
    4  
    5  enum AppSources: int
    6  {
    7      case RX_CLOUD_APP = 1;
    8      case RX_DESKTOP_APP = 2;
    9      case RX_DESKTOP_OFFLINE_APP = 3;
   10      case RX_CONSUMER_APP = 4;
   11  
   12      public static function values(): array
   13      {
   14          return array_column(self::cases(), 'value');
   15      }
   16  }
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 10

Posted by Mustafa (a person on the team), on `app/DataTransferObjects/Landlord/OrderRequests/UpdateOrderRequestDTO.php:95`.

Comments, oldest first:

1. **Mustafa:** **Minor** The cash-or-visa rule lives in one place only
   
   This line is the only place that limits customer app orders to CASH and VISA. The submit and update endpoints both use it, and submit refuses an empty value, so nothing reachable can deliver CREDIT, POSTPAID or ISUPPLY_PREPAID today. But the order DTOs further down the hand-over (`Landlord/Orders/OrderDTO.php:72`, `Tenants/Orders/OrderDTO.php:89`) accept all five types, and the tenant one accepts null too. A POSTPAID draft would ask for a customer wallet in the POS. Tests reject only CREDIT, and only on PATCH.
   
   Fix: add something like `PaymentType::customerAppCases()` returning CASH and VISA, and use it with `required` on every DTO in the hand-over path, including whatever builds the draft invoice. Test one rejected value per excluded type on both submit and update.

The code now:

`app/DataTransferObjects/Landlord/OrderRequests/UpdateOrderRequestDTO.php` lines 80-99 at `89f17e1ed6` (the thread's line may have moved since it was posted):
```
   80       */
   81      public static function rules(): array
   82      {
   83          return [
   84              'location_id' => ['nullable', 'string'],
   85              'customer_insurance_card_id' => ['nullable', 'ulid'],
   86              'insurance_company_id' => ['nullable', 'string'],
   87              'subtotal' => ['nullable', 'numeric', 'between:0,999999.99'],
   88              'co_payment_amount' => ['nullable', 'numeric', 'between:0,999999.99'],
   89              'delivery_fees' => ['nullable', 'integer'],
   90              'grand_total' => ['nullable', 'numeric', 'between:0,999999.99'],
   91              'status' => ['nullable', Rule::enum(OrderRequestStatus::class)],
   92              'tenant_id' => ['nullable', 'string'],
   93              'pharmacy_id' => ['nullable', 'ulid'],
   94              'is_chronic' => ['nullable', 'boolean'],
   95              'payment_type' => ['nullable', Rule::enum(PaymentType::class)->only([PaymentType::CASH, PaymentType::VISA])],
   96              'is_delivery' => ['nullable', 'boolean'],
   97          ];
   98      }
   99  }
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 11

Posted by Mustafa (a person on the team), on `app/Services/Landlord/BusinessServices/Customer/Order/CreateCustomerOrderService.php:30`.

Comments, oldest first:

1. **Mustafa:** **Minor** The chronic or acute choice is dropped in the hand-over
   
   `order_requests.is_chronic` is stored at submit, but nothing carries it onward. Example: Sara submits a chronic claim, and the insurance draft defaults to acute. The tenant applies the copay ceiling differently for acute claims when the company's ceiling covers chronic only (`CreateInvoiceService.php:127`), so the copay she's charged can differ from the `co_payment_amount` she was quoted.
   
   Fix: carry `is_chronic` onto the draft invoice.

The code now:

`app/Services/Landlord/BusinessServices/Customer/Order/CreateCustomerOrderService.php` is not in the reviewed code (deleted or renamed).

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 12

Posted by Mustafa (a person on the team), on `database/migrations/landlord/2026_10_18_115656_create_orders_table.php:17`.

Comments, oldest first:

1. **Mustafa:** **Minor · DB21, DB5, DB1** Schema problems in the new tables
   
   These go away if the two `orders` threads above are done. If any of these tables stay:
   - `order_request_id` has no foreign key, no unique key and no index, yet the whole flow hangs on it. Only a row lock in code stops a second order for the same request.
   - `status` has a default.
   - `customer_id`, `source`, `payment_type` and `is_delivery` are always written but nullable.
   - Four ALTER migrations change tables this same PR creates. Fold them into the create migrations.
   - The tenant `landlord_*_id` columns aren't indexed.
   - `add_customer_id_to_orders_table` lacks the `hasColumn` guard its siblings have.
   - The tenant `customer_id` FK uses restrict, so deleting such a customer hits a raw DB error (`validateBeforeDelete` only checks invoices).
   
   Fix: `foreignUlid('order_request_id')->unique()->constrained()`, NOT NULL with no default, and index the landlord ids.

The code now:

`database/migrations/landlord/2026_10_18_115656_create_orders_table.php` is not in the reviewed code (deleted or renamed).

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 13

Posted by rami.amro.ahmed (a person on the team), on `app/Console/Kernel.php:47`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Major · J** An order request that can never hand over is resent every 5 minutes, forever
   
   Some requests fail every time. The pharmacy may not have mapped the insurance company or contribution (`CreateTenantOrderService.php:121`, `:128`), a line may not map (`:102`), or the totals guard may throw (`:178`). Requests already awaiting before this deploy have no `payment_type` and fail at `:94`. Each one stays `AWAITING_PHARMACY_ACCEPTANCE` with no `tenant_invoice_id`, so this sweep picks it up again 5 minutes later. Nothing marks it failed. The customer's order never reaches the pharmacy, nobody sees why, and the `sync` queue carries 4 or 5 overlapping 5-try chains per stuck request, each run holding the tenant `pharmacies` lock.
   
   Also in `app/Jobs/Landlord/CreateTenantOrderJob.php:38-40`, where `fail()` and `failed()` only log.
   
   Record a terminal failure on the request, for example a nullable `handover_failed_at` plus a reason, set in the job's catch and in `failed()`. Then add `->whereNull('handover_failed_at')` to this query. Make the job `ShouldBeUnique` with `uniqueId()` returning `$this->orderRequestId`. Moving the closure into an artisan command, like its siblings, makes it testable. Add a test that a request that cannot hand over is not resent after it fails.

The code now:

`app/Console/Kernel.php` lines 32-62 at `89f17e1ed6` (the thread's line may have moved since it was posted):
```
   32              return;
   33          }
   34  
   35          // Landlord commands
   36          $schedule->command('queue:prune-batches')->daily();
   37          // Deletes landlord user API tokens a day after they expire; runs with no pharmacy selected, so pharmacy tokens are never touched
   38          $schedule->command('sanctum:prune-expired --hours=24')->daily()->onOneServer();
   39          $schedule->command('horizon:snapshot')->everyFiveMinutes();
   40          $schedule->command('insurance-statements:rotate')->monthlyOn(1, '00:00')->withoutOverlapping()->onOneServer();
   41          $schedule->command('insurance-payouts:activate')->dailyAt('00:35')->withoutOverlapping()->onOneServer();
   42          $schedule->command('eta-e-invoices:scan')->everyFifteenMinutes()->withoutOverlapping()->onOneServer();
   43  
   44          $schedule->command('customer-order:handover')->everyFiveMinutes()->withoutOverlapping()->onOneServer();
   45  
   46          // These already run once for every tenant on their own.
   47          $schedule->command('exports:clean')->daily();
   48          $schedule->command('product:expire')->monthlyOn();
   49          $schedule->command('tenants:artisan', ['model:prune --model=App\\Models\\Tenant\\Audit'])->daily()->at('23:00');
   50          $schedule->command('eta-e-invoices:poll')->everyFifteenMinutes()->withoutOverlapping(60);
   51          $schedule->command('eta-e-invoices:sweep')->hourly()->withoutOverlapping(60);
   52  
   53          // Queued jobs have no way to run for every tenant themselves, so these visit each tenant and queue the job inside it.
   54          // Laravel calls this method with the schedule alone and never injects extra arguments, so the runner is taken from the container here.
   55          $runForEachTenant = $this->app->make(RunForEachTenantService::class);
   56          $schedule->call(fn () => $runForEachTenant->handle(fn () => GetETASubmissionDetails::dispatch()))->name('eta-submission-details')->everyFifteenMinutes();
   57          $schedule->call(fn () => $runForEachTenant->handle(fn () => SyncDocumentsToETA::dispatch()))->name('eta-sync-documents')->everyFifteenMinutes();
   58          $schedule->call(fn () => $runForEachTenant->handle(fn () => GenerateCogsReport::dispatch(now())))->name('cogs-report')->daily();
   59          $schedule->call(fn () => $runForEachTenant->handle(fn () => GenerateDistributorsBalanceReport::dispatch(now()->subDay())))->name('distributors-balance-report')->dailyAt('00:20');
   60          $schedule->call(fn () => $runForEachTenant->handle(fn () => GenerateThirdPartyBalanceReport::dispatch(now()->subDay())))->name('third-party-balance-report')->dailyAt('00:25');
   61          $schedule->call(fn () => $runForEachTenant->handle(fn () => GenerateSafeTransactionsReport::dispatch(now())))->name('safe-transactions-report')->dailyAt('00:10');
   62      }
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 14

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:155`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Major · DC9** The customer-app draft takes the highest invoice number in the whole tenant, so the branch's numbering jumps
   
   The job runs with no logged-in user, so `BelongsToPharmacyScope` returns early. `CreateInvoiceService::getMaxInvoiceNumber()` (`CreateInvoiceService.php:704-708`, called at `:244`) then reads `max('invoice_number')` across every pharmacy. Example: branch A is at invoice 120 and branch B at 5000. A's customer-app draft gets 5001. The number survives publish (`InvoiceService::create` unsets `invoice_number` on update), and A's next sales run 5002, 5003 and on.
   
   Pass the pharmacy explicitly in `CreateInvoiceService`: `getMaxInvoiceNumber(string $pharmacyId)` returns `(int) $this->invoice->query()->where('pharmacy_id', $pharmacyId)->max('invoice_number')`, and `:244` calls it with `$dto->pharmacy_id`. With a logged-in user the result is the same, because the scope already filters on that pharmacy. Add a test with two pharmacies whose invoice numbers differ, asserting the draft's number.

The code now:

`app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php` lines 140-170 at `89f17e1ed6` (the thread's line may have moved since it was posted):
```
  140              $cartItem = $this->addItemToCart->addNewItem(new CreateCartItemDTO(
  141                  name: $product->item->name,
  142                  price: (float) $line->unit_price,
  143                  item_landlord_id: $product->item->id,
  144                  selected_unit_id: $product->packaging_id,
  145                  cart_id: $cart->id,
  146                  sub_total: null,
  147                  grand_total: null,
  148                  quantity: (int) $line->quantity,
  149              ));
  150              $cartItem->forceFill(['pharmacy_id' => $pharmacyId])->save();
  151          }
  152  
  153          $limits = collect($company->copay_ceiling_limit)->filter('is_numeric');
  154          $invoice = $this->saveDraft->handle($cart->refresh(), new CreatePOSInvoiceDTO(
  155              user_id: null,
  156              customer_id: $customer->id,
  157              session_id: $sessionId,
  158              pharmacy_id: $pharmacyId,
  159              payment_type: $request->payment_type,
  160              discount_type: $cart->discount_type === null ? null : (string) $cart->discount_type,
  161              is_home_delivery: $request->is_delivery,
  162              delivery_fees: (float) $request->delivery_fees,
  163              insurance_number: $request->insuranceCard->policy_number,
  164              insurance_co_payment: (float) $contribution->percentage,
  165              insurance_company_id: $company->id,
  166              is_insurance: true,
  167              insurance_payment_type: $contribution->insurancePaymentType->type,
  168              insurance_contribution_id: $contribution->id,
  169              is_chronic: $request->is_chronic,
  170              source: AppSources::RX_CONSUMER_APP->value,
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 15

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Tenant/CrudServices/CustomersService.php:97`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Major · TX1** Every customer create now locks the tenant's first `pharmacies` row, which blocks that pharmacy's writes
   
   This line X-locks the lowest-id pharmacy for every customer create: POS, Livewire, desktop sync (`CreateOrUpdateCustomer`) and the API. The hand-over takes the same lock at the start of `createDraft` and holds it through the whole draft build. Tenant tables have foreign keys to `pharmacies`, and InnoDB takes a shared lock on the parent row for each child insert. While the lock is held, inserts into that pharmacy (invoices, cart items, stock) wait. A POS sale whose insert already holds the customer row can deadlock with `MAX(code) FOR UPDATE` here, so InnoDB rolls back the cashier's sale. This is reasoned from InnoDB's FK locking, not reproduced.
   
   Also in `app/Services/Landlord/BusinessServices/Customer/Order/CreateTenantOrderService.php:106`.
   
   The two locks do the same job: `MAX(code) ... FOR UPDATE` (`:229-231`) alone serialises code generation. Drop the `pharmacies` row lock in both files. If a lock on something no table references is wanted, use a named lock (`GET_LOCK`) or retry once on a duplicate key on `customers_code_pharmacy_id_unique`. In `CreateTenantOrderService`, lock just before the customer create, not at the top of `createDraft`.

The code now:

`app/Services/Tenant/CrudServices/CustomersService.php` lines 82-112 at `89f17e1ed6` (the thread's line may have moved since it was posted):
```
   82  
   83      public function cursorPaginate(array $filters = [], array $withRelation = []): CursorPaginator
   84      {
   85          return $this
   86              ->getQuery(filters: $filters)
   87              ->with($withRelation)
   88              ->cursorPaginate();
   89      }
   90  
   91      /**
   92       * @throws ValidationException
   93       */
   94      public function create(CreateCustomerDTO $dto): Customer
   95      {
   96          return DB::connection('tenant')->transaction(function () use ($dto): Customer {
   97              if (is_null($dto->code)) {
   98                  $max_code = $this->getMaxCode(pharmacy_id: $dto->pharmacy_id);
   99                  $dto->code = $max_code;
  100              }
  101              $this->validateBeforeCreate($dto);
  102  
  103              if (! is_null($dto->id)) {
  104                  // accept ulid from desktop instead of web ulid
  105                  $data = $dto->toArray();
  106                  $customer = new Customer($data);
  107                  $customer->id = $dto->id; // force assign
  108                  $customer->save();
  109              } else {
  110                  $customer = $this->getQuery()->create($dto->toArray());
  111              }
  112  
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

## What to answer

One JSON block and nothing after it. One entry per thread, with its `ref`:

```json
{"settlements": [
  {"ref": 1, "status": "fixed | not fixed | partly fixed | disputed",
   "reason": "one paragraph for the owner",
   "what_changed": "what the author changed (fixed, partly fixed), else empty",
   "missing": "what is still missing (not fixed, partly fixed), else empty",
   "why_it_matters": "why the missing part matters, one or two sentences (not fixed, partly fixed), else empty",
   "author_point": "the author's argument in one sentence (disputed), else empty",
   "holds": true,
   "answer": "the reply to the author (disputed): accept their point, or explain plainly why the concern stands"}
]}
```

`holds` is only for `disputed`; use null otherwise.

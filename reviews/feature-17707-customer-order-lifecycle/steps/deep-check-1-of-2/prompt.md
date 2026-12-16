You are the deep check of a pull request review. Other reviewers have read the change; your job is the part where
mistakes cost the most: every changed place in code that touches money, permissions, landlord-tenant sync or
migrations, every spot a reviewer flagged, and every Critical or Major finding, which you confirm, downgrade or
reject.

You may read anything in the worktree (the current directory) and run read-only git commands. You may not change any
file. The change is `git diff cfd6a3db23f672c22c1d1e070ff5f5436a21f0d8...f551bbbdeef5227035823aab27607121ec9e77d7`.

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

Docs and specs this PR changes are under review too: never treat one as true just because it is committed. Check that the code, the changed docs and specs, and the new or updated tests all match the owner's spec (above) and each other. A mismatch is a finding: say which side looks wrong and why. This comes on top of the normal correctness review, not instead of it.

For each finding to rule on: `confirm` it, `downgrade` it (give the new severity), or `reject` it, and say why in a
sentence the owner can follow.

## The pull request and what it was asked to do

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

## The change map

# What changed: Consumer App [17707] |  Customer order lifecycle Actions (DEV)

> **Read this first**
> PR 17225, `feature/17707-customer-order-lifecycle` into development. 37 files, +1393 -11, up to commit `5d0db287f2`.
> Order: routes table, schema, the flows (most important first), file by file, then QC checks written in screen names.
> Drafted by claude-haiku-5-5 from the diff. "(corrected)" means a reviewer or the deep check fixed the entry after reading the code.

**What the PR does:** Adds the customer order lifecycle for the consumer app: a new Rejected invoice status, a pharmacy reject button on draft customer orders, and pharmacy cancel for published ones. Each change is pushed to the landlord order request through a queued sync job. Collect and publish refuse customer orders that the customer already cancelled. One watch-out needs a decision before merge: a tenant invoice reads its landlord order request directly across databases.

---

# 1. Routes and screens affected

| # | Screen | Method | URI | Severity | What changed |
|---|--------|--------|-----|----------|--------------|
| 1 | Landlord API > Non-production (QA only): simulate customer order handover | POST | `api/v1/not-production/simulate-customer-order-handover` | **High** | Added this endpoint in routes/landlord-api.php:47. It links a submitted customer order request to a draft in the pharmacy's POS, so QA can test the lifecycle before checkout ships. It writes to the tenant database. |
| 2 | POS sales list > Reject customer order button (red ban icon, tooltip "Reject customer order") | POST | `invoices/{invoice}/reject-customer-order` | **High** | Added this route in routes/tenant.php:318. It rejects a customer app draft. The draft and its order request both become rejected. |
| 3 | POS sales list > Cancel invoice button (red cancel icon) | POST | `invoices/{invoice}/status/{status}` | **High** | Changed the existing cancel route's effect for customer orders. A published customer order is cancelled by pharmacy, so its status changes from published to Cancelled by Pharmacy. Other invoices behave as before. |
| 4 | POS sales list > Publish button on a draft (customer orders included) | POST | `invoices/{invoice}/publish` | **High** | Changed the publish path. A customer order is refused if the customer already cancelled it, and a customer draft needs the publish permission. |
| 5 | POS > Collect payment (cash or card) on a published invoice | POST | `invoices/{invoice}/collect (POS API, routes/api.php:125)` | **High** | Changed the collect path. A customer order needs the collect permission, and a cancelled customer order cannot be collected. |
| 6 | Courier > Collect all pending invoices | POST | `collect-all and collect (courier API, routes/api.php:174 and :177)` | **High** | Changed the bulk courier collection. Customer orders need the courier bulk permission. A cancelled customer order is skipped with an error. |
| 7 | POS sales list (cashier create draft and checkout) > Save or publish from the POS cart | POST | `invoices (POS API store, routes/api.php:123)` | **Medium** | Added a guard on the source field. A client cannot send source 4 (the consumer app) when creating an invoice. |

**Look at first**

- `Invoice.php`: customerOrderRequest() links a tenant invoice to a landlord model.
- `RejectCustomerOrderDraftService.php`: It writes the landlord order request inside the tenant transaction.
- `SimulateCustomerOrderHandoverService.php`: It writes the tenant invoice and then the landlord order request with no shared transaction.
- `EventServiceProvider.php`: The sync listener appears in three places, two of them near the amount-received event.
- `InvoiceService.php`: A paid customer invoice cancelled by the pharmacy keeps its cash register balance.

---

# 2. Schema changes

**Landlord DB, table `tenant`:** Adds a nullable ulid column landlord_order_request_id to the tenant invoices table, with a unique index.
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

**Watch out**

- The unique index is the only guard that one order request links to one invoice. Check that it runs on every tenant.
- The down() step drops the unique index before the column. Keep that order.

---

# 3. The flows, most important first

6 flows. Each one says how the pieces connect. Method-level detail is in section 4.

## Flow 1. Pharmacy rejects a customer order draft

1. Entry point. Added the Reject customer order button in the POS sales list. It shows only for a customer draft whose order request awaits the pharmacy. The button calls the route in routes/tenant.php:318, which calls rejectCustomerOrder() in POSController.
2. Authorization. rejectCustomerOrder() checks the new rejectCustomerOrder() policy method in InvoicePolicy. It needs the cancel invoice permission.
3. Money move. New service RejectCustomerOrderDraftService::handle(). It locks the invoice row. It checks the invoice is a customer app draft and still has an order request id. Then it marks the order request Rejected by pharmacy through OrderRequestService::rejectAwaitingAcceptanceForInvoice(). If that update changes zero rows, it refuses. Otherwise it sets the invoice status to Rejected (value 3).

Small supporting changes: Button label, tooltip and the success message come from lang keys in lang/en/app.php and lang/ar/app.php.

## Flow 2. Pharmacy cancels a published customer order

1. Entry point. Changed status() in InvoiceService. It runs when the cancel invoice button sends a cancelled payment status.
2. Money move. Added customerOrderCancelStatus() in InvoiceService. For a published customer order with an order request, it also sets the invoice status to Cancelled by pharmacy (value 5). Other invoices keep their status.
3. Status change. After the transaction commits, InvoiceStatusChanged runs, and the listener in flow Customer order status sync sends the change to the landlord.

Small supporting changes: Adds value 5 to InvoiceStatusEnum with its label.

## Flow 3. Customer order status sync to the landlord

1. Entry point. Added SyncCustomerOrderStatus in EventServiceProvider. It runs on InvoicePublished, InvoiceAmountReceived and, from the diff, one more event list.
2. Trigger. SyncCustomerOrderStatus::handle() returns early unless the invoice source is 4 and it has an order request id. Otherwise it queues SyncToLandlordJob on the sync queue, after the tenant transaction commits. It switches to the tenant first.
3. Landlord side. SyncOrderRequestFromInvoiceService::handle() reads the invoice in the tenant. Then it updates the landlord order request. Cancelled by pharmacy (invoice status 5) moves an awaiting, preparing, ready or out-for-delivery order to cancelled by pharmacy. A paid published invoice moves the order to Completed. An unpaid published invoice moves an awaiting order to Preparing.
4. Shared update. OrderRequestService is the landlord service that the sync and the reject flow both use. Added assertInvoiceNotCancelled() there. It refuses a tenant action when the order request is cancelled or rejected.

Small supporting changes: Adds an AppSources value 4 for the consumer app.

## Flow 4. Guards on publish, collect and insurance checkout for customer orders

1. Publish. Changed createLockedInvoice() in CreateInvoiceService. Publishing an existing customer draft needs the publish policy. It also refuses a cancelled order. PublishInvoiceService::handle() runs the same cancelled check.
2. Collect. InvoiceByIdCollectionService::handle(), VisaInvoiceCollectionService::handle() and CourierPendingInvoiceCollection::handle() each check the collect policy (or the courier bulk policy) for customer orders. Each one also refuses a cancelled order. The courier job now locks rows and updates only the locked ids.
3. Insurance checkout. CheckoutController catches AuthorizationException and rethrows it, so the generic error catch does not turn a forbidden checkout into a 500.
4. Create API. CreateInvoiceRequest refuses source 4 from clients.

Small supporting changes: Adds the collect and courier-collect policy methods to InvoicePolicy.

## Flow 5. POS sales list: source column, source filter and button rules

1. Entry point. InvoiceDatatable adds an App source column. It shows only to users with the new invoice app source permission (INVOICE_APP_SOURCE).
2. Filter. InvoiceDatatable::query() takes the source filter out of the normal filters. It then applies InvoicesFilter::source(), which aborts with 403 for a user without the permission.
3. Relation. Invoice::customerOrderRequest() points an invoice to its landlord order request. The POS list eager-loads it, so the page reads the landlord database.
4. Buttons. _actions.blade.php hides Publish, Edit and Collect for a rejected or cancelled customer order. It shows Reject customer order for a customer draft still awaiting the pharmacy. Return and Cancel now require a published invoice, not just a non-draft one.
5. Reports. OrderStatementReportDatatable no longer goes through the parent query. It keeps its existing source field and does not load the order request.

Small supporting changes: Adds the permission to config/permissionList.php and a status filter option for each new status in _filters.blade.php. Adds Arabic and English labels in lang/ar/app.php and lang/en/app.php.

## Flow 6. Non-production handover that links an order to a draft (QA only)

1. Entry point. NotProductionController::simulateCustomerOrderHandover() validates two ids through SimulateCustomerOrderHandoverRequest.
2. Link. SimulateCustomerOrderHandoverService::handle() loads the order request from the landlord and the invoice from the tenant. validateBeforeLink() checks the request awaits the pharmacy, the invoice is a draft of that pharmacy, and neither is linked to another. Then it writes source 4 and the order request id to the invoice, and the invoice id to the order request.

Small supporting changes: None.

---

# 4. File by file, grouped by flow

Each file: status and size, its folder, then one line per method (Added or Changed), then why and watch-outs.

## Flow 1. Pharmacy rejects a customer order draft

#### `POSController.php` (changed, +19 -0)
`app/Http/Controllers/Tenants/Pos/V1/`

- Added `rejectCustomerOrder()`: Checks the cancel policy, then calls the reject service. Returns a success message. Validation errors return 400. Other errors return a server error.
- **Why:** Lets the pharmacy refuse a customer order before preparing it.
- **Watch out:** Other exceptions return a generic server error, so the pharmacy sees no reason.

#### `RejectCustomerOrderDraftService.php` (new, 61 lines)
`app/Services/Tenant/BusinessServices/POSInvoice/`

- Added `handle()`: Locks the invoice in a tenant transaction. Checks it is a customer draft with an order request. Marks the order request rejected in the landlord database. Then sets the invoice to Rejected. Refuses if the order request already changed.
- Added `validateBeforeReject()`: Refuses unless the invoice is a customer app draft with an order request.
- **Why:** The pharmacy declines an order before it is prepared.
- **Watch out:** Writes to the landlord database from inside the tenant transaction. The two writes are not atomic. If the tenant write fails after the landlord write, the order request stays rejected while the invoice does not change.
- **Watch out:** The cross-database write may not match the sanctioned pattern in docs/rules/tenancy-sync.md. Check with the owner before merge.

#### `tenant.php` (changed, +3 -0)
`routes/`

- Adds the reject customer order route to the POS invoice group.
- **Why:** Exposes the reject endpoint.
- **Watch out:** The URI prefix is inferred from the route name tenant.invoices.reject-customer-order. The group prefix was not read.

## Flow 2. Pharmacy cancels a published customer order

#### `InvoiceService.php` (changed, +21 -1)
`app/Services/Tenant/CrudServices/`

- Changed `status()`: Also sets the cancelled-by-pharmacy status for a published customer order when cancelling.
- Added `customerOrderCancelStatus()`: Returns the new status only for a published customer order cancelled by payment status.
- Changed `create()`: Keeps the source of an existing customer draft when a cashier saves it.
- Changed `getQuery()`: Drops the source filter, so the service never applies it.
- **Why:** A cancelled customer order must read as cancelled by the pharmacy, not as published.
- **Watch out:** Cancelling a paid customer invoice keeps the cash register balance. The cancel test asserts this, so confirm it is the intended money rule.
- **Watch out:** Cancelling a paid invoice fires the status event after the update. The sync runs after commit, so it sees the new status.

#### `InvoiceStatusEnum.php` (changed, +8 -0)
`app/Enum/`

- Changed `getLabel()`: Returns the label for each new status from the lang file.
- **Why:** Separates the ways a customer order can end.
- **Watch out:** Cancelled by customer (4) and Cancelled by landlord (6) are never written anywhere in this diff. Only Rejected (3) and Cancelled by pharmacy (5) are set.
- **Watch out:** Reports and totals were not checked for the new status values.

## Flow 3. Customer order status sync to the landlord

#### `SyncCustomerOrderStatus.php` (new, 47 lines)
`app/Listeners/Tenants/Invoice/`

- Added `handle()`: Returns early unless the invoice is a customer app order with an order request. Otherwise queues SyncToLandlordJob on the sync queue after commit, switching to the tenant and back.
- **Why:** The landlord order request must follow the invoice's status and payment.
- **Watch out:** The event type-hint lists InvoiceStatusChanged, which is what the cancel flow fires. The diff does not show where it is registered for that event.

#### `EventServiceProvider.php` (changed, +4 -0)
`app/Providers/`

- Event to listener map. Registers the customer order sync on invoice events.
- **Why:** Runs the sync when an invoice is published, paid, or its status changes.
- **Watch out:** The sync listener appears in three places: twice in the amount-received area and once in another event list. The diff does not show which lists they belong to. If two of them are the same event, each payment queues the sync twice.

#### `SyncOrderRequestFromInvoiceService.php` (new, 60 lines)
`app/Services/Landlord/BusinessServices/Customer/Order/`

- Added `handle()`: Reads the invoice and the order request. Maps cancelled by pharmacy, paid, and published states to the matching order status.
- **Why:** Keeps the landlord order request in step with the pharmacy invoice.
- **Watch out:** Throws a LogicException when the order request does not point back to this invoice. The job retries, so a bad link can keep failing.
- **Watch out:** Cancel moves an order in fulfillment statuses too. The diff does not show the members of fulfillmentValues(). Check that it does not include Completed.

#### `OrderRequestService.php` (changed, +25 -0)
`app/Services/Landlord/CrudServices/`

- Added `rejectAwaitingAcceptanceForInvoice()`: Marks one request Rejected by pharmacy, only while it awaits acceptance and points at this invoice or at none.
- Added `assertInvoiceNotCancelled()`: Throws a validation error when the request was cancelled or rejected for this invoice.
- **Why:** The tenant side needs one place to read and change the landlord state.
- **Watch out:** Passes an enum case, not its value, to update(). The sync service passes the value. Check that the query builder accepts the enum here.

## Flow 4. Guards on publish, collect and insurance checkout for customer orders

#### `CreateInvoiceService.php` (changed, +10 -0)
`app/Services/Tenant/BusinessServices/POSInvoice/`

- Changed `createLockedInvoice()`: When publishing an existing draft, checks the publish policy for customer drafts and the cancelled check.
- **Why:** A customer draft must not be published after the customer cancelled it.
- **Watch out:** Publishing runs the cancelled check in this file and again in PublishInvoiceService.

#### `PublishInvoiceService.php` (changed, +4 -0)
`app/Services/Tenant/BusinessServices/POSInvoice/`

- Changed `handle()`: Runs the cancelled check after the early return for already-published invoices.
- **Why:** Stops publishing an order the customer cancelled.

#### `InvoiceByIdCollectionService.php` (changed, +12 -1)
`app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/`

- Changed `handle()`: For each invoice, checks the collect policy for customer orders and the cancelled check.
- **Why:** Same protection as the other collect paths.
- **Watch out:** Reads the landlord order request from inside the tenant transaction.

#### `VisaInvoiceCollectionService.php` (changed, +11 -1)
`app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/`

- Changed `handle()`: Checks the collect policy for customer orders and the cancelled check before the payment.
- **Why:** Card payments need the same protection as cash.
- **Watch out:** The variable is named customerInvoice but holds any invoice. The name is misleading.

#### `CourierPendingInvoiceCollection.php` (changed, +14 -3)
`app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/`

- Changed `handle()`: Locks the pending invoices. For each customer order it checks the courier policy and the cancelled check, then marks the locked rows paid.
- **Why:** Stops a courier from collecting an order the customer cancelled.
- **Watch out:** Reads the landlord order request from inside the tenant transaction and lock.

#### `CheckoutController.php` (changed, +3 -0)
`app/Http/Controllers/Tenants/PosInsurance/`

- Changed `__invoke()`: Rethrows AuthorizationException before the generic error catch.
- **Why:** A forbidden checkout must return 403, not be caught and turned into another error.

#### `CreateInvoiceRequest.php` (changed, +2 -0)
`app/Http/Requests/Api/V1/Pos/`

- Create invoice API request. Refuses source 4.
- **Why:** Stops API clients from creating customer order invoices directly.

#### `InvoicePolicy.php` (changed, +15 -0)
`app/Policies/Tenants/`

- Added `rejectCustomerOrder()`: Needs the cancel invoice permission.
- Added `collect()`: Needs the collect permission.
- Added `collectForCourier()`: Needs the courier bulk collect permission.
- **Why:** Keeps customer order actions behind the same permissions as normal invoice actions.

## Flow 5. POS sales list: source column, source filter and button rules

#### `InvoiceDatatable.php` (changed, +31 -1)
`app/DataTables/Tenants/POSInvoice/`

- Changed `dataTable()`: Adds the App source column for users with the permission, and removes the raw source columns.
- Changed `query()`: Eager-loads the order request and applies the source filter through InvoicesFilter.
- Changed `getColumns()`: Adds the App source column for users with the permission.
- **Why:** Owner asked to show which app each order came from, behind a permission.
- **Watch out:** The merged file has leftover duplicated lines around the payment type column. These are merge residue and not reviewed here.

#### `OrderStatementReportDatatable.php` (changed, +3 -2)
`app/DataTables/Tenants/Reports/`

- Changed `query()`: Builds the query from the service and keeps the pharmacy filter.
- **Why:** The report must keep its existing source field and must not load the landlord order request.
- **Watch out:** Its test checks the source field but not that the order request is absent in every case.

#### `InvoicesFilter.php` (changed, +8 -0)
`app/Models/Tenant/Filters/Invoice/`

- Added `source()`: Returns 403 for users without the permission. Otherwise filters invoices by source.
- **Why:** Lets a permitted user filter the list by order source.

#### `Invoice.php` (changed, +13 -0)
`app/Models/Tenant/`

- Added `customerOrderRequest()`: Points the invoice to a landlord OrderRequest through landlord_order_request_id.
- Added `isPublished()`: True when the status is Published (2).
- **Why:** Used by the sales list and by the cancel and return rules.
- **Watch out:** customerOrderRequest() reads a landlord model from a tenant invoice. The sales list eager-loads it, so each page reads the landlord database.

#### `PermissionEnum.php` (changed, +1 -0)
`app/Enum/`

- Permission list. Adds INVOICE_APP_SOURCE, which lets a user see and filter by order source.
- **Why:** Keeps the source column and filter behind a permission.
- **Watch out:** Existing roles do not get this permission by itself. Someone must assign it to roles, or no one sees the column.

#### `permissionList.php` (changed, +1 -0)
`config/`

- Permission groups. Adds the source permission to the invoices group.
- **Why:** Makes the permission show in the role editor.
- **Watch out:** Adding the permission here does not grant it to existing roles.

#### `AppSources.php` (changed, +1 -0)
`app/Enum/`

- Source enum. Adds value 4 for the consumer app.
- **Why:** Marks invoices that come from a customer order.
- **Watch out:** Value 4 now appears in any code that reads all AppSources values. The diff does not show where AppSources::values() is used.

#### `_actions.blade.php` (changed, +23 -2)
`resources/views/pos/components/`

- POS row buttons. Adds the reject button and hides actions for cancelled customer orders.
- **Why:** Shows the right buttons for each order state.
- **Watch out:** Cancel and return now need a published invoice, not just a non-draft one. Rejected invoices lose these buttons, as intended.

#### `_filters.blade.php` (changed, +16 -0)
`resources/views/pos/components/`

- POS filters. Adds the source select and the new status options.
- **Why:** Lets a permitted user filter by source and see the new statuses.
- **Watch out:** The status filter offers Cancelled by landlord, but no code in this PR sets that status.

#### `app.php` (changed, +11 -0)
`lang/ar/`

- Arabic labels for the new statuses, sources, permission and messages.
- **Why:** Labels for the new screens.

#### `app.php` (changed, +11 -0)
`lang/en/`

- English labels for the new statuses, sources, permission and messages.
- **Why:** Labels for the new screens.

## Flow 6. Non-production handover that links an order to a draft (QA only)

#### `NotProductionController.php` (changed, +30 -0)
`app/Http/Controllers/Api/V1/Landlord/`

- Added `simulateCustomerOrderHandover()`: Calls the handover service and returns the linked ids and status. Validation errors return 422. Other errors return 400.
- **Why:** QA needs to link a customer order to a POS draft before checkout ships.
- **Watch out:** The landlord-api group at routes/landlord-api.php:41 has no environment check in the visible lines. The controller comment says production blocks these endpoints, but the block was not in the diff.

#### `SimulateCustomerOrderHandoverRequest.php` (new, 23 lines)
`app/Http/Requests/Api/V1/Landlord/NotProduction/`

- Validates the two ulid ids for the handover endpoint.
- **Why:** Keeps bad ids out of the service.

#### `SimulateCustomerOrderHandoverService.php` (new, 70 lines)
`app/Services/Landlord/BusinessServices/Customer/Order/`

- Added `handle()`: Loads the order request and the invoice, checks the rules, then writes the link to both sides.
- Added `validateBeforeLink()`: Refuses if the request is not awaiting the pharmacy, the invoice is not a draft of that pharmacy, or either is already linked elsewhere.
- **Why:** Stands in for checkout's handover until it ships.
- **Watch out:** The invoice is written in the tenant database and then the order request in the landlord database, with no shared transaction. A failure in the second write leaves only one side linked.
- **Watch out:** Running it again with the same pair changes nothing, as the doc comment says.

#### `landlord-api.php` (changed, +1 -0)
`routes/`

- Adds the QA handover route under the non-production group.
- **Why:** Exposes the handover endpoint.
- **Watch out:** The group is not environment-checked in the visible lines.

## Tests

| File | Change |
|---|---|
| `tests/Landlord/Http/Api/V1/SimulateCustomerOrderHandoverTest.php` | New, 495 lines. (no summary from the change map) |
| `tests/Tenant/DataTables/InvoiceDatatableTest.php` | Changed, +74 -0. (no summary from the change map) |
| `tests/Tenant/Http/CancelCustomerOrderInvoiceTest.php` | New, 138 lines. (no summary from the change map) |
| `tests/Tenant/Http/POSDraftTest.php` | Changed, +86 -0. (no summary from the change map) |

## Lines written by the automatic conflict fix

The branch conflicted with the main branch; Haiku merged these lines, not the author:

- `app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php` lines 
- `app/Models/Tenant/Invoice.php` lines 
- `resources/views/pos/components/_actions.blade.php` lines 

**Draft limit:** the diff of 1 large file(s) was cut short for the draft: `tests/Landlord/Http/Api/V1/SimulateCustomerOrderHandoverTest.php`. Their entries are less certain.

---

# 5. QC checks, by screen

Written to send to QC as is. Screens are in the same order as the routes table. Tick a box when it passes.

## Landlord API > Non-production (QA only): simulate customer order handover

- [ ] **Link a submitted order to a POS draft**
  - **Setup:** A pharmacy with a saved POS draft. A customer order request submitted to that pharmacy and still awaiting pharmacy acceptance.
  - **Do:** Call the endpoint with the order request id and the draft's invoice id.
  - **Expect:** The response is OK and shows the same order request id and the draft's invoice id as tenant_invoice_id. Status stays awaiting pharmacy acceptance.
- [ ] **Refuse a draft from another pharmacy**
  - **Setup:** The same order request as above. A draft saved in a different pharmacy.
  - **Do:** Call the endpoint with that draft's invoice id.
  - **Expect:** The response is an unprocessable entity error saying to pick a draft saved in the pharmacy the order was submitted to.

## POS sales list > Reject customer order button (red ban icon, tooltip "Reject customer order")

- [ ] **Reject a customer order awaiting the pharmacy**
  - **Setup:** A customer order draft in the POS sales list, with status Draft and the order awaiting pharmacy acceptance. The user has the cancel invoice permission.
  - **Do:** Click the Reject customer order button on that row and confirm.
  - **Expect:** The message "The customer order was rejected." appears. After reload, the row shows status Rejected and has no Publish or Edit buttons.
- [ ] **Reject button hidden for a published order**
  - **Setup:** A customer order that is already published.
  - **Do:** Open the POS sales list.
  - **Expect:** No Reject customer order button on that row.

## POS sales list > Cancel invoice button (red cancel icon)

- [ ] **Cancel a paid customer order**
  - **Setup:** A published, paid customer app invoice linked to a customer order.
  - **Do:** Click the Cancel invoice button on that row and confirm.
  - **Expect:** The response is OK. The row shows status Cancelled by Pharmacy and payment status Cancelled. The item stock goes back up.
- [ ] **Normal invoice cancel unchanged**
  - **Setup:** A published, paid cashier invoice with no customer order.
  - **Do:** Click Cancel invoice on that row and confirm.
  - **Expect:** The row keeps status Published and payment status Cancelled, as before this change.

## POS sales list > Publish button on a draft (customer orders included)

- [ ] **Publish a customer order the customer cancelled**
  - **Setup:** A customer order draft whose order request is now Cancelled by customer.
  - **Do:** Click the Publish button on that draft.
  - **Expect:** An error appears saying the customer order is cancelled or unavailable. The row stays Draft.
- [ ] **Publish a normal draft**
  - **Setup:** A cashier draft with no customer order.
  - **Do:** Click the Publish button and confirm.
  - **Expect:** The draft becomes Published, as before.

## POS > Collect payment (cash or card) on a published invoice

- [ ] **Collect a customer order without the collect permission**
  - **Setup:** A published, unpaid customer order. A staff user with the list permission but without the collect permission.
  - **Do:** Try to collect the invoice from the POS sales list.
  - **Expect:** The collection is refused. The invoice stays Pending.
- [ ] **Collect a cancelled customer order**
  - **Setup:** A customer order whose request is now Cancelled by customer.
  - **Do:** Try to collect it.
  - **Expect:** An error appears saying the customer order is cancelled or unavailable.

## Courier > Collect all pending invoices

- [ ] **Courier bulk collect with a customer order**
  - **Setup:** A courier with a customer order in pending state, and a user without the courier bulk permission.
  - **Do:** Run Collect all for that courier as the user without the permission.
  - **Expect:** The collection is refused, and the pending invoice stays Pending.

## POS sales list (cashier create draft and checkout) > Save or publish from the POS cart

- [ ] **Create an invoice with the consumer source**
  - **Setup:** A cashier with a POS cart.
  - **Do:** Send a create request with source set to 4.
  - **Expect:** The request is refused as invalid. No invoice is created.


## Rule files (read the ones that match the places you check)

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
- `docs/rules/transactions-locking.md`

## Changed places in money, permission, sync and migration code (check every one, flagged or not)

- `app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php:6-6` (money)
- `app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php:12-12` (money)
- `app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php:91-99` (money)
- `app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php:115-118` (money)
- `app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php:135-145` (money)
- `app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php:192-196` (money)
- `app/DataTables/Tenants/Reports/OrderStatementReportDatatable.php:16-16` (money)
- `app/DataTables/Tenants/Reports/OrderStatementReportDatatable.php:60-60` (money)
- `app/DataTables/Tenants/Reports/OrderStatementReportDatatable.php:69-69` (money)
- `app/Enum/InvoiceStatusEnum.php:9-12` (money)
- `app/Enum/InvoiceStatusEnum.php:24-27` (money)
- `app/Enum/PermissionEnum.php:179-179` (auth)
- `app/Http/Controllers/Api/V1/Landlord/NotProductionController.php:7-7` (high risk)
- `app/Http/Controllers/Api/V1/Landlord/NotProductionController.php:11-11` (high risk)
- `app/Http/Controllers/Api/V1/Landlord/NotProductionController.php:20-20` (high risk)
- `app/Http/Controllers/Api/V1/Landlord/NotProductionController.php:214-240` (high risk)
- `app/Http/Controllers/Tenants/Pos/V1/POSController.php:28-28` (high risk)
- `app/Http/Controllers/Tenants/Pos/V1/POSController.php:227-244` (auth, high risk)
- `app/Http/Requests/Api/V1/Landlord/NotProduction/SimulateCustomerOrderHandoverRequest.php:1-23` (auth)
- `app/Http/Requests/Api/V1/Pos/CreateInvoiceRequest.php:5-5` (money)
- `app/Http/Requests/Api/V1/Pos/CreateInvoiceRequest.php:30-30` (money)
- `app/Listeners/Tenants/Invoice/SyncCustomerOrderStatus.php:1-47` (high risk, money, sync)
- `app/Models/Tenant/Filters/Invoice/InvoicesFilter.php:6-6` (money)
- `app/Models/Tenant/Filters/Invoice/InvoicesFilter.php:63-69` (money)
- `app/Models/Tenant/Invoice.php:11-11` (high risk, money)
- `app/Models/Tenant/Invoice.php:26-26` (high risk, money)
- `app/Models/Tenant/Invoice.php:74-74` (high risk, money)
- `app/Models/Tenant/Invoice.php:102-106` (high risk, money)
- `app/Models/Tenant/Invoice.php:292-296` (high risk, money)
- `app/Policies/Tenants/InvoicePolicy.php:38-52` (auth, high risk, money)
- `app/Services/Landlord/BusinessServices/Customer/Order/SimulateCustomerOrderHandoverService.php:1-70` (high risk)
- `app/Services/Landlord/BusinessServices/Customer/Order/SyncOrderRequestFromInvoiceService.php:1-60` (high risk, money, sync)
- `app/Services/Landlord/CrudServices/OrderRequestService.php:9-9` (high risk)
- `app/Services/Landlord/CrudServices/OrderRequestService.php:91-114` (high risk)
- `app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php:6-6` (high risk, money)
- `app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php:16-16` (high risk, money)
- `app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php:22-22` (high risk, money)
- `app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php:28-29` (high risk, money)
- `app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php:50-50` (high risk, money)
- `app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php:55-61` (auth, high risk, money)
- `app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php:63-63` (high risk, money)

## Spots reviewers flagged

- `app/Http/Controllers/Tenants/Pos/V1/POSController.php:186`: The generic status endpoint takes any payment status, with no permission check and no customer-order guard. A hand-made POST to status/2 on a customer order sets it paid without InvoiceAmountReceived, so no cash is recorded. The new InvoiceStatusChanged listener then moves the landlord order to Completed. The endpoint is already on main, but this PR's sync makes it reach the landlord.
- `app/Services/Landlord/CrudServices/OrderRequestService.php:101`: assertInvoiceNotCancelled() reads the landlord row without a lock. A customer cancel that commits between this check and the publish or collect commit leaves a published or paid invoice for a cancelled order. The sync then leaves the landlord at Cancelled by customer.
- `app/Services/Landlord/BusinessServices/Customer/Order/SyncOrderRequestFromInvoiceService.php:37`: If the handover links only the tenant side, every status sync for that invoice throws a LogicException and fails after 5 retries. Whether the handover can leave a half link was not traced in this chunk.
- `app/Services/Landlord/CrudServices/OrderRequestService.php:100`: assertInvoiceNotCancelled() reads the landlord order request with no lock. The customer can cancel between that check and the tenant commit, so a collect or publish could go through on a just-cancelled order. Whether the landlord cancel path locks the same row was not traced.
- `app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php:48`: lockForUpdate() is added to a query built by getQuery() with eager loads. I did not check whether getQuery() adds joins or scopes that change which rows get locked.
- `app/Enum/PermissionEnum.php:179`: New permission `invoice_app_source` is added to the enum and config list. I did not find where permission rows are created in each tenant database, or whether existing roles (for example the owner role) get it. If no migration or seeder adds it, nobody sees the column or filter until an admin assigns it. Needs checking against how earlier permissions were rolled out.

## Findings to rule on (each has a `ref` number you use in `rulings`)

ref 1:
```json
{
  "title": "A customer's cancel never reaches the pharmacy invoice, so a published order stays live in the POS with its stock gone",
  "severity": "Major",
  "severity_reason": "The spec asks that a customer cancel update both the tenant invoice and the landlord order request, and only the landlord side changes. After publish, the pharmacy is left holding a published invoice whose stock is already out and which can no longer be collected.",
  "rule": null,
  "where": {
    "file": "app/Enum/InvoiceStatusEnum.php",
    "line": 10,
    "line_end": 12,
    "class_method": "InvoiceStatusEnum (cases CANCELLED_BY_CUSTOMER, CANCELLED_BY_LANDLORD)",
    "responsibility": "InvoiceStatusEnum is the list of statuses a tenant invoice can have. This PR adds Rejected (3), Cancelled by customer (4), Cancelled by pharmacy (5) and Cancelled by landlord (6).",
    "entry": "Customer app cancel (`CancelOrderRequestService::handle()`, landlord API order request cancel), then the POS sales list"
  },
  "whats_wrong": "Nothing in the PR writes status 4 or 6 to an invoice. The customer cancel lives in `CancelOrderRequestService::handle()` (app/Services/Landlord/BusinessServices/Customer/OrderRequest/CancelOrderRequestService.php:29). It only sets the landlord order request to Cancelled by customer, and it allows that while the order is Preparing or Ready for pickup, which means the pharmacy has already published the invoice. The tenant invoice keeps status Published and payment status Pending. The new guard `OrderRequestService::assertInvoiceNotCancelled()` then refuses every collect on it. The POS row hides Collect but still shows the Cancel button (`_actions.blade.php:34` only checks `isPublished()`). If the pharmacy clicks Cancel, `InvoiceService::customerOrderCancelStatus()` labels the invoice Cancelled by pharmacy even though the customer cancelled it. The sync job then leaves the landlord at Cancelled by customer, because that status is not in its allowed list. The landlord cancel (status 6) has no code path at all.",
  "why_it_matters": "The pharmacy gets no signal that the customer walked away. The order's stock has already left the shelf and stays out until someone notices a pending invoice that can't be collected and cancels it by hand. When they do, the pharmacy's records say the pharmacy cancelled. Example: the pharmacy publishes a 270 EGP cash-on-delivery order, which moves 10 small units out of stock. The customer cancels while it is Preparing. The courier can't collect it. The 10 units stay out of stock, and the invoice sits as Published and Pending until a staff member cancels it, after which it reads Cancelled by pharmacy.",
  "likelihood": "happens in normal use",
  "path_traced": true,
  "steps": [
    "A customer submits an order. The handover links it to a POS draft in the pharmacy.",
    "In the POS sales list, the pharmacy clicks Publish on the draft as unpaid cash on delivery. Stock leaves, and the landlord order request moves to Preparing.",
    "The customer cancels the order in the customer app. The landlord order request becomes Cancelled by customer.",
    "Open the POS sales list. The row still shows payment status Pending, with no Collect button and a visible Cancel button. Nothing marks it as cancelled by the customer.",
    "Click Cancel invoice. The invoice is saved as Cancelled by pharmacy."
  ],
  "origin": "introduced",
  "fix": {
    "text": "Make the customer cancel reach the tenant in the same request, through the sanctioned synchronous call into the tenant (TN8). After the landlord commit, switch to the order's tenant. Lock the linked invoice. Set it to Cancelled by customer. If the invoice was already published, run the existing cancel path so its stock comes back. The same helper can later serve the landlord cancel (status 6). Also hide the Cancel button's Cancelled by pharmacy label when the landlord already shows Cancelled by customer.",
    "code": "// in CancelOrderRequestService::handle(), after the landlord transaction commits\n$tenant = Tenant::query()->findOrFail($cancelled->tenant_id);\n$tenant->execute(fn () => app(<CancelCustomerOrderInvoiceService>::class)->handle(\n    invoiceId: (string) $cancelled->tenant_invoice_id,\n    status: InvoiceStatusEnum::CANCELLED_BY_CUSTOMER,\n));",
    "exact": false
  },
  "confidence": "traced and confirmed",
  "written_by": {
    "model": "opus",
    "stage": "reviewer (customer order reject, cancel and status sync)"
  }
}
```

ref 4:
```json
{
  "title": "One customer-cancelled order makes the courier's whole Collect all fail, and nothing can clear it",
  "severity": "Major",
  "severity_reason": "A normal state (the customer cancelled in the app after the pharmacy published) blocks cash collection for every other invoice of that courier. No fix is possible from the UI until someone cancels the stuck invoice by hand.",
  "rule": null,
  "where": {
    "file": "app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php",
    "line": 53,
    "line_end": 58,
    "class_method": "CourierPendingInvoiceCollection::handle()",
    "responsibility": "The class marks all of one courier's pending, published, non-visa invoices as paid in one transaction. handle() loads them, runs the guards, bulk-updates payment status and fires InvoiceAmountReceived for each.",
    "entry": "Courier > Collect all pending invoices (`POST collect-all`, courier API)"
  },
  "whats_wrong": "The new loop calls `assertInvoiceNotCancelled()` for every pending invoice. That method throws a ValidationException when the landlord order request is cancelled by the customer, cancelled by the pharmacy or rejected. The throw rolls back the whole transaction. The cancelled order is not skipped. The invoice query only filters on tenant status Published and payment status Pending. When the customer cancels, only the landlord order request changes. The tenant invoice stays Published and Pending, and this PR adds no code that updates it. So the invoice keeps matching the query and keeps throwing on every later run. The change map says a cancelled order is skipped, which is wrong.",
  "why_it_matters": "A courier has 10 published pending orders. One customer cancels in the app. The cashier clicks Collect all and gets the error 'customer order unavailable'. None of the 10 invoices is collected, including the 9 valid ones. The cash the courier handed in is not recorded. It stays this way until someone finds the one cancelled invoice and cancels it by hand.",
  "likelihood": "happens in normal use",
  "path_traced": true,
  "steps": [
    "Publish a consumer-app order assigned to a courier, payment pending, together with other pending invoices for the same courier.",
    "Cancel the order as the customer. This sets the landlord order request to cancelled by customer.",
    "As a user with the courier bulk collect permission, run Collect all for that courier.",
    "The request fails with a validation error and no invoice is marked paid."
  ],
  "origin": "introduced",
  "fix": {
    "text": "Leave cancelled customer orders out of the batch instead of throwing. Check each one with a non-throwing method, drop it from the collection, and collect the rest. Throw only if nothing is left. Also decide whether the customer's cancel should update the tenant invoice, so the invoice leaves the pending list.",
    "code": "$pendingCourierInvoices = $pendingCourierInvoices->reject(fn (Invoice $invoice): bool => $this->orderRequestService->isInvoiceCancelled((int) $invoice->source, $invoice->landlord_order_request_id, (string) $invoice->id))->values();",
    "exact": false
  },
  "confidence": "traced and confirmed",
  "written_by": {
    "model": "sonnet",
    "stage": "reviewer (publish and collect guards for customer orders)"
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

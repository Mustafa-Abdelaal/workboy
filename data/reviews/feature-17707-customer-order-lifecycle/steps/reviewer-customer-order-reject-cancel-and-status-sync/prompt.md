You are reviewing part of a pull request: customer order reject, cancel and status sync. Your job is to find what would really go wrong for the
people who use this code, prove it from the code, and write it up so the owner can judge it without opening the code.

You may read anything in the worktree (the current directory) and run read-only git commands. You may not change any
file. The change you review is `git diff cfd6a3db23f672c22c1d1e070ff5f5436a21f0d8...f551bbbdeef5227035823aab27607121ec9e77d7`; read one file's change with
`git diff cfd6a3db23f672c22c1d1e070ff5f5436a21f0d8...f551bbbdeef5227035823aab27607121ec9e77d7 -- <path>`, and the base version of a line with `git blame` or `git show cfd6a3db23f672c22c1d1e070ff5f5436a21f0d8:<path>`.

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
- Docs and specs this PR changes are under review too: never treat one as true just because it is committed. Check that the code, the changed docs and specs, and the new or updated tests all match the owner's spec (above) and each other. A mismatch is a finding: say which side looks wrong and why. This comes on top of the normal correctness review, not instead of it.
- Do not run a mechanical style sweep: a separate step did that. Rule on its candidates below instead.
- Where something touches money, permissions, landlord-tenant sync, migrations, concurrency or shared code with many
  callers and you could not trace it to the end, put it in `flags`: a stronger model checks every flag.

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

## The change map (drafted by a smaller model; correct it where it is wrong or shallow)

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


## Your files

- `app/Services/Tenant/BusinessServices/POSInvoice/RejectCustomerOrderDraftService.php` (new, +61 -0, kinds: service)
- `app/Services/Tenant/CrudServices/InvoiceService.php` (changed, +21 -1, kinds: money, service)
- `app/Enum/InvoiceStatusEnum.php` (changed, +8 -0, kinds: money)
- `app/Listeners/Tenants/Invoice/SyncCustomerOrderStatus.php` (new, +47 -0, kinds: job)
- `app/Providers/EventServiceProvider.php` (changed, +4 -0, kinds: other)
- `app/Services/Landlord/BusinessServices/Customer/Order/SyncOrderRequestFromInvoiceService.php` (new, +60 -0, kinds: money, service)
- `app/Services/Landlord/CrudServices/OrderRequestService.php` (changed, +25 -0, kinds: service)
- `app/Http/Controllers/Tenants/Pos/V1/POSController.php` (changed, +19 -0, kinds: api)
- `app/Policies/Tenants/InvoicePolicy.php` (changed, +15 -0, kinds: money, auth)
- `app/Models/Tenant/Invoice.php` (changed, +13 -0, kinds: money, model)
- `app/Enum/AppSources.php` (changed, +1 -0, kinds: other)
- `database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php` (new, +38 -0, kinds: migration)
- `routes/tenant.php` (changed, +3 -0, kinds: api)
- `tests/Tenant/Http/CancelCustomerOrderInvoiceTest.php` (new, +138 -0, kinds: test)
- `tests/Tenant/Http/POSDraftTest.php` (changed, +86 -0, kinds: test)

## Rule files for your files (read them before judging; cite their rule codes)

- `docs/rules/api.md`
- `docs/rules/exemplars.md`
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

None.

A finding the owner marked disputed or won't fix is settled: raise it again only if the code there has changed.

## Mechanical candidates on your files (a cheap model found them; the script checked the line exists)

- S4: `app/Http/Controllers/Tenants/Pos/V1/POSController.php:237` rule E4: exception message sent to the client (line: `return badRequest($exception->getMessage(), ['type' => null]);`)
- S10: `app/Services/Landlord/CrudServices/OrderRequestService.php:107` rule G32: closure has no explicit return type (line: `->where(fn (Builder $query) => $query->whereNull('tenant_invoice_id')->orWhere('tenant_invoice_id', $invoiceId))`)
- S12: `database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php:16` rule TN3: tenant migration uses Schema::connection instead of plain Schema:: (line: `$schema = Schema::connection('tenant');`)
- S13: `database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php:33` rule TN3: tenant migration uses Schema::connection instead of plain Schema:: (line: `Schema::connection('tenant')->table('invoices', function (Blueprint $table): void {`)
- S14: `tests/Tenant/Http/CancelCustomerOrderInvoiceTest.php:72` rule TS13: fabricated order request id instead of a real row (line: `$invoice->update(['source' => AppSources::RX_CONSUMER_APP->value, 'landlord_order_request_id' => (string) Str::ulid()]);`)
- S15: `tests/Tenant/Http/CancelCustomerOrderInvoiceTest.php:93` rule G17: coined synonym 'box' for a barcode (line: `* One returned large unit is 10 small units: the item's stock goes from 0 to 10 and the emptied box fills back.`)
- S16: `tests/Tenant/Http/CancelCustomerOrderInvoiceTest.php:122` rule G17: coined synonym 'box' for a barcode (line: `// Pin the stock baselines: no item stock left and an emptied box`)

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

### app/Services/Tenant/BusinessServices/POSInvoice/RejectCustomerOrderDraftService.php (+61 -0)
```diff
diff --git a/app/Services/Tenant/BusinessServices/POSInvoice/RejectCustomerOrderDraftService.php b/app/Services/Tenant/BusinessServices/POSInvoice/RejectCustomerOrderDraftService.php
new file mode 100644
index 000000000..ac4112972
--- /dev/null
+++ b/app/Services/Tenant/BusinessServices/POSInvoice/RejectCustomerOrderDraftService.php
@@ -0,0 +1,61 @@
+<?php
+
+declare(strict_types=1);
+
+namespace App\Services\Tenant\BusinessServices\POSInvoice;
+
+use App\Enum\AppSources;
+use App\Enum\InvoiceStatusEnum;
+use App\Models\Tenant\Invoice;
+use App\Services\Landlord\CrudServices\OrderRequestService;
+use App\Services\Tenant\CrudServices\InvoiceService;
+use Illuminate\Support\Facades\DB;
+use Illuminate\Validation\ValidationException;
+use LogicException;
+
+/**
+ * The pharmacy declines a customer-app order it has not accepted yet: the order request and its draft both become rejected.
+ * Nothing else changes, because a draft never moved stock, cash or an insurance claim.
+ */
+class RejectCustomerOrderDraftService
+{
+    public function __construct(
+        private readonly InvoiceService $invoiceService,
+        private readonly OrderRequestService $orderRequestService,
+    ) {}
+
+    /**
+     * @throws ValidationException when the invoice is not an open customer-app draft, or its order no longer awaits the pharmacy
+     */
+    public function handle(Invoice $invoice): Invoice
+    {
+        $tenantId = currentTenant()?->getKey() ?? throw new LogicException('Rejecting a customer order needs a tenant.');
+
+        return DB::connection('tenant')->transaction(function () use ($invoice, $tenantId): Invoice {
+            /** @var Invoice $locked */
+            $locked = $this->invoiceService->getQuery()->lockForUpdate()->findOrFail($invoice->getKey());
+            $this->validateBeforeReject($locked);
+
+            // The order request decides: it changes only while it still awaits the pharmacy, so a customer cancel that landed first leaves the draft untouched.
+            if ($this->orderRequestService->rejectAwaitingAcceptanceForInvoice((string) $locked->landlord_order_request_id, (string) $tenantId, (string) $locked->id) === 0) {
+                $this->refuseRejection();
+            }
+
+            $locked->update(['status' => InvoiceStatusEnum::REJECTED->value]);
+
+            return $locked;
+        });
+    }
+
+    private function validateBeforeReject(Invoice $invoice): void
+    {
+        if ((int) $invoice->source !== AppSources::RX_CONSUMER_APP->value || $invoice->landlord_order_request_id === null || ! $invoice->isDraft()) {
+            $this->refuseRejection();
+        }
+    }
+
+    private function refuseRejection(): never
+    {
+        throw ValidationException::withMessages(['invoice' => __('app.invoices.customer_order_not_rejectable')]);
+    }
+}
```

### app/Services/Tenant/CrudServices/InvoiceService.php (+21 -1)
```diff
diff --git a/app/Services/Tenant/CrudServices/InvoiceService.php b/app/Services/Tenant/CrudServices/InvoiceService.php
index fff5a5d42..9fa781089 100755
--- a/app/Services/Tenant/CrudServices/InvoiceService.php
+++ b/app/Services/Tenant/CrudServices/InvoiceService.php
@@ -4,6 +4,7 @@
 
 use App\DataTransferObjects\Tenants\InvoiceReturn\PrepareInvoiceReturnDTO;
 use App\DataTransferObjects\Tenants\POSInvoice\CreatePOSInvoiceDTO;
+use App\Enum\AppSources;
 use App\Enum\InvoiceStatusEnum;
 use App\Enum\ItemActivityType;
 use App\Enum\PaymentStatusEnum;
@@ -198,6 +199,7 @@ public function insuranceInvoiceItemsDatatable(array $filters = []): Builder
      */
     public function getQuery(?array $filters = []): ?Builder
     {
+        unset($filters['source']);
         $filters = array_filter($filters, function ($value) {
             return $value !== [] && $value !== null && $value !== ''; // Keep 0 and false, remove only empty arrays, nulls and empty strings
         });
@@ -231,6 +233,9 @@ public function create(CreatePOSInvoiceDTO $createPOSInvoiceDTO, ?Invoice $exist
         // Check if record exists
         if (! is_null($existingInvoice)) {
             unset($data['invoice_number']); // ❌ skip updating invoice_number
+            if ((int) $existingInvoice->source === AppSources::RX_CONSUMER_APP->value) {
+                unset($data['source']);
+            }
 
             // Empty values are filtered out above, so a field the cashier cleared after saving the draft (order source, courier, card details, notes) or a collected date a draft shouldn't have has to be written back explicitly.
             $data = [...$data, ...Arr::only($createPOSInvoiceDTO->toArray(), ['courier_id', 'order_source_id', 'external_order_number', 'payment_provider_id', 'payment_transaction_number', 'payment_card_last_four_digits', 'notes', 'collected_at'])];
@@ -439,13 +444,28 @@ public function status(string|Invoice $invoice, $status): Model|Invoice
         }
         $originalInvoice = $invoice;
         DB::connection('tenant')->transaction(function () use ($invoice, $status, $originalInvoice) {
-            $invoice->update(['payment_status' => $status]);
+            $invoice->update(['payment_status' => $status, ...$this->customerOrderCancelStatus($invoice, (int) $status)]);
             event(new InvoiceStatusChanged($originalInvoice, $status));
         });
 
         return $invoice;
     }
 
+    /**
+     * A published customer-app invoice the pharmacy cancels also leaves the published status, so the customer's order reads cancelled by the pharmacy.
+     * Every other invoice keeps its status and is cancelled through its payment status only.
+     *
+     * @return array<string, int>
+     */
+    private function customerOrderCancelStatus(Invoice $invoice, int $paymentStatus): array
+    {
+        $isCustomerOrder = (int) $invoice->source === AppSources::RX_CONSUMER_APP->value && $invoice->landlord_order_request_id !== null;
+
+        return $paymentStatus === PaymentStatusEnum::CANCELLED->value && $isCustomerOrder && $invoice->isPublished()
+            ? ['status' => InvoiceStatusEnum::CANCELLED_BY_PHARMACY->value]
+            : [];
+    }
+
     public function getETAEReceiptIntegrationQuery(): Builder
     {
         $last24Hours = Carbon::now()->subHours(24);
```

### app/Enum/InvoiceStatusEnum.php (+8 -0)
```diff
diff --git a/app/Enum/InvoiceStatusEnum.php b/app/Enum/InvoiceStatusEnum.php
index a619896ee..6bd01f732 100644
--- a/app/Enum/InvoiceStatusEnum.php
+++ b/app/Enum/InvoiceStatusEnum.php
@@ -6,6 +6,10 @@ enum InvoiceStatusEnum: int
 {
     case DRAFT = 1;
     case PUBLISHED = 2;
+    case REJECTED = 3;
+    case CANCELLED_BY_CUSTOMER = 4;
+    case CANCELLED_BY_PHARMACY = 5;
+    case CANCELLED_BY_LANDLORD = 6;
 
     public static function values(): array
     {
@@ -17,6 +21,10 @@ public function getLabel(): string
         return match ($this) {
             self::DRAFT => __('app.invoices.status.draft'),
             self::PUBLISHED => __('app.invoices.status.published'),
+            self::REJECTED => __('app.invoices.status.rejected'),
+            self::CANCELLED_BY_CUSTOMER => __('app.invoices.status.cancelled_by_customer'),
+            self::CANCELLED_BY_PHARMACY => __('app.invoices.status.cancelled_by_pharmacy'),
+            self::CANCELLED_BY_LANDLORD => __('app.invoices.status.cancelled_by_landlord'),
         };
     }
 }
```

### app/Listeners/Tenants/Invoice/SyncCustomerOrderStatus.php (+47 -0)
```diff
diff --git a/app/Listeners/Tenants/Invoice/SyncCustomerOrderStatus.php b/app/Listeners/Tenants/Invoice/SyncCustomerOrderStatus.php
new file mode 100644
index 000000000..a9a046177
--- /dev/null
+++ b/app/Listeners/Tenants/Invoice/SyncCustomerOrderStatus.php
@@ -0,0 +1,47 @@
+<?php
+
+declare(strict_types=1);
+
+namespace App\Listeners\Tenants\Invoice;
+
+use App\DataTransferObjects\SyncMirrorDTO;
+use App\Enum\AppSources;
+use App\Events\Tenants\Invoice\InvoiceAmountReceived;
+use App\Events\Tenants\Invoice\InvoicePublished;
+use App\Events\Tenants\Invoice\InvoiceStatusChanged;
+use App\Jobs\SyncToLandlordJob;
+use App\Models\Landlord\Tenant;
+use App\Models\Tenant\Invoice;
+use App\Services\Landlord\BusinessServices\Customer\Order\SyncOrderRequestFromInvoiceService;
+use Illuminate\Support\Facades\Bus;
+use LogicException;
+
+class SyncCustomerOrderStatus
+{
+    public function handle(InvoicePublished|InvoiceAmountReceived|InvoiceStatusChanged $event): void
+    {
+        /** @var Invoice $invoice */
+        $invoice = $event instanceof InvoiceStatusChanged ? $event->model : $event->invoice;
+        if ((int) $invoice->source !== AppSources::RX_CONSUMER_APP->value || ! $invoice->landlord_order_request_id) {
+            return;
+        }
+
+        $tenant = currentTenant() ?? throw new LogicException('Customer order synchronization requires a tenant.');
+        $dto = new SyncMirrorDTO(tenant_id: (string) $tenant->getKey(), source_id: (string) $invoice->getKey(), changed_fields: ['status', 'payment_status']);
+        $job = (new SyncToLandlordJob($dto, SyncOrderRequestFromInvoiceService::class))->onQueue('sync');
+        $invoice->getConnection()->afterCommit(static function () use ($tenant, $job): void {
+            $previousTenant = Tenant::current();
+            $switchTenant = $previousTenant?->getKey() !== $tenant->getKey();
+            try {
+                if ($switchTenant) {
+                    $tenant->makeCurrent();
+                }
+                Bus::dispatch($job);
+            } finally {
+                if ($switchTenant) {
+                    $previousTenant ? $previousTenant->makeCurrent() : Tenant::forgetCurrent();
+                }
+            }
+        });
+    }
+}
```

### app/Providers/EventServiceProvider.php (+4 -0)
```diff
diff --git a/app/Providers/EventServiceProvider.php b/app/Providers/EventServiceProvider.php
index 3ca2b7168..7dc7584a6 100644
--- a/app/Providers/EventServiceProvider.php
+++ b/app/Providers/EventServiceProvider.php
@@ -77,6 +77,7 @@
 use App\Listeners\Tenants\Invoice\PerformInvoiceReturnIfCancelled;
 use App\Listeners\Tenants\Invoice\RemoveScannedBarcodeFromInventoryAudit;
 use App\Listeners\Tenants\Invoice\SyncActualQtyWithPurchaseInvoice;
+use App\Listeners\Tenants\Invoice\SyncCustomerOrderStatus;
 use App\Listeners\Tenants\Invoice\UpdateCashierBalanceListener;
 use App\Listeners\Tenants\Invoice\UpdateInvoiceETAStatus;
 use App\Listeners\Tenants\Invoice\UpdatePaymentProviderBalance;
@@ -209,6 +210,7 @@ class EventServiceProvider extends ServiceProvider
             UpdateBatchesTable::class,
         ],
         InvoicePublished::class => [
+            SyncCustomerOrderStatus::class,
             HandleBatchQuantity::class,
             HandleBarcodeQuantity::class,
             HandlePharmacyItemStockQuantity::class,
@@ -236,6 +238,7 @@ class EventServiceProvider extends ServiceProvider
         ],
 
         InvoiceAmountReceived::class => [
+            SyncCustomerOrderStatus::class,
             UpdateCashierBalanceListener::class,
             UpdateCashRegisterBalance::class,
             UpdatePaymentProviderBalance::class,
@@ -246,6 +249,7 @@ class EventServiceProvider extends ServiceProvider
             PerformInvoiceReturnIfCancelled::class,
             UpdateInvoiceETAStatus::class,
             UpdateTrip::class,
+            SyncCustomerOrderStatus::class,
         ],
 
         BarcodeStatusChanged::class => [
```

### app/Services/Landlord/BusinessServices/Customer/Order/SyncOrderRequestFromInvoiceService.php (+60 -0)
```diff
diff --git a/app/Services/Landlord/BusinessServices/Customer/Order/SyncOrderRequestFromInvoiceService.php b/app/Services/Landlord/BusinessServices/Customer/Order/SyncOrderRequestFromInvoiceService.php
new file mode 100644
index 000000000..8c0ae7fa9
--- /dev/null
+++ b/app/Services/Landlord/BusinessServices/Customer/Order/SyncOrderRequestFromInvoiceService.php
@@ -0,0 +1,60 @@
+<?php
+
+declare(strict_types=1);
+
+namespace App\Services\Landlord\BusinessServices\Customer\Order;
+
+use App\DataTransferObjects\SyncMirrorDTO;
+use App\Enum\AppSources;
+use App\Enum\InvoiceStatusEnum;
+use App\Enum\OrderRequestStatus;
+use App\Enum\PaymentStatusEnum;
+use App\Interfaces\SyncMirrorService;
+use App\Models\Landlord\OrderRequest;
+use App\Models\Tenant\Invoice;
+use App\Services\Landlord\CrudServices\OrderRequestService;
+use App\Services\Tenant\CrudServices\InvoiceService;
+use LogicException;
+
+class SyncOrderRequestFromInvoiceService implements SyncMirrorService
+{
+    public function __construct(
+        private readonly InvoiceService $invoices,
+        private readonly OrderRequestService $requests,
+    ) {}
+
+    public function handle(SyncMirrorDTO $dto): void
+    {
+        /** @var Invoice $invoice */
+        $invoice = $this->invoices->getQuery()->whereKey($dto->source_id)->firstOrFail();
+        if ((int) $invoice->source !== AppSources::RX_CONSUMER_APP->value || ! $invoice->landlord_order_request_id) {
+            return;
+        }
+
+        /** @var OrderRequest $request */
+        $request = $this->requests->getQuery()->whereKey($invoice->landlord_order_request_id)->where('tenant_id', $dto->tenant_id)->firstOrFail();
+        if ($request->tenant_invoice_id !== $invoice->id) {
+            throw new LogicException('Customer order invoice association is not ready.');
+        }
+
+        // An invoice the pharmacy cancelled after publishing cancels the order, unless the order already finished or was cancelled.
+        if ((int) $invoice->status === InvoiceStatusEnum::CANCELLED_BY_PHARMACY->value) {
+            $this->requests->getQuery()->whereKey($request->id)->where('tenant_id', $dto->tenant_id)->where('tenant_invoice_id', $invoice->id)
+                ->whereIn('status', [OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value, ...OrderRequestStatus::fulfillmentValues()])->update(['status' => OrderRequestStatus::CANCELLED_BY_PHARMACY->value]);
+
+            return;
+        }
+
+        if ((int) $invoice->status !== InvoiceStatusEnum::PUBLISHED->value || (int) $invoice->payment_status === PaymentStatusEnum::CANCELLED->value) {
+            return;
+        }
+
+        $paid = (int) $invoice->payment_status === PaymentStatusEnum::PAYED->value;
+        $allowed = $paid
+            ? [OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value, OrderRequestStatus::PREPARING->value, OrderRequestStatus::READY_FOR_PICKUP->value, OrderRequestStatus::OUT_FOR_DELIVERY->value]
+            : [OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value];
+
+        $this->requests->getQuery()->whereKey($request->id)->where('tenant_id', $dto->tenant_id)->where('tenant_invoice_id', $invoice->id)
+            ->whereIn('status', $allowed)->update(['status' => $paid ? OrderRequestStatus::COMPLETED->value : OrderRequestStatus::PREPARING->value]);
+    }
+}
```

### app/Services/Landlord/CrudServices/OrderRequestService.php (+25 -0)
```diff
diff --git a/app/Services/Landlord/CrudServices/OrderRequestService.php b/app/Services/Landlord/CrudServices/OrderRequestService.php
index 9638e2638..0c1dee3fe 100644
--- a/app/Services/Landlord/CrudServices/OrderRequestService.php
+++ b/app/Services/Landlord/CrudServices/OrderRequestService.php
@@ -6,6 +6,7 @@
 
 use App\DataTransferObjects\Landlord\OrderRequests\CreateOrderRequestDTO;
 use App\DataTransferObjects\Landlord\OrderRequests\UpdateOrderRequestDTO;
+use App\Enum\AppSources;
 use App\Enum\OrderRequestStatus;
 use App\Models\Landlord\Filters\OrderRequestFilter;
 use App\Models\Landlord\OrderRequest;
@@ -87,6 +88,30 @@ public function rejectAwaitingAcceptanceForPharmacy(string $pharmacyId): int
         return $this->getQuery(['pharmacy_id' => $pharmacyId, 'status' => OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value])->update(['status' => OrderRequestStatus::REJECTED_BY_PHARMACY]);
     }
 
+    /**
+     * Mark one request rejected by the pharmacy, only while it still awaits acceptance and points at this invoice (or at none yet); returns how many rows changed.
+     */
+    public function rejectAwaitingAcceptanceForInvoice(string $orderRequestId, string $tenantId, string $invoiceId): int
+    {
+        return $this->getQuery()->whereKey($orderRequestId)->where('tenant_id', $tenantId)->where('status', OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE->value)
+            ->where(fn (Builder $query): Builder => $query->whereNull('tenant_invoice_id')->orWhere('tenant_invoice_id', $invoiceId))->update(['status' => OrderRequestStatus::REJECTED_BY_PHARMACY]);
+    }
+
+    public function assertInvoiceNotCancelled(int $source, ?string $orderRequestId, string $invoiceId): void
+    {
+        if ($source !== AppSources::RX_CONSUMER_APP->value || $orderRequestId === null) {
+            return;
+        }
+
+        $cancelled = $this->getQuery()->whereKey($orderRequestId)->where('tenant_id', currentTenant()?->getKey())
+            ->where(fn (Builder $query) => $query->whereNull('tenant_invoice_id')->orWhere('tenant_invoice_id', $invoiceId))
+            ->whereIn('status', [OrderRequestStatus::CANCELLED_BY_CUSTOMER->value, OrderRequestStatus::CANCELLED_BY_PHARMACY->value, OrderRequestStatus::REJECTED_BY_PHARMACY->value])->exists();
+
+        if ($cancelled) {
+            throw ValidationException::withMessages(['invoice' => __('app.invoices.customer_order_unavailable')]);
+        }
+    }
+
     /**
      * Update an order request, leaving out any attribute the DTO doesn't carry.
      */
```

### app/Http/Controllers/Tenants/Pos/V1/POSController.php (+19 -0)
```diff
diff --git a/app/Http/Controllers/Tenants/Pos/V1/POSController.php b/app/Http/Controllers/Tenants/Pos/V1/POSController.php
index f299ab368..905d2e6ed 100755
--- a/app/Http/Controllers/Tenants/Pos/V1/POSController.php
+++ b/app/Http/Controllers/Tenants/Pos/V1/POSController.php
@@ -25,6 +25,7 @@
 use App\Services\Tenant\BusinessServices\Insurance\InvoiceCommissionTotalService;
 use App\Services\Tenant\BusinessServices\InsurancePos\CancelInsurancePosOrderService;
 use App\Services\Tenant\BusinessServices\POSInvoice\PublishInvoiceService;
+use App\Services\Tenant\BusinessServices\POSInvoice\RejectCustomerOrderDraftService;
 use App\Services\Tenant\CrudServices\InvoiceService;
 use App\Services\Tenant\CrudServices\MediaService;
 use Illuminate\Contracts\Foundation\Application;
@@ -223,6 +224,24 @@ public function cancelInsurancePosOrder(Invoice $invoice): JsonResponse
         }
     }
 
+    public function rejectCustomerOrder(Invoice $invoice, RejectCustomerOrderDraftService $service): JsonResponse
+    {
+        $this->authorize('rejectCustomerOrder', $invoice);
+        try {
+            $service->handle($invoice);
+
+            return ok(data: ['status' => true, 'message' => __('app.invoices.customer_order_rejected')]);
+        } catch (ValidationException $exception) {
+            tenant_logger('warning', message: sprintf('%s: %s on file %s line %s', __METHOD__, $exception->getMessage(), $exception->getFile(), $exception->getLine()));
+
+            return badRequest($exception->getMessage(), ['type' => null]);
+        } catch (\Exception $exception) {
+            tenant_logger('error', message: sprintf('%s: %s on file %s line %s', __METHOD__, $exception->getMessage(), $exception->getFile(), $exception->getLine()));
+
+            return serverError(__('app.general.server_error'));
+        }
+    }
+
     public function changeCourier(Request $request, Invoice $invoice)
     {
         try {
```

### app/Policies/Tenants/InvoicePolicy.php (+15 -0)
```diff
diff --git a/app/Policies/Tenants/InvoicePolicy.php b/app/Policies/Tenants/InvoicePolicy.php
index 0ff793b4e..e8e039592 100644
--- a/app/Policies/Tenants/InvoicePolicy.php
+++ b/app/Policies/Tenants/InvoicePolicy.php
@@ -35,4 +35,19 @@ public function publish(User $user): bool
     {
         return $user->hasPermissionTo(PermissionEnum::INVOICE_PUBLISH->value);
     }
+
+    public function rejectCustomerOrder(User $user): bool
+    {
+        return $user->hasPermissionTo(PermissionEnum::INVOICES_CANCEL->value);
+    }
+
+    public function collect(User $user): bool
+    {
+        return $user->hasPermissionTo(PermissionEnum::INVOICE_COLLECTION->value);
+    }
+
+    public function collectForCourier(User $user): bool
+    {
+        return $user->hasPermissionTo(PermissionEnum::COLLECT_ALL_INVOICES_FOR_COURIER->value);
+    }
 }
```

### app/Models/Tenant/Invoice.php (+13 -0)
```diff
diff --git a/app/Models/Tenant/Invoice.php b/app/Models/Tenant/Invoice.php
index d14c68ae1..a3ce63365 100644
--- a/app/Models/Tenant/Invoice.php
+++ b/app/Models/Tenant/Invoice.php
@@ -8,6 +8,7 @@
 use App\Enum\InvoiceType;
 use App\Enum\PaymentType;
 use App\Enum\PermissionEnum;
+use App\Models\Landlord\OrderRequest;
 use App\Models\Tenant\Traits\PharmacyScoped;
 use Illuminate\Database\Eloquent\Casts\Attribute;
 use Illuminate\Database\Eloquent\Factories\HasFactory;
@@ -22,6 +23,7 @@
 
 /**
  * @property int $payment_status
+ * @property string|null $landlord_order_request_id
  * @property int|null $payment_type
  * @property float $delivery_fees
  * @property string|null $eta_status
@@ -69,6 +71,7 @@ class Invoice extends BaseTenantUlidModel implements Auditable, HasMedia
         'claim_form',
         'status',
         'session_id',
+        'landlord_order_request_id',
         'collected_at',
         'beneficiary_co_payment',
         'is_chronic', // ✅ added boolean field (acute/chronic)
@@ -96,6 +99,11 @@ public function customer(): BelongsTo
         return $this->belongsTo(Customer::class);
     }
 
+    public function customerOrderRequest(): BelongsTo
+    {
+        return $this->belongsTo(OrderRequest::class, 'landlord_order_request_id');
+    }
+
     /**
      * @return BelongsTo<Customer, $this>
      */
@@ -281,6 +289,11 @@ public function isDraft(): bool
         return $this->status == InvoiceStatusEnum::DRAFT->value;
     }
 
+    public function isPublished(): bool
+    {
+        return (int) $this->status === InvoiceStatusEnum::PUBLISHED->value;
+    }
+
     public function isInsurance(): bool
     {
         return (bool) $this->is_insurance;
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

### routes/tenant.php (+3 -0)
```diff
diff --git a/routes/tenant.php b/routes/tenant.php
index 356df35d9..2039faac2 100644
--- a/routes/tenant.php
+++ b/routes/tenant.php
@@ -315,6 +315,9 @@
             Route::post('{invoice}/cancel-insurance-pos', [POSController::class, 'cancelInsurancePosOrder'])
                 ->name('cancel-insurance-pos');
 
+            Route::post('{invoice}/reject-customer-order', [POSController::class, 'rejectCustomerOrder'])
+                ->name('reject-customer-order');
+
             Route::delete('media/{media}', [POSController::class, 'destroyInvoiceMedia'])
                 ->name('media.destroy');
         });
```

### tests/Tenant/Http/CancelCustomerOrderInvoiceTest.php (+138 -0)
```diff
diff --git a/tests/Tenant/Http/CancelCustomerOrderInvoiceTest.php b/tests/Tenant/Http/CancelCustomerOrderInvoiceTest.php
new file mode 100644
index 000000000..44258daaf
--- /dev/null
+++ b/tests/Tenant/Http/CancelCustomerOrderInvoiceTest.php
@@ -0,0 +1,138 @@
+<?php
+
+declare(strict_types=1);
+
+namespace Tests\Tenant\Http;
+
+use App\Enum\AppSources;
+use App\Enum\BarCodeStatus;
+use App\Enum\InvoiceStatusEnum;
+use App\Enum\PaymentStatusEnum;
+use App\Jobs\SyncToLandlordJob;
+use App\Models\Landlord\Product;
+use App\Models\Tenant\Barcode;
+use App\Models\Tenant\CashRegister;
+use App\Models\Tenant\Invoice;
+use App\Models\Tenant\InvoiceReturn;
+use App\Models\Tenant\PharmacyItem;
+use App\Services\Tenant\CrudServices\OrderSourceService;
+use Illuminate\Support\Facades\Bus;
+use Illuminate\Support\Str;
+use Tests\Tenant\BaseTenantTestCase;
+use Tests\Tenant\Traits\PurchaseOrder;
+use Tests\Tenant\Traits\SetupsPharmacy;
+
+/**
+ * The pharmacy cancels a published invoice from the POS list. A customer-app invoice also leaves the published status, but its stock and
+ * cash register must end exactly like any other invoice's.
+ *
+ * @group customer-order-lifecycle
+ */
+class CancelCustomerOrderInvoiceTest extends BaseTenantTestCase
+{
+    use PurchaseOrder, SetupsPharmacy;
+
+    private CashRegister $cashRegister;
+
+    protected function setUp(): void
+    {
+        parent::setUp();
+        $this->setupPharmacy();
+        $orderSourceService = app(OrderSourceService::class);
+        $orderSourceService->seedOrderSources();
+        $orderSourceService->seedOrderSourcesWallets();
+
+        // Hold back the tenant to landlord sync: there is no landlord order request here, and SimulateCustomerOrderHandoverTest covers that it is queued after commit
+        Bus::fake([SyncToLandlordJob::class]);
+
+        // The cash register the cashier works on, with a known balance
+        $this->cashRegister = CashRegister::factory()->create(['balance' => 500]);
+        $this->actingAs($this->pharmacyOwner);
+    }
+
+    public function test_cancelling_a_normal_invoice_returns_its_stock_and_keeps_it_published(): void
+    {
+        // A paid cash invoice of one large unit, with stock and barcode pinned so the return can be measured
+        $invoice = $this->createPaidInvoice();
+
+        // Cancel it from the POS list
+        $this->cancel($invoice);
+
+        // Assert it is cancelled by payment status only, as before
+        $this->assertSame([InvoiceStatusEnum::PUBLISHED->value, PaymentStatusEnum::CANCELLED->value], $this->statuses($invoice));
+
+        // Assert the stock came back and the cash register is untouched
+        $this->assertStockAndCashReturned($invoice);
+    }
+
+    public function test_cancelling_a_customer_app_invoice_returns_its_stock_like_a_normal_one_and_marks_it_cancelled_by_the_pharmacy(): void
+    {
+        // The same paid invoice, published from a customer order
+        $invoice = $this->createPaidInvoice();
+        $invoice->update(['source' => AppSources::RX_CONSUMER_APP->value, 'landlord_order_request_id' => (string) Str::ulid()]);
+
+        // Cancel it from the POS list
+        $this->cancel($invoice);
+
+        // Assert it left the published status
+        $this->assertSame([InvoiceStatusEnum::CANCELLED_BY_PHARMACY->value, PaymentStatusEnum::CANCELLED->value], $this->statuses($invoice));
+
+        // Assert the stock and the cash register end exactly as for a normal invoice
+        $this->assertStockAndCashReturned($invoice);
+    }
+
+    private function cancel(Invoice $invoice): void
+    {
+        $this->withSession(['current_cash_register_id' => $this->cashRegister->id])
+            ->postJson(route('tenant.invoices.status', ['invoice' => $invoice->id, 'status' => PaymentStatusEnum::CANCELLED->value]))
+            ->assertOk()
+            ->assertJsonPath('status', true);
+    }
+
+    /**
+     * One returned large unit is 10 small units: the item's stock goes from 0 to 10 and the emptied box fills back.
+     * No cash moves: the cancel marks the invoice CANCELLED before building its returns, and a return only moves cash for a collected (paid) invoice.
+     */
+    private function assertStockAndCashReturned(Invoice $invoice): void
+    {
+        $invoiceItem = $invoice->items->first();
+
+        $invoiceReturn = InvoiceReturn::query()->where('invoice_id', $invoice->id)->sole();
+        $this->assertSame($invoiceItem->id, $invoiceReturn->invoice_item_id);
+        $this->assertEquals(1, $invoiceReturn->qty);
+        $this->assertEquals(270, $invoiceReturn->amount);
+
+        $this->assertDatabaseHas('pharmacy_items', ['item_landlord_id' => $invoiceItem->item_landlord_id, 'pharmacy_id' => $this->pharmacyOwner->pharmacy_id, 'stock' => 10]);
+        $this->assertDatabaseHas('barcodes', ['id' => $invoiceItem->barcode_id, 'quantity' => 10, 'status' => BarCodeStatus::AVAILABLE->value]);
+
+        $this->assertDatabaseMissing('transactions', ['transactionable_id' => $invoiceReturn->id]);
+        $this->assertEquals(500.0, (float) $this->cashRegister->fresh()->balance);
+    }
+
+    private function createPaidInvoice(): Invoice
+    {
+        $invoice = $this->createFakePOS();
+        $invoice->update(['status' => InvoiceStatusEnum::PUBLISHED->value, 'payment_status' => PaymentStatusEnum::PAYED->value]);
+
+        // Pin the product's units and the item's price so one large unit returns 10 small units for 270
+        Product::query()->update(['is_fridge' => false, 'dosage_form_count' => 10, 'sub_packaging_count' => 2]);
+        $invoiceItem = $invoice->items->first();
+        $invoiceItem->update(['discount' => 0]);
+
+        // Pin the stock baselines: no item stock left and an emptied box
+        PharmacyItem::query()->where('item_landlord_id', $invoiceItem->item_landlord_id)->update(['is_sell_return' => true, 'stock' => 0]);
+        Barcode::query()->whereKey($invoiceItem->barcode_id)->update(['quantity' => 0, 'status' => BarCodeStatus::ORDERED->value]);
+
+        return $invoice->load('items');
+    }
+
+    /**
+     * @return array{0: int, 1: int}
+     */
+    private function statuses(Invoice $invoice): array
+    {
+        $fresh = $invoice->fresh();
+
+        return [(int) $fresh->status, (int) $fresh->payment_status];
+    }
+}
```

### tests/Tenant/Http/POSDraftTest.php (+86 -0)
```diff
diff --git a/tests/Tenant/Http/POSDraftTest.php b/tests/Tenant/Http/POSDraftTest.php
index 3c466b291..323270e1f 100644
--- a/tests/Tenant/Http/POSDraftTest.php
+++ b/tests/Tenant/Http/POSDraftTest.php
@@ -5,7 +5,10 @@
 namespace Tests\Tenant\Http;
 
 use App\DataTransferObjects\Tenants\Invoices\CollectAllPendingInvoicesForCourierDTO;
+use App\DataTransferObjects\Tenants\Invoices\CollectInvoicesDTO;
+use App\DataTransferObjects\Tenants\Invoices\CollectVisaInvoiceDTO;
 use App\DataTransferObjects\Tenants\Wallet\WalletDTO;
+use App\Enum\AppSources;
 use App\Enum\InsuranceCompanySupportTypes;
 use App\Enum\InvoiceStatusEnum;
 use App\Enum\InvoiceType;
@@ -38,10 +41,13 @@
 use App\Models\Tenant\Wallet;
 use App\Models\Tenant\WalletInvoice;
 use App\Services\Tenant\BusinessServices\POSInvoice\CollectInvoice\CourierPendingInvoiceCollection;
+use App\Services\Tenant\BusinessServices\POSInvoice\CollectInvoice\InvoiceByIdCollectionService;
+use App\Services\Tenant\BusinessServices\POSInvoice\CollectInvoice\VisaInvoiceCollectionService;
 use App\Services\Tenant\BusinessServices\POSInvoice\CreateInvoiceService;
 use App\Services\Tenant\CrudServices\CashRegisterActivityService;
 use App\Services\Tenant\CrudServices\InvoiceService;
 use App\Services\Tenant\CrudServices\WalletService;
+use Illuminate\Auth\Access\AuthorizationException;
 use Illuminate\Support\Str;
 use Illuminate\Testing\TestResponse;
 use Livewire\Livewire;
@@ -698,6 +704,30 @@ public function test_insurance_pos_user_publishes_an_insurance_pos_draft_and_it_
         $this->assertNotNull($this->claimFor($draft));
     }
 
+    public function test_insurance_pos_checkout_requires_publish_permission_for_a_customer_app_draft(): void
+    {
+        // Create a valid insurance POS draft and mark it as a Customer App order.
+        $this->initializeInsurancePayoutLifecycle();
+        $draft = $this->saveInsurancePosDraft();
+        $draft->update(['source' => AppSources::RX_CONSUMER_APP->value]);
+        $staff = $this->createStaffWithPermission(PermissionEnum::INSURANCE_POS_ACCESS->value);
+        $this->assertTrue($staff->canOpenInsurancePos());
+        $this->assertFalse($staff->can('publish', $draft));
+
+        // Submit the existing draft through the insurance POS checkout.
+        $response = $this->actingAs($staff, 'tenant')->postJson(route('tenant.pos-insurance.checkout', ['session_id' => $draft->session_id]), [
+            'pharmacy_id' => $this->pharmacy->id,
+            'payment_type' => PaymentType::CASH->value,
+            'is_home_delivery' => false,
+            'insurance_number' => 'INS-1001',
+            'claim_form' => 'CF-1001',
+        ]);
+
+        // Assert that the existing publish permission protects the Customer App draft.
+        $response->assertForbidden();
+        $this->assertTrue($draft->fresh()->isDraft());
+    }
+
     public function test_retail_only_cashier_cannot_publish_an_insurance_pos_draft_from_the_sales_list(): void
     {
         // Set up a landlord-linked insurance company with an insured customer, product and cash register
@@ -1493,6 +1523,62 @@ public function test_collecting_from_a_courier_leaves_their_unconfirmed_draft_un
         $this->assertDatabaseHas('invoices', ['session_id' => $this->sessionId, 'status' => InvoiceStatusEnum::DRAFT->value, 'payment_status' => PaymentStatusEnum::PENDING->value, 'collected_at' => null]);
     }
 
+    public function test_customer_app_cash_collection_requires_the_existing_collection_permission(): void
+    {
+        // Create a published, unpaid Customer App invoice and a staff user without collection permission.
+        $invoice = Invoice::factory()->create(['pharmacy_id' => $this->pharmacy->id, 'source' => AppSources::RX_CONSUMER_APP->value, 'status' => InvoiceStatusEnum::PUBLISHED->value, 'payment_status' => PaymentStatusEnum::PENDING->value, 'payment_type' => PaymentType::CASH->value]);
+        $staff = $this->createStaffWithPermission(PermissionEnum::INVOICES_LIST->value);
+        $this->actingAs($staff, 'tenant');
+        $this->assertFalse($staff->can('collect', Invoice::class));
+
+        // Attempt collection through the shared service.
+        try {
+            app(InvoiceByIdCollectionService::class)->handle(new CollectInvoicesDTO(invoices: [$invoice->id], user_id: $staff->id, current_cash_register_id: session('current_cash_register_id')));
+            $this->fail('Collection without permission was accepted.');
+        } catch (AuthorizationException) {
+            // Assert that the unpaid invoice was not changed.
+            $this->assertSame(PaymentStatusEnum::PENDING->value, (int) $invoice->fresh()->payment_status);
+        }
+    }
+
+    public function test_customer_app_card_collection_requires_the_existing_collection_permission(): void
+    {
+        // Create a published, unpaid card invoice and a staff user without collection permission.
+        $invoice = Invoice::factory()->create(['pharmacy_id' => $this->pharmacy->id, 'source' => AppSources::RX_CONSUMER_APP->value, 'status' => InvoiceStatusEnum::PUBLISHED->value, 'payment_status' => PaymentStatusEnum::PENDING->value, 'payment_type' => PaymentType::VISA->value]);
+        $provider = PaymentProvider::factory()->active()->create();
+        $staff = $this->createStaffWithPermission(PermissionEnum::INVOICES_LIST->value);
+        $this->actingAs($staff, 'tenant');
+        $this->assertFalse($staff->can('collect', Invoice::class));
+
+        // Attempt card collection through the shared service.
+        try {
+            app(VisaInvoiceCollectionService::class)->handle(new CollectVisaInvoiceDTO(invoice_id: $invoice->id, user_id: $staff->id, payment_provider_id: $provider->id, payment_transaction_number: '123', payment_card_last_four_digits: '1234'));
+            $this->fail('Collection without permission was accepted.');
+        } catch (AuthorizationException) {
+            // Assert that the unpaid invoice was not changed.
+            $this->assertSame(PaymentStatusEnum::PENDING->value, (int) $invoice->fresh()->payment_status);
+        }
+    }
+
+    public function test_customer_app_courier_collection_requires_the_existing_bulk_permission(): void
+    {
+        // Create a courier invoice and a staff user without bulk collection permission.
+        $courier = $this->createStaffWithPermission(role: Role::query()->where('name', Role::COURIER)->firstOrFail());
+        $invoice = Invoice::factory()->create(['pharmacy_id' => $this->pharmacy->id, 'courier_id' => $courier->id, 'source' => AppSources::RX_CONSUMER_APP->value, 'status' => InvoiceStatusEnum::PUBLISHED->value, 'payment_status' => PaymentStatusEnum::PENDING->value, 'payment_type' => PaymentType::CASH->value]);
+        $staff = $this->createStaffWithPermission(PermissionEnum::INVOICES_LIST->value);
+        $this->actingAs($staff, 'tenant');
+        $this->assertFalse($staff->can('collectForCourier', Invoice::class));
+
+        // Attempt bulk collection through the shared service.
+        try {
+            app(CourierPendingInvoiceCollection::class)->handle(new CollectAllPendingInvoicesForCourierDTO(courier_id: $courier->id, user_id: $staff->id, current_cash_register_id: session('current_cash_register_id')));
+            $this->fail('Bulk collection without permission was accepted.');
+        } catch (AuthorizationException) {
+            // Assert that the unpaid invoice was not changed.
+            $this->assertSame(PaymentStatusEnum::PENDING->value, (int) $invoice->fresh()->payment_status);
+        }
+    }
+
     // ---- Filtering the sales list by created date ----
 
     public function test_created_at_filter_finds_an_invoice_created_during_the_last_minute_of_the_range(): void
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

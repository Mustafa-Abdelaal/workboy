You are reviewing part of a pull request: POS sales list source column, filters and buttons. Your job is to find what would really go wrong for the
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

- `app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php` (changed, +31 -1, kinds: money)
- `app/DataTables/Tenants/Reports/OrderStatementReportDatatable.php` (changed, +3 -2, kinds: money)
- `app/Models/Tenant/Filters/Invoice/InvoicesFilter.php` (changed, +8 -0, kinds: money, model)
- `app/Enum/PermissionEnum.php` (changed, +1 -0, kinds: auth)
- `config/permissionList.php` (changed, +1 -0, kinds: config)
- `resources/views/pos/components/_actions.blade.php` (changed, +23 -2, kinds: view)
- `resources/views/pos/components/_filters.blade.php` (changed, +16 -0, kinds: view)
- `lang/ar/app.php` (changed, +11 -0, kinds: view)
- `lang/en/app.php` (changed, +11 -0, kinds: view)
- `tests/Tenant/DataTables/InvoiceDatatableTest.php` (changed, +74 -0, kinds: test)

## Rule files for your files (read them before judging; cite their rule codes)

- `docs/rules/frontend-blade-livewire.md`
- `docs/rules/frontend-react.md`
- `docs/rules/general.md`
- `docs/rules/jobs-queues.md`
- `docs/rules/models-queries.md`
- `docs/rules/php-layers.md`
- `docs/rules/security.md`
- `docs/rules/tenancy-sync.md`
- `docs/rules/tests.md`
- `docs/rules/transactions-locking.md`

## Earlier findings on your files (from the review record, with their status)

None.

A finding the owner marked disputed or won't fix is settled: raise it again only if the code there has changed.

## Mechanical candidates on your files (a cheap model found them; the script checked the line exists)

- S1: `app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php:92` rule G32: arrow function has no explicit return type (line: `$dt->addColumn('app_source', fn (Invoice $model) => match ((int) $model->source) {`)
- S11: `app/Models/Tenant/Filters/Invoice/InvoicesFilter.php:63` rule G32: parameter $term is not type-hinted (line: `public function source($term): ?Builder`)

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

### app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php (+31 -1)
```diff
diff --git a/app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php b/app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php
index 5b4c1f85f..01ce47c67 100644
--- a/app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php
+++ b/app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php
@@ -3,11 +3,13 @@
 namespace App\DataTables\Tenants\POSInvoice;
 
 use App\DataTables\BaseDataTable;
+use App\Enum\AppSources;
 use App\Enum\DiscountType;
 use App\Enum\PaymentStatusEnum;
 use App\Enum\PaymentType;
 use App\Enum\PermissionEnum;
 use App\Enum\Status;
+use App\Models\Tenant\Filters\Invoice\InvoicesFilter;
 use App\Models\Tenant\Invoice;
 use App\Services\Tenant\CrudServices\InvoiceService;
 use Illuminate\Database\Eloquent\Builder;
@@ -86,6 +88,15 @@ public function dataTable($query)
                 }
             });
         $rawColumns = ['courier_id'];
+        if (authHasPermission(PermissionEnum::INVOICE_APP_SOURCE->value)) {
+            $dt->addColumn('app_source', fn (Invoice $model) => match ((int) $model->source) {
+                AppSources::RX_CLOUD_APP->value => __('app.invoices.sources.cloud'),
+                AppSources::RX_DESKTOP_APP->value => __('app.invoices.sources.desktop'),
+                AppSources::RX_DESKTOP_OFFLINE_APP->value => __('app.invoices.sources.desktop_offline'),
+                AppSources::RX_CONSUMER_APP->value => __('app.invoices.sources.mobile'),
+                default => '-',
+            });
+        }
         if (authHasPermission(PermissionEnum::INVOICE_DETAILS->value)) {
             $dt->editColumn('barcode_data', function (Invoice $model) {
                 return view('pos.components._barcodes-data', ['invoice' => $model ?? null]);
@@ -101,6 +112,10 @@ public function dataTable($query)
             });
 
         return $dt
+            ->removeColumn('source')
+            ->removeColumn('landlord_order_request_id')
+            ->removeColumn('customer_order_request')
+            ->blacklist([...config('datatables.columns.blacklist', []), 'source', 'invoices.source'])
             ->addColumn(
                 'action',
                 fn (Invoice $model) => view(
@@ -117,7 +132,17 @@ public function dataTable($query)
      */
     public function query(InvoiceService $service)
     {
-        return $service->datatable(filters: $this->filters);
+        $filters = $this->filters;
+        $source = $filters['source'] ?? null;
+        unset($filters['source']);
+
+        /** @var Builder<Invoice> $query */
+        $query = $service->datatable(filters: $filters)->with('customerOrderRequest:id,status,tenant_id,tenant_invoice_id');
+        if ($source !== null && $source !== '') {
+            $query->filter(new InvoicesFilter(['source' => $source]));
+        }
+
+        return $query;
     }
 
     /**
@@ -164,6 +189,11 @@ protected function getColumns(): array
             Column::make('grand_total')->title(__('app.invoices.grand_total'))->orderable()->searchable(false),
         ];
 
+        if (authHasPermission(PermissionEnum::INVOICE_APP_SOURCE->value)) {
+            $columns[] = Column::computed('app_source')->title(__('app.invoices.app_source'))->orderable(false)->searchable(false);
+        }
+
+        if (authHasPermission(PermissionEnum::CHANGE_PAYMENT_TYPE->value) && ! isDesktopOfflineEnabled()) {
         if (authHasPermission(PermissionEnum::CHANGE_PAYMENT_TYPE->value)) {
             $columns[] = Column::computed('payment_type_change')->title(__('app.invoices.change_payment_type'))->orderable(false)->searchable(false);
         }
```

### app/DataTables/Tenants/Reports/OrderStatementReportDatatable.php (+3 -2)
```diff
diff --git a/app/DataTables/Tenants/Reports/OrderStatementReportDatatable.php b/app/DataTables/Tenants/Reports/OrderStatementReportDatatable.php
index 28088fd0b..86b33d4c9 100644
--- a/app/DataTables/Tenants/Reports/OrderStatementReportDatatable.php
+++ b/app/DataTables/Tenants/Reports/OrderStatementReportDatatable.php
@@ -13,6 +13,7 @@
 use Yajra\DataTables\Exceptions\Exception;
 use Yajra\DataTables\Html\Column;
 
+/** @property-read array<string, mixed>|null $filters */
 class OrderStatementReportDatatable extends InvoiceDatatable
 {
     /**
@@ -56,7 +57,7 @@ public function dataTable($query): EloquentDataTable
 
     public function query(InvoiceService $service): ?Builder
     {
-        return parent::query($service)->where(['pharmacy_id' => auth()->user()->pharmacy_id]);
+        return $service->datatable(filters: $this->filters)->where(['pharmacy_id' => auth()->user()->pharmacy_id]);
     }
 
     protected function getColumns(): array
@@ -65,7 +66,7 @@ protected function getColumns(): array
 
         // Filter out unwanted columns
         $columns = array_filter($columns, function ($column) {
-            return ! in_array($column->name, ['payment_status', 'courier_id', 'courier_change', 'action', 'payment_type_change', 'barcode_data']);
+            return ! in_array($column->name, ['payment_status', 'courier_id', 'courier_change', 'action', 'payment_type_change', 'barcode_data', 'app_source']);
         });
 
         $columns[] = Column::make('customer_code')->title(__('pages.reports.order_statement.customer_code'))->orderable(false)->searchable(false);
```

### app/Models/Tenant/Filters/Invoice/InvoicesFilter.php (+8 -0)
```diff
diff --git a/app/Models/Tenant/Filters/Invoice/InvoicesFilter.php b/app/Models/Tenant/Filters/Invoice/InvoicesFilter.php
index e85f1b980..9fd790734 100644
--- a/app/Models/Tenant/Filters/Invoice/InvoicesFilter.php
+++ b/app/Models/Tenant/Filters/Invoice/InvoicesFilter.php
@@ -3,6 +3,7 @@
 namespace App\Models\Tenant\Filters\Invoice;
 
 use App\Abstracts\QueryFilter;
+use App\Enum\PermissionEnum;
 use Carbon\Carbon;
 use Illuminate\Database\Eloquent\Builder;
 use Illuminate\Support\Arr;
@@ -59,6 +60,13 @@ public function payment_status($term): ?Builder
         return $this->builder->where('payment_status', $term);
     }
 
+    public function source($term): ?Builder
+    {
+        abort_unless(authHasPermission(PermissionEnum::INVOICE_APP_SOURCE->value), 403);
+
+        return $this->builder->where('source', $term);
+    }
+
     public function payment_type($term): ?Builder
     {
         return $this->builder->whereIn('payment_type', Arr::wrap($term));
```

### app/Enum/PermissionEnum.php (+1 -0)
```diff
diff --git a/app/Enum/PermissionEnum.php b/app/Enum/PermissionEnum.php
index 3179d10e5..fce51ec4a 100644
--- a/app/Enum/PermissionEnum.php
+++ b/app/Enum/PermissionEnum.php
@@ -176,6 +176,7 @@ enum PermissionEnum: string
     case INVOICES_HISTORY_ACCUMULATION = 'invoices_history_accumulation';
     case INVOICE_DETAILS = 'invoices_details';
     case INVOICE_PUBLISH = 'invoice_publish';
+    case INVOICE_APP_SOURCE = 'invoice_app_source';
     case INVOICE_DRAFT = 'invoice_draft';
     case INVOICES_ADD = 'invoices_add';
     case INSURANCE_POS_ACCESS = 'insurance_pos_access';
```

### config/permissionList.php (+1 -0)
```diff
diff --git a/config/permissionList.php b/config/permissionList.php
index 19396c24c..ec80fecaa 100644
--- a/config/permissionList.php
+++ b/config/permissionList.php
@@ -246,6 +246,7 @@
         PermissionEnum::INVOICE_ATTACHMENTS->value,
         PermissionEnum::INVOICE_DRAFT->value,
         PermissionEnum::INVOICE_PUBLISH->value,
+        PermissionEnum::INVOICE_APP_SOURCE->value,
     ],
     'cashRegister' => [
         PermissionEnum::CASH_REGISTER_LIST->value,
```

### resources/views/pos/components/_actions.blade.php (+23 -2)
```diff
diff --git a/resources/views/pos/components/_actions.blade.php b/resources/views/pos/components/_actions.blade.php
index ca542b6f5..9d2a3d15a 100644
--- a/resources/views/pos/components/_actions.blade.php
+++ b/resources/views/pos/components/_actions.blade.php
@@ -1,4 +1,9 @@
 <div style="display: inline-flex;">
+    @php
+        $customerOrderCancelled = (int) $model->source === \App\Enum\AppSources::RX_CONSUMER_APP->value && $model->customerOrderRequest && ($model->customerOrderRequest->tenant_invoice_id === null || $model->customerOrderRequest->tenant_invoice_id === $model->id) && $model->customerOrderRequest->tenant_id === currentTenant()?->getKey() && in_array($model->customerOrderRequest->status, [\App\Enum\OrderRequestStatus::CANCELLED_BY_CUSTOMER, \App\Enum\OrderRequestStatus::CANCELLED_BY_PHARMACY, \App\Enum\OrderRequestStatus::REJECTED_BY_PHARMACY], true);
+    @endphp
+    @if (authHasPermission(\App\Enum\PermissionEnum::INVOICE_COLLECTION->value) && !isDesktopOfflineEnabled())
+        @if($model->payment_status == \App\Enum\PaymentStatusEnum::PENDING->value && $model->isPublished() && !$customerOrderCancelled)
     @if (authHasPermission(\App\Enum\PermissionEnum::INVOICE_COLLECTION->value))
         @if($model->payment_status == \App\Enum\PaymentStatusEnum::PENDING->value && !$model->isDraft())
             <button title="{{ __('app.invoices.collect') }}"
@@ -10,7 +15,7 @@ class="btn btn-sm btn-success {{ $model->payment_type == \App\Enum\PaymentType::
         @endif
     @endif
     {{--        Dedicated cancel for New POS Insurance orders: full return loop through wallet-only listeners, no stock or cash movement--}}
-    @if ($model->isInsurancePos() && !($model->payment_status ==  \App\Enum\PaymentStatusEnum::CANCELLED->value) && authHasPermission(\App\Enum\PermissionEnum::INVOICE_INSURANCE_RETURNS_ADD->value) && !$model->isDraft())
+    @if ($model->isInsurancePos() && !($model->payment_status ==  \App\Enum\PaymentStatusEnum::CANCELLED->value) && authHasPermission(\App\Enum\PermissionEnum::INVOICE_INSURANCE_RETURNS_ADD->value) && $model->isPublished())
         <a href="javascript:void(0)"
            class="btn btn-sm btn-icon btn-danger btn-active-light-primary cancel-invoice"
            data-link="{{ route('tenant.invoices.cancel-insurance-pos', ['invoice' => $model->id]) }}">
@@ -26,7 +31,7 @@ class="btn btn-sm btn-icon btn-danger btn-active-light-primary cancel-invoice"
         <div style="width: 3px;"></div>
 
         {{--        Hide cancel button if order is home delivery AND insurance--}}
-        @if (authHasPermission(\App\Enum\PermissionEnum::INVOICES_CANCEL->value) && !$model->isDraft() && !$model->isInsurancePos())
+        @if (authHasPermission(\App\Enum\PermissionEnum::INVOICES_CANCEL->value) && $model->isPublished() && !$model->isInsurancePos())
             <a href="javascript:void(0)"
                class="btn btn-sm btn-icon btn-danger btn-active-light-primary cancel-invoice"
                data-link="{{ route('tenant.invoices.status', ['invoice' => $model->id, 'status' => \App\Enum\PaymentStatusEnum::CANCELLED->value]) }}">
@@ -37,6 +42,11 @@ class="btn btn-sm btn-icon btn-danger btn-active-light-primary cancel-invoice"
 
     <div style="width: 3px;"></div>
 
+    @if (((!$model->is_insurance && authHasPermission(\App\Enum\PermissionEnum::INVOICE_RETURNS_ADD->value)) ||
+        ($model->is_insurance && authHasPermission(\App\Enum\PermissionEnum::INVOICE_INSURANCE_RETURNS_ADD->value))) &&
+            !isDesktopOfflineEnabled()
+    )
+        @if ($model->isPublished() && !$model->isInsurancePos())
     @if ((!$model->is_insurance && authHasPermission(\App\Enum\PermissionEnum::INVOICE_RETURNS_ADD->value)) ||
         ($model->is_insurance && authHasPermission(\App\Enum\PermissionEnum::INVOICE_INSURANCE_RETURNS_ADD->value)))
         @if (!$model->isDraft() && !$model->isInsurancePos())
@@ -66,6 +76,7 @@ class="btn btn-sm btn-icon btn-danger btn-active-light-primary cancel-invoice"
         </a>
     @endif
     <div style="width: 3px;"></div>
+    @if (authHasPermission(\App\Enum\PermissionEnum::INVOICE_PUBLISH->value)  && $model->isDraft() && !$customerOrderCancelled && !$model->isRetailPosInsurance() && (!$model->isInsurancePos() || auth('tenant')->user()->canOpenInsurancePos()) && !isDesktopOfflineEnabled())
     @if (authHasPermission(\App\Enum\PermissionEnum::INVOICE_PUBLISH->value)  && $model->isDraft() && !$model->isRetailPosInsurance() && (!$model->isInsurancePos() || auth('tenant')->user()->canOpenInsurancePos()))
         <a href="javascript:void(0)" class="btn btn-sm btn-icon publish-invoice"
            style="background-color: black;color: white;"
@@ -78,7 +89,17 @@ class="btn btn-sm btn-icon btn-danger btn-active-light-primary cancel-invoice"
         </a>
     @endif
     <div style="width: 3px;"></div>
+    @if (authHasPermission(\App\Enum\PermissionEnum::INVOICES_CANCEL->value) && $model->isDraft() && (int) $model->source === \App\Enum\AppSources::RX_CONSUMER_APP->value && $model->customerOrderRequest?->status === \App\Enum\OrderRequestStatus::AWAITING_PHARMACY_ACCEPTANCE && !isDesktopOfflineEnabled())
+        <a href="javascript:void(0)"
+           class="btn btn-sm btn-icon btn-danger btn-active-light-primary cancel-invoice"
+           title="{{ __('app.invoices.reject_customer_order') }}"
+           data-link="{{ route('tenant.invoices.reject-customer-order', ['invoice' => $model->id]) }}">
+            <i class="fa fa-ban" title="{{ __('app.invoices.reject_customer_order') }}"></i>
+        </a>
+    @endif
+    <div style="width: 3px;"></div>
     @php($draftEditUrl = $model->isDraft() ? draftPosUrl($model, auth('tenant')->user()) : null)
+    @if (authHasPermission(\App\Enum\PermissionEnum::INVOICE_DRAFT->value) && $draftEditUrl && $model->isDraft() && !$customerOrderCancelled && !isDesktopOfflineEnabled())
     @if (authHasPermission(\App\Enum\PermissionEnum::INVOICE_DRAFT->value) && $draftEditUrl && $model->isDraft())
         <a href="{{ $draftEditUrl }}"
            class="btn btn-sm btn-icon snake-border"
```

### resources/views/pos/components/_filters.blade.php (+16 -0)
```diff
diff --git a/resources/views/pos/components/_filters.blade.php b/resources/views/pos/components/_filters.blade.php
index deedbfa87..b4dbf5290 100644
--- a/resources/views/pos/components/_filters.blade.php
+++ b/resources/views/pos/components/_filters.blade.php
@@ -32,6 +32,18 @@
         <div class="col-md-4 col-lg-4 col-sm-4">
             <x-is-insurance-component/>
         </div>
+        @if (authHasPermission(\App\Enum\PermissionEnum::INVOICE_APP_SOURCE->value))
+            <div class="col-md-4 col-lg-4 col-sm-4">
+                <label for="invoice_source">{{ __('app.invoices.app_source') }}</label>
+                <select name="source" id="invoice_source" class="form-select">
+                    <option value="">{{ __('app.invoices.status.all') }}</option>
+                    <option value="{{ \App\Enum\AppSources::RX_CLOUD_APP->value }}">{{ __('app.invoices.sources.cloud') }}</option>
+                    <option value="{{ \App\Enum\AppSources::RX_DESKTOP_APP->value }}">{{ __('app.invoices.sources.desktop') }}</option>
+                    <option value="{{ \App\Enum\AppSources::RX_DESKTOP_OFFLINE_APP->value }}">{{ __('app.invoices.sources.desktop_offline') }}</option>
+                    <option value="{{ \App\Enum\AppSources::RX_CONSUMER_APP->value }}">{{ __('app.invoices.sources.mobile') }}</option>
+                </select>
+            </div>
+        @endif
     </div>
 
     <div class="row mt-1">
@@ -66,6 +78,10 @@
                 <option value="">@lang('app.invoices.status.all')</option>
                 <option value="{{\App\Enum\InvoiceStatusEnum::PUBLISHED->value}}">@lang('app.invoices.status.published')</option>
                 <option value="{{\App\Enum\InvoiceStatusEnum::DRAFT->value}}">@lang('app.invoices.status.draft')</option>
+                <option value="{{\App\Enum\InvoiceStatusEnum::REJECTED->value}}">@lang('app.invoices.status.rejected')</option>
+                <option value="{{\App\Enum\InvoiceStatusEnum::CANCELLED_BY_CUSTOMER->value}}">@lang('app.invoices.status.cancelled_by_customer')</option>
+                <option value="{{\App\Enum\InvoiceStatusEnum::CANCELLED_BY_PHARMACY->value}}">@lang('app.invoices.status.cancelled_by_pharmacy')</option>
+                <option value="{{\App\Enum\InvoiceStatusEnum::CANCELLED_BY_LANDLORD->value}}">@lang('app.invoices.status.cancelled_by_landlord')</option>
             </select>
         </div>
         <div class="col-4">
```

### lang/ar/app.php (+11 -0)
```diff
diff --git a/lang/ar/app.php b/lang/ar/app.php
index 0f76cc37c..467358197 100644
--- a/lang/ar/app.php
+++ b/lang/ar/app.php
@@ -1053,6 +1053,12 @@
     ],
 
     'invoices' => [
+        'app_source' => 'مصدر الطلب',
+        'customer_order_unavailable' => 'طلب العميل ملغي أو غير متاح.',
+        'reject_customer_order' => 'رفض طلب العميل',
+        'customer_order_rejected' => 'تم رفض طلب العميل.',
+        'customer_order_not_rejectable' => 'لا يمكن رفض طلب العميل إلا إذا كان بانتظار موافقة الصيدلية.',
+        'sources' => ['cloud' => 'النظام السحابي', 'desktop' => 'تطبيق سطح المكتب', 'desktop_offline' => 'تطبيق سطح المكتب بدون اتصال', 'mobile' => 'تطبيق الهاتف'],
         'title' => 'الفواتير',
         'add' => 'إضافة فاتورة',
         'edit' => 'تحرير فاتورة',
@@ -1239,6 +1245,10 @@
             'title' => 'الحالة',
             'draft' => 'مسودة',
             'published' => 'منشور',
+            'rejected' => 'مرفوض',
+            'cancelled_by_customer' => 'ملغي من قبل العميل',
+            'cancelled_by_pharmacy' => 'ملغي من قبل الصيدلية',
+            'cancelled_by_landlord' => 'ملغي من قبل iSupply',
             'all' => 'الجميع',
         ],
     ],
@@ -1841,6 +1851,7 @@
             ],
         ],
         'invoice' => [
+            'invoice_app_source' => 'عرض مصدر الطلب',
             'title' => 'البيع',
             'set_item_discount' => ' تحديد قيمة/نسبة خصم العنصر',
             'set_invoice_discount' => ' تحديد قيمة/نسبة خصم الفاتورة',
```

### lang/en/app.php (+11 -0)
```diff
diff --git a/lang/en/app.php b/lang/en/app.php
index db16c42ce..ca6880bbc 100644
--- a/lang/en/app.php
+++ b/lang/en/app.php
@@ -1083,6 +1083,12 @@
     ],
 
     'invoices' => [
+        'app_source' => 'Order source',
+        'customer_order_unavailable' => 'This customer order is cancelled or unavailable.',
+        'reject_customer_order' => 'Reject customer order',
+        'customer_order_rejected' => 'The customer order was rejected.',
+        'customer_order_not_rejectable' => 'Only a customer order still awaiting the pharmacy can be rejected.',
+        'sources' => ['cloud' => 'Cloud', 'desktop' => 'Desktop', 'desktop_offline' => 'Desktop offline', 'mobile' => 'Mobile App'],
         'title' => 'Invoices',
         'add' => 'Add Invoice',
         'edit' => 'Edit Invoice',
@@ -1275,6 +1281,10 @@
             'title' => 'Title',
             'draft' => 'Draft',
             'published' => 'Published',
+            'rejected' => 'Rejected',
+            'cancelled_by_customer' => 'Cancelled by Customer',
+            'cancelled_by_pharmacy' => 'Cancelled by Pharmacy',
+            'cancelled_by_landlord' => 'Cancelled by iSupply',
             'all' => 'All',
         ],
     ],
@@ -1950,6 +1960,7 @@
         ],
         // Sales  permissions
         'invoice' => [
+            'invoice_app_source' => 'View order source',
             'title' => 'Invoices',
             'set_item_discount' => 'Set Item Discount',
             'set_invoice_discount' => 'Set Invoice Discount',
```

### tests/Tenant/DataTables/InvoiceDatatableTest.php (+74 -0)
```diff
diff --git a/tests/Tenant/DataTables/InvoiceDatatableTest.php b/tests/Tenant/DataTables/InvoiceDatatableTest.php
index 2a3281d08..0c83abf36 100644
--- a/tests/Tenant/DataTables/InvoiceDatatableTest.php
+++ b/tests/Tenant/DataTables/InvoiceDatatableTest.php
@@ -3,7 +3,11 @@
 namespace Tests\Tenant\DataTables;
 
 use App\DataTables\Tenants\POSInvoice\InvoiceDatatable;
+use App\DataTables\Tenants\Reports\OrderStatementReportDatatable;
+use App\Enum\AppSources;
+use App\Enum\PermissionEnum;
 use App\Models\Tenant\Invoice;
+use Symfony\Component\HttpKernel\Exception\HttpException;
 use Tests\Tenant\BaseTenantTestCase;
 use Tests\Tenant\Traits\SetupsPharmacy;
 
@@ -78,4 +82,74 @@ public function test_cashier_total_sales_is_unaffected_by_pagination_or_column_e
         $this->assertEqualsWithDelta(500.0, (float) $result['total'], 0.001);
         $this->assertCount(5, $result['rows']);
     }
+
+    public function test_source_filter_returns_only_matching_invoices_for_an_authorized_user(): void
+    {
+        // Create invoices from two application sources.
+        $mobile = Invoice::factory()->create(['pharmacy_id' => $this->pharmacy->id, 'source' => AppSources::RX_CONSUMER_APP->value]);
+        $desktop = Invoice::factory()->create(['pharmacy_id' => $this->pharmacy->id, 'source' => AppSources::RX_DESKTOP_APP->value]);
+        $this->assertNotSame($mobile->id, $desktop->id);
+
+        // Filter the orders list through its existing DataTable.
+        $datatable = app(InvoiceDatatable::class);
+        $datatable->with(['filters' => ['source' => AppSources::RX_CONSUMER_APP->value]]);
+        $ids = app()->call([$datatable, 'query'])->pluck('id');
+
+        // Assert that only the Mobile App invoice matches.
+        $this->assertSame([$mobile->id], $ids->all());
+    }
+
+    public function test_source_filter_rejects_a_user_without_the_source_permission(): void
+    {
+        // Sign in as a user who can list invoices but cannot view the source.
+        $staff = $this->createStaffWithPermission(PermissionEnum::INVOICES_LIST->value);
+        $this->actingAs($staff, 'tenant');
+        $this->assertFalse(authHasPermission(PermissionEnum::INVOICE_APP_SOURCE->value));
+
+        // Assert that a forged source filter is rejected on the server.
+        $this->expectException(HttpException::class);
+        $datatable = app(InvoiceDatatable::class);
+        $datatable->with(['filters' => ['source' => AppSources::RX_CONSUMER_APP->value]]);
+        app()->call([$datatable, 'query'])->get();
+    }
+
+    public function test_table_response_does_not_reveal_mobile_source_without_permission(): void
+    {
+        // Create one invoice from each source and sign in without source permission.
+        $mobile = Invoice::factory()->create(['pharmacy_id' => $this->pharmacy->id, 'source' => AppSources::RX_CONSUMER_APP->value]);
+        $desktop = Invoice::factory()->create(['pharmacy_id' => $this->pharmacy->id, 'source' => AppSources::RX_DESKTOP_APP->value]);
+        $staff = $this->createStaffWithPermission(PermissionEnum::INVOICES_LIST->value);
+        $this->actingAs($staff, 'tenant');
+        $this->assertFalse(authHasPermission(PermissionEnum::INVOICE_APP_SOURCE->value));
+
+        // Read the actual DataTable response.
+        $rows = collect($this->fetch()['rows'])->keyBy('id');
+
+        // Assert that neither the raw association nor a separate status column reveals the source.
+        $this->assertArrayNotHasKey('source', $rows[$mobile->id]);
+        $this->assertArrayNotHasKey('landlord_order_request_id', $rows[$mobile->id]);
+        $this->assertArrayNotHasKey('customer_order_status', $rows[$mobile->id]);
+        $this->assertArrayNotHasKey('customer_order_status', $rows[$desktop->id]);
+    }
+
+    public function test_order_statement_preserves_its_existing_source_and_does_not_load_order_request(): void
+    {
+        // Create a Mobile App invoice and sign in without the source permission.
+        $invoice = Invoice::factory()->create(['pharmacy_id' => $this->pharmacy->id, 'source' => AppSources::RX_CONSUMER_APP->value]);
+        $staff = $this->createStaffWithPermission(PermissionEnum::INVOICES_LIST->value);
+        $this->actingAs($staff, 'tenant');
+        $this->assertFalse(authHasPermission(PermissionEnum::INVOICE_APP_SOURCE->value));
+
+        // Read the order statement's DataTable response.
+        $datatable = app(OrderStatementReportDatatable::class);
+        $datatable->with(['filters' => []]);
+        $query = app()->call([$datatable, 'query']);
+        $payload = app()->call([$datatable, 'dataTable'], compact('query'))->toJson()->getData(true);
+        $row = collect($payload['data'])->firstWhere('id', $invoice->id);
+
+        // Assert that the report retains its existing source field and does not load the landlord request.
+        $this->assertNotNull($row);
+        $this->assertSame(AppSources::RX_CONSUMER_APP->value, (int) $row['source']);
+        $this->assertArrayNotHasKey('customer_order_request', $row);
+    }
 }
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

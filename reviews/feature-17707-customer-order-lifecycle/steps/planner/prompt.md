You decide how to split the review of a pull request among reviewers. Each reviewer is a separate agent; starting one
costs about 28k tokens before it reads any code, and 80k to 125k when the repo's rules are loaded. Many tiny slices
cost more than one reviewer reading it all.

## Rules

- One reviewer for a small or single-purpose PR. This is the normal answer.
- Split only when the PR holds separate pieces (two separate flows, several independent fixes) and each piece is
  worth a reviewer's startup cost on its own.
- At most 4 slices.
- Every changed file goes in exactly one slice, changed `.md` and spec files and test files included: they are under
  review too. A doc or spec goes with the code it describes.
- Tests travel with the code they test. A file shared by two pieces goes
  to the slice of its heaviest user; the other reviewer may still read it.
- Give each slice a short plain name a person would understand ("payments flow", "pharmacy sign-up fix"), never a
  number or a code.
- `model` is "sonnet" for normal review. Use "opus" only for a slice that is mostly money, permission or
  landlord-tenant sync logic. A separate deep check on Opus already covers every money, permission, sync and migration
  change, so "sonnet" is almost always right.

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


## Changed files (status, lines added and removed, kinds, rule files)

| File | Status | + | - | Kinds | Rule files |
|---|---|---|---|---|---|
| app/DataTables/Tenants/POSInvoice/InvoiceDatatable.php | changed | 31 | 1 | money | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/DataTables/Tenants/Reports/OrderStatementReportDatatable.php | changed | 3 | 2 | money | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Enum/AppSources.php | changed | 1 | 0 | other | docs/rules/general.md, docs/rules/php-layers.md |
| app/Enum/InvoiceStatusEnum.php | changed | 8 | 0 | money | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Enum/PermissionEnum.php | changed | 1 | 0 | auth | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/security.md |
| app/Http/Controllers/Api/V1/Landlord/NotProductionController.php | changed | 30 | 0 | api | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/api.md |
| app/Http/Controllers/Tenants/Pos/V1/POSController.php | changed | 19 | 0 | api | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/api.md |
| app/Http/Controllers/Tenants/PosInsurance/CheckoutController.php | changed | 3 | 0 | api | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/api.md |
| app/Http/Requests/Api/V1/Landlord/NotProduction/SimulateCustomerOrderHandoverRequest.php | new | 23 | 0 | api | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/api.md, docs/rules/exemplars.md |
| app/Http/Requests/Api/V1/Pos/CreateInvoiceRequest.php | changed | 2 | 0 | money, api | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/api.md, docs/rules/transactions-locking.md |
| app/Listeners/Tenants/Invoice/SyncCustomerOrderStatus.php | new | 47 | 0 | job | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/jobs-queues.md, docs/rules/exemplars.md |
| app/Models/Tenant/Filters/Invoice/InvoicesFilter.php | changed | 8 | 0 | money, model | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/models-queries.md, docs/rules/transactions-locking.md, docs/rules/tenancy-sync.md |
| app/Models/Tenant/Invoice.php | changed | 13 | 0 | money, model | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/models-queries.md, docs/rules/transactions-locking.md, docs/rules/tenancy-sync.md |
| app/Policies/Tenants/InvoicePolicy.php | changed | 15 | 0 | money, auth | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/security.md, docs/rules/transactions-locking.md |
| app/Providers/EventServiceProvider.php | changed | 4 | 0 | other | docs/rules/general.md, docs/rules/php-layers.md |
| app/Services/Landlord/BusinessServices/Customer/Order/SimulateCustomerOrderHandoverService.php | new | 70 | 0 | service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/exemplars.md |
| app/Services/Landlord/BusinessServices/Customer/Order/SyncOrderRequestFromInvoiceService.php | new | 60 | 0 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md, docs/rules/exemplars.md |
| app/Services/Landlord/CrudServices/OrderRequestService.php | changed | 25 | 0 | service | docs/rules/general.md, docs/rules/php-layers.md |
| app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php | changed | 14 | 3 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/InvoiceByIdCollectionService.php | changed | 12 | 1 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/VisaInvoiceCollectionService.php | changed | 11 | 1 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/BusinessServices/POSInvoice/CreateInvoiceService.php | changed | 10 | 0 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/BusinessServices/POSInvoice/PublishInvoiceService.php | changed | 4 | 0 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| app/Services/Tenant/BusinessServices/POSInvoice/RejectCustomerOrderDraftService.php | new | 61 | 0 | service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/exemplars.md |
| app/Services/Tenant/CrudServices/InvoiceService.php | changed | 21 | 1 | money, service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/transactions-locking.md |
| config/permissionList.php | changed | 1 | 0 | config | docs/rules/general.md, docs/rules/jobs-queues.md |
| database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php | new | 38 | 0 | migration | docs/rules/general.md, docs/rules/schema-migrations.md |
| lang/ar/app.php | changed | 11 | 0 | view | docs/rules/general.md, docs/rules/security.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| lang/en/app.php | changed | 11 | 0 | view | docs/rules/general.md, docs/rules/security.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| resources/views/pos/components/_actions.blade.php | changed | 23 | 2 | view | docs/rules/general.md, docs/rules/security.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| resources/views/pos/components/_filters.blade.php | changed | 16 | 0 | view | docs/rules/general.md, docs/rules/security.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| routes/landlord-api.php | changed | 1 | 0 | api | docs/rules/general.md, docs/rules/api.md |
| routes/tenant.php | changed | 3 | 0 | api | docs/rules/general.md, docs/rules/api.md |
| tests/Landlord/Http/Api/V1/SimulateCustomerOrderHandoverTest.php | new | 495 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Tenant/DataTables/InvoiceDatatableTest.php | changed | 74 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Tenant/Http/CancelCustomerOrderInvoiceTest.php | new | 138 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Tenant/Http/POSDraftTest.php | changed | 86 | 0 | test | docs/rules/general.md, docs/rules/tests.md |

## What to return

One JSON object and nothing else:

```json
{"slices": [{"name": "payments flow", "files": ["app/..."], "why": "why these files belong together",
             "rule_files": ["docs/rules/transactions-locking.md"], "model": "sonnet"}]}
```

# What changed: Consumer App [17707] |  Customer order lifecycle Actions (DEV)

> **Read this first**
> PR 17225, `feature/17707-customer-order-lifecycle` into development. 37 files, +1393 -11, up to commit `5d0db287f2`.
> Order: routes table, schema, the flows (most important first), file by file, then QC checks written in screen names.
> Drafted by claude-haiku-5-5 from the diff. "(corrected)" means a reviewer or the deep check fixed the entry after reading the code.

**What the PR does:** Adds the customer order lifecycle for the consumer app. A new Rejected invoice status and a Reject customer order button cover customer drafts. A Cancelled by pharmacy status covers published customer orders. Each change reaches the landlord order request through a queued sync job after the tenant transaction commits. Publish and collect refuse a customer order that was cancelled or rejected. Three points need the owner before merge: a customer cancel never changes the tenant invoice, a paid customer order cancelled by the pharmacy reads differently on the two sides, and the new column name breaks the *_landlord_id rule. (corrected)

---

# 1. Routes and screens affected

| # | Screen | Method | URI | Severity | What changed |
|---|--------|--------|-----|----------|--------------|
| 1 | Landlord API > Non-production (QA only): simulate customer order handover | POST | `api/v1/not-production/simulate-customer-order-handover` | **High** | Added this endpoint in routes/landlord-api.php:47. It links a submitted customer order request to a draft in the pharmacy's POS, so QA can test the lifecycle before checkout ships. It writes to the tenant database. |
| 2 | POS sales list > Reject customer order button (red ban icon, tooltip "Reject customer order") | POST | `invoices/{invoice}/reject-customer-order` | **Medium** | Added a Reject customer order button for a customer draft whose order still awaits the pharmacy. (corrected) |
| 3 | POS sales list > Cancel invoice button (red cancel icon) | POST | `invoices/{invoice}/status/{status}` | **High** | Changed the cancel effect for customer orders. A published customer order (paid or unpaid) gets status Cancelled by Pharmacy as well as payment status Cancelled. Other invoices behave as before. (corrected) |
| 4 | POS sales list > Publish button on a draft (customer orders included) | POST | `invoices/{invoice}/publish` | **High** | Changed the publish path. A customer order is refused if the customer already cancelled it, and a customer draft needs the publish permission. |
| 5 | POS > Collect payment (cash or card) on a published invoice | POST | `invoices/{invoice}/collect (POS API, routes/api.php:125)` | **High** | Changed the collect path. A customer order needs the collect permission, and a cancelled customer order cannot be collected. |
| 6 | Courier > Collect all pending invoices | POST | `collect-all and collect (courier API, routes/api.php:174 and :177)` | **High** | Changed the bulk courier collection. Customer orders need the courier bulk permission. If any customer order in the batch was cancelled or rejected, the whole batch is refused and nothing is collected. (corrected) |
| 7 | POS sales list (cashier create draft and checkout) > Save or publish from the POS cart | POST | `invoices (POS API store, routes/api.php:123)` | **Medium** | Added a guard on the source field. A client cannot send source 4 (the consumer app) when creating an invoice. |

**Look at first**

- `RejectCustomerOrderDraftService.php`: It writes the landlord order request inside the tenant transaction.
- `SimulateCustomerOrderHandoverService.php`: It writes the tenant invoice and then the landlord order request with no shared transaction.

---

# 2. Schema changes

**Landlord DB, table `tenant`:** Adds a nullable ULID column landlord_order_request_id with a unique index to the invoices table in each tenant database.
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

- The column name breaks rule TN9, which asks for order_request_landlord_id.
- The migration uses Schema::connection('tenant'), which rule TN3 says a tenant migration should not do.
- The unique index allows many NULLs, so it only limits linked invoices to one order request each.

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

#### `RejectCustomerOrderDraftService.php` (new, 61 lines, corrected)
`app/Services/Tenant/BusinessServices/POSInvoice/`

- Added `handle()`: Locks the invoice first, then updates the landlord only while the order request still awaits the pharmacy. Refuses if zero rows changed.
- Added `validateBeforeReject()`: Refuses unless the invoice is a customer app draft with an order request.
- **Why:** The pharmacy declines an order before it is prepared.

#### `tenant.php` (changed, +3 -0, corrected)
`routes/`

- Adds POST invoices/{invoice}/reject-customer-order (route name tenant.invoices.reject-customer-order) inside the invoices group.
- **Why:** Exposes the reject endpoint.

## Flow 2. Pharmacy cancels a published customer order

#### `InvoiceService.php` (changed, +21 -1, corrected)
`app/Services/Tenant/CrudServices/`

- Changed `status()`: Adds the Cancelled by pharmacy status for a published customer order.
- Added `customerOrderCancelStatus()`: Returns status 5 for any published customer order whose payment status is set to Cancelled, paid or not.
- Changed `create()`: Keeps source 4 when a cashier saves a customer draft.
- Changed `getQuery()`: Drops the source filter, so only the sales list applies it.
- **Why:** A cancelled customer order must read as cancelled by the pharmacy.
- **Watch out:** A paid customer order cancelled by the pharmacy reads Cancelled by pharmacy in the POS, while the landlord order request stays Completed.
- **Watch out:** A published order the customer already cancelled also gets Cancelled by pharmacy when the pharmacy cancels it.
- **Watch out:** getQuery() now drops the source filter for every caller, so only the POS sales list can filter by source.

#### `InvoiceStatusEnum.php` (changed, +8 -0, corrected)
`app/Enum/`

- Changed `getLabel()`: Returns the label for each new status.
- **Why:** Separates the ways a customer order can end.
- **Watch out:** Cancelled by customer (4) and Cancelled by landlord (6) are never written. A customer cancel leaves the tenant invoice unchanged.
- **Watch out:** Reports filter on payment status, so a rejected draft (payment Pending) and a cancelled customer invoice (payment Cancelled) count the same way as before.

## Flow 3. Customer order status sync to the landlord

#### `SyncCustomerOrderStatus.php` (new, 47 lines, corrected)
`app/Listeners/Tenants/Invoice/`

- Added `handle()`: Returns early for non-customer invoices. Queues the sync job after commit, switching to the invoice's tenant and back.
- **Why:** The landlord order request must follow the invoice's status and payment.

#### `EventServiceProvider.php` (changed, +4 -0, corrected)
`app/Providers/`

- Registers SyncCustomerOrderStatus once on each of three events: InvoicePublished, InvoiceAmountReceived and InvoiceStatusChanged.
- **Why:** Runs the sync when an invoice is published, collected or cancelled.

#### `SyncOrderRequestFromInvoiceService.php` (new, 60 lines, corrected)
`app/Services/Landlord/BusinessServices/Customer/Order/`

- Added `handle()`: Maps the invoice state to an order request status with conditional updates, so a repeat or late job is harmless.
- **Why:** Keeps the landlord order request in step with the pharmacy invoice.
- **Watch out:** A LogicException is thrown when the order request does not point back to this invoice. The job retries 5 times, then logs the failure.
- **Watch out:** Cancel moves the order only from Awaiting pharmacy acceptance, Preparing, Ready for pickup or Out for delivery. A Completed or already cancelled order stays as it is.

#### `OrderRequestService.php` (changed, +25 -0, corrected)
`app/Services/Landlord/CrudServices/`

- Added `rejectAwaitingAcceptanceForInvoice()`: Marks one request Rejected by pharmacy only while it awaits acceptance and points at this invoice or at none.
- Added `assertInvoiceNotCancelled()`: Throws a validation error when the request is cancelled or rejected. Does nothing for non-customer invoices.
- **Why:** The tenant side needs one place to read and change the landlord state.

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

#### `CourierPendingInvoiceCollection.php` (changed, +14 -3, corrected)
`app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/`

- Changed `handle()`: Locks the pending invoices. Checks the courier bulk permission for customer orders. Throws for the whole batch if one customer order is cancelled. Marks the locked ids paid.
- **Why:** Stops a courier from collecting an order the customer cancelled.
- **Watch out:** The landlord order request is read inside the tenant transaction.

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

#### `InvoiceDatatable.php` (changed, +31 -1, corrected)
`app/DataTables/Tenants/POSInvoice/`

- Changed `dataTable()`: Adds the app_source column for permitted users. Removes the raw source, landlord_order_request_id and customer_order_request columns from the output and blacklists source for search and ordering.
- Changed `query()`: Removes `source` from the filters, loads `customerOrderRequest` (id, status, tenant_id, tenant_invoice_id), and applies the source filter through [`InvoicesFilter`](# "App\Models\Tenant\Filters\Invoice\InvoicesFilter") only when a value is sent.
- Changed `getColumns()`: Adds the app_source column for permitted users.
- **Why:** A user without the permission never sees the source value in the sales list response, and a forged source filter gets a 403.
- **Watch out:** The merged file has leftover duplicated lines around the payment type column. These are merge residue and not reviewed.
- **Watch out:** The sales list loads `customerOrderRequest` from the landlord database on every page, one extra query per page.
- **Watch out:** `InvoiceService::getQuery()` now drops `source` itself, so every other caller of the invoice list ignores a source filter. Only this data table applies it.

#### `OrderStatementReportDatatable.php` (changed, +3 -2)
`app/DataTables/Tenants/Reports/`

- Changed `query()`: Builds the query from the service and keeps the pharmacy filter.
- **Why:** The report must keep its existing source field and must not load the landlord order request.
- **Watch out:** Its test checks the source field but not that the order request is absent in every case.

#### `InvoicesFilter.php` (changed, +8 -0)
`app/Models/Tenant/Filters/Invoice/`

- Added `source()`: Returns 403 for users without the permission. Otherwise filters invoices by source.
- **Why:** Lets a permitted user filter the list by order source.

#### `Invoice.php` (changed, +13 -0, corrected)
`app/Models/Tenant/`

- Added `customerOrderRequest()`: BelongsTo the landlord OrderRequest through landlord_order_request_id. It loads in a separate landlord query, not a cross-database join.
- Added `isPublished()`: True when the status is Published (2).
- **Why:** Used by the sales list buttons and by the cancel rule.
- **Watch out:** The POS sales list loads the order request with one landlord query per page.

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

#### `NotProductionController.php` (changed, +30 -0, corrected)
`app/Http/Controllers/Api/V1/Landlord/`

- Added `simulateCustomerOrderHandover()`: Validation errors return 422. Other errors return 400.
- **Why:** QA needs to link a customer order to a POS draft before checkout ships.

#### `SimulateCustomerOrderHandoverRequest.php` (new, 23 lines)
`app/Http/Requests/Api/V1/Landlord/NotProduction/`

- Validates the two ulid ids for the handover endpoint.
- **Why:** Keeps bad ids out of the service.

#### `SimulateCustomerOrderHandoverService.php` (new, 70 lines, corrected)
`app/Services/Landlord/BusinessServices/Customer/Order/`

- Added `handle()`: Loads the order request and the draft, validates them, writes the link on the invoice (inside the tenant), then on the order request.
- Added `validateBeforeLink()`: Refuses unless the request awaits the pharmacy, the draft belongs to that pharmacy, and neither side is linked to something else.
- **Why:** Stands in for checkout's handover until it ships.
- **Watch out:** The two writes share no transaction. Calling the endpoint again with the same pair finishes a half-done link.

#### `landlord-api.php` (changed, +1 -0, corrected)
`routes/`

- Adds the QA handover route to the not-production group. Its controller refuses every call in production.
- **Why:** Exposes the handover endpoint.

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

- [ ] **Reject button hidden for a published order**
  - **Setup:** A customer order that is already published.
  - **Do:** Open the POS sales list.
  - **Expect:** No Reject customer order button on that row.

## POS sales list > Cancel invoice button (red cancel icon)

- [ ] **Cancel an unpaid customer order**
  - **Setup:** A published home-delivery customer order, still unpaid. The customer app shows Preparing.
  - **Do:** Click Cancel invoice on that row and confirm.
  - **Expect:** The row shows Cancelled by Pharmacy and payment Cancelled. The stock comes back. The customer app shows Cancelled by pharmacy.
- [ ] **Cancel a paid customer order**
  - **Setup:** A published, paid customer order. The customer app shows Completed.
  - **Do:** Click Cancel invoice on that row and confirm.
  - **Expect:** The POS row and the customer app show the same outcome. Today the row shows Cancelled by Pharmacy while the app still shows Completed.
- [ ] **Normal invoice cancel unchanged**
  - **Setup:** A published, paid cashier invoice with no customer order.
  - **Do:** Click Cancel invoice on that row and confirm.
  - **Expect:** The row keeps status Published with payment status Cancelled, as before. The stock comes back.

## POS sales list > Publish button on a draft (customer orders included)

- [ ] **Publish a normal draft**
  - **Setup:** A cashier draft with no customer order.
  - **Do:** Click the Publish button and confirm.
  - **Expect:** The draft becomes Published, as before.

## POS > Collect payment (cash or card) on a published invoice

- [ ] **Collect a customer order without the collect permission**
  - **Setup:** A published, unpaid customer order. A staff user with the list permission but without the collect permission.
  - **Do:** Try to collect the invoice from the POS sales list.
  - **Expect:** The collection is refused. The invoice stays Pending.

## Courier > Collect all pending invoices

- [ ] **Courier bulk collect without the permission**
  - **Setup:** A courier with a pending customer order delivery. A user without the Collect all invoices for courier permission.
  - **Do:** Press Collect all for that courier as that user.
  - **Expect:** The collection is refused and the invoice stays Pending.
- [ ] **Courier bulk collect with an order the customer cancelled**
  - **Setup:** A courier with three pending deliveries. One is a customer order that the customer cancelled in the app while it showed Preparing.
  - **Do:** Press Collect all for that courier.
  - **Expect:** Today the whole collection is refused with 'This customer order is cancelled or unavailable.' and all three stay Pending. Record the result for the owner.

## POS sales list (cashier create draft and checkout) > Save or publish from the POS cart

- [ ] **Create an invoice with the consumer source**
  - **Setup:** A cashier with a POS cart.
  - **Do:** Send a create request with source set to 4.
  - **Expect:** The request is refused as invalid. No invoice is created.

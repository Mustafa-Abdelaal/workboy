# What changed: Consumer App [17705] |  Customer pharmacy stock validation (STG)

> **Read this first.** The map of PR 17173 (pivot/stg/17705-customer-pharmacy-stock-validation into staging): 15 files, 1349 lines added and 102 removed, up to commit `b2d51d3b65`.
> Drafted by claude-haiku-5-5 from the diff. Entries marked *corrected* were fixed by a reviewer or the deep check after reading the code.

## What this PR does

Adding an order request item, or raising its quantity, is refused when no pharmacy that can fill it at that quantity is available (the selected pharmacy, or any serving pharmacy if none is selected). The customer's pharmacy list keeps only pharmacies that fill at least one line of the open request, and each shows how many lines it fills and which it misses. The earlier open finding about the missing items' product id is fixed. One list-versus-checkout inconsistency for soft-deleted Items is open. *(corrected)*

## Top things to look at

- `PharmacyStockAvailabilityService.php`: fillableItemsByPharmacy() swallows errors, so an unreachable tenant looks like no stock.
- `StocksPharmacyItems.php`: Stock fixtures are written to the shared test tenant and rely on rollback.

## Files, by layer

### Resources

#### `PharmacyResource.php` · changed · +25 / -0 lines
`app/Http/Resources/Landlord/Api/V1/`

Turns a landlord pharmacy into the JSON the app reads. It adds a `stock` block only when the customer pharmacy list has loaded the pharmacy's available and missing lines, so the general pharmacy list gets no change.

- `toArray()`: builds the pharmacy JSON and adds `stock` when the stock relations are loaded
- `stock()`: counts the lines the pharmacy fills and lists the missing lines with their id, product id and name

**Why:** So the customer can see, for each pharmacy, how many requested lines it can fill and which lines it cannot.

**Watch out:**

- When a product row is gone, a missing line's name falls back to the product's masterfile id, a long internal code, so the customer would see that code as the product name.
- The `stock` block relies on the list service loading both `availableItems` and `missingItems`. A caller that loads only one gets an error, not a missing block.

### Services

#### `CalculateOrderRequestCheckoutService.php` · changed · +4 / -32 lines *(corrected)*
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

Prices a customer's order request at checkout and blocks submission when a line can't be filled. It now gets the pharmacy's stock rows and the fill rule from `PharmacyStockAvailabilityService`, and its private `availableItems()` is gone. Prices and totals don't change: `pharmacyPrices()` returns the same `PharmacyItem` rows keyed by landlord item id, and `consumer_price` is still the unit price.

- handle(): prices the request and blocks submission when a line can't be filled by the selected pharmacy
- loadAvailability(): re-reads which lines the selected pharmacy can fill for an open request
- pharmacyPrices(): reads one pharmacy's stock rows through the new stock service, the same rows and columns as before plus pharmacy_id

**Why:** Both `handle()` and `loadAvailability()` drop soft-deleted products before the rule runs, so the rule's new soft-delete check changes nothing at checkout.

#### `CreateOrderRequestItemService.php` · changed · +25 / -0 lines *(corrected)*
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

Adds a line to the customer's open order request, or creates the request with that line. A new `validateStock()` step refuses a new line, or a quantity above the saved one, when the selected pharmacy (or, with none selected, every serving pharmacy) can't fill it. It runs after the address, card and coverage checks and before the order request lock.

- handle(): adds the line after the address, card, product and coverage checks
- validateStock(): refuses a new line, or a higher quantity than saved, that the selected pharmacy or any serving pharmacy can't fill

**Why:** Stops a customer from saving a line that would only fail later at submit.

**Watch out:**

- Stock is read before the lock, so it can drop between this check and the save; submit's own check is the final one, as the doc says.

#### `PharmacyStockAvailabilityService.php` · new · 162 lines *(corrected)*
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

New service and the only place that decides whether a pharmacy can fill an order request line. It reads stock from each tenant's `pharmacy_items` and applies the fill rule. The list, the item writes and checkout all call it, so they can't drift apart.

- pharmacyItems(): reads the stock rows of several pharmacies of one tenant in one query, grouped by tenant pharmacy id and keyed by landlord item id
- availableItems(): keeps the lines one pharmacy can fill: the product is live, its item exists and is active, not stopped, priced above zero, and its stock in large units covers the quantity
- fillableItemsByPharmacy(): visits one tenant, checks that it supports the insurance company, and returns each pharmacy's fillable lines; returns null if the tenant doesn't support it or can't be reached
- handle(): answers yes or no for one product and quantity by walking the serving tenants one at a time and stopping at the first that can fill it

**Why:** The list, the item writes and checkout must agree on what 'can fill' means, or a pharmacy shown to the customer would fail at submit.

**Watch out:**

- fillableItemsByPharmacy() catches every Throwable, logs it with the tenant id and returns null, so a tenant database outage, or a bug inside the rule, looks to the customer exactly like an out-of-stock product.
- A refusal visits every serving tenant: one database switch, one insurance check and one stock query each. The TODO in handle() marks the cap or cache still to be decided.

#### `UpdateOrderRequestItemService.php` · changed · +24 / -0 lines
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

Changes the quantity of a line in the open order request. A new `validateStock()` step refuses a raise that the pharmacy can't fill. Lowering or keeping a quantity is never refused, and a request that isn't open is left to the existing 404.

- `handle()`: changes the line quantity under the lock, after the stock check
- `validateStock()`: refuses a quantity above the saved one that the selected pharmacy, or any serving pharmacy, can't fill

**Why:** Stops a customer from raising a line past what the pharmacy holds.

**Watch out:**

- The saved quantity used in the 'raise only' comparison is read before the lock, so it can be stale if the same line changes at the same moment.

#### `ListServingPharmaciesForCustomerService.php` · changed · +46 / -40 lines *(corrected)*
`app/Services/Landlord/BusinessServices/Customer/Pharmacy/`

Builds one page of the customer's pharmacy list. It scans serving pharmacies until the page is full and keeps a pharmacy only if its tenant supports the insurance company and, when the open request has lines, the pharmacy can fill at least one. Each tenant is visited once per request, and that visit reads stock for all of the tenant's serving pharmacies.

- handle(): returns one cursor page of pharmacies and attaches the available and missing lines to each one when the request has lines
- requestProducts(): loads the request's products keyed by masterfile id, deleted ones included so a missing line keeps its name, with each product's Item loaded the same way the item writes load the request's existing lines

**Why:** So the list only offers pharmacies that can fill something in the customer's request.

**Watch out:**

- A pharmacy whose tenant failed is dropped from the page through `?? []`, so to the customer an unreachable tenant looks the same as no stock.

### Tests

#### `CustomerOrderRequestTest.php` · changed · +381 / -28 lines
`tests/Landlord/Http/Api/V1/`

SetUp() now creates a background pharmacy that holds every covered product, so the existing item-write tests pass the new check. New tests cover the quantity limit (2.5 large units accepted, 2.51 refused), the order of coverage and stock checks, and the English and Arabic messages.

- `setUp()`: creates the background pharmacy that the other tests rely on for stock
- `test_add_item_accepts_a_quantity_up_to_the_stock_in_large_units_and_refuses_above_it()`: checks the boundary at 2.5 and 2.51 large units
- `test_add_item_checks_coverage_before_stock_and_names_the_product_that_is_out_of_stock_in_both_languages()`: checks that an uncovered product is refused for coverage before stock is read

**Why:** Shows that the stock rule is enforced on the real add and quantity paths.

**Watch out:**

- Many older tests now depend on a stock fixture in the shared tenant database. If that fixture is missing, or its rollback fails, those tests fail or leak state.

#### `CustomerPharmacyListTest.php` · changed · +54 / -0 lines
`tests/Landlord/Http/Api/V1/`

Adds two tests. One checks that the list returns an empty last page and logs the tenant id when the tenant database can't be reached. The other checks that an add is refused as out of stock, with the same log.

**Why:** Shows that an unreachable tenant does not turn into a 500 error.

**Watch out:**

- Log::spy() replaces the logger for the whole test, so the assertions can't see other log lines written in that test.

#### `CustomerPharmacyStockTest.php` · new · 369 lines
`tests/Landlord/Http/Api/V1/`

New test file for the stock rule. It covers the stock block on each pharmacy, dropping pharmacies that fill no line, and the add and checkout paths agreeing on the same pharmacy.

**Why:** The main proof that the list and the writes apply one rule.

**Watch out:**

- Stock rows are written into the shared test tenant and rely on the open transaction to roll them back. A committed write would leak stock into later tests, which CLAUDE.md treats as a stop-and-escalate case. The fixture helper asserts that a transaction is open, which guards this.

#### `CreatesOrderRequests.php` · changed · +49 / -0 lines
`tests/Landlord/Traits/`

Adds three helpers: one creates a global product priced 50 with a set number of small units per large unit, one covers a product for the request's insurance company, and one adds a line to a request.

- `createCatalogProduct()`: creates a priced product with English and Arabic names
- `coverProductFor()`: puts the product in a contracted category that the request's insurance company covers
- `addOrderRequestLine()`: adds a line to a request at a fixed unit price of 50

**Why:** Shared setup so the stock tests read clearly.

**Watch out:**

- addOrderRequestLine() writes a fixed unit price of 50 rather than the product's own price, so any test asserting totals must use that number.

#### `SetsUpCustomerPharmacyPool.php` · changed · +5 / -2 lines
`tests/Landlord/Traits/`

SetUpCustomerPharmacyPool() can now reuse an existing tenant row, so the pharmacy pool can sit on the shared test tenant. Without this, a second tenant row would need a second database name, and that name is unique.

- `setUpCustomerPharmacyPool()`: builds the tenant, template tenant and pool pharmacies, reusing a given tenant when one is passed

**Why:** The stock fixtures must live in the test tenant's rolled-back database.

**Watch out:**

- The pool's pharmacies now point at the shared test tenant database. A test that passes a tenant must not also create another tenant on the same database.

#### `StocksPharmacyItems.php` · new · 114 lines
`tests/Landlord/Traits/`

New trait that writes pharmacy stock and links landlord pharmacies to tenant pharmacies for the tests. It also counts the queries that read the pharmacy_items table.

- `stockPharmacyItem()`: creates an active, on-sale pharmacy item with a given stock in small units
- `changePharmacyItemStock()`: changes the stock of an existing pharmacy item, as a sale or purchase would
- `linkTenantPharmacy()`: creates the tenant's own pharmacy and points the landlord pharmacy at it
- `countPharmacyItemQueries()`: runs a callback and counts the pharmacy_items queries it sends to the tenant connection
- `runInTenant()`: runs a callback inside a tenant and checks a transaction is open first

**Why:** Keeps the stock fixtures in one place, and lets tests check how many tenant visits happen.

**Watch out:**

- countPharmacyItemQueries() adds a database listener that can't be removed, so it keeps counting for the rest of that test.
- runInTenant() resets the default connection to landlord when no tenant was current before.

### Other

#### `customer-pharmacy-stock-validation.md` · new · 87 lines *(corrected)*
`docs/feature/`

Design doc for story 17705. It sets out the fill rule, the list filter, the item-write refusals, what is out of scope, and the file list.

**Why:** Records the decisions so the next reviewer can see why the rule is shaped this way.

**Watch out:**

- It accepts the cost of walking every tenant on a refusal while an area has only a few tenants. That's a decision for the owner, and no test covers it.

#### `app.php` · changed · +2 / -0 lines
`lang/ar/`

Adds two Arabic messages: one for a line that no serving pharmacy can fill at that quantity, and one for a line that the selected pharmacy can't fill at that quantity.

**Why:** So the refusal shows in Arabic as well as English.

#### `app.php` · changed · +2 / -0 lines
`lang/en/`

Adds the same two English messages: one for no serving pharmacy, one for the selected pharmacy. Both name the product and say 'in this quantity'.

**Why:** The English side of the refusal messages.

## Routes and screens affected

| Route or screen | Risk |
|---|---|
| GET /api/v1/customer/pharmacies (Customer app > Pharmacies list) | medium |
| POST /api/v1/customer/order-requests/items (Customer app > Add item to cart) | medium |
| PATCH /api/v1/customer/order-requests/items/{item} (Customer app > Change item quantity) | medium |

### GET /api/v1/customer/pharmacies (Customer app > Pharmacies list)

**What changed:** The list keeps only pharmacies that can fill at least one line of the open request, and each shows a stock block with its fillable count and missing lines. With no lines in the request, the list is unchanged. A pharmacy whose tenant can't be reached disappears, and a request that nothing can fill returns an empty page, not an error.

**Risk: medium.** A wrong filter hides pharmacies that could fill the order, or shows ones that can't, and the customer only finds out at submit.

**QC should test:**

1. Setup: an open request with 2 Panadol 500. One serving pharmacy holds 50 small units, which is 2.5 large units at 20 per large unit. Action: GET the list. Expect that pharmacy with stock.available_items_count 1, requested_items_count 1 and missing_items empty.
2. Setup: two serving pharmacies. One holds the product and the other has no pharmacy item for it. Action: GET the list. Expect only the one that holds it.
3. Setup: a serving tenant's database can't be reached. Action: GET the list. Expect 200 with an empty data array, and the tenant id in the error log.
4. Setup: an open request with no lines. Action: GET the list. Expect the same pharmacies as before, and no stock key on any pharmacy.

### POST /api/v1/customer/order-requests/items (Customer app > Add item to cart)

**What changed:** Adding a product is refused with a 422 on quantity when no pharmacy can fill it at that quantity. When a pharmacy is selected, only that pharmacy counts. Worked example: a pharmacy holds 50 small units of Panadol 500, and 20 small units make one large unit, so 2.5 large units are in stock. A quantity of 2.5 is saved at a unit price of 50, a subtotal of 125. A quantity of 2.51 is refused.

**Risk: medium.** A line saved for a pharmacy that can't fill it fails later at submit, and a customer with no other pharmacy is stuck with it.

**QC should test:**

1. Setup: Panadol 500 with 50 small units at the only serving pharmacy. Action: POST quantity 2.51. Expect a 422 on quantity with the 'any pharmacy' message, and no line saved.
2. Setup: same stock. Action: POST quantity 2.5. Expect a 201, line quantity 2.5, subtotal 125.
3. Setup: an open request with a selected pharmacy that holds none of the product, while another serving pharmacy holds it. Action: POST the product. Expect a 422 with the 'selected pharmacy' message.
4. Setup: the product's tenant database can't be reached. Action: POST the product. Expect a 422 out-of-stock message, not a 500, and the error in the log.

### PATCH /api/v1/customer/order-requests/items/{item} (Customer app > Change item quantity)

**What changed:** Raising a line's quantity is refused when the pharmacy can't fill the higher quantity. Lowering or keeping the quantity is never refused. A request that isn't open still returns 404.

**Risk: medium.** A raise that passes the check but fails at submit wastes the customer's time, and a refused lowering would trap them with a line they can't reduce.

**QC should test:**

1. Setup: a line of 2 Panadol 500, with stock that covers 2.5 large units. Action: PATCH quantity 2.6. Expect a 422 on quantity.
2. Setup: the same line. Action: PATCH quantity 1. Expect a 200 and the line at quantity 1.
3. Setup: a submitted request with one line. Action: PATCH quantity 5. Expect a 404.

The diff of 2 large file(s) was cut short for the draft: `tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php`, `tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php`.

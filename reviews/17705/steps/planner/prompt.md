You decide how to split the review of a pull request among reviewers. Each reviewer is a separate agent; starting one
costs about 28k tokens before it reads any code, and 80k to 125k when the repo's rules are loaded. Many tiny slices
cost more than one reviewer reading it all.

## Rules

- One reviewer for a small or single-purpose PR. This is the normal answer.
- Split only when the PR holds separate pieces (two separate flows, several independent fixes) and each piece is
  worth a reviewer's startup cost on its own.
- At most 4 slices.
- Every changed file goes in exactly one slice. Tests travel with the code they test. A file shared by two pieces goes
  to the slice of its heaviest user; the other reviewer may still read it.
- Give each slice a short plain name a person would understand ("payments flow", "pharmacy sign-up fix"), never a
  number or a code.
- `model` is "sonnet" for normal review. Use "opus" only for a slice that is mostly money, permission or
  landlord-tenant sync logic. A separate deep check on Opus already covers every money, permission, sync and migration
  change, so "sonnet" is almost always right.

## The pull request and what it was asked to do

PR 17173: Consumer App [17705] |  Customer pharmacy stock validation (STG) (pivot/stg/17705-customer-pharmacy-stock-validation into staging, by Ahmed Bakr)

PR description:
Adding or raising an order request line is refused when no pharmacy serving the request area can fill it. The customer pharmacy list drops pharmacies that fill no line and shows each one's available and missing items. Design: docs/feature/customer-pharmacy-stock-validation.md.

Work item 17705 (User Story): Customer App | Validate Stock Availability and display it in the Pharmacies list
Description:
As a Customer App user,
I want to view product availability across pharmacies and have stock validated in my cart,
so that I can select a pharmacy with available stock and avoid placing orders for unavailable or insufficient quantities.
Acceptance criteria:
Problem Statement
Customers need to see accurate product availability before placing an order. The Customer App should retrieve pharmacy stock information, display product availability in the pharmacy listing, and validate stock quantities when customers add items to their cart or proceed with an order to prevent ordering unavailable products.

Acceptance Criteria
1. Pharmacy Stock Retrieval and Validation
- Retrieve the latest stock information for each pharmacy from the pharmacy's stock data.

- Consider only pharmacies that have a linked Pharmacy Item with available stock when determining product availability.

- Exclude pharmacies without a linked Pharmacy Item or without available stock from the available pharmacy results.

- Ensure stock validation is based on the actual available quantity, not just the existence of a Pharmacy Item.

2. Stock Availability on Pharmacy List
- Display product availability for each pharmacy in the Customer App pharmacy listing.

- Show availability based on the pharmacy's actual stock.

3. Cart Stock Validation
- Validate stock when the customer adds a product to the cart.

- If the requested quantity exceeds the available stock, prevent the customer from proceeding with the unavailable quantity and display a clear message.

- Handle products that become out of stock after being added to the cart, allowing the customer to update or remove the affected items.

4. Localization and Validation
- Support Arabic and English for availability labels, stock validation messages, and error notifications.

- Test scenarios covering available stock, insufficient stock, out-of-stock products, and products without a linked Pharmacy Item.

- Ensure stock availability is consistent between the pharmacy listing, cart, and order placement.

The owner's spec and what to look at:
So update the changes doc and check the current comments on the PR as author should have fixed them, check them to see what's fixed and what's still open then review the new changes to make sure they don't cause any new issues, and ofc check if something from the original review is still open

## The change map

# What changed: Consumer App [17705] |  Customer pharmacy stock validation (STG)

> **Read this first.** The map of PR 17173 (pivot/stg/17705-customer-pharmacy-stock-validation into staging): 15 files, 1349 lines added and 102 removed, up to commit `b2d51d3b65`.
> Drafted by claude-haiku-5-5 from the diff. Entries marked *corrected* were fixed by a reviewer or the deep check after reading the code.

## What this PR does

Adding an order request item, or raising its quantity, is now refused when no pharmacy that can fill it at that quantity is available (the selected pharmacy, or any serving pharmacy if none is selected). The customer's pharmacy list keeps only pharmacies that fill at least one line of the open request, and each shows how many lines it fills and which it misses. This map is built from the diff alone; I did not read the PR comment threads or the original review.

## Top things to look at

- `PharmacyStockAvailabilityService.php`: fillableItemsByPharmacy() swallows errors, so an unreachable tenant looks like no stock.
- `ListServingPharmaciesForCustomerService.php`: requestProducts() reads Item rows without the soft-delete filter.
- `CalculateOrderRequestCheckoutService.php`: Checkout now also treats soft-deleted products as unfillable, which the doc says is not a change.
- `CreateOrderRequestItemService.php`: With no default address and no open request, the location is empty and every add is refused.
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

#### `CalculateOrderRequestCheckoutService.php` · changed · +4 / -32 lines
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

Prices a customer's order request at checkout and blocks submission when a line can't be filled. The fill rule moved out to the new stock service, and this class now calls it. Its private `availableItems()` method was removed.

- `handle()`: prices the request and blocks submission when a line can't be filled by the selected pharmacy
- `loadAvailability()`: re-reads which lines each pharmacy can fill for an open request
- `pharmacyPrices()`: reads one pharmacy's stock through the new stock service
- `availableItems() (removed)`: used to hold the fill rule before it moved to the new stock service

**Why:** One fill rule for the list, the item writes and checkout, so a pharmacy shown as able to fill a line also passes checkout.

**Watch out:**

- The moved rule also treats a soft-deleted product as unfillable. The doc says checkout has no behavior change, which only holds if `availableCatalogItems()` already drops soft-deleted products before `availableItems()` runs. I did not confirm the call order.

#### `CreateOrderRequestItemService.php` · changed · +25 / -0 lines
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

Adds a line to the customer's open order request, or creates the request with that line. A new `validateStock()` step refuses the line when no pharmacy can fill it at that quantity. It runs before the order request lock is taken, so no tenant database is read while the lock is held.

- `handle()`: adds the line after the product and coverage checks
- `validateStock()`: refuses a new line, or a higher quantity than saved, that the selected pharmacy or any serving pharmacy can't fill

**Why:** Stops a customer from saving a line that would only fail later at submit.

**Watch out:**

- When there is no open request yet and no default address, the location passed to the check is an empty string, so every add is refused with the 'any pharmacy' message. I did not confirm that an earlier step already requires an address.
- Stock is read before the lock, so it can drop between this check and the save. Submit's own check is the final one, as the doc says.

#### `PharmacyStockAvailabilityService.php` · new · 162 lines
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

New service and the only place that decides whether a pharmacy can fill an order request line. It reads stock from each tenant and applies the fill rule. The list, the item writes and checkout all call it, so they cannot drift apart.

- `pharmacyItems()`: reads the stock rows of several pharmacies of one tenant in one query, grouped by pharmacy
- `availableItems()`: keeps the lines one pharmacy can fill: the item exists and is active, not stopped, priced above zero, and its stock in large units covers the quantity
- `fillableItemsByPharmacy()`: visits one tenant, checks that it supports the insurance company, and returns each pharmacy's fillable lines; returns null if the tenant can't be used
- `handle()`: answers yes or no for one product and quantity by walking the serving tenants one at a time and stopping at the first that can fill it

**Why:** The list, the item writes and checkout must agree on what 'can fill' means, or a pharmacy shown to the customer would fail at submit.

**Watch out:**

- fillableItemsByPharmacy() catches every error, logs it and returns null. Its callers then treat the tenant as holding no stock, so a database outage looks exactly like an out-of-stock product to the customer.
- A refusal visits every serving tenant: one database switch, one insurance check and one stock query each. The TODO in handle() marks the cap or cache still to be decided.
- The `item` relation is read inside the tenant switch (`$products->pluck('item.id')`). If it is not loaded before the switch, it loads during the switch.

#### `UpdateOrderRequestItemService.php` · changed · +24 / -0 lines
`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`

Changes the quantity of a line in the open order request. A new `validateStock()` step refuses a raise that the pharmacy can't fill. Lowering or keeping a quantity is never refused, and a request that isn't open is left to the existing 404.

- `handle()`: changes the line quantity under the lock, after the stock check
- `validateStock()`: refuses a quantity above the saved one that the selected pharmacy, or any serving pharmacy, can't fill

**Why:** Stops a customer from raising a line past what the pharmacy holds.

**Watch out:**

- The saved quantity used in the 'raise only' comparison is read before the lock, so it can be stale if the same line changes at the same moment.

#### `ListServingPharmaciesForCustomerService.php` · changed · +46 / -40 lines
`app/Services/Landlord/BusinessServices/Customer/Pharmacy/`

Builds one page of the customer's pharmacy list. Serving pharmacies are scanned until the page is full. A pharmacy is kept only if its tenant supports the insurance company and, when the open request has lines, it can fill at least one. Each tenant is visited once per request, and stock for all its serving pharmacies is read in that visit. Its insurance and tenant constructor dependencies moved to the stock service.

- `handle()`: returns one cursor page of pharmacies and attaches the available and missing lines to each one when the request has lines
- `requestProducts()`: loads the request's products keyed by masterfile id, including deleted ones so a missing line keeps its name, with each product's Item row read without the soft-delete filter

**Why:** So the list only offers pharmacies that can fill something in the customer's request.

**Watch out:**

- requestProducts() reads Item rows without the soft-delete filter. The item writes may read them with it. If so, a soft-deleted Item is fillable in the list but refused when added. I did not check the item-write relations.
- A pharmacy whose tenant failed is dropped from the page through `?? []`. Its absence looks the same as having no stock.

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

#### `customer-pharmacy-stock-validation.md` · new · 87 lines
`docs/feature/`

Design doc for story 17705. It sets out the fill rule, the list filter, the item-write refusals, what is out of scope, and the file list.

**Why:** Records the decisions so the next reviewer can see why the rule is shaped this way.

**Watch out:**

- It says checkout has no behavior change. That stops being true if the soft-deleted product rule in availableItems() stays.
- It accepts the walk cost for a handful of tenants. That is a decision for the owner, and it is not tested.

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


## Changed files (status, lines added and removed, kinds, rule files)

| File | Status | + | - | Kinds | Rule files |
|---|---|---|---|---|---|
| app/Http/Resources/Landlord/Api/V1/PharmacyResource.php | changed | 25 | 0 | api | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/api.md |
| app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php | changed | 4 | 32 | service | docs/rules/general.md, docs/rules/php-layers.md |
| app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php | changed | 25 | 0 | service | docs/rules/general.md, docs/rules/php-layers.md |
| app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php | new | 162 | 0 | service | docs/rules/general.md, docs/rules/php-layers.md, docs/rules/exemplars.md |
| app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php | changed | 24 | 0 | service | docs/rules/general.md, docs/rules/php-layers.md |
| app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php | changed | 46 | 40 | service | docs/rules/general.md, docs/rules/php-layers.md |
| docs/feature/customer-pharmacy-stock-validation.md | new | 87 | 0 | other | docs/rules/general.md |
| lang/ar/app.php | changed | 2 | 0 | view | docs/rules/general.md, docs/rules/security.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| lang/en/app.php | changed | 2 | 0 | view | docs/rules/general.md, docs/rules/security.md, docs/rules/frontend-blade-livewire.md, docs/rules/frontend-react.md |
| tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php | changed | 381 | 28 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Http/Api/V1/CustomerPharmacyListTest.php | changed | 54 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php | new | 369 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Traits/CreatesOrderRequests.php | changed | 49 | 0 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Traits/SetsUpCustomerPharmacyPool.php | changed | 5 | 2 | test | docs/rules/general.md, docs/rules/tests.md |
| tests/Landlord/Traits/StocksPharmacyItems.php | new | 114 | 0 | test | docs/rules/general.md, docs/rules/tests.md |

## What to return

One JSON object and nothing else:

```json
{"slices": [{"name": "payments flow", "files": ["app/..."], "why": "why these files belong together",
             "rule_files": ["docs/rules/transactions-locking.md"], "model": "sonnet"}]}
```

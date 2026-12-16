You are the deep check of a pull request review. Other reviewers have read the change; your job is the part where
mistakes cost the most: every changed place in code that touches money, permissions, landlord-tenant sync or
migrations, every spot a reviewer flagged, and every Critical or Major finding, which you confirm, downgrade or
reject.

You may read anything in the worktree (the current directory) and run read-only git commands. You may not change any
file. The change is `git diff 7663c9618fd3110dcadb9e2689c110d528292087...b2d51d3b65ed7e7e75670256fdb1500448cc0891`.

## How to write (every sentence you write is read by the owner)

The owner usually has not read the code. Every line you write must make sense without looking anything up.

- Talk like a normal person. Plain words, full sentences. No filler ("delve", "crucial", "robust", "not just X but Y").
- Never use a bare reference. No chunk numbers, no internal stage or step names, no bare comment-thread ids, no
  labels the reader cannot look up. Rule codes from the repo's rules folder (like `TX3`) are fine: they can be looked up.
- Explain any name you make up, the first time you use it, in one plain sentence.
- Give full context for code: which class and method, what that class and method are responsible for, what the
  specific part does, and why it is wrong. Quote the line when that helps.
- Use the repo's own domain words (from its glossary, CONTEXT.md and code), never a generic synonym.
- When money is involved, give a worked example with real numbers.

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


## Rule files (read the ones that match the places you check)

- `docs/rules/exemplars.md`
- `docs/rules/general.md`
- `docs/rules/php-layers.md`

## Changed places in money, permission, sync and migration code (check every one, flagged or not)

- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php:19-20` (high risk)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php:29-30` (high risk)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php:43-44` (high risk)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php:51-51` (high risk)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php:112-112` (high risk, money)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php:222-222` (high risk, money)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php:250-250` (high risk, money)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php:260-261` (high risk, money)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php:183-205` (money)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php:1-162` (high risk, money)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php:122-143` (money)
- `app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php:18-18` (money)
- `app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php:27-27` (money)
- `app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php:34-35` (money)
- `app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php:78-78` (money)
- `app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php:83-86` (money)
- `app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php:139-145` (money)
- `app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php:156-158` (money)
- `docs/feature/customer-pharmacy-stock-validation.md:1-87` (money)

## Spots reviewers flagged

- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php:119`: fillableItemsByPharmacy() catches every Throwable and returns null, so a tenant outage looks like out of stock to the customer. It is logged with the tenant id and covered by tests, and the doc accepts it. The owner should still confirm that is intended.
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php:141`: A refusal walks every serving tenant one at a time while the request waits. The TODO marks this and no cap or test exists. Latency grows with the number of tenants in the area.
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php:133`: The quantity the new value is compared against is read before the lock and can be stale under concurrent edits of the same line. It only affects whether the stock check is skipped, and submit re-checks.

## Findings to rule on (each has a `ref` number you use in `rulings`)

ref 1:
```json
{
  "title": "The pharmacy list counts a line as fillable when its Item is soft-deleted, but checkout and the item writes treat it as unfillable",
  "severity": "Major",
  "severity_reason": "The list and checkout apply different rules for the same line. The story asks for stock to be consistent between the list, the cart and order placement, and the customer only finds out at submit.",
  "rule": null,
  "where": {
    "file": "app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php",
    "line": 143,
    "line_end": 158,
    "class_method": "ListServingPharmaciesForCustomerService::requestProducts()",
    "responsibility": "The class builds one page of the customer's pharmacy list. requestProducts() loads the open request's products, with their Item rows, so the stock rule can run on them.",
    "entry": "GET /api/v1/customer/pharmacies (Customer app > Pharmacies list)"
  },
  "whats_wrong": "requestProducts() loads each product's `item` relation with `withoutGlobalScope(SoftDeletingScope::class)`. A soft-deleted Item row is therefore still found, and `PharmacyStockAvailabilityService::availableItems()` then matches it to the pharmacy's `pharmacy_items` row. `CalculateOrderRequestCheckoutService::handle()` and `loadAvailability()` load `item:id,itemable_id,itemable_type` with the default soft-delete scope. `CreateOrderRequestItemService` and `UpdateOrderRequestItemService` load it the same way for the product being checked. For a soft-deleted Item, `$product->item` is null in those paths, so the same shared rule marks the line unfillable. The list has two different outcomes for one line, depending on which caller loaded the product. The design doc says the list, the item writes and checkout 'must agree', and this breaks that.",
  "why_it_matters": "A customer has Panadol 500 in the open request and Panadol's landlord Item was soft-deleted. The list shows a pharmacy with `available_items_count` 1 and nothing missing. The customer picks it, and checkout or submit then fails with `pharmacy_item_unavailable`. The product also looks available in the list while a new add of the same product is refused.",
  "likelihood": "needs unusual but possible steps in the UI",
  "path_traced": true,
  "steps": [
    "Soft-delete the landlord Item of a product, keeping the tenant's pharmacy_items row with stock.",
    "As a customer, keep that product in the open order request.",
    "GET /api/v1/customer/pharmacies. The pharmacy appears with the line counted as available.",
    "PATCH the order request with that pharmacy_id, or submit it. Checkout answers `pharmacy_item_unavailable` for the line."
  ],
  "origin": "introduced",
  "fix": {
    "text": "Load the `item` relation in requestProducts() with the default soft-delete scope, like checkout does. Deleted products stay included through `withTrashed: true`, so missing lines keep their names.",
    "code": "'item:id,itemable_id,itemable_type'",
    "exact": false
  },
  "confidence": "traced and confirmed",
  "written_by": {
    "model": "sonnet",
    "stage": "reviewer (pharmacy stock validation)"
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
  "corrections": [ <corrections to the change map: {"file", "what", "why", "methods", "watch_out", "dropped"}, {"route", "what_changed", "risk", "risk_reason", "qc"} or {"summary"}> ],
  "cleared": ["file:lines · why it is safe, one line each"],
  "not_verified": ["what you could not settle and what would settle it"]
}
```

## How to write a correction to the change map

- Write the corrected text as the final, correct description, for a reader who never saw the draft. Never write
  about the draft or the earlier text: no "the draft says", "this concern is wrong", "remove the note", "drop QC
  step 5", "no change needed".
- Give the full new list for `watch_out` (an empty list when nothing unusual is left) and for a route's `qc`.
- Put every point the map got wrong in `dropped`, a few words each, so the script takes it out of every place that
  repeats it (the top list, other routes' QC tests). Leave out what you only confirmed: a correction is only for an
  entry that is wrong or shallow.
- Keep it short: one or two sentences for `what`, one for `why`, one sentence per list item.

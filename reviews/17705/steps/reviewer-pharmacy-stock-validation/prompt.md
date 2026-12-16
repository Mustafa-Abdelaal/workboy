You are reviewing part of a pull request: pharmacy stock validation. Your job is to find what would really go wrong for the
people who use this code, prove it from the code, and write it up so the owner can judge it without opening the code.

You may read anything in the worktree (the current directory) and run read-only git commands. You may not change any
file. The change you review is `git diff 7663c9618fd3110dcadb9e2689c110d528292087...b2d51d3b65ed7e7e75670256fdb1500448cc0891`; read one file's change with
`git diff 7663c9618fd3110dcadb9e2689c110d528292087...b2d51d3b65ed7e7e75670256fdb1500448cc0891 -- <path>`, and the base version of a line with `git blame` or `git show 7663c9618fd3110dcadb9e2689c110d528292087:<path>`.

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

## The change map (drafted by a smaller model; correct it where it is wrong or shallow)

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


## Your files

- `app/Http/Resources/Landlord/Api/V1/PharmacyResource.php` (changed, +25 -0, kinds: api)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php` (changed, +4 -32, kinds: service)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php` (changed, +25 -0, kinds: service)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php` (new, +162 -0, kinds: service)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php` (changed, +24 -0, kinds: service)
- `app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php` (changed, +46 -40, kinds: service)
- `docs/feature/customer-pharmacy-stock-validation.md` (new, +87 -0, kinds: other)
- `lang/ar/app.php` (changed, +2 -0, kinds: view)
- `lang/en/app.php` (changed, +2 -0, kinds: view)
- `tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php` (changed, +381 -28, kinds: test)
- `tests/Landlord/Http/Api/V1/CustomerPharmacyListTest.php` (changed, +54 -0, kinds: test)
- `tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php` (new, +369 -0, kinds: test)
- `tests/Landlord/Traits/CreatesOrderRequests.php` (changed, +49 -0, kinds: test)
- `tests/Landlord/Traits/SetsUpCustomerPharmacyPool.php` (changed, +5 -2, kinds: test)
- `tests/Landlord/Traits/StocksPharmacyItems.php` (new, +114 -0, kinds: test)

## Rule files for your files (read them before judging; cite their rule codes)

- `docs/rules/api.md`
- `docs/rules/exemplars.md`
- `docs/rules/frontend-blade-livewire.md`
- `docs/rules/frontend-react.md`
- `docs/rules/general.md`
- `docs/rules/php-layers.md`
- `docs/rules/security.md`
- `docs/rules/tests.md`

## Earlier findings on your files (from the review record, with their status)

- F1 (open, Major): The pharmacy list's missing items carry a product id the customer app has never seen, so it can't match them to cart lines at `app/Http/Resources/Landlord/Api/V1/PharmacyResource.php:57`

A finding the owner marked disputed or won't fix is settled: raise it again only if the code there has changed.

## Mechanical candidates on your files (a cheap model found them; the script checked the line exists)

- S1: `tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php:885` rule G17: docblock calls a large unit a "box", a coined synonym the G17 table forbids (line: `* Panadol 500: covered, 50 a box of 20 small units, and held by no pharmacy until the test stocks it.`)
- S2: `app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php:104` rule CT2: new line uses template_ id sync pattern; the rule asks for review (line: `'template_insurance_company_id' => $insuranceCompanyId,`)
- S3: `tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php:75` rule CT2: new test fixture uses template_ id sync pattern; the rule asks for review (line: `$this->tenantInsuranceCompany = InsuranceCompany::factory()->active()->create(['template_insurance_company_id' => $this->orderRequest->insurance_company_id]);`)
- S4: `tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php:103` rule CT2: new test fixture uses template_ id sync pattern; the rule asks for review (line: `InsuranceCompany::factory()->active()->create(['template_insurance_company_id' => $otherRequest->insurance_company_id]);`)
- S5: `tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php:3792` rule CT2: added helper check uses template_ id sync pattern; the rule asks for review (line: `if (! TenantInsuranceCompany::query()->where('template_insurance_company_id', $this->company->id)->exists()) {`)
- S6: `tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php:3874` rule CT2: added helper writes through template_ id sync pattern; the rule asks for review (line: `TenantInsuranceCompany::query()->where('template_insurance_company_id', $this->company->id)->update(['status' => $status->value]);`)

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

### app/Http/Resources/Landlord/Api/V1/PharmacyResource.php (+25 -0)
```diff
diff --git a/app/Http/Resources/Landlord/Api/V1/PharmacyResource.php b/app/Http/Resources/Landlord/Api/V1/PharmacyResource.php
index b090a1d57..f35ececd8 100644
--- a/app/Http/Resources/Landlord/Api/V1/PharmacyResource.php
+++ b/app/Http/Resources/Landlord/Api/V1/PharmacyResource.php
@@ -4,8 +4,10 @@
 
 namespace App\Http\Resources\Landlord\Api\V1;
 
+use App\Models\Landlord\OrderRequestItem;
 use App\Models\Landlord\Pharmacy as PharmacyModel;
 use App\Models\Landlord\PharmacyLocationFee;
+use Illuminate\Database\Eloquent\Collection;
 use Illuminate\Http\Request;
 use Illuminate\Http\Resources\Json\JsonResource;
 
@@ -34,6 +36,29 @@ public function toArray(Request $request): array
             'delivery_fee' => $this->whenLoaded('deliveryFee', fn (PharmacyLocationFee $fee) => PharmacyLocationFeeResource::make($fee), null),
             'logo' => MediaResource::make($logo),
             'banner' => MediaResource::make($banner),
+            // Set only by the customer pharmacy list when the open order request has lines
+            'stock' => $this->when($this->resource->relationLoaded('availableItems'), fn (): array => $this->stock()),
+        ];
+    }
+
+    /**
+     * @return array{available_items_count: int, requested_items_count: int, missing_items: list<array{id: string, product_id: string|null, name: string}>}
+     */
+    private function stock(): array
+    {
+        /** @var Collection<int, OrderRequestItem> $availableItems */
+        $availableItems = $this->resource->getRelation('availableItems');
+        /** @var Collection<int, OrderRequestItem> $missingItems */
+        $missingItems = $this->resource->getRelation('missingItems');
+
+        return [
+            'available_items_count' => $availableItems->count(),
+            'requested_items_count' => $availableItems->count() + $missingItems->count(),
+            'missing_items' => $missingItems->map(fn (OrderRequestItem $item): array => [
+                'id' => $item->id,
+                'product_id' => $item->product?->id,
+                'name' => (string) ($item->product?->name ?? $item->product_masterfile_id),
+            ])->all(),
         ];
     }
 }
```

### app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php (+4 -32)
```diff
diff --git a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php
index 4e01ad866..0f09019bd 100644
--- a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php
+++ b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php
@@ -17,7 +17,6 @@
 use App\Models\Tenant\ContractedCategorySource;
 use App\Models\Tenant\InsuranceCompany;
 use App\Models\Tenant\PharmacyItem;
-use App\Models\Tenant\Scopes\BelongsToPharmacyScope;
 use App\Services\BaseService;
 use App\Services\Landlord\CrudServices\LocationService;
 use App\Services\Landlord\CrudServices\PharmacyLocationFeeService;
@@ -28,7 +27,6 @@
 use App\Services\Tenant\BusinessServices\Insurance\InsuranceCommissionCalculator;
 use App\Services\Tenant\CrudServices\ContractedCategoryService;
 use App\Services\Tenant\CrudServices\InsuranceCompanyService;
-use App\Services\Tenant\CrudServices\PharmacyItemService;
 use Illuminate\Database\Eloquent\Collection;
 use Illuminate\Validation\ValidationException;
 
@@ -43,7 +41,6 @@ public function __construct(
         private readonly PharmacyLocationFeeService $pharmacyLocationFeeService,
         private readonly TenantService $tenantService,
         private readonly ProductService $productService,
-        private readonly PharmacyItemService $pharmacyItemService,
         private readonly InsuranceCompanyService $insuranceCompanyService,
         private readonly ContractedCategoryService $contractedCategoryService,
         private readonly ContractedCategoryOverrideResolver $contractedCategoryOverrideResolver,
@@ -51,6 +48,7 @@ public function __construct(
         private readonly CalculateOrderRequestItemService $calculateItemService,
         private readonly CalculateOrderRequestInsuranceService $calculateInsuranceService,
         private readonly CalculateOrderRequestTotalsService $calculateTotalsService,
+        private readonly PharmacyStockAvailabilityService $stockAvailabilityService,
     ) {}
 
     /**
@@ -111,7 +109,7 @@ public function handle(
             $tenant->makeCurrent();
 
             $pharmacyPrices = $this->pharmacyPrices($pharmacy->tenant_pharmacy_id, $itemIds);
-            $availableItems = $this->availableItems($items, $products, $pharmacyPrices);
+            $availableItems = $this->stockAvailabilityService->availableItems($items, $products, $pharmacyPrices);
             $this->setAvailability($items, $availableItems);
             if (($isSubmission && $availableItems->count() !== $items->count())
                 || ($productMasterfileIdsToPrice === null && $items->isNotEmpty() && $availableItems->isEmpty())) {
@@ -221,7 +219,7 @@ public function loadAvailability(OrderRequest $orderRequest): OrderRequest
             try {
                 $tenant->makeCurrent();
                 $pharmacyPrices = $this->pharmacyPrices($pharmacy->tenant_pharmacy_id, $products->pluck('item.id')->filter()->values()->all());
-                $availableItems = $this->availableItems($items, $products, $pharmacyPrices);
+                $availableItems = $this->stockAvailabilityService->availableItems($items, $products, $pharmacyPrices);
             } finally {
                 $previousTenant === null ? Tenant::forgetCurrent() : $previousTenant->makeCurrent();
             }
@@ -249,15 +247,7 @@ private function setAvailability(Collection $items, Collection $availableItems):
      */
     private function pharmacyPrices(string $pharmacyId, array $itemIds): Collection
     {
-        /** @var Collection<string, PharmacyItem> $prices */
-        $prices = $this->pharmacyItemService->getQuery()
-            ->withoutGlobalScope(BelongsToPharmacyScope::class)
-            ->where('pharmacy_id', $pharmacyId)
-            ->whereIn('item_landlord_id', $itemIds)
-            ->get(['item_landlord_id', 'consumer_price', 'stop_selling', 'status', 'stock'])
-            ->keyBy('item_landlord_id');
-
-        return $prices;
+        return $this->stockAvailabilityService->pharmacyItems([$pharmacyId], $itemIds)->get($pharmacyId, new Collection);
     }
 
     /**
@@ -268,22 +258,4 @@ private function availableCatalogItems(Collection $items): Collection
     {
         return $items->filter(fn (OrderRequestItem $item): bool => $item->product !== null && ! $item->product->trashed());
     }
-
-    /**
-     * @param  Collection<int, OrderRequestItem>  $items
-     * @param  Collection<string, Product>  $products
-     * @param  Collection<string, PharmacyItem>  $pharmacyPrices
-     * @return Collection<int, OrderRequestItem>
-     */
-    private function availableItems(Collection $items, Collection $products, Collection $pharmacyPrices): Collection
-    {
-        return $items->filter(function (OrderRequestItem $item) use ($products, $pharmacyPrices): bool {
-            $product = $products->get($item->product_masterfile_id);
-            $pharmacyItem = $product?->item?->id === null ? null : $pharmacyPrices->get($product->item->id);
-
-            return $pharmacyItem !== null && ! $pharmacyItem->stop_selling && (int) $pharmacyItem->status === Status::ACTIVE->value
-                && (float) $pharmacyItem->consumer_price > 0 && (int) $product->dosage_form_count > 0
-                && convertStockToLargeUnit((float) $pharmacyItem->getRawOriginal('stock'), (int) $product->dosage_form_count) >= (float) $item->quantity;
-        });
-    }
 }
```

### app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php (+25 -0)
```diff
diff --git a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php
index e4d00d22d..80ccabc0b 100644
--- a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php
+++ b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php
@@ -37,6 +37,7 @@ public function __construct(
         private readonly CalculateOrderRequestItemService $calculateItemService,
         private readonly CalculateOrderRequestCheckoutService $calculateCheckoutService,
         private readonly ContractedCategoryOverrideResolver $contractedCategoryOverrideResolver,
+        private readonly PharmacyStockAvailabilityService $stockAvailabilityService,
     ) {}
 
     public function handle(Customer $customer, CreateOrderRequestItemDTO $dto): OrderRequest
@@ -80,6 +81,7 @@ public function handle(Customer $customer, CreateOrderRequestItemDTO $dto): Orde
         }
 
         $this->validateProduct($dto, $product, $card);
+        $this->validateStock($dto, $product, $card, $openRequest, $defaultAddress?->location_id);
 
         $productIds = $openRequest === null ? [] : $this->orderRequestItemService->getProductMasterfileIds($openRequest->id);
         $existingProductRelations = [
@@ -178,6 +180,29 @@ private function validateProduct(CreateOrderRequestItemDTO $dto, Product $produc
         }
     }
 
+    /**
+     * Refuse a new line, or a higher quantity on an existing one, that the selected pharmacy, or with none selected every serving pharmacy, can't fill. Runs before the order request lock, so tenants are never visited while it's held.
+     *
+     * @throws ValidationException
+     */
+    private function validateStock(CreateOrderRequestItemDTO $dto, Product $product, CustomerInsuranceCard $card, ?OrderRequest $openRequest, ?string $defaultLocationId): void
+    {
+        $savedQuantity = $openRequest === null ? null : $this->orderRequestItemService->getQuery(['order_request_id' => $openRequest->id])
+            ->where('product_masterfile_id', $product->masterfile_id)
+            ->value('quantity');
+        if ($savedQuantity !== null && $dto->quantity <= (float) $savedQuantity) {
+            return;
+        }
+
+        $locationId = (string) ($openRequest?->location_id ?? $defaultLocationId);
+        $insuranceCompanyId = (string) ($openRequest?->insurance_company_id ?? $card->insurance_company_id);
+        $pharmacyId = $openRequest?->pharmacy_id;
+        if (! $this->stockAvailabilityService->handle($product, $dto->quantity, $locationId, $insuranceCompanyId, $pharmacyId)) {
+            $message = $pharmacyId === null ? 'app.order_requests.product_out_of_stock' : 'app.order_requests.product_out_of_stock_at_selected_pharmacy';
+            throw ValidationException::withMessages(['quantity' => [__($message, ['product_name' => $product->name])]]);
+        }
+    }
+
     /**
      * @param  Collection<array-key, Product>  $products
      */
```

### app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php (+162 -0)
```diff
diff --git a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php
new file mode 100644
index 000000000..89ece3e3f
--- /dev/null
+++ b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php
@@ -0,0 +1,162 @@
+<?php
+
+declare(strict_types=1);
+
+namespace App\Services\Landlord\BusinessServices\Customer\OrderRequest;
+
+use App\Enum\Status;
+use App\Models\Landlord\OrderRequestItem;
+use App\Models\Landlord\Pharmacy;
+use App\Models\Landlord\Product;
+use App\Models\Landlord\Tenant;
+use App\Models\Tenant\PharmacyItem;
+use App\Models\Tenant\Scopes\BelongsToPharmacyScope;
+use App\Services\BaseService;
+use App\Services\Landlord\CrudServices\LocationService;
+use App\Services\Landlord\CrudServices\PharmacyService;
+use App\Services\Landlord\CrudServices\TenantService;
+use App\Services\Tenant\CrudServices\InsuranceCompanyService;
+use App\Services\Tenant\CrudServices\PharmacyItemService;
+use Illuminate\Database\Eloquent\Builder;
+use Illuminate\Database\Eloquent\Collection;
+use Illuminate\Support\Collection as SupportCollection;
+use Throwable;
+
+/**
+ * The one owner of "a pharmacy can fill an order request line": item writes call handle(), and checkout and the customer pharmacy list share the other public methods, so all three apply one fill rule.
+ */
+class PharmacyStockAvailabilityService extends BaseService
+{
+    public function __construct(
+        private readonly LocationService $locationService,
+        private readonly PharmacyService $pharmacyService,
+        private readonly TenantService $tenantService,
+        private readonly InsuranceCompanyService $insuranceCompanyService,
+        private readonly PharmacyItemService $pharmacyItemService,
+    ) {}
+
+    /**
+     * Read the stock of several pharmacies of the current tenant in one query, grouped by tenant pharmacy id and keyed by landlord item id.
+     *
+     * @param  array<int, string>  $tenantPharmacyIds
+     * @param  array<int, string>  $itemIds
+     * @return SupportCollection<string, Collection<string, PharmacyItem>>
+     */
+    public function pharmacyItems(array $tenantPharmacyIds, array $itemIds): SupportCollection
+    {
+        /** @var SupportCollection<string, Collection<string, PharmacyItem>> $stock */
+        $stock = $this->pharmacyItemService->getQuery()
+            ->withoutGlobalScope(BelongsToPharmacyScope::class)
+            ->whereIn('pharmacy_id', $tenantPharmacyIds)
+            ->whereIn('item_landlord_id', $itemIds)
+            ->get(['pharmacy_id', 'item_landlord_id', 'consumer_price', 'stop_selling', 'status', 'stock'])
+            ->groupBy('pharmacy_id')
+            ->map(fn (Collection $pharmacyItems): Collection => $pharmacyItems->keyBy('item_landlord_id'));
+
+        return $stock;
+    }
+
+    /**
+     * The lines one pharmacy can fill: its item exists, is active and sold at a price, and its stock in large units covers the quantity.
+     *
+     * @param  Collection<int, OrderRequestItem>  $items
+     * @param  Collection<string, Product>  $products
+     * @param  Collection<string, PharmacyItem>  $pharmacyItems
+     * @return Collection<int, OrderRequestItem>
+     */
+    public function availableItems(Collection $items, Collection $products, Collection $pharmacyItems): Collection
+    {
+        return $items->filter(function (OrderRequestItem $item) use ($products, $pharmacyItems): bool {
+            $product = $products->get($item->product_masterfile_id);
+            $pharmacyItem = $product === null || $product->trashed() || $product->item?->id === null ? null : $pharmacyItems->get($product->item->id);
+
+            return $pharmacyItem !== null && ! $pharmacyItem->stop_selling && (int) $pharmacyItem->status === Status::ACTIVE->value
+                && (float) $pharmacyItem->consumer_price > 0 && (int) $product->dosage_form_count > 0
+                && convertStockToLargeUnit((float) $pharmacyItem->getRawOriginal('stock'), (int) $product->dosage_form_count) >= (float) $item->quantity;
+        });
+    }
+
+    /**
+     * Visit one tenant and return, per landlord pharmacy id, the lines that pharmacy can fill. Null when the tenant doesn't support the insurance company or can't be reached (logged with the tenant id).
+     *
+     * @param  SupportCollection<int, Pharmacy>  $pharmacies  pharmacies of this tenant, with id and tenant_pharmacy_id
+     * @param  Collection<int, OrderRequestItem>  $items
+     * @param  Collection<string, Product>  $products
+     * @return array<string, Collection<int, OrderRequestItem>>|null
+     */
+    public function fillableItemsByPharmacy(string $tenantId, string $insuranceCompanyId, SupportCollection $pharmacies, Collection $items, Collection $products): ?array
+    {
+        /** @var Tenant|null $tenant */
+        $tenant = $this->tenantService->getQuery()->where('id', $tenantId)->first([
+            'id', 'database', 'database_host', 'database_port', 'database_username', 'database_password',
+        ]);
+
+        if ($tenant === null) {
+            return null;
+        }
+
+        $previousTenant = Tenant::current();
+
+        try {
+            $tenant->makeCurrent();
+
+            $supportsInsurance = $this->insuranceCompanyService->getQuery([
+                'template_insurance_company_id' => $insuranceCompanyId,
+                'status' => Status::ACTIVE->value,
+            ])->exists();
+
+            if (! $supportsInsurance) {
+                return null;
+            }
+
+            $itemIds = $products->pluck('item.id')->filter()->values()->all();
+            $stock = $items->isEmpty() || $itemIds === []
+                ? collect()
+                : $this->pharmacyItems($pharmacies->pluck('tenant_pharmacy_id')->filter()->values()->all(), $itemIds);
+
+            $fillable = [];
+            foreach ($pharmacies as $pharmacy) {
+                $fillable[(string) $pharmacy->id] = $this->availableItems($items, $products, $stock->get((string) $pharmacy->tenant_pharmacy_id, new Collection));
+            }
+
+            return $fillable;
+        } catch (Throwable $e) {
+            logger()->error(sprintf('%s: %s on file %s line %s', __METHOD__, $e->getMessage(), $e->getFile(), $e->getLine()), ['tenant_id' => $tenant->id]);
+
+            return null;
+        } finally {
+            $previousTenant === null ? Tenant::forgetCurrent() : $previousTenant->makeCurrent();
+        }
+    }
+
+    /**
+     * Whether the selected pharmacy, or with none selected any pharmacy serving the location, can fill the quantity of the product; only tenants that support the insurance company count.
+     * Tenants are visited one at a time and the walk stops at the first that can.
+     */
+    public function handle(Product $product, float $quantity, string $locationId, string $insuranceCompanyId, ?string $pharmacyId = null): bool
+    {
+        $locationIds = $this->locationService->getAncestorsAndSelfIds($locationId);
+        if ($locationIds === []) {
+            return false;
+        }
+
+        $line = (new OrderRequestItem)->forceFill(['product_masterfile_id' => $product->masterfile_id, 'quantity' => $quantity]);
+        $items = new Collection([$line]);
+        $products = new Collection([$product->masterfile_id => $product]);
+        // TODO: a refusal visits every serving tenant one by one, so its wait grows with the tenants in the area; cap the walk or cache each tenant's insurance check once areas have many tenants.
+        $pharmaciesByTenant = $this->pharmacyService->getPharmaciesServingLocations($locationIds)
+            ->when($pharmacyId !== null, fn (Builder $query): Builder => $query->where('id', $pharmacyId))
+            ->orderBy('id')
+            ->get(['id', 'tenant_id', 'tenant_pharmacy_id'])
+            ->groupBy('tenant_id');
+
+        foreach ($pharmaciesByTenant as $tenantId => $pharmacies) {
+            $fillable = $this->fillableItemsByPharmacy((string) $tenantId, $insuranceCompanyId, $pharmacies, $items, $products);
+            if ($fillable !== null && collect($fillable)->contains(fn (Collection $lines): bool => $lines->isNotEmpty())) {
+                return true;
+            }
+        }
+
+        return false;
+    }
+}
```

### app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php (+24 -0)
```diff
diff --git a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php
index 9932f72a5..909c1eb6d 100644
--- a/app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php
+++ b/app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php
@@ -40,6 +40,7 @@ public function __construct(
         private readonly CalculateOrderRequestItemService $calculateItemService,
         private readonly CalculateOrderRequestCheckoutService $calculateCheckoutService,
         private readonly ContractedCategoryOverrideResolver $contractedCategoryOverrideResolver,
+        private readonly PharmacyStockAvailabilityService $stockAvailabilityService,
     ) {}
 
     /**
@@ -65,6 +66,7 @@ public function handle(Customer $customer, OrderRequestItem $item, UpdateOrderRe
         ];
         /** @var Collection<array-key, Product> $products */
         $products = $this->productService->findBy('masterfile_id', $productIds, $productRelations, withTrashed: true)->keyBy('masterfile_id');
+        $this->validateStock($dto, $openRequest, $item, $products);
 
         return DB::connection('landlord')->transaction(function () use ($openRequest, $item, $dto, $productIds, $products, $productRelations): OrderRequest {
             /** @var OrderRequest $orderRequest */
@@ -117,6 +119,28 @@ public function handle(Customer $customer, OrderRequestItem $item, UpdateOrderRe
         });
     }
 
+    /**
+     * Refuse raising the quantity when the selected pharmacy, or with none selected every serving pharmacy, can't fill it; keeping or lowering it is never refused, and a request that isn't open is left to the 404 under the lock.
+     * Runs before the order request lock, so tenants are never visited while it's held.
+     *
+     * @param  Collection<array-key, Product>  $products
+     *
+     * @throws ValidationException
+     */
+    private function validateStock(UpdateOrderRequestItemDTO $dto, OrderRequest $openRequest, OrderRequestItem $item, Collection $products): void
+    {
+        $product = $products->get($item->product_masterfile_id);
+        if ($openRequest->status !== OrderRequestStatus::OPEN || $dto->quantity <= (float) $item->quantity || $product === null || $product->trashed()) {
+            return;
+        }
+
+        $pharmacyId = $openRequest->pharmacy_id;
+        if (! $this->stockAvailabilityService->handle($product, $dto->quantity, (string) $openRequest->location_id, (string) $openRequest->insurance_company_id, $pharmacyId)) {
+            $message = $pharmacyId === null ? 'app.order_requests.product_out_of_stock' : 'app.order_requests.product_out_of_stock_at_selected_pharmacy';
+            throw ValidationException::withMessages(['quantity' => [__($message, ['product_name' => $product->name])]]);
+        }
+    }
+
     /**
      * Validate ownership and the eligibility needed to recalculate an existing item.
      *
```

### app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php (+46 -40)
```diff
diff --git a/app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php b/app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php
index 573c488bf..2e45da3e5 100644
--- a/app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php
+++ b/app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php
@@ -4,25 +4,27 @@
 
 namespace App\Services\Landlord\BusinessServices\Customer\Pharmacy;
 
-use App\Enum\Status;
 use App\Models\Landlord\Customer;
+use App\Models\Landlord\OrderRequestItem;
 use App\Models\Landlord\Pharmacy;
-use App\Models\Landlord\Tenant;
+use App\Models\Landlord\Product;
 use App\Services\BaseService;
+use App\Services\Landlord\BusinessServices\Customer\OrderRequest\PharmacyStockAvailabilityService;
 use App\Services\Landlord\CrudServices\LocationService;
 use App\Services\Landlord\CrudServices\MedicalInsuranceCompanyService;
 use App\Services\Landlord\CrudServices\OrderRequestService;
 use App\Services\Landlord\CrudServices\PharmacyLocationFeeService;
 use App\Services\Landlord\CrudServices\PharmacyService;
-use App\Services\Landlord\CrudServices\TenantService;
-use App\Services\Tenant\CrudServices\InsuranceCompanyService;
+use App\Services\Landlord\CrudServices\ProductService;
 use Illuminate\Contracts\Pagination\CursorPaginator as CursorPaginatorContract;
 use Illuminate\Database\Eloquent\Builder;
+use Illuminate\Database\Eloquent\Collection;
+use Illuminate\Database\Eloquent\Relations\MorphOne;
+use Illuminate\Database\Eloquent\SoftDeletingScope;
 use Illuminate\Pagination\CursorPaginator;
 use Illuminate\Validation\ValidationException;
-use Throwable;
 
-/** Filters serving pharmacies by insurance support, querying each visited Tenant database once per request. */
+/** Filters serving pharmacies by insurance support and, when the open request has lines, by the lines they can fill, visiting each Tenant database once per request. */
 class ListServingPharmaciesForCustomerService extends BaseService
 {
     public function __construct(
@@ -30,9 +32,9 @@ public function __construct(
         private readonly PharmacyService $pharmacyService,
         private readonly PharmacyLocationFeeService $pharmacyLocationFeeService,
         private readonly LocationService $locationService,
-        private readonly InsuranceCompanyService $insuranceCompanyService,
-        private readonly TenantService $tenantService,
         private readonly MedicalInsuranceCompanyService $medicalInsuranceCompanyService,
+        private readonly ProductService $productService,
+        private readonly PharmacyStockAvailabilityService $stockAvailabilityService,
     ) {}
 
     /**
@@ -62,22 +64,30 @@ public function handle(Customer $customer, int $perPage): CursorPaginatorContrac
         $cursor = CursorPaginator::resolveCurrentCursor('cursor');
         $cursorId = $cursor?->parameter('id');
         $previous = $cursor !== null && ! $cursor->pointsToNextItems();
-        $tenantSupport = [];
+        $visitedTenantIds = [];
+        $fillableItems = [];
         $supportedIds = [];
+        /** @var Collection<int, OrderRequestItem> $items */
+        $items = $openRequest->items()->orderBy('id')->get(['id', 'order_request_id', 'product_masterfile_id', 'quantity']);
+        $products = $this->requestProducts($items);
+        $items->each(fn (OrderRequestItem $item): OrderRequestItem => $item->setRelation('product', $products->get($item->product_masterfile_id)));
         $servingQuery = $this->pharmacyService->getPharmaciesServingLocations($locationIds);
         $insuranceActive = $this->medicalInsuranceCompanyService->getQuery()->whereKey($insuranceCompanyId)->where('is_active', true)->exists();
 
         if ($insuranceActive) {
-            // Scan serving pharmacies until this page has enough insured matches; each visited Tenant database is queried once per request.
+            // Scan serving pharmacies until this page has enough matches; on first meeting a Tenant, its insurance support and the stock of all its serving pharmacies are read in one visit.
             $candidates = (clone $servingQuery)->select(['id', 'tenant_id'])->when($cursorId !== null, fn (Builder $query): Builder => $query->where('id', $previous ? '<' : '>', $cursorId));
             foreach ($previous ? $candidates->lazyByIdDesc(100) : $candidates->lazyById(100) as $pharmacy) {
                 $tenantId = (string) $pharmacy->tenant_id;
 
-                if (! array_key_exists($tenantId, $tenantSupport)) {
-                    $tenantSupport[$tenantId] = $this->tenantSupportsInsurance($tenantId, $insuranceCompanyId);
+                if (! array_key_exists($tenantId, $visitedTenantIds)) {
+                    $visitedTenantIds[$tenantId] = true;
+                    $tenantPharmacies = (clone $servingQuery)->where('tenant_id', $tenantId)->get(['id', 'tenant_id', 'tenant_pharmacy_id']);
+                    $fillableItems += $this->stockAvailabilityService->fillableItemsByPharmacy($tenantId, $insuranceCompanyId, $tenantPharmacies, $items, $products) ?? [];
                 }
 
-                if ($tenantSupport[$tenantId]) {
+                $lines = $fillableItems[(string) $pharmacy->id] ?? null;
+                if ($lines !== null && ($items->isEmpty() || $lines->isNotEmpty())) {
                     $supportedIds[] = $pharmacy->id;
                 }
 
@@ -115,42 +125,38 @@ public function handle(Customer $customer, int $perPage): CursorPaginatorContrac
                 'deliveryFee',
                 $fees->get($pharmacy->id)
             );
+
+            if ($items->isNotEmpty()) {
+                $availableItems = $fillableItems[(string) $pharmacy->id];
+                $pharmacy->setRelation('availableItems', $availableItems);
+                $pharmacy->setRelation('missingItems', $items->diffKeys($availableItems)->values());
+            }
         }
 
         return $pharmacies;
     }
 
-    private function tenantSupportsInsurance(string $tenantId, string $insuranceCompanyId): bool
+    /**
+     * The request's products keyed by masterfile id, deleted ones included so a missing line keeps its product's name.
+     *
+     * @param  Collection<int, OrderRequestItem>  $items
+     * @return Collection<string, Product>
+     */
+    private function requestProducts(Collection $items): Collection
     {
-        /** @var Tenant|null $tenant */
-        $tenant = $this->tenantService->getQuery()->where('id', $tenantId)->first([
-            'id',
-            'database',
-            'database_host',
-            'database_port',
-            'database_username',
-            'database_password',
-        ]);
-
-        if ($tenant === null) {
-            return false;
+        if ($items->isEmpty()) {
+            return new Collection;
         }
 
-        $previousTenant = Tenant::current();
-
-        try {
-            $tenant->makeCurrent();
+        /** @var Collection<string, Product> $products */
+        $products = $this->productService->findBy('masterfile_id', $items->pluck('product_masterfile_id')->all(), [
+            'item' => function (MorphOne $relation): MorphOne {
+                $relation->getQuery()->withoutGlobalScope(SoftDeletingScope::class);
 
-            return $this->insuranceCompanyService->getQuery([
-                'template_insurance_company_id' => $insuranceCompanyId,
-                'status' => Status::ACTIVE->value,
-            ])->exists();
-        } catch (Throwable $e) {
-            logger()->error(sprintf('%s: %s on file %s line %s', __METHOD__, $e->getMessage(), $e->getFile(), $e->getLine()), ['tenant_id' => $tenant->id]);
+                return $relation->select(['id', 'itemable_id', 'itemable_type']);
+            },
+        ], withTrashed: true)->keyBy('masterfile_id');
 
-            return false;
-        } finally {
-            $previousTenant === null ? Tenant::forgetCurrent() : $previousTenant->makeCurrent();
-        }
+        return $products;
     }
 }
```

### docs/feature/customer-pharmacy-stock-validation.md (+87 -0)
```diff
diff --git a/docs/feature/customer-pharmacy-stock-validation.md b/docs/feature/customer-pharmacy-stock-validation.md
new file mode 100644
index 000000000..9dc48dbfa
--- /dev/null
+++ b/docs/feature/customer-pharmacy-stock-validation.md
@@ -0,0 +1,87 @@
+# Customer app: pharmacy stock on the pharmacy list and item writes
+
+> **Read this first.** Story 17705: the customer's pharmacy list and item writes check pharmacy stock.
+> Status: shipped on `feature/17705-customer-pharmacy-stock-validation`, 2026-12-10.
+> The rule lives in `PharmacyStockAvailabilityService`; the tests are tagged `@group pharmacy-stock`.
+
+**Azure work item:** Story 17705
+**Context:** Landlord. Every write stays in the landlord DB. Stock is read, never written, from each tenant's `pharmacy_items` by switching into the tenant (`$tenant->makeCurrent()`), the same way `CalculateOrderRequestCheckoutService` already does. No migration, no Kafka event, no `whereHas` across connections (ADR 0005).
+
+## What the feature does
+
+An insurance customer builds an **order request** in the app, then picks a pharmacy that serves the request's area. Today the pharmacy list doesn't know whether a pharmacy has any of the products, and an item can be added even when no pharmacy can fill it. After this story:
+
+1. `GET /customer/pharmacies` lists only pharmacies that can fill at least one line of the customer's open order request, and each one shows how many lines it can fill and which are missing.
+2. Adding an item, or raising its quantity, is refused when the selected pharmacy can't fill that line, or, with no pharmacy selected yet, when no serving pharmacy can.
+
+`GET /pharmacies` (the general list, `Api\V1\Landlord\PharmacyController`) is out of scope and doesn't change.
+
+## The rule: a pharmacy can fill a line
+
+The rule is checkout's existing one, unchanged, now owned by `PharmacyStockAvailabilityService::availableItems`. A pharmacy can fill a line when its `PharmacyItem` for the product's landlord `Item`:
+
+- exists, is active (`status`), and isn't `stop_selling`,
+- has `consumer_price` above 0, the product has `dosage_form_count` above 0,
+- and `convertStockToLargeUnit(stock, dosage_form_count)` covers the line's quantity.
+
+A line whose product was deleted from the landlord catalog can't be filled anywhere.
+
+**Decision: one owner for the rule.** The list, the item writes and checkout must agree (a pharmacy shown as able to fill a line must also pass `PATCH` with that `pharmacy_id`). So the stock query (`pharmacyItems`) and the predicate (`availableItems`) live in `PharmacyStockAvailabilityService` (`app/Services/Landlord/BusinessServices/Customer/OrderRequest/`), and `CalculateOrderRequestCheckoutService` delegates to it with unchanged behavior. Its read runs one tenant query per tenant: `pharmacy_items` where `pharmacy_id` is in that tenant's candidate pharmacies and `item_landlord_id` is in the request's items.
+
+## Serving pharmacies
+
+"Nearest" means **serving**: an active pharmacy of a default tenant with an active delivery fee on the request's area or one of its ancestors (`PharmacyService::getPharmaciesServingLocations`). There's no distance logic and this story adds none. The list and the item check both also require the tenant to support the request's insurance company (`PharmacyStockAvailabilityService::fillableItemsByPharmacy` checks it during the same tenant visit as the stock read).
+
+## 1. Pharmacy list: `GET /customer/pharmacies`
+
+Owner: `ListServingPharmaciesForCustomerService` (`Customer\PharmacyController::index`).
+
+- **Filter.** When the open request has items, a pharmacy is kept only if it can fill at least one line. When it has no items, the list is exactly as today, with no stock filter and no `stock` block.
+- **One tenant visit.** The existing scan already visits each tenant once for the insurance check. The stock read joins that visit: on first meeting a tenant, take every candidate pharmacy of that tenant and read their stock in one query. The number of tenant connections stays the same.
+- **Order and pagination** stay as they are: cursor pagination ordered by `id`.
+- **Unreachable tenant.** Its pharmacies count as unable to fill anything, and the error is logged with the tenant id (as the insurance check does now).
+- **Nothing fillable anywhere.** 200 with an empty list, not a 422.
+- **Response.** Each pharmacy in `PharmacyResource` gets a `stock` block, present only when the request has items:
+
+  ```json
+  "stock": {
+    "available_items_count": 2,
+    "requested_items_count": 3,
+    "missing_items": [{ "id": "<order request item id>", "product_id": "<product id>", "name": "Panadol 500" }]
+  }
+  ```
+
+  Stock quantities themselves are not shown to the customer.
+
+## 2. Item writes
+
+Owners: `CreateOrderRequestItemService` (`POST /customer/order-requests/items`) and `UpdateOrderRequestItemService` (`PATCH /customer/order-requests/items/{item}`).
+
+- **Rule.** Before saving, the line at the requested quantity must be fillable (same filter as the list, insurance support included) by:
+  - the request's selected pharmacy, when it has one. Otherwise 422 on `quantity` with `app.order_requests.product_out_of_stock_at_selected_pharmacy` (en and ar) naming the product. The check runs at add time so a line the pharmacy can't fill never gets saved and then fails at submit.
+  - at least one serving pharmacy, when none is selected yet. Otherwise 422 on `quantity` with `app.order_requests.product_out_of_stock` (en and ar) naming the product.
+  Both messages say "in this quantity", because a pharmacy holding 1 large unit refuses a line of 2 but would take 1.
+- **One entry point.** Both item writes call `PharmacyStockAvailabilityService::handle()`. Its other public methods are the pieces checkout and the pharmacy list share, so all three use one fill rule.
+- **Walk cost.** The check walks serving pharmacies tenant by tenant and stops at the first that can fill the line. A refusal therefore visits every serving tenant, one database switch plus an insurance check and a stock query each, so its wait grows with the number of tenants in the area. That is fine while an area has a handful of tenants. When it grows, cap the walk or cache each tenant's insurance check per request (marked `TODO` in `handle()`).
+- **A request that isn't open.** Raising a line on a submitted or cancelled request skips the stock check and answers 404, like every other write on a request that isn't open.
+- **Which area and insurance company.** The open request's `location_id` and `insurance_company_id`. When adding the first item creates the request, they're the customer's default address area and default card's insurance company (what `CreateOrderRequestItemService` already uses).
+- **Lowering a quantity is never refused.** A customer must never get stuck with an item (`docs/modules/customer-app.md` → items). Only a new line or a higher quantity is checked.
+- **A selected pharmacy narrows the check to itself.** Counting every serving pharmacy let a quantity through that the selected pharmacy couldn't fill, and it then failed at submit with `pharmacy_item_unavailable`. A customer who wants more than their pharmacy holds can pick another pharmacy first.
+- **Removing an item** is unchanged.
+
+## Out of scope
+
+- `GET /pharmacies` (general list).
+- `PATCH /customer/order-requests/{id}` and submit: picking a pharmacy that fills none of the lines is already refused (`CalculateOrderRequestCheckoutService.php:117`), and submit already needs every line fillable.
+- Reserving stock. Stock can change between the list and submit; submit's existing check is the last word.
+
+## Files
+
+| Layer | File |
+|---|---|
+| New service | `app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php` |
+| Delegates to it | `CalculateOrderRequestCheckoutService.php` (no behavior change) |
+| List | `ListServingPharmaciesForCustomerService.php`, `app/Http/Resources/Landlord/Api/V1/PharmacyResource.php` |
+| Item writes | `CreateOrderRequestItemService.php`, `UpdateOrderRequestItemService.php` |
+| Messages | `lang/en/app.php`, `lang/ar/app.php` |
+| Tests | `tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php`, `CustomerPharmacyListTest.php`, `CustomerOrderRequestTest.php`; helpers in `tests/Landlord/Traits/StocksPharmacyItems.php` |
```

### lang/ar/app.php (+2 -0)
```diff
diff --git a/lang/ar/app.php b/lang/ar/app.php
index 16ef7ba3e..a9e501ace 100644
--- a/lang/ar/app.php
+++ b/lang/ar/app.php
@@ -102,6 +102,8 @@
         'product_not_covered' => 'هذا المنتج غير مغطى ضمن خطة التأمين المحددة.',
         'product_price_unavailable' => 'لا يتوفر سعر لهذا المنتج.',
         'pharmacy_item_unavailable' => ':product_name لم يعد متاحًا في الصيدلية المحددة.',
+        'product_out_of_stock' => ':product_name غير متوفر بهذه الكمية في أي صيدلية توصل إلى منطقتك.',
+        'product_out_of_stock_at_selected_pharmacy' => ':product_name غير متوفر بهذه الكمية في الصيدلية المحددة.',
         'order_request_contains_uncovered_product' => 'يحتوي طلب الشراء على منتج أو أكثر لم يعد مشمولًا بالتغطية التأمينية.',
         'insurance_card_in_use' => 'بطاقة التأمين هذه مستخدمة في طلب شراء لا يزال قيد التنفيذ، لذلك لا يمكن حذفها.',
         'pharmacy_unavailable' => 'الصيدلية المختارة غير متاحة. اختر صيدلية أخرى.',
```

### lang/en/app.php (+2 -0)
```diff
diff --git a/lang/en/app.php b/lang/en/app.php
index 730d39ddb..6f231f31c 100644
--- a/lang/en/app.php
+++ b/lang/en/app.php
@@ -105,6 +105,8 @@
         'product_not_covered' => 'This product is not covered by the selected insurance plan.',
         'product_price_unavailable' => 'A price is not available for this product.',
         'pharmacy_item_unavailable' => ':product_name is no longer available at the selected pharmacy.',
+        'product_out_of_stock' => ':product_name is not available in this quantity at any pharmacy that delivers to your area.',
+        'product_out_of_stock_at_selected_pharmacy' => ':product_name is not available in this quantity at the selected pharmacy.',
         'order_request_contains_uncovered_product' => 'One or more products in your order request are no longer covered.',
         'insurance_card_in_use' => 'This insurance card is used by an order request that is still in progress, so it cannot be deleted.',
         'pharmacy_unavailable' => 'The selected pharmacy is not available. Choose another pharmacy.',
```

### tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php (+381 -28)
```diff
(diff of 541 lines cut: 16 changed places; the first 100 lines, then the hunk headers)
diff --git a/tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php b/tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php
index 5adadf6e0..f8bc3fd11 100644
--- a/tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php
+++ b/tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php
@@ -56,6 +56,7 @@
 use Laravel\Sanctum\Sanctum;
 use Mockery;
 use Tests\Landlord\BaseLandlordTestCase;
+use Tests\Landlord\Traits\StocksPharmacyItems;
 use Tests\Landlord\Traits\WithTenantDatabase;
 
 /**
@@ -63,6 +64,7 @@
  */
 class CustomerOrderRequestTest extends BaseLandlordTestCase
 {
+    use StocksPharmacyItems;
     use WithTenantDatabase;
 
     private const URL = '/api/v1/customer/order-requests/items';
@@ -83,6 +85,9 @@ class CustomerOrderRequestTest extends BaseLandlordTestCase
 
     private Tenant $testTenant;
 
+    /** A pharmacy serving the request's area that stocks every covered product the test creates, so item writes pass the stock check unless a test opts out. */
+    private Pharmacy $backgroundPharmacy;
+
     protected function setUp(): void
     {
         parent::setUp();
@@ -175,6 +180,9 @@ protected function setUp(): void
             'grand_total' => 0,
             'is_chronic' => false,
         ]);
+
+        // A pharmacy in the request's area holds every covered product, so adding items isn't refused for stock
+        $this->backgroundPharmacy = $this->createPharmacy();
     }
 
     /**
@@ -456,6 +464,8 @@ public function test_customer_can_add_product_when_existing_item_loses_coverage(
 
         $secondProduct->contractedCategories()->attach($secondCategory->id);
 
+        $this->setPharmacyPrice($this->backgroundPharmacy, $secondProduct, 50);
+
         $this->postJson(self::URL, $this->createItemPayload($secondProduct, 1))
             ->assertCreated()
             ->assertJsonCount(2, 'items');
@@ -551,24 +561,334 @@ public function test_unauthenticated_customer_cannot_add_order_request_item(): v
     }
 
     /**
-     * Create an active global product covered by the insurance company.
+     * @group pharmacy-stock
+     * @group pharmacy-stock-w
+     * @group pharmacy-stock-w1
+     * @group pharmacy-stock-w3
+     */
+    public function test_add_item_accepts_a_quantity_up_to_the_stock_in_large_units_and_refuses_above_it(): void
+    {
+        // Only the background pharmacy holds Panadol: 50 small units, which is 2.5 large units of 20
+        Sanctum::actingAs($this->customer);
+        $panadol = $this->createUnstockedPanadol();
+        $this->setPharmacyPrice($this->backgroundPharmacy, $panadol, 50, stock: 50);
+
+        // 2.51 is more than any serving pharmacy holds: refused on quantity, and no line is written
+        $this->postJson(self::URL, $this->createItemPayload($panadol, 2.51))->assertUnprocessable()->assertJsonPath('errors.0.key', 'quantity');
+        $this->assertDatabaseMissing('order_request_items', ['order_request_id' => $this->orderRequest->id], 'landlord');
+
+        // Exactly 2.5 is accepted and saved at the landlord consumer price of 50
+        $this->postJson(self::URL, $this->createItemPayload($panadol, 2.5))->assertCreated()
+            ->assertJsonPath('items.0.quantity', 2.5)->assertJsonPath('totals.subtotal', 125);
+        $this->assertDatabaseHas('order_request_items', ['order_request_id' => $this->orderRequest->id, 'product_masterfile_id' => $panadol->masterfile_id, 'quantity' => 2.5, 'unit_price' => 50, 'subtotal' => 125], 'landlord');
+    }
+
+    /**
+     * @group pharmacy-stock
+     * @group pharmacy-stock-w
+     * @group pharmacy-stock-w2
+     * @group pharmacy-stock-w11
+     */
+    public function test_add_item_checks_coverage_before_stock_and_names_the_product_that_is_out_of_stock_in_both_languages(): void
+    {
+        // Panadol is covered but held by no pharmacy; a second product is held by none and isn't covered either
+        Sanctum::actingAs($this->customer);
+        $panadol = $this->createUnstockedPanadol();
+        $uncovered = $this->createCoveredProduct(30, stockedInBackground: false);
+        $uncovered->contractedCategories()->detach();
+
+        // The uncovered product is refused for coverage, the check that needs no tenant, before stock is looked at
+        $this->withHeader('Accept-Language', 'en')->postJson(self::URL, $this->createItemPayload($uncovered, 1))
+            ->assertUnprocessable()->assertJsonPath('errors.0.key', 'product_id')
+            ->assertJsonPath('errors.0.errors.0', 'This product is not covered by the selected insurance plan.');
+
+        // Panadol is refused on quantity with the out-of-stock message in English
+        $this->withHeader('Accept-Language', 'en')->postJson(self::URL, $this->createItemPayload($panadol, 1))
+            ->assertUnprocessable()->assertJsonPath('errors.0.key', 'quantity')
+            ->assertJsonPath('errors.0.errors.0', 'Panadol 500 is not available in this quantity at any pharmacy that delivers to your area.');
+
...
@@ -56,6 +56,7 @@
@@ -63,6 +64,7 @@
@@ -83,6 +85,9 @@ class CustomerOrderRequestTest extends BaseLandlordTestCase
@@ -175,6 +180,9 @@ protected function setUp(): void
@@ -456,6 +464,8 @@ public function test_customer_can_add_product_when_existing_item_loses_coverage(
@@ -551,24 +561,334 @@ public function test_unauthenticated_customer_cannot_add_order_request_item(): v
@@ -849,6 +1169,10 @@ public static function ineligibleOrderRequestStates(): array
@@ -859,7 +1183,17 @@ public function test_catalog_is_fetched_before_the_order_request_lock_for_item_m
@@ -881,6 +1215,14 @@ public function test_catalog_is_fetched_before_the_order_request_lock_for_item_m
@@ -1284,6 +1626,7 @@ public function test_unavailable_pharmacy_item_is_excluded_and_blocks_submission
@@ -1295,6 +1638,9 @@ public function test_unavailable_pharmacy_item_is_excluded_and_blocks_submission
@@ -3416,10 +3762,13 @@ private function createOtherCustomer(): Customer
@@ -3438,7 +3787,11 @@ private function createPharmacy(bool $isActive = true, int $deliveryFee = 0): Ph
@@ -3459,7 +3812,7 @@ private function createPharmacy(bool $isActive = true, int $deliveryFee = 0): Ph
@@ -3472,25 +3825,12 @@ private function createPharmacy(bool $isActive = true, int $deliveryFee = 0): Ph
@@ -3525,6 +3865,19 @@ private function setPharmacyInsuranceMode(InsuranceCalculationModes $mode): void
```

### tests/Landlord/Http/Api/V1/CustomerPharmacyListTest.php (+54 -0)
```diff
diff --git a/tests/Landlord/Http/Api/V1/CustomerPharmacyListTest.php b/tests/Landlord/Http/Api/V1/CustomerPharmacyListTest.php
index f1a40eb1f..cd0c506d4 100644
--- a/tests/Landlord/Http/Api/V1/CustomerPharmacyListTest.php
+++ b/tests/Landlord/Http/Api/V1/CustomerPharmacyListTest.php
@@ -11,6 +11,7 @@
 use App\Services\Landlord\CrudServices\MediaService;
 use Illuminate\Http\UploadedFile;
 use Illuminate\Support\Facades\DB;
+use Illuminate\Support\Facades\Log;
 use Illuminate\Support\Facades\Queue;
 use Illuminate\Support\Facades\Storage;
 use Laravel\Sanctum\Sanctum;
@@ -264,4 +265,57 @@ public function test_customer_cursor_list_has_no_next_page_when_all_serving_tena
             ->assertJsonPath('meta.next_cursor', null)
             ->assertJsonMissingPath('pagination');
     }
+
+    /**
+     * @group pharmacy-stock
+     * @group pharmacy-stock-u
+     * @group pharmacy-stock-u1
+     */
+    public function test_customer_list_with_lines_stays_an_empty_page_and_logs_the_tenant_when_its_database_is_unreachable(): void
+    {
+        // The customer's open request in Smouha has two lines, and every pharmacy serving Smouha belongs to the pool's tenant, whose database doesn't exist
+        Queue::fake();
+        $orderRequest = $this->createOrderRequest($this->customer, OrderRequestStatus::OPEN, $this->locations['Smouha']['key']);
+        $this->addOrderRequestLine($orderRequest, $this->createCatalogProduct(english: 'Panadol 500', arabic: 'بنادول 500'));
+        $this->addOrderRequestLine($orderRequest, $this->createCatalogProduct(english: 'Augmentin 1g', arabic: 'أوجمنتين 1 جم'));
+        $log = Log::spy();
+
+        // The list is an empty last page, not a server error
+        Sanctum::actingAs($this->customer);
+        $this->getJson(self::CUSTOMER_URL)
+            ->assertOk()
+            ->assertJsonCount(0, 'data')
+            ->assertJsonPath('links.next', null)
+            ->assertJsonPath('meta.next_cursor', null);
+
+        // The unreachable tenant is logged as an error with its id
+        $log->shouldHaveReceived('error')->withArgs(fn (string $message, array $context = []): bool => (string) ($context['tenant_id'] ?? '') === (string) $this->tenant->id)->atLeast()->once();
+    }
+
+    /**
+     * @group pharmacy-stock
+     * @group pharmacy-stock-u
+     * @group pharmacy-stock-u2
+     */
+    public function test_add_item_is_refused_as_out_of_stock_and_logs_the_tenant_when_its_database_is_unreachable(): void
+    {
+        // The customer's open request in Smouha and a product its insurance company covers; every pharmacy serving Smouha belongs to the unreachable tenant
+        Queue::fake();
+        $orderRequest = $this->createOrderRequest($this->customer, OrderRequestStatus::OPEN, $this->locations['Smouha']['key']);
+        $product = $this->createCatalogProduct(english: 'Panadol 500', arabic: 'بنادول 500');
+        $this->coverProductFor($orderRequest, $product);
+        $log = Log::spy();
+
+        // The item is refused on quantity with the out-of-stock message, not a server error
+        Sanctum::actingAs($this->customer);
+        $this->withHeader('Accept-Language', 'en')
+            ->postJson('/api/v1/customer/order-requests/items', ['product_id' => $product->id, 'quantity' => 1])
+            ->assertUnprocessable()
+            ->assertJsonPath('errors.0.key', 'quantity')
+            ->assertJsonPath('errors.0.errors.0', 'Panadol 500 is not available in this quantity at any pharmacy that delivers to your area.');
+
+        // No line is written, and the unreachable tenant is logged as an error with its id
+        $this->assertDatabaseMissing('order_request_items', ['order_request_id' => $orderRequest->id], 'landlord');
+        $log->shouldHaveReceived('error')->withArgs(fn (string $message, array $context = []): bool => (string) ($context['tenant_id'] ?? '') === (string) $this->tenant->id)->atLeast()->once();
+    }
 }
```

### tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php (+369 -0)
```diff
(diff of 375 lines cut: 1 changed places; the first 100 lines, then the hunk headers)
diff --git a/tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php b/tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php
new file mode 100644
index 000000000..1d0be84d4
--- /dev/null
+++ b/tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php
@@ -0,0 +1,369 @@
+<?php
+
+declare(strict_types=1);
+
+namespace Tests\Landlord\Http\Api\V1;
+
+use App\Enum\OrderRequestStatus;
+use App\Enum\Status;
+use App\Models\Landlord\Customer;
+use App\Models\Landlord\OrderRequest;
+use App\Models\Landlord\OrderRequestItem;
+use App\Models\Landlord\Product;
+use App\Models\Landlord\Tenant;
+use App\Models\Tenant\InsuranceCompany;
+use Illuminate\Support\Facades\Queue;
+use Illuminate\Testing\TestResponse;
+use Laravel\Sanctum\Sanctum;
+use Tests\Landlord\BaseLandlordTestCase;
+use Tests\Landlord\Traits\CreatesOrderRequests;
+use Tests\Landlord\Traits\SetsUpCustomerPharmacyPool;
+use Tests\Landlord\Traits\StocksPharmacyItems;
+use Tests\Landlord\Traits\WithTenantDatabase;
+
+/**
+ * The customer's pharmacy list reads pharmacy stock: a pharmacy is listed only when it can fill at least one line of the customer's open order request, with a stock block per pharmacy.
+ *
+ * Every test starts from the location and pharmacy pool of SetsUpCustomerPharmacyPool. Three pharmacies of one tenant serve Smouha: main (Egypt fee 500), falls_back (Alexandria fee 80)
+ * and free_delivery (Smouha fee 0), in that id order. The pool's tenant uses the shared test tenant database, so the stock saved for it rolls back with each test.
+ * The customer has an open request in Smouha, and the tenant supports its insurance company. Stock is in small units; a line's quantity is in large units (stock ÷ dosage_form_count).
+ */
+class CustomerPharmacyStockTest extends BaseLandlordTestCase
+{
+    use CreatesOrderRequests;
+    use SetsUpCustomerPharmacyPool;
+    use StocksPharmacyItems;
+    use WithTenantDatabase;
+
+    private const CUSTOMER_URL = '/api/v1/customer/pharmacies';
+
+    private const GENERAL_URL = '/api/v1/pharmacies';
+
+    private Customer $customer;
+
+    private OrderRequest $orderRequest;
+
+    private InsuranceCompany $tenantInsuranceCompany;
+
+    /** @var array<string, string> tenant pharmacy ids of the serving pool pharmacies, by short name */
+    private array $tenantPharmacies = [];
+
+    private Product $panadol;
+
+    private Product $augmentin;
+
+    private Product $brufen;
+
+    protected function setUp(): void
+    {
+        parent::setUp();
+        Queue::fake();
+
+        // The pool hangs on the test tenant itself, so its stock rows roll back with the test
+        $testTenant = Tenant::current();
+        $this->assertInstanceOf(Tenant::class, $testTenant);
+        $this->setUpCustomerPharmacyPool(tenant: $testTenant);
+
+        // Each of the three pharmacies that serve Smouha gets its own tenant pharmacy
+        foreach (['main', 'falls_back', 'free_delivery'] as $name) {
+            $this->tenantPharmacies[$name] = $this->linkTenantPharmacy($this->tenant, $this->pharmacies[$name]);
+        }
+
+        // The customer has an open request in Smouha, and the tenant supports its insurance company
+        $this->customer = $this->createCustomer();
+        $this->orderRequest = $this->createOrderRequest($this->customer, OrderRequestStatus::OPEN, $this->locations['Smouha']['key']);
+        $this->tenantInsuranceCompany = InsuranceCompany::factory()->active()->create(['template_insurance_company_id' => $this->orderRequest->insurance_company_id]);
+
+        // The three products of the scenarios, with the small units in one large unit
+        $this->panadol = $this->createCatalogProduct(english: 'Panadol 500', arabic: 'بنادول 500', dosageFormCount: 20);
+        $this->augmentin = $this->createCatalogProduct(english: 'Augmentin 1g', arabic: 'أوجمنتين 1 جم', dosageFormCount: 14);
+        $this->brufen = $this->createCatalogProduct(english: 'Brufen 400', arabic: 'بروفين 400', dosageFormCount: 30);
+
+        // Names in the stock block follow the request's language
+        $this->withHeader('Accept-Language', 'en');
+    }
+
+    /**
+     * @group pharmacy-stock
+     * @group pharmacy-stock-l
+     * @group pharmacy-stock-l1
+     * @group pharmacy-stock-l9
+     * @group pharmacy-stock-l10
+     * @group pharmacy-stock-l11
+     */
+    public function test_customer_list_shows_each_pharmacys_stock_and_drops_pharmacies_that_fill_no_line(): void
...
@@ -0,0 +1,369 @@
```

### tests/Landlord/Traits/CreatesOrderRequests.php (+49 -0)
```diff
diff --git a/tests/Landlord/Traits/CreatesOrderRequests.php b/tests/Landlord/Traits/CreatesOrderRequests.php
index 3262a483b..9098e3cdb 100644
--- a/tests/Landlord/Traits/CreatesOrderRequests.php
+++ b/tests/Landlord/Traits/CreatesOrderRequests.php
@@ -5,13 +5,17 @@
 namespace Tests\Landlord\Traits;
 
 use App\Enum\OrderRequestStatus;
+use App\Models\Landlord\ContractedCategory;
 use App\Models\Landlord\Customer;
 use App\Models\Landlord\CustomerInsuranceCard;
 use App\Models\Landlord\InsurancePaymentContribution;
 use App\Models\Landlord\InsurancePaymentType;
 use App\Models\Landlord\MedicalInsuranceCompany;
 use App\Models\Landlord\OrderRequest;
+use App\Models\Landlord\OrderRequestItem;
 use App\Models\Landlord\Pharmacy;
+use App\Models\Landlord\Product;
+use Illuminate\Support\Str;
 
 /**
  * Builds customers and order requests (with the insurance card and company every request needs) in the landlord database.
@@ -62,4 +66,49 @@ protected function createOrderRequest(Customer $customer, OrderRequestStatus $st
 
         return $orderRequest;
     }
+
+    /**
+     * An active global product priced 50, with its English and Arabic names and the number of small units in one large unit.
+     */
+    protected function createCatalogProduct(string $english, string $arabic, int $dosageFormCount = 20): Product
+    {
+        /** @var Product $product */
+        $product = Product::factory()->active()->create([
+            'masterfile_id' => (string) Str::ulid(),
+            'name' => ['en' => $english, 'ar' => $arabic],
+            'consumer_price' => 50,
+            'dosage_form_count' => $dosageFormCount,
+            'tenant_id' => null,
+        ]);
+
+        return $product;
+    }
+
+    /**
+     * Puts the product in a new contracted category of the request's insurance company, so the request's card covers it.
+     */
+    protected function coverProductFor(OrderRequest $orderRequest, Product $product): void
+    {
+        /** @var ContractedCategory $category */
+        $category = ContractedCategory::factory()->create(['is_active' => true, 'tenant_id' => null]);
+        MedicalInsuranceCompany::query()->findOrFail($orderRequest->insurance_company_id)->contractedCategories()->attach($category->id, ['ulid' => (string) Str::ulid(), 'commission_rate' => 10, 'rx_commission_rate' => 5]);
+        $product->contractedCategories()->attach($category->id);
+    }
+
+    /**
+     * Adds a line priced 50 a unit to the request. Lines keep the order they are added in.
+     */
+    protected function addOrderRequestLine(OrderRequest $orderRequest, Product $product, float $quantity = 1): OrderRequestItem
+    {
+        /** @var OrderRequestItem $line */
+        $line = OrderRequestItem::query()->create([
+            'order_request_id' => $orderRequest->id,
+            'product_masterfile_id' => $product->masterfile_id,
+            'quantity' => $quantity,
+            'unit_price' => 50,
+            'subtotal' => round(50 * $quantity, 2),
+        ]);
+
+        return $line;
+    }
 }
```

### tests/Landlord/Traits/SetsUpCustomerPharmacyPool.php (+5 -2)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -29,14 +29,17 @@ trait SetsUpCustomerPharmacyPool
```

### tests/Landlord/Traits/StocksPharmacyItems.php (+114 -0)
```diff
(not shown: the total size limit was reached; hunk headers only)
@@ -0,0 +1,114 @@
```


## What to return

When you are done, reply with one JSON object and nothing else (a ```json block is fine):

```json
{
  "findings": [ <finding objects as above> ],
  "corrections": [
    {"file": "path of a change-map entry that is wrong or shallow", "what": "the corrected text", "why": "the corrected reason",
     "methods": [{"name": "create()", "does": "..."}], "watch_out": ["the file's full list of watch-out points after your correction"],
     "dropped": ["each point of the map that turned out wrong, in a few words, so it is removed everywhere it appears"]},
    {"route": "a route or screen of the change map", "what_changed": "...", "risk": "high | medium | low", "risk_reason": "...",
     "qc": ["the full list of QC tests for the route after your correction, one per item"]},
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
  step 5", "no change needed".
- Give the full new list for `watch_out` (an empty list when nothing unusual is left) and for a route's `qc`.
- Put every point the map got wrong in `dropped`, a few words each, so the script takes it out of every place that
  repeats it (the top list, other routes' QC tests). Leave out what you only confirmed: a correction is only for an
  entry that is wrong or shallow.
- Keep it short: one or two sentences for `what`, one for `why`, one sentence per list item.

You are the deep check of a pull request review. Other reviewers have read the change; your job is the part where
mistakes cost the most: every changed place in code that touches money, permissions, landlord-tenant sync or
migrations, every spot a reviewer flagged, and every Critical or Major finding, which you confirm, downgrade or
reject.

You may read anything in the worktree (the current directory) and run read-only git commands. You may not change any
file. The change is `git diff 7663c9618fd3110dcadb9e2689c110d528292087...a3ce4bcaa148cb882d5026882a301c7bd402e09b`.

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

## The change map

# What changed: Consumer App [17705] |  Customer pharmacy stock validation (STG)

> **Read this first.** The map of PR 17173 (pivot/stg/17705-customer-pharmacy-stock-validation into staging): 15 files, 1334 lines added and 102 removed, up to commit `a3ce4bcaa1`.
> Drafted by claude-haiku-5-5 from the diff. Entries marked *corrected* were fixed by a reviewer or the deep check after reading the code.

## What this PR does

The customer app now checks pharmacy stock in two places. The pharmacy list keeps only the pharmacies that can fill at least one line of the customer's open order request, and shows how many lines each one fills and which lines are missing. Adding a new line, or raising a line's quantity, is refused when the selected pharmacy (or, with none selected, every pharmacy serving the area) can't hold that quantity. The fill rule now lives in one new service, which checkout also uses.

## Files, by layer

### Resources

- `app/Http/Resources/Landlord/Api/V1/PharmacyResource.php` (changed): Adds a `stock` key, built by the new private method `stock()`. It holds `available_items_count`, `requested_items_count` and `missing_items` (each with `product_id` and `name`). The key only appears when the list has loaded the `availableItems` relation, so other callers of this resource don't get it. Why: The customer's pharmacy list needs to show, per pharmacy, which order lines it can fill, without showing stock quantities. **Unusual:** A missing product name falls back to the product's masterfile id, so the customer could see an id. On the general pharmacy list the `stock` key is left out entirely, not sent as null.

### Services

- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php` (changed): Removes its private `availableItems()` method and the `PharmacyItemService` dependency. `pharmacyPrices()` now reads stock through `PharmacyStockAvailabilityService`, and `handle()` and `loadAvailability()` call that service's `availableItems()`. Why: Checkout, the item writes and the pharmacy list must all apply the same fill rule, so the rule now has one owner. **Unusual:** The moved rule also refuses trashed products. Checkout already drops trashed products before this point, so its results shouldn't change. The feature doc calls this a no-behavior-change move, and that only holds because of that earlier filter.
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php` (changed): Adds the private `validateStock()` method, which runs after `validateProduct()` and before the order request lock. It refuses a new line, or a quantity above the saved one, when the fill check fails. The message names the product and says whether the selected pharmacy or any serving pharmacy was checked. Why: A line that no pharmacy can fill should be refused when it is added, not when the customer submits. **Unusual:** If there is no open request and no default address, the location id becomes an empty string. The refusal then says no pharmacy delivers to the area, instead of saying the address is missing. The diff also doesn't show whether the ownership check runs before this method.
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php` (new): New service, 162 lines, and the one owner of the fill rule. `pharmacyItems()` reads the stock rows (`PharmacyItem`, one per pharmacy and landlord item) for several tenant pharmacies in one query. `availableItems()` is the rule itself: the item is active, not on stop-selling, priced above 0, and its stock in large units covers the quantity. `fillableItemsByPharmacy()` visits one tenant, checks it supports the insurance company, reads the stock, and returns the fillable lines per pharmacy, or null if the tenant is missing, unsupported or unreachable. `handle()` walks the serving tenants one by one and stops at the first that can fill the line. Why: The list, the item writes and checkout must agree. A pharmacy shown as able to fill a line must also pass when the customer picks it. **Unusual:** `handle()` carries a TODO: a refusal visits every serving tenant in turn, so its wait grows with the number of tenants in the area. The stock is read before the save and nothing locks it, so stock can fall before submit (submit re-checks). `fillableItemsByPharmacy()` catches any error from a tenant visit and treats that tenant as unable to fill anything. Only a log line records it, so a broken tenant quietly disappears from the list.
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php` (changed): Adds the private `validateStock()` method, which runs before the database transaction. It only checks when the quantity goes up on an open request, for a product that exists and isn't trashed. It uses the request's selected pharmacy, or all serving pharmacies when none is selected. Why: Raising a quantity must not leave a line that no pharmacy can fill. Lowering a quantity is never refused, so a customer can't get stuck with an item. **Unusual:** The open-status check happens before the lock. If the request is submitted in between, the 404 under the lock is the only guard. Note that this method's status check is what makes non-open requests skip the stock check.
- `app/Services/Landlord/BusinessServices/Customer/Pharmacy/ListServingPharmaciesForCustomerService.php` (changed): The constructor drops `InsuranceCompanyService` and `TenantService` and adds `ProductService` and `PharmacyStockAvailabilityService`. `handle()` loads the open request's lines and their products first. On the first meeting with a tenant, it reads that tenant's serving pharmacies and their fill results in one visit. It keeps a pharmacy only when it fills at least one line, and attaches `availableItems` and `missingItems` to each pharmacy on the page. The private `tenantSupportsInsurance()` is replaced by the new private `requestProducts()`, which also loads deleted products so a missing line still has a name. Why: The customer should see only pharmacies that can help with the open request, and see which lines each one is missing. **Unusual:** The lines and products are loaded even when insurance support is inactive, which adds queries to every call. When the request has no lines, the list is unchanged, with no stock filter and no `stock` block. An unreachable tenant's pharmacies are dropped from the list without any error for the customer.

### Config

- `lang/ar/app.php` (changed): Adds two Arabic refusal messages under the order request errors: `product_out_of_stock` (no serving pharmacy can fill this quantity) and `product_out_of_stock_at_selected_pharmacy` (the selected pharmacy can't fill it). Why: The customer app shows these to Arabic-speaking customers when a line is refused.
- `lang/en/app.php` (changed): Adds the same two refusal messages in English, with the product name as a placeholder. Why: The customer app shows these to English-speaking customers when a line is refused.

### Tests

- `tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php` (changed): Uses the new `StocksPharmacyItems` trait. `setUp()` now creates a background pharmacy that stocks every covered product, so existing item-write tests still pass. New tests cover the quantity limit (with 50 small units and 20 per large unit, 2.5 is accepted and 2.51 is refused), the order of checks (coverage before stock), and the English and Arabic refusal messages. Why: Item writes now depend on stock, so the tests have to set stock up. **Unusual:** The background pharmacy is created for every test in the class, so older tests now depend on it. The diff is cut short, so I only saw the first part of the new tests.
- `tests/Landlord/Http/Api/V1/CustomerPharmacyListTest.php` (changed): Adds two tests. The first checks that a list with lines, where every serving tenant's database is unreachable, returns an empty last page with a 200 and logs the tenant id. The second checks that adding an item is refused as out of stock in the same setup, and logs the tenant id. Why: An unreachable tenant must not turn into a server error for the customer. **Unusual:** The unreachable case depends on a tenant database that doesn't exist.
- `tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php` (new): New, 359 lines. It covers the pharmacy list and the `stock` block across the scenarios. The fixture is three pharmacies of one tenant serving Smouha, with different delivery fees, and a customer with an open request there. Why: It proves the list's filter, counts and ordering against real stock rows. **Unusual:** The fixture stores its stock in the shared test tenant database, so it depends on the rollback to clean up. I did not open `WithTenantDatabase` to confirm that rollback. The group tags such as `pharmacy-stock-l11` and `pharmacy-stock-w1` point at a scenario list that is not in this PR, so a reader can't look them up.
- `tests/Landlord/Traits/CreatesOrderRequests.php` (changed): Adds three helpers. `createCatalogProduct()` makes an active global product with English and Arabic names and a set number of small units per large unit. `coverProductFor()` puts a product in a contracted category of the request's insurance company. `addOrderRequestLine()` writes a line to a request. Why: The stock tests need products that are covered and priced in the same way.
- `tests/Landlord/Traits/SetsUpCustomerPharmacyPool.php` (changed): `setUpCustomerPharmacyPool()` takes an optional existing tenant. When one is given, the helper uses it instead of creating a new one. Why: Tenants must have unique database names, so the stock tests reuse the shared test tenant's database. **Unusual:** When an existing tenant is passed, the `name` and `type` attributes are not applied to it. The helper does not check that the tenant is the right type for a serving pool.
- `tests/Landlord/Traits/StocksPharmacyItems.php` (new): New trait with four helpers. `stockPharmacyItem()` and `changePharmacyItemStock()` write stock rows. `linkTenantPharmacy()` creates a tenant pharmacy and points a landlord pharmacy at it. `countPharmacyItemQueries()` counts the queries that read `pharmacy_items`. Every write runs inside its tenant, and `runInTenant()` asserts it is inside the rollback transaction. Why: Stock tests need real tenant stock rows, and the query counter checks that the tenant is visited once. **Unusual:** `countPharmacyItemQueries()` adds a query listener that is never removed, so later queries in the same process are counted too (the method's own comment says so). When no tenant was current, `runInTenant()` calls `DB::setDefaultConnection('landlord')`, which is a global change.

### Other

- `docs/feature/customer-pharmacy-stock-validation.md` (new): New feature doc for story 17705. It covers the fill rule, the pharmacy list, the item-write refusals, the walk cost, the out-of-scope items and the file map. Why: It is the design record that the code and tests follow. **Unusual:** Its status line says 'shipped' and is dated 2026-12-10, but this PR is still open into staging. It also says checkout has no behavior change, which holds only because of the earlier trashed-product filter.

## Routes and screens affected

| Route or screen | What changed | How risky | What QC should test |
|---|---|---|---|
| GET /api/v1/customer/pharmacies (Customer > Pharmacies list) | When the open order request has lines, the list keeps only pharmacies that fill at least one line. Each pharmacy gets a `stock` block with the number of lines it fills, the number requested, and the missing lines. With no lines, the list is the same as before. | medium: The list decides which pharmacy the customer can pick. A wrong filter hides a valid pharmacy or shows one that can't fill the request. Submit still checks stock, so a wrong result shows up as a failed submit. | 1) Open request with 3 lines, where one pharmacy fills 2 of them: the pharmacy appears with available_items_count 2, requested_items_count 3, and one missing item. 2) A pharmacy that fills none of the lines is not in the list. 3) A request with no lines returns the list with no `stock` key. 4) Stock 50 small units, 20 per large unit: the pharmacy fills 2.5 large units, so it is listed for a 2.5 line and dropped for a 2.51 line. 5) Make one tenant's database unreachable: the list returns 200 with no pharmacies from that tenant, and the error is logged. 6) Page through the list with the cursor: no duplicates and no gaps. 7) Arabic and English product names follow the request language. |
| POST /api/v1/customer/order-requests/items (Customer > Add item to order request) | A new line, or a quantity above the saved one, is refused with a 422 on `quantity` when the selected pharmacy (or no serving pharmacy, if none is selected) can't fill it in that quantity. Coverage is still checked first. | medium: A wrong refusal stops a valid line from being added. A missed refusal lets an unfillable line into the request, where submit then fails. | 1) Add 2.5 large units of a product held at 50 small units with 20 per large unit: accepted. Add 2.51: refused on `quantity` with the message in the request's language. 2) With a pharmacy selected, a line only that pharmacy would fill is refused when a different pharmacy is selected. 3) A product with no pharmacy item is refused as out of stock. 4) A product the insurance company doesn't cover is refused for coverage, not stock. 5) With no default address, the refusal text should be checked; it currently says no pharmacy delivers to the area. 6) Make a tenant unreachable: the add is refused as out of stock, not a 500, and the error is logged. |
| PATCH /api/v1/customer/order-requests/items/{item} (Customer > Change item quantity) | A quantity increase on an open request is refused with the same stock messages. Lowering a quantity, or keeping it the same, is never refused. A request that isn't open still returns 404. | medium: Raising a quantity that can't be filled gets through if the check is wrong. Blocking a decrease would leave the customer stuck with an item. | 1) Raise a 2.5 line to 2.5 with stock of 2.5: accepted. Raise it to 2.51: refused. 2) Lower a line from 2.51 to 1: accepted, even if no pharmacy holds 2.51. 3) Raise a quantity on a submitted request: 404, with no stock check error. 4) Raise a quantity for a product that was deleted from the catalog: no stock refusal here, and the request is left as it was. |
| Order request checkout totals and availability (called from OrderRequestController, CustomerAddressController and CustomerInsuranceCardController) | Checkout's fill rule now comes from `PharmacyStockAvailabilityService`. The rule is unchanged, apart from the trashed-product check, which checkout already applies earlier. | medium: Checkout decides which lines count toward the total and which block submit. A change in the rule would change prices or availability. | 1) Compare the totals and availability of a request before and after this change for a mix of available, out-of-stock and deleted products. They should match. 2) Submit with a line whose stock was reduced after it was added: submit is refused with `pharmacy_item_unavailable`. |
| GET /api/v1/pharmacies (general pharmacy list, out of scope) | Nothing for users. `PharmacyResource` gets a `stock` key, but it only appears when the list has loaded the relation, which this list does not do. | low: Shared resource, so a change in the key logic could leak into this list. | Compare the JSON of this list before and after: there should be no `stock` key anywhere. |

## Unusual things worth a look

- The stock check on item writes visits every serving tenant one at a time, before the order request lock, and a refusal means all of them are visited. The wait grows with the number of tenants in the area. The TODO in `PharmacyStockAvailabilityService::handle()` is the known gap.
- Stock is read before the save and nothing locks it, so stock can fall between the add and the submit. Submit re-checks stock, which is why this is accepted. The feature doc says so.
- `fillableItemsByPharmacy()` catches every error from a tenant visit and treats that tenant as unable to fill. A broken tenant disappears from the list and the refusals with only a log line, so the customer sees no sign of it.
- With no open request and no default address, the add-item refusal names the product as not available in any pharmacy that delivers to the area. The real cause is the missing address, which the message doesn't say.
- The ownership check in `UpdateOrderRequestItemService` is not in the diff. The reviewer should confirm that ownership is checked before `validateStock()` runs, so a user who doesn't own the request never gets a stock answer.
- The customer list now loads order request lines and products even when insurance support is inactive, so every call makes extra queries.
- Tests store stock in the shared test tenant database and depend on the rollback to clean it up. Passing an existing tenant to `setUpCustomerPharmacyPool()` skips its name and type. I did not open `WithTenantDatabase` to confirm the rollback, and per the repo rules any test data that persists between tests is an escalation.
- Two helpers change global test state: `countPharmacyItemQueries()` leaves a query listener running, and `runInTenant()` can call `DB::setDefaultConnection('landlord')`.
- Group tags such as `pharmacy-stock-l11` and `pharmacy-stock-w1` point to a scenario list outside this PR, so the reader can't look them up.
- The feature doc says the status is 'shipped' (dated 2026-12-10), but this PR is still open into staging.

The diff of 2 large file(s) was cut short for the draft: `tests/Landlord/Http/Api/V1/CustomerOrderRequestTest.php`, `tests/Landlord/Http/Api/V1/CustomerPharmacyStockTest.php`.


## Rule files (read the ones that match the places you check)

- `docs/rules/exemplars.md`
- `docs/rules/general.md`
- `docs/rules/php-layers.md`

## Changed places in money, permission, sync and migration code (check every one, flagged or not)

- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php:112-112` (money)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php:222-222` (money)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php:250-250` (money)
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CalculateOrderRequestCheckoutService.php:260-261` (money)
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

- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php:53`: The add-item path loads the product's landlord Item with the soft-delete scope on ('item:id,itemable_id,itemable_type'). The pharmacy list (ListServingPharmaciesForCustomerService::requestProducts()) and UpdateOrderRequestItemService load it with soft-deleted Items included. If a product can stay active while its Item row is soft-deleted, the list shows a pharmacy as able to fill that product, but adding it is refused as out of stock. That breaks the story's 'consistent between the pharmacy listing, cart and order placement'. I couldn't tell whether that state happens in production.
- `app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php:98`: fillableItemsByPharmacy() switches the current tenant and puts back the previous one in finally. Every caller I traced (both item writes and the list) calls it outside a transaction, with no tenant current. If a future caller uses it inside a tenant context or a landlord transaction, the catch-all Throwable would hide connection errors.

## Findings to rule on (each has a `ref` number you use in `rulings`)

None.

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
  "corrections": [ <corrections to the change map, same shapes as the reviewers use: {"file", "what", "why", "unusual"}, {"route", ...} or {"summary"}> ],
  "cleared": ["file:lines · why it is safe, one line each"],
  "not_verified": ["what you could not settle and what would settle it"]
}
```

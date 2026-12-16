You are settling the open comment threads of a pull request that is being reviewed again. Each thread below raised a
problem in an earlier round. The author may have pushed a fix since, replied to the thread, or both. Your job is to
say, for every thread, whether the problem is now fixed, using the code at the PR's latest commit.

You may read anything in the worktree (the current directory) and run read-only git commands. You may not change any
file. The PR's latest commit is `b2d51d3b65ed7e7e75670256fdb1500448cc0891`; read a file there with `git show b2d51d3b65ed7e7e75670256fdb1500448cc0891:<path>` when the excerpt below is
not enough. Look for the problem itself, not only the line it was attached to: code moves, and a fix can sit in
another method or file.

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

## How to settle each thread

Give every thread exactly one settlement:

- `fixed`: the problem the thread describes can no longer happen. Say what changed, in plain words.
- `not fixed`: the problem is still there. Say what is still missing and why it matters, briefly.
- `partly fixed`: some of it is fixed, some is not. Say what changed and what is still missing.
- `disputed`: someone replied on the thread disagreeing (it is not a bug, it is on purpose, it is handled
  elsewhere) and did not change the code to fix it. Weigh their argument honestly against the code: read what they
  point at. Say plainly whether it holds (`holds`: true means they are right and the concern can be dropped; false
  means the concern stands, and say why).

A reply that only says "fixed" or "done" is not proof: check the code. A thread you can not settle from the code
still gets your best settlement, with what you could not check said in `reason`.

`reason` is one paragraph for the owner, who has not read the code: which class and method, what it does now, and
why that settles the thread. `what_changed`, `missing`, `why_it_matters` and `answer` may be sent to the PR's author
as a reply, so write them as one person to another: plain, short, polite, with no internal labels, no thread ids, no
review stage or model names.

## The pull request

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

## The threads

### Thread ref 1

Posted by Mustafa (this review tool, in an earlier round), on `app/Http/Resources/Landlord/Api/V1/PharmacyResource.php:57`.

Comments, oldest first:

1. **Mustafa:** **Major** The pharmacy list's missing items carry a product id the customer app has never seen, so it can't match them to cart lines
   
   **What's wrong:** `stock()` writes each missing line as `'product_id' => (string) $item->product_masterfile_id`, which is the product's MasterFile id. Everywhere else in the customer API, a product is identified by its landlord primary key. `ProductResource` (used for each cart line's `product`) exposes only `'id' => $product->id`. `POST /customer/order-requests/items` takes `product_id` and looks it up with `ProductService::findById`, so it also means the primary key. No resource under `app/Http/Resources` exposes a masterfile id anywhere else, so the app has nothing to compare this value against. The block also doesn't include the order request item's own `id`, which `PATCH` and `DELETE /customer/order-requests/items/{item}` need. Only the name is usable.
   **Why it matters:** The story asks that the customer can see which items a pharmacy is missing and can update or remove them. The natural way for the app to do that is to look up `missing_items[].product_id` among the cart's `items[].product.id`, or to call `items/{item}` with it. Both silently find nothing, because the two ids are different values with the same field name. The customer then sees a missing-items list they can't act on, or the app shows every line as available.
   **How likely:** happens in normal use
   **How to fix:** Return the identifiers the app already uses: the order request item `id` (so the app can call `PATCH` or `DELETE items/{item}` directly) and the product primary key as `product_id`. The list already selects the item `id`, and `requestProducts()` loads full product rows, so both values are there. Update the feature doc's JSON example and the tests that assert `product_id` is the masterfile id.
   
   An example, not meant to be pasted as is: replace the parts in `<...>` with the real values.
   
   ```php
   'missing_items' => $missingItems->map(fn (OrderRequestItem $item): array => [
       'id' => (string) $item->id,
       'product_id' => $item->product?->id,
       'name' => (string) ($item->product?->name ?? $item->product_masterfile_id),
   ])->all(),
   ```
2. **Ahmed Bakr:** Fixed in bdc7fd562. Each `missing_items` entry is now `{ id, product_id, name }`: `id` is the order request item, so the app can call `PATCH` or `DELETE items/{item}` directly, and `product_id` is the product's primary key, the same value as `items[].product.id`. I changed `CustomerPharmacyStockTest` to expect both ids first and watched it fail on the masterfile id, then fixed `PharmacyResource::stock()`. The JSON example in the feature doc matches.

The code now:

`app/Http/Resources/Landlord/Api/V1/PharmacyResource.php` lines 42-64 at `b2d51d3b65` (the thread's line may have moved since it was posted):
```
   42      }
   43  
   44      /**
   45       * @return array{available_items_count: int, requested_items_count: int, missing_items: list<array{id: string, product_id: string|null, name: string}>}
   46       */
   47      private function stock(): array
   48      {
   49          /** @var Collection<int, OrderRequestItem> $availableItems */
   50          $availableItems = $this->resource->getRelation('availableItems');
   51          /** @var Collection<int, OrderRequestItem> $missingItems */
   52          $missingItems = $this->resource->getRelation('missingItems');
   53  
   54          return [
   55              'available_items_count' => $availableItems->count(),
   56              'requested_items_count' => $availableItems->count() + $missingItems->count(),
   57              'missing_items' => $missingItems->map(fn (OrderRequestItem $item): array => [
   58                  'id' => $item->id,
   59                  'product_id' => $item->product?->id,
   60                  'name' => (string) ($item->product?->name ?? $item->product_masterfile_id),
   61              ])->all(),
   62          ];
   63      }
   64  }
```

How `app/Http/Resources/Landlord/Api/V1/PharmacyResource.php` changed since the thread was posted (`a3ce4bcaa1` to now):

```diff
diff --git a/app/Http/Resources/Landlord/Api/V1/PharmacyResource.php b/app/Http/Resources/Landlord/Api/V1/PharmacyResource.php
index 04959bceb..f35ececd8 100644
--- a/app/Http/Resources/Landlord/Api/V1/PharmacyResource.php
+++ b/app/Http/Resources/Landlord/Api/V1/PharmacyResource.php
@@ -42,7 +42,7 @@ public function toArray(Request $request): array
     }
 
     /**
-     * @return array{available_items_count: int, requested_items_count: int, missing_items: list<array{product_id: string, name: string}>}
+     * @return array{available_items_count: int, requested_items_count: int, missing_items: list<array{id: string, product_id: string|null, name: string}>}
      */
     private function stock(): array
     {
@@ -55,7 +55,8 @@ private function stock(): array
             'available_items_count' => $availableItems->count(),
             'requested_items_count' => $availableItems->count() + $missingItems->count(),
             'missing_items' => $missingItems->map(fn (OrderRequestItem $item): array => [
-                'product_id' => (string) $item->product_masterfile_id,
+                'id' => $item->id,
+                'product_id' => $item->product?->id,
                 'name' => (string) ($item->product?->name ?? $item->product_masterfile_id),
             ])->all(),
         ];
```

### Thread ref 2

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php:134`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Minor** A refused add or raise visits every serving tenant database, one by one, inside the request
   
   On a miss, the common refusal, `anyServingPharmacyCanFill` switches to each tenant serving the area and runs the insurance check and the stock query before it can answer 422. The early stop only helps when some pharmacy can fill the line, so the latency of a refusal grows with the number of tenants in the area.
   
   Not needed for this merge. When tenants per area grow, cap the walk or cache the `(tenant, insurance company)` support check per request, or note the expected tenant count in the feature doc.
2. **Ahmed Bakr:** Left for later as you suggested. There's a TODO above the tenant walk in `handle()`, and a "Walk cost" note in the feature doc that explains the limit and the two options: cap the walk, or cache each tenant's insurance check per request.
3. **rami.amro.ahmed:** Re-checked at b2d51d3: deferred as agreed. The TODO above the tenant walk and the doc's Walk cost note record the limit. Staying open as a reminder, not blocking.

The code now:

`app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php` lines 119-149 at `b2d51d3b65` (the thread's line may have moved since it was posted):
```
  119                  $fillable[(string) $pharmacy->id] = $this->availableItems($items, $products, $stock->get((string) $pharmacy->tenant_pharmacy_id, new Collection));
  120              }
  121  
  122              return $fillable;
  123          } catch (Throwable $e) {
  124              logger()->error(sprintf('%s: %s on file %s line %s', __METHOD__, $e->getMessage(), $e->getFile(), $e->getLine()), ['tenant_id' => $tenant->id]);
  125  
  126              return null;
  127          } finally {
  128              $previousTenant === null ? Tenant::forgetCurrent() : $previousTenant->makeCurrent();
  129          }
  130      }
  131  
  132      /**
  133       * Whether the selected pharmacy, or with none selected any pharmacy serving the location, can fill the quantity of the product; only tenants that support the insurance company count.
  134       * Tenants are visited one at a time and the walk stops at the first that can.
  135       */
  136      public function handle(Product $product, float $quantity, string $locationId, string $insuranceCompanyId, ?string $pharmacyId = null): bool
  137      {
  138          $locationIds = $this->locationService->getAncestorsAndSelfIds($locationId);
  139          if ($locationIds === []) {
  140              return false;
  141          }
  142  
  143          $line = (new OrderRequestItem)->forceFill(['product_masterfile_id' => $product->masterfile_id, 'quantity' => $quantity]);
  144          $items = new Collection([$line]);
  145          $products = new Collection([$product->masterfile_id => $product]);
  146          // TODO: a refusal visits every serving tenant one by one, so its wait grows with the tenants in the area; cap the walk or cache each tenant's insurance check once areas have many tenants.
  147          $pharmaciesByTenant = $this->pharmacyService->getPharmaciesServingLocations($locationIds)
  148              ->when($pharmacyId !== null, fn (Builder $query): Builder => $query->where('id', $pharmacyId))
  149              ->orderBy('id')
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

## What to answer

One JSON block and nothing after it. One entry per thread, with its `ref`:

```json
{"settlements": [
  {"ref": 1, "status": "fixed | not fixed | partly fixed | disputed",
   "reason": "one paragraph for the owner",
   "what_changed": "what the author changed (fixed, partly fixed), else empty",
   "missing": "what is still missing (not fixed, partly fixed), else empty",
   "why_it_matters": "why the missing part matters, one or two sentences (not fixed, partly fixed), else empty",
   "author_point": "the author's argument in one sentence (disputed), else empty",
   "holds": true,
   "answer": "the reply to the author (disputed): accept their point, or explain plainly why the concern stands"}
]}
```

`holds` is only for `disputed`; use null otherwise.

You are settling the open comment threads of a pull request that is being reviewed again. Each thread below raised a
problem in an earlier round. The author may have pushed a fix since, replied to the thread, or both. Your job is to
say, for every thread, whether the problem is now fixed, using the code at the PR's latest commit.

You may read anything in the worktree (the current directory) and run read-only git commands. You may not change any
file. The PR's latest commit is `a3ce4bcaa148cb882d5026882a301c7bd402e09b`; read a file there with `git show a3ce4bcaa148cb882d5026882a301c7bd402e09b:<path>` when the excerpt below is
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

The code now:

`app/Http/Resources/Landlord/Api/V1/PharmacyResource.php` lines 42-63 at `a3ce4bcaa1` (the thread's line may have moved since it was posted):
```
   42      }
   43  
   44      /**
   45       * @return array{available_items_count: int, requested_items_count: int, missing_items: list<array{product_id: string, name: string}>}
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
   58                  'product_id' => (string) $item->product_masterfile_id,
   59                  'name' => (string) ($item->product?->name ?? $item->product_masterfile_id),
   60              ])->all(),
   61          ];
   62      }
   63  }
```

How `app/Http/Resources/Landlord/Api/V1/PharmacyResource.php` changed since the thread was posted (`a3ce4bcaa1` to now):

(no change to this file since then)

### Thread ref 2

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php:132`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Minor · L14** Raising the quantity of a line on a submitted or cancelled request walks every tenant and answers 422 "out of stock" instead of 404
   
   `validateStock` (line 69) runs before the OPEN check in `validateBeforeUpdate` (line 147). A PATCH that raises the quantity on an item of a request in AWAITING_PHARMACY_ACCEPTANCE visits every serving tenant database. When none can fill the quantity, the caller gets `product_out_of_stock` instead of the 404 every other path returns for a request that is not open.
   
   ```suggestion
           if ($openRequest->status !== OrderRequestStatus::OPEN || $dto->quantity <= (float) $item->quantity || $product === null || $product->trashed()) {
   ```
2. **Ahmed Bakr:** Fixed in 78533cc1b. `validateStock` now returns early when the request isn't `OPEN`, so the PATCH reaches the 404 in `validateBeforeUpdate` and no tenant is visited. New test `test_raising_a_line_on_a_submitted_request_answers_not_found_without_reading_tenant_stock` submits a request, raises the line past any stock, and asserts a 404 with zero `pharmacy_items` queries.

The code now:

`app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php` lines 117-147 at `a3ce4bcaa1` (the thread's line may have moved since it was posted):
```
  117  
  118              return $orderRequest;
  119          });
  120      }
  121  
  122      /**
  123       * Refuse raising the quantity when the selected pharmacy, or with none selected every serving pharmacy, can't fill it; keeping or lowering it is never refused, and a request that isn't open is left to the 404 under the lock.
  124       * Runs before the order request lock, so tenants are never visited while it's held.
  125       *
  126       * @param  Collection<array-key, Product>  $products
  127       *
  128       * @throws ValidationException
  129       */
  130      private function validateStock(UpdateOrderRequestItemDTO $dto, OrderRequest $openRequest, OrderRequestItem $item, Collection $products): void
  131      {
  132          $product = $products->get($item->product_masterfile_id);
  133          if ($openRequest->status !== OrderRequestStatus::OPEN || $dto->quantity <= (float) $item->quantity || $product === null || $product->trashed()) {
  134              return;
  135          }
  136  
  137          $pharmacyId = $openRequest->pharmacy_id;
  138          if (! $this->stockAvailabilityService->handle($product, $dto->quantity, (string) $openRequest->location_id, (string) $openRequest->insurance_company_id, $pharmacyId)) {
  139              $message = $pharmacyId === null ? 'app.order_requests.product_out_of_stock' : 'app.order_requests.product_out_of_stock_at_selected_pharmacy';
  140              throw ValidationException::withMessages(['quantity' => [__($message, ['product_name' => $product->name])]]);
  141          }
  142      }
  143  
  144      /**
  145       * Validate ownership and the eligibility needed to recalculate an existing item.
  146       *
  147       * @param  Collection<array-key, Product>  $products
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 3

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php:197`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Major** Adding or raising a line checks every serving pharmacy instead of the one the customer already picked, so the quantity is accepted and then fails at submit
   
   A customer has pharmacy P1 selected on the open request. P1 holds 1 large unit and P2 holds 5. A POST for quantity 3 succeeds because P2 can fill it. The line comes back `is_available: false` and drops out of the totals. Changing the status to awaiting pharmacy acceptance then fails with `pharmacy_item_unavailable`. AC3 of 17705 asks to stop a quantity over stock at add time with a clear message. Here only the flag signals it, and only after the write.
   
   Also in `app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php:136`, `app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php:134`, and `test_selected_pharmacy_does_not_narrow_the_stock_check`, which pins the current behaviour, plus the matching line in `docs/feature/customer-pharmacy-stock-validation.md`.
   
   When `$openRequest?->pharmacy_id !== null`, check only that pharmacy: call `fillableItemsByPharmacy` for that one pharmacy, or give `anyServingPharmacyCanFill` an optional pharmacy filter. Keep the any-pharmacy walk when no pharmacy is selected. Then flip the test and the doc line.
2. **Ahmed Bakr:** Fixed in 78533cc1b. When the open request has a `pharmacy_id`, the check now looks at that pharmacy only: `handle()` takes an optional pharmacy id and filters the serving pharmacies to it. With no pharmacy selected it still walks every serving pharmacy. Both create and update pass it.
   
   `test_selected_pharmacy_does_not_narrow_the_stock_check` is replaced by `test_a_selected_pharmacy_alone_decides_whether_a_line_can_be_added_or_raised`, using your case: the selected pharmacy holds 1 large unit and another holds 5. POST 3 is refused, POST 1 is accepted, and PATCH to 3 is refused. The doc line is flipped.

The code now:

`app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php` lines 182-212 at `a3ce4bcaa1` (the thread's line may have moved since it was posted):
```
  182  
  183      /**
  184       * Refuse a new line, or a higher quantity on an existing one, that the selected pharmacy, or with none selected every serving pharmacy, can't fill. Runs before the order request lock, so tenants are never visited while it's held.
  185       *
  186       * @throws ValidationException
  187       */
  188      private function validateStock(CreateOrderRequestItemDTO $dto, Product $product, CustomerInsuranceCard $card, ?OrderRequest $openRequest, ?string $defaultLocationId): void
  189      {
  190          $savedQuantity = $openRequest === null ? null : $this->orderRequestItemService->getQuery(['order_request_id' => $openRequest->id])
  191              ->where('product_masterfile_id', $product->masterfile_id)
  192              ->value('quantity');
  193          if ($savedQuantity !== null && $dto->quantity <= (float) $savedQuantity) {
  194              return;
  195          }
  196  
  197          $locationId = (string) ($openRequest?->location_id ?? $defaultLocationId);
  198          $insuranceCompanyId = (string) ($openRequest?->insurance_company_id ?? $card->insurance_company_id);
  199          $pharmacyId = $openRequest?->pharmacy_id;
  200          if (! $this->stockAvailabilityService->handle($product, $dto->quantity, $locationId, $insuranceCompanyId, $pharmacyId)) {
  201              $message = $pharmacyId === null ? 'app.order_requests.product_out_of_stock' : 'app.order_requests.product_out_of_stock_at_selected_pharmacy';
  202              throw ValidationException::withMessages(['quantity' => [__($message, ['product_name' => $product->name])]]);
  203          }
  204      }
  205  
  206      /**
  207       * @param  Collection<array-key, Product>  $products
  208       */
  209      private function validateBeforeCreate(CreateOrderRequestItemDTO $dto, OrderRequest $orderRequest, Product $product, CustomerInsuranceCard $card, Collection $products, string|int|float|null $unitPrice): array
  210      {
  211          if ($orderRequest->status !== OrderRequestStatus::OPEN) {
  212              throw ValidationException::withMessages(['order_request' => [__('app.order_requests.open_request_required')]]);
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 4

Posted by rami.amro.ahmed (a person on the team), on `lang/en/app.php:108`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Minor** The message says "out of stock" also when the pharmacy simply holds less than the quantity asked for
   
   The same key is thrown when a pharmacy has 1 large unit and the customer asks for 2. The customer reads "out of stock" and has no way to tell that a lower quantity would go through. AC3 asks for a clear message.
   
   ```suggestion
           'product_out_of_stock' => ':product_name is not available in this quantity at any pharmacy that delivers to your area.',
   ```
   
   Also in `lang/ar/app.php:105`, reworded to match (for example `:product_name غير متوفر بهذه الكمية في أي صيدلية توصل إلى منطقتك.`).
2. **Ahmed Bakr:** Done in 78533cc1b with your wording, in en and ar.
   
   I also added a second key, `product_out_of_stock_at_selected_pharmacy` (":product_name is not available in this quantity at the selected pharmacy."), used when a pharmacy is selected. After the fix on the selected pharmacy thread, "at any pharmacy that delivers to your area" would be wrong in that case, because another pharmacy may still hold it.

The code now:

`lang/en/app.php` lines 93-123 at `a3ce4bcaa1` (the thread's line may have moved since it was posted):
```
   93          'view_details' => 'View Details',
   94          'customer_search' => 'Name or phone number',
   95          'copayment' => 'Copayment',
   96          'invalid_inputs' => 'The order request contains invalid inputs.',
   97          'invalid_cursor' => 'Invalid cursor.',
   98          'open_request_exists' => 'You already have an open order request.',
   99          'request_not_editable' => 'Only open order requests can be changed.',
  100          'request_not_cancellable' => 'This order cannot be cancelled in its current status.',
  101          'empty_request' => 'Add at least one product before submitting the order request.',
  102          'open_request_required' => 'Create an order request with a delivery location before adding products.',
  103          'product_masterfile_required' => 'This product has no masterfile identifier and cannot be requested.',
  104          'insurance_card_required' => 'Select an insurance card before adding products to the order request.',
  105          'product_not_covered' => 'This product is not covered by the selected insurance plan.',
  106          'product_price_unavailable' => 'A price is not available for this product.',
  107          'pharmacy_item_unavailable' => ':product_name is no longer available at the selected pharmacy.',
  108          'product_out_of_stock' => ':product_name is not available in this quantity at any pharmacy that delivers to your area.',
  109          'product_out_of_stock_at_selected_pharmacy' => ':product_name is not available in this quantity at the selected pharmacy.',
  110          'order_request_contains_uncovered_product' => 'One or more products in your order request are no longer covered.',
  111          'insurance_card_in_use' => 'This insurance card is used by an order request that is still in progress, so it cannot be deleted.',
  112          'pharmacy_unavailable' => 'The selected pharmacy is not available. Choose another pharmacy.',
  113          'request_changed' => 'Your order request was changed while this update was running. Please try again.',
  114          'no_open_request' => 'You have no open order request, so there is no delivery location to list pharmacies for.',
  115          'unknown_location' => 'The selected delivery location does not exist.',
  116          'invalid_delivery_location' => 'Choose a delivery area from one of your saved addresses.',
  117          'invalid_pharmacy' => 'The selected pharmacy is unavailable for your delivery location.',
  118      ],
  119  
  120      'products' => [
  121          'title' => 'Items',
  122          'name' => 'Name',
  123          'add' => 'Add Item',
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 5

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php:134`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Minor** A refused add or raise visits every serving tenant database, one by one, inside the request
   
   On a miss, the common refusal, `anyServingPharmacyCanFill` switches to each tenant serving the area and runs the insurance check and the stock query before it can answer 422. The early stop only helps when some pharmacy can fill the line, so the latency of a refusal grows with the number of tenants in the area.
   
   Not needed for this merge. When tenants per area grow, cap the walk or cache the `(tenant, insurance company)` support check per request, or note the expected tenant count in the feature doc.
2. **Ahmed Bakr:** Left for later as you suggested. There's a TODO above the tenant walk in `handle()`, and a "Walk cost" note in the feature doc that explains the limit and the two options: cap the walk, or cache each tenant's insurance check per request.

The code now:

`app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php` lines 119-149 at `a3ce4bcaa1` (the thread's line may have moved since it was posted):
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

### Thread ref 6

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php:27`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Minor · L7** A BusinessService with four public entry points and no `handle()`
   
   `pharmacyItems`, `availableItems`, `fillableItemsByPharmacy` and `anyServingPharmacyCanFill` are all public. L7 expects a BusinessService to expose one `handle()`. Having one owner for the fill rule is the right decision, but in this shape a future caller can pick the wrong entry point.
   
   Make `anyServingPharmacyCanFill` the `handle()` and keep the others as the narrow shared surface checkout and the list need. Or, if this is an accepted exception to L7, say so in the class docblock.
2. **Ahmed Bakr:** Done in 78533cc1b. `anyServingPharmacyCanFill` is now `handle()`, and the class docblock says item writes call `handle()` while checkout and the pharmacy list share the other public methods.
   
   Related, in 0e76d8976: the list service no longer builds the `stock` JSON. It sets `availableItems` and `missingItems` on each pharmacy, and `PharmacyResource` shapes the block, the same way `is_available` works on order request items. The response is unchanged.

The code now:

`app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php` lines 12-42 at `a3ce4bcaa1` (the thread's line may have moved since it was posted):
```
   12  use App\Models\Tenant\PharmacyItem;
   13  use App\Models\Tenant\Scopes\BelongsToPharmacyScope;
   14  use App\Services\BaseService;
   15  use App\Services\Landlord\CrudServices\LocationService;
   16  use App\Services\Landlord\CrudServices\PharmacyService;
   17  use App\Services\Landlord\CrudServices\TenantService;
   18  use App\Services\Tenant\CrudServices\InsuranceCompanyService;
   19  use App\Services\Tenant\CrudServices\PharmacyItemService;
   20  use Illuminate\Database\Eloquent\Builder;
   21  use Illuminate\Database\Eloquent\Collection;
   22  use Illuminate\Support\Collection as SupportCollection;
   23  use Throwable;
   24  
   25  /**
   26   * The one owner of "a pharmacy can fill an order request line": item writes call handle(), and checkout and the customer pharmacy list share the other public methods, so all three apply one fill rule.
   27   */
   28  class PharmacyStockAvailabilityService extends BaseService
   29  {
   30      public function __construct(
   31          private readonly LocationService $locationService,
   32          private readonly PharmacyService $pharmacyService,
   33          private readonly TenantService $tenantService,
   34          private readonly InsuranceCompanyService $insuranceCompanyService,
   35          private readonly PharmacyItemService $pharmacyItemService,
   36      ) {}
   37  
   38      /**
   39       * Read the stock of several pharmacies of the current tenant in one query, grouped by tenant pharmacy id and keyed by landlord item id.
   40       *
   41       * @param  array<int, string>  $tenantPharmacyIds
   42       * @param  array<int, string>  $itemIds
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

# Product Drift (unmerged)

Read at branch `feature/product-drift`, commit `eb73129a`, 2026-12-02. Compared with catalog-hub `origin/main` `215b2f26`, rx-backend `origin/main` `d547fd613` and marketplace-backend `origin/master`.

Detects Products whose copy in RX or the Marketplace differs from catalog-hub, and lets a reviewer resolve them field by field. **Not live**: the branch has no pull request, and neither consumer has any of it.

## Where it is recorded

On the branch, in catalog-hub: `docs/specs/product-drift.md`, `docs/specs/product-drift-test-ledger.md` (wins over the spec), `docs/streaming-contract.md` (Product Drift wire contract), `docs/specs/mocks/product-drift-resolver.html`. The hand-off brief for RX and Marketplace, `product-drift-consumer-brief.md`, is an untracked file in one member's catalog-hub checkout.

## State on 2026-12-02

- 24 commits ahead of `main`, 182 behind; last commit 2026-10-23.
- A trial merge of `main` conflicts in 11 files.
- `main` replaced Livewire with Inertia + React (catalog-hub `origin/main:docs/adr/0003-inertia-react-replaces-livewire.md`), so the branch's dashboard, list and resolver need a rewrite. The resolver alone is `app/Livewire/Drift/Resolver.php` (1201 lines) and `resources/views/livewire/drift/resolver.blade.php` (1298 lines).
- `products` gained columns the branch's field map does not know (forecasting flags and settings, item registration notice, drug pricing letter: `origin/main:app/Models/Product.php:38`). The branch's gallery rule excludes only banner and icon (`app/Services/BusinessServices/Drift/ProductNormalizer.php:346`), while `main` keeps four media slots out of the gallery (`origin/main:app/Models/Product.php:58`) and streams notice and letter inside `media` with a `type` (`origin/main:app/Events/Products/ProductStreamPayload.php`).

## Consumer gaps

- RX: an unknown Product is reported FAILED and skipped (`rx-backend:app/Services/Landlord/BusinessServices/MasterFile/UpdateProductFromMasterFileService.php:49`); the update drops null, empty string and empty array values before saving (`rx-backend:app/Services/Landlord/CrudServices/ProductService.php:119`).
- Marketplace: an unknown Product is reported FAILED and skipped, banner and icon are stored as `field = gallery` and told apart by `title`, and every `media` item is stored as gallery with no `type` check (`marketplace-backend:app/Listeners/MasterFile/Product/ProductUpdatedListener.php:54`).
- Marketplace: the admin product import upserts by SKU over synced columns (`marketplace-backend:app/Imports/Tenant/ProductImportClasses/AdminImportProducts.php`), so it can undo a resolution.
- Neither consumer has an inbound catalog-hub API key middleware (read by a research agent, not re-checked).

## Unverified

- The branch's tests were not run in this read.
- Whether the typed notice and letter media on `main` are deployed, and so already showing in Marketplace galleries.

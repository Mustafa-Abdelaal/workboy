# Product Drift: progress

> **Read this first.** Running record for the build in `PLAN.md`. Update it after every slice.
> **State:** 2026-12-09. MF 3a and 3b committed (`79c2e86d`, not pushed); all `mf-drift` containers stopped. Earlier: 2026-12-03. Step 1 done (draft PRs RX 17005, MP 17006). MF steps 2a and 2b done and pushed (`feature/product-drift` `393329b6`, first push of this branch). All drift stacks stopped.
> **Next:** step 2c in MF (deletion statuses, scan over soft-deleted Products, re-send delete or replacement, restore path). Step 4a (RX guard) is done (2026-12-09); step 5a (MP guard) may start in parallel; start them from the decisions below (RX drift branch off the 1b branch; MP drift branch targets `development`).

| Step | Repo | Status | Branch / PR | Checks run |
|---|---|---|---|---|
| 1a gallery fix | MP | ✅ done, draft PR open | `bugfix/masterfile-gallery-media-types` `5a91bc1555`, draft PR 17006 into `master` | 9 new/related tests green; failing-first proved; `tests/Feature/Listeners/MasterFile` 118 green; product service, unmatched job, import owner 37 green; Pint and `php -l` clean (MP has no PHPStan). Independent review: 1 major (empty list wiped Marketplace uploads) + 3 minor, all fixed |
| 1b opening-stock fix | RX | ✅ done, draft PR open | `bugfix/opening-stock-overwrites-product` `09f738e4d`, draft PR 17005 into `main` | 6 new tests (3 fail on old code); 53 related green; `tests/Tenant/Livewire` 50 green; Pint and PHPStan clean. Independent review: 1 major (new-Product path untested) + 3 minor, all fixed |
| 2a merge main | MF | ✅ done, pushed | `d6c7825c` merge, `a17766b8` Livewire removal, `89685fa1` fit to main, `f77c8f35` + `393329b6` merge regressions | see 2b row |
| 2b new fields | MF | ✅ done, pushed | `73cb0dd1` fields 40-50, `393329b6` test fixes; branch at `393329b6` on `origin/feature/product-drift` | drift group 78 green; `ProductServiceTest` 85, `ProductWriteControllerTest` 125, `ApproveProductRequestControllerTest` 44, `tests/Feature/Events` 28, `tests/Feature/Imports` 39, DivisibleBy, PermissionModule 18, MediaSlots 3, StreamPublishing 1, RoleManagement 60 green; Pint clean on 24 changed files; PHPStan (repo config analyses `app/` only) 0 errors on changed `app/` files. Not run: `npm test`/`npm run lint` (no `resources/js` change yet), full suite |
| 2c deletion | MF | ✅ done, committed (not pushed) | `63681142` on `feature/product-drift` (after merge `617a5321`) | drift group 95 green (17 new in `DriftDeletedProductsTest`); `ProductServiceTest` 85, `ReactTranslationKeysTest` 1 green; Pint clean on 23 changed PHP files; PHPStan 0 errors on changed `app/` files. Not run: full suite, npm |
| 2d contract and docs | MF | ✅ done 2026-12-09 | `7bab306b` (docs only, contract frozen) | `git diff --check` clean; no tests (docs). Left: add the two deleted statuses to MF `CONTEXT.md`; RX delete/replace/restore listener idempotency unchecked |
| 3a dashboard and list | MF | ✅ done, committed (not pushed) | `61e8bcf2` (after `471b7328` ProductDTO pricing letter) | `DriftControllerTest` 17 green (Inertia props, filters, policy, scan toast, both deleted statuses on the card); with 3b: drift HTTP 35, wider set 417 (ProductService, ProductWrite, ProductPricing, ApproveProductRequest, drift services, DriftScanCommand, Events, SidebarNavigation), Imports 39, ReactTranslationKeys green; Pint clean; PHPStan 0 errors on changed `app/`, `bootstrap/app.php`, `routes/web.php`. Not run: Vitest/npm (no `node_modules` in worktree), full suite |
| 3b resolver server | MF | ✅ done, committed (not pushed) | `a04ba2dd`; props contract `79c2e86d` (port list section 6) | `DriftResolverControllerTest` 18 green (open, preview, save, 409 reasons, pattern rules, save lock, pricing untouched, forecast clearing, pricing letter); checks as 3a |
| 3c resolver React | MF | not started | | |
| 3d tests and cleanup | MF | not started | | |
| 4a block guard | RX | ✅ done, pushed | `1fc3ee5a0` guard, `5868195c2` read-only UI, on `feature/product-drift` | new `CatalogLinkedProductGuardTest` (10) and `CatalogLinkedProductControllerTest` (5) green; landlord listeners, services, jobs, drift API, TenantOwned and replacement set 48 green (4 existing tests now arrange drift inside the sync context); tenant product set 117 passed, 6 page-render failures from the missing built frontend (Mix manifest), unrelated; Pint and PHPStan clean on changed `app/` files. No Filament tests exist in the repo |
| 4b listeners | RX | ✅ done, pushed | `eb5d7e0b0` on `feature/product-drift` | `ProductUpdatedRepairsDriftTest` 16 green (create, restore, idempotent update/delete, cleared values, null rejects, unknown related record, approval, round-trip hash `479b17fafb7c7047`); `ProductListenersTest`, `ReplaceProductServiceTest` (new replace-twice test), `ProductServiceTest`, `ProductDriftHasherTest` green; Pint and PHPStan clean on changed files (baseline only shrank) |
| 4c normalizer and hasher | RX | done | `feature/product-drift` `8b14d48f8` pushed (branched from the opening-stock branch) | MF reference vectors pass (fixture copied) before endpoints; 20 of 50 fields declared |
| 4d endpoints | RX | done | same commit | 8 feature tests + 3 unit green; Pint and PHPStan clean on changed files |
| 4e feature doc | RX | done | `docs/feature/product-drift-endpoints.md` | one short doc |
| 5a block guard and import | MP | not started | | |
| 5b listeners | MP | not started | | |
| 5c normalizer and hasher | MP | not started | | |
| 5d endpoints | MP | not started | | |
| 6 cross-repo check, review, PRs | all | not started | | |

## Session 2026-12-08

- Owner restarted the build: MF first (finish and redesign the resolver), then RX, then end-to-end with real data; stop before deploy. MP is not in this run. Subagent rules: `AGENT-BRIEF.md`.
- Plan for e2e data: copy the owner's `catalog-hub` dev database (read-only dump) into the `mf-drift` MySQL and migrate the copy; RX uses `landlord_test` on `rx-main` MySQL like the other RX worktrees. Tests use their own test databases.

### Stopped 2026-12-09 10:47 by the 5-hour usage limit (resets 14:40 Cairo)

- Done and committed: MF 2a-2d, 3a, 3b, dashboard+list React (`85d8a159`), resolver state module (`6cc22776`); RX 4b (`eb5d7e0b0`), 4c, 4d, 4e (`8b14d48f8`).
- Resolver React agent (`a353af1bb6c17554b`) died mid-work: uncommitted files in `mf-product-drift/resources/js/Components/Drift/Resolver/` (Icon, ResolutionEditor, ValueView, format.js, useResolver.js). `Pages/Drift/Resolve.jsx` is still the placeholder. Resume it with SendMessage, or a fresh agent reads those files first.
- RX 4a block guard (`a6daa922ac4f88f6a`) died once on a usage limit, was restarted and finished 2026-12-09 (see its session entry).
- Still to do: resolver page, independent review per repo, real-data e2e (copy owner's catalog dev DB into `mf-drift`; RX needs `landlord_test` on rx-main MySQL; not started), stop all containers.
- Containers: no drift container should be running; `docker ps | grep drift` was empty at 10:47.

### 2026-12-09 afternoon: stopped by the monthly spend limit

- Done and committed since the morning stop: MF resolver page `927bffed`, MF review fixes `163eabc8` (133 drift tests, 528 vitest green); RX 4a guard `1fc3ee5a0`, `5868195c2` (pushed).
- MF independent review done (2 findings, fixed). RX independent review died with the limit (no findings yet).
- RX fix agent `afb6336af770d6308` died: it must make price, tax and `sku` editable on a linked Product again (edit page now 403s), fix 12 PHPStan errors in `ProductDriftApiTest`, add lang key `app.general.exceptions.ownership_violation`. Check `git status` in `rx-product-drift` before resuming (SendMessage to resume).
- RX review agent `a4817847330365ae4`: resume or restart (read-only).
- Then: MF item_registration_notice lock like the pricing letter; end-to-end with real data (copy owner's catalog dev DB into `mf-drift` MySQL; RX `landlord_test`); visual check of the resolver in a browser (sticky header at 1280 and below 1100 px, dark mode, dialogs, RTL shortcuts); stop all containers.

### 2026-12-09 20:20: code complete, browser e2e not finished

- MF branch `feature/product-drift` HEAD `5739f894` (NOT pushed). RX branch `feature/product-drift` HEAD `35a0af48a` (pushed).
- E2E data ready: MF copy volume `mf-drift_e2e-mysql` (pristine copy `mf-drift_e2e-pristine`), RX db `landlord_drift_e2e` on rx-main MySQL, scenarios in `E2E-SCENARIOS.md`, login in scratchpad `mf-e2e-login.txt`. Scan result matched expectations. All drift containers are STOPPED (exited 0 about 3 h before 20:20); restart MF `laravel.test mysql redis` and RX `laravel.test` to continue.
- Browser test agent `a99e11246926a1644` died on the 5-hour limit (resets 20:30); nothing of its steps is recorded. Rerun the 9-step cycle.
- Unchecked: the migration agent's test run (`5739f894` has a test, report was empty); MF `.env` and RX `.env` carry e2e-only changes (`.env.before-e2e` backups, never commit).
- Open: Item Registration Notice not locked in the resolver like the Pricing Letter; Arabic text unreviewed; RX edit page has no price/tax inputs; events fire inside the RX transaction before commit.

## Environment (set up 2026-12-03)

| Repo | Worktree | Branch | Compose project | Ports (app / db) |
|---|---|---|---|---|
| MP | `/home/mustafa/Projects/mp-product-drift` | `bugfix/masterfile-gallery-media-types` off `origin/master` `286ea9f262` | `mp-drift` | 8091 / 3391 |
| RX | `/home/mustafa/Projects/rx-product-drift` | `bugfix/opening-stock-overwrites-product` off `origin/main` `2a8b5f0c1` | `rx-drift` | 8092 / 3392 |

- `.env` and `.env.testing` copied from the owner's checkouts with own `COMPOSE_PROJECT_NAME` and ports (also Redis, Meilisearch, Vite, Xdebug, RustFS); `.env` `DB_DATABASE` renamed to `mp_drift_local` / `rx_drift_local` so it can never match the owner's database names. `vendor/` copied from the owner's checkouts (same `composer.lock`).
- MP stack started with `docker compose up -d laravel.test` (pulls mysql, redis, meilisearch). Its MySQL holds only `testing` and `mp_drift_local`.
- ✅ MP database confirmed 2026-12-03: with `APP_ENV=testing` every connection resolves to `testing` (`archiving` to `testing_archive`, `buyer_products` to `testing_buyer`, `analytics` to `analytics-db`, none of which hold owner data in this stack).
- MP test command: `docker compose exec -T laravel.test vendor/bin/phpunit <file or --filter>` from the worktree. `artisan test --env=testing` fails with "This cache store does not support tagging" because the parent process loads `.env.testing` (`CACHE_DRIVER=database`) and the child PHPUnit inherits it over `phpunit.xml`'s `array`. Direct PHPUnit takes `APP_ENV=testing` from `phpunit.xml`, so `.env.testing` and `testing` are used. One file costs about 2 minutes (schema load). MP's CI pipeline runs no tests.

## Decisions taken during the build

- **MF branch was not on the remote** (2026-12-03): `git ls-remote` shows no drift branch; the only copies were the local `feature/product-drift` and `backup/product-drift-pre-rebase`. It will be pushed after step 2a's tests pass.
- **MF merge takes `origin/main` `215b2f26`**, which is 29 commits ahead of the owner's local `main` `a6c4137a`.
- **MF worktree** `/home/mustafa/Projects/mf-product-drift`, compose project `mf-drift`, ports app 8093, db 3393, redis 6395 (6394 was taken), meilisearch 7793; `.env` `DB_DATABASE=mf_drift_local`.
- **1a, the gallery bug cause** (agent finding, read in code): MP's listeners stored every `media` item as `gallery` without looking at `type`; MF puts the Item Registration Notice and Drug Pricing Letter at the end of `media` (`ProductStreamPayload` via `Product::withTypedMedia`). Banner and icon never come in `media`; they come under `banner_image` / `icon_image`. Fix: one shared filter `MasterFileMessageReceiver::productGalleryMedia()` keeps `type = gallery` and untyped items. Re-sending a Product removes the wrong rows (proved by a test), except when the update fails a lookup.
- **1a, cleanup command** `masterfile:remove-document-gallery-attachments [--delete]`: dry run by default; finds PDF `gallery` attachments with a `masterfile_id` on Master File Products (trashed included); deletes rows only, not files (they live in MF storage); logs each removed row; re-indexes the Products in search. Misses notices or letters uploaded as images; a re-send removes those.
- **1b, the fix**: early return in `ProductCreateModalForm::createProduct` when the Product has a `masterfile_id` or `! belongsToCurrentTenant()`; the owned non-linked path keeps its existing `mp_sku`; `consumer_price` stays nullable. Side fixes: `OpeningStockItemFactory` generic was `Factory<Barcode>`, now `Factory<OpeningStockItem>`; one baseline entry the fix made unmatched removed from `phpstan-baseline.neon`.
- **1b, left for later PRs (listed in the PR)**: no policy check on the Livewire action, the form object writes models, the landlord write sits in a tenant-only transaction, the owned path skips unit-count stock checks, duplicate-`mp_sku` handling and the `ProductUpdated` event; the modal still shows editable fields for shared Products.
- **2a, `vendor_id` drop kept**: the drift migration `2026_10_12_121338_drop_vendor_id_from_products_table` was the owner's choice (ledger note on N18: unused since 2025-03-27, empty in production). Neither RX's nor MP's product listeners read `vendor_id`. So the five `main` tests that still expect the key (`ProductStreamPayloadsTest` lines 122 and 208, `ProductWriteControllerTest:931`, `ProductServiceTest:1191`, `ApproveProductRequestControllerTest:573`) are updated, not the migration.
- **2a, Livewire UI removed** after writing `docs/specs/product-drift-ui-port-list.md` (every behaviour and every Livewire drift test to port in step 3). Livewire is not in `main`'s `composer.json`.
- ⚠️ **MF compose trap, found 2026-12-03**: catalog-hub's `docker-compose.yml` names its MySQL volume `sail-mysql-catalog-hub` (fixed name, not per project), so the `mf-drift` stack's MySQL mounted the owner's catalog-hub dev data for about a minute. The owner's catalog-hub stack was not running, so the server was never shared. Nothing ran against it: one `show databases`; the app could not even boot. I stopped it and removed that container (never the volume). Fix: `COMPOSE_FILE=docker-compose.yml:/home/mustafa/Projects/workboard/parked/product-drift/mf-drift-compose.override.yml` in the worktree's `.env`, which renames the volume to `mf-drift_sail-mysql`. MP (`mp-drift_sailmysql`) and RX (`rx-drift_sail-mysql`) were checked: their own fresh volumes. Always run `docker inspect <mysql container>` for the `/var/lib/mysql` volume name before the first test in a new stack.
- **MP PR targets** (checked the 12 latest completed PRs, 2026-12-03): production fixes go to `master` (e.g. PR 16973, 16875, 16848), features go to `development` (PR 16946, 16888, 16852), releases run `development` to `staging` to `master`. So 1a targets `master`; the MP drift PR (step 5) targets `development`. Decide at step 5 whether its branch starts from `origin/development` with the 1a commit cherry-picked or merged, so the PR doesn't carry master-only commits.
- **2b, `DivisibleBy` back to main's version** (`393329b6`): the drift branch had made the rule data-aware (`e26dbc9d`) and removed main's packaging checks from `ProductService` as unreachable (`0863f675`); with the data-aware rule, DTO validation rejected first under `dosage_form_count` and main's test expecting `sub_packaging_count` failed. Main's behaviour wins: rule restored, checks restored. Drift-only tests `tests/Feature/Rules/DivisibleByTest.php` and `test_product_service_rejects_creating_units_not_divisible_by_sub_packs` deleted (verified absent on `origin/main`); the resolver keeps its own `PreviewDriftResolutionService::packagingError()`. Ledger V20 note amended.
- **2b, hashes**: the canonical string is `field=value\n` over declared fields only, in canonical order, so appending fields leaves old vectors' hashes unchanged (fixture diff is additions only). Three new vectors' hashes were computed by the agent with a Python xxh3/simhash checked against the 4 old vectors, then confirmed by the PHP tests passing.
- **MF PHPStan on tests**: the repo's `phpstan.neon` analyses `app/` only. Run on test files by hand, `ProductUpdatedPayloadTest` (drift-only file) has 2 errors and `ProductServiceTest` has 46 versus main's 45, all the `Model::$id`-style kind main already has. Left as is.
- **Test commands**: MP `docker compose exec -T laravel.test vendor/bin/phpunit ...`; RX `docker compose exec -T -e APP_ENV=testing laravel.test php artisan test --env=testing ...` (the `rx-drift` MySQL needed `rx_testing` created; it connects as root inside its own stack). RX stack needs `docker compose up -d laravel.test mysql redis`.

## Open problems and unverified items

- **For the next session**: the three worktrees and their `.env` files stay in place; start one stack at a time (`docker compose up -d laravel.test mysql redis` in MF and RX, `docker compose start` in MP), check the `/var/lib/mysql` volume name with `docker inspect`, and confirm the database with tinker before the first test. `docker ps | grep drift` should be empty when you start.
- Draft PR pipelines for 17005 and 17006 not checked yet (MP and RX CI run no tests; check that the build passes).
- ✅ Fixed in 3b (`471b7328`, `a04ba2dd`): `ProductDTO` had no `drug_pricing_letter_id`, so the resolver can't write the pricing letter yet; the resolver can't clear a forecast value (an empty decided value becomes null, read as leave-as-is); `buildDto`'s doc comment about forecasting fields is stale. Also apply main's `ProductDTO` pattern rules (at least one pattern flag, rare and shortage not together, seasonal needs season months).
- 1a review, left for the owner: notices and pricing letters stored as JPG/PNG stay in buyer galleries until each Product gets a fresh `products.updated`; MF has no command to re-send Products. Before running the cleanup with `--delete` in production, check each listed media ULID is a Product's `item_registration_notice_image_id` or `drug_pricing_letter_id` in MF (before 2026-11-12 MF's upload had no file-type rule, so an old gallery PDF is possible).
- 1b review, worse than it looks (pre-existing, not fixed): on a pharmacy's own non-catalog Product the modal still skips the `ProductUpdated` listeners (stock re-base on unit-count change, unit dependencies, SKU rename across tenants, barcode data) and the packaging stock check; a shared Product whose data fails the modal's rules can't be linked to a row at all.
- 2a merge: the merge agent removed main's packaging checks from `ProductService::validateBeforeUpdate` as "never reachable"; main's test proved otherwise. Restored verbatim in `f77c8f35`.

- 2a: `FakesDriftConsumers::watchStream` still mocks the Streamer facade, which MF's `tests.md` advises against (used by ledger row S25).
- 2a: new Arabic labels "فحص" (Scan) and "حل" (Resolve) not read by an Arabic speaker.

## Session 2026-12-09: step 2c (MF deletion)

- A first agent wrote most of 2c and was killed while running tests; this agent judged it complete, finished it and committed `63681142` (not pushed).
- Statuses: `DriftStatus::DeletedOnConsumer` (`deleted_on_consumer`), `DriftStatus::DeletedOnCatalog` (`deleted_on_catalog`); `product_drifts.status` widened to `string(20)` in the unmerged create migration (only ever on `feature/product-drift`).
- Scan includes soft-deleted Products; `ConsumerFingerprints::isDeleted()`, `DriftProductResource::findWithContext()['deletedAt']`; malformed `deleted`/`deleted_at` are refused.
- List and counts use `ProductDriftsFilter::in_scope()`; `ProductDriftService::forgetOutOfScope()` replaces `forgetTrashedProducts()`; `countsFor()` adds `deleted_on_consumer` and `deleted_on_catalog`.
- For step 3: restore and send = `ResolveProductDriftService::handle()` on a `deleted_on_consumer` row (always emits `products.updated`, even with no differences); send delete again = `ResendProductDeletionService::handle(SyncSystemEnum, int $productId): ?Product`; the screen asks `ProductService::deletionReplacement(Product): ?Product` to pick the body text. `PrepareDriftResolutionService` returns `consumerDeletedAt` and `catalogDeleted`. New exception `DriftActionNotAvailableException`. Lang keys under `drift.resolver.*` (`deleted_on_consumer_title`, `restore_and_send`, `restore_reaches_every_system`, `deleted_on_catalog_title`, `deleted_on_catalog_body`, `deleted_on_catalog_replaced_body`, `send_delete_again`, `delete_resent`, `replacement_resent`). Port list updated.
- Decision: a replacement counts as the reason for the delete only when it was recorded at most 60 s before `deleted_at` (replaced, restored, then deleted plainly later sends `products.deleted`).
- Left for 2d: spec and the rest of the ledger (new rows for deletion), consumer guide. Consumer listeners' idempotency (PLAN §4.2 last bullet) is RX/MP work, not checked here.


## Session 2026-12-09: steps 3a and 3b (MF server side)

- A first agent built 3a and 3b and ran out of turns uncommitted; this agent judged it, added the missing constructor injection and four tests (save-side pattern rules, save lock, pricing untouched, soft-deleted Products on the card), and committed in four commits: `471b7328` ProductDTO carries the Drug Pricing Letter, `61e8bcf2` dashboard and list, `a04ba2dd` resolver, `79c2e86d` props contract.
- Routes: `drift.index`, `drift.scan`, `drift.products`, `drift.resolve` (GET page, POST save), `drift.resolve.preview`, `.resend`, `.watch`, `.search`. `{consumer}` is `rx` or `marketplace`, else 404.
- Decisions: the list keeps a fixed order (Missing first, then distance descending), no column sorting; quick search parameter is `search` (English name, Arabic name, SKU). Forecast clearing needed no change: main's `ProductDTO` provided-keys already clears a provided null. Resolver open state (catalog, unknown, deleted) lives in the cache under the watch token for 24 h; a missing one reads as changed (409 `consumer_changed`). Preview and save paths skip `ConvertEmptyStringsToNull` (`bootstrap/app.php`): `''` is decided-empty, null undecided. Preview returns `adjusted` (Regular on when no pattern flag, season months cleared when not seasonal).
- For 3c: build from `docs/specs/product-drift-ui-port-list.md` section 6 (page props contract) only; the three pages `Drift/Index`, `Drift/Products`, `Drift/Resolve` are placeholders. Dashboard polling uses a partial reload of `consumers`. Navigation entry `product_drift` (icon `arrows-loop`) added; check `ktAside.test.jsx` with Vitest once `node_modules` exist.
- Left for 3d: port-list rows D3, D5, D6, D12, D14, L9, A2 and the UI rows (Vitest).

## Session 2026-12-09: step 4b (RX listeners repair drift)

- Commit `eb5d7e0b0` on `feature/product-drift`, pushed; `rx-drift` stack stopped.
- Files: `UpdateProductFromMasterFileService` (rewritten: validate all, then create, restore, update or delete), `ProductService::updateFromMasterFile()` plus extracted `applyUpdate()` (plain `update()` unchanged), `ProductDeletedListener` (unknown or already deleted reports SUCCESS), `DeleteOldReferencesJob` (skips an already-deleted old Product), baseline (11 entries removed), fixture `tests/Fixtures/Drift/mf-products-updated-payload.json`.
- Null decisions: applied as null are product form, manufacturer, packaging, sub-packaging, dosage form. Still rejected, with the field named: category (NOT NULL, DTO-required), sub-packaging count, dosage form count, product source (NOT NULL), English or Arabic name (DTO-required; shows as a validation message). A null consumer price or default tax keeps the stored value; RX's own `sku` is never touched.
- Other decisions: an unknown ULID whose payload has `deleted_at` set is created then soft-deleted; the sync status action stays UPDATE even when the listener created the Product; the approval path (pending tenant Product) now applies cleared values too, then promotes to global.
- Contract change: `ProductListenersTest` test "deleted listener reports failed when product not found" replaced by "a delete for a product RX never had reports success".
- Risks: null units now reach `HandleUnitDependencies` and `UpdateBarcodeData` tenant jobs, untested downstream; a re-sent replace still re-runs the tenant fan-out (`ReplaceTenantProductJob` restores then deletes the pharmacy item again, re-stamping its `deleted_at`; end state unchanged); `ProductCreatedListener` untouched (old strict null rejects, `array_keys(null)`).
- For 4a: the masterfile update path is `UpdateProductFromMasterFileService::apply()` with `ProductService::updateFromMasterFile()`/`applyUpdate()`; put the block guard there, not in `ProductService::update()`.

## Session 2026-12-09: step 4a (RX block guard)

- Guard: trait `GuardsCatalogLinkedChanges` on `Product` refuses saving a synced field, deleting, restoring and force deleting when the stored `masterfile_id` is set and `MasterFileSyncContext` is closed; it reloads the link when a partial select left it out. Pivot models `ContractedCategoryProduct` and `ActiveIngredientProduct` check the same through `GuardsCatalogLinkedProductPivot`; a Product created in the same request may attach its first pivots.
- Context: static flag set in `run()` and restored in `finally` (nest-safe; no queue-event reset, since the sync driver fires `JobProcessing` inside a running context). Entered by the five `products.*` listeners, `UpdateProductFromMasterFileService::handle`, `ProductService::updateFromMasterFile`, `ReplaceProductService::handle`, `DeleteOldReferencesJob`, and the `setMasterfileId` call in `SyncItemToMasterFile`.
- Found beyond the audit: `ProductImportListener` (catalog-hub driven, plain update and delete); the queued `DeleteOldReferencesJob`; `FetchProductReplacementsCommand` and the NotProduction endpoint (now in context through `ReplaceProductService`); the tenant update's pivot `sync([])`; Filament saving relationships of disabled fields (it does not, so disabled pivot selects are safe); the duplicate mp_sku renamer's partial select left out `masterfile_id`, so the guard could not see the link (now selects `masterfile_id` and refuses with a validation error); tenant `ProductService::create/update` now always null `masterfile_id` (rule M1: never minted locally). Checked, no Product writes: the Livewire modal (1b already returns early), `ProductsImport` (creates unlinked rows only), tenant jobs, API routes.
- Left open: raw query-builder writes (`ProductService::insert/upsert`, `DB::table`) bypass model events by design; no caller writes linked rows that way today. The reverse relations `ContractedCategory::products()` and `ActiveIngredient::products()` do not use the guarded pivot classes; nothing in `app/` writes through them. A pharmacy can no longer edit the price of its own linked pending Product from the product page (edit returns 403); prices stay editable in the landlord Filament form. Lang key `app.general.exceptions.ownership_violation` is missing in both languages (existing bug).
- PHPStan: `tests/Landlord/Http/Api/V1/ProductDriftApiTest.php` (from 4c/4d) has 12 errors not in the baseline, from those steps, not 4a.


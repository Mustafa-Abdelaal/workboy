# Product Drift: finish it in catalog-hub, RX and the Marketplace

> **Read this first.** Full build plan for an automated session. catalog-hub has most of the logic on an old branch; RX and Marketplace have nothing.
> **State:** planned and approved by the owner on 2026-12-02. Nothing from this plan is built yet. Progress goes in `PROGRESS.md` beside this file.
> **Next:** read this file and `PROGRESS.md`, then do the first unfinished step.

Short names used below: **MF** = catalog-hub (repo name `masterfile-backend` in the archive), **RX** = rx-backend, **MP** = marketplace-backend.

## 1. What the feature is

MF is the system of record for Products. RX and MP keep copies fed by the `products.*` Redis streams. Copies silently diverge. Product Drift has MF ask each consumer for fingerprints (hashes) of its copy, list what differs, and let a reviewer resolve a Product field by field; the result is re-sent on the existing streams.

## 2. Repos and where things stand (read 2026-12-02; confirm against code)

| Repo | Checkout | State |
|---|---|---|
| MF | `/home/mustafa/Projects/catalog-hub` (on `main`, clean except the untracked brief) | `feature/product-drift` at `eb73129a`, pushed, no PR, 24 ahead / 182 behind `main` (`215b2f26`) |
| RX | `/home/mustafa/Projects/pharmacy-management-system` (has the owner's untracked files; do not touch) | nothing built; `origin/main` was `2a8b5f0c` |
| MP | `/home/mustafa/Projects/isupply-laravel-backend-poc` (has the owner's untracked files; do not touch) | nothing built; live branch `origin/master` was `286ea9f262` |

On `feature/product-drift`:
- Spec `docs/specs/product-drift.md`; scenario ledger `docs/specs/product-drift-test-ledger.md` (**the ledger wins over the spec**); wire contract `docs/streaming-contract.md` → Product Drift; resolver design `docs/specs/mocks/product-drift-resolver.html`.
- Services `app/Services/BusinessServices/Drift/`, jobs `app/Jobs/Drift/`, `app/Services/Integration/Drift/`, migration `product_drifts`, Livewire dashboard and resolver (`app/Livewire/Drift/Resolver.php`, 1201 lines; `resources/views/livewire/drift/resolver.blade.php`, 1298 lines), about 100 Livewire drift test declarations, reference vectors `tests/Fixtures/Drift/reference-vectors-v1.json`.
- The pricing release the spec said it depended on is already in `main`.

Consumer hand-off brief (untracked, only copy on disk): `/home/mustafa/Projects/catalog-hub/product-drift-consumer-brief.md`. Its column mapping for RX still matches. For MP two things in it are wrong: banner and icon are also stored as `field = gallery` and told apart only by `title`; and the `products.upserted` mapping cannot be reused to create a missing Product (it skips description, ingredients, media, restore).

`main` changes that hit the branch:
- Livewire, yajra DataTables and Blade pages were replaced by Inertia 2 + React (`docs/adr/0003-inertia-react-replaces-livewire.md`). The UI must be rebuilt. Write path is Controller → FormRequest → DTO → CRUD service. Back office is English only.
- Trial merge conflicts in 11 files: `app/Enums/PermissionEnum.php`, `app/Models/Media.php`, `app/Rules/DivisibleBy.php`, `app/Services/CrudServices/ProductService.php`, `composer.json`, `composer.lock`, `docs/architecture.md`, `routes/console.php`, `routes/web.php`, plus modify/delete on `_menu.blade.php` and `tests/Feature/Livewire/CreateUpdateProductTest.php`.
- Product payloads are now built in `app/Events/Products/ProductStreamPayload.php`; `ProductService::update` has new patch semantics.
- New `products` columns and four media slots (`Product::SLOT_MEDIA_COLUMNS`, `app/Models/Product.php:58`).

## 3. Owner decisions (2026-12-02). These are settled; do not reopen them

1. **Compare the new Product fields now**, because WMS may join soon and uses them.
2. **Catalog-linked Products block changes from any other project.** Only MF's stream messages may change synced data.
3. **Deletion is the biggest drift to capture.** A Product deleted on one side and not the other must be detected, in both directions. Say the truth and label it as deleted, with a restore option when MF's copy is not soft-deleted.
4. **RX pharmacy-created Products linked to MF but still pending approval are blocked too.** Leave a `TODO` saying: implement an "update masterfile product" request so changes can be proposed.
5. **MP Excel import on a catalog-linked Product** updates only MP's own columns (price, location, brand and the like) and reports what it skipped.
6. **Two small fixes go first as their own draft PRs:** the MP gallery bug and the RX opening-stock overwrite.
7. **The three drift PRs (MF, RX, MP) are opened together at the end**, once all three are built and verified.
8. **The knowledge repo (`isupply-thoth`) is updated last**, only after the feature has actually merged to `main`. This build changes nothing in it. A draft note waits in `archive-record-draft.md` beside this file.

## 4. Design choices made by the planner (follow them; note any you must change in PROGRESS.md)

### 4.1 Field list: 39 → 50, spec version stays 1 (no consumer has implemented it)

Append after the existing 39, in this order:

| # | Field | Kind |
|---|---|---|
| 40–44 | `is_no_longer_produced`, `is_in_shortage`, `is_rare`, `is_regular`, `is_seasonal` | boolean |
| 45 | `forecast_review_months` | integer |
| 46 | `forecast_growth_percent` | decimal (4 places like all decimals) |
| 47 | `forecast_season_months` | **new kind, integer list:** sorted numerically, comma-joined, `""` when null or empty |
| 48 | `forecast_extra_stock_days` | integer |
| 49–50 | `item_registration_notice_image_ulid`, `drug_pricing_letter_ulid` | media |

- `forecast_season` is a dropped setting: put it on the explicit left-out list.
- `image_ulids` excludes all four slot media, not only banner and icon (`ProductNormalizer.php:346` today excludes two).
- Add reference vectors that cover the new kinds; existing vectors must keep their hashes.
- The resolver must satisfy `main`'s rules (`ProductDTO` rules around lines 341–362, `ProductService`): at least one pattern flag (regular, rare, seasonal, in shortage), Regular switched on when none; rare and shortage not together; seasonal needs season months and prohibits review months; non-seasonal holds no season months.
- RX and MP do not store any of the new fields, so they do not declare them.

### 4.2 Deletion

Wire contract additions:
- `POST /api/v1/drift/fingerprints`: a Product the consumer holds soft-deleted is returned with its hashes **and** `"deleted": true`.
- `GET /api/v1/drift/products/{ulid}`: soft-deleted answers 200 with `"deleted_at": "<ISO-8601>"`. 404 only when there is no row at all.

MF behaviour. The scan now **includes MF's soft-deleted Products** (`withTrashed`):

| MF | Consumer | Result |
|---|---|---|
| live | live | compare hashes: in sync or `drifted` |
| live | soft-deleted | `deleted_on_consumer`, even if hashes are equal |
| live | no row | `missing` |
| soft-deleted | live | `deleted_on_catalog` |
| soft-deleted | soft-deleted or no row | in sync, no row stored |

- `product_drifts.status` is `string(10)` on the branch: widen it (editing the unmerged migration is fine after confirming it never ran on a shared environment).
- Dashboard and list count and filter the two deleted statuses. "Total Products" and sync rate stay about live Products; show `deleted_on_catalog` as its own count.
- Resolver for `deleted_on_consumer`: full comparison, labelled "Deleted on RX" (or Marketplace), action "Restore and send", available even with no field differences. The save summary must say that `products.updated` reaches every system, so it also restores the Product anywhere else that deleted it.
- Resolver for `deleted_on_catalog`: labelled "Deleted on catalog-hub, still active on RX", **no restore**, one action "Send delete again". If MF replaced that Product, re-send the replacement message instead of a plain delete (check how product replacement emits before building).
- Confirm both consumers' delete, replace and restore listeners are idempotent and that `products.updated` carries `deleted_at: null` for a live Product.

### 4.3 Blocking local changes (RX and MP)

One guard on the Product model (saving with dirty synced attributes, deleting, restoring, force deleting), keyed on the **original** `masterfile_id`, with an explicit "this is a masterfile sync" context that only MF-driven code enters (listeners, replacement jobs, including inside queued jobs). The context must not leak between jobs in a long-running worker. Pivot writes, query-builder upserts and attachment writes skip model events, so each needs its own check. UI: hide or disable the actions and say the Product is managed by catalog-hub. First-time linking (original `masterfile_id` null) stays allowed. Pricing stays out of the block.

**RX synced data:** `mp_sku`, `international_code`, `name`, `description`, `generic_name`, `category_id`, `supplier_id`, `type_id`, `packaging_id`, `sub_packaging_id`, `dosage_form_id`, both counts, `is_active`, `is_fridge`, `is_drug`, `product_source`, `has_expire_date`, contracted categories and active ingredients pivots, deletion.

Known RX write paths to close (paths under `app/`):
- `Livewire/Forms/ProductCreateModalForm.php:124-131`: opening-stock modal writes straight onto an existing Product and sets a new random `mp_sku` (the early fix, step 1).
- `Services/Tenant/CrudServices/ProductService.php:68` + `Traits/HandlesDuplicateMPSkus.php`: a pharmacy create with a taken `mp_sku` renames another Product. For a linked Product, refuse with a validation error instead.
- `Http/Controllers/Tenants/ProductController.php` update (:97 → landlord `ProductService.php:114-132`), create (:59, accepts a request `masterfile_id`), delete (:127).
- `Filament/Resources/ProductResource.php` edit (:217, form from :37, pivots via relationship selects) and delete (:218).
- Must stay allowed: the `products.created/updated/upserted/deleted/replaced` listeners and services, `ReplaceProductService.php`, `Jobs/DeleteOldReferencesJob.php`, `Listeners/Tenants/Item/SyncItemToMasterFile.php:86` (linking).

**MP synced data:** `sku`, `international_code`, `title`, `description`, `category_id`, `manufacture_id`, `producer_id`, `usage_id`, `form_id`, `large_unit`, `avg_unit`, `small_unit`, `num_avg_unit`, `num_small_unit`, `is_fridge`, `is_narcotic`, `is_expensive`, active substances pivot, attachments of a linked Product, deletion. Not `price`, `status`, `location`, `brand`: keep the existing admin edit form's behaviour for them (`Product.php:48-71` lists price and status as synced for that form; do not loosen or widen it).

Known MP write paths to close:
- `Tenant/V1/ProductsController.php:132-204` → `ProductRepository.php:853-873` (delete, bulk, restore, force delete); `ProductRepository.php:192-262`.
- `Imports/Tenant/ProductImportClasses/AdminImportProducts.php:179-216` (upsert by SKU, substance pivot; apply decision 5).
- `Jobs/Tenant/ProductMarketProviderImportJob.php:61,81-84` (no dispatcher found; verify).
- `Http/Controllers/Traits/FileUploadTrait.php:160-200`, `Ajax/Tenant/AttachmentController.php:20-34`, `Tenant/AjaxController.php` upload delete/edit, `AttachmentFileRepository.php:42-55`, legacy `routes/web.php:405-435`.
- Check the admin `description_en/ar` bypass (`ProductRepository.php:233-238`).
- Must stay allowed: `app/Listeners/MasterFile/Product/*`, `ProductReplacedListener` → `Jobs/ProductReplacedJob.php` → `ReplaceProductService`.

These audits were read by research agents; re-check each line before changing it, and look for paths they missed.

### 4.4 Consumer listener fixes (without these, resolving repairs nothing)

Both:
- `products.updated` for an unknown ULID **creates** the Product; for a soft-deleted one **restores** it (payload `deleted_at` null). Today both report FAILED and stop (RX `Services/Landlord/BusinessServices/MasterFile/UpdateProductFromMasterFileService.php:49-63`, MP `Listeners/MasterFile/Product/ProductUpdatedListener.php:54-67`).
- Cleared values and shrunken lists apply.
- An unknown related record still rejects the whole update, with a reason that names it.
- Applying must land well within 10 minutes.

RX: `Services/Landlord/CrudServices/ProductService.php:119` drops null, `''` and `[]` before saving; fix it on the masterfile path only. A null `category_id`, form, manufacturer or unit rejects today: apply a null where the column and DTO allow it, otherwise keep rejecting and record which.

MP: banner/icon are `gallery` rows told apart by `title`; existing attachments never get a new `title`/`field` (`AttachmentFileService.php:37-52`); a cleared description may keep the other locale (unverified); `ProductService.php:121-131` deletes all attachments when the key is absent; passing models to `linkFiles` (:130) needs a test; failed messages are acknowledged and not retried.

### 4.5 Consumer endpoints (RX and MP)

Follow the brief plus section 4.2. Dedicated API-key middleware (`hash_equals`; config key fed by env `CATALOG_HUB_DRIFT_KEY`, added to `.env.example`), its own rate limit (production default is 60/min per IP, which can throttle a scan; use about 600/min), 1–500 ULIDs, constant query count, 500 ULIDs well under 20 s. Both endpoints build from one normalizer. Reference vectors copied as fixtures and passing **before** the endpoints are wired. A consistency test: hashing endpoint 2's product equals endpoint 1's fingerprint. Soft-deleted related rows still count. Never re-case ULIDs. Declare only stored fields (brief's tables; RX and MP declare `active_ingredients.ulid`; MP does not declare `is_active`). MP gallery excludes rows titled `banner`/`icon`. Group the new routes so RX's `token-owner` rule (`docs/rules/api.md`, `MA4`) exception is documented.

RX notes: counts default 0 and `product_source` defaults `local`, so a catalog null reads as drift; load soft-deleted active ingredients; pending tenant-owned rows with a `masterfile_id` count as held.

### 4.6 MF screens

Rebuild in Inertia + React following the repo's own patterns (listing pages, `inertia-pages` and `sidebar-navigation` rules, WMS-shared components). Keep the approved resolver behaviour (spec §8 and ledger; the HTML mock is the design): pre-fill rules, blocked save until valid, undo/redo, keyboard shortcuts, leave warning, scan-versus-open-resolver watch (`DriftResolutionTracker`), deleted-record flags, permissions checked server-side on every action. Port every Livewire drift test to HTTP feature tests with `assertInertia`, plus Vitest for the resolver's client state. Update the ledger with rows for new fields and deletion. Keep `lang/en` and `lang/ar` keys; no language switcher. Add `DRIFT_*` to `.env.example`. Keep the consumer list easy to extend for WMS (`DriftIntegrationService::CONSUMERS`); do not build WMS.

Commit the consumer brief, updated, into MF as `docs/specs/product-drift-consumer-guide.md` on the feature branch. Leave the untracked original alone.

## 5. Steps, in order

Each bullet is about one fresh agent (40–60 turns). Split anything bigger.

**Step 1 — early fixes, two draft PRs**
- 1a MP gallery bug. `ProductUpdatedListener` and `ProductCreatedListener` store only `media` items whose `type` is `gallery` or absent (MF sends `item_registration_notice` and `drug_pricing_letter` too). Production on 2026-12-02: 16 `application/pdf` rows with `masterfile_id`, `field = gallery`, `attachment_type = App\Tenant\Models\Product`, first seen 2026-11-13. Provide a cleanup artisan command with a dry run (do not run it anywhere but tests); also check whether re-sending the Product after the fix already removes them. Branch off `origin/master`, draft PR into `master`.
- 1b RX opening-stock overwrite. The modal must not change a catalog-linked Product's data, and a pharmacy must not edit a shared (non-owned) Product through it; the opening-stock flow itself keeps working. Branch off `origin/main`, draft PR into `main`. Follow RX's `bugfix` skill. No pivot PRs.

**Step 2 — MF contract and backend** (branch `feature/product-drift`; merge `origin/main` into it, no rebase, no force push)
- 2a Merge and resolve conflicts; make the surviving drift services and their non-Livewire tests green. Delete Livewire UI only once its behaviour is listed for porting.
- 2b Fields 40–50, new kind, gallery rule, vectors, schema guard.
- 2c Deletion statuses, scan over soft-deleted Products, integration client, re-send delete/replacement, restore path.
- 2d Update spec, ledger, streaming contract and the consumer guide. **Freeze the wire contract here**; RX and MP build against it.

**Step 3 — MF screens** (after 2)
- 3a Dashboard and drifted list. 3b Resolver server side (controller, FormRequests, preview and save, watch). 3c Resolver React page. 3d Port remaining tests, Vitest, cleanup of dead Livewire files.

**Step 4 — RX** (branch `feature/product-drift` off the 1b branch; 4a can start before step 2 ends)
- 4a Block guard and close write paths. 4b Listener fixes. 4c Normalizer, hasher, vectors. 4d Endpoints, middleware, rate limit. 4e The one feature doc RX allows.

**Step 5 — MP** (branch `feature/product-drift` off the 1a branch; 5a can start before step 2 ends)
- 5a Block guard and close write paths, import behaviour. 5b Listener fixes. 5c Normalizer, hasher, vectors. 5d Endpoints, middleware, rate limit.

**Step 6 — cross-repo check and PRs**
- Vectors identical in all three repos. Capture real endpoint responses from RX and MP tests (live, soft-deleted, missing) and feed them to MF scan and resolver tests through `Http::fake`.
- Independent review per repo, fix findings, re-verify.
- Open the three drift PRs together as drafts, each linking the others and stating merge order: MP and RX first (endpoints and listeners), then MF, then keys and first scan.
- Watch each PR's pipeline; fix failures.

## 6. How the implementing session works

- **The main session orchestrates.** It reads this plan, writes briefs, reads diffs, runs checks, keeps `PROGRESS.md`. Code is written by subagents.
- **One subagent per slice per repo, loaded with that repo's context.** The brief starts with: the worktree path to work in; read that repo's `CLAUDE.md`, `AGENTS.md`, the rule files and skills for the task before the first edit (RX: `docs/rules/index.md`, `.claude/agents/`, `new-feature`, `migrations`, `bugfix` skills; MF: `.claude/agents/catalog-reviewer.md`, `.ai/rules/`, `feature-development`; MP: `CLAUDE.md`, `before-commit.md`, `.claude/skills/`); the relevant sections of this plan; what to return (files changed, decisions, anything unverified; short).
- **Models:** `implementer-hard` (Opus) for block guards, listeners, deletion logic, migrations, auth and concurrency; `implementer` (Sonnet) for screens, normalizers from the clear spec, test porting; `finder`/`researcher` for lookups; `code-reviewer` (Opus) for the independent review, told to follow the repo's own review rules (MF `catalog-reviewer`, RX `code-reviewer`/`reviewer`, with the mechanical sweep through `offload ask --task review`). The author never reviews itself. Use `offload` where the global rules say.
- Navigate with graphify first (`isupply-thoth/docs/agent-navigation.md`; RX has its own).
- **Worktrees:** MP and RX work happens in new worktrees under `/home/mustafa/Projects/` (for example `mp-product-drift`, `rx-product-drift`), never in the owner's main checkouts or existing worktrees. MF may use its main checkout (clean apart from the untracked brief) or a new worktree.
- Decide small things yourself and record them. Stop and ask only when: the test database cannot be confirmed, an action would be destructive or hard to undo, or code contradicts an owner decision in section 3.
- After every slice update `PROGRESS.md`: done, commit, checks run with results, decisions, next. A new session must be able to continue from those two files alone. If the context gets large or a usage limit is near, finish the slice, update the file and stop cleanly.

## 7. Tests and checks. Database safety comes first

- A test run once wiped the owner's dev database. **Before the first test run in every stack, print the effective database name (tinker, `config('database.connections.<each>.database')`) and confirm it is the test database:** MF `testing`, MP `testing`, RX `rx_testing`, with `APP_ENV=testing`. If it cannot be confirmed, do not run; ask.
- Never run migrations, seeders or `migrate:fresh` against a database named in any `.env`.
- RX verified form: `vendor/bin/sail exec -e APP_ENV=testing laravel.test php artisan test --env=testing ...` (`docs/rules/tests.md` `TS31`, PHPStan limits in `TS32`). E2E, `npm run build` and seeders are ask-first in RX.
- A worktree needs its own `.env`, `.env.testing`, `COMPOSE_PROJECT_NAME` and ports so its stack has its own volumes. Never point it at another stack's database.
- The machine had about 3 GB of 14 GB free with RX stacks running. Run one extra stack at a time, stop the ones you started, never stop the owner's containers without asking.
- Only the main session runs tests, Pint, PHPStan, npm checks, one run at a time.
- Per repo: targeted and covering tests while building; before the PR, the widest run the repo's rules and the machine allow (CI runs the full suite on the PR). MF also `npm test` and `npm run lint` when `resources/js` changes. Report real results; a skipped check is reported as skipped.

## 8. Git and PR rules

- Authorised by the owner for this build: create branches and worktrees, commit, push feature branches, open **draft** PRs. **Never merge, never deploy, never force-push, never commit to `main`/`master`/`staging`/`develop`.**
- Follow each repo's commit conventions. MF forbids AI co-author trailers. RX pushes only code, tests and one feature doc; general docs and skill changes go on their own branch.
- PR targets: MF → `main`; RX → `main`; MP → `master` unless MP's own docs or recent PRs show features go elsewhere (record what you found).
- PR descriptions in plain language, checked with the `humanizer` skill.

## 9. Left for the owner after the build (list these in the final report)

- Run the MP cleanup command in production (and check MF for pricing letters uploaded as images, which the PDF filter misses).
- Generate keys; set `CATALOG_HUB_DRIFT_KEY` in RX and MP, `DRIFT_RX_*` and `DRIFT_MP_*` in MF.
- Merge order, first manual scan, tune the Minor/Moderate/Major thresholds on real data (simulated with 29 fields; there are now 50).
- After merge to `main`: update `isupply-thoth` (record and integration map), starting from `archive-record-draft.md`.
- Later: WMS as a third consumer; the "update masterfile product" request.

## 10. Done means

Steps 1–6 finished; two early draft PRs and three drift draft PRs open with green or explained pipelines; independent review findings fixed; `PROGRESS.md` current; final report to the owner with PR links, decisions taken, checks that ran and did not run, and section 9.

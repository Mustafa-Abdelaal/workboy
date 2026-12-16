# End-to-end scenario Products (picked 2026-12-09)

Picked from the working copy of the owner's catalog-hub data (database `catalog-hub` in volume `mf-drift_e2e-mysql`).

## State after the bootstrap (2026-12-09, verified by a scan)

RX now runs on its own landlord database `landlord_drift_e2e` (on the shared `rx-main` MySQL; schema dumped from `landlord_test`, no products copied), so the "catch" section below no longer applies to the run.

- Lookups came over MF's real re-send path: `php artisan model:sync-streamer "App\Models\<Model>"` in MF for Category, Manufacturer, ProductForm, Unit, ActiveIngredient, ContractedCategory, read by RX's `*.upserted` import listeners. RX holds every live MF lookup: 78 categories, 34 suppliers, 26 types, 55 units, 26 active ingredients, 21 contracted categories. Categories needed a second send, because two children have a parent with a higher id.
- Products came over `products.updated` (`ProductUpdatedEvent`, payload from `ProductStreamPayload::forProduct`), created by RX's create-on-update path: the scenario Products (a), (b), (d), (e), (f1), (f1 alternative) plus 30 random live Products (`RAND(20261209)`, every relation present in RX). RX holds 36 Products.
- (e) was sent live: its MF `deleted_at` was nulled with `DB::table`, the event sent, and `deleted_at` put back to 2026-01-20 19:18:24.
- (b) was edited in RX with `DB::table`: English name `123` became `123 edited in RX`, `sub_packaging_count` 1 became 3.
- (d) was soft-deleted in RX with `DB::table` (`products.deleted_at` only; its `items` row stays live, as no model event ran).
- (c) was never sent.

| Scenario | ULID | RX product id | Expected scan result (`product_drifts`, integration RX) |
|---|---|---|---|
| (a) identical | `01kfe2fy01a12f0t8xg091pf52` | created by the stream | no row (in sync) |
| (b) drifted | `01kgyrsk396xxxrk6dss7v15k8` | `01m9dktn5cyspmpm95d5t1b836` | `drifted`, distance 9 |
| (c) missing | `01kffyq97n0xzfdda7e5v6te8r` | none | `missing` |
| (d) deleted in RX | `01kffyrbdw3vk5ywx6phy24xt3` | `01m9dktn66e7z5zmwzxdm0kbc4` | `deleted_on_consumer` |
| (e) deleted in MF | `01kfe62rtfkgj0e14f6fwbpd4q` | created by the stream | `deleted_on_catalog` |
| (f1) s3 image | `01kkrcxk76rnp69eb0tey6hxx0` | created by the stream | no row (in sync) |
| (f1 alternative) all relations, 3 images | `01jyksbc4kbywzx7xyec8vsstc` | created by the stream | no row (in sync) |

Whole scan, as run on 2026-12-09: `missing` 1,335 (1,370 live MF Products minus the 35 live ones in RX), `drifted` 1, `deleted_on_consumer` 1, `deleted_on_catalog` 1; the other 33 Products in RX are in sync. A baseline scan before the (b) and (d) edits gave `missing` 1,335 and `deleted_on_catalog` 1 only, so MF's and RX's hashes agree for every Product sent, media and all six relations included.

The 30 random Products: `01jt0btwynmrtvzt7pgdq8rman 01jt0btzk5zafpa6swdfwd22rd 01kbyt3c220e9j856ewcxtjk6s 01jt0bpvkehv904sqrnmy5xpaq 01jt0btqyg4p2f5t50rhnb597w 01jt0bq68mhtq0sazxm790wpxj 01k9m9zdymdrfa88fnrjcxq773 01jt0bv03a399nn3zxfff0t7z1 01jt0bv2ekr10yydv9m4742q2e 01jt0bq3d7870gmhvj0z78cd4y 01jt0bpyah707ad3k8nnsbwk8w 01jt0bq553006711zx28cjbs2s 01k9m9zewvyvttz2g7yxc17pma 01jt0bpqbesyjs3qrzzx3y3j5t 01jt0bpw03k63wzw5b35e223te 01jt0btkswe3a1xtjeev6pt9dh 01jxhx5xswqeztag1z95newqh8 01jt0bpp1ph2tka3zmsp387j2d 01jt0bpp4pymj9cgkxje7jeqe0 01jt0bq64b36rtmjhce51gwtws 01jt0bttxxjjxjjkvsa3r0bavj 01k56gtjkz3j8m5sg7f05qzmg7 01jt0bq4bedrn2tcxbfjwbvchs 01jt0bv4kp92b4s9yxpt3ae0n4 01jxf3e1ga7f0xdd8xp1jphha3 01jt0bttgrgps24njv820s5jyz 01jt0bv0sddfxz04q6rvf7g8q4 01k9m9zdzfetc7cqhj1wc1zxs2 01jt0bv1szfgrf4r3m6d39ympy 01jt0btv32zae5pnee0v5xayk1`.

The MF copy's `product_drifts.status` was widened from `varchar(10)` to `varchar(20)` by hand (`ALTER TABLE`, same comment as the migration): commit `63681142` widened it by editing the already-run create migration, so this copy kept the old width and the first scan failed on `deleted_on_catalog`.

(f2) forecast fields: still not set on any Product.

## The catch: MF's local data and RX's `landlord_test` share no records

The owner's local catalog-hub holds test data (1,431 Products, SKUs like `product 4/29/2025 11:1024`). RX's `landlord_test` (on the shared `rx-main` MySQL) holds a production-like catalog: 105,014 Products, 82,085 of them carrying a `masterfile_id`. A read-only check on 2026-12-09 found **zero overlap**:

| MF table | MF rows | Found in RX by `masterfile_id` |
|---|---|---|
| products | 1,431 | 0 |
| categories | 80 | 0 (RX `categories`) |
| manufacturers | 37 | 0 (RX `suppliers`) |
| product_forms | 28 | 0 (RX `types`) |
| units | 56 | 0 (RX `units`) |
| active_ingredients | 28 | 0 |
| contracted_categories | 22 | 0 |

So every "exists in RX" scenario needs its RX rows planted first. RX's `UpdateProductFromMasterFileService` rejects a Product whose Category (NOT NULL), Manufacturer, Product Form or units are not found by `masterfile_id`. To keep that planting small, the five main picks below set **only a Category, and all share one Category**: `category1`, ULID `01jxw2qvhrj402r07rkwgy4q39`. They have no manufacturer, product form, packaging, sub-packaging, dosage form, active ingredient or contracted category. The next agent needs one RX `categories` row with `masterfile_id = 01jxw2qvhrj402r07rkwgy4q39`; it can then create the Products in RX through the MF stream (`products.upserted`) or by another route it chooses. `landlord_test` is shared with other agents, so any rows planted there should be easy to find and remove.

## Picks

| Scenario | ULID | SKU | English name (Arabic) | MF state |
|---|---|---|---|---|
| (a) live, will exist unchanged in RX | `01kfe2fy01a12f0t8xg091pf52` | `123456abcdefgww` | second product (تاني صنف, with a trailing space) | live, active |
| (b) will drift in RX (RX name differs) | `01kgyrsk396xxxrk6dss7v15k8` | `ertherthertwetgwg` | 123 (456) | live, active |
| (c) will be missing in RX | `01kffyq97n0xzfdda7e5v6te8r` | `123451111111111111112` | `test ` (trailing space) (تيست) | live, active |
| (d) will be soft-deleted in RX | `01kffyrbdw3vk5ywx6phy24xt3` | `1234511111111111111122` | `test ` (trailing space) (تيست) | live, active |
| (e) MF soft-deleted, live in RX | `01kfe62rtfkgj0e14f6fwbpd4q` | `12345678910` | QANDEEL 2 (قنديل 2) | soft-deleted 2026-01-20 19:18:24, is_active 1 |
| (f1) with media | `01kkrcxk76rnp69eb0tey6hxx0` | `tttt` | testing (اسم عربي) | live, active; Category `TEST 15-6-2025`, ULID `01jxsa471j9sdkcr7ckzs8vw8s` (a second RX category to plant); one image on disk `s3` (`products/2026/3/1774517016274621.jpeg`) |
| (f1, alternative) media on the local disk | `01jyksbc4kbywzx7xyec8vsstc` | `product 6/25/2025 5:51` | product 6/25/2025 5:51 | live; three images on disk `public`, but it sets all six relations, so it needs category, manufacturer, form and three units planted in RX |
| (f2) with forecast fields | none | | | No Product in the copy has any forecast field set (`forecast_review_months`, `forecast_growth_percent`, `forecast_season`, `forecast_extra_stock_days` all empty) |

Note: (c) and (d) have the same English and Arabic names, so they differ only by SKU and ULID.

## What could not be checked

- Media files: neither the worktree's `storage/app/public` nor the owner's checkout has the image files, so old `public` media will show broken thumbnails. The `s3` image points at the real AWS bucket; nobody checked whether that object exists. New uploads during the run go to the local `public` disk (`FILESYSTEM_DISK=public`).
- (f2) needs a Product with forecast fields set before the run (for example set them on (a) or (b)). Whether forecast fields take part in the RX drift comparison was not checked.
- Stream key prefix: MF writes Redis keys with the prefix `laravel-database-` (MF `APP_NAME=Laravel`, no `REDIS_PREFIX`). RX's `masterfile_producer` connection inherits RX's global prefix (`REDIS_PREFIX`, or the slug of `APP_NAME="ISupply RX"` + `_database_`). If both sides prefix stream names, RX's listener will not see MF's streams. Not tested.

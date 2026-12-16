# Marketplace (isupply-laravel-backend-poc) local test users

> Local database `b74aaa72b5244fd5aa383f30ee0577ca`, built on 2026-12-06 from the 2023 dump and upgraded to the current schema.
> Every account below has the password `password`. Web panel: http://localhost:82/login. Buyer app API: `POST http://localhost:82/api/v1/login`.

## Accounts

| Role | Login (identifier) | Password | Where it logs in | What it has |
|---|---|---|---|---|
| Super admin | `siteadmin@isupply.tech` (user id 1) | `password` | web panel | no permission group, so every permission |
| Seller staff | `mohanad-pharma@gmail.com` or phone `01152750000` (user id 1890) | `password` | web panel | seller 1 "EL NAHDA Pharma": 2,729 products, 79 shipments, 10 invoices. Group "Top Adminstartor" (no access to `/buyer-orders`, 403) |
| Buyer (pharmacy) | phone `01145885900` or `mohamedali.201495@gmail.com` (user id 2347) | `password` | buyer API (`type: [2]`) | 110 orders, 147 shipments, 11 invoices; 58 of those shipments are with seller 1, so the two rich users trade with each other |

Second seller if you want one with more invoices: user 2474 `qq@isupply.tech`, seller 444 "OSCAR Pharma" (2,730 products, 45 shipments, 13 invoices). Its password was NOT reset.

Buyer API login body: `{"identifier":"01145885900","password":"password","type":[2]}`. Sellers cannot use the buyer API ("Seller can not act as buyer").

## How the database was built

1. Dump `~/old/Downloads/b4264192e0ac4c1690dbb8d568c01a3d.sql` (Sep 2023, 128 tables) imported with foreign key checks off (`marketplace-reimport-2023-dump.sh`).
2. The repo had squashed 249 migrations into `database/schema/mysql-schema.sql`, so they were restored from git history and patched for Laravel 13 (`marketplace-gap-migrations-patched.tgz`, extract into `database/_gap_tmp`, then `migrate --path=database/migrations --path=database/_gap_tmp`).
3. Migrations recorded as already run without executing (reindexes, Kafka/Field Force/middleware resyncs, two duplicate popup tables, unmatched_products partitioning): `marketplace-skipped-migrations.txt`.
4. Also run: the `buyer_products` and `archiving` migration sets, `passport:hash`, the settings and permissions seeders, Meilisearch import.
5. The local database before the import was empty except archive tables; its backup is gone with the scratchpad.

## Things to know

- MySQL setting `log_bin_trust_function_creators=1` resets when the mysql container restarts. Set it again as root before running trigger migrations.
- `php artisan route:list` fails locally ("admin.configirations.not_found"): the ticketing system integration setting is not configured. Normal requests are fine.
- Data is from 2023, so newer features (wallets, promotions, tenors, loyalty) have no rows.

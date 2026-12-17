# 23. Why are the PMS tests slow?

Status: done (17 Dec 2026). Researched by Claude in a cloud scratch copy. No PMS test, database or code was run or changed.

> **Read this first**
> 1. A local test run pays a fixed **setup of about 80 to 100 seconds** (landlord database about 25 s, shared tenant database about 60 s) before the first test, then **about 6 seconds for each heavy e-invoice test**. For 300 tests the per-test part (about 30 minutes) dwarfs the setup (1.5 minutes).
> 2. The biggest win is to **stop rebuilding the heavy e-invoice test data in every test** (build it once per run, roll back each test). In a lab copy that cut the per-test cost about 15 times. Next: **keep the test databases migrated between runs** and **refresh the schema dumps**, which takes setup from about 90 s down to seconds.
> 3. Faster MySQL disk settings only speed up setup, not the per-test part. For agents, the cheapest win of all is running fewer tests: changed test files plus tests that mention the changed classes, in one batch, leaving the full suite to CI.

Words used here:
- **PMS**: the pharmacy system's Laravel app. **Landlord database**: the one central database. **Tenant database**: one per pharmacy; tests use one shared test tenant database.
- **Migrate / migrations**: the scripts that build the database tables. **Schema dump**: one SQL file holding the whole table layout, which Laravel can load instead of running every migration one by one.
- **Fixture**: the test data a test builds before it checks something. **Transaction rollback**: each test's changes are thrown away at its end, which is how Laravel resets data between tests.
- **fsync**: the database forcing data onto disk; on a slow disk each one costs about a millisecond or more.
- **Run**: one workboy working copy with its own Docker containers (2 CPUs, 2 GB memory) and its own test databases on a shared MySQL server.

How the facts are marked: **[measured]** = I timed it (in workboy's saved logs or in my lab), **[source]** = a document or source code says so (with where and when I checked), **[guess]** = my reasoning, not checked.

---

## 1. Where the time in one test run goes

**[measured]** I parsed the saved workboy run logs for PMS (runs on 13 and 14 Dec 2026): 83 test runs, 530 per-test timings. The times PHPUnit prints per test show this pattern:

| Part of a run | Time | What it is |
|---|---|---|
| First test of a landlord-only run | 22 to 28 s | landlord database rebuilt from scratch and seeded, once per run |
| First test that needs the tenant database | about 59 to 62 s more (75 to 127 s in total when it is the first test of the run, middle value 93 s) | the shared test tenant database migrated, once per run |
| A landlord class that runs after tenant classes in the same run | 24 to 25 s again (seen twice) | the landlord database rebuilt a second time in the same run |
| Light tests after setup | 0.13 to 2 s (middle value 0.57 s, 122 tests) | normal work |
| Heavy tests after setup (mostly e-invoice) | 4.3 to 12 s (middle value 6.3 s, 292 tests) | each test builds the same large set of related records again |

So a run of one tenant test costs about 90 s no matter how small the test is, and every heavy test after that costs about 6 s.

**[measured]** A straight-line fit over the tenant runs gives about 82 s fixed plus about 5.7 s per test (for example 56 tests took 351 to 471 s, 14 tests about 158 s). The same command took anywhere from 88 s to 284 s on different occasions, which points to other runs competing for the same 2 CPUs and the same shared MySQL server.

**[guess]** Model for the brief's case: 300 e-invoice tests ≈ 90 s + 300 × 4.8 to 6.3 s ≈ 25 to 33 minutes. That matches the 20 to 44 minutes seen on 16 Dec. The three-process run (700 tests in 14.5 minutes) fits the same picture: three setups, then several seconds per test in each process.

**What I could not split further:** inside the 6 s heavy test, how much is database queries, how much is PHP work (for example building or signing documents) and how much is fake outside calls. The logs only hold whole-test times. Section 5 gives the check that settles it.

### Why setup takes about 60 s for the tenant database

**[source]** Laravel only loads a schema dump when the database has no migrations yet (a fresh rebuild), and it looks for a file named after the connection, `database/schema/<connection>-schema.sql`. After loading it, every migration newer than the dump runs one by one. (Laravel framework source, version 13.48.0, `src/Illuminate/Database/Console/Migrations/MigrateCommand.php`, methods `prepareDatabase`, `loadSchemaState` and `schemaPath`, read 17 Dec 2026. PMS may be on another Laravel version; the same lines are worth a look there.)

**[measured, from the logs]** The PMS schema dumps contain no migrations from late November or December 2026, while the test migrations table shows runs from 9 Dec. So every test setup loads an old dump and then runs the newer migrations one by one.

**[measured, lab]** I built a Laravel 13 app with 313 synthetic migrations (180 tables with ulid keys, indexes and foreign keys, plus 130 table changes), roughly the size of the PMS tenant set, and timed a full rebuild on MySQL 8.0.46. To imitate a slower disk I added 1 ms to every fsync.

| Rebuild of 313 migrations | Fast disk, MySQL defaults | Disk with 1 ms fsync, MySQL defaults | Disk with 1 ms fsync, test settings | Fast disk, test settings | Memory disk (tmpfs), test settings |
|---|---|---|---|---|---|
| One by one (no dump) | 9.7 s | 33 s | 12 s | 7.6 s | 6.8 s |
| Load an up-to-date dump | 2.7 s | 10.3 s | 4.0 s | 2.1 s | 1.8 s |
| Old dump + last 64 migrations one by one | 4.2 s | 14.7 s | not run | 3.1 s | 2.8 s |
| Nothing changed, plain `migrate` | 0.15 s | not run | not run | 0.15 s | 0.15 s |

"Test settings" means: no binary log, `innodb_flush_log_at_trx_commit=2`, doublewrite off, `innodb_flush_method=nosync`. Each figure is the middle of 2 or 3 runs. With MySQL defaults the one-by-one rebuild made about 142,000 fsyncs (Laravel adds each index and foreign key in its own statement: 753 table changes for 313 files); with an up-to-date dump about 33,000; with test settings about 2,000.

**[guess]** PMS's 60 s tenant setup is most likely the same effect at larger scale: many migrations run one by one, each forcing many disk syncs, on a Docker volume with slower syncs than my lab, while other runs share the server. I could not confirm which part dominates on the owner's machine; section 5 has a short check.

### Why the landlord database is rebuilt twice

**[measured]** In two runs, a landlord test class that ran after tenant classes in the same PHPUnit process paid 24 to 25 s again.

**[source]** Laravel's own `RefreshDatabase` remembers "already migrated" in one static flag and starts every test inside a transaction. It also clears that flag (forcing a full rebuild at the next test) if a test leaves its transaction closed, for example by running a statement MySQL commits on its own, such as a table change or `TRUNCATE`. (Laravel source 13.48.0, `src/Illuminate/Foundation/Testing/RefreshDatabase.php`, `refreshTestDatabase` and `beginDatabaseTransaction`, read 17 Dec 2026.)

**[guess]** The PMS landlord and tenant test bases each keep their own "already migrated" flag, so when both kinds of class run in one process the landlord rebuild can happen twice. It costs about 25 s per mixed run. The owner should check the two bases; the PMS rules say not to edit shared test bases without him.

## 2. How CI gets its speed, and why local differs

**[measured, from the brief]** CI runs all 2,699 tests in about 8.5 minutes, about 0.19 s per test on average. Locally a heavy e-invoice test takes about 6 s and a light one about 0.6 s.

**[measured, from the logs]** The PMS `composer.json` has a `test:parallel` script, used by its `review` script. I did not see that script's options or the CI pipeline file (`azure-pipelines.yml`), so I cannot say how many processes CI uses or how its MySQL is set up.

**[guess]** The gap comes from four things, in this order:
1. **The mix.** The full suite is mostly light and unit tests; the e-invoice tests are the heaviest group, so their per-test time is far above the suite average. "300 e-invoice tests" and "2,699 tests" are not like for like.
2. **Parallel processes on a bigger machine.** CI very likely runs `test:parallel` with several processes, each paying setup once. [source] Laravel's parallel mode starts one process per CPU core by default and gives each process its own test database (`<name>_test_1`, `<name>_test_2`), which it keeps between runs unless told to recreate them ([Laravel 13.x testing docs](https://laravel.com/php/docs/13.x/testing), read 17 Dec 2026). Local workboy runs are capped at 2 CPUs, and workboy refuses `--parallel`.
3. **A database server with nothing else on it.** CI's MySQL serves one job; locally several runs share one MySQL container, which fits the 88 s versus 284 s spread for the same command.
4. **Setup spread over many tests.** CI pays setup once per process for hundreds of tests; an agent pays it again for every small check of 1 to 10 tests.

To confirm, the owner (or brief 24) can read `azure-pipelines.yml` and the `test:parallel` script and note the process count, CPU count and how MySQL is started.

## 3. Ranked fix list

Savings are for the brief's case (300 heavy tests) and for an agent's small check (one tenant test file of about 14 tests). Every PMS change needs the owner's OK; the PMS rules forbid editing the shared test bases without him.

| # | Fix | Where | Expected saving | Risk |
|---|---|---|---|---|
| 1 | **Build the heavy e-invoice test data once per run and roll back each test**, or merge test cases that share the same setup (the PMS test rules already ask for shared setups and a lean suite) | PMS tests | **Largest.** Lab: 0.09 s → 0.006 s per test (15×) for a database-only fixture. [guess] PMS: about 6 s → 1 s or less per heavy test, so 300 tests from about 30 min to about 5 to 8 min | Medium. Tests that depend on fresh counters or IDs can break; a test that commits (queued jobs, a second connection, table changes) can leak data into the next test. See the trap below |
| 2 | **Keep the test databases migrated between runs** and rebuild only when a migration or schema file changed (for example, store a checksum of the migration folders in the test database and compare it at start) | PMS test bases or workboy | Setup 80–100 s → about 1–3 s for every run where migrations did not change. Lab: a no-change `migrate` takes 0.15 s | Medium. A missed change gives a stale schema; data left by a test that committed survives. Needs a "rebuild now" switch. [source] A community package, `plannr/laravel-fast-refresh-database` (v1.2.0, released 8 Apr 2024), does this for Laravel's standard trait: it keeps a checksum of the migrations folder and the Git branch and reruns `migrate:fresh` only when it changes. PMS's own landlord and tenant bases and its two migration folders would need the same idea built in, not the package as is |
| 3 | **Refresh the two schema dumps** (`php artisan schema:dump` for the landlord and the tenant connection) and keep them fresh (a CI check can fail when a migration is newer than its dump) | PMS repo | Lab: rebuild about 3× faster (33 s → 10 s on the slower disk). [guess] PMS tenant setup about 60 s → 20 s | Low. The dump must match what the migrations produce; review the diff once |
| 4 | **Give tests a MySQL set up for throwaway data**: the test settings above, data on tmpfs, in its own container | workboy (test MySQL) | Lab: one-by-one rebuild 33 s → 12 s, dump load 10 s → 4 s on the slower disk. Per-test time unchanged (0.089 s vs 0.073 s), because test work runs inside a transaction that never commits | Low for test data. Do not use these settings on a MySQL that also holds development data you want to keep: a crash can lose or damage it |
| 5 | **Stop the second landlord rebuild** in mixed landlord and tenant runs | PMS test bases | About 25 s per mixed run | Low to medium; touches the shared bases (owner only) |
| 6 | **Allow `--parallel` in workboy for big batches** and give test runs more than 2 CPUs | workboy | The brief's own run: 3 processes did 700 tests in 14.5 min. Worth it only for batches of about 100 tests or more, since each process pays setup | Medium. Memory cap (2 GB), competition with other runs; each process needs its own landlord and tenant test databases, which depends on the tenant test database work listed in `data/worktrees.md` |
| 7 | **Run fewer tests per change** (section 4) | workboy / agent rules | For a small change: one run of about 2 min instead of a 25-minute batch | Low, as long as CI still runs everything before merge |

**[measured, lab] The trap with "build once":** Laravel's `RefreshDatabase` can run a seeder once right after it migrates. When I ran a "build once" test class after another class in the same process, the migration had already happened, the seeder never ran, and all 20 tests failed on an empty table. A safe version needs its own "built yet?" check per fixture, not only the shared migration flag.

### Timings before and after for one test file

**[measured, workboy log]** Before: one e-invoice test file with 14 tests, one run: first test 94.0 s, the other 13 tests 5.2 to 6.4 s each, **168 s in total**.

**[guess]** After, using the lab ratios:
- Refreshed dumps and test MySQL (fixes 3, 4): about 94 s → 20 to 30 s setup, so about **95 to 105 s**.
- Plus the data built once (fix 1): 13 × 5.7 s → 13 × about 0.5 to 1 s, so about **30 to 45 s**.
- Plus databases kept migrated (fix 2): setup about 2 s, so about **10 to 20 s**.

**[measured, lab]** The same steps on a synthetic test file (20 tests, each needing 400 inserted rows):

| Setup | Total | First test | Each later test |
|---|---|---|---|
| Slower disk, MySQL defaults, no dump | 35.8 s | 34.0 s | 0.085 s |
| Slower disk, MySQL defaults, up-to-date dump | 12.4 s | 10.6 s | 0.089 s |
| Fast disk, test settings, dump | 3.8 s | 2.3 s | 0.073 s |
| Fast disk, test settings, dump, data built once | 2.4 s | 2.2 s | 0.005 s |

The lab data is database inserts only. If PMS heavy tests spend most of their 6 s in PHP work rather than queries, fix 1 still helps (the work is done once), but faster MySQL will not.

## 4. How an agent should choose which tests to run after a small change

**[source]** The PMS test rules already say: run tests by matching file or by `--group`, never the whole suite unless the owner asks, and check memory and CPU load first (as quoted in agent logs of 13–14 Dec 2026).

**[guess, built on the measurements]** An order that keeps each check to one run of about 2 minutes:

1. **One process per check.** Pass all chosen test files to a single `php artisan test` call; it accepts several paths ([measured, lab] PHPUnit 12.5 ran two files in one process). Every extra call pays the 25 to 90 s setup again.
2. **Pick the files:**
   - test files the change touched;
   - test files that mention a changed class by its full or short name (a 40-line script that does this from `git diff` is saved as `pick_tests.py` next to the copy of this report in the project files; it picked the right files in three lab cases);
   - the feature's `#[Group]` tag when the change spans a feature.
3. **Keep landlord-only tests in their own call** when nothing needs the tenant database: about 25 s of setup instead of about 90 s.
4. **While fixing a failure**, re-run only the failing file with `--stop-on-defect`; once it passes, run the picked set once. **[source]** PHPUnit also offers `--order-by=defects` (failed tests first, using its result cache) and `--list-groups` (`phpunit --help`, PHPUnit 12.5.50, read 17 Dec 2026; PMS uses 10.5, so check `--help` there).
5. **Leave the full suite to CI** (or to one parallel run before a merge), not to every agent step.
6. **Record real numbers.** Adding `--log-junit <file>` gives per-test times that workboy can keep, so this analysis no longer needs log scraping. **[source]** `php artisan test --profile` lists the 10 slowest tests (`php artisan test --help`, Laravel 13.48.0, read 17 Dec 2026).

## 5. Two checks the owner can run in a few minutes (not run by me)

Both only read timings; run them only against the isolated test database, as the PMS rules say.

1. **Where does setup go?** Run one landlord-only test file and one tenant test file with `--log-junit`, then repeat each once. Then time a fresh rebuild of the tenant test database with the current dump and once more after a new `schema:dump`. That shows how much fixes 2 and 3 would save on his machine.
2. **Where does a heavy test go?** For one heavy test, count the queries and add up their time (for example a temporary `DB::listen` that sums query times) and compare with the test's total. Mostly queries → fix 1 and fewer queries; mostly PHP → fix 1 and a profiler on that one test.

## 6. What to do next

1. Owner: run the two checks in section 5 (about 10 minutes) to confirm which part dominates on his machine.
2. Owner: decide on fix 1 for the e-invoice tests (biggest saving; needs his OK because it touches shared test setup).
3. Owner: refresh both schema dumps and add a CI check that fails when a migration is newer than its dump (fix 3, low risk).
4. workboy: give tests their own throwaway MySQL with test settings (fix 4) and record per-test times with `--log-junit` (brief 24's area).
5. workboy agent rules: adopt the order in section 4; reconsider allowing `--parallel` for batches over about 100 tests once each run has its own databases (fix 6).

## 7. What I could not find out

- The CI pipeline file and the `test:parallel` options were not in the logs I had, so the CI comparison in section 2 is reasoning, not fact.
- What a heavy e-invoice test spends its 6 s on (queries, PHP work or fakes); the logs only hold whole-test times.
- The owner's disk sync speed and how much other runs slowed his MySQL. My lab disk is much faster, so I imitated a slower one with a 1 ms delay per sync.
- How many PMS migrations are newer than the dumps (I saw that there are some, not how many).
- The MySQL manual's wording on the flushing settings: the manual page was too long to read through my web tool, so these settings were checked by running them, not against the manual. `innodb_flush_method=nosync` in particular should be checked in the manual before use; leaving that one at its default and keeping the other test settings is the cautious choice.

## 8. Which other briefs should know

- **24 (why workboy is slow and costly):** setup paid per test call is a large share of agent waiting time; per-test timing records and a separate test MySQL belong there.
- **34 (parallel work isolation):** all runs sharing one MySQL server is the likely cause of the 3× spread in run times.
- **41 (agents that check their own work)** and **91 (workflow redesign):** the test-picking order in section 4.
- **20 (where my tokens and hours go):** explains the 25 to 44 minute test batches of 16 Dec.

## Sources

| What | Where | Checked |
|---|---|---|
| Schema dump loaded only on a fresh database, file named `<connection>-schema.sql` | Laravel framework source 13.48.0, `src/Illuminate/Database/Console/Migrations/MigrateCommand.php` (installed from Packagist into the lab) | 17 Dec 2026 |
| `RefreshDatabase` migrates once per process, wraps each test in a transaction, forces a rebuild if a test closes the transaction | Laravel framework source 13.48.0, `src/Illuminate/Foundation/Testing/RefreshDatabase.php` | 17 Dec 2026 |
| Parallel testing gives each process its own database named `<database>_test_<n>` | Laravel framework source 13.48.0, `src/Illuminate/Testing/Concerns/TestDatabases.php` | 17 Dec 2026 |
| Parallel testing: one process per CPU core by default, `--processes`, per-process databases kept between runs, `--recreate-databases`, `--profile` lists the 10 slowest tests | [Laravel 13.x testing docs](https://laravel.com/php/docs/13.x/testing) | 17 Dec 2026 |
| Skip `migrate:fresh` when a checksum of the migrations folder and Git branch is unchanged | [plannr/laravel-fast-refresh-database on Packagist](https://packagist.org/packages/plannr/laravel-fast-refresh-database), v1.2.0 of 8 Apr 2024 | 17 Dec 2026 |
| `php artisan test` options `--parallel`, `--profile`, `--recreate-databases` | `php artisan test --help` in the lab app (Laravel 13.48.0) | 17 Dec 2026 |
| PHPUnit `--group`, `--list-groups`, `--order-by=defects`, `--stop-on-defect`, `--log-junit`, `--filter` | `phpunit --help`, PHPUnit 12.5.50 | 17 Dec 2026 |
| PMS timings | workboy saved run logs for PMS, runs of 13 and 14 Dec 2026 | 17 Dec 2026 |
| workboy run limits (2 CPUs, 2 GB, shared MySQL, `--parallel` refused) | workboy `profiles/pms.py`, `tooling.py`, `testenv.py` | 17 Dec 2026 |
| Lab results | MySQL 8.0.46, PHP 8.3.6, Laravel 13.48.0 on a 4-CPU cloud machine; synthetic schema, no PMS code or data | 17 Dec 2026 |

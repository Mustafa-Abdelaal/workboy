# Git worktrees on this machine

> **Read this first.** Every extra working folder (git worktree) of every repo on this machine, with a verdict on whether it can go. Made by `workboy worktrees report` on 2026-12-10 23:58, after fetching every remote.
> There are 80 worktrees: **22 to delete**, 9 to check first, 49 to keep.
> To change a verdict, edit the word in the Verdict column (`delete`, `check first` or `keep`), then run `workboy worktrees clean`: it checks every `delete` row again, asks you, and deletes those folders.
> Deleting a worktree removes only the folder; its branch and commits stay in the repo.

## Words used here

- **Worktree**: a second (third, ...) working folder of the same repo, each with its own branch checked out. The main clone is the original folder.
- **Pushed**: the commits are also on the remote (Azure DevOps or GitHub), so deleting the folder loses nothing.
- **Merged**: every commit of the branch is already in the repo's main branch on the remote.
- **Uncommitted work**: edited or new files never saved in a commit. They exist only in the folder: deleting it throws them away. Generated folders (`graphify-out/`, `vendor/`, `node_modules/`) are not counted.
- **Ahead / behind**: how many commits the branch has that main lacks, and how many main has that the branch lacks.

**Verdicts.** `delete`: nothing uncommitted, the work is merged or fully pushed, and no workboy run uses it. `check first`: only leftover files, a running container, or pushed work whose branch is not on the remote. `keep`: something would be lost, a workboy run still uses it, or a parked note points at it. `(set by you)` marks a verdict you changed by hand; it stays until the worktree changes.

## wms-backend

Main clone: `~/Projects/wms-backend`. 3 worktrees.

| Folder | Branch | Verdict | Why |
|---|---|---|---|
| `~/Projects/audit-snapshots/wms-backend` | none (detached) | delete | Merged, nothing uncommitted |
| `/tmp/claude-1000/-home-mustafa-Projects/aa963b9b-28ac-4ba7-8d10-5fe382ef8e09/scratchpad/wms-bench` | none (detached) | delete | Folder already gone; only git's record of it is left |
| `~/Projects/wms-backend-develop` | `enhance/wac-filter` | keep | Uncommitted changes in 2320 files |

## masterfile-backend

Main clone: `~/Projects/catalog-hub`. 3 worktrees.

| Folder | Branch | Verdict | Why |
|---|---|---|---|
| `~/Projects/audit-snapshots/masterfile-backend` | none (detached) | delete | Merged, nothing uncommitted |
| `~/Projects/catalog-hub-chore` | `chore/verify-as-sail-and-redis-prefix-rule` | keep | 1 commit never pushed |
| `~/Projects/mf-product-drift` | `feature/product-drift` | keep | 12 commits never pushed; A parked note points at it |

## marketplace-backend

Main clone: `~/Projects/isupply-laravel-backend-poc`. 3 worktrees.

| Folder | Branch | Verdict | Why |
|---|---|---|---|
| `~/Projects/audit-snapshots/marketplace-backend` | none (detached) | delete | Merged, nothing uncommitted |
| `~/Projects/mp-create-rx-pharmacy` | `feature/create-rx-pharmacy-for-buyer` | keep | A parked note points at it |
| `~/Projects/mp-product-drift` | `bugfix/masterfile-gallery-media-types` | keep | A parked note points at it |

## middleware-backend

Main clone: `~/Projects/isupply-middleware`. 1 worktree.

| Folder | Branch | Verdict | Why |
|---|---|---|---|
| `~/Projects/audit-snapshots/middleware-backend` | none (detached) | delete | Merged, nothing uncommitted |

## field-force-backend

Main clone: `~/Projects/field-force-backend`. 1 worktree.

| Folder | Branch | Verdict | Why |
|---|---|---|---|
| `~/Projects/audit-snapshots/field-force-backend` | none (detached) | delete | Merged, nothing uncommitted |

## rx-backend

Main clone: `~/Projects/pharmacy-management-system`. 19 worktrees.

| Folder | Branch | Verdict | Why |
|---|---|---|---|
| `~/Projects/audit-snapshots/rx-backend` | none (detached) | delete | Merged, nothing uncommitted |
| `~/Projects/pharmacy-management-system-docs` | `docs/staff-are-landlord-users` | delete | Pushed, nothing uncommitted |
| `~/Projects/pharmacy-management-system-pivot` | `pivot/dev/insurance-wallet-sync-safety` | delete | Pushed, nothing uncommitted |
| `~/Projects/pms-fix-wallet-invoice-list` | `fix/landlord-wallet-invoice-list-script` | delete | Pushed, nothing uncommitted |
| `~/Projects/pms-pivot-stg-main-2026-12-08` | `pivot/stg/main-2026-12-08` | delete | Merged, nothing uncommitted |
| `~/Projects/pms-pivot-stg-wallet-sync-job` | `pivot/stg/wallet-sync-job-and-row-kinds` | delete | Merged, nothing uncommitted |
| `~/Projects/pharmacy-management-system-review1` | `main` | check first | Only loose leftover files (2) |
| `~/Projects/pharmacy-management-system-review2` | `review2` | check first | Only loose leftover files (1) |
| `~/Projects/pharmacy-management-system-review3` | `review3` | check first | Only loose leftover files (1) |
| `~/Projects/pms-pivot-dev-staging` | `pivot/dev/staging-2026-11-30` | check first | Pushed, but the branch is not on the remote |
| `~/Projects/pharmacy-management-system-main` | `feature/insurance-einvoice-signing` | keep | 4 commits never pushed; Uncommitted changes in 10 files |
| `~/Projects/pharmacy-management-system-main2` | `fix/products-stock-report-missing-translation` | keep | A parked note points at it |
| `~/Projects/pms-create-pharmacy-from-mp` | `feature/create-pharmacy-from-mp-buyer` | keep | A parked note points at it |
| `~/Projects/pms-docs-base-rules` | `docs/base-class-and-folder-rules` | keep | Uncommitted changes in 7 files |
| `~/Projects/pms-e2e-submodule` | `chore/e2e-submodule` | keep | 2 commits never pushed |
| `~/Projects/pms-pivot-claim-match-status` | `pivot/dev/claim-match-status` | keep | Uncommitted changes in 10 files |
| `~/Projects/pms-run-eta-stmt` | `feature/eta-statement-submission` | keep | Workboy run still open (parked); 8 commits never pushed |
| `~/Projects/pms-run-tenantdb` | `enhancement/configurable-tenant-test-database` | keep | Workboy run still open (no pipeline (a hand-made run worktree)); Uncommitted changes in 2 files |
| `~/Projects/rx-product-drift` | `feature/product-drift` | keep | A parked note points at it |

## api-workspace

Main clone: `~/Projects/api-workspace`. 40 worktrees.

| Folder | Branch | Verdict | Why |
|---|---|---|---|
| `~/Projects/api-workspace-lanes/bundle-synced-run-view` | `lane/bundle-synced-run-view` | delete | Merged, nothing uncommitted |
| `~/Projects/api-workspace-lanes/official-project-marker` | `lane/official-project-marker` | delete | Merged, nothing uncommitted |
| `~/Projects/api-workspace-lanes/official-project-setup-in-` | `lane/official-project-setup-in-` | delete | Merged, nothing uncommitted |
| `~/Projects/api-workspace-lanes/ux-audit-tasks` | `lane/ux-audit-tasks` | delete | Merged, nothing uncommitted |
| `~/Projects/api-workspace-lanes/ux-one-project-sidebar` | `lane/ux-one-project-sidebar` | delete | Merged, nothing uncommitted |
| `~/Projects/api-workspace-lanes/ux-scratchpad-auth-mask` | `lane/ux-scratchpad-auth-mask` | delete | Merged, nothing uncommitted |
| `~/Projects/api-workspace-lanes/ux-sync-query-param-sample-2` | `lane/ux-sync-query-param-sample-2` | delete | Merged, nothing uncommitted |
| `~/Projects/api-workspace-lanes/ux-workflow-a11y-focus-nam-2` | `lane/ux-workflow-a11y-focus-nam-2` | delete | Merged, nothing uncommitted |
| `~/Projects/api-workspace-lanes/ux-workflow-add-to-existin` | `lane/ux-workflow-add-to-existin` | delete | Merged, nothing uncommitted |
| `~/Projects/api-workspace-lanes/ux-workflow-dryrun-chain` | `lane/ux-workflow-dryrun-chain` | delete | Merged, nothing uncommitted |
| `~/Projects/api-workspace-lanes/i3` | `lane/i3` | check first | Only loose leftover files (1) |
| `~/Projects/api-workspace-lanes/sync-forbidden-example` | `lane/sync-forbidden-example` | check first | Only loose leftover files (1) |
| `~/Projects/api-workspace-lanes/ux-env-switch-stale-respon-2` | `lane/ux-env-switch-stale-respon-2` | check first | Only loose leftover files (1) |
| `~/Projects/api-workspace-lanes/ux-new-endpoint-fewer-fiel` | `lane/ux-new-endpoint-fewer-fiel` | check first | Only loose leftover files (1) |
| `~/Projects/api-workspace-lanes/ux-workflow-no-deep-link` | `lane/ux-workflow-no-deep-link` | check first | Only loose leftover files (1) |
| `~/Projects/api-workspace-backlog` | `backlog-20261202` | keep | 1 commit never pushed |
| `~/Projects/api-workspace-lanes/bundle-address-bar` | `lane/bundle-address-bar` | keep | 1 commit never pushed |
| `~/Projects/api-workspace-lanes/bundle-scratchpad` | `lane/bundle-scratchpad` | keep | 1 commit never pushed |
| `~/Projects/api-workspace-lanes/bundle-sidebar-menus` | `lane/bundle-sidebar-menus` | keep | 1 commit never pushed |
| `~/Projects/api-workspace-lanes/dynamic-variables` | `lane/dynamic-variables` | keep | 13 commits never pushed; Uncommitted changes in 5 files |
| `~/Projects/api-workspace-lanes/iam-sso-login-1` | `lane/iam-sso-login-1` | keep | 1 commit never pushed |
| `~/Projects/api-workspace-lanes/request-wait-time` | `lane/request-wait-time` | keep | 14 commits never pushed; Uncommitted changes in 10 files |
| `~/Projects/api-workspace-lanes/sakuga-fx-2-s2` | `lane/sakuga-fx-2-s2` | keep | A parked note points at it |
| `~/Projects/api-workspace-lanes/ux-account-menu-on-profile` | `lane/ux-account-menu-on-profile` | keep | Uncommitted changes in 11 files |
| `~/Projects/api-workspace-lanes/ux-compare-environments-b` | `lane/ux-compare-environments-b` | keep | 8 commits never pushed; Uncommitted changes in 7 files |
| `~/Projects/api-workspace-lanes/ux-curl-import-binary-body` | `lane/ux-curl-import-binary-body` | keep | 15 commits never pushed; Uncommitted changes in 4 files |
| `~/Projects/api-workspace-lanes/ux-endpoint-selection-shif` | `lane/ux-endpoint-selection-shif` | keep | 1 commit never pushed |
| `~/Projects/api-workspace-lanes/ux-file-upload-body-b` | `lane/ux-file-upload-body-b` | keep | Uncommitted changes in 3 files |
| `~/Projects/api-workspace-lanes/ux-form-data-to-urlencoded` | `lane/ux-form-data-to-urlencoded` | keep | 18 commits never pushed |
| `~/Projects/api-workspace-lanes/ux-response-timing-direct-` | `lane/ux-response-timing-direct-` | keep | 2 commits never pushed; Uncommitted changes in 3 files |
| `~/Projects/api-workspace-lanes/ux-restore-tabs-after-relo` | `lane/ux-restore-tabs-after-relo` | keep | 3 commits never pushed |
| `~/Projects/api-workspace-lanes/ux-restore-workflow-view` | `lane/ux-restore-workflow-view` | keep | 18 commits never pushed |
| `~/Projects/api-workspace-lanes/ux-shipped-features-discov` | `lane/ux-shipped-features-discov` | keep | 13 commits never pushed; Uncommitted changes in 7 files |
| `~/Projects/api-workspace-lanes/ux-sidebar-double-click-ke` | `lane/ux-sidebar-double-click-ke` | keep | 13 commits never pushed; Uncommitted changes in 3 files |
| `~/Projects/api-workspace-lanes/ux-sidebar-same-name-owner` | `lane/ux-sidebar-same-name-owner` | keep | Uncommitted changes in 23 files |
| `~/Projects/api-workspace-lanes/ux-sync-query-param-sample` | `lane/ux-sync-query-param-sample` | keep | 1 commit never pushed |
| `~/Projects/api-workspace-lanes/ux-workflow-a11y-focus-nam` | `lane/ux-workflow-a11y-focus-nam` | keep | Uncommitted changes in 13 files |
| `~/Projects/api-workspace-lanes/ux-workflow-file-upload-b` | `lane/ux-workflow-file-upload-b` | keep | 14 commits never pushed; Uncommitted changes in 7 files |
| `~/Projects/api-workspace-lanes/ux-workflow-run-render-cos` | `lane/ux-workflow-run-render-cos` | keep | Uncommitted changes in 4 files |
| `~/Projects/api-workspace-nightfix` | `night-hardening` | keep | 1 commit never pushed |

## isupply-mail

Main clone: `~/Projects/isupply-mail`. 1 worktree.

| Folder | Branch | Verdict | Why |
|---|---|---|---|
| `~/Projects/isupply-mail-run-03-ci` | `run/03-ci` | keep | Workboy run still open (parked); 3 commits never pushed |

## rx-e2e (not in the repo list)

Main clone: `~/Projects/rx-e2e`. 9 worktrees.

| Folder | Branch | Verdict | Why |
|---|---|---|---|
| `~/Projects/rx-e2e-wt/t100` | `wt/t100` | keep | Uncommitted changes in 2 files |
| `~/Projects/rx-e2e-wt/t130` | `wt/t130` | keep | Uncommitted changes in 1 file |
| `~/Projects/rx-e2e-wt/t149` | `wt/t149` | keep | Uncommitted changes in 4 files |
| `~/Projects/rx-e2e-wt/t151` | `wt/t151` | keep | Uncommitted changes in 5 files |
| `~/Projects/rx-e2e-wt/t201` | `wt/t201` | keep | Uncommitted changes in 2 files |
| `~/Projects/rx-e2e-wt/t203` | `wt/t203` | keep | Uncommitted changes in 6 files |
| `~/Projects/rx-e2e-wt/t205` | `wt/t205` | keep | Uncommitted changes in 5 files |
| `~/Projects/rx-e2e-wt/t250` | `wt/t250` | keep | Uncommitted changes in 5 files |
| `~/Projects/rx-e2e-wt/t300` | `wt/t300` | keep | Uncommitted changes in 5 files |

## Details

One block per worktree, in the same order as above. "Unpushed" commits are on no remote branch at all.

### wms-backend

#### `~/Projects/audit-snapshots/wms-backend`

- Repo: wms-backend, main clone `~/Projects/wms-backend`.
- Branch: none; it is detached at commit `cf82f8d4e`.
- Last commit: 2026-12-02, by Ali Ahmed: "Merged PR 16996: fix(picking): place fed pick lines at their slot in the walk, not on top (17267)".
- Pushed: detached, so there is no branch to push; the commit itself is on the remote.
- Merged into `origin/main`: yes; 0 ahead, 143 behind.
- Uncommitted work: none.
- Why it was probably created: Probably a temporary copy made to check an old version of the picking fix.
- Verdict: **delete**. Everything in it is already in `origin/main`, and nothing is uncommitted.

#### `/tmp/claude-1000/-home-mustafa-Projects/aa963b9b-28ac-4ba7-8d10-5fe382ef8e09/scratchpad/wms-bench`

- Repo: wms-backend, main clone `~/Projects/wms-backend`.
- Branch: none; it is detached at commit `a5be6265f`.
- Last commit: 2026-11-29, by Ali Ahmed: "Merged PR 16909: feat(picking): reopen one row, filter rows by status, and drop the manual "Mark as completed" (16639, 16640, 16641)".
- The folder no longer exists; git still has a record of it.
- Why it was probably created: Probably a scratch copy in a temporary folder, used for benchmarking the picking work.
- Verdict: **delete**. Folder already gone; only git's record of it is left. Deleting just clears that record (`git worktree prune`).

#### `~/Projects/wms-backend-develop`

- Repo: wms-backend, main clone `~/Projects/wms-backend`.
- Branch: `enhance/wac-filter`.
- Last commit: 2026-10-28, by Mustafa: "Merge remote-tracking branch 'origin/develop' into enhance/wac-filter".
- Pushed: yes, and the branch is on the remote.
- Merged into `origin/main`: no; 670 ahead, 727 behind.
- Uncommitted work: 2320 files (`app/DataTransferObjects/ErpNextIntegration/StockTransferIntegrationPushDTO.php`, `app/DataTransferObjects/ProductDiscount/ProductDiscountDTO.php`, `app/Events/WarehouseOwnershipChanged.php`, `app/Exports/ImportTemplates/ProductDiscountsTemplateExport.php`, `app/Http/Controllers/ProductDiscountController.php` and more). About 2,320 files changed, mostly new product discount and filter code already marked for saving, plus a large amount of old code removed.
- Why it was probably created: Probably the main working copy for the stock-take and WAC filter work on the develop branch.
- Verdict: **keep**. 2320 files have changes that were never committed.

### masterfile-backend

#### `~/Projects/audit-snapshots/masterfile-backend`

- Repo: masterfile-backend, main clone `~/Projects/catalog-hub`.
- Branch: none; it is detached at commit `215b2f268`.
- Last commit: 2026-12-02, by Rami Amro: "test(customers): expect phone on the customer show page".
- Pushed: detached, so there is no branch to push; the commit itself is on the remote.
- Merged into `origin/main`: yes; 0 ahead, 2 behind.
- Uncommitted work: none.
- Why it was probably created: Probably a temporary copy used to check the customer phone test in the masterfile service.
- Verdict: **delete**. Everything in it is already in `origin/main`, and nothing is uncommitted.

#### `~/Projects/catalog-hub-chore`

- Repo: masterfile-backend, main clone `~/Projects/catalog-hub`.
- Branch: `chore/verify-as-sail-and-redis-prefix-rule`.
- Last commit: 2026-10-21, by Mustafa: "chore(tooling): run verify.sh as sail and record the streamer's Redis prefix trap".
- Pushed: no, 1 commit are on no remote branch.
- Merged into `origin/main`: no; 1 ahead, 187 behind.
- Uncommitted work: none.
- Why it was probably created: Probably a branch made for a tooling chore, to work on the verify script and the Redis prefix note.
- Verdict: **keep**. 1 commit exist only here and on no remote branch.

#### `~/Projects/mf-product-drift`

- Repo: masterfile-backend, main clone `~/Projects/catalog-hub`.
- Branch: `feature/product-drift`.
- Last commit: 2026-12-09, by Mustafa: "fix(drift): widen product_drifts.status in a new migration".
- Pushed: no, 12 commits are on no remote branch.
- Merged into `origin/main`: no; 42 ahead, 0 behind.
- Uncommitted work: 1 file (`.env.before-e2e`). One leftover environment backup file that is not saved to git yet.
- Parked notes that name it: `parked/product-drift/AGENT-BRIEF.md`, `parked/product-drift/E2E-BRIEF.md`, `parked/product-drift/PLAN.md`, `parked/product-drift/PROGRESS.md`, `parked/product-drift/archive-record-draft.md`.
- Why it was probably created: Probably the working copy for the product drift feature in the masterfile service.
- Verdict: **keep**. 12 commits exist only here and on no remote branch. A parked note names it: `parked/product-drift/AGENT-BRIEF.md`, `parked/product-drift/E2E-BRIEF.md`, `parked/product-drift/PLAN.md`, `parked/product-drift/PROGRESS.md`, `parked/product-drift/archive-record-draft.md`.

### marketplace-backend

#### `~/Projects/audit-snapshots/marketplace-backend`

- Repo: marketplace-backend, main clone `~/Projects/isupply-laravel-backend-poc`.
- Branch: none; it is detached at commit `286ea9f26`.
- Last commit: 2026-12-02, by Rami Amro: "CI: production deploy needs administrative, QA and backend approvals".
- Pushed: detached, so there is no branch to push; the commit itself is on the remote.
- Merged into `origin/master`: yes; 0 ahead, 106 behind.
- Uncommitted work: none.
- Why it was probably created: Probably a temporary copy used to check the production deploy approval change.
- Verdict: **delete**. Everything in it is already in `origin/master`, and nothing is uncommitted.

#### `~/Projects/mp-create-rx-pharmacy`

- Repo: marketplace-backend, main clone `~/Projects/isupply-laravel-backend-poc`.
- Branch: `feature/create-rx-pharmacy-for-buyer`.
- Last commit: 2026-12-10, by Mustafa: "Expect each RX link to keep its own token in the buyer link test".
- Pushed: yes, and the branch is on the remote.
- Merged into `origin/master`: no; 13 ahead, 2 behind.
- Uncommitted work: none.
- Parked notes that name it: `parked/rx-mp-create-pharmacy-archive-draft.md`, `parked/rx-mp-create-pharmacy.md`.
- Why it was probably created: Probably the working copy for creating a pharmacy from a Marketplace buyer.
- Verdict: **keep**. A parked note names it: `parked/rx-mp-create-pharmacy-archive-draft.md`, `parked/rx-mp-create-pharmacy.md`.

#### `~/Projects/mp-product-drift`

- Repo: marketplace-backend, main clone `~/Projects/isupply-laravel-backend-poc`.
- Branch: `bugfix/masterfile-gallery-media-types`.
- Last commit: 2026-12-03, by Mustafa: "fix(products): keep catalog-hub's registration notices and pricing letters out of the gallery".
- Pushed: yes, and the branch is on the remote.
- Merged into `origin/master`: no; 1 ahead, 106 behind.
- Uncommitted work: none.
- Parked notes that name it: `parked/product-drift/PLAN.md`, `parked/product-drift/PROGRESS.md`.
- Why it was probably created: Probably the working copy for a gallery media fix in the Marketplace product drift work.
- Verdict: **keep**. A parked note names it: `parked/product-drift/PLAN.md`, `parked/product-drift/PROGRESS.md`.

### middleware-backend

#### `~/Projects/audit-snapshots/middleware-backend`

- Repo: middleware-backend, main clone `~/Projects/isupply-middleware`.
- Branch: none; it is detached at commit `72f04bfe1`.
- Last commit: 2026-12-01, by rami.amro.ahmed: "Merged PR 16978: chore(deps): patch packages flagged by composer audit".
- Pushed: detached, so there is no branch to push; the commit itself is on the remote.
- Merged into `origin/main`: yes; 0 ahead, 59 behind.
- Uncommitted work: none.
- Why it was probably created: Probably a temporary copy made to check the package security patches.
- Verdict: **delete**. Everything in it is already in `origin/main`, and nothing is uncommitted.

### field-force-backend

#### `~/Projects/audit-snapshots/field-force-backend`

- Repo: field-force-backend, main clone `~/Projects/field-force-backend`.
- Branch: none; it is detached at commit `f5293b5f7`.
- Last commit: 2026-12-02, by rami.amro.ahmed: "Merged PR 16985: ci: run PHPUnit with Xdebug in coverage mode only (main)".
- Pushed: detached, so there is no branch to push; the commit itself is on the remote.
- Merged into `origin/main`: yes; 0 ahead, 61 behind.
- Uncommitted work: none.
- Why it was probably created: Probably a temporary copy used to check the test run change.
- Verdict: **delete**. Everything in it is already in `origin/main`, and nothing is uncommitted.

### rx-backend

#### `~/Projects/audit-snapshots/rx-backend`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: none; it is detached at commit `d547fd613`.
- Last commit: 2026-12-02, by Ahmed Bakr: "Merged PR 16979: Release | Wallet Invoices Across All Insurance Companies With Export".
- Pushed: detached, so there is no branch to push; the commit itself is on the remote.
- Merged into `origin/main`: yes; 0 ahead, 272 behind.
- Uncommitted work: none.
- Why it was probably created: Probably a temporary copy used to check the wallet invoices export release.
- Verdict: **delete**. Everything in it is already in `origin/main`, and nothing is uncommitted.

#### `~/Projects/pharmacy-management-system-docs`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: `docs/staff-are-landlord-users`.
- Last commit: 2026-11-19, by Mustafa: "Docs: QC guides reproduce bugs on unmodified code; a code patch is the last resort".
- Pushed: yes, and the branch is on the remote.
- Merged into `origin/main`: no; 2 ahead, 449 behind.
- Uncommitted work: none.
- Why it was probably created: Probably the working copy for updating the docs on which users count as staff.
- Verdict: **delete**. Every commit is on the remote branch of the same name, and nothing is uncommitted.

#### `~/Projects/pharmacy-management-system-pivot`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: `pivot/dev/insurance-wallet-sync-safety`.
- Last commit: 2026-11-19, by Mustafa: "Integrate development's per-invoice copay ceiling edit with the wallet sync safety rules".
- Pushed: yes, and the branch is on the remote.
- Merged into `origin/main`: no; 489 ahead, 405 behind.
- Uncommitted work: none.
- Why it was probably created: Probably the working copy for the insurance wallet sync safety work.
- Verdict: **delete**. Every commit is on the remote branch of the same name, and nothing is uncommitted.

#### `~/Projects/pms-fix-wallet-invoice-list`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: `fix/landlord-wallet-invoice-list-script`.
- Last commit: 2026-12-08, by Mustafa: "fix: load the wallet invoice list script again".
- Pushed: yes, and the branch is on the remote.
- Merged into `origin/main`: no; 572 ahead, 56 behind.
- Uncommitted work: none.
- Why it was probably created: Probably the working copy for fixing the wallet invoice list script.
- Verdict: **delete**. Every commit is on the remote branch of the same name, and nothing is uncommitted.

#### `~/Projects/pms-pivot-stg-main-2026-12-08`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: `pivot/stg/main-2026-12-08`.
- Last commit: 2026-12-08, by Mustafa: "composer update".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 28 behind.
- Uncommitted work: none.
- Why it was probably created: Probably a copy used to run a dependency update while merging staging into main.
- Verdict: **delete**. Everything in it is already in `origin/main`, and nothing is uncommitted.

#### `~/Projects/pms-pivot-stg-wallet-sync-job`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: `pivot/stg/wallet-sync-job-and-row-kinds`.
- Last commit: 2026-12-02, by Mustafa: "Merge branch 'bugfix/wallet-sync-job-and-row-kinds' into pivot/stg/wallet-sync-job-and-row-kinds".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 202 behind.
- Uncommitted work: none.
- Why it was probably created: Probably a working copy for the wallet sync job and row kinds fix.
- Verdict: **delete**. Everything in it is already in `origin/main`, and nothing is uncommitted.

#### `~/Projects/pharmacy-management-system-review1`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: `main`.
- Last commit: 2026-12-10, by Mustafa: "Merged PR 17169: Tenant | Products stock report no longer fails when a supplier has no Arabic name".
- Pushed: yes, and the branch is on the remote.
- Merged into `origin/main`: yes; 0 ahead, 0 behind.
- Uncommitted work: 2 files (`docker-compose.yml`, `.agents/skills/rx-wallet-reconciliation/scripts/__pycache__/`). A docker config edit and a leftover Python cache folder that could be deleted.
- Why it was probably created: Probably a review copy of the main branch, used to check the stock report fix.
- Verdict: **check first**. Its only uncommitted 2 files look like leftovers of a session (notes, logs, Python cache, Docker or env files); look at them before deleting.

#### `~/Projects/pharmacy-management-system-review2`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: `review2`.
- Last commit: 2026-12-10, by Ahmed Bakr: "Merged PR 17154: Release | Landlord wallet invoices accounting export, statement date filter, Approval ID".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 2 behind.
- Uncommitted work: 1 file (`docker-compose.yml`). Only a docker config edit.
- Why it was probably created: Probably a review copy used to check the wallet invoices release.
- Verdict: **check first**. Its only uncommitted 1 file look like leftovers of a session (notes, logs, Python cache, Docker or env files); look at them before deleting.

#### `~/Projects/pharmacy-management-system-review3`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: `review3`.
- Last commit: 2026-12-10, by Ahmed Bakr: "Merged PR 17154: Release | Landlord wallet invoices accounting export, statement date filter, Approval ID".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 2 behind.
- Uncommitted work: 1 file (`docker-compose.yml`). Only a docker config edit.
- Why it was probably created: Probably a review copy used to check the wallet invoices release.
- Verdict: **check first**. Its only uncommitted 1 file look like leftovers of a session (notes, logs, Python cache, Docker or env files); look at them before deleting.

#### `~/Projects/pms-pivot-dev-staging`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: `pivot/dev/staging-2026-11-30`.
- Last commit: 2026-11-30, by Mustafa: "Merge origin/staging into pivot/dev/staging-2026-11-30".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: no; 515 ahead, 280 behind.
- Uncommitted work: none.
- Why it was probably created: Probably the working copy for merging staging into dev for the contracted category work.
- Verdict: **check first**. Its commits are on the remote, but not on a branch of the same name and not merged.

#### `~/Projects/pharmacy-management-system-main`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: `feature/insurance-einvoice-signing`.
- Last commit: 2026-12-10, by Mustafa: "Merge remote-tracking branch 'origin/main' into feature/insurance-einvoice-signing".
- Pushed: no, 4 commits are on no remote branch.
- Merged into `origin/main`: no; 22 ahead, 28 behind.
- Uncommitted work: 17 files (`.agents/skills/pr-review/SKILL.md`, `.agents/skills/rx-code-review/SKILL.md`, `docker-compose.yml`, `docs/agent-behavior.md`, `2026-11-11-insurance-wallet-reconciliation-khaled-mohieddin.pdf` and more). A few doc and config edits, plus many new notes, guides, a PDF and test files that are not saved to git yet.
- Parked notes that name it: `parked/2026-12-10-rx-e2e-backlog-run/BRIEF.md`.
- Why it was probably created: Probably the working copy for the insurance e-invoice signing feature, with its review notes kept in a separate folder.
- Verdict: **keep**. 4 commits exist only here and on no remote branch. 10 files have changes that were never committed. A parked note names it: `parked/2026-12-10-rx-e2e-backlog-run/BRIEF.md`.

#### `~/Projects/pharmacy-management-system-main2`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: `fix/products-stock-report-missing-translation`.
- Last commit: 2026-12-10, by Mustafa: "Products stock report: fall back to English when a supplier or vendor has no Arabic name".
- Pushed: yes, and the branch is on the remote.
- Merged into `origin/main`: yes; 0 ahead, 1 behind.
- Uncommitted work: 2 files (`docker-compose.yml`, `docs/refinements/insurance-statement-charge-bases.md`). A docker config edit and one new insurance notes file not saved to git yet.
- Parked notes that name it: `parked/product-drift/E2E-BRIEF.md`.
- Why it was probably created: Probably the working copy for the stock report fix that falls back to English names.
- Verdict: **keep**. A parked note names it: `parked/product-drift/E2E-BRIEF.md`.

#### `~/Projects/pms-create-pharmacy-from-mp`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: `feature/create-pharmacy-from-mp-buyer`.
- Last commit: 2026-12-10, by Mustafa: "Report a refused Marketplace link token as a refused link, not a setup problem".
- Pushed: yes, and the branch is on the remote.
- Merged into `origin/main`: no; 12 ahead, 28 behind.
- Uncommitted work: none.
- Parked notes that name it: `parked/rx-mp-create-pharmacy-archive-draft.md`, `parked/rx-mp-create-pharmacy.md`.
- Why it was probably created: Probably the working copy for creating a pharmacy from a Marketplace buyer on the pharmacy side.
- Verdict: **keep**. A parked note names it: `parked/rx-mp-create-pharmacy-archive-draft.md`, `parked/rx-mp-create-pharmacy.md`.

#### `~/Projects/pms-docs-base-rules`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: `docs/base-class-and-folder-rules`.
- Last commit: 2026-11-24, by Mustafa: "docs(agent-behavior): full Easy Read reply layout; CLAUDE.md and AGENTS.md point to it".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 393 behind.
- Uncommitted work: 7 files (`.agents/skills/isupply-pr-review-rules/SKILL.md`, `.agents/skills/rx-code-review/SKILL.md`, `.agents/skills/test-writing/SKILL.md`, `AGENTS.md`, `CLAUDE.md` and more). Seven saved edits to agent guides, the AGENTS and CLAUDE files and the testing rules, with about 89 lines removed and 18 added.
- Why it was probably created: Probably the working copy for updating the base rules and docs for the agents.
- Verdict: **keep**. 7 files have changes that were never committed.

#### `~/Projects/pms-e2e-submodule`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: `chore/e2e-submodule`.
- Last commit: 2026-12-08, by Mustafa: "chore(e2e): point the submodule at the test backlog".
- Pushed: no, 2 commits are on no remote branch.
- Merged into `origin/main`: no; 2 ahead, 32 behind.
- Uncommitted work: none.
- Why it was probably created: Probably the working copy for moving the browser tests into a submodule.
- Verdict: **keep**. 2 commits exist only here and on no remote branch.

#### `~/Projects/pms-pivot-claim-match-status`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: `pivot/dev/claim-match-status`.
- Last commit: 2026-11-24, by Mustafa: "Merge remote-tracking branch 'origin/feature/claim-match-status' into pivot/dev/claim-match-status".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: no; 483 ahead, 355 behind.
- Uncommitted work: 10 files (`.agents/skills/isupply-pr-review-rules/SKILL.md`, `.agents/skills/test-writing/SKILL.md`, `app/Models/Landlord/Filters/InsuranceInvoiceFilter.php`, `app/Models/Landlord/Filters/WalletInvoicesFilter.php`, `app/Services/Landlord/BusinessServices/WalletInvoice/SettleWalletInvoicesService.php` and more). Ten saved edits to filters, wallet invoice settling, the list view, tests and agent docs.
- Why it was probably created: Probably the working copy for the claim match status work on the pivot branch.
- Verdict: **keep**. 10 files have changes that were never committed.

#### `~/Projects/pms-run-eta-stmt`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: `feature/eta-statement-submission`.
- Last commit: 2026-12-09, by Mustafa: "wip(eta-stmt): implement round 1".
- Pushed: no, 8 commits are on no remote branch.
- Merged into `origin/main`: no; 26 ahead, 32 behind.
- Uncommitted work: none.
- Workboy run: `eta-stmt`, parked.
- Why it was probably created: Probably a working copy for the ETA statement submission feature, parked by a workboy run.
- Verdict: **keep**. A workboy run, `eta-stmt`, still uses it (its state: parked). 8 commits exist only here and on no remote branch.

#### `~/Projects/pms-run-tenantdb`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: `enhancement/configurable-tenant-test-database`.
- Last commit: 2026-12-07, by Mustafa: "Merged PR 17086: Tenant search works for wallet invoice and vendor users".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 32 behind.
- Uncommitted work: 2 files (`.env.testing.example`, `tests/Support/PreparesTestTenantDatabase.php`). Two small edits: an example test environment file and a tenant test setup file.
- Workboy run: `tenantdb`, no pipeline (a hand-made run worktree).
- Why it was probably created: Probably a hand-made copy used to run tests against a separate tenant database.
- Verdict: **keep**. A workboy run, `tenantdb`, still uses it (its state: no pipeline (a hand-made run worktree)). 2 files have changes that were never committed.

#### `~/Projects/rx-product-drift`

- Repo: rx-backend, main clone `~/Projects/pharmacy-management-system`.
- Branch: `feature/product-drift`.
- Last commit: 2026-12-09, by Mustafa: "fix(drift): close review gaps in sync writes, promotion, the show route and the pivot guard".
- Pushed: yes, and the branch is on the remote.
- Merged into `origin/main`: no; 10 ahead, 36 behind.
- Uncommitted work: none.
- Parked notes that name it: `parked/product-drift/AGENT-BRIEF.md`, `parked/product-drift/E2E-BRIEF.md`, `parked/product-drift/PLAN.md`, `parked/product-drift/PROGRESS.md`, `parked/product-drift/archive-record-draft.md`.
- Why it was probably created: Probably the working copy for the product drift feature in the RX backend.
- Verdict: **keep**. A parked note names it: `parked/product-drift/AGENT-BRIEF.md`, `parked/product-drift/E2E-BRIEF.md`, `parked/product-drift/PLAN.md`, `parked/product-drift/PROGRESS.md`, `parked/product-drift/archive-record-draft.md`.

### api-workspace

#### `~/Projects/api-workspace-lanes/bundle-synced-run-view`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/bundle-synced-run-view`.
- Last commit: 2026-11-16, by Mustafa: "Document the synced Run view and Base URL chip changes, and tighten one assertion".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 191 behind.
- Uncommitted work: none.
- Why it was probably created: Probably a lane copy used for the docs on the synced Run view.
- Verdict: **delete**. Everything in it is already in `origin/main`, and nothing is uncommitted.

#### `~/Projects/api-workspace-lanes/official-project-marker`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/official-project-marker`.
- Last commit: 2026-11-29, by Mustafa: "Mark the Postboy API project with an Official badge".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 93 behind.
- Uncommitted work: none.
- Why it was probably created: Probably a lane copy used for the Official badge on the project.
- Verdict: **delete**. Everything in it is already in `origin/main`, and nothing is uncommitted.

#### `~/Projects/api-workspace-lanes/official-project-setup-in-`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/official-project-setup-in-`.
- Last commit: 2026-11-29, by Mustafa: "Run the official project's setup in the deploy step".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 92 behind.
- Uncommitted work: none.
- Why it was probably created: Probably a lane copy used for running the official project setup in the deploy step.
- Verdict: **delete**. Everything in it is already in `origin/main`, and nothing is uncommitted.

#### `~/Projects/api-workspace-lanes/ux-audit-tasks`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-audit-tasks`.
- Last commit: 2026-11-25, by Mustafa: "Show the owner's name as the hint for same-named sidebar projects".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 131 behind.
- Uncommitted work: none.
- Why it was probably created: Probably created to show the owner's name next to projects that share a name in the sidebar.
- Verdict: **delete**. Everything in it is already in `origin/main`, and nothing is uncommitted.

#### `~/Projects/api-workspace-lanes/ux-one-project-sidebar`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-one-project-sidebar`.
- Last commit: 2026-12-02, by Mustafa: "Show one project at a time in the sidebar, with a project letter on tabs".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 56 behind.
- Uncommitted work: none.
- Why it was probably created: Probably created to show one project at a time in the sidebar, with a letter on tabs.
- Verdict: **delete**. Everything in it is already in `origin/main`, and nothing is uncommitted.

#### `~/Projects/api-workspace-lanes/ux-scratchpad-auth-mask`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-scratchpad-auth-mask`.
- Last commit: 2026-11-29, by Mustafa: "Mask the quick request's Auth token and keep it out of its request log".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 90 behind.
- Uncommitted work: none.
- Why it was probably created: Probably created to hide the auth token in the quick request and keep it out of its log.
- Verdict: **delete**. Everything in it is already in `origin/main`, and nothing is uncommitted.

#### `~/Projects/api-workspace-lanes/ux-sync-query-param-sample-2`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-sync-query-param-sample-2`.
- Last commit: 2026-11-29, by Mustafa: "Send an empty query param with its contract sample from an endpoint tab".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 88 behind.
- Uncommitted work: none.
- Why it was probably created: Probably created to send an empty query parameter with its sample value from an endpoint tab.
- Verdict: **delete**. Everything in it is already in `origin/main`, and nothing is uncommitted.

#### `~/Projects/api-workspace-lanes/ux-workflow-a11y-focus-nam-2`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-workflow-a11y-focus-nam-2`.
- Last commit: 2026-11-25, by Mustafa: "Add the implementation plans for Sakuga effects slices b1 to b3".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 132 behind.
- Uncommitted work: none.
- Why it was probably created: Probably created to hold planning documents for a set of effects work.
- Verdict: **delete**. Everything in it is already in `origin/main`, and nothing is uncommitted.

#### `~/Projects/api-workspace-lanes/ux-workflow-add-to-existin`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-workflow-add-to-existin`.
- Last commit: 2026-11-15, by Mustafa: "Let the Workflow editor's rapid-pick test wait for Add step's reveal to settle".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 220 behind.
- Uncommitted work: none.
- Why it was probably created: Probably created to make a Workflow editor test wait for the Add step view to finish appearing.
- Verdict: **delete**. Everything in it is already in `origin/main`, and nothing is uncommitted.

#### `~/Projects/api-workspace-lanes/ux-workflow-dryrun-chain`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-workflow-dryrun-chain`.
- Last commit: 2026-11-15, by Mustafa: "Warn instead of blocking Send, mark pending workflow chips amber, preview checks beside Send".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 217 behind.
- Uncommitted work: none.
- Why it was probably created: Probably created to warn instead of blocking Send and to show Workflow checks beside it.
- Verdict: **delete**. Everything in it is already in `origin/main`, and nothing is uncommitted.

#### `~/Projects/api-workspace-lanes/i3`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/i3`.
- Last commit: 2026-11-15, by Mustafa: "Sync files a lone endpoint in the nearest folder that holds two, instead of a folder of its own".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 216 behind.
- Uncommitted work: 1 file (`docs/plans/UX-sync-folder-fragmentation.md`). One planning doc about folder fragmentation that is not saved to git yet.
- Why it was probably created: Probably a lane copy used for the folder sync fix.
- Verdict: **check first**. Its only uncommitted 1 file look like leftovers of a session (notes, logs, Python cache, Docker or env files); look at them before deleting.

#### `~/Projects/api-workspace-lanes/sync-forbidden-example`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/sync-forbidden-example`.
- Last commit: 2026-11-29, by Mustafa: "Read a documented 403 as a From contract example".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 91 behind.
- Uncommitted work: 1 file (`docs/plans/SYNC-FORBIDDEN-EXAMPLE.md`). A new planning document that has not been saved to the project yet.
- Why it was probably created: Probably created to write up how the app should handle a forbidden answer from a server.
- Verdict: **check first**. Its only uncommitted 1 file look like leftovers of a session (notes, logs, Python cache, Docker or env files); look at them before deleting.

#### `~/Projects/api-workspace-lanes/ux-env-switch-stale-respon-2`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-env-switch-stale-respon-2`.
- Last commit: 2026-11-15, by Mustafa: "Show the address an old response called, with Secret values masked".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 214 behind.
- Uncommitted work: 1 file (`docs/plans/UX-env-switch-stale-response-b.md`). A new planning document for that fix.
- Why it was probably created: Probably created to show the address an old response called, with secret values hidden.
- Verdict: **check first**. Its only uncommitted 1 file look like leftovers of a session (notes, logs, Python cache, Docker or env files); look at them before deleting.

#### `~/Projects/api-workspace-lanes/ux-new-endpoint-fewer-fiel`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-new-endpoint-fewer-fiel`.
- Last commit: 2026-11-15, by Mustafa: "Show only method, path and name in New Endpoint; rest behind More options".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 223 behind.
- Uncommitted work: 1 file (`docs/plans/UX-new-endpoint-fewer-fields.md`). A new planning document for that change.
- Why it was probably created: Probably created to simplify the New Endpoint form by hiding extra fields behind More options.
- Verdict: **check first**. Its only uncommitted 1 file look like leftovers of a session (notes, logs, Python cache, Docker or env files); look at them before deleting.

#### `~/Projects/api-workspace-lanes/ux-workflow-no-deep-link`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-workflow-no-deep-link`.
- Last commit: 2026-11-15, by Mustafa: "Make a Workflow and one of its runs linkable by URL".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 222 behind.
- Uncommitted work: 1 file (`docs/plans/UX-workflow-no-deep-link.md`). A new planning document for that change.
- Why it was probably created: Probably created to plan letting a Workflow and its runs be opened from a web link.
- Verdict: **check first**. Its only uncommitted 1 file look like leftovers of a session (notes, logs, Python cache, Docker or env files); look at them before deleting.

#### `~/Projects/api-workspace-backlog`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `backlog-20261202`.
- Last commit: 2026-12-02, by Mustafa: "Promote the owner's 15 proposals and write up their nine new requests".
- Pushed: no, 1 commit are on no remote branch.
- Merged into `origin/main`: no; 1 ahead, 56 behind.
- Uncommitted work: none.
- Why it was probably created: Probably the working copy for a backlog of proposals in the API workspace.
- Verdict: **keep**. 1 commit exist only here and on no remote branch.

#### `~/Projects/api-workspace-lanes/bundle-address-bar`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/bundle-address-bar`.
- Last commit: 2026-11-22, by Mustafa: "Stop the address bar stealing focus on mount; Enter closes an empty variable hint".
- Pushed: no, 1 commit are on no remote branch.
- Merged into `origin/main`: no; 1 ahead, 173 behind.
- Uncommitted work: 1 file (`docs/plans/BUNDLE-address-bar.md`). One planning doc for the address bar that is not saved to git yet.
- Why it was probably created: Probably a lane copy used for the address bar fix.
- Verdict: **keep**. 1 commit exist only here and on no remote branch.

#### `~/Projects/api-workspace-lanes/bundle-scratchpad`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/bundle-scratchpad`.
- Last commit: 2026-11-19, by Mustafa: "Give the quick request an Auth tab, an always-visible Save and no empty-address Send".
- Pushed: no, 1 commit are on no remote branch.
- Merged into `origin/main`: no; 1 ahead, 179 behind.
- Uncommitted work: none.
- Why it was probably created: Probably a lane copy used for the quick request tab change.
- Verdict: **keep**. 1 commit exist only here and on no remote branch.

#### `~/Projects/api-workspace-lanes/bundle-sidebar-menus`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/bundle-sidebar-menus`.
- Last commit: 2026-11-19, by Mustafa: "Add Copy link everywhere, a project row menu, and New folder in the Move dialog".
- Pushed: no, 1 commit are on no remote branch.
- Merged into `origin/main`: no; 1 ahead, 178 behind.
- Uncommitted work: none.
- Why it was probably created: Probably a lane copy used for the sidebar menu changes.
- Verdict: **keep**. 1 commit exist only here and on no remote branch.

#### `~/Projects/api-workspace-lanes/dynamic-variables`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/dynamic-variables`.
- Last commit: 2026-12-08, by Mustafa: "Add four built-in values that are new on every Send".
- Pushed: no, 13 commits are on no remote branch.
- Merged into `origin/main`: no; 13 ahead, 0 behind.
- Uncommitted work: 5 files (`frontend/src/features/request/components/VariableInput.test.tsx`, `frontend/src/features/request/components/VariableInput.tsx`, `frontend/src/lib/dynamicVariables.ts`, `frontend/src/lib/historyRestore.test.ts`, `frontend/src/lib/historyRestore.ts`). Five edited files in the request variable input and history restore code, about 101 lines added and 14 removed.
- Why it was probably created: Probably a lane copy used for the dynamic variables feature.
- Verdict: **keep**. 13 commits exist only here and on no remote branch. 5 files have changes that were never committed.

#### `~/Projects/api-workspace-lanes/iam-sso-login-1`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/iam-sso-login-1`.
- Last commit: 2026-12-07, by Mustafa: "Add Login with iSupply sign-in (ADR 040, slice 1)".
- Pushed: no, 1 commit are on no remote branch.
- Merged into `origin/main`: no; 1 ahead, 2 behind.
- Uncommitted work: none.
- Why it was probably created: Probably a lane copy used for the Login with iSupply sign-in.
- Verdict: **keep**. 1 commit exist only here and on no remote branch.

#### `~/Projects/api-workspace-lanes/request-wait-time`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/request-wait-time`.
- Last commit: 2026-12-08, by Mustafa: "Add a Settings tab with "Wait up to N seconds" to every request".
- Pushed: no, 14 commits are on no remote branch.
- Merged into `origin/main`: no; 14 ahead, 0 behind.
- Uncommitted work: 10 files (`frontend/src/hooks/useSaveEndpointDraft.test.ts`, `backend/app/Services/ProxyService.php`, `frontend/src/features/request/components/RequestEditors.tsx`, `frontend/src/features/request/components/RequestSettingsEditor.test.tsx`, `frontend/src/features/request/components/RequestSettingsEditor.tsx` and more). Edits to request settings, sending code, and the wait-time helper, plus one new test file.
- Why it was probably created: Probably created to add a wait-time setting to requests, plus related docs and checks.
- Verdict: **keep**. 14 commits exist only here and on no remote branch. 10 files have changes that were never committed.

#### `~/Projects/api-workspace-lanes/sakuga-fx-2-s2`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/sakuga-fx-2-s2`.
- Last commit: 2026-12-02, by Mustafa: "Add the anime level picker, Sound switch, power-up and Bold-and-up boost (SAKUGA-FX-2 slice 2)".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 73 behind.
- Uncommitted work: none.
- Parked notes that name it: `parked/SAKUGA-FX-2-hand-session.md`.
- Why it was probably created: Probably created for the anime-style effects work, but its notes say that work was finished and copied into the main project, so this copy is mostly left over.
- Verdict: **keep**. A parked note names it: `parked/SAKUGA-FX-2-hand-session.md`.

#### `~/Projects/api-workspace-lanes/ux-account-menu-on-profile`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-account-menu-on-profile`.
- Last commit: 2026-12-02, by Mustafa: "Show one project at a time in the sidebar, with a project letter on tabs".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 56 behind.
- Uncommitted work: 11 files (`frontend/src/components/AccountMenu.test.tsx`, `frontend/src/components/AccountMenu.tsx`, `frontend/src/components/workspace/TopBar.tsx`, `frontend/src/pages/AdminProjectsPage.test.tsx`, `frontend/src/pages/AdminProjectsPage.tsx` and more). New account menu files added, top bar and admin and profile pages changed, and the old anime-effects toggle files removed.
- Why it was probably created: Probably created to move the account menu onto the profile area and change how projects appear in the sidebar.
- Verdict: **keep**. 11 files have changes that were never committed.

#### `~/Projects/api-workspace-lanes/ux-compare-environments-b`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-compare-environments-b`.
- Last commit: 2026-12-08, by Mustafa: "Compare a request's answers from two environments".
- Pushed: no, 8 commits are on no remote branch.
- Merged into `origin/main`: no; 8 ahead, 0 behind.
- Uncommitted work: 7 files (`frontend/src/features/request/components/CompareResponses.tsx`, `frontend/src/features/request/components/RequestPanel.compare.test.tsx`, `frontend/src/features/request/components/RequestPanel.tsx`, `frontend/src/features/request/components/URLBar.tsx`, `frontend/src/hooks/useExecuteRequest.ts` and more). Changes to the compare view, request panel, URL bar, and saved state, plus a test.
- Why it was probably created: Probably created to let people compare answers from two environments and fix how sign-in sessions end.
- Verdict: **keep**. 8 commits exist only here and on no remote branch. 7 files have changes that were never committed.

#### `~/Projects/api-workspace-lanes/ux-curl-import-binary-body`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-curl-import-binary-body`.
- Last commit: 2026-12-09, by Mustafa: "Import cURL --data-binary @file as a Binary body naming the file".
- Pushed: no, 15 commits are on no remote branch.
- Merged into `origin/main`: no; 15 ahead, 0 behind.
- Uncommitted work: 4 files (`frontend/src/lib/parseCurl.test.ts`, `frontend/src/lib/parseCurl.ts`, `frontend/src/lib/store.test.ts`, `frontend/src/lib/store.ts`). Edits to the curl import code and the store, with tests.
- Why it was probably created: Probably created to import a curl command that sends a file as the request body, and to clean up demo projects.
- Verdict: **keep**. 15 commits exist only here and on no remote branch. 4 files have changes that were never committed.

#### `~/Projects/api-workspace-lanes/ux-endpoint-selection-shif`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-endpoint-selection-shif`.
- Last commit: 2026-11-26, by Mustafa: "Pick several endpoints with Shift+Up and Shift+Down".
- Pushed: no, 1 commit are on no remote branch.
- Merged into `origin/main`: no; 1 ahead, 101 behind.
- Uncommitted work: 1 file (`docs/plans/UX-endpoint-selection-shift-arrows.md`). A new planning document for that feature, not yet in the project.
- Why it was probably created: Probably created to let people select several endpoints using Shift with the arrow keys.
- Verdict: **keep**. 1 commit exist only here and on no remote branch.

#### `~/Projects/api-workspace-lanes/ux-file-upload-body-b`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-file-upload-body-b`.
- Last commit: 2026-11-30, by Mustafa: "Send Form-data bodies with Text and File rows, through both send paths".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 75 behind.
- Uncommitted work: 3 files (`backend/app/DataTransferObjects/ProxyRequestDTO.php`, `backend/app/Http/Requests/Proxy/ProxyRequestRequest.php`, `backend/app/Services/ProxyService.php`). Edits to the request data, request validation, and the proxy service.
- Why it was probably created: Probably created to send form-data bodies that include text and file rows.
- Verdict: **keep**. 3 files have changes that were never committed.

#### `~/Projects/api-workspace-lanes/ux-form-data-to-urlencoded`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-form-data-to-urlencoded`.
- Last commit: 2026-12-10, by Mustafa: "Carry Form-data Text rows into Urlencoded when the body mode switches".
- Pushed: no, 18 commits are on no remote branch.
- Merged into `origin/main`: no; 18 ahead, 0 behind.
- Uncommitted work: 1 file (`docs/plans/UX-form-data-to-urlencoded-switch.md`). A new planning document for the body type switch.
- Why it was probably created: Probably created to keep form-data text rows when the body type switches to urlencoded, plus sidebar and import tidy-ups.
- Verdict: **keep**. 18 commits exist only here and on no remote branch.

#### `~/Projects/api-workspace-lanes/ux-response-timing-direct-`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-response-timing-direct-`.
- Last commit: 2026-11-30, by Mustafa: "Cover the plain-HTTP and last-entry branches of direct-send timings".
- Pushed: no, 2 commits are on no remote branch.
- Merged into `origin/main`: no; 2 ahead, 91 behind.
- Uncommitted work: 4 files (`docs/plans/UX-response-timing-direct-sends.md`, `electron/main.js`, `frontend/src/lib/requestDispatcher.test.ts`, `frontend/src/lib/requestDispatcher.ts`). A new planning document, edits to the Electron main file and request sending code, and tests, adding about 33 lines.
- Why it was probably created: Probably created to show a time breakdown for requests sent directly, with tests.
- Verdict: **keep**. 2 commits exist only here and on no remote branch. 3 files have changes that were never committed.

#### `~/Projects/api-workspace-lanes/ux-restore-tabs-after-relo`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-restore-tabs-after-relo`.
- Last commit: 2026-11-19, by Mustafa: "Put back a dropped Raw text body and a URL's user:pass@ after a reload; test the panel's restore-then-Save".
- Pushed: no, 3 commits are on no remote branch.
- Merged into `origin/main`: no; 3 ahead, 179 behind.
- Uncommitted work: none.
- Why it was probably created: Probably created to keep unsaved tab edits and Workflow tabs after a page reload, without saving credentials.
- Verdict: **keep**. 3 commits exist only here and on no remote branch.

#### `~/Projects/api-workspace-lanes/ux-restore-workflow-view`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-restore-workflow-view`.
- Last commit: 2026-12-10, by Mustafa: "Reopen a reloaded Workflow tab on Run or Edit as it was left".
- Pushed: no, 18 commits are on no remote branch.
- Merged into `origin/main`: no; 18 ahead, 0 behind.
- Uncommitted work: 1 file (`docs/plans/UX-restore-workflow-view.md`). A new planning document for that change.
- Why it was probably created: Probably created to reopen a reloaded Workflow tab where the user left it.
- Verdict: **keep**. 18 commits exist only here and on no remote branch.

#### `~/Projects/api-workspace-lanes/ux-shipped-features-discov`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-shipped-features-discov`.
- Last commit: 2026-12-08, by Mustafa: "Store a Workflow step's body mode: File rows and Binary, names only".
- Pushed: no, 13 commits are on no remote branch.
- Merged into `origin/main`: no; 13 ahead, 0 behind.
- Uncommitted work: 8 files (`docs/plans/UX-shipped-features-discoverability.md`, `frontend/src/components/WhatsNewDialog.test.tsx`, `frontend/src/components/WhatsNewDialog.tsx`, `frontend/src/lib/whatsNew.test.ts`, `frontend/src/lib/whatsNew.ts` and more). A new planning document, a new What's New dialog and helper with tests, and edits to the account menu and top bar tests.
- Why it was probably created: Probably created to make the app's features easier to find, with a What's New dialog.
- Verdict: **keep**. 13 commits exist only here and on no remote branch. 7 files have changes that were never committed.

#### `~/Projects/api-workspace-lanes/ux-sidebar-double-click-ke`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-sidebar-double-click-ke`.
- Last commit: 2026-12-08, by Mustafa: "Store a Workflow step's body mode: File rows and Binary, names only".
- Pushed: no, 13 commits are on no remote branch.
- Merged into `origin/main`: no; 13 ahead, 0 behind.
- Uncommitted work: 3 files (`frontend/src/features/endpoints/components/EndpointRow.sakuga.test.tsx`, `frontend/src/features/endpoints/components/EndpointRow.test.tsx`, `frontend/src/features/endpoints/components/EndpointRow.tsx`). Edits to the endpoint row and its tests.
- Why it was probably created: Probably created to fix how the sidebar handles double-clicks on endpoints.
- Verdict: **keep**. 13 commits exist only here and on no remote branch. 3 files have changes that were never committed.

#### `~/Projects/api-workspace-lanes/ux-sidebar-same-name-owner`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-sidebar-same-name-owner`.
- Last commit: 2026-11-22, by Mustafa: "Show step marks in Workflow History rows, count runs on delete, add step-removal undo".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 162 behind.
- Uncommitted work: 23 files (`backend/app/Http/Resources/ProjectResource.php`, `backend/app/Services/ProjectService.php`, `backend/tests/Feature/ProjectControllerTest.php`, `frontend/src/components/workspace/ImportPreviewDialog.existingProject.test.tsx`, `frontend/src/components/workspace/TopBar.test.tsx` and more). Edits to about 23 files: backend project code, many tests, the project name helper, and a shared type.
- Why it was probably created: Probably created to make projects with the same name easier to tell apart.
- Verdict: **keep**. 23 files have changes that were never committed.

#### `~/Projects/api-workspace-lanes/ux-sync-query-param-sample`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-sync-query-param-sample`.
- Last commit: 2026-11-19, by Mustafa: "Show a generated sample in an empty synced query param".
- Pushed: no, 1 commit are on no remote branch.
- Merged into `origin/main`: no; 1 ahead, 177 behind.
- Uncommitted work: none.
- Why it was probably created: Probably created to show a generated sample value in an empty synced query parameter.
- Verdict: **keep**. 1 commit exist only here and on no remote branch.

#### `~/Projects/api-workspace-lanes/ux-workflow-a11y-focus-nam`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-workflow-a11y-focus-nam`.
- Last commit: 2026-11-14, by Mustafa: "Make blank Workflow copy neutral, reveal new steps, carry endpoint extract rules".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 257 behind.
- Uncommitted work: 15 files (`frontend/src/features/scenarios/components/ConcurrencyTimeline.test.tsx`, `frontend/src/features/scenarios/components/ConcurrencyTimeline.tsx`, `frontend/src/features/scenarios/components/ScenarioStepCard.test.tsx`, `frontend/src/features/scenarios/components/ScenarioStepCard.tsx`, `frontend/src/features/scenarios/components/ScenarioStepEndpointLabel.test.tsx` and more). Edits to Workflow step and timeline views and their tests, plus three log and patch files saved in the folder.
- Why it was probably created: Probably created to make blank Workflow copy neutral, show new steps, and improve keyboard focus.
- Verdict: **keep**. 13 files have changes that were never committed.

#### `~/Projects/api-workspace-lanes/ux-workflow-file-upload-b`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-workflow-file-upload-b`.
- Last commit: 2026-12-08, by Mustafa: "Send files from a Workflow step: Form-data and Binary".
- Pushed: no, 14 commits are on no remote branch.
- Merged into `origin/main`: no; 14 ahead, 0 behind.
- Uncommitted work: 7 files (`frontend/src/features/scenarios/components/ScenarioRunView.tsx`, `frontend/src/features/scenarios/components/ScenarioSuiteEditView.tsx`, `frontend/src/features/scenarios/components/StepFileBody.test.tsx`, `frontend/src/hooks/useRunScenarioSuite.ts`, `frontend/src/lib/stepFileRows.ts` and more). Edits to seven files: Workflow run and step views, the run hook and store, a file rows helper, and related types.
- Why it was probably created: Probably created to send files from Workflow steps as form-data or binary.
- Verdict: **keep**. 14 commits exist only here and on no remote branch. 7 files have changes that were never committed.

#### `~/Projects/api-workspace-lanes/ux-workflow-run-render-cos`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `lane/ux-workflow-run-render-cos`.
- Last commit: 2026-11-14, by Mustafa: "Offer "Update from endpoint" on a Workflow step that differs".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 256 behind.
- Uncommitted work: 5 files (`frontend/src/features/scenarios/components/ScenarioRunView.tsx`, `frontend/src/features/scenarios/components/ScenarioStepRunView.test.tsx`, `frontend/src/features/scenarios/components/ScenarioStepRunView.tsx`, `docs/plans/UX-workflow-run-render-cost.md`, `frontend/src/features/scenarios/components/ScenarioRunView.renderCost.test.tsx`). Edits to the Workflow run and step views with tests, plus a new planning document and a new test file.
- Why it was probably created: Probably created to offer an Update from endpoint option on a changed Workflow step and to speed up drawing the run view.
- Verdict: **keep**. 4 files have changes that were never committed.

#### `~/Projects/api-workspace-nightfix`

- Repo: api-workspace, main clone `~/Projects/api-workspace`.
- Branch: `night-hardening`.
- Last commit: 2026-12-02, by Mustafa: "Keep the overnight run going through power-offs, low memory and the owner's edits".
- Pushed: no, 1 commit are on no remote branch.
- Merged into `origin/main`: no; 1 ahead, 56 behind.
- Uncommitted work: none.
- Why it was probably created: Probably created as an overnight run that keeps going through power cuts, low memory, and the owner's edits.
- Verdict: **keep**. 1 commit exist only here and on no remote branch.

### isupply-mail

#### `~/Projects/isupply-mail-run-03-ci`

- Repo: isupply-mail, main clone `~/Projects/isupply-mail`.
- Branch: `run/03-ci`.
- Last commit: 2026-12-10, by Mustafa: "wip(03-ci): implement round 1".
- Pushed: no, 3 commits are on no remote branch.
- Merged into `origin/main`: no; 3 ahead, 0 behind.
- Uncommitted work: none.
- Workboy run: `03-ci`, parked.
- Why it was probably created: Probably created as a separate work copy for the CI setup, left over from an automated run that was paused partway.
- Verdict: **keep**. A workboy run, `03-ci`, still uses it (its state: parked). 3 commits exist only here and on no remote branch.

### rx-e2e

#### `~/Projects/rx-e2e-wt/t100`

- Repo: rx-e2e, main clone `~/Projects/rx-e2e`.
- Branch: `wt/t100`.
- Last commit: 2026-12-10, by Mustafa: "Check the claim review setup's money against PMS, and block it until the local database has the new landlord migrations".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 29 behind.
- Uncommitted work: 2 files (`AGENTS.md`, `docs/backlog/tickets/100-claim-review-shared-setup.md`). Two small edits: the agent guidance file and the ticket document.
- Why it was probably created: Probably created as a separate work copy for a ticket about the claim review setup.
- Verdict: **keep**. 2 files have changes that were never committed.

#### `~/Projects/rx-e2e-wt/t130`

- Repo: rx-e2e, main clone `~/Projects/rx-e2e`.
- Branch: `wt/t130`.
- Last commit: 2026-12-10, by Mustafa: "Agents check money expectations against PMS code and docs instead of waiting for the owner".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 30 behind.
- Uncommitted work: 1 file (`docs/backlog/tickets/130-wallet-shared-setup.md`). A small edit to one ticket document.
- Why it was probably created: Probably created to work on a wallet setup ticket, after agents were set to check money figures themselves.
- Verdict: **keep**. 1 file have changes that were never committed.

#### `~/Projects/rx-e2e-wt/t149`

- Repo: rx-e2e, main clone `~/Projects/rx-e2e`.
- Branch: `wt/t149`.
- Last commit: 2026-12-10, by Mustafa: "Agents check money expectations against PMS code and docs instead of waiting for the owner".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 30 behind.
- Uncommitted work: 4 files (`docs/backlog/tickets/149-customer-wallet-money.md`, `docs/backlog/tickets/150-vendor-wallet-payments.md`, `docs/backlog/tickets/213-purchase-invoice-confirm.md`, `specs/vendor-wallet/happy-path.spec.ts`). Edits to three ticket documents and one wallet test.
- Why it was probably created: Probably created to update several money tickets and a wallet test after agents began checking money figures on their own.
- Verdict: **keep**. 4 files have changes that were never committed.

#### `~/Projects/rx-e2e-wt/t151`

- Repo: rx-e2e, main clone `~/Projects/rx-e2e`.
- Branch: `wt/t151`.
- Last commit: 2026-12-10, by Mustafa: "Agents check money expectations against PMS code and docs instead of waiting for the owner".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 30 behind.
- Uncommitted work: 5 files (`docs/backlog/tickets/151-order-source-settlement-and-bank-transfers.md`, `docs/backlog/tickets/152-payment-provider-balance.md`, `fixtures/orderSourceFactory.ts`, `specs/order-source-wallet/happy-path.spec.ts`, `specs/order-source-wallet/hard-testing.spec.ts`). Edits to two ticket documents, a test data file, and two tests.
- Why it was probably created: Probably created to update money-related tickets for order sources and bank transfers.
- Verdict: **keep**. 5 files have changes that were never committed.

#### `~/Projects/rx-e2e-wt/t201`

- Repo: rx-e2e, main clone `~/Projects/rx-e2e`.
- Branch: `wt/t201`.
- Last commit: 2026-12-10, by Mustafa: "Agents check money expectations against PMS code and docs instead of waiting for the owner".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 30 behind.
- Uncommitted work: 2 files (`docs/backlog/tickets/201-opening-stock-import.md`, `docs/backlog/tickets/202-opening-stock-editing.md`). Small edits to two ticket documents.
- Why it was probably created: Probably created to update two stock import tickets after agents began checking money figures themselves.
- Verdict: **keep**. 2 files have changes that were never committed.

#### `~/Projects/rx-e2e-wt/t203`

- Repo: rx-e2e, main clone `~/Projects/rx-e2e`.
- Branch: `wt/t203`.
- Last commit: 2026-12-10, by Mustafa: "Agents check money expectations against PMS code and docs instead of waiting for the owner".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 30 behind.
- Uncommitted work: 6 files (`docs/backlog/tickets/203-barcode-damage.md`, `docs/pms/issues.md`, `fixtures/stockFactory.ts`, `pages/BarcodesPage.ts`, `specs/barcodes/happy-path.spec.ts` and more). Edits to one ticket, a product notes file, test data, a page file, and two barcode tests, adding about 300 lines.
- Why it was probably created: Probably created to update a barcode and damage ticket along with its tests.
- Verdict: **keep**. 6 files have changes that were never committed.

#### `~/Projects/rx-e2e-wt/t205`

- Repo: rx-e2e, main clone `~/Projects/rx-e2e`.
- Branch: `wt/t205`.
- Last commit: 2026-12-10, by Mustafa: "Agents check money expectations against PMS code and docs instead of waiting for the owner".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 30 behind.
- Uncommitted work: 5 files (`pages/BarcodesPage.ts`, `fixtures/adjustStockProducts.ts`, `pages/AdjustStockPage.ts`, `specs/barcodes/list-happy-path.spec.ts`, `specs/stock-adjustments/`). A change to the barcodes page, plus new files for adjusting stock products, a stock adjustment page, a barcode test, and a stock adjustments test folder.
- Why it was probably created: Probably created to add tests and page code for stock adjustments.
- Verdict: **keep**. 5 files have changes that were never committed.

#### `~/Projects/rx-e2e-wt/t250`

- Repo: rx-e2e, main clone `~/Projects/rx-e2e`.
- Branch: `wt/t250`.
- Last commit: 2026-12-10, by Mustafa: "Agents check money expectations against PMS code and docs instead of waiting for the owner".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 30 behind.
- Uncommitted work: 5 files (`docs/backlog/tickets/250-cash-sale-money-and-stock.md`, `pages/PosPage.ts`, `fixtures/saleFactory.ts`, `pages/SaleInvoicePage.ts`, `specs/pos/money-happy-path.spec.ts`). Edits to one ticket and the point-of-sale page, plus new test data, a sale invoice page, and a sale money test.
- Why it was probably created: Probably created to work on a cash sale money and stock ticket, with new tests.
- Verdict: **keep**. 5 files have changes that were never committed.

#### `~/Projects/rx-e2e-wt/t300`

- Repo: rx-e2e, main clone `~/Projects/rx-e2e`.
- Branch: `wt/t300`.
- Last commit: 2026-12-10, by Mustafa: "Agents check money expectations against PMS code and docs instead of waiting for the owner".
- Pushed: yes, every commit is on the remote, but not on a branch of this name.
- Merged into `origin/main`: yes; 0 ahead, 30 behind.
- Uncommitted work: 5 files (`docs/backlog/tickets/300-staff-users-and-roles.md`, `fixtures/userFactory.ts`, `pages/RolesPage.ts`, `pages/UsersPage.ts`, `specs/users/`). A one-line edit to one ticket, plus new test data, two new pages, and a users test folder.
- Why it was probably created: Probably created to work on a ticket for staff users and roles.
- Verdict: **keep**. 5 files have changes that were never committed.

## rx-e2e-wt/run-a and run-b (added 2026-12-17)

Temporary checkouts for two backlog agents writing rx-e2e browser tests. Safe to remove once their session reports; their work is pushed to `main`.

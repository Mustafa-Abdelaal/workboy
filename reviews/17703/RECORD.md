# Review record: 17703 feat(insurance) [17703] |  final reject an item after final approval (DEV)

> **Read this first.** The review record of this work across every PR and review round: which findings were raised, what became of them, and the PR's comment threads.
> **State:** 38 open findings (0 Critical, 15 Major, 23 Minor) · last reviewed through `4f6c76833b`.
> **Next step:** give your verdict on each finding in REVIEW-2026-12-14-3.md.

## PRs

| PR | Branches | Status | Link |
|---|---|---|---|
| 17140 | pivot/dev/17703-final-reject-item-after-final-approval → development | abandoned 2026-12-10 (moved to staging) |  |
| 17174 | pivot/stg/17703-final-reject-item-after-final-approval into development | active | https://dev.azure.com/milesegyptdt/RX/_git/rx-backend/pullrequest/17174 |

## Review rounds

| Date | Reviewed through | Outcome |
|---|---|---|
| 2026-12-10 | dd2f83346 | CONDITIONAL + TESTS MISSING: 0 Critical, 13 Major, 15 Minor; not posted yet. Threads 115068/115075 fixed for named shapes, 115070 fixed on pharmacy side only (F4) |
| 2026-12-13 | `dc6f4df040` | 5 finding(s): 2 Major, 3 Minor (REVIEW-2026-12-13.md) |
| 2026-12-14 | `3ad7b4dd19` | INCOMPLETE: the planner failed (one reviewer read the whole PR); the reviewer of the whole PR failed (5653 file(s) not reviewed, listed in the summary). From the stages that ran: 5 finding(s): 1 Major, 4 Minor (REVIEW-2026-12-14.md) |
| 2026-12-14 | `3ad7b4dd19` | 8 finding(s): 2 Major, 6 Minor (REVIEW-2026-12-14-2.md) |
| 2026-12-14 | `4f6c76833b` | 7 finding(s): 3 Major, 4 Minor (REVIEW-2026-12-14-3.md) |

## Findings

Status: open, fixed, disputed, won't fix or regressed (fixed earlier and back again).

| ID | Severity | Rule | Where | What goes wrong | Status | Thread | Found by | Last checked |
|---|---|---|---|---|---|---|---|---|
| F1 | Major | TX |  | checklist whole-claim reject inside payout window: pending stuck +X, balance −X, MP withdraws undeposited X | open | — | C2 + deep | dd2f83346 |
| F2 | Major | TX |  | return synced inside payout window then item reject: share taken from one bucket, pending stuck | open | — | deep A+B | dd2f83346 |
| F3 | Major | G1 |  | item reject re-prices other lines at today's RX rate; removed category blocks the reject | open | — | C2 + deep | dd2f83346 |
| F4 | Major | — |  | sub-total limit: landlord share ignores other lines' landlord return rows → insurance company over-billed | open | — | deep A | dd2f83346 |
| F5 | Major | — |  | last-item share skips earlier-flagged lines' return rows → residue stuck in rejected | open | — | deep A | dd2f83346 |
| F6 | Major | S5 |  | partial return of last-item line under sub-total limit uses straight per-unit math | open (item path: owner) | — | C2 + deep | dd2f83346 |
| F7 | Major | — |  | landlord give-back gated on pharmacy amount; 0 pharmacy share → rejected_items_amount never given back | open | — | deep B | dd2f83346 |
| F8 | Major | — |  | unrounded per-unit give-back leaves 0.01 after thirds | open | — | deep B | dd2f83346 |
| F9 | Major | S9 |  | collected statements: own statement rewritten, return statements zeroed but not recalculated; filter untested | open (owner) | — | C1 + C3 + deep | dd2f83346 |
| F10 | Major | AC5 |  | history row has no money amounts or bucket | open | — | C1 + C3 + deep | dd2f83346 |
| F11 | Major | — |  | landlord insurance company wallet skipped on item path, raised by last-item return | open (owner) | — | C3 + deep | dd2f83346 |
| F12 | Major | TS8 |  | no test with mismatched calculation modes | open | — | C3 | dd2f83346 |
| F13 | Major | TS8 |  | no test with two item-path rejects on one claim | open | — | C3 | dd2f83346 |
| F14 | Minor | E4 |  | reason >1000 chars fails silently | open | — | C1 | dd2f83346 |
| F15 | Minor | API |  | API lacks final_rejected | open | — | C1 | dd2f83346 |
| F16 | Minor | L27 |  | duplicated logic | open | — | C1 | dd2f83346 |
| F17 | Minor | DB5 |  | default(0) on new column | open (owner) | — | C1 + sweep | dd2f83346 |
| F18 | Minor | TX4 |  | long landlord transaction | open | — | C1 | dd2f83346 |
| F19 | Minor | SN9 |  | final-rejected returned lines re-counted forever | open | — | C2 | dd2f83346 |
| F20 | Minor | G28 |  | unrelated POS cart change, makes product consumer_price fallback live | open (owner) | — | C2 + deep | dd2f83346 |
| F21 | Minor | TS11 |  | landlord Livewire action tested on tenant base | open (owner) | — | C3 | dd2f83346 |
| F22 | Minor | doc |  | wrong permission rollout command, "once" job count, stale lines, rejected-options §4, open §7 | open | — | C1 + C3 | dd2f83346 |
| F23 | Minor | CLAUDE.md |  | general doc change on feature branch | open | — | C3 | dd2f83346 |
| F24 | Minor | G21 |  | scenario IDs with no ledger, two point at wrong test | open | — | C3 | dd2f83346 |
| F25 | Minor | TS10/TS9 |  | redundant tests; production steps copied by hand | open | — | C3 | dd2f83346 |
| F26 | Minor | TS8 |  | reason length, Arabic keys, pharmacy page render untested | open | — | C3 | dd2f83346 |
| F27 | Minor | G7/G32/L10/G11 |  | strict_types missing on touched files, untyped closures, blanket withoutGlobalScopes in loadTenantClaim | open | — | sweep | dd2f83346 |
| F28 | Minor | — |  | removing lockForUpdate in finalRejectUnderClaimLock fails no test | open | — | C3 | dd2f83346 |
| F29 | Major | — | app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:237 | An item final reject can rewrite another line's return row on a statement the insurance company already paid against | fixed | 115416 | deep check | 4f6c76833b |
| F30 | Major | — | app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:244 | An item final reject can rewrite another line's landlord return row that sits on a statement the insurance company already paid | fixed | 115417 | deep check | 4f6c76833b |
| F31 | Minor | — | docs/feature/insurance-final-reject-item.md:12 | The feature doc and PR description disagree with the code about claims whose statement has already taken money | open | 115418 | reviewer (landlord review screen and statements) | 4f6c76833b |
| F32 | Minor | L13 | app/Livewire/Landlord/InsuranceInvoiceReview.php:1170 | The Livewire final reject action pulls its service from the container inside the action | fixed | 115419 | deep check, reviewer (landlord review screen and statements) | 4f6c76833b |
| F33 | Minor | — | docs/feature/insurance-final-reject-item.md:54 | The feature doc and the PR description no longer describe what the latest commits do | fixed | 115420 | deep check | 4f6c76833b |
| F34 | Major | — | app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php:1 | The DEV pull request carries another story's unreviewed customer-app work into development | open | — | deep check | 3ad7b4dd19 |
| F35 | Minor | — | app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:168 | The PR description calls the paid-statement refusal a follow-up, but the code already refuses it | open | — | deep check | 4f6c76833b |
| F36 | Minor | — | docs/rules/php-layers.md:104 | A general rule file change rides the feature branch | open | — | deep check | 4f6c76833b |
| F37 | Minor | — | docs/rules/php-layers.md:103 | A general coding rule (L27 in php-layers.md) was committed on the feature branch | open | — | deep check | 3ad7b4dd19 |
| F38 | Minor | — | docs/feature/insurance-final-reject-item.md:23 | Feature doc names the wrong command for how the new landlord permission reaches existing environments | open | — | deep check, reviewer (final reject of an approved claim line) | 3ad7b4dd19 |
| F39 | Major | — | app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:175 | The last line of an older claim can never be final-rejected: return rows synced before late August 2026 look 'not synced' forever | open | — | deep check | 3ad7b4dd19 |
| F40 | Major | — | app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php:391 | Returning a final-rejected line reads the claim's statement status without a lock, so a statement payment saved at the same moment can still lower a paid statement's rejected figure | open | — | deep check | 4f6c76833b |
| F41 | Minor | — | app/Livewire/Landlord/InsuranceInvoiceReview.php:1180 | Refusals a reviewer hits in normal use show a bare 403 page instead of a message | open | — | deep check | 3ad7b4dd19 |
| F42 | Minor | — | docs/feature/insurance-final-reject-item.md:21 | The PR description is out of date: it lists the paid-statement refusal as a follow-up and counts one tenant migration | open | — | deep check | 3ad7b4dd19 |
| F43 | Minor | — | app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:257 | PR description is out of date: the refusal it calls a follow-up is already in the code, and there are two tenant migrations, not one | open | — | deep check | 3ad7b4dd19 |
| F44 | Minor | G32 | app/Services/Tenant/CrudServices/CartService.php:144 | New eager-load closure and arrow function in the POS cart read have no types | open | — | reviewer (customer pharmacy stock checks (story 17705)) | 3ad7b4dd19 |
| F45 | Major | — | database/migrations/2026_12_14_100000_backfill_contracted_rx_commission_rate_on_final_approval_invoice_items.php:29 | Claims still in review at deploy keep no sold RX rate, so a later item final reject re-prices their other lines at today's rate | open | — | deep check | 4f6c76833b |
| F46 | Major | DB10 | database/migrations/2026_12_14_100000_backfill_contracted_rx_commission_rate_on_final_approval_invoice_items.php:31 | The sold RX rate backfill skips claims still in review, so their lines are later re-priced at today's RX rate on an item final reject | open | — | deep check | 4f6c76833b |
| F47 | Minor | G22 | tests/Tenant/InsurancePayout/InsuranceFinalRejectItemTest.php:1004 | Test docblocks cite PR thread numbers | open | — | deep check | 4f6c76833b |
| F48 | Minor | — | app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:174 | The last line's final reject is refused with a bare 403 while a return of the sale waits to sync, and the button is still shown | open | — | deep check | 4f6c76833b |

## PR comment threads

Azure DevOps does not show thread ids, so each is listed with what its first comment says.

| PR | Thread | What the comment says | File and line | Author | Status |
|---|---|---|---|---|---|
| 17174 | 115066 | Copied from PR 17140, originally by rami.amro.ahmed. | app/Listeners/Tenants/Wallet/ActivatePendingBalance.php:71 | Ahmed Bakr | fixed |
| 17174 | 115067 | Copied from PR 17140, originally by rami.amro.ahmed. | app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php:212 | Ahmed Bakr | fixed |
| 17174 | 115068 | Copied from PR 17140, originally by rami.amro.ahmed. | app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:145 | Ahmed Bakr | active; settled 2026-12-14: fixed (for the record only) |
| 17174 | 115070 | Copied from PR 17140, originally by rami.amro.ahmed. | app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:209 | Ahmed Bakr | active; settled 2026-12-14: fixed (for the record only) |
| 17174 | 115072 | Copied from PR 17140, originally by rami.amro.ahmed. | app/Livewire/Landlord/InsuranceInvoiceReview.php:1149 | Ahmed Bakr | fixed |
| 17174 | 115073 | Copied from PR 17140, originally by rami.amro.ahmed. | app/Policies/Landlord/WalletInvoicePolicy.php:79 | Ahmed Bakr | fixed |
| 17174 | 115074 | Copied from PR 17140, originally by rami.amro.ahmed. | resources/views/livewire/Landlord/insurance-invoice-review.blade.php:410 | Ahmed Bakr | fixed |
| 17174 | 115075 | Copied from PR 17140, originally by rami.amro.ahmed. | app/Models/Tenant/Invoice.php:257 | Ahmed Bakr | active; settled 2026-12-14: fixed (for the record only) |
| 17174 | 115077 | @<9ec3c2db-c657-6ea8-a493-a64e66a3bb3c this PR replaces PR 17140, which targeted development and is now aband… | the whole PR | Ahmed Bakr | closed |
| 17174 | 115249 | Minor · SEC The final-reject history row puts the POS item name into HTML unescaped | resources/views/rx-credit-insurance-invoices/index.blade.php:265 | rami.amro.ahmed | fixed |
| 17174 | 115250 | Major Under a sub-total cap, other lines' landlord return rows keep their old amount after an item final reje… | app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:184 | rami.amro.ahmed | fixed |
| 17174 | 115251 | Major Final-rejecting one item re-prices every other approved line at today's RX commission rate | app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php:728 | rami.amro.ahmed | active; settled 2026-12-14: fixed (for the record only) |
| 17174 | 115252 | Major An item final reject can change a statement that already took money | app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:111 | rami.amro.ahmed | active; settled 2026-12-14: fixed (for the record only) |
| 17174 | 115253 | Major Should the landlord wallet balance stay unchanged when an item final reject happens after payout? | app/Listeners/Tenants/Wallet/RejectActivatedBalance.php:64 | rami.amro.ahmed | active; settled 2026-12-14: disputed (for the record only) |
| 17174 | 115254 | Minor The landlord review API doesn't say a line was final-rejected | app/Http/Resources/Landlord/Api/V1/WalletInvoiceDetailsResource.php:81 | rami.amro.ahmed | fixed |
| 17174 | 115255 | Minor The return-cancellation branches can't run today, and this one changes an existing path untested | app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php:208 | rami.amro.ahmed | active; settled 2026-12-14: fixed (for the record only) |
| 17174 | 115256 | Minor The landlord rejecteditemsamount give-back is gated on the pharmacy share | app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php:382 | rami.amro.ahmed | fixed |
| 17174 | 115416 | Major An item final reject can rewrite another line's return row on a statement the insurance company already… | app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:237 | Mustafa | active; settled 2026-12-14: fixed |
| 17174 | 115417 | Major An item final reject can rewrite another line's landlord return row that sits on a statement the insura… | app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:244 | Mustafa | active; settled 2026-12-14: fixed |
| 17174 | 115418 | Minor The feature doc and PR description disagree with the code about claims whose statement has already take… | docs/feature/insurance-final-reject-item.md:12 | Mustafa | active; settled 2026-12-14: partly fixed |
| 17174 | 115419 | Minor · L13 The Livewire final reject action pulls its service from the container inside the action | app/Livewire/Landlord/InsuranceInvoiceReview.php:1170 | Mustafa | active; settled 2026-12-14: fixed |
| 17174 | 115420 | Minor The feature doc and the PR description no longer describe what the latest commits do | docs/feature/insurance-final-reject-item.md:54 | Mustafa | active; settled 2026-12-14: fixed |
| 17174 | 115425 | Major · TX The "statement took money" check reads the statement without a lock, so a payment that commits dur… | app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:249 | rami.amro.ahmed | active; settled 2026-12-14: fixed (for the record only) |
| 17174 | 115426 | Major A last-item final reject while a return of the sale has not synced yet leaves rejectedbalance above 0 a… | app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:219 | rami.amro.ahmed | active; settled 2026-12-14: fixed (for the record only) |
| 17174 | 115427 | Major Returning a final-rejected line after its claim's statement took money still lowers the claim's rejecte… | app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php:394 | rami.amro.ahmed | active; settled 2026-12-14: fixed (for the record only) |
| 17174 | 115635 | Major The F27 fix only reaches claims priced after this deploy: contractedrxcommissionrate is added nullable… | app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php:428 | rami.amro.ahmed | active; settled 2026-12-14: fixed (for the record only) |
| 17174 | 115636 | Major A last-item final reject recalculates only the claim's own statement, so a return row on a later statem… | app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:110 | rami.amro.ahmed | active; settled 2026-12-14: fixed (for the record only) |

## Owner rulings

None yet.

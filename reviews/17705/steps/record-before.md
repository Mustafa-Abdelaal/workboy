# Review record: 17705 Consumer App [17705] |  Customer pharmacy stock validation (STG)

> **Read this first.** The review record of this work across every PR and review round: which findings were raised, what became of them, and the PR's comment threads.
> **State:** 1 open findings (0 Critical, 1 Major, 0 Minor) · last reviewed through `a3ce4bcaa1`.
> **Next step:** give your verdict on each finding in REVIEW-2026-12-11-2.md.

## PRs

| PR | Branches | Status | Link |
|---|---|---|---|
| 17173 | pivot/stg/17705-customer-pharmacy-stock-validation into staging | active | https://dev.azure.com/milesegyptdt/RX/_git/rx-backend/pullrequest/17173 |

## Review rounds

| Date | Reviewed through | Outcome |
|---|---|---|
| 2026-12-11 | `a3ce4bcaa1` | 1 finding(s): 1 Major (REVIEW-2026-12-11.md) |
| 2026-12-11 | `a3ce4bcaa1` | no findings (REVIEW-2026-12-11-2.md) |

## Findings

Status: open, fixed, disputed, won't fix or regressed (fixed earlier and back again).

| ID | Severity | Rule | Where | What goes wrong | Status | Thread | Found by | Last checked |
|---|---|---|---|---|---|---|---|---|
| F1 | Major | — | app/Http/Resources/Landlord/Api/V1/PharmacyResource.php:57 | The pharmacy list's missing items carry a product id the customer app has never seen, so it can't match them to cart lines | open | 115291 | deep check | a3ce4bcaa1 |

## PR comment threads

Azure DevOps does not show thread ids, so each is listed with what its first comment says.

| PR | Thread | What the comment says | File and line | Author | Status |
|---|---|---|---|---|---|
| 17173 | 115162 | Minor · L14 Raising the quantity of a line on a submitted or cancelled request walks every tenant and answers… | app/Services/Landlord/BusinessServices/Customer/OrderRequest/UpdateOrderRequestItemService.php:132 | rami.amro.ahmed | active; settled 2026-12-11: fixed (for the record only) |
| 17173 | 115163 | Major Adding or raising a line checks every serving pharmacy instead of the one the customer already picked,… | app/Services/Landlord/BusinessServices/Customer/OrderRequest/CreateOrderRequestItemService.php:197 | rami.amro.ahmed | active; settled 2026-12-11: fixed (for the record only) |
| 17173 | 115164 | Minor The message says "out of stock" also when the pharmacy simply holds less than the quantity asked for | lang/en/app.php:108 | rami.amro.ahmed | active; settled 2026-12-11: fixed (for the record only) |
| 17173 | 115165 | Minor A refused add or raise visits every serving tenant database, one by one, inside the request | app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php:134 | rami.amro.ahmed | active; settled 2026-12-11: disputed (for the record only) |
| 17173 | 115166 | Minor · L7 A BusinessService with four public entry points and no handle() | app/Services/Landlord/BusinessServices/Customer/OrderRequest/PharmacyStockAvailabilityService.php:27 | rami.amro.ahmed | active; settled 2026-12-11: fixed (for the record only) |
| 17173 | 115291 | Major The pharmacy list's missing items carry a product id the customer app has never seen, so it can't match… | app/Http/Resources/Landlord/Api/V1/PharmacyResource.php:57 | Mustafa via workboy | active; settled 2026-12-11: not fixed |

## Owner rulings

None yet.

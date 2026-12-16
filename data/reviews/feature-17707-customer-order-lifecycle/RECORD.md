# Review record: feature-17707-customer-order-lifecycle Consumer App [17707] |  Customer order lifecycle Actions (DEV)

> **Read this first.** The review record of this work across every PR and review round: which findings were raised, what became of them, and the PR's comment threads.
> **State:** 9 open findings (0 Critical, 8 Major, 1 Minor) · last reviewed through `5d0db287f2`.
> **Next step:** give your verdict on each finding in REVIEW-2026-12-14.md.

## PRs

| PR | Branches | Status | Link |
|---|---|---|---|
| 17225 | feature/17707-customer-order-lifecycle into development | active | https://dev.azure.com/milesegyptdt/RX/_git/rx-backend/pullrequest/17225 |

## Review rounds

| Date | Reviewed through | Outcome |
|---|---|---|
| 2026-12-14 | `5d0db287f2` | 9 finding(s): 8 Major, 1 Minor (REVIEW-2026-12-14.md) |

## Findings

Status: open, fixed, disputed, won't fix or regressed (fixed earlier and back again).

| ID | Severity | Rule | Where | What goes wrong | Status | Thread | Found by | Last checked |
|---|---|---|---|---|---|---|---|---|
| F1 | Major | — | app/Enum/InvoiceStatusEnum.php:10 | A customer's cancel never reaches the pharmacy invoice, so a published order stays live in the POS with its stock gone | open | — | reviewer (customer order reject, cancel and status sync), deep check | 5d0db287f2 |
| F2 | Major | — | app/Services/Tenant/CrudServices/InvoiceService.php:464 | Cancelling a paid customer order marks the invoice Cancelled by pharmacy while the customer still sees Completed | open | — | reviewer (customer order reject, cancel and status sync), deep check | 5d0db287f2 |
| F3 | Major | — | app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php:53 | One customer-cancelled order makes the courier's whole Collect all fail, and nothing can clear it | open | — | reviewer (publish and collect guards for customer orders), deep check | 5d0db287f2 |
| F4 | Major | — | app/Services/Landlord/BusinessServices/Customer/OrderRequest/CancelOrderRequestService.php:25 | A customer cancel never reaches the tenant invoice, so the pharmacy is left with a draft or an unpaid published invoice it cannot collect | open | — | deep check | 5d0db287f2 |
| F5 | Major | TX4 | app/Services/Landlord/CrudServices/OrderRequestService.php:100 | A customer cancel that lands during Collect or Publish leaves a paid or published invoice for a cancelled order | open | — | deep check | 5d0db287f2 |
| F6 | Major | — | app/Http/Controllers/Tenants/Pos/V1/POSController.php:186 | The generic invoice status endpoint now completes or cancels a landlord order with no permission check and no cancelled-order guard | open | — | deep check | 5d0db287f2 |
| F7 | Major | TN3 | database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php:17 | The new tenant migration names the tenant connection, which TN3 forbids | open | — | deep check | 5d0db287f2 |
| F8 | Major | TN9 | database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php:17 | The new invoice column is named landlord_order_request_id, which breaks the repo's *_landlord_id naming rule | open | — | deep check | 5d0db287f2 |
| F9 | Minor | TX10 | app/Services/Tenant/BusinessServices/POSInvoice/RejectCustomerOrderDraftService.php:40 | A failed reject leaves the order rejected in the landlord and the draft stuck with no buttons, and a retry is refused | open | — | reviewer (customer order reject, cancel and status sync) | 5d0db287f2 |

## PR comment threads

Azure DevOps does not show thread ids, so each is listed with what its first comment says.

| PR | Thread | What the comment says | File and line | Author | Status |
|---|---|---|---|---|---|
| 17225 | 115737 | not needed | database/migrations/2026_12_09_100000_add_landlord_order_request_id_to_invoices_table.php:19 | Mustafa | active |
| 17225 | 115738 | reverse this with a hasOne relation | app/Models/Tenant/Invoice.php:107 | Mustafa | active |
| 17225 | 115750 | Copied from PR 17160 (thread 115199, by rami.amro.ahmed) so all review for this story sits on this PR. | resources/views/pos/components/_actions.blade.php:2 | Ahmed Bakr | active |
| 17225 | 115751 | Copied from PR 17160 (thread 115200, by rami.amro.ahmed) so all review for this story sits on this PR. | app/Services/Landlord/BusinessServices/Customer/Order/SyncOrderRequestFromInvoiceService.php:52 | Ahmed Bakr | active |
| 17225 | 115752 | Copied from PR 17160 (thread 115201, by rami.amro.ahmed) so all review for this story sits on this PR. | app/Services/Landlord/CrudServices/OrderRequestService.php:100 | Ahmed Bakr | active |
| 17225 | 115753 | Copied from PR 17160 (thread 115202, by rami.amro.ahmed) so all review for this story sits on this PR. | app/Services/Tenant/BusinessServices/POSInvoice/CollectInvoice/CourierPendingInvoiceCollection.php:57 | Ahmed Bakr | active |

## Owner rulings

None yet.

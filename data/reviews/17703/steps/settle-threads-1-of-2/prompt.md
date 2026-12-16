You are settling the open comment threads of a pull request that is being reviewed again. Each thread below raised a
problem in an earlier round. The author may have pushed a fix since, replied to the thread, or both. Your job is to
say, for every thread, whether the problem is now fixed, using the reviewed code: the author's feature branch as
pushed now, with the latest main branch merged in. A fix that sits only on the PR's merge branch (a pivot branch) and not
on the feature branch does not count here; the branch checks report that separately.

You may read anything in the worktree (the current directory) and run read-only git commands. You may not change any
file. The reviewed commit is `4f6c76833b54570ecaa436c9ea73c34e7c17f9a9`; read a file there with `git show 4f6c76833b54570ecaa436c9ea73c34e7c17f9a9:<path>` when the excerpt below is
not enough. Look for the problem itself, not only the line it was attached to: code moves, and a fix can sit in
another method or file.

## How to write (every sentence you write is read by the owner)

The owner usually has not read the code. Every line you write must make sense without looking anything up.

- Talk like a normal person. Short, plain words. No filler ("delve", "crucial", "robust", "not just X but Y").
- Keyword first, one fact per sentence, so a skimming eye catches "added event X", "new event is in createOrder()",
  "event does Y". Say who does what. No emojis.
- Never use a bare reference. No chunk numbers, no internal stage or step names, no bare comment-thread ids, no
  labels the reader cannot look up. Rule codes from the repo's rules folder (like `TX3`) are fine: they can be looked up.
- Explain any name you make up, the first time you use it, in one plain sentence.
- Give full context for code: which class and method, what that class and method are responsible for, what the
  specific part does, and why it is wrong. Quote the line when that helps.
- Use the repo's own domain words (from its glossary, CONTEXT.md and code), never a generic synonym (landlord, tenant,
  insurance company, product).
- When money is involved, spell the figures out in plain steps with real numbers.
- Write a class name alone in backticks (`InsuranceInvoiceReview`): the script turns it into a hover link.

Before and after:

- Bad: "Changes createOrder() to also dispatch a new event X that does Y."
  Good: "Added event X in createOrder(). It does Y."
- Bad: "The listener was refactored so that it now recomputes the amount while holding the claim lock."
  Good: "Changed handle() in ActivatePendingBalance. It locks the claim first. Then it recomputes the amount."
- Bad: "Validation of the request is made stricter with respect to the reason field."
  Good: "Reason is now required. An empty reason is refused."

## How to settle each thread

Give every thread exactly one settlement:

- `fixed`: the problem the thread describes can no longer happen. Say what changed, in plain words.
- `not fixed`: the problem is still there. Say what is still missing and why it matters, briefly.
- `partly fixed`: some of it is fixed, some is not. Say what changed and what is still missing.
- `disputed`: someone replied on the thread disagreeing (it is not a bug, it is on purpose, it is handled
  elsewhere) and did not change the code to fix it. Weigh their argument honestly against the code: read what they
  point at. Say plainly whether it holds (`holds`: true means they are right and the concern can be dropped; false
  means the concern stands, and say why).

A reply that only says "fixed" or "done" is not proof: check the code. A thread you can not settle from the code
still gets your best settlement, with what you could not check said in `reason`.

`reason` is one paragraph for the owner, who has not read the code: which class and method, what it does now, and
why that settles the thread. `what_changed`, `missing`, `why_it_matters` and `answer` may be sent to the PR's author
as a reply, so write them as one person to another: plain, short, polite, with no internal labels, no thread ids, no
review stage or model names.

## The pull request

PR 17174: feat(insurance) [17703] |  final reject an item after final approval (DEV) (pivot/stg/17703-final-reject-item-after-final-approval into development, by Ahmed Bakr)

Under review: the branch pivot/stg/17703-final-reject-item-after-final-approval with the latest main merged in; the change is what it adds to main.

PR description:
A reviewer can now final-reject one line of a claim that already passed final approval, from the claim review screen.

What it does
- Moves the line's share out of pending (or out of the paid balance once the payout ran) into rejected, on both wallets and both claims, and recalculates the statement totals.
- Stores what was booked (landlord `wallet_invoices.rejected_items_amount`, tenant `invoice_items.final_rejected_*_share`) so a later return of the line takes back exactly that share.
- Payout activation locks the claim and recomputes the amount under the lock, and stops for a claim whose every line is rejected.
- The Marketplace wallet sync is queued after commit and skips a payout that already went out, so a rollback or a second fire sends nothing.

Migrations: one landlord, one tenant, both additive.

Design: `docs/feature/insurance-final-reject-item.md`
Tests: `tests/Tenant/InsurancePayout/InsuranceFinalRejectItemTest.php`, `InsuranceFinalRejectItemRaceConditionsTest.php`

Follow-up (not in this PR): refuse item final reject once the claim's statement is partially collected or collected.

Work item 17703 (User Story): Medical Insurance | Apply final Reject on item after Final Approval
Description:
As an authorized user,
I want to perform a final rejection on individual items within an already approved insurance invoice,
so that rejected items are excluded from the invoice's financial calculations and the updated amounts are reflected correctly in Landlord and the Pharmacy Credit Wallet.
Acceptance criteria:
Problem Statement
Currently, once an insurance invoice is approved, users cannot reject individual items within it. There is a need to allow authorized users to perform a final rejection on specific items even after invoice approval, with the invoice being recalculated accordingly. The financial impact must be reflected correctly in both Landlord and the Pharmacy Credit Wallet, regardless of whether the pharmacy has already received the payment or the invoice is still approved but awaiting payout according to its Payout Plan.

Acceptance Criteria
1. Final Item Rejection
- Allow authorized users to select and perform a Final Reject on individual items within an already approved insurance invoice.

- Allow rejection of one or multiple items without rejecting the entire invoice.

- Require the user to provide a rejection reason to be displayed in the tenant.

- Keep the rejection final and prevent the rejected items from being included in subsequent approved invoice calculations.

- Prevent double subtraction if the admin finally rejects an item and then finally rejects the invoice.

2. Invoice Recalculation
- Automatically recalculate the invoice after an item is finally rejected.

- Update the invoice totals and all related financial calculations based on the remaining approved items of insurance share in landlord and tenant wallet (invoice amount).

- Ensure rejected item amounts are excluded from the invoice's eligible amount.

3. Landlord and Pharmacy Credit Wallet Synchronization
- Reflect the updated invoice amounts and rejection details in Landlord.

- Update the Pharmacy Credit Wallet according to the invoice's recalculated financial entitlement.

- Apply the required financial adjustments in both scenarios:
- Already Paid Out: If the pharmacy has already received the payment, record the necessary adjustment against the amount previously credited.

- Approved but Not Yet Paid Out: If the invoice is still awaiting payout according to its Payout Plan, adjust the pending amount before the payout takes place.

- Ensure the same rejected amount is not deducted or adjusted more than once.

4. Permissions
- Introduce a dedicated permission for performing Final Reject on items within approved invoices.

- Restrict this action to users with the dedicated permission, independently of existing invoice rejection permissions.

5. Audit Trail and Localization
- Record the rejected items, rejection reason, user, date, and resulting financial adjustments.

- Display the updated item and invoice statuses consistently across Landlord and the Pharmacy Credit Wallet.

- Support Arabic and English localization for the action, statuses, confirmation messages, and rejection reasons.

6. Validation and Regression
- Test both paid-out and approved-but-not-paid-out invoice scenarios.

- Verify invoice recalculation, wallet balances, pending payouts, and Landlord financial records.

- Ensure historical transactions remain traceable and no duplicate financial adjustments occur.

The owner's spec and what to look at:
So this was already reviewed before so check the current open comments and make sure they're all resolved, and then review the new changes to make sure they didn't cause any new issues. Also update our feature/branch summary with the new changes

## The threads

### Thread ref 1

Posted by Mustafa (this review tool, in an earlier round), on `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:237`.

Comments, oldest first:

1. **Mustafa:** **Major** An item final reject can rewrite another line's return row on a statement the insurance company already paid against
   
   **What's wrong:** statementTookMoney() only checks the claim's own statement and the statements of the rejected line's return rows (`findBy('invoice_item_id', $invoiceItemId)`). On a claim under a sub-total limit, though, `UpdateInsuranceInvoiceService::moveFinalRejectedItemShare()` (lines 231-255) also re-prices the landlord return rows of the other lines once the rejected line leaves the cap, and writes their new `amount` with `$landlordReturn->update(['amount' => ...])`. Those rows can sit on a later statement. Nothing checks whether that statement took money. `handle()` then queues a totals recalculation only for statements that have not taken money (`getUncollectedIds`), so the row on the collected statement changes while that statement's stored totals stay as they were. This gap came in with the fix that re-prices the other lines' landlord return rows, which the earlier review asked for.
   **Why it matters:** This uses the PR's own test case (`test_final_rejecting_an_item_under_a_sub_total_limit_after_another_line_came_back_in_part_leaves_nothing_stranded_in_pending`). The sub-total limit is 80. One claim has a 60 line and two units of a 40 line. The customer returns one unit of 40, and its landlord return row is worth 0. Rejecting the 60 line re-prices that return row to -30. Now put the return on next month's statement, and say the insurance company has already paid part of that statement. The return row on the paid statement drops from 0 to -30 after the payment. The next totals recalculation of that statement, for example when another return lands on it, lowers its approved balance by 30 below what was paid against it. Meanwhile the claim's own statement books 30 as rejected. The landlord's statement figures stop matching the money collected.
   **How likely:** needs unusual but possible steps in the UI
   **How to fix:** Check the statements of every return row of the claim, not only the rejected line's rows. Any of them can be re-priced on a sub-total-limit claim. If that blocks too much on claims with no sub-total limit, run the wider check only when the claim has a sub-total limit. Either way, add a test where the other line's return sits on a statement that took money and the reject is refused.
   
   An example of the fix; check it against your code before using it.
   
   ```php
   private function statementTookMoney(WalletInvoice $landlordWalletInvoice, string $invoiceItemId): bool
   {
       // Every return row of the claim, not only this line's: under a sub-total limit the other lines' return rows re-price when this line leaves the cap
       $statementIds = $landlordWalletInvoice->linkedReturns()
           ->pluck('insurance_statement_id')
           ->push($landlordWalletInvoice->insurance_statement_id)
           ->filter()
           ->unique()
           ->all();
   
       /** @var Collection<int, InsuranceStatement> $statements */
       $statements = $this->insuranceStatementService->findByIds($statementIds, ['id', 'status']);
   
       return $statements->contains(fn (InsuranceStatement $statement): bool => $statement->hasTakenMoney());
   }
   ```
2. **Ahmed Bakr:** Fixed in `40f904027`. `statementTookMoney` now reads the statements of every return row of the claim (through `parent_wallet_invoice_id`) plus the claim's own statement, so another line's return sitting on a collected statement refuses the reject. The review page hides the button on every line in that case.
   
   Test: S13. It uses a 60 line and two units of 40 under a sub-total limit of 80, with one unit's return on next month's statement marked partially collected. The reject is refused, and the return row and the landlord claim stay as they were.

The code now:

`app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php` lines 222-252 at `4f6c76833b` (the thread's line may have moved since it was posted):
```
  222      {
  223          $soldShare = $this->insuranceAmountCalculatorService->calculatePendingInsuranceBalanceAmount($tenantClaim) + $this->insuranceAmountCalculatorService->calculateReturnRowsPending($returnRows);
  224  
  225          $returnedQuantity = $returnRows
  226              ->filter(fn (TenantWalletInvoice $returnRow): bool => $returnRow->invoiceable instanceof InvoiceReturn && $returnRow->invoiceable->invoice_item_id === $item->id)
  227              ->sum(fn (TenantWalletInvoice $returnRow): float => $this->insuranceAmountCalculatorService->calculateReturnedQuantity($returnRow));
  228  
  229          // The line is never fully returned here (handle() refuses that), so there is always a unit left to scale from
  230          return $this->insuranceAmountCalculatorService->scaleShareToWholeLine($soldShare, $item, (float) $returnedQuantity) ?? round($soldShare, 2);
  231      }
  232  
  233      /**
  234       * The insurance company return rows of the claim's sale, each with its return and the sale line it gives back.
  235       *
  236       * @return Collection<int, TenantWalletInvoice>
  237       */
  238      private function insuranceCompanyReturnRows(TenantWalletInvoice $tenantClaim): Collection
  239      {
  240          /** @var Invoice $sale */
  241          $sale = $tenantClaim->invoiceable;
  242  
  243          /** @var Collection<int, TenantWalletInvoice> $saleReturnRows */
  244          $saleReturnRows = $this->walletInvoicesService->findBy('invoiceable_id', $sale->itemReturns->modelKeys(), ['invoiceable.invoiceItem']);
  245  
  246          return $saleReturnRows
  247              ->where('external_type', WalletInvoicesExternalTypesEnum::INSURANCE_COMPANY->value)
  248              ->filter(fn (TenantWalletInvoice $returnRow): bool => $returnRow->invoiceable instanceof InvoiceReturn);
  249      }
  250  
  251      /**
  252       * Whether the statement holding the claim, or one holding any return row of the claim, already took money. The final reject rewrites the claim's amount and zeroes the line's
```

How `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php` changed since the thread was posted (`dc6f4df040` to now):

```diff
diff --git a/app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php b/app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php
index 8ff2ea9da..b6300f118 100644
--- a/app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php
+++ b/app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php
@@ -78,19 +78,20 @@ public function canFinalReject(WalletInvoice $landlordWalletInvoice, string $inv
             return $item !== null
                 && (int) $item->insurance_item_status === InsuranceItemStatusEnum::PENDING->value
                 && ! $this->insuranceItemStatusService->isReturnedLine($item)
-                && ! $this->statementTookMoney($landlordWalletInvoice, $invoiceItemId);
+                && ! $this->statementTookMoney($landlordWalletInvoice);
         });
     }
 
     /**
-     * The lines among $invoiceItemIds that a final reject would change on a statement that already took money, for the review page to offer no button on. Reads only.
+     * The lines among $invoiceItemIds that a final reject would change on a statement that already took money, for the review page to offer no button on. Any line's reject can
+     * re-price every return row of the claim, so it is all of them or none. Reads only.
      *
      * @param  list<string>  $invoiceItemIds
      * @return list<string>
      */
     public function itemIdsOnStatementsThatTookMoney(WalletInvoice $landlordWalletInvoice, array $invoiceItemIds): array
     {
-        return array_values(array_filter($invoiceItemIds, fn (string $invoiceItemId): bool => $this->statementTookMoney($landlordWalletInvoice, $invoiceItemId)));
+        return $this->statementTookMoney($landlordWalletInvoice) ? $invoiceItemIds : [];
     }
 
     /**
@@ -164,16 +165,23 @@ private function finalRejectUnderClaimLock(WalletInvoice $landlordWalletInvoice,
             throw IllegalInsuranceItemTransitionException::forTransition($item->id, $item->insurance_item_status, InsuranceItemStatusEnum::FINAL_REJECTED);
         }
 
-        // The statement could have been paid while the screen was open
-        if ($this->statementTookMoney($landlordWalletInvoice->refresh(), $item->id)) {
+        // The statement could have been paid while the screen was open. Locked so a payment committing now waits for this reject instead of being overwritten by its recalculation.
+        if ($this->statementTookMoney($landlordWalletInvoice->refresh(), lockForUpdate: true)) {
             throw IllegalInsuranceItemTransitionException::forTransition($item->id, $item->insurance_item_status, InsuranceItemStatusEnum::FINAL_REJECTED);
         }
 
         // The item is claimed first so a second tab is refused, but flagged only once the claim's final reject has worked out its amount from the lines not yet flagged
         if ($this->insuranceItemStatusService->isLastApprovedItem($item)) {
+            $returnRows = $this->insuranceCompanyReturnRows($tenantClaim);
+
+            // The whole-claim reject moves only the rows already synced to the landlord, while the share counts every return row, so an unsynced one would be left in rejected
+            if ($returnRows->contains(fn (TenantWalletInvoice $returnRow): bool => $returnRow->payout_eligible_at === null)) {
+                throw IllegalInsuranceItemTransitionException::forTransition($item->id, $item->insurance_item_status, InsuranceItemStatusEnum::FINAL_REJECTED);
+            }
+
             $this->insuranceItemStatusService->claimItemForFinalReject($item);
             $this->recordItemFinalReject($landlordWalletInvoice, $item, $reason);
-            $pharmacyShare = $this->lastItemPharmacyShare($tenantClaim, $item);
+            $pharmacyShare = $this->lastItemPharmacyShare($tenantClaim, $item, $returnRows);
             $this->insuranceWalletInvoicesActionsService->finalReject($landlordWalletInvoice, $reason, fromItemFinalReject: true);
             $this->insuranceItemStatusService->flagItemFinalRejected($item, $pharmacyShare);
 
@@ -207,19 +215,11 @@ private function finalRejectUnderClaimLock(WalletInvoice $landlordWalletInvoice,
      * (RejectActivatedBalance runs once per row), so the units still sold are worth the claim's pending plus the pending of every insurance company return row of the sale, synced to
      * the landlord or not. That includes the rows of a line final-rejected earlier on the item path: the reject still moves them. Only this line's rows give the returned quantity.
      * Read before the claim is final-rejected and before the line is flagged.
+     *
+     * @param  Collection<int, TenantWalletInvoice>  $returnRows  the sale's insurance company return rows
      */
-    private function lastItemPharmacyShare(TenantWalletInvoice $tenantClaim, InvoiceItem $item): float
+    private function lastItemPharmacyShare(TenantWalletInvoice $tenantClaim, InvoiceItem $item, Collection $returnRows): float
     {
-        /** @var Invoice $sale */
-        $sale = $tenantClaim->invoiceable;
-
-        /** @var Collection<int, TenantWalletInvoice> $saleReturnRows */
-        $saleReturnRows = $this->walletInvoicesService->findBy('invoiceable_id', $sale->itemReturns->modelKeys(), ['invoiceable.invoiceItem']);
-
-        $returnRows = $saleReturnRows
-            ->where('external_type', WalletInvoicesExternalTypesEnum::INSURANCE_COMPANY->value)
-            ->filter(fn (TenantWalletInvoice $returnRow): bool => $returnRow->invoiceable instanceof InvoiceReturn);
-
         $soldShare = $this->insuranceAmountCalculatorService->calculatePendingInsuranceBalanceAmount($tenantClaim) + $this->insuranceAmountCalculatorService->calculateReturnRowsPending($returnRows);
 
         $returnedQuantity = $returnRows
@@ -231,14 +231,32 @@ private function lastItemPharmacyShare(TenantWalletInvoice $tenantClaim, Invoice
     }
 
     /**
-     * Whether the statement holding the claim, or one holding a return row of this line, already took money. The final reject rewrites the claim's amount and zeroes the line's return
-     * rows, so either statement would stop matching the money collected on it. Each landlord return row carries an insurance line naming the sale line it gives back.
+     * The insurance company return rows of the claim's sale, each with its return and the sale line it gives back.
+     *
+     * @return Collection<int, TenantWalletInvoice>
      */
-    private function statementTookMoney(WalletInvoice $landlordWalletInvoice, string $invoiceItemId): bool
+    private function insuranceCompanyReturnRows(TenantWalletInvoice $tenantClaim): Collection
     {
-        $lineReturnRowIds = $this->insuranceInvoiceService->findBy('invoice_item_id', $invoiceItemId)->whereNotNull('invoice_return_id')->pluck('wallet_invoice_id')->all();
+        /** @var Invoice $sale */
+        $sale = $tenantClaim->invoiceable;
 
-        $statementIds = $this->walletInvoiceService->findByIds($lineReturnRowIds, ['id', 'insurance_statement_id'])
+        /** @var Collection<int, TenantWalletInvoice> $saleReturnRows */
+        $saleReturnRows = $this->walletInvoicesService->findBy('invoiceable_id', $sale->itemReturns->modelKeys(), ['invoiceable.invoiceItem']);
+
+        return $saleReturnRows
+            ->where('external_type', WalletInvoicesExternalTypesEnum::INSURANCE_COMPANY->value)
+            ->filter(fn (TenantWalletInvoice $returnRow): bool => $returnRow->invoiceable instanceof InvoiceReturn);
+    }
+
+    /**
+     * Whether the statement holding the claim, or one holding any return row of the claim, already took money. The final reject rewrites the claim's amount and zeroes the line's
+     * return rows, and under a sub-total limit it re-prices the other lines' return rows once the line leaves the cap, so any of those statements would stop matching the money
+     * collected on it. lockForUpdate is only for the check under the claim lock. A statement payment locks only the statement (RecordStatementPaymentService), so the two never
+     * wait on each other in a cycle.
+     */
+    private function statementTookMoney(WalletInvoice $landlordWalletInvoice, bool $lockForUpdate = false): bool
+    {
+        $statementIds = $this->walletInvoiceService->findBy('parent_wallet_invoice_id', $landlordWalletInvoice->id)
             ->pluck('insurance_statement_id')
             ->push($landlordWalletInvoice->insurance_statement_id)
             ->filter()
@@ -246,7 +264,7 @@ private function statementTookMoney(WalletInvoice $landlordWalletInvoice, string
             ->all();
 
         /** @var Collection<int, InsuranceStatement> $statements */
-        $statements = $this->insuranceStatementService->findByIds($statementIds, ['id', 'status']);
+        $statements = $this->insuranceStatementService->findByIds($statementIds, ['id', 'status'], should_lock_for_update: $lockForUpdate);
 
         return $statements->contains(fn (InsuranceStatement $statement): bool => $statement->hasTakenMoney());
     }
```

### Thread ref 2

Posted by Mustafa (this review tool, in an earlier round), on `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:244`.

Comments, oldest first:

1. **Mustafa:** **Major** An item final reject can rewrite another line's landlord return row that sits on a statement the insurance company already paid
   
   **What's wrong:** Commit d259324ef added a loop that writes a new `amount` on the landlord return rows of the other lines still on the claim, because under a sub-total limit those rows re-price once the rejected line leaves the cap. The statement guard from commit c95a2a93e, `FinalRejectInsuranceItemService::statementTookMoney()`, only checks the claim's own statement and the statements of the rejected line's own return rows (`findBy('invoice_item_id', $invoiceItemId)`). It never looks at the statements of the other lines' return rows. So a return row of line A sitting on a statement that is partially collected or collected gets a new `amount`. Its statement totals are then left alone, because `handle()` passes those statement ids through `getUncollectedIds()`. The difference is also folded into the claim's `rejected_items_amount` through `calculateFinalRejectedItemLandlordShare()`.
   **Why it matters:** Return rows go on the insurance company's ongoing statement for the month they're filed, so a return of line A filed a month after the sale sits on a later statement than the claim. Example: the claim (lines A and B, sub-total limit) is on the May statement, still ready for review. Line A's one-unit return was filed in June, and its landlord row says 72 on the June statement, which the insurance company has partially paid. The reviewer final-rejects line B. A gets back its capped part, so A's return row re-prices to 90 and is written as 90, while the June statement's totals still count 72 and the money collected was matched against 72. The row and the statement header now disagree by 18, and the extra 18 also lands in the May claim's `rejected_items_amount`. The statement balancing done by landlord finance stops matching.
   **How likely:** needs unusual but possible steps in the UI
   **How to fix:** Refuse the reject when any statement holding a return row that the reject would re-price has taken money. The simplest version checks the statements of every return row linked to the claim, not just the rejected line's rows. A narrower version throws inside moveFinalRejectedItemShare() before writing a changed row whose statement has taken money, which rolls back the whole action. Add a test: sub-total-limit claim, other line's return on a collected statement, item final reject refused and nothing moves.
   
   An example, not meant to be pasted as is: replace the parts in `<...>` with the real values.
   
   ```php
   // FinalRejectInsuranceItemService::statementTookMoney()
   $returnRowStatementIds = $landlordWalletInvoice->linkedReturns()->pluck('insurance_statement_id');
   $statementIds = $returnRowStatementIds
       ->push($landlordWalletInvoice->insurance_statement_id)
       ->filter()
       ->unique()
       ->all();
   // or, narrower: in UpdateInsuranceInvoiceService::moveFinalRejectedItemShare(), before $landlordReturn->update([...]) for a changed row,
   // throw IllegalInsuranceItemTransitionException::forTransition(<item_id>, <status>, InsuranceItemStatusEnum::FINAL_REJECTED)
   // when $this->insuranceStatementService->getUncollectedIds([$landlordReturn->insurance_statement_id]) === []
   ```
2. **Ahmed Bakr:** Same fix as 115416, in `40f904027`. The refusal happens before `UpdateInsuranceInvoiceService` re-prices anything, so a return row on a statement that took money is never rewritten. Test: S13.

The code now:

`app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php` lines 229-259 at `4f6c76833b` (the thread's line may have moved since it was posted):
```
  229          $pharmacyShare = $this->insuranceAmountCalculatorService->calculateFinalRejectedItemPharmacyShare($bookedBefore['pending'], $tenantWalletInvoice, $bookedBefore['returns_pending'], $returnRowsAfter);
  230  
  231          // On a sub-total-cap claim the other lines' landlord return rows re-price once this line leaves the cap, the same as their pharmacy rows, and the change belongs to the share
  232          $otherReturns = collect($bookedBefore['other_landlord_returns'])->filter(fn (array $otherReturn): bool => isset($returnRowsAfter[$otherReturn['tenant_return_id']]));
  233          $otherAmountsAfter = $this->insuranceAmountCalculatorService->calculateReturnRowsLandlordAmounts(array_intersect_key($returnRowsAfter, array_flip($otherReturns->pluck('tenant_return_id')->all())));
  234  
  235          $landlordShare = $this->insuranceAmountCalculatorService->calculateFinalRejectedItemLandlordShare(
  236              claimAmountBefore: $bookedBefore['landlord_amount'],
  237              claimAmountAfter: $newLandlordAmount,
  238              lineReturnsBefore: $bookedBefore['returns_landlord'],
  239              otherReturnsBefore: (float) $otherReturns->sum(fn (array $otherReturn): float => (float) $otherReturn['landlord_return']->amount),
  240              otherReturnsAfter: array_sum($otherAmountsAfter),
  241          );
  242  
  243          $returnStatementIds = [];
  244  
  245          foreach ($otherReturns as ['landlord_return' => $landlordReturn, 'tenant_return_id' => $tenantReturnId]) {
  246              if (round((float) $landlordReturn->amount, 2) == $otherAmountsAfter[$tenantReturnId]) {
  247                  continue;
  248              }
  249  
  250              $landlordReturn->update(['amount' => $otherAmountsAfter[$tenantReturnId]]);
  251  
  252              if ($landlordReturn->insurance_statement_id) {
  253                  $returnStatementIds[] = $landlordReturn->insurance_statement_id;
  254              }
  255          }
  256  
  257          $paidOut = $tenantWalletInvoice->hasPayoutActivated();
  258          $bucket = $paidOut ? 'balance' : 'pending_balance';
  259  
```

How `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php` changed since the thread was posted (`dc6f4df040` to now):

```diff
diff --git a/app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php b/app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php
index 4a3fe553d..fae2f6a8f 100644
--- a/app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php
+++ b/app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php
@@ -389,7 +389,7 @@ private function getInsuranceInvoicesData(TenantWalletInvoice $walletInvoice, Ph
                     'insurance_commission' => $item->insurance_commission,
                     'insurance_co_payment' => $item->insurance_co_payment,
                     'calculation_mode' => $insuranceCompany->calculation_mode,
-                    'insurance_co_payment_percentage' => $invoice->insurancePaymentContribution?->percentage ?? 0,
+                    'insurance_co_payment_percentage' => $invoice->insurancePaymentContribution->percentage ?? 0,
                     'invoice_number' => $invoice->invoice_number,
                     'total_price' => $item->price * $item->quantity,
                     'insurance_payment_type' => $invoice->insurance_payment_type,
@@ -437,7 +437,7 @@ private function getInsuranceInvoicesData(TenantWalletInvoice $walletInvoice, Ph
                 'rx_insurance_co_payment' => $invoiceItem->rx_insurance_co_payment,
                 'rx_insurance_commission' => $invoiceItem->rx_insurance_commission,
                 'calculation_mode' => $insuranceCompany->calculation_mode,
-                'insurance_co_payment_percentage' => $invoice->insurancePaymentContribution?->percentage ?? 0,
+                'insurance_co_payment_percentage' => $invoice->insurancePaymentContribution->percentage ?? 0,
                 'invoice_number' => $invoice->invoice_number,
                 'total_price' => $invoiceItem->price * $invoiceReturn->qty,
                 'insurance_payment_type' => $invoice->insurance_payment_type,
```

### Thread ref 3

Posted by Mustafa (this review tool, in an earlier round), on `docs/feature/insurance-final-reject-item.md:12`.

Comments, oldest first:

1. **Mustafa:** **Minor** The feature doc and PR description disagree with the code about claims whose statement has already taken money
   
   **What's wrong:** Decision 3 says settled claims are allowed, the same as the whole-claim final reject. The code now refuses an item final reject when the claim's statement, or the statement of one of the line's return rows, is partially collected or collected. The refusal is in `FinalRejectInsuranceItemService::canFinalReject()`, again in `finalRejectUnderClaimLock()`, and in the Livewire page, which hides the button. A grep of the doc for 'took money' or 'partially' finds nothing, so the doc never mentions this refusal or the new `InsuranceStatement::hasTakenMoney()` check. The PR description goes the other way: it lists 'refuse item final reject once the claim's statement is partially collected or collected' as a follow-up that is not in this PR. The code already does it.
   **Why it matters:** QC and later developers will read that a reviewer can final-reject a line on a collected statement. When the button is missing or the action returns 403, they will report a bug that is actually the intended rule. Example: a claim of 100.00 sits on a collected statement. The doc says the reviewer can reject the 40.00 line. The screen shows no button.
   **How likely:** happens in normal use
   **How to fix:** Change decision 3 to say the action is refused once the claim's statement, or the statement of a return row of that line, has taken money. Add a line to section 6 (Rules). Update the PR description so the statement refusal is no longer listed as a follow-up.
   
   An example of the fix; check it against your code before using it.
   
   ```md
   | 3 | Claims on a statement that took money | **Refused.** `canFinalReject` and `finalRejectUnderClaimLock` refuse the line when the claim's statement, or the statement of one of the line's return rows, is partially collected or collected (`InsuranceStatement::hasTakenMoney`). The review page hides the button for those lines. |
   ```
2. **Ahmed Bakr:** Updated in `a64e590a1`. The feature doc now says an item final reject is refused once any statement in scope (the claim's, or one holding any of its return rows) took money. It also covers the locked check, the unsynced-return refusal and the return-after-collection rule. I'll update the PR description to drop the old follow-up line.

The code now:

`docs/feature/insurance-final-reject-item.md` lines 1-27 at `4f6c76833b` (the thread's line may have moved since it was posted):
```
    1  # Final reject of one item after Final Approval (work item 17703)
    2  
    3  > **Read this first.** A landlord reviewer can final-reject one item on a claim (wallet invoice) at Final Approval. The claim stays approved at a smaller amount and only that item's money moves.
    4  > **Where:** `InsuranceInvoiceReview::finalRejectItem` → `FinalRejectInsuranceItemService`, with the money moves in `UpdateInsuranceInvoiceService::update` (§5).
    5  > **Covered by:** `tests/Tenant/InsurancePayout/InsuranceFinalRejectItemTest.php` and `InsuranceFinalRejectItemRaceConditionsTest.php`.
    6  
    7  ## 1. What this feature is
    8  
    9  A claim is an insurance claim a pharmacy booked against an insurance company and synced to the landlord. After Final Approval, a landlord reviewer can already final-reject the **whole** claim, and its money moves into the rejected balance. This feature lets the reviewer final-reject **one item** on that claim instead. The claim stays Final Approved at its smaller amount, and only the rejected item's share of the money moves.
   10  
   11  ## 2. Context
   12  
   13  The feature is **cross-context**, and it uses only the existing sanctioned pattern. The landlord review screen (`InsuranceInvoiceReview`) runs the edit inside the claim's pharmacy through `Tenant::execute`, and `UpdateInsuranceInvoiceService::update` holds the pharmacy and landlord transactions and the claim lock together. The feature adds no Kafka event and no sync job. ADR 0005 (no cross-connection `whereHas`) is not affected.
   14  
   15  ## 3. Decisions
   16  
   17  | # | Decision | Answer |
   18  |---|---|---|
   19  | 1 | Restore a final-rejected item? | **No.** The item stays rejected for good, just as a `FINAL_REJECTED` claim has no way back. |
   20  | 2 | The last approved item is final-rejected | The **whole claim** is final-rejected through the existing `InsuranceWalletInvoicesActionsService::finalReject`, and the item-level money path is skipped. That way the money moves exactly once. |
   21  | 3 | Settled claims and statements that took money | A settled claim is **allowed**, the same as the whole-claim final reject. A claim is **refused** once its own statement, or a statement holding any return row of the claim, is partially collected or collected (`InsuranceStatement::hasTakenMoney`): the reject would change figures the insurance company already paid against. Any line's reject can re-price the other lines' return rows under a sub-total limit, so the check covers every return row of the claim, and the review page then offers the action on no line. |
   22  | 4 | Reason | **Required free text** (work item AC1). The confirm dialog names the item and asks for the reason; the server refuses an empty one. The pharmacy reads it in the claim's rejection history. |
   23  | 5 | Permission | **Its own**, `LandlordPermissionEnum::FINAL_REJECT_INSURANCE_INVOICE_ITEM` (work item AC4), granted apart from the whole-claim `FINAL_REJECT_INSURANCE_INVOICE`. It reaches existing environments through the permission sync (`SyncPermissionsCommand`). |
   24  | 6 | Landlord insurance company `Wallet.balance` | **Not touched.** That column is legacy: nothing has raised it on claim sync since 2026-01, and its only reader is the "balance" column on the landlord insurance company list. No pharmacy or Marketplace money reads it. |
   25  | 7 | Statement figures | The statement's `rejected_balance` **includes** final-rejected items. Its `approved_balance` already drops by the item, because the claim's `amount` shrinks. |
   26  | 8 | RX commission rate when the other lines are re-priced | The other lines keep the price they were sold at unless their capped part moves. A line that is re-priced takes the insurance company's RX commission rate it was **last priced at** (`invoice_items.contracted_rx_commission_rate`), not today's, so a rate change since the sale is never booked as a rejection. Only this path reads the kept rate: every other recalculation, the `invoices:recalculate` repair command included, still takes the current rate. A line priced before the column existed got its sold rate from a one-off backfill (`2026_12_14_100000`) when its claim was at Final Approval: the line is priced through the engine at 0% and 100%, and its stored RX money places the rate between the two. A line the backfill could not read (no booked pharmacy rate, rejected from insurance, or nothing left to price) has none and takes the current rate. |
   27  | 9 | Returning a final-rejected line after the claim's statement took money | The pharmacy still gets its share back (wallets and the tenant claim's `rejected_balance`). The landlord claim's `rejected_items_amount` is **left as it was**, so the paid statement keeps its figures. Where the landlord books that reversal is open (§7). |
```

How `docs/feature/insurance-final-reject-item.md` changed since the thread was posted (`dc6f4df040` to now):

```diff
diff --git a/docs/feature/insurance-final-reject-item.md b/docs/feature/insurance-final-reject-item.md
index 4c53cc436..04748e826 100644
--- a/docs/feature/insurance-final-reject-item.md
+++ b/docs/feature/insurance-final-reject-item.md
@@ -18,11 +18,13 @@ ## 3. Decisions
 |---|---|---|
 | 1 | Restore a final-rejected item? | **No.** The item stays rejected for good, just as a `FINAL_REJECTED` claim has no way back. |
 | 2 | The last approved item is final-rejected | The **whole claim** is final-rejected through the existing `InsuranceWalletInvoicesActionsService::finalReject`, and the item-level money path is skipped. That way the money moves exactly once. |
-| 3 | Settled claims | **Allowed**, the same as the whole-claim final reject, which has no settled check. |
+| 3 | Settled claims and statements that took money | A settled claim is **allowed**, the same as the whole-claim final reject. A claim is **refused** once its own statement, or a statement holding any return row of the claim, is partially collected or collected (`InsuranceStatement::hasTakenMoney`): the reject would change figures the insurance company already paid against. Any line's reject can re-price the other lines' return rows under a sub-total limit, so the check covers every return row of the claim, and the review page then offers the action on no line. |
 | 4 | Reason | **Required free text** (work item AC1). The confirm dialog names the item and asks for the reason; the server refuses an empty one. The pharmacy reads it in the claim's rejection history. |
 | 5 | Permission | **Its own**, `LandlordPermissionEnum::FINAL_REJECT_INSURANCE_INVOICE_ITEM` (work item AC4), granted apart from the whole-claim `FINAL_REJECT_INSURANCE_INVOICE`. It reaches existing environments through the permission sync (`SyncPermissionsCommand`). |
 | 6 | Landlord insurance company `Wallet.balance` | **Not touched.** That column is legacy: nothing has raised it on claim sync since 2026-01, and its only reader is the "balance" column on the landlord insurance company list. No pharmacy or Marketplace money reads it. |
 | 7 | Statement figures | The statement's `rejected_balance` **includes** final-rejected items. Its `approved_balance` already drops by the item, because the claim's `amount` shrinks. |
+| 8 | RX commission rate when the other lines are re-priced | The other lines keep the price they were sold at unless their capped part moves. A line that is re-priced takes the insurance company's RX commission rate it was **last priced at** (`invoice_items.contracted_rx_commission_rate`), not today's, so a rate change since the sale is never booked as a rejection. Only this path reads the kept rate: every other recalculation, the `invoices:recalculate` repair command included, still takes the current rate. A line priced before the column existed got its sold rate from a one-off backfill (`2026_12_14_100000`) when its claim was at Final Approval: the line is priced through the engine at 0% and 100%, and its stored RX money places the rate between the two. A line the backfill could not read (no booked pharmacy rate, rejected from insurance, or nothing left to price) has none and takes the current rate. |
+| 9 | Returning a final-rejected line after the claim's statement took money | The pharmacy still gets its share back (wallets and the tenant claim's `rejected_balance`). The landlord claim's `rejected_items_amount` is **left as it was**, so the paid statement keeps its figures. Where the landlord books that reversal is open (§7). |
 
 ## 4. Why the existing paths can't be reused as they are
 
@@ -51,17 +53,19 @@ ### Entry point
 
 ### The service
 
-1. **Last approved item** (every other line is rejected or returned). The item is moved to `FINAL_REJECTED` first, so a second tab is refused. Then the history row is written and the whole claim goes through `InsuranceWalletInvoicesActionsService::finalReject`. Only after that is the line flagged `rejected_from_insurance`, because `RejectActivatedBalance` works the claim's remaining amount out from lines not yet flagged. The line's `final_rejected_pharmacy_share` is stored with the flag: the claim's pending amount before the reject plus the pending of every return row (synced or not) of a line not yet flagged, this line's included, scaled to the line's whole quantity when part of it was returned first. That is exactly what the whole-claim reject moves, so a later return of the line takes back the company excess, beneficiary copay and capped part too. The money moves once, through the whole-claim path. That path queues its own statement totals and Marketplace sync. When the reject comes from the item action, the landlord insurance company `Wallet.balance` is not moved (decision 6 in §3; an explicit flag passed down to `RejectActivatedBalance`). The checklist's own whole-claim final reject keeps its current behaviour.
+1. **Last approved item** (every other line is rejected or returned). It is refused while any insurance company return row of the sale has not synced to the landlord yet (`payout_eligible_at` still null): the whole-claim reject moves only synced rows, so the share would otherwise leave the unsynced row's part in rejected for good. The item is moved to `FINAL_REJECTED` first, so a second tab is refused. Then the history row is written and the whole claim goes through `InsuranceWalletInvoicesActionsService::finalReject`. Only after that is the line flagged `rejected_from_insurance`, because `RejectActivatedBalance` works the claim's remaining amount out from lines not yet flagged. The line's `final_rejected_pharmacy_share` is stored with the flag: the claim's pending amount before the reject plus the pending of every insurance company return row of the sale, a line final-rejected earlier on the item path included, scaled to the line's whole quantity when part of it was returned first. That is exactly what the whole-claim reject moves, so a later return of the line takes back the company excess, beneficiary copay and capped part too. The money moves once, through the whole-claim path. That path queues its own statement totals and Marketplace sync. When the reject comes from the item action, the landlord insurance company `Wallet.balance` is not moved (decision 6 in §3; an explicit flag passed down to `RejectActivatedBalance`). The checklist's own whole-claim final reject keeps its current behaviour.
 2. **Otherwise**, `UpdateInsuranceInvoiceService::update` runs with an `editSale` closure that moves the item to `FINAL_REJECTED` and recalculates the sale, plus the item's id. That reuses the claim lock, the ceiling and `company_excess_payment` recalculation, the landlord `amount` update and the line rebuild. On this path `update` skips the landlord insurance company wallet, `handleCreditEligibility` and the in-review rejected move. It moves only the item's share:
    - **Pharmacy share** = the claim's pending insurance amount before the edit, minus the amount after it, plus what the claim's return rows hold in pending before the edit, minus what they hold after it. A return already took part of the line out, its row keeps the copay and company excess it stored once the line is flagged, and under a sub-total limit the other lines' return rows re-price once this line leaves the cap.
-   - **Landlord share** = the drop in the landlord claim's `amount`, plus the landlord amount of the line's return rows.
+   - **Landlord share** = the drop in the landlord claim's `amount`, plus the landlord amount of the line's return rows, plus the change in the other lines' landlord return rows when a sub-total limit re-prices them. Those rows get their new `amount` written.
+   - **The other lines** keep their sold values unless their capped part moved (`recalculateInvoiceItemsInsurance(onlyLinesWhoseCapChanged: true)`). A line that is re-priced uses the RX commission rate it was last priced at (decision 8).
    - The pharmacy share leaves the bucket on the tenant insurance company wallet and the pharmacy wallet and goes into their `rejected_balance`. It is also added to the tenant claim's `rejected_balance`. The landlord share is added to the landlord claim's `rejected_items_amount`.
    - Both shares are stored on the line as `final_rejected_pharmacy_share` and `final_rejected_landlord_share`, scaled to the line's whole quantity when part of it was returned first (`InsuranceAmountCalculatorService::scaleShareToWholeLine`).
    - The line's landlord return rows filed before the reject drop to `amount` 0 and lose their insurance lines, the same as a return filed after the reject. Otherwise the statement would count the returned part as negative approved money.
 3. **The money bucket** is `balance` when the **pharmacy's** claim `payout_activated_at` is set, otherwise `pending_balance`, whatever the credit eligibility. It is read fresh under the claim lock. The landlord stamp can't be used: `ActivatePayoutJob` stamps the landlord row before any money moves (`claimPayoutActivationBatch`), while `ActivatePendingBalance` stamps the pharmacy's claim in the same transaction that moves the money.
 4. **Settled lines stay settled.** The rebuilt sale lines take the landlord claim's own `settled` value. The frozen `settled_statement_summary` is never written.
 5. **History.** `LandlordInsuranceInvoiceActions::FINAL_REJECT_ITEM` is recorded with the reviewer, the item name and the reason as its `notes`, and labelled in the `app.landlord_insurance_invoice_actions` translations. When the item was the last one, the claim's own `FINAL_REJECT` row carries the same reason. The pharmacy's rejection history (`RxCreditInsuranceInvoicesController::insuranceApprovalActionsHistory`) lists `FINAL_REJECT_ITEM` rows with the claim's other reject rows, and shows the notes as plain text. The claim's own reason columns are not touched. A line with an alternative-dispensed answer also gets the row that clears it.
-6. **Statement totals.** On the item path the service queues `RecalculateInsuranceStatementTotalsJob` once, after the landlord commit.
+6. **Statement totals.** On the item path the service queues `RecalculateInsuranceStatementTotalsJob` after the landlord commit for the claim's statement and for each statement holding a changed return row that has not taken money.
+7. **Statements that took money.** `canFinalReject` refuses the action, and the review page hides it, when a statement in decision 3 took money. The check runs again under the claim lock with the statements locked (`SELECT ... FOR UPDATE`), so a payment committing while the reviewer clicks either waits for the reject or is seen by it. A statement payment locks only the statement (`RecordStatementPaymentService`), so the two can't deadlock.
 
 ### Payout plans
 
@@ -85,7 +89,7 @@ ### Statement `rejected_balance`
 
 - **Landlord migration:** `rejected_items_amount` (decimal, default 0) on landlord `wallet_invoices`. The item path adds the landlord share to it.
 - `recalculateBalance` sets `rejected_balance` = the `amount` of the statement's `REJECTED`/`FINAL_REJECTED` claims, plus `SUM(rejected_items_amount)` over **every** claim of the statement, whatever its status. A later whole-claim final reject counts only the claim's remaining `amount`, so the items rejected earlier are not dropped from the statement. A `FULLY_RETURNED` claim keeps its `rejected_items_amount` too.
-- **Return of a final-rejected line**. The return sync reads the return's amounts under the claim's lock, after re-reading the line, so a line final-rejected while the sync waited is counted once. It takes the returned part back, the line's stored share times the returned quantity over the line's quantity (`calculateReturnedFinalRejectedPharmacyShare` and its landlord counterpart), off the wallets' rejected figures, the tenant claim's `rejected_balance` and the landlord claim's `rejected_items_amount`. Nothing is reported to the Marketplace. One exception is the line whose final reject rejected the whole claim. Its share sits in the claim's own `amount`, not in `rejected_items_amount`, so its return leaves `rejected_items_amount` alone and its return row carries the landlord amount back instead. Such a line still has its landlord insurance line on the claim, which the item path's rebuild removes.
+- **Return of a final-rejected line**. The return sync reads the return's amounts under the claim's lock, after re-reading the line, so a line final-rejected while the sync waited is counted once. It takes the returned part back, the line's stored share times the returned quantity over the line's quantity (`calculateReturnedFinalRejectedPharmacyShare` and its landlord counterpart), off the wallets' rejected figures, the tenant claim's `rejected_balance` and the landlord claim's `rejected_items_amount`. Nothing is reported to the Marketplace. One exception is the line whose final reject rejected the whole claim. Its share sits in the claim's own `amount`, not in `rejected_items_amount`, so its return leaves `rejected_items_amount` alone and its return row carries the landlord amount back instead. Such a line still has its landlord insurance line on the claim, which the item path's rebuild removes. A second exception is a claim whose statement already took money: the landlord give-back is skipped (decision 9).
 
 ## 6. Rules
 
@@ -94,9 +98,13 @@ ## 6. Rules
 - A return row is never reviewed on its own. The action runs only on a claim, as `approveAndSync` already enforces.
 - Every money move and the item's status change commit or roll back together, inside `UpdateInsuranceInvoiceService::update`'s transactions.
 - The landlord insurance company `Wallet.balance` is not written.
+- No item is final-rejected while a statement holding the claim or any of its return rows took money.
+- The last item is not final-rejected while a return of the sale waits to sync.
+- Only the item final reject re-prices lines at their kept RX commission rate; every other recalculation takes the current rate.
 
-## 7. Open question (default chosen)
+## 7. Open questions (default chosen)
 
+- **Where does the landlord book the reversal when a final-rejected line comes back after its claim's statement took money?** Default: **nowhere**; the paid statement keeps its figures and `rejected_items_amount` stays (decision 9). A correction line on the ongoing statement would build on the existing post-collection reversal marker (`InsuranceStatementService::resolvePostCollectionReversalFields`), but the line's landlord return row is worth 0, so it carries no amount today. A PO question.
 - **Do in-review item rejects also count toward `rejected_items_amount`?** Default: **no**, only final-rejected items count, to keep this story's scope. An in-review reject happens before any money is approved, so the statement never counted it as approved.
 
 ## 8. Out of scope
```

### Thread ref 4

Posted by Mustafa (this review tool, in an earlier round), on `app/Livewire/Landlord/InsuranceInvoiceReview.php:1170`.

Comments, oldest first:

1. **Mustafa:** **Minor · L13** The Livewire final reject action pulls its service from the container inside the action
   
   **What's wrong:** The action calls `$service = app(FinalRejectInsuranceItemService::class);`. Rule L13 says Livewire components inject services in `boot()` and never call `app(Service::class)` inside an action. `mount()` already gets the same service by injection, so the action can reuse a `boot()`-injected property.
   **Why it matters:** There is no money or user impact. It is the pattern the rule exists to stop, and it sits on the one action that moves money from this screen.
   **How likely:** happens in normal use
   **How to fix:** Inject FinalRejectInsuranceItemService in `boot()`, keep it in a protected property, and use that property in `finalRejectItem()` and `mount()`.
   
   An example of the fix; check it against your code before using it.
   
   ```php
   protected FinalRejectInsuranceItemService $finalRejectInsuranceItemService;
   
   public function boot(WalletInvoiceService $walletInvoiceService, MedicalSpecialtyService $medicalSpecialtyService, InsuranceInvoiceService $insuranceInvoiceService, FinalRejectInsuranceItemService $finalRejectInsuranceItemService): void
   {
       // existing assignments
       $this->finalRejectInsuranceItemService = $finalRejectInsuranceItemService;
   }
   
   // in finalRejectItem():
   $service = $this->finalRejectInsuranceItemService;
   ```
2. **Ahmed Bakr:** Fixed in `0bc83fa1d`. `FinalRejectInsuranceItemService` is now injected in `boot()` and kept on a protected property. `mount()` and `finalRejectItem()` use that property, and the `app()` call is gone. The two test helpers that call `boot()` by hand pass the new argument.

The code now:

`app/Livewire/Landlord/InsuranceInvoiceReview.php` lines 1155-1185 at `4f6c76833b` (the thread's line may have moved since it was posted):
```
 1155      /**
 1156       * Final-reject one approved line after the claim reached Final Approval. The screen is locked at that stage,
 1157       * so this skips ensureActionsAreAllowed() and checks the claim is still in Final Approval itself.
 1158       * $reason is the reviewer's own words, shown to the pharmacy in the claim's rejection history.
 1159       */
 1160      #[On('finalRejectItem')]
 1161      public function finalRejectItem(string $itemId, ?string $reason = null): void
 1162      {
 1163          abort_if(Gate::denies('finalRejectItem', $this->walletInvoice), 403);
 1164          abort_if($this->walletInvoice->isReturn(), 403);
 1165  
 1166          // Re-read the status like ensureActionsAreAllowed(): this component's copy can be stale after another tab acted.
 1167          $currentStatus = (int) $this->walletInvoice->newQuery()->whereKey($this->walletInvoice->getKey())->value('insurance_approval_status');
 1168          abort_unless($currentStatus === InsuranceWalletInvoiceStatusEnum::FINAL_APPROVAL->value, 403);
 1169  
 1170          $reason = trim((string) $reason);
 1171          validator(['reason' => $reason], ['reason' => ['required', 'string', 'max:1000']], ['reason.required' => __('app.landlord_insurance_invoice_actions.final_reject_item_reason_required')])->validate();
 1172  
 1173          $service = $this->finalRejectInsuranceItemService;
 1174          abort_unless($service->canFinalReject($this->walletInvoice, $itemId), 403);
 1175  
 1176          $itemName = (string) ($this->invoiceItems[$itemId]['item_name'] ?? '');
 1177  
 1178          try {
 1179              $service->handle($this->walletInvoice, $itemId, $reason);
 1180          } catch (IllegalInsuranceItemTransitionException|IllegalInsuranceApprovalTransitionException|WalletInvoiceNotReviewableException) {
 1181              // Another reviewer or the payout got there first under the lock.
 1182              abort(403);
 1183          } catch (\Throwable $e) {
 1184              logger()->error(sprintf('%s: %s on file %s line %s ', __METHOD__, $e->getMessage(), $e->getFile(), $e->getLine()));
 1185              $this->dispatch('swal:error', ['message' => __('app.landlord_insurance_invoice_actions.final_reject_item_failed')]);
```

How `app/Livewire/Landlord/InsuranceInvoiceReview.php` changed since the thread was posted (`dc6f4df040` to now):

```diff
diff --git a/app/Livewire/Landlord/InsuranceInvoiceReview.php b/app/Livewire/Landlord/InsuranceInvoiceReview.php
index 7aaca4c47..31fc402e7 100644
--- a/app/Livewire/Landlord/InsuranceInvoiceReview.php
+++ b/app/Livewire/Landlord/InsuranceInvoiceReview.php
@@ -78,6 +78,8 @@ class InsuranceInvoiceReview extends Component
 
     protected MedicalSpecialtyService $medicalSpecialtyService;
 
+    protected FinalRejectInsuranceItemService $finalRejectInsuranceItemService;
+
     public array $invoiceItems = [];   // editable items
 
     public array $originalInvoiceItems = []; // snapshot for change detection
@@ -185,14 +187,15 @@ class InsuranceInvoiceReview extends Component
         'updateInsuranceNumber' => 'updateInsuranceNumber',
     ];
 
-    public function boot(WalletInvoiceService $walletInvoiceService, MedicalSpecialtyService $medicalSpecialtyService, InsuranceInvoiceService $insuranceInvoiceService): void
+    public function boot(WalletInvoiceService $walletInvoiceService, MedicalSpecialtyService $medicalSpecialtyService, InsuranceInvoiceService $insuranceInvoiceService, FinalRejectInsuranceItemService $finalRejectInsuranceItemService): void
     {
         $this->walletInvoiceService = $walletInvoiceService;
         $this->medicalSpecialtyService = $medicalSpecialtyService;
         $this->insuranceInvoiceService = $insuranceInvoiceService;
+        $this->finalRejectInsuranceItemService = $finalRejectInsuranceItemService;
     }
 
-    public function mount(WalletInvoice $walletInvoice, GetWalletInvoiceReviewDetailsService $detailsService, FinalRejectInsuranceItemService $finalRejectInsuranceItemService, ?MedicalInsuranceCompany $medicalInsuranceCompany = null): void
+    public function mount(WalletInvoice $walletInvoice, GetWalletInvoiceReviewDetailsService $detailsService, ?MedicalInsuranceCompany $medicalInsuranceCompany = null): void
     {
         // ST-10: isTerminal() is the single source of truth for "review UI locked" — using the
         // hardcoded 3-status list this used to be would silently exclude FULLY_RETURNED (a status
@@ -239,7 +242,7 @@ public function mount(WalletInvoice $walletInvoice, GetWalletInvoiceReviewDetail
         $this->prepareInvoiceItems($details->items);
 
         if ((int) $walletInvoice->insurance_approval_status === InsuranceWalletInvoiceStatusEnum::FINAL_APPROVAL->value) {
-            $this->finalRejectLockedItemIds = $finalRejectInsuranceItemService->itemIdsOnStatementsThatTookMoney($walletInvoice, array_map('strval', array_keys($this->invoiceItems)));
+            $this->finalRejectLockedItemIds = $this->finalRejectInsuranceItemService->itemIdsOnStatementsThatTookMoney($walletInvoice, array_map('strval', array_keys($this->invoiceItems)));
         }
         $this->tenantWalletInvoice = $details->tenantWalletInvoice->toArray();
         $this->loadContractedCategories();
@@ -427,7 +430,7 @@ private function loadCopayCeilingOptions(TenantWalletInvoice $walletInvoice): vo
             return $company;
         });
 
-        $this->copay_ceiling_options = $company?->copay_ceiling_limit ?? [];
+        $this->copay_ceiling_options = $company->copay_ceiling_limit ?? [];
         $this->apply_copay_ceiling = (bool) $company?->apply_copay_ceiling;
     }
 
@@ -1167,7 +1170,7 @@ public function finalRejectItem(string $itemId, ?string $reason = null): void
         $reason = trim((string) $reason);
         validator(['reason' => $reason], ['reason' => ['required', 'string', 'max:1000']], ['reason.required' => __('app.landlord_insurance_invoice_actions.final_reject_item_reason_required')])->validate();
 
-        $service = app(FinalRejectInsuranceItemService::class);
+        $service = $this->finalRejectInsuranceItemService;
         abort_unless($service->canFinalReject($this->walletInvoice, $itemId), 403);
 
         $itemName = (string) ($this->invoiceItems[$itemId]['item_name'] ?? '');
```

### Thread ref 5

Posted by Mustafa (this review tool, in an earlier round), on `docs/feature/insurance-final-reject-item.md:54`.

Comments, oldest first:

1. **Mustafa:** **Minor** The feature doc and the PR description no longer describe what the latest commits do
   
   **What's wrong:** Four statements in §5 are out of date. (1) The landlord share formula reads 'the drop in the landlord claim's amount, plus the landlord amount of the line's return rows'. The code also adds the change in the other lines' landlord return rows on a sub-total-limit claim (`calculateFinalRejectedItemLandlordShare`). (2) The last-item pharmacy share is described as the pending of return rows 'of a line not yet flagged'. The code counts every return row of the sale, including those of lines final-rejected earlier. (3) 'On the item path the service queues RecalculateInsuranceStatementTotalsJob once'. It now also queues it for each return row's statement that has not taken money. (4) The new refusal once a statement took money is not mentioned anywhere, and neither is keeping the other lines priced as sold (`onlyLinesWhoseCapChanged`). On top of that, the PR description still lists 'refuse item final reject once the claim's statement is partially collected or collected' as a follow-up not in this PR, but this PR already does it.
   **Why it matters:** No user-facing effect. A developer or QC reading the doc would expect different landlord figures on a sub-total-limit claim than the code books. They also wouldn't know the button disappears once a statement took money.
   **How likely:** happens in normal use
   **How to fix:** Update §5: the landlord share formula, the last-item share wording, the statement totals step, and a new rule that the action is refused (and the button hidden) when the claim's statement or a statement holding one of the line's return rows is partially collected or collected. Also say that the other lines keep their sold prices unless their capped part moved. Remove the stale follow-up line from the PR description.
   
   An example of the fix; check it against your code before using it.
   
   ```md
      - **Landlord share** = the drop in the landlord claim's `amount`, plus the landlord amount of the line's return rows, plus the change in the other lines' landlord return rows when a sub-total limit re-prices them.
   ...
   6. **Statement totals.** The service queues `RecalculateInsuranceStatementTotalsJob` after the landlord commit for the claim's statement and for every statement holding a changed return row that has not taken money.
   7. **Statements that took money.** The action is refused, and the button hidden, when the claim's statement or a statement holding one of <the line's / the claim's> return rows is partially collected or collected.
   ```
2. **Ahmed Bakr:** Updated in `a64e590a1`. The feature doc now covers what the recent commits do: the other lines keep their sold values and their return rows are re-priced, the RX rate is kept from the sale for this path only, the unsynced-return refusal, the locked statement check, and the return after the statement took money. I'll bring the PR description in line too.

The code now:

`docs/feature/insurance-final-reject-item.md` lines 39-69 at `4f6c76833b` (the thread's line may have moved since it was posted):
```
   39  ### Item state
   40  
   41  - `InsuranceItemStatusEnum::FINAL_REJECTED = 4`. Its only legal predecessor is `PENDING`, so a `REJECTED` or `RETURNED` item can't be final-rejected. It is terminal: `isTerminal()` returns true, and no edge leads out of it. The column is already `unsignedTinyInteger`, so it needs no migration.
   42  - Final-rejecting an item also sets `rejected_from_insurance = true`. The amount calculators gate on that flag (see the comment in `InsuranceItemStatusService::markItemRejected`).
   43  - `recomputeItemComposition` counts `FINAL_REJECTED` items as rejected.
   44  - The landlord review screen marks a final-rejected line with a "Final rejected" badge (`final_rejected_item_badge`) and a line rejected in review with "Rejected" (work item AC5).
   45  - When it checks for a full return (`Invoice::areInsuredItemsFullyReturned`), a claim counts a final-rejected line as insured only while the landlord claim still holds that line's sale line, which is when the whole claim was final-rejected and the line's share sits in the claim. A line final-rejected on its own was moved out of the claim, so once the other lines come back a claim with a copay ceiling or a sub-total limit becomes `FULLY_RETURNED` the same way a plain one does.
   46  - A final-rejected item stays `FINAL_REJECTED` when it is later returned. The refused `RETURNED` move is swallowed, as for any terminal item.
   47  
   48  ### Entry point
   49  
   50  - `InsuranceInvoiceReview::finalRejectItem(itemId, reason)`, a Livewire action, confirmed by a dialog that names the item and asks for the reason (required, trimmed, at most 1000 characters). It is offered only while the claim is at `FINAL_APPROVAL`, only to users with `FINAL_REJECT_INSURANCE_INVOICE_ITEM`, and only on lines that are neither rejected nor fully returned. The server checks the permission too.
   51  - Its own guard refuses a return row and re-reads the claim's status from the database, allowing only `FINAL_APPROVAL`. It does not use `ensureActionsAreAllowed`, which refuses `FINAL_APPROVAL`. Every other edit on the screen stays locked. A lost race (the item or the claim changed under the lock) is refused with 403. Any other failure rolls everything back and shows an error toast.
   52  - It delegates to `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php` (`canFinalReject`, `handle`). The service runs inside the claim's pharmacy, opens the pharmacy and landlord transactions, and locks the pharmacy's copy of the claim first, in the same order as every other money action on a claim.
   53  
   54  ### The service
   55  
   56  1. **Last approved item** (every other line is rejected or returned). It is refused while any insurance company return row of the sale has not synced to the landlord yet (`payout_eligible_at` still null): the whole-claim reject moves only synced rows, so the share would otherwise leave the unsynced row's part in rejected for good. The item is moved to `FINAL_REJECTED` first, so a second tab is refused. Then the history row is written and the whole claim goes through `InsuranceWalletInvoicesActionsService::finalReject`. Only after that is the line flagged `rejected_from_insurance`, because `RejectActivatedBalance` works the claim's remaining amount out from lines not yet flagged. The line's `final_rejected_pharmacy_share` is stored with the flag: the claim's pending amount before the reject plus the pending of every insurance company return row of the sale, a line final-rejected earlier on the item path included, scaled to the line's whole quantity when part of it was returned first. That is exactly what the whole-claim reject moves, so a later return of the line takes back the company excess, beneficiary copay and capped part too. The money moves once, through the whole-claim path. That path queues its own statement totals and Marketplace sync. When the reject comes from the item action, the landlord insurance company `Wallet.balance` is not moved (decision 6 in §3; an explicit flag passed down to `RejectActivatedBalance`). The checklist's own whole-claim final reject keeps its current behaviour.
   57  2. **Otherwise**, `UpdateInsuranceInvoiceService::update` runs with an `editSale` closure that moves the item to `FINAL_REJECTED` and recalculates the sale, plus the item's id. That reuses the claim lock, the ceiling and `company_excess_payment` recalculation, the landlord `amount` update and the line rebuild. On this path `update` skips the landlord insurance company wallet, `handleCreditEligibility` and the in-review rejected move. It moves only the item's share:
   58     - **Pharmacy share** = the claim's pending insurance amount before the edit, minus the amount after it, plus what the claim's return rows hold in pending before the edit, minus what they hold after it. A return already took part of the line out, its row keeps the copay and company excess it stored once the line is flagged, and under a sub-total limit the other lines' return rows re-price once this line leaves the cap.
   59     - **Landlord share** = the drop in the landlord claim's `amount`, plus the landlord amount of the line's return rows, plus the change in the other lines' landlord return rows when a sub-total limit re-prices them. Those rows get their new `amount` written.
   60     - **The other lines** keep their sold values unless their capped part moved (`recalculateInvoiceItemsInsurance(onlyLinesWhoseCapChanged: true)`). A line that is re-priced uses the RX commission rate it was last priced at (decision 8).
   61     - The pharmacy share leaves the bucket on the tenant insurance company wallet and the pharmacy wallet and goes into their `rejected_balance`. It is also added to the tenant claim's `rejected_balance`. The landlord share is added to the landlord claim's `rejected_items_amount`.
   62     - Both shares are stored on the line as `final_rejected_pharmacy_share` and `final_rejected_landlord_share`, scaled to the line's whole quantity when part of it was returned first (`InsuranceAmountCalculatorService::scaleShareToWholeLine`).
   63     - The line's landlord return rows filed before the reject drop to `amount` 0 and lose their insurance lines, the same as a return filed after the reject. Otherwise the statement would count the returned part as negative approved money.
   64  3. **The money bucket** is `balance` when the **pharmacy's** claim `payout_activated_at` is set, otherwise `pending_balance`, whatever the credit eligibility. It is read fresh under the claim lock. The landlord stamp can't be used: `ActivatePayoutJob` stamps the landlord row before any money moves (`claimPayoutActivationBatch`), while `ActivatePendingBalance` stamps the pharmacy's claim in the same transaction that moves the money.
   65  4. **Settled lines stay settled.** The rebuilt sale lines take the landlord claim's own `settled` value. The frozen `settled_statement_summary` is never written.
   66  5. **History.** `LandlordInsuranceInvoiceActions::FINAL_REJECT_ITEM` is recorded with the reviewer, the item name and the reason as its `notes`, and labelled in the `app.landlord_insurance_invoice_actions` translations. When the item was the last one, the claim's own `FINAL_REJECT` row carries the same reason. The pharmacy's rejection history (`RxCreditInsuranceInvoicesController::insuranceApprovalActionsHistory`) lists `FINAL_REJECT_ITEM` rows with the claim's other reject rows, and shows the notes as plain text. The claim's own reason columns are not touched. A line with an alternative-dispensed answer also gets the row that clears it.
   67  6. **Statement totals.** On the item path the service queues `RecalculateInsuranceStatementTotalsJob` after the landlord commit for the claim's statement and for each statement holding a changed return row that has not taken money.
   68  7. **Statements that took money.** `canFinalReject` refuses the action, and the review page hides it, when a statement in decision 3 took money. The check runs again under the claim lock with the statements locked (`SELECT ... FOR UPDATE`), so a payment committing while the reviewer clicks either waits for the reject or is seen by it. A statement payment locks only the statement (`RecordStatementPaymentService`), so the two can't deadlock.
   69  
```

How `docs/feature/insurance-final-reject-item.md` changed since the thread was posted (`dc6f4df040` to now):

```diff
diff --git a/docs/feature/insurance-final-reject-item.md b/docs/feature/insurance-final-reject-item.md
index 4c53cc436..04748e826 100644
--- a/docs/feature/insurance-final-reject-item.md
+++ b/docs/feature/insurance-final-reject-item.md
@@ -18,11 +18,13 @@ ## 3. Decisions
 |---|---|---|
 | 1 | Restore a final-rejected item? | **No.** The item stays rejected for good, just as a `FINAL_REJECTED` claim has no way back. |
 | 2 | The last approved item is final-rejected | The **whole claim** is final-rejected through the existing `InsuranceWalletInvoicesActionsService::finalReject`, and the item-level money path is skipped. That way the money moves exactly once. |
-| 3 | Settled claims | **Allowed**, the same as the whole-claim final reject, which has no settled check. |
+| 3 | Settled claims and statements that took money | A settled claim is **allowed**, the same as the whole-claim final reject. A claim is **refused** once its own statement, or a statement holding any return row of the claim, is partially collected or collected (`InsuranceStatement::hasTakenMoney`): the reject would change figures the insurance company already paid against. Any line's reject can re-price the other lines' return rows under a sub-total limit, so the check covers every return row of the claim, and the review page then offers the action on no line. |
 | 4 | Reason | **Required free text** (work item AC1). The confirm dialog names the item and asks for the reason; the server refuses an empty one. The pharmacy reads it in the claim's rejection history. |
 | 5 | Permission | **Its own**, `LandlordPermissionEnum::FINAL_REJECT_INSURANCE_INVOICE_ITEM` (work item AC4), granted apart from the whole-claim `FINAL_REJECT_INSURANCE_INVOICE`. It reaches existing environments through the permission sync (`SyncPermissionsCommand`). |
 | 6 | Landlord insurance company `Wallet.balance` | **Not touched.** That column is legacy: nothing has raised it on claim sync since 2026-01, and its only reader is the "balance" column on the landlord insurance company list. No pharmacy or Marketplace money reads it. |
 | 7 | Statement figures | The statement's `rejected_balance` **includes** final-rejected items. Its `approved_balance` already drops by the item, because the claim's `amount` shrinks. |
+| 8 | RX commission rate when the other lines are re-priced | The other lines keep the price they were sold at unless their capped part moves. A line that is re-priced takes the insurance company's RX commission rate it was **last priced at** (`invoice_items.contracted_rx_commission_rate`), not today's, so a rate change since the sale is never booked as a rejection. Only this path reads the kept rate: every other recalculation, the `invoices:recalculate` repair command included, still takes the current rate. A line priced before the column existed got its sold rate from a one-off backfill (`2026_12_14_100000`) when its claim was at Final Approval: the line is priced through the engine at 0% and 100%, and its stored RX money places the rate between the two. A line the backfill could not read (no booked pharmacy rate, rejected from insurance, or nothing left to price) has none and takes the current rate. |
+| 9 | Returning a final-rejected line after the claim's statement took money | The pharmacy still gets its share back (wallets and the tenant claim's `rejected_balance`). The landlord claim's `rejected_items_amount` is **left as it was**, so the paid statement keeps its figures. Where the landlord books that reversal is open (§7). |
 
 ## 4. Why the existing paths can't be reused as they are
 
@@ -51,17 +53,19 @@ ### Entry point
 
 ### The service
 
-1. **Last approved item** (every other line is rejected or returned). The item is moved to `FINAL_REJECTED` first, so a second tab is refused. Then the history row is written and the whole claim goes through `InsuranceWalletInvoicesActionsService::finalReject`. Only after that is the line flagged `rejected_from_insurance`, because `RejectActivatedBalance` works the claim's remaining amount out from lines not yet flagged. The line's `final_rejected_pharmacy_share` is stored with the flag: the claim's pending amount before the reject plus the pending of every return row (synced or not) of a line not yet flagged, this line's included, scaled to the line's whole quantity when part of it was returned first. That is exactly what the whole-claim reject moves, so a later return of the line takes back the company excess, beneficiary copay and capped part too. The money moves once, through the whole-claim path. That path queues its own statement totals and Marketplace sync. When the reject comes from the item action, the landlord insurance company `Wallet.balance` is not moved (decision 6 in §3; an explicit flag passed down to `RejectActivatedBalance`). The checklist's own whole-claim final reject keeps its current behaviour.
+1. **Last approved item** (every other line is rejected or returned). It is refused while any insurance company return row of the sale has not synced to the landlord yet (`payout_eligible_at` still null): the whole-claim reject moves only synced rows, so the share would otherwise leave the unsynced row's part in rejected for good. The item is moved to `FINAL_REJECTED` first, so a second tab is refused. Then the history row is written and the whole claim goes through `InsuranceWalletInvoicesActionsService::finalReject`. Only after that is the line flagged `rejected_from_insurance`, because `RejectActivatedBalance` works the claim's remaining amount out from lines not yet flagged. The line's `final_rejected_pharmacy_share` is stored with the flag: the claim's pending amount before the reject plus the pending of every insurance company return row of the sale, a line final-rejected earlier on the item path included, scaled to the line's whole quantity when part of it was returned first. That is exactly what the whole-claim reject moves, so a later return of the line takes back the company excess, beneficiary copay and capped part too. The money moves once, through the whole-claim path. That path queues its own statement totals and Marketplace sync. When the reject comes from the item action, the landlord insurance company `Wallet.balance` is not moved (decision 6 in §3; an explicit flag passed down to `RejectActivatedBalance`). The checklist's own whole-claim final reject keeps its current behaviour.
 2. **Otherwise**, `UpdateInsuranceInvoiceService::update` runs with an `editSale` closure that moves the item to `FINAL_REJECTED` and recalculates the sale, plus the item's id. That reuses the claim lock, the ceiling and `company_excess_payment` recalculation, the landlord `amount` update and the line rebuild. On this path `update` skips the landlord insurance company wallet, `handleCreditEligibility` and the in-review rejected move. It moves only the item's share:
    - **Pharmacy share** = the claim's pending insurance amount before the edit, minus the amount after it, plus what the claim's return rows hold in pending before the edit, minus what they hold after it. A return already took part of the line out, its row keeps the copay and company excess it stored once the line is flagged, and under a sub-total limit the other lines' return rows re-price once this line leaves the cap.
-   - **Landlord share** = the drop in the landlord claim's `amount`, plus the landlord amount of the line's return rows.
+   - **Landlord share** = the drop in the landlord claim's `amount`, plus the landlord amount of the line's return rows, plus the change in the other lines' landlord return rows when a sub-total limit re-prices them. Those rows get their new `amount` written.
+   - **The other lines** keep their sold values unless their capped part moved (`recalculateInvoiceItemsInsurance(onlyLinesWhoseCapChanged: true)`). A line that is re-priced uses the RX commission rate it was last priced at (decision 8).
    - The pharmacy share leaves the bucket on the tenant insurance company wallet and the pharmacy wallet and goes into their `rejected_balance`. It is also added to the tenant claim's `rejected_balance`. The landlord share is added to the landlord claim's `rejected_items_amount`.
    - Both shares are stored on the line as `final_rejected_pharmacy_share` and `final_rejected_landlord_share`, scaled to the line's whole quantity when part of it was returned first (`InsuranceAmountCalculatorService::scaleShareToWholeLine`).
    - The line's landlord return rows filed before the reject drop to `amount` 0 and lose their insurance lines, the same as a return filed after the reject. Otherwise the statement would count the returned part as negative approved money.
 3. **The money bucket** is `balance` when the **pharmacy's** claim `payout_activated_at` is set, otherwise `pending_balance`, whatever the credit eligibility. It is read fresh under the claim lock. The landlord stamp can't be used: `ActivatePayoutJob` stamps the landlord row before any money moves (`claimPayoutActivationBatch`), while `ActivatePendingBalance` stamps the pharmacy's claim in the same transaction that moves the money.
 4. **Settled lines stay settled.** The rebuilt sale lines take the landlord claim's own `settled` value. The frozen `settled_statement_summary` is never written.
 5. **History.** `LandlordInsuranceInvoiceActions::FINAL_REJECT_ITEM` is recorded with the reviewer, the item name and the reason as its `notes`, and labelled in the `app.landlord_insurance_invoice_actions` translations. When the item was the last one, the claim's own `FINAL_REJECT` row carries the same reason. The pharmacy's rejection history (`RxCreditInsuranceInvoicesController::insuranceApprovalActionsHistory`) lists `FINAL_REJECT_ITEM` rows with the claim's other reject rows, and shows the notes as plain text. The claim's own reason columns are not touched. A line with an alternative-dispensed answer also gets the row that clears it.
-6. **Statement totals.** On the item path the service queues `RecalculateInsuranceStatementTotalsJob` once, after the landlord commit.
+6. **Statement totals.** On the item path the service queues `RecalculateInsuranceStatementTotalsJob` after the landlord commit for the claim's statement and for each statement holding a changed return row that has not taken money.
+7. **Statements that took money.** `canFinalReject` refuses the action, and the review page hides it, when a statement in decision 3 took money. The check runs again under the claim lock with the statements locked (`SELECT ... FOR UPDATE`), so a payment committing while the reviewer clicks either waits for the reject or is seen by it. A statement payment locks only the statement (`RecordStatementPaymentService`), so the two can't deadlock.
 
 ### Payout plans
 
@@ -85,7 +89,7 @@ ### Statement `rejected_balance`
 
 - **Landlord migration:** `rejected_items_amount` (decimal, default 0) on landlord `wallet_invoices`. The item path adds the landlord share to it.
 - `recalculateBalance` sets `rejected_balance` = the `amount` of the statement's `REJECTED`/`FINAL_REJECTED` claims, plus `SUM(rejected_items_amount)` over **every** claim of the statement, whatever its status. A later whole-claim final reject counts only the claim's remaining `amount`, so the items rejected earlier are not dropped from the statement. A `FULLY_RETURNED` claim keeps its `rejected_items_amount` too.
-- **Return of a final-rejected line**. The return sync reads the return's amounts under the claim's lock, after re-reading the line, so a line final-rejected while the sync waited is counted once. It takes the returned part back, the line's stored share times the returned quantity over the line's quantity (`calculateReturnedFinalRejectedPharmacyShare` and its landlord counterpart), off the wallets' rejected figures, the tenant claim's `rejected_balance` and the landlord claim's `rejected_items_amount`. Nothing is reported to the Marketplace. One exception is the line whose final reject rejected the whole claim. Its share sits in the claim's own `amount`, not in `rejected_items_amount`, so its return leaves `rejected_items_amount` alone and its return row carries the landlord amount back instead. Such a line still has its landlord insurance line on the claim, which the item path's rebuild removes.
+- **Return of a final-rejected line**. The return sync reads the return's amounts under the claim's lock, after re-reading the line, so a line final-rejected while the sync waited is counted once. It takes the returned part back, the line's stored share times the returned quantity over the line's quantity (`calculateReturnedFinalRejectedPharmacyShare` and its landlord counterpart), off the wallets' rejected figures, the tenant claim's `rejected_balance` and the landlord claim's `rejected_items_amount`. Nothing is reported to the Marketplace. One exception is the line whose final reject rejected the whole claim. Its share sits in the claim's own `amount`, not in `rejected_items_amount`, so its return leaves `rejected_items_amount` alone and its return row carries the landlord amount back instead. Such a line still has its landlord insurance line on the claim, which the item path's rebuild removes. A second exception is a claim whose statement already took money: the landlord give-back is skipped (decision 9).
 
 ## 6. Rules
 
@@ -94,9 +98,13 @@ ## 6. Rules
 - A return row is never reviewed on its own. The action runs only on a claim, as `approveAndSync` already enforces.
 - Every money move and the item's status change commit or roll back together, inside `UpdateInsuranceInvoiceService::update`'s transactions.
 - The landlord insurance company `Wallet.balance` is not written.
+- No item is final-rejected while a statement holding the claim or any of its return rows took money.
+- The last item is not final-rejected while a return of the sale waits to sync.
+- Only the item final reject re-prices lines at their kept RX commission rate; every other recalculation takes the current rate.
 
-## 7. Open question (default chosen)
+## 7. Open questions (default chosen)
 
+- **Where does the landlord book the reversal when a final-rejected line comes back after its claim's statement took money?** Default: **nowhere**; the paid statement keeps its figures and `rejected_items_amount` stays (decision 9). A correction line on the ongoing statement would build on the existing post-collection reversal marker (`InsuranceStatementService::resolvePostCollectionReversalFields`), but the line's landlord return row is worth 0, so it carries no amount today. A PO question.
 - **Do in-review item rejects also count toward `rejected_items_amount`?** Default: **no**, only final-rejected items count, to keep this story's scope. An in-review reject happens before any money is approved, so the statement never counted it as approved.
 
 ## 8. Out of scope
```

### Thread ref 6

Posted by Ahmed Bakr (a person on the team), on `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:145`.

Comments, oldest first:

1. **Ahmed Bakr:** _Copied from PR 17140, originally by rami.amro.ahmed._
   
   **Major** Returning the line whose final reject rejected the whole claim leaves the claim's excess minus copay in `rejected_balance` for good
   
   The last-item branch (every one-line claim takes it) never stores `final_rejected_*_share`, so a later return falls back to the line's own value (`InsuranceAmountCalculatorService.php:658-660`), while its wallet row carries 0 copay and 0 excess because the line is flagged. One line, copay ceiling 15, copay 24, so excess 9: the reject books 93 into rejected, the full return gives back 84, and **9 stays in `rejected_balance`** on the pharmacy and company wallets and on the tenant claim. The item-path test at `InsuranceFinalRejectItemTest.php:1012-1033` guards against exactly this residue; the last-item return test (`:905-934`) has no ceiling or copay, so its excess is 0.
   
   Store the share on this branch too: read the claim's pending amount before `finalReject` (what `RejectActivatedBalance` books for the claim row), subtract the part the claim's other (returned) lines carry, and store the result for the line as `UpdateInsuranceInvoiceService::storeFinalRejectedShares` does. Add a last-item test with a copay ceiling and a full return that ends at `rejected_balance` 0.
2. **Ahmed Bakr:** _Copied from PR 17140, originally by Ahmed Bakr._
   
   Fixed in `ae4adeb22`. The last-item branch now stores the share. `lastItemPharmacyShare()` reads the claim's pending amount before `finalReject` and subtracts what the other unflagged (returned) lines carry. `flagItemFinalRejected($item, $pharmacyShare)` saves it in `final_rejected_pharmacy_share`, so a later return takes back exactly that, excess included.
   
   Test: `test_returning_the_only_line_whose_final_reject_rejected_the_whole_claim_under_a_copay_ceiling_leaves_nothing_in_rejected` (ceiling 15, copay 24, full return, `rejected_balance` ends at 0).
3. **Ahmed Bakr:** _Copied from PR 17140, originally by rami.amro.ahmed._
   
   Partly fixed in `ae4adeb22`. The one-line shape from this thread now ends at 0, but `lastItemPharmacyShare()` (`:184-192`) subtracts the other lines' *values*, while the whole-claim reject moves the claim row plus every linked return row's *pending*. Those differ whenever a return row carries ceiling excess, beneficiary copay or a sub-total cap, so returning the last line leaves `rejected_balance` off 0 on the pharmacy and company wallets:
   
   - Ceiling 15, lines 60 and 100 (copay 12 and 20). Return the 60 line (row −54), then final-reject the 100 line: share 87, should be 75. Rejected ends at **−12**.
   - Beneficiary copay 24, same lines, no ceiling: share 46, should be 55. Rejected ends at **+9**.
   - One line, 2 units, ceiling 15 (claim 201), 1 unit returned first (row −105): returning the 2nd unit takes 100.5, rejected ends at **−4.5**.
   - Sub-total limit 500, two 700 lines: share 0, **390** stays in rejected, on the statement too.
   
   Fix: share = claim pending + pending of every tenant return row of a line still unflagged (synced or not), scaled to the whole line by `quantity / (quantity − returned qty)`, the same way `storeFinalRejectedShares` scales. Add a test per shape that final-rejects the last line, returns it, and asserts rejected 0 on both wallets and the claim.
4. **Ahmed Bakr:** _Copied from PR 17140, originally by Ahmed Bakr._
   
   Fixed in `28d0a8c26` (typing follow-up in `dd2f83346`). `lastItemPharmacyShare()` now takes the claim's pending plus the pending of every tenant return row of a line still unflagged (synced or not), and scales it to the whole line with `InsuranceAmountCalculatorService::scaleShareToWholeLine`, the same scaling `storeFinalRejectedShares` now uses. So the share is exactly what the whole-claim reject moves.
   
   Tests, each final-rejects the last line, returns it, and asserts rejected 0 on both wallets, on the claim plus its return rows, and on the statement (approved 0, rejected 0):
   - ceiling 15, 60 + 100, 60 returned first: `test_returning_the_last_line_after_the_other_came_back_under_a_copay_ceiling_leaves_nothing_in_rejected` (share 75)
   - beneficiary copay 24: `test_returning_the_last_line_after_the_other_came_back_with_a_beneficiary_copay_leaves_nothing_in_rejected` (share 55)
   - one line ×2, ceiling 15, one unit returned first: `test_returning_the_second_unit_of_the_only_line_after_its_final_reject_under_a_copay_ceiling_leaves_nothing_in_rejected`
   - sub-total limit: `test_returning_the_last_line_after_the_other_came_back_under_a_sub_total_limit_leaves_nothing_in_rejected`. Same shape scaled down to limit 50 with two 60 lines, because 700 lines overflow `insurance_profit_percentage` in the test DB.
   
   On the tenant claim the rejected figure is split across rows: `RejectActivatedBalance` books each row's own pending on that row, so the earlier return rows hold the matching minus amounts. The tests assert the claim row plus its return rows sum to 0.
5. **rami.amro.ahmed:** Partly fixed in `28d0a8c26`. Ceiling excess, beneficiary copay, sub-total cap and own partial return now end at 0. One shape is left: `lastItemPharmacyShare()` (`:196-200`) skips return rows of lines already final-rejected on the item path, but the whole-claim reject still moves them. Copay ceiling 15: A 60×2, B 60×1, one A returned, A item-rejected, then B rejected as the last item. B stores 54 instead of 42, and after every unit is returned `rejected_balance` ends at −12.
   
   Fix: value every insurance-company return row the whole-claim reject moves, flagged line or not; keep the item filter only for the returned quantity:
   ```php
   $returnRows = $saleReturnRows
       ->where('external_type', WalletInvoicesExternalTypesEnum::INSURANCE_COMPANY->value)
       ->filter(fn (TenantWalletInvoice $returnRow): bool => $returnRow->invoiceable instanceof InvoiceReturn);
   ```
   Add this shape as a test ending in `assertNothingLeftRejected`.
6. **Ahmed Bakr:** Fixed in `9fe07581d`. `lastItemPharmacyShare()` now values every insurance-company return row of the sale, a line final-rejected earlier on the item path included, because the whole-claim reject still moves them. Only this line's rows give the returned quantity.
   
   Test: `test_returning_everything_after_an_item_final_reject_and_then_a_last_item_final_reject_under_a_copay_ceiling_leaves_nothing_in_rejected` (your shape: ceiling 15, A 60×2, B 60×1, one A returned, A item-rejected, B rejected as the last item). B stores 42, and after every unit comes back `rejected_balance` ends at 0.

The code now:

`app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php` lines 130-160 at `4f6c76833b` (the thread's line may have moved since it was posted):
```
  130              $returnStatementIds = array_values(array_diff($outcome['share']['return_statement_ids'], [$landlordWalletInvoice->insurance_statement_id]));
  131  
  132              foreach ($this->insuranceStatementService->getUncollectedIds($returnStatementIds) as $statementId) {
  133                  $landlordConnection->afterCommit(fn (): PendingDispatch => RecalculateInsuranceStatementTotalsJob::dispatch($statementId));
  134              }
  135  
  136              if ($outcome['share']['paid_out'] && $outcome['share']['pharmacy_share'] !== 0.0) {
  137                  event(new InsuranceItemFinalRejectedFromBalance($outcome['claim'], $outcome['share']['pharmacy_share']));
  138              }
  139          });
  140      }
  141  
  142      /**
  143       * Runs inside both transactions with the pharmacy's copy of the claim locked first, the same order as the other money actions on a claim. share is null when the item was the last
  144       * approved one and the whole claim was final-rejected.
  145       *
  146       * @return array{claim: TenantWalletInvoice, share: array{pharmacy_share: float, landlord_share: float, paid_out: bool, return_statement_ids: list<string>}|null}
  147       */
  148      private function finalRejectUnderClaimLock(WalletInvoice $landlordWalletInvoice, string $invoiceItemId, string $reason): array
  149      {
  150          /** @var TenantWalletInvoice $tenantClaim */
  151          $tenantClaim = $this->walletInvoicesService->findById($landlordWalletInvoice->tenant_wallet_invoice_id, withRelation: [
  152              'wallet' => fn (BelongsTo $wallet): BelongsTo => $wallet->withoutGlobalScope(BelongsToPharmacyScope::class),
  153              'pharmacy' => fn (BelongsTo $pharmacy): BelongsTo => $pharmacy->withoutGlobalScope(SoftDeletingScope::class),
  154              'pharmacy.wallet' => fn (MorphOne $wallet): MorphOne => $wallet->withoutGlobalScope(BelongsToPharmacyScope::class),
  155          ], should_lock_for_update: true);
  156  
  157          if ((int) $tenantClaim->insurance_approval_status !== InsuranceWalletInvoiceStatusEnum::FINAL_APPROVAL->value) {
  158              throw IllegalInsuranceApprovalTransitionException::forTransition($tenantClaim->id, $tenantClaim->insurance_approval_status, InsuranceWalletInvoiceStatusEnum::FINAL_REJECTED);
  159          }
  160  
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 7

Posted by Ahmed Bakr (a person on the team), on `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:209`.

Comments, oldest first:

1. **Ahmed Bakr:** _Copied from PR 17140, originally by rami.amro.ahmed._
   
   **Major** A line returned in part before its final reject leaves the return's ceiling excess stuck in `pending_balance`
   
   The share takes the line's return rows as worth 0 after the edit (`returns_pending` is read only before, `:174-185`), but the calculator still counts their stored `beneficiary_co_payment` and `company_excess_payment` when the line is flagged (`:131-135`). Copay ceiling 15, line A 60×2 and B 60×1 (copay 12 each), one unit of A returned before approval (its row books excess −12), pending 93, then A final-rejected: the share moved is 39 instead of 51, the payout later moves 42, and **12 stays in `pending_balance`** for good, never paid out and never rejected. After payout, a later whole-claim reject leaves the balance and the Marketplace off by the same 12.
   
   Value the line's return rows after the edit too and take the difference of the totals: keep the tenant return row ids in `bookedBeforeItemFinalReject`, then compute `$returnsPendingAfter` with `calculatePendingInsuranceBalanceAmount` for each and subtract it here. Add a test: copay ceiling, partial return of the line, final reject, payout; pending must end at exactly 0 and the share must be 51.
2. **Ahmed Bakr:** _Copied from PR 17140, originally by Ahmed Bakr._
   
   Fixed in `ae4adeb22`. `bookedBeforeItemFinalReject` now keeps `tenant_return_ids`. `moveFinalRejectedItemShare` values those return rows again after the edit with `calculatePendingInsuranceBalanceAmount` and subtracts `$returnsPendingAfter`, so only the change moves.
   
   Test: `test_final_rejecting_a_partly_returned_line_under_a_copay_ceiling_leaves_nothing_stranded_in_pending` (share 51, pending ends at 0 after payout).
3. **Ahmed Bakr:** _Copied from PR 17140, originally by rami.amro.ahmed._
   
   Partly fixed in `ae4adeb22`. The rejected line's own return rows are now re-valued (39 → 51 on this thread's example, and pending ends at 0). On a sub-total-cap invoice, though, the *other* lines' return rows re-price too once this line leaves the cap, and `bookedBeforeItemFinalReject` (`:175-187`) collects only rows of the rejected line.
   
   Limit 80, X 60×1, Y 40×2 (claim 56). One unit of Y returned at Final Approval (row 0, both bases above the limit). Final-reject X: the share is 56 − 56 + 0 − 0 = **0**, nothing moves. At payout Y's return re-prices live to −28, so the payout moves 28 and **28 stays in `pending_balance`**; rejected should have been 28.
   
   Fix: value *all* the claim's linked tenant return rows before and after (keep the line-only lists for `returned_quantity` and `landlord_returns`): share = pending_before − pending_after + all_returns_pending_before − all_returns_pending_after. Ceiling and non-capped claims are unchanged. Add a test with this shape asserting pending 0 after payout and rejected 28.
4. **Ahmed Bakr:** _Copied from PR 17140, originally by Ahmed Bakr._
   
   Fixed in `28d0a8c26`. `bookedBeforeItemFinalReject` now values all the claim's linked tenant return rows, and `moveFinalRejectedItemShare` values the same rows again after the edit, so share = pending_before − pending_after + all_returns_pending_before − all_returns_pending_after. The line-only lists still drive `returned_quantity` and `landlord_returns`.
   
   Test with your shape (limit 80, X 60×1, Y 40×2, one Y unit returned, final-reject X): `test_final_rejecting_an_item_under_a_sub_total_limit_after_another_line_came_back_in_part_leaves_nothing_stranded_in_pending`. Share 28, pending 0 after payout, balance 28, rejected 28.
5. **rami.amro.ahmed:** Verified on the pharmacy side at `dd2f83346`: in A15 the share is 28 and pending clears at payout. The landlord side of the same case is still wrong: other lines' landlord return rows keep their old amount, so the statement shows approved 60 / rejected 0 instead of 30 / 30. That part is in its own thread on `UpdateInsuranceInvoiceService.php:184` (thread 115250).
6. **Ahmed Bakr:** This one was already handled before this round. `d259324ef` re-prices the other lines' landlord return rows on an item final reject, and that's the fix verified on thread 115250. A line returned in part before its final reject now gives back the right landlord share, covered by the returns group in `InsuranceFinalRejectItemTest`.

The code now:

`app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php` lines 194-224 at `4f6c76833b` (the thread's line may have moved since it was posted):
```
  194              $returnsLandlord += (float) $landlordReturn->amount;
  195              $returnedQuantity += $this->insuranceAmountCalculatorService->calculateReturnedQuantity($tenantReturn);
  196              $landlordReturns[] = $landlordReturn;
  197          }
  198  
  199          $tenantClaim = $this->loadTenantClaim($landlordWalletInvoice->tenant_wallet_invoice_id)
  200              ?? throw new \Exception("Tenant Wallet Invoice not found for Landlord Wallet Invoice #{$landlordWalletInvoice->id}");
  201  
  202          return [
  203              'pending' => $this->insuranceAmountCalculatorService->calculatePendingInsuranceBalanceAmount($tenantClaim),
  204              'landlord_amount' => (float) $landlordWalletInvoice->amount,
  205              'returns_pending' => $this->insuranceAmountCalculatorService->calculateReturnRowsPending($tenantReturns),
  206              'returns_landlord' => $returnsLandlord,
  207              'returned_quantity' => $returnedQuantity,
  208              'landlord_returns' => $landlordReturns,
  209              'other_landlord_returns' => $otherLandlordReturns,
  210              'tenant_return_ids' => array_map(fn (TenantWalletInvoice $tenantReturn): string => (string) $tenantReturn->id, $tenantReturns),
  211          ];
  212      }
  213  
  214      /**
  215       * Moves the line's share out of pending (or out of the paid balance once the pharmacy's claim was paid out) into the rejected figures, on both wallets and both claims. The bucket
  216       * follows the pharmacy's claim, because its payout date is stamped in the same transaction that moves the money.
  217       *
  218       * @param  array{pending: float, landlord_amount: float, returns_pending: float, returns_landlord: float, returned_quantity: float, landlord_returns: list<LandlordWalletInvoice>, other_landlord_returns: list<array{landlord_return: LandlordWalletInvoice, tenant_return_id: string}>, tenant_return_ids: list<string>}  $bookedBefore
  219       * @return array{pharmacy_share: float, landlord_share: float, paid_out: bool, return_statement_ids: list<string>}
  220       */
  221      private function moveFinalRejectedItemShare(TenantWalletInvoice $tenantWalletInvoice, LandlordWalletInvoice $landlordWalletInvoice, Pharmacy $pharmacy, array $bookedBefore, float $newLandlordAmount, string $invoiceItemId): array
  222      {
  223          /** @var array<string, TenantWalletInvoice> $returnRowsAfter */
  224          $returnRowsAfter = collect($bookedBefore['tenant_return_ids'])
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 8

Posted by Ahmed Bakr (a person on the team), on `app/Models/Tenant/Invoice.php:257`.

Comments, oldest first:

1. **Ahmed Bakr:** _Copied from PR 17140, originally by rami.amro.ahmed._
   
   **Major** A ceiling or sub-total-limit claim with an item-path final-rejected line never reaches Fully Returned once its other lines come back
   
   The pharmacy and landlord reviewers see a claim whose insured money is all gone stuck at Final Approval; its payout later sends a 0 deposit and it still offers the whole-claim final reject. Ceiling 15, lines 60 and 100: final-reject the 100 line on the item path, then the customer returns the 60 line in full. `hasLimit` skips the amount rule in `WalletInvoiceService::isFullyReturned` (`:472-474`), and this line now keeps the final-rejected 100 line as insured, so the check is false. Without a ceiling the same sale becomes Fully Returned (test 914), and the feature doc says the two should match. The change fixed the one-line claim (r6) and broke this shape.
   
   Count a final-rejected line as insured only while its share still sits in the claim, which is exactly when its landlord sale line is still on the claim (the rule `finalRejectedShareStaysInClaim` uses): pass `areInsuredItemsFullyReturned()` the item ids that still have a sale line, from `InsuranceInvoice::where('wallet_invoice_id', $claim->id)->whereNull('invoice_return_id')->pluck('invoice_item_id')` at `WalletInvoiceService.php:487`, and reject flagged lines not in that list. Add a test: ceiling sale, item-path final reject of one line, return the other in full, assert Fully Returned on both sides.
2. **Ahmed Bakr:** _Copied from PR 17140, originally by Ahmed Bakr._
   
   Fixed in `28d0a8c26`. `isFullyReturned` now passes `areInsuredItemsFullyReturned()` the item ids that still have a sale line on the landlord claim (`findBy('wallet_invoice_id', $claim->id)->whereNull('invoice_return_id')`), and a final-rejected line counts as insured only when its id is in that list.
   
   Test: `test_returning_the_other_line_after_an_item_final_reject_under_a_copay_ceiling_fully_returns_the_claim` (ceiling 15, 60 + 100, item-path final reject of the 100 line, full return of the 60 line, Fully Returned on the tenant and landlord claims). The one-line last-item case still passes.
3. **rami.amro.ahmed:** Verified fixed in `28d0a8c26`: `isFullyReturned` passes only items that still have a sale line on the landlord claim, so a limit or ceiling claim with an item-path final-rejected line reaches FULLY_RETURNED once the other lines come back (tests :915, :1241).

The code now:

`app/Models/Tenant/Invoice.php` lines 242-272 at `4f6c76833b` (the thread's line may have moved since it was posted):
```
  242       */
  243      public function walletInvoices(): MorphMany
  244      {
  245          return $this->morphMany(WalletInvoice::class, 'invoiceable');
  246      }
  247  
  248      /**
  249       * @return MorphMany<ETASubmissionDocument, $this>
  250       */
  251      public function etaSubmissionDocuments(): MorphMany
  252      {
  253          return $this->morphMany(ETASubmissionDocument::class, 'invoicable');
  254      }
  255  
  256      /**
  257       * @return MorphOne<Transaction, $this>
  258       */
  259      public function transaction(): MorphOne
  260      {
  261          return $this->morphOne(Transaction::class, 'transactionable');
  262      }
  263  
  264      /**
  265       * @return HasMany<InvoiceReturn, $this>
  266       */
  267      public function itemReturns(): HasMany
  268      {
  269          return $this->hasMany(InvoiceReturn::class, 'invoice_id');
  270      }
  271  
  272      /**
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 9

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php:728`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Major** Final-rejecting one item re-prices every other approved line at today's RX commission rate
   
   On the final-reject path this call re-runs `calculateItemValues` on every remaining line. It reads `rx_commission_rate` from the current contract (`:932`). Only the pharmacy rate is pinned at sale (`bookedOrCurrentRate`). For claims sold before `2026_11_04_100100_reset_insurance_company_rx_commission_to_landlord_values`, rejecting A rewrites B's `rx_insurance_commission`, `wac` and `insurance_profit`. The landlord `amount` moves, and the difference lands in A's landlord share, `rejected_items_amount` and `final_rejected_landlord_share`, so a later return of A takes back the wrong amount. If B's category has since left the contract, `calculateItemValues` throws (`:908-911`), and no item on that claim can be final-rejected.
   
   On the final-reject path, re-price only the lines whose `capped_amount` changed. For example, add `bool $onlyLinesWhoseCapChanged` to `recalculateInvoiceItemsInsurance`, skip lines whose cap is unchanged, and pass `(bool) ($input['final_rejected'] ?? false)` here. Add a test that changes B's category RX rate between sale and reject, then asserts B's commission, the landlord `amount` and `rejected_items_amount`.
2. **Ahmed Bakr:** Fixed in `da6401ab5`. On the final-reject path `recalculateInvoiceItemsInsurance()` now re-prices only the lines whose capped amount changed, so a line whose cap didn't move keeps its stored `rx_insurance_commission`, `wac` and `insurance_profit`. A sub-total-cap claim still re-prices the lines the cap moved.
   
   Test: `test_final_rejecting_an_item_after_the_rx_commission_rate_changed_keeps_the_other_lines_priced_as_sold` (A16): RX rate raised from 5 to 15 after the sale, the 60 line keeps its commission, wac and profit, landlord 45 / 75, `final_rejected_landlord_share` 75.
3. **rami.amro.ahmed:** Partly fixed in `da6401ab5`. Lines whose capped part did not change now keep their sold price, and claims sold before the RX rate reset no longer move. A line whose capped part moves is still re-priced at today's RX rate, and the cap itself is placed by today's rate (sort key at InsuranceWalletInvoiceService.php:829-833, rate at :942-944). Example: limit 80, X 60, Y 2x40, RX rate 5% at sale and 15% now. Rejecting X gives claim amount 68 and +8 in rejected_items_amount; at the booked rate it is 76 and 0, so 8 of rate drift is booked as an insurer rejection. On a binding sub-total limit another line's cap moves on almost every item reject, so this is the normal case there. Fix: pin the RX rate on the line at sale (nullable contracted_rx_commission_rate next to contracted_category_commission_rate), read it in calculateItemValues and in the pre-calc sort, and test the example above.
4. **Ahmed Bakr:** Fixed in `a4131d515`. Each insurance line now stores the RX rate it was priced at, in the new `contracted_rx_commission_rate` column. On an item final reject, the other lines are re-priced at that stored rate. Every other recalculation (the `invoices:recalculate` command, landlord review edits) still uses the current rate, so the existing E4 behaviour is unchanged. Lines priced before this deploy have no stored rate and fall back to the current one.
   
   Test: A17. Sub-total limit 80, the RX rate raised from 5% to 15% after the sale. After rejecting the 60 line, the other line stays at 60 on the landlord claim and the rejected line's landlord share is 0.

The code now:

`app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php` lines 713-743 at `4f6c76833b` (the thread's line may have moved since it was posted):
```
  713              ->withoutGlobalScopes()
  714              ->with([
  715                  'invoice' => fn ($q) => $q->withoutGlobalScopes()->with([
  716                      'insuranceCompany' => fn ($q) => $q->withoutGlobalScopes(),
  717                      'items' => fn ($q) => $q->withoutGlobalScopes()
  718                          ->with(['item' => fn ($q) => $q->withoutGlobalScopes()->with([
  719                              'itemable.contractedCategories' => fn ($q) => $q->withoutGlobalScopes(),
  720                              'pharmacyItem' => fn ($q) => $q->withoutGlobalScopes()->with([
  721                                  'item' => fn ($q) => $q->withoutGlobalScopes()->with([
  722                                      'itemable' => fn ($q) => $q->withoutGlobalScopes(),
  723                                  ]),
  724                              ]),
  725                          ]),
  726                              'barcode' => fn ($q) => $q->withoutGlobalScopes()->with(
  727                                  [
  728                                      'batch' => fn ($q) => $q->withoutGlobalScopes()->with('itemWeightedAverageCost'),
  729                                  ]
  730                              ),
  731                          ]), // if you need all items
  732                  ]),
  733                  'barcode' => fn ($q) => $q->withoutGlobalScopes(),
  734                  'barcode.batch' => fn ($q) => $q->withoutGlobalScopes()->with('itemWeightedAverageCost'),
  735                  'item.pharmacyItem' => fn ($q) => $q->withoutGlobalScopes()->with([
  736                      'item' => fn ($q) => $q->withoutGlobalScopes()->with([
  737                          'itemable' => fn ($q) => $q->withoutGlobalScopes(),
  738                      ]),
  739                  ]),
  740                  'contractedCategory' => fn ($q) => $q->withoutGlobalScopes(),
  741              ])
  742              ->findOrFail($invoiceItemId);
  743  
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 10

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:111`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Major** An item final reject can change a statement that already took money
   
   The line's return rows are set to 0 on whatever statement they sit on. This block then recalculates only the uncollected ones, while `:107` recalculates the claim's own statement even when it is COLLECTED or PARTIALLY_COLLECTED. A collected statement either changes at once (the claim's own) or keeps stale totals until some unrelated `RecalculateInsuranceStatementTotalsJob` silently moves it. Either way, money already collected no longer matches the statement.
   
   Refuse the item final reject while the claim's statement, or the statement of any of the line's return rows, is PARTIALLY_COLLECTED or COLLECTED. Do it in `canFinalReject` (to hide the button) and again under the claim lock in `finalRejectUnderClaimLock`. This is the follow-up the PR description defers, and it belongs in this PR. Add a test per status.
2. **Ahmed Bakr:** Fixed in `c95a2a93e`. The item final reject is refused when the claim's statement, or a statement holding one of the line's return rows, is PARTIALLY_COLLECTED or COLLECTED. The check is `statementTookMoney()`, using the new `InsuranceStatement::hasTakenMoney()` (built on `InsuranceStatementStatus::moneyTakenValues()`). It runs in `canFinalReject()`, so the API and screen refuse it, again under the claim lock in case the statement was paid while the screen was open, and the review screen hides the button for those lines.
   
   Tests, each for PARTIALLY_COLLECTED and COLLECTED: `test_final_rejecting_an_item_is_refused_once_the_claims_statement_took_money` (S11, the claim's statement) and `test_final_rejecting_a_line_is_refused_once_the_statement_holding_its_return_took_money` (S12, a later statement holding the return). Both check: no button, 403, nothing recorded, the line still approved, the return row unchanged.
3. **rami.amro.ahmed:** Partly fixed in `c95a2a93e`. The refusal covers the claim's statement and the statements of the rejected line's own return rows. It still misses the statements of the other lines' landlord return rows, which moveFinalRejectedItemShare re-prices on a sub-total-limit claim (same gap as threads 115416 and 115417). Also, the status is read without a lock (new thread 115425), and no test reaches the under-lock re-check because canFinalReject runs the same check first.
4. **Ahmed Bakr:** Fixed in `40f904027`. The "took money" check now covers the statement holding the claim and the statements holding every return row of the claim, not only the rejected line's own rows. Under a sub-total limit, rejecting one line re-prices the other lines' return rows, so any of those statements could change.
   
   Test: S13 (`test_final_rejecting_an_item_is_refused_once_a_statement_holding_another_lines_return_took_money`). I also changed S12's assertion: the review page now shows no final reject button on any line once one of those statements took money, since any line's reject can touch them.

The code now:

`app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php` lines 96-126 at `4f6c76833b` (the thread's line may have moved since it was posted):
```
   96  
   97      /**
   98       * @throws IllegalInsuranceItemTransitionException when the item was rejected, returned or final-rejected by someone else in the meantime
   99       * @throws IllegalInsuranceApprovalTransitionException when the claim is no longer at Final Approval
  100       * @throws WalletInvoiceNotReviewableException when the item was the last one and the landlord and the pharmacy hold different statuses for the claim
  101       */
  102      public function handle(WalletInvoice $landlordWalletInvoice, string $invoiceItemId, string $reason): void
  103      {
  104          $this->inClaimsPharmacy($landlordWalletInvoice, function () use ($landlordWalletInvoice, $invoiceItemId, $reason): void {
  105              $tenantConnection = DB::connection('tenant');
  106              $landlordConnection = DB::connection('landlord');
  107  
  108              // Applies only to the next transaction on each connection. Changing it while a transaction is already open fails, which is the case in tests and for callers already inside one.
  109              if ($tenantConnection->transactionLevel() === 0) {
  110                  $tenantConnection->statement('SET TRANSACTION ISOLATION LEVEL READ COMMITTED');
  111              }
  112  
  113              if ($landlordConnection->transactionLevel() === 0) {
  114                  $landlordConnection->statement('SET TRANSACTION ISOLATION LEVEL READ COMMITTED');
  115              }
  116  
  117              $outcome = $tenantConnection->transaction(fn (): array => $landlordConnection->transaction(fn (): array => $this->finalRejectUnderClaimLock($landlordWalletInvoice, $invoiceItemId, $reason)));
  118  
  119              // The last item went through the whole-claim final reject, which already queued its own statement totals and told the Marketplace
  120              if ($outcome['share'] === null) {
  121                  return;
  122              }
  123  
  124              // Built only once nothing can roll back, so a rolled-back action never keeps the job's unique lock
  125              if ($landlordWalletInvoice->insurance_statement_id) {
  126                  $landlordConnection->afterCommit(fn (): PendingDispatch => RecalculateInsuranceStatementTotalsJob::dispatch($landlordWalletInvoice->insurance_statement_id));
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 11

Posted by rami.amro.ahmed (a person on the team), on `app/Listeners/Tenants/Wallet/RejectActivatedBalance.php:64`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Major** Should the landlord wallet `balance` stay unchanged when an item final reject happens after payout?
   
   The classic whole-claim final reject after payout decrements the landlord insurance-company wallet `balance` by the claim amount. The item path, and the last-item whole-claim reject it triggers, never do (`! $fromItemFinalReject`). So two routes to the same FINAL_REJECTED, paid-out claim leave this column different. The only support is feature-doc decision 6, which this PR adds.
   
   Please confirm decision 6 with the PO. If it stands, put the reason in the doc and a test that pins the column. If not, decrement `balance` by the moved landlord share on both item paths.
2. **Ahmed Bakr:** Decision 6 stays as the doc has it: the item path leaves the landlord insurance company wallet `balance` alone. That column is legacy. Sync, final approval and payout never raise it, so decrementing it on the item path would only push it below 0. The money that matters sits on the claim, the statement and the pharmacy wallets, and the item path moves all of those.
   
   Pinned in `474e85f22`: `test_final_rejecting_the_last_approved_item_after_payout_leaves_the_landlord_insurance_company_wallet_alone` now asserts the landlord insurance company wallet balance is still 0 after sync, final approval and payout, before the item final reject, and the same test asserts it stays 0 after.

The code now:

`app/Listeners/Tenants/Wallet/RejectActivatedBalance.php` lines 49-79 at `4f6c76833b` (the thread's line may have moved since it was posted):
```
   49          $landlordInsuranceCompanyWallet = $landlordWalletInvoice->wallet;
   50  
   51          $fromItemFinalReject = $event instanceof LandlordInsuranceWalletInvoiceFinalRejected && $event->isFromItemFinalReject();
   52  
   53          // FINAL_APPROVAL no longer guarantees the money reached `balance` — a delayed Payout Plan
   54          // leaves it in `pending_balance` until activation. Decrement whichever bucket holds it.
   55          // An item's final reject follows the pharmacy's claim, whose payout date is stamped with the money move and locked here; the landlord's batch can be stamped a moment earlier.
   56          $payoutActivated = $fromItemFinalReject ? $walletInvoice->hasPayoutActivated() : $landlordWalletInvoice->hasPayoutActivated();
   57          $sourceBucket = $payoutActivated ? 'balance' : 'pending_balance';
   58  
   59          // The item is flagged only after this runs, so what the claim holds is worked out now and the queued Marketplace listener reports it instead of recomputing it later.
   60          if ($fromItemFinalReject) {
   61              $event->settle($payoutActivated ? $this->insuranceAmountCalculatorService->calculateReleasedBalanceAmount($walletInvoice, $landlordWalletInvoice) : 0.0, $payoutActivated);
   62          }
   63  
   64          // The landlord wallet has no pending_balance bucket, so an unactivated claim has nothing here to reverse. The last item's final reject leaves that wallet alone.
   65          if ($payoutActivated && ! $fromItemFinalReject) {
   66              $landlordInsuranceCompanyWallet->decrement('balance', (float) $landlordWalletInvoice->amount);
   67          }
   68  
   69          DB::connection('tenant')->transaction(function () use ($walletInvoice, $tenantInsuranceCompanyWallet, $amount, $sourceBucket) {
   70              // activate pending balance for insurance company
   71              $tenantInsuranceCompanyWallet->decrement($sourceBucket, $amount);
   72              $tenantInsuranceCompanyWallet->increment('rejected_balance', $amount);
   73  
   74              // check pharmacy has wallet in case not create one
   75              $pharmacyWallet = $this->resolvePharmacyWallet($walletInvoice);
   76  
   77              // activate pending balance for pharmacy
   78              $pharmacyWallet->decrement($sourceBucket, $amount);
   79              $pharmacyWallet->increment('rejected_balance', $amount);
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 12

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php:208`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Minor** The return-cancellation branches can't run today, and this one changes an existing path untested
   
   `InvoiceReturnService::delete()` refuses to cancel a return on an insurance sale, so only the test helper `cancelReturnPastTheInsuranceGuard` reaches the `is_return_cancellation_reversal` branches here and at `:388`, `:472-474`. This line also now negates for a line rejected in review, which no test covers.
   
   Drop these branches and their test until cancelling an insurance return is built. Or keep them with a one-line comment saying they wait for that feature, and add a test for a line rejected in review.
2. **Ahmed Bakr:** Kept the branches, in `a77c60c07`: each of the three spots now carries the comment that cancelling a return on an insurance sale is refused today (`InvoiceReturnService::delete()`) and the branch waits for that feature.
   
   Test for the review-rejected case: `test_cancelling_the_return_of_a_line_rejected_in_review_puts_its_value_back_into_rejected` (R16). The 60 line is rejected in review (rejected 42), returned (rejected 0), then the return is cancelled through `cancelReturnPastTheInsuranceGuard` and rejected is back at 42 with pending untouched.

The code now:

`app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php` lines 193-223 at `4f6c76833b` (the thread's line may have moved since it was posted):
```
  193      }
  194  
  195      /**
  196       * A final-rejected line takes back the share booked when it was rejected; a line rejected in review takes back its own value. A cancelled return gives it back the other way.
  197       */
  198      private function rejectedReturnAmount(WalletInvoice $walletInvoice, ?InvoiceReturn $invoiceReturn): float
  199      {
  200          if (! $invoiceReturn?->invoiceItem?->rejected_from_insurance) {
  201              return 0.0;
  202          }
  203  
  204          $amount = $this->isFinalRejectedLine($invoiceReturn)
  205              ? $this->insuranceAmountCalculatorService->calculateReturnedFinalRejectedPharmacyShare($invoiceReturn)
  206              : $this->insuranceAmountCalculatorService->calculateReturnedPharmacyRxItemInsuranceAmount($invoiceReturn);
  207  
  208          // Cancelling a return on an insurance sale is refused today (InvoiceReturnService::delete()); this branch waits for that feature.
  209          return $walletInvoice->is_return_cancellation_reversal ? -$amount : $amount;
  210      }
  211  
  212      /**
  213       * Runs inside both transactions, so everything it writes on either side commits or rolls back together.
  214       *
  215       * @param  array{walletInvoice: WalletInvoice, pharmacy: Pharmacy, isClaim: bool, parentClaim: ?WalletInvoice, medicalInsuranceCompany: MedicalInsuranceCompany, landlordWallet: LandlordWallet, statement: InsuranceStatement, meta: array{invoice_number: int|string|null, claim_form: ?string, service_date: ?Carbon, collected_at: mixed}, payoutEligibleAt: Carbon, creditEligibility: CreditEligibility, pharmacyWallet: Wallet}  $sync
  216       * @return array{statementId: ?string, notifyMarketplace: bool, parentStatementId: ?string}
  217       *
  218       * @throws ParentWalletInvoiceNotSyncedException
  219       * @throws \Throwable
  220       */
  221      private function syncUnderClaimLock(array $sync): array
  222      {
  223          $walletInvoice = $sync['walletInvoice'];
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 13

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:249`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Major · TX** The "statement took money" check reads the statement without a lock, so a payment that commits during the reject is overwritten
   
   The check at line 168 and the lookup at 249 run under the claim lock but nothing locks the statement. Order of events: the reject reads the statement as ready for review; `RecordStatementPaymentService` locks that statement, records the payment, sets it PARTIALLY_COLLECTED and commits; the reject then commits and its recalculation job (line 125) runs unconditionally. A statement that just took money drops, for example from approved 120 to 45 after 120 was collected. Under READ COMMITTED the second read does not see the payment unless the row is locked.
   
   Lock the statements on the under-lock call only. The lock order (tenant claim, statement, wallet invoices) is the same direction as the payment and move paths, so it does not deadlock. Add a race test next to the existing ones: payment commits between the read and the reject's commit.
   
   ```suggestion
           $statements = $this->insuranceStatementService->findByIds($statementIds, ['id', 'status'], should_lock_for_update: true);
   ```
   
   `canFinalReject` (the screen check) should keep the unlocked read.
2. **Ahmed Bakr:** Fixed in `7c7f76dd5`. The check under the claim lock now reads the statements with `lockForUpdate`, so a payment that commits after the screen check either waits for the reject or is seen by it. There's no deadlock cycle: `RecordStatementPaymentService` locks only the statement, never the claim.
   
   Test: C15 in `InsuranceFinalRejectItemRaceConditionsTest`. A payment lands between the screen check and the locked read. The reject is refused, and the test asserts the statement query runs `for update`.

The code now:

`app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php` lines 234-264 at `4f6c76833b` (the thread's line may have moved since it was posted):
```
  234       * The insurance company return rows of the claim's sale, each with its return and the sale line it gives back.
  235       *
  236       * @return Collection<int, TenantWalletInvoice>
  237       */
  238      private function insuranceCompanyReturnRows(TenantWalletInvoice $tenantClaim): Collection
  239      {
  240          /** @var Invoice $sale */
  241          $sale = $tenantClaim->invoiceable;
  242  
  243          /** @var Collection<int, TenantWalletInvoice> $saleReturnRows */
  244          $saleReturnRows = $this->walletInvoicesService->findBy('invoiceable_id', $sale->itemReturns->modelKeys(), ['invoiceable.invoiceItem']);
  245  
  246          return $saleReturnRows
  247              ->where('external_type', WalletInvoicesExternalTypesEnum::INSURANCE_COMPANY->value)
  248              ->filter(fn (TenantWalletInvoice $returnRow): bool => $returnRow->invoiceable instanceof InvoiceReturn);
  249      }
  250  
  251      /**
  252       * Whether the statement holding the claim, or one holding any return row of the claim, already took money. The final reject rewrites the claim's amount and zeroes the line's
  253       * return rows, and under a sub-total limit it re-prices the other lines' return rows once the line leaves the cap, so any of those statements would stop matching the money
  254       * collected on it. lockForUpdate is only for the check under the claim lock. A statement payment locks only the statement (RecordStatementPaymentService), so the two never
  255       * wait on each other in a cycle.
  256       */
  257      private function statementTookMoney(WalletInvoice $landlordWalletInvoice, bool $lockForUpdate = false): bool
  258      {
  259          $statementIds = $this->walletInvoiceService->findBy('parent_wallet_invoice_id', $landlordWalletInvoice->id)
  260              ->pluck('insurance_statement_id')
  261              ->push($landlordWalletInvoice->insurance_statement_id)
  262              ->filter()
  263              ->unique()
  264              ->all();
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 14

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:219`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Major** A last-item final reject while a return of the sale has not synced yet leaves `rejected_balance` above 0 after everything is returned
   
   `lastItemPharmacyShare` values every tenant return row of the sale, synced or not, but the whole-claim reject moves only the claim row and the landlord-linked return rows. Example: one line, quantity 2 at 30, beneficiary copay 10. One unit is returned and its sync job has not run (queue backlog or retry). The reviewer final-rejects the line as the last item: the stored share counts the unsynced row (50) while the reject moves 50 from the claim row. When the row syncs it adds +5 to rejected, and returning the second unit takes back 25, so the sale ends fully returned with 5 left in the pharmacy's `rejected_balance`. With the return synced before the reject the same steps end at 0, so the result depends on the order. A copay-ceiling excess on the unsynced row gives the same residual. The item path is not affected.
   
   Refuse a last-item final reject under the claim lock while any INSURANCE_COMPANY return row of the sale has no landlord row yet (`payout_eligible_at` stays null until the sync's pharmacy side commits). Throw `IllegalInsuranceItemTransitionException`; the Livewire action already turns it into a refusal. Test: single line, beneficiary copay 10, return one unit without running the sync job, final-reject, assert the refusal; then run the sync, reject, return the rest and assert `assertNothingLeftRejected`. Every last-item test today syncs its returns first, so this order has no test.
2. **Ahmed Bakr:** Fixed in `53a160782`. A last-item final reject is refused while any insurance company return row of the sale has `payout_eligible_at` null, meaning its landlord sync hasn't committed yet. The reviewer can retry once it syncs.
   
   Test: S14. It holds the first return's sync, checks the refusal, then releases the sync, rejects, returns the rest and asserts nothing is left in `rejected_balance`.

The code now:

`app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php` lines 204-234 at `4f6c76833b` (the thread's line may have moved since it was posted):
```
  204          $share = $this->updateInsuranceInvoiceService->update(
  205              $landlordWalletInvoice,
  206              editSale: fn (): array => $this->insuranceWalletInvoiceService->updateInvoiceItemAndRecalculate($invoiceItemId, ['final_rejected' => true]),
  207              finalRejectedItemId: $invoiceItemId,
  208          );
  209  
  210          return ['claim' => $tenantClaim, 'share' => $share];
  211      }
  212  
  213      /**
  214       * What the claim's final reject books into rejected for this line, scaled to its whole quantity. The reject moves the claim row's pending and each return row's own pending
  215       * (RejectActivatedBalance runs once per row), so the units still sold are worth the claim's pending plus the pending of every insurance company return row of the sale, synced to
  216       * the landlord or not. That includes the rows of a line final-rejected earlier on the item path: the reject still moves them. Only this line's rows give the returned quantity.
  217       * Read before the claim is final-rejected and before the line is flagged.
  218       *
  219       * @param  Collection<int, TenantWalletInvoice>  $returnRows  the sale's insurance company return rows
  220       */
  221      private function lastItemPharmacyShare(TenantWalletInvoice $tenantClaim, InvoiceItem $item, Collection $returnRows): float
  222      {
  223          $soldShare = $this->insuranceAmountCalculatorService->calculatePendingInsuranceBalanceAmount($tenantClaim) + $this->insuranceAmountCalculatorService->calculateReturnRowsPending($returnRows);
  224  
  225          $returnedQuantity = $returnRows
  226              ->filter(fn (TenantWalletInvoice $returnRow): bool => $returnRow->invoiceable instanceof InvoiceReturn && $returnRow->invoiceable->invoice_item_id === $item->id)
  227              ->sum(fn (TenantWalletInvoice $returnRow): float => $this->insuranceAmountCalculatorService->calculateReturnedQuantity($returnRow));
  228  
  229          // The line is never fully returned here (handle() refuses that), so there is always a unit left to scale from
  230          return $this->insuranceAmountCalculatorService->scaleShareToWholeLine($soldShare, $item, (float) $returnedQuantity) ?? round($soldShare, 2);
  231      }
  232  
  233      /**
  234       * The insurance company return rows of the claim's sale, each with its return and the sale line it gives back.
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 15

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php:394`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Major** Returning a final-rejected line after its claim's statement took money still lowers the claim's `rejected_items_amount`
   
   Only the recalculation is guarded by `getUncollectedIds` (lines 113-117); this `decrement` is not. Example: the claim sits on statement S1, a line is item-final-rejected while S1 is open (`rejected_items_amount` = s, included in S1's rejected total), S1 is then collected, and the patient returns the line. The return syncs to the ongoing statement and the decrement lowers the claim row by s. S1 is skipped for recalculation, so it still shows rejected s while its rows sum to 0, and any later recalculation of S1 changes a collected statement's figures. The owner's rule is that a statement that took money keeps its figures. The pharmacy side (`rejected_balance`, wallets) is right to give the share back.
   
   Skip the landlord give-back when the claim's statement took money, using the same test as the recalculation. Which statement should carry the reversal (the ongoing one, as a post-collection adjustment) is a product question for the author to confirm with the PO. Test: item reject, collect S1, return the line; assert S1's rejected figure and the claim's `rejected_items_amount` are unchanged and the wallets give the pharmacy share back.
2. **Ahmed Bakr:** Fixed in `fcc361b3e`. When the claim's statement has taken money (partially collected or collected), returning a final-rejected line leaves the landlord claim's `rejected_items_amount` as that statement counted it. The pharmacy side still gets its share back.
   
   Test: R18. The wallets go back to rejected 0 and balance 42, while the landlord claim stays at amount 45 / rejected 75 and the statement still shows approved 45 / rejected 75.
   
   Where the landlord should book that reversal afterwards is a PO question. It's listed under open questions in the feature doc, next to the existing post-collection reversal marker (`resolvePostCollectionReversalFields`).

The code now:

`app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php` lines 379-409 at `4f6c76833b` (the thread's line may have moved since it was posted):
```
  379          // A line final-rejected after Final Approval is counted on its claim's own rejected figures too, so returning it takes its share back off both claims.
  380          // A line rejected during review has nothing on the claim rows.
  381          $invoiceReturn = $walletInvoice->invoiceable;
  382  
  383          // The pharmacy and landlord shares come from different formulas (a line can be worth 0 to the pharmacy and not to the landlord), so each side is given back on its own.
  384          if ($invoiceReturn instanceof InvoiceReturn && $this->isFinalRejectedLine($invoiceReturn)) {
  385              if ($sync['rejectedReturnAmount'] != 0) {
  386                  $lockedClaim->decrement('rejected_balance', $sync['rejectedReturnAmount']);
  387              }
  388  
  389              // When the line's share still sits in the claim's own amount, the return row offsets it, so rejected_items_amount has nothing to give back. A claim whose statement
  390              // took money keeps the rejected figure that statement counted; the pharmacy side above still gets its share back.
  391              $landlordShare = $this->finalRejectedShareStaysInClaim($invoiceReturn, $landlordParent) || $landlordParent->statement?->hasTakenMoney()
  392                  ? 0.0
  393                  : $this->insuranceAmountCalculatorService->calculateReturnedFinalRejectedLandlordShare($invoiceReturn);
  394  
  395              if ($landlordShare != 0) {
  396                  // Cancelling a return on an insurance sale is refused today (InvoiceReturnService::delete()); this branch waits for that feature.
  397                  $landlordParent->decrement('rejected_items_amount', $walletInvoice->is_return_cancellation_reversal ? -$landlordShare : $landlordShare);
  398                  $parentStatementId = $landlordParent->insurance_statement_id;
  399              }
  400          }
  401  
  402          $this->moveWallets($walletInvoice, $sync['pharmacyWallet'], $bucket, $amount);
  403  
  404          return ['notifyMarketplace' => $notifyMarketplace, 'parentStatementId' => $parentStatementId];
  405      }
  406  
  407      /**
  408       * Credit given at sale approves the claim outright on both sides; credit given at a later review leaves it pending.
  409       *
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

## What to answer

One JSON block and nothing after it. One entry per thread, with its `ref`:

```json
{"settlements": [
  {"ref": 1, "status": "fixed | not fixed | partly fixed | disputed",
   "reason": "one paragraph for the owner",
   "what_changed": "what the author changed (fixed, partly fixed), else empty",
   "missing": "what is still missing (not fixed, partly fixed), else empty",
   "why_it_matters": "why the missing part matters, one or two sentences (not fixed, partly fixed), else empty",
   "author_point": "the author's argument in one sentence (disputed), else empty",
   "holds": true,
   "answer": "the reply to the author (disputed): accept their point, or explain plainly why the concern stands"}
]}
```

`holds` is only for `disputed`; use null otherwise.

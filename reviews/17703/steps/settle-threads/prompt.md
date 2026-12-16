You are settling the open comment threads of a pull request that is being reviewed again. Each thread below raised a
problem in an earlier round. The author may have pushed a fix since, replied to the thread, or both. Your job is to
say, for every thread, whether the problem is now fixed, using the code at the PR's latest commit.

You may read anything in the worktree (the current directory) and run read-only git commands. You may not change any
file. The PR's latest commit is `dc6f4df0401e1d358fe2acd52324606f3ff18253`; read a file there with `git show dc6f4df0401e1d358fe2acd52324606f3ff18253:<path>` when the excerpt below is
not enough. Look for the problem itself, not only the line it was attached to: code moves, and a fix can sit in
another method or file.

## How to write (every sentence you write is read by the owner)

The owner usually has not read the code. Every line you write must make sense without looking anything up.

- Talk like a normal person. Plain words, full sentences. No filler ("delve", "crucial", "robust", "not just X but Y").
- Never use a bare reference. No chunk numbers, no internal stage or step names, no bare comment-thread ids, no
  labels the reader cannot look up. Rule codes from the repo's rules folder (like `TX3`) are fine: they can be looked up.
- Explain any name you make up, the first time you use it, in one plain sentence.
- Give full context for code: which class and method, what that class and method are responsible for, what the
  specific part does, and why it is wrong. Quote the line when that helps.
- Use the repo's own domain words (from its glossary, CONTEXT.md and code), never a generic synonym.
- When money is involved, give a worked example with real numbers.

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

PR 17174: feat(insurance) [17703] |  final reject an item after final approval (STG) (pivot/stg/17703-final-reject-item-after-final-approval into staging, by Ahmed Bakr)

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

`app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php` lines 130-160 at `dc6f4df040` (the thread's line may have moved since it was posted):
```
  130  
  131              foreach ($this->insuranceStatementService->getUncollectedIds($returnStatementIds) as $statementId) {
  132                  $landlordConnection->afterCommit(fn (): PendingDispatch => RecalculateInsuranceStatementTotalsJob::dispatch($statementId));
  133              }
  134  
  135              if ($outcome['share']['paid_out'] && $outcome['share']['pharmacy_share'] !== 0.0) {
  136                  event(new InsuranceItemFinalRejectedFromBalance($outcome['claim'], $outcome['share']['pharmacy_share']));
  137              }
  138          });
  139      }
  140  
  141      /**
  142       * Runs inside both transactions with the pharmacy's copy of the claim locked first, the same order as the other money actions on a claim. share is null when the item was the last
  143       * approved one and the whole claim was final-rejected.
  144       *
  145       * @return array{claim: TenantWalletInvoice, share: array{pharmacy_share: float, landlord_share: float, paid_out: bool, return_statement_ids: list<string>}|null}
  146       */
  147      private function finalRejectUnderClaimLock(WalletInvoice $landlordWalletInvoice, string $invoiceItemId, string $reason): array
  148      {
  149          /** @var TenantWalletInvoice $tenantClaim */
  150          $tenantClaim = $this->walletInvoicesService->findById($landlordWalletInvoice->tenant_wallet_invoice_id, withRelation: [
  151              'wallet' => fn (BelongsTo $wallet): BelongsTo => $wallet->withoutGlobalScope(BelongsToPharmacyScope::class),
  152              'pharmacy' => fn (BelongsTo $pharmacy): BelongsTo => $pharmacy->withoutGlobalScope(SoftDeletingScope::class),
  153              'pharmacy.wallet' => fn (MorphOne $wallet): MorphOne => $wallet->withoutGlobalScope(BelongsToPharmacyScope::class),
  154          ], should_lock_for_update: true);
  155  
  156          if ((int) $tenantClaim->insurance_approval_status !== InsuranceWalletInvoiceStatusEnum::FINAL_APPROVAL->value) {
  157              throw IllegalInsuranceApprovalTransitionException::forTransition($tenantClaim->id, $tenantClaim->insurance_approval_status, InsuranceWalletInvoiceStatusEnum::FINAL_REJECTED);
  158          }
  159  
  160          $item = $this->invoiceItemsService->findOfInvoice($tenantClaim->invoiceable_id, $invoiceItemId) ?? throw (new ModelNotFoundException)->setModel(InvoiceItem::class, [$invoiceItemId]);
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 2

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

The code now:

`app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php` lines 194-224 at `dc6f4df040` (the thread's line may have moved since it was posted):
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

### Thread ref 3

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

`app/Models/Tenant/Invoice.php` lines 242-272 at `dc6f4df040` (the thread's line may have moved since it was posted):
```
  242      {
  243          return $this->isInsurance() && ! $this->isInsurancePos();
  244      }
  245  
  246      public function isOrderSource(): bool
  247      {
  248          return ! is_null($this->order_source_id);
  249      }
  250  
  251      /**
  252       * Whether every line the insurance company still covers came back in full. Rejected lines are skipped, and a line with no catalog product to convert its units counts as not returned, so it
  253       * keeps the claim open instead of slipping through. Needs the lines loaded with their returns and their catalog product.
  254       *
  255       * @param  list<string>  $itemIdsWithSaleLine  the lines the landlord claim still holds a sale line for
  256       */
  257      public function areInsuredItemsFullyReturned(array $itemIdsWithSaleLine): bool
  258      {
  259          // A final-rejected line counts only while its share still sits in the claim, which is while the landlord claim keeps its sale line (the whole claim was final-rejected). An
  260          // item-path final reject drops that line and moves the share out, so it no longer counts; a line rejected in review never was insured.
  261          $insuredItems = $this->items->reject(fn (InvoiceItem $item): bool => (bool) $item->rejected_from_insurance
  262              && ((int) $item->insurance_item_status !== InsuranceItemStatusEnum::FINAL_REJECTED->value || ! in_array((string) $item->id, $itemIdsWithSaleLine, true)));
  263  
  264          return $insuredItems->isNotEmpty() && $insuredItems->every(fn (InvoiceItem $item): bool => $item->item !== null && $item->isFullyReturned());
  265      }
  266  
  267      protected static function booted()
  268      {
  269          static::creating(function ($invoice) {
  270              if (empty($invoice->rx_created_at)) {
  271                  $invoice->rx_created_at = $invoice->created_at ?? now();
  272              }
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 4

Posted by rami.amro.ahmed (a person on the team), on `resources/views/rx-credit-insurance-invoices/index.blade.php:265`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Minor · SEC** The final-reject history row puts the POS item name into HTML unescaped
   
   The FINAL_REJECT_ITEM row carries `meta.item_name`, the line's name as typed at the POS, and the modal inserts it with `.html()`. A line named with markup runs script in the pharmacy owner's session when they open the claim's history. The reason beside it is already escaped.
   
   ```suggestion
                                    <span class="ms-2 fw-bold">"${escapeHtml(m.item_name)}"</span></li>`;
   ```
2. **Ahmed Bakr:** Fixed in `cb0188e3c`, the item name now goes through `escapeHtml()` like the reason beside it.

The code now:

`resources/views/rx-credit-insurance-invoices/index.blade.php` lines 250-280 at `dc6f4df040` (the thread's line may have moved since it was posted):
```
  250                                  `).join('')}
  251                              </ul>
  252                          </div>
  253                      `;
  254                                  }
  255  
  256                                  // 🔄 Meta fields (Changes)
  257                                  const m = action.meta;
  258                                  if (m && !m.reasons) {
  259                                      html += `<div class="mt-3">
  260                          <strong class="text-primary fs-5">🔄 @lang('app.audits.changes'):</strong>
  261                          <ul class="mb-0 list-unstyled fs-6" style="margin-top: 20px;">`;
  262  
  263                                      if (m.item_name)
  264                                          html += `<li class="mb-2"><span class="badge bg-dark">@lang('app.products.title')</span>
  265                                   <span class="ms-2 fw-bold">"${escapeHtml(m.item_name)}"</span></li>`;
  266  
  267                                      if (m.old_category || m.new_category)
  268                                          html += `<li class="mb-2"><span class="badge bg-dark">@lang('app.categories.title')</span>
  269                                   <span class="ms-2">"${m.old_category?.en ?? '-'}"</span>
  270                                   <span class="mx-2">➡️</span>
  271                                   <span class="text-success fw-bold">"${m.new_category?.en ?? '-'}"</span></li>`;
  272  
  273                                      if (m.old_price || m.new_price)
  274                                          html += `<li class="mb-2"><span class="badge bg-dark">@lang('app.pos.price')</span>
  275                                   <span class="ms-2">"${m.old_price ?? '-'}"</span>
  276                                   <span class="mx-2">➡️</span>
  277                                   <span class="text-success fw-bold">"${m.new_price ?? '-'}"</span></li>`;
  278  
  279                                      if (m.contracted_category_id)
  280                                          html += `<li class="mb-2"><span class="badge bg-dark">@lang('app.contracted_categories.title')</span>
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 5

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php:184`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Major** Under a sub-total cap, other lines' landlord return rows keep their old amount after an item final reject
   
   The pharmacy side re-prices the other lines' return rows (F3), but the landlord rows are skipped here, and `:222` books only the claim drop plus the rejected line's own rows. The test at `:1212` (A15) asserts the pharmacy wallets only. In that case (limit 80, X 60×1, Y 40×2, one Y returned, X final-rejected) the landlord share comes out 0 and the statement shows approved 60 / rejected 0. It should be 30 / 30. After Y's last unit returns, the landlord still holds 30 on a sale with nothing left sold.
   
   Also in `:222`, `:234-241`.
   
   Collect the other lines' landlord return rows here (with their tenant return id). In `moveFinalRejectedItemShare`, re-price each with `calculateLandLordRxInsuranceAmount`, add the change to `$landlordShare` at `:222`, update the row, and queue its statement. Extend test `:1212` with the landlord claim, Y's row (−30) and the statement (approved 30, rejected 30).
2. **Ahmed Bakr:** Fixed in `d259324ef`. Before the reject, `bookedBeforeItemFinalReject()` collects the other lines' landlord return rows (skipping lines rejected earlier, whose rows no longer follow the sync formula). After it, each one is re-priced with `calculateLandLordRxInsuranceAmount`, written when it changed, and its statement recalculated. The change goes into the landlord share. The share arithmetic now lives in `InsuranceAmountCalculatorService` (`calculateFinalRejectedItemPharmacyShare`, `calculateFinalRejectedItemLandlordShare`, `calculateReturnRowsLandlordAmounts`).
   
   Test: A15 `test_final_rejecting_an_item_under_a_sub_total_limit_after_another_line_came_back_in_part_leaves_nothing_stranded_in_pending` now also asserts the landlord side: Y's return row −30, claim 60 with `rejected_items_amount` 30, statement approved 30 / rejected 30, and approved 0 / rejected 30 after Y's last unit comes back.

The code now:

`app/Services/Landlord/BusinessServices/UpdateInsuranceInvoiceService.php` lines 169-199 at `dc6f4df040` (the thread's line may have moved since it was posted):
```
  169  
  170          $tenantReturns = [];
  171          $returnsLandlord = 0.0;
  172          $returnedQuantity = 0.0;
  173          $landlordReturns = [];
  174          $otherLandlordReturns = [];
  175  
  176          foreach ($landlordWalletInvoice->linkedReturns()->get() as $landlordReturn) {
  177              $tenantReturn = $this->loadTenantClaim($landlordReturn->tenant_wallet_invoice_id);
  178  
  179              if (! $tenantReturn || ! $tenantReturn->invoiceable instanceof InvoiceReturn) {
  180                  continue;
  181              }
  182  
  183              $tenantReturns[] = $tenantReturn;
  184  
  185              if ($tenantReturn->invoiceable->invoice_item_id !== $invoiceItemId) {
  186                  // A line rejected earlier keeps its landlord rows as they are: their amount is no longer what the sync formula gives
  187                  if (! $tenantReturn->invoiceable->invoiceItem?->rejected_from_insurance) {
  188                      $otherLandlordReturns[] = ['landlord_return' => $landlordReturn, 'tenant_return_id' => (string) $tenantReturn->id];
  189                  }
  190  
  191                  continue;
  192              }
  193  
  194              $returnsLandlord += (float) $landlordReturn->amount;
  195              $returnedQuantity += $this->insuranceAmountCalculatorService->calculateReturnedQuantity($tenantReturn);
  196              $landlordReturns[] = $landlordReturn;
  197          }
  198  
  199          $tenantClaim = $this->loadTenantClaim($landlordWalletInvoice->tenant_wallet_invoice_id)
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 6

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php:728`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Major** Final-rejecting one item re-prices every other approved line at today's RX commission rate
   
   On the final-reject path this call re-runs `calculateItemValues` on every remaining line. It reads `rx_commission_rate` from the current contract (`:932`). Only the pharmacy rate is pinned at sale (`bookedOrCurrentRate`). For claims sold before `2026_11_04_100100_reset_insurance_company_rx_commission_to_landlord_values`, rejecting A rewrites B's `rx_insurance_commission`, `wac` and `insurance_profit`. The landlord `amount` moves, and the difference lands in A's landlord share, `rejected_items_amount` and `final_rejected_landlord_share`, so a later return of A takes back the wrong amount. If B's category has since left the contract, `calculateItemValues` throws (`:908-911`), and no item on that claim can be final-rejected.
   
   On the final-reject path, re-price only the lines whose `capped_amount` changed. For example, add `bool $onlyLinesWhoseCapChanged` to `recalculateInvoiceItemsInsurance`, skip lines whose cap is unchanged, and pass `(bool) ($input['final_rejected'] ?? false)` here. Add a test that changes B's category RX rate between sale and reject, then asserts B's commission, the landlord `amount` and `rejected_items_amount`.
2. **Ahmed Bakr:** Fixed in `da6401ab5`. On the final-reject path `recalculateInvoiceItemsInsurance()` now re-prices only the lines whose capped amount changed, so a line whose cap didn't move keeps its stored `rx_insurance_commission`, `wac` and `insurance_profit`. A sub-total-cap claim still re-prices the lines the cap moved.
   
   Test: `test_final_rejecting_an_item_after_the_rx_commission_rate_changed_keeps_the_other_lines_priced_as_sold` (A16): RX rate raised from 5 to 15 after the sale, the 60 line keeps its commission, wac and profit, landlord 45 / 75, `final_rejected_landlord_share` 75.

The code now:

`app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php` lines 713-743 at `dc6f4df040` (the thread's line may have moved since it was posted):
```
  713                  'contractedCategory' => fn ($q) => $q->withoutGlobalScopes(),
  714              ])
  715              ->findOrFail($invoiceItemId);
  716  
  717          $invoice = $invoiceItem->invoice;
  718  
  719          $insuranceCompany = $invoice->insuranceCompany;
  720  
  721          // The item-level category change stays item-scoped: the landlord product × category
  722          // pivot (`contracted_category_product`) is global contract data shared by every tenant,
  723          // so an invoice item edit must never rewrite it.
  724  
  725          // 🔥 IMPORTANT: A change to one item can affect the global sub_total and therefore
  726          // the global capping logic, which may land on a totally different item.
  727          // We MUST recalculate all items.
  728          // A final reject keeps the other lines priced as sold: only a line whose capped part moved is re-priced, so today's RX commission rate never rewrites a line it does not touch
  729          $this->recalculateInvoiceItemsInsurance($invoice->id, onlyLinesWhoseCapChanged: (bool) ($input['final_rejected'] ?? false));
  730  
  731          $invoiceItem->fresh(['invoice']);
  732  
  733          $invoice = $invoiceItem->invoice;
  734  
  735          // 6️⃣ Return totals by reading directly from DB (already persisted by recalculateInvoiceItemsInsurance).
  736          // DO NOT call calculateCommission() here — it would loop all items and overwrite the correct
  737          // per-item copay/commission values with stale in-memory data (wrong capped_amount).
  738          $totals = InvoiceItem::query()
  739              ->withoutGlobalScopes()
  740              ->where('invoice_id', $invoice->id)
  741              ->where('rejected_from_insurance', false)
  742              ->selectRaw('
  743                  SUM(insurance_co_payment) as total_co_payment,
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 7

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php:111`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Major** An item final reject can change a statement that already took money
   
   The line's return rows are set to 0 on whatever statement they sit on. This block then recalculates only the uncollected ones, while `:107` recalculates the claim's own statement even when it is COLLECTED or PARTIALLY_COLLECTED. A collected statement either changes at once (the claim's own) or keeps stale totals until some unrelated `RecalculateInsuranceStatementTotalsJob` silently moves it. Either way, money already collected no longer matches the statement.
   
   Refuse the item final reject while the claim's statement, or the statement of any of the line's return rows, is PARTIALLY_COLLECTED or COLLECTED. Do it in `canFinalReject` (to hide the button) and again under the claim lock in `finalRejectUnderClaimLock`. This is the follow-up the PR description defers, and it belongs in this PR. Add a test per status.
2. **Ahmed Bakr:** Fixed in `c95a2a93e`. The item final reject is refused when the claim's statement, or a statement holding one of the line's return rows, is PARTIALLY_COLLECTED or COLLECTED. The check is `statementTookMoney()`, using the new `InsuranceStatement::hasTakenMoney()` (built on `InsuranceStatementStatus::moneyTakenValues()`). It runs in `canFinalReject()`, so the API and screen refuse it, again under the claim lock in case the statement was paid while the screen was open, and the review screen hides the button for those lines.
   
   Tests, each for PARTIALLY_COLLECTED and COLLECTED: `test_final_rejecting_an_item_is_refused_once_the_claims_statement_took_money` (S11, the claim's statement) and `test_final_rejecting_a_line_is_refused_once_the_statement_holding_its_return_took_money` (S12, a later statement holding the return). Both check: no button, 403, nothing recorded, the line still approved, the return row unchanged.

The code now:

`app/Services/Landlord/BusinessServices/InsuranceInvoices/FinalRejectInsuranceItemService.php` lines 96-126 at `dc6f4df040` (the thread's line may have moved since it was posted):
```
   96      /**
   97       * @throws IllegalInsuranceItemTransitionException when the item was rejected, returned or final-rejected by someone else in the meantime
   98       * @throws IllegalInsuranceApprovalTransitionException when the claim is no longer at Final Approval
   99       * @throws WalletInvoiceNotReviewableException when the item was the last one and the landlord and the pharmacy hold different statuses for the claim
  100       */
  101      public function handle(WalletInvoice $landlordWalletInvoice, string $invoiceItemId, string $reason): void
  102      {
  103          $this->inClaimsPharmacy($landlordWalletInvoice, function () use ($landlordWalletInvoice, $invoiceItemId, $reason): void {
  104              $tenantConnection = DB::connection('tenant');
  105              $landlordConnection = DB::connection('landlord');
  106  
  107              // Applies only to the next transaction on each connection. Changing it while a transaction is already open fails, which is the case in tests and for callers already inside one.
  108              if ($tenantConnection->transactionLevel() === 0) {
  109                  $tenantConnection->statement('SET TRANSACTION ISOLATION LEVEL READ COMMITTED');
  110              }
  111  
  112              if ($landlordConnection->transactionLevel() === 0) {
  113                  $landlordConnection->statement('SET TRANSACTION ISOLATION LEVEL READ COMMITTED');
  114              }
  115  
  116              $outcome = $tenantConnection->transaction(fn (): array => $landlordConnection->transaction(fn (): array => $this->finalRejectUnderClaimLock($landlordWalletInvoice, $invoiceItemId, $reason)));
  117  
  118              // The last item went through the whole-claim final reject, which already queued its own statement totals and told the Marketplace
  119              if ($outcome['share'] === null) {
  120                  return;
  121              }
  122  
  123              // Built only once nothing can roll back, so a rolled-back action never keeps the job's unique lock
  124              if ($landlordWalletInvoice->insurance_statement_id) {
  125                  $landlordConnection->afterCommit(fn (): PendingDispatch => RecalculateInsuranceStatementTotalsJob::dispatch($landlordWalletInvoice->insurance_statement_id));
  126              }
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 8

Posted by rami.amro.ahmed (a person on the team), on `app/Listeners/Tenants/Wallet/RejectActivatedBalance.php:64`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Major** Should the landlord wallet `balance` stay unchanged when an item final reject happens after payout?
   
   The classic whole-claim final reject after payout decrements the landlord insurance-company wallet `balance` by the claim amount. The item path, and the last-item whole-claim reject it triggers, never do (`! $fromItemFinalReject`). So two routes to the same FINAL_REJECTED, paid-out claim leave this column different. The only support is feature-doc decision 6, which this PR adds.
   
   Please confirm decision 6 with the PO. If it stands, put the reason in the doc and a test that pins the column. If not, decrement `balance` by the moved landlord share on both item paths.
2. **Ahmed Bakr:** Decision 6 stays as the doc has it: the item path leaves the landlord insurance company wallet `balance` alone. That column is legacy. Sync, final approval and payout never raise it, so decrementing it on the item path would only push it below 0. The money that matters sits on the claim, the statement and the pharmacy wallets, and the item path moves all of those.
   
   Pinned in `474e85f22`: `test_final_rejecting_the_last_approved_item_after_payout_leaves_the_landlord_insurance_company_wallet_alone` now asserts the landlord insurance company wallet balance is still 0 after sync, final approval and payout, before the item final reject, and the same test asserts it stays 0 after.

The code now:

`app/Listeners/Tenants/Wallet/RejectActivatedBalance.php` lines 49-79 at `dc6f4df040` (the thread's line may have moved since it was posted):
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

### Thread ref 9

Posted by rami.amro.ahmed (a person on the team), on `app/Http/Resources/Landlord/Api/V1/WalletInvoiceDetailsResource.php:81`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Minor** The landlord review API doesn't say a line was final-rejected
   
   The review details now carry `final_rejected` and the landlord screen shows the badge, but this resource still sends only `rejected`. An API client sees a final-rejected line as a plain rejection.
   
   Add `'final_rejected' => $item['final_rejected'],` next to `rejected`, and assert it in `WalletInvoiceReviewApiTest`.
2. **Ahmed Bakr:** Fixed in `714119be7`, `final_rejected` now goes next to `rejected`.
   
   Test: `test_claim_details_tell_a_final_rejected_line_apart_from_a_plain_rejection` in `WalletInvoiceReviewApiTest` asserts `final_rejected` true on the final-rejected line and false on the others.

The code now:

`app/Http/Resources/Landlord/Api/V1/WalletInvoiceDetailsResource.php` lines 66-96 at `dc6f4df040` (the thread's line may have moved since it was posted):
```
   66              'insurance_contribution' => $details->insuranceContribution,
   67              'insurance_co_payment' => $details->insuranceCoPayment,
   68              'insurance_sub_total_limit' => $details->insuranceSubTotalLimit,
   69              'rx_created_at' => $details->rxCreatedAt,
   70              'fully_returned' => $details->fullyReturned,
   71              'fully_rejected' => $details->fullyRejected,
   72              'items' => array_values(array_map(fn (array $item): array => [
   73                  'id' => $item['id'],
   74                  'name' => $item['name'],
   75                  'unit' => $item['unit'],
   76                  'rx_unit' => $item['rx_unit'],
   77                  'quantity' => $item['quantity'],
   78                  'rx_quantity' => $item['rx_quantity'],
   79                  'total_price' => $item['total_price'],
   80                  'contracted_category_id' => $item['contracted_category_id'],
   81                  'rejected' => $item['rejected'],
   82                  'final_rejected' => $item['final_rejected'],
   83                  'fully_returned' => $item['fully_returned'],
   84              ], $details->items)),
   85              'attachments' => $details->attachments,
   86          ];
   87      }
   88  
   89      /**
   90       * @return array<string, mixed>
   91       */
   92      private function action(WalletInvoiceAction $action): array
   93      {
   94          $type = LandlordInsuranceInvoiceActions::tryFrom((int) $action->action);
   95  
   96          return [
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 10

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php:208`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Minor** The return-cancellation branches can't run today, and this one changes an existing path untested
   
   `InvoiceReturnService::delete()` refuses to cancel a return on an insurance sale, so only the test helper `cancelReturnPastTheInsuranceGuard` reaches the `is_return_cancellation_reversal` branches here and at `:388`, `:472-474`. This line also now negates for a line rejected in review, which no test covers.
   
   Drop these branches and their test until cancelling an insurance return is built. Or keep them with a one-line comment saying they wait for that feature, and add a test for a line rejected in review.
2. **Ahmed Bakr:** Kept the branches, in `a77c60c07`: each of the three spots now carries the comment that cancelling a return on an insurance sale is refused today (`InvoiceReturnService::delete()`) and the branch waits for that feature.
   
   Test for the review-rejected case: `test_cancelling_the_return_of_a_line_rejected_in_review_puts_its_value_back_into_rejected` (R16). The 60 line is rejected in review (rejected 42), returned (rejected 0), then the return is cancelled through `cancelReturnPastTheInsuranceGuard` and rejected is back at 42 with pending untouched.

The code now:

`app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php` lines 193-223 at `dc6f4df040` (the thread's line may have moved since it was posted):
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
  215       * @param  array{walletInvoice: WalletInvoice, pharmacy: Pharmacy, isClaim: bool, parentClaim: ?WalletInvoice, medicalInsuranceCompany: MedicalInsuranceCompany, landlordWallet: LandlordWallet, statement: InsuranceStatement, meta: array{invoice_number: ?string, claim_form: ?string, service_date: ?Carbon, collected_at: mixed}, payoutEligibleAt: Carbon, creditEligibility: CreditEligibility, pharmacyWallet: Wallet}  $sync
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

### Thread ref 11

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php:382`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Minor** The landlord `rejected_items_amount` give-back is gated on the pharmacy share
   
   When a final-rejected line's pharmacy share for the return is 0 but its landlord share is not, this whole block is skipped. `rejected_items_amount` and the statement keep a rejected amount for goods that came back. The two shares come from different formulas, so one being 0 doesn't make the other 0.
   
   Keep the `rejected_balance` decrement under this check, and gate the `rejected_items_amount` work on `calculateReturnedFinalRejectedLandlordShare(...) != 0`.
2. **Ahmed Bakr:** Fixed in `d98229d50`, as you suggested: `rejected_balance` gives back under `rejectedReturnAmount != 0`, and `rejected_items_amount` plus the statement under the landlord share `!= 0`, each on its own.
   
   This can happen today: the insurance company's pharmacy commission and copay can each go up to 100% (`InsuranceCompanyRequest.php:41`), so a line can be worth 0 to the pharmacy and not to the landlord.
   
   Test: `test_returning_a_final_rejected_item_worth_nothing_to_the_pharmacy_still_gives_back_its_landlord_share` (R17): copay 90%, lines 60 and 100, the 100 line final-rejected. The pharmacy wallets stay at 0, the landlord claim holds 3 with `rejected_items_amount` 5. After the return `rejected_items_amount` is 0 and the statement shows approved 3 / rejected 0.

The code now:

`app/Services/Tenant/BusinessServices/Insurance/SyncInsuranceWalletInvoiceToLandlordService.php` lines 367-397 at `dc6f4df040` (the thread's line may have moved since it was posted):
```
  367              default:
  368                  throw new IllegalInsuranceApprovalTransitionException(sprintf('Cannot reverse return WalletInvoice #%s: parent invoice has unsupported approval status %s.', $walletInvoice->id, $parentStatus));
  369          }
  370  
  371          // This return may be the one that finally offsets its claim in full. The check runs under the claim's lock and commits together with the return, so no return is missed.
  372          $this->landlordWalletInvoiceService->markFullyReturnedIfOffset($landlordParent);
  373  
  374          // The remaining wallet moves come last, still inside both transactions, so a failure before the commits undoes the whole sync.
  375          if ($sync['rejectedReturnAmount'] != 0) {
  376              $this->moveWallets($walletInvoice, $sync['pharmacyWallet'], 'rejected_balance', -$sync['rejectedReturnAmount']);
  377          }
  378  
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
  389              // When the line's share still sits in the claim's own amount, the return row offsets it, so rejected_items_amount has nothing to give back.
  390              $landlordShare = $this->finalRejectedShareStaysInClaim($invoiceReturn, $landlordParent)
  391                  ? 0.0
  392                  : $this->insuranceAmountCalculatorService->calculateReturnedFinalRejectedLandlordShare($invoiceReturn);
  393  
  394              if ($landlordShare != 0) {
  395                  // Cancelling a return on an insurance sale is refused today (InvoiceReturnService::delete()); this branch waits for that feature.
  396                  $landlordParent->decrement('rejected_items_amount', $walletInvoice->is_return_cancellation_reversal ? -$landlordShare : $landlordShare);
  397                  $parentStatementId = $landlordParent->insurance_statement_id;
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

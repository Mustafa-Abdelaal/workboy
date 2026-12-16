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

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php:428`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Major** The F27 fix only reaches claims priced after this deploy: `contracted_rx_commission_rate` is added nullable with no backfill, so every claim open today falls back to today's RX rate.
   
   Who gets hurt: the landlord. An item final reject on a sub-total-limit claim re-prices any other line whose capped part moves, and a line with a NULL stored rate takes today's rate, so a rate change since the sale lands in the rejected line's landlord share. Those are the claims F27 was about (sold before the 2026_11_04_100100 RX rate reset, still at Final Approval). Example: limit 80, lines 60 and 2x40, sold at RX 5%, rate later 15%: rejecting the 60 line books 52 instead of 60, so 8 goes into its `final_rejected_landlord_share`. The capping sort at :821 also uses today's rate for NULL lines. The test for this (A17) creates its claim after the column exists, so it never meets a NULL line.
   
   Fix: backfill the column once for lines of claims that can still be item-rejected (template-linked, Final Approval), skipping lines with no base. The sold rate can be derived from the stored commission: with `base = price*qty - capped_amount`, modes 1 and 3 give `rx_insurance_commission*100/base`, mode 2 divides that by `1 - insurance_co_payment/100`, and cash gives `100 - rx_insurance_co_payment*100/base`. Or derive it in `rxRate()` when the stored rate is NULL. Then add A17 with the column nulled. If neither is wanted, record the limit in the feature doc as an accepted one.
2. **Ahmed Bakr:** Fixed in `74c5ec7a6` with a backfill.
   
   The new migration `2026_12_14_100000_backfill_contracted_rx_commission_rate_on_final_approval_invoice_items` fills `contracted_rx_commission_rate` where it is NULL on lines of Final Approval claims of a template-linked company. It writes only NULLs, in chunks of 500, so a re-run is safe.
   
   The rate comes from `InsuranceWalletInvoiceService::soldRxRate()`. To avoid a second copy of the formulas, it doesn't invert them per mode. It prices the line through the engine at an RX rate of 0% and of 100%, at the line's stored base, cap and booked pharmacy rate. The line's RX money is a straight line in the rate in every mode, cash and reverse-on-company included, so the stored `rx_insurance_commission - rx_insurance_co_payment` placed between those two results gives the sold rate. A line it can't read stays NULL and takes the current rate: no booked pharmacy rate, rejected from insurance, a base of 0, or a 100% copay.
   
   Tested: A17 with the column cleared and the backfill run gets 5% back on both lines, and after the rate goes to 15% the item final reject keeps the landlord claim at 60 and the rejected line's share at 0. A claim not yet at Final Approval stays empty. The test lives in `tests/Tenant/Migrations/PendingCleanup` and was run locally but not pushed, as DB31 asks for a one-off backfill. Decision 8 in the feature doc records the backfill.

The code now:

`app/Services/Tenant/BusinessServices/WalletInvoice/InsuranceWalletInvoiceService.php` lines 413-443 at `4f6c76833b` (the thread's line may have moved since it was posted):
```
  413          return $this->insuranceCommissionCalculator->resolvePercentage(
  414              $landlordCategoryId,
  415              $companyContractRate,
  416              companyHasLocalOverrides: $insuranceCompany->hasLocalOverrides(),
  417              companyIsSyncedFromLandlord: $insuranceCompany->is_synced_from_landlord,
  418              itemName: $invoiceItem->name ?? 'Unknown Item',
  419              categoryName: $categoryName,
  420          )->amount();
  421      }
  422  
  423      /**
  424       * The insurance company's RX commission rate to price the item at. Every recalculation takes the current rate, so a corrected rate reaches the claim. Only an item final reject
  425       * keeps the rate the line was last priced at: it re-prices the other lines only because their capped part moved, and a rate change since then is not a rejection. A line priced
  426       * before the rate was kept has none and takes the current rate.
  427       */
  428      private function rxRate(InvoiceItem $invoiceItem, float $currentRate, bool $keepPricedRxRate): float
  429      {
  430          return $keepPricedRxRate && ! is_null($invoiceItem->contracted_rx_commission_rate) ? (float) $invoiceItem->contracted_rx_commission_rate : $currentRate;
  431      }
  432  
  433      /**
  434       * The RX commission rate a line priced before the rate was kept was sold at. The line's RX money moves in a straight line with the rate in every mode, so pricing it at 0% and
  435       * 100% and placing its stored money between the two gives the rate back. Null when the line has nothing to read it from.
  436       */
  437      public function soldRxRate(InvoiceItem $invoiceItem): ?float
  438      {
  439          $invoice = $invoiceItem->invoice;
  440          $insuranceCompany = $invoice->insuranceCompany;
  441          $baseAmount = ((float) $invoiceItem->price * (float) $invoiceItem->quantity) - (float) ($invoiceItem->capped_amount ?? 0);
  442  
  443          // The pharmacy rate is part of some copays, so a line with no booked pharmacy rate cannot be read back
```

The commit the thread was posted on is not known here, so there is no diff since then; compare with the code above.

### Thread ref 2

Posted by rami.amro.ahmed (a person on the team), on `app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php:110`.

Comments, oldest first:

1. **rami.amro.ahmed:** **Major** A last-item final reject recalculates only the claim's own statement, so a return row on a later statement keeps counting and that statement's totals go stale.
   
   Who gets hurt: the accountant and the insurer's statement. The whole-claim reject flips every landlord return row to FINAL_REJECTED, but `approveAndSync` dispatches the totals job only for the claim's statement. The item path handles this at `FinalRejectInsuranceItemService.php:130-134`; the last-item path skips it. Example: one line 2x30, landlord claim 60 on S1; next month one unit is returned, a -30 return row on S2 (ongoing, unpaid). Final-rejecting the line is the last item, so the claim is rejected: S1 recalculates to approved 0 / rejected 60, S2 keeps counting -30 in approved and misses -30 in rejected until its next recalculation, so if S2 is submitted first it is 30 short. No wallet money is stranded. The F26 check only refuses statements that took money, so this is reachable on a normal path. The classic whole-claim reject has the same gap; this PR adds a second way into it.
   
   Fix: have `approveAndSyncUnderClaimLock` also return the return rows' `insurance_statement_id`s, and in `approveAndSync` dispatch the job for the uncollected ones, as `FinalRejectInsuranceItemService` does for the item path. Add a test: a last-item reject with a return row on a second statement, asserting both statements' balances.
2. **Ahmed Bakr:** Fixed in `69f09a6b6`. `approveAndSyncUnderClaimLock` now returns the claim's statement and the statements its return rows sit on. `approveAndSync` dispatches the totals job for the claim's statement as before, and for each return statement that hasn't taken money (`InsuranceStatementService::getUncollectedIds`), after commit, the same way the item path does.
   
   Test: `test_final_rejecting_the_last_item_whose_return_sits_on_a_later_statement_recalculates_that_statement_too` covers one line of 2 units of 60 and a 1-unit return on the next month's statement, then the last-item final reject. The claim's statement ends at approved 0 / rejected 90, and the later statement at approved 0 / pending 0 / rejected -45. It passes (69 assertions); `db4d22ab4` fixes its setup so the expected wallet figures follow the return made before approval.

The code now:

`app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php` lines 95-125 at `4f6c76833b` (the thread's line may have moved since it was posted):
```
   95                  if ($landlordConnection->transactionLevel() === 0) {
   96                      $landlordConnection->statement('SET TRANSACTION ISOLATION LEVEL READ COMMITTED');
   97                  }
   98  
   99                  return $tenantConnection->transaction(fn (): array => $landlordConnection->transaction(fn (): array => $this->approveAndSyncUnderClaimLock($walletInvoice, $approvalStatus, $action, $notes, $fromItemFinalReject)));
  100              });
  101          } finally {
  102              // The switch back to the caller's pharmacy only happens when the work succeeds, so a refused action would otherwise leave this pharmacy current for the rest of the request.
  103              if ($originalTenant) {
  104                  $originalTenant->makeCurrent();
  105              } else {
  106                  Tenant::forgetCurrent();
  107              }
  108          }
  109  
  110          // Built only once nothing can roll back: the job's unique lock is taken when the dispatch is built, and a rolled-back action would keep it and drop every later recalculation of
  111          // this statement for ten minutes. A caller still inside its own transaction gets the job when that transaction commits.
  112          if ($statementIds['claim']) {
  113              DB::connection('landlord')->afterCommit(fn (): PendingDispatch => RecalculateInsuranceStatementTotalsJob::dispatch($statementIds['claim']));
  114          }
  115  
  116          // The claim's returns may sit on later statements and their status just changed with it; one that already took money keeps its figures
  117          $returnStatementIds = array_values(array_diff($statementIds['returns'], [$statementIds['claim']]));
  118  
  119          foreach ($this->insuranceStatementService->getUncollectedIds($returnStatementIds) as $returnStatementId) {
  120              DB::connection('landlord')->afterCommit(fn (): PendingDispatch => RecalculateInsuranceStatementTotalsJob::dispatch($returnStatementId));
  121          }
  122      }
  123  
  124      /**
  125       * Runs inside both transactions, so the landlord's new status, the pharmacy rows that follow it and the wallet moves commit or roll back together. Returns the statement whose totals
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

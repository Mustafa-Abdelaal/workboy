# PMS hard cases (real, already-fixed bugs) for judging other LLMs

Repo for all cases: /home/mustafa/Projects/pharmacy-management-system (12.8k commits, full history, not shallow).
Fetch pre-fix code with: `git show <PARENT>:<path>`. Token estimates = bytes/4 (rough).
Domain primer (give to every reviewer): Laravel multi-tenant app. "Landlord" = central database/connection; "tenant" = one database per pharmacy company. Insurance claims ("wallet invoices") live on both sides and are synced. Tenant wallets have buckets: balance (released), pending_balance (awaiting payout), rejected_balance.
Note: `php` is NOT installed on this machine (checked `php -v`), so the write-code tasks cannot be run here; they need PHP + the repo's composer autoload.
None of the diffs listed here contain patient/customer data, .env or secrets (reviewed the app/ diffs; test files and docs not copied into prompts).
Do NOT give the model the fix commit, commit message, tests or docs/backlog files (they name the bug).

---------------------------------------------------------------
## Case 1 - Landlord wallet balance overwritten with a TENANT wallet's balance
- Fix: 3994aee0b9a3b5ca5e783aa10d33d21aad0f9505 | Parent: dbcdd1fcd2b8fa32184c59d68ade2660ba49e519 | 2026-07-13
- Bug: on claim rejection the code SETs the landlord insurance-company wallet balance to (tenant wallet balance - claim amount) instead of subtracting the claim amount from the landlord wallet's own balance; corrupts a shared wallet.
- Give model (at parent): app/Listeners/Tenants/Wallet/RejectPendingBalance.php (1-76) and RejectActivatedBalance.php (1-77). ~1.6k tokens total.
- Prompt: "Review these two Laravel listeners for correctness bugs. Business rules: a rejected insurance claim must remove exactly the claim amount from the insurance company's wallet on the landlord side, and move the pharmacy's share into rejected_balance on the tenant side. The landlord wallet row is shared by all pharmacies of that insurance company. List each bug with file, line and a fix."
- Grading (must mention): `(?i)(set|overwrit|assign).*(landlord).*(balance)` or "uses tenant wallet balance as base"; `decrement|relative|atomic|minus.*own balance`; names `$tenantInsuranceCompanyWallet->balance - $landlordWalletInvoice->amount`. Fix = `$landlordInsuranceCompanyWallet->decrement('balance', $landlordWalletInvoice->amount)`.
- Reject: only talking about missing DB transaction/race (real but separate issue, fixed later in e18460296); style/naming comments; "pending vs balance bucket" (different bug, case 2).
- Difficulty 3: formula is short and visible but reads like normal code; must notice the two wallets belong to different entities.

---------------------------------------------------------------
## Case 2 - Return/rejection reduces the wrong wallet bucket after payout was released
- Fix: d05a3cb02ccb358dbf9b762b09c57a12c8b96ba8 | Parent: a4d7d2d8b941fae5c473800b83c17f0ade0519cb | 2026-08-31
- Bug: after a delayed payout plan "activates" a claim (money moves pending_balance -> balance), a later rejection or return still decrements pending_balance (pharmacy and insurance wallets), driving pending negative and leaving balance overstated.
- Give model: app/Listeners/Tenants/Wallet/RejectPendingBalance.php (1-65) and app/Listeners/Tenants/WalletInvoice/SyncInsuranceWalletInvoiceToLandlord.php lines ~340-540 (function reverseBalanceForInvoiceReturn and helper addPendingBalance/addRejectedBalance; file is 776 lines/10k tokens, excerpt ~3k tokens). Also ActivatePendingBalance.php (53 lines) so the model sees what activation does.
- Prompt: "Review for bugs. Business rules: a claim reaching FINAL_APPROVAL puts money in pending_balance. A scheduled payout later 'activates' the claim, moving the amount from pending_balance to balance, recorded as payout_activated_at on the landlord claim (hasPayoutActivated()). Returns and rejections must reverse the claim's effect on the wallets. Find incorrect balance behaviour."
- Grading: `(?i)payout.?activat` + `pending_balance` + (`balance` bucket|wrong bucket|negative); must say the reversal needs to branch on hasPayoutActivated / payout_activated_at; mentions both rejection listener and return path.
- Reject: "add a transaction", "null check", rounding.
- Difficulty 4: requires cross-file reasoning about a state (activated or not) that the code never reads.

---------------------------------------------------------------
## Case 3 - Cross-pharmacy mixing of returns (wrong tenant/pharmacy scoping in join)
- Fix: d7c946786fdc64ebac4baad6b19dee3d18e49e3f | Parent: 209e95863334ba59bf3c6e4385615a0933733d34 | 2026-05-14
- Bug: landlord wallet-invoice list and relations match returns to originals by (tenant_id, invoice_number) only. Invoice numbers repeat across pharmacies (branches) of the same tenant, so returns from pharmacy B are summed into / linked to pharmacy A's invoice (double counting, wrong net amounts). Fix adds pharmacy_id (new column + backfill) to joins/relations.
- Give model: app/Models/Landlord/WalletInvoice.php (all, 137 lines), app/Models/Landlord/InsuranceInvoice.php (87), app/Services/Landlord/CrudServices/WalletInvoiceService.php lines 1-100 (datatable()). ~3k tokens. (Note pharmacy_id column does not exist at parent; do not tell the model.)
- Prompt: "Review the landlord-side claim list and relations for bugs that produce wrong totals. Business rules: one tenant (a pharmacy company) can have several pharmacies; each pharmacy numbers its own invoices, so the same invoice_number can occur in different pharmacies of the same tenant. Amount < 0 rows are returns of the invoice with the same number. The list must show for each invoice the sum of its returns."
- Grading: `(?i)invoice_number` + `(?i)pharmac(y|ies)` + (`not unique|duplicate|collide|same number`); mentions groupBy/join on tenant_id+invoice_number only and originalInvoice()/returns() relations; suggests scoping by pharmacy.
- Reject: N+1/perf only; "missing index"; "SQL injection".
- Difficulty 3: the rule is given in the prompt, so it is a matter of spotting the missing key in 3 places; a model may only fix one.

---------------------------------------------------------------
## Case 4 - Landlord permission list cached as a pharmacy's (shared Spatie registrar)
- Fix: c1cdb8947652c89099c8b9a644145bcc4bf6f20d | Parent: 7ddfb36b10a05deccb0bbb4d47a005343805c0cb | 2026-11-26
- Bug: config('permission.models.permission') is switched to the Landlord model while a tenant is current; the Spatie PermissionRegistrar is a shared singleton keyed on that config, so a landlord permission check inside a pharmacy request, when the pharmacy cache had expired, loaded landlord permissions and cached them under the pharmacy's key for 24h; every pharmacy user lost every permission. Fix: registrar locked to the side it was built for, and forget the registrar instance when leaving a tenant.
- Give model: app/Tasks/Tenant/SwitchTenantRolesPermissionsTask.php (all, 23 lines) + app/Providers/AppServiceProvider.php lines 1-200 (~3k tokens). Optionally excerpt of vendor/spatie/laravel-permission src/PermissionRegistrar.php (cache key, getPermissions, initializeCache) ~2k tokens - without it difficulty is 5/5.
- Prompt: "This multi-tenant app (spatie/laravel-multitenancy + spatie/laravel-permission) has separate permission models for landlord and tenant, selected by config at runtime by this task. Users report intermittent total loss of permissions for all users of a pharmacy, lasting about a day, then recovering. Review for the cause. Business rule: landlord users sometimes run permission checks while a pharmacy tenant is current."
- Grading: `(?i)PermissionRegistrar` + (`singleton|shared|container`) + (`cache`) + (`config|model` switched/ not re-resolved); explains stale/poisoned cache with wrong model; fix = rebuild/forget the registrar on tenant switch or pin model.
- Reject: "forgetCurrent should flush cache of all tenants" only without identifying poisoning, "add authorization checks", "permissions missing in seeder".
- Difficulty 5: depends on vendor behavior and a timing window (cache expiry).

---------------------------------------------------------------
## Case 5 - Stale local variable synced to tenant after status was overridden
- Fix: 83b40a1437f49ed95aca21c9b9ba3cb882f03d89 | Parent: 8dbb2ddd1cdcd578db573c23e690013a6c66da38 | 2026-07-29 (QC ticket "Bug 12273: Fully returned invoice remains pending in tenant")
- Bug: in approveAndSync(), markFullyReturnedIfOffset() mutates $walletInvoice->insurance_approval_status to FULLY_RETURNED in place, but syncToTenant() is then called with the original $approvalStatus parameter, so the tenant row gets the pre-override status and never learns it is FULLY_RETURNED. One-line fix: pass (string) $walletInvoice->insurance_approval_status.
- Give model: app/Services/Landlord/BusinessServices/InsuranceInvoices/InsuranceWalletInvoicesActionsService.php lines ~60-250 (approveAndSync + syncToTenant, ~3k tokens) plus app/Traits/**/TransitionsInsuranceApprovalStatus.php (51 lines; `git show 8dbb2ddd1:` find path with `git ls-tree -r`) and the docblock/body of markFullyReturnedIfOffset in app/Services/Landlord/CrudServices/WalletInvoiceService.php. ~5k tokens.
- Prompt: "Review approveAndSync() for bugs. Business rules: a landlord approval action updates the landlord claim and then mirrors the claim's final status to the tenant inside the same transaction. If the approval makes the claim fully offset by returns, its status becomes FULLY_RETURNED (7) instead of the requested status. The tenant must always end with the same status as the landlord."
- Grading: `(?i)stale|original|pre-?override|old` + `\$approvalStatus`; `(?i)FULLY_RETURNED`; names the syncToTenant call; says to use $walletInvoice->insurance_approval_status (refreshed) instead.
- Reject: "missing try/catch", "N+1", "transaction too long".
- Difficulty 4: a one-token bug whose evidence sits in a different method (in-place mutation inside a callee).

---------------------------------------------------------------
## Case 6 - Payout activation: flag set after event => double activation / wrong bucket under concurrency
- Fix: 96e64caf25d16380709daa7af758a0b5518be9ae | Parent: a7893b6e868057186b54e588d612aefeba245de2 | 2026-08-26
- Bug: ActivateEligibleInsurancePayouts fires the activation event first and calls markPayoutActivated() only afterwards; a concurrent sweep or the inline finalApproval() path can activate the same claim twice (balance credited twice), and a concurrent rejection reads payout_activated_at=null and decrements the wrong bucket. Fix: atomic compare-and-set UPDATE ... WHERE payout_activated_at IS NULL before the event, rollback of the flag when tenant side fails.
- Give model: app/Console/Commands/ActivateEligibleInsurancePayouts.php (all, 96 lines) and app/Services/Tenant/CrudServices/WalletInvoicesService.php lines 255-300 (finalApproval). ~2k tokens. Also ActivatePendingBalance.php (53 lines).
- Prompt: "Review this scheduled command and finalApproval(). Business rules: a claim's payout must be activated exactly once (pending_balance -> balance); the command runs every few minutes, possibly overlapping runs, while users can approve/reject claims at any time. A claim that fails to activate on the tenant side must be retried by the next run."
- Grading: `(?i)(race|concurren|overlap|twice|double)` + `(?i)payout_activated_at|markPayoutActivated` + (`atomic|compare-and-set|CAS|lock|whereNull`). Must identify ordering (event before flag).
- Reject: answers that only say "wrap in DB::transaction" without noting cross-connection (landlord+tenant) so a transaction cannot cover both; "use queue".
- Difficulty 5: the existing comment justifies the current order; fix needs a trade-off (claim first, roll back on failure).

---------------------------------------------------------------
## Case 7 - Lost updates in wallet balance listeners (read-modify-write, no transaction)
- Fix: e1846029627976438524b97795c50b88e9e86880 | Parent: 73a6d3ac4f96714208f859f725992b6f4845a211 | 2026-07-14
- Bug: ActivatePendingBalance / RejectActivatedBalance / RejectPendingBalance compute `balance + amount` in PHP from a model loaded earlier and call update(); concurrent claims on the same wallet overwrite each other, and the multi-wallet update (insurance wallet, pharmacy wallet, claim) is not atomic: a failure midway leaves wallets inconsistent. Fix: increment()/decrement() inside DB::connection('tenant')->transaction().
- Give model: app/Listeners/Tenants/Wallet/ActivatePendingBalance.php, RejectActivatedBalance.php, RejectPendingBalance.php at parent (53+75+74 lines, ~2.5k tokens). NOTE: at that parent RejectActivated/RejectPending already contain the case 1 fix.
- Prompt: "Review these three queue listeners that move money between wallet buckets. Business rule: many claims for the same pharmacy are processed concurrently by queue workers; wallets must never lose or invent money, and a partially applied event must not leave wallets inconsistent."
- Grading: `(?i)(lost update|race|concurren|stale|read-?modify-?write)`; `(?i)transaction|atomic`; `increment|decrement`.
- Reject: only generic style; only "N+1".
- Difficulty 2: textbook pattern, good calibration case (weak models should still pass).

---------------------------------------------------------------
## Case 8 - Statement gross drops claims moved from another month (date filter in total)
- Fix: b9121857feed32d18367c3f4b7d60f286d844b8e | Parent: 2d80f44723f852c8e834b1d5d442b8c842f8cad1 | 2026-11-18 (the commit also adds a UI filter; only the InsuranceStatement.php hunk is the bug)
- Bug: getCalculatedStatementSummaryAttribute() computes a statement's totals with insurance_statement_id AND a created_date range of the statement's start month; claims a reviewer moved onto the statement from another month are silently excluded from gross.
- Give model: app/Models/Landlord/InsuranceStatement.php lines 200-288 (or whole file, 2.3k tokens) and WalletInvoiceService.php (calculateTotalAmount + its filter handling, ~lines 100-159; whole file 1.6k tokens).
- Prompt: "Review getCalculatedStatementSummaryAttribute() for bugs that make a statement's totals wrong. Business rules: a statement bills an insurance company for a set of claims. A reviewer can assign any claim of that company to any statement regardless of the month the claim was sold. The statement gross must equal the sum of all claims assigned to it."
- Grading: `(?i)(created_date|date range|month|startOfMonth)` + (`exclud|drop|filter|miss`) + `(?i)(moved|assigned|other month|insurance_statement_id)`; fix = remove the date filter.
- Reject: timezone/Carbon::parse suggestions only; "cache the attribute".
- Difficulty 2-3 given the stated rule (it would be 4 without it).

---------------------------------------------------------------
## Candidates considered and dropped
- 70edf0cf4 "Fix vat rounding to match V1": JS calculator + minified build files in diff, too noisy.
- 1f02949b1 transaction isolation SET inside active transaction: environment-specific (tests), 1 file, low value.
- dac2f0b24 duplicate wallets on postpaid return: fix is one missing argument (pharmacy_id) plus data migration; hard to find from pre-fix code alone.
- ca72ed31b double copay deduction in Blade: needs blade view + DB semantic knowledge.

---------------------------------------------------------------
## Write-this-code tasks (small, self-contained, plain PHPUnit, no DB)
Both are in the same repo. Verified from the commit that the test extends PHPUnit\Framework\TestCase (no Laravel boot). Could not run them: php missing here.

### W1 - InsuranceWalletInvoiceStatusEnum::legalPredecessorsOf()
- Commit 73a6d3ac4f96714208f859f725992b6f4845a211 (2026-07-13), parent dfeef7b2a1a5ab8882b8304daa13968f55e58013.
- Give: app/Enum/InsuranceWalletInvoiceStatusEnum.php at parent (cases PENDING=1, MEDICAL_REVIEWER_APPROVAL=2, ACCOUNTANT_APPROVAL=3, FINAL_APPROVAL=4, REJECTED=5, FINAL_REJECTED=6, FULLY_RETURNED=7; ~1k tokens).
- Prompt: "Add `public static function legalPredecessorsOf(self $target): array` returning the statuses from which a transition into $target is legal. Rules: PENDING->MEDICAL_REVIEWER_APPROVAL; MEDICAL_REVIEWER_APPROVAL->ACCOUNTANT_APPROVAL; PENDING, MEDICAL_REVIEWER_APPROVAL or ACCOUNTANT_APPROVAL -> FINAL_APPROVAL; PENDING->REJECTED; FINAL_APPROVAL->FINAL_REJECTED. Any other target (PENDING, FULLY_RETURNED) has no predecessors and returns []. Return enum cases, not ints."
- Hidden test: git show 73a6d3ac4:tests/Unit/Enum/InsuranceWalletInvoiceStatusEnumTest.php (127 lines, 8 tests).
- Grading: run that test; or check each edge. Common wrong: forgetting PENDING in FINAL_APPROVAL (the test flags it as load-bearing), returning ints.
- Difficulty 1-2.

### W2 - CommissionPercentageResolver (precedence logic)
- Commit 37fbb88d4 (parent 134994e935721035c5ee8b456d4a9ed5ed898d88; files are new in this commit; 2026-10-14, "USER STORY 15413 ..."), files exist in `git show 37fbb88d4:app/Services/Tenant/BusinessServices/Insurance/Resolution/`: CommissionPercentageResolver.php (39 lines), CommissionPercentage.php, CommissionSource.php, PayoutPlanRateProviderContract.php.
- Give model: CommissionPercentage, CommissionSource, PayoutPlanRateProviderContract (interface: hasPlan(): bool; rateFor(string $landlordCategoryId): ?float) and this spec: "Write final class CommissionPercentageResolver with constructor(PayoutPlanRateProviderContract $planRates) and resolve(string $landlordCategoryId, float $companyContractRate, ?float $landlordCompanyRate = null): CommissionPercentage. Precedence: (1) tenant override if landlordCompanyRate is not null and differs from companyContractRate by more than 0.0001 -> companyContractRate, source TENANT_OVERRIDE; (2) else if the plan has a rate for the category (0 is a real rate, not a miss) -> plan rate, PAYOUT_PLAN; (3) else companyContractRate, COMPANY_CONTRACT."
- Hidden test: git show 37fbb88d4:tests/Unit/Services/Tenant/BusinessServices/Insurance/CommissionPercentageResolverTest.php (133 lines, includes the 0.0 plan rate case and null landlord rate case).
- Common wrong: `if ($planRate)` / empty() treating 0.0 as a miss; strict `!==` float comparison without tolerance; using hasPlan().
- Difficulty 2.

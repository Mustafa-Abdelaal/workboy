# Review record: 16608 Configurable statement charge bases per insurance company

> **Read this first.** The review ledger for this work item across every PR and pass.
> **State:** 0 Critical · 1 Major (test-only, feature branch) · 2 Minor open · last reviewed through 31b4d413e (feature) / e7729c4f9 (pivot).
> **Next step:** author adds the charge keys to `MedicalInsuranceCompanyCommissionTotalSettingTest` on the feature branch; owner decides whether to post F10–F12.

## PRs
| PR | Source → target | Status |
|---|---|---|
| 16854 | pivot/dev/16608-configurable-statement-charge-bases → development | active |

## Passes
| Date | Reviewed through | Outcome |
|---|---|---|
| 2026-11-29 | f4559cbb4 | Owner's manual review: 9 threads (F1–F9) posted as suggestions |
| 2026-11-30 | 31b4d413e (pivot e7729c4f9) | All 9 fixed by author in 00b098b58. New changes only: 1 Major (test-only), 2 Minor. Not posted yet |

## Findings
| ID | Sev | Rule | Where | What goes wrong | Status | Thread | Found by | Last checked |
|---|---|---|---|---|---|---|---|---|
| F1 | Minor | DB | migration add_charge_bases…:34 | logger runs under tests | fixed | 111953 (owner) | owner | 31b4d413e |
| F2 | Major | design | form.blade.php:355 | separate Livewire save loses edits, equation reads saved tax | fixed | 111954 (owner) | owner | 31b4d413e |
| F3 | Minor | G | InsuranceStatement.php:250 | base-amount mapping duplicated | fixed | 111955 (owner) | owner | 31b4d413e |
| F4 | Minor | UX | wallet-invoice/list.blade.php:92 | invoices subtotal not shown, labels mismatch | fixed | 111956 (owner) | owner | 31b4d413e |
| F5 | Minor | docs | statement-charge-bases.md:58 | doc puts pair rule in wrong place | fixed | 111957 (owner) | owner | 31b4d413e |
| F6 | Minor | docs | statement-charge-bases.md:125 | doc misses base rows replacing Subtotal | fixed | 111958 (owner) | owner | 31b4d413e |
| F7 | Minor | docs | statement-charge-bases.md:132 | doc says rounded, code uses rounded+capped | fixed | 111959 (owner) | owner | 31b4d413e |
| F8 | Minor | docs | test-ledger.md:125 | ledger misses a changed test | fixed (ledger removed) | 111960 (owner) | owner | 31b4d413e |
| F9 | Minor | G | test-ledger.md:1 | working material pushed | fixed | 111961 (owner) | owner | 31b4d413e |
| F10 | Major | TS | tests/Landlord/Http/MedicalInsuranceCompanyCommissionTotalSettingTest.php:112 | feature branch posts company form without the 3 new required keys, 4 tests get 422; fixed only on the pivot (50fceba8f) | open | — | reviewer | 31b4d413e |
| F11 | Minor | SN | MedicalInsuranceCompanyDTO.php:38-43, service update() | DTO defaults + update writing all four columns would reset a company's rule for a caller that omits them; dormant today | open | — | reviewer | 31b4d413e |
| F12 | Minor | TS | MedicalInsuranceCompanyService validateBeforeCreate(); StatementChargeCalculationTest.php:36 | create-side pair guard untested; stale A1 comment | open | — | reviewer | 31b4d413e |

## Owner rulings
- (none yet)

## Appendix: mechanical (2026-11-30, confirmed, nits, not posted)
- L18: string literals for enum values in charge-calculation.blade.php:101-104 (`'after_other'`, `'first'`) and wallet-invoice/list.blade.php:40, :254 (`'invoices_subtotal'`).
- G22: `@group statement-charge-bases-e2…e7` scenario-ID labels in the new CompanyChargeSettingsFormTest point at the deleted ledger.
- SEC2 (weak): DTO fromRequest reads `$request->enum()` / `string()` instead of `validated()`; follows the file's existing pattern.

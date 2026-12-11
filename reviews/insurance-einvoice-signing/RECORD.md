# Review record: insurance-einvoice-signing (no linked work item) Approve and sign insurance e-invoices (ETA signing)

> **Read this first.** The review ledger for the ETA signing feature across every PR and pass.
> **State:** 6 Critical · 14 Major · 18 Minor open · last reviewed through 82c26db59 (local, not yet pushed; PR head is 56a59e1d0).
> **Next step:** owner decides what to post and pushes 82c26db59; then re-review after fixes.

## PRs
| PR | Source → target | Status |
|---|---|---|
| 16971 | feature/insurance-einvoice-signing → development | active |

## Passes
| Date | Reviewed through | Outcome |
|---|---|---|
| 2026-12-02 | 82c26db59 (base 02e331c6a) | BLOCKED + TESTS MISSING: 6 Critical, 14 Major, 18 Minor; nothing posted yet |

## Findings
| ID | Sev | Rule | Where | What goes wrong | Status | Thread | Found by | Last checked |
|---|---|---|---|---|---|---|---|---|
| F1 | Critical | — | resources/views/eta/approvals/_row_actions.blade.php:30 | `@endifdata` leaves @if open: Approval page and document window throw ParseError | open | | reviewer | 82c26db59 |
| F2 | Critical | — | app/Services/Tenant/BusinessServices/ETAIntegration/EInvoice/Signing/FindSigningAppUserService.php:21 | selects `deleted_at`, absent on tenant users: every signing-app request 500s | open | | reviewer | 82c26db59 |
| F3 | Critical | — | app/Http/Controllers/Tenants/ETAApprovalController.php:76 | same `deleted_at` select: Approval page 500s once a heartbeat is cached | open | | deep check | 82c26db59 |
| F4 | Critical | — | app/Services/Tenant/BusinessServices/ETAIntegration/EInvoice/Signing/BuildSigningAppDownloadService.php:42 | undefined global `tenant()`: download 500s (controller catches Exception, not Error) | open | | reviewer | 82c26db59 |
| F5 | Critical | TN14 | app/DataTransferObjects/Tenants/Pharmacy/PharmacyETASettingsDTO.php:73 | modal stops writing NOT NULL rin/companyTradeName/activityCode: save fails for a pharmacy with no legal-details row | open | | reviewer | 82c26db59 |
| F6 | Critical | TS | tests/Tenant/InsuranceEInvoice/Signing/ (R8, C4, V1, H4, C9, C10) | approved spec tests edited or skipped after approval; owner re-approval needed | open | | reviewer | 82c26db59 |
| F7 | Major | TS | tests/.../Signing/CancelTest.php:164; DeclinedInvoicesTest.php:124 | 5 CancelTest asserts use enum case names; rewritten H4 contradicts code and spec | open | | reviewer + deep check | 82c26db59 |
| F8 | Major | DB | app/Services/Tenant/CrudServices/ETASubmissionDocumentService.php:103 | no `submitted_at` backfill: pre-deploy documents never polled, quarantined or checked; TIMED_OUT ones crash the poll | open | | reviewer + deep check | 82c26db59 |
| F9 | Major | — | app/Services/Tenant/CrudServices/ETASubmissionDocumentService.php:187 | late callback for an old uuid lands on the re-issued Invoice | open | | deep check | 82c26db59 |
| F10 | Major | — | app/Services/Tenant/BusinessServices/ETAIntegration/EInvoice/EInvoiceLedgerReader.php:73 | Credit Note built during a pending cancel is released after the decline: ledger and ETA split for good | open | | deep check | 82c26db59 |
| F11 | Major | TX | app/Services/Tenant/BusinessServices/ETAIntegration/EInvoice/RebuildEInvoiceDocumentService.php:81 | Approve vs Link race: a linked sale is sent again | open | | reviewer | 82c26db59 |
| F12 | Major | TX | app/Services/Tenant/BusinessServices/ETAIntegration/EInvoice/Approval/UnlinkPortalInvoiceService.php:66 | Unlink vs signing claim: Credit Note goes out against the unlinked portal Invoice | open | | reviewer | 82c26db59 |
| F13 | Major | — | app/Services/Tenant/BusinessServices/ETAIntegration/EInvoice/ReconcileInsuranceEInvoicesService.php:183 | Credit Note goes straight to APPROVED without the item-code check | open | | reviewer | 82c26db59 |
| F14 | Major | TX | app/Services/Tenant/BusinessServices/ETAIntegration/EInvoice/ReconcileInsuranceEInvoicesService.php:274 | reconcile job races Decline/Resync: duplicate or stale-baseline Credit Note | open | | reviewer | 82c26db59 |
| F15 | Major | — | app/Services/Tenant/BusinessServices/ETAIntegration/SyncDocumentsToETAService.php:175 | e-receipts stop for tenants the copy migration skips; receipt-only tenants can't save without ERP credentials | open (owner decision) | | reviewer | 82c26db59 |
| F16 | Major | G1 | app/Services/Integration/EgyptianTaxAuthority/Resources/AuthenticationResource.php:79 | ETA 5xx read as "credentials refused": Approval page locked during an outage | open | | reviewer | 82c26db59 |
| F17 | Major | TN12 | app/Models/Landlord/TenantLegalDetail.php:14 | holds client secret without TenantScoped | open | | reviewer | 82c26db59 |
| F18 | Major | J4, J10 | app/Services/Tenant/BusinessServices/ETAIntegration/EInvoice/CheckAcceptedEInvoiceDocumentsService.php:29 | jobs outrun 300s timeout / 90s retry_after; newest documents never checked | open | | reviewer | 82c26db59 |
| F19 | Major | TS | tests/e2e/specs/eta/einvoice-approval-happy-path.spec.js | data-testid hooks absent from every view; tests fail or skip | open | | reviewer | 82c26db59 |
| F20 | Major | TS8 | app/Services/Landlord/BusinessServices/Tenant/UpdateTenantLegalDetailsService.php:33 | no test that a blank secret keeps the stored one | open | | reviewer | 82c26db59 |
| F21 | Minor | — | .env.example:200 | window set to 7 days uncommented; default and spec say 14 | open | | reviewer | 82c26db59 |
| F22 | Minor | — | app/Services/Integration/EgyptianTaxAuthority/Signing/EtaDocumentSigner.php:21 | no certificate chain check (spec doesn't ask; owner confirm) | open | | reviewer | 82c26db59 |
| F23 | Minor | TS | tests/Tenant/Traits/SignsEtaEInvoices.php:197 | PHP test certs use serialNumber; real seals carry organizationIdentifier | open | | deep check | 82c26db59 |
| F24 | Minor | TX | app/Services/Tenant/BusinessServices/ETAIntegration/EInvoice/Approval/CancelEInvoiceDocumentService.php:48 | double-click cancel writes a false "refused" line | open | | reviewer | 82c26db59 |
| F25 | Minor | J | app/Services/Tenant/BusinessServices/ETAIntegration/EInvoice/SendWaitingEInvoiceInvoiceCancelService.php:45 | retry reads "already requested" as a refusal and releases Credit Notes | open | | deep check | 82c26db59 |
| F26 | Minor | — | app/Services/Tenant/BusinessServices/ETAIntegration/EInvoice/InsuranceClaimPaymentReader.php:51 | negative rejected_amount on unrejected lines when there is a company excess | open | | deep check | 82c26db59 |
| F27 | Minor | Q13, J10 | app/Services/Tenant/CrudServices/ETASubmissionDocumentService.php (getBlockedEInvoiceDocumentsWithProducts) | 5-minute check loads every blocked document; no-op jobs queued | open | | reviewer | 82c26db59 |
| F28 | Minor | E | app/Services/Tenant/BusinessServices/ETAIntegration/EInvoice/CheckBlockedEInvoiceDocumentsService.php:168 | recordVerdict outside try/catch; empty answer resets code to NEW | open | | reviewer | 82c26db59 |
| F29 | Minor | DB3 | database/migrations/2026_12_02_100000_add_approval_and_signing_columns_to_eta_submission_documents_tables.php (down) | down() sets submission_id NOT NULL, fails once held rows exist | open | | reviewer | 82c26db59 |
| F30 | Minor | — | app/Services/Tenant/BusinessServices/ETAIntegration/EInvoice/ReconcileInsuranceEInvoicesService.php:253 | legacy NULL returned_amount shows a return as a rejection | open | | reviewer | 82c26db59 |
| F31 | Minor | AZ7 | resources/views/eta/components/documents_actions.blade.php:3 | eye button shown without @can, leads to 403 | open | | reviewer | 82c26db59 |
| F32 | Minor | — | app/Http/Requests/Tenants/ETA/ETAApprovalDocumentsRequest.php:23 | no max on document_ids (spec says 50 per Refresh) | open | | reviewer | 82c26db59 |
| F33 | Minor | — | app/Providers/RouteServiceProvider.php:80 | signing rate limit shared by the whole tenant | open | | reviewer | 82c26db59 |
| F34 | Minor | TS | tests/Tenant/InsuranceEInvoice/Signing/PollFallbackTest.php:44 | group tag eta-signing-n14 used twice | open | | reviewer | 82c26db59 |
| F35 | Minor | — | tools/eta-signing-agent/agent.py:27 | placeholder server address; app should refuse to start | open | | reviewer | 82c26db59 |
| F36 | Minor | UX22 | resources/views/livewire/pharmacy-eta-settings-modal.blade.php:30 | RIN/trade name/activity code removed with no pointer to the new place | open | | reviewer | 82c26db59 |
| F37 | Minor | UX19 | app/Livewire/ETA/TenantLegalDetailsForm.php:64 | saving on the credentials-error page doesn't refresh it | open | | reviewer | 82c26db59 |
| F38 | Minor | G1 | app/Services/Landlord/CrudServices/TenantLegalDetailService.php:24 | the same row is read three ways | open | | reviewer | 82c26db59 |

Status: open · fixed · disputed · won't fix · regressed.

## Rejected or folded
- uuid('document_id') in the history table (DB19): matches the parent char(36) id, comment explains. Appendix only.
- Sweep SEC2 hits in SigningAppRequest::authorize, ETAApprovalDocumentsRequest::rules, ListETAApprovalDocumentsRequest: false alarms.
- Rate limiter with a null tenant: cleared (tenant resolved at boot).
- C1-6 chain check and C1-7 cert field downgraded to Minor by the deep check.

## Owner rulings
- none yet.

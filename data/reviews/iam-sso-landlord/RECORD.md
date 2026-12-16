# Review record: iam-sso-landlord (Login with iSupply on the landlord web login)

> **Read this first.** The review ledger for branch `feature/iam-sso-landlord` (PR 16891; no work item id found yet).
> **State:** 5 Major open, 10 Minor open, 1 won't fix · reviewed through `c179b1ee1` against `origin/development` (`0dadd91c5`).
> **Next step:** the owner decides F2, confirms F4, then the author fixes F3, F5 and F6; re-review the whole diff.

## PRs
| PR | Source → target | Status |
|---|---|---|
| 16891 | feature/iam-sso-landlord → development | active; head c179b1ee1 = reviewed head; nothing posted yet |

## Passes
| Date | Reviewed through | Outcome |
|---|---|---|
| 2026-11-30 | c179b1ee1 | CONDITIONAL: 6 Major (2 need owner decisions, 1 needs owner confirmation), 10 Minor. Tests not run, PHPStan not run. |

## Findings
| ID | Sev | Rule | Where | What goes wrong | Status | Thread | Found by | Last checked |
|---|---|---|---|---|---|---|---|---|
| F1 | Major | spec (password refusal, revocation) | app/Providers/Filament/AdminPanelProvider.php:34, app/Filament/Auth/Login.php:31 | a linked user with an old password signs in at `/admin/login` (same `web` guard and session), then opens `/landlord`; skips the password refusal and IAM revocation | won't fix | none | deep check A | c179b1ee1 |
| F2 | Major | design (contract "Linking, sub first") | IamSsoLoginService.php:78-89 | email linking trusts the email an IAM admin typed; no verified-email claim; a scoped IAM admin can take over an unlinked landlord user, Super Admin included | open, owner decision | none | deep check A | c179b1ee1 |
| F3 | Major | contract step 4 and 6 | OAuthResource.php:55, :83, :118 | only `ConnectionException` is caught; cURL 56 or 60 gives a 500 on every landlord page (logout too) instead of the 15-minute grace | open | none | C2 reviewer, widened by deep check B | c179b1ee1 |
| F4 | Major | contract step 6 (replica) | config/cache.php `iam_tokens`, RefreshIamSessionService.php:41-44 | first page after sign-in can read a lagging landlord read replica, find no pair, sign the user out | open, owner to confirm replica | none | C2 reviewer, narrowed by deep check B | c179b1ee1 |
| F5 | Major | TX6, TS9 | tests/Landlord/Http/EndSessionWhenIamAccessEndsTest.php | no test fails if the lock + reread under the lock is removed | open | none | C2 reviewer | c179b1ee1 |
| F6 | Major | TS8, TS9 | same test file :127-153 | no test tells "IAM unavailable" from "IAM refused" inside the grace period (503, 429, 200 without tokens) | open | none | C2 reviewer, upgraded by deep check B | c179b1ee1 |
| F7 | Minor | none | routes/landlord.php:63-64 | redirect and callback unthrottled; each anonymous pair makes the server POST to IAM (10 s timeout) | open | none | C1 reviewer | c179b1ee1 |
| F8 | Minor | none | EndSessionWhenIamAccessEnds.php:30 | ajax request that ends the session gets a 302 to the login HTML, not a 401 | open | none | C2 reviewer | c179b1ee1 |
| F9 | Minor | TX | RefreshIamSessionService.php:57-65 | lock timeout after the grace period signs out without rereading the store | open | none | deep check B | c179b1ee1 |
| F10 | Minor | none | OAuthResource.php:108-139 | IAM rotates refresh tokens; a refresh answer lost after IAM answered signs the user out; accepted limit, document it | open, owner to accept | none | deep check B | c179b1ee1 |
| F11 | Minor | none | IamSessionTokenStore.php:27, config/cache.php | rows of sessions that end without logout are never purged (30-day TTL, refresh tokens at rest) | open | none | deep check B | c179b1ee1 |
| F12 | Minor | E1, E6 | RefreshIamSessionService.php:43; IamSsoLoginService.php:38-55; IamSsoController.php:47; LoginService.php:41-44 | refusals leave no log line (missing pair, invalid state, denied, no role, linked user using password) | open | none | deep checks A and B | c179b1ee1 |
| F13 | Minor | none | UserService::linkIamSubject, IamSsoLoginService.php:87 | check-then-act link; rare race gives a 500 or last-write-wins | open | none | C1 reviewer, deep check A | c179b1ee1 |
| F14 | Minor | none | iam-callback.blade.php:28 | any opener counts as the popup; the full-page fallback tab can be closed | open | none | deep check A | c179b1ee1 |
| F15 | Minor | SN11, TS8 | tests/Landlord/Http/IamSsoLoginTest.php | no test for an existing role-less user (linked, refused, then password refused); no test for array or missing `code`/`state` | open | none | deep check A, C1 reviewer | c179b1ee1 |
| F16 | Minor | DB25 | migrations/landlord/2026_11_26_120000_add_iam_subject_id_to_users_table.php:16-19 | add column + unique index are not retry-safe after a partial run (MySQL DDL is not transactional) | open | none | deep check A | c179b1ee1 |

## Appendix (no user consequence)
- G32 closures without `: void` in both new migrations (confirmed by hand). DB25: cache-table migration has no `hasTable` guard. Duplicate-sub insert has no real-index test (mock throws the right class). Missing `expires_in` stored as expired (Passport always sends it). `IamTokenDTO` not `readonly`. Store prefix has no separator. `$exception->getMessage()` passed to the view (E4). Feature doc does not say landlord users have no active flag.

## Owner rulings
- F1 won't fix: the Filament `/admin` panel is deprecated, ignore it (owner, 2026-11-30).

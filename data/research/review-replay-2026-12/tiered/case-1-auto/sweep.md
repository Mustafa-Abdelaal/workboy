| # | Rule ID | File:line | Quoted code (one line) | What the rule requires | Suggested severity |
|---|---|---|---|---|---|
| 1 | DOC-03 | frontend/src/lib/headerDedupe.ts:215 | `* the request's \`Authorization\` header (client authentication) and its \`client_secret\`,` | A comment describing masking must match the code. `redactTokenExchange` now masks request headers through `redactSharedRequestHeaders`, which also masks `Cookie` and credential-named headers. The comment lists only `Authorization`. | Suggestion |
| 2 | DOC-02 | docs/handbook/technical/project-management.md:71 | `Because History is shared, the exchange is masked first: the request's \`Authorization\` header and its \`client_secret\`, …` | Docs that describe what a masked copy holds must match the rule. The OAuth token row now also masks `Cookie` and credential-named request headers, and this sentence omits them. | Suggestion |
| 3 | DOC-02 | docs/handbook/technical/history.md:9 | `… \`redactSharedRequest\` applies \`redactSharedRequestHeaders\`, … to every path that stores a shared request copy (History, Save as Example, the OAuth 2.0 token request's History row)` | Technical docs must name the function that runs. The token row does not go through `redactSharedRequest`. `useOAuth2Token.ts:67` calls `redactTokenExchange`, which calls `redactSharedRequestHeaders` directly. | Suggestion |
| 4 | SEC-03 | frontend/src/lib/importPostman.ts:980 | `requestHeaders: extractHeaderMap(req?.header),` (stored at `:2064` as `request_headers: ex.requestHeaders`) | Credentials must be redacted before any shared store. Examples created by Postman import keep their request headers verbatim. This is pre-existing and not introduced by this diff. `docs/backlog.md:91` already records it as not covered, so it is acknowledged, not hidden. | Suggestion |

No `Important` findings. I checked the rest and found no violation.

Blocks walked:
- CLAUDE.md §2 rules 8, 10, 11, 12, 13. Rule 12 holds: test changes only add assertions.
- review-checklist FE-01 (header writes go through `headerDedupe.ts`), SEC-03, CON-01 (no Resource or type change, so n/a; the parity suite already reads the fixture), CON-06 (n/a).
- TST-06, TST-07, TST-08 (the new tests use the literal repro headers, `Cookie` and `X-Auth-Token`, and assert both masked and kept sides), TST-09 (n/a: no migration added).
- DOC-01 (README, handbook user-guide and technical, and features.md all updated), DOC-02 (findings 2 and 3 plus a grep for `mask only` and stale `Authorization`-only claims in README and docs; none found beyond these), DOC-03 (finding 1), DOC-04 (the backlog "not covered" claim checked against `importPostman.ts`; it holds).
- Text budget (UI-13, owner preference 23): the diff adds no on-screen string, so pass.
- testing.md 4-fold and 5-state blocks: n/a, no endpoint or UI-state change.

Path coverage, checked by reading the code:
- History send: `useExecuteRequest.ts:497` calls `redactSharedRequest`. Covered.
- Save as Example: `SaveAsExampleModal.tsx:57` calls `redactSharedRequest`. Covered.
- OAuth 2.0 token row: `useOAuth2Token.ts:67` calls `redactTokenExchange`, which now masks the headers the new way. Covered.
- Workflow runs: only the URL is recorded (`useRunScenarioSuite.ts:466`), so no request headers are stored. Covered by not storing.
- Postman export: writes Examples' stored, already-masked headers. Covered by the Examples change.
- Postman import: not covered (finding 4).

Parity: `redactSharedRequest` in PHP and TS both preserve key case and apply `normalizeHeaderKey` and the same `looksSecretLike` regex. The two new fixture cases give the same result on both sides by reading. I did not run either suite.

Unsure:
- `docs/backlog.md:91` and `docs/product/priorities.md:45` say "SHIPPED / shipped 2026-10-29". The change is uncommitted, so the date can't be checked against `git log` here. Confirm the date when it is committed.
- Over-masking such as `Idempotency-Key` or `X-Author` is documented only by the name rule ("contains … key", "contains … auth") in `docs/handbook/user-guide/history.md`. No doc names a non-secret header that gets masked. Whether that is acceptable is a logic call for the next reviewer.
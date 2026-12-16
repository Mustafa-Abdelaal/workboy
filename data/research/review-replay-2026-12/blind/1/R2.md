## Review: UX-request-header-masking-gap (new History rows and Examples mask request headers the way the 2026-10-26 backfill did)

Verdict: CHANGES REQUESTED

The masking works and the PHP and TypeScript copies agree. One knock-on effect needs fixing first: now that more headers are stored as `[redacted]`, two places that reopen a saved Example silently drop those headers, and the docs still say your auth puts them back.

### What is correct

- **PHP and TypeScript give the same result.** Both now call the response header rule with `cookie` added (`headerDedupe.ts:163-168`, `SharedCopyRedactor.php:245-253`). Header names are matched the same way on both sides (trimmed, lower-cased). The excluded non-secret names (`WWW-Authenticate` and the rest) and the credential-name pattern are identical. Both suites read the `redactSharedRequest` section of the shared fixture file: `sharedCopyRedaction.parity.test.ts:68` on the frontend and `SharedCopyRedactorTest.php:61,114` on the backend. The two new fixture cases (Cookie plus credential-named headers; an auth header with an ordinary name next to Cookie) give the same output under either rule. The existing cases are unaffected.
- **It matches the backfill.** The backfill migration (`2026_10_26_000001_mask_credentials_in_saved_shared_copies.php:103,118`) uses the same rule with `cookie` added. The migration itself was not edited, which is correct.
- **Every path that stores a request copy is covered:**
  - History send: `useExecuteRequest.ts:497`.
  - Save as Example, for both a Run-view snapshot and a History prefill: `SaveAsExampleModal.tsx:57`.
  - OAuth 2.0 token request row: `redactTokenExchange` now calls `redactSharedRequestHeaders` (`headerDedupe.ts:227`).
  - Workflow runs store only the method and the masked URL, not headers (`useRunScenarioSuite.ts:466`), so nothing more is needed there.
  - Postman export writes the stored, already-masked `request_headers` (`exportPostman.ts:329`).
- **The tests check real values.** The new tests (`headerDedupe.test.ts`, `useExecuteRequest.test.ts:396-421`, `SaveAsExampleModal.test.tsx:266-279`) assert the actual masked and kept header values, so they would fail if the change were reverted.

### Findings

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|
| 1 | Important | Credentials are masked before storage, and reopening must not silently lose them `SEC-03`; comments must stay true `DOC-03` | `frontend/src/lib/exampleDraftSeed.ts:127-135`; `frontend/src/features/scenarios/components/ScenarioSuiteEditView.tsx:451-461` | Opening an Example, and filling a Workflow step from an Example, both throw away every `[redacted]` request header. Neither falls back to the endpoint's own header row. Both comments assume a masked header comes from auth ("the endpoint's own auth config supplies the real one"). That was true when only `Authorization` and the auth's API-key header were masked. Now `Cookie`, hand-typed `X-Auth-Token` / `X-Session-Key`, and over-masked names like `Idempotency-Key` or `X-Author-Id` are masked too, and auth never supplies those. When an Example has request headers, the endpoint's saved headers are not used at all (`: endpointSeed.headers` only applies when `request_headers` is null). | An endpoint has a saved header row `X-Auth-Token: {{token}}`, which is common in imported Postman collections. You Send, then Save as Example. Opening that Example (or adding a Workflow step that is filled from it) gives a request with no `X-Auth-Token` at all, so it fails with 401. No "Not sent yet" note appears, because the header was dropped rather than kept as `[redacted]`. Before this change the header came back (as the stored literal value). | When restoring a masked header, use the endpoint's own enabled header row of the same name, the way `historyRestore.ts:275-279` already does. If there is no such row, keep the `[redacted]` value so the existing "Send stops and names the field" check (`redactedPlaceholderFields`) shows it, instead of dropping it silently. Update both comments, and add a test in `exampleDraftSeed.test.ts` for each case. |
| 2 | Important | Docs updated with the change `DOC-01`; docs the change makes false are corrected `DOC-02` | `docs/handbook/user-guide/endpoints.md:131`; `docs/handbook/user-guide/history.md:12` | The endpoints guide says a masked credential, "an `Authorization` header or an API key", "is left out, and the endpoint's own auth supplies the real one". The History guide says masked credentials "are left out, since the next Send adds them again". Both are now false for Cookie and the newly masked credential-named headers. Load into Run keeps your tab's own row of that name. But loading a teammate's entry (the Everyone filter) or a tab without that row loses the header, and nothing adds it back. | A user loads a teammate's History row that had a hand-typed `Cookie`, presses Send, and gets 401. The docs promised the next Send would add the header again. | Fix finding 1, then describe what actually happens: the tab's or endpoint's own row of that name is used, otherwise `[redacted]` stays and Send stops with a note. |
| 3 | Important | Over-masking must be accepted and documented (part of the task statement) | `docs/handbook/user-guide/history.md:8`; `docs/handbook/user-guide/endpoints.md:127,131`; `docs/handbook/technical/history.md:9` | Nothing says that non-secret headers whose names contain `key` or `auth` are now masked too (`Idempotency-Key`, `X-Author-Id`, `X-Request-Key`). The name rule is spelled out ("contains token, secret, password, auth, key or credential"), so the effect is only implied. The task asked for this to be accepted and documented. There is no `Decisions:` record yet because there is no commit yet. | A user sees their `Idempotency-Key` stored as `[redacted]` and does not know why. Combined with finding 1, that header then disappears when the Example is opened. | Add one sentence to the History and Examples guides, for example: "names like `Idempotency-Key` are masked too, since the rule goes by name". Record the trade-off in the commit's `Decisions:` section. A fixture case for `Idempotency-Key` would pin the behavior on both sides. |
| 4 | Suggestion | Docs internally consistent `DOC-02` | `docs/handbook/technical/history.md:9` | The paragraph still opens with "That covers any `Authorization` header … and the API key the request's effective auth injected", as if that were the full list. The broader rule only appears later. The new sentence also says `redactSharedRequest` handles "the OAuth 2.0 token request's History row", but that row goes through `redactTokenExchange`, which calls `redactSharedRequestHeaders` directly. | A developer reading the opening sentence gets the old, narrower rule. | Rewrite the opening sentence to name the request header rule, and attribute the token row to `redactTokenExchange`. |
| 5 | Suggestion | Credentials redacted `SEC-03` (follow-up, not required by this task) | `frontend/src/lib/scenarioRunRedaction.ts:102-105` | `sentCredentialValues` still collects values only from `Authorization` and the auth's own header. A newly masked header's value (a hand-typed `X-Auth-Token`, or a session id in `Cookie`) is not searched for in the stored response body or request body. The README's phrase "any sent credential it echoes" now reads as if it covered these. The backfill did not do this either, so it is outside the task as stated. | An echo endpoint (httpbin-style) returns `{"headers":{"X-Session-Key":"sk-123456"}}`. The header is stored as `[redacted]`, but the response body keeps `sk-123456` in clear. | Either collect values from every header the request rule masks, or narrow the README wording to "the auth credential it echoes". A backlog entry is enough. |

### Checklist coverage

- Blocks walked: Security (credential masking), Contract (no public resource changed; the masked request headers stay additive in content only), Frontend restore and seed paths, Tests, Docs.
- Violations: `SEC-03` (findings 1 and 5), `DOC-01` / `DOC-02` (findings 2, 3 and 4), `DOC-03` (finding 1's comments).

### Not reviewed or uncertain

- Suites were not run, per the reviewer rules; the PHP-to-TypeScript match was checked by reading both rules against the fixture.
- Postman import (`importPostman.ts:2064`) stores an imported Example's request and response headers unmasked. The backlog entry already lists this as "Not covered", and it was not among the paths this task named.
- I did not check whether the example tab's Send merges the endpoint's saved header rows from somewhere other than the seed. The code I traced (`RequestPanel.tsx:366`, then `buildExampleDraftSeed`) shows it does not.

Files referenced:
- /home/mustafa/Projects/api-workspace/frontend/src/lib/headerDedupe.ts
- /home/mustafa/Projects/api-workspace/backend/app/Services/SharedCopyRedactor.php
- /home/mustafa/Projects/api-workspace/backend/tests/Fixtures/shared-copy-redaction.json
- /home/mustafa/Projects/api-workspace/frontend/src/lib/exampleDraftSeed.ts
- /home/mustafa/Projects/api-workspace/frontend/src/features/scenarios/components/ScenarioSuiteEditView.tsx
- /home/mustafa/Projects/api-workspace/frontend/src/lib/historyRestore.ts
- /home/mustafa/Projects/api-workspace/frontend/src/lib/scenarioRunRedaction.ts
- /home/mustafa/Projects/api-workspace/docs/handbook/user-guide/endpoints.md
- /home/mustafa/Projects/api-workspace/docs/handbook/user-guide/history.md
- /home/mustafa/Projects/api-workspace/docs/handbook/technical/history.md
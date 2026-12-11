> **Verdict: APPROVE.** The change does what the task asks, and I found no Critical or Important issues. I only read code and git, as instructed, and ran no tests. That includes the parity test, so the "equal on the fixture" check below comes from reading the code, not from a run.

### Review: UX-request-header-masking-gap

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|
| 1 | Suggestion | Rule 11 (docs) | `docs/handbook/user-guide/history.md:8`, `endpoints.md` | The docs give the name rule ("contains token, secret, password, auth, key or credential"). They don't say that harmless headers such as `Idempotency-Key` or `X-Author-Id` are masked too. | A user sends `Idempotency-Key: abc` and sees `[redacted]` in History. **Load into Run** then drops it, because `historyRestore.ts:274-278` keeps only a row the tab already has. The header is silently missing from the reloaded request. | Add one sentence naming this over-masking as on purpose. Add a fixture case with `Idempotency-Key` so both suites pin it. |
| 2 | Suggestion | Rule 11 (docs) | `docs/backlog.md:91` | "Not covered" names only Postman-imported examples. Examples typed by hand in `ExampleFormModal` and edited in `ExampleManager` also store request headers exactly as typed. | A user pastes a `Cookie` into an example's request headers by hand and every member can read it. | Add "and examples typed or edited by hand" to the "Not covered" note. The user is typing the value on purpose, so this is a doc gap, not a code bug. |

### What I checked

- **Equal results in PHP and TypeScript.** Both implement the rule the same way.
  - TS `redactSharedRequestHeaders` is `redactSharedResponseHeaders(headers, [...credentialHeaders, 'cookie'])`.
  - PHP `redactSharedRequest` calls `redactSharedResponseHeaders($headers, [...$credentialKeys['headers'], 'cookie'])`.
  - Both use the pattern `/token|secret|password|passwd|auth|key|credential/i`, the same non-secret exceptions and the same header-name normalisation.
  - The new fixture cases are read by `SharedCopyRedactorTest.php` and `sharedCopyRedaction.parity.test.ts`. The parity test compares the full `{url, headers}` result.
  - The expected values are right for the cases I traced, including `Proxy-Authorization` (matches `auth`) and the auth-injected `X-Tenant`.
- **Every path that stores a request copy is covered.**
  - History send: `useExecuteRequest.ts:497`.
  - Save as Example: `SaveAsExampleModal.tsx:57`.
  - OAuth2 token request row: `redactTokenExchange` now calls `redactSharedRequestHeaders`.
  - Workflow runs: they store only the request URL, with no headers (`useRunScenarioSuite.ts:466`, `maskStep`), so there is nothing to mask.
  - Postman export writes the saved example's headers (`exportPostman.ts:329`), which are already masked.
  - The History row's own `[redacted]` Cookie is not a leak, since `redactSharedRequestHeaders` is the single choke point.
- **Backend reach.** `SharedCopyRedactor::redactSharedRequest` is called only by the 2026-10-26 backfill migration, with empty headers. The PHP change therefore has no production effect on new rows. It only keeps the parity rule equal, which is what the task asked for.
- **Tests would fail if the feature broke.** Four tests check masked and kept values: the History send test, the Save as Example test, the `headerDedupe` unit test and the token-request test. The new fixture cases run in both suites.
- **Docs.** The README, the user guide, the technical history page, `features.md`, `priorities.md` and `backlog.md` all match the new behavior. I found nothing that is now false.

Checklist coverage: masking and credentials, contract (shared fixture, no resource shape change), tests, Rule 11 docs. Violations: none beyond the two Suggestions.

Not reviewed or uncertain: I did not run the parity test. I read the code and fixture and concluded both sides agree, but a run is the real proof, and `verify.sh` is the record for that.

Bottom line: the masking is correct, equal on both sides and covers every place a request copy is stored. The only gaps are two doc sentences about over-masking and hand-typed examples.
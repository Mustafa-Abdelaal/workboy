> **Verdict: CHANGES REQUESTED.** I read the uncommitted masking change and did not run tests. The new rule covers the History, Save as Example and token-request paths, and the PHP and TypeScript rules match on the shared fixture. Three Important findings block it: the Postman import still stores credentials in clear, the technical History doc still lists the old masking scope, and masking `Idempotency-Key` silently drops that header when a row is reloaded, which the docs don't say.

### What I checked

**The rule itself.** `redactSharedRequestHeaders` (`frontend/src/lib/headerDedupe.ts:163`) and the PHP `redactSharedRequest` (`backend/app/Services/SharedCopyRedactor.php:245`) both mask the response header rule plus `Cookie`. Both use the same key normalisation, the same name pattern (`token|secret|password|passwd|auth|key|credential`), the same exception list and the same `cookie` addition. The backfill migration also masks `cookie` explicitly (`2026_10_26_000001_…php:103,118`), so old and new rows now agree.

**Parity on the fixture.** I traced every `redactSharedRequest` case by hand on both sides, including the two new ones. Each one gives the expected output on both sides. I did not execute the suites, so this is a reading, not a test run.

**Paths that store a request copy:**

| Path | Covered? | Where |
|---|---|---|
| History send | ✅ | `useExecuteRequest.ts:497` |
| Save as Example | ✅ | `SaveAsExampleModal.tsx:57` |
| OAuth 2.0 token request row | ✅ | `useOAuth2Token.ts:67` → `redactTokenExchange` |
| Workflow runs | ✅ (no headers stored) | `useRunScenarioSuite.ts:466` keeps only method and URL |
| Postman export | ✅ (writes what is stored) | `exportPostman.ts:329` |
| Generated "From contract" examples | ✅ (headers are `null`) | `ContractExamples.php:53` |
| Postman import | ❌ | see finding 1 |

### The over-masking, with a worked example

A request sends `Cookie: sid=abc123` and `Idempotency-Key: order-42`. Both are now stored as `[redacted]`, which is right for the cookie. The key is not a credential, but its name contains `key`, so the name rule masks it too. When that row is reloaded with Load into Run, or an Example is opened, the header is dropped (`historyRestore.ts:195-196, 276-279`; `exampleDraftSeed.ts:130`). A user who retries a timed-out payment from History then sends it without its idempotency key. The docs describe these leftovers as "masked credentials", so they don't match what happens to a header that is not a credential.

### Findings

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|
| 1 | Important | SEC-03 (credentials are redacted before any shared store) | `frontend/src/lib/importPostman.ts:980, 2064` | The Postman import writes example request headers exactly as the file has them. The test at `importPostman.test.ts:2646` asserts that `Authorization: Bearer x` is stored that way. This predates the diff and `docs/backlog.md:91` already lists it as not covered, but the brief asks that every path be covered. | A team imports a collection whose example carries a session cookie or bearer token. Every member can read it in Examples and in the Postman export. | Apply `redactSharedRequestHeaders` to imported example headers, or have the owner decide it is out of scope and say so in the docs. |
| 2 | Important | DOC-01, DOC-02 (docs match behaviour; a change is reflected everywhere it is stated) | `docs/handbook/technical/history.md:9` | The sentence "That covers any `Authorization` header … and the API key" is still the full list of request masking. It does not mention `Cookie` or credential-named headers. | A maintainer reads the technical handbook, believes `Cookie` is still stored in clear, and builds on that. | Add `Cookie` and credential-named request headers to that sentence. |
| 3 | Important | CON-04 (a save or reload path must not silently drop data) | `frontend/src/lib/historyRestore.ts:195-196, 276-279`; `frontend/src/lib/exampleDraftSeed.ts:130`; docs at `README.md` History bullet and `docs/handbook/user-guide/history.md` | `Idempotency-Key` is masked by the name rule, then Load into Run and Open drop it. The docs call these "masked credentials" and never name `Idempotency-Key`. No fixture or unit test pins this behaviour. | The worked example above: a retried payment loses its idempotency key, so the server no longer deduplicates it. | Either document it in the History and Examples user guides with an `Idempotency-Key` example, or narrow the name rule. Whichever is chosen, add a fixture case so the behaviour is pinned. The masking is consistent with the backfill, so documenting it is the smaller change. |
| 4 | Suggestion | DOC-01 | `docs/handbook/user-guide/visual-guide-history.md` §7 (around line 132) | The section still says only `Authorization` and the API key are masked. | A user reads the wrong scope. | Add `Cookie` and credential-named headers, as the technical note already does. |
| 5 | Suggestion | DOC-03 (code comments match the code) | `frontend/src/hooks/useExecuteRequest.ts` around lines 484–490 | The comment describes only `Authorization` and the API key. | The next reader assumes the scope is still that narrow. | Update the comment. |
| 6 | Suggestion | DOC-04 (status claims match git) | `docs/backlog.md:91`, `docs/product/priorities.md:45` | Both say "SHIPPED 2026-10-29", but the diff is uncommitted. | The date may not match the commit that lands it. | Fill in the commit date when committing. |
| 7 | Suggestion | Test coverage | `backend/tests/Fixtures/shared-copy-redaction.json` | No case pins the over-masking, so a future change could alter it without a failing test. | The behaviour changes silently. | Add the case with finding 3's fix. |

### Checklist coverage

Walked the SEC, CON, FE, TST and DOC blocks that match the touched files. Violations: SEC-03 (finding 1), CON-04 (finding 3), DOC-01 and DOC-02 (findings 2 and 4), DOC-03 (finding 5), DOC-04 (finding 6). All other blocks show no violation.

### Not reviewed or uncertain

- I did not run any test, as instructed, so the parity result is from reading, not execution.
- One tool call was denied, so I read the fixture by hand instead of scripting it.
- The backend has no `redactSharedRequestHeaders` function, so the rule is inlined in `redactSharedRequest`. That is not a bug, just a naming difference from the brief.
- Whitespace handling differs slightly between `trim()` in TypeScript and PHP's `trim()`. HTTP header names can't contain those characters, so I could not build a concrete failing input and dropped it.
## Task the change was meant to accomplish

Review the current uncommitted diff in /home/mustafa/Projects/api-workspace. Task: UX-request-header-masking-gap (docs/backlog.md) — new History rows and Examples must mask request headers like the HIST-MASK B backfill did: new redactSharedRequestHeaders = response header rule plus Cookie, used by redactSharedRequest (frontend lib/headerDedupe.ts) and the backend SharedCopyRedactor, with cases in the shared fixture backend/tests/Fixtures/shared-copy-redaction.json read by both suites. Touches credentials/masking. Verify PHP and TypeScript give equal results on the fixture, that every path that stores a request copy (History send, Save as Example, OAuth2 token request row, Workflow runs, Postman export) is covered, that over-masking (e.g. Idempotency-Key) is acceptable and documented, and that docs are accurate. Report verified findings with rule IDs.

## Changed files

- `README.md` (+1 −1)
- `backend/app/Services/SharedCopyRedactor.php` (+7 −12)
- `backend/tests/Fixtures/shared-copy-redaction.json` (+12 −0)
- `docs/backlog.md` (+1 −1)
- `docs/handbook/technical/history.md` (+1 −1)
- `docs/handbook/user-guide/endpoints.md` (+1 −1)
- `docs/handbook/user-guide/history.md` (+1 −1)
- `docs/handbook/user-guide/visual-guide-history.md` (+2 −1)
- `docs/product/features.md` (+1 −1)
- `docs/product/priorities.md` (+1 −1)
- `frontend/src/features/request/components/SaveAsExampleModal.test.tsx` (+2 −2)
- `frontend/src/hooks/useExecuteRequest.test.ts` (+10 −1)
- `frontend/src/lib/headerDedupe.test.ts` (+19 −0)
- `frontend/src/lib/headerDedupe.ts` (+17 −4)

The change is the working tree against HEAD, plus untracked files.

## CHANGE MAP and CONTEXT PACK (from the scout)

## CHANGE MAP

The change makes new History rows and Save-as-Example copies mask request headers with the same rule the HIST-MASK B backfill used. That rule is the response header rule plus `Cookie`. It is added as `redactSharedRequestHeaders` in the TypeScript `headerDedupe.ts` and as the header half of `SharedCopyRedactor::redactSharedRequest` in PHP. `redactSharedRequest` and `redactTokenExchange` now call it. Two new cases go in the shared fixture, which both the PHP and TypeScript suites read. Docs are updated to match.

- `README.md` — History paragraph now lists `Cookie` and credential-named request headers as masked in new rows.
- `backend/app/Services/SharedCopyRedactor.php` — `redactSharedRequest` headers now go through `redactSharedResponseHeaders($headers, [...$credentialKeys['headers'], 'cookie'])`. The docblock is updated. URL masking is unchanged.
- `backend/tests/Fixtures/shared-copy-redaction.json` — adds two `redactSharedRequest` cases: Cookie / `x-auth-token` / `X-Session-Key` / `Proxy-Authorization` masked, `X-Tenant` / `Accept` / `Content-Type` kept; and an auth-injected `X-Tenant` masked beside `cookie`.
- `docs/backlog.md` — UX-request-header-masking-gap marked SHIPPED 2026-10-29; notes Postman-imported example headers are not covered.
- `docs/handbook/technical/history.md` — the "new rows mask fewer headers" paragraph is replaced with the new rule and the list of paths it covers.
- `docs/handbook/user-guide/endpoints.md` — Examples section adds `Cookie` and credential-named request headers to the masked list.
- `docs/handbook/user-guide/history.md` — What's recorded adds `Cookie` and credential-named request headers.
- `docs/handbook/user-guide/visual-guide-history.md` — technical note adds `Cookie` and credential-named headers.
- `docs/product/features.md` — History line notes the new masking (UX-request-header-masking-gap).
- `docs/product/priorities.md` — row 33 status changed to shipped 2026-10-29.
- `frontend/src/features/request/components/SaveAsExampleModal.test.tsx` — the input adds `Cookie` and `X-Auth-Token`; the expectation adds both as `[redacted]`.
- `frontend/src/hooks/useExecuteRequest.test.ts` — the History-send test adds `Cookie` and `X-Session-Key` inputs and asserts they are masked, with `Accept` kept.
- `frontend/src/lib/headerDedupe.test.ts` — adds unit tests for `redactSharedRequest` and `redactTokenExchange` covering Cookie and credential-named headers.
- `frontend/src/lib/headerDedupe.ts` — adds exported `redactSharedRequestHeaders(headers, credentialHeaders)` = `redactSharedResponseHeaders(headers, [...credentialHeaders, 'cookie'])`. `redactSharedRequest` now uses it. `redactTokenExchange` now calls `redactSharedRequestHeaders(request.headers, [])` in place of `redactAuthorizationHeader`. `redactAuthorizationHeader` stays exported and is still used inside `redactSharedResponseHeaders`.

Risk flags:
- `frontend/src/lib/headerDedupe.ts:126` — History and Example request headers go through the broader mask. This is the credentials-masking path; it changes what is stored in shared rows.
- `frontend/src/lib/headerDedupe.ts:227` — the OAuth2 token request History row now also masks `Cookie` and credential-named headers, not just `Authorization`.
- `frontend/src/lib/headerDedupe.ts` SECRET_LIKE_KEY (`/token|secret|password|passwd|auth|key|credential/i`) — matches `Idempotency-Key`, `X-Author`, `Proxy-Authorization`. Over-masking is by name only. The fixture has no `Idempotency-Key` case.
- `backend/app/Services/SharedCopyRedactor.php:245-253` — PHP mirror of the same rule. No production runtime path calls it (see below).
- `backend/tests/Fixtures/shared-copy-redaction.json:211-221` — new fixture cases, read by both `SharedCopyRedactorTest` and `sharedCopyRedaction.parity.test.ts`. A mismatch fails both suites.
- `frontend/src/lib/historyRestore.ts:276-280` — Load into Run now drops more recorded headers (every `[redacted]` one with no user row of the same name). Behaviour change reached by this diff, not edited by it.

Not in the diff but relevant:
- `frontend/src/hooks/useExecuteRequest.ts:497-503` — History send. Calls `redactSharedRequest(request, credentialKeys)`. Response headers at 503 still use `credentialKeys.headers` only (response rule, unchanged).
- `frontend/src/features/request/components/SaveAsExampleModal.tsx` (handleSubmit, ~62) — Save as Example request headers via `redactSharedRequest(executedRequest, maskKeys)`.
- `frontend/src/hooks/useOAuth2Token.ts:67` — the only caller of `redactTokenExchange`.
- `frontend/src/hooks/useRunScenarioSuite.ts` (~469-470) — Workflow run step: `redactSharedRequest(request, credentialKeys).url` only. Only the URL is stored; headers are not.
- `frontend/src/lib/importPostman.ts:2058-2064` — Postman import writes `request_headers` / `response_headers` as the file has them, with no masking. This is the gap the backlog entry documents.
- `frontend/src/lib/exportPostman.ts:329-340` — Postman export writes saved examples' headers as saved. It does no masking of its own.
- `backend/database/migrations/2026_10_26_000001_mask_credentials_in_saved_shared_copies.php:103,118` — backfill passes `[...$keys['headers'], 'cookie']` to `redactSharedResponseHeaders`. Same rule as the new code.
- `backend/database/migrations/2026_10_26_000001_mask_credentials_in_saved_shared_copies.php:195` — the only PHP caller of `redactSharedRequest` in app code. It passes `[]` headers, so the header change does not reach the migration.
- `backend/tests/Unit/Services/SharedCopyRedactorTest.php:61,114` and `frontend/src/lib/sharedCopyRedaction.parity.test.ts:68-69` — read the `redactSharedRequest` fixture cases.
- Backend stores request copies as received; no server-side masking at store time (no `redactSharedRequest` call under `backend/app` outside the service).
- `frontend/src/lib/headerDedupe.test.ts` and `frontend/src/hooks/useOAuth2Token.test.ts` — token-request tests; the latter is not in the diff.
- Graph staleness: `graphify affected` returned `frontend/src/lib/maskImportedExample.ts`, which does not exist in the repo (no tracked file by that name). Several component hits (ResponseViewer, JournalRow, ExampleManager, RequestPanel, ScratchpadPanel) were not confirmed to call `redactSharedRequest` by grep. Treat those graph hits as stale.

## CONTEXT PACK

#### frontend/src/lib/headerDedupe.ts:119-128 — `redactSharedRequest` (changed) now delegates headers to `redactSharedRequestHeaders`
```ts
export function redactSharedRequest<T extends { url: string; headers: Record<string, string> }>(
  request: T,
  credentialKeys: { headers: string[]; query: string[] },
): T {
  return {
    ...request,
    url: redactQueryParams(request.url, credentialKeys.query),
    headers: redactSharedRequestHeaders(request.headers, credentialKeys.headers),
  }
}
```

#### frontend/src/lib/headerDedupe.ts:147-168 — `redactSharedResponseHeaders` (unchanged) and new `redactSharedRequestHeaders`
```ts
export function redactSharedResponseHeaders(
  headers: Record<string, string>,
  credentialHeaders: string[],
): Record<string, string> {
  const masked = redactAuthorizationHeader(headers, [...credentialHeaders, 'set-cookie'])
  return Object.fromEntries(Object.entries(masked).map(([key, value]) => [
    key,
    looksSecretLike(key) && !NON_SECRET_RESPONSE_HEADERS.has(normalizeHeaderKey(key)) ? REDACTED_HEADER_VALUE : value,
  ]))
}

/**
 * A sent request's headers as they may be shown to other project members (UX-request-header-masking-gap):
 * the response header rule plus `Cookie` — `Authorization`, `Cookie`, the `credentialHeaders` the auth
 * injected and any header whose name looks like a credential (`X-Auth-Token`, `X-Session-Key`).
 */
export function redactSharedRequestHeaders(
  headers: Record<string, string>,
  credentialHeaders: string[],
): Record<string, string> {
  return redactSharedResponseHeaders(headers, [...credentialHeaders, 'cookie'])
}
```

#### frontend/src/lib/headerDedupe.ts:83-93 — `redactAuthorizationHeader` (unchanged; no longer called by `redactSharedRequest`/`redactTokenExchange` directly)
```ts
export function redactAuthorizationHeader(
  headers: Record<string, string>,
  /** Further credential header names to mask — e.g. an API-key auth's `X-API-Key`. */
  alsoRedact: string[] = [],
): Record<string, string> {
  const masked = new Set(['authorization', ...alsoRedact.map(normalizeHeaderKey)])
  const redacted: Record<string, string> = {}
  for (const [key, value] of Object.entries(headers)) {
    redacted[key] = masked.has(normalizeHeaderKey(key)) ? REDACTED_HEADER_VALUE : value
  }
  return redacted
}
```

#### frontend/src/lib/headerDedupe.ts:5-7 — `normalizeHeaderKey`
```ts
export function normalizeHeaderKey(key: string): string {
  return key.trim().toLowerCase()
}
```

#### frontend/src/lib/headerDedupe.ts:220-232 — `redactTokenExchange` (changed header line at 227)
```ts
export function redactTokenExchange<
  Req extends { headers: Record<string, string>; body: string | null },
  Res extends { headers: Record<string, string>; body: string },
>(request: Req, response: Res): { request: Req; response: Res } {
  return {
    request: {
      ...request,
      headers: redactSharedRequestHeaders(request.headers, []),
      body: request.body ? redactFormFields(request.body, TOKEN_REQUEST_SECRET_FIELDS) : request.body,
    },
    response: { ...response, body: redactTokenResponseBody(response.body, response.headers) },
  }
}
```

#### backend/app/Services/SharedCopyRedactor.php:144-160 — `redactSharedResponseHeaders` (unchanged; PHP twin of the TS rule)
```php
    public static function redactSharedResponseHeaders(array $headers, array $credentialHeaders): array
    {
        $masked = ['authorization', 'set-cookie'];
        foreach ($credentialHeaders as $name) {
            $masked[] = self::normalizeHeaderKey($name);
        }
        $result = [];
        foreach ($headers as $key => $value) {
            $key = (string) $key;
            $normalized = self::normalizeHeaderKey($key);
            $isCredential = in_array($normalized, $masked, true)
                || (self::looksSecretLike($key) && ! in_array($normalized, self::NON_SECRET_RESPONSE_HEADERS, true));
            $result[$key] = $isCredential ? self::REDACTED : $value;
        }

        return $result;
    }
```

#### backend/app/Services/SharedCopyRedactor.php:234-254 — `redactSharedRequest` (changed)
```php
    /**
     * A sent request's URL and headers as they may be stored where every project member can read them:
     * the headers get the response header rule plus `Cookie` (`Authorization`, `Cookie`, the
     * `$credentialKeys` headers and any credential-named header), and each `$credentialKeys` query
     * param's value is masked anywhere after the path (`?`, `&` or `#` starts a pair).
     *
     * @param  array<array-key, mixed>  $headers
     * @param  array{headers: list<string>, query: list<string>}  $credentialKeys
     * @return array{url: string, headers: array<string, mixed>}
     */
    public static function redactSharedRequest(string $url, array $headers, array $credentialKeys): array
    {
        self::raiseBacktrackLimit();

        return [
            'url' => self::redactQueryParams($url, $credentialKeys['query']),
            'headers' => self::redactSharedResponseHeaders($headers, [...$credentialKeys['headers'], 'cookie']),
        ];
    }
```

#### backend/app/Services/SharedCopyRedactor.php:30-75 (excerpt) — the credential-name regex, non-secret header list, and `looksSecretLike`
```php
    private const SECRET_LIKE_KEY = '/token|secret|password|passwd|auth|key|credential/i';
```
```php
    private const NON_SECRET_RESPONSE_HEADERS = [
        'www-authenticate',
        'proxy-authenticate',
        'access-control-allow-credentials',
        'x-oauth-scopes',
        'x-accepted-oauth-scopes',
    ];
```
```php
    public static function looksSecretLike(string $key): bool
    {
        return self::checked(preg_match(self::SECRET_LIKE_KEY, $key)) === 1;
    }
```

#### backend/app/Services/SharedCopyRedactor.php:372-375 — `normalizeHeaderKey`
```php
    private static function normalizeHeaderKey(string $key): string
    {
        return self::jsLowerCase(self::jsTrim($key));
    }
```

#### backend/tests/Fixtures/shared-copy-redaction.json:204-235 — `redactSharedRequest` fixture cases (new cases at 211-221)
```json
  "redactSharedRequest": [
    {
      "name": "Authorization and the auth's API key header",
      "request": { "url": "https://api.test/me", "headers": { "authorization": "Bearer real-token-123", "X-Client-Key": "ck-123456", "Accept": "*/*" } },
      "credentialKeys": { "headers": ["x-client-key"], "query": [] },
      "expected": { "url": "https://api.test/me", "headers": { "authorization": "[redacted]", "X-Client-Key": "[redacted]", "Accept": "*/*" } }
    },
    {
      "name": "Cookie and credential-named headers, the rest kept (UX-request-header-masking-gap)",
      "request": { "url": "https://api.test/me", "headers": { "Cookie": "sid=abc123", "x-auth-token": "t-123456", "X-Session-Key": "sk-1", "Proxy-Authorization": "Basic eDp5", "X-Tenant": "acme", "Content-Type": "application/json", "Accept": "*/*" } },
      "credentialKeys": { "headers": [], "query": [] },
      "expected": { "url": "https://api.test/me", "headers": { "Cookie": "[redacted]", "x-auth-token": "[redacted]", "X-Session-Key": "[redacted]", "Proxy-Authorization": "[redacted]", "X-Tenant": "acme", "Content-Type": "application/json", "Accept": "*/*" } }
    },
    {
      "name": "an auth-injected header with an ordinary name is masked beside Cookie",
      "request": { "url": "https://api.test/me", "headers": { "X-Tenant": "acme", "cookie": "a=b", "Accept": "*/*" } },
      "credentialKeys": { "headers": ["X-Tenant"], "query": [] },
      "expected": { "url": "https://api.test/me", "headers": { "X-Tenant": "[redacted]", "cookie": "[redacted]", "Accept": "*/*" } }
    },
    {
      "name": "an API key query param, also after a fragment",
      "request": { "url": "https://api.test/items?page=2&access_key=ak-999#top&access_key=ak-999", "headers": {} },
      "credentialKeys": { "headers": [], "query": ["access_key"] },
      "expected": { "url": "https://api.test/items?page=2&access_key=[redacted]#top&access_key=[redacted]", "headers": {} }
    },
    {
      "name": "a URL with no query",
      "request": { "url": "https://api.test/items", "headers": {} },
      "credentialKeys": { "headers": [], "query": ["access_key"] },
      "expected": { "url": "https://api.test/items", "headers": {} }
    }
  ],
```

#### frontend/src/hooks/useExecuteRequest.ts:490-504 — caller: History send (endpoint-scoped) uses `redactSharedRequest`
```ts
      // Shared, per-endpoint history is readable by any project member — mask the resolved
      // Authorization value (F-A10) and any API-key credential (header or query param)
      // before it's persisted, and the response's credentials too (HIST-MASK): a refreshed
      // token or session cookie in its headers, token fields in its body and any sent
      // credential it echoes; and the request body's credential fields and credential-named
      // variables (HIST-MASK-REQ), so a login's password isn't stored either. The dispatched
      // `request` above (and the client-only journal entry below) keep the real values.
      const shared = redactSharedRequest(request, credentialKeys)
      const sentValues = sentCredentialValues(request, credentialKeys)
      createHistoryEntry.mutate({
        method: request.method,
        url: shared.url,
        request_headers: shared.headers,
        request_body: redactSharedRequestBody(request.body, [...bodySecrets, ...sentValues]),
        response_status_code: result.response.status,
        response_headers: redactSharedResponseHeaders(result.response.headers, credentialKeys.headers),
```

#### frontend/src/features/request/components/SaveAsExampleModal.tsx:~62-72 — caller: Save as Example
```tsx
  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    const trimmedName = name.trim()
    if (!trimmedName) return

    // Use the actual executed request snapshot (resolved variables, injected auth), with
    // credentials masked — an Example is shared with the whole project.
    // A sent request is masked with the keys its Send used, which may differ from the
    // current Auth tab (switched after sending, unsaved).
    const executedRequest = prefill?.request ?? lastExecutedRequest
    const maskKeys = (!prefill?.request && sentCredentialKeys) || credentialKeys || { headers: [], query: [] }
    const sourceRequest = executedRequest ? redactSharedRequest(executedRequest, maskKeys) : null
```

#### frontend/src/hooks/useOAuth2Token.ts:67-82 — caller: OAuth 2.0 token request History row (`redactTokenExchange`)
```ts
  const recordTokenRequest = useCallback(async (request: ExecutionRequest, response: ExecutionResponse) => {
    if (endpointId) {
      const shared = redactTokenExchange(request, response)
      try {
        await createRequestHistoryEntry(endpointId, {
          kind: 'oauth2_token',
          method: request.method,
          url: request.url,
          request_headers: shared.request.headers,
          request_body: shared.request.body,
          response_status_code: response.status,
          response_headers: redactSharedResponseHeaders(response.headers, []),
          response_body: shared.response.body,
          duration_ms: response.durationMs,
        })
        void queryClient.invalidateQueries({ queryKey: requestHistoryQueryKey(endpointId) })
      } catch {
        // History is a record, not part of the fetch — a failed write never fails the token.
      }
      return
    }
```

#### frontend/src/hooks/useRunScenarioSuite.ts:~466-470 — caller: Workflow run step (URL only is stored)
```ts
      const inherited = inheritedFor(step)
      const credentialKeys = authInjectionKeys(step.auth_type, step.auth_config, inherited.authType, inherited.authConfig)
      recordStepRequest(suite.id, step.id, { method: step.method, url: redactSharedRequest(request, credentialKeys).url })
      // Kept on the run so the Run view and History mask what comes back the same way.
      recordSentCredentials(suite.id, sentCredentialValues(request, credentialKeys))
```

#### backend/database/migrations/2026_10_26_000001_mask_credentials_in_saved_shared_copies.php:101-106 — backfill: same header rule as the new code (parity by construction)
```php
            return [
                'url' => $this->maskedUrl($row->url, $keys),
                'request_headers' => $this->maskedHeaders($row->request_headers, [...$keys['headers'], 'cookie']),
                'request_body' => $this->maskedRequestBody($row->request_body),
                'response_headers' => $this->maskedHeaders($row->response_headers, []),
```

#### frontend/src/lib/historyRestore.ts:268-281 — Load into Run: masked recorded headers are dropped unless the tab has its own row (affected by newly masked names)
```ts
  // ── Headers ─────────────────────────────────────────────────────────────
  const recordedHeaders = Object.entries(entry.request.headers)
  const headers: RequestHeader[] = []
  for (const [key, value] of recordedHeaders) {
    // Only an enabled row can have produced a recorded header — a disabled one was never
    // sent, so the recorded value came from a project default or auth instead.
    const existing = current.headers.find((h) => h.enabled && sameKey(h.key, key))
    if (value === REDACTED_HEADER_VALUE) {
      // The real value was never stored — the user's own row (if any) is the best we have.
      if (existing) headers.push(existing)
      continue
    }
```

#### frontend/src/lib/headerDedupe.test.ts:123-132 and 195-203 — the unit tests added for the new rule (for the reviewer's coverage check)
```ts
  it('masks Cookie and credential-named request headers, keeping ordinary ones (UX-request-header-masking-gap)', () => {
    const shared = redactSharedRequest(
      { url: 'https://h/x', headers: { Cookie: 'sid=abc', 'X-Auth-Token': 't1', 'X-Session-Key': 'k1', 'Content-Type': 'application/json', 'X-Request-Id': 'r1' } },
      { headers: [], query: [] },
    )
    expect(shared.headers).toEqual({
      Cookie: '[redacted]', 'X-Auth-Token': '[redacted]', 'X-Session-Key': '[redacted]', 'Content-Type': 'application/json', 'X-Request-Id': 'r1',
    })
  })
```
```ts
  it('masks a cookie or credential-named header on the token request too', () => {
    const { request: shared } = redactTokenExchange(
      { ...request, headers: { Cookie: 'sid=abc', 'X-Client-Key': 'ck-1', Accept: 'application/json' } },
      { headers: {}, body: '' },
    )

    expect(shared.headers).toEqual({ Cookie: '[redacted]', 'X-Client-Key': '[redacted]', Accept: 'application/json' })
  })
```

#### Test wiring (for the reviewer)
- `backend/tests/Unit/Services/SharedCopyRedactorTest.php:61` loads `redactSharedRequest` cases from the fixture; `:114` calls `SharedCopyRedactor::redactSharedRequest($case['request']['url'], $case['request']['headers'], $case['credentialKeys'])`.
- `frontend/src/lib/sharedCopyRedaction.parity.test.ts:68-69` runs the same fixture cases through `redactSharedRequest` and `toEqual`.

## RULE FINDINGS (from the sweeper)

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

## The diff

```diff
diff --git a/README.md b/README.md
index 7df0d9d1..83f70949 100644
--- a/README.md
+++ b/README.md
@@ -321,7 +321,7 @@ Open an endpoint tab, then use the sub-tabs in the request panel. A tab opens on
 - An Example saved this way also captures a lightweight snapshot of the endpoint's DTO/Resource field names+types, its response shape and its additional response fields at the moment it was saved. If the contract later changes (a field added, removed, or retyped, or the response shape changed), the Example is flagged as stale in the list with a visible "Contract changed" label naming what changed (and the same detail repeated in a banner when the example is expanded) — a heads-up that the saved example may no longer represent the current contract, not a blocker.
 
 ### History
-- Endpoint tab → **History** view tab (the Request Journal) — every sent request against that endpoint is logged server-side (so it's visible to every teammate on the project, not just your browser — which is why credentials are saved masked as `[redacted]`: any `Authorization` header and the API key your auth adds, as a header or query param, and in the response the credential headers (`Authorization`, `Set-Cookie`, `X-Auth-Token`…), every token field in the body (`access_token`, `password`…) and any sent credential it echoes, and in the request body every credential field (`password`, `client_secret`, `token`…) and the value of any variable named like a credential (`{{password}}`); entries saved before this masking began had their credential headers, the auth's URL API key, and password and token fields masked on 2026-10-26, and Save as Example masks them the same way). An OAuth 2.0 token request is recorded as its own **Token request** row just before the request that needed it, with the client secret, the returned tokens and the Basic client header masked; it has no Load into Run or Save as Example. History is capped at the most recent 50 entries **per endpoint**. Click a row to expand the recorded request and response — bodies open in a **Readable** view with a **Readable | JSON** toggle — and **Load into Run** to reload that request into the runner — rebased onto the endpoint's own path (recorded path-param and query values filled in, Base URL never baked in), keeping any `{{variable}}` that still resolves to what was sent, leaving out headers Postboy injects itself (project defaults, auth, default Content-Type) and masked `[redacted]` credentials (a masked body field takes your tab's own value back, such as its `{{password}}` row; one your tab doesn't have stays `[redacted]`, and Send stops with a note naming it, with **Send anyway**), and keeping the body's Form/Urlencoded/Raw mode when it fits. A scratchpad tab with no saved endpoint still logs locally only, since there's no endpoint to scope it to server-side. **Clear** asks for confirmation before wiping the log — it cannot be undone. With more than one login in the project, a request sent with an inherited login names it on its row (*Seller*, *Buyer*); rows from before, requests with the endpoint's own auth or no auth, and projects with a single login show none. Each new row also records who sent it: once a teammate has sent to the endpoint, rows show the sender (*You* for your own) and **Mine | Everyone** (default Everyone) filters them; rows from before show no sender.
+- Endpoint tab → **History** view tab (the Request Journal) — every sent request against that endpoint is logged server-side (so it's visible to every teammate on the project, not just your browser — which is why credentials are saved masked as `[redacted]`: any `Authorization` or `Cookie` header, any request header named like a credential (`X-Auth-Token`, `X-Session-Key`) and the API key your auth adds, as a header or query param, and in the response the credential headers (`Authorization`, `Set-Cookie`, `X-Auth-Token`…), every token field in the body (`access_token`, `password`…) and any sent credential it echoes, and in the request body every credential field (`password`, `client_secret`, `token`…) and the value of any variable named like a credential (`{{password}}`); entries saved before this masking began had their credential headers, the auth's URL API key, and password and token fields masked on 2026-10-26, and Save as Example masks them the same way). An OAuth 2.0 token request is recorded as its own **Token request** row just before the request that needed it, with the client secret, the returned tokens and the Basic client header masked; it has no Load into Run or Save as Example. History is capped at the most recent 50 entries **per endpoint**. Click a row to expand the recorded request and response — bodies open in a **Readable** view with a **Readable | JSON** toggle — and **Load into Run** to reload that request into the runner — rebased onto the endpoint's own path (recorded path-param and query values filled in, Base URL never baked in), keeping any `{{variable}}` that still resolves to what was sent, leaving out headers Postboy injects itself (project defaults, auth, default Content-Type) and masked `[redacted]` credentials (a masked body field takes your tab's own value back, such as its `{{password}}` row; one your tab doesn't have stays `[redacted]`, and Send stops with a note naming it, with **Send anyway**), and keeping the body's Form/Urlencoded/Raw mode when it fits. A scratchpad tab with no saved endpoint still logs locally only, since there's no endpoint to scope it to server-side. **Clear** asks for confirmation before wiping the log — it cannot be undone. With more than one login in the project, a request sent with an inherited login names it on its row (*Seller*, *Buyer*); rows from before, requests with the endpoint's own auth or no auth, and projects with a single login show none. Each new row also records who sent it: once a teammate has sent to the endpoint, rows show the sender (*You* for your own) and **Mine | Everyone** (default Everyone) filters them; rows from before show no sender.
 
 ### Environments & Variables
 - **Switch active environment** — dropdown in the top bar (also offers **New environment…**, which opens the Variables panel's Project tab). The project's environments are shared with everyone on it, but which one is active is your own choice: switching never changes a teammate's active environment, and a browser or the desktop app you haven't picked in yet starts on the one you last picked in that project. Choosing **No Environment** here keeps it off for you on this browser. To differ from the shared values (your own login, say), create a personal override — hover any `{{variable}}` and type your value, or use the Variables panel's Global tab (below); it applies only to you, in the active environment or in all of them, and wins over the environment's value.
diff --git a/backend/app/Services/SharedCopyRedactor.php b/backend/app/Services/SharedCopyRedactor.php
index 182eb604..23836318 100644
--- a/backend/app/Services/SharedCopyRedactor.php
+++ b/backend/app/Services/SharedCopyRedactor.php
@@ -234,8 +234,9 @@ public static function authInjectionKeys(?string $authType, ?array $authConfig,
 
     /**
      * A sent request's URL and headers as they may be stored where every project member can read them:
-     * `Authorization` and the `$credentialKeys` headers become `[redacted]`, and so does each
-     * `$credentialKeys` query param's value anywhere after the path (`?`, `&` or `#` starts a pair).
+     * the headers get the response header rule plus `Cookie` (`Authorization`, `Cookie`, the
+     * `$credentialKeys` headers and any credential-named header), and each `$credentialKeys` query
+     * param's value is masked anywhere after the path (`?`, `&` or `#` starts a pair).
      *
      * @param  array<array-key, mixed>  $headers
      * @param  array{headers: list<string>, query: list<string>}  $credentialKeys
@@ -244,17 +245,11 @@ public static function authInjectionKeys(?string $authType, ?array $authConfig,
     public static function redactSharedRequest(string $url, array $headers, array $credentialKeys): array
     {
         self::raiseBacktrackLimit();
-        $masked = ['authorization'];
-        foreach ($credentialKeys['headers'] as $name) {
-            $masked[] = self::normalizeHeaderKey($name);
-        }
-        $result = [];
-        foreach ($headers as $key => $value) {
-            $key = (string) $key;
-            $result[$key] = in_array(self::normalizeHeaderKey($key), $masked, true) ? self::REDACTED : $value;
-        }
 
-        return ['url' => self::redactQueryParams($url, $credentialKeys['query']), 'headers' => $result];
+        return [
+            'url' => self::redactQueryParams($url, $credentialKeys['query']),
+            'headers' => self::redactSharedResponseHeaders($headers, [...$credentialKeys['headers'], 'cookie']),
+        ];
     }
 
     /** @param  list<string>  $keys */
diff --git a/backend/tests/Fixtures/shared-copy-redaction.json b/backend/tests/Fixtures/shared-copy-redaction.json
index 18ba1489..565ae580 100644
--- a/backend/tests/Fixtures/shared-copy-redaction.json
+++ b/backend/tests/Fixtures/shared-copy-redaction.json
@@ -208,6 +208,18 @@
       "credentialKeys": { "headers": ["x-client-key"], "query": [] },
       "expected": { "url": "https://api.test/me", "headers": { "authorization": "[redacted]", "X-Client-Key": "[redacted]", "Accept": "*/*" } }
     },
+    {
+      "name": "Cookie and credential-named headers, the rest kept (UX-request-header-masking-gap)",
+      "request": { "url": "https://api.test/me", "headers": { "Cookie": "sid=abc123", "x-auth-token": "t-123456", "X-Session-Key": "sk-1", "Proxy-Authorization": "Basic eDp5", "X-Tenant": "acme", "Content-Type": "application/json", "Accept": "*/*" } },
+      "credentialKeys": { "headers": [], "query": [] },
+      "expected": { "url": "https://api.test/me", "headers": { "Cookie": "[redacted]", "x-auth-token": "[redacted]", "X-Session-Key": "[redacted]", "Proxy-Authorization": "[redacted]", "X-Tenant": "acme", "Content-Type": "application/json", "Accept": "*/*" } }
+    },
+    {
+      "name": "an auth-injected header with an ordinary name is masked beside Cookie",
+      "request": { "url": "https://api.test/me", "headers": { "X-Tenant": "acme", "cookie": "a=b", "Accept": "*/*" } },
+      "credentialKeys": { "headers": ["X-Tenant"], "query": [] },
+      "expected": { "url": "https://api.test/me", "headers": { "X-Tenant": "[redacted]", "cookie": "[redacted]", "Accept": "*/*" } }
+    },
     {
       "name": "an API key query param, also after a fragment",
       "request": { "url": "https://api.test/items?page=2&access_key=ak-999#top&access_key=ak-999", "headers": {} },
diff --git a/docs/backlog.md b/docs/backlog.md
index f66cf919..0fd21139 100644
--- a/docs/backlog.md
+++ b/docs/backlog.md
@@ -88,7 +88,7 @@ Ranked in `docs/product/priorities.md`.
 **Recommended shape:** make the area · login name a small menu with that area's logins (the switcher's statuses and **Log in again**), reusing `useLoginSwitch`, so a role is switched where the request is being looked at.
 
 ### UX-request-header-masking-gap New History rows mask fewer request headers than the backfill did
-**Status:** proposed. **Found:** 2026-10-26 by the code review of HIST-MASK B. **Level:** P2. **Size:** S.
+**Status:** SHIPPED 2026-10-29 as recommended (`redactSharedRequestHeaders` in `headerDedupe.ts` and the same rule in `SharedCopyRedactor::redactSharedRequest`; applies to History, Save as Example and the OAuth 2.0 token request's History row; two cases added to the shared fixture). Not covered: headers of an example imported from a Postman file are stored as the file has them. **Found:** 2026-10-26 by the code review of HIST-MASK B. **Level:** P2. **Size:** S.
 **Problem:** the HIST-MASK B backfill masked old rows' `Cookie` and credential-named request headers (`X-Auth-Token`, `X-Session-Key`), but new History rows and Examples mask only `Authorization` and the header the endpoint's auth adds (`redactSharedRequest`). A session cookie or a hand-typed token header sent today is stored in clear and readable by every member.
 **Recommended shape:** mask a shared request copy's headers with the response header rule (`redactSharedResponseHeaders` plus `Cookie`), the same rule the backfill used, and add the case to the shared fixture so both sides stay equal.
 
diff --git a/docs/handbook/technical/history.md b/docs/handbook/technical/history.md
index b52771ba..d93646c4 100644
--- a/docs/handbook/technical/history.md
+++ b/docs/handbook/technical/history.md
@@ -6,7 +6,7 @@ Companion to the [History user guide](../user-guide/history.md). Prefer pictures
 
 ## What gets stored, and where
 
-A history entry is created server-side, per Endpoint, immediately after a request against that endpoint finishes: method, URL, request headers, request body, response status code, response headers, response body, and duration in milliseconds. It's a full, literal record of exactly what went out and what came back — not a summary — with one exception: credentials are written as `[redacted]` rather than their real values, since history is visible to every project member (see below). That covers any `Authorization` header (matched by name, wherever it came from) and the API key the request's effective auth injected — its header, or its query parameter in the recorded URL. The response is masked as well (HIST-MASK): its headers through `redactSharedResponseHeaders` (`Authorization`, `Set-Cookie`, the auth's credential header and any credential-named header, the same rule as Save as Example), and its body through `redactSharedResponseBody` (`lib/scenarioRunRedaction.ts`), the Workflow run History rule: the value of every credential-named JSON field (`access_token`, `refreshToken`, `password`, `apiKey`, `secret`…, matched ignoring case, `_` and `-`) and every credential the request sent (`sentCredentialValues`) is replaced wherever it appears, one decoded JSON string literal at a time, so numbers and the rest of the body stay as received; values shorter than 6 characters are not searched for. The masking happens in the browser, before the entry is sent to the server; the actual dispatched request and the response pane are unaffected, and the real value is never recoverable from History afterwards. The request body is masked too (HIST-MASK-REQ) through `redactSharedRequestBody`: every credential-named field's string value (the response rule widened for request forms: the name, ignoring case, `_` and `-`, contains `password`, `passwd` or `secret`, is `pwd`, or ends in `token`, `apikey` or `privatekey`, so `current_password` and `new_password_confirmation` count; JSON anywhere in the body or `a=b` form pairs) becomes `[redacted]` where it stands, whatever its length, and the values of the credential-named variables the body template used (`{{password}}`, `{{apiKey}}`, by the `looksSecretLike` name rule, collected by `buildExecutionRequest` as `bodySecretValues`) plus the sent credentials are masked wherever they appear as a string value (6 characters or more; JSON keys are never rewritten). Entries stored before then (2026-10-22 for the response, 2026-10-24 for the request body) were masked by the one-off migration `2026_10_26_000001_mask_credentials_in_saved_shared_copies` (HIST-MASK B), with the frontend's rules ported to PHP in `App\Services\SharedCopyRedactor`. It masks the request headers more broadly than new rows do: new History rows and Examples mask only `Authorization` and the endpoint's auth header (`redactSharedRequest`), while the backfill uses the response header rule on them (proposed for new rows as UX-request-header-masking-gap). It masks the request headers by name (`Authorization` was stored in clear until 2026-08-18, and an Example's `Authorization` and API key until 2026-09-25): `Authorization`, `Cookie`, the header the endpoint's current effective auth injects (`authInjectionKeys`) and any credential-named header, with the response header rule; that auth's API-key query param in the URL (and an Example's `request_query_params`); the request body's credential fields; and the response's credential headers and body fields. A stored row no longer has the variable values or sent credentials its Send knew, so a secret sent under an ordinary field, header or query name (one `looksSecretLike` doesn't match) stays as stored. Generated "From contract" examples are skipped. The migration reads one row at a time and stops on a regex failure instead of skipping a row. `backend/tests/Fixtures/shared-copy-redaction.json` holds cases that both the frontend suite (`sharedCopyRedaction.parity.test.ts`) and PHPUnit (`SharedCopyRedactorTest`) run, so the two copies of the rules can't drift. Saving a sent request as an Example applies the same masking, request and response body included; the tab's `lastExecutedBodySecrets` carries the variable values to it. An OAuth 2.0 token entry's response headers go through the same header rule.
+A history entry is created server-side, per Endpoint, immediately after a request against that endpoint finishes: method, URL, request headers, request body, response status code, response headers, response body, and duration in milliseconds. It's a full, literal record of exactly what went out and what came back — not a summary — with one exception: credentials are written as `[redacted]` rather than their real values, since history is visible to every project member (see below). That covers any `Authorization` header (matched by name, wherever it came from) and the API key the request's effective auth injected — its header, or its query parameter in the recorded URL. The response is masked as well (HIST-MASK): its headers through `redactSharedResponseHeaders` (`Authorization`, `Set-Cookie`, the auth's credential header and any credential-named header, the same rule as Save as Example), and its body through `redactSharedResponseBody` (`lib/scenarioRunRedaction.ts`), the Workflow run History rule: the value of every credential-named JSON field (`access_token`, `refreshToken`, `password`, `apiKey`, `secret`…, matched ignoring case, `_` and `-`) and every credential the request sent (`sentCredentialValues`) is replaced wherever it appears, one decoded JSON string literal at a time, so numbers and the rest of the body stay as received; values shorter than 6 characters are not searched for. The masking happens in the browser, before the entry is sent to the server; the actual dispatched request and the response pane are unaffected, and the real value is never recoverable from History afterwards. The request body is masked too (HIST-MASK-REQ) through `redactSharedRequestBody`: every credential-named field's string value (the response rule widened for request forms: the name, ignoring case, `_` and `-`, contains `password`, `passwd` or `secret`, is `pwd`, or ends in `token`, `apikey` or `privatekey`, so `current_password` and `new_password_confirmation` count; JSON anywhere in the body or `a=b` form pairs) becomes `[redacted]` where it stands, whatever its length, and the values of the credential-named variables the body template used (`{{password}}`, `{{apiKey}}`, by the `looksSecretLike` name rule, collected by `buildExecutionRequest` as `bodySecretValues`) plus the sent credentials are masked wherever they appear as a string value (6 characters or more; JSON keys are never rewritten). Entries stored before then (2026-10-22 for the response, 2026-10-24 for the request body) were masked by the one-off migration `2026_10_26_000001_mask_credentials_in_saved_shared_copies` (HIST-MASK B), with the frontend's rules ported to PHP in `App\Services\SharedCopyRedactor`. New rows and the backfill mask a request's headers by the same rule (UX-request-header-masking-gap): `redactSharedRequest` applies `redactSharedRequestHeaders`, the response header rule plus `Cookie`, to every path that stores a shared request copy (History, Save as Example, the OAuth 2.0 token request's History row), so `Cookie` and a hand-typed `X-Auth-Token` or `X-Session-Key` are masked as they are sent; the shared fixture holds the cases. The backfill masks the request headers by name (`Authorization` was stored in clear until 2026-08-18, and an Example's `Authorization` and API key until 2026-09-25): `Authorization`, `Cookie`, the header the endpoint's current effective auth injects (`authInjectionKeys`) and any credential-named header, with the response header rule; that auth's API-key query param in the URL (and an Example's `request_query_params`); the request body's credential fields; and the response's credential headers and body fields. A stored row no longer has the variable values or sent credentials its Send knew, so a secret sent under an ordinary field, header or query name (one `looksSecretLike` doesn't match) stays as stored. Generated "From contract" examples are skipped. The migration reads one row at a time and stops on a regex failure instead of skipping a row. `backend/tests/Fixtures/shared-copy-redaction.json` holds cases that both the frontend suite (`sharedCopyRedaction.parity.test.ts`) and PHPUnit (`SharedCopyRedactorTest`) run, so the two copies of the rules can't drift. Saving a sent request as an Example applies the same masking, request and response body included; the tab's `lastExecutedBodySecrets` carries the variable values to it. An OAuth 2.0 token entry's response headers go through the same header rule.
 
 `request_history_entries.auth_login_name` (AUTH-AREAS-5, ADR 039 §8) is a nullable string: the name of the login the request was sent with, a snapshot so a renamed or deleted login doesn't change it. `RequestHistoryEntryResource` returns it as `auth_login_name`; the store request accepts it (`sometimes`, nullable, up to 255 characters). The client sets it only when the request's Auth was `inherit` and resolved to a login that sends auth, the project has more than one login, and neither the Base URL toggle nor an explicit `Authorization` header replaced it; otherwise the field is left out. Rows saved before it, and requests with no login, return `null`, and `JournalRow` shows a name chip only when there is one. 
 
diff --git a/docs/handbook/user-guide/endpoints.md b/docs/handbook/user-guide/endpoints.md
index f736fca8..66c9882a 100644
--- a/docs/handbook/user-guide/endpoints.md
+++ b/docs/handbook/user-guide/endpoints.md
@@ -124,7 +124,7 @@ Once you've defined a contract, Postboy checks your *actual* responses against i
 
 ## 6. Examples
 
-After a successful send, **Save as Example** stores a documented request/response pair you can browse and replay later from the Examples tab. The response's headers are saved with it, credentials masked as `[redacted]`: an `Authorization` header (some APIs return a refreshed token there), `Set-Cookie`, the API key header your auth sends, and any header whose name contains token, secret, password, auth, key or credential, such as `X-Auth-Token`. `WWW-Authenticate`, `Proxy-Authenticate`, `Access-Control-Allow-Credentials`, `X-OAuth-Scopes` and `X-Accepted-OAuth-Scopes` are kept, since they hold no secret. The response body is masked the same way: every token field (`access_token`, `refreshToken`, `password`, `apiKey`…) and any credential you sent that it echoes back, so a login's example doesn't keep (or export) its token. The request body is masked too: every credential field (`password`, `current_password`, `new_password`, `client_secret`, `token`…) and the value of any variable named like a credential (`{{password}}`, `{{apiKey}}`) wherever the body used it. A body that isn't JSON (plain text, a CSV, an HTML page) is kept as text. Since every project member can read Examples, the saved request's credentials are masked as `[redacted]` — any `Authorization` header and the API key your auth adds — and opening the example lets your auth settings supply the real ones. Deleting an example shows a toast with an **Undo** button that re-creates it. Postboy also snapshots the DTO/Resource field list, the response shape and the additional response fields at the moment you saved it — if the contract changes afterward (a field added, removed, or retyped, or the response switched between single, list and paginated or in or out of `data`), the saved Example gets flagged as stale in the list with a visible "Contract changed" label (and the same explanation repeated in a banner when you expand the example). It's a heads-up, not a blocker — the example still works, it's just telling you the contract has moved since you captured it.
+After a successful send, **Save as Example** stores a documented request/response pair you can browse and replay later from the Examples tab. The response's headers are saved with it, credentials masked as `[redacted]`: an `Authorization` header (some APIs return a refreshed token there), `Set-Cookie`, the API key header your auth sends, and any header whose name contains token, secret, password, auth, key or credential, such as `X-Auth-Token`. `WWW-Authenticate`, `Proxy-Authenticate`, `Access-Control-Allow-Credentials`, `X-OAuth-Scopes` and `X-Accepted-OAuth-Scopes` are kept, since they hold no secret. The response body is masked the same way: every token field (`access_token`, `refreshToken`, `password`, `apiKey`…) and any credential you sent that it echoes back, so a login's example doesn't keep (or export) its token. The request body is masked too: every credential field (`password`, `current_password`, `new_password`, `client_secret`, `token`…) and the value of any variable named like a credential (`{{password}}`, `{{apiKey}}`) wherever the body used it. A body that isn't JSON (plain text, a CSV, an HTML page) is kept as text. Since every project member can read Examples, the saved request's credentials are masked as `[redacted]` — any `Authorization` or `Cookie` header, any request header named like a credential (such as `X-Auth-Token` or `X-Session-Key`) and the API key your auth adds — and opening the example lets your auth settings supply the real ones. Deleting an example shows a toast with an **Undo** button that re-creates it. Postboy also snapshots the DTO/Resource field list, the response shape and the additional response fields at the moment you saved it — if the contract changes afterward (a field added, removed, or retyped, or the response switched between single, list and paginated or in or out of `data`), the saved Example gets flagged as stale in the list with a visible "Contract changed" label (and the same explanation repeated in a banner when you expand the example). It's a heads-up, not a blocker — the example still works, it's just telling you the contract has moved since you captured it.
 
 **Generated examples on synced endpoints.** In a project whose backend pushes its contract (an integration), every synced endpoint has a **From contract** example at the top of the list, so there is something to read before anyone has sent a request. Every push builds it again from the contract: the request with sample values (a field's example, else its default, else a placeholder such as `0` or empty text) and the required query params, and the success response, with its status code and the response Resource exactly as the endpoint returns it (inside `data`, as a list or as a paginated page, with the extra keys beside it). If the request has required fields there is also **From contract · validation error**, the 422 response you get when none of them is sent. When the API's OpenAPI document gives a request or response example of its own, that is shown instead of the samples. These examples are tagged **Generated** with a lock: you can open and send them, but not edit or delete them, because the next push would rewrite them. Save a real response as an example to keep your own; saved examples are never changed by a push. If the project's integration is deleted, they become ordinary examples you can edit; once edited an example is yours, and if the integration comes back, pushes leave it alone and generate a new one beside it. The project's **Contract Health** tab counts only the examples people saved, not the generated ones.
 
diff --git a/docs/handbook/user-guide/history.md b/docs/handbook/user-guide/history.md
index d3b49cb1..d89113c2 100644
--- a/docs/handbook/user-guide/history.md
+++ b/docs/handbook/user-guide/history.md
@@ -5,7 +5,7 @@
 Every time you send a request, Postboy keeps a record of it — so you (and your teammates) can look back at what was actually sent and received, without re-running anything.
 
 - **Where to find it** — open a saved Endpoint's tab, then its **History** view. You'll see the most recent requests sent against that endpoint, newest first.
-- **What's recorded** — the method and URL, the headers and body you sent, and the response's status, headers, and body, plus how long it took. Credentials are masked as `[redacted]` before they're saved — any `Authorization` header, plus the API key your auth adds (its header or its query parameter) — since anyone on the project can see this history; the request itself still sends the real values. The response is masked too: the same headers Save as Example masks (`Authorization`, `Set-Cookie`, a header named like a token such as `X-Auth-Token`), every token field in the body (`access_token`, `refreshToken`, `password`, `apiKey`…), and any credential you sent that the response echoes back. The request body is masked as well: every credential field (`password`, `current_password`, `new_password`, `client_secret`, `token`, `apiKey`…, in a JSON or form body) and the value of any variable named like a credential (`{{password}}`, `{{apiKey}}`) wherever the body used it. The response pane still shows what you received. Entries saved before this masking began were masked on 2026-10-26: their `Authorization`, `Cookie` and other credential-named request headers, the API key your endpoint's auth puts in the URL, password and token fields in the request body, and credential headers and token fields in the response now read `[redacted]`, and the real values are gone for good. What an old entry can't show was a secret is left as it was: a value sent under an ordinary name, such as a password in a field called `pin` or a token in a query param your auth doesn't add.
+- **What's recorded** — the method and URL, the headers and body you sent, and the response's status, headers, and body, plus how long it took. Credentials are masked as `[redacted]` before they're saved — any `Authorization` or `Cookie` header, the API key your auth adds (its header or its query parameter) and any request header named like a credential (one whose name contains token, secret, password, auth, key or credential, such as `X-Auth-Token` or `X-Session-Key`) — since anyone on the project can see this history; the request itself still sends the real values. The response is masked too: the same headers Save as Example masks (`Authorization`, `Set-Cookie`, a header named like a token such as `X-Auth-Token`), every token field in the body (`access_token`, `refreshToken`, `password`, `apiKey`…), and any credential you sent that the response echoes back. The request body is masked as well: every credential field (`password`, `current_password`, `new_password`, `client_secret`, `token`, `apiKey`…, in a JSON or form body) and the value of any variable named like a credential (`{{password}}`, `{{apiKey}}`) wherever the body used it. The response pane still shows what you received. Entries saved before this masking began were masked on 2026-10-26: their `Authorization`, `Cookie` and other credential-named request headers, the API key your endpoint's auth puts in the URL, password and token fields in the request body, and credential headers and token fields in the response now read `[redacted]`, and the real values are gone for good. What an old entry can't show was a secret is left as it was: a value sent under an ordinary name, such as a password in a field called `pin` or a token in a query param your auth doesn't add.
 - **Which login sent it** — once the project has more than one login, a request that sent an inherited login shows that login's name on its row (*Seller*, *Buyer*), recorded as the name it had when the request went out, so renaming or deleting the login later doesn't change it. Rows saved before this, requests sent with the endpoint's own auth or no auth, and projects with a single login show no name.
 - **Who sent it** — each new row records the member who sent it. Once more than one person has sent requests to an endpoint, rows show the sender's name (*You* for your own), beside the login name, and **Mine | Everyone** appears in the History header. **Everyone** is the default and shows the whole shared History; **Mine** shows only what you sent, and says so when that leaves nothing. Your choice stays until you reload, across endpoints and views. Rows saved before this recorded no sender, so they carry no name and only show under **Everyone**, and when a member's Postboy account is deleted their rows keep the request but lose the name (removing someone from a project keeps it). The 50-entry cap is shared by everyone on the endpoint, so **Mine** filters those 50, not 50 of your own. A project where only you send requests shows no names and no filter.
 - **Token requests** — when an endpoint uses OAuth 2.0 and Postboy fetches a token for it, that token request gets its own row labelled **Token request**, just before the request that needed it. Its client secret, Basic client header and the tokens it got back are masked. A token request has no **Load into Run** or **Save as Example**, since it isn't a request to this endpoint.
diff --git a/docs/handbook/user-guide/visual-guide-history.md b/docs/handbook/user-guide/visual-guide-history.md
index e3cf7a39..0b806832 100644
--- a/docs/handbook/user-guide/visual-guide-history.md
+++ b/docs/handbook/user-guide/visual-guide-history.md
@@ -142,7 +142,8 @@ project's inherited headers — and it shows `[redacted]` instead of the real va
 <summary>⚙ Technical note</summary>
 
 `Authorization` is masked by header name (case-insensitive), wherever it came from — Project
-Default Auth, an endpoint's own auth config, or (as captured here) a header you typed by hand. An
+Default Auth, an endpoint's own auth config, or (as captured here) a header you typed by hand;
+`Cookie` and any header named like a credential (`X-Auth-Token`, `X-Session-Key`) are masked the same way. An
 API-key auth's credential is masked by the name that auth config injects: its header name, or its
 query parameter name in the recorded URL. The dispatched request itself is completely unaffected;
 the real credential is sent to the actual API exactly as configured. Only the copy written to the
diff --git a/docs/product/features.md b/docs/product/features.md
index 3b05e3b1..68b91ce4 100644
--- a/docs/product/features.md
+++ b/docs/product/features.md
@@ -34,7 +34,7 @@ What a user can do in Postboy today, in user terms, with the job each feature se
 - **Request DTO and Response Resource** per endpoint, single-level Resource inheritance, Object/List/Paginated shapes. (endpoints)
 - **Drift check** on every response, Contract Health on the summary card and per project. (endpoints)
 - **Examples**: Save as Example with headers and text bodies, credentials in request and response headers, token fields in the response body (HIST-MASK) and credential fields and credential-named variables in the request body (HIST-MASK-REQ) masked (rows saved before then masked the same way on 2026-10-26, request headers and API keys included, HIST-MASK B), Open puts the endpoint's `{{password}}` back; stale flag when the contract changes; generated "From contract" examples on synced endpoints. (endpoints, f5afff0, 8643ff5)
-- **History**: every send per endpoint, server-side, visible to members, credentials masked in requests and responses (headers, body token fields, echoed credentials; rows from 2026-10-22 on, HIST-MASK); request bodies mask credential fields and credential-named variables' values, and Load into Run puts the tab's `{{password}}` back (rows from 2026-10-24 on, HIST-MASK-REQ); rows saved before then masked the same way on 2026-10-26, request headers and API keys included (HIST-MASK B). A Send whose request still holds `[redacted]` stops and names the field, with **Send anyway** (UX-send-redacted-placeholder). (history)
+- **History**: every send per endpoint, server-side, visible to members, credentials masked in requests and responses (headers, body token fields, echoed credentials; rows from 2026-10-22 on, HIST-MASK); request bodies mask credential fields and credential-named variables' values, and Load into Run puts the tab's `{{password}}` back (rows from 2026-10-24 on, HIST-MASK-REQ); rows saved before then masked the same way on 2026-10-26, request headers and API keys included (HIST-MASK B); new rows mask `Cookie` and credential-named request headers the same way (UX-request-header-masking-gap). A Send whose request still holds `[redacted]` stops and names the field, with **Send anyway** (UX-send-redacted-placeholder). (history)
 
 ## Environments and variables
 - **Shared environments with synced keys, compare view, PROD guard** (confirm once per login before writes). (project-management)
diff --git a/docs/product/priorities.md b/docs/product/priorities.md
index 83fff3b6..a42ef779 100644
--- a/docs/product/priorities.md
+++ b/docs/product/priorities.md
@@ -42,7 +42,7 @@ Last ranked: 2026-10-26, after the owner settled AUTH-PROFILES (ADR 039) and eve
 | 30 | UX-move-dialog-extra-step, UX-token-pointer-when-configured, UX-sidebar-same-name-projects, UX-export-help-wall, UX-scratchpad-no-base-url-chip, UX-project-create-side-effects | P3 | S | promoted (2026-10-26) | Small fixes from the 2026-10-22 runs. UX-token-pointer-when-configured should name the area's login after ADR 039, not Login Token Automation. |
 | 31 | UX-sync-docs-ownership-contradiction, UX-urlbar-no-base-url-contrast, UX-summary-resource-zero-fields-flash, UX-search-word-order, UX-postman-shortcut-map, UX-postman-code-snippets, UX-postman-polish-nits | P3 | S–M | promoted | Small fixes and nits. |
 | 32 | UX-workflow-redacted-placeholder | P3 | S | proposed | Found by the UX-send-redacted-placeholder product review: a Workflow step filled from an Example or History row can still hold `[redacted]`, and Run sends it silently; flag it on the step before Run, like the Send note. |
-| 33 | UX-request-header-masking-gap | P2 | S | proposed | Found by the HIST-MASK B code review: new History rows and Examples store `Cookie` and credential-named request headers in clear, which the backfill masked in old rows; mask them with the same rule. |
+| 33 | UX-request-header-masking-gap | P2 | S | shipped 2026-10-29 | Found by the HIST-MASK B code review: new History rows and Examples store `Cookie` and credential-named request headers in clear, which the backfill masked in old rows; mask them with the same rule. |
 | 34 | UX-area-picker-owner-labels | P3 | S | SHIPPED 2026-10-29 | Found by the AUTH-AREAS-2 product review: the area folder picker doesn't say which area already covers an unticked endpoint, so ticking it can quietly move it out of another area. |
 | 35 | UX-auth-tab-switch-inline | P3 | S | SHIPPED 2026-10-29 | Found by the AUTH-AREAS-4 product review: switch an endpoint's login from its Auth tab's *Inherits Tenant API · Seller* line. |
 | 36 | UX-workflow-run-as-for-one-run | P2 | S–M | proposed | Found by the AUTH-AREAS-5 product review: a **Run this Workflow as…** choice in the Run tab for one run, applied to steps without a pick, with the saved Workflow unchanged. |
diff --git a/frontend/src/features/request/components/SaveAsExampleModal.test.tsx b/frontend/src/features/request/components/SaveAsExampleModal.test.tsx
index 96eed7ed..46776b54 100644
--- a/frontend/src/features/request/components/SaveAsExampleModal.test.tsx
+++ b/frontend/src/features/request/components/SaveAsExampleModal.test.tsx
@@ -266,7 +266,7 @@ describe('SaveAsExampleModal', () => {
       lastExecutedRequest: {
         method: 'GET',
         url: 'https://api.example.com/users',
-        headers: { Authorization: 'Bearer token', Accept: 'application/json' },
+        headers: { Authorization: 'Bearer token', Cookie: 'sid=abc123', 'X-Auth-Token': 't-123456', Accept: 'application/json' },
         body: null,
       },
     })
@@ -276,7 +276,7 @@ describe('SaveAsExampleModal', () => {
     await user.click(screen.getByRole('button', { name: 'Save example' }))
 
     await waitFor(() => expect(onClose).toHaveBeenCalledOnce())
-    expect(capturedBody).toMatchObject({ request_headers: { Authorization: '[redacted]', Accept: 'application/json' } })
+    expect(capturedBody).toMatchObject({ request_headers: { Authorization: '[redacted]', Cookie: '[redacted]', 'X-Auth-Token': '[redacted]', Accept: 'application/json' } })
   })
 
   it("masks the auth's API-key header and query param in the stored request", async () => {
diff --git a/frontend/src/hooks/useExecuteRequest.test.ts b/frontend/src/hooks/useExecuteRequest.test.ts
index 7a52cef2..dc01b798 100644
--- a/frontend/src/hooks/useExecuteRequest.test.ts
+++ b/frontend/src/hooks/useExecuteRequest.test.ts
@@ -396,7 +396,12 @@ describe('useExecuteRequest', () => {
         [TAB_ID]: {
           method: 'GET',
           url: TEST_URL,
-          headers: [{ id: 'h1', key: 'Authorization', value: 'Bearer secret-token', enabled: true }],
+          headers: [
+            { id: 'h1', key: 'Authorization', value: 'Bearer secret-token', enabled: true },
+            { id: 'h2', key: 'Cookie', value: 'sid=abc123', enabled: true },
+            { id: 'h3', key: 'X-Session-Key', value: 'sk-123456', enabled: true },
+            { id: 'h4', key: 'Accept', value: 'application/json', enabled: true },
+          ],
           body: '',
         },
       },
@@ -410,6 +415,10 @@ describe('useExecuteRequest', () => {
     await waitFor(() => expect(capturedHistoryHeaders).not.toBeNull())
     expect(capturedAuthOnWire).toBe('Bearer secret-token')
     expect(capturedHistoryHeaders!.Authorization).toBe('[redacted]')
+    // UX-request-header-masking-gap: a cookie and a credential-named header are masked too.
+    expect(capturedHistoryHeaders!.Cookie).toBe('[redacted]')
+    expect(capturedHistoryHeaders!['X-Session-Key']).toBe('[redacted]')
+    expect(capturedHistoryHeaders!.Accept).toBe('application/json')
   })
 
   it('reports the empty variables a dispatched request used, Params values included (UX-variable-empty-resolves-green)', async () => {
diff --git a/frontend/src/lib/headerDedupe.test.ts b/frontend/src/lib/headerDedupe.test.ts
index 811f6abc..8d84866b 100644
--- a/frontend/src/lib/headerDedupe.test.ts
+++ b/frontend/src/lib/headerDedupe.test.ts
@@ -120,6 +120,16 @@ describe('redactSharedRequest', () => {
     expect(shared.method).toBe('GET')
   })
 
+  it('masks Cookie and credential-named request headers, keeping ordinary ones (UX-request-header-masking-gap)', () => {
+    const shared = redactSharedRequest(
+      { url: 'https://h/x', headers: { Cookie: 'sid=abc', 'X-Auth-Token': 't1', 'X-Session-Key': 'k1', 'Content-Type': 'application/json', 'X-Request-Id': 'r1' } },
+      { headers: [], query: [] },
+    )
+    expect(shared.headers).toEqual({
+      Cookie: '[redacted]', 'X-Auth-Token': '[redacted]', 'X-Session-Key': '[redacted]', 'Content-Type': 'application/json', 'X-Request-Id': 'r1',
+    })
+  })
+
   it('also masks a credential appended after a #fragment', () => {
     expect(redactSharedRequest({ url: 'https://h/x?a=1#top&api_key=secret', headers: {} }, { headers: [], query: ['api_key'] }).url)
       .toBe('https://h/x?a=1#top&api_key=[redacted]')
@@ -182,6 +192,15 @@ describe('redactTokenExchange', () => {
     expect(shared.url).toBe(request.url)
   })
 
+  it('masks a cookie or credential-named header on the token request too', () => {
+    const { request: shared } = redactTokenExchange(
+      { ...request, headers: { Cookie: 'sid=abc', 'X-Client-Key': 'ck-1', Accept: 'application/json' } },
+      { headers: {}, body: '' },
+    )
+
+    expect(shared.headers).toEqual({ Cookie: '[redacted]', 'X-Client-Key': '[redacted]', Accept: 'application/json' })
+  })
+
   it("masks an Authorization Code exchange's code and PKCE verifier", () => {
     const { request: shared } = redactTokenExchange({
       ...request,
diff --git a/frontend/src/lib/headerDedupe.ts b/frontend/src/lib/headerDedupe.ts
index 2d6de6bf..8fb9f72b 100644
--- a/frontend/src/lib/headerDedupe.ts
+++ b/frontend/src/lib/headerDedupe.ts
@@ -111,8 +111,9 @@ function redactQueryParams(url: string, keys: string[]): string {
 
 /**
  * The copy of a dispatched request that may be shown to other project members — shared
- * History and Examples. Masks `Authorization` plus the credential the effective auth
- * injected (`authInjectionKeys`): an API key's header, or its query param in the URL.
+ * History and Examples. Masks the headers with the response header rule plus `Cookie`
+ * (`redactSharedRequestHeaders`) and the credential the effective auth injected
+ * (`authInjectionKeys`): an API key's header, or its query param in the URL.
  * Never used on the request actually dispatched over the wire.
  */
 export function redactSharedRequest<T extends { url: string; headers: Record<string, string> }>(
@@ -122,7 +123,7 @@ export function redactSharedRequest<T extends { url: string; headers: Record<str
   return {
     ...request,
     url: redactQueryParams(request.url, credentialKeys.query),
-    headers: redactAuthorizationHeader(request.headers, credentialKeys.headers),
+    headers: redactSharedRequestHeaders(request.headers, credentialKeys.headers),
   }
 }
 
@@ -154,6 +155,18 @@ export function redactSharedResponseHeaders(
   ]))
 }
 
+/**
+ * A sent request's headers as they may be shown to other project members (UX-request-header-masking-gap):
+ * the response header rule plus `Cookie` — `Authorization`, `Cookie`, the `credentialHeaders` the auth
+ * injected and any header whose name looks like a credential (`X-Auth-Token`, `X-Session-Key`).
+ */
+export function redactSharedRequestHeaders(
+  headers: Record<string, string>,
+  credentialHeaders: string[],
+): Record<string, string> {
+  return redactSharedResponseHeaders(headers, [...credentialHeaders, 'cookie'])
+}
+
 const TOKEN_REQUEST_SECRET_FIELDS = ['client_secret', 'code', 'code_verifier', 'refresh_token']
 const TOKEN_RESPONSE_SECRET_FIELDS = ['access_token', 'refresh_token', 'id_token']
 
@@ -211,7 +224,7 @@ export function redactTokenExchange<
   return {
     request: {
       ...request,
-      headers: redactAuthorizationHeader(request.headers),
+      headers: redactSharedRequestHeaders(request.headers, []),
       body: request.body ? redactFormFields(request.body, TOKEN_REQUEST_SECRET_FIELDS) : request.body,
     },
     response: { ...response, body: redactTokenResponseBody(response.body, response.headers) },

```

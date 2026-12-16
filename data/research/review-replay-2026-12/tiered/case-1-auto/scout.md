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
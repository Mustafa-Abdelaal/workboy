## Task the change was meant to accomplish

Review ONLY the uncommitted change to backend/composer.lock (`git diff backend/composer.lock`). Ignore every other staged/untracked file in the tree — they belong to another session.

Task it was meant to accomplish: the Azure pipeline's SecurityAudit job (`composer audit --no-dev --format=summary`, cicd/azure/pipeline-templates/validation.yml) fails on advisory GHSA-63hm-g96r-2m2q / CVE-2026-128083 (laravel/framework "Task Output Injection - Concurrency Process", affected <12.71.0). Fix: `composer update laravel/framework --with-dependencies`, which moved laravel/framework v12.69.2 → v12.72.0 and pulled patch/minor bumps of its dependencies (Symfony 7.4.x components, carbon, etc.). composer.json was not changed. The audit now passes.

Check: the lock only moved packages within composer.json constraints; no major-version jumps; nothing unrelated added or removed; content-hash consistent; any upgrade-note-worthy behaviour change in Laravel 12.70–12.72 or the bumped Symfony versions that could affect this app (Sanctum auth, the proxy/HTTP client, queues, Concurrency). Do not run verify.sh or test suites — a separate run is already in progress. Don't start any processes. Report verified findings only, with severity.

## Changed files

- `backend/composer.lock` (+485 −332)


# Report for chunk 1 (ok)

## Part A: CHANGE MAP and CONTEXT PACK

### CHANGE MAP

The change is a lock-only dependency update that fixes the Azure `SecurityAudit` job (`composer audit --no-dev`, advisory GHSA-63hm-g96r-2m2q / CVE-2026-128083 on laravel/framework < 12.71.0). `laravel/framework` moves v12.69.2 → v12.72.0, and its dependency closure moves with it: Guzzle, psr7, promises, Carbon, league/uri, Symfony 7.4 components and 3.7 → 3.8 contracts, polyfills, nette, ramsey/uuid, termwind, commonmark, monolog, and others. `composer.json` is unchanged. The only package added is `symfony/polyfill-time` v1.42.0, which Carbon 3.15.1 requires. No package is removed. The `content-hash` at line 7 is outside the diff, so it matches HEAD and therefore still matches the unchanged `composer.json`.

- `backend/composer.lock` — `laravel/framework` v12.69.2 → v12.72.0 (ref b089d302…, time 2026-11-10). Transitive bumps: `guzzlehttp/guzzle` 7.15.5 → 7.16.1, `guzzlehttp/psr7` 2.13.1 → 2.13.3, `guzzlehttp/promises` 2.5.3 → 2.6.0, `nesbot/carbon` 3.14.0 → 3.15.1 (adds `symfony/polyfill-time`), `league/uri` and `league/uri-interfaces` 7.8.1 → 7.10.0 (now require `ext-mbstring`), `monolog` 3.12.0 → 3.12.1, `ramsey/uuid` 4.9.4 → 4.10.0, `nette/schema` 1.3.6 → 1.4.0, `nette/utils` 4.1.5 → 4.1.6, `laravel/prompts` 0.3.24 → 0.3.27, `laravel/serializable-closure` 2.1.0 → 2.2.0, `league/commonmark` 2.10.3 → 2.10.7, `nunomaduro/termwind` 2.4.0 → 2.4.1, `vlucas/phpdotenv` 5.7.0 → 5.8.0 (source moved to the `phpdotenv/phpdotenv` org), `doctrine/inflector` 2.1.0 → 2.1.1, `doctrine/lexer` 3.0.2 → 3.0.3, `dragonmantank/cron-expression` 3.6.0 → 3.6.1, and Symfony 7.4.x patch bumps (clock, console, css-selector, error-handler, finder, mailer, process, string, translation, uid, var-dumper). Symfony contracts and polyfills move 3.7 → 3.8 or 1.4x minor. Every bump is a same-major move. Each package also gains a `published-time` key, which is metadata only.

Risk flags:
- `backend/composer.lock:657` — Guzzle 7.15.5 → 7.16.1 and psr7 2.13.1 → 2.13.3 (`:968`). `ProxyService` depends on the psr7 `Uri`, `UriResolver`, and the Guzzle `CurlHandler` and `TransferStats` for its SSRF guard and redirect handling. Not verified by reading.
- `backend/composer.lock:1078` — laravel/framework minor bump (12.69 → 12.72), which the audit fix requires. Its Laravel 12.70–12.72 behaviour changes are not verified here.
- `backend/composer.lock:2224` — nesbot/carbon 3.14 → 3.15 with a new `symfony/polyfill-time` requirement (`:5184`).
- `backend/composer.lock:1933` — league/uri 7.8 → 7.10, now requiring `ext-mbstring`. `docker/php/Dockerfile:11` installs mbstring, so this is satisfied.

Not in the diff but relevant: the Azure job that must pass is `cicd/azure/pipeline-templates/validation.yml:42-48`. The vendor cache is keyed on the lock (`cicd/azure/pipeline-templates/php-setup.yml:30,38`), so the cache rebuilds on this change. `backend/Dockerfile:5` copies the lock in the `composer:2.8` stage.

### CONTEXT PACK

No `vendor/` directory exists in the worktree, so package source could not be read. Excerpts below are from `backend/app/Services/ProxyService.php` and `backend/app/Services/CappedStream.php`. Line numbers are from the file.

Changed things relevant to this app:
- `guzzlehttp/psr7` `Uri`, `UriResolver`, `Utils`, `StreamDecoratorTrait`
- `guzzlehttp/guzzle` `CurlHandler`, `TransferStats`, and the `Http` client's `withOptions`/`setHandler`
- `laravel/framework` (`Http`, the Concurrency facade, `Process`)

Checked with a grep: the app has no `Concurrency::` or `Process::` calls, so the advisory's feature is not used. `ConcurrencyFixture*` names are a domain model, not the Laravel facade.

#### backend/app/Services/ProxyService.php:76-91 — the redirect loop resolves each hop with `UriResolver` and builds the next `Uri` through psr7

```php
            ...
                || $hop >= self::MAX_REDIRECTS) {
                return $this->buildResult(
                    $response,
                    $result['body'],
                    $result['truncated'],
                    $result['incomplete'] ?? false,
                    $start,
                    $this->phaseTimings($result['stats'] ?? [], $dnsMs),
                );
            }

            $next = UriResolver::resolve($uri, new Uri($location));
            [$method, $body, $headers] = $this->redirectedRequest($response->getStatusCode(), $method, $body, $headers, $uri, $next);
            $url = (string) $next;
        }
    }
```

#### backend/app/Services/ProxyService.php:96-117 — `parseTarget` depends on psr7 `Uri` parsing for scheme, host and port, and runs the SSRF host check on those values

```php
    private function parseTarget(string $url): array
    {
        try {
            $uri = new Uri($url);
        } catch (InvalidArgumentException) {
            throw new SsrfViolationException($url);
        }

        // psr7 lowercases scheme and host; a redirect can also point at a non-HTTP scheme.
        $scheme = $uri->getScheme();
        $host = $uri->getHost();
        if (! in_array($scheme, ['http', 'https'], true) || $host === '') {
            throw new SsrfViolationException($url);
        }
        // Only plain DNS-style names or a bracketed IPv6 literal, so no later layer (e.g.
        // Laravel's URL templating) can rewrite the host between this check and curl.
        if (! preg_match('/^[a-z0-9._-]+$/', $host) && ! preg_match('/^\[[0-9a-f:.]+\]$/', $host)) {
            throw new SsrfViolationException($url);
        }

        return [$uri, $host, $uri->getPort() ?? ($scheme === 'https' ? 443 : 80)];
    }
```

#### backend/app/Services/ProxyService.php:123-153 — `send` builds the Guzzle options, the `CurlHandler`, the sink, and the `on_stats` hook

```php
    private function send(string $method, string $url, array $headers, ?string $body, string $host, int $port, string $connectIp, float $start): array
    {
        $sink = new CappedStream(Utils::streamFor(Utils::tryFopen('php://temp', 'w+b')), self::MAX_RESPONSE_BYTES);
        $headersResponse = null;
        $connectedIp = null;
        $handlerStats = [];

        $pin = str_contains($connectIp, ':') ? "[{$connectIp}]" : $connectIp;
        $curl = [
            CURLOPT_PROTOCOLS => CURLPROTO_HTTP | CURLPROTO_HTTPS,
            // Wildcard host/port: whatever host string reaches curl, it connects to the
            // guarded address (by-name CURLOPT_RESOLVE misses if the name is rewritten).
            CURLOPT_CONNECT_TO => ["::{$pin}:{$port}"],
        ];

        $options = [
            'allow_redirects' => false,
            // Never route through an environment proxy: it would do its own resolution.
            'proxy' => '',
            // Capped where the *decoded* body is written — a compressed response can't expand
            // past the limit on disk; curl aborts the transfer once the sink refuses bytes.
            'sink' => $sink,
            'curl' => $curl,
            'on_headers' => function (ResponseInterface $response) use (&$headersResponse): void {
                $headersResponse = $response;
            },
            'on_stats' => function (TransferStats $stats) use (&$connectedIp, &$handlerStats): void {
                $connectedIp = $stats->getHandlerStat('primary_ip') ?: null;
                $handlerStats = $stats->getHandlerStats();
            },
        ];
```

#### backend/app/Services/ProxyService.php:154-164 — the Guzzle request through the Laravel `Http` facade with `CurlHandler`

```php
        if ($body !== null) {
            $options['body'] = $body;
        }

        try {
            $response = Http::withHeaders($headers)
                ->setHandler(new CurlHandler)
                ->timeout(self::TIMEOUT_SECONDS)
                ->withOptions($options)
                ->send($method, $url)
                ->toPsrResponse();
```

#### backend/app/Services/CappedStream.php:14-22 — implements psr7 `StreamInterface` via `StreamDecoratorTrait`, so a psr7 change in the trait reaches the proxy sink

```php
final class CappedStream implements StreamInterface
{
    use StreamDecoratorTrait;

    private int $written = 0;

    private bool $overflowed = false;

    public function __construct(private StreamInterface $stream, private readonly int $limit) {}
```

#### backend/app/Providers/AppServiceProvider.php:20 — Sanctum model binding (Sanctum itself is not bumped)

```php
        Sanctum::usePersonalAccessTokenModel(PersonalAccessToken::class);
```

---

## Part B: RULE SWEEP

No violations found. The lock change touches no rule-covered area: no Resource, DTO, migration, model, frontend, UI or test file.

Table: empty.

`Blocks walked:`
- `CLAUDE.md` §1, §1a (escalation list, including item 6 on version bumps, which the user requested), and §2 rules 1–14. Rule 4 (minimal diff, "no dependency changes") was checked. The bumps are the transitive closure of the `laravel/framework --with-dependencies` update the user asked for, so this is not a violation. Rule 10 (additive contracts) and Rule 11 (docs) do not apply because nothing user-visible changes.
- `backend/CLAUDE.md`: the quirks don't apply to a lock change.
- `docs/rules/laravel-12.md` Sanctum rules: Sanctum is not bumped and `AuthService` is unchanged, so n/a.
- `docs/rules/review-checklist.md`: no BE, SEC, CON, FE, UI, A11Y, TST or DOC block matches a lock-only change. Each block was checked for a match.
- `docs/rules/testing.md` contract-sync and coverage rules: no public resource, DTO or endpoint changed, so n/a.
- Text budget (UI-13): no UI strings added.

`Unsure:`
- Laravel 12.70–12.72 upgrade-note behaviour changes. No vendor source or network check was done, so they cannot be settled by reading.
- Guzzle 7.16.1, psr7 2.13.3 and promises 2.6.0 behaviour changes in `Uri`, `UriResolver` and `CurlHandler`. `ProxyService`'s SSRF guard depends on these, so the proxy test suite should cover them before commit. Not run, per instructions.
- Whether the lock's new `published-time` keys cause problems for the `composer:2.8` CI image (`backend/Dockerfile:2`, `php-setup.yml`). Composer normally ignores unknown lock keys, but this is not verified.
- Whether `nette/schema` 1.4 (its `php` range now `8.1 - 8.6`) is reached only via a transitive dependency. The lock's `nette/schema` requirer is at `composer.lock:1674`, and I did not confirm its package.

---

## Part C: LINKS TO OTHER CHUNKS

- `backend/composer.lock:1078` — `laravel/framework` v12.72.0. Used by the whole backend, including `backend/app/Services/ProxyService.php` and `backend/app/Models/PersonalAccessToken.php`. Only the lock is in this chunk.
- `backend/composer.lock:657` and `:968` — `guzzlehttp/guzzle` 7.16.1 and `guzzlehttp/psr7` 2.13.3. Used by `backend/app/Services/ProxyService.php:7-11` (`CurlHandler`, `Uri`, `UriResolver`, `Utils`, `TransferStats`) and `backend/app/Services/CappedStream.php:5` (`StreamDecoratorTrait`). The proxy path is in the backend chunk.
- `backend/composer.lock:2224` — `nesbot/carbon` 3.15.1, used by `backend/app/Models/Environment.php:5` (`CarbonInterface`) and `:10` (`Illuminate\Support\Carbon`).
- `backend/composer.lock:1933` — `league/uri` 7.10.0, requires `ext-mbstring`. Checked against `docker/php/Dockerfile:11`, which installs mbstring. That is the other chunk's file.
- `backend/composer.lock:5184` — new `symfony/polyfill-time` v1.42.0 (required by carbon).
- `cicd/azure/pipeline-templates/validation.yml:42-48` — `SecurityAudit` job that the change is meant to make pass (`composer audit --no-dev --format=summary`). Owned by the CI chunk.
- `cicd/azure/pipeline-templates/php-setup.yml:30,38` — vendor and composer caches keyed on `backend/composer.lock`.
- `backend/Dockerfile:5` — copies `composer.lock` into the `composer:2.8` stage.
- `backend/app/Providers/AppServiceProvider.php:20` and `backend/app/Services/AuthService.php:85` — Sanctum usage. Sanctum is not bumped, but Laravel is, so these are relevant to the Sanctum-auth check.

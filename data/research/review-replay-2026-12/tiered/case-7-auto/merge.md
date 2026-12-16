### CHANGE MAP

This change is a lock-only dependency update that fixes the Azure `SecurityAudit` job (`composer audit --no-dev`, advisory GHSA-63hm-g96r-2m2q / CVE-2026-128083 on laravel/framework < 12.71.0). `laravel/framework` moves v12.69.2 → v12.72.0 and its dependency closure moves with it: Guzzle, psr7, promises, Carbon, league/uri, Symfony 7.4 components and contracts 3.7 → 3.8, polyfills, nette, ramsey/uuid, termwind, commonmark, monolog and others. `composer.json` is unchanged and the `content-hash` (line 7) is outside the diff, so it still matches. The only package added is `symfony/polyfill-time` v1.42.0 (required by Carbon 3.15.1). Nothing is removed. Every bump is a same-major move. Each package gains a `published-time` key, which is metadata only.

Interactions to check:
- `backend/composer.lock:657` (guzzle 7.15.5 → 7.16.1) and `:968` (psr7 2.13.1 → 2.13.3) ↔ `backend/app/Services/ProxyService.php:76-91` (`UriResolver::resolve`, `new Uri` on redirect hops), `:96-117` (`parseTarget`, which relies on psr7 `Uri` lowercasing scheme and host and on `getPort()`), `:123-164` (`CurlHandler`, `TransferStats`, `on_stats`, `on_headers`, `sink`, `CURLOPT_CONNECT_TO`). The SSRF guard depends on these behaviours.
- `backend/composer.lock:968` (psr7) ↔ `backend/app/Services/CappedStream.php:14-22` (`StreamDecoratorTrait`). A trait change reaches the proxy sink.
- `backend/composer.lock:1078` (laravel/framework 12.72.0) ↔ `backend/app/Services/ProxyService.php:159-164` (`Http::withHeaders()->setHandler()->withOptions()->send()->toPsrResponse()`). The Laravel HTTP client wrapper is bumped.
- `backend/composer.lock:1078` ↔ `backend/app/Providers/AppServiceProvider.php:20` and `backend/app/Services/AuthService.php:85` (Sanctum). Sanctum is not bumped but Laravel is.
- `backend/composer.lock:2224` (carbon 3.15.1) ↔ `backend/composer.lock:5184` (new `symfony/polyfill-time`) and `backend/app/Models/Environment.php:5,10` (`CarbonInterface`, `Illuminate\Support\Carbon`).
- `backend/composer.lock:1933` (league/uri 7.10.0 now requires `ext-mbstring`) ↔ `docker/php/Dockerfile:11` (installs mbstring, so it is satisfied).
- `backend/composer.lock` as a whole ↔ `cicd/azure/pipeline-templates/validation.yml:42-48` (`SecurityAudit`, the job that must pass) and `cicd/azure/pipeline-templates/php-setup.yml:30,38` (vendor and composer caches keyed on the lock, so they rebuild).
- `backend/composer.lock` ↔ `backend/Dockerfile:5` (copies the lock in the `composer:2.8` stage; new `published-time` keys not verified against that Composer version).

Risk flags:
- Guzzle and psr7 bumps affect the `ProxyService` SSRF guard and redirect handling. Not verified by reading.
- laravel/framework 12.69 → 12.72 minor bump. Its 12.70–12.72 behaviour changes are not verified.
- Carbon 3.14 → 3.15 adds a `symfony/polyfill-time` requirement.
- league/uri 7.8 → 7.10 now requires `ext-mbstring`. The Docker image installs it.
- `published-time` keys in the lock and the `composer:2.8` CI image. Composer normally ignores unknown keys, but this is not verified.
- `nette/schema` 1.4 is reached only via a transitive dependency. Not confirmed.
- No `vendor/` directory in the worktree, so no package source was read.

File lines:
- `backend/composer.lock` — lock-only update of `laravel/framework` v12.69.2 → v12.72.0 plus its dependency closure (Guzzle 7.16.1, psr7 2.13.3, Carbon 3.15.1, league/uri 7.10.0, Symfony 7.4.x, and others); adds `symfony/polyfill-time` v1.42.0; removes nothing.

### FILE RISK

high `backend/composer.lock` — framework minor bump plus Guzzle/psr7 bumps under the proxy SSRF guard; dependency change in a security fix

### CONTEXT PACK

No vendor source was available. These are the app-side excerpts that consume the bumped packages.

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

### RULE FINDINGS

| Rule | Location | Finding | Evidence |
|---|---|---|---|
| (none) | — | No violations found. The lock change touches no rule-covered area. Rule 4 (minimal diff, "no dependency changes") was checked: the bumps are the transitive closure of the requested `laravel/framework --with-dependencies` update, so it is not a violation. | — |

Unsure items from the chunk, for the logic reviewer to settle:
- Laravel 12.70–12.72 upgrade-note behaviour changes. Not checkable without vendor source or network.
- Guzzle 7.16.1, psr7 2.13.3 and promises 2.6.0 behaviour changes in `Uri`, `UriResolver` and `CurlHandler`, which the `ProxyService` SSRF guard depends on.
- Whether the new `published-time` lock keys cause problems for the `composer:2.8` CI image.
- Whether `nette/schema` 1.4 (its `php` range now `8.1 - 8.6`) is reached only transitively. The requirer is near `composer.lock:1674`.

OPUS_FILES: backend/composer.lock
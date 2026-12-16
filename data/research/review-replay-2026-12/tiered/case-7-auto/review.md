## Review: composer.lock security bump (laravel/framework v12.69.2 → v12.72.0 for GHSA-63hm-g96r-2m2q)

Verdict: APPROVE

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|

Checklist coverage: swept by the rule sweeper (see its blocks)
Sweep findings dropped: none (the sweeper reported no rows)

What I checked:
- **`composer.json` constraints.** `backend/composer.json` is unchanged: `laravel/framework ^12.0`, `sanctum ^4.0`, `tinker ^2.10.1`.
  - Every moved package stays inside its constraint and its major version. 0.x packages stay on 0.3.x (`laravel/prompts` 0.3.24 → 0.3.27).
  - Symfony components stay on 7.4.x, contracts on 3.x and polyfills on 1.x.
  - `laravel/framework` 12.72.0 still requires `symfony/* ^7.2.0` and `carbon ^3.8.4`, and the locked versions meet both.
  - `termwind` 2.4.1 now needs `symfony/console ^7.4.23`, and console is locked at v7.4.23.
  - `http-foundation`, `http-kernel` and `routing` were already v7.4.23 in HEAD and did not move.
- **Added and removed packages.** The only package added is `symfony/polyfill-time` v1.42.0, which Carbon 3.15.1 requires (`composer.lock:2244`). Nothing was removed. `laravel/sanctum` stays at v4.3.2.
- **PHP version.**
  - Every package in `packages` still accepts PHP 8.2. I grepped every `"php":` constraint in the lock; the tightest are `^8.2`, `>=8.2` and `8.2 - 8.6`.
  - That matters because the production image is `php:8.2-fpm-alpine` (`backend/Dockerfile:15`), while CI and dev run on `php:8.3-cli`.
  - `polyfill-time` needs `>=8.1`.
- **`ext-mbstring`.** `league/uri` 7.10 now requires it. Both images install it: `backend/Dockerfile:30` and `docker/php/Dockerfile`.
- **Content hash.**
  - `content-hash` (line 7) and `plugin-api-version` 2.11.0 are not in the diff, and since `composer.json` did not change, the hash is still valid.
  - `published-time` keys were already in the HEAD lock (5 entries; now 75), so the `composer:2.8` build stage already reads a lock that has them.
- **`nette/schema` 1.4.** It is reached only transitively, through `league/config` from `league/commonmark`. Its php range was widened, not narrowed.
- **`vlucas/phpdotenv`.** The source and dist URLs moved from `vlucas/phpdotenv` to the `phpdotenv/phpdotenv` GitHub org. This is Packagist metadata from upstream, not a substitute package. The name, autoload and version line (5.x) are unchanged.

Not reviewed / uncertain:
- **No package source was checked.** The worktree has no `vendor/`, and the main checkout's `vendor/` holds laravel/framework **12.75.0**, which is not the version in this lock, so it could not be used. That leaves these unchecked:
  - the behaviour changes in Laravel 12.70–12.72 (HTTP client `send()` and `toPsrResponse()`, Concurrency, queue, Sanctum guard plumbing);
  - Guzzle 7.16.1 / psr7 2.13.3 / promises 2.6.0, specifically `Uri` lowercasing, `UriResolver::resolve`, `CurlHandler`'s `on_stats`/`on_headers`/`sink`/`CURLOPT_CONNECT_TO` handling, and `StreamDecoratorTrait`. The SSRF guard in `ProxyService.php:96-164` and `CappedStream` rely on these.
  
  All of these are minor or patch releases on the same major version. The running test suite exercises the proxy SSRF and redirect tests, and that is the right place to catch a regression.
- **The audit itself.** I did not run `composer audit` again. I took the task's statement that it passes on trust.

Rule candidates:
- none

---
Tiered review: big path · 1 files, 817 lines · chunk1 haiku $0.03 · merge sonnet $0.08 · logic opus $0.66 · total $0.78 · /home/mustafa/Projects/workboard/research/review-replay-2026-12/tiered/case-7-auto

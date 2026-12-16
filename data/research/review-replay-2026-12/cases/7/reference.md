## Review: update laravel/framework (and its dependencies) in backend/composer.lock to clear the security-audit advisory

Verdict: APPROVE

No findings. The lock change is clean: it does what it was meant to, moves nothing outside the composer.json constraints, and no change in the new versions breaks this app.

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|

### What I verified

- **The lock only moved within composer.json, and composer.json is unchanged.**
  - `content-hash` is the same before and after (`6cf2e30bd7498e4ff829feae42d56639`).
  - The platform setting (`php ^8.2`), `minimum-stability: stable` and the plugin API version are unchanged.
  - `composer validate` in the app container says the file is valid and gives no "lock file is not up to date" warning.
- **No major-version jumps.** I compared every package's name and version between HEAD and the working tree.
  - All 66 changes are patch or minor bumps. The main ones: laravel/framework v12.69.2 to v12.72.0, all Symfony 7.4.x components (the contracts packages 3.7 to 3.8, the polyfills to 1.43), guzzle 7.15.5 to 7.16.1, carbon 3.14 to 3.15.1, and league/uri 7.8 to 7.10.
  - No dev-only packages changed.
  - laravel/sanctum, laravel/tinker, symfony/http-foundation, symfony/http-kernel and symfony/routing did not change.
- **Nothing unrelated was added or removed.** No packages were removed. One was added: `symfony/polyfill-time` v1.42.0, which `nesbot/carbon` 3.15 now requires (`^1.0`, needs PHP 8.1 or later). It is a legitimate new dependency.
- **The production PHP version still works.** The production image runs `php:8.2-fpm-alpine` (backend/Dockerfile). No locked package now requires PHP 8.3 or later.
- **The audit passes.** `composer audit --no-dev --locked --format=summary` in the app container reports "No security vulnerability advisories found."

### Behaviour changes in the new versions, checked against this app

I read the official Laravel 12.x changelog (12.69.3 through 12.72.0) and the source diffs of the relevant pull requests. None of them affects this app:

- **Email validation now rejects addresses over 254 characters** (PR 62347). Before, the limit was 255, from `max:255` in RegisterRequest, CreateAdminUserRequest and StoreProjectMemberRequest. Only an address of exactly 255 characters is affected, and no test uses one.
- **Validation no longer treats the literal string `__missing__` as an absent field** (PR 62402). It now uses an `UndefinedValue` marker internally. Only a request that sends that exact string changes behaviour.
- **Database query changes** (PR 61838): an operator check in `whereRowValues`, and an expression-handling fix in cursor pagination. The app uses neither.
- **The advisory's own fix** (the "Concurrency Process" output injection). The app does not use Laravel's `Concurrency` facade. `ConcurrencyFixture*` is an unrelated domain model of the app's own.
- **Signed-URL expiry fixes** (12.72.0). The app uses no signed routes.
- **Others**: Cloud exception reporting, the S3 credential provider, the queue worker's timed-out exit code, and the `schedule:list --json` output. None of these touch Sanctum auth or request handling.

The other bumps are also harmless:

- **Guzzle 7.16.x**: CookieJar expiry fixes, PHP 8.6 deprecation cleanups, and a higher minimum for `guzzlehttp/promises` (`^2.6`). Nothing changes request-sending behaviour for the backend's HTTP client.
- **guzzlehttp/psr7 2.13.2–2.13.3**: stream and header-parsing bug fixes.
- **Symfony 7.4.x**: patch releases only.

### Coverage and limits

Checklist coverage: none of the review-checklist blocks apply. This diff changes only the dependency lock: no endpoint, contract, UI or test.

Not reviewed or uncertain:
- I did not read every Symfony 7.4 patch changelog line by line, or carbon 3.15's release notes. Under semantic versioning, patch and minor releases should not break anything.
- Per your instruction, I ran no test suite. The separate verify.sh run is the record that the app still works on the new versions.

Rule candidates:
- none

### Files

- /home/mustafa/Projects/api-workspace/backend/composer.lock
- /home/mustafa/Projects/api-workspace/backend/composer.json (unchanged)
- /home/mustafa/Projects/api-workspace/backend/Dockerfile (production PHP 8.2 base image)
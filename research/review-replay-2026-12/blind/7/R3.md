## Review: composer.lock bump to fix GHSA-63hm-g96r-2m2q

Verdict: **APPROVE**

I found no Critical or Important issues. Suggestions are below.

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|
| 1 | Suggestion | Dependency hygiene | `backend/composer.lock` (guzzlehttp/guzzle 7.15.5 → 7.16.1, psr7 2.13.1 → 2.13.3, promises 2.5.3 → 2.6.0) | `ProxyService` (`app/Services/ProxyService.php:128-189`) depends on Guzzle internals: cURL options through `withOptions`, the `on_stats` callback, a custom `sink`, and `getHandlerStats()`. The bump is a minor one and I can't see anything in it that would break these. I couldn't read the changelogs offline. | An unnoticed Guzzle behavior change would show up as wrong timing or IP stats, or as the body cap not applying. | `ProxyService` has tests. Make sure the full suite from the separate `verify.sh` run covers them. This is a check on the run, not a change to the lock. |

### What I checked

- **No `composer.json` change.** `git status` shows only `composer.lock` modified, so `content-hash` is untouched and still matches. The diff has no `content-hash`, `plugin-api` or `platform` lines.
- **Direct requirements stay in range.** `laravel/framework` goes v12.69.2 → v12.72.0, which is past the fixed version 12.71.0 and inside `^12.0`. `laravel/sanctum` and `laravel/tinker` are not in the diff.
- **No major-version jumps.**
  - Every `symfony/*` component stays on 7.4.x. The contracts packages go 3.7 → 3.8, the polyfills go 1.3x/1.4x → 1.43, and `symfony/clock` goes 7.4.8 → 7.4.21.
  - Other bumps: `nesbot/carbon` 3.14 → 3.15.1, `ramsey/uuid` 4.9 → 4.10, `league/uri` 7.8 → 7.10, `vlucas/phpdotenv` 5.7 → 5.8, `laravel/serializable-closure` 2.1 → 2.2, `nette/schema` 1.3 → 1.4.
  - The other bumps are patch-level.
- **Nothing removed, one package added.**
  - `symfony/polyfill-time` v1.42.0 was added. `league/uri` 7.10 now requires it, and it needs only `php >=8.1`.
  - `league/uri` also newly requires `ext-mbstring`. Laravel already requires it, so this adds no new constraint.
  - The `Nette Community` author entry was dropped from `nette/schema`. This is metadata only.
- **The `require-dev` packages are unchanged.** The `packages-dev` section has no version changes.
- **The app doesn't use the changed areas.**
  - `grep` in `app/` finds no use of `Concurrency::`, `Process::` or `League\Uri`. The advisory's `Concurrency` code isn't a path this app uses, so the fix is purely a patch.
  - The proxy uses `Http::` with Guzzle options, which is the only touch point (finding 1).
  - `symfony/process`, `console` and `mailer` bumps are patch releases.
- **Sanctum auth, queues and the HTTP client.** Nothing in the diff touches Sanctum. Queue-related packages moved only by patch or minor versions.

Checklist coverage: dependency and contract blocks walked, with no violations. The UI, tenancy, test and docs blocks don't apply to a lockfile-only change.

Not reviewed / uncertain:
- The upstream changelogs for Laravel 12.70–12.72, Guzzle 7.16 and Symfony 7.4.21–23. I had no network and no `vendor/` directory, so the behavior-change check rests on version semantics and on the app not using the affected areas.
- I couldn't re-run `composer audit` or `composer validate` in this environment. The task statement says the audit passes.
- A couple of my commands were blocked, so I did a name-and-version diff by reading `git diff` output rather than a scripted comparison. The lists above cover every changed `name` and `version` line.

Rule candidates:
- none
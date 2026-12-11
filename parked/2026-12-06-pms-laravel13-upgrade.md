> **Read this first**
> What: finishing `feature/upgrade` in PMS (Laravel 10 to 13, PHP 8.5), led by each package's upgrade guide.
> Stopped at: first batch, queue override port, listener-discovery and Transaction fixes done (uncommitted); Artisan boots; 7 payout tests fail with "claim must sync to the landlord".
> Next step: answer the open decisions in the repo handover, commit, then debug that sync failure (Phase 1, step 1).

## Resume
- `cs resume 4ef245b4-e88a-46c5-b7fc-bf4c17271cc0` from `~/Projects/pharmacy-management-system`, branch `feature/upgrade`.
- The full plan: `docs/handoffs/2026-12-06-laravel13-upgrade-handoff.md` in the repo (untracked, never pushed).

## Done so far
- Schedule in `->withSchedule()`, Kafka v2 renames, exceptions in `->withExceptions()`, backup route removed, local disk root kept, Ansible keeps `APP_KEY`.
- `compose.yml` uses `isupply/rx:php85`; lock updated; Excel 4 chosen; Livewire picker fix cherry-picked (`c01af5ac1`).
- Multitenancy v4 queue override ported (test passing); listener auto-discovery off (it doubled every listener); `Transaction` observer by attribute.

## Next steps
1. Owner answers the open decisions at the top of the handover (commits, intervention/image, Rector, earlier questions).
2. Phase 1: find why claims stop syncing to the landlord, clean the PHPStan baseline, check `schedule:list`.
3. Phases 2 to 5 as in the handover: framework guides, package guides by risk, earlier leftovers, verification.

## Uncommitted changes
See `git status --short` on `feature/upgrade`: about 30 files across `app/`, `bootstrap/`, `config/`, `routes/`, `tests/`, `infrastructure/ansible/`, plus `compose.yml`, `composer.json` and `composer.lock`.

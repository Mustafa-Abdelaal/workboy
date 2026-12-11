# Parked: create an RX pharmacy from a Marketplace buyer

> **Read this first.** Feature built in two worktrees. The five review fixes are in, and every RX suite passes (747 Landlord, 1794 Tenant). The end-to-end check passed all six scenarios. Both branches are committed locally, not pushed (RX `daeb011d2`, MP `546e31d55d`).
> **Resume:** the isupply-thoth Claude session `4727c8ad-b64a-440f-8abf-13bd3ed9d158`.
> **Next step:** the owner reviews the commits and opens the PRs. After the merge, apply `rx-mp-create-pharmacy-archive-draft.md` to thoth.

## Where the work is
- RX: `/home/mustafa/Projects/pms-create-pharmacy-from-mp`, branch `feature/create-pharmacy-from-mp-buyer` (from origin/main). Test DB `rx_testing_mp_link`. `public/mix-manifest.json` is copied from the main checkout, so page tests can render.
- MP: `/home/mustafa/Projects/mp-create-rx-pharmacy`, branch `feature/create-rx-pharmacy-for-buyer` (from origin/master). Run tests with `vendor/bin/sail exec -e CACHE_DRIVER=array laravel.test php artisan test --env=testing`.
- The shared contract is in the session scratchpad: `/tmp/claude-1000/-home-mustafa-Projects-isupply-thoth/4727c8ad-b64a-440f-8abf-13bd3ed9d158/scratchpad/rx-mp-link-contract.md` (it gets cleared on reboot).
- Nothing is committed. Never commit `docker-compose.yml` or the env files in either worktree.

## Done
- Both sides built. MP passes 27 new tests and 232 regression tests. RX passes all of its new tests (about 90).
- An independent review found no security holes and confirmed that RX's requests match MP's endpoints.

## In progress when parked
The agent was fixing five review findings, with a test for each:
1. A failed search-index rebuild no longer fails the tenant or skips the link.
2. A repeated link from the same RX URL is accepted, so a reply lost on the way back can be retried. MP returns the same API key.
3. The "being created" marker has no time limit and is cleared when the job finishes or fails.
4. The page's recheck and tenant-switch actions check the permission again.
5. A buyer with only an English name falls back to that name.

## Left
1. Check the agent's diff, then rerun the RX Landlord and Tenant suites. The earlier run, made before the asset manifest was copied, had 218 failures, all from the missing manifest.
2. Do an end-to-end check with both stacks running: the signed link, RX calling MP for real, and a real tenant clone.
3. Draft the archive notes here, not in thoth, until the feature is merged: the integration-map edges for the signed link, RX calling MP's sync rx buyers endpoints, and the pharmacy-owned token on the REST fallback (MP-RX-R1).
4. Make one local commit per branch. Don't push.
5. Tell the owner about these:
   - `BelongsToPharmacyScope` doesn't filter when no user is logged in, which already affects the Kafka path.
   - Existing hand-made `rx_token`s may be sending orders to the wrong pharmacy.
   - A unique index on landlord `pharmacies.mp_code` is optional.

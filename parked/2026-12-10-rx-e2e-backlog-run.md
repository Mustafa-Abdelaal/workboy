# rx-e2e backlog, parallel run (parked 2026-12-10)

> **Read this first.** Nine agents worked 14 rx-e2e backlog tickets in parallel, each in its own worktree. All tests are written and most passed once, but low memory stopped every agent before its second run, so nothing is closed and most work is uncommitted.
> The work sits in nine worktrees under `/home/mustafa/Projects/rx-e2e-wt/`. Nothing is lost.
> **Next step:** with PhpStorm closed (or 3+ GB free), resume ONE ticket at a time, starting with 203 and 204, which are closest to done.

## Resume

- `cs resume d73ba262-a0b4-4607-ab74-bd2f8c905fbd`, run from `/home/mustafa/Projects/rx-e2e` (branch `main`). The session's agents can be resumed with SendMessage, or start fresh agents with the brief below.
- Agent brief and run scripts are saved in `~/Projects/workboard/parked/2026-12-10-rx-e2e-backlog-run/` (`BRIEF.md`, `e2e-run.sh`, `e2e-check.sh`). The scratchpad copies under `/tmp/claude-1000/s/001344246544/scratchpad/` go away on reboot. If they're gone, copy the scripts back there or fix the paths in the brief.
- `e2e-run.sh` takes a shared lock so only one Playwright run touches PMS at a time. Its container is now named and removed when the shell dies. Before that fix, a killed shell left its run going against PMS without the lock.
- The insurance tickets run on `local-queue`: start it with `docker compose -f compose.pms-queue.yaml up -d` (it's down now).

## Done so far

- Pushed to `main`:
  - `2aa417b`: rule `E2E19` changed. Agents check money against PMS code and docs and write it under `## Money checked`. They no longer wait for the owner.
  - `94a25d6`: ticket 100's money checked.
- Ran the pending landlord and tenant migrations on local PMS 8008 (owner allowed it). Tenant `MP Trial Group` failed on a MySQL privilege error (`sql_require_primary_key`). The tests don't use it.
- Per ticket (worktree `/home/mustafa/Projects/rx-e2e-wt/t<id>`):

| Ticket | Where it stands |
|---|---|
| 203 barcode damage, 204 expiry and restore (`t203`) | Nearly done. 203: all damage tests passed. 204: 7 of 8 passed, and the failing lookup is fixed. Bug `PMS-007` confirmed and written in `docs/pms/issues.md`: un-damaging a barcode that isn't damaged is accepted and adds a box of stock. Needs two clean runs, a wrong-value check, `## Result`, commit, push. |
| 250 cash sale (`t250`) | Passed once in full (5 tests). Money corrected to 141.60, 165.20 and 94.40 (prices now set at setup). The receipt was dropped: it gives a 500 on local because S3 isn't set up. Needs one more pass, a wrong-value check, close, push. |
| 100 claim review setup (`t100`) | Money checked and pushed. It was blocked on migrations, which are now run. Never ran end to end. The status in the ticket is back to `open`. `AGENTS.md` `E2E1` is fixed in the worktree (`insurance-claims` gets both logins). |
| 130 wallet setup (`t130`) | Money checked, none wrong. The spec stalled for 30 minutes after login on local-queue, then was killed. Never ran fully. |
| 300 staff and roles (`t300`) | Fully written (user and role factory, page objects, specs). Never ran. |
| 149, 150 wallets (`t149`) | Partly written, stopped by the usage limit. No report yet. |
| 151, 152 settlement (`t151`) | Partly written, stopped by the usage limit. No report yet. |
| 201, 202 opening stock (`t201`) | Money check in progress, stopped by the usage limit. |
| 205, 206 quick barcode and list (`t205`) | Partly written, stopped by the usage limit. Touches `pages/BarcodesPage.ts`, like `t203`. |

## Next steps

1. Free memory (close PhpStorm), then resume `t203`: two passes of `specs/barcodes`, a wrong-value check, close 203 and 204, push.
2. Same for `t250`, then `t100` and `t130` (start `local-queue` first), then `t300`.
3. Then the four groups stopped by the usage limit, one at a time: 149/150, 151/152, 201/202, 205/206. Rebase each on `main` first: `t205` and `t203` both edit `pages/BarcodesPage.ts`.
4. Keep at most two agents at a time on this machine. With 9 agents, runs waited 30-40 minutes for the lock, and the waiting shells were killed for memory.
5. When everything is merged, `git worktree remove` each `rx-e2e-wt/t*` and delete the `wt/t*` branches.

## Open questions / decisions waiting on the owner

- Should the `MP Trial Group` tenant be migrated? Its MySQL user needs `SESSION_VARIABLES_ADMIN`.
- `rx-main-redis-1` uses about 3.3 GB. That's worth checking, since memory is the bottleneck.

## Uncommitted changes

- `/home/mustafa/Projects/rx-e2e` (main): `M README.md` (the owner's own edits, left alone).
- Each worktree holds its ticket's uncommitted files (listed with `git -C ../rx-e2e-wt/t<id> status --short`). The biggest are `t203`, `t205`, `t250` and `t300`, which have new page objects, fixtures and specs.

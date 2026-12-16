# Handoff: anime effects round two (SAKUGA-FX-2), slices 2 to 9, by hand

> **Read this first (2026-12-02, superseded).** The hand sessions are over: slices 2 to 9a are on `main` (last one `32f4a8df`). Everything left went back to the night run: `.git/night/autostart-20261202.sh` closes run `20261130-041702` without pushing, then starts a new run from `.git/night/queue-20261202.txt` with 2 lanes. Next step: `scripts/night.py status` (or `/night status`); the owner runs `scripts/night.py finish` to push.

## Where things stand (2026-12-02, about 09:00)

- Slice 9b (import, empty screens, first welcome, sync push, readiness, the six other Undo toasts, the copy buttons slice 7 left) was half-built by hand and never reviewed or verified. It is saved as branch `wip/sakuga-fx-2-s9b` (one commit on `32f4a8df`) and as stash "SAKUGA-FX-2 slice 9b WIP"; the main checkout is clean. The new run's `SAKUGA-FX-2-s9b` item (a Sonnet worker) cherry-picks it and finishes it.
- The new run's queue, in order: slice 9b, slice 10 (workflows), slice 11 (live walk and docs, after 9b and 10), file upload Binary mode (`UX-file-upload-body-b`, from `wip/ux-file-upload-body-b`), file upload import and export (`-c`), then three promoted items parked earlier with their work kept: `UX-workflow-a11y-focus-names`, `UX-endpoint-selection-shift-arrows`, `UX-response-timing-direct-sends`. Each continues from a `wip/<id>` branch; old review findings sit on `wip/<id>-notes` branches, because night workers can't read other lanes or `.git`.
- Once the new run has landed slice 9b, drop the stash "SAKUGA-FX-2 slice 9b WIP" and delete the `wip/*` branches.

## Where things stood (2026-11-30, about 11:00)

- Slice 1 (settings model, engine, sound engine) is on local `main` as `e3a6d190`.
- Slice 2 (level picker, Sound switch, power-up) is built but not landed. It's in lane `/home/mustafa/Projects/api-workspace-lanes/sakuga-fx-2-s2` (branch `lane/sakuga-fx-2-s2`): commit `1a0d650c` plus uncommitted edits from a Sonnet fixer that the usage limit cut off mid-way. The Opus review asked for changes.
- Slices 3 to 9 haven't started.
- In the night run, slices 2 to 9 are parked with the reason "taken by the owner for a hand session". Slice 10 now depends on nothing and slice 11 depends only on slice 10. **Don't run `scripts/night.py resume` until slices 2 to 9 are on `main`,** or slice 10 would start without the level picker. The run also still holds the Binary body mode build (`UX-file-upload-body-b`, which had barely started) and the file upload import/export part (`UX-file-upload-body-c`); `resume` continues both. A backup of the item files from before this change is in `.git/night/20261130-041702/items.backup-before-hand-session/`.

## Suggested sessions

1. **Session A: finish and land slice 2.** This is the showcase slice: one Sonnet implementer and one review. About 1 hour.
2. **Session B: slices 4, 5, 6, 7, 8, 9, then 3**, through the free agent. This is most-seen first; the Tune it panel (slice 3) goes last because it shows least in a demo. It can run unattended.
3. **Then:** `scripts/night.py resume` (or `/night resume`) for slices 10 and 11 and the file upload items.

## Prompt for session A (slice 2)

```text
Finish and land slice 2 of the anime effects round two (SAKUGA-FX-2: level picker, Sound switch, power-up).
My usage is almost full: you coordinate on Sonnet, hand the editing to one `implementer` (Sonnet) subagent,
use `offload` for any big reading, and keep your own context small.

Background is in ~/Projects/workboard/parked/SAKUGA-FX-2-hand-session.md. Short version:
- The work is in lane /home/mustafa/Projects/api-workspace-lanes/sakuga-fx-2-s2 (branch lane/sakuga-fx-2-s2):
  commit 1a0d650c plus uncommitted edits from a Sonnet fixer that the usage limit stopped mid-way.
- The review findings to fix are in .git/free-agent/lanes/sakuga-fx-2-s2/SAKUGA-FX-2-s2.findings-1.md
  (full review: .git/night/20261130-041702/items/SAKUGA-FX-2-s2/review.reply.md). Fix all six Important
  ones: the 220 ms full-window flash must be at most 150 ms; fx-power-up needs its full body; drop the two
  always-visible sentences on Profile; the level picker needs arrow keys (native radio inputs or a roving
  tabindex); a real test that Anime opening runs the freeze; and make the power-up obvious at Bold.
  Take suggestions 8 and 9 too, since they are small.
- The plan is docs/plans/SAKUGA-FX-2.md (slice 2 in section 6; take section 7's recommendations as written).
- The docs note for this slice is .git/free-agent/lanes/sakuga-fx-2-s2/SAKUGA-FX-2-s2.docs-note.md.

Steps:
1. Check the lane's uncommitted edits against the findings once (git -C <lane> diff --stat); the implementer
   continues from them, it doesn't start over.
2. One implementer subagent works in the lane: fixes the findings, runs `scripts/lane.sh verify sakuga-fx-2-s2 --fix`,
   and leaves the work uncommitted.
3. A `reviewer` subagent re-reviews only the fix against the six findings; the `product-owner` subagent
   looks at the picker and the power-up at the same time.
4. Commit in the lane (one commit, squash with 1a0d650c, session report per CLAUDE.md §4a.10), then
   `scripts/lane.sh land sakuga-fx-2-s2`. Then update the docs the docs note names, in their own commit on main.
5. Walk it live once (level picker, each level on Send, Anime opening title card on theme switch), light theme only.
6. Don't push. Don't touch the night run. Stop what you started.
```

## Prompt for session B (slices 3 to 9 on the free agent)

```text
/free-agent-run SAKUGA-FX-2-s4 SAKUGA-FX-2-s5 SAKUGA-FX-2-s6 SAKUGA-FX-2-s7 SAKUGA-FX-2-s8 SAKUGA-FX-2-s9 SAKUGA-FX-2-s3

Each id is that slice of docs/plans/SAKUGA-FX-2.md section 6, exactly as written there; take section 7's
recommendations as written (default level Off, sound still plays under reduced motion, constant visuals off
in Tune, green streak in memory per suite, Japanese title with English subtitle). Slice 2 is already on main.
My usage is almost full, so keep Claude spend down:
- Use Sonnet planners, not Opus. A slice over the free-agent cap is split into parts that fit
  (as slice 2's planner split it into 2a/2b/2c), and every part goes to the free agent. A Sonnet pickup
  only after the free agent failed. Opus is for the code review only.
- Use `offload` for big reading.
- If the usage limit hits, stop cleanly; the ledger lets the next session continue.
Background is in ~/Projects/workboard/parked/SAKUGA-FX-2-hand-session.md. Don't touch the night run and don't push.
At the end: one `scripts/verify.sh --full --fix`, then the `Feature: complete` commit, then the live walk of what landed.
```

## When slices 2 to 9 are on `main`

Run `scripts/night.py resume`. It builds the workflows slice (10), then the closing walk and docs (11), plus the two file upload items. Then `scripts/night.py finish` runs the full checks and pushes.

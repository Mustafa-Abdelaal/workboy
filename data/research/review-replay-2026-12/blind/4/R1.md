> **Verdict: CHANGES REQUESTED.** The collapse rule and the re-push behavior look right, and the test expectations check out when I recompute them by hand. But the new step that deletes folders emptied by a push can silently delete a folder's auth-area target. That is team-layer config, so it is a Critical finding.

## What I checked

**The collapse rule (`FolderCollapse`, `OpenApiMapper::folderPath`).** A folder is kept only when at least two endpoints sit in it or below it. Nested tags, untagged endpoints, multi-tag endpoints and the depth limit all behave correctly. Counting prefixes is monotonic, so a kept folder always keeps its ancestors. Counting runs after the duplicate-key and key-length filters, so it matches the endpoints that get planned.

**The mapper test expectations.** I recomputed all ten `folderPath` values in `OpenApiMapperTest` by hand from the spec in the test. They match. The new tests assert values, not just counts. The changed integration and controller tests only add a second endpoint so the deep-tag failure still happens. Nothing was loosened.

**Re-push idempotence.** An unchanged spec gives the same folders each time, so nothing moves and nothing is created or deleted again. A dropped endpoint moves its sibling to the parent and deletes the emptied folder once. A re-added endpoint recreates the folder once. I found no reparenting loop.

**Protected content that stays safe.** `deleteEmptyFolders` only deletes a folder marked `generated`, with no endpoints of any kind (including other members' local-only rows) and no subfolders. A hand-made folder is never deleted. A user-added endpoint keeps its folder alive.

**Not verified:** I did not read `CLAUDE.md`, `docs/rules/review-checklist.md` or the rule files, so the checklist-ID walk is not done. The plan file and the progress file are not in this checkout, so I could not compare the `OpenApiMapper.php` edit size against the plan. The diff itself is about 34 changed lines, mostly moved code.

## Findings

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|
| 1 | Critical | ADR 037 §5, ADR 039, ADR 038 team layer | `backend/app/Services/OpenApiImportService.php:365`, `backend/app/Services/SyncDeletionService.php:180-200`, migration `2026_10_26_000002` (`auth_area_targets.folder_id` is `cascadeOnDelete`) | The new call to `deleteEmptyFolders` for vacated folders deletes a generated folder with no check for an auth-area target. The database then cascades and deletes that target row. | The owner puts the folder `Users` (two endpoints) into an auth area called *Tenant API*. A push retags one endpoint to `Accounts`. `Users` is now empty, so it is deleted, and its *Tenant API* target is dropped with it. The endpoint that remains falls back to *Everything else*, which may use a different login. The summary does not mention this. The old path (an endpoint deleted) had the same hole, but this change makes it happen on every re-tag. | Skip folders that have an `AuthAreaTarget` row in `deleteEmptyFolders` (keep the empty folder), or re-point the target to the parent folder. The owner should pick which, because keeping the empty folder works against the one-endpoint rule. Add a test for both cases. |
| 2 | Important | ADR 037 §5, your "renamed folder" rule | `backend/app/Services/SyncDeletionService.php:188`; `backend/app/Services/FolderService.php:98` | `generated` is set only at creation and is never cleared on rename. So a folder the owner renamed still counts as generated. | The owner renames the generated folder `Users` to `Accounts`. Its only endpoint is then retagged, so the folder empties and is deleted with the owner's name. No endpoint is lost, but the rename is silently undone. | Delete a vacated folder only when its name still equals the name the importer would give it. Otherwise keep it. Add a test. |
| 3 | Important | Test coverage | `backend/tests/Feature/SyncDeletionTest.php`, `OpenApiImportControllerTest.php` | No test covers the new path. Nothing checks that a folder which goes empty after a move is deleted, that a hand-made folder is kept, or that a folder with an auth target survives (finding 1). The existing folder assertion (`SyncDeletionTest.php:160`) covers only `deleteEndpoints`. | A regression in the new call would pass the suite. | Add a feature test: a two-endpoint folder, one endpoint retagged; assert the folder is gone and the other endpoint is at the root. Add a second for a hand-made folder and a third for an auth-target folder. Assert values, not only status. |
| 4 | Important | Rule 11 (docs) | `docs/source-sync.md` §7 (around lines 348–374) | The commit does not touch `source-sync.md`. Its §7 still describes the namespace and controller algorithm. It does not describe the two-endpoint rule or the removal of emptied folders. | A developer reading §7 gets the old placement rules. | Add a short pointer in §7 to ADR 029's amendment, with the two-endpoint rule and the emptied-folder removal. |
| 5 | Suggestion | Docs consistency | `docs/decisions/029-source-sync-placement-and-names.md` (the bullet before the amendment) | That bullet says the first push into an older project files only new endpoints by the new rules. The amendment says placement is written on every push. The two read as contradictory. | An owner reads the old bullet and expects existing endpoints to stay put on the first push. | Reword the old bullet to say the amendment supersedes it. |

Other things I checked and found acceptable:

- **Moves of existing rows are silent.** They are not counted in the summary, which matches ADR 038 §2. Endpoint IDs are kept, so open tabs and bookmarks still work. The row's `order` inside its new folder is reset by `placeInFolderForImport`. Say this in the owner's notes if you want it visible.
- **No public Resource or DTO shape changed.** `deleteEmptyFolders` going from private to public is a service-internal change.
- **No new UI text,** so the text budget is not affected.
- **`features.md` and the handbook sentence are accurate,** apart from the rename and auth-target gaps above.

Checklist coverage: not walked (I did not load `docs/rules/review-checklist.md`). Violations found: Rule 11 (finding 4) and ADR 037/039 safety (findings 1–2).

Not reviewed / uncertain: the plan and progress files are not in this checkout, so I could not check the agent's claims or the plan's size estimate. I did not run any tests, as instructed. The 409 refusal and rollback path is trusted from the code's own comments, not re-traced.

Bottom line: fix finding 1 before merge (the folder deletion must not drop auth-area targets), and add the three tests in finding 3 with it.
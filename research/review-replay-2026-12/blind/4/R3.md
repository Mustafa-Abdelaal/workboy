## Review: UX-sync-folder-fragmentation (commit 8ee24199, lane i3)

> The collapse rule in `FolderCollapse` is correct, and the mapper edit is small. I found one Critical data-loss path: a folder that an auth area targets can be deleted by the new cleanup step, and the push loses that area target. The new importer cleanup has no test of its own, and the main mapper test was rewritten instead of extended. Cross-environment pushes can also churn rows between folders. I did not run any tests. I could not read the plan or the progress file.

**Verdict: CHANGES REQUESTED**

### What I checked and found fine

- **The `FolderCollapse` rule is correct.**
  - It keeps the longest prefix that at least 2 documents' paths pass through.
  - Counts only fall as prefixes get longer, so "longest" is well defined.
  - `[A,B]` + `[A,C]` both land in `A`.
  - A parent with 1 own endpoint and a child with 2 keeps both folders.
  - Untagged endpoints and lone documents land at the root.
  - Only the first tag is used, as before.
  - The collapse only shortens a path, so the folder depth limit can't be hit by it.
- **The new cleanup does not delete hand-made content.** `deleteEmptyFolders` only touches folders with `generated = true`. It skips any folder that has an endpoint of any kind, including a member's local-only row, or a subfolder. `Folder::endpoints()` has no scope that hides rows. A dry run or a refused push runs inside the rolled-back transaction.
- **A re-push of an unchanged spec is stable.** The contract hash does not include `folderPath`. Rows already in the collapsed folder produce no write, and no folder is created or deleted.
- **Moving existing rows is allowed.** ADR 038 §2 puts folder placement in the source layer, and the owner decision of 2026-10-26 explicitly says the next push removes sync-made folders left empty. Endpoint ids don't change, so tabs and bookmarks keep working.
- **No public Resource or DTO shape changed.**
- **The size of the `OpenApiMapper.php` edit is proportionate.** It is about 34 lines plus a 45-line helper class.

### Findings

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|
| 1 | **Critical** | ADR 039 §1 / ADR 037 §5 | `OpenApiImportService.php:365`, `SyncDeletionService.php:180-195` | `deleteEmptyFolders` checks only endpoints and subfolders. A folder can also be the target of an auth area (`auth_area_targets.folder_id`), and that row cascades on folder delete. ADR 039 says folders are the intended way to set an area. | A team lead assigns a "Tenant API" area (its own login) to a generated folder like "Auth" or "Billing" that holds one endpoint. The next push moves that endpoint to the root and deletes the empty folder, so the area target cascades away. The endpoint now falls into *Everything else* and sends the wrong login. This is silent and shared across the team. It is also likely: 18 of 39 synced folders held one endpoint. | Never delete a folder that has an `AuthAreaTarget`. Better, don't collapse a folder an existing row sits in when that folder is an area target. Add a test: an area-targeted single-endpoint generated folder survives the push with its target intact. |
| 2 | Important | ADR 031/038, multi-environment | `OpenApiMapper.php:66-70` | The collapse reads only the pushing document's operations, but rows are shared by every environment's source. Before this change a folder path depended on the endpoint alone. Now it depends on the other endpoints in the document. | Dev has 2 `Customers` endpoints and staging has 1. A dev push puts both in the `Customers` folder. A staging push moves its one endpoint to the root, and the other stays because another source has it. The next dev push moves it back. The row is reordered each time, and the folder is repeatedly created and left holding one row. The author's own changed test (`IntegrationSyncControllerTest.php:1219`) shows this flip. | Make the decision stable across sources. For example, count against the union of the stored contracts' endpoints, or never move a row out of a generated folder that still holds other rows. Add a test that alternates two environments. |
| 3 | Important | Test coverage | `OpenApiImportService.php:242-365` (no test) | The new vacated-folder cleanup has no test. The only changes in `SyncDeletionTest` and the feature tests are inputs made to keep old tests passing. | The cleanup could delete a folder holding a hand-made endpoint, or stop deleting emptied folders, and the suite would stay green. | Add feature tests for: (a) a second push after the tag drops to one endpoint moves it out and removes the sync-made folder; (b) a folder holding a hand-made endpoint, a hand-made subfolder, or another member's local-only row is kept; (c) a second identical push does nothing; (d) the area-target case from #1. |
| 4 | Important | Tests not loosened | `OpenApiMapperTest.php:327-358` | The existing test was rewritten to match the new output instead of getting second endpoints, as the plan said. Eight of the ten expected paths were deleted or turned into `[]`. | Humanising `CartItem` into "Cart Item" and splitting `Pos/CartItem` on the slash are no longer asserted anywhere. The landlord and tenant split that this test was written for (ADR 029) is gone: the landlord case now expects `[]`. A regression there would pass. | Restore the original paths by adding a second endpoint for each tag, and keep the new collapse assertions as separate tests. |
| 5 | Suggestion | ADR 037 §5 | `FolderService.php:54-70` | A person who renames or moves a generated folder leaves it `generated = true`. It also counts as vacated if it ends up empty. | The renamed folder "People" is empty after a push moves its row back into "Users", so the push deletes "People". This is the same class of loss as #1, with a smaller blast radius. | Either set `generated = false` on a manual rename or move, or document that the push may delete a renamed generated folder once it is empty. |
| 6 | Suggestion | Docs, Rule 11 | `docs/handbook/user-guide/project-management.md` | I only checked the docs the commit touched: ADR 029, `features.md`, the technical handbook, the backlog and the feedback doc. The user-guide Source Sync section was not updated. It still says folders come from tags, and nothing there says endpoints in a one-endpoint tag go to the root. | A user sees an endpoint at the root and has no explanation. | Add one sentence to the user guide. Also mention the unmanaged (no integration) path in the docs, which does not clean up (#7). |
| 7 | Suggestion | ADR 029 | `OpenApiImportService.php:541,628` | In a project without an integration and without override, only a row at the root is "misplaced". Existing single-endpoint folders therefore stay and nothing is vacated. | The owner decision says the next push removes them, but that only happens in projects with an integration or with override. | Document it, or accept it explicitly. |

**Checklist coverage:** walked the sync, deletion and tenancy blocks, the contract (no Resource change), tests, and Rule 11 docs. I did not walk the frontend blocks, since the diff has no frontend changes. Violations: the Critical in #1 and the missing coverage in #3 and #4; I did not look up their checklist IDs.

**Not reviewed or uncertain:**
- I could not read the plan or the agent's progress file, so I could not compare the edit size to the plan.
- Whether pre-2026-10-18 folders still sit at `generated = false` depends on production data. That limits how many folders #1 hits, but it does not remove the risk.

**Bottom line:** the rule itself is sound, but the new "delete the folder it emptied" step can silently wipe an auth-area assignment and needs a guard and tests before it merges.
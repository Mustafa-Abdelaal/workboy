## Part A: CHANGE MAP and CONTEXT PACK

### CHANGE MAP

The four doc files in this chunk describe the new single-endpoint folder rule (commit 8ee24199, dated 2026-11-12). Its code is in other chunks. The handbook gets one sentence naming `FolderCollapse` and the folder cleanup after moves. The shipped feature list gets a bullet. The feedback log and priority ranking mark UX-sync-folder-fragmentation shipped on 2026-11-12. No code, tests or API shapes change in this chunk.

- `docs/handbook/technical/project-management.md` — line 163 (file-import paragraph): adds "The mapper uses `FolderCollapse` to keep only folder paths that have ≥2 endpoints in the document; the importer removes generated folders that its moves leave empty."
- `docs/product/features.md` — line 67: new bullet "Single-endpoint tags no longer create folders (UX-sync-folder-fragmentation)". It says the folder appears when a second endpoint shares the tag and "disappears when only one remains"; generated empty folders are removed; hand-made folders are never deleted.
- `docs/product/feedback.md` — line 22: the 2026-10-26 "Sidebar, sync" row now says "**shipped 2026-11-12**" for UX-sync-folder-fragmentation.
- `docs/product/priorities.md` — line 39: row 18 status changed from "promoted (2026-10-26)" to "SHIPPED 2026-11-12".

Risk flags:
- `docs/product/features.md:67` — describes folder deletion ("Generated folders left empty are removed") and the claim that a folder "disappears when only one remains". The text is not code, but the claim is checked against the deletion code below.
- `docs/handbook/technical/project-management.md:163` — describes the folder cleanup after moves, which is a deletion path in the import.

Not in the diff but relevant:
- `docs/source-sync.md:114` — still says the folder is "the path's scope … followed by `tags[0]`". Not updated.
- `docs/source-sync.md:352-374` — §7 "Folder Placement Algorithm" still describes the controller-namespace algorithm. This predates the change and is out of scope for this diff.
- `docs/handbook/user-guide/project-management.md:359` and `:366` — user-facing folder description, not updated. Quoted in Part B.
- `docs/handbook/user-guide/visual-guide-project-management.md` — screenshots are not verifiable from text. Unchecked.
- `backend/app/Services/OpenApiImportService.php:248-250, 365`, `backend/app/Services/SyncDeletionService.php:175-199`, `backend/app/Services/SourceSync/OpenApiMapper.php:66-70, 159-174`, `backend/app/Services/SourceSync/FolderCollapse.php` — the code the docs describe (other chunks).

### CONTEXT PACK

Changed things in this chunk are doc text, so the pack covers the code the new doc claims describe: the helper, its only caller, the folder cleanup path, and the folder lookup used by the import.

#### backend/app/Services/SourceSync/FolderCollapse.php:1-45 — the helper behind "≥2 endpoints in the document" and "appears when a second endpoint shares the tag"

```php
<?php

namespace App\Services\SourceSync;

/**
 * Collapses folder paths by keeping only prefixes that appear in at least two input paths.
 * Each output path is the longest prefix of the corresponding input path whose count is >= 2,
 * or an empty array if no such prefix exists.
 */
final class FolderCollapse
{
    /**
     * @param  list<list<string>>  $paths
     * @return list<list<string>>
     */
    public static function paths(array $paths): array
    {
        // Count how many input paths pass through each prefix (including the full path)
        // Key is implode("\0", prefix) for array keys
        $counts = [];
        foreach ($paths as $path) {
            for ($len = 1; $len <= count($path); $len++) {
                $prefix = array_slice($path, 0, $len);
                $key = implode("\0", $prefix);
                $counts[$key] = ($counts[$key] ?? 0) + 1;
            }
        }

        // For each input path, find the longest prefix with count >= 2
        $result = [];
        foreach ($paths as $path) {
            $longest = [];
            for ($len = 1; $len <= count($path); $len++) {
                $prefix = array_slice($path, 0, $len);
                $key = implode("\0", $prefix);
                if (($counts[$key] ?? 0) >= 2) {
                    $longest = $prefix;
                }
            }
            $result[] = $longest;
        }

        return $result;
    }
}
```

#### backend/app/Services/SourceSync/OpenApiMapper.php:66-70 — the only caller of `FolderCollapse::paths`

```php
        // Compute collapsed folder paths for all operations (UX-sync-folder-fragmentation)
        $folders = FolderCollapse::paths(array_map($this->folderPath(...), $operations));
        foreach ($operations as $i => $operation) {
            $operations[$i]['folderPath'] = $folders[$i];
        }
```

#### backend/app/Services/SourceSync/OpenApiMapper.php:159-174 — the uncollapsed folder path (scope plus first tag) that the helper is applied to

```php
    /**
     * Computes the folder path for an operation from its path scope and first tag.
     *
     * @return list<string>
     */
    private function folderPath(array $operation): array
    {
        $spec = $operation['operation'];
        $tag = $this->list($spec['tags'] ?? null)[0] ?? null;
        [$scope] = $this->splitScope($operation['path']);

        return array_values(array_filter(array_map(
            fn (string $segment) => $this->limit($this->humanizeTag($segment)),
            [...$scope, ...(is_string($tag) ? explode('/', $tag) : [])],
        ), fn (string $segment) => $segment !== ''));
    }
```

#### backend/app/Services/OpenApiImportService.php:248-250 and 365 — what the cleanup is handed: the previous folder of every planned row, not only rows the import moved

```php
            if ($row?->folder_id !== null) {
                $vacatedFolderIds[] = $row->folder_id;
            }
```

```php
        $this->syncDeletionService->deleteEmptyFolders($project->id, array_values(array_unique($vacatedFolderIds)));
```

#### backend/app/Services/SyncDeletionService.php:175-199 — the cleanup itself

```php
    /** Folders the importer created that are left with no endpoint of any kind and no subfolder, then
     *  their parents likewise. A hand-made folder is never deleted. Also called by the importer for
     *  folders its moved endpoints left.
     *
     *  @param  list<string>  $folderIds */
    public function deleteEmptyFolders(string $projectId, array $folderIds): void
    {
        $queue = array_unique($folderIds);
        while ($queue !== []) {
            /** @var Folder|null $folder */
            $folder = Folder::query()
                ->where('project_id', $projectId)
                ->whereKey(array_pop($queue))
                ->where('generated', true)
                ->first();
            if ($folder === null || $folder->endpoints()->exists() || $folder->children()->exists()) {
                continue;
            }
            $parentId = $folder->parent_id;
            $folder->delete();
            if ($parentId !== null) {
                $queue[] = $parentId;
            }
        }
    }
```

#### backend/app/Services/SyncDeletionService.php:105, 131 — contract removal and the deletion path only pass the folders of the deleted endpoints; a surviving sibling is not re-homed

```php
            $folderIds[] = $endpoint->folder_id;
```

```php
        $this->deleteEmptyFolders($projectId, array_values(array_filter($folderIds)));
```

#### backend/app/Services/FolderService.php:81-99 — folder lookup for the import; matches by name under the parent, regardless of the `generated` flag

```php
    /** Import path (ADR 028 §1): the folder named `$name` under `$parentId` (null = the
     *  project root), created last among its siblings when there is none (ADR 028 §4). One it
     *  creates is `generated`, so sync deletion may remove it once it is empty (ADR 037 §5). */
    public function findOrCreateForImport(Project $project, ?string $parentId, string $name): Folder
    {
        /** @var Folder|null $folder */
        $folder = $this->getQuery()
            ->where('project_id', $project->id)
            ->where('parent_id', $parentId)
            ->where('name', $name)
            ->orderBy('order')
            ->first();
        if ($folder !== null) {
            return $folder;
        }

        $dto = FolderDTO::fromArray(['name' => $name, 'parent_id' => $parentId]);
        $this->validateBeforeCreate($project, $dto);
        $maxOrder = $project->folders()->where('parent_id', $parentId)->max('order') ?? -1;

        return $project->folders()->create([...$dto->toArray(), 'order' => $maxOrder + 1, 'generated' => true]);
    }
```

#### docs/source-sync.md:114 — the sentence the diff left stale (quoted for the Part B table)

```
Postboy maps only standard OpenAPI (ADR 028 §4): the folder is the path's scope (server variables, then a version such as `v1`; a literal `api` is dropped) followed by `tags[0]` (`/` separates nested folders), …
```

---

## Part B: RULE SWEEP

Blocks walked: CLAUDE.md §1, §1a, §2 (rules 10–14); `docs/rules/review-checklist.md` DOC-01 to DOC-04 and UI-13; CLAUDE.md Rule 11. Rule 10 is n/a: no public shape changes in these files. UI-13 is n/a: no new UI strings are added, only doc text. `docs/rules/testing.md` is n/a: no tests here. No suites were run.

| # | Rule ID | File:line | Quoted code | What the rule requires | Suggested severity |
|---|---|---|---|---|---|
| 1 | DOC-02 | `docs/product/features.md:67` | "the folder appears when a second endpoint shares the tag, and disappears when only one remains" | A claim must be true. The code only sweeps folders of *deleted* endpoints (`SyncDeletionService.php:105, 131`). Contract removal leaves a surviving sibling in its two-endpoint folder until the next push re-homes it. The folder therefore keeps one endpoint, so "disappears when only one remains" is false until a later push. | Important |
| 2 | DOC-01 (Rule 11) | `docs/handbook/user-guide/project-management.md:359` | "followed by the operation's first tag (`Pos/Cart` becomes a **Pos** folder with a **Cart** folder inside), so `/{tenant}/api/v1/media/{media_id}` tagged `Media` lands in **Tenant → V1 → Media**" | A user-facing doc must not be false after a behaviour change. A tag with one endpoint in the push no longer gets its own folder (`FolderCollapse`, `OpenApiMapper.php:67`), so the example is wrong for any single-endpoint tag. Add the single-endpoint exception: the endpoint goes into the parent (here **Tenant → V1**). | Important |
| 3 | DOC-02 | `docs/source-sync.md:114` | "the folder is the path's scope … followed by `tags[0]`" | The spec must not state a rule the code no longer applies. A one-endpoint tag gets no folder of its own (`OpenApiMapper.php:67`). Add the collapse rule here, or cross-reference the handbook. | Important |
| 4 | DOC-02 (wording) | `docs/handbook/user-guide/project-management.md:366` | "the next push files its endpoints back under the contract's folder, found or created by name" | For a single-endpoint tag, "the contract's folder" is now the parent, not a tag folder. Clarify. | Suggestion |
| 5 | DOC-03 (placement, not a rule break) | `docs/handbook/technical/project-management.md:163` | "The mapper uses `FolderCollapse` to keep only folder paths that have ≥2 endpoints in the document" | The sentence sits in "The file import" paragraph, but the mapper also runs for the token push. Moving it to the push paragraph (line 151) would keep the doc accurate for both. The wording "≥2 endpoints in the document" omits that a folder is kept when two endpoints sit below it. | Suggestion |

Checked and passing:
- `docs/product/priorities.md:39`, `docs/product/feedback.md:22`, `docs/backlog.md:88`: "SHIPPED 2026-11-12" matches the commit date (Nov 12 2026, 04:33 +0200 for 8ee24199). The DOC-04 check passes.
- `docs/product/features.md:67`, "Generated folders left empty are removed; hand-made folders are never deleted": the `generated` flag in `deleteEmptyFolders` (`SyncDeletionService.php:188`) matches this.
- `docs/handbook/technical/project-management.md:163`, "the importer removes generated folders that its moves leave empty": the call at `OpenApiImportService.php:365` matches this.

`Unsure:`
- Unmanaged projects (file import only) with override `false`: the handbook says `false` rewrites only changed contract parts, and `isMisplaced` covers only root endpoints (`OpenApiImportService.php:263`). An unchanged endpoint in a single-endpoint folder may then not move, which would make row 1's "disappears" wrong in a second way. The logic reviewer should confirm before the wording is changed.
- The `visual-guide-project-management` screenshots may show a single-endpoint folder. Not checked (images).
- `docs/source-sync.md:352-361` and `:401` still describe the namespace-based folder algorithm. This predates the change; not counted as a violation of this diff.

---

## Part C: LINKS TO OTHER CHUNKS

- `docs/handbook/technical/project-management.md:163` ↔ `backend/app/Services/SourceSync/FolderCollapse.php:10` (`FolderCollapse::paths`): the doc describes the helper's rule.
- `docs/handbook/technical/project-management.md:163` ↔ `backend/app/Services/OpenApiImportService.php:248-250, 365` (`vacatedFolderIds`, `deleteEmptyFolders`): "the importer removes generated folders that its moves leave empty".
- `docs/product/features.md:67` ↔ `backend/app/Services/SyncDeletionService.php:131` and `:180` (`deleteEmptyFolders`, `public` since this commit): the "disappears when only one remains" claim depends on whether a contract removal re-homes siblings. It does not.
- `docs/product/features.md:67` ↔ `backend/app/Services/SyncDeletionService.php:188` (`->where('generated', true)`): backs "hand-made folders are never deleted".
- `docs/source-sync.md:114` ↔ `backend/app/Services/SourceSync/OpenApiMapper.php:164` (`folderPath`): the spec sentence describes the uncollapsed path.
- `docs/handbook/user-guide/project-management.md:359` ↔ `backend/app/Services/SourceSync/OpenApiMapper.php:66-70`: the worked example now depends on the collapse rule.
- `docs/product/priorities.md:39`, `docs/product/feedback.md:22`, `docs/backlog.md:88` ↔ commit `8ee24199` (Nov 12 2026): "SHIPPED 2026-11-12" checked against the commit date.
- For the backend chunk: `backend/app/Services/FolderService.php:81-99` (`findOrCreateForImport`) matches folders by name under the parent without checking `generated`, so a hand-made folder with a tag's name is adopted and then protected. A user-renamed generated folder is not found, and a new one is created. The renamed folder may then be emptied by the moves and deleted by `deleteEmptyFolders`. The user guide's "Folders themselves stay yours to rename" does not say so.
- For the backend chunk: the docblock at `backend/app/Services/SyncDeletionService.php:175-177` says the cleanup runs for "folders its moved endpoints left". The caller passes the previous folder of every planned row (`OpenApiImportService.php:248-250`), not only moved rows. The result is the same, since only empty folders are removed, but the comment is narrower than the call.
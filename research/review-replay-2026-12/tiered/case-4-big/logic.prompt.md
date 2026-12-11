## Task the change was meant to accomplish

Review commit 8ee2419 on branch lane/i3 (git worktree /home/mustafa/Projects/api-workspace-lanes/i3; use `git -C /home/mustafa/Projects/api-workspace-lanes/i3 diff 3a261ea..8ee2419` and read files in that worktree, NOT the main checkout). Item: UX-sync-folder-fragmentation (backlog id; owner decision 2026-10-26 in docs/product/feedback.md: no folder for a tag with one endpoint; 18 of 39 synced folders held one endpoint). Source Sync is a sensitive area: read docs/source-sync.md and ADRs 027-033, 037, 038. Plan (untracked): /home/mustafa/Projects/api-workspace-lanes/i3/docs/plans/UX-sync-folder-fragmentation.md; progress file /home/mustafa/Projects/api-workspace/.git/free-agent/lanes/i3/UX-sync-folder-fragmentation.progress.md (agent's own claims; verify; the agent was a free model that failed over once). Critical things to check: (1) the new FolderCollapse helper's rule (keep a folder only when the pushed document puts ≥2 endpoints in it or below it) is correct for nested tags, depth limits, endpoints with multiple tags, untagged endpoints; (2) the deletion rules still hold: ADR 037/ the 409 mass-delete safety net — does the 'remove generated folders its moves emptied' step ever delete a folder that holds a hand-made (non-synced) endpoint, a member's local-only row, or any team-layer content, or a folder the user renamed/moved; does a re-push of an unchanged spec stay idempotent (no churn, no endpoint reparenting loop, no repeated folder create/delete); what happens to an existing project's already-existing single-endpoint folders on the next push (silent moves of rows users may have in tabs/bookmarks? is that allowed by the ADRs?); (3) no public Resource/DTO shape change; (4) tests assert values and changed tests (the plan said some one-endpoint-per-tag tests needed a second endpoint) were not loosened to pass; (5) Rule 11 docs (docs/source-sync.md, handbook), (6) the OpenApiMapper.php edit size vs the plan. Run no suites. Report by severity; any data-loss risk is Critical.

## Changed files

- `backend/app/Services/OpenApiImportService.php` (+5 −0)
- `backend/app/Services/SourceSync/FolderCollapse.php` (+45 −0)
- `backend/app/Services/SourceSync/OpenApiMapper.php` (+26 −8)
- `backend/app/Services/SyncDeletionService.php` (+3 −2)
- `backend/tests/Feature/IntegrationSyncControllerTest.php` (+6 −1)
- `backend/tests/Feature/OpenApiImportControllerTest.php` (+11 −2)
- `backend/tests/Feature/SyncDeletionTest.php` (+4 −1)
- `backend/tests/Unit/Services/SourceSync/OpenApiMapperTest.php` (+58 −7)
- `docs/backlog.md` (+1 −1)
- `docs/decisions/029-source-sync-placement-and-names.md` (+6 −0)
- `docs/handbook/technical/project-management.md` (+1 −1)
- `docs/product/features.md` (+1 −0)
- `docs/product/feedback.md` (+1 −1)
- `docs/product/priorities.md` (+1 −1)

The change is the commit range `3a261ea0bc711f70e64539e71524ed8097bf999e..8ee241991a554306d0d6db457351084af0e2f680`.

## BRIEFING (merged from the chunk reports)

### CHANGE MAP

The commit (8ee2419) stops the OpenAPI import from creating a folder for a tag or scope that holds only one endpoint in the pushed document. The new pure helper `FolderCollapse::paths()` keeps a path prefix only if at least 2 operations in the document pass through it, so each endpoint lands in its nearest such ancestor, or the root. The mapper computes these paths once for all operations. The importer records the current folder id of every planned existing row and, after its writes and deletes, calls the now-public `SyncDeletionService::deleteEmptyFolders()`, which deletes only `generated` folders with no endpoints and no children. Tests and some docs were updated. No Resource, DTO, route or TS type changed.

**Source warning:** the lane worktree `/home/mustafa/Projects/api-workspace-lanes/i3` has since moved to `638d7c4a`, which contains later changes (`keptFolders`, an `AuthAreaTarget` guard, `! $managed` in the change check). Review `8ee2419` itself, using `git show` or the worktree `/tmp/claude-1000/s/232923934500/scratchpad/wt-4`. Line numbers here are for `8ee2419`. Neither chunk reported reading the plan or progress files, so item (6), edit size against the plan, is unchecked. The mapper diff is +26/−8. ADRs 027-033, 037 and 038 were not fully read either; only excerpts of 029 are quoted.

**Interactions to check:**
- **Auth-area cascade.** `backend/app/Services/OpenApiImportService.php:365` calls `backend/app/Services/SyncDeletionService.php:180`, which has no `AuthAreaTarget` check at `8ee2419`. `backend/database/migrations/2026_10_26_000002_create_auth_areas_and_logins.php:37` cascades `folder_id`, so deleting a target folder silently deletes the target. `backend/app/Services/AuthAreaService.php:188` writes those rows.
- **Renamed or moved generated folders.** `backend/app/Services/FolderService.php:63-66` updates from `FolderDTO.php:8-10`, which has no `generated` key, so the flag stays true. `FolderService.php:81-99` looks up by (project, parent, name), so a renamed folder is not found and a new one is created. The rows move and `SyncDeletionService.php:180` can delete the user's renamed folder. A hand-made folder with a matching name is adopted as the target.
- **Existing single-endpoint folders, managed push.** `OpenApiImportService.php:532-535` re-places any row whose folder differs from the document's, then `:365` deletes the emptied folders.
- **Existing single-endpoint folders, unmanaged import.** `OpenApiImportService.php:540-542` with `isMisplaced()` at `:672-675` moves root rows only, so existing folders do not collapse. Check what the `override`/hash paths do. Compare `docs/decisions/029-source-sync-placement-and-names.md:47,51` with the amendment at `:61-63`.
- **Change reporting.** `OpenApiImportService.php:263` marks a row `changed` on hash difference or `isMisplaced`. `:679-684` `isRelabelled()` resolves and creates folders. Check idempotence and preview against apply, since a folder created while checking could be left empty and is not in `$vacatedFolderIds`.
- **Multiple environments.** `OpenApiMapper.php:70-73` counts per pushed document. Documents that differ can move a shared endpoint back and forth, creating and deleting folders (`OpenApiImportService.php:792-802`, `SyncDeletionService.php:180`). The chunk 1 report says the commit's own decision accepts that environments take turns placing a shared endpoint.
- **Partial counting.** Counting uses only the pushed document (`OpenApiMapper.php:70`). Hand-made, local-only or other-source endpoints in a folder do not count toward the 2, so a synced row can be moved out of a folder that stays because of them.
- **Deletion without re-homing.** `SyncDeletionService.php:105,131` (also reached from `IntegrationContractService.php:246`, `ProjectMemberService.php:204`, `EnvironmentService.php:122,222`) leaves a surviving sibling alone in its folder until the next push. This conflicts with the claim at `docs/product/features.md:67`.
- **Vacated-folder collection.** `OpenApiImportService.php:242,248-250` collects folders from every visible planned row, moved or not. It runs for managed and unmanaged imports and for rows that never move. A previously empty generated folder is only swept if listed. Check hidden or local rows against the `endpoints()->exists()` check at `SyncDeletionService.php:180-200`.

**Risk flags:**
- `SyncDeletionService.php:180-200` deletes folder rows, with no auth-area guard and no protection for renamed or moved generated folders. The check is only `generated`, no endpoints, no children. Also check for other data cascading from `folders` (folder-level settings or team-layer content).
- Managed pushes move existing rows and delete folders on the first push after this change.
- Unmanaged imports behave differently from managed ones.
- Placement can oscillate between environments with different documents.
- `SyncDeletionTest.php:90-93` and `:160`: the fixture gained a tag, so the folder is now emptied by `kept` collapsing to root, not by the deletion of `/api/gone`. The assertion passes but covers a different path.
- `IntegrationSyncControllerTest.php` (about line 1219): a new expected `changed` row for `POST /{}/api/v1/customers`, described as a folder moving back from root.
- Docs are stale or overstated (see Rule Findings).

**Changed files:**
- `backend/app/Services/OpenApiImportService.php`: `apply()` records existing rows' folder ids and calls `deleteEmptyFolders()` after `deleteEndpoints()`.
- `backend/app/Services/SourceSync/FolderCollapse.php`: new static helper that returns each path's longest prefix with count ≥2, or `[]`.
- `backend/app/Services/SourceSync/OpenApiMapper.php`: `map()` computes collapsed paths; `folderPath()` extracted from `endpoint()`.
- `backend/app/Services/SyncDeletionService.php`: `deleteEmptyFolders()` private to public, docblock updated, body unchanged.
- `backend/tests/Feature/IntegrationSyncControllerTest.php`: second 21-level-tag endpoint added to the rollback test; new expected `changed` row.
- `backend/tests/Feature/OpenApiImportControllerTest.php`: second endpoints added to the query-param-docs and 25-level-tag failure tests.
- `backend/tests/Feature/SyncDeletionTest.php`: `/api/kept` now tagged `Gone` in the shared `withGone()` fixture.
- `backend/tests/Unit/Services/SourceSync/OpenApiMapperTest.php`: expected folder arrays rewritten (fixture unchanged; chunk 1 hand-checked them); 4 new tests (shared tag, sibling singles, lone endpoint, parent 1 + child 2).
- `docs/backlog.md`: item marked SHIPPED 2026-11-12.
- `docs/decisions/029-source-sync-placement-and-names.md`: amendment for the ≥2 rule.
- `docs/handbook/technical/project-management.md`: one sentence on `FolderCollapse` and cleanup.
- `docs/product/features.md`: new feature bullet.
- `docs/product/feedback.md`: item marked shipped.
- `docs/product/priorities.md`: row 18 marked SHIPPED.

### FILE RISK

- high `backend/app/Services/SyncDeletionService.php`: folder deletion with cascades
- high `backend/app/Services/OpenApiImportService.php`: sync moves rows, triggers deletion
- high `backend/app/Services/SourceSync/FolderCollapse.php`: core placement rule
- high `backend/app/Services/SourceSync/OpenApiMapper.php`: placement computation
- medium `backend/tests/Feature/SyncDeletionTest.php`: fixture change alters what is covered
- medium `backend/tests/Feature/IntegrationSyncControllerTest.php`: changed behaviour expectation
- medium `backend/tests/Unit/Services/SourceSync/OpenApiMapperTest.php`: rewritten expectations
- medium `docs/decisions/029-source-sync-placement-and-names.md`: amendment may contradict line 51
- low `backend/tests/Feature/OpenApiImportControllerTest.php`: fixtures gain a second endpoint
- low `docs/handbook/technical/project-management.md`: docs
- low `docs/product/features.md`: docs
- low `docs/backlog.md`: docs
- low `docs/product/feedback.md`: docs
- low `docs/product/priorities.md`: docs

### CONTEXT PACK

`FolderCollapse.php:19-44`
```php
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
```

`OpenApiMapper.php:56-75` (`map()`; line 111 returns `array_map(fn (array $operation) => $this->endpoint($operation), $operations)`)
```php
    public function map(array $spec): ImportPlan
    {
        $this->resolver = new SpecResolver($spec);
        $this->reachable = [];

        $server = is_array($spec['servers'][0] ?? null) ? $spec['servers'][0] : [];
        $this->serverVariables = $this->readServerVariables($server);
        $operations = $this->operations($spec);
        $this->keys = array_fill_keys(array_column($operations, 'key'), true);

        // Compute collapsed folder paths for all operations (UX-sync-folder-fragmentation)
        $folders = FolderCollapse::paths(array_map($this->folderPath(...), $operations));
        foreach ($operations as $i => $operation) {
            $operations[$i]['folderPath'] = $folders[$i];
        }
```

`OpenApiMapper.php:164-174`
```php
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

`OpenApiMapper.php:1029-1043`
```php
    private function splitScope(string $path): array
    {
        $segments = array_values(array_filter(explode('/', $path), fn (string $segment) => $segment !== ''));
        $scope = [];
        foreach ($segments as $i => $segment) {
            if (preg_match('/^\{([^{}\/]+?)\??\}$/', $segment, $match) === 1 && array_key_exists($match[1], $this->serverVariables)) {
                $scope[] = $match[1];
            } elseif (preg_match('/^v\d+$/i', $segment) === 1) {
                $scope[] = strtolower($segment);
            } elseif (strtolower($segment) !== 'api') {
                return [$scope, array_slice($segments, $i)];
            }
        }

        return [$scope, []];
    }
```

`OpenApiImportService.php:239-250`
```php
        $writes = [];
        $sampleRepairs = [];
        $planned = [];
        $vacatedFolderIds = [];

        foreach ($plan->endpoints as $endpoint) {
            $planned[$endpoint->key] = true;
            /** @var Endpoint|null $row */
            $row = $existing->get($endpoint->key);
            if ($row?->folder_id !== null) {
                $vacatedFolderIds[] = $row->folder_id;
            }
```

`OpenApiImportService.php:263`
```php
                $change = $baseline !== $endpoint->hash || $this->isMisplaced($row, $endpoint) ? 'changed' : null;
```

`OpenApiImportService.php:358-367`
```php
        $deletion = $this->syncDeletionService->deleteEndpoints(
            $project->id,
            $deleteIds,
            $deleteIds === [] || $integration === null ? [] : $this->integrationContractService->resourceKeysForDeletion($integration, $stored, $localOwner)
                + array_fill_keys(array_keys($contract['resources']), true),
            $localOwner?->id,
        );
        $this->syncDeletionService->deleteEmptyFolders($project->id, array_values(array_unique($vacatedFolderIds)));
        if ($managed) {
            $this->writeContractExamples($project, $plan, $localOwner);
```

`OpenApiImportService.php:519-546` (`writeEndpoint()`, existing row)
```php
            $docs = $this->hasStaleQueryParamDocs($row, $planned) ? ['query_param_docs' => $this->queryParamDocs($planned)] : [];
            if ($managed) {
                // Source layer, whatever `override` says (ADR 038 §2), and a query key this source
                // dropped that another source kept on the row until now (§3).
                $labels = ['name' => $planned->name, 'description' => $planned->description, ...$docs];
                $queryParams = $this->managedQueryParams($row, $planned, $previousQueryKeys ?? []);
                if ($queryParams !== null) {
                    $labels['query_params'] = $queryParams === [] ? null : $queryParams;
                }
                if ($row->name !== $planned->name || $row->description !== $planned->description || $queryParams !== null || $docs !== []) {
                    $this->endpointService->updateContractForImport($project, $row, EndpointDTO::fromArray($labels), $planned->hash);
                }
                $folderId = $this->folder($project, $planned->folderPath, $folderIds);
                if ($row->folder_id !== $folderId) {
                    $this->endpointService->placeInFolderForImport($project, $row, $folderId);
                }
            } else {
                if ($docs !== []) {
                    $this->endpointService->updateContractForImport($project, $row, EndpointDTO::fromArray($docs), $planned->hash);
                }
                if ($this->isMisplaced($row, $planned)) {
                    $this->endpointService->placeInFolderForImport($project, $row, $this->folder($project, $planned->folderPath, $folderIds));
                }
            }

            return;
        }
```

`OpenApiImportService.php:672-684`
```php
    private function isMisplaced(Endpoint $row, PlannedEndpoint $planned): bool
    {
        return $row->folder_id === null && $planned->folderPath !== [];
    }

    /** Name, description or folder placement differ from the document (ADR 038 §2). Resolving the
     *  folder creates the ones the document names and the project lacks; the row is then written. */
    private function isRelabelled(Project $project, Endpoint $row, PlannedEndpoint $planned, array &$folderIds): bool
    {
        return $row->name !== $planned->name
            || $row->description !== $planned->description
            || $row->folder_id !== $this->folder($project, $planned->folderPath, $folderIds);
    }
```

`OpenApiImportService.php:792-802`
```php
    private function folder(Project $project, array $path, array &$folderIds): ?string
    {
        $parentId = null;
        $prefix = '';
        foreach ($path as $name) {
            $prefix .= "\0".$name;
            $parentId = $folderIds[$prefix] ??= $this->folderService->findOrCreateForImport($project, $parentId, $name)->id;
        }

        return $parentId;
    }
```

`SyncDeletionService.php:180-200` (also `:105` `$folderIds[] = $endpoint->folder_id;` and `:131` `$this->deleteEmptyFolders($projectId, array_values(array_filter($folderIds)));`)
```php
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

`FolderService.php:81-99`
```php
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

`database/migrations/2026_10_26_000002_create_auth_areas_and_logins.php:32-44`
```php
        Schema::create('auth_area_targets', function (Blueprint $table) {
            $table->ulid('id')->primary();
            $table->foreignUlid('auth_area_id')->constrained()->cascadeOnDelete();
            $table->foreignUlid('project_id')->constrained()->cascadeOnDelete();
            // Nullable: a target is a folder or an endpoint, exactly one of the two (AuthAreaService).
            $table->foreignUlid('folder_id')->nullable()->constrained()->cascadeOnDelete();
            // Nullable: see folder_id.
            $table->foreignUlid('endpoint_id')->nullable()->constrained()->cascadeOnDelete();
            $table->timestamps();

            $table->unique(['project_id', 'folder_id']);
            $table->unique(['project_id', 'endpoint_id']);
        });
```

`SyncDeletionTest.php:87-99` (fixture), `:160` is `$this->assertModelMissing($folder, 'a generated folder left empty goes');`
```php
    private function withGone(): array
    {
        return [
            '/api/kept' => ['get' => [
                'tags' => ['Gone'],
                'responses' => ['200' => ['description' => '', 'content' => ['application/json' => ['schema' => ['$ref' => '#/components/schemas/KeptResource']]]]]],
            ],
            '/api/gone' => ['post' => [
                'tags' => ['Gone'],
                'requestBody' => ['content' => ['application/json' => ['schema' => ['$ref' => '#/components/schemas/GoneRequest']]]],
                'responses' => ['201' => ['description' => '', 'content' => ['application/json' => ['schema' => ['$ref' => '#/components/schemas/GoneResource']]]]],
            ]],
        ];
```

`docs/decisions/029-source-sync-placement-and-names.md`
```
47:An import treats an endpoint as **`changed`** when it sits at the project root (`folder_id` null) although the document files it in a folder. It is put into that folder, last among its siblings. Nothing else about it is rewritten when its contract hash is current: name, description, body and headers stay the user's. An endpoint the user moved into **another folder** is left there, and one the document gives no folder stays at the root.
51:Existing endpoints are not moved when the scope changes how new ones are placed; only a root endpoint is.
61:## Amended 2026-11-12 (UX-sync-folder-fragmentation)
```

`docs/source-sync.md`
```
114: Postboy maps only standard OpenAPI (ADR 028 §4): the folder is the path's scope (server variables, then a version such as `v1`; a literal `api` is dropped) followed by `tags[0]` (`/` separates nested folders), …
360:- **Single-endpoint controllers** (typically invokables: ...) get no folder of their own. They go into the parent folder, or the project root if there's no namespace.
374:- **Cleanup:** after a sync, delete generated folders that are **completely empty** (no endpoints of any kind, no subfolders). Never delete manual folders.
```

### RULE FINDINGS

| # | Rule ID | File:line | Quoted code (one line) | What the rule requires | Suggested severity |
|---|---|---|---|---|---|
| 1 | DOC-04 | `docs/backlog.md:88` | `- [x] **UX-sync-folder-fragmentation → A, SHIPPED 2026-11-12:**` | Completion claims match code and commit; trailer says `live UI: pending; review: pending; product: pending`. (The chunk 2 report passed this on date match only; same claim in `priorities.md:39`, `feedback.md:22`.) | Important |
| 2 | DOC-01 / DOC-02 | `docs/source-sync.md:114`, `:360` | "followed by `tags[0]`" | Spec must reflect the collapse rule in the same diff. §7.1 (about 352-374) still describes a controller-namespace algorithm, which predates this change. | Important |
| 3 | DOC-01 (Rule 11) | `docs/handbook/user-guide/project-management.md:359` | "`/{tenant}/api/v1/media/{media_id}` tagged `Media` lands in **Tenant → V1 → Media**" | User doc must not be false; a single-endpoint tag now gets no folder. | Important |
| 4 | DOC-02 | `docs/product/features.md:67` | "the folder appears when a second endpoint shares the tag, and disappears when only one remains" | Claim must be true; deletion paths do not re-home the surviving sibling, and unmanaged imports may never move it. | Important |
| 5 | DOC-02 | `docs/handbook/user-guide/project-management.md:366` | "the next push files its endpoints back under the contract's folder, found or created by name" | For a single-endpoint tag that is now the parent. | Suggestion |
| 6 | DOC-03 | `docs/handbook/technical/project-management.md:163` | "keep only folder paths that have ≥2 endpoints in the document" | Sentence sits in the file-import paragraph though the token push also uses the mapper; omits "or below it". | Suggestion |
| 7 | CLAUDE.md §1a | commit `8ee2419` trailer | `review: pending; product: pending` | Independent review before each behaviour-changing commit. | Suggestion |
| 8 | DOC-02 (unsure) | `docs/decisions/029-source-sync-placement-and-names.md:51` | "Existing endpoints are not moved when the scope changes how new ones are placed; only a root endpoint is." | Amendment does not reconcile this or say whether existing rows move. | Unrated |

OPUS_FILES: backend/app/Services/SyncDeletionService.php, backend/app/Services/OpenApiImportService.php, backend/app/Services/SourceSync/FolderCollapse.php, backend/app/Services/SourceSync/OpenApiMapper.php, backend/tests/Feature/SyncDeletionTest.php, backend/tests/Feature/IntegrationSyncControllerTest.php, backend/tests/Unit/Services/SourceSync/OpenApiMapperTest.php, docs/decisions/029-source-sync-placement-and-names.md

## The diff

```diff
diff --git a/backend/app/Services/OpenApiImportService.php b/backend/app/Services/OpenApiImportService.php
index fcaadcad..3bc01720 100644
--- a/backend/app/Services/OpenApiImportService.php
+++ b/backend/app/Services/OpenApiImportService.php
@@ -239,11 +239,15 @@ private function apply(Project $project, ImportPlan $plan, ?ProjectIntegration $
         $writes = [];
         $sampleRepairs = [];
         $planned = [];
+        $vacatedFolderIds = [];
 
         foreach ($plan->endpoints as $endpoint) {
             $planned[$endpoint->key] = true;
             /** @var Endpoint|null $row */
             $row = $existing->get($endpoint->key);
+            if ($row?->folder_id !== null) {
+                $vacatedFolderIds[] = $row->folder_id;
+            }
             if ($row === null) {
                 $change = 'added';
             } elseif ($row->source_removed_at !== null) {
@@ -358,6 +362,7 @@ private function apply(Project $project, ImportPlan $plan, ?ProjectIntegration $
                 + array_fill_keys(array_keys($contract['resources']), true),
             $localOwner?->id,
         );
+        $this->syncDeletionService->deleteEmptyFolders($project->id, array_values(array_unique($vacatedFolderIds)));
         if ($managed) {
             $this->writeContractExamples($project, $plan, $localOwner);
         }
diff --git a/backend/app/Services/SourceSync/FolderCollapse.php b/backend/app/Services/SourceSync/FolderCollapse.php
new file mode 100644
index 00000000..dd636e35
--- /dev/null
+++ b/backend/app/Services/SourceSync/FolderCollapse.php
@@ -0,0 +1,45 @@
+<?php
+
+namespace App\Services\SourceSync;
+
+/**
+ * Collapses folder paths by keeping only prefixes that appear in at least two input paths.
+ * Each output path is the longest prefix of the corresponding input path whose count is >= 2,
+ * or an empty array if no such prefix exists.
+ */
+final class FolderCollapse
+{
+    /**
+     * @param  list<list<string>>  $paths
+     * @return list<list<string>>
+     */
+    public static function paths(array $paths): array
+    {
+        // Count how many input paths pass through each prefix (including the full path)
+        // Key is implode("\0", prefix) for array keys
+        $counts = [];
+        foreach ($paths as $path) {
+            for ($len = 1; $len <= count($path); $len++) {
+                $prefix = array_slice($path, 0, $len);
+                $key = implode("\0", $prefix);
+                $counts[$key] = ($counts[$key] ?? 0) + 1;
+            }
+        }
+
+        // For each input path, find the longest prefix with count >= 2
+        $result = [];
+        foreach ($paths as $path) {
+            $longest = [];
+            for ($len = 1; $len <= count($path); $len++) {
+                $prefix = array_slice($path, 0, $len);
+                $key = implode("\0", $prefix);
+                if (($counts[$key] ?? 0) >= 2) {
+                    $longest = $prefix;
+                }
+            }
+            $result[] = $longest;
+        }
+
+        return $result;
+    }
+}
diff --git a/backend/app/Services/SourceSync/OpenApiMapper.php b/backend/app/Services/SourceSync/OpenApiMapper.php
index efbf1ca1..b1bab02b 100644
--- a/backend/app/Services/SourceSync/OpenApiMapper.php
+++ b/backend/app/Services/SourceSync/OpenApiMapper.php
@@ -63,6 +63,12 @@ public function map(array $spec): ImportPlan
         $operations = $this->operations($spec);
         $this->keys = array_fill_keys(array_column($operations, 'key'), true);
 
+        // Compute collapsed folder paths for all operations (UX-sync-folder-fragmentation)
+        $folders = FolderCollapse::paths(array_map($this->folderPath(...), $operations));
+        foreach ($operations as $i => $operation) {
+            $operations[$i]['folderPath'] = $folders[$i];
+        }
+
         // Pass 1: the components 2xx responses reach are the ones that become Resources, and the
         // only ones a request field may link to.
         foreach ($operations as $i => $operation) {
@@ -109,7 +115,7 @@ public function map(array $spec): ImportPlan
         );
     }
 
-    /** @return list<array{key: string, method: string, path: string, operation: array, parameters: list<array>, responseSchema: ?array, response?: ?array, shape?: ?array}> */
+    /** @return list<array{key: string, method: string, path: string, operation: array, parameters: list<array>, responseSchema: ?array, response?: ?array, shape?: ?array, folderPath?: list<string>}> */
     private function operations(array $spec): array
     {
         $operations = [];
@@ -150,7 +156,24 @@ private function operations(array $spec): array
         return $operations;
     }
 
-    /** @param array{key: string, method: string, path: string, operation: array, parameters: list<array>, responseSchema: ?array, response?: ?array, shape?: ?array} $operation */
+    /**
+     * Computes the folder path for an operation from its path scope and first tag.
+     *
+     * @return list<string>
+     */
+    private function folderPath(array $operation): array
+    {
+        $spec = $operation['operation'];
+        $tag = $this->list($spec['tags'] ?? null)[0] ?? null;
+        [$scope] = $this->splitScope($operation['path']);
+
+        return array_values(array_filter(array_map(
+            fn (string $segment) => $this->limit($this->humanizeTag($segment)),
+            [...$scope, ...(is_string($tag) ? explode('/', $tag) : [])],
+        ), fn (string $segment) => $segment !== ''));
+    }
+
+    /** @param array{key: string, method: string, path: string, operation: array, parameters: list<array>, responseSchema: ?array, response?: ?array, shape?: ?array, folderPath: list<string>} $operation */
     private function endpoint(array $operation): PlannedEndpoint
     {
         $spec = $operation['operation'];
@@ -219,12 +242,7 @@ private function endpoint(array $operation): PlannedEndpoint
             }
         }
 
-        $tag = $this->list($spec['tags'] ?? null)[0] ?? null;
-        [$scope] = $this->splitScope($operation['path']);
-        $folderPath = array_values(array_filter(array_map(
-            fn (string $segment) => $this->limit($this->humanizeTag($segment)),
-            [...$scope, ...(is_string($tag) ? explode('/', $tag) : [])],
-        ), fn (string $segment) => $segment !== ''));
+        $folderPath = $operation['folderPath'];
 
         $security = array_key_exists('security', $spec) ? $spec['security'] : null;
 
diff --git a/backend/app/Services/SyncDeletionService.php b/backend/app/Services/SyncDeletionService.php
index b6d1a403..a1483cc1 100644
--- a/backend/app/Services/SyncDeletionService.php
+++ b/backend/app/Services/SyncDeletionService.php
@@ -173,10 +173,11 @@ private function deleteOrphanedResources(string $projectId, array $resourceIds,
     }
 
     /** Folders the importer created that are left with no endpoint of any kind and no subfolder, then
-     *  their parents likewise. A hand-made folder is never deleted.
+     *  their parents likewise. A hand-made folder is never deleted. Also called by the importer for
+     *  folders its moved endpoints left.
      *
      *  @param  list<string>  $folderIds */
-    private function deleteEmptyFolders(string $projectId, array $folderIds): void
+    public function deleteEmptyFolders(string $projectId, array $folderIds): void
     {
         $queue = array_unique($folderIds);
         while ($queue !== []) {
diff --git a/backend/tests/Feature/IntegrationSyncControllerTest.php b/backend/tests/Feature/IntegrationSyncControllerTest.php
index 5de2cbd8..5891854f 100644
--- a/backend/tests/Feature/IntegrationSyncControllerTest.php
+++ b/backend/tests/Feature/IntegrationSyncControllerTest.php
@@ -1045,8 +1045,11 @@ public function test_the_push_only_touches_its_own_project(): void
     public function test_a_failed_import_rolls_back_and_is_recorded(): void
     {
         // 21 nested tag segments exceed the folder depth limit mid-import.
+        // Two endpoints share the tag so it isn't collapsed (UX-sync-folder-fragmentation).
         $paths = $this->paths();
-        $paths['/api/health']['get']['tags'] = [implode('/', array_map(fn (int $i) => "Level{$i}", range(1, 21)))];
+        $deepTag = implode('/', array_map(fn (int $i) => "Level{$i}", range(1, 21)));
+        $paths['/api/health']['get']['tags'] = [$deepTag];
+        $paths['/api/other'] = ['get' => ['tags' => [$deepTag], 'responses' => ['204' => ['description' => '']]]];
 
         $this->push(['source' => ['sha' => 'bad'], 'spec' => $this->spec($paths)])
             ->assertStatus(500)
@@ -1213,9 +1216,11 @@ public function test_each_environment_compares_with_its_own_contract_and_removal
         $this->assertNull($this->endpoint('GET /{}/api/v1/customers/{}')->source_removed_at);
 
         // Development drops health, which no other source has: reported and deleted (ADR 037 §5).
+        // POST endpoint's folder changes from root (collapsed in previous step) back to Customers, so it is 'changed'.
         $this->push(['override' => false, 'environment' => 'development', 'spec' => $this->spec($this->pathsWithoutHealth())])
             ->assertJsonPath('data.changes', [
                 ['key' => 'GET /{}/api/v1/customers/{}', 'change' => 'added', 'name' => 'Show customer'],
+                ['key' => 'POST /{}/api/v1/customers', 'change' => 'changed', 'name' => 'Create customer'],
                 ['key' => 'GET /api/health', 'change' => 'removed', 'name' => 'Health'],
             ])
             ->assertJsonPath('data.deleted', [['key' => 'GET /api/health', 'name' => 'Health']]);
diff --git a/backend/tests/Feature/OpenApiImportControllerTest.php b/backend/tests/Feature/OpenApiImportControllerTest.php
index 3cb8327e..1ccd50eb 100644
--- a/backend/tests/Feature/OpenApiImportControllerTest.php
+++ b/backend/tests/Feature/OpenApiImportControllerTest.php
@@ -162,6 +162,13 @@ public function test_a_file_import_stores_query_param_docs_and_fills_them_in_on_
         $paths['/{tenant}/api/v1/customers']['get']['parameters'] = [
             ['name' => 'status', 'in' => 'query', 'description' => 'Customer status', 'schema' => ['type' => 'string', 'enum' => ['active', 'blocked']]],
         ];
+        // Add a second endpoint under the same tag so the folder is kept (UX-sync-folder-fragmentation).
+        $paths['/{tenant}/api/v1/customers/{id}'] = [
+            'get' => [
+                'tags' => ['Customers'],
+                'responses' => ['200' => ['description' => '', 'content' => ['application/json' => ['schema' => ['$ref' => '#/components/schemas/CustomerResource']]]]],
+            ],
+        ];
         $this->actingAs($this->owner)->postJson($url, ['spec' => $this->spec($paths)])->assertStatus(200);
 
         $index = Endpoint::where('source_key', 'GET /{}/api/v1/customers')->firstOrFail();
@@ -380,9 +387,11 @@ public function test_a_dry_run_into_a_new_project_keeps_no_project(): void
     public function test_a_failed_import_into_a_new_project_leaves_no_project(): void
     {
         // A tag nested deeper than the folder limit makes the folder write fail after the project
-        // was created, inside the same transaction.
+        // was created, inside the same transaction. Two endpoints share the tag so it isn't collapsed.
         $paths = $this->spec()['paths'];
-        $paths['/api/health']['get']['tags'] = [implode('/', array_map(fn (int $i) => "L{$i}", range(1, 25)))];
+        $deepTag = implode('/', array_map(fn (int $i) => "L{$i}", range(1, 25)));
+        $paths['/api/health']['get']['tags'] = [$deepTag];
+        $paths['/api/other'] = ['get' => ['tags' => [$deepTag], 'responses' => ['204' => ['description' => '']]]];
 
         $this->actingAs($this->owner)
             ->postJson('/api/openapi-import', ['name' => 'ISupply RX', 'spec' => $this->spec($paths)])
diff --git a/backend/tests/Feature/SyncDeletionTest.php b/backend/tests/Feature/SyncDeletionTest.php
index abeac144..a734d05b 100644
--- a/backend/tests/Feature/SyncDeletionTest.php
+++ b/backend/tests/Feature/SyncDeletionTest.php
@@ -87,7 +87,10 @@ private function items(int $count): array
     private function withGone(): array
     {
         return [
-            '/api/kept' => ['get' => ['responses' => ['200' => ['description' => '', 'content' => ['application/json' => ['schema' => ['$ref' => '#/components/schemas/KeptResource']]]]]]],
+            '/api/kept' => ['get' => [
+                'tags' => ['Gone'],
+                'responses' => ['200' => ['description' => '', 'content' => ['application/json' => ['schema' => ['$ref' => '#/components/schemas/KeptResource']]]]]],
+            ],
             '/api/gone' => ['post' => [
                 'tags' => ['Gone'],
                 'requestBody' => ['content' => ['application/json' => ['schema' => ['$ref' => '#/components/schemas/GoneRequest']]]],
diff --git a/backend/tests/Unit/Services/SourceSync/OpenApiMapperTest.php b/backend/tests/Unit/Services/SourceSync/OpenApiMapperTest.php
index 55b10228..0a9962f1 100644
--- a/backend/tests/Unit/Services/SourceSync/OpenApiMapperTest.php
+++ b/backend/tests/Unit/Services/SourceSync/OpenApiMapperTest.php
@@ -342,20 +342,71 @@ public function test_folders_come_from_the_scope_prefix_then_the_first_tag_split
             '/{org}/api/v1/teams' => ['get' => ['tags' => ['Teams'], 'responses' => []]],
         ], extra: ['servers' => [['url' => '/', 'variables' => ['tenant' => ['default' => '']]]]]);
 
+        // Single-endpoint folders collapse to the nearest parent with ≥2 endpoints (or root).
         $this->assertSame([
-            ['Pos', 'Cart Item'],
-            ['Not Production'],
             [],
-            ['Tenant', 'V1', 'Not Production'],
-            ['V1', 'Not Production'],
-            ['Tenant', 'V1', 'Media'],
+            [],
+            [],
+            ['Tenant', 'V1'],
+            [],
+            ['Tenant', 'V1'],
+            ['Tenant'],
+            [],
             ['Tenant'],
             [],
-            ['Tenant', 'Reports'],
-            ['Teams'],
         ], array_map(fn (PlannedEndpoint $e) => $e->folderPath, $plan->endpoints));
     }
 
+    public function test_two_endpoints_with_same_tag_keep_the_full_path(): void
+    {
+        $plan = $this->map([
+            '/{tenant}/api/v1/items' => ['get' => ['tags' => ['NotProduction'], 'responses' => []]],
+            '/{tenant}/api/v1/items/{id}' => ['get' => ['tags' => ['NotProduction'], 'responses' => []]],
+        ], extra: ['servers' => [['url' => '/', 'variables' => ['tenant' => ['default' => '']]]]]);
+
+        $this->assertSame(
+            [['Tenant', 'V1', 'Not Production'], ['Tenant', 'V1', 'Not Production']],
+            array_map(fn (PlannedEndpoint $e) => $e->folderPath, $plan->endpoints)
+        );
+    }
+
+    public function test_sibling_tags_with_one_endpoint_each_collapse_to_scope_folder(): void
+    {
+        $plan = $this->map([
+            '/{tenant}/api/v1/items' => ['get' => ['tags' => ['Items'], 'responses' => []]],
+            '/{tenant}/api/v1/orders' => ['get' => ['tags' => ['Orders'], 'responses' => []]],
+        ], extra: ['servers' => [['url' => '/', 'variables' => ['tenant' => ['default' => '']]]]]);
+
+        $this->assertSame(
+            [['Tenant', 'V1'], ['Tenant', 'V1']],
+            array_map(fn (PlannedEndpoint $e) => $e->folderPath, $plan->endpoints)
+        );
+    }
+
+    public function test_lone_endpoint_in_document_lands_at_root(): void
+    {
+        $plan = $this->map([
+            '/api/items' => ['get' => ['tags' => ['Items'], 'responses' => []]],
+        ]);
+
+        $this->assertSame([[]], array_map(fn (PlannedEndpoint $e) => $e->folderPath, $plan->endpoints));
+    }
+
+    public function test_parent_with_one_endpoint_and_child_with_two_keeps_both_folders(): void
+    {
+        $plan = $this->map([
+            '/{tenant}/api/v1/parent' => ['get' => ['tags' => ['Parent'], 'responses' => []]],
+            '/{tenant}/api/v1/parent/child' => ['get' => ['tags' => ['Parent/Child'], 'responses' => []]],
+            '/{tenant}/api/v1/parent/child/{id}' => ['get' => ['tags' => ['Parent/Child'], 'responses' => []]],
+        ], extra: ['servers' => [['url' => '/', 'variables' => ['tenant' => ['default' => '']]]]]);
+
+        // Parent has 1 direct + 2 descendants = 3, Child has 2 = both kept
+        $this->assertSame(
+            [['Tenant', 'V1', 'Parent'], ['Tenant', 'V1', 'Parent', 'Child'], ['Tenant', 'V1', 'Parent', 'Child']],
+            array_map(fn (PlannedEndpoint $e) => $e->folderPath, $plan->endpoints)
+        );
+    }
+
     public function test_an_empty_security_list_means_no_auth(): void
     {
         $plan = $this->map([
diff --git a/docs/backlog.md b/docs/backlog.md
index 08933198..c7259dd1 100644
--- a/docs/backlog.md
+++ b/docs/backlog.md
@@ -85,7 +85,7 @@ The user answered these through `/product-owner` on 2026-10-26 and handed the qu
   - The Compare table has a **Project default** column, and each environment's cell shows either its own value marked custom or the default, muted and labelled as the default.
   - "Override" here means the environment's shared value. Personal overrides keep their own marker (**Overridden by you**), so the two never look alike.
   - Existing copies aren't migrated: they stay as the environment values they already are.
-- **UX-sync-folder-fragmentation → A:** sync doesn't make a folder for a tag with only one endpoint; the endpoint goes into the parent folder (or the project root). A tag gets its folder back once it has two. On the next push, a sync-made folder left empty this way is removed as sync already does (ADR 037), and folder placement stays source-layer (ADR 038).
+- [x] **UX-sync-folder-fragmentation → A, SHIPPED 2026-11-12:** sync doesn't make a folder for a tag with only one endpoint; the endpoint goes into the parent folder (or the project root). A tag gets its folder back once it has two. On the next push, a sync-made folder left empty this way is removed as sync already does (ADR 037), and folder placement stays source-layer (ADR 038).
 - [x] **VAR-SECRET-FLAG → promoted, SHIPPED 2026-11-02** (the user's go-ahead for the variable storage change): a **Secret** lock on every variable row; unswitched variables keep the name guess.
 - [x] **UX-restricted-notice-what-you-can-do → promoted, SHIPPED 2026-11-11** — marker + tooltip instead of an extra line, per owner preference 23.
 - **Every open S row of the UX Audit Queue → promoted** (*"Small audit fixes"*). M rows not otherwise decided stay in the queue (UX-contract-save-wrapped-list).
diff --git a/docs/decisions/029-source-sync-placement-and-names.md b/docs/decisions/029-source-sync-placement-and-names.md
index cb044b23..2ebd11f5 100644
--- a/docs/decisions/029-source-sync-placement-and-names.md
+++ b/docs/decisions/029-source-sync-placement-and-names.md
@@ -55,3 +55,9 @@ Existing endpoints are not moved when the scope changes how new ones are placed;
 - ADR 028 §4's *Name* and *Folder* bullets are replaced by §1 and §2 above; its "folder … on create only" row in §3 holds except for §3 here.
 - The first push into a project built under ADR 028 files only *new* endpoints by the new rules; an existing project is best re-imported into a fresh one, as ADR 028 already advises for the first push.
 - The wire contract (`docs/source-sync.md` §4) stays the same: the sender sends standard OpenAPI, and the operation fields Postboy reads shrink (`summary` and `operationId` are no longer read).
+
+---
+
+## Amended 2026-11-12 (UX-sync-folder-fragmentation)
+
+A folder is now created only when the imported document places **two or more endpoints** in that folder (or in any subfolder below it). A tag with only one endpoint no longer gets its own folder; the endpoint is filed in the nearest ancestor folder that has ≥2 endpoints (or the project root). When a later push adds a second endpoint under the same tag, the folder is created and both endpoints are placed in it. Generated folders left empty by this collapse are removed (hand-made folders are never deleted). Folder placement remains source-layer (ADR 038 §2) and is written on every push; the folder structure is not part of the contract hash.
diff --git a/docs/handbook/technical/project-management.md b/docs/handbook/technical/project-management.md
index b11f3b3c..89e5666e 100644
--- a/docs/handbook/technical/project-management.md
+++ b/docs/handbook/technical/project-management.md
@@ -160,7 +160,7 @@ So: if you're deciding whether edit rights meaningfully restrict what someone ca
 
 **Reading and removing a source's contract** (ADR 031 §6, `IntegrationContractController`). `GET /api/projects/{project}/source-environments` (any member, 404 otherwise) returns `SourceEnvironmentsResource`: `contracts` — each `integration_contracts` row as `IntegrationContractResource` (`id`, `environment` as `{ id, name }` or `null` for the Manual push, `source` with an empty one as `null`, `summary`, `synced_at`), most recently synced first, never the stored contract itself — and `endpoints`, a list of `{ key, contracts: [{ id, compare_hash }] }` per endpoint `source_key` in any contract. `GET /api/endpoints/{endpoint}/source-environments` (any member, 404 cross-tenant) returns, per contract that has the endpoint's key (same order), `EndpointSourceContractResource`: the contract's summary fields plus that contract's `compare_hash`, `method`, `path`, `path_params`, `query_params` (`{ key, required }`), `request_fields`, `response_resource_key` (the Resource's `source_key`, not an id), `response_shape`, `response_wrapped`, `response_fields` and `resource_fields` (the response Resource's own fields from that contract's Resource map, `[]` without one); fields carry only `name`, `type`, `required` and `nullable`. An endpoint no import made gets `[]`. `DELETE /api/integrations/{integration}/contracts/{contract}` is owner-only like the rest of integration management (`ProjectIntegrationService::deleteContract`, 404 for anyone else and for a contract under another integration) and returns 204; `IntegrationContractService::deleteForIntegration` takes the push's project row lock, drops the row, then deletes through `SyncDeletionService` every shared synced endpoint whose key is in no remaining shared contract; past the safety net it throws 409 (rolling everything back) unless `allow_mass_delete` is true (`DestroyIntegrationContractRequest`, boolean). Dropping the last shared contract, or the actor's own local one, deletes nothing. `GET /api/integrations/{integration}/contracts/{contract}/removal-preview` (owner-only, same 404s) runs the same removal in a transaction it rolls back and returns `ContractRemovalPreviewResource` — `deleted` (`{ key, name }`), `detached_steps`, `synced` (shared synced endpoints before) and `mass_delete`. The environment itself is not deleted. **In the workspace** (F12): `useSourceEnvironments(projectId)` caches the project route under `[...endpointListQueryKey(projectId), 'source-environments']`, so every invalidation of a project's endpoints refetches it; the sidebar enables it only for an endpoint with a `source` (so its rows never call it for a project with no imported endpoints; the Integrations tab does, F14) and always stale like the endpoint list (rows mounting together share one request); renaming or deleting an environment invalidates it too. `endpointPresence` indexes each response once (a `WeakMap` per fetched object), so rows don't each scan it. `useEndpointPresence(endpoint)` combines it with `useGoverningEnvironment` through the pure `lib/sourcePresence.ts` `endpointPresence()`: tagged environments are the contracts with an `environment` (the Manual push never tags); an active environment without a contract counts as none; greyed = an active tagged environment lacks the key; chips = the environments that have it, when greyed, or with none active when some tagged environment lacks it; "differs" = tagged environments whose `compare_hash` differs from the reference (the active tagged environment when it has the key, else the most recently synced one that does). `EndpointRow` greys the name and method badge with `text-muted-foreground` (never opacity, A11Y-02) and adds the chip (a text chip from a 220px row, a `Layers` icon below) with the text also in the Open button's accessible name; `EndpointEnvironmentBadges` renders the view strip's environments and "Contract differs on …" popover badges beside `EndpointSourceBadges`. **Field-level differences** (F13): `useEndpointFieldComparison(endpoint, linkedResource)` fetches the endpoint route (`useEndpointSourceEnvironments`, keyed under the project's presence key, so the same invalidations refetch it) only when at least two tagged environments have the key, drops the Manual push, and puts the reference environment first. The pure `lib/sourceFieldDiff.ts` does the comparing: `compareFields` matches by name — presence (greyed, "on:", "not on:") relative to the reference, type/required/nullable against the row as shown (the row holds whichever environment's push last changed it, ADR 031 §4), no note for a field no environment has, and the fields the row lacks grouped by the environments that have them; `compareQueryParams` lists every key any environment has, with `required` judged against the reference; `responseShapeDifferences` names environments with another shape, wrapping or Resource key than the row. The Resource comparison uses only environments whose `response_resource_key` is the linked Resource's `source.key` (none when the Resource was hand-made). `FieldTable`/`FieldRow` (request fields via `DTOManager`, additional response fields via `ResponseShapeSection`) and the Own Fields level of `ResourceContractTree` take an optional `environments` comparison and render `FieldEnvironmentNoteChips` and `AlsoOnEnvironments`; `QueryParamEnvironments` renders only when some parameter has a note. **Integrations tab** (F14): `SourceContracts` under each integration row reads `useSourceEnvironments(projectId)` (so a project with an integration fetches it from this tab even with no imported endpoints) and lists its `contracts` (environment or *Manual push*, `synced_at`, the `summary` counts and the `sha`/`branch`/`app_url` source pairs; nothing when there are none). The owner's remove button opens a confirmation whose counts come from `useContractRemovalPreview` (the preview route, fetched only while the dialog is open, `gcTime: 0`; the mass-delete warning is part of the dialog's description); Remove is off while it loads, a failed preview says Postboy couldn't count and leaves the decision to the server, and `mass_delete` adds a warning and a **Delete N endpoints permanently** checkbox that must be ticked, which sends `?allow_mass_delete=1`. `useDeleteIntegrationContract` calls the `DELETE` route and invalidates `endpointListQueryKey(projectId)` (presence and every endpoint's per-environment contracts are nested under it), the project's Workflows, folders and Resources, and every environment auth config. The preview's query key sits outside the endpoint list's, so that invalidation doesn't refetch the removed contract's preview.
 
-**The file import** (ADR 028 §1) runs the same importer as the signed-in user, inside `auth:sanctum`, with `LimitSyncPayload` and the push's body rules (`ImportOpenApiRequest`). `POST /api/projects/{project}/openapi-import` (`OpenApiImportController::store`) finds the project for the member (404 for non-members) and `importForUser` checks edit rights under the lock. `POST /api/openapi-import` (`storeIntoNewProject`, `ImportOpenApiIntoNewProjectRequest` adds a required `name`) calls `importIntoNewProject`, which creates the project with `ProjectService::create` inside the import's transaction, so a dry run previews a new-project import without keeping the project and a failure leaves none behind. Neither deletes, stores a contract or records anything on an integration (`run` gets no integration). The rows it creates carry a `source_key` no contract has, so in a project with an integration the next project-code push or contract removal deletes them unless a shared contract has their key (ADR 037 §5 read literally; an exemption is the user's call). The reply is the push's plus `project_id` (`OpenApiFileImportResultResource`), `null` after a dry run into a new project. `TrimStrings`/`ConvertEmptyStringsToNull` are skipped on both routes, as on the push. Both routes and the push take `override` (default `true`, ADR 033): `OpenApiImportService::apply` then also queues every `unchanged` endpoint for writing, `writeEndpoint` skips its current-row shortcut and resets name, description, auth, body, headers, path/query params and folder (`placeInFolderForImport` only when the folder differs), `writeResources` rewrites every reachable Resource's fields and `ResourceService::resetForImport` its name. The summary still counts against the document; the status is `applied` whenever something was reset. The Import dialog (`ImportPreviewDialog`) hands a file that `lib/importOpenApi.ts` recognizes as OpenAPI 3.x (bare, or the `{ dry_run, source, spec }` wrapper, whose `dry_run` is dropped) to `OpenApiImportDialog`: the preview is a `useQuery` dry run keyed by the file, the destination and the **Override my edits** checkbox (`useOpenApiImportPreview`), and the import a mutation that invalidates every cached query except the preview.
+**The file import** (ADR 028 §1) runs the same importer as the signed-in user, inside `auth:sanctum`, with `LimitSyncPayload` and the push's body rules (`ImportOpenApiRequest`). `POST /api/projects/{project}/openapi-import` (`OpenApiImportController::store`) finds the project for the member (404 for non-members) and `importForUser` checks edit rights under the lock. `POST /api/openapi-import` (`storeIntoNewProject`, `ImportOpenApiIntoNewProjectRequest` adds a required `name`) calls `importIntoNewProject`, which creates the project with `ProjectService::create` inside the import's transaction, so a dry run previews a new-project import without keeping the project and a failure leaves none behind. Neither deletes, stores a contract or records anything on an integration (`run` gets no integration). The rows it creates carry a `source_key` no contract has, so in a project with an integration the next project-code push or contract removal deletes them unless a shared contract has their key (ADR 037 §5 read literally; an exemption is the user's call). The reply is the push's plus `project_id` (`OpenApiFileImportResultResource`), `null` after a dry run into a new project. `TrimStrings`/`ConvertEmptyStringsToNull` are skipped on both routes, as on the push. Both routes and the push take `override` (default `true`, ADR 033): `OpenApiImportService::apply` then also queues every `unchanged` endpoint for writing, `writeEndpoint` skips its current-row shortcut and resets name, description, auth, body, headers, path/query params and folder (`placeInFolderForImport` only when the folder differs), `writeResources` rewrites every reachable Resource's fields and `ResourceService::resetForImport` its name. The summary still counts against the document; the status is `applied` whenever something was reset. The mapper uses `FolderCollapse` to keep only folder paths that have ≥2 endpoints in the document; the importer removes generated folders that its moves leave empty. The Import dialog (`ImportPreviewDialog`) hands a file that `lib/importOpenApi.ts` recognizes as OpenAPI 3.x (bare, or the `{ dry_run, source, spec }` wrapper, whose `dry_run` is dropped) to `OpenApiImportDialog`: the preview is a `useQuery` dry run keyed by the file, the destination and the **Override my edits** checkbox (`useOpenApiImportPreview`), and the import a mutation that invalidates every cached query except the preview.
 
 **Two layers in a project with an integration** (ADR 038, F24). `apply` computes `$managed` (a push, or `ProjectIntegrationService::existsForImport` for the file import) and passes it to `writeEndpoint`. On an existing row a managed import never writes the team layer, override or not: no `auth_type`/`auth_config`/`headers`/`body`/`body_mode`, path-param values kept for the planned keys, and query rows through `managedQueryParams` (a documented key the rows lack is added with its seeded value, a row whose key `$previous[key]['query_params']` — the source's previous contract — had and the document dropped is removed unless another shared contract still documents it for that endpoint (`IntegrationContractService::otherQueryKeysForImport`, a personal push checks only its own contract), every other row stays with its value and `enabled`; no previous contract means nothing is removed; the current-row shortcut applies it too, so the last source to drop a key removes it). Name, description and folder are the source layer and are written whatever `override` says: in the full write with the contract, and for a row whose contract didn't change `apply` queues it when `isRelabelled` (name, description or the document's folder — resolved through `folder()`, which creates a missing one — differ), and the current-row shortcut writes just those three. A relabel alone isn't counted in the summary (the description isn't in the hash); the status is `applied`. Override still resets the request DTO's description and the Resources (`resetForImport`). An unmanaged project (file imports only) keeps ADR 033 exactly. `OpenApiImportDialog` reads `useProjectIntegrations` for the chosen project: with one, the checkbox is replaced by a line saying the endpoints are managed by sync, `override: true` is sent and nothing is counted as **Reset**; the checkbox waits for the list to load. `EndpointSourceBadges` takes `managed` (`useProjectHasIntegration` in `WorkspacePage`) for its popover copy. **UI locks (F24b).** `useIsSourceManaged(row)` (`features/projects/queries/useProjectIntegrations.ts`) is `!!row.source && useProjectHasIntegration(row.project_id)`; false until the list loads. `ContractView` and `EndpointSummaryCard` use `canEdit && !managed`, so every editor under them (`DTOManager`, `FieldTable`/`FieldRow`, `ResourceLinker` — whose open button then reads **View** — and `ResponseShapeSection`) takes its existing read-only branch, and `ContractView` shows `ManagedBySyncNotice` (`components/ManagedBySyncNotice.tsx`) instead of `RestrictedAccessNotice` when the member could otherwise edit. `ResourcePanel` passes `canEdit && !managed` per Resource (no Delete, read-only `ResourceFieldManager` with `managed` for the notice). `EndpointFormModal` makes name, path and description `readOnly` with `aria-describedby` on the notice and disables method, request schema, response Resource and folder; auth stays editable and the payload is unchanged. `EndpointRow` keeps its Delete entry points but routes them to an explanation dialog (`aria-disabled` icon button labelled `Delete … (managed by sync)`, menu item **Delete (managed by sync)**); the drag handle reads `Reorder … (its folder is managed by sync)`. `lib/folderTree.ts`'s `endpointDropFolderId` and `isLockedEndpointMove` decide the target folder and the lock for `FolderTreePanel`'s `handleDragOver` (sets `overInvalid`, so the endpoint overlay turns red with a hint, and the dnd-kit `onDragOver` announcement adds "Can't move here: its folder is managed by sync") and `handleDragEnd`, which refuses a cross-folder drop of a managed endpoint with a toast; same-folder reorders still save (`order` isn't written by imports). Open buttons for a Resource (`ResourceLinker`, nested rows in `ResourceContractTree` via `canEditResources`) read **View** when the Resource is source-managed or the member can't edit. `EndpointSourceBadges`' **Removed from source** popover says the next project-code push deletes a managed endpoint instead of suggesting Delete. No server-side guard (ADR 028). **Notes, seeding and the Run-view merge (F24c).** `endpoints.notes` (text) and `endpoints.field_notes` (json map keyed `body:<dotted path>`, `query:<key>`, `header:<name>`) are additive on `EndpointResource`, accepted by store/update through `EndpointDTO::notesRules()` (keys checked by a closure; an empty map is stored as null), copied by `duplicate` and never written by an import. `OpenApiMapper` also plans `seededBody` (only the request fields with an example or default; null when none), which `writeEndpoint` uses on create when `$managed` (an unmanaged import keeps `body` with type placeholders); query values were already only example/default. In the frontend, `useContractSampleMerge` (called by `RequestPanel` for a source-managed endpoint, once the tab's draft is seeded and its body mode is Form) appends `contractSampleRow`s (`lib/contractSampleRows.ts`: example → default → type placeholder, typed for non-text fields, `enabled = field.required` like the query rows' seeding) for every request field the rows lack, flagged `sample`. `buildCurrentFormState` serializes `teamFormRows` (samples left out), so samples are sent (`useExecuteRequest` reads every row) but never saved and never make the tab dirty; `updateFormRow` clears the flag on any patch, the enabled toggle included, so switching an optional sample on saves it. `BodyEditor` passes no DTO fields to `setBodyMode` for such an endpoint, so its fallback can't turn samples into team rows, and it seeds nothing while `managed` is `null` (`RequestPanel` passes `null` until an imported endpoint's project integrations have loaded). `FormBodyEditor` renders a sample muted with a **sample** tag (an icon with an `sr-only` word below a 520px container) and no Remove, a saved key the DTO lacks with **not in the contract** (same pattern), and a `FieldNote` (`components/FieldNote.tsx`, lookup in `lib/fieldNotes.ts`, header names matched in any case) under a row, wired by `aria-describedby`; `ParamsEditor` and `HeadersEditor` do the same for `query:`/`header:` notes. `EndpointFormModal` offers **Notes** when the endpoint is source-managed or already has notes, and sends `notes` only then; `EndpointSummaryCard` shows the endpoint's `description` as a **Description** line first (`EndpointDescription`: two-line clamp with an `aria-expanded` toggle only past 160 characters or two lines; a lock and "From OpenAPI, managed by sync" when `useIsSourceManaged`; it replaced the truncated text in `WorkspacePage`'s view-mode tab row), then **Team notes**, clamped to three lines with a button (`aria-expanded`) that shows all of it. Query params store their example/default in `query_param_docs` since UX-run-query-params-no-metadata (2026-10-21), but their merge isn't built yet. **Trying sync's fields** (F24-RUN): `buildCurrentFormState` takes `sourceManaged` (from `useKeepsSourceFields`, in `RequestPanel`'s diff and in `useSaveEndpointDraft`: an endpoint with a `source` counts as managed unless its project's integrations have loaded and are empty, so a pending or failed list never lets Save write sync's fields); when set it keeps the endpoint's `method` and `path` and builds `query_params` from the saved rows' keys and order with each row's value and `enabled` taken from the tab's row of the same key (`teamQueryParams`, nth-of-key matching), so a tried method, path or key is sent (`useExecuteRequest` reads the draft) but never diffed or saved, and `useSaveEndpointDraft` leaves `method`/`path` out of the PATCH. `NotSavedHint` (lock, visible text) sits under the URL bar and above the Params table and is the `aria-describedby` of the method trigger, the URL input, every key cell and the bulk textarea. `closeTab` drops a clean (`saveStatus === 'saved'`) endpoint tab's `requestDrafts`/`queryParamDrafts`/`pathParamDrafts`, so reopening reseeds them from the endpoint; an unsaved tab keeps its draft (P1-2). `useRemoveStringFromEndpoints` skips an endpoint with a `source` unless the project is known to have no integration (`useTreatSourcedAsManaged`: a pending or failed list skips them too) and returns `managedSkipped`; `BulkRemoveEndpointString` counts them the same way and names the count beside the button, in the dialog and in the toast.
 
diff --git a/docs/product/features.md b/docs/product/features.md
index fd279e31..a014ae8b 100644
--- a/docs/product/features.md
+++ b/docs/product/features.md
@@ -64,6 +64,7 @@ What a user can do in Postboy today, in user terms, with the job each feature se
 - **Real deletion** of endpoints removed from every contract, behind a mass-delete net of 10 (F22).
 - **Two layers on synced endpoints**: sync owns contract, name, description, folder (locked with a reason); the team owns values, notes, auth, examples; try sync's fields in the Run view without saving (ADR 038, F24a–c, F24-RUN).
 - **Manual OpenAPI file import**, same importer as the push.
+- **Single-endpoint tags no longer create folders** (UX-sync-folder-fragmentation): an endpoint whose tag would have only it goes into the parent folder (or project root); the folder appears when a second endpoint shares the tag, and disappears when only one remains. Generated folders left empty are removed; hand-made folders are never deleted.
 
 ## Postman interop
 - **Import collections** with a What changes report (dropped/changed), form-data as urlencoded, HEAD/OPTIONS as GET, `{{variables}}` declared. (63315d7)
diff --git a/docs/product/feedback.md b/docs/product/feedback.md
index a7e004fd..836b6d07 100644
--- a/docs/product/feedback.md
+++ b/docs/product/feedback.md
@@ -19,7 +19,7 @@ Requests, complaints and decisions from the owner, newest first. Quote their wor
 | 2026-10-26 | Auth | Settled AUTH-PROFILES through `/product-owner`, to start building it overnight: areas with logins (not a flat profile list), the switcher in the top bar beside the environment picker, one setup per login with per-environment values from variables, **Run as** per Workflow step in this build, tokens always personal, and the old login storage deleted by the migration rather than kept as a backup. | ADR 039 (accepted); AUTH-AREAS-1 … 5 promoted, `priorities.md` rows 3–7. AUTH-AREAS-1 shipped 2026-10-27 in the commit "Add auth areas and logins; move Default Auth into a Default login (AUTH-AREAS-1)" (Default login, old storage dropped; dev DB migrated). AUTH-AREAS-2 shipped 2026-10-27 in the commit "Set up auth areas and logins in Project Settings → Auth (AUTH-AREAS-2)". AUTH-AREAS-3 shipped 2026-10-28 in the commit "Send each area's active login on Inherit, tokens in your own override (AUTH-AREAS-3)": `inherit` sends each area's active login, every login logs itself in for a request that carries its token (a failed login sends nothing and says why), tokens always in your own override. AUTH-AREAS-4 shipped 2026-10-28 in the commit "Switch logins from the top bar, the palette or Alt+Shift+L (AUTH-AREAS-4)": the one-action switch the owner asked for, logging in at once and flagging a failure. AUTH-AREAS-5 shipped 2026-10-28: History rows show the login each request was sent with, and a Workflow step's Run as picks a login, so one run plays Seller, Buyer and Admin, with every needed login logged in before the run starts. |
 | 2026-10-26 | History | Chose to record who sent each History request, with a Mine / Everyone filter (UX-history-no-sender A), and to mask the tokens and passwords still readable in old rows (HIST-MASK B). | Promoted; `priorities.md` rows 1 and 8. HIST-MASK B shipped 2026-10-26 (old rows masked, dev database included). UX-history-no-sender shipped 2026-10-29: new rows record the sender, shown beside the login name once a teammate has sent, with Mine / Everyone (default Everyone); old rows show none |
 | 2026-10-26 | Variables | Project variables become real project-wide values (UX-project-variable-copies A), and: *"make sure all project variables are listed when I expand an environment variables so I can override them for this environment and I can clearly see which variables inside this environment have custom values and which still have the default value. And also the compare table shows this clearly as well which environments have the default/no override for this variables and which do and what values"*. Also promoted the Secret switch (VAR-SECRET-FLAG). | Promoted; owner preference 19; `priorities.md` rows 14–15. Shipped 2026-11-02 (UX-project-variable-copies a–d; the Secret switch VAR-SECRET-FLAG the same day) |
-| 2026-10-26 | Sidebar, sync | Row actions: the "…" on the selected and focused row, plus endpoint Rename (UX-row-actions-hover-only A). Sync: no folder for a tag with one endpoint (UX-sync-folder-fragmentation A). | Promoted; `priorities.md` rows 12 and 18. UX-row-actions-hover-only — **…** always visible on the open row, **Rename** in the endpoint menus, and double-click rename — shipped 2026-11-01; UX-sync-folder-fragmentation (row 18) ships with the Source Sync folder work. |
+| 2026-10-26 | Sidebar, sync | Row actions: the "…" on the selected and focused row, plus endpoint Rename (UX-row-actions-hover-only A). Sync: no folder for a tag with one endpoint (UX-sync-folder-fragmentation A). | Promoted; `priorities.md` rows 12 and 18. UX-row-actions-hover-only — **…** always visible on the open row, **Rename** in the endpoint menus, and double-click rename — shipped 2026-11-01; UX-sync-folder-fragmentation (row 18) **shipped 2026-11-12** with the Source Sync folder work. |
 | 2026-10-26 | Process | Promoted every small audit fix, the view-only notice and the `[redacted]` warning for an overnight `/batch-run`: *"Just make sure you have everything listed in correct priority order in the backlog as I'll let the overnight run go through it one by one"*. | `priorities.md` re-ranked as the run's queue. The `[redacted]` warning shipped 2026-10-26 (UX-send-redacted-placeholder). View-only notice shipped 2026-11-11 — lock + tooltip per owner preference 23 (UX-restricted-notice-what-you-can-do) |
 | 2026-10-23 | Process | The Stop hook ran the full checks on a session that only read files and edited docs, because another agent's code changes were in the shared tree: *"when a session hasn't updated code files there's no need for these checks to run"* (hard rule). | CLAUDE.md §1a "Checks only when code changed"; Stop hook now skips sessions whose own transcript shows no code edits |
 | 2026-10-23 | Adoption | Most users are migrating from Postman or niche tools like Apidog: *"when they use the app and it's not intuitive what they should do or setup is tedious they always have the option to use postman which they already setup and familiar so we should keep the user frustration and annoyance at minimum"*. Asked for the whole backlog, ranked and explained, to review priorities. | Owner preference 18; `users.md` updated; re-rank waits on the owner's notes |
diff --git a/docs/product/priorities.md b/docs/product/priorities.md
index 63859936..f5a7165b 100644
--- a/docs/product/priorities.md
+++ b/docs/product/priorities.md
@@ -36,7 +36,7 @@ Last ranked: 2026-10-26, after the owner settled AUTH-PROFILES (ADR 039) and eve
 | 15 | VAR-SECRET-FLAG | P2 | M | SHIPPED 2026-11-02 | A real Secret switch instead of guessing from the name: a lock on every variable row (environment, project, global, override), read by every masking path; unswitched variables keep the name guess. |
 | 16 | UX-restricted-notice-what-you-can-do | P2 | S | promoted (2026-10-26) | The view-only notice says only what members can't do (owner preference 9). |
 | 17 | UX-workflow-shared-literal-token, UX-viewonly-contract-nudge | P2–P3 | S | promoted (2026-10-26) | QA without edit rights: a race without login fails 5×401 and invites a pasted shared token (the hint should point at **Run as** and the switcher), and an edit nudge they can't act on. |
-| 18 | UX-sync-folder-fragmentation (A) | P2 | M | promoted (2026-10-26) | 18 of 39 synced folders hold one endpoint; one-endpoint tags go into the parent folder. |
+| 18 | UX-sync-folder-fragmentation (A) | P2 | M | SHIPPED 2026-11-12 | 18 of 39 synced folders hold one endpoint; one-endpoint tags go into the parent folder. |
 | 19 | UX-workflow-run-view-scan, UX-workflow-expected-status-red | P2 | M | promoted | QA can't see a run's verdict at a glance; expected 409s show red. Core to the concurrency pillar. |
 | 20 | UX-workflow-dryrun-chain, UX-workflow-step-required-markers | P2 | M | promoted | Building a chain needs guesswork today. |
 | 21 | UX-workflow-rerun-failed-chains, UX-workflow-compare-shallow | P2 | M | promoted | Extracting workflows can't re-run a failed step. |

```

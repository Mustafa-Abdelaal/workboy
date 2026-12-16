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
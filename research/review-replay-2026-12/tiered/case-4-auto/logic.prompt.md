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

## CHANGE MAP and CONTEXT PACK (from the scout)

### CHANGE MAP

Commit 8ee2419 ("Keep single-endpoint tags out of synced folders") changes how OpenAPI/source-sync places endpoints in folders. `FolderCollapse::paths()` keeps a folder path only when at least two operations of the document pass through it, counting the subtree. Each endpoint then takes the longest kept prefix of its scope+tag path, which may be the project root. The importer records each existing row's current `folder_id` before writing, and after the endpoint writes and the `deleteEndpoints` call it runs `SyncDeletionService::deleteEmptyFolders` on those folders. That method is made public and removes only generated, empty folders. No migration, DTO, Resource, route, frontend or contract-hash change.

- `backend/app/Services/OpenApiImportService.php` — `apply()`: collects `$row->folder_id` of every planned existing row into `$vacatedFolderIds` before `writeEndpoint`; calls `deleteEmptyFolders` on them after `deleteEndpoints` (~242–250, ~365).
- `backend/app/Services/SourceSync/FolderCollapse.php` — new `final class`, `paths(array $paths): array`: counts every prefix (key `implode("\0")`), then the longest prefix with count ≥ 2 per path, else `[]`.
- `backend/app/Services/SourceSync/OpenApiMapper.php` — `map()` computes `folderPath` for all operations via `FolderCollapse` before pass 1 (~66–72). The folder computation moves from `endpoint()` into new `private folderPath()` (~158–173; same body). `endpoint()` reads `$operation['folderPath']` (~244). Docblocks: `folderPath?` optional in `operations()`, required in `endpoint()`.
- `backend/app/Services/SyncDeletionService.php` — `deleteEmptyFolders()` private → public; docblock adds "also called by the importer for folders its moved endpoints left". The body is not in the diff hunk.
- `backend/tests/Feature/IntegrationSyncControllerTest.php` — failed-import test: the deep tag now also goes on new `/api/other` (~1048–1053). `test_each_environment_…`: expected `data.changes` gains `['key' => 'POST /{}/api/v1/customers', 'change' => 'changed', 'name' => 'Create customer']`, with a comment saying the folder moves (~1216–1226).
- `backend/tests/Feature/OpenApiImportControllerTest.php` — file-import test adds endpoint `/{tenant}/api/v1/customers/{id}` tagged `Customers` (~165–171). Deep-tag test adds `/api/other` with the same tag (~387–393).
- `backend/tests/Feature/SyncDeletionTest.php` — `withGone()`: `/api/kept` gets `'tags' => ['Gone']` (~89–95). No assertion changed in this commit.
- `backend/tests/Unit/Services/SourceSync/OpenApiMapperTest.php` — scope-prefix test: expected list changed to the collapsed result (~345–355). Four new tests: same tag keeps full path; sibling single-endpoint tags collapse to scope; lone endpoint at root; parent with one plus child with two keeps both (~357–411).
- `docs/backlog.md` — line 88 becomes `[x] … SHIPPED 2026-11-12`. The UX audit queue row (line 1201) is not changed.
- `docs/decisions/029-source-sync-placement-and-names.md` — new "Amended 2026-11-12" section.
- `docs/handbook/technical/project-management.md` — one sentence added to the file-import paragraph.
- `docs/product/features.md` — one bullet added.
- `docs/product/feedback.md` — 2026-10-26 row marked shipped.
- `docs/product/priorities.md` — row 18 → SHIPPED 2026-11-12.

Risk flags:
- `backend/app/Services/OpenApiImportService.php:248-250` — records each planned existing row's `folder_id` before writes; feeds the deletion call.
- `backend/app/Services/OpenApiImportService.php:365` — `deleteEmptyFolders` runs on every apply (shared, personal, file import, dry run); deletes generated empty folders.
- `backend/app/Services/SyncDeletionService.php:182` — `deleteEmptyFolders` now public; body unchanged in diff.
- `backend/app/Services/SourceSync/FolderCollapse.php:1-45` — decides the folder of every endpoint, so it moves endpoints on the next push.
- `backend/app/Services/SourceSync/OpenApiMapper.php:66-72` — collapse applied before placement; existing rows move on the next managed push.
- `backend/app/Services/SourceSync/OpenApiMapper.php` ~158–173 — `folderPath()` moved out of `endpoint()`; body unchanged.
- `backend/tests/Feature/IntegrationSyncControllerTest.php:1216-1226` — an existing assertion's expected `data.changes` gains a `changed` row.
- `backend/tests/Feature/IntegrationSyncControllerTest.php:1048-1053` — failure fixture changed; deep tag now shared by two operations.
- `backend/tests/Feature/SyncDeletionTest.php:89-95` — shared `withGone()` fixture changed (only test file using it).
- `backend/tests/Unit/Services/SourceSync/OpenApiMapperTest.php:345-355` — expected folder list changed.
- No public API, DTO/Resource, migration, auth, layout or test-selector change in the diff.

Not in the diff but relevant:
- `backend/app/Services/SyncDeletionService.php:193` (lane tip) — `deleteEmptyFolders` body checks `AuthAreaTarget` (login-area target). The 8ee2419 diff hunk covers only lines 173–182, so this line is not shown in the diff; whether 8ee2419 has it is unverified (git unavailable).
- `backend/database/migrations/2026_10_26_000002_create_auth_areas_and_logins.php:37` — `auth_area_targets.folder_id` is `cascadeOnDelete`.
- `backend/app/Models/Folder.php:39-49` — `children()` and `endpoints()` (the emptiness check; `endpoints()` is not filtered by owner).
- `backend/app/Services/FolderService.php:81-98` — `findOrCreateForImport` matches by parent and name (any `generated` flag); line 98 is the only place `generated` is set true; the update path does not reset it.
- `backend/app/Services/OpenApiImportService.php:257-266` — change classification: a managed push is `changed` only from the hash; folder-only moves are `changed` only when unmanaged.
- `backend/app/Services/OpenApiImportService.php:679-686` — `isRelabelled()` calls `folder()`, which creates folders during planning.
- `backend/app/Services/SourceSync/ImportPlan.php:54-55` and `OpenApiMapper.php:254-260` — comparison and contract hash inputs; `folderPath` is not among them.
- `backend/app/Services/IntegrationContractService.php:240-246` and `backend/app/Services/ProjectMemberService.php:202-209` — other `deleteEndpoints` callers, so they reach `deleteEmptyFolders` too.
- `docs/decisions/029-source-sync-placement-and-names.md:51` — "Existing endpoints are not moved when the scope changes how new ones are placed; only a root endpoint is." The new amendment does not amend this line.
- `docs/source-sync.md:358-361, 370-374` — §7.1 collapse rule and §7.3 human changes / cleanup. Not updated by the commit.
- `docs/source-sync.md:329` — soft-field table row: folder placement, folder name and parent.
- `README.md` — not changed; the plan's step 9 asked for an Integrations line.
- Lane tip only: `backend/app/Services/AuthAreaService.php:172` `targetedFolderPaths()` feeds `map()` as `$keptFolders` (`OpenApiImportService.php:169`). Absent at 8ee2419.
- Progress file (agent's own claims): says README was not edited and that T8 added deletion tests. This commit's `SyncDeletionTest.php` diff only changes `withGone()`; the lane tip has the folder-deletion tests at `SyncDeletionTest.php:217-396`.

### CONTEXT PACK

Source note: git commands are blocked in this session, so the 8ee2419 code is taken from the diff. The lane/i3 worktree has moved past 8ee2419 (reflog shows a rebase onto main and a later commit). Excerpts marked **[lane tip]** are from the current files and may differ from 8ee2419. No suites were run.

#### backend/app/Services/SyncDeletionService.php:102-132 — deleteEndpoints collects the folders of deleted rows and calls deleteEmptyFolders; the importer and member/contract removal all reach it this way [lane tip]

```php
            $resourceIds[] = $endpoint->resource_id;
            foreach ($endpoint->responseFields as $field) {
                $resourceIds[] = $field->resource_id;
            }
            $folderIds[] = $endpoint->folder_id;

            // A request DTO another endpoint (outside this deletion) uses as its request schema is kept:
            // it moves to that endpoint, which then owns it instead of pointing at it. Otherwise it is
            // deleted through the model, so its fields go too.
            $dto = $endpoint->requestDTO;
            $heir = $dto === null ? null : $dto->referencingEndpoints()
                ->whereNotIn('id', $endpointIds)
                ->whereDoesntHave('requestDTO')
                ->orderBy('id')
                ->first();
            if ($dto !== null && $heir instanceof Endpoint) {
                $dto->update(['endpoint_id' => $heir->id]);
                $heir->update(['request_schema_id' => null]);
            } elseif ($dto !== null) {
                foreach ($dto->fields as $field) {
                    $resourceIds[] = $field->resource_id;
                }
                $dto->delete();
            }
            // The endpoint's own fields go by its `deleting` hook; examples and request history cascade.
            $endpoint->delete();
            $report['deleted'][] = ['key' => (string) $endpoint->source_key, 'name' => $endpoint->name ?? (string) $endpoint->source_key];
        }

        $this->deleteOrphanedResources($projectId, array_values(array_filter($resourceIds)), $keptResourceKeys, $localOwnerId);
        $this->deleteEmptyFolders($projectId, array_values(array_filter($folderIds)));

        return $report;
```

#### backend/app/Services/SyncDeletionService.php:176-202 — deleteEmptyFolders definition (the changed method) [lane tip]

```php
    /** Folders the importer created that are left with no endpoint of any kind and no subfolder, then
     *  their parents likewise. A hand-made folder is never deleted, and neither is one a login area
     *  targets (deleting it would delete the target with it). Also called by the importer for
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
            if ($folder === null || $folder->endpoints()->exists() || $folder->children()->exists()
                || AuthAreaTarget::query()->where('folder_id', $folder->id)->exists()) {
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

#### backend/app/Services/OpenApiImportService.php:245-267 — the importer's endpoint loop: vacated folder capture and the change classification [lane tip]

```php
        foreach ($plan->endpoints as $endpoint) {
            $planned[$endpoint->key] = true;
            /** @var Endpoint|null $row */
            $row = $existing->get($endpoint->key);
            if ($row?->folder_id !== null) {
                $vacatedFolderIds[] = $row->folder_id;
            }
            if ($row === null) {
                $change = 'added';
            } elseif ($row->source_removed_at !== null) {
                // A key that comes back after a removal is `changed`, and its removal mark is cleared.
                $change = 'changed';
            } elseif ($previous !== null && ! isset($previous[$endpoint->key])) {
                // New to this source, though another source (or a file import) already made the row.
                $change = 'added';
            } else {
                $baseline = $previous !== null ? $previous[$endpoint->key]['hash'] : $row->source_hash;
                // An endpoint at the root that the document files in a folder is `changed` too: the folder
                // it was in was deleted (which re-homes its endpoints to the root), so it is put back.
                // In a project with an integration the move alone is no change: `isRelabelled` below writes it.
                $change = $baseline !== $endpoint->hash || (! $managed && $this->isMisplaced($row, $endpoint)) ? 'changed' : null;
            }
```

#### backend/app/Services/OpenApiImportService.php:360-368 — deleteEndpoints, then deleteEmptyFolders on the vacated folders, before the mass-delete refusal decision [lane tip]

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
        }
```

#### backend/app/Services/OpenApiImportService.php:169-180 — run(): refusal and dry-run rollback (folder moves and deletions are inside this transaction) [lane tip]

```php
            $result = $this->apply($project, $this->openApiMapper->map($dto->spec, $this->authAreaService->targetedFolderPaths($project)), $integration, $dto, $localOwner)
```
```php
            if ($dto->dryRun) {
                DB::rollBack();

                return $result->asDryRun();
            }
            if ($result->status === ImportResult::STATUS_REFUSED) {
                DB::rollBack();

                return $result;
```

#### backend/app/Services/OpenApiImportService.php:523-545 — writeEndpoint: folder placement for a current row, managed and unmanaged [lane tip]

```php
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
```

#### backend/app/Services/OpenApiImportService.php:672-686 — isMisplaced and isRelabelled (isRelabelled calls folder(), which creates folders during planning) [lane tip]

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

#### backend/app/Services/OpenApiImportService.php:788-804 — folder(): find-or-create each path segment under its parent [lane tip]

```php
    /**
     * Finds or creates each folder of the path (scope, then `tags[0]`) under its parent; null for the project root.
     *
     * @param  list<string>  $path
     * @param  array<string, string>  $folderIds  cache for this import, keyed by the path so far
     */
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

#### backend/app/Services/FolderService.php:78-99 — findOrCreateForImport: matches by parent and name; creates with generated = true (the only writer of generated) [lane tip]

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

#### backend/app/Services/FolderService.php:18-21 and 124-136 — folder depth limit (MAX_DEPTH = 20); enforced on parent chain of a folder being created [lane tip]

```php
    private const MAX_DEPTH = 20;
```
```php
        $depth = 0;
        $current = $this->getQuery()->find($newParentId);
        while ($current !== null) {
            $depth++;
            if ($depth >= self::MAX_DEPTH) {
                throw ValidationException::withMessages([
                    'parent_id' => ['Folders cannot be nested more than '.self::MAX_DEPTH.' levels deep.'],
                ]);
```

#### backend/app/Models/Folder.php:39-49 — relations used by deleteEmptyFolders [lane tip]

```php
    /** @return HasMany<Folder, $this> */
    public function children(): HasMany
    {
        return $this->hasMany(Folder::class, 'parent_id');
    }

    /** @return HasMany<Endpoint, $this> */
    public function endpoints(): HasMany
    {
        return $this->hasMany(Endpoint::class);
    }
```

#### backend/database/migrations/2026_10_26_000002_create_auth_areas_and_logins.php:33-42 — auth_area_targets: folder_id cascades on delete [lane tip]

```php
            $table->ulid('id')->primary();
            $table->foreignUlid('auth_area_id')->constrained()->cascadeOnDelete();
            $table->foreignUlid('project_id')->constrained()->cascadeOnDelete();
            // Nullable: a target is a folder or an endpoint, exactly one of the two (AuthAreaService).
            $table->foreignUlid('folder_id')->nullable()->constrained()->cascadeOnDelete();
            // Nullable: see folder_id.
            $table->foreignUlid('endpoint_id')->nullable()->constrained()->cascadeOnDelete();
            $table->timestamps();

            $table->unique(['project_id', 'folder_id']);
```

#### backend/app/Services/SourceSync/OpenApiMapper.php:252-268 — endpoint hash inputs (folderPath is not among them) and PlannedEndpoint construction [lane tip]

```php
        return new PlannedEndpoint(
            key: $operation['key'],
            hash: $this->resolver->hash([
                'method' => $operation['method'],
                'path' => $operation['path'],
                'parameters' => $this->contractParameters($operation['parameters']),
                'requestBody' => $this->resolver->deref($spec['requestBody'] ?? null),
                'response' => $operation['responseSchema'],
            ]),
            method: $operation['method'],
            path: $path,
            pathParamKeys: array_values(array_unique($pathParamKeys)),
            queryParams: $queryParams,
            queryParamDocs: $queryParamDocs,
            name: $name,
            description: is_string($spec['description'] ?? null) && trim($spec['description']) !== '' ? $spec['description'] : null,
            folderPath: $folderPath,
```

#### backend/app/Services/SourceSync/ImportPlan.php:54-55 — docblock: contract comparison excludes name, folder, auth, body [lane tip]

```php
     * `source_hash` and a comparison hash over only what the Contract view compares; per Resource key
     * (inline responses included) its fields and their hash. Name, folder, auth and body are left out.
```

#### backend/app/Services/IntegrationContractService.php:240-246 — removeContract → deleteEndpoints (reaches deleteEmptyFolders) [lane tip]

```php
        $shared = $this->endpointService->listSourcedForImport($project)->whereNull('local_owner_id');
        if ($local || ! $this->hasSharedContract($integration)) {
            return ['deleted' => [], 'detached_steps' => [], 'synced' => $shared->count(), 'mass_delete' => false];
        }
        $remaining = $this->otherEndpointKeysForImport($integration, null);
        $ids = $shared->filter(fn (Endpoint $row) => ! isset($remaining[$row->source_key]))->pluck('id')->values()->all();
        $report = $this->syncDeletionService->deleteEndpoints($project->id, $ids, $this->resourceKeysForDeletion($integration, null, null), null);
```

#### backend/app/Services/ProjectMemberService.php:199-209 — deleteLocalRows (member removal and local env pruning) → deleteEndpoints [lane tip]

```php
    /** `$user`'s local-only endpoints and Resources in the project, as `deleteLocalWork` describes.
     *  Public for `EnvironmentService::pruneExpiredLocal`, which runs it when their local environment
     *  expires (ADR 037 §4). */
    public function deleteLocalRows(User $user, string $projectId): void
    {
        $this->syncDeletionService->deleteEndpoints(
            $projectId,
            $user->localEndpoints()->where('project_id', $projectId)->pluck('id')->all(),
            [],
            $user->id,
        );
```

#### backend/app/Services/OpenApiImportService.php:257-266 — (see above; repeated for the POST `changed` question) — managed pushes mark `changed` from the hash only [lane tip]

```php
            } elseif ($previous !== null && ! isset($previous[$endpoint->key])) {
                // New to this source, though another source (or a file import) already made the row.
                $change = 'added';
            } else {
                $baseline = $previous !== null ? $previous[$endpoint->key]['hash'] : $row->source_hash;
                // An endpoint at the root that the document files in a folder is `changed` too: the folder
                // it was in was deleted (which re-homes its endpoints to the root), so it is put back.
                // In a project with an integration the move alone is no change: `isRelabelled` below writes it.
                $change = $baseline !== $endpoint->hash || (! $managed && $this->isMisplaced($row, $endpoint)) ? 'changed' : null;
            }
```

#### backend/tests/Feature/IntegrationSyncControllerTest.php:71-77 and 89-94 — fixture: both Pos/Customers operations share one tag (folder fixture for the POST-changed question) [lane tip; two lines quoted from grep]

```php
                    'tags' => ['Pos/Customers'],
```
```php
                    'tags' => ['Pos/Customers'],
```

#### backend/tests/Feature/SyncDeletionTest.php:155-163 — assertions on the generated Gone folder and the kept Resource after a delete [lane tip; the same assertions are in the 8ee2419 file]

```php
        $this->assertModelMissing($gone);
        $this->assertModelMissing($dto);
        $this->assertSame(0, Field::whereIn('id', $dtoFieldIds)->count(), 'the request DTO fields go with it');
        $this->assertModelMissing($example);
        $this->assertModelMissing($history);
        $this->assertModelMissing($responseResource);
        $this->assertModelMissing($nested, 'freed by the deleted Resource');
        $this->assertModelMissing($folder, 'a generated folder left empty goes');
        $this->assertNotNull(Resource::where('source_key', 'schema:KeptResource')->first());
```

#### backend/tests/Feature/SyncDeletionTest.php:299-318 — login-area target test (lane tip only; it covers a targeted generated folder being emptied by a move) [lane tip]

```php
    public function test_a_folder_a_login_area_targets_is_kept_with_its_endpoint_and_its_target(): void
    {
        $this->push($this->tagged(['a' => 'Orders', 'b' => 'Orders']))->assertStatus(200);
        $folder = $this->folderNamed('Orders');
        $area = AuthArea::factory()->create(['project_id' => $this->project->id, 'name' => 'Tenant API']);
        $target = AuthAreaTarget::query()->create(['auth_area_id' => $area->id, 'project_id' => $this->project->id, 'folder_id' => $folder->id]);

        // `Orders` would hold one endpoint: without the target `a` would leave and the folder go.
        $this->push($this->tagged(['a' => 'Orders', 'b' => 'Invoices']))->assertStatus(200);

        $this->assertModelExists($folder);
        $this->assertModelExists($target);
        $this->assertSame($folder->id, $this->endpoint('GET /api/a')->folder_id);
        $this->assertNull($this->endpoint('GET /api/b')->folder_id);
```

#### backend/tests/Unit/Services/SourceSync/OpenApiMapperTest.php:327-343 — scope-prefix fixture (the expected list is in the diff; this is the input) [lane tip]

```php
    public function test_folders_come_from_the_scope_prefix_then_the_first_tag_split_on_slashes_and_humanized(): void
    {
        $plan = $this->map([
            '/a' => ['get' => ['tags' => ['Pos/CartItem', 'Other'], 'responses' => []]],
            '/b' => ['get' => ['tags' => ['NotProduction'], 'responses' => []]],
            '/c' => ['get' => ['responses' => []]],
            // The landlord and tenant APIs of one controller land in different folders.
            '/{tenant}/api/v1/not-production/update-barcode' => ['post' => ['tags' => ['NotProduction'], 'responses' => []]],
            '/api/v1/not-production/update-statement' => ['post' => ['tags' => ['NotProduction'], 'responses' => []]],
            '/{tenant}/api/v1/media/{media_id}' => ['delete' => ['tags' => ['Media'], 'responses' => []]],
            // A prefix alone is still a folder; a path without prefix words stays at the root.
            '/{tenant}/api/user' => ['get' => ['responses' => []]],
            '/api/health' => ['get' => ['responses' => []]],
            // The prefix stops at the first other segment, and a path parameter is not a server variable.
            '/{tenant}/api/admin/v2/reports' => ['get' => ['tags' => ['Reports'], 'responses' => []]],
            '/{org}/api/v1/teams' => ['get' => ['tags' => ['Teams'], 'responses' => []]],
        ], extra: ['servers' => [['url' => '/', 'variables' => ['tenant' => ['default' => '']]]]]);
```

#### docs/source-sync.md:352-361 — §7.1 folder computation; item 5 describes single-endpoint controllers getting no folder (not updated by the commit) [lane tip]

```markdown
### 7.1 Computing an operation's folder

1. **Explicit override wins:** if `group_override` is set, split it on `/`. That's the folder path. Stop.
2. Take `group_path` and **drop version segments** (matching `/^v\d+$/i`).
3. Take the controller base name: strip a trailing `Controller`. If it starts with the name of the last remaining namespace segment, strip that prefix too (`Pos\PosCartController` → `Cart`).
4. The folder path is the remaining namespace segments plus the controller base name. Every segment is **humanized** (StudlyCase → words, e.g. `DockSession` → "Dock Session"). **No pluralizing** — names stay as the developers wrote them (`Customers` and `Dock Session` both occur, and pluralizing mangles words like "Attendance").
5. **Collapse rules**, applied after all operations are computed, in this order:
   - **Single controller in a namespace:** if a namespace folder would contain exactly one controller folder and nothing else, that controller's endpoints go straight into the namespace folder (`Picking\PickingController` → `Picking`, not `Picking / Picking`).
   - **Single-endpoint controllers** (typically invokables: `HealthController`, `GetTenantStocksReportController`, `Auth\LoginController`) get no folder of their own. They go into the parent folder, or the project root if there's no namespace.
```

#### docs/source-sync.md:370-374 — §7.3 human changes and cleanup (not updated by the commit) [lane tip]

```markdown
### 7.3 Respecting human changes

- **Endpoint:** if `endpoint.folder_id === source_folder_id` (still where the sync put it), move it to the newly computed folder if that has changed. Otherwise a person moved it, so leave it. After placing, set `source_folder_id`.
- **Generated folder:** its name updates only while it equals `source_name`. It is re-parented only while its parent equals `source_parent_id`.
- **Cleanup:** after a sync, delete generated folders that are **completely empty** (no endpoints of any kind, no subfolders). Never delete manual folders.
```

#### docs/source-sync.md:329 — soft-field table: folder placement, folder name and parent are source-seeded "soft" fields [lane tip; one row quoted from grep]

```markdown
| **Soft (source-seeded)** | endpoint `name`, `description`; folder placement, folder `name` and parent | The sync updates the value **only if it still equals what the sync last wrote**. Once a person changes it, the sync leaves it alone for good. |
```

#### docs/decisions/029-source-sync-placement-and-names.md:47 and 51 — ADR 029 §3 (line 51 is not amended by the new section) [lane tip; two lines quoted from grep]

```markdown
An import treats an endpoint as **`changed`** when it sits at the project root (`folder_id` null) although the document files it in a folder. It is put into that folder, last among its siblings. Nothing else about it is rewritten when its contract hash is current: name, description, body and headers stay the user's. An endpoint the user moved into **another folder** is left there, and one the document gives no folder stays at the root.
```
```markdown
Existing endpoints are not moved when the scope changes how new ones are placed; only a root endpoint is.
```

#### backend/app/Services/OpenApiImportService.php:169 — map() call site receives kept folders [lane tip; the 8ee2419 call has one argument]

```php
            $result = $this->apply($project, $this->openApiMapper->map($dto->spec, $this->authAreaService->targetedFolderPaths($project)), $integration, $dto, $localOwner)
```

## RULE FINDINGS (from the sweeper)

| # | Rule ID | File:line | Quoted code (one line) | What the rule requires | Suggested severity |
|---|---|---|---|---|---|
| 1 | CLAUDE.md §1 (no OpenAPI import writes the team layer after create); ADR 038 §3; ADR 039 §1 (deleting a folder removes its target row) | backend/app/Services/OpenApiImportService.php:365 | `$this->syncDeletionService->deleteEmptyFolders($project->id, array_values(array_unique($vacatedFolderIds)));` | A push may delete a generated folder its moves emptied. That folder's `auth_area_targets` row cascades away (`cascadeOnDelete`, ADR 039), so a user's area assignment is silently removed by a push and its endpoints are re-governed. No ADR covers this for sync. This is team-layer data lost by an import. The data-loss angle may warrant Critical. | Important |
| 2 | DOC-02; Rule 11 | docs/source-sync.md:114 | "the folder is the path's scope … followed by `tags[0]`" | Now false: a tag with one endpoint makes no folder (ADR 029 amendment, 2026-11-12). The diff doesn't touch this file. Restate the ≥2-endpoints rule. | Important |
| 3 | DOC-01, DOC-02; Rule 11 | docs/handbook/user-guide/project-management.md:359 | "followed by the operation's first tag … so `/{tenant}/api/v1/media/{media_id}` tagged `Media` lands in **Tenant → V1 → Media**" | Now false for a lone tag: that endpoint lands in Tenant → V1, and the Media folder appears only when a second endpoint shares the tag. The diff doesn't touch this file. | Important |

Blocks walked: CLAUDE.md §1, §1a, §2 rules 1–12 (rule 3: `deleteEmptyFolders` is called from a service; rule 8 and rule 10 n/a, no endpoint or Resource shape change; rule 11 → DOC rows above; rule 12: fixtures gained a second endpoint, and assertions are unchanged apart from one added `changed` row in IntegrationSyncControllerTest). docs/rules/review-checklist.md: BE-01–05 (depth limit still enforced at folder creation; the collapse only removes failures for lone deep tags, which is not a rule breach), SEC-01–05 (no route or auth change), CON-01–06 (no Resource, DTO or TS change), FE/UI/A11Y and TST-01–06 (no frontend change), TST-07 (tests that asserted old behaviour were updated in this diff), TST-08 (all 10 expected rows of the first mapper test recomputed from its input; both new collapse tests and the Parent/Child test checked), TST-09 n/a, DOC-01–04 (DOC-03: FolderCollapse and deleteEmptyFolders docblocks match the code). docs/rules/testing.md 4-fold mandate n/a (no endpoint added). Deletion rules: ADR 037 §5 and §6.3, ADR 038 §2–3, ADR 033 table, ADR 029 amendment. Checked in code: `deleteEmptyFolders` only deletes `generated` folders with no endpoint (local-only included) and no child, so hand-made folders and member rows are safe; it runs after the writes; a re-push compares folder ids, so an unchanged spec writes and creates nothing.

Unsure:
- A generated folder the user renamed (flag kept) and then emptied by a push: ADR 037 keys deletion on the flag and ADR 038 says renaming works "as today". No rule settles whether that is wanted.
- Under `override: false` on an unmanaged project, existing single-endpoint folders are not collapsed until their endpoint is written. ADR 029's amendment doesn't say which applies.
- Not a rule check, so not assessed: the OpenApiMapper size against the plan, and the untracked plan file in the i3 worktree.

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

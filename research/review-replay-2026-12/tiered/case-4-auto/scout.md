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
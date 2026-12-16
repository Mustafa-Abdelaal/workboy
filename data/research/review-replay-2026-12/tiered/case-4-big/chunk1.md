# Part A: CHANGE MAP and CONTEXT PACK

Note on sources: the lane worktree `/home/mustafa/Projects/api-workspace-lanes/i3` has moved on to `638d7c4a`, which is not the reviewed commit. Its on-disk files contain later changes (`keptFolders`, an `AuthAreaTarget` guard, `! $managed` in the change check). I read the reviewed code from `8ee2419`, which my worktree `wt-4` is at. Line numbers below are for `8ee2419`.

### CHANGE MAP

The commit makes the OpenAPI importer stop creating a folder for a tag or scope that holds only one endpoint in the pushed document. The mapper now computes each endpoint's folder path with a new pure helper, `FolderCollapse::paths()`. That helper keeps a path prefix only if at least two operations in the document pass through it, so each endpoint goes to its nearest ancestor with two or more endpoints, or to the root. The importer then collects the folder ids of rows it is about to place, and after its writes it calls `SyncDeletionService::deleteEmptyFolders()` (now public) on them. That method deletes only `generated` folders that have no endpoints and no children. The reviewed `deleteEmptyFolders()` has no `AuthAreaTarget` check. Tests and docs were updated to match.

- `backend/app/Services/OpenApiImportService.php` — `apply()` records `$row->folder_id` of each planned existing row in `$vacatedFolderIds` (lines 242, 248–250) and calls `deleteEmptyFolders()` after `deleteEndpoints()` (line 365). No other behaviour changed.
- `backend/app/Services/SourceSync/FolderCollapse.php` — new `final class FolderCollapse` with one static `paths(array $paths): array`. Counts every non-empty prefix over all input paths, then returns each path's longest prefix with count ≥ 2, or `[]`.
- `backend/app/Services/SourceSync/OpenApiMapper.php` — `map()` now computes `FolderCollapse::paths(array_map($this->folderPath(...), $operations))` once and writes `folderPath` onto each operation (lines 63–73). The new `folderPath()` (164–174) holds the old scope+first-tag computation that used to sit inside `endpoint()`. `endpoint()` now reads `$operation['folderPath']` (line 248). Docblocks for `operations()` and `endpoint()` updated. Diff size is +26/−8 in this file (34 changed lines). I did not read the plan file, so I cannot compare against it.
- `backend/app/Services/SyncDeletionService.php` — `deleteEmptyFolders()` changed from `private` to `public` (line 180). Docblock adds "Also called by the importer for folders its moved endpoints left." Body unchanged in this commit: it deletes a folder only when `generated` is true and it has no endpoints and no children.
- `backend/tests/Feature/IntegrationSyncControllerTest.php` — `test_a_failed_import_rolls_back_and_is_recorded` (about line 1048): adds a second endpoint `/api/other` with the same 21-level tag so the folder isn't collapsed. `test_each_environment_compares_with_its_own_contract_and_removal…` (about line 1219): adds an expected `changed` row for `POST /{}/api/v1/customers`, whose folder moves back from root.
- `backend/tests/Feature/OpenApiImportControllerTest.php` — `test_a_file_import_stores_query_param_docs…` (about line 165): adds a second `Customers` endpoint `/{tenant}/api/v1/customers/{id}`. `test_a_failed_import_into_a_new_project_leaves_no_project` (about line 390): adds a second endpoint with the 25-level tag.
- `backend/tests/Feature/SyncDeletionTest.php` — `withGone()` (about line 87): `/api/kept` now carries `tags: ['Gone']`, so the `Gone` folder holds two endpoints in the fixture. The fixture is shared by most tests in this file.
- `backend/tests/Unit/Services/SourceSync/OpenApiMapperTest.php` — `test_folders_come_from_the_scope_prefix…` (about line 345): the expected folder arrays are rewritten for collapse, with the fixture unchanged. Adds four tests: two endpoints sharing a tag keep the full path; sibling single-endpoint tags collapse to the scope folder; a lone endpoint lands at root; a parent with one endpoint plus a child with two keeps both.
- `docs/backlog.md` (line 88) — the UX-sync-folder-fragmentation item becomes `[x] … SHIPPED 2026-11-12`.
- `docs/decisions/029-source-sync-placement-and-names.md` (lines 61–63) — adds an "Amended 2026-11-12" section: folder created only when ≥2 endpoints in the document sit in it or below it; single endpoints go to the nearest ancestor with ≥2, or root; generated empty folders removed.

**Risk flags:**
- `backend/app/Services/SyncDeletionService.php:180–200` — deletes stored `folders` rows (generated only). **In the reviewed commit there is no `AuthAreaTarget` check.** `auth_area_targets.folder_id` is `cascadeOnDelete()` (`backend/database/migrations/2026_10_26_000002_create_auth_areas_and_logins.php:37`), so deleting a generated folder that is a login-area target silently deletes that target. `AuthAreaService.php:188` writes these rows. Lane `i3` at `638d7c4a` adds the guard; `8ee2419` does not have it.
- `backend/app/Services/OpenApiImportService.php:532–535` — managed (integration) push re-places an existing row whose folder differs from the document's folder on every push. This path is pre-existing, but now it fires for every existing row sitting in a single-endpoint generated folder. Folders those rows leave are then deleted via line 365.
- `backend/app/Services/OpenApiImportService.php:540–542` — unmanaged (file-only) import moves an existing row only when it is at root (`isMisplaced`). Existing single-endpoint folders in unmanaged projects therefore do not collapse until the hash changes or `override` is set.
- `backend/app/Services/OpenApiImportService.php:263` — in `8ee2419`, `isMisplaced()` counts as a `changed` signal for managed and unmanaged imports alike (`$change = $baseline !== $endpoint->hash || $this->isMisplaced($row, $endpoint) ? 'changed' : null;`). Root rows whose document path now has a folder are reported `changed` on every push until they move.
- `backend/app/Services/SourceSync/OpenApiMapper.php:70–73` — collapse counts operations across the whole document. Two environment pushes with different documents can place the same endpoint differently. The commit's own decision says "environments that disagree take turns placing a shared endpoint." Each push can then move the row and create or delete the generated folder (`OpenApiImportService.php:792–802`, `SyncDeletionService.php:180`).
- `backend/app/Services/OpenApiImportService.php:242, 248–250` — folder ids are collected from the *current* row before placement, across all visible planned rows, including rows that do not move. Deletion is still gated by the emptiness check.
- `backend/app/Services/SyncDeletionService.php:131` — `deleteEndpoints()` also calls `deleteEmptyFolders()`. Callers: `IntegrationContractService.php:246`, `ProjectMemberService.php:204` (member and environment local-row deletes via `EnvironmentService.php:122, 222`). The folder check counts all endpoints regardless of owner, so a member's local row keeps a folder.
- `backend/app/DataTransferObjects/FolderDTO.php:8–10` has no `generated` key, and `FolderService::update()` (`FolderService.php:63–66`) updates from `$dto->toArray()`. A renamed or moved generated folder keeps `generated = true`, so the next move-out can delete it once empty.
- Tests: `backend/tests/Feature/SyncDeletionTest.php:90–93` (fixture tag added) and `:160` (`assertModelMissing($folder, 'a generated folder left empty goes')`). After this fixture change, the folder is emptied by `kept` collapsing to root, not by `/api/gone` being deleted. The assertion still passes, but it now covers a different path.
- `backend/tests/Feature/IntegrationSyncControllerTest.php` (about 1219–1223) — a new expected `changed` row for `POST /{}/api/v1/customers`. This is a behaviour expectation change, not a loosened assertion.
- Public API shape: no Resource, DTO, route or TS type changed. `deleteEmptyFolders` visibility is the only signature change.

**Not in the diff but relevant:**
- `backend/app/Services/FolderService.php:81–99` — `findOrCreateForImport()` reuses a folder by `(project, parent, name)` regardless of its `generated` flag. It creates `generated = true` folders only when none exists.
- `backend/app/Models/Folder.php:15–25` — `generated` is fillable and cast to boolean.
- `backend/app/Services/AuthAreaService.php:188` — writes `auth_area_targets` rows, which cascade from folders.
- `backend/app/Services/IntegrationContractService.php:246`, `backend/app/Services/ProjectMemberService.php:204`, `backend/app/Services/EnvironmentService.php:122, 222` — other callers reaching `deleteEndpoints()` and therefore `deleteEmptyFolders()`.
- `docs/source-sync.md` §7.1 (about lines 352–374) — still describes a controller-namespace algorithm. Not updated in this commit.
- `docs/decisions/029-source-sync-placement-and-names.md:51` — "Existing endpoints are not moved when the scope changes how new ones are placed; only a root endpoint is." Not reconciled with the new amendment.
- `docs/decisions/038` §2 — folder placement is source layer. Not read.
- Frontend — no changes in this commit. The sidebar consumes `FolderResource`, which is unchanged.

### CONTEXT PACK

#### `backend/app/Services/SourceSync/FolderCollapse.php:1-45` — the new helper, used by `OpenApiMapper::map()`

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

#### `backend/app/Services/SourceSync/OpenApiMapper.php:56-75` — the caller in `map()` (committed)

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

`map()` returns `endpoints: array_map(fn (array $operation) => $this->endpoint($operation), $operations)` (line 111), so the counted set equals the planned set.

#### `backend/app/Services/SourceSync/OpenApiMapper.php:164-174` — `folderPath()` (moved from `endpoint()`)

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

#### `backend/app/Services/SourceSync/OpenApiMapper.php:1029-1043` — `splitScope()` (pre-existing, feeds `folderPath()`)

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

#### `backend/app/Services/SourceSync/OpenApiMapper.php:1078-1083` — `humanizeTag()` (pre-existing)

```php
    private function humanizeTag(string $segment): string
    {
        $words = preg_replace('/(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])/', ' ', trim($segment));

        return ucfirst(trim((string) preg_replace('/[_\-\s]+/', ' ', (string) $words)));
    }
```

#### `backend/app/Services/OpenApiMapper.php:1110-1119` — `limit()` and `list()` (pre-existing)

```php
    private function limit(string $value): string
    {
        return mb_substr($value, 0, self::MAX_NAME_LENGTH);
    }

    /** @return list<mixed> */
    private function list(mixed $value): array
    {
        return is_array($value) && array_is_list($value) ? $value : [];
    }
```

#### `backend/app/Services/OpenApiImportService.php:239-250` — the importer collects vacated folders (diff hunk, committed)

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

#### `backend/app/Services/OpenApiImportService.php:358-367` — deletion, then folder cleanup (committed)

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

#### `backend/app/Services/OpenApiImportService.php:519-546` — `writeEndpoint()` existing-row placement, managed and unmanaged branches (committed)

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

#### `backend/app/Services/OpenApiImportService.php:672-684` — `isMisplaced()` and `isRelabelled()` (committed)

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

#### `backend/app/Services/OpenApiImportService.php:792-802` — `folder()` resolves or creates the path (committed)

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

#### `backend/app/Services/SyncDeletionService.php:180-200` — `deleteEmptyFolders()` as committed in `8ee2419`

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

#### `backend/app/Services/SyncDeletionService.php:58, 131` — `deleteEndpoints()` and its folder cleanup (committed, excerpt)

```php
    public function deleteEndpoints(string $projectId, array $endpointIds, array $keptResourceKeys, ?string $localOwnerId): array
...
        $this->deleteOrphanedResources($projectId, array_values(array_filter($resourceIds)), $keptResourceKeys, $localOwnerId);
        $this->deleteEmptyFolders($projectId, array_values(array_filter($folderIds)));
```

#### `backend/app/Services/FolderService.php:78-99` — `findOrCreateForImport()` (committed)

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

#### `backend/app/Services/FolderService.php:54-66` — `update()` (committed, excerpt; `generated` is not in the DTO)

```php
    public function update(Folder $folder, User $user, FolderDTO $dto): Folder
    {
        $this->projectMemberService->assertCanEdit($folder->project, $user);

        return DB::transaction(function () use ($folder, $dto) {
            // Lock the row being moved before re-validating so a concurrent PATCH on the
            // same folder (e.g. two requests re-parenting A->B and B->A at once) serializes
            // instead of both reading pre-write state and both passing assertNoCycle.
            /** @var Folder $locked */
            $locked = $this->getQuery()->whereKey($folder->id)->lockForUpdate()->firstOrFail();

            $this->validateBeforeUpdate($locked, $dto);
            $locked->update($dto->toArray());
```

#### `backend/app/Models/Folder.php:15-25` — fillable and cast

```php
    protected $fillable = [
        'project_id',
        'parent_id',
        'name',
        'order',
        'generated',
    ];

    protected $casts = [
        'generated' => 'boolean',
    ];
```

#### `backend/database/migrations/2026_10_26_000002_create_auth_areas_and_logins.php:32-44` — the cascade that the reviewed `deleteEmptyFolders()` can trigger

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

#### `backend/app/Services/OpenApiImportService.php:263` — change detection in `8ee2419` (for the merger; differs from the later lane file)

```php
                $change = $baseline !== $endpoint->hash || $this->isMisplaced($row, $endpoint) ? 'changed' : null;
```

#### `backend/app/DataTransferObjects/FolderDTO.php:8-10` — the only folder fields the service writes (the `generated` flag is not among them)

```php
        public readonly ?string $name = null,
        public readonly ?string $parentId = null,
        public readonly ?int $order = null,
```

#### `docs/source-sync.md` §7.1 (excerpt; not changed by this commit)

```
360:- **Single-endpoint controllers** (typically invokables: `HealthController`, `GetTenantStocksReportController`, `Auth\LoginController`) get no folder of their own. They go into the parent folder, or the project root if there's no namespace.
374:- **Cleanup:** after a sync, delete generated folders that are **completely empty** (no endpoints of any kind, no subfolders). Never delete manual folders.
```

#### `docs/decisions/029-source-sync-placement-and-names.md:47, 51, 61-63` (excerpt; amendment is in the diff)

```
47:An import treats an endpoint as **`changed`** when it sits at the project root (`folder_id` null) although the document files it in a folder. It is put into that folder, last among its siblings. Nothing else about it is rewritten when its contract hash is current: name, description, body and headers stay the user's. An endpoint the user moved into **another folder** is left there, and one the document gives no folder stays at the root.
51:Existing endpoints are not moved when the scope changes how new ones are placed; only a root endpoint is.
61:## Amended 2026-11-12 (UX-sync-folder-fragmentation)
```

#### Callers of the changed code (for the merger)
- `OpenApiImportService.php:365` → `SyncDeletionService::deleteEmptyFolders()` (`SyncDeletionService.php:180`).
- `SyncDeletionService.php:131` → `deleteEmptyFolders()`, reached from `OpenApiImportService.php:358` (push and file import), `IntegrationContractService.php:246` (contract removal), and `ProjectMemberService.php:204` (member or environment local-row deletes, from `ProjectMemberService.php:196` and `EnvironmentService.php:122, 222`).
- `OpenApiMapper.php:70` → `FolderCollapse::paths()`. No other caller.
- `PlannedEndpoint::$folderPath` (`PlannedEndpoint.php:20`) → `folder()` at `OpenApiImportService.php` lines 534, 543, 613, 625, 630 in the lane's numbering; in `wt-4`'s numbering, the calls in `writeEndpoint()` (about 532–541) and `createForImport` (about 611).

#### Test excerpts (committed, from the diff)

`SyncDeletionTest.php:87-99` (committed fixture) — the `/api/kept` change makes both endpoints share the `Gone` tag:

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

`SyncDeletionTest.php:160` — the folder assertion that now passes through the collapse move of `kept`:

```php
        $this->assertModelMissing($folder, 'a generated folder left empty goes');
```

`OpenApiMapperTest.php` — the folder expectations after the change (committed), including the new tests:

```php
        // Single-endpoint folders collapse to the nearest parent with ≥2 endpoints (or root).
        $this->assertSame([
            [],
            [],
            [],
            ['Tenant', 'V1'],
            [],
            ['Tenant', 'V1'],
            ['Tenant'],
            [],
            ['Tenant'],
            [],
        ], array_map(fn (PlannedEndpoint $e) => $e->folderPath, $plan->endpoints));
    }
```

I checked the first test's expected array by hand against `FolderCollapse`; it matches.

---

# Part B: RULE SWEEP

| # | Rule ID | File:line | Quoted code (one line) | What the rule requires | Suggested severity |
|---|---|---|---|---|---|
| 1 | DOC-04 | `docs/backlog.md:88` | `- [x] **UX-sync-folder-fragmentation → A, SHIPPED 2026-11-12:**` | Completion claims match the code and the commit. The commit trailer says `live UI: pending; review: pending; product: pending`, so the SHIPPED mark is not backed. | Important |
| 2 | DOC-01 | `docs/source-sync.md:360` | `- **Single-endpoint controllers** … get no folder of their own.` | Behaviour that changed must be documented in the same diff. §7.1 (about lines 352–374) describes the old placement and was not updated. It still says controller namespace, not scope plus first tag. | Important |
| 3 | CLAUDE.md §1a | commit `8ee2419` (trailer) | `review: pending; product: pending` | An independent review must happen before every commit that changes behaviour. The commit lands with review pending. | Suggestion |

- `Blocks walked:` CLAUDE.md §1, §1a, §2 (rules 8, 10, 11, 12), §4a.10 and §9; `docs/rules/review-checklist.md` BE-03, BE-04, BE-05 (`deleteEmptyFolders` walks parent links through a queue, and each step either deletes a row or drops an item, so it terminates; no violation); SEC-01 (n/a, no route or ownership change); CON-01, CON-02 (n/a, no Resource or DTO change); TST-07, TST-08 (tests were updated in the same diff; the depth tests keep the 21- and 25-level failure literal); TST-09 (n/a, no migration); UI-13 (n/a, no UI string); DOC-01, DOC-02, DOC-04.
- `Unsure:`
  - `docs/decisions/029-source-sync-placement-and-names.md:51` says "Existing endpoints are not moved when the scope changes how new ones are placed; only a root endpoint is." The amendment at lines 61–63 does not say whether existing rows in single-endpoint folders move on the next push. Whether this is DOC-02 is a judgment call.
  - Rule 11: whether a user-guide page under `docs/handbook/user-guide/` describes sync folder layout. I checked `folders.md` and `endpoints.md`, and neither mentions sync placement. I did not check the Source Sync user-guide pages.
  - `SyncDeletionTest.php:160`: the assertion still holds, but the emptied folder is now emptied by `kept` moving, not by the deleted endpoint. Whether that is an acceptable test change is a logic-reviewer call.

---

# Part C: LINKS TO OTHER CHUNKS

- `backend/app/Services/OpenApiImportService.php:365` → `SyncDeletionService::deleteEmptyFolders` (`SyncDeletionService.php:180`). This method is now public and is also used from the importer, which is outside my chunk.
- `backend/app/Services/SourceSync/OpenApiMapper.php:70` → `FolderCollapse::paths` (`FolderCollapse.php:19`).
- `backend/app/Services/SourceSync/OpenApiMapper.php:164` (`folderPath`) → `PlannedEndpoint::$folderPath` (`PlannedEndpoint.php:20`), consumed by every folder placement in `OpenApiImportService`.
- `backend/app/Services/SyncDeletionService.php:131` → `IntegrationContractService.php:246` (contract removal), `ProjectMemberService.php:204` (member and environment local-row deletes), `EnvironmentService.php:122, 222`. Those callers belong to other chunks.
- `backend/app/Services/FolderService.php:81` → `findOrCreateForImport`, which creates `generated` folders for this importer.
- `backend/database/migrations/2026_10_26_000002_create_auth_areas_and_logins.php:37` (`auth_area_targets.folder_id`, cascade) and `backend/app/Services/AuthAreaService.php:188` — the auth-area chunk is where the reviewed commit's missing `AuthAreaTarget` check matters.
- `docs/product/features.md:67` (new bullet), `docs/product/priorities.md:39` (row 18 SHIPPED), `docs/handbook/technical/project-management.md:163` (mapper sentence) — docs chunk. The priorities row and the backlog line share the same SHIPPED claim (Part B row 1).
- `backend/tests/Feature/IntegrationSyncControllerTest.php:1219-1223`, `backend/tests/Feature/OpenApiImportControllerTest.php:165-172`, `backend/tests/Feature/SyncDeletionTest.php:90-93` — these tests are in my chunk and assert behaviour in the importer and sync-deletion code, which belong to other chunks.
- Frontend: no changed TS types, store fields, MSW handlers or endpoints in this commit. The sidebar reads folders through `FolderResource` (unchanged).
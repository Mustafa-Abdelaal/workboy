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

## Your chunk's diff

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

```

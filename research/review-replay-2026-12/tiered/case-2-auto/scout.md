## CHANGE MAP

The change adds a read-only "Project default" column to the Compare Environments dialog. Each environment cell is now either its own value, labelled **custom**, or the project value in muted text, labelled **default**. Default vs custom uses `usesProjectDefault`, the same rule Send uses. The difference dot compares effective values, so two default cells don't differ. Secret masking covers the new column and both cell kinds. The change also marks UX-project-variable-copies SHIPPED in the backlog, priorities, features, README, handbook, visual guide and stale-screenshots. Commits 6fcf86e, 4cda5ef and 96d96d4 are already in HEAD. This working-tree slice is the Compare part.

- `frontend/src/features/variables/components/EnvironmentComparisonDialog.tsx` — new `projectId` prop. Adds `useProjectVariableList(projectId)` next to the raw per-environment `useQueries`. Rows now include project-only keys. Each env cell gets `isDefault` and `effectiveValue`. `diverges` compares effective values. New `CellValue` helper. New "Project default" `<th>` and `<td>`. Default cells render the project value plus a "default" label. Custom cells render the value plus a "custom" label when the key has a project variable.
- `frontend/src/features/variables/components/EnvironmentComparisonDialog.test.tsx` — `beforeEach` serves an empty project list. Existing cell assertions move to index-based `cells[n]` lookups. Adds 8 tests for the project default column, default/custom labels, effective-value dot, masking of the default cell, and a project-only key.
- `frontend/src/features/variables/components/GlobalVariablesPanel.tsx` — passes `projectId={selectedProjectId}` to the dialog inside `ProjectTab` (1392; `selectedProjectId` declared at 1400).
- Docs (README, backlog, handbook project-management and visual guide, features, feedback, priorities, stale-screenshots) — mark the item SHIPPED 2026-11-02 and describe the new column. Stale-screenshots gains rows for `32-compare-dialog.png` and `33-compare-revealed.png`.

Risk flags:
- `EnvironmentComparisonDialog.tsx:118-123` — new `<th>` "Project default" (new column in a table with a sticky Key column).
- `EnvironmentComparisonDialog.tsx:153` and `:161` — the new and existing cells use `max-w-40 truncate`. The "default"/"custom" label is a sibling `<span>` inside the same truncated `<td>`, so it can be clipped when the value is long. This is layout sizing plus the only non-colour signal.
- `EnvironmentComparisonDialog.tsx:71` — env rows are read from the raw `listEnvironmentVariables` query (no `select`), see the note below.
- `EnvironmentComparisonDialog.tsx:155`, `:165`, `:177` — masking now runs in three branches (project column, default cell, custom cell). The test only exercises the default-cell branch.
- `EnvironmentComparisonDialog.tsx:43` — new required prop `projectId` on an exported component. Only one caller.
- `EnvironmentComparisonDialog.test.tsx` — index-based `querySelectorAll('td')` selectors (`cells[1]`, `cells[2]`, `cells[3]`) in about 9 tests; a column reorder breaks them. The `beforeEach` `server.use` override is shared by the whole file.

Not in the diff but relevant:
- `frontend/src/features/variables/components/GlobalVariablesPanel.tsx:1158-1170` (`EnvVariables`) — the editor's own default/own split. It must agree with the dialog's rule.
- `frontend/src/features/variables/queries/useEnvironments.ts:98-111` — `useEnvironmentVariableList` filters reserved `baseUrl` via `select`. The dialog's `useQueries` uses the same `queryKey` but no `select`.
- `frontend/src/lib/interpolation.ts:180-208` — `usesProjectDefault` and `buildEnvironmentScope`. Send and the suggestions depend on these.
- `frontend/src/hooks/useAllVariableSuggestions.ts:68` and `frontend/src/hooks/useExecuteRequest.ts:203` — other consumers of the same rule.
- `frontend/src/test/setup.ts:24-27` — `onUnhandledRequest: 'warn'` and `server.resetHandlers()` after each test.
- `docs/plans/UX-project-variable-copies-d.md` — not present in this worktree (`git status --short --untracked-files=all` shows no untracked files), so it was not checked.

## CONTEXT PACK

Graphify (`graphify affected`) was run for `EnvironmentComparisonDialog`. Its results were stale: they list `ProjectTab` at 1104, but the file has it at 1392. All line numbers below come from reading the files in this worktree.

Callers and consumers: `GlobalVariablesPanel.tsx:15` (import), `:1683-1688` (render). `renderDialog` in the test file.

#### `frontend/src/features/variables/components/EnvironmentComparisonDialog.tsx:59-85` — the rule that decides default vs custom and difference for each row

```tsx
  const rows = useMemo(() => {
    const byEnv = envResults.map((r) => r.data ?? [])
    const projectKeys = new Set(projectVars.map((v) => v.key.trim()))
    const projectValues = new Map(projectVars.map((v) => [v.key.trim(), v.value ?? '']))
    const keys = new Set<string>()
    byEnv.forEach((vars) => vars.forEach((v) => keys.add(v.key)))
    projectVars.forEach((v) => keys.add(v.key.trim()))
    const sortedKeys = Array.from(keys).sort((a, b) => a.localeCompare(b))
    return sortedKeys.map((key) => {
      const secretLike = looksSecretLike(key)
      const projectValue = projectValues.get(key) ?? null
      const hasProjectValue = projectKeys.has(key)
      const envValues = byEnv.map((vars) => vars.find((v) => v.key === key)?.value ?? null)
      const envCells = envValues.map((value) => {
        const isDefault = hasProjectValue && usesProjectDefault(key, value, projectKeys)
        const effectiveValue = isDefault ? projectValue : value
        return { value, isDefault, effectiveValue }
      })
      const effectiveValues = envCells.map((c) => c.effectiveValue).filter((v): v is string => v !== null)
      const distinctEffectiveValues = new Set(effectiveValues)
      // Only flag actual disagreement — a key missing from some environments (the far
      // more common case, e.g. a Staging-only feature flag) is not "drift" on its own.
      // Two environments both on the default do not differ; a custom value equal to the default does not differ.
      const diverges = distinctEffectiveValues.size > 1
      return { key, secretLike, projectValue, hasProjectValue, envCells, diverges }
    })
  }, [envResults, projectVars])
```

#### `frontend/src/features/variables/components/EnvironmentComparisonDialog.tsx:153-184` — the new and changed cells (truncate class on the `<td>`)

```tsx
                    <td className="py-1.5 px-2 font-mono text-muted-foreground max-w-40 truncate">
                      {row.hasProjectValue ? (
                        <CellValue value={row.projectValue ?? ''} masked={row.secretLike && !revealSecrets} />
                      ) : (
                        <span>—</span>
                      )}
                    </td>
                    {row.envCells.map((cell, i) => (
                      <td key={environments[i].id} className="py-1.5 px-2 font-mono text-muted-foreground max-w-40 truncate">
                        {cell.isDefault ? (
                          <>
                            <CellValue
                              value={row.projectValue ?? ''}
                              masked={row.secretLike && !revealSecrets}
                              className="italic text-muted-foreground/70"
                            />
                            <span className="ml-1 text-[10px] text-muted-foreground/70">default</span>
                          </>
                        ) : cell.value === null ? (
                          <span>—</span>
                        ) : (
                          <>
                            <CellValue
                              value={cell.value}
                              masked={row.secretLike && !revealSecrets}
                              className={row.hasProjectValue ? 'text-foreground' : undefined}
                            />
                            {row.hasProjectValue && <span className="ml-1 text-[10px] text-primary">custom</span>}
                          </>
                        )}
                      </td>
                    ))}
```

#### `frontend/src/features/variables/components/EnvironmentComparisonDialog.tsx:26-37` — masking helper and `CellValue`

```tsx
function maskValue(value: string): string {
  return value ? '•'.repeat(Math.min(value.length, 16)) : ''
}

function CellValue({ value, masked, className }: { value: string; masked: boolean; className?: string }) {
  if (masked) return <span className={className}>{maskValue(value)}</span>
  return (
    <span className={className} title={value}>
      {value || <span className="italic">(empty)</span>}
    </span>
  )
}
```

#### `frontend/src/features/variables/queries/useProjectVariables.ts:24-38` — the project list the dialog uses (reserved `baseUrl` filtered)

```ts
export function useProjectVariableList(projectId: string | null) {
  return useQuery({
    queryKey: projectVariableQueryKey(projectId ?? ''),
    queryFn: () => listProjectVariables(projectId!),
    enabled: projectId != null,
    staleTime: 0,
    // `baseUrl` is reserved — it's `project.base_url` itself (see
    // `isReservedBaseUrlKey`), never a second, independently-stored project
    // variable. Filtered here, at the one shared read path every consumer (interpolation
    // scopes, variable suggestions, the base-URL chip's display) goes through, so it can
    // never surface anywhere as a competing "project base URL" — including a stray row
    // left over from before this rule existed.
    select: (rows) => rows.filter((v) => !isReservedBaseUrlKey(v.key)),
  })
}
```

#### `frontend/src/features/variables/queries/useEnvironments.ts:98-111` — the environment list the dialog does NOT use (same query key, filtered `select`)

```ts
export function useEnvironmentVariableList(envId: string | null) {
  return useQuery({
    queryKey: environmentVariableQueryKey(envId ?? ''),
    queryFn: () => listEnvironmentVariables(envId!),
    enabled: envId != null,
    staleTime: 0,
    // `baseUrl` is reserved — it's `project.base_url` itself (see `isReservedBaseUrlKey`),
    // never a second, per-environment value. Filtered here, at the one shared read path
    // every consumer (interpolation scopes, variable suggestions, the base-URL chip's
    // display) goes through, so a stray row from before this rule existed — or one
    // created directly through the backend — can never surface as a competing value.
    select: (rows) => rows.filter((v) => !isReservedBaseUrlKey(v.key)),
  })
}
```

#### `frontend/src/features/variables/components/GlobalVariablesPanel.tsx:1158-1170` — the editor's own default/own split (`EnvVariables`), the same rule as the dialog

```tsx
  // Default vs custom is decided by `usesProjectDefault` alone — the rule Send uses — so this
  // list never disagrees with what a request resolves. Own rows are the environment's real
  // values; a row left empty for a project key is hidden and its project value listed instead.
  const projectKeys = useMemo(() => new Set(projectVars.map((v) => v.key.trim())), [projectVars])
  const ownRows = useMemo(() => vars.filter((v) => !usesProjectDefault(v.key, v.value, projectKeys)), [vars, projectKeys])
  const hiddenRowIds = useMemo(
    () => new Map(vars.filter((v) => usesProjectDefault(v.key, v.value, projectKeys)).map((v) => [v.key.trim(), v.id])),
    [vars, projectKeys],
  )
  const defaultRows = useMemo(() => {
    const ownKeys = new Set(ownRows.map((v) => v.key.trim()))
    return projectVars.filter((pv) => pv.key.trim() && !ownKeys.has(pv.key.trim()))
  }, [projectVars, ownRows])
```

#### `frontend/src/lib/interpolation.ts:180-208` — the shared rule and the Send scope builder

```ts
export function usesProjectDefault(
  key: string,
  envValue: string | null | undefined,
  projectKeys: ReadonlySet<string>,
): boolean {
  return !envValue && projectKeys.has(key.trim())
}

/**
 * Builds the Active-environment scope from an environment's rows: like `buildVariableMap`, but a
 * row for which `usesProjectDefault` is true is left out, so the project scope below it supplies
 * the value. Use it for every environment scope; project and global scopes keep using
 * `buildVariableMap`.
 */
export function buildEnvironmentScope(
  envRows: Array<{ key: string; value: string | null }>,
  projectRows: Array<{ key: string; value: string | null }>,
): Record<string, string> {
  const projectKeys = new Set<string>()
  for (const row of projectRows) {
    const k = row.key.trim()
    if (k) projectKeys.add(k)
  }
  return buildVariableMap(
    envRows
      .filter((v) => !usesProjectDefault(v.key, v.value, projectKeys))
      .map((v) => ({ key: v.key, value: v.value ?? '' })),
  )
}
```

Other callers of the shared rule (grep only, not excerpted): `frontend/src/hooks/useExecuteRequest.ts:203, 346, 386`; `useVariableScopes.ts:25`; `useLoginSwitch.ts:79`; `useOAuth2Token.ts:113`; `useRefreshAuthToken.ts:100`; `useRunScenarioSuite.ts:293, 589`; `ScenarioSuiteEditView.tsx:587`; `WorkspacePage.tsx:524`; `useWorkflowBaseUrls.ts:36` (this one filters reserved `baseUrl` first). `frontend/src/hooks/useAllVariableSuggestions.ts:68` and `GlobalVariablesPanel.tsx:86` use `usesProjectDefault` for suggestions.

#### `frontend/src/lib/headerDedupe.ts:71-76` — secret-name rule used for masking

```ts
const SECRET_LIKE_KEY = /token|secret|password|passwd|auth|key|credential/i

/** Whether a variable name (or a JSON path) looks like it holds a credential. */
export function looksSecretLike(key: string): boolean {
  return SECRET_LIKE_KEY.test(key)
}
```

#### `frontend/src/features/variables/components/GlobalVariablesPanel.tsx:1392-1400` and `:1683-1688` — `ProjectTab` scope and the dialog render

```tsx
function ProjectTab() {
```
```tsx
  const selectedProjectId = useUIStore((s) => s.selectedProjectId)
```
```tsx
      <EnvironmentComparisonDialog
        environments={environments}
        projectId={selectedProjectId}
        open={compareOpen}
        onOpenChange={setCompareOpen}
      />
```

Test infrastructure: `frontend/src/test/setup.ts:24-27` — `server.listen({ onUnhandledRequest: 'warn' })` and `afterEach(() => server.resetHandlers())`. `frontend/src/features/variables/api.ts:15-18` — `listProjectVariables` calls `/projects/${projectId}/variables`, which matches the test handlers. `frontend/src/types/variable.ts:1-8` — `ProjectVariable` has `id, project_id, key, value, created_at, updated_at`, which matches `makeProjectVar`.

Docs references: `docs/handbook/user-guide/visual-guide-project-management.md:356` (alt text for `32-compare-dialog.png`) and `:360` (`33-compare-revealed.png`, already present before this change). `docs/stale-screenshots.md:42-43` adds the two rows.
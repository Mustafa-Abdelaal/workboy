## Task the change was meant to accomplish

Review the current uncommitted diff (`git diff HEAD`) in /home/mustafa/Projects/api-workspace — slice UX-project-variable-copies-d, last part of UX-project-variable-copies (owner's words, priorities.md row 14: "Project variables become one real value, every environment lists the project defaults it doesn't set, and Compare shows default vs custom per environment"; backlog entry `grep -n UX-project-variable-copies docs/backlog.md`). Parts a (6fcf86e), b (4cda5ef), c (96d96d4) are committed. This part: EnvironmentComparisonDialog gets a "Project default" column and default/custom cells per environment decided with the same rule Send uses (usesProjectDefault + useProjectVariableList); docs mark the item SHIPPED (backlog, priorities row 14, features.md, README, handbook, visual guide, stale-screenshots). Plan: docs/plans/UX-project-variable-copies-d.md (untracked, stale/advisory). Code from a weak free model that timed out, redone partly by Sonnet. Check: correctness of default vs custom per cell (empty env value, whitespace, '0', baseUrl reserved key, a key only in project, a key only in some environments, differing values highlighting — did the existing "differences" logic stay right when defaults count as effective values?), secrets masked in the new column and cells (no plain-text leak; reveal behaviour consistent with existing cells), accessibility (column header, table semantics, color not the only signal, "default"/"custom" text), sticky columns/overflow at narrow widths, tests that assert behaviour and fail if the logic is removed (TST-06/TST-08; awaited finds; stores reset), Rule 11 docs accurate and the SHIPPED markings truthful (all four parts really delivered?), CLAUDE.md non-negotiables, review-checklist IDs, leftovers. Read-only. Report verified findings ranked Critical / Important / Suggestion with file and fix, briefly.

## Changed files

- `README.md` (+1 −1)
- `docs/backlog.md` (+3 −3)
- `docs/handbook/user-guide/project-management.md` (+1 −1)
- `docs/handbook/user-guide/visual-guide-project-management.md` (+6 −3)
- `docs/product/features.md` (+1 −1)
- `docs/product/feedback.md` (+1 −1)
- `docs/product/priorities.md` (+1 −1)
- `docs/stale-screenshots.md` (+2 −0)
- `frontend/src/features/variables/components/EnvironmentComparisonDialog.test.tsx` (+173 −7)
- `frontend/src/features/variables/components/EnvironmentComparisonDialog.tsx` (+65 −15)
- `frontend/src/features/variables/components/GlobalVariablesPanel.tsx` (+1 −0)

The change is the working tree against HEAD, plus untracked files.

## CHANGE MAP and CONTEXT PACK (from the scout)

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

## RULE FINDINGS (from the sweeper)

| # | Rule ID | File:line | Quoted code (one line) | What the rule requires | Suggested severity |
|---|---|---|---|---|---|
| 1 | A11Y-02 | `frontend/src/features/variables/components/EnvironmentComparisonDialog.tsx:167` and `:169` | `className="italic text-muted-foreground/70"` and `text-[10px] text-muted-foreground/70">default` | Text is never faded with an opacity modifier. The `/70` on the project value and the "default" label breaks this. Fix: use `text-muted-foreground` and keep the italic as the cue. | Important |
| 2 | Loading/empty/error/disabled states (`docs/rules/testing.md` §Collapses; UI-03) | `EnvironmentComparisonDialog.tsx:55` (`isError` of `useProjectVariableList` never read) | `const { data: projectVars = [], isLoading: projectLoading } = useProjectVariableList(projectId)` | The new project-variable read has no error state and no test for loading, error or `projectId` null. On a failed project GET, `projectVars` becomes `[]` silently. Example: env-1 unset (default `eu`) shows "—" and env-2 is `us`, so no dot appears and a real difference is hidden. Fix: read `isError`, show an error line, and add tests for error, loading and disabled in `EnvironmentComparisonDialog.test.tsx`. | Important |
| 3 | UI-07 and A11Y-07 (the "meaning is never carried by a title alone" clause) | `EnvironmentComparisonDialog.tsx:153` and `:161–180` | `<td className="... max-w-40 truncate">` wraps the value and then `<span className="ml-1 text-[10px] ...">default</span>` / `custom` | The `truncate` cell clips inline children with no ellipsis, so for a long value the "default"/"custom" label is cut off and the only text cue disappears. Fix: `flex items-baseline gap-1 min-w-0` on the cell, `min-w-0 truncate` on the value span and `shrink-0` on the label. Based on reading the classes, not a rendered check. | Important |
| 4 | TST-08 | `EnvironmentComparisonDialog.tsx:61–62` | `new Set(projectVars.map((v) => v.key.trim()))` | `.trim()` logic in the dialog needs a whitespace case. `EnvironmentComparisonDialog.test.tsx` has none (the helper's whitespace cases live in `interpolation.test.ts`). Fix: add a dialog test with a project key `'region '` and an env value `' '`, asserting the cell is "custom". | Suggestion |

`Blocks walked:` CLAUDE.md §1, §1a, §2 (rules 5, 6, 11, 12); review-checklist UI-03, UI-07, UI-11/12 (n/a), A11Y-01 (no bare `-400`/`-500` text added), A11Y-02, A11Y-07, A11Y-08 (`text-[10px]` is above the floor), TST-06, TST-07 (old `'—'` assertions correctly re-scoped to cells), TST-08; `docs/rules/frontend.md` (theme tokens, no hardcoded colours); `docs/rules/testing.md` (loading/empty/error collapse); Rule 11 and DOC-04 (README Feature Guide, handbook, visual guide and features.md quotes match the code; the SHIPPED claims for parts a–c are backed by commits 6fcf86e8, 4cda5ef6 and 96d96d49, all dated 2026-11-02, and the strings "Set for", "Reset to project default", "Custom here" and "Use my own value" exist in `GlobalVariablesPanel.tsx`; the 33-compare-revealed.png row points at an image that exists); the rules under the checklist's "How to use" for test coverage.

Logic spot-checks (for the next stage, not rule findings): `usesProjectDefault` is the same helper `buildEnvironmentScope` uses for Send (`WorkspacePage.tsx:524`), so default/custom matches Send, including `''` and `'0'`. A whitespace-only value counts as custom in both places. The difference dot compares effective values correctly across the four default/custom combinations. Secret masking covers the new column and cells, and the existing reveal toggle controls them. The tests fail if the default logic is removed.

`Unsure:`
- Narrow-width clipping (row 3) and the contrast of the `text-primary` "custom" label on the dialog background were judged by reading the classes, not by rendering.
- `docs/plans/UX-project-variable-copies-d.md` is not in this worktree, so I did not check it.

## The diff

```diff
diff --git a/README.md b/README.md
index afe8dbbd..571856ca 100644
--- a/README.md
+++ b/README.md
@@ -330,7 +330,7 @@ Open an endpoint tab, then use the sub-tabs in the request panel. A tab opens on
 - **Switch active environment** — dropdown in the top bar (also offers **New environment…**, which opens the Variables panel's Project tab). The project's environments are shared with everyone on it, but which one is active is your own choice: switching never changes a teammate's active environment, and a browser or the desktop app you haven't picked in yet starts on the one you last picked in that project; if you have never picked one, it starts you on the first environment that isn't production-like (never a **PROD**-tagged one, never your private `local`), with a note announcing it. Choosing **No Environment** here keeps it off for you on this browser. To differ from the shared values (your own login, say), create a personal override — hover any `{{variable}}` and type your value, or use the Variables panel's Global tab (below); it applies only to you, in the active environment or in all of them, and wins over the environment's value.
 - **Manage environments and their variables** — top bar → braces icon (or `Cmd/Ctrl+Shift+V` outside a text field) opens the **Variables panel**, with a **Global** tab (your own variables, stored on your account and synced across the web and desktop apps, never visible to teammates) and a **Project** tab (the project's shared variables — one value per key for every environment — and each environment's own variables). An expanded environment also lists every project variable it doesn't set, muted with a **Project default** tag and a **Set for \<environment\>** button; a value it sets itself is tagged **Custom here**, shows the project default it replaces, and has **Reset to project default** (it clears the value, never deletes the variable). A **personal override** is your own value for one of the project's shared variables, used only by you: add one with **Use my own value** on a variable's row on the Project tab (for that environment; the row shows **Overridden by you**, a link to it, once you have one), or with **Override a shared variable** in the Global tab's **Your overrides** section, a searchable list of the shared variables with their current values (for the environment you have selected, or all of them when none is or it's your private `local` one). Members who can't edit the project can use both. Typing `{{` in a new Global variable's name lists the same shared variables; picking one creates an override for every environment of that project. Each override can apply in every environment — or, picked from the dropdown on its row, in just one environment, so you can keep different credentials per environment (that environment's own override wins over your all-environments one; deleting the environment deletes its overrides). Hovering any `{{variable}}` chip — in a request, a Workflow step or this panel — is a shortcut to the same override: type your value and press Enter, and it's saved for the active environment, or for **All environments** if you pick that first; clearing it or **remove** deletes it. Resolution order everywhere is Session → your overrides → Environment → Project → Global (Session is only set from a chip when no project is selected, as in a Scratchpad), and a value written back into a key you've overridden (extraction rules, **Use as variable**) goes to your override, never the shared row, and a login's token always does. For a member who can't edit the project, every such write-back goes to their override: an Environment-scope value to their override for that environment (created if missing), a Project-scope value to their all-environments override (`baseUrl` still needs edit rights). `Cmd/Ctrl+Shift+E` cycles the active environment without opening the panel. A variable whose name looks secret-like (`token`/`secret`/`password`/`key`/`auth`/`credential`) is masked by default with a click-to-reveal toggle, matching the Headers tab's `Authorization` treatment; the same names are masked in a chip's hover popover (its eye button reveals the value, and your own value is typed into a hidden field until then), and in the `{{` suggestions and a Workflow step's list of variables to extract into. The braces icon itself badges with a count whenever the active request tab's URL, body, or headers still contain an unresolved `{{variable}}`.
 - **Variable keys stay in sync across environments** — every environment in a project always holds the exact same set of variable keys. Adding, renaming, or deleting a variable key in any one environment does the same to every other environment in the project, and a newly created environment starts out with every key already used elsewhere in the project. Only the *value* is ever environment-specific.
-- **Compare environments** — with 2+ environments, the Project tab's **Compare** button opens a read-only table with one column per environment and one row per variable key, flagging keys whose value actually differs across environments.
+- **Compare environments** — with 2+ environments, the Project tab's **Compare** button opens a read-only table with a **Project default** column, then one column per environment; each environment's cell shows either its own value marked **custom** or the project value marked **default**, and the difference dot compares effective values.
 - **Use a variable in a URL/header/body** — reference it with `{{variableName}}` in any field; unresolved vs. resolved values are shown inline as you type (chips render red when unresolved, green when resolved, amber when the variable exists but is empty: Send still goes out with the empty value, and a note under the URL bar names each empty variable and where it has no value).
 
 ---
diff --git a/docs/backlog.md b/docs/backlog.md
index b7d7d5d3..2d99e5c8 100644
--- a/docs/backlog.md
+++ b/docs/backlog.md
@@ -13,7 +13,7 @@ The user answered these through `/product-owner` on 2026-10-26 and handed the qu
 - [x] **HIST-MASK B → yes, SHIPPED 2026-10-26:** migration `2026_10_26_000001` (rules in `SharedCopyRedactor`, fixture `backend/tests/Fixtures/shared-copy-redaction.json` run by both suites), applied to the dev database. Request headers (`Authorization`, `Cookie`, credential-named, the auth's API key header) and the auth's API-key query param are masked too, since History kept `Authorization` until 2026-08-18 and Examples until 2026-09-25; generated "From contract" examples skipped; a secret under an ordinary name stays. A one-off migration masks tokens and passwords in History rows, Examples and Workflow run records saved before the masking shipped (2026-10-22 for responses, 2026-10-24 for request bodies), with the same rules new rows use. The rules live in the frontend today (`lib/scenarioRunRedaction.ts`, `CREDENTIAL_BODY_FIELDS`, `looksSecretLike`); the backfill needs them server-side, so port them with a shared fixture both test suites read, so the two can't drift. The plain-text values are gone for good, which is the point. Run it on the dev database in the same slice.
 - [x] **UX-send-redacted-placeholder → promoted, SHIPPED 2026-10-26** (Send pauses with a note naming each field, **Send anyway**), ranked right after HIST-MASK B: the backfill puts more `[redacted]` values into old rows people load.
 - [x] **UX-row-actions-hover-only → A, SHIPPED 2026-11-01:** the "…" menu always visible on the selected row and on the row with keyboard focus (right-click everywhere), plus **Rename** for endpoints and double-click to rename. Other rows stay clean.
-- **UX-project-variable-copies → A, with the user's additions.** The user's words: *"make sure all project variables are listed when I expand an environment variables so I can override them for this environment and I can clearly see which variables inside this environment have custom values and which still have the default value. And also the compare table shows this clearly as well which environments have the default/no override for this variables and which do and what values"*. Shape:
+- [x] **UX-project-variable-copies → A, with the user's additions, SHIPPED 2026-11-02** (parts a–d: an empty environment value falls back to the project value, the Project variables list, every environment lists the project defaults it doesn't set, Compare's Project default column with default/custom cells). The user's words: *"make sure all project variables are listed when I expand an environment variables so I can override them for this environment and I can clearly see which variables inside this environment have custom values and which still have the default value. And also the compare table shows this clearly as well which environments have the default/no override for this variables and which do and what values"*. Shape:
   - The Project tab's **Add Variable** creates one real project variable (`project_variables`, already resolved below environments) and lists it there. No more silent copies.
   - Each environment's list shows its own variables **and every project variable it doesn't set**. A project variable it doesn't set shows its project value, muted, tagged **Project default**, with **Set for <environment>** (edit rights; creates the environment value) and the existing **Use my own value** for anyone. A variable the environment sets over a project value is tagged **Custom here**, shows the default it replaces, and offers **Reset to project default** (deletes the environment row).
   - The Compare table has a **Project default** column, and each environment's cell shows either its own value marked custom or the default, muted and labelled as the default.
@@ -615,7 +615,7 @@ Blind testers failed or detoured on these; the full text is in [findings](audits
 ### ⚑ Row actions only on hover (UX-row-actions-hover-only) — **SHIPPED 2026-11-01**
 **Found:** 2026-10-22 by `/ux-audit tasks`. **Problem:** rename, favorite, duplicate and delete appear only on hover; endpoints have no *Rename* item or double-click rename. Owner preference 17 vs preference 5 (no hover-icon clutter). **Options:** A (recommended) the "…" always visible on the active row and on keyboard focus, plus *Rename* and double-click rename; B a faint "…" on every row. **Size:** S. **Decided 2026-10-26: A** (§ ⚑ DECIDED 2026-10-26).
 
-### ⚑ "Project" variables are copies in each environment (UX-project-variable-copies)
+### ⚑ "Project" variables are copies in each environment (UX-project-variable-copies) — **SHIPPED 2026-11-02**
 **Found:** 2026-10-22 by `/ux-audit tasks`. **Problem:** the Project tab's *Add Variable* copies the value into each environment ("added to 2 environments") and then doesn't list it; testers expected one project-wide value. **Options:** A (recommended) the Project tab manages real project-scope variables (`project_variables`, already resolved below environments); B keep copies and show them as one row with per-environment values. **Size:** M. **Decided 2026-10-26: A, with the user's additions** (§ ⚑ DECIDED 2026-10-26).
 
 ---
@@ -706,7 +706,7 @@ Open UX findings from `/ux-audit` runs. S-size rows count as promoted when the u
 | UX-extract-template-path | P2 | S | Both | Token template inserts `$.token` and silently matches nothing; pick the detected path, show each rule's result. | [report](audits/2026-10-22-ux-audit-tasks-core/findings.md) |
 | UX-auth-strip-shows-saved | P2 | S | Both | Summary card shows saved auth ("None · inherited") while the Auth tab has Bearer. **SHIPPED 2026-11-02.** | [report](audits/2026-10-22-ux-audit-tasks-core/findings.md) |
 | UX-contract-save-wrapped-list | P2 | M | Beginner | Save-as-Resource on `{data:[…]}`: "0 fields", disabled Create, duplicate resources; offer List-of-item inside data. | [report](audits/2026-10-22-ux-audit-tasks-core/findings.md) |
-| UX-project-variable-copies ⚑ | P2 | M | Both | Project tab variables are per-environment copies that then vanish from view. **Decided 2026-10-26: A with the user's additions** (see § ⚑ DECIDED 2026-10-26). | [report](audits/2026-10-22-ux-audit-tasks-core/findings.md) |
+| UX-project-variable-copies ⚑ | P2 | M | Both | Project tab variables are per-environment copies that then vanish from view. **Decided 2026-10-26: A with the user's additions — SHIPPED 2026-11-02** (see § ⚑ DECIDED 2026-10-26). | [report](audits/2026-10-22-ux-audit-tasks-core/findings.md) |
 | UX-env-unselected-first-run | P2 | S | Beginner | A member starts on No Environment and the first Send fails; select the first non-prod environment. | [report](audits/2026-10-22-ux-audit-tasks-core/findings.md) |
 | UX-workflow-shared-literal-token | P2 | S | QA | Race step without login: 5×401, no hint; a pasted token is saved in a shared step. Hint + warning. | [report](audits/2026-10-22-ux-audit-tasks-core/findings.md) |
 | UX-scratchpad-no-curl-copy | P2 | S | Both | Copy/Edit as cURL (menu and shortcuts) missing in the Scratchpad. **SHIPPED 2026-10-24.** | [report](audits/2026-10-22-ux-audit-tasks-core/findings.md) |
diff --git a/docs/handbook/user-guide/project-management.md b/docs/handbook/user-guide/project-management.md
index 5bb79ffb..4b0a92d2 100644
--- a/docs/handbook/user-guide/project-management.md
+++ b/docs/handbook/user-guide/project-management.md
@@ -287,7 +287,7 @@ A variable whose name looks like it holds a secret (`token`, `secret`, `password
 
 Environments themselves are just named containers — "Local," "Staging," "Production" is a convention, not a fixed list. Create as many as you want, and only one is "active" at a time.
 
-Once you have two or more, the **Compare** button (next to Add Project Variable on the Project tab) opens a read-only table with one column per environment and one row per variable key across all of them. A key whose value differs between environments gets a small dot next to its name — a key that's simply missing from one environment (not every environment needs every variable) doesn't count as a difference. Secret-like values stay masked here too, with one "Reveal secret values" toggle for the whole table.
+Once you have two or more, the **Compare** button (next to Add Project Variable on the Project tab) opens a read-only table with a **Project default** column, then one column per environment, and one row per variable key across all of them and the project. The **Project default** column shows the project variable's value (or "—" if the project has no such variable). Each environment's cell shows either its own value marked **custom**, or the project value in muted text with a **default** label — an empty environment value for a project variable is not "empty" but "use the default." A key whose effective value differs between environments gets a small dot next to its name — two environments both using the default do not differ; a custom value equal to the default also does not differ. Secret-like values in the Project default column and default cells stay masked, with one "Reveal secret values" toggle for the whole table.
 
 ---
 
diff --git a/docs/handbook/user-guide/visual-guide-project-management.md b/docs/handbook/user-guide/visual-guide-project-management.md
index af1fee76..25bb0b09 100644
--- a/docs/handbook/user-guide/visual-guide-project-management.md
+++ b/docs/handbook/user-guide/visual-guide-project-management.md
@@ -347,10 +347,13 @@ mechanism (see `EnvironmentVariableService::propagateKeyToSiblings` and its neig
 
 ### Comparing environments
 
-With two or more environments, click **Compare** for a read-only table — one column per environment,
-one row per variable key, with a dot marking any key whose value differs:
+With two or more environments, click **Compare** for a read-only table — a **Project default** column,
+then one column per environment, and one row per variable key. An environment that doesn't set a
+project variable shows the project value in muted text with a **default** label; one that sets its own
+shows it with a **custom** label. A dot marks any key whose effective values differ — two environments
+both on the default never count as different:
 
-![The "Compare Environments" dialog: a table with columns Key / Local / Production / Staging, a "timeout" row showing 5 / 60 / — with a "values differ" dot, and a "token" row showing a masked value / — / —](images/project-management/32-compare-dialog.png)
+![The "Compare Environments" dialog: a table with columns Key / Local / Production / Staging (it now also has a Project default column and default/custom labels), a "timeout" row showing 5 / 60 / — with a "values differ" dot, and a "token" row showing a masked value / — / —](images/project-management/32-compare-dialog.png)
 
 Click **Reveal secret values** to unmask every secret-like row in the table at once:
 
diff --git a/docs/product/features.md b/docs/product/features.md
index fe60e6e2..66980e24 100644
--- a/docs/product/features.md
+++ b/docs/product/features.md
@@ -42,7 +42,7 @@ What a user can do in Postboy today, in user terms, with the job each feature se
 - **History**: every send per endpoint, server-side, visible to members, credentials masked in requests and responses (headers, body token fields, echoed credentials; rows from 2026-10-22 on, HIST-MASK); request bodies mask credential fields and credential-named variables' values, and Load into Run puts the tab's `{{password}}` back (rows from 2026-10-24 on, HIST-MASK-REQ); rows saved before then masked the same way on 2026-10-26, request headers and API keys included (HIST-MASK B); new rows mask `Cookie` and credential-named request headers the same way (UX-request-header-masking-gap). A Send whose request still holds `[redacted]` stops and names the field, with **Send anyway** (UX-send-redacted-placeholder). (history)
 
 ## Environments and variables
-- **Shared environments with synced keys, compare view, PROD guard** (confirm once per login before writes). (project-management)
+- **Shared environments with synced keys, compare view, PROD guard** (confirm once per login before writes). The compare view has a Project default column and marks each environment's cell default or custom, and its difference dot compares the values each environment actually uses (UX-project-variable-copies). (project-management)
 - **Selected environment per person**, remembered across devices (F18). A member's first environment is picked for them (first non-production), so the first Send resolves. (UX-env-unselected-first-run) (project-management)
 - **Global variables per account; personal overrides per environment or all** — use your own values without changing the team's; added from **Override a shared variable** or a row's **Use my own value**, by members without edit rights too. (VAR-01, ADR 036, VAR-OVERRIDE-ADD)
 - **Inline `{{variable}}` chips**, resolved/empty/unresolved (amber when defined but empty, with a non-blocking note after Send, UX-variable-empty-resolves-green), combobox autocomplete; secret-like values masked in the hover popover, override field and suggestions, with click-to-reveal. (endpoints, UX-variable-chip-secret-shown)
diff --git a/docs/product/feedback.md b/docs/product/feedback.md
index 618cf6de..837faee0 100644
--- a/docs/product/feedback.md
+++ b/docs/product/feedback.md
@@ -9,7 +9,7 @@ Requests, complaints and decisions from the owner, newest first. Quote their wor
 | 2026-10-28 | Backlog | *"start going through the entire backlog (until I stop you) and start with fully finalizing anything remaining of auth profiles feature"* | AUTH-AREAS-5, UX-history-no-sender, UX-auth-tab-switch-inline and UX-area-picker-owner-labels shipped. |
 | 2026-10-26 | Auth | Settled AUTH-PROFILES through `/product-owner`, to start building it overnight: areas with logins (not a flat profile list), the switcher in the top bar beside the environment picker, one setup per login with per-environment values from variables, **Run as** per Workflow step in this build, tokens always personal, and the old login storage deleted by the migration rather than kept as a backup. | ADR 039 (accepted); AUTH-AREAS-1 … 5 promoted, `priorities.md` rows 3–7. AUTH-AREAS-1 shipped 2026-10-27 in the commit "Add auth areas and logins; move Default Auth into a Default login (AUTH-AREAS-1)" (Default login, old storage dropped; dev DB migrated). AUTH-AREAS-2 shipped 2026-10-27 in the commit "Set up auth areas and logins in Project Settings → Auth (AUTH-AREAS-2)". AUTH-AREAS-3 shipped 2026-10-28 in the commit "Send each area's active login on Inherit, tokens in your own override (AUTH-AREAS-3)": `inherit` sends each area's active login, every login logs itself in for a request that carries its token (a failed login sends nothing and says why), tokens always in your own override. AUTH-AREAS-4 shipped 2026-10-28 in the commit "Switch logins from the top bar, the palette or Alt+Shift+L (AUTH-AREAS-4)": the one-action switch the owner asked for, logging in at once and flagging a failure. AUTH-AREAS-5 shipped 2026-10-28: History rows show the login each request was sent with, and a Workflow step's Run as picks a login, so one run plays Seller, Buyer and Admin, with every needed login logged in before the run starts. |
 | 2026-10-26 | History | Chose to record who sent each History request, with a Mine / Everyone filter (UX-history-no-sender A), and to mask the tokens and passwords still readable in old rows (HIST-MASK B). | Promoted; `priorities.md` rows 1 and 8. HIST-MASK B shipped 2026-10-26 (old rows masked, dev database included). UX-history-no-sender shipped 2026-10-29: new rows record the sender, shown beside the login name once a teammate has sent, with Mine / Everyone (default Everyone); old rows show none |
-| 2026-10-26 | Variables | Project variables become real project-wide values (UX-project-variable-copies A), and: *"make sure all project variables are listed when I expand an environment variables so I can override them for this environment and I can clearly see which variables inside this environment have custom values and which still have the default value. And also the compare table shows this clearly as well which environments have the default/no override for this variables and which do and what values"*. Also promoted the Secret switch (VAR-SECRET-FLAG). | Promoted; owner preference 19; `priorities.md` rows 14–15 |
+| 2026-10-26 | Variables | Project variables become real project-wide values (UX-project-variable-copies A), and: *"make sure all project variables are listed when I expand an environment variables so I can override them for this environment and I can clearly see which variables inside this environment have custom values and which still have the default value. And also the compare table shows this clearly as well which environments have the default/no override for this variables and which do and what values"*. Also promoted the Secret switch (VAR-SECRET-FLAG). | Promoted; owner preference 19; `priorities.md` rows 14–15. Shipped 2026-11-02 (UX-project-variable-copies a–d) |
 | 2026-10-26 | Sidebar, sync | Row actions: the "…" on the selected and focused row, plus endpoint Rename (UX-row-actions-hover-only A). Sync: no folder for a tag with one endpoint (UX-sync-folder-fragmentation A). | Promoted; `priorities.md` rows 12 and 18. UX-row-actions-hover-only — **…** always visible on the open row, **Rename** in the endpoint menus, and double-click rename — shipped 2026-11-01; UX-sync-folder-fragmentation (row 18) ships with the Source Sync folder work. |
 | 2026-10-26 | Process | Promoted every small audit fix, the view-only notice and the `[redacted]` warning for an overnight `/batch-run`: *"Just make sure you have everything listed in correct priority order in the backlog as I'll let the overnight run go through it one by one"*. | `priorities.md` re-ranked as the run's queue. The `[redacted]` warning shipped 2026-10-26 (UX-send-redacted-placeholder) |
 | 2026-10-23 | Process | The Stop hook ran the full checks on a session that only read files and edited docs, because another agent's code changes were in the shared tree: *"when a session hasn't updated code files there's no need for these checks to run"* (hard rule). | CLAUDE.md §1a "Checks only when code changed"; Stop hook now skips sessions whose own transcript shows no code edits |
diff --git a/docs/product/priorities.md b/docs/product/priorities.md
index eac88c6a..06c8b1b8 100644
--- a/docs/product/priorities.md
+++ b/docs/product/priorities.md
@@ -23,7 +23,7 @@ Last ranked: 2026-10-26, after the owner settled AUTH-PROFILES (ADR 039) and eve
 | 11 | UX-sync-postman-enrich-import | P1 | XL | SHIPPED 2026-10-29 (path-param values, Extractions rules, request auth, environment files and a second step for unmatched requests not done) | Brings Postman's examples and values onto synced endpoints; closes the main Postman-to-sync gap. Under the M items only for size. |
 | 12 | UX-row-actions-hover-only (A) | P2 | S | SHIPPED 2026-11-01 | Testers couldn't find Rename or Delete; endpoints had no Rename (owner preference 17, kept clean per preference 5). Shipped: **…** always visible on the open row, **Rename** in the **…** and right-click menus, double-click to rename; synced endpoints stay locked. |
 | 13 | UX-env-unselected-first-run, UX-extract-template-path, UX-auth-strip-shows-saved, UX-phantom-unsaved | P2 | S | promoted (2026-10-26) | First-hour traps from the task test (owner preference 18): a new member's first Send fails on No Environment, the token template stores nothing, the summary contradicts the Auth tab (after row 5, which changes that strip), a clean body reads Unsaved. |
-| 14 | UX-project-variable-copies (A, with the owner's additions) | P2 | M | promoted (2026-10-26) | Project variables become one real value, every environment lists the project defaults it doesn't set, and Compare shows default vs custom per environment (owner's words in the backlog). |
+| 14 | UX-project-variable-copies (A, with the owner's additions) | P2 | M | SHIPPED 2026-11-02 | Project variables become one real value, every environment lists the project defaults it doesn't set, and Compare shows default vs custom per environment (owner's words in the backlog). |
 | 15 | VAR-SECRET-FLAG | P2 | M | promoted (2026-10-26) | A real Secret switch instead of guessing from the name. After row 14: same Variables panel rows. |
 | 16 | UX-restricted-notice-what-you-can-do | P2 | S | promoted (2026-10-26) | The view-only notice says only what members can't do (owner preference 9). |
 | 17 | UX-workflow-shared-literal-token, UX-viewonly-contract-nudge | P2–P3 | S | promoted (2026-10-26) | QA without edit rights: a race without login fails 5×401 and invites a pasted shared token (the hint should point at **Run as** and the switcher), and an edit nudge they can't act on. |
diff --git a/docs/stale-screenshots.md b/docs/stale-screenshots.md
index 4236ebc0..f43c5c13 100644
--- a/docs/stale-screenshots.md
+++ b/docs/stale-screenshots.md
@@ -39,3 +39,5 @@ Remove a row once its image is recaptured and committed.
 | `images/project-management/16-login-token-empty.png` | `visual-guide-project-management.md` | the "No Environment selected" placeholder is gone (the setup is editable with no environment); the guide no longer shows this image, so drop it at recapture (AUTH-AREAS-2) | AUTH-AREAS-2 (2026-10-27) |
 | `images/project-management/17-login-token-filled.png` | `visual-guide-project-management.md` | Login Token Automation sits inside the Default login's card; Save is **Save login automation**; the Token Variable hint reads "Variable this login saves its token in … Each login has its own." (AUTH-AREAS-2); the line under the heading now reads "Logs in for you while it's the login its area sends, and saves the token in your own {{token}} for the active environment (only you use it): …" (AUTH-AREAS-3) | AUTH-AREAS-2 (2026-10-27) |
 | `images/project-management/27-environments-list.png` | `visual-guide-project-management.md` | the Project tab now has a Project variables list and **Add Project Variable** (UX-project-variable-copies) | UX-project-variable-copies (2026-11-02) |
+| `images/project-management/32-compare-dialog.png` | `visual-guide-project-management.md` | the Compare table has a **Project default** column, and each environment's cell is labelled **default** (muted project value) or **custom** (UX-project-variable-copies) | UX-project-variable-copies (2026-11-02) |
+| `images/project-management/33-compare-revealed.png` | `visual-guide-project-management.md` | same Compare table: a **Project default** column and default/custom labels beside the revealed values (UX-project-variable-copies) | UX-project-variable-copies (2026-11-02) |
diff --git a/frontend/src/features/variables/components/EnvironmentComparisonDialog.test.tsx b/frontend/src/features/variables/components/EnvironmentComparisonDialog.test.tsx
index 8987e6a0..ce567c0f 100644
--- a/frontend/src/features/variables/components/EnvironmentComparisonDialog.test.tsx
+++ b/frontend/src/features/variables/components/EnvironmentComparisonDialog.test.tsx
@@ -1,11 +1,11 @@
-import { describe, it, expect } from 'vitest'
+import { describe, it, expect, beforeEach } from 'vitest'
 import { screen, waitFor, within } from '@testing-library/react'
 import userEvent from '@testing-library/user-event'
 import { http, HttpResponse } from 'msw'
 import { server } from '@/test/server'
 import { renderWithProviders } from '@/test/renderWithProviders'
 import { EnvironmentComparisonDialog } from './EnvironmentComparisonDialog'
-import type { Environment, EnvironmentVariable } from '@/types/variable'
+import type { Environment, EnvironmentVariable, ProjectVariable } from '@/types/variable'
 
 const API = 'http://localhost:8000/api'
 
@@ -17,15 +17,26 @@ function makeEnvVar(id: string, key: string, value: string | null): EnvironmentV
   return { id, environment_id: 'env-1', key, value, created_at: '', updated_at: '' }
 }
 
+function makeProjectVar(id: string, key: string, value: string | null): ProjectVariable {
+  return { id, project_id: 'proj-1', key, value, created_at: '', updated_at: '' }
+}
+
 const ENVIRONMENTS = [makeEnv('env-1', 'Local'), makeEnv('env-2', 'Staging')]
 
-function renderDialog(environments = ENVIRONMENTS, open = true) {
+function renderDialog(environments = ENVIRONMENTS, open = true, projectId = 'proj-1') {
   return renderWithProviders(
-    <EnvironmentComparisonDialog environments={environments} open={open} onOpenChange={() => {}} />,
+    <EnvironmentComparisonDialog environments={environments} projectId={projectId} open={open} onOpenChange={() => {}} />,
   )
 }
 
 describe('EnvironmentComparisonDialog', () => {
+  beforeEach(() => {
+    // Existing tests don't set project variables; serve an empty list so they keep their meaning.
+    server.use(
+      http.get(`${API}/projects/proj-1/variables`, () => HttpResponse.json({ data: [] })),
+    )
+  })
+
   // ── Happy path ──────────────────────────────────────────────────────────────
 
   it('renders one column per environment with a key row for each variable', async () => {
@@ -43,6 +54,7 @@ describe('EnvironmentComparisonDialog', () => {
     expect(screen.getByRole('columnheader', { name: 'Local' })).toBeInTheDocument()
     expect(screen.getByRole('columnheader', { name: 'Staging' })).toBeInTheDocument()
     expect(screen.getByText('https://staging.example.com')).toBeInTheDocument()
+    expect(screen.getByRole('columnheader', { name: 'Project default' })).toBeInTheDocument()
   })
 
   it('flags a key with a divergence dot when defined differently across environments', async () => {
@@ -72,7 +84,10 @@ describe('EnvironmentComparisonDialog', () => {
 
     await waitFor(() => expect(screen.getByText('onlyInLocal')).toBeInTheDocument())
     expect(screen.queryByLabelText('Values differ across environments')).not.toBeInTheDocument()
-    expect(screen.getByText('—')).toBeInTheDocument()
+    const row = screen.getByText('onlyInLocal').closest('tr')!
+    const cells = row.querySelectorAll('td')
+    // Staging column (index 3) should show "—" for missing
+    expect(within(cells[3]).getByText('—')).toBeInTheDocument()
   })
 
   it('does not flag a key with the same value in every environment', async () => {
@@ -161,7 +176,158 @@ describe('EnvironmentComparisonDialog', () => {
 
     await waitFor(() => expect(screen.getByText('flag')).toBeInTheDocument())
     const row = screen.getByText('flag').closest('tr')!
-    expect(within(row).getByText('(empty)')).toBeInTheDocument()
-    expect(within(row).getByText('—')).toBeInTheDocument()
+    const cells = row.querySelectorAll('td')
+    // Local column (index 2) should show "(empty)"
+    expect(within(cells[2]).getByText('(empty)')).toBeInTheDocument()
+    // Staging column (index 3) should show "—" for missing
+    expect(within(cells[3]).getByText('—')).toBeInTheDocument()
+  })
+
+  // ── Project default column (UX-project-variable-copies-d) ────────────────
+
+  it('shows a Project default column with the project value', async () => {
+    server.use(
+      http.get(`${API}/projects/proj-1/variables`, () =>
+        HttpResponse.json({ data: [makeProjectVar('pv1', 'region', 'eu')] }),
+      ),
+      http.get(`${API}/environments/env-1/variables`, () => HttpResponse.json({ data: [] })),
+      http.get(`${API}/environments/env-2/variables`, () => HttpResponse.json({ data: [] })),
+    )
+    renderDialog()
+
+    await waitFor(() => expect(screen.getByRole('columnheader', { name: 'Project default' })).toBeInTheDocument())
+    const row = screen.getByText('region').closest('tr')!
+    const cells = row.querySelectorAll('td')
+    // Project default column (index 1)
+    expect(within(cells[1]).getByText('eu')).toBeInTheDocument()
+  })
+
+  it('an environment that does not set a project variable shows the default, labelled default', async () => {
+    server.use(
+      http.get(`${API}/projects/proj-1/variables`, () =>
+        HttpResponse.json({ data: [makeProjectVar('pv1', 'region', 'eu')] }),
+      ),
+      http.get(`${API}/environments/env-1/variables`, () =>
+        HttpResponse.json({ data: [makeEnvVar('v1', 'region', null)] }),
+      ),
+      http.get(`${API}/environments/env-2/variables`, () => HttpResponse.json({ data: [] })),
+    )
+    renderDialog()
+
+    await waitFor(() => expect(screen.getByText('region')).toBeInTheDocument())
+    const row = screen.getByText('region').closest('tr')!
+    const cells = row.querySelectorAll('td')
+    // Column 2 = Project default (index 1), column 3 = Local (index 2), column 4 = Staging (index 3)
+    expect(within(cells[1]).getByText('eu')).toBeInTheDocument()
+    expect(within(cells[2]).getByText('eu')).toBeInTheDocument()
+    expect(within(cells[2]).getByText('default')).toBeInTheDocument()
+    expect(within(cells[3]).getByText('eu')).toBeInTheDocument()
+    expect(within(cells[3]).getByText('default')).toBeInTheDocument()
+    // No divergence dot when both use the default
+    expect(screen.queryByLabelText('Values differ across environments')).not.toBeInTheDocument()
+  })
+
+  it('an environment with its own value is marked custom', async () => {
+    server.use(
+      http.get(`${API}/projects/proj-1/variables`, () =>
+        HttpResponse.json({ data: [makeProjectVar('pv1', 'region', 'eu')] }),
+      ),
+      http.get(`${API}/environments/env-1/variables`, () =>
+        HttpResponse.json({ data: [makeEnvVar('v1', 'region', null)] }),
+      ),
+      http.get(`${API}/environments/env-2/variables`, () =>
+        HttpResponse.json({ data: [makeEnvVar('v2', 'region', 'us')] }),
+      ),
+    )
+    renderDialog()
+
+    await waitFor(() => expect(screen.getByText('region')).toBeInTheDocument())
+    const row = screen.getByText('region').closest('tr')!
+    const cells = row.querySelectorAll('td')
+    // Local uses default
+    expect(within(cells[2]).getByText('eu')).toBeInTheDocument()
+    expect(within(cells[2]).getByText('default')).toBeInTheDocument()
+    // Staging has custom value
+    expect(within(cells[3]).getByText('us')).toBeInTheDocument()
+    expect(within(cells[3]).getByText('custom')).toBeInTheDocument()
+  })
+
+  it('the difference dot compares effective values: dot present when env-1 default, env-2 custom', async () => {
+    server.use(
+      http.get(`${API}/projects/proj-1/variables`, () =>
+        HttpResponse.json({ data: [makeProjectVar('pv1', 'region', 'eu')] }),
+      ),
+      http.get(`${API}/environments/env-1/variables`, () =>
+        HttpResponse.json({ data: [makeEnvVar('v1', 'region', null)] }),
+      ),
+      http.get(`${API}/environments/env-2/variables`, () =>
+        HttpResponse.json({ data: [makeEnvVar('v2', 'region', 'us')] }),
+      ),
+    )
+    renderDialog()
+
+    await waitFor(() => expect(screen.getByText('region')).toBeInTheDocument())
+    expect(screen.getByLabelText('Values differ across environments')).toBeInTheDocument()
+  })
+
+  it('the difference dot compares effective values: no dot when env-1 custom equals default, env-2 default', async () => {
+    server.use(
+      http.get(`${API}/projects/proj-1/variables`, () =>
+        HttpResponse.json({ data: [makeProjectVar('pv1', 'region', 'eu')] }),
+      ),
+      http.get(`${API}/environments/env-1/variables`, () =>
+        HttpResponse.json({ data: [makeEnvVar('v1', 'region', 'eu')] }),
+      ),
+      http.get(`${API}/environments/env-2/variables`, () =>
+        HttpResponse.json({ data: [makeEnvVar('v2', 'region', '')] }),
+      ),
+    )
+    renderDialog()
+
+    await waitFor(() => expect(screen.getByText('region')).toBeInTheDocument())
+    expect(screen.queryByLabelText('Values differ across environments')).not.toBeInTheDocument()
+  })
+
+  it('masks a secret-like project default until revealed', async () => {
+    const user = userEvent.setup()
+    server.use(
+      http.get(`${API}/projects/proj-1/variables`, () =>
+        HttpResponse.json({ data: [makeProjectVar('pv1', 'api_token', 'abc123')] }),
+      ),
+      http.get(`${API}/environments/env-1/variables`, () => HttpResponse.json({ data: [] })),
+      http.get(`${API}/environments/env-2/variables`, () => HttpResponse.json({ data: [] })),
+    )
+    renderDialog()
+
+    await waitFor(() => expect(screen.getByText('api_token')).toBeInTheDocument())
+    const row = screen.getByText('api_token').closest('tr')!
+    const cells = row.querySelectorAll('td')
+    // Project default column (index 1) masked
+    expect(within(cells[1]).getByText('••••••')).toBeInTheDocument()
+    expect(screen.queryByText('abc123')).not.toBeInTheDocument()
+
+    await user.click(screen.getByRole('button', { name: 'Reveal secret values' }))
+    // After reveal, all cells should show the value
+    expect(within(cells[1]).getByText('abc123')).toBeInTheDocument()
+    expect(within(cells[2]).getByText('abc123')).toBeInTheDocument()
+    expect(within(cells[3]).getByText('abc123')).toBeInTheDocument()
+  })
+
+  it('lists a project variable no environment has', async () => {
+    server.use(
+      http.get(`${API}/projects/proj-1/variables`, () =>
+        HttpResponse.json({ data: [makeProjectVar('pv1', 'region', 'eu')] }),
+      ),
+      http.get(`${API}/environments/env-1/variables`, () => HttpResponse.json({ data: [] })),
+      http.get(`${API}/environments/env-2/variables`, () => HttpResponse.json({ data: [] })),
+    )
+    renderDialog()
+
+    await waitFor(() => expect(screen.getByText('region')).toBeInTheDocument())
+    expect(screen.queryByText('No variables defined in any environment yet.')).not.toBeInTheDocument()
+    const cells = screen.getByText('region').closest('tr')!.querySelectorAll('td')
+    expect(within(cells[1]).getByText('eu')).toBeInTheDocument()
+    expect(within(cells[2]).getByText('default')).toBeInTheDocument()
+    expect(within(cells[3]).getByText('default')).toBeInTheDocument()
   })
 })
diff --git a/frontend/src/features/variables/components/EnvironmentComparisonDialog.tsx b/frontend/src/features/variables/components/EnvironmentComparisonDialog.tsx
index 15be9094..b58cb4c2 100644
--- a/frontend/src/features/variables/components/EnvironmentComparisonDialog.tsx
+++ b/frontend/src/features/variables/components/EnvironmentComparisonDialog.tsx
@@ -3,6 +3,7 @@ import { useQueries } from '@tanstack/react-query'
 import { Eye, EyeOff } from 'lucide-react'
 import { cn } from '@/lib/utils'
 import { looksSecretLike } from '@/lib/headerDedupe'
+import { usesProjectDefault } from '@/lib/interpolation'
 import { Button } from '@/components/ui/button'
 import {
   Dialog,
@@ -12,10 +13,12 @@ import {
 } from '@/components/ui/dialog'
 import { listEnvironmentVariables } from '@/features/variables/api'
 import { environmentVariableQueryKey } from '@/features/variables/queries/useEnvironments'
+import { useProjectVariableList } from '@/features/variables/queries/useProjectVariables'
 import type { Environment } from '@/types/variable'
 
 interface EnvironmentComparisonDialogProps {
   environments: Environment[]
+  projectId: string | null
   open: boolean
   onOpenChange: (open: boolean) => void
 }
@@ -24,14 +27,23 @@ function maskValue(value: string): string {
   return value ? '•'.repeat(Math.min(value.length, 16)) : ''
 }
 
+function CellValue({ value, masked, className }: { value: string; masked: boolean; className?: string }) {
+  if (masked) return <span className={className}>{maskValue(value)}</span>
+  return (
+    <span className={className} title={value}>
+      {value || <span className="italic">(empty)</span>}
+    </span>
+  )
+}
+
 /** Read-only side-by-side view of every environment's variables (2026-08-20 UX audit
  * P2-11 remainder) — editing still happens one environment at a time in the Project tab;
  * this is purely a "what differs between Local and Staging" lookup, so it adds no second
  * mutation path for the same data. */
-export function EnvironmentComparisonDialog({ environments, open, onOpenChange }: EnvironmentComparisonDialogProps) {
+export function EnvironmentComparisonDialog({ environments, projectId, open, onOpenChange }: EnvironmentComparisonDialogProps) {
   const [revealSecrets, setRevealSecrets] = useState(false)
 
-  const results = useQueries({
+  const envResults = useQueries({
     queries: environments.map((env) => ({
       queryKey: environmentVariableQueryKey(env.id),
       queryFn: () => listEnvironmentVariables(env.id),
@@ -40,24 +52,38 @@ export function EnvironmentComparisonDialog({ environments, open, onOpenChange }
     })),
   })
 
-  const isLoading = results.some((r) => r.isLoading)
+  const { data: projectVars = [], isLoading: projectLoading } = useProjectVariableList(projectId)
+
+  const isLoading = projectLoading || envResults.some((r) => r.isLoading)
 
   const rows = useMemo(() => {
-    const byEnv = results.map((r) => r.data ?? [])
+    const byEnv = envResults.map((r) => r.data ?? [])
+    const projectKeys = new Set(projectVars.map((v) => v.key.trim()))
+    const projectValues = new Map(projectVars.map((v) => [v.key.trim(), v.value ?? '']))
     const keys = new Set<string>()
     byEnv.forEach((vars) => vars.forEach((v) => keys.add(v.key)))
+    projectVars.forEach((v) => keys.add(v.key.trim()))
     const sortedKeys = Array.from(keys).sort((a, b) => a.localeCompare(b))
     return sortedKeys.map((key) => {
       const secretLike = looksSecretLike(key)
-      const values = byEnv.map((vars) => vars.find((v) => v.key === key)?.value ?? null)
-      const definedValues = values.filter((v): v is string => v !== null)
-      const distinctValues = new Set(definedValues)
+      const projectValue = projectValues.get(key) ?? null
+      const hasProjectValue = projectKeys.has(key)
+      const envValues = byEnv.map((vars) => vars.find((v) => v.key === key)?.value ?? null)
+      const envCells = envValues.map((value) => {
+        const isDefault = hasProjectValue && usesProjectDefault(key, value, projectKeys)
+        const effectiveValue = isDefault ? projectValue : value
+        return { value, isDefault, effectiveValue }
+      })
+      const effectiveValues = envCells.map((c) => c.effectiveValue).filter((v): v is string => v !== null)
+      const distinctEffectiveValues = new Set(effectiveValues)
       // Only flag actual disagreement — a key missing from some environments (the far
       // more common case, e.g. a Staging-only feature flag) is not "drift" on its own.
-      const diverges = distinctValues.size > 1
-      return { key, secretLike, values, diverges }
+      // Two environments both on the default do not differ; a custom value equal to the default does not differ.
+      const diverges = distinctEffectiveValues.size > 1
+      return { key, secretLike, projectValue, hasProjectValue, envCells, diverges }
     })
-  }, [results])
+  }, [envResults, projectVars])
+
   const hasSecretRow = rows.some((row) => row.secretLike)
 
   return (
@@ -92,6 +118,9 @@ export function EnvironmentComparisonDialog({ environments, open, onOpenChange }
                   <th className="text-left py-1.5 pr-3 text-[10px] uppercase tracking-wide text-muted-foreground font-medium sticky left-0 bg-background">
                     Key
                   </th>
+                  <th className="text-left py-1.5 px-2 text-[10px] uppercase tracking-wide text-muted-foreground font-medium font-mono">
+                    Project default
+                  </th>
                   {environments.map((env) => (
                     <th
                       key={env.id}
@@ -121,14 +150,35 @@ export function EnvironmentComparisonDialog({ environments, open, onOpenChange }
                         />
                       )}
                     </td>
-                    {row.values.map((value, i) => (
+                    <td className="py-1.5 px-2 font-mono text-muted-foreground max-w-40 truncate">
+                      {row.hasProjectValue ? (
+                        <CellValue value={row.projectValue ?? ''} masked={row.secretLike && !revealSecrets} />
+                      ) : (
+                        <span>—</span>
+                      )}
+                    </td>
+                    {row.envCells.map((cell, i) => (
                       <td key={environments[i].id} className="py-1.5 px-2 font-mono text-muted-foreground max-w-40 truncate">
-                        {value === null ? (
+                        {cell.isDefault ? (
+                          <>
+                            <CellValue
+                              value={row.projectValue ?? ''}
+                              masked={row.secretLike && !revealSecrets}
+                              className="italic text-muted-foreground/70"
+                            />
+                            <span className="ml-1 text-[10px] text-muted-foreground/70">default</span>
+                          </>
+                        ) : cell.value === null ? (
                           <span>—</span>
-                        ) : row.secretLike && !revealSecrets ? (
-                          maskValue(value)
                         ) : (
-                          <span title={value}>{value || <span className="italic">(empty)</span>}</span>
+                          <>
+                            <CellValue
+                              value={cell.value}
+                              masked={row.secretLike && !revealSecrets}
+                              className={row.hasProjectValue ? 'text-foreground' : undefined}
+                            />
+                            {row.hasProjectValue && <span className="ml-1 text-[10px] text-primary">custom</span>}
+                          </>
                         )}
                       </td>
                     ))}
diff --git a/frontend/src/features/variables/components/GlobalVariablesPanel.tsx b/frontend/src/features/variables/components/GlobalVariablesPanel.tsx
index 793187f3..3ae8c0a7 100644
--- a/frontend/src/features/variables/components/GlobalVariablesPanel.tsx
+++ b/frontend/src/features/variables/components/GlobalVariablesPanel.tsx
@@ -1683,6 +1683,7 @@ function ProjectTab() {
 
       <EnvironmentComparisonDialog
         environments={environments}
+        projectId={selectedProjectId}
         open={compareOpen}
         onOpenChange={setCompareOpen}
       />

```

## CHANGE MAP

The change makes the response body, the JSON tree and the Headers table fill the height of the Response panel instead of being capped at `max-h-72` (288px). It adds `flex-1 min-h-0` to the response root, the body and tree wrappers, and the headers wrapper, and gives the request and Scratchpad response wrappers `min-h-0 flex flex-col`. It also adds one e2e test that drags the divider and expects the tree to be over 288px tall, three jsdom class-assertion tests, one `ResponseViewer` root test, and docs updates including one stale-screenshot row. No data, API or auth code changes.

Changed files:
- `frontend/src/components/response/ResponseBodyView.tsx` — raw `<pre>`, non-JSON `<pre>` and the JSON wrapper, search row and `ResponseTreeResult` box: `max-h-72` replaced with `flex-1 min-h-0` (+`overflow-auto` kept); the search row gets `shrink-0`; the JSON and non-JSON wrapper divs get `flex-1 min-h-0`. The large-body placeholder (lines 101–115) is unchanged.
- `frontend/src/components/response/ResponseHeadersView.tsx` — table scroll wrapper: `max-h-72` → `flex-1 min-h-0`.
- `frontend/src/components/response/ResponseViewer.tsx` — root column `flex flex-col gap-2 p-2` gains `flex-1 min-h-0`.
- `frontend/src/features/request/components/RequestPanel.tsx` — response wrapper (line 812) `flex-1 overflow-auto` → `flex-1 min-h-0 overflow-auto flex flex-col`.
- `frontend/src/features/request/components/ScratchpadPanel.tsx` — same wrapper change (line 280).
- `frontend/src/components/response/ResponseBodyView.test.tsx` — 3 class-assertion tests (raw, tree, non-JSON pre).
- `frontend/src/components/response/ResponseViewer.test.tsx` — 1 test: root has `flex-1` and `min-h-0`.
- `e2e/release-gate/execution.spec.ts` — new test: send, drag the `Drag to resize` divider to y=140, assert the `Response tree` box is over 288px.
- `README.md`, `docs/handbook/user-guide/endpoints.md`, `docs/product/features.md`, `docs/product/feedback.md`, `docs/product/priorities.md`, `docs/backlog.md` — status and copy updates for U1 (shipped); the README and endpoints sentence claims the body, tree and Headers table "fill the panel".
- `docs/stale-screenshots.md` — one new row for `images/endpoints-and-contract/15-real-nested-response.png` (the file exists).

Risk flags:
- `ResponseBodyView.tsx:120, 160` — `<pre>` sizing: `max-h` removed, now `flex-1 min-h-0 overflow-auto`.
- `ResponseBodyView.tsx:124, 158` — wrapper div sizing: now `flex-1 min-h-0`.
- `ResponseBodyView.tsx:187` — `Response tree` box sizing: now `flex-1 min-h-0 overflow-auto`.
- `ResponseHeadersView.tsx:17` — headers wrapper sizing: now `flex-1 min-h-0 overflow-auto`.
- `ResponseViewer.tsx:194` — root sizing: now `flex-1 min-h-0`; no `overflow-hidden` on it.
- `RequestPanel.tsx:812` — outer wrapper now `overflow-auto` plus inner `overflow-auto` on body, tree and headers: nested overflow, which the brief flags.
- `ScratchpadPanel.tsx:280` — same nested-overflow pattern as RequestPanel.
- `execution.spec.ts:115` — `getByTitle('Drag to resize')` is a substring match. `WorkspacePage.tsx:842` and `:857` have titles `Drag to resize · Double-click to reset`, which could match too and cause a strict-mode failure. Not verified at runtime.
- `execution.spec.ts:93–134` — new e2e test depends on live `httpbin.org` and on fixed drag coordinates (y=140).
- `ResponseViewer.test.tsx` (new test) — `closest('.flex-col')` selector is structural.

Not in the diff but relevant:
- `frontend/src/features/request/components/ResponseDisplay.tsx:97, 102, 110` — still `max-h-72`. Only `ResponseDisplay.test.tsx` imports it, so it is probably dead code.
- `frontend/src/features/request/components/JsonTreeNode.tsx` — renders the tree rows inside the now-fill box; unchanged.
- `frontend/src/components/ReadableJson.tsx:153` — `JsonBlock`/`ReadableJson` take their own `maxHeightClassName`; consumers are `ExampleFormModal`, `CurlPreviewPanel`, `JsonBodyEditor`, `ScenarioStepCard`, `ExampleManager`, `ScenarioStepRunView`, `CurlImportDialog` and `JournalRow`. None use `ResponseViewer`/`ResponseBodyView`, so they are unaffected by the diff.
- `frontend/src/pages/WorkspacePage.tsx:1068` — the Example tab renders `ExampleManager`, not `ResponseViewer`.
- `frontend/src/features/scenarios/components/ScenarioStepCard.tsx` — imports `JsonTreeNode` directly (dry-run path), not `ResponseViewer`; the diff doesn't touch it.
- `frontend/src/components/response/ResponseViewer.noEnvironmentMarker.test.tsx`, `frontend/src/features/request/components/__tests__/RequestPanelSplit.test.tsx`, `ResponseFullScreen.test.tsx`, `ScratchpadFullScreen.test.tsx` — consumers of the changed layout, not updated.
- `docs/sync-state.md` — the Rule 11 sync record, not in the diff.
- `docs/handbook/user-guide/visual-guide-endpoints-and-contract.md` — the guide that the new stale-screenshot row refers to.
- `/home/mustafa/Projects/api-workspace/.git/free-agent/U1.progress.md` — I could not read it: the sandbox blocked access outside this worktree. The logic reviewer will need to read it.

## CONTEXT PACK

Graphify was run for `ResponseViewer`, `ResponseBodyView`, `ScratchpadPanel` and `ReadableJson`. Excerpts below were read from the worktree.

#### frontend/src/components/response/ResponseViewer.tsx:191-194 — root column of the response viewer; gains `flex-1 min-h-0`

```tsx
  return (
    <>
      {liveRegion}
      <div className="flex flex-col gap-2 p-2 flex-1 min-h-0">
```

#### frontend/src/components/response/ResponseViewer.tsx:332-347 — the single caller of `ResponseBodyView` and `ResponseHeadersView`

```tsx
      {viewTab === 'body' && (
        <ResponseBodyView
          body={response.body}
          bodyMode={bodyMode}
          contentType={contentType}
          expandToken={expandToken}
          expandTarget={expandTarget}
          projectId={projectId}
          environmentId={environmentId}
          resourceId={resourceId}
          resourceFieldNames={resourceFieldNames}
          contractMaxDepth={endpoint ? contractFieldMaxDepth(endpoint) : undefined}
          onNavigateToContractField={onNavigateToContractField}
        />
      )}
      {viewTab === 'headers' && <ResponseHeadersView headers={response.headers} />}
```

#### frontend/src/components/response/ResponseBodyView.tsx:101-164 — large-body placeholder (unchanged) and the body branches the diff edits

```tsx
  if (isLarge && !forceRenderLarge) {
    return (
      <div className="flex flex-col items-center justify-center gap-2 py-8 bg-muted/30 rounded p-2 text-center">
        <span className="text-xs text-muted-foreground max-w-xs">
          This response is {formatBytes(byteSize)} — rendering it fully may be slow.
        </span>
        <button
          className="text-xs font-medium text-foreground underline hover:no-underline"
          onClick={() => setForceRenderLarge(true)}
        >
          Show full response anyway
        </button>
      </div>
    )
  }

  return (
    <>
      {bodyMode === 'raw' || !body ? (
        <pre className="font-mono text-xs text-foreground bg-muted/30 rounded p-2 overflow-auto flex-1 min-h-0 whitespace-pre-wrap break-words">
          {!body ? '(empty response)' : parsed?.ok ? renderHighlightedJson(body) : body}
        </pre>
      ) : parsed && parsed.ok ? (
        <div className="flex flex-col gap-1 flex-1 min-h-0">
          <div className="flex items-center gap-1 shrink-0">
            <input
              className="flex-1 h-6 text-xs bg-background border border-border rounded-sm px-2 placeholder:text-muted-foreground outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring"
              placeholder="Search response…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              aria-label="Search response body"
            />
            {query && (
              <button
                className="w-6 h-6 flex items-center justify-center text-muted-foreground hover:text-foreground rounded-sm shrink-0"
                onClick={() => setQuery('')}
                aria-label="Clear search"
                title="Clear search"
              >
                <X size={11} />
              </button>
            )}
          </div>
          <ResponseTreeResult
            value={parsed.value}
            query={deferredQuery}
            expandToken={expandToken}
            expandTarget={expandTarget}
            projectId={projectId}
            environmentId={environmentId}
            resourceId={resourceId}
            resourceFieldNames={resourceFieldNames}
            contractMaxDepth={contractMaxDepth}
            onNavigateToContractField={onNavigateToContractField}
          />
        </div>
      ) : (
        <div className="flex flex-col gap-1 flex-1 min-h-0">
          <NonJsonBodyLabel contentType={contentType} />
          <pre className="font-mono text-xs text-foreground bg-muted/30 rounded p-2 overflow-auto flex-1 min-h-0 whitespace-pre-wrap break-words">
            {body}
          </pre>
        </div>
      )}
    </>
  )
```

#### frontend/src/components/response/ResponseBodyView.tsx:177-193 — `ResponseTreeResult`: the tree box that gets `flex-1 min-h-0 overflow-auto`

```tsx
const ResponseTreeResult = memo(function ResponseTreeResult({ value, query, ...treeProps }: ResponseTreeResultProps) {
  const trimmedQuery = query.trim().toLowerCase()
  if (trimmedQuery && !jsonValueMatchesQuery(value, undefined, trimmedQuery)) {
    return (
      <div className="py-4 text-center text-xs text-muted-foreground">
        No matches for &ldquo;{query}&rdquo;.
      </div>
    )
  }
  return (
    <div className="bg-muted/30 rounded p-2 overflow-auto flex-1 min-h-0" aria-label="Response tree">
      {/* No AmbientTexture here: identity is never spent decorating the JSON a user is
          reading (DESIGN.md; 2026-10-05 UX audit UX-sidebar-lattice-texture). */}
      <JsonTreeNode value={value} filterQuery={trimmedQuery || undefined} {...treeProps} />
    </div>
  )
})
```

#### frontend/src/components/response/ResponseHeadersView.tsx:7-17 — headers wrapper (`flex-1 min-h-0 overflow-auto`)

```tsx
export function ResponseHeadersView({ headers }: ResponseHeadersViewProps) {
  const entries = Object.entries(headers)

  if (entries.length === 0) {
    return (
      <span className="text-xs text-muted-foreground">No response headers captured.</span>
    )
  }

  return (
    <div className="overflow-auto flex-1 min-h-0">
```

#### frontend/src/features/request/components/RequestPanel.tsx:807-820 — RequestPanel's response pane (sizing parent of ResponseViewer)

```tsx
        <OAuth2SignInNotice className="px-3 py-1.5 border-b border-border/50 shrink-0" />
        <div className="flex-1 min-h-0 overflow-auto flex flex-col">
          <ResponseViewer
            tabId={tab.id}
            endpoint={endpoint}
            projectId={tab.projectId}
            onNavigateToContractField={onNavigateToContractField}
          />
        </div>
      </div>
```

#### frontend/src/features/request/components/RequestPanel.tsx:700-711 — the divider and pane that size the response area

```tsx
      {/* ── Drag handle ───────────────────────────────────────────────────── */}
      <div
        className="h-1 shrink-0 cursor-row-resize bg-border/40 hover:bg-primary/40 active:bg-primary/60 transition-colors"
        onMouseDown={handleDragStart}
        title="Drag to resize"
      />

      {/* ── Response pane ─────────────────────────────────────────────────── */}
      <div
        className="flex-1 flex flex-col overflow-hidden border-t border-border"
        style={{ minHeight: MIN_RESPONSE_HEIGHT }}
      >
```

#### frontend/src/features/request/components/ScratchpadPanel.tsx:263-287 — Scratchpad response pane (the other sizing parent)

```tsx
      {/* ── Drag handle ───────────────────────────────────────────────────── */}
      <div
        className="h-1 shrink-0 cursor-row-resize bg-border/40 hover:bg-primary/40 active:bg-primary/60 transition-colors"
        onMouseDown={handleDragStart}
        title="Drag to resize"
      />

      {/* ── Response pane ─────────────────────────────────────────────────── */}
      <div
        className="flex-1 flex flex-col overflow-hidden border-t border-border"
        style={{ minHeight: MIN_RESPONSE_HEIGHT }}
      >
        <div className="flex items-center px-3 py-1 border-b border-border/50 shrink-0">
          <span className="text-[10px] font-medium text-muted-foreground uppercase tracking-wide flex-1">
            Response
          </span>
        </div>
        <div className="flex-1 min-h-0 overflow-auto flex flex-col">
          <ResponseViewer tabId={TAB_ID} />
        </div>
        {/* No endpointId — the client-only local journal (Phase 6.2 P1-9), the only
            place ad-hoc requests get recorded since there's no server-side scope to
            log them against. */}
        <RequestJournal onLoadIntoRun={handleLoadFromHistory} />
      </div>
```

#### Other consumers that the diff does not touch (reference only)

Graphify: `ResponseViewer` is called from `RequestPanel` (`RequestPanel.tsx:972`), `ScratchpadPanel` (`ScratchpadPanel.tsx:268`) and the page-level `WorkspacePage` (`WorkspacePage.tsx:1125`, via RequestPanel). `ResponseBodyView` is imported only by `ResponseViewer.tsx:11`.

#### frontend/src/features/request/components/JsonTreeNode.tsx:129-143 — the tree root component rendered inside the new `Response tree` box

```tsx
export function JsonTreeNode({
  value,
  keyName,
  depth = 0,
  expandToken,
  expandTarget,
  path = '',
  projectId,
  environmentId,
  filterQuery,
  resourceId,
  resourceFieldNames,
  contractMaxDepth = CONTRACT_FIELD_MAX_DEPTH,
  onNavigateToContractField,
}: JsonTreeNodeProps) {
```

#### `ResponseDisplay.tsx` — still `max-h-72` (grep only, not read in full)

```
frontend/src/features/request/components/ResponseDisplay.tsx:97:        <pre className="font-mono text-xs text-foreground bg-muted/30 rounded p-2 overflow-auto max-h-72 whitespace-pre-wrap break-all">
frontend/src/features/request/components/ResponseDisplay.tsx:102:          className="bg-muted/30 rounded p-2 overflow-auto max-h-72"
frontend/src/features/request/components/ResponseDisplay.tsx:110:          <pre className="font-mono text-xs text-foreground bg-muted/30 rounded p-2 overflow-auto max-h-72 whitespace-pre-wrap break-all">
```

#### `WorkspacePage.tsx:838-845` and `:853-860` — the `Drag to resize` titles that could match the e2e `getByTitle` (`execution.spec.ts:115`)

```
frontend/src/pages/WorkspacePage.tsx:842:        title="Drag to resize · Double-click to reset"
frontend/src/pages/WorkspacePage.tsx:857:        title="Drag to resize · Double-click to reset"
```
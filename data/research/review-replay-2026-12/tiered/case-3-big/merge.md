### CHANGE MAP

The change implements U1. It removes the 288px cap (`max-h-72`) from the response body (raw and non-JSON), the tree and the Headers table, and gives those boxes and the `ResponseViewer` success root `flex-1 min-h-0`. It makes the response wrappers in the Run view (`RequestPanel`) and the Scratchpad flex columns, keeping their `overflow-auto`. It adds class-name unit tests (3 body, 1 root), one Playwright height test and docs/status edits. There is no data, API or behaviour change.

**Range warning (both chunks):** `.git/free-agent/U1.progress.md` ticks review-round fixes F1–F4 and says "Committed all fixes in f46c1dd". `f46c1dd` exists but is **not an ancestor of HEAD `6264efe4`**, and the range holds only `6264efe4`. HEAD lacks all four:
- F1: e2e `{ exact: true }` locator and tree-bottom-within-8px check.
- F2: `min-h-24` on the body boxes and Headers wrapper (HEAD has `min-h-0`).
- F3: the endpoints.md sentence moved to §2, line 51 (HEAD has it at §5, line 111).
- F4: a Headers-table test.

The progress file also declares "Differences from the plan: none" and "Found: none", although F2 departs from the plan's `min-h-0`. It has a duplicated "Review round" heading with unticked template text. Its "72 tests pass" and "verify.sh green" claims are unverified. The HEAD commit message says `live UI: pending; review: pending; product: pending`.

Interactions to check:
- Flex chain: `frontend/src/components/response/ResponseViewer.tsx:194` root `flex-1 min-h-0` ↔ wrappers at `frontend/src/features/request/components/RequestPanel.tsx:812` and `ScratchpadPanel.tsx:280`.
- Flex chain: `ResponseViewer.tsx:194` ↔ children at `ResponseBodyView.tsx:120,124,158,160,187` and `ResponseHeadersView.tsx:17`.
- Nested overflow: outer `overflow-auto` at `RequestPanel.tsx:812` / `ScratchpadPanel.tsx:280` ↔ inner scrollers at `ResponseBodyView.tsx:120,160,187` and `ResponseHeadersView.tsx:17`.
- `min-h-0` collapse: rows above the body in `ResponseViewer.tsx:194–332` ↔ `ResponseBodyView.tsx:120,160,187`, with pane floor `MIN_RESPONSE_HEIGHT = 200` (`RequestPanel.tsx:77`, `ScratchpadPanel.tsx:27`).
- Scratchpad sibling: `ScratchpadPanel.tsx:280` wrapper ↔ `RequestJournal` at `ScratchpadPanel.tsx:286` (`frontend/src/components/journal/RequestJournal.tsx:99,118`; its root uses `h-full`, not fully verified).
- Non-filling states: large-body gate `ResponseBodyView.tsx:101`, validation tab `ResponseViewer.tsx:376`, error `:149` and empty `:164` branches ↔ the new fill root at `:194`.
- e2e locator: `e2e/release-gate/execution.spec.ts:115` `getByTitle('Drag to resize')` (substring match) ↔ `RequestPanel.tsx:704`, `ScratchpadPanel.tsx:267`, `frontend/src/pages/WorkspacePage.tsx:842,857` ("Drag to resize · Double-click to reset"). Possible strict-mode violation.
- e2e selectors: `execution.spec.ts:96–137` (`Response tree`, `Response status code`) ↔ `ResponseBodyView.tsx:187`, `ResponseViewer.tsx:199`.
- Consumers: only `RequestPanel.tsx:813` and `ScratchpadPanel.tsx:281` render `ResponseViewer`. No Example tab or workflow dry-run renders it, although the commit message mentions Examples.
- Orphan: `frontend/src/features/request/components/ResponseDisplay.tsx:97,102,110` still `max-h-72`; only its own test imports it.
- Docs: `docs/backlog.md:752` still says "body capped at max-h-72" ↔ `ResponseBodyView.tsx:120`.

Risk flags:
- `ResponseBodyView.tsx:120,124,125,158,160,187`: cap removed, `flex-1 min-h-0`; the body can shrink to padding only when rows above fill the pane.
- `ResponseViewer.tsx:194`: sizing of the whole result root.
- `ResponseHeadersView.tsx:17`: fill depends on the parent being a flex column.
- `RequestPanel.tsx:812`, `ScratchpadPanel.tsx:280`: wrapper keeps `overflow-auto`, so nested scrolling is possible. In the Scratchpad, the journal's space may change.
- `execution.spec.ts:115–131`: non-exact locator, hard-coded drag `y=140`, only asserts height > 288.
- `ResponseViewer.test.tsx:568–569`, `ResponseBodyView.test.tsx:165–200`: class-name proxies, `closest('.flex-col')` selector.

Files:
- `README.md`: Send bullet (~line 332) says body, tree and Headers fill the panel.
- `docs/backlog.md`: line 31 status → "Shipped 2026-11-09".
- `docs/handbook/user-guide/endpoints.md`: line 111 (§5) adds the fill/scroll sentence.
- `docs/product/features.md`: line 23, "Readable responses" updated.
- `docs/product/feedback.md`: line 7, U1 Open → Shipped.
- `docs/product/priorities.md`: line 15, U1 SHIPPED 2026-11-09.
- `docs/stale-screenshots.md`: line 45 adds a row; the image and guide exist.
- `e2e/release-gate/execution.spec.ts`: new test, drag divider up, tree height > 288.
- `ResponseBodyView.test.tsx`: three class-name tests.
- `ResponseBodyView.tsx`: caps → `flex-1 min-h-0`; search row `shrink-0`.
- `ResponseHeadersView.tsx`: wrapper cap → `flex-1 min-h-0`.
- `ResponseViewer.test.tsx`: one root-class test.
- `ResponseViewer.tsx`: root gains `flex-1 min-h-0`.
- `RequestPanel.tsx`: wrapper → `flex-1 min-h-0 overflow-auto flex flex-col`.
- `ScratchpadPanel.tsx`: same wrapper change.

### FILE RISK

- high `frontend/src/components/response/ResponseBodyView.tsx`: core layout, collapse and scroll
- high `frontend/src/components/response/ResponseViewer.tsx`: root of the flex chain
- high `frontend/src/features/request/components/RequestPanel.tsx`: nested overflow
- high `frontend/src/features/request/components/ScratchpadPanel.tsx`: nested overflow, journal sibling
- medium `frontend/src/components/response/ResponseHeadersView.tsx`: sizing depends on parent
- medium `e2e/release-gate/execution.spec.ts`: likely broken locator, weak assertion
- low `frontend/src/components/response/ResponseBodyView.test.tsx`: class-name tests
- low `frontend/src/components/response/ResponseViewer.test.tsx`: class-name test
- low `README.md`: docs
- low `docs/backlog.md`: docs (stale line 752, date)
- low `docs/handbook/user-guide/endpoints.md`: docs placement
- low `docs/product/features.md`: docs
- low `docs/product/feedback.md`: docs
- low `docs/product/priorities.md`: docs
- low `docs/stale-screenshots.md`: docs

### CONTEXT PACK

`ResponseViewer.tsx:132-136`: live region is `sr-only`, takes no flex slot
```tsx
  const liveRegion = (
    <span className="sr-only" aria-live="polite" aria-atomic="true">
      {announcement}
    </span>
  )
```

`ResponseViewer.tsx:149`: error branch root, unchanged
```tsx
        <div className="flex flex-col items-center justify-center py-8 gap-2 text-xs">
```

`ResponseViewer.tsx:164-168`: empty branch, no fill class
```tsx
  if (!response) {
    return (
      <>
        {liveRegion}
        <div className="flex flex-col items-center justify-center gap-3 py-16 text-center">
```

`ResponseViewer.tsx:191-194`: changed root
```tsx
  return (
    <>
      {liveRegion}
      <div className="flex flex-col gap-2 p-2 flex-1 min-h-0">
```

`ResponseViewer.tsx:332-347`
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

`ResponseViewer.tsx:376-381`: root closes after the validation tab, which has no `flex-1`
```tsx
          <ContractChecklist entries={checklist} />
        </div>
      )}
      </div>
    </>
  )
}
```

`ResponseBodyView.tsx:101-115`: large-body gate, unchanged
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
```

`ResponseBodyView.tsx:117-124`
```tsx
  return (
    <>
      {bodyMode === 'raw' || !body ? (
        <pre className="font-mono text-xs text-foreground bg-muted/30 rounded p-2 overflow-auto flex-1 min-h-0 whitespace-pre-wrap break-words">
          {!body ? '(empty response)' : parsed?.ok ? renderHighlightedJson(body) : body}
        </pre>
      ) : parsed && parsed.ok ? (
        <div className="flex flex-col gap-1 flex-1 min-h-0">
```

`ResponseBodyView.tsx:157-166`
```tsx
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

`ResponseHeadersView.tsx:7-17`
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

`RequestPanel.tsx:704-716`: divider and response pane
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

`RequestPanel.tsx:811-819`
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
```

`ScratchpadPanel.tsx:270-287`
```tsx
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

`RequestJournal.tsx:99-100` and `:118`
```tsx
      <div className="flex flex-col h-full">
        <div className="flex items-center px-3 py-2 border-b border-border shrink-0">
```
```tsx
        <div className="flex-1 overflow-y-auto">
```

### RULE FINDINGS

| # | Rule ID | File:line | Quoted code | What the rule requires | Suggested severity |
|---|---|---|---|---|---|
| 1 | DOC-04 | `.git/free-agent/U1.progress.md:53-54` | `F2 … from min-h-0 to min-h-24` | Completion claims must match code. HEAD has `min-h-0`; `f46c1dd` is not in HEAD. | Important |
| 2 | DOC-04 | `.git/free-agent/U1.progress.md:57-58` | `F4 … Headers table wrapper has flex-1 min-h-24` | Claimed test is absent. | Important |
| 3 | DOC-04 | `.git/free-agent/U1.progress.md:51-52` | `F1. e2e test: getByTitle('Drag to resize') matches 2 elements` | Fix is not in range: `execution.spec.ts:115` non-exact, `:131` `toBeGreaterThan(288)`. | Important |
| 4 | CLAUDE.md §4 UI CHECK | commit `6264efe4` message | `live UI: pending` | User-visible change is walked in the live app before commit. | Important |
| 5 | DOC-02 | `docs/backlog.md:752` | `body capped at max-h-72; search Pretty-only.` | Claims made false must be corrected. | Important |
| 6 | DOC-01 | `docs/backlog.md:31` | `**Status:** Shipped 2026-11-09.` | Status must be true: 2026-11-09 is the found date, not the ship date, and the brief's height proof (body = area minus header rows) is not in HEAD. | Important |
| 7 | DOC-01 (date) | `docs/product/priorities.md:15`, `docs/product/feedback.md:7` | `SHIPPED 2026-11-09` | Same date issue. | Suggestion |
| 8 | DOC-01 (placement) | `docs/handbook/user-guide/endpoints.md:111` | `The body, the tree and the Headers table fill all the room…` | Belongs with the Run-view divider text in §2 (line 51). | Suggestion |
| 9 | TST coverage (5-state) | `ResponseBodyView.tsx:120` | `{!body ? '(empty response)' …` | Empty state of the changed `pre` is untested. | Suggestion |
| 10 | TST-06 / `testing.md:47` | `ResponseViewer.test.tsx:568-569` | `expect(root).toHaveClass('flex-1')` | Assert the mechanism; do not test styling minutiae. | Suggestion |
| 11 | CLAUDE.md §10 | commit `6264efe4` message | `review: pending; product: pending` | A verdict or `n/a — <reason>` is required. | Suggestion |

OPUS_FILES: frontend/src/components/response/ResponseBodyView.tsx, frontend/src/components/response/ResponseViewer.tsx, frontend/src/features/request/components/RequestPanel.tsx, frontend/src/features/request/components/ScratchpadPanel.tsx, frontend/src/components/response/ResponseHeadersView.tsx, e2e/release-gate/execution.spec.ts
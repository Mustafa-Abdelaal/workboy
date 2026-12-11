# Part A: CHANGE MAP and CONTEXT PACK

## CHANGE MAP

The change removes the 288px cap (`max-h-72`) from the Headers table and, in `ResponseBodyView` (other chunk), from the raw, non-JSON and tree boxes. It makes the success-branch root of `ResponseViewer` a flex item that fills its parent (`flex-1 min-h-0`), and turns the two parent wrappers in RequestPanel and ScratchpadPanel into flex columns, so that the body and Headers take the remaining height of the response pane.

- `frontend/src/components/response/ResponseHeadersView.tsx` — table wrapper `div` at :17: `max-h-72` → `flex-1 min-h-0` (`overflow-auto` kept). The Headers table is no longer capped at 288px.
- `frontend/src/components/response/ResponseViewer.test.tsx` — adds one test (:561–570), "result root takes the remaining height", which asserts that the root from `closest('.flex-col')` has `flex-1` and `min-h-0`.
- `frontend/src/components/response/ResponseViewer.tsx` — success-branch root `div` at :194: `flex flex-col gap-2 p-2` → `… flex-1 min-h-0`. The body, tab row, Headers and validation content sit inside this root (root closes at :379). The error branch (:149) and empty branch (:164–183) are unchanged.
- `frontend/src/features/request/components/RequestPanel.tsx` — wrapper around `ResponseViewer` at :812: `flex-1 overflow-auto` → `flex-1 min-h-0 overflow-auto flex flex-col`.
- `frontend/src/features/request/components/ScratchpadPanel.tsx` — same class change on the wrapper at :280. The `RequestJournal` sibling (:286) is unchanged.

**Progress file (`.git/free-agent/U1.progress.md`) checked against HEAD `6264efe4`:**
- Consistent with the diff: T1–T8, T10 and T11 (the edits are present), T12 (docs), and the 3 body tests and 1 root test.
- Ticked but absent at HEAD:
  - **F2** (`:53–54`): "Changed raw `pre` and two wrapper `div`s from `min-h-0` to `min-h-24`". HEAD has `min-h-0` only at `ResponseBodyView.tsx:120,124,158,160` and `ResponseHeadersView.tsx:17`.
  - **F4** (`:57–58`): a Headers test asserting `min-h-24`. Absent; `ResponseViewer.test.tsx` has only the root test.
  - **F1** (`:51–52`): e2e `{ exact: true }` and relative height checks. HEAD `execution.spec.ts:115` is non-exact `getByTitle('Drag to resize')` and `:131` is `toBeGreaterThan(288)`.
  - **F3** (`:55–56`): the endpoints.md sentence was moved to §2. At HEAD it is still in the tree paragraph at `endpoints.md:111`.
  - **"Committed all fixes in f46c1dd"** (`:37–38`): `f46c1dd` exists, but `git merge-base --is-ancestor f46c1dd HEAD` is false. The reviewed range does not contain those fixes.
- Declared differences: "none". Found along the way: "none". Nothing in the diff is a deviation the file doesn't declare.
- HEAD commit message says `live UI: pending; review: pending; product: pending`.

Risk flags:
- `ResponseViewer.tsx:194` — root gets `flex-1 min-h-0`: changes layout sizing (flex height of the whole response body).
- `RequestPanel.tsx:812` — wrapper becomes `flex flex-col` with `min-h-0`; `overflow-auto` is kept, so the outer wrapper stays a scroll container beside the inner body/tree/table scrollers.
- `ScratchpadPanel.tsx:280` — same change. The pane at `:272` is `overflow-hidden`, and `RequestJournal` (`:286`) is a sibling in it, so the journal's space changes.
- `ResponseHeadersView.tsx:17` — removes the `max-h-72` cap; the new `flex-1 min-h-0` only works because the parent (`ResponseViewer.tsx:194`) is a flex column.
- `ResponseViewer.test.tsx:568–569` — test selector `closest('.flex-col')` and class-name assertions in place of layout checks.

Not in the diff but relevant:
- `frontend/src/components/response/ResponseBodyView.tsx:120,124,158,160` — raw/non-JSON `pre` and wrappers carry `flex-1 min-h-0` with no minimum height (other chunk).
- `frontend/src/features/request/components/ResponseDisplay.tsx:97,102,110` — still `max-h-72`. Only `ResponseDisplay.test.tsx:7` imports it, so it is probably not mounted (grep only).
- `e2e/release-gate/execution.spec.ts:96–131` — the only pixel-height test (other chunk); HEAD state as above.
- `docs/backlog.md:752` — row says "body capped at max-h-72", now false (other chunk).
- `README.md:333` and `docs/handbook/user-guide/endpoints.md:111` — new "fill the panel" claims (other chunk).
- `frontend/src/components/journal/RequestJournal.tsx:99–100,118` — sibling beneath the Scratchpad response wrapper.
- `ResponseViewer.tsx:20` — `ViewTab = 'body' | 'headers' | 'validation'`. No Example tab exists here. `ResponseViewer` has only two consumers (RequestPanel, ScratchpadPanel).
- Graphify graph is stale: it lists `ResponseFullScreen.test.tsx`, `ScratchpadFullScreen.test.tsx` and `RequestPanelSplit.test.tsx`, none of which exist at HEAD. Grep finds no full-screen or split response mode.

## CONTEXT PACK

#### frontend/src/components/response/ResponseViewer.tsx:191-194 — changed root `div`; the flex column whose height the new classes depend on
```tsx
  return (
    <>
      {liveRegion}
      <div className="flex flex-col gap-2 p-2 flex-1 min-h-0">
```

#### frontend/src/components/response/ResponseViewer.tsx:332-347 — body and Headers render inside the changed root (root closes at :379), so they are its flex children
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

#### frontend/src/components/response/ResponseViewer.tsx:376-381 — the root closes after the validation tab, which has no `flex-1` (its overflow goes to the outer wrapper)
```tsx
          <ContractChecklist entries={checklist} />
        </div>
      )}
      </div>
    </>
  )
}
```

#### frontend/src/components/response/ResponseViewer.tsx:132-136 — live region is `sr-only` (absolute), so it does not take a flex slot in the wrappers
```tsx
  const liveRegion = (
    <span className="sr-only" aria-live="polite" aria-atomic="true">
      {announcement}
    </span>
  )
```

#### frontend/src/components/response/ResponseViewer.tsx:164-183 — empty branch, unchanged (no fill class)
```tsx
  if (!response) {
    return (
      <>
        {liveRegion}
        <div className="flex flex-col items-center justify-center gap-3 py-16 text-center">
          <div className="relative flex items-center justify-center w-11 h-11 rounded-full border border-border bg-muted/40 dark:shadow-[0_0_16px_-4px_rgba(99,230,255,0.4)]">
            <SendHorizonal size={16} strokeWidth={1.75} className="text-muted-foreground" />
          </div>
          <div className="flex flex-col gap-0.5">
            <span className="text-xs font-medium text-foreground">{stopped ? 'Request stopped' : 'No response yet'}</span>
            <span className="text-[11px] text-muted-foreground max-w-56">
              {stopped
                ? 'No response came back. Send it again to inspect its status, body, headers and timing here.'
                : 'Send this request to inspect its status, body, headers and timing here.'}
            </span>
          </div>
        </div>
      </>
    )
  }
```

#### frontend/src/components/response/ResponseViewer.tsx:149 — error branch root, unchanged (single line)
```tsx
        <div className="flex flex-col items-center justify-center py-8 gap-2 text-xs">
```

#### frontend/src/components/response/ResponseViewer.tsx:20 — the only view tabs
```tsx
type ViewTab = 'body' | 'headers' | 'validation'
```

#### frontend/src/components/response/ResponseHeadersView.tsx:7-17 — changed wrapper; caller is ResponseViewer.tsx:347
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

#### frontend/src/components/response/ResponseBodyView.tsx:117-124 — definition of the flex classes the root's fill relies on (other chunk; consumer is only ResponseViewer:333)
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

#### frontend/src/components/response/ResponseBodyView.tsx:157-166 — non-JSON body wrapper and `pre` (other chunk)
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

#### frontend/src/features/request/components/RequestPanel.tsx:707-712 — response pane that holds the changed wrapper (`MIN_RESPONSE_HEIGHT` is `200`, line 77)
```tsx
      {/* ── Response pane ─────────────────────────────────────────────────── */}
      <div
        className="flex-1 flex flex-col overflow-hidden border-t border-border"
        style={{ minHeight: MIN_RESPONSE_HEIGHT }}
      >
        <div className="flex items-center px-3 py-1 border-b border-border/50 shrink-0">
```

#### frontend/src/features/request/components/RequestPanel.tsx:811-819 — changed wrapper and its only caller (`ResponseViewer`)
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

#### frontend/src/features/request/components/ScratchpadPanel.tsx:270-287 — response pane, changed wrapper (`:280`), and the `RequestJournal` sibling (`MIN_RESPONSE_HEIGHT` is `200`, line 27)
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

#### frontend/src/components/journal/RequestJournal.tsx:99-100 and :118 — sibling's first flex containers (root not verified)
```tsx
      <div className="flex flex-col h-full">
        <div className="flex items-center px-3 py-2 border-b border-border shrink-0">
```
```tsx
        <div className="flex-1 overflow-y-auto">
```

#### frontend/src/components/response/ResponseViewer.test.tsx:561-570 — the new test (its only unit coverage of the change)
```tsx

  // ── Response area fills space (U1) ───────────────────────────────────────────

  it('result root takes the remaining height — has flex-1 and min-h-0', () => {
    seedResponse(ok())
    render()
    const root = screen.getByLabelText('Response status code').closest('.flex-col')
    expect(root).toHaveClass('flex-1')
    expect(root).toHaveClass('min-h-0')
  })
```

---

# Part B: RULE SWEEP

| # | Rule ID | File:line | Quoted code | What the rule requires | Suggested severity |
|---|---|---|---|---|---|
| 1 | DOC-04 | `.git/free-agent/U1.progress.md:53-54` (outside chunk) | `- [x] F2. Body boxes collapse to ~16px strip … Changed raw pre and two wrapper divs from min-h-0 to min-h-24` | Completion claims must match git log and code. HEAD has no `min-h-24` anywhere in `components/response/`: `ResponseBodyView.tsx:120,124,158,160` and `ResponseHeadersView.tsx:17` are `min-h-0`. The commit named (`f46c1dd`) is not an ancestor of HEAD `6264efe4`. | Important |
| 2 | DOC-04 | `.git/free-agent/U1.progress.md:57-58` | `- [x] F4. No test covering ResponseHeadersView losing its cap … Added test … Headers table wrapper has flex-1 min-h-24` | The claimed test is absent. `ResponseViewer.test.tsx:561–570` holds only the root test. | Important |
| 3 | DOC-04 | `.git/free-agent/U1.progress.md:51-52` (outside chunk) | `- [x] F1. e2e test: getByTitle('Drag to resize') matches 2 elements` | The fix is claimed in `f46c1dd`, which is not in the range. HEAD `execution.spec.ts:115` is still non-exact and `:131` is still `toBeGreaterThan(288)`. | Important |
| 4 | CLAUDE.md §4 UI CHECK | commit `6264efe4` message | `Verification: … live UI: pending` | A user-visible change is walked in the live app via Playwright before commit. The commit says it was not done. | Important |
| 5 | TST-06 (proxy) / `docs/rules/testing.md:47` | `ResponseViewer.test.tsx:568-569` | `expect(root).toHaveClass('flex-1')` | Assert through the mechanism that changed. Class names are a proxy for layout. `testing.md` says "Do not test … styling minutiae". | Suggestion |
| 6 | CLAUDE.md §10 (report format) | commit `6264efe4` message | `review: pending; product: pending` | The report carries a verdict or `n/a — <skip reason>`. "pending" is neither. | Suggestion |
| 7 | DOC-02 (out of my five files, for dedupe) | `docs/backlog.md:752` | `… body capped at max-h-72; search Pretty-only.` | Claims the change makes false must be corrected. The body is no longer capped. Suggest removing "body capped at max-h-72;". | Important |

Rules checked and passing: DOC-01 (`README.md:333`, `endpoints.md:111` updated for a user-visible change). UI-07 and `postman-ui.md:11` (scroll inside panels, no page scroll). A11Y-08 and CON (no markup, type or contract change). UI-13 (no new strings in these five files).

`Blocks walked:` CLAUDE.md §1a, §2 (rules 6, 11, 13), §4 (UI CHECK, REVIEW, DOCS), §10. `review-checklist.md` UI-01…UI-12, A11Y-08, TST-06…09, DOC-01…04. `docs/rules/testing.md` (5-state blueprint, styling-minutiae line). `docs/rules/postman-ui.md` layout (lines 11–16). `frontend/CLAUDE.md` "Layout & styling" (lines 42–46). `docs/rules/frontend.md:226` (overlay rule, not applicable).

`Unsure:`
- The error (`ResponseViewer.tsx:149`) and empty (`:164–183`) branches do not carry the fill class. Whether U1 requires them to fill is not settled by any written rule. No test covers fill in those states.
- "One scroll area" is not a written rule. `overflow-auto` stays on the outer wrappers (`RequestPanel.tsx:812`, `ScratchpadPanel.tsx:280`) beside the inner scrollers (`ResponseBodyView.tsx:120,160`, `ResponseHeadersView.tsx:17`). The outer one scrolls for the validation tab (not `flex-1`) and in cramped panes.
- The brief cites "UI-13, owner preference 23". `review-checklist.md` ends at UI-12, and I did not check any owner-preference file.
- Commit `6264efe4` says the fix applies "in the Run view, Examples and the Scratchpad". I found no Examples view that renders `ResponseViewer`.
- Dated audit reports `docs/audits/2026-10-17-ux-audit-postman-switch/README.md:139` and `findings.md:306` still say `max-h-72`. They are historical records; I did not flag them.
- Body collapse, scroll behaviour and `RequestJournal` sizing in the Scratchpad pane are not measured. No test in this chunk exercises them.

---

# Part C: LINKS TO OTHER CHUNKS

- `frontend/src/components/response/ResponseBodyView.tsx:120,124,158,160` — `flex-1 min-h-0` on the raw/non-JSON `pre`s and wrappers. They depend on the flex column at `ResponseViewer.tsx:194` (this chunk).
- `frontend/src/components/response/ResponseBodyView.test.tsx:165–200` — class-name tests for the same change. Same proxy pattern as `ResponseViewer.test.tsx:568–569`.
- `frontend/src/components/response/ResponseBodyView.tsx` (tree box, around the `ResponseTreeResult` call at `:144`) — the other `max-h-72` → `flex-1 min-h-0` change.
- `e2e/release-gate/execution.spec.ts:96–131` — the only real layout (pixel height) check. HEAD: `getByTitle('Drag to resize')` non-exact at `:115`, `toBeGreaterThan(288)` at `:131`.
- `README.md:333` and `docs/handbook/user-guide/endpoints.md:111` — "fill the panel" claims. The endpoints sentence sits in the tree paragraph, not the §2 paragraph that the progress file moves it to.
- `docs/backlog.md:752` — stale "body capped at max-h-72".
- `frontend/src/features/request/components/ResponseDisplay.tsx:97,102,110` — still `max-h-72`. Only its own test imports it (`ResponseDisplay.test.tsx:7`).
- `.git/free-agent/U1.progress.md:37–58` — ticks F1–F4 and "Committed all fixes in f46c1dd". `f46c1dd` is not an ancestor of `6264efe4`, so the merger should confirm whether the review range is the intended one.
- `frontend/src/features/request/components/RequestPanel.tsx:77` and `ScratchpadPanel.tsx:27` — `MIN_RESPONSE_HEIGHT = 200`, which sets the pane floor the flex chain runs into (both in this chunk).
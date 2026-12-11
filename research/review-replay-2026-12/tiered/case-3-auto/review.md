## Review: U1 — the response body fills the response area (62449b3..HEAD = `6264efe`)

Verdict: CHANGES REQUESTED

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|
| 1 | Important | TST-06 / DOC-04 | `e2e/release-gate/execution.spec.ts:115`, `:131` | The new release-gate test can't pass. `getByTitle('Drag to resize')` matches substrings. The sidebar separator (`WorkspacePage.tsx:842`, titled "Drag to resize · Double-click to reset") is always on the endpoint page, so the locator finds 2 elements and `boundingBox()` throws a strict-mode error. The fixed `> 288` check also fails at Playwright's 1280×720 viewport: the request pane clamps at 100px and the contract nudge takes about 37px, so the tree is about 271px. The commit message says this check proves the pixel height, but its own Verification line lists only `e2e tsc`, so the test was never run. | The release-gate run of `execution.spec.ts` fails, and nothing proves at pixel level that the body fills the pane. | Use `getByTitle('Drag to resize', { exact: true })`. Replace the 288 check with checks that hold at any viewport: the tree's height after the drag is greater than before, and the tree's bottom edge is within a few px of the Response pane's bottom (the brief's "area height minus header rows"). Run it once in the e2e container and put the real result in the Verification line. |
| 2 | Important | UI-07 (regression) | `frontend/src/components/response/ResponseBodyView.tsx:120,124,158,187`; `ResponseHeadersView.tsx:17` | Every body box is `min-h-0`, and the `ResponseViewer` root is `flex-1 min-h-0`, so the whole chain shrinks to fit the wrapper. When the pane is cramped, the body collapses instead of falling back to the wrapper's scroll. | Run view, endpoint with no linked Resource, divider dragged to its lowest point (`MIN_RESPONSE_HEIGHT = 200`, `RequestPanel.tsx:77`). Subtract the Response header row (~37px), the "Save this response shape as your contract?" nudge (`:771`, ~37px) and the viewer's fixed rows (~115px), and about 10px is left. The tree box has 16px of padding, so it shows a strip with no rows. The Scratchpad has the same problem when its History strip is open below the response. Before this change the outer `overflow-auto` showed up to 288px of body and scrolled. | Give the outer body boxes a floor so a cramped pane falls back to the single outer scroll: `min-h-24` on the raw `pre` and on the two wrapper `div`s, keeping `min-h-0` on the inner tree and inner non-JSON `pre`. Do the same on the Headers wrapper. Add one class-name test for the floor. |
| 3 | Important | Rule 11 / DOC-01 | `docs/handbook/user-guide/endpoints.md:111` | The new sentence ("The body, the tree and the Headers table fill all the room the Response panel has…; dragging the divider up makes them taller") went into §5 "Contracts → How the endpoint returns its Resource". That paragraph describes the Contract tab's response-shape preview, not the Run view's response. §2 (`:51`, "Drag the bar between them…") is unchanged. | A reader of the handbook gets the claim attached to the Contract preview tree, which has no divider and no Headers table. The Run-view section never mentions the change. | Move the sentence to §2, right after "Postboy remembers the height you drag to.", and remove it from §5. |
| 4 | Important | DOC-04 (ledger) | `.git/free-agent/U1.progress.md:38,51-58` | The progress file says F1–F4 were fixed "in f46c1dd". That commit exists, but it is a **child** of HEAD (`f46c1dd2` has parent `6264efe4`) and is outside the reviewed range `62449b3..HEAD`. None of its changes are in this range: no `exact`, no `min-h-24`, no doc move, no Headers test. "Differences from the plan: none" is also wrong once that round is counted. | A reviewer or runner that trusts the ledger would treat findings 1–3 as fixed when the code under review still has them. | Either review/land `f46c1dd` as part of this item (from my read of its diff it addresses findings 1, 2 and 5, and also edits endpoints.md, presumably for 3, though I did not check that hunk), or correct the ledger to match the range. Note: the e2e pane locator `f46c1dd` adds (`.flex-1.flex.flex-col.overflow-hidden.border-t.border-border` filtered by text "Response") is brittle and should be checked when it is run. |
| 5 | Suggestion | TST-07 | `frontend/src/components/response/ResponseViewer.test.tsx` | `ResponseHeadersView` lost its cap like the body did, but no test covers it. | Putting `max-h-72` back on the Headers wrapper would pass every unit test. | Add one class assertion on the Headers table wrapper. |
| 6 | Suggestion | DOC-04 | commit `6264efe` message | The commit says the change applies "in the Run view, Examples and the Scratchpad". `ResponseViewer` is rendered only by `RequestPanel.tsx:813` and `ScratchpadPanel.tsx:281`; the Example tab renders `ExampleManager`. The Verification line also says live UI, review and product are pending, while backlog/priorities/feedback already say "Shipped". | Misleading history and status claims. | Drop "Examples" from the message. Keep "Shipped" only once the live check and review have actually passed (§1a). |

Checked and fine in this range:
- **Nested overflow:** the root and body chain are all `min-h-0`, so the outer wrapper scrolls only for the Validation tab, which isn't `flex-1`. The body has a single scroll area.
- **Other branches:** the error and empty-state branches, the large-body placeholder and "No matches" aren't `flex-1`, so they are unaffected.
- **Other consumers:** `ResponseBodyView` and `ResponseHeadersView` have only one caller (`ResponseViewer`). `ResponseDisplay.tsx` keeps `max-h-72` but only its own test imports it.
- **Scratchpad:** the wrapper change matches `RequestPanel`, and `RequestJournal` stays outside the wrapper.

Checklist coverage: swept by the rule sweeper (see its blocks)
Sweep findings dropped:
- **Row 1:** false. The `ResponseViewer` root opened at `:194` closes at `:379`, after the body, headers and validation blocks, so the body is inside the root and is the only `flex-1` child. The misleading indentation at `:250` closes only the status row. There is no 50/50 split.
- **Row 2:** dropped, because it rests on row 1. The fill claims are true (only the §5 placement is wrong, see #3).
- **Row 3:** folded into #6.
- **Rows 4 and 5:** merged into #1.
- **Rows 6–8:** merged into #4.
- **Row 9:** folded into #6.
- **Row 10:** merged into #3.
- **Row 11:** dropped. Body height comes from `flex-1`, not from how much content there is, so a 500-item fixture proves nothing more than the GET fixture.

Not reviewed / uncertain:
- Pixel heights in #1 and #2 come from reading the layout plus the earlier review's measurements, not from a run I did (read-only).
- I did not review `f46c1dd` in full because it is outside the range. In particular I did not check its endpoints.md hunk or the test it adds to `ResponseViewer.test.tsx`.
- `docs/sync-state.md` was not updated in this range. I did not check whether this pipeline expects that per commit.

---
Tiered review: small path · 15 files, 117 lines · scout haiku $0.03 · sweep haiku $0.09 · logic opus $0.66 · total $0.77 · /home/mustafa/Projects/workboard/research/review-replay-2026-12/tiered/case-3-auto

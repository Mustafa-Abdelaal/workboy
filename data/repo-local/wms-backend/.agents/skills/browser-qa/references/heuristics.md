# Coverage heuristics

Every dimension below gets at least one charter or an explicit `N/A — <reason>`. The probes under each are
starting points; the risk the feature actually carries decides how deep you go.

## 1. Claims

- Every acceptance criterion in the spec / issue / PR description, exactly as written.
- Then the claim's edges: the criterion says "a user can cancel an order" — can they cancel one that is
  already picked? Already cancelled? Someone else's?
- Anything the spec is silent on that a user will obviously hit is a **Question** finding, not a pass.

## 2. Input

For every field the feature adds or changes:

- Empty, whitespace only, leading/trailing spaces, one character, the maximum length, one over it.
- Numbers: `0`, negative, decimals where only whole units make sense (and the reverse), very large values,
  `1e5`, pasted values with commas or Arabic-Indic digits (`١٢٣`).
- Text: Arabic, mixed Arabic/English, emoji, `<script>`, quotes and apostrophes, a very long word with no
  spaces.
- Dates: today, past, far future, expiry before manufacture, end before start, leap day.
- Duplicates: the same code/name/barcode twice, differing only in case or spaces.
- Uploads: wrong type, over the size cap, an empty file, a file with an Arabic filename.
- Selects and searches: no results, one result, many results, a choice that has since been deleted or
  deactivated.
- Barcode scanning (`useBarcodeScanCapture`): type the code fast and press Enter like a scanner, scan an
  unknown code, scan the same code twice.

Check every validation message: it names the field in words the user knows (not `items.0.quantity`), sits
next to the field, keeps the rest of the user's input, and is in Arabic when the UI is Arabic.

## 3. State and workflow

- Draw the state machine the feature implies; run every legal transition and try the illegal ones (from
  the UI and by opening the action's URL directly).
- Act on a record in the wrong state: edit a confirmed document, confirm twice, delete something
  referenced elsewhere.
- **Double submit**: double-click every save/confirm/post button; press Enter twice in a form.
- **Two tabs**: open the same record twice, change it in one, then act in the other (stale data, lost
  update, over-allocation of stock).
- Refresh mid-flow, browser Back after submit, reopen a wizard step by URL.
- Interrupt: cancel half-way, close a modal with unsaved changes, navigate away.

## 4. Permissions

- As the limited user: menu entry visible only if permitted; direct URL to each page and action gives a
  403 page, not a crash or a blank screen; buttons for unpermitted actions are hidden, not just disabled
  without explanation.
- As a user who can see but not change: the read-only experience still makes sense.
- Data scoping: records from another warehouse/branch/customer the user should not see stay hidden in
  lists, searches, exports and prints.

## 5. Data truth

- After every write, the database row matches what was typed and what the screen now shows.
- Money and quantities: totals, tax, discounts, rounding (two decimals, piastres), unit conversions.
- Stock: on-hand, reserved and available move by exactly the right amount, on the right lot/slot; reversal
  restores them exactly.
- Side records: stock ledger / movements, status history, audit trail, notifications are written once — not
  zero times, not twice.
- Lists, dashboards and reports that aggregate the changed data show the new numbers.

## 6. Lists and navigation

- Search, every filter, sort on every sortable column, pagination, the filter **Reset** button.
- Filters and page survive a refresh and the Back button (state in the URL).
- Empty state with no data, and with filters that match nothing — it says which.
- Sidebar entry exists, is in the right group, is found by the sidebar search, and highlights when active.
- Breadcrumbs and page titles are right; every "Cancel"/"Back" lands somewhere sensible.

## 7. Presentation and UX

Judge as the person who uses it eight hours a day:

- Consistent with sibling screens: Metronic card/toolbar layout, button styles and order, `ki-duotone`
  icons, table look, badge colours for statuses, date and number formats.
- Feedback for every action: a success toast, a visible loading/disabled state while saving, a clear
  error on failure. Silence after a click is a defect.
- Destructive or irreversible actions ask for confirmation and say what will happen.
- Labels and copy: plain words, no raw keys (`messages.foo_bar`), no developer jargon, no truncated text,
  consistent terminology with the rest of the app.
- Hierarchy: the main action is obvious, the important number is prominent, nothing important hides below
  the fold or in a tooltip.
- Long values (product names, notes, many lines) do not break the layout.
- Widths: 1440px desktop, 1024px (tablet on a warehouse trolley), 390px phone if the screen is used on
  the floor.
- Keyboard: Tab order follows the form, Enter submits where expected, focus lands on the first field and
  on the first error.

## 8. Arabic and RTL

- Switch to Arabic (locale switch in the header). Every new string is translated; nothing falls back to
  English or shows a key.
- Layout mirrors correctly: icons, chevrons, alignment of numbers, table column order, modals, toasts.
- Mixed-direction values (Arabic product name with an English batch code) render readably.
- Printouts and exports in Arabic.

## 9. Printouts and documents

For any print, PDF or export the feature adds or changes:

- Opens fresh each time (the link goes through `freshUrl` / `freshLink`; changing the record then
  reprinting shows the change, not a cached copy).
- Every page carries the record id at the top (`#1532`) and `n/N` at the bottom (see "Page marks" in
  `CLAUDE.md`).
- Content matches the record, totals match the screen, page breaks do not split a row, Arabic renders.

## 10. Robustness and side effects

- Console: no errors or React warnings introduced by the feature.
- Network: no 4xx/5xx except the expected 403/422; no request repeated in a loop; no huge payloads.
- `storage/logs/laravel.log`: no new errors or warnings during your session.
- Horizon: queued jobs for the feature run and succeed; failures retry or surface to the user.
- Real-time (Reverb): a second tab/user sees the update without refreshing, where the feature promises it.
- Mail (Mailpit at `http://localhost:8025`): emails arrive once, with correct content and language.
- Speed: a page or action that takes noticeably longer than its siblings is a finding; use the
  `debug-using-debugbar` skill to name the cause (N+1, slow query).

## 11. Regression

- The neighbouring screens from step 1 still load and their main flow still works.
- Records created before this branch (existing data, older statuses, nulls in new columns) still display
  and act correctly.

## Review: SAKUGA-FX-a3b — Anime effects switch (avatar menu + Search everywhere)

Verdict: CHANGES REQUESTED

I reviewed `fa1bd925`, the commit that landed on `free/20261125-1011` (parent `a18dbf83`). `1bf89774` is the first-round commit, and no branch contains it any more. `fa1bd925` holds the round-2 fixes F1 and F2.

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|
| 1 | Important | A11Y-08 | `frontend/src/components/workspace/TopBar.tsx:538` | The new Beta tag uses `text-[9px]`. A11Y-08 says UI text must be at least 10px and names `text-[9px]` as the pattern to catch. | Every user who opens the avatar menu sees a 9px uppercase muted label. This is the size audit `42c9e53` removed. | Change it to `text-[10px]`, keeping `leading-3`. |

Checklist coverage: swept by the rule sweeper (see its blocks). Violations: A11Y-08.
Sweep findings dropped: Row 1 (A11Y-07/UI-14) is fixed in `fa1bd925`. An sr-only span is wired through `aria-describedby` (`TopBar.tsx:524-527`). Base UI items keep `focusableWhenDisabled: true`, so keyboard users can still reach the reason. The test asserts `toHaveAccessibleDescription` for both texts. Row 2 (docs) is fixed in `fa1bd925`: README.md:313, endpoints.md:27 and visual-guide-endpoints-and-contract.md:97 all say "(not under reduced motion)". Row 3 is kept and raised to Important (above).

Checked and correct:
- **Menu stays open on click.** Base UI's `MenuCheckboxItem` defaults to `closeOnClick = false`.
- **Checkbox semantics.** The item has `role="menuitemcheckbox"` and `aria-checked` from Base UI. Under reduced motion the shown state is `checked && !prefersReducedMotion`, and the stored flag is left alone.
- **Turning it off.** It calls `stopEffects()` in both the menu and the palette.
- **Palette routing.** `'toggle-anime-effects'` has its own `else if` at `CommandPalette.tsx:272`, before the catch-all `setIsCreatingProject` at :322. The command is inserted only when reduced motion is off. `GlobalSearchResults` defaults to `BASE_ACTIONS`, so it never shows the command without the palette's filter.
- **Wording.** The hover text matches docs/backlog.md:1709 word for word.
- **matchMedia stubs.** Each stub has `addEventListener`/`removeEventListener`, and `vi.unstubAllGlobals` runs in `afterEach`. Without a stub, the hook returns false because jsdom has no `matchMedia`. The palette has no debounce, so the reduced-motion "absent" check is not vacuous: the first half of that test proves the row appears without the stub.
- **Runner flags.**
  - (1) All 14 boxes are ticked in the current progress file. The runner most likely read it before the run resumed. Some task lines are cut off, which is cosmetic only.
  - (2) The three extra docs are declared differences, and each change is needed and true.
  - (3) There is no `RESULT:` line, only a ticked box with `result: d5a24034`. This is a process gap, not a code issue.
  - (4) The plan was started from `a18dbf83` (a2's commit) and still holds. `store.ts` and `lib/sakuga/**` are untouched.

Not reviewed / uncertain:
- The fixed id `anime-effects-description` is safe while only TopBar renders it. I did not check whether `acd9723e` (Profile/Admin headers, outside this item) reuses the id on a page that also renders TopBar.
- I could not settle whether ARIA's required-children rule accepts the bare `<div title>` and the sr-only span inside `role="menu"`.
- I did not measure the Beta tag's contrast.

Rule candidates:
- none

---
Tiered review: small path · 14 files, 285 lines · scout haiku $0.20 · sweep haiku $0.10 · logic opus $0.82 · total $1.11 · /home/mustafa/Projects/workboard/research/review-replay-2026-12/tiered/case-8-auto

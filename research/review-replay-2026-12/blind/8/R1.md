## Review: SAKUGA-FX-a3b, the "Anime effects" switch (commit 1bf89774)

Verdict: **CHANGES REQUESTED** (one Important finding, small fix)

| # | Severity | Rule | File:line | Problem | Fix |
|---|---|---|---|---|---|
| 1 | Important | A11Y-07, UI-14 | frontend/src/components/workspace/TopBar.tsx:519-538 | Both hover texts sit only in a `title` on the wrapper `<div>`, which can't take focus. Under reduced motion, Base UI still lets the keyboard focus the disabled item (`focusableWhenDisabled: true` in `menu/item/useMenuItem.js`, so it gets `aria-disabled`). A keyboard or screen-reader user lands on a dimmed "Anime effects Beta, checkbox, not checked" and never hears why it is unavailable. The enabled explanation is lost to assistive tech too. The neighbouring items carry `title` on the item itself, so they keep their description. | Keep the wrapper `title` for mouse users. Add a visually hidden span with an id inside the wrapper but outside the item, holding the same string, and point the item at it with `aria-describedby`. Add a test: `expect(item).toHaveAccessibleDescription(REDUCED_MOTION_TOOLTIP)`, plus the enabled text in the first test. |
| 2 | Suggestion | DOC (Rule 11) | README.md:313, docs/handbook/user-guide/endpoints.md:27, visual-guide-endpoints-and-contract.md:97 | These lists name "Toggle anime effects" as always present, but the palette leaves it out under reduced motion. Nearby items with conditions say so (for example "Export appears only when a project is selected"). | Add "(not under reduced motion)" in README and endpoints.md. |
| 3 | Suggestion | UI-14 (says the truth), for the product review | TopBar.tsx:523 | The settled hover text promises effects on "Workflow runs", but Workflow effects are a later slice, so today the text is not yet true. It is the owner's word-for-word text, so I am not asking for a change here. | The product owner decides: keep it, or drop "and Workflow runs" until that slice lands. |

**What the runner flagged**
- **The 2 unticked tasks** are "verify.sh green" and "Committed once; RESULT line written". The free agent committed but never went back to its progress file. The commit message records verify.sh as passed (eslint, tsc, related vitest). That also explains the missing RESULT line: it is a progress-file gap, not missing work.
- **Files outside the plan's Touches list.** All three are one-phrase additions to lists that enumerate the Search everywhere commands or the account menu. README.md also gets the menu list at line 445. Each one is needed, or the list would now be incomplete, and each is true apart from finding 2. They are declared under `Decisions:` in the commit message. The progress file's "Differences from the plan" section is empty: an undeclared gap in the progress file only, not a finding.
- **Did the plan still hold after a2 landed?** Yes. The commits between the plan's base and this one (`2547e1b3..a18dbf83`) touched only `lib/sakuga`, SendButton, SaveStatusIndicator, URLBar and DESIGN.md. a2 added the `### Anime effects (optional)` section to DESIGN.md, and the new switch line went into it as planned.
- **The other declared difference** (reading menu order with `querySelectorAll` instead of `getAllByRole(/menuitem/)`) is a sound reason.

**Checked and correct**
- **Semantics:** `MenuPrimitive.CheckboxItem` renders `role="menuitemcheckbox"` with a real `aria-checked`, and its default `closeOnClick=false` keeps the menu open. The tick is on the right, hidden from assistive tech, with its space always reserved.
- **Keyboard:** the wrapper div does not break arrow-key navigation, because Base UI orders items by their position in the page, not by direct children.
- **Reduced motion:** the item shows `checked={animeEffects && !prefersReducedMotion}` and is disabled, and the saved choice is never rewritten.
- **The palette command** has its own branch, placed before the catch-all "New project" one. The test asserts the flag flipped, which only that branch does. Turning it off calls `stopEffects()`, from the `@/lib/sakuga` index only, so the engine stays lazy-loaded. The command shows On/Off and is left out under reduced motion.
- **The matchMedia stub** includes `addEventListener`/`removeEventListener`, which the hook needs. jsdom has no global `matchMedia` and the test setup adds none, so the "motion allowed" path is real. `vi.unstubAllGlobals()` runs in `afterEach`.
- **The six new tests** assert real values (store flag, localStorage, aria-checked, data-disabled, title, order, stopEffects call count), and each would fail if the feature were removed.
- **Text budget** (`UI-13`, owner preference 23): only the label, a one-word Beta tag and tooltips. No new on-screen sentence.

Checklist coverage: FE, UI, A11Y, TST, DOC blocks walked. Violations: A11Y-07 and UI-14 (finding 1).
Not reviewed / uncertain: no live browser walk and no tests run, as instructed.

Rule candidates:
- Important: hover text moved onto a non-focusable wrapper so a disabled menu item can still show it, which leaves keyboard and screen-reader users with no description. Base UI menu items stay focusable when disabled. Example: TopBar.tsx:519.
- Suggestion: a progress file's "Differences" section left empty while the commit message declares differences. Example: .git/free-agent/SAKUGA-FX-a3b.progress.md.
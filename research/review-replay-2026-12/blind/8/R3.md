> Verdict: CHANGES REQUESTED. The switch, the palette command and the stop-on-off path all work as the brief asks. Three things need fixing: the hover text promises Workflow runs that get no effect, the Beta tag is 9px text, and the disabled reason is hover-only.

### What I checked

- **Hover text:** `TopBar.tsx:519-523` matches `docs/backlog.md:1709` word for word.
- **Palette:** `handleActionSelect` has an explicit `toggle-anime-effects` branch before the later branches, so it cannot reach "New project".
- **Stop on off:** `stopEffects()` runs on turn-off in both the menu (`TopBar.tsx:532`) and the palette (`CommandPalette.tsx:275`).
- **Reduced motion:** the tick is off, the item is disabled, the palette command is left out, and the saved choice is kept.
- **matchMedia in tests:** there is no global stub in `frontend/src/test`. Each test stubs `matchMedia` locally and `unstubAllGlobals` restores it. The hook also handles a missing `matchMedia`.
- **Out-of-plan docs:** `README.md`, `endpoints.md` and `visual-guide-endpoints-and-contract.md` only gain "Toggle anime effects" or "Anime effects" in their menu and palette lists. That is needed and true.
- **Not checkable here:** the progress file and the plan are not in this checkout, so I could not check the two unticked tasks, the missing RESULT line, or whether the plan still held after a2.

### Findings

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|
| 1 | Important | none (owner decision) | `TopBar.tsx:519-523`; test `TopBar.animeEffects.test.tsx:16` | The hover says "Send, Save and Workflow runs". Only `SendButton.tsx:37,39` and `SaveStatusIndicator.tsx:47` call `playEffect`. No Workflow run plays anything. | A user hovers the switch, turns it on, runs a Workflow, and sees no effect. The hover text is false as shipped. | Owner decides: wire Workflow runs in this slice, or accept the text as a known gap. Don't change the text without the owner, since it was settled word for word. |
| 2 | Important | A11Y-08 | `TopBar.tsx:536` | The Beta tag is `text-[9px]`. A11Y-08 sets the UI text floor at 10px. | Low-vision users can't read the tag. | Use `text-[10px]`. |
| 3 | Important | A11y (no checklist ID) | `TopBar.tsx:516-524` | Under reduced motion the reason lives only in a `title` on a wrapper div, which is not focusable. Keyboard and screen-reader users never get it. | A keyboard user tabs to the disabled item and hears no reason. | Add `aria-description="Unavailable: your device is set to reduce motion."` on the checkbox item. This is not on-screen text, so UI-13 is not hit. |
| 4 | Suggestion | none | `TopBar.tsx:528` | Stray `label="Anime effects"` prop on `DropdownMenuCheckboxItem`. It is not a real prop and lands on the DOM as an attribute. | None in practice. | Delete it. |
| 5 | Suggestion | none | `TopBar.animeEffects.test.tsx:62-71` | The test never checks the menu stays open after the tick flips, which is part of the brief. | The menu could close on click and the test would still pass. | Add `expect(menu).toBeInTheDocument()` after the click. |
| 6 | Suggestion | none | `TopBar.tsx:530-532`, `CommandPalette.tsx:273-275` | The "set, and stop effects if off" logic is duplicated. | Future edits could drift between the two. | Move it into one helper. |
| 7 | Suggestion | none | `endpoints.md`, `visual-guide-endpoints-and-contract.md` | The palette lists show "Toggle anime effects" as always there. It is hidden under reduced motion. | A reduced-motion user reads the docs and looks for a command that isn't there. | Add "(not under reduced motion)". |

Checklist coverage: A11Y-08, UI-13 (no new on-screen sentence; the reason is in a tooltip), docs Rule 11 for the four doc files, and the test-coverage rules on the two new test files. Violations: A11Y-08 (finding 2).

Not reviewed / uncertain: the progress file, the plan, the two unticked tasks, the RESULT line, and whether the plan still held after a2. I did not run tests. I did not confirm whether Base UI's checkbox item closes on click by default (finding 5 is worded to avoid relying on it).

Rule candidates:
- Important: a disabled control whose reason appears only on hover (keyboard and screen-reader users never get it). Seen at `TopBar.tsx:516-524`.
- Important: a hover text copied from a backlog entry that promises a behaviour not yet wired. Seen at `TopBar.tsx:519-523`.
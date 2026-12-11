## Task the change was meant to accomplish

Review one item built by a free OpenCode model in /home/mustafa/Projects/api-workspace (branch free/20261125-1011).

Item, in the owner's terms: SAKUGA-FX-a3b — the "Anime effects" switch; the first slice users see. Directly under **Toggle theme** in the top bar's avatar menu: **Anime effects** as a checkbox menu item (role="menuitemcheckbox"), sparkles icon, small **Beta** tag, the settled hover text from docs/backlog.md entry "### ⚑ SAKUGA-FX" (word for word), menu stays open on click so the tick flips, tick on the right. Search everywhere gets **Toggle anime effects** (shows On/Off), changing the same flag. Turning it off calls stopEffects(). With prefers-reduced-motion: reduce the menu item is disabled (saved choice kept, shown unticked), its hover says "Unavailable: your device is set to reduce motion." (on a wrapper, since disabled items get pointer-events-none), and the palette command is left out. Owner preference 23 / rule UI-13: no new on-screen sentence; hints in tooltips. Docs: DESIGN.md line about the switch, docs/handbook/user-guide/auth-accounts.md, docs/product/features.md, the menu list in visual-guide-getting-started.md.

Diff: `git diff a18dbf83..1bf89774` (one commit, 14 files). Plan: docs/plans/SAKUGA-FX-a3b.md (untracked). Read the free agent's progress file FIRST: .git/free-agent/SAKUGA-FX-a3b.progress.md. The runner flagged: (1) 2 of 14 tasks unticked — find out which and why; (2) files outside the plan's Touches list: README.md, docs/handbook/user-guide/endpoints.md, docs/handbook/user-guide/visual-guide-endpoints-and-contract.md — check each change is needed and true; (3) no well-formed RESULT line; (4) the plan was written before a2's commit landed — check the plan still held. A declared difference needs a good reason; an undeclared one is a finding.

Also check accessibility (menuitemcheckbox semantics, aria-checked, keyboard, the disabled reason reachable), that picking the palette command doesn't fall into the catch-all "New project" branch, and the matchMedia stub in tests. This item changes what users see; a product-owner review runs separately at the end of the run, so focus on code. Run no test suites (verify.sh was green). Report: verdict, then Critical / Important / Suggestion findings with file:line and rule IDs. Whole reply under 40 lines.

## Changed files

- `DESIGN.md` (+1 −1)
- `README.md` (+2 −2)
- `docs/handbook/user-guide/auth-accounts.md` (+1 −1)
- `docs/handbook/user-guide/endpoints.md` (+1 −1)
- `docs/handbook/user-guide/visual-guide-endpoints-and-contract.md` (+1 −1)
- `docs/handbook/user-guide/visual-guide-getting-started.md` (+1 −1)
- `docs/product/features.md` (+2 −1)
- `frontend/src/components/ui/dropdown-menu.tsx` (+25 −0)
- `frontend/src/components/workspace/CommandPalette.animeEffects.test.tsx` (+85 −0)
- `frontend/src/components/workspace/CommandPalette.tsx` (+18 −1)
- `frontend/src/components/workspace/TopBar.animeEffects.test.tsx` (+97 −0)
- `frontend/src/components/workspace/TopBar.tsx` (+28 −1)
- `frontend/src/features/endpoints/components/GlobalSearchResults.tsx` (+3 −0)
- `frontend/src/lib/searchEverywhere.ts` (+10 −0)

The change is the commit range `a18dbf83f5cb4ef6928672aee9ae81655b1c3a5b..1bf89774882cf2b6677555897d75af0323f836e7`.

## CHANGE MAP and CONTEXT PACK (from the scout)

### CHANGE MAP

The change adds an **Anime effects** on/off switch for the Sakuga hit effects. It has four surfaces: a new `DropdownMenuCheckboxItem` primitive, a Beta menu item in the TopBar avatar menu directly after Toggle theme (disabled under prefers-reduced-motion, with a wrapper that carries the hover text), a **Toggle anime effects** command in the palette (flatMap after Toggle theme, omitted under reduced motion, `On`/`Off` detail, its own `else if` branch), and an icon case in `GlobalSearchResults`. Both surfaces write the existing store flag through `setAnimeEffects`, which persists `localStorage['animeEffects']`. Turning it off also calls `stopEffects()`. Two new test files and five doc files were added.

**Which commit to review.** The range given (`a18dbf83..1bf89774`) is the first-round commit. The reviewed state is `fa1bd925` (parent `a18dbf83`). Its tree is identical to `d5a24034`, the review-round commit named in the progress file. `fa1bd925` is the item's final form: 14 files, +279/−10. The branch tip `free/20261125-1011` is `8cb49865`, which sits on top of `fa1bd925` and adds `acd9723e` (Profile/Admin headers) and `8cb49865` (Workflow/toast/tick/theme kinds). Those are outside this item.

The given diff differs from `fa1bd925` in these places:
- `TopBar.tsx:268` adds `animeEffectsDescription`.
- `TopBar.tsx:525` adds an sr-only `<span id="anime-effects-description">`.
- `TopBar.tsx:527` adds `aria-describedby`.
- `TopBar.animeEffects.test.tsx` adds two `toHaveAccessibleDescription` assertions.
- `README.md:313`, `docs/handbook/user-guide/endpoints.md:27` and `docs/handbook/user-guide/visual-guide-endpoints-and-contract.md:97` add "(not under reduced motion)" to the palette command lists.

Per-file summary (`fa1bd925` line numbers where cited):
- `DESIGN.md` — one sentence added to `### Anime effects (optional)`.
- `README.md` — Search everywhere bullet (313) lists Toggle anime effects; the Workspace Chrome account-menu bullet lists Anime effects (Beta, off by default).
- `docs/handbook/user-guide/auth-accounts.md` — log-out paragraph menu list plus an Anime effects sentence.
- `docs/handbook/user-guide/endpoints.md` — palette command list (27).
- `docs/handbook/user-guide/visual-guide-endpoints-and-contract.md` — palette command list (97).
- `docs/handbook/user-guide/visual-guide-getting-started.md` — menu list in prose.
- `docs/product/features.md` — account bullet plus a new Anime effects bullet.
- `frontend/src/components/ui/dropdown-menu.tsx` — new exported `DropdownMenuCheckboxItem` (`MenuPrimitive.CheckboxItem`, right-side `CheckboxItemIndicator` in a `size-3` span).
- `frontend/src/components/workspace/TopBar.tsx` — imports, `animeEffects`/`setAnimeEffects` selectors, `animeEffectsDescription` (268), wrapper and checkbox item (524–539).
- `frontend/src/components/workspace/CommandPalette.tsx` — imports (23, 32), flatMap (171–175), `else if 'toggle-anime-effects'` (272–276).
- `frontend/src/lib/searchEverywhere.ts` — union member (10); `ANIME_EFFECTS_ACTION` (58–65), not in `BASE_ACTIONS`.
- `frontend/src/features/endpoints/components/GlobalSearchResults.tsx` — `Sparkles` import and `case 'toggle-anime-effects'` (188).
- Two new test files (`TopBar.animeEffects.test.tsx`, `CommandPalette.animeEffects.test.tsx`), three tests each.

**Risk flags:**
- `CommandPalette.tsx:272-276` — writes the persisted per-browser preference (localStorage `animeEffects`) and calls `stopEffects()`.
- `TopBar.tsx:526-535` — checkbox `onCheckedChange` writes the same persisted flag. Under reduced motion `checked` is forced false while the stored value is left alone, so displayed and stored state diverge by design.
- `TopBar.tsx:526` — the item is `disabled` with `pointer-events-none` (dropdown-menu classes). Keyboard reachability depends on Base UI's `focusableWhenDisabled` (see the pack).
- `searchEverywhere.ts:8-10` — shared type `GlobalSearchActionId` extended; consumed by `GlobalSearchResults.tsx:83` and `CommandPalette.tsx:264`.
- `dropdown-menu.tsx` — shared UI primitive; only a new export, no existing component changed.
- Layout — menu rows gain a `size-3` indicator slot and a Beta tag (`dropdown-menu.tsx`, `TopBar.tsx:537`); menu row width may change. Visual check is the product review's job.
- Test mocks — the two new files `vi.mock('@/lib/sakuga')` with partial exports (`playEffect`, `stopEffects` only). Module-scoped, so other suites are unaffected.

**Plan check (`docs/plans/SAKUGA-FX-a3b.md`):**
- Dependency: the plan's parent is `a18dbf83`, which is present. The plan's "do not touch" rules hold: no diff in `lib/store.ts` or `lib/sakuga/**`.
- Touches: the 11 listed files all changed. Three extra files (README, endpoints.md, visual-guide-endpoints-and-contract.md) are declared in the progress file under "Differences".
- Declared differences: the sr-only description and `aria-describedby` (progress F1); menu-order test reads `querySelectorAll` rather than a regex `getAllByRole` (progress Differences).
- Progress file: every checkbox is `[x]` (T1–T10, the four closing items, F1–F3). I cannot reproduce the runner's "2 of 14 unticked". No line beginning `RESULT:` exists in the file; only the checkbox "Committed once; RESULT line written" carries `result: d5a24034`.
- The run was resumed after a provider interruption; the ticked tasks were trusted on resume (progress "Found along the way").
- The settled tooltip says "Workflow runs", which ship in a later slice. Kept word-for-word per F3.

**Not in the diff but relevant:**
- `frontend/src/hooks/usePrefersReducedMotion.ts` — used by `TopBar.tsx:73` and `CommandPalette.tsx`. Uses `addEventListener`; no `matchMedia` default exists in `frontend/src/test` or any setup file.
- `frontend/src/lib/sakuga/index.ts` — `stopEffects`, `playEffect` (which checks the flag itself).
- `frontend/src/lib/sakuga/setting.ts` and `frontend/src/lib/store.ts:1206-1210` — the flag and its persistence.
- `frontend/src/components/workspace/TopBar.tsx:596` — the `<CommandPalette>` caller.
- `frontend/src/components/workspace/CommandPalette.tsx:590-594` — passes `actions={actions}` to `GlobalSearchResults`.
- `frontend/src/features/endpoints/components/GlobalSearchResults.tsx:239` — default `actions = BASE_ACTIONS`, so the new command is absent from default lists.
- `frontend/src/components/request/SendButton.tsx:5` and `frontend/src/features/request/components/SaveStatusIndicator.tsx:5` — call `playEffect`; their behaviour depends on the flag.
- Existing suites that render TopBar or the palette (`TopBar.test.tsx`, `TopBar.remount.test.tsx`, `CommandPalette.test.tsx`, `CommandPalette.sends.test.tsx`) pick up the new row and item. Not run here.
- The code graph lists `AnimeEffectsToggle.tsx`, which is absent from `fa1bd925`. The graph is stale for that file.

### CONTEXT PACK

#### frontend/src/hooks/usePrefersReducedMotion.ts:1-21 — the hook TopBar and CommandPalette read for the disabled state and the palette filter
```ts
import { useEffect, useState } from 'react'

const QUERY = '(prefers-reduced-motion: reduce)'

function readPreference(): boolean {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return false
  return window.matchMedia(QUERY).matches
}

/** Tracks the OS-level `prefers-reduced-motion` setting (ADR-023 §7.4 — no manual in-app toggle). */
export function usePrefersReducedMotion(): boolean {
  const [prefersReducedMotion, setPrefersReducedMotion] = useState(readPreference)

  useEffect(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return
    const mql = window.matchMedia(QUERY)
    const onChange = () => setPrefersReducedMotion(mql.matches)
    mql.addEventListener('change', onChange)
    return () => mql.removeEventListener('change', onChange)
  }, [])

  return prefersReducedMotion
}
```

#### frontend/src/components/workspace/CommandPalette.tsx:169-175 — the flatMap that inserts the command after Toggle theme
```tsx
    // Listed right after Toggle theme, and only when it would do something: under reduced
    // motion nothing plays, so the command is left out rather than toggling into silence.
    ...BASE_ACTIONS.flatMap((a) =>
      a.id === 'toggle-theme' && !prefersReducedMotion
        ? [a, { ...ANIME_EFFECTS_ACTION, detail: animeEffects ? 'On' : 'Off' }]
        : [a],
    ),
```

#### frontend/src/components/workspace/CommandPalette.tsx:179-189 — resetAndClose and close(), which run after every action (close(true) at :323)
```tsx
  function resetAndClose() {
    onOpenChange(false)
    setQuery('')
    setMode('search')
    setFirstResultName(null)
  }

  function close(recordQuery: boolean) {
    if (recordQuery && query.trim()) recordRecentSearchQuery(query)
    resetAndClose()
  }
```

#### frontend/src/components/workspace/CommandPalette.tsx:264-282 — handleActionSelect, the new branch at 272-276
```tsx
  function handleActionSelect(actionId: GlobalSearchActionId) {
    if (actionId === 'switch-environment' || actionId === 'switch-login') {
      setMode(actionId === 'switch-environment' ? 'environment' : 'login')
      setQuery('')
      inputRef.current?.focus()
      return
    }
    if (actionId === 'toggle-theme') toggleTheme()
    else if (actionId === 'toggle-anime-effects') {
      const on = !animeEffects
      setAnimeEffects(on)
      if (!on) stopEffects()
    }
    else if (actionId === 'reopen-closed-tab') reopenClosedTab()
    else if (actionId === 'open-shortcuts') triggerShortcutsDialog()
    else if (actionId === 'copy-link') {
      if (activeTab?.type === 'endpoint') void copyEndpointLink(activeTab.projectId, activeTab.endpointId)
    }
    else if (actionId === 'import-postman') triggerImportEntrypoint()
```

#### frontend/src/components/workspace/CommandPalette.tsx:316-323 — tail: the catch-all `else setIsCreatingProject(true)` at :322 is reached only if no branch matches; the new id has its own branch above it
```tsx
    else if (actionId === 'run-workflow') {
      if (!runSuite) return
      setSelectedProject(runSuite.project_id)
      setActiveScenarioSuiteId(runSuite.id)
      triggerRunActiveScenarioSuite()
    } else setIsCreatingProject(true)
    close(true)
```

#### frontend/src/components/workspace/CommandPalette.tsx:590-594 — the palette passes its own `actions` list (not BASE_ACTIONS)
```tsx
            <GlobalSearchResults
              ...
              actions={actions}
```

#### frontend/src/features/endpoints/components/GlobalSearchResults.tsx:75,83,239 — default action list and the handler type that the new id must satisfy
```tsx
  /** Commands to match alongside the entities; defaults to `BASE_ACTIONS`. */
  onSelectAction: (actionId: GlobalSearchActionId) => void
    actions = BASE_ACTIONS,
```

#### frontend/src/lib/searchEverywhere.ts:26-40 — GlobalSearchAction shape (detail is the On/Off text used by the palette)
```ts
  | 'open-variables'
  | 'log-out'

export interface GlobalSearchAction {
  id: GlobalSearchActionId
  label: string
  /** A short preview of what the command acts on (e.g. the request it would send). */
  detail?: string
  /** Extra words that also find the command but are never shown (e.g. "scratchpad" for New request). */
  keywords?: string[]
}
```

#### frontend/src/components/workspace/TopBar.tsx:73 and :596 — the hook read in TopBar, and the palette render
```tsx
  const prefersReducedMotion = usePrefersReducedMotion()
      <CommandPalette open={commandPaletteOpen} onOpenChange={setCommandPaletteOpen} onLogout={logout} />
```

#### frontend/src/components/workspace/TopBar.tsx:268-271 — animeEffectsDescription (reviewed state; text from the d5a24034 diff, same tree as fa1bd925)
```tsx
  // The item's title only reaches mouse users; the same text is repeated in an sr-only span
  // pointed at by the item's aria-describedby so keyboard and screen-reader users get it too.
  const animeEffectsDescription = prefersReducedMotion
    ? 'Unavailable: your device is set to reduce motion.'
    : 'Sakuga-style hit effects on Send, Save and Workflow runs. Off by default.'
```

#### frontend/src/components/workspace/TopBar.tsx:521-541 — the avatar-menu block as reviewed (fa1bd925)
```tsx
                {/* The dropdown sets `pointer-events-none` on a disabled item, so the hover
                    text lives on this wrapper: under reduced motion the item can't be hovered
                    and the wrapper's title says why; the sr-only span gives it to assistive tech. */}
                <div title={animeEffectsDescription}>
                  <span id="anime-effects-description" className="sr-only">{animeEffectsDescription}</span>
                  <DropdownMenuCheckboxItem
                    aria-describedby="anime-effects-description"
                    checked={animeEffects && !prefersReducedMotion}
                    disabled={prefersReducedMotion}
                    label="Anime effects"
                    className="text-xs gap-2"
                    onCheckedChange={(on) => {
                      setAnimeEffects(on)
                      if (!on) stopEffects()
                    }}>
                    <Sparkles size={12} className="shrink-0" />
                    Anime effects
                    <span className="rounded-sm border border-border px-1 text-[9px] font-medium uppercase leading-3 text-muted-foreground">Beta</span>
                  </DropdownMenuCheckboxItem>
                </div>
                <DropdownMenuItem onClick={() => setShortcutsOpen((o) => !o)} className="text-xs gap-2" title="Keyboard shortcuts (?)">
```

#### frontend/src/lib/sakuga/index.ts — stopEffects and playEffect (both read the flag; playEffect returns early when it is off)
```ts
import { useUIStore } from '@/lib/store'
import type { EffectKind } from './engine'

export type { EffectKind }

type EngineModule = typeof import('./engine')

let enginePromise: Promise<EngineModule> | undefined
let engineModule: EngineModule | undefined

function prefersReducedMotion(): boolean {
  return (
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-reduced-motion: reduce)').matches
  )
}

/** Stops any effect that is playing. Never loads the engine. */
export function stopEffects(): void {
  engineModule?.teardown()
}

/**
 * Plays one short effect at the centre of `el`. Callers never await it; the promise exists only
 * so tests can, and an effect never throws into the caller.
 */
export async function playEffect(el: Element | null, kind: EffectKind): Promise<void> {
  if (!useUIStore.getState().animeEffects) {
    stopEffects()
    return
  }
  if (prefersReducedMotion()) return
  if (!el?.isConnected) return
  const rect = el.getBoundingClientRect()
  enginePromise ??= import('./engine')
  const engine = await enginePromise.catch(() => null)
  if (!engine) return
  if (!useUIStore.getState().animeEffects) return
  engineModule = engine
  engine.start(kind, rect.left + rect.width / 2, rect.top + rect.height / 2)
  if (kind === 'send-fail') engine.shake(el)
}
```

#### frontend/src/lib/sakuga/setting.ts — the persisted flag (per browser, default off)
```ts
/** The per-browser "anime effects" preference, stored like the theme. */

export const ANIME_EFFECTS_KEY = 'animeEffects'

/** True only when the user switched effects on; off by default and on any storage error. */
export function readAnimeEffects(): boolean {
  try {
    return localStorage.getItem(ANIME_EFFECTS_KEY) === 'on'
  } catch {
    return false
  }
}

export function writeAnimeEffects(on: boolean): void {
  try {
    localStorage.setItem(ANIME_EFFECTS_KEY, on ? 'on' : 'off')
  } catch {
    // A browser that refuses storage keeps the setting for this page load only.
  }
}
```

#### frontend/src/lib/store.ts:1206-1210 — setter the menu and palette call (not changed by this item)
```ts
  animeEffects: readAnimeEffects(),
  setAnimeEffects: (on) => {
    writeAnimeEffects(on)
    set({ animeEffects: on })
  },
```

#### frontend/src/components/ui/dropdown-menu.tsx — DropdownMenuItem base class list the new item reuses (fa1bd925, lines 44–56 region)
```tsx
    <MenuPrimitive.Item
      data-slot="dropdown-menu-item"
      className={cn(
        'relative flex cursor-default select-none items-center gap-2 rounded-md px-2 py-1.5 text-xs outline-none',
        'focus:bg-accent focus:text-accent-foreground',
        'data-disabled:pointer-events-none data-disabled:opacity-50',
        className,
      )}
      {...props}
    >
      {children}
    </MenuPrimitive.Item>
```

#### node_modules/@base-ui/react/menu/item/useMenuItem.js:34-36 — disabled menu items stay focusable, so the sr-only description is reachable by keyboard
```js
} = (0, _useButton.useButton)({
    disabled,
    focusableWhenDisabled: true,
```

#### Callers of the sakuga index (confirms the vi.mock factories cover every export these modules use)
```
frontend/src/components/request/SendButton.tsx:5:import { playEffect } from '@/lib/sakuga'
frontend/src/features/request/components/SaveStatusIndicator.tsx:5:import { playEffect } from '@/lib/sakuga'
frontend/src/components/workspace/TopBar.tsx:40:import { stopEffects } from '@/lib/sakuga'
frontend/src/components/workspace/CommandPalette.tsx:32:import { stopEffects } from '@/lib/sakuga'
```

## RULE FINDINGS (from the sweeper)

**Verdict: CHANGES REQUESTED** for commit 1bf89774 as given. The two Important rows below are fixed in the review-round commit d5a24034 that the progress file names, but I could not confirm that commit from here, so re-check both rows against the branch tip.

| # | Rule ID | File:line | Quoted code | What the rule requires | Suggested severity |
|---|---|---|---|---|---|
| 1 | A11Y-07, UI-14 | `frontend/src/components/workspace/TopBar.tsx:519-527` | `title={prefersReducedMotion ? 'Unavailable: your device is set to reduce motion.' : …}` on a wrapper div around `disabled={prefersReducedMotion}` | Hover-only information needs a keyboard/AT path. A disabled item is not focusable, so under reduced motion the reason is reachable by mouse only. Progress F1 (`aria-describedby` to a sr-only span) is not in 1bf89774: no `aria-describedby` or `anime-effects-description` in the file. | Important |
| 2 | Rule 11 / DOC accuracy | `README.md:313`, `docs/handbook/user-guide/endpoints.md:27`, `docs/handbook/user-guide/visual-guide-endpoints-and-contract.md:97` | `… Toggle theme, Toggle anime effects, Keyboard shortcuts …` | The list must be true. The palette omits the command under reduced motion (`CommandPalette.tsx` flatMap), so the unqualified list is false there. Progress F2 adds "(not under reduced motion)", but 1bf89774 has no such text (checked at visual-guide line 97). | Important |
| 3 | A11Y-08 | `frontend/src/components/workspace/TopBar.tsx:536` | `<span className="rounded-sm … text-[9px] …">Beta</span>` | UI text is at least 10px; the rule names `text-[9px]`. | Suggestion |

**Checked and passing**
- **Progress file:** the file I read has every task and review item ticked, but no `RESULT:` line. Its last note cites d5a24034, which I could not verify.
- **Plan drift:** the plan was made against 2547e1b3 and depends on a3a. The `DESIGN.md` "Anime effects" section exists, `setAnimeEffects` writes localStorage (`store.ts:1207`), `usePrefersReducedMotion` exists, and `stopEffects` is exported. The plan still holds.
- **Undeclared files:** `README.md`, `endpoints.md` and `visual-guide-endpoints-and-contract.md` are declared differences. Rule 11 requires the command lists to change, so the change is justified.
- **Palette routing:** the `toggle-anime-effects` branch (`CommandPalette.tsx:272`) sits before the catch-all `else setIsCreatingProject(true)` (`:322`).
- **Icons and text:** icons are lucide only (UI-02). Tooltips carry the explanation, and the on-screen additions are the Beta tag and the palette On/Off detail (UI-13).
- **Accessibility:** `aria-checked` comes from Base UI's CheckboxItem, and Enter/Space toggle it. A11Y-06 nesting is not violated.
- **Tests:** both new files reset the store in `beforeEach` (TST-02). The `matchMedia` stubs supply `addEventListener` and `removeEventListener`, and `vi.unstubAllGlobals` runs in `afterEach`. Assertions check the store, localStorage, `aria-checked`, `data-disabled` and the title (TST-06).
- **Comments:** the new comments match the code (DOC-03).

**Blocks walked:** CLAUDE.md §1a, §2 (Rules 6, 11, 13, 14); review-checklist UI-02, UI-07 (no layout change), UI-08 (no hint), UI-09, UI-13, UI-14, A11Y-01 to A11Y-10, TST-02, TST-05, TST-06, TST-07, DOC-03, FE-06, FE-13 (no new store field).

**Unsure:**
- A11Y-02 contrast of the Beta tag (`text-muted-foreground` on the menu background) is not measured.
- A `<div>` wrapper inside `role="menu"` may fail ARIA required-children. No rule covers it and I cannot settle it by reading.
- The hover text says "Sakuga-style hit effects on Send, Save and Workflow runs", but Workflow effects ship in slice b. The owner's wording is kept verbatim, so this is a product-owner call.
- I could not read the commit message (git calls were blocked). The plan's commit draft has `live UI: pending; review: pending; product: pending` placeholders, which would break the §4a.10 report if committed as drafted.

## The diff

```diff
diff --git a/DESIGN.md b/DESIGN.md
index 79776a05..41570e94 100644
--- a/DESIGN.md
+++ b/DESIGN.md
@@ -154,7 +154,7 @@ Tonal layering, not shadows, is the primary depth mechanism — surfaces step th
 **The Flat-By-Default Rule.** A panel, card, or table at rest is flat. Elevation is earned by one of exactly three things: being the primary action surface (composer), being the currently-selected object, or marking a result that just happened. Anything else asking for a shadow should use a tonal surface step instead.
 
 ### Anime effects (optional)
-The Sakuga hit effects (`frontend/src/lib/sakuga/`) are the one animated flourish the app allows, and only when the user turns the setting on. Each plays once, in **≤ 400 ms**, from the world's own tokens, so it marks "the result landed" (the Rarity Rule's moment) without delaying the next action. **Wanderer** draws sand puffs, terracotta brush flicks and ink lettering on twos (40 ms holds) for the hand-drawn feel; **Duelist** draws cyan shards, gold trim sparks and glowing HUD lettering, with glitch scan lines on a failure. The lettering sits above the target, never over its label, and with reduced motion nothing plays.
+The Sakuga hit effects (`frontend/src/lib/sakuga/`) are the one animated flourish the app allows, and only when the user turns the setting on. Each plays once, in **≤ 400 ms**, from the world's own tokens, so it marks "the result landed" (the Rarity Rule's moment) without delaying the next action. **Wanderer** draws sand puffs, terracotta brush flicks and ink lettering on twos (40 ms holds) for the hand-drawn feel; **Duelist** draws cyan shards, gold trim sparks and glowing HUD lettering, with glitch scan lines on a failure. The lettering sits above the target, never over its label, and with reduced motion nothing plays. The switch is **Anime effects** (Beta) under **Toggle theme** in the avatar menu and **Toggle anime effects** in Search everywhere: off by default, remembered per browser, and disabled under reduced motion.
 
 ## Shapes
 
diff --git a/README.md b/README.md
index f37baf68..128638aa 100644
--- a/README.md
+++ b/README.md
@@ -310,7 +310,7 @@ The desktop/web workspace (branded **Postboy**) is organized as: **Projects →
 - **Favorite (pin) an endpoint** — click the star in the row's hover actions or its context menu (available regardless of your role — favoriting is a personal shortcut, not an edit). A favorited endpoint shows a filled star next to its name at all times, not just on hover.
 - **Copy a link to an endpoint** — **Copy link** (in the endpoint row's **…** and right-click menus, an endpoint tab's right-click menu, and Search everywhere while an endpoint tab is open) copies a URL that opens directly to that endpoint's tab in a fresh workspace session (or a new browser tab). It is write-only: opening the link always fetches the endpoint's current, live state rather than restoring a snapshot of whatever was on screen when the link was copied. "Link copied" (like every copy button's check) appears only once the browser has accepted the copy; a blocked clipboard shows "Couldn't copy" instead. The address bar also mirrors whichever endpoint or Project Settings tab is currently active as you switch between tabs — including a Project Settings tab's own active section (Overview/Auth/Headers/Members/Integrations/Contract Health) — so it's always a valid, copyable link on its own, no need to reach for the context menu action. This is a passive mirror only: it doesn't add browser-history entries for tab switches, so back/forward doesn't step through your open tabs, and Scratchpad, unsaved Workflow and Example tabs still don't appear in it. A saved Workflow's tab does: its address reopens that Workflow (see Run History below for links to a single run).
 - **Search endpoints within a project** — the filter box always visible under the sidebar's "Endpoints" header (`Cmd/Ctrl+K` jumps into it; `Esc` empties it, a second `Esc` leaves it) filters that project's own tree by name/path. Matching is fuzzy (letters just need to appear in order, not consecutively), so a partial or slightly misremembered query — e.g. `tks` — still finds `/tasks`. Folders holding a match open automatically and can still be collapsed/re-opened while the search is active. `ArrowDown` in the filter box moves to the first matching endpoint (`ArrowUp` walks back up through folders to the filter box) and `Enter` opens the first result shown; hovering a named endpoint shows its method, path and name, and a path-only match shows the path beside the name. Folders re-open when the query changes, and the tab strip scrolls to keep the active tab in view. The same filter narrows the **Resources** section to Resources whose name matches (its header shows e.g. `3 of 43`). With more than 20 Resources that section starts collapsed; click its header to open or close it, and a filter opens it to the matches.
-- **Search everywhere (one box for every project)** — press `Shift` twice (outside a text field) or `Cmd/Ctrl+Shift+K` to open a centered overlay that searches Endpoints, Resources, Workflows, environment variables and your own Global variables, Environments, Projects and commands in **one list ranked by how well each matches** — an exact name first, then a name that starts with what you typed, then one that contains it, then scattered letters — whatever its type. Words can be typed in any order, method included (`stats orders`, `POST invoices`, `cancel invoices`, `variables open`); when two results match about equally the open project's comes first, but an exact name from another project still wins. Each row names its type and its project; an endpoint also shows its path and a variable its environment (variable values are never shown here). Environment variables are searched once you've typed at least two characters. The first result is marked and `Enter` opens it; opening a request puts the cursor in its address field. `Enter` does what fits the type: an Endpoint opens in its project; a Resource opens its field manager; a Workflow opens its tab in Run view; a variable opens the Variables panel on the environment (or the Global tab) it lives in, scrolled to that row with its name field focused; an Environment activates it; a Project opens its Settings tab. Commands: **Send request** (the open request tab, previewing its method and URL), **Run workflow** (the open or last-opened Workflow), **Switch environment** (lists the selected project's environments — type to filter, `Enter` to activate, `Backspace` in the empty field to go back), plus **New request** (the quick request tab; also found by typing *quick* or *scratchpad*), **New endpoint**, **New folder** (expands a collapsed project in the sidebar and opens its new-folder row with the cursor in it), **Project settings**, **Open variables**, **Log out** (also found by *sign out*; asks first when tabs have unsaved changes, as the top-bar button does), New project, Toggle theme, Keyboard shortcuts, **Import Postman / OpenAPI**, **Import cURL** and **Export to Postman** (the same wording as the top bar's **Import** menu; Export appears only when a project is selected); the first three appear only when they'd act on something, and New endpoint, New folder and Project settings only while a project is open (New endpoint and New folder only for members who may edit it). Send and Run ask the same once-per-login production confirmation as their buttons. With the box empty it lists your 5 most recently opened endpoints, your 5 newest **My recent sends** (each with its project name), up to 8 **Recent searches** and the commands (**Reopen closed tab** among them once you have closed a tab). Keyboard: `ArrowDown` from the box focuses the first row, `ArrowUp`/`ArrowDown` move, `ArrowUp` on the first row returns to the box, `Enter` selects, `Escape` closes. The footer of the empty box reads `↑↓ move · Enter open`. `Cmd/Ctrl+K` still filters only the selected project's sidebar.
+- **Search everywhere (one box for every project)** — press `Shift` twice (outside a text field) or `Cmd/Ctrl+Shift+K` to open a centered overlay that searches Endpoints, Resources, Workflows, environment variables and your own Global variables, Environments, Projects and commands in **one list ranked by how well each matches** — an exact name first, then a name that starts with what you typed, then one that contains it, then scattered letters — whatever its type. Words can be typed in any order, method included (`stats orders`, `POST invoices`, `cancel invoices`, `variables open`); when two results match about equally the open project's comes first, but an exact name from another project still wins. Each row names its type and its project; an endpoint also shows its path and a variable its environment (variable values are never shown here). Environment variables are searched once you've typed at least two characters. The first result is marked and `Enter` opens it; opening a request puts the cursor in its address field. `Enter` does what fits the type: an Endpoint opens in its project; a Resource opens its field manager; a Workflow opens its tab in Run view; a variable opens the Variables panel on the environment (or the Global tab) it lives in, scrolled to that row with its name field focused; an Environment activates it; a Project opens its Settings tab. Commands: **Send request** (the open request tab, previewing its method and URL), **Run workflow** (the open or last-opened Workflow), **Switch environment** (lists the selected project's environments — type to filter, `Enter` to activate, `Backspace` in the empty field to go back), plus **New request** (the quick request tab; also found by typing *quick* or *scratchpad*), **New endpoint**, **New folder** (expands a collapsed project in the sidebar and opens its new-folder row with the cursor in it), **Project settings**, **Open variables**, **Log out** (also found by *sign out*; asks first when tabs have unsaved changes, as the top-bar button does), New project, Toggle theme, Toggle anime effects, Keyboard shortcuts, **Import Postman / OpenAPI**, **Import cURL** and **Export to Postman** (the same wording as the top bar's **Import** menu; Export appears only when a project is selected); the first three appear only when they'd act on something, and New endpoint, New folder and Project settings only while a project is open (New endpoint and New folder only for members who may edit it). Send and Run ask the same once-per-login production confirmation as their buttons. With the box empty it lists your 5 most recently opened endpoints, your 5 newest **My recent sends** (each with its project name), up to 8 **Recent searches** and the commands (**Reopen closed tab** among them once you have closed a tab). Keyboard: `ArrowDown` from the box focuses the first row, `ArrowUp`/`ArrowDown` move, `ArrowUp` on the first row returns to the box, `Enter` selects, `Escape` closes. The footer of the empty box reads `↑↓ move · Enter open`. `Cmd/Ctrl+K` still filters only the selected project's sidebar.
 - **Import a collection** — top bar → **Import** menu → **Import Postman / OpenAPI** with a Postman-format collection file, which previews the plan (endpoints/folders/DTOs/Resources to be created, plus a **What changes** report) and lets you confirm before creating anything. Files dropped on the dialog (or picked with **Browse files**) may be `.json` in any letter case; a file that isn't `.json` is named as skipped, invalid JSON names the file with its line and column, an unrecognised file is named, and every message says Postman Collection v2.0 or v2.1. The confirm button counts the requests it will create (**Import 17 requests**; **Enrich** into a synced project; plain **Import** for a file with no requests), and an unreadable file's error has **Choose another file**, which reopens the file picker. **What changes** lists everything the import leaves out or brings in differently, grouped as **Dropped**, **Changed** and **Kept with a caveat**, each line naming the requests (or folder, or the collection) it happens to — five names, then *and N more*: pre-request and test scripts (Postboy runs no scripts; a request's test-script line that saves a response value into a variable, such as `pm.environment.set('accessToken', pm.response.json().token)`, imports as a saved **Extractions** rule instead, listed under Changed), GraphQL and binary (file) bodies, form-data file fields, header/param/body-field descriptions, folder descriptions (and the collection's description in an import into an existing project; a new project takes it as its Description) (dropped); a method Postboy doesn't have, such as HEAD or OPTIONS (imported as GET), a form-data body (imported as x-www-form-urlencoded) and its `Content-Type: multipart/form-data` header (imported turned off, or added turned off when the request had no Content-Type, so an export sends form-data again), disabled body fields (imported enabled), an example response header listed more than once, such as two `Set-Cookie` lines (only its last value kept), and auth the app can't represent — OAuth 1.0, an OAuth 2.0 Password or Implicit grant, Digest, an API Key with a literal value instead of a `{{variable}}`, and so on — imported as Inherit from Project (changed); folder auth copied onto each request (and collection auth too, when importing into an existing project), and a leading `/api` moved into the Base URL (kept with a caveat). It follows the requests you leave checked, the done screen repeats it as **What changed** for what was actually imported (duplicates skipped by **Ignore duplicate endpoints** left out), same-named requests are told apart by their folder, and **Copy list** copies it as plain text. The preview shows the collection's full folder/endpoint tree with a checkbox per item — check or uncheck individual endpoints, or a whole folder at once (a folder's own checkbox reflects checked/unchecked/indeterminate based on which of its descendants are selected), to import only part of a collection instead of everything; everything is selected by default. Every selected endpoint and its saved examples import in full, including each example's captured request headers/body (not just its response — a Form/x-www-form-urlencoded example body keeps every row's real value, leaving out rows Postman had disabled and form-data file fields), its response headers and a response body that isn't JSON (a 429's text, a CSV or an HTML page, kept as text), in the collection's order, and each request's own headers also land on the endpoint's own Headers tab, not just its examples — keeping whatever enabled/disabled state Postman had them in rather than dropping a disabled header. Because every member can read examples, a plain import stores them masked like **Save as Example** (`Authorization`, `Cookie`, credential-named headers, params and body fields, and `Set-Cookie` response headers become `[redacted]`; a `{{variable}}` is kept), and **What changes** lists each request with a masked example. A form-data or x-www-form-urlencoded body imports as **x-www-form-urlencoded** (Postboy has no multipart body, and urlencoded is the closest format it sends): every row's real value comes across (`{{variables}}` in it resolve on Send like anywhere else), a form-data file field is left out of the body and of the request DTO (Postboy can't send a file), an enabled `Content-Type: multipart/form-data` header is imported turned off, and a row Postman marked disabled still imports (enabled) rather than being dropped, since there's no per-row disabled toggle to restore it into; a duplicate key is sent once per row. Every imported endpoint's Auth defaults to **Inherit from Project** — matching how every endpoint created any other way already defaults — so setting one Project Default Auth after import covers all of them at once; a request only gets its own auth override when Postman carried something genuinely worth preserving: a Bearer token, Basic username/password, an API Key read from a `{{variable}}` (header or query), or an OAuth 2.0 Client Credentials or Authorization Code config (auth URL, token URL, client ID, secret as written, scope, client authentication, header prefix, and `tokenName` as the token variable when it's a valid variable name; Authorization Code always gets PKCE) — the real values are carried into the endpoint's auth config, not just the auth type — or an explicit per-request "No Auth". Auth set once at the collection root becomes the new project's **Project Default Auth**, and the requests that inherited it stay on Inherit from Project; auth set on a Postman folder is copied onto each request under it (the app has no folder-level auth), and so is collection-root auth when importing into an existing project, whose own Default Auth is left alone. A request's Params-tab query rows land on the endpoint's Query Params (disabled ones stay disabled) instead of staying in its path, and its description comes across too. A Request DTO is still always inferred from each saved example body. A Response Resource, however, is only inferred from each saved example response when you check **"Create resources from example responses"** in the preview (unchecked by default) — the same way manual "Create DTO/Resource from Body" does when it's on. When importing into an existing project, an **Ignore duplicate endpoints** checkbox (on by default) skips every selected endpoint the project already has with the same name in the same folder path (folder names from the root), and puts the rest into the project's matching folders rather than duplicating them; nothing already in the project is changed, and the done screen reports how many duplicates were skipped; the Existing project picker lists only projects you may edit. When a collection variable supplies the Base URL (`baseUrl`, `base_url`, `host`, `apiUrl` and similar names holding a URL, or a `baseUrl` holding a `{{variable}}` template), a path that starts with that variable imports relative to it, unchanged otherwise: `{{base_url}}/api/users` → `/api/users`. A `baseUrl` variable becomes the project's Base URL rather than a project variable (`baseUrl` is reserved for the Base URL). The collection's own variables (Postman's collection **Variables**) go to **every environment** with their values, so they show up on the Variables panel's **Project** tab too: a variable an environment already has keeps its value (with or without **Ignore duplicate endpoints**), a name the project already has as a project variable is left alone, one with no value that is one of your own Global variables is left out (an empty value would blank it out), an environment created from an environment file starts with the collection's values (its own values winning, as in Postman), and a project with no environment and no environment file gets them as project variables; the done screen names any it couldn't save in every environment. **Environment and globals files:** choose any number of Postman environment files with the collection, or on their own (they then go into the project selected in the sidebar unless you pick another), plus a globals file; the preview lists each one with its variable count. Each environment file fills the project's environment with exactly the same name, or creates one: a value the environment already has is never overwritten, only a variable with no value is filled in, so importing the same files again changes nothing, and a key it adds goes to every environment with no value, like any environment key. A Postman **secret** value (one Postman masks) never becomes a value your teammates can read: the environment gets the variable with no value, and the value is saved as your own **override for that environment** (Variables panel → Global tab → My values for this project), unless the environment already had a value for it or you already have an override there. The preview counts each environment's secrets, and the done screen says how many were saved and names any it couldn't save. **Each environment's host:** when the requests reach their host through a variable an environment file sets (`{{baseUrl}}/users`, `{{base_url}}/users`, `{{host}}/api/users`), the Base URL becomes that variable (`{{base_url}}`, `{{host}}/api`), so Send goes to the host of the environment you select. `baseUrl` is reserved for the Base URL itself, so an environment's `baseUrl` is saved as its **`apiHost`** and the Base URL becomes `{{apiHost}}`, the same variable a Source Sync push uses. An environment whose file sets no host keeps the collection's. A new project gets that Base URL straight away. An existing project gets it only while its Base URL is empty; one you already set is left alone, and the done screen says how to switch it to `{{apiHost}}` in Project Settings. When no environment file sets the host (for `baseUrl`, only an environment `baseUrl` counts), or the collection's `baseUrl` is itself a template such as `https://{{host}}/api` that already follows the environment, the Base URL is the collection's own as before. A new project made by the import keeps only the environments the files name, instead of the empty `development` and `production` it would otherwise start with. A globals file goes to your own **Global variables**, also filling only the ones with no value (a `baseUrl` is left out, since a Global `baseUrl` would replace every project's Base URL), and needs no project at all. The first environment file's environment is selected for you when the import finishes, and the done screen lists the environments it created, the ones it only filled in, and the one it selected. An environment file named `local` is created as **local (imported)**, since `local` is reserved for each member's private local environment, and the done screen says so. Every other `{{name}}` the imported requests use — in a path, a query-param, header or path-param value, a body, an auth field, or a new project's Base URL and Default Auth — is declared the way an OpenAPI import declares its placeholders (ADR 032): added with **no value to every environment** that lacks it, so it shows up on the Variables panel's **Project** tab ready to fill in (a project with no environment gets it as a project variable instead). It's left out when every environment already has it, when the project already has it as a project variable (an empty environment value would shadow it), or when it's one of your own Global variables (an empty value would blank it out). An existing variable is never changed, re-importing adds nothing already there, header and query-param names and examples aren't scanned (they're never resolved), and the done screen shows the count under **Variables to fill in** — and names any it couldn't add (a key the server refused), or the ones to check by hand if it couldn't read the project's existing variables; the rest of the import is kept either way. When no Base URL could be detected — in practice, when the collection's base-URL variable has no usable value — a path's leading `{{base_url}}/api/...`-style prefix is normalized away automatically: a leading `api` segment is stripped together with the one `{{variable}}` before it — whether it's introduced by a `/` (`{{base_url}}/api/users`) or directly abuts the variable's own closing `}}` with no slash (`{{base_url}}api/users`, a shape Postman exports as-is when the URL bar is typed without a separator) — leaving just the resource path (e.g. either form → `/users`) — matching a Project Base URL set to `https://your-domain.com/api`. Only a leading `api` segment goes (`/docs/api` stays), an absolute URL always keeps its own host and path (`https://legacy.example.com/v1/reports/api/summary` is imported as written), prefixes behind two different variables (`{{base_url}}/api/…`, `{{auth_url}}/api/…`) are both kept, and with a detected Base URL nothing beyond it is stripped (`https://host/api/users` under `https://host` stays `/api/users`). When the import finishes into a new project, the done screen warns if no Base URL could be detected in the collection, and offers an **Open first endpoint** button so you land somewhere instead of on an empty selected project. **Into a project with an integration (Source Sync), the import enriches instead of creating.** Choosing **Add to existing project** and a project that has an integration shows **Enrich synced endpoints** (on by default; Import waits until Postboy knows whether the project is synced, so a slow or failed check never falls back to creating copies): each Postman request is matched to a synced endpoint by method and path, and only its examples, its query, header and body values and its descriptions are added to that endpoint's team layer, and a request's token-saving test script lands as an **Extractions** rule when the endpoint has no rule for that variable yet (an existing rule is never replaced), so a login chain keeps working. Nothing is created, and the contract, names and folders are not touched, so the next push never clashes with it. The preview lists **Matched** requests, each with a checkbox (untick one to leave it out) and what it adds (**replaces Team notes** when the endpoint already has notes), **Pick a match** for a request that fits several endpoints equally (choose one, or leave it out) and every request with **No match**, which is skipped, never created as a copy, in a scrollable list with **Copy list**. A line names what is **Not brought over**: request auth and path-variable values, with the requests they belong to. A value in the collection replaces the same value on the endpoint (a re-import's latest value wins). An example is updated in place only when the same Postman request brought it on an earlier import; a teammate's example of the same name is never overwritten, a new one is added beside it. The request's description becomes the endpoint's team notes, and the descriptions of its query params, headers and form fields become the field notes. `Authorization`, `Cookie` and credential-named header rows, credential-named query params (and the one the auth adds), and credential-named body fields (`password`, `token`, `api_key`…) are left off the endpoint (an explicit one would override the project's auth for everyone, or be sent twice; the endpoint keeps its own value) and the done screen counts them. When several requests pair to one endpoint, the preview warns that re-importing adds their examples again. Examples are masked like **Save as Example** (literal credentials, also echoed in a response, become `[redacted]`; a `{{variable}}` or `Bearer {{token}}` value is kept), the collection's variables are added the way a normal import adds them (a name the project already has is unchanged), and the done screen counts both, lists every request left out with its reason and the **Not brought over** line again, and repeats **Copy list**. When some requests had no synced twin, the done screen also offers **Add N as endpoints**, which creates them as hand-made endpoints in the collection's folders in the same project; synced endpoints, the project's settings and its variables are not touched. After a successful click the button goes away and the screen shows **Added N**, with *M already there* when some were skipped as duplicates (same folder and name); a failure shows its message and keeps the button. Untick **Enrich synced endpoints** for the ordinary import described above; it preselects just the requests that enrich would have left out. Environment and globals files are not imported while enriching: import them on their own afterwards.
 - **Coming from Postman** — a one-page word map in the handbook: collection = project, Runner = Workflows, test scripts = Checks and Extractions rules, and where Postboy differs (one Base URL per project, no script engine); see [Coming from Postman](docs/handbook/user-guide/coming-from-postman.md).
 - **Export a project as a Postman collection** — Project Settings → Overview → **Export** (every member, not just editors) → **Export Postman collection** downloads `<project name>.postman_collection.json` (Postman Collection v2.1) plus one `<environment name>.postman_environment.json` per shared environment (never your private `local` environment or your personal overrides; the browser may ask to allow several downloads, and the desktop app where to save each file): the folder tree, every endpoint's method, path, Path Params, Query Params, headers, body, auth and description, its examples as Postman saved responses (with their response headers, and a text body as written), the project description as the collection's description, the Project Default Auth as collection auth, and the project's variables as collection variables — project variables, then the name of every environment variable no project variable already covers. Paths are written as `{{baseUrl}}/path`, with the project's Base URL as the `baseUrl` collection variable (a `{{apiHost}}` Base URL stays a template, so each environment file's `apiHost` picks the host; a variable the Base URL names is always exported with its value, like the Base URL, unless its name looks like a credential, and without any `user:password@` in it unless credentials are included). Variables carry no secret flag, so every value is left empty unless you tick **Include values** (off by default): then each environment file gets that environment's values, and a variable with the same value in every environment gets it in the collection too. A name that looks like a credential (`token`, `secret`, `password`, `passwd`, `auth`, `key`, `credential`) stays empty unless you also tick **Include credentials** (with both ticked, a project variable's value goes in the collection), an environment variable of that kind is never given a collection value, since its value is per environment, and it is typed `secret` in the environment files, so Postman masks it and a Postboy import saves it as the importer's own override. The Base URL is always included, and a credential typed literally into an endpoint's or the project's auth config (a Bearer or custom-scheme token, a Basic password, an OAuth 2.0 client secret) is written empty unless **Include values** and **Include credentials** are both ticked (a `{{variable}}` reference is always kept), as the in-app **What is included?** list says. OAuth 2.0 exports as Postman's Client Credentials or Authorization Code (PKCE, SHA-256) auth, with the token variable as `tokenName`; importing maps both back, and a Postman Authorization Code grant without PKCE imports with PKCE turned on. A Form body is exported as raw JSON (what Send actually sends), and re-imports in Form with each row's type kept; a body the import brought in from Postman form-data (urlencoded, with a `Content-Type: multipart/form-data` header turned off, added by the import when the request had none) goes back out as form-data; a GET or DELETE body isn't exported, since Send doesn't send one either. The same export is also available from the top bar's **Import / Export** menu as **Export to Postman**, which exports the selected project with the Settings defaults (no variable values, no credentials). Importing the files back (above) recreates the same tree and environments.
@@ -442,7 +442,7 @@ docker compose run -d --rm -p 8001:8001 \
 ---
 
 ### Workspace Chrome
-- **Account menu** — the avatar with your initial at the right end of the top bar (its tooltip and the menu's first line are your email) holds Profile, Refresh all data, Toggle theme, Keyboard shortcuts and Log out. The variables button beside it reads **Variables**.
+- **Account menu** — the avatar with your initial at the right end of the top bar (its tooltip and the menu's first line are your email) holds Profile, Refresh all data, Toggle theme, Anime effects (Beta, off by default), Keyboard shortcuts and Log out. The variables button beside it reads **Variables**.
 - **Toggle light/dark theme** — **Toggle theme** in the account menu, or `Alt+Shift+D` / `⌥⇧D`.
 - **Keyboard shortcuts reference** — `?` or **Keyboard shortcuts** in the account menu.
 - **Backend/DB health indicator** — a colored dot in the top bar, shown only when something is wrong (amber = still checking or DB warming up, red = backend offline); nothing shows when all is well. Click it to see details or retry.
diff --git a/docs/handbook/user-guide/auth-accounts.md b/docs/handbook/user-guide/auth-accounts.md
index a50a4d23..0fc4d068 100644
--- a/docs/handbook/user-guide/auth-accounts.md
+++ b/docs/handbook/user-guide/auth-accounts.md
@@ -50,7 +50,7 @@ Click your email in the top-right corner of the workspace header to open your **
 
 ## Logging out
 
-**Log out** is in the account menu at the right end of the workspace's top bar (the avatar with your initial; its tooltip and the menu's first line are your email, and the menu also holds Profile, Refresh all data, Toggle theme and Keyboard shortcuts), and also in the header of the standalone **Profile** and **Admin Users** pages — so you're never stuck needing to navigate back to the workspace just to sign out. It only ends *this* session. (Each browser and the desktop app keep their own session, so you can be signed in on your desktop and on the web at the same time and switch between them without logging in again. Signing in again on the *same* browser replaces only that browser's earlier session.) Logging out hides your open tabs, active environment, and cached data from this browser, so the next person to log in on this machine never sees anything left over from your session — but your own tabs aren't discarded: log back in on the same machine and your working set comes right back. Your device preferences (theme, panel widths) were never session data and are unaffected by logging out either way.
+**Log out** is in the account menu at the right end of the workspace's top bar (the avatar with your initial; its tooltip and the menu's first line are your email, and the menu also holds Profile, Refresh all data, Toggle theme, Anime effects and Keyboard shortcuts), and also in the header of the standalone **Profile** and **Admin Users** pages — so you're never stuck needing to navigate back to the workspace just to sign out. It only ends *this* session. **Anime effects** is a switch in that menu, off by default: it plays a short hit effect on Send and Save, is remembered per browser like the theme, and is greyed out when your device asks for reduced motion. (Each browser and the desktop app keep their own session, so you can be signed in on your desktop and on the web at the same time and switch between them without logging in again. Signing in again on the *same* browser replaces only that browser's earlier session.) Logging out hides your open tabs, active environment, and cached data from this browser, so the next person to log in on this machine never sees anything left over from your session — but your own tabs aren't discarded: log back in on the same machine and your working set comes right back. Your device preferences (theme, panel widths) were never session data and are unaffected by logging out either way.
 
 Logging out does **not** invalidate your access token — it stays usable with the raw-token login method above even after you've logged out. If you want to actually invalidate it (e.g., you think it leaked), use **Regenerate your API token** in your Profile instead.
 
diff --git a/docs/handbook/user-guide/endpoints.md b/docs/handbook/user-guide/endpoints.md
index 3b5cdacf..4ef467ad 100644
--- a/docs/handbook/user-guide/endpoints.md
+++ b/docs/handbook/user-guide/endpoints.md
@@ -24,7 +24,7 @@ Two words that sound similar but mean different things here:
 - An endpoint **managed by sync** (from OpenAPI, in a project with an integration) can't be renamed, moved to another folder or deleted here: its **Delete** is marked **managed by sync** and explains that the next push would bring it back, and its **Edit** dialog and Contract view are read-only except its authentication and its **Notes**, which your team writes and every push keeps (they show as **Team notes** in the Run view, under the endpoint's **Description**). In its Body **Fields**, every request field has a row: a field your team hasn't saved a value for shows the contract's example, else its default, else a plausible value Postboy made up when the sync ran (endpoints synced before this get their samples on the next push; an email address for an `email` field, `15` for `per_page`, a date for a `date` field, a number inside the field's minimum and maximum), muted and marked **sample** (a sparkle icon in a narrow pane). A required field's sample is switched on and an optional one's off. It's sent as shown while it's on, and editing it, or switching an optional one on, makes it your team's value, saved with the endpoint. Switching a field off lasts only for the open tab, because a saved body holds only the rows that are on. Its method, the path in the URL bar and its query parameters' keys can still be changed to try a request, marked by a lock at the start of the address bar (hover or focus it for **Not saved: managed by sync**): **Send** uses them, **Save** doesn't, and reopening the endpoint shows sync's again (query values and on/off still save). See [Project Management](project-management.md).
 - Star an endpoint (from its row's hover actions or context menu) to favorite/pin it — anyone can do this regardless of role, since it's a personal shortcut rather than an edit. A favorited endpoint's star stays visible next to its name at all times.
 - Copy a shareable link to an endpoint with **Copy link**: in the endpoint row's **…** and right-click menus, in an endpoint tab's right-click menu, or as a Search everywhere command while an endpoint tab is open (a "Link copied" toast confirms it). Rename an endpoint from its menus (**Rename** sits above **Details…**, which opens the endpoint's details dialog), with the **Rename** icon on the open row, or by pressing `F2` on the focused row. Opening the link jumps straight to that endpoint's tab with its current, live data — it never restores a saved snapshot, so a link copied today still shows today's state whenever it's opened. Every copy button in Postboy (Copy link, Copy value, Copy JSON path, the response body, cURL, the Base URL) confirms only once the browser has accepted the copy; if the browser blocks clipboard access, a "Couldn't copy" message appears instead of a check. The browser's address bar also stays in sync with whichever endpoint or Project Settings tab you have active as you switch between tabs (Project Settings included, down to its active section), so you can copy it directly at any time instead of using the context menu — though this is a one-way mirror only, so it doesn't add back/forward history for tab switches. A saved Workflow's tab is in it too: its address opens that Workflow, and while a run is expanded in its Run History the address also opens that run expanded. Scratchpad, unsaved Workflow and Example tabs leave the address bar clean.
-- Search your current project's endpoints with `Cmd/Ctrl+K`. Matching is fuzzy — letters just need to appear in order, not consecutively, so a partial or slightly misremembered query (e.g. `tks`) still finds `/tasks`. Folders holding a match open automatically; click a folder (or use `ArrowLeft`/`ArrowRight`) to collapse or re-open it while you skim a long result list — every folder starts open again whenever you open, clear or change the search. From the filter box, `ArrowDown` moves focus to the first matching endpoint (then `ArrowUp`/`ArrowDown` walk the tree, and `ArrowUp` walks back up through folders to the filter box) and `Enter` opens the first result shown. A named endpoint's tooltip shows its method, path and name, and a result the filter matched only through its path shows that path beside the name. The filter also narrows the sidebar's **Resources** section to Resources whose name matches, and its header shows how many match (e.g. `3 of 43`). A project with more than 20 Resources starts with that section collapsed; click the **Resources** header to open or close it, and a filter opens it to show the matches. To search **everything** instead, press `Shift` twice (anywhere outside a text field) or `Cmd/Ctrl+Shift+K` to open **Search everywhere** — a centered overlay that searches every project you're a member of, reachable regardless of the sidebar's width or collapsed state. One list covers Endpoints, Resources, Workflows, environment variables, your own Global variables, Environments, Projects and commands, ranked by how well each matches (an exact name first, then names starting with what you typed, then names containing it, then scattered letters), each row labeled with its type and project; an endpoint also shows its path and a variable its environment, never its value (environment variables are searched once you've typed at least two characters). Words can be typed in any order, method included (`stats orders`, `POST invoices`, `cancel invoices`, `variables open`); when two results match about equally the open project's comes first, but an exact name from another project still wins. The first result is marked and `Enter` opens it; opening a request puts the cursor in its address field. `Enter` does what fits: an endpoint opens, a Resource opens its field manager, a Workflow opens in Run view, a variable opens the **Variables** panel on its environment (or the Global tab) with that row focused, an environment is activated, a project opens its Settings tab. The commands are **Send request** (the open request tab — it shows the method and URL it would send), **Run workflow** (the open or last-opened Workflow), **Switch environment** (pick one of the selected project's environments; `Backspace` in the empty field goes back), and **New request** (the quick request tab; also found by typing *quick* or *scratchpad*), **New endpoint**, **New folder** (expands a collapsed project in the sidebar and opens its new-folder row with the cursor in it), **Project settings**, **Open variables**, **Log out** (also found by *sign out*; asks first when tabs have unsaved changes, as the top-bar button does), New project, Toggle theme, Keyboard shortcuts, plus **Import Postman / OpenAPI**, **Import cURL** and **Export to Postman** (the same wording as the top bar's **Import** menu; **Export to Postman** appears only when a project is selected and downloads its files with the Settings defaults, then toasts "Exported <file name>"); Send and Run ask the same once-per-login production confirmation as their buttons, and the first three appear only when there's something to act on; New endpoint, New folder and Project settings appear only while a project is open, and New endpoint and New folder only for members who may edit it. Results are keyboard-navigable: press `ArrowDown` from the search field to focus the first result, then `ArrowUp`/`ArrowDown` to move between results (`ArrowUp` on the first result returns focus to the search field), `Enter` to select, or `Escape` to close. With the field empty it lists your 5 most recently opened endpoints, your 5 newest **My recent sends** (each with its project name; click one to load that request into Run, see [History](history.md)), up to 8 of your own **Recent searches** (newest first — click one to re-run it) and the commands, including **Reopen closed tab** once you have closed a tab. The empty box's footer reads `↑↓ move · Enter open`.
+- Search your current project's endpoints with `Cmd/Ctrl+K`. Matching is fuzzy — letters just need to appear in order, not consecutively, so a partial or slightly misremembered query (e.g. `tks`) still finds `/tasks`. Folders holding a match open automatically; click a folder (or use `ArrowLeft`/`ArrowRight`) to collapse or re-open it while you skim a long result list — every folder starts open again whenever you open, clear or change the search. From the filter box, `ArrowDown` moves focus to the first matching endpoint (then `ArrowUp`/`ArrowDown` walk the tree, and `ArrowUp` walks back up through folders to the filter box) and `Enter` opens the first result shown. A named endpoint's tooltip shows its method, path and name, and a result the filter matched only through its path shows that path beside the name. The filter also narrows the sidebar's **Resources** section to Resources whose name matches, and its header shows how many match (e.g. `3 of 43`). A project with more than 20 Resources starts with that section collapsed; click the **Resources** header to open or close it, and a filter opens it to show the matches. To search **everything** instead, press `Shift` twice (anywhere outside a text field) or `Cmd/Ctrl+Shift+K` to open **Search everywhere** — a centered overlay that searches every project you're a member of, reachable regardless of the sidebar's width or collapsed state. One list covers Endpoints, Resources, Workflows, environment variables, your own Global variables, Environments, Projects and commands, ranked by how well each matches (an exact name first, then names starting with what you typed, then names containing it, then scattered letters), each row labeled with its type and project; an endpoint also shows its path and a variable its environment, never its value (environment variables are searched once you've typed at least two characters). Words can be typed in any order, method included (`stats orders`, `POST invoices`, `cancel invoices`, `variables open`); when two results match about equally the open project's comes first, but an exact name from another project still wins. The first result is marked and `Enter` opens it; opening a request puts the cursor in its address field. `Enter` does what fits: an endpoint opens, a Resource opens its field manager, a Workflow opens in Run view, a variable opens the **Variables** panel on its environment (or the Global tab) with that row focused, an environment is activated, a project opens its Settings tab. The commands are **Send request** (the open request tab — it shows the method and URL it would send), **Run workflow** (the open or last-opened Workflow), **Switch environment** (pick one of the selected project's environments; `Backspace` in the empty field goes back), and **New request** (the quick request tab; also found by typing *quick* or *scratchpad*), **New endpoint**, **New folder** (expands a collapsed project in the sidebar and opens its new-folder row with the cursor in it), **Project settings**, **Open variables**, **Log out** (also found by *sign out*; asks first when tabs have unsaved changes, as the top-bar button does), New project, Toggle theme, Toggle anime effects, Keyboard shortcuts, plus **Import Postman / OpenAPI**, **Import cURL** and **Export to Postman** (the same wording as the top bar's **Import** menu; **Export to Postman** appears only when a project is selected and downloads its files with the Settings defaults, then toasts "Exported <file name>"); Send and Run ask the same once-per-login production confirmation as their buttons, and the first three appear only when there's something to act on; New endpoint, New folder and Project settings appear only while a project is open, and New endpoint and New folder only for members who may edit it. Results are keyboard-navigable: press `ArrowDown` from the search field to focus the first result, then `ArrowUp`/`ArrowDown` to move between results (`ArrowUp` on the first result returns focus to the search field), `Enter` to select, or `Escape` to close. With the field empty it lists your 5 most recently opened endpoints, your 5 newest **My recent sends** (each with its project name; click one to load that request into Run, see [History](history.md)), up to 8 of your own **Recent searches** (newest first — click one to re-run it) and the commands, including **Reopen closed tab** once you have closed a tab. The empty box's footer reads `↑↓ move · Enter open`.
 - **More keys for common moves** (the full list, with Postman's key for each action, is the in-app **Keyboard shortcuts** dialog, opened with `?`): `Alt+Shift+E` / `⌥⇧E` opens New Endpoint (members who may edit; with no project open it says *Open a project first*, without edit rights *View only: can't add endpoints here*), `Alt+Shift+[` and `Alt+Shift+]` go to the previous and next open tab, `Alt+Shift+1` to `Alt+Shift+4` switch an endpoint tab between Run, Contract, Examples and History (plain `Alt+1`–`Alt+4` stay the browser's own tab switch), `Alt+Shift+F` turns the full-screen response on and off (only on views that have one), and `Alt+Shift+J` / `⌥⇧J` moves focus from the sidebar to the request, then to the response (also in the Scratchpad), skipping an area that isn't shown. The first `Tab` on the workspace shows a **Skip to request** link: `Enter` jumps to the address field (or to the main area when the open tab has none). On a Mac, `⌥⇧1`–`⌥⇧4` and `⌥⇧[` / `⌥⇧]` type their character inside a text field and switch only outside one; the letter keys fire there as before.
 - **Importing existing work**: the dropdown in the top bar (its button reads **Import**; its accessible name is **Import / Export**; Search everywhere finds the same three entries) has three entries: **Import Postman / OpenAPI**, **Import cURL**, and **Export to Postman**. **Import Postman / OpenAPI** imports a whole Postman-format collection, or an OpenAPI file (see [Project Management](project-management.md#importing-an-openapi-file)) (it shows you a preview of everything it's about to create before touching anything, and lets you confirm before creating anything). Drop files onto the dialog or pick them with **Browse files**; `.json` is accepted in any letter case. A file that isn't `.json` is named as skipped (an alert in the dialog when nothing is left to import, a toast when other files still import), invalid JSON names the file with the line and column of the mistake, and a file Postboy doesn't recognise is named too; every message says Postman Collection v2.0 or v2.1. The preview's confirm button counts what it will create (**Import 17 requests**, counting only the requests you leave checked; **Enrich** when you add to a synced project; plain **Import** for a file with no requests, such as an environment file). If the preview can't read a file, its error has a **Choose another file** button that closes the preview and reopens the file picker. Under the tree, a **What changes** box lists everything the import leaves out or brings in differently, in three groups — **Dropped**, **Changed** and **Kept with a caveat** — each line naming the requests it happens to (five names, then *and N more*): pre-request and test scripts (Postboy runs no scripts; to save a value from a response, use the request's **Extractions** tab — a request's test-script line that already does that, such as `pm.environment.set('accessToken', pm.response.json().token)` or `jsonData.data.token` after `var jsonData = pm.response.json()`, imports as a saved Extractions rule, listed under Changed: `pm.environment`, `pm.collectionVariables` and `pm.variables` save to the active environment, `pm.globals` to your Globals; nothing in the script runs, and any other code in it is still dropped), GraphQL and binary (file) bodies, form-data file fields, header/param/body-field descriptions, folder descriptions (and the collection's description when you import into an existing project — a new project takes it as its Description) are dropped; a HEAD, OPTIONS or other method Postboy doesn't have imports as GET, a form-data body as x-www-form-urlencoded (with its `Content-Type: multipart/form-data` header turned off), disabled body fields as enabled, and auth Postboy can't represent as Inherit from Project; folder auth copied onto each request (collection auth too, when you import into an existing project) and a leading `/api` moved into the Base URL are kept with a caveat. The box follows the endpoints you leave checked; the done screen repeats it as **What changed** for what was actually imported, leaving out duplicates **Ignore duplicate endpoints** skipped; two requests with the same name are shown with their folder (`Admin / Login`); and **Copy list** copies it as plain text to keep or share. The preview lists the collection's full folder/endpoint tree with a checkbox per item, so you can uncheck individual endpoints or entire folders to import only part of a collection instead of all of it — a folder's checkbox shows checked, unchecked, or a dash (indeterminate) depending on how many of its own endpoints are selected, and everything starts selected. The preview grows to fit what it shows — only the folder/endpoint list scrolls, and only when the collection is taller than the window — and it can be resized by dragging any edge or corner, or maximized to fill the window. Every selected endpoint and saved example — including each example's captured request headers and body, not just its response — imports in full (an example's Form/x-www-form-urlencoded body keeps every row's real value; rows Postman had disabled are left out, since they weren't part of the request that example recorded, and so are form-data file fields; its response headers come across, and a response body that isn't JSON — a 429's text, a CSV, an HTML page — is kept as text; examples keep the collection's order, and a response header listed twice, such as two `Set-Cookie` lines, keeps only its last value, which **What changes** lists), and a request's own headers also land on the endpoint's own Headers tab, keeping whatever enabled/disabled state Postman had them in rather than silently dropping a disabled header. Every project member can read examples, so a plain import stores them masked the way **Save as Example** does: `Authorization`, `Cookie`, credential-named headers, query params and body fields, and `Set-Cookie` response headers become `[redacted]`, while a `{{variable}}` is kept (in headers, params, bodies and the example URL's query string). The preview's **What changes** box lists each request with an example masked, under "Example credentials masked as [redacted]". A request's form-data or x-www-form-urlencoded body imports as **x-www-form-urlencoded** — Postboy has no multipart body, and urlencoded is the closest format it can send. Every row's real value comes across, and `{{variables}}` in a row resolve on Send like anywhere else; a form-data file field is left out of the body and the request DTO, since Postboy can't send a file; an enabled `Content-Type: multipart/form-data` header is imported turned off, since it no longer describes the body, and a form-data request with no Content-Type header of its own gets that header, turned off, so an export sends it as form-data again; and a row Postman had marked disabled still imports (enabled) rather than being dropped, since the Body editor doesn't have a per-row disabled toggle to restore it into; if the same key appears more than once, each row is sent. A request's Postman Path Variables (the values Postman shows for `:name` segments like `/cart/:cart`) land on the endpoint's Path Params. Every imported endpoint's Auth defaults to "Inherit from Project" — the same default any endpoint gets when created any other way — unless Postman carried something worth keeping: a Bearer token, a Basic username and password, an API Key whose value is a `{{variable}}` (sent in a header or the query string, as Postman had it), an OAuth 2.0 Client Credentials or Authorization Code config (Authorization Code always gets PKCE), or an explicit per-request "No Auth" — the real values are carried through, not just the auth type. Auth configured once at the collection root becomes the new project's Project Default Auth, and every request that inherited it stays on "Inherit from Project". Auth set on a Postman folder is copied onto each request beneath it that doesn't set its own, since Postboy folders don't carry auth; when you import into an existing project, collection-root auth is copied the same way and the project's own Default Auth is left alone. Anything else (OAuth 1.0, an OAuth 2.0 Password or Implicit grant, Digest, an API Key typed as a literal value rather than a variable, ...) falls back to Inherit rather than silently becoming "no auth" — the preview's **What changes** box names these requests under **Changed** so you can set a matching Project Default Auth or reconfigure them individually. A request's query parameters from Postman's Params tab land on the endpoint's Query Params (a disabled one stays disabled) rather than staying in the path, and its description comes across as the endpoint's description. When a collection variable supplies the Base URL (`baseUrl`, `base_url`, `host`, `apiUrl` or a similar name holding a URL, or a `baseUrl` holding a `{{variable}}` template), a path that starts with that variable imports relative to it and is otherwise left as written — `{{base_url}}/api/users` becomes `/api/users`. A `baseUrl` variable becomes the new project's Base URL rather than a project variable (`baseUrl` is reserved for the Base URL). The collection's own variables (the collection's **Variables** in Postman) are added to **every environment** with their values, so you find and edit them on the Variables panel's **Project** tab: a variable an environment already has keeps its value — importing the same collection again changes nothing — a name the project already has as a project variable is left alone, one with no value that is one of your own Global variables is left out (an empty value would blank your Global out), an environment created from an environment file starts with the collection's values (its own values winning, as in Postman), and a project with no environment and no environment file gets them as project variables instead. **Environment and globals files:** choose any number of Postman environment files with the collection, or on their own (they then go into the project selected in the sidebar unless you pick another), plus a globals file; the preview lists each one with its variable count. Each environment file fills the project's environment with exactly the same name, or creates one: a value the environment already has is never overwritten, only a variable with no value is filled in, so importing the same files again changes nothing, and a key it adds goes to every environment with no value, like any environment key. A Postman **secret** value (one Postman masks) never becomes a value your teammates can read: the environment gets the variable with no value, and the value is saved as your own **override for that environment** (Variables panel → Global tab → My values for this project), unless the environment already had a value for it or you already have an override there. The preview counts each environment's secrets, and the done screen says how many were saved and names any it couldn't save. **Each environment's host:** when the requests reach their host through a variable an environment file sets (`{{baseUrl}}/users`, `{{base_url}}/users`, `{{host}}/api/users`), the Base URL becomes that variable (`{{base_url}}`, `{{host}}/api`), so Send goes to the host of the environment you select. `baseUrl` is reserved for the Base URL itself, so an environment's `baseUrl` is saved as its **`apiHost`** and the Base URL becomes `{{apiHost}}`, the same variable a Source Sync push uses. An environment whose file sets no host keeps the collection's. A new project gets that Base URL straight away. An existing project gets it only while its Base URL is empty; one you already set is left alone, and the done screen says how to switch it to `{{apiHost}}` in Project Settings. When no environment file sets the host (for `baseUrl`, only an environment `baseUrl` counts), or the collection's `baseUrl` is itself a template such as `https://{{host}}/api` that already follows the environment, the Base URL is the collection's own as before. A new project made by the import keeps only the environments the files name, instead of the empty `development` and `production` it would otherwise start with. A globals file goes to your own **Global variables**, also filling only the ones with no value (a `baseUrl` is left out, since a Global `baseUrl` would replace every project's Base URL), and needs no project at all. The first environment file's environment is selected for you when the import finishes, and the done screen lists the environments it created, the ones it only filled in, and the one it selected. An environment file named `local` is created as **local (imported)**, since `local` is reserved for each member's private local environment, and the done screen says so. The done screen names any it couldn't save in every environment. Every other `{{variable}}` the imported requests use — in a path, a query param, header or path-param value, a body, an auth field, or a new project's Base URL and Default Auth — is added with **no value to every environment** that doesn't have it yet, the same way an OpenAPI import does, so it's waiting on the Variables panel's **Project** tab for you to fill in instead of turning up unresolved on the first Send (a project with no environment gets it as a project variable instead). It's skipped when every environment already has it (including an environment file imported alongside), when the project already has it as a project variable — an empty environment value would shadow it — or when it's one of your own Global variables, which an empty value would blank out. Nothing that exists is changed, importing the same collection again adds nothing new, and the done screen counts them under **Variables to fill in** — and names any it couldn't add (a key the server refused), or the ones to check by hand if it couldn't read the project's existing variables; the rest of the import is kept either way. Header and query-param names, and examples, aren't scanned, since they're never resolved. When no Base URL could be detected — in practice, when the collection's base-URL variable has no usable value — a path's leading `{{base_url}}/api/...` prefix is stripped down to just the resource path automatically (e.g. `{{base_url}}/api/users` → `/users`), which lines up with a Project Base URL set to `https://your-domain.com/api`. Only a leading `api` segment goes, so `/docs/api` stays as it is; an absolute URL such as `https://legacy.example.com/v1/reports/api/summary` always keeps its own host and path; and when two different variables come before `/api` (`{{base_url}}/api/users`, `{{auth_url}}/api/login`) neither is stripped, so neither request loses its host. When a Base URL was detected, nothing beyond it is stripped: `https://host/api/users` under a Base URL of `https://host` stays `/api/users`. Response Resources are only created if you check "Create resources from example responses" in the preview (off by default). When you choose **Add to existing project** as the destination, an **Ignore duplicate endpoints** checkbox appears (on by default): with it checked, any selected endpoint the project already has with the same name in the same folder path is skipped, and the rest are added to the project's matching folders instead of a second copy of each folder — nothing already in the project is changed, and the done screen shows how many duplicates were skipped; the project picker lists only projects you may edit. Once the import finishes into a new project, the done screen warns if it couldn't detect a Base URL in the collection, and offers an **Open first endpoint** button so you're not left looking at an empty project. **Import cURL** (`Cmd/Ctrl+Shift+U`) imports a single request from a pasted cURL command. As you paste, a preview shows the method, URL, query params, headers and body it found; a JSON body is shown in the **Readable** view (the same tree as the Run view's response: quoted keys, fold arrows), with its exact JSON one click away on the **JSON** toggle. `-F`/`--form` text parts and `--data-urlencode` (without `-G`) come in as the urlencoded body, `-F` file parts are left out and the preview shows a **Files skipped** chip naming them. **Into a project with an integration (Source Sync), the import enriches instead of creating.** Choosing **Add to existing project** and a project that has an integration shows **Enrich synced endpoints** (on by default; Import waits until Postboy knows whether the project is synced, so a slow or failed check never falls back to creating copies): each Postman request is matched to a synced endpoint by method and path, and only its examples, its query, header and body values and its descriptions are added to that endpoint's team layer, and a request's token-saving test script lands as an **Extractions** rule when the endpoint has no rule for that variable yet (an existing rule is never replaced), so a login chain keeps working. Nothing is created, and the contract, names and folders are not touched, so the next push never clashes with it. The preview lists **Matched** requests, each with a checkbox (untick one to leave it out) and what it adds (**replaces Team notes** when the endpoint already has notes), **Pick a match** for a request that fits several endpoints equally (choose one, or leave it out) and every request with **No match**, which is skipped, never created as a copy, in a scrollable list with **Copy list**. A line names what is **Not brought over**: request auth and path-variable values, with the requests they belong to. A value in the collection replaces the same value on the endpoint (a re-import's latest value wins). An example is updated in place only when the same Postman request brought it on an earlier import; a teammate's example of the same name is never overwritten, a new one is added beside it. The request's description becomes the endpoint's team notes, and the descriptions of its query params, headers and form fields become the field notes. `Authorization`, `Cookie` and credential-named header rows, credential-named query params (and the one the auth adds), and credential-named body fields (`password`, `token`, `api_key`…) are left off the endpoint (an explicit one would override the project's auth for everyone, or be sent twice; the endpoint keeps its own value) and the done screen counts them. When several requests pair to one endpoint, the preview warns that re-importing adds their examples again. Examples are masked like **Save as Example** (literal credentials, also echoed in a response, become `[redacted]`; a `{{variable}}` or `Bearer {{token}}` value is kept), the collection's variables are added the way a normal import adds them (a name the project already has is unchanged), and the done screen counts both, lists every request left out with its reason and the **Not brought over** line again, and repeats **Copy list**. When some requests had no synced twin, the done screen also offers **Add N as endpoints**, which creates them as hand-made endpoints in the collection's folders in the same project; synced endpoints, the project's settings and its variables are not touched. After a successful click the button goes away and the screen shows **Added N**, with *M already there* when some were skipped as duplicates (same folder and name); a failure shows its message and keeps the button. Untick **Enrich synced endpoints** for the ordinary import described above; it preselects just the requests that enrich would have left out. Environment and globals files are not imported while enriching: import them on their own afterwards.
 - **Exporting to Postman**: Project Settings → Overview → **Export Postman collection** downloads the whole project as a Postman Collection v2.1 file plus one Postman environment file per environment — see [Project Management](project-management.md#export-as-a-postman-collection). The same export is also available from the top bar: **Import / Export** → **Export to Postman**, which exports the selected project with the Settings defaults (no variable values, no credentials, and so no typed Bearer token, Basic password or client secret; the **Include values** and **Include credentials** checkboxes stay on the Overview tab). Importing those files back recreates the same folders, endpoints, auth, examples and environments.
diff --git a/docs/handbook/user-guide/visual-guide-endpoints-and-contract.md b/docs/handbook/user-guide/visual-guide-endpoints-and-contract.md
index 045a1451..fed964ec 100644
--- a/docs/handbook/user-guide/visual-guide-endpoints-and-contract.md
+++ b/docs/handbook/user-guide/visual-guide-endpoints-and-contract.md
@@ -94,7 +94,7 @@ Matching is fuzzy — letters just need to appear in order, not consecutively. P
 Pressing `Shift` twice (or `Cmd/Ctrl+Shift+K`) opens a separate, bigger **Search everywhere** — a
 centered overlay that searches *every* project you're a member of in one ranked list (words in any order, method included): Endpoints,
 Resources, Workflows, variables, Environments and Projects, plus commands (Send request, Run workflow,
-Switch environment, Reopen closed tab once a tab has been closed, New request, New endpoint, New folder, Project settings, Open variables, Log out, New project, Toggle theme, Keyboard shortcuts, Import Postman / OpenAPI, Import cURL, and Export to Postman when a project is selected). With the box empty it also lists your 5 newest **My recent sends**; click one to load that request into Run. This automation session couldn't reliably
+Switch environment, Reopen closed tab once a tab has been closed, New request, New endpoint, New folder, Project settings, Open variables, Log out, New project, Toggle theme, Toggle anime effects, Keyboard shortcuts, Import Postman / OpenAPI, Import cURL, and Export to Postman when a project is selected). With the box empty it also lists your 5 newest **My recent sends**; click one to load that request into Run. This automation session couldn't reliably
 trigger its keyboard shortcut headlessly, so it isn't pictured here — see
 [the endpoints guide](endpoints.md#1-creating-and-organizing-endpoints) for the full behavior.
 </details>
diff --git a/docs/handbook/user-guide/visual-guide-getting-started.md b/docs/handbook/user-guide/visual-guide-getting-started.md
index 0631b7e3..b963ceba 100644
--- a/docs/handbook/user-guide/visual-guide-getting-started.md
+++ b/docs/handbook/user-guide/visual-guide-getting-started.md
@@ -215,7 +215,7 @@ provisioning step.
 
 ## 5. Signing out
 
-**Log out** lives in the account menu: click your avatar in the top-right corner of the workspace header (the menu's first line is your email, and it also holds Profile, Refresh all data, Toggle theme and Keyboard shortcuts). The screenshot below predates the menu and shows the old side-by-side email and button:
+**Log out** lives in the account menu: click your avatar in the top-right corner of the workspace header (the menu's first line is your email, and it also holds Profile, Refresh all data, Toggle theme, Anime effects and Keyboard shortcuts). The screenshot below predates the menu and shows the old side-by-side email and button:
 
 ![Close-up of the top bar's user area, showing an email address and a Log out button](images/getting-started/21-topbar-logout-button.png)
 
diff --git a/docs/product/features.md b/docs/product/features.md
index 3a261253..8fb355f4 100644
--- a/docs/product/features.md
+++ b/docs/product/features.md
@@ -3,7 +3,8 @@
 What a user can do in Postboy today, in user terms, with the job each feature serves. One line per capability; the handbook (`docs/handbook/user-guide/`) and README Feature Guide hold the detail. Add a line when a slice ships a user-visible capability, and mark a line when a later change alters it.
 
 ## Accounts and projects
-- **A labelled top bar with an account menu** (UX-top-bar-labels): the variables button is labelled **Variables**. Profile, Refresh all data, Toggle theme, Keyboard shortcuts and Log out live in an avatar menu at the right end (the tooltip and the menu's first line are your email). The status dot appears only when the backend can't be reached, is still being checked or the database is warming up.
+- **A labelled top bar with an account menu** (UX-top-bar-labels): the variables button is labelled **Variables**. Profile, Refresh all data, Toggle theme, Anime effects (Beta), Keyboard shortcuts and Log out live in an avatar menu at the right end (the tooltip and the menu's first line are your email). The status dot appears only when the backend can't be reached, is still being checked or the database is warming up.
+- **Anime effects (Beta, off by default)** (SAKUGA-FX a): a switch under Toggle theme and in Search everywhere; Send and Save play a short per-world hit effect; nothing plays under reduced motion. (auth-accounts)
 - **Invite-only accounts, password or raw-token login, long sessions** — get a team in without public sign-up. (auth-accounts)
 - **A sign-in screen that reacts** (LOGIN-STAGE-MOTION a–c): the disc pulses while signing in, the card shakes and the disc dims on a failed attempt, success opens the disc like a garage-door eyelid whose light fills the screen and fades onto the workspace, and the disc's theme switch grows the new theme as a circle out of it; nothing moves under reduced motion (the success light is a plain fade). (auth-accounts)
 - **Scenery to spot on the sign-in screen** (LOGIN-STAGE-MOTION d): the desert gains a windmill, a mail rider on the ridge, a telegraph line carrying a request, cacti that flower by day, a signpost, a skull, a campfire lit at night, vultures and a dust devil; space gains a ringed planet, a black hole, a drifting station, duel cards, a space whale, ships out of the warp, asteroids and a request log; the layers shift with the mouse and the desert sand dodges the pointer; it pauses when the tab is in the background and stands still under reduced motion. (auth-accounts)
diff --git a/frontend/src/components/ui/dropdown-menu.tsx b/frontend/src/components/ui/dropdown-menu.tsx
index 478fcfb7..ab85be15 100644
--- a/frontend/src/components/ui/dropdown-menu.tsx
+++ b/frontend/src/components/ui/dropdown-menu.tsx
@@ -90,6 +90,30 @@ function DropdownMenuRadioItem({ className, children, ...props }: MenuPrimitive.
   )
 }
 
+/** A setting switched on or off in a menu, ticked while it is on; the menu stays open so the
+ *  tick is visible. The tick sits on the right so the item's icon lines up with the others'. */
+function DropdownMenuCheckboxItem({ className, children, ...props }: MenuPrimitive.CheckboxItem.Props) {
+  return (
+    <MenuPrimitive.CheckboxItem
+      data-slot="dropdown-menu-checkbox-item"
+      className={cn(
+        'relative flex cursor-default select-none items-center gap-2 rounded-md px-2 py-1.5 text-xs outline-none',
+        'focus:bg-accent focus:text-accent-foreground',
+        'data-disabled:pointer-events-none data-disabled:opacity-50',
+        className,
+      )}
+      {...props}
+    >
+      {children}
+      <span className="ml-auto flex size-3 items-center justify-center" aria-hidden="true">
+        <MenuPrimitive.CheckboxItemIndicator>
+          <Check size={12} />
+        </MenuPrimitive.CheckboxItemIndicator>
+      </span>
+    </MenuPrimitive.CheckboxItem>
+  )
+}
+
 function DropdownMenuSeparator({ className, ...props }: React.ComponentProps<'div'>) {
   return (
     <div
@@ -109,5 +133,6 @@ export {
   DropdownMenuGroupLabel,
   DropdownMenuRadioGroup,
   DropdownMenuRadioItem,
+  DropdownMenuCheckboxItem,
   DropdownMenuSeparator,
 }
diff --git a/frontend/src/components/workspace/CommandPalette.animeEffects.test.tsx b/frontend/src/components/workspace/CommandPalette.animeEffects.test.tsx
new file mode 100644
index 00000000..040a21d6
--- /dev/null
+++ b/frontend/src/components/workspace/CommandPalette.animeEffects.test.tsx
@@ -0,0 +1,85 @@
+import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
+import { screen } from '@testing-library/react'
+import userEvent from '@testing-library/user-event'
+import { renderWithProviders } from '@/test/renderWithProviders'
+import { useAuthStore } from '@/lib/authStore'
+import { useUIStore, resetUIStore } from '@/lib/store'
+import { mockUser } from '@/test/handlers'
+import { stopEffects } from '@/lib/sakuga'
+import { CommandPalette } from './CommandPalette'
+
+vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn(), info: vi.fn() } }))
+
+vi.mock('@/lib/sakuga', () => ({ playEffect: vi.fn(), stopEffects: vi.fn() }))
+
+const REDUCED_MOTION_QUERY = {
+  matches: true,
+  media: '',
+  addEventListener: vi.fn(),
+  removeEventListener: vi.fn(),
+  addListener: vi.fn(),
+  removeListener: vi.fn(),
+}
+
+function renderPalette() {
+  useAuthStore.setState({ token: 'valid-token', user: mockUser })
+  const onOpenChange = vi.fn()
+  const rendered = renderWithProviders(<CommandPalette open onOpenChange={onOpenChange} />)
+  return { onOpenChange, ...rendered }
+}
+
+async function typeAnime(user: ReturnType<typeof userEvent.setup>) {
+  await user.type(screen.getByRole('textbox', { name: /search everywhere/i }), 'anime')
+}
+
+describe('CommandPalette Anime effects', () => {
+  beforeEach(() => {
+    resetUIStore()
+    vi.mocked(stopEffects).mockClear()
+  })
+
+  afterEach(() => {
+    vi.unstubAllGlobals()
+  })
+
+  it('Toggle anime effects turns the setting on and closes', async () => {
+    const user = userEvent.setup()
+    const { onOpenChange } = renderPalette()
+    await typeAnime(user)
+
+    await user.click(await screen.findByRole('button', { name: /toggle anime effects/i }))
+
+    expect(useUIStore.getState().animeEffects).toBe(true)
+    expect(localStorage.getItem('animeEffects')).toBe('on')
+    expect(stopEffects).not.toHaveBeenCalled()
+    expect(onOpenChange).toHaveBeenCalledWith(false)
+  })
+
+  it('turning it off stops effects', async () => {
+    const user = userEvent.setup()
+    useUIStore.setState({ animeEffects: true })
+    renderPalette()
+    await typeAnime(user)
+
+    const row = await screen.findByRole('button', { name: /toggle anime effects/i })
+    // The palette has no tick, so the row says in words whether the setting is on.
+    expect(row).toHaveTextContent('On')
+
+    await user.click(row)
+    expect(useUIStore.getState().animeEffects).toBe(false)
+    expect(stopEffects).toHaveBeenCalledTimes(1)
+  })
+
+  it('is listed only without reduced motion', async () => {
+    const user = userEvent.setup()
+    const first = renderPalette()
+    await typeAnime(user)
+    expect(await screen.findByRole('button', { name: /toggle anime effects/i })).toBeInTheDocument()
+    first.unmount()
+
+    vi.stubGlobal('matchMedia', vi.fn().mockReturnValue(REDUCED_MOTION_QUERY))
+    renderPalette()
+    await typeAnime(user)
+    expect(screen.queryByRole('button', { name: /toggle anime effects/i })).not.toBeInTheDocument()
+  })
+})
diff --git a/frontend/src/components/workspace/CommandPalette.tsx b/frontend/src/components/workspace/CommandPalette.tsx
index e69e3ddc..1321c344 100644
--- a/frontend/src/components/workspace/CommandPalette.tsx
+++ b/frontend/src/components/workspace/CommandPalette.tsx
@@ -14,11 +14,13 @@ import { useProjectList } from '@/features/projects/queries/useProjectList'
 import { useScenarioSuiteList } from '@/features/scenarios/queries/useScenarioSuiteList'
 import { useLoginSwitch } from '@/hooks/useLoginSwitch'
 import { useLoadRecentSend } from '@/hooks/useLoadRecentSend'
+import { usePrefersReducedMotion } from '@/hooks/usePrefersReducedMotion'
 import { formatRelativeTime } from '@/lib/formatTime'
 import { sendStatusClass, sendTooltip } from '@/lib/recentSends'
 import { activeLoginOf } from '@/lib/authAreas'
 import { ActionIcon, GlobalSearchResults, SearchResultRow } from '@/features/endpoints/components/GlobalSearchResults'
 import {
+  ANIME_EFFECTS_ACTION,
   BASE_ACTIONS,
   PRESELECT_FIRST_ROW,
   handleResultListKeyDown,
@@ -27,6 +29,7 @@ import {
   type VariableSearchHit,
 } from '@/lib/searchEverywhere'
 import { fuzzyScore } from '@/lib/fuzzyMatch'
+import { stopEffects } from '@/lib/sakuga'
 import type { Endpoint } from '@/types/endpoint'
 import type { Resource } from '@/types/resource'
 import { ApiError } from '@/lib/api'
@@ -72,6 +75,9 @@ export function CommandPalette({ open, onOpenChange, onLogout }: CommandPaletteP
 
   const theme = useUIStore((s) => s.theme)
   const toggleTheme = useUIStore((s) => s.toggleTheme)
+  const animeEffects = useUIStore((s) => s.animeEffects)
+  const setAnimeEffects = useUIStore((s) => s.setAnimeEffects)
+  const prefersReducedMotion = usePrefersReducedMotion()
   const selectedProjectId = useUIStore((s) => s.selectedProjectId)
   const setSelectedProject = useUIStore((s) => s.setSelectedProject)
   const openTab = useUIStore((s) => s.openTab)
@@ -160,7 +166,13 @@ export function CommandPalette({ open, onOpenChange, onLogout }: CommandPaletteP
           { id: 'export-postman' as const, label: 'Export to Postman', detail: selectedProject.name },
         ]
       : []),
-    ...BASE_ACTIONS,
+    // Listed right after Toggle theme, and only when it would do something: under reduced
+    // motion nothing plays, so the command is left out rather than toggling into silence.
+    ...BASE_ACTIONS.flatMap((a) =>
+      a.id === 'toggle-theme' && !prefersReducedMotion
+        ? [a, { ...ANIME_EFFECTS_ACTION, detail: animeEffects ? 'On' : 'Off' }]
+        : [a],
+    ),
     ...(onLogout ? [{ id: 'log-out' as const, label: 'Log out', keywords: ['sign out', 'logout'] }] : []),
   ]
 
@@ -257,6 +269,11 @@ export function CommandPalette({ open, onOpenChange, onLogout }: CommandPaletteP
       return
     }
     if (actionId === 'toggle-theme') toggleTheme()
+    else if (actionId === 'toggle-anime-effects') {
+      const on = !animeEffects
+      setAnimeEffects(on)
+      if (!on) stopEffects()
+    }
     else if (actionId === 'reopen-closed-tab') reopenClosedTab()
     else if (actionId === 'open-shortcuts') triggerShortcutsDialog()
     else if (actionId === 'copy-link') {
diff --git a/frontend/src/components/workspace/TopBar.animeEffects.test.tsx b/frontend/src/components/workspace/TopBar.animeEffects.test.tsx
new file mode 100644
index 00000000..e7fc1b99
--- /dev/null
+++ b/frontend/src/components/workspace/TopBar.animeEffects.test.tsx
@@ -0,0 +1,97 @@
+import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
+import { fireEvent, screen } from '@testing-library/react'
+import userEvent from '@testing-library/user-event'
+import { renderWithProviders } from '@/test/renderWithProviders'
+import { useAuthStore } from '@/lib/authStore'
+import { useUIStore, resetUIStore } from '@/lib/store'
+import { mockUser } from '@/test/handlers'
+import { stopEffects } from '@/lib/sakuga'
+import { TopBar } from './TopBar'
+
+vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn(), info: vi.fn() } }))
+
+vi.mock('@/lib/sakuga', () => ({ playEffect: vi.fn(), stopEffects: vi.fn() }))
+
+/** The settled hover text of the Anime effects row (docs/plans/SAKUGA-FX-a3b.md, On-screen text). */
+const ANIME_TOOLTIP = 'Sakuga-style hit effects on Send, Save and Workflow runs. Off by default.'
+const REDUCED_MOTION_TOOLTIP = 'Unavailable: your device is set to reduce motion.'
+
+function renderTopBar() {
+  return renderWithProviders(<TopBar />)
+}
+
+async function openAccountMenu(user: ReturnType<typeof userEvent.setup>) {
+  await user.click(screen.getByRole('button', { name: 'Account menu' }))
+  return screen.findByRole('menu')
+}
+
+describe('TopBar Anime effects', () => {
+  beforeEach(() => {
+    resetUIStore()
+    useAuthStore.setState({ token: 'test-token', user: mockUser })
+    vi.mocked(stopEffects).mockClear()
+  })
+
+  afterEach(() => {
+    vi.unstubAllGlobals()
+  })
+
+  it('lists Anime effects off under Toggle theme', async () => {
+    const user = userEvent.setup()
+    renderTopBar()
+    const menu = await openAccountMenu(user)
+
+    const item = screen.getByRole('menuitemcheckbox', { name: /anime effects/i })
+    expect(item).toHaveAttribute('aria-checked', 'false')
+    expect(item).toHaveTextContent('Beta')
+    // The dropdown gives a disabled item `pointer-events-none`, so the hover text sits on the wrapper.
+    expect(item.parentElement).toHaveAttribute('title', ANIME_TOOLTIP)
+
+    // Right after Toggle theme: the two items are neighbours in the menu's item order.
+    const itemRoles = Array.from(menu.querySelectorAll<HTMLElement>('[role="menuitem"], [role="menuitemcheckbox"]'))
+    const themeItem = screen.getByRole('menuitem', { name: 'Toggle theme' })
+    expect(itemRoles.indexOf(item)).toBe(itemRoles.indexOf(themeItem) + 1)
+  })
+
+  it('turns it on and off, and off stops effects', async () => {
+    const user = userEvent.setup()
+    renderTopBar()
+    await openAccountMenu(user)
+    const item = screen.getByRole('menuitemcheckbox', { name: /anime effects/i })
+
+    await user.click(item)
+    expect(useUIStore.getState().animeEffects).toBe(true)
+    expect(localStorage.getItem('animeEffects')).toBe('on')
+    expect(item).toHaveAttribute('aria-checked', 'true')
+    expect(stopEffects).not.toHaveBeenCalled()
+
+    await user.click(item)
+    expect(useUIStore.getState().animeEffects).toBe(false)
+    expect(item).toHaveAttribute('aria-checked', 'false')
+    expect(stopEffects).toHaveBeenCalledTimes(1)
+  })
+
+  it('is disabled under reduced motion and says why', async () => {
+    vi.stubGlobal(
+      'matchMedia',
+      vi.fn().mockReturnValue({
+        matches: true,
+        media: '',
+        addEventListener: vi.fn(),
+        removeEventListener: vi.fn(),
+        addListener: vi.fn(),
+        removeListener: vi.fn(),
+      }),
+    )
+    const user = userEvent.setup()
+    renderTopBar()
+    await openAccountMenu(user)
+
+    const item = screen.getByRole('menuitemcheckbox', { name: /anime effects/i })
+    expect(item).toHaveAttribute('data-disabled')
+    expect(item.parentElement).toHaveAttribute('title', REDUCED_MOTION_TOOLTIP)
+
+    fireEvent.click(item)
+    expect(useUIStore.getState().animeEffects).toBe(false)
+  })
+})
diff --git a/frontend/src/components/workspace/TopBar.tsx b/frontend/src/components/workspace/TopBar.tsx
index 18610a31..16308563 100644
--- a/frontend/src/components/workspace/TopBar.tsx
+++ b/frontend/src/components/workspace/TopBar.tsx
@@ -2,10 +2,11 @@ import { useEffect, useRef, useState } from 'react'
 import { Link } from 'react-router-dom'
 import { useMutation, useQueryClient } from '@tanstack/react-query'
 import { toast } from 'sonner'
-import { Braces, ChevronDown, Download, Keyboard, Lock, LogOut, Moon, Plus, RefreshCw, ShieldCheck, Sun, Terminal, Upload, User } from 'lucide-react'
+import { Braces, ChevronDown, Download, Keyboard, Lock, LogOut, Moon, Plus, RefreshCw, ShieldCheck, Sparkles, Sun, Terminal, Upload, User } from 'lucide-react'
 import { BoltDartIcon } from '@/components/auth/BoltDartIcon'
 import {
   DropdownMenu,
+  DropdownMenuCheckboxItem,
   DropdownMenuContent,
   DropdownMenuItem,
   DropdownMenuTrigger,
@@ -36,6 +37,7 @@ import { CommandPalette } from '@/components/workspace/CommandPalette'
 import { LoginSwitcher } from '@/components/workspace/LoginSwitcher'
 import { ApiError } from '@/lib/api'
 import { firstStartingEnvironment, isProductionLikeEnvironment } from '@/lib/environmentName'
+import { stopEffects } from '@/lib/sakuga'
 import { useOpenedOnce } from '@/hooks/useOpenedOnce'
 import { useRetryableLazy } from '@/hooks/useRetryableLazy'
 import { LazyLoadBoundary } from '@/components/LazyLoadBoundary'
@@ -55,6 +57,8 @@ export function TopBar() {
 
   const theme = useUIStore((s) => s.theme)
   const toggleTheme = useUIStore((s) => s.toggleTheme)
+  const animeEffects = useUIStore((s) => s.animeEffects)
+  const setAnimeEffects = useUIStore((s) => s.setAnimeEffects)
 
   // The panel is hidden in a full-screen response, so it does not count as open there.
   const globalVariablesPanelOpen = useUIStore((s) => s.globalVariablesPanelOpen && !(s.activeTabId && s.responseFullScreen[s.activeTabId]))
@@ -509,6 +513,29 @@ export function TopBar() {
                   {theme === 'dark' ? <Sun size={12} className="shrink-0" /> : <Moon size={12} className="shrink-0" />}
                   Toggle theme
                 </DropdownMenuItem>
+                {/* The dropdown sets `pointer-events-none` on a disabled item, so the hover
+                    text lives on this wrapper: under reduced motion the item can't be hovered
+                    and the wrapper's title says why. */}
+                <div
+                  title={
+                    prefersReducedMotion
+                      ? 'Unavailable: your device is set to reduce motion.'
+                      : 'Sakuga-style hit effects on Send, Save and Workflow runs. Off by default.'
+                  }>
+                  <DropdownMenuCheckboxItem
+                    checked={animeEffects && !prefersReducedMotion}
+                    disabled={prefersReducedMotion}
+                    label="Anime effects"
+                    className="text-xs gap-2"
+                    onCheckedChange={(on) => {
+                      setAnimeEffects(on)
+                      if (!on) stopEffects()
+                    }}>
+                    <Sparkles size={12} className="shrink-0" />
+                    Anime effects
+                    <span className="rounded-sm border border-border px-1 text-[9px] font-medium uppercase leading-3 text-muted-foreground">Beta</span>
+                  </DropdownMenuCheckboxItem>
+                </div>
                 <DropdownMenuItem onClick={() => setShortcutsOpen((o) => !o)} className="text-xs gap-2" title="Keyboard shortcuts (?)">
                   <Keyboard size={12} className="shrink-0" />
                   Keyboard shortcuts
diff --git a/frontend/src/features/endpoints/components/GlobalSearchResults.tsx b/frontend/src/features/endpoints/components/GlobalSearchResults.tsx
index 14573417..83c0aa79 100644
--- a/frontend/src/features/endpoints/components/GlobalSearchResults.tsx
+++ b/frontend/src/features/endpoints/components/GlobalSearchResults.tsx
@@ -14,6 +14,7 @@ import {
   Play,
   Send,
   Settings,
+  Sparkles,
   SquarePen,
   Sun,
   Terminal,
@@ -184,6 +185,8 @@ export function ActionIcon({ id, theme }: { id: GlobalSearchActionId; theme: 'da
       return <FolderKanban size={12} className={iconClass} />
     case 'toggle-theme':
       return theme === 'dark' ? <Sun size={12} className={iconClass} /> : <Moon size={12} className={iconClass} />
+    case 'toggle-anime-effects':
+      return <Sparkles size={12} className={iconClass} />
     case 'open-shortcuts':
       return <Keyboard size={12} className={iconClass} />
     case 'send-request':
diff --git a/frontend/src/lib/searchEverywhere.ts b/frontend/src/lib/searchEverywhere.ts
index 88413d6d..e8c0ebe7 100644
--- a/frontend/src/lib/searchEverywhere.ts
+++ b/frontend/src/lib/searchEverywhere.ts
@@ -7,6 +7,7 @@ import type { Project } from '@/types/project'
 
 export type GlobalSearchActionId =
   | 'toggle-theme'
+  | 'toggle-anime-effects'
   | 'open-shortcuts'
   | 'new-project'
   | 'import-postman'
@@ -54,6 +55,15 @@ export const BASE_ACTIONS: GlobalSearchAction[] = [
   { id: 'open-shortcuts', label: 'Keyboard shortcuts' },
 ]
 
+/** The optional anime-style hit effects switch (Sakuga). Not in `BASE_ACTIONS`: the
+ *  results list knows nothing about reduced motion, so only the palette adds it, and only
+ *  when the device allows motion. */
+export const ANIME_EFFECTS_ACTION: GlobalSearchAction = {
+  id: 'toggle-anime-effects',
+  label: 'Toggle anime effects',
+  keywords: ['sakuga', 'animation', 'vfx'],
+}
+
 /** Tailwind class that marks the first result row as selected while the list doesn't have focus.
  *  Used by GlobalSearchResults, environmentModeList and loginModeList. */
 export const PRESELECT_FIRST_ROW = '[&:not(:focus-within)>button:first-child]:bg-accent'

```

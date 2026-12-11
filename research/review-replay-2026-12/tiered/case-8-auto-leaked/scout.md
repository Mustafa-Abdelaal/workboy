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
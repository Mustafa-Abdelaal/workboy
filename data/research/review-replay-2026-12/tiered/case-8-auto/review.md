I've checked the progress file, the plan, the backlog wording and the rule texts. Here is the review.

## Review: SAKUGA-FX-a3b — Anime effects switch (a18dbf83..1bf89774)

Verdict: CHANGES REQUESTED

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|
| 1 | Important | A11Y-07, UI-14 | frontend/src/components/workspace/TopBar.tsx:519-524 | The reason the item is disabled ("Unavailable: your device is set to reduce motion.") and the normal hover text exist only as a native `title` on a `<div>` that can't take focus. | With reduce-motion on, a keyboard or screen-reader user arrows onto the item. Base UI keeps disabled items focusable. They hear "Anime effects Beta, dimmed" and are never told why. | Put the same string in a visually hidden span and point the item's `aria-describedby` at it. Keep the `title` for mouse users. |
| 2 | Important | TST-08 | frontend/src/components/workspace/TopBar.animeEffects.test.tsx:74-95 | The reduced-motion test starts with the flag off. The task's "saved choice kept, shown unticked" case (stored `true` under reduced motion) has no test. | Drop `&& !prefersReducedMotion` from `checked` (TopBar.tsx:526): the item shows ticked under reduced motion, and every test still passes. | Seed `useUIStore.setState({ animeEffects: true })`. Assert `aria-checked="false"`, then after the click assert the store is still `true`. |
| 3 | Important | A11Y-08 | frontend/src/components/workspace/TopBar.tsx:536 | The Beta tag uses `text-[9px]`, below the 10px minimum. The rule names this exact class. It is the only one left in `src`, since an earlier sweep removed the others. | Every user sees the Beta tag at 9px. | Use `text-[10px]`. |
| 4 | Suggestion | DOC-02 | README.md:313, docs/handbook/user-guide/endpoints.md:27, visual-guide-endpoints-and-contract.md:97 | The palette command lists include Toggle anime effects without saying it is left out under reduced motion. The lists already state such conditions for other commands. | A reduced-motion user follows the docs and can't find the command. | Add "(not under reduced motion)". |
| 5 | Suggestion | DOC-04 | commit 1bf89774 message; .git/free-agent/SAKUGA-FX-a3b.progress.md | The commit message says reduced motion "disables both", but the palette command is left out, not disabled. The progress file ticks "RESULT line written", but no RESULT line exists. | The runner can't parse the result, and a reader misreads the palette behaviour. | Correct the wording and write the RESULT line. |

Checklist coverage: swept by the rule sweeper (see its blocks)
Sweep findings dropped: #3 (DOC-05, "Workflow runs" in the tooltip): the task requires the backlog.md:1709 wording word for word. That is an owner decision for the product review, not a code defect. #1, #2, #4, #5, #6 and #7 are kept as findings 1, 2, 4, 3 and 5. #6 and #7 are merged into 5.

Runner flags:
1. **Unticked tasks:** the progress file was rewritten after this commit. It now ticks everything, including F1/F2 "fixed in d5a24034", a commit outside this range. At 1bf89774 the two unticked boxes were most likely "verify.sh green" and "Committed once; RESULT line written". The resume note in "Found along the way" supports this. Findings 1 and 4 remain in the range under review.
2. **Files outside Touches:** the README, endpoints.md and visual-guide-endpoints-and-contract.md changes are declared under Differences. They were needed, because the command lists would otherwise be incomplete, and they are true apart from finding 4.
3. **RESULT line:** missing (finding 5).
4. **Plan vs a2:** the plan still held. `stopEffects` and `usePrefersReducedMotion` exist and `lib/store.ts` and `lib/sakuga/**` are untouched. The plan puts the Profile and Admin toggles in SAKUGA-FX-a4, so leaving them out is correct.

Checked and clean:
- Semantics: the item is `menuitemcheckbox` with `aria-checked`, and the tick is `aria-hidden` on the right. Base UI keeps the menu open on click by default.
- Disabled item: a disabled click doesn't call `setAnimeEffects`, so the saved choice is kept.
- Palette: the `toggle-anime-effects` branch at CommandPalette.tsx:272 comes before the catch-all New project `else`. The command is omitted under reduced motion.
- Tooltip text: it matches backlog.md:1709 word for word.
- `matchMedia` stub: it answers `matches: true` for every query. In production code only the two reduced-motion readers call `matchMedia` (the hook and `lib/sakuga`), so the stub can't hide anything else today. Keying it on the query string would be tidier, but it isn't a finding.

Not reviewed / uncertain: I didn't watch arrow keys land on the disabled item live; this comes from reading Base UI's `focusableWhenDisabled` default. No tests were run.
Rule candidates:
- Important: a progress file or task list edited after the reviewed commit to claim fixes that are only in a later commit — e.g. .git/free-agent/SAKUGA-FX-a3b.progress.md (F1/F2 "d5a24034")

---
Tiered review: small path · 14 files, 285 lines · scout haiku $0.11 · sweep haiku $0.16 · logic opus $0.64 · total $0.91 · /home/mustafa/Projects/workboard/research/review-replay-2026-12/tiered/case-8-auto

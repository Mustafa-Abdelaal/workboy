## Review: UX-project-variable-copies-d (Compare dialog: Project default column, default/custom cells)

Verdict: CHANGES REQUESTED

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|
| 1 | Important | A11Y-02 | `frontend/src/features/variables/components/EnvironmentComparisonDialog.tsx:167`, `:169` | A default cell's value and its **default** label are faded with `text-muted-foreground/70`. The checklist names this exact pattern as a violation ("`text-muted-foreground/NN`"). | The text that tells someone a cell is a default is the lowest-contrast text in the table, in light theme and on the amber `bg-amber-500/5` tint of a row that differs. | Use plain `text-muted-foreground` on both. Keep `italic` and the **default** text as the cue. |
| 2 | Suggestion | UI-07 / A11Y-07 | `EnvironmentComparisonDialog.tsx:161`, `:153` | The **default**/**custom** label sits inline in the same `max-w-40 truncate` `<td>` after the value. Where the browser applies `max-width` to the cell, the ellipsis eats the label first. For a custom value, the label is then the only cue left apart from colour. I judged this from the classes and did not render it. Browsers vary on `max-width` for table cells. | A long value such as `https://staging.example.com` (about 27 monospace characters, wider than 10rem) loses its **custom** label. | Wrap the cell content in `<div class="flex items-baseline gap-1 min-w-0">`. Give the value span `min-w-0 truncate` and the label `shrink-0`. |
| 3 | Suggestion | UI-03 | `EnvironmentComparisonDialog.tsx:55` | `isError` from the new project-variables query is never read. If the project request fails, `projectVars` silently becomes `[]`. The environment queries already had this gap before this change. | Project request fails, Local has `region=null` and Staging has `us`. Local shows "—" (missing) instead of the default, with no dot and no error. That is the wrong answer to "which environments use the default". | Show an error line when the project query (or any environment query) fails. Add a test for it. |
| 4 | Suggestion | Rule 11 | `docs/handbook/user-guide/project-management.md:290`; `README.md:333` | 1) The handbook narrows the old masking sentence to "the Project default column and default cells", but custom cells are masked too (`:176`). 2) Both docs say every environment cell is marked **custom** or **default**. A key with no project variable gets no label (`:179`). | A reader concludes that custom secret values are shown in plain text, or expects labels on environment-only keys. | Write "Secret-like values stay masked in every column". Add that labels appear only for keys that have a project variable. |

Checklist coverage: swept by the rule sweeper (see its blocks)
Sweep findings dropped: Row 4 (TST-08 whitespace) dropped: whitespace values go through `usesProjectDefault`, whose whitespace cases are tested in `interpolation.test.ts`, and the dialog adds no whitespace logic of its own. Row 2 kept, downgraded to Suggestion: the missing environment error state was already there, and the project list already has an error state in the panel (`GlobalVariablesPanel.tsx:725`). Row 3 kept as a Suggestion: whether the clipping happens depends on how the browser treats `max-width` on a table cell, which I did not render. Row 1 kept as Important.

Not reviewed / uncertain:
- **What I verified:**
  - **Default vs custom matches Send.** It uses the same `usesProjectDefault` as `buildEnvironmentScope`. `''`, `null` and a missing row count as default; `'0'` and `' '` count as custom.
  - **The difference dot is right in all four default/custom combinations.** A key that exists only in the project lists a row with default cells.
  - **Masking covers all three branches,** and the masked span has no `title`.
  - **The new tests would fail without the new logic.** The "custom equals default" test would fail under the old raw-value comparison.
  - **SHIPPED markings are backed by commits.** Parts a–c are commits 6fcf86e8, 4cda5ef6 and 96d96d49, and part d is this diff.
- **Not changed by this diff:** the dialog's environment `useQueries` has no `baseUrl` filter, so an old stray environment `baseUrl` row still shows in Compare even though Send ignores it. This was already true before the change.
- **Not rendered:** I did not check how the table looks at narrow widths.

---
Tiered review: small path · 11 files, 288 lines · scout haiku $0.02 · sweep haiku $0.03 · logic opus $0.55 · total $0.60 · /home/mustafa/Projects/workboard/research/review-replay-2026-12/tiered/case-2-auto

## Review: Compare dialog shows a Project default column and marks each environment's cell default or custom (`UX-project-variable-copies-d`)

Verdict: **CHANGES REQUESTED**. There is one Important finding: the new "default" text is faded with an opacity modifier, which breaks the contrast rule. The logic itself is right and the tests are good.

### What I checked and found correct

- **Default versus custom uses the same rule as Send.** Each cell is decided by `usesProjectDefault` from `lib/interpolation.ts`, with project keys trimmed, so it matches `buildEnvironmentScope` and the Project tab's own list from part c:
  - An empty value or a missing row on a key the project has counts as **default**.
  - `'0'` counts as **custom**, as it does for Send.
  - A key that only some environments have, and the project doesn't, keeps the old behaviour: "—" for missing, with no default or custom label.
  - A project variable that no environment has now gets its own row.
  - `baseUrl` is still kept out of the project side, because `useProjectVariableList` filters it.
- **The difference dot now compares the values each environment actually uses.** Two environments both on the default show no dot. A custom value equal to the default shows no dot. A key with no project variable that is missing in some environments is still not flagged.
- **Secrets stay masked.** The new column, the default cells and the custom cells all go through `CellValue`. A masked value gets no `title` tooltip, so nothing leaks on hover, and the existing "Reveal secret values" toggle controls all three.
- **Accessibility, apart from the finding below.**
  - The column is a real `<th>` named "Project default".
  - "default" and "custom" are written as text, so colour is not the only signal.
  - The Key column is still sticky.
- **The tests would catch a broken change.** The "no dot when env-1 custom equals default, env-2 default" test fails if the effective-value logic is removed. The default/custom tests check exact cells. The project-variable route is mocked in `beforeEach`. The component reads no Zustand store, so no store reset is needed.
- **Parts a–c were really delivered,** so the SHIPPED marks are truthful. "Project default", "Set for <environment>", "Custom here" and "Reset to project default" are all in `GlobalVariablesPanel.tsx`, and the panel passes `projectId={selectedProjectId}` to the dialog.

### Findings

| # | Severity | Rule | File:line | Problem | Failure scenario | Fix |
|---|----------|------|-----------|---------|------------------|-----|
| 1 | Important | Contrast: text is never faded with an opacity modifier (`A11Y-02`) | `/home/mustafa/Projects/api-workspace/frontend/src/features/variables/components/EnvironmentComparisonDialog.tsx:167` and `:169` | The default cell's value and its 10px "default" label use `text-muted-foreground/70`. The checklist names exactly this pattern. | In the light theme, the "default" label (the text that tells default and custom apart) falls below AA contrast at 10px. | Use plain `text-muted-foreground`; the italic already sets the default value apart. |
| 2 | Suggestion | Wording in the help docs (Rule 11: user docs stay in sync) | `/home/mustafa/Projects/api-workspace/docs/handbook/user-guide/project-management.md:290` and `/home/mustafa/Projects/api-workspace/README.md` (the "Compare environments" bullet) | Two small inaccuracies. (a) "Each environment's cell shows either its own value marked custom or the project value": for keys with no project variable, the cell has no label and shows "—" when missing. (b) The handbook says secrets stay masked "in the Project default column and default cells", which suggests custom cells are not masked; they are. | A reader expects a label on every cell, or thinks custom secrets are shown in plain text. | Say the labels apply to keys the project defines, and that all secret-like values are masked until revealed. |
| 3 | Suggestion | A shipped mark that hides a deviation | `/home/mustafa/Projects/api-workspace/docs/backlog.md:18` | The entry is now marked SHIPPED, but its shape still says "Reset to project default (deletes the environment row)". The README and what actually shipped say it clears the value and never deletes the variable. | A later reader believes Reset deletes the row. | Add a short note to the SHIPPED text that Reset clears the value instead. |
| 4 | Suggestion | Error state (part of the five states every frontend view should handle) | `/home/mustafa/Projects/api-workspace/frontend/src/features/variables/components/EnvironmentComparisonDialog.tsx:55` | A failed project-variables request is treated as an empty list, with no message. | When that request fails, every default cell shows "—" (missing), the "custom" labels disappear and the dots go back to raw values. The dialog looks valid but is wrong. The environment queries already lacked an error state before this change. | Show an error line when the project-variables query fails, or when any environment query fails. |
| 5 | Suggestion | Layout at narrow widths | `/home/mustafa/Projects/api-workspace/frontend/src/features/variables/components/EnvironmentComparisonDialog.tsx:161` | The "default"/"custom" label sits after the value inside a cell with `max-w-40 truncate`. | If the browser honours that max width, a long value such as a URL pushes the label past the cut-off, and only the italic or colour is left to tell them apart. I did not check this in the live app. | Put the label first, or make the cell a flex row with the label `shrink-0`. |
| 6 | Suggestion | Both sides of the guard tested (`TST-08`) | `/home/mustafa/Projects/api-workspace/frontend/src/features/variables/components/EnvironmentComparisonDialog.test.tsx` | No dialog test covers an environment value of `'0'` on a project key, which should be custom and must not be read as empty. | A future change to a "falsy means default" check would go unnoticed here. | Add one case asserting `'0'` shows "custom". |

### Coverage

Checklist blocks walked: frontend (`FE`), UI (`UI-11`, `UI-12` not applicable), accessibility (`A11Y-01`, `A11Y-02`, `A11Y-07`, `A11Y-08`), tests (`TST-06`, `TST-08`), docs (`DOC`), and the `CLAUDE.md` non-negotiables (server state only in TanStack Query, Tailwind only, lucide icons only). Violations: `A11Y-02`.

### Not reviewed or uncertain

- I did not check finding 5 (truncation of the label) in a browser.
- An environment-level `baseUrl` leftover row can still appear in Compare, because the dialog calls `listEnvironmentVariables` directly instead of using the filtered hook. That was already true before this change.
- The project-variables query now runs while the dialog is closed. This costs nothing in the app, because the Project tab already loads the same query.
- I ran no tests. `verify.sh` is the record.
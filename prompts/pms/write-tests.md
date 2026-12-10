Write the failing spec suite for this feature. This is phase 3 of the `spec-tests` skill: phases 1 and 2 are finished and the ledger in your context is approved, so do not redo them and do not wait for an approval.

- One ledger ID is one test method, with the ID in a `#[Group]` attribute, as the skill and `docs/rules/tests.md` say. Cover every row of the ledger. Never skip a row silently.
- Suite folder: `{suite_dir}`. Group prefix: `{group}`.
- Use the "Clarifications" and "Map" sections of the harvest report in your context; do not re-explore what it already settled.
- Do not create or edit application code: change nothing outside `tests/`. Do not weaken or drop an assertion because the code does not exist yet.
- Do not run the tests. The code they test is missing, and the pipeline runs them after the implementation. You may run `pint` on your files.
- Rows marked `UI: yes`: write no browser test (there is no Playwright in this pipeline) and list those rows in the report as not covered.
- Where the skill tells you to ask the developer or wait, follow the section "When something is unclear" above instead.

Report body:
- the test files you wrote;
- a table: ledger ID, test class and method;
- helpers or traits you added;
- rows you could not cover and why;
- expectations you are unsure about.

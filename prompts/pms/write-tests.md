Write the failing spec suite for this feature. This is phase 3 of the `spec-tests` skill: phases 1 and 2 are finished and the ledger in your context is approved, so do not redo them and do not wait for an approval.

- One ledger ID is one test method, with the ID in a `#[Group]` attribute, as the skill and `docs/rules/tests.md` say. Cover every row of the ledger. Never skip a row silently.
- Suite folder: `{suite_dir}`. Group prefix: `{group}`.
- Use the "Clarifications" and "Map" sections of the harvest report in your context; do not re-explore what it already settled.
- Do not create or edit application code: change nothing outside `tests/`. Do not weaken or drop an assertion because the code does not exist yet.
- Run each new test file once with the run's `test` tool (`--filter=<name>` or a path under `tests/`, never wider). A test is expected to fail because the product code is missing, but it must fail on an assertion, or on a missing class, method or column that the feature adds. It must NOT fail on a crash in its own setup: fixture, factory, unique key, out-of-range value (for example a decimal column overflow), frozen clock against a date rule, wrong helper. Fix every setup crash before you report. Also run `pint` on your files.
- The ledger check report in your context marks some rows UNREACHABLE (the code blocks that behaviour on purpose, or no code path exists). Do not write those rows. List them under "rows not covered" with the evidence from that report. Rows marked UNCLEAR: write them only if you can confirm the path yourself, otherwise list them too.
- Rows marked `UI: yes`: write no browser test (there is no Playwright in this pipeline) and list those rows in the report as not covered.
- Where the skill tells you to ask the developer or wait, follow the section "When something is unclear" above instead.

Report body:
- the test files you wrote;
- a table: ledger ID, test class and method;
- helpers or traits you added;
- rows not covered and why (the UNREACHABLE rows with the ledger check's evidence, the `UI: yes` rows, any other);
- expectations you are unsure about.

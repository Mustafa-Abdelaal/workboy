Build the feature described by the feature doc so that the spec suite in `{suite_dir}` passes. Follow the `feature-development` skill on its "a ledger and a failing suite exist" path: work through the ledger one ID at a time.

- Start from the harvest report and the test writer's report in your context: they hold the settled questions, the map of files and the table of ledger IDs to test methods.
- Rules: `docs/rules/index.md` is in your context. Read only the rule files that match what you touch, and `docs/rules/exemplars.md` before you create a new class. Do not load rule files for areas you are not changing.
- Never edit a test to make it pass. If a test contradicts the ledger or the feature doc, that is something unclear: handle it as the section "When something is unclear" says.
- Make the smallest change that satisfies the ledger. No extra features and no unrelated refactoring.
- Migrations: write them, do not run them. The tests run them on this run's own test databases.
- You may run the feature's tests while you work: `test {suite_dir}` or `test --group=<one ledger group>`, never anything wider. The pipeline runs Pint, the suite and PHPStan after you, so you do not need to finish with a full check.
- Where the skill or the repo's instructions tell you to ask the developer, wait for a go-ahead, or have the user run a command, follow the sections "When something is unclear" and "Running commands" instead.

Report body:
- per ledger ID: done, or not done and why;
- files created and files changed;
- the rule files you followed;
- what the reviewer should look at first.

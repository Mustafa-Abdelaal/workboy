Build the feature described by the feature doc so that the spec suite in `{suite_dir}` passes. Follow the `feature-development` skill on its "a ledger and a failing suite exist" path: work through the ledger one ID at a time.

- Start from the harvest report and the test writer's report in your context: they hold the settled questions, the map of files and the table of ledger IDs to test methods.
- Rules: `docs/rules/index.md` is in your context. Read only the rule files that match what you touch, and `docs/rules/exemplars.md` before you create a new class. Do not load rule files for areas you are not changing.
- A test that crashes in its own setup, or conflicts with how the system works, is yours to fix. Keep the ledger row's intent and its real assertions, and never weaken an assertion to go green. List each fix under `## Test fixes made` in your report (test, what was wrong, what you changed). When a test and the product code disagree, it is almost certainly the test that is wrong: change the test. Only if you believe the PRODUCT code has a real bug and the test shows the correct behaviour, change neither: record it as an open question for the owner, as the section "When something is unclear" says. If the test contradicts the ledger or the feature doc, handle that the same way.
- Make the smallest change that satisfies the ledger. No extra features and no unrelated refactoring.
- Migrations: write them, do not run them. The tests run them on this run's own test databases.
- Run the new tests early and often, starting with the first thing you build, so setup crashes in the tests surface first. You may run the feature's tests while you work: `test {suite_dir}` or `test --group=<one ledger group>`, never anything wider. The pipeline runs Pint, the suite and PHPStan after you, so you do not need to finish with a full check.
- Where the skill or the repo's instructions tell you to ask the developer, wait for a go-ahead, or have the user run a command, follow the sections "When something is unclear" and "Running commands" instead.

Report body:
- per ledger ID: done, or not done and why;
- `## Test fixes made` (write "none" if none);
- files created and files changed;
- the rule files you followed;
- what the reviewer should look at first.

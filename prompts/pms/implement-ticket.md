Build the ticket in your context: tests first, then the code. Follow the `feature-development` skill on its "no ledger exists" path; there is no feature doc and no test ledger, the ticket is the whole spec.

- Read the ticket's Goal, Context, Files, Steps and "Done when" first. The "Done when" lines are the acceptance criteria the review judges; "Out of scope" is what you must not do.
- Rules: `docs/rules/index.md` and the rule files that match the ticket's paths are in your context. Read only the rule files that match what you touch, and `docs/rules/exemplars.md` before you create a new class. Follow the ticket's "Rules to follow".
- Tests first: write the tests the ticket's "How to check" and "Done when" name, under `tests/` (test class files end in `Test.php`), the way `docs/rules/tests.md` and the `test-writing` skill say. One test method per acceptance criterion where it can be tested; list the criteria you could not test and why.
- Then the code, until those tests pass. Make the smallest change that satisfies the ticket. No extra features and no unrelated refactoring; touch the files the ticket lists unless the code shows another one must change, and say why in the report.
- Never edit a test to make it pass. If an acceptance criterion contradicts the code or another criterion, that is something unclear: handle it as the section "When something is unclear" says.
- Migrations: write them, do not run them. The tests run them on this run's own test databases.
- Run only your own tests while you work: `test <your test file>` or `test --filter=<class>`, never anything wider. The pipeline then runs Pint, every test file this run added or changed, and PHPStan on the changed files.
- Where the skill or the repo's instructions tell you to ask the developer, wait for a go-ahead, or have the user run a command, follow the sections "When something is unclear" and "Running commands" instead.

Report body:
- per "Done when" line: done and the test that proves it, or not done and why;
- test files written; files created and files changed;
- the rule files you followed;
- what the reviewer should look at first.

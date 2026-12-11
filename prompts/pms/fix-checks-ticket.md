The pipeline's checks failed after the last change (this is fix round {visit}). The output is in your context as `checks-latest.md`. Its headings show which part failed: Pint, the tests (every test file under `tests/` this run added or changed), or PHPStan on the changed files. It holds only the end of the output.

Fix the cause in the application code.

- If the tests part says it refuses to run because no test path was given, this run has no test file yet: write the tests the ticket's "Done when" lines need (files under `tests/` ending in `Test.php`), as the ticket in your context says.
- If the output was cut before the real error, run that one check again to see it (`test <one file>`, `test --filter=<one class>`, or `phpstan <the files>`).
- Never weaken, skip or delete a test or an assertion, and never add to the PHPStan baseline. If you are sure a test is wrong when read against the ticket's "Done when" lines, that is something unclear: handle it as the section "When something is unclear" says.
- Make the smallest change that fixes the failure.
- Run again only what failed, to confirm, then stop. The pipeline runs all the checks again after you.

Report body: for each failure, the cause in one or two sentences, what you changed, and what you ran again with its result.

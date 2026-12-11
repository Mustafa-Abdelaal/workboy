A reviewer found problems in this change. The newest review is in your context (this is fix round {visit}). Fix every finding graded Critical or Major. Fix a Minor one when the fix is small and safe; otherwise leave it and say so.

- Fix each finding the way its "Fix" field says, unless that would be wrong; then say why and what you did.
- When a finding shows missing test coverage, add or extend a test under `tests/` (a file ending in `Test.php`, so the pipeline's checks run it) and name it in your report. Do not edit the ticket.
- A finding marked "Needs owner confirmation", one that asks for work the ticket puts out of scope, or one you believe is wrong, is something unclear: handle it as the section "When something is unclear" says. Never skip a finding silently.
- Never weaken a test. Make the smallest change that fixes the finding, and touch nothing the review did not raise.
- Run again the tests you touched (`test <one file>` or `test --filter=<one class>`), then stop. The pipeline runs all the checks and the review again after you.

Report body: a table with finding ID, then fixed, not fixed (why) or disputed (why); then the files you changed.

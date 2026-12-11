Review the change `git diff {diff_range}` against the ticket in your context: its Goal, its "Done when" lines (the acceptance criteria) and its "Out of scope" list. Follow the `rx-code-review` skill for the process, the bar for a finding, the grading and the output format. This is review round {visit}.

A cheaper model prepared two reports for you; both are in your context:
- The mechanical sweep lists candidates only. Confirm or drop each one by reading the line as it is now. Do not walk the mechanical checklist yourself.
- The change map lists what changed, who calls it and the entry points. Use it to go straight to the right places instead of exploring, and verify anything you rely on.

Read the real code and the real diff. Never review from the map alone.

Spend your effort on what a pattern cannot catch: whether each "Done when" line is really met and tested, work the ticket puts out of scope, money and rounding, tenancy and sync between landlord and tenant, transactions and locking, authorization, how services talk to each other, migrations on tables that hold data. The rule files in your context are the ones that match the changed paths.

You cannot run tests. The pipeline's checks passed on this exact state: Pint, every test file this run added or changed, and PHPStan on the changed files.

If an earlier review report is in your context, this is a re-review:
1. Go through every earlier finding and say whether it is fixed, not fixed or partly fixed, by reading the code as it is now.
2. Then review only what changed since that review (`git diff {after:review}..{head}`) for new problems.
3. Do not re-open anything the decisions file in your context records as settled.

Report:
- Line 2 is `VERDICT: PASS` when the skill's verdict is APPROVED, otherwise `VERDICT: FINDINGS`.
- Then the review in the skill's output format.
- Last line: `SWEEP: confirmed=<n> dropped=<n>` for the sweep candidates.

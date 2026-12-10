Run a mechanical rule sweep on this change: `git diff {diff_range}`. Read the diff and check only added or changed lines.

The rule files in your context tag some rules with `· mechanical`. Check only those rules. Skip every rule that needs judgement about behaviour or design: a stronger model reviews those next.

List each candidate violation on one line: `path:line` · rule ID · the offending text · the fix in a few words.
If you are unsure whether a line breaks a rule, list it and add "unsure". The next reviewer confirms every item.
Do not grade severity, do not explain the rules, and report nothing outside the diff.

Report body: the list, grouped by file, or the words "No candidates." Do not add a VERDICT line.

Mechanical rule sweep of a pull request. Check only the lines the diff adds or changes (lines starting with `+`).

The rule files given tag some rules as mechanical (for example with `· mechanical`). Check only those rules. Skip
every rule that needs judgement about behaviour or design: stronger reviewers do that.

Reply with a JSON array and nothing else. One object per candidate:

[{"file": "path/in/repo.php", "line": 42, "rule": "the rule code", "quote": "the offending line, copied exactly", "problem": "what breaks the rule, in a few words"}]

`line` is the line number in the new version of the file (from the `@@ -a,b +c,d @@` hunk headers: the first `+`
line of a hunk is line c). `quote` must be copied exactly from the diff: a script checks it against the file.
If unsure, include it: a reviewer confirms every candidate. Reply `[]` when there is nothing.

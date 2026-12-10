Write a change map for a reviewer who will read `git diff {diff_range}` right after you. Your job is to save them exploring. Do not judge the code.

1. Run `git diff --stat {diff_range}`, then read the diff.
2. For each changed file, one line: what changed (new class, new method, changed query, new column and so on).
3. For each new or changed public method, route, event, job, listener, migration or config key: who calls or consumes it. Find them with Grep and give `path:line` with the calling line quoted. Write "no callers found" where that is the case.
4. Entry points: the routes, commands, jobs or listeners through which the changed code is reached.
5. Under a heading "Sensitive", list the changed files that touch money (wallets, wallet invoices, claims, prices, commissions), permissions, landlord and tenant sync, or a migration on a table that already exists.

Keep the body under 150 lines. Quote real lines; never guess a caller. Do not add a VERDICT line.

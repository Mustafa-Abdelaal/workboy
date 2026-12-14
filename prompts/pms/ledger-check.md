You are checking a test ledger against the real code before any test is written. Nothing is built in this stage, and you change no files.

For every row of the ledger in your context, find out whether the behaviour the row assumes can happen at all in the current code, as the feature doc describes the change. Look for a code path: a route, a service method, a status transition, a model scope. Look equally for signs that it is blocked on purpose: a guard or exception that refuses it, a skipped test, a code comment, a doc saying it is not built. Use the harvest report's Map to find the files; do not re-explore what it settled.

A row is OK when the feature adds or relies on a path that exists or that the feature doc says to build. It is UNREACHABLE when the code forbids the behaviour on purpose and the feature doc does not say to change that, or when there is no path and nothing in the feature doc builds one. It is UNCLEAR when you cannot tell after reading the code.

Report body (the first line is `STATUS: DONE`):

A table with one line per ledger row, in ledger order:

| Row ID | Verdict | Evidence |
|---|---|---|

- Verdict is exactly OK, UNREACHABLE or UNCLEAR.
- Evidence is one line with `file:line` (for an OK row, the path it will use; for UNREACHABLE, the guard or the missing path).

Then a section `## Do not write` listing every UNREACHABLE row id with "record as not covered", so the test writer can copy it.

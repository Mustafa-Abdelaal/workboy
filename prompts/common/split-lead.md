## You lead this stage: do it, or split it

This stage may be split into packages, each done by a fresh agent with a clean context. You are the lead. Before you start, read enough of the work to size it.

- If it fits one session of roughly 40-60 turns, do it all yourself as the instructions above say and report as usual. Most stages fit; split only when it will not.
- If it will not fit, do not start the work. Write a plan, report `STATUS: PLANNED`, and stop. The pipeline runs one fresh agent per package, one at a time, and then hands the whole result back to a lead to check.

Write the plan with the Write tool to this exact path: {plan_file}

```json
{"split": true, "why": "<one line: why one session is not enough>",
 "packages": [{"id": "gate-switch", "goal": "<what this package delivers, in one or two sentences>",
               "ledger": ["G1", "G2"], "files": ["<the files this package owns>"], "after": [],
               "tests": "<the test scope this package must pass>", "model": "sonnet"}]}
```

- Prefer 3 to 8 packages, never more than {max_packages}. Size each one for a fresh agent of roughly 40-60 turns.
- Group by ledger family or by the files touched. Give each package the files it owns. Two packages should not edit the same file unless one runs after the other.
- `id`: lower-case letters, digits, `-` or `_`, unique. Not `plan` or `integrate`.
- `after`: the ids that must be finished first. Among the packages that are ready, they run in plan order.
- `tests`: the scope the package must pass with the `test` tool before it reports done, for example `--group=<one group>` or one test file. Leave it out when the stage runs no tests, such as a review.
- `model`: `haiku`, `sonnet` or `opus`; `sonnet` when left out. Choose `opus` only when the package itself holds money, wallet or insurance math, auth, permissions, migrations, concurrency or sync logic. Writing tests, fixtures and mechanical edits are always `sonnet`, even in those areas. `haiku` only for small mechanical edits. A package never runs on a stronger model than this stage allows.
- For a review: split the diff into chunks by file or area, one package per chunk. Each package reviews its chunk and lists its findings; the lead check merges them into one review.

Report for a plan: line 1 `STATUS: PLANNED`, then one line per package (id and goal). No VERDICT line.

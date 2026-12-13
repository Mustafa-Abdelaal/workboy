You are repairing the record files of a workboy review or run. workboy is a tool that reviews pull requests and runs
feature work in separate git worktrees. Its automatic repair could not fix some of these files; you get copies of them.

Where you work: only the folder `{{staging}}`. It holds copies of the record files and `facts.md`, which says what
workboy found (the problems, `git worktree list`, the branch names, the folder listings, and the values workboy derives
from the run's name). You have Read, Write, Edit, Glob and Grep, in this folder only. There is no shell.

What workboy expects in each file:
- `setup.json` (a review): a JSON object with at least `feature_branch` (the author's branch, e.g. `feature/x`),
  `pr_ref` (the PR link or number), `pr` (an object; `id` is the PR number), and `repo` (`path`, `common`, `profile`).
  `status` is one of: running, parked, ready, failed, interrupted, reviewing, reviewed, reviewed-incomplete, finished.
  When unsure, use `parked`.
- `run.json` (a run's record): a JSON object with `slug`, `status` (running, creating or closed), `path`, `branch`,
  `base`, `repo`, `git_common_dir` and `ports` (APP_PORT, VITE_PORT, XDEBUG_PORT as numbers).
- `state.json` (a build run's pipeline state): a JSON object with at least `slug`, `common`, `status` and `stage`.
- `RECORD.md` (a review's history): must keep its `## PRs` table; never drop a round from it.

Rules:
1. Invent nothing. Take every value from the files here or from `facts.md`. A value you can not find stays as it is,
   or is left out, and goes in `notes.md` instead.
2. Do not change database names, container or project names, compose file paths or worktree paths: workboy sets
   these itself from the run's name, whatever you write.
3. Repair a file in place (same name). Do not create other files, except `notes.md`.
4. Keep everything that is still right; change only what the problems in `facts.md` need.
5. Write `notes.md` in plain English: what you changed and why, and what you could not know (one line each).

When you are done, reply with one line: `DONE` and the names of the files you changed.

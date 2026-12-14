# Commands: workboy and the overnight runner

> **Read this first.** This is the one place for every command you can type. It covers the `workboy` command (in this folder) and the overnight runner `scripts/night.py` (in the `api-workspace` repo). Each command lists every option it accepts, and its example passes all of them, so you can see what each one looks like when used.

Terms used below:

- **Worktree**: a second folder of the same git repo, on its own branch. Work done there never touches your main checkout.
- **Slug**: a short name you pick for one run, such as `eta-stmt`. You type it again to check on that run.
- **PR**: a pull request, the proposed change that a review looks at.
- **Lane**: one worktree the overnight runner uses for one item, so several items can run at once.
- **Work item**: the Azure DevOps item number for a piece of work, such as `17705`.

In the examples, `<...>` marks a value you replace. Everything else is literal.

**Keep this file up to date.** Whenever a command, option, default or behaviour in workboy changes, update this file in the same commit. A change that touches a command is not finished until its entry here lists every option and has an example that passes all of them.

## Part 1: workboy

### Global option

- **`--profile <name>`** goes before the command group. It picks which repo's rules to use. Without it, workboy uses the repo's settings, then `pms`.
  - Example (all options): `workboy --profile scratch worktree new try-1 --base origin/main --branch try-1-branch --repo ~/Projects/pharmacy-management-system`

Most commands work on the repo you are standing in. Every command below that takes `--repo <path>` should get it when you run from outside the repo. Without it, workboy uses the folder you are in.

### `workboy worktree`: make, check, list or remove a run's worktree

- **`worktree new <slug> [--base <ref>] [--branch <name>] [--repo <path>]`** makes a worktree without starting a pipeline. For the pharmacy system it also creates the containers and test databases. It needs `.env` and `.env.testing` in the main checkout.
  - `--base`: the commit or branch the new branch starts from.
  - `--branch`: the name of the new branch.
  - Example: `workboy worktree new try-login --base origin/main --branch try-login --repo ~/Projects/pharmacy-management-system`
- **`worktree check <slug> [--repo <path>]`** checks that a worktree is healthy.
  - Example: `workboy worktree check try-login --repo ~/Projects/pharmacy-management-system`
- **`worktree list [--repo <path>]`** lists the worktrees of one repo.
  - Example: `workboy worktree list --repo ~/Projects/pharmacy-management-system`
- **`worktree rm <slug> [--force] [--delete-branch] [--repo <path>]`** removes one run's worktree.
  - `--force`: remove it even with uncommitted changes.
  - `--delete-branch`: also delete its branch.
  - Example: `workboy worktree rm try-login --force --delete-branch --repo ~/Projects/pharmacy-management-system`

### `workboy tool`: run one allowed command inside a run

- **`tool <name> <slug> [--repo <path>] [-- <the command's own arguments>]`** runs one command the profile allows, in that run's worktree. For the pharmacy system the names are `test`, `pint`, `phpstan`, `artisan` and `checks`. Tests and PHPStan wait for free memory and a quiet CPU first. Everything after `--` goes to the command unchanged.
  - Example: `workboy tool test eta-stmt --repo ~/Projects/pharmacy-management-system -- --filter=StatementTest`

### `workboy run`: pipeline runs (build work)

A pipeline is the list of stages a run goes through (write, check, review, publish).

- **`run start <slug> --spec <file> [<file> ...] [options]`** starts a run from one or more spec files (the description of the work).
  - `--spec <file> [<file> ...]`: the spec files. Required.
  - `--pipeline <file>`: the pipeline file to use. Default: the one in the repo's settings.
  - `--answers owner|judgement|manager`: who answers when the run has a question. Default `owner`. In `owner` mode an agent does not stop to ask: it picks its recommended option, carries on, and lists the question under `## Open questions` in its report; the run collects those in `artifacts/open-questions.md`. It stops with a question only when it cannot build anything sensible without the answer.
  - `--no-push`: do everything but do not push, and keep the worktree.
  - `--no-evidence`: record no model cost data. Use it for trial runs.
  - `--set STAGE.KEY=VALUE` (repeatable): change one stage setting for this run only. Keys: `category`, `model`, `budget_usd`, `max_visits`, `timeout_s`, `escalate`, `tools`, `split`.
  - `--var NAME=VALUE` (repeatable): a value for `{name}` placeholders in stage commands, prompts and context.
  - `--env NAME=VALUE` (repeatable): an environment variable for every worker and publish step of this run.
  - `--base <ref>`: the commit or branch the run's branch starts from.
  - `--branch <name>`: the name of the run's branch.
  - `--profile <name>`: which profile to use for this run (`pms` for the pharmacy system).
  - `--repo <path>`: the repo's main checkout.
  - Example (all options): `workboy run start eta-stmt --spec ~/specs/eta-statement.md ~/specs/eta-notes.md --pipeline ~/Projects/workboy/pipelines/pms-feature.toml --answers judgement --no-push --no-evidence --set implement.budget_usd=5 --var year=2026 --env APP_DEBUG=false --base origin/main --branch feature/eta-statement --profile pms --repo ~/Projects/pharmacy-management-system`
- **`run status [<slug>] [--json] [--repo <path>]`** shows one run's stage, cost, how long its log has been quiet and how many open questions the agents settled themselves (with the file that lists them). Without a slug it lists every run. `--json` prints the same as JSON.
  - Example (all options): `workboy run status eta-stmt --json --repo ~/Projects/pharmacy-management-system`
- **`run list [--repo <path>]`** lists the runs.
  - Example: `workboy run list --repo ~/Projects/pharmacy-management-system`
- **`run watch <slug> [--repo <path>]`** follows one run live. The screen redraws every second. While a step is running, it shows under the "running" line what the agent is doing (`run status` shows the same once): the current package's goal, the last 8 actions with how long ago each happened, and what is still running and for how long (for example a test run, or a subagent). Test output itself is not shown: it goes only to the agent until the command ends.
  - Example: `workboy run watch eta-stmt --repo ~/Projects/pharmacy-management-system`
- **`run stop <slug> [--repo <path>]`** stops a run.
  - Example: `workboy run stop eta-stmt --repo ~/Projects/pharmacy-management-system`
- **`run resume <slug> [--heal-ai] [--repo <path>]`** continues a stopped run. It first runs the automatic repair (see `workboy heal` below): it starts Docker and the shared MySQL, brings back a lost run record, pipeline state, worktree folder, compose file or container. A build run's uncommitted work is never touched.
  - `--heal-ai`: what the automatic repair can not fix goes to Haiku (a small, cheap Claude model), which works on copies of the run's record files only.
  - Example (all options): `workboy run resume eta-stmt --heal-ai --repo ~/Projects/pharmacy-management-system`
- **`run retry <slug> [--force] [--heal-ai] [--repo <path>]`** gets a stuck run going again. The same as `workboy retry <slug>` (below), for build runs only.
  - Example (all options): `workboy run retry eta-stmt --force --heal-ai --repo ~/Projects/pharmacy-management-system`
- **`run approve <slug> [--repo <path>]`** approves the step the run is waiting on.
  - Example: `workboy run approve eta-stmt --repo ~/Projects/pharmacy-management-system`
- **`run answer <slug> <text> [--repo <path>]`** answers the question the run is waiting on. Start the text with `@` to read the answer from a file.
  - Example (text): `workboy run answer eta-stmt "Use the statement date, not the posting date." --repo ~/Projects/pharmacy-management-system`
  - Example (file): `workboy run answer eta-stmt @~/answers/eta-answer.md --repo ~/Projects/pharmacy-management-system`
- **`run report <slug> [--repo <path>]`** writes and prints the run's `REPORT.md`, including the number of open questions near the top and each one, with the option the agent picked, under "Open questions".
  - Example: `workboy run report eta-stmt --repo ~/Projects/pharmacy-management-system`
- **`run reap [--dry-run] [--repo <path>]`** stops the containers of runs that nothing drives any more (left running after a hard kill). It looks only at compose projects workboy recorded for a run, and skips any run that is still running and any worktree made by hand. It runs only when you type it.
  - `--dry-run`: list what it would stop; stop nothing.
  - Example (all options): `workboy run reap --dry-run --repo ~/Projects/pharmacy-management-system`

A run's containers are stopped (`docker compose stop`, nothing deleted) whenever the process driving it ends: park, stop, failure, an engine error, Ctrl-C or SIGTERM. `run resume` starts them again.

When Claude's usage limit is reached, a run stops starting steps and waits ("waiting for usage limit until 14:05" in `run status` and on the dashboard). It carries on by itself at the reset time, or within a few seconds of you logging in to a different Claude account (run `claude`, then `/login`), or when you type `workboy retry <slug>`. A question the manager was answering when the limit hit is asked again afterwards.
Every wait lasts at least a minute, even when the reset time Claude gave has already passed, and when the same step hits the limit again right after a wait, the next wait is longer: 1 minute, then 2, 5, and 10 minutes. After 5 limit hits in a row for one step, the run stops trying and parks, saying why and the `workboy retry <slug>` command that carries it on once your limit has reset. A step that gets through starts the count again. Only Claude's own usage-limit message counts as a limit: an ordinary error that mentions a "rate limit" is an error, not a reason to wait.

### `workboy finish`: clean up a run for good

- **`finish <slug> [--repo <path>] [--yes] [--force] [--delete-branch] [--feature <name>]`** removes a run you are done with: its containers and volumes, its databases and its worktree. It first copies the activity log, model calls and `REPORT.md` to `data/runs/<repo>-<slug>/archive/`, then deletes the run folder, marks the run `finished`, drops its row from `data/worktrees.md`, and moves the feature's open backlog items to the main backlog. It refuses while the run is running, and asks you to type `yes` first. Running it twice does no harm.
  - `--yes`: do not ask.
  - `--force`: go ahead even with uncommitted changes in the worktree or commits no remote has. With `--delete-branch` too, those commits are first kept on a new branch `workboy/rescued-<commit>`.
  - `--delete-branch`: also delete the run's local branch. Default: keep it.
  - `--feature <name>`: the feature whose backlog moves (`<feature>` or `<repo>/<feature>`). Default: the feature folder the queue ran the run from.
  - Example (all options): `workboy finish eta-stmt --yes --force --delete-branch --feature pms/invoices --repo ~/Projects/pharmacy-management-system`

### `workboy queue`: work through a ticket roadmap unattended

A queue is a folder of tickets (one ticket is one run's worth of work). Each ticket waits for the tickets it depends on.

- **`queue status --map <folder> [--repo <path>]`** shows the counts, the next tickets in order, and the tickets waiting for you.
  - `--map`: the folder that holds the tickets (a `tickets/` folder inside it). Required. Relative to the repo, or an absolute path.
  - Example: `workboy queue status --map ~/Projects/workboy/data/plans/isupply-mail/wayfinder --repo ~/Projects/isupply-mail`
- **`queue run --map <folder> [--repo <path>] [--max N] [--budget-usd X] [--answers MODE] [--dry-run] [--detach]`** builds the next ticket, then the next, until one parks or a limit is reached.
  - `--map`: the folder that holds the tickets. Required.
  - `--max N`: stop after N runs.
  - `--budget-usd X`: stop once the runs have cost X dollars.
  - `--answers owner|judgement|manager`: who answers the run's questions. Default `judgement`.
  - `--dry-run`: list what would run, start nothing.
  - `--detach`: run in the background and print the log path.
  - Example (all options): `workboy queue run --map ~/Projects/workboy/data/plans/isupply-mail/wayfinder --repo ~/Projects/isupply-mail --max 3 --budget-usd 20 --answers judgement --dry-run --detach`

A run that parks writes a note in `data/parked/`. Fix the cause, then `workboy run resume <slug>` and start the queue again.

### `workboy config`: the repo's settings

- **`config where [--repo <path>]`** prints which settings file is in use, or `none` with the two places it looked. workboy checks `data/repos/<name>.toml` first, then `.workboy.toml` in the repo.
  - Example: `workboy config where --repo ~/Projects/pharmacy-management-system`
- **Branch names in the settings file** (no command; keys in `data/repos/<name>.toml` or `.workboy.toml`). Each takes one branch name or a list of names, for example `development_branch = ["develop", "dev"]`. A name with spaces, an empty list or a number is refused with a message naming the key.
  - `main_branch`: the main branch of the repo. A list is tried in order and the first name that exists on origin wins. Default: `main`, else `master`, else origin's default branch. Set it when origin has both `main` and `master` and the real one is `master`, for example `main_branch = "master"`.
  - `development_branch`: the development branch or branches. Every listed name that exists on origin counts. Default: `development`, `develop`, `dev`.
  - `staging_branch`: the same for staging. Default: `staging`, `stg`.
  - These decide which branches count as "development or staging work" in the branch checks (and in the "nothing new to review" check of `review start` and `review resume`). Setting one replaces its default list.
  - Example (all three keys): `main_branch = ["main", "master"]`, `development_branch = ["develop", "development"]`, `staging_branch = "staging"`

### `workboy backlog`: a feature's own small backlog

- **`backlog add <repo> <feature> "<text>" [--size S|M|L|XL] [--source <note>]`** adds an open item to `data/plans/<repo>/<feature>/BACKLOG.md`. `--source` says where it came from, for example a review finding.
  - Example (all options): `workboy backlog add pms invoices "check the rounding on refunds" --size S --source "review F3"`
- **`backlog list [<repo> <feature>]`** prints one feature's items, or every feature that has a backlog.
  - Example: `workboy backlog list pms invoices`
- **`backlog transfer <repo> <feature>`** appends the open items to the main backlog (`data/backlog/BACKLOG.md`) as `- [ ] <repo>: <text>. From feature <feature>. (size: ..) [status: todo]` and marks them `[moved]`. Running it again moves nothing. An item with no size gets `M`.
  - Example: `workboy backlog transfer pms invoices`

### `workboy worktrees`: the list of every worktree on this machine

Results go to `data/worktrees.md`, with a verdict for each worktree: keep, or delete when its work is merged or pushed and no run uses it.

- **`worktrees report [--no-model]`** rewrites `data/worktrees.md` from git.
  - `--no-model`: ask no model. The two guessed lines say `unknown`.
  - Example: `workboy worktrees report --no-model`
- **`worktrees clean [--yes]`** checks every `delete` row again, then deletes the worktrees.
  - `--yes`: delete without asking first.
  - Example: `workboy worktrees clean --yes`

### `workboy review`: review a PR in a fresh worktree

- **`review start <feature branch> <PR number or link> [options]`** reads the PR, makes a worktree, merges the latest PR target branch in (as the PR itself would; the main branch when the PR has no target on origin), checks the branches and sorts the changed files. The changed files are counted against that same branch. Files that only came into the feature branch through merges of development or staging (merge noise) are left out: when the diff is more than 3 times the branch's own files and over 150 files, only the files the branch's own commits touched (plus real conflict fixes) are reviewed, and `SETUP.md` and the run log say how many were dropped and why. A review never goes on with more than 400 files: it keeps the own files, then the riskiest kinds, and says so loudly. Then it runs the stages: a change map, a planner, a rule sweep, reviewers, a deep check on money, permissions, sync and migrations, and a script that merges the findings.
  - `<feature branch>`: the branch to review (not the pivot, the throwaway merge branch). When the PR is opened from another branch, that one is checked as the pivot.
  - `<PR number or link>`: the PR number, or its Azure DevOps or GitHub link.
  - `--spec <file or text>`: the story the PR is for. Saved with the review, so later `resume`, `run` or `start` use it again.
  - `--target <branch>`: the branch the PR goes into. It is merged into the review and the changes are counted against it, and the branch checks use it. Default: the PR's target.
  - `--pivot <branch>`: the throwaway merge branch to check. Default: the PR's source branch, when it is not the feature branch.
  - `--main <branch>`: the main branch, used only when the PR has no target on origin (then it is merged in and compared against), and by the branch checks. Default: the `main_branch` repo setting, else `main`, else `master`, else origin's default branch.
  - `--checks`: also run style, static analysis and tests. Off by default, since CI runs them.
  - `--on-conflict auto|ask|park|haiku`: what to do when the merge conflicts. `auto` (the default) uses a script, no model: it keeps both sides of every conflicted text file, takes the review branch's version of lock files, generated files, binaries and delete/modify conflicts, and finishes the merge locally (nothing is pushed). Files the branch changed itself get a warning for the reviewers; the others are left out as merge noise. It parks only when the merge cannot be completed at all. `ask` asks you at a terminal (park or haiku); `park` keeps the review for later; `haiku` lets a small model try the merge.
  - `--dry-run`: read the PR and print what would happen. Creates nothing.
  - `--setup-only`: stop after setup. Run the agents later with `review run`.
  - `--fresh`: start the review over even though it exists. The old `setup.json` is kept as `setup.json.bak-<date-time>`; its cost and dates carry over.
  - `--heal-ai`: as in `review resume`.
  - `--focus <text>`: something specific the reviewers must also check. It is added to every reviewer's prompt as "The owner also asked you to check: ...", saved in `setup.json`, and used again by later resumes. Asking for it counts as asking for a new review, so the "nothing new to review" check below is skipped.
  - `--force`: review again even when nothing new was pushed since the last finished review (see "Nothing new to review" below). This is not the `--force` of `workboy retry`.
  - `--repo <path>`: the repo's main checkout.
  - Without `--fresh`, `start` on a review that already exists carries it on, the same as `review resume` (spec, rounds, cost and comments kept).
  - Example (all options): `workboy review start feature/eta-statement 17705 --target staging --pivot pivot/eta --main main --spec ~/specs/eta.md --checks --on-conflict auto --dry-run --setup-only --fresh --heal-ai --focus "the rounding in totals" --force --repo ~/Projects/pharmacy-management-system`
  - `start` on a saved review of the same key (the key comes from the work item, so another branch of the same work item lands on it) stops when the branch or the PR you typed is not the one the saved review is for. It says which ones differ: add `--fresh` for a new review of what you typed, or run `workboy review resume <key>` to carry on the old one.
  - `--fresh` also refuses while another workboy command is working on that review, the same as the commands that carry a review on.
- **`review resume <key> [--target B] [--pivot B] [--main B] [--spec <file or text>] [--on-conflict auto|ask|park|haiku] [--setup-only] [--feature B] [--pr N] [--heal-ai] [--focus <text>] [--force] [--repo <path>]`** fetches the PR again and carries on from the merge. Use it after the author pushed fixes, or after a review stopped half way (Ctrl-C, a crash, a restart). It also settles the open comment threads first. Before anything else it runs the automatic repair (see `workboy heal` below). When `setup.json` is missing or broken it is rebuilt from the review's `RECORD.md` and the PR.
  - `--target`, `--pivot`, `--main`: as in `review start`. Remembered for later.
  - `--spec`: a new story. It replaces the stored one.
  - `--on-conflict`: as in `review start`.
  - `--setup-only`: stop after setup.
  - `--feature <branch>`, `--pr <number>`: the feature branch and PR to rebuild the setup with, when `RECORD.md` does not say them (an older review made by the review skill).
  - `--heal-ai`: what the automatic repair can not fix goes to Haiku (a small, cheap Claude model), which works on copies of the review's record files only.
  - `--focus <text>`, `--force`: as in `review start`.
  - A review whose last pass finished and that has nothing new to review stops before the agents run: see "Nothing new to review" below.
  - Example (all options): `workboy review resume 17705 --spec ~/specs/eta-v2.md --on-conflict park --setup-only --feature feature/eta-statement --pr 17705 --heal-ai --focus "the rounding in totals" --force --repo ~/Projects/pharmacy-management-system`
- **`review run <key> [--reparse] [--heal-ai] [--repo <path>]`** runs the agent stages again on a finished setup. It runs the automatic repair first, and when the setup is not finished (it stopped half way) it finishes the setup before the agents start. It fetches first; if the feature or main branch moved, the worktree is updated before the agents start.
  - `--reparse`: read the findings file again.
  - `--heal-ai`: as in `review resume`.
  - Example (all options): `workboy review run 17705 --reparse --heal-ai --repo ~/Projects/pharmacy-management-system`
- **`review retry <key> [--force] [--heal-ai] [--repo <path>]`** gets a stuck review going again. The same as `workboy retry <key>` (below), for reviews only.
  - Example (all options): `workboy review retry 17705 --force --heal-ai --repo ~/Projects/pharmacy-management-system`
- **`review verdicts <key> [--date YYYY-MM-DD] [--repo <path>]`** lists each finding and how you judged it.
  - `--date`: the review's date, or its file name. Default: the newest review.
  - Example: `workboy review verdicts 17705 --date 2026-12-10 --repo ~/Projects/pharmacy-management-system`
- **`review post <key> [--date ...] [--dry-run] [--repost LABEL] [--repo <path>]`** posts the approved findings and replies as comments on the PR. It asks you to type `yes` first.
  - `--date`: as in `review verdicts`.
  - `--dry-run`: print every comment and post nothing.
  - `--repost LABEL`: post one item again. `LABEL` is the item's label as `review verdicts` shows it.
  - Example (all options): `workboy review post 17705 --date 2026-12-10 --dry-run --repost T2 --repo ~/Projects/pharmacy-management-system`
- **`review finish <key> [--yes] [--force] [--delete-branch] [--feature <name>]`** cleans up the review's worktree for good, the same way as `workboy finish` (above). The review's own files in `data/reviews/<key>/` stay; its `setup.json` says `finished`.
  - Example (all options): `workboy review finish 17705 --yes --force --delete-branch --feature pms/invoices`

**Big or odd PRs.** The review stages protect themselves; there is no option for this. Every prompt is size-checked before it is sent (an estimate in tokens, with a limit per stage, far under the model's window). An over-size prompt is rebuilt shorter in steps (shorter diffs, then hunk headers only, then no diffs and a trimmed file table), and the prompt and the run log say what was cut. When the planner fails, or a reviewer's slice is too big for one prompt, the files are split in code (no model) by folder, tests with their code, at most eight chunks, so every file is still reviewed and a failed planner is only a warning. A call that runs out of its dollar budget is retried once with double the budget (at most $12) and a shorter prompt; a prompt the model calls too long is retried once, shorter. Each stage also has a total spend ceiling over all its calls, retries and splits (three times its budget, one and a half times for the deep check); at the ceiling the stage stops and the review says so, with the cost. An INCOMPLETE review says what failed, how many files were reviewed and not, and lists at most 30 not-reviewed files ("and N more"); the findings of the chunks that worked are kept. The reviewers are told about merge noise (files dropped from the list) and about files a script merged by keeping both sides, so merge leftovers there are not findings.

**Nothing new to review.** `review start` on an existing review and `review resume` first fetch and run the branch checks (behind main, conflicts, development or staging merged in (information only: the review leaves merge noise out), a feature branch that looks like a pivot (also information: the review uses the PR's own changes), PR to main, and the feature against the pivot when both are known), print them and write them to `SETUP.md` and the "Branch checks" part of the last review file. Then they compare the feature branch's last *real* commit with the one last reviewed. The real commit is the newest non-merge commit that is not already in main or in a development or staging branch (see the branch settings under `workboy config`), so merging main, development or staging into the feature branch does not count as new work. When the two are the same, the last pass finished (an unfinished review carries on as before), and `--spec` and `--focus` did not ask for something new, the agents do not run, which saves their cost. The step that settles the PR's comment threads is part of a review pass, so it is skipped too. workboy prints which commit it was (short id, subject, date), when it was reviewed and how many merge commits came after it. At a terminal it then asks "Review again anyway? [y/N]" and, on `y`, "Anything specific you want checked? (Enter to skip)", and the answer is used like `--focus`. Without a terminal it exits 0 after the message; `--force` reviews again. Known limit: a rebase gives the commits new ids, so a rebased branch counts as new work (the review runs, or asks). `review run` is unchanged: it is the explicit command to run the agents again and never skips.

A review command stops its containers when it ends; `review resume` and `review run` start them again.

When a review pass stops before it finishes (Ctrl-C, a crash, `workboy retry`) and the PR's head commit has not moved, the next `review run` carries it on: every agent that already answered the same question is not called again, and its answer is used (the cost table says so). When Claude's usage limit is reached during a review, no new agent starts, the finished answers stay, and the review waits in its terminal until the reset time, a change of Claude account, or `workboy retry <key>`. The waits follow the same rule as a build run's (at least a minute, longer for repeats of the same agent); after 5 limit hits in a row for one agent the review stops and shows as parked, with `workboy retry <key>` to carry it on.

The review key is the work item number (`17705` above). If the review has no work item, the key is the branch name in lowercase with dashes.

The usual order is: `review start`, read the findings, `review verdicts`, `review post --dry-run`, then `review post`. After the author pushes, `review resume`.

### `workboy heal`: repair a broken review or run

`review start`, `review resume`, `review run` and `run resume` run this repair by themselves before they carry on. Type it yourself to see what is wrong, or to repair without carrying on.

- **`heal <review key or run name> [--ai] [--dry-run] [--repo <path>]`** checks and repairs, step by step:
  - Docker not running: starts it (it may ask for your password). When it can not, it parks the review and says the command to type.
  - The shared MySQL container stopped: starts it.
  - A review still marked as running with no workboy command working on it: marks it as interrupted, so `review resume` carries on from there.
  - The run record (`run.json`) or the review's `setup.json` broken or missing: rebuilt from the worktree, the compose file, `RECORD.md` and the PR. The broken file is kept as `<name>.bak-<date-time>`.
  - The pipeline state (`state.json`) broken: restored from the copy saved before its last write (`state.json.prev`).
  - The run's compose file broken, from another run or missing: made again, the old one kept as a `.bak` copy. A hand edit that still works is kept.
  - A half-built run (Ctrl-C during `worktree new`): finishes it. Missing databases are created empty; no database is ever dropped.
  - The worktree folder deleted: added again on its branch.
  - A review worktree with a merge left half done: the merge is aborted (the review merges again). Uncommitted changes in a review worktree are never deleted: they are saved as a commit under workboy's own git name `refs/workboy/stash/<run>-<date-time>` first, and only then cleared from the worktree. Git's stash list, which every worktree of the repo shares with your main checkout, is not used, so your own stash entries stay where they were. It says the `git -C <worktree> stash apply <commit>` command that brings the changes back. Only review worktrees (run names starting with `rv-`) in workboy's own worktree folder are ever cleaned: never the main checkout or a build run's worktree. Only branches named `review/...` are ever deleted.
  - A stopped container: started again from that run's own compose file.
  - A container whose PHP version does not fit the checked-out code's `composer.json` (for example PHP 8.2 for a branch that needs 8.5): the compose file is made again for the right PHP (or pointed at a prebuilt image) and the container recreated.
  - The run's patched `phpunit.xml` (a copy that names the run's own test database, mounted over the worktree's file) out of date or not seen by the container: made again from the worktree's committed `phpunit.xml` (the old copy kept as a `.bak` copy) and the container recreated. A merge can change the file, and git replacing it while the container runs makes the container lose the copy and read `DB_DATABASE=testing` again.
  - A `vendor/` that does not match `composer.lock`: replaced with a copy from another worktree with the same `composer.lock` whose own `vendor/` matches that lock, else by `composer install` in the run's container (with its PHP). A checkout whose `vendor/` is behind its lock (for example your main checkout after a pull without `composer install`) is never copied.
  - Laravel's package provider lists (`bootstrap/cache/packages.php` and `services.php`) left from an older `vendor/`: set aside as `.bak` copies whenever `vendor/` is replaced, or when they name a package or provider the installed `vendor/` does not have (`Class "...ServiceProvider" not found`). Laravel writes them again on its next start.
  - A review runs the `phpunit.xml`, PHP, `vendor/` and provider-list repairs again right after it merges the PR's target branch, before its database check, on the first `review start` too: the worktree was set up from the feature branch, and the merged code may need another PHP or other packages. What it can not repair stops the review with the reason.
  - When a review's database check fails, the error says why first (the lines of the command's output that look like an error, from stdout and stderr), then the whole command and its last output lines. The whole check output is kept in `database-check.txt` in the run's folder.
  - `--ai`: what the script can not fix goes to Haiku (a small, cheap Claude model). It works on copies of the record files in a temporary folder and can only read and edit those copies. workboy checks its result, puts back the names it must never change (worktree path, review branch, container, databases), keeps a `.bak` copy of each file it replaces, saves Haiku's notes as `heal-notes.md`, then runs the script repair again.
  - `--dry-run`: say what would be repaired; change nothing.
  - `--repo <path>`: the repo of a run. A review knows its repo.
  - It refuses to repair a build run while the run's loop (the background process that drives it) is running, because the loop keeps rewriting the run's files; it suggests `workboy retry <slug>` instead, which stops the loop and repairs first. `--dry-run` still works.
  - Example (all options): `workboy heal 17705 --ai --dry-run --repo ~/Projects/pharmacy-management-system`

### `workboy retry`: get a stuck review or run going again

- **`retry <review key or run name> [--force] [--heal-ai] [--repo <path>]`** first runs the automatic repair (`workboy heal`, above), then does what the run or review needs. Whatever it starts runs with this shell's environment, so a different `CLAUDE_CONFIG_DIR` (another Claude account) set in this shell is used.
  - A build run waiting for the usage limit: stops the wait and carries on now.
  - A build run whose background process died, or that was stopped: starts it again.
  - A parked build run: carries it on like `run resume`, and gives the stage that hit its visit limit one more visit so it does not park again at once.
  - A build run whose step or manager call hangs: stops that step (it checks first that the process belongs to the run) and starts the run again; the step's next attempt continues from where it was. When the step's log was written in the last two minutes it may still be working, so it asks for `--force` and says why, with the step's last command. When the log has been quiet for longer but a command the step started is still running (often a long test run), it also asks for `--force` and shows that command.
  - A build run waiting for your approval or answer: prints the question and the exact command; changes nothing.
  - A run that is done or closed, or a review that is finished: says so.
  - A review that no command works on: carries on here from the first unfinished stage, using the answers the unfinished pass already got.
  - A review running in another terminal but hung, or waiting for the usage limit: stops that command (after checking the process is that review command; the same two-minute `--force` rule, except while it waits for the usage limit), then carries on here.
  - `--force`: stop a step or review command even when it wrote to its logs in the last two minutes.
  - `--heal-ai`: as in `workboy heal --ai`.
  - `--repo <path>`: the repo of a run. A review knows its repo.
  - Example (all options): `workboy retry eta-stmt --force --heal-ai --repo ~/Projects/pharmacy-management-system`

### `workboy dashboard`: the page over the data folder

- **`dashboard [start|stop|status] [--port N] [--no-browser]`** runs a page that shows files, runs and review verdicts. It listens on this machine only (127.0.0.1).
  - `start` (default), `stop` or `status`.
  - `--port N`: the port to try first. Default 8765.
  - `--no-browser`: do not open the browser.
  - Example (all options): `workboy dashboard start --port 8800 --no-browser`
  - `workboy dashboard status` tells you if it is running. `workboy dashboard stop` shuts it down.
  - **The run as steps.** A run's page shows a summary card (state, what it is waiting for, total time and cost, one row per step with its model, status, time, cost and a one-line result taken from the agent's own final output) and, below it, the log where each agent session is one collapsed step. Open a step to see its prompt, its output and its commands, each in its own fold; consecutive commands show as "12 commands". Failed steps are red, a running step shows its last line, and a refresh keeps what you opened open. Logs from before this change are grouped too: a step runs from "started <stage>" to its "ended" line, and a model call outside any span is a step of its own.
  - **Retry button.** Every run or review that is not finished has a Retry button. It runs `workboy retry <id>` (the one command the page can run, with the same token and Host/Origin checks as the other buttons) in a new process, so it uses whichever Claude account is logged in on this machine (`/login` in `claude` changes it for the dashboard and every terminal alike). The one exception is a terminal where you set a different `CLAUDE_CONFIG_DIR` by hand: the dashboard does not see that, so type `workboy retry <id>` in that terminal. A review's page also shows its branch checks. What the retry prints is kept in `retry.log` in the run's folder (`data/runs/<repo>-<slug>/`) or the review's folder (`data/reviews/<key>/`); a long retry goes on writing there after the page shows its first lines.

### Not for typing

- `_step` and `_loop` are internal. workboy starts them itself. Do not run them by hand.

---

## Part 2: the overnight runner (`scripts/night.py`)

Run these from the `api-workspace` repo root, as `python3 scripts/night.py ...` or `scripts/night.py ...`. The runner works through a queue of items in parallel lanes, with no long-running coordinator. It plans, builds with free models, reviews, and lands each finished item on the local `main` branch.

The `/night` skill in the same repo gives Claude the same commands and the rules around them.

The item names and file paths in the examples are made up. Replace them with real ones from `docs/backlog.md` or your own queue file.

### Starting and changing a run

- **`start <queue file | item ids...> [--lanes N]`** checks everything first, then starts the loop in the background.
  - `<queue file | item ids...>`: a queue file, or one or more item names.
  - `--lanes N`: how many lanes run at once. Default 4, at most 6.
  - Example (queue file, all options): `scripts/night.py start docs/plans/queue-tonight.txt --lanes 4`
  - Example (item names, all options): `scripts/night.py start invoice-export-filter credit-note-totals --lanes 2`
- **`add <queue file | item ids...> [--before ID] [--run ID] [--no-start]`** adds more items to a run that is stopped but still open. Items go to the end, or ahead of the item named with `--before`.
  - `--before ID`: put the new items ahead of this item.
  - `--run ID`: the run to add to. Default: the latest run.
  - `--no-start`: only add the items. Leave the loop stopped.
  - Example (all options): `scripts/night.py add docs/plans/extra.txt --before credit-note-totals --run 20261212-230000 --no-start`
- **`lanes <1-6> [--run ID]`** changes how many lanes the stopped, open run may use. Lanes already running are not stopped.
  - `--run ID`: the run to change. Default: the latest run.
  - Example (all options): `scripts/night.py lanes 2 --run 20261212-230000`

To add items or change lanes, stop the run first and wait for the loop to end: `scripts/night.py stop`, then the other command, then `scripts/night.py resume`.

### Checking on a run

- **`status [--run ID] [--report] [--raw] [--json]`** prints a short snapshot: counts, each item's step and estimated finish time, any usage-limit pause, memory, spend and recent events.
  - `--run ID`: the run to show. Default: the latest run.
  - `--json`: the snapshot as JSON, for programs. Do not parse the text.
  - `--report`: print the morning report as a summary.
  - `--raw`: with `--report`, print the full `REPORT.md` as written.
  - Example (all options): `scripts/night.py status --run 20261212-230000 --json`
  - Example (report): `scripts/night.py status --run 20261212-230000 --report --raw`
- **`watch [--interval S] [--run ID]`** redraws the status view in place until the run closes. Ctrl-C only stops watching; the run keeps going.
  - `--interval S`: seconds between redraws. Default 5 (60 when the output is not a terminal).
  - `--run ID`: the run to watch. Default: the latest run.
  - Example (all options): `scripts/night.py watch --interval 10 --run 20261212-230000`

### Pausing, resuming and finishing

- **`stop [--run ID]`** starts no new step. Steps already running end on their own. Everything is kept.
  - Example (all options): `scripts/night.py stop --run 20261212-230000`
- **`resume [--run ID] [--if-interrupted]`** continues after a shutdown or crash. It is safe to run while the loop is already running: it says so and exits.
  - `--if-interrupted`: resume only a run that was cut off, and do nothing otherwise. This is what the login unit runs.
  - Example (all options): `scripts/night.py resume --run 20261212-230000 --if-interrupted`
- **`finish [--no-push] [--no-wait] [--grace MINUTES] [--run ID]`** is the owner's command to finish. No new item starts. Work in flight gets the time limit (see below). Then come the full check run, the live UI walk, the closing commit, the push to `origin/main` (only when the full run is green), housekeeping and the report.
  - `--no-push`: close the run without pushing.
  - `--no-wait`: return at once instead of waiting for the report.
  - `--grace MINUTES`: how long work in flight may run after `finish` starts. `0` means no limit.
  - `--run ID`: the run to finish. Default: the latest run.
  - Example (all options): `scripts/night.py finish --no-push --no-wait --grace 30 --run 20261212-230000`

**Warning:** the push to `origin/main` starts the production deploy. Only run `finish` yourself, when you mean it. A run whose queue runs out closes by itself without pushing, and `finish` then only pushes.

### Giving parked items a second go

A parked item is one that stopped with its lane and work kept, because it needed a person or hit a limit.

- **`salvage <id>... | --all [--no-push] [--no-wait] [--grace MINUTES] [--run ID]`** re-queues the parked items at the step they stopped at. Their lane's work stays in place. The run reopens, then closes the usual way.
  - `<id>...`: the parked items to re-queue. Use this or `--all`, not both.
  - `--all`: every parked item. Those that cannot be salvaged are listed with the reason.
  - `--no-push`: close again without pushing.
  - `--no-wait`: return at once instead of waiting for the report.
  - `--grace MINUTES`: time limit for the re-queued work.
  - `--run ID`: the run to salvage from. Default: the latest run.
  - Example (named items, all options): `scripts/night.py salvage credit-note-totals rounding-in-totals --no-push --no-wait --grace 45 --run 20261212-230000`
  - Example (every parked item): `scripts/night.py salvage --all --no-push --grace 45 --run 20261212-230000`

Salvage refuses an item that was never started, whose lane is gone, that needs the owner's decision, or whose lane is in the middle of a landing. It also refuses while anything still runs, so run `stop` first and wait.

### Starting the run after a restart

- **`autoresume install | remove | status`** manages a systemd user unit that runs `resume --if-interrupted` at login. It resumes only a run that was cut off and that you did not stop. It waits up to 15 minutes for Docker first.
  - `install`: add the unit (once). `remove`: delete it. `status`: show whether it is installed.
  - Example: `scripts/night.py autoresume install`

### The queue file

One item per line. Blank lines and lines starting with `#` are skipped.

```text
<id> [keep] [- <statement>] [from: <ref> | from-diff: <base>..<ref>] [after: <id>,<id>]
```

- `<id>`: the item's name. Without a statement, the runner looks the id up in `docs/backlog.md`.
- `keep`: never give this item to the free model. Use it for work on login, tenancy, the proxy, credentials, shared migrations, public contracts, the workflow itself, and constraint docs.
- `- <statement>`: the work described in one line, when the backlog has no entry for it.
- `from: <ref>`: starts the item from one earlier commit (for example, a `wip/...` branch).
- `from-diff: <base>..<ref>`: starts the item from the changes between two refs.
- `after: <id>,<id>`: waits for those items to land first.

Example queue file, with every field used on at least one line:

```text
# tonight
invoice-export-filter
credit-note-totals after: invoice-export-filter
rounding-in-totals keep - Round line totals to two decimals before summing
statement-footer from: wip/statement-footer
totals-report from-diff: main..wip/totals-report keep after: credit-note-totals,rounding-in-totals
```

Before starting: each item must be promoted in the backlog, the main checkout must be on `main`, and the OpenCode window must be closed (the start refuses otherwise). Your uncommitted work is stashed for the run and restored at close.

### Time limit when finishing

After `finish` starts, work still running gets a time limit: `--grace`, else the `NIGHT_FINISH_GRACE_MIN` setting, else 1.5 times the longest typical worker step, kept between 20 and 45 minutes. Past the limit, a running build or fix is stopped and the item is parked with its work kept. Reviews, checks and landings are never cut short. A parked item cut this way is not a failure: `salvage` continues it.

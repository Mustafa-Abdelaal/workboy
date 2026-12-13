# Commands: workboy and the overnight runner

> **Read this first.** This is the one place for every command you can type. It covers the `workboy` command (in this folder) and the overnight runner `scripts/night.py` (in the `api-workspace` repo). Each command lists every option it accepts, and its example passes all of them, so you can see what each one looks like when used.

Terms used below:

- **Worktree**: a second folder of the same git repo, on its own branch. Work done there never touches your main checkout.
- **Slug**: a short name you pick for one run, such as `eta-stmt`. You type it again to check on that run.
- **PR**: a pull request, the proposed change that a review looks at.
- **Lane**: one worktree the overnight runner uses for one item, so several items can run at once.
- **Work item**: the Azure DevOps item number for a piece of work, such as `17705`.

In the examples, `<...>` marks a value you replace. Everything else is literal.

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
  - `--answers owner|judgement|manager`: who answers when the run has a question. Default `owner`.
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
- **`run status [<slug>] [--json] [--repo <path>]`** shows one run's stage, cost and how long its log has been quiet. Without a slug it lists every run. `--json` prints the same as JSON.
  - Example (all options): `workboy run status eta-stmt --json --repo ~/Projects/pharmacy-management-system`
- **`run list [--repo <path>]`** lists the runs.
  - Example: `workboy run list --repo ~/Projects/pharmacy-management-system`
- **`run watch <slug> [--repo <path>]`** follows one run live.
  - Example: `workboy run watch eta-stmt --repo ~/Projects/pharmacy-management-system`
- **`run stop <slug> [--repo <path>]`** stops a run.
  - Example: `workboy run stop eta-stmt --repo ~/Projects/pharmacy-management-system`
- **`run resume <slug> [--repo <path>]`** continues a stopped run.
  - Example: `workboy run resume eta-stmt --repo ~/Projects/pharmacy-management-system`
- **`run approve <slug> [--repo <path>]`** approves the step the run is waiting on.
  - Example: `workboy run approve eta-stmt --repo ~/Projects/pharmacy-management-system`
- **`run answer <slug> <text> [--repo <path>]`** answers the question the run is waiting on. Start the text with `@` to read the answer from a file.
  - Example (text): `workboy run answer eta-stmt "Use the statement date, not the posting date." --repo ~/Projects/pharmacy-management-system`
  - Example (file): `workboy run answer eta-stmt @~/answers/eta-answer.md --repo ~/Projects/pharmacy-management-system`
- **`run report <slug> [--repo <path>]`** writes and prints the run's `REPORT.md`.
  - Example: `workboy run report eta-stmt --repo ~/Projects/pharmacy-management-system`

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

### `workboy worktrees`: the list of every worktree on this machine

Results go to `data/worktrees.md`, with a verdict for each worktree: keep, or delete when its work is merged or pushed and no run uses it.

- **`worktrees report [--no-model]`** rewrites `data/worktrees.md` from git.
  - `--no-model`: ask no model. The two guessed lines say `unknown`.
  - Example: `workboy worktrees report --no-model`
- **`worktrees clean [--yes]`** checks every `delete` row again, then deletes the worktrees.
  - `--yes`: delete without asking first.
  - Example: `workboy worktrees clean --yes`

### `workboy review`: review a PR in a fresh worktree

- **`review start <feature branch> <PR number or link> [options]`** reads the PR, makes a worktree, merges the target branch in and sorts the changed files. Then it runs the stages: a change map, a planner, a rule sweep, reviewers, a deep check on money, permissions, sync and migrations, and a script that merges the findings.
  - `<feature branch>`: the branch to review. It may differ from the PR's own source branch.
  - `<PR number or link>`: the PR number, or its Azure DevOps or GitHub link.
  - `--spec <file or text>`: the story the PR is for.
  - `--checks`: also run style, static analysis and tests. Off by default, since CI runs them.
  - `--on-conflict ask|park|haiku`: what to do when the merge conflicts. `ask` stops and asks you; `park` keeps the review for later; `haiku` lets a small model try the merge.
  - `--dry-run`: read the PR and print what would happen. Creates nothing.
  - `--setup-only`: stop after setup. Run the agents later with `review run`.
  - `--repo <path>`: the repo's main checkout.
  - Example (all options): `workboy review start feature/eta-statement 17705 --spec ~/specs/eta.md --checks --on-conflict ask --dry-run --setup-only --repo ~/Projects/pharmacy-management-system`
- **`review resume <key> [--spec <file or text>] [--on-conflict ask|park|haiku] [--setup-only] [--repo <path>]`** fetches the PR again and carries on from the merge. Use it after the author pushed fixes. It also settles the open comment threads first.
  - `--spec`: a new story. It replaces the stored one.
  - `--on-conflict`: as in `review start`.
  - `--setup-only`: stop after setup.
  - Example (all options): `workboy review resume 17705 --spec ~/specs/eta-v2.md --on-conflict park --setup-only --repo ~/Projects/pharmacy-management-system`
- **`review run <key> [--reparse] [--repo <path>]`** runs the agent stages again on a finished setup.
  - `--reparse`: read the findings file again.
  - Example: `workboy review run 17705 --reparse --repo ~/Projects/pharmacy-management-system`
- **`review verdicts <key> [--date YYYY-MM-DD] [--repo <path>]`** lists each finding and how you judged it.
  - `--date`: the review's date, or its file name. Default: the newest review.
  - Example: `workboy review verdicts 17705 --date 2026-12-10 --repo ~/Projects/pharmacy-management-system`
- **`review post <key> [--date ...] [--dry-run] [--repost LABEL] [--repo <path>]`** posts the approved findings and replies as comments on the PR. It asks you to type `yes` first.
  - `--date`: as in `review verdicts`.
  - `--dry-run`: print every comment and post nothing.
  - `--repost LABEL`: post one item again. `LABEL` is the item's label as `review verdicts` shows it.
  - Example (all options): `workboy review post 17705 --date 2026-12-10 --dry-run --repost T2 --repo ~/Projects/pharmacy-management-system`

The review key is the work item number (`17705` above). If the review has no work item, the key is the branch name in lowercase with dashes.

The usual order is: `review start`, read the findings, `review verdicts`, `review post --dry-run`, then `review post`. After the author pushes, `review resume`.

### `workboy dashboard`: the page over the data folder

- **`dashboard [start|stop|status] [--port N] [--no-browser]`** runs a page that shows files, runs and review verdicts. It listens on this machine only (127.0.0.1).
  - `start` (default), `stop` or `status`.
  - `--port N`: the port to try first. Default 8765.
  - `--no-browser`: do not open the browser.
  - Example (all options): `workboy dashboard start --port 8800 --no-browser`
  - `workboy dashboard status` tells you if it is running. `workboy dashboard stop` shuts it down.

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

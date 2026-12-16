# workboy

> **Read this first.** workboy is your own command for handing work to Claude agents: it builds tickets and reviews pull requests (PRs) in throwaway git worktrees, so your own checkout is never touched.
> Its private data (backlog, plans, reviews, run status) lives in `~/Projects/workboy/data`, which is part of this repo.
>
> - **Work directly on main: no branches or pull requests until there are other contributors.**
> - **data/ is part of this repo and holds company code, so the repo must stay private.**
> Start with `workboy dashboard`: one page that shows every run and review and lets you act on them.

## A new machine, and keeping machines in step

**New machine:** clone [claude-config](https://github.com/Mustafa-Abdelaal/claude-config) and run its `install.sh`. It clones this repo into `~/Projects/workboy`, links the commands and restores the model testing data. The steps left to do by hand (logins, keys, cloning the work repos) are listed under "New machine" in its README.

**Sync between devices.** Before switching machine:

    cd ~/Projects/claude-config && ./collect.sh && git commit -am "sync" && git push    # also collects model testing data into data/
    cd ~/Projects/workboy && git add -A && git commit -m "sync" && git push

On the other machine:

    cd ~/Projects/workboy && git pull && python3 data/model-lab/sync.py restore    # --force replaces older local files
    cd ~/claude-config && git pull && ./install.sh                                # wherever claude-config is cloned

Commit or stash local changes before pulling. `data/model-lab/README.md` says what `collect` and `restore` move.

## What workboy does

You give workboy a piece of work, and it does it in a fresh copy of the repo. A **worktree** is a second folder of the same git repo on its own branch, so a run can change files, start containers and run tests without disturbing your main checkout. Anything a script can do, a script does (the same result every time, no model cost); agents only do the thinking: reading code, judging it, writing code and findings. Each run writes a short status file into the data folder, so one place shows everything going on.

| Command group | What it is for |
|---|---|
| `run` | Build one piece of work through a **pipeline** (a list of stages) in a fresh worktree |
| `queue` | Build a whole feature's tickets one after the other, unattended |
| `config` | Show which settings file a repo uses |
| `worktree` | Make, check, list and remove the worktree of one run by hand |
| `tool` | The safe commands an agent may run inside a run (tests, style, static analysis) |
| `worktrees` | The list of every worktree on the machine, and cleaning up the old ones |
| `review` | Review a PR, collect your verdicts, post the approved findings |
| `dashboard` | A local web page over the data folder, runs and reviews |

There is also `python3 rulemap.py`, a helper that shows which rule files an agent reads for which folders (see "Rule-file lists" below).

## Install and setup

### Requirements

- **Python 3.11 or newer** (workboy reads TOML with the built-in `tomllib`; nothing else to install).
- **`claude`**, the Claude Code command, signed in. Every agent stage runs through it.
- **`az`**, the Azure command, with its DevOps extension (`az extension add --name azure-devops`) and signed in (`az login`, or `az devops login` with a personal access token). Needed to review Azure DevOps PRs.
- **`gh`**, the GitHub command, signed in with `gh auth login`. Needed to review GitHub PRs.
- **Docker**, for PMS runs and reviews (the `pms` profile starts one php container per run on the shared MySQL and Redis).
- **`offload`** (optional). The review's rule sweep goes through `offload ask` first, and rejected findings add a line of model evidence through `offload evidence add`. Without it the sweep falls back to Haiku.
- **`graphify`** (optional). A review refreshes the code graph of its worktree when it is installed, and skips that step when it isn't.

### Where things are linked

- `~/.local/bin/workboy` points at `workboy.py`, so `workboy ...` works from any folder. `python3 ~/Projects/workboy/workboy.py ...` is the same thing.
- `~/Projects/workboard` points at `~/Projects/workboy/data` (the data folder's old name, kept for older notes).
- `~/.claude/tools/workboy` points at `~/Projects/workboy` (the tool's old place, kept for running sessions and older docs).

### Which repo a command works on

Most commands work on the repo you are standing in: run them from the repo's folder (or one of its worktrees), or pass `--repo <path>`. Running `workboy run start` from `~/Projects/workboy` without `--repo` would start a run on workboy itself. The review commands that take a review key (`run`, `resume`, `verdicts`, `post`) find the repo in the review's own files.

### Where a repo's settings live

A repo's workboy settings are one small TOML file. workboy looks in two places and uses the first it finds:

1. **The data folder: `~/Projects/workboy/data/repos/<name>.toml`**, where `<name>` is the folder name of the repo's main checkout (`pharmacy-management-system.toml` for `~/Projects/pharmacy-management-system`). A worktree of the repo finds the same file, because workboy maps it back to the main checkout first. The file must say which repo it is for, with `repo = "<path of the main checkout>"` (`~` allowed), because two repos in different folders can share a folder name (`~/Projects/a/app` and `~/Projects/b/app` would both look for `app.toml`). A data-folder file with no `repo` line, or one naming a different repo, is ignored with one warning naming the file, its `repo` value and the repo being run; workboy then uses the repo's `.workboy.toml`, if there is one.
2. **The repo itself: `.workboy.toml`** in the repo's root. It needs no `repo` line, and may not have one.

Why the data folder comes first: team repos such as PMS should carry no workboy files at all, since teammates don't use workboy, and your settings stay in the data folder of your own private repo. A repo that is yours alone (isupply-mail) can keep `.workboy.toml` next to its code. If both files exist, workboy uses the data-folder file and prints one warning naming both.

`workboy config where [--repo <path>]` prints the file in effect, or `none` with the two places it looked. When a data-folder file was skipped because of its `repo` line, a second line starting `ignored:` says why.

### The settings file: every key

Both places take the same keys. Every key is optional; an unknown key or a wrong type stops the command with a list of what is wrong and the path of the file (checked by `repoconfig.py`).

| Key | What it sets |
|---|---|
| `profile` | Which profile the repo uses (see below) |
| `pipeline` | The pipeline file `run start` and `queue run` use, relative to the repo or absolute (`~` works; use it in a data-folder file) |
| `[tools]` | Tool name to shell command, for example `check = "scripts/check"` |
| `[env]` | Environment variables for tools and shell stages; a leading `~` is expanded |
| `allow` | Extra permission rules for agents, for example `"Bash(cargo check*)"` |
| `commit_trailers` | Lines added to the commit a `land` publish stage makes |
| `test_lock_tools` | Tools that wait for the machine-wide test lock (default `test`, `check`) |
| `worker_hooks` | `true` lets agents run with the repo's own Claude Code hooks (default `false`) |
| `land_push` | `false` makes a `land` stage land on local `main` only, with no fetch or push (default `true`) |
| `main_branch` | The branch `workboy review` merges into the reviewed code and compares against: a name, or a list tried in order (the first that exists on origin wins). Default: `main`, else `master`, else origin's default branch. Set it when origin has both `main` and `master`, or when its default branch is `development` |
| `development_branch` | The development branch name, or a list of names, for the branch checks. Default: `development`, `develop`, `dev` |
| `staging_branch` | The same for staging. Default: `staging`, `stg` |
| `[review]` | Settings for `workboy review`, see below |
| `[rules]` | Which rule files go with which paths, see "Rule-file lists" |

**The three branches of a review.** The *feature* branch (taken from main) is what gets reviewed. The *target* is the branch the PR goes into. A *pivot* is an optional throwaway branch (the feature merged with the target to settle a conflict) that the PR is often opened from. A review reads all of them from `origin`, merges the latest **main** (not the target) into the feature branch and compares against main. The target and pivot are only checked, without a model: how far behind main the feature is, conflicts with the target, development or staging work carried into the feature branch, a PR that goes straight to production, and what a pivot is missing, adds or changed. The results are printed, and written to `SETUP.md` and the "Branch checks" part of the review file. A check never stops the review.

`[review]` accepts five keys:

- `kinds`: kind name to path patterns, for sorting changed files into kinds such as migration, money or auth. It replaces the built-in table.
- `rule_keywords`: kind name to words used to pick rule files for that kind.
- `rules_index`: the repo's rules index (default `docs/rules/index.md`).
- `deep_words`: kind name to regular expressions. A changed line matching one goes to the deep check (the Opus stage).
- `skill`: the repo's own review skill, a path inside the repo.

A real example, from isupply-mail:

```toml
profile = "scripts"
pipeline = ".workboy/pipeline.toml"
allow = ["Bash(cargo check*)", "Bash(pnpm install*)"]
worker_hooks = true
land_push = true

[tools]
check = "scripts/check"
test = "scripts/test"

[env]
CARGO_TARGET_DIR = "~/.cache/workboy/isupply-mail/target"
```

### Profiles

A **profile** is a file in `profiles/` that holds everything repo-specific: how a worktree is made and removed, and which tools exist. workboy picks one in this order: `--profile` on the command line, then `profile` in the repo's settings file, then `pms`.

- **`pms`**: the Laravel pharmacy system (rx-backend). Each run gets a worktree at `~/Projects/pms-run-<slug>`, its own php container on the shared Docker network, and its own databases named `rx_run_<slug>...`. Tools: `test`, `pint`, `phpstan`, `artisan`, `checks`. Never edit it for another repo.
- **`scratch`**: plain git, no containers or databases. The tests use it. Tools: `test`, `checks`.
- **`scripts`**: for repos whose own `scripts/` folder is the interface. The worktree is a sibling folder `<repo>-run-<slug>`; the tools come from `[tools]` in the repo's settings file.

`--profile` on the top level goes before the command group: `workboy --profile scratch worktree new try-1`.

### Pipelines that come with workboy

A **pipeline** is a TOML file listing a run's stages in order (`pipelines/`). Two are for PMS; both push the run's branch at the end (never to `main`: PMS work goes through a pull request), then remove the worktree, container and the run's databases. Both keep `slim_start` (agents start without your memory index and personal CLAUDE.md), a budget per stage and for the whole run, and the test-database safety of the `pms` profile. For money, auth, migration or sync work, move the building stages to Opus for that run: `--set implement.category=money-logic --set fix-checks.model=opus --set fix-review.model=opus`.

**`pms-feature.toml`: a whole feature with an approved feature doc and test ledger.** The **test ledger** is the list of behaviours, one ID per test, that the feature doc's tests must cover. Start it by hand with `run start --spec <feature doc> <ledger>`; it reads the suite folder and group from the ledger's header. Stages in order:

1. `harvest`: asks, once and up front, what the builder would otherwise ask.
2. `ledger-check`: a cheap read-only check of every ledger row against the code; rows the code forbids on purpose are marked UNREACHABLE and are not written as tests.
3. `write-tests`: writes the failing test suite, one test per ledger ID, and runs each new file once so its setup does not crash.
4. `implement`: builds until the suite passes; it fixes tests that crash in their own setup.
5. `checks`: Pint, the feature's suite, PHPStan on the changed files (no model). On failure `fix-checks` fixes and the checks run again.
6. `review-sweep` and `review-map`: a cheap model lists rule candidates and maps the change.
7. `review`: the review on the real diff. Findings go to `fix-review`, then `checks-2` (with `fix-checks-2`), then review again; two fix rounds at most.
8. `publish`: pushes the branch.

**`pms-ticket.toml`: one ticket written by `/plan`, no feature doc or ledger.** This is the pipeline `workboy queue` uses for PMS (set in `data/repos/pharmacy-management-system.toml`). The ticket is the whole spec, and its "Done when" lines are what the review judges. Stages in order:

1. `implement`: writes the tests the ticket's acceptance criteria name, then the code until they pass. Its model comes from the ticket's `category`.
2. `checks`: Pint, every test file under `tests/` this run added or changed, PHPStan on the changed files (no model). No test file counts as a failure. On failure `fix-checks` fixes and the checks run again.
3. `review-sweep` and `review-map`: as above.
4. `review`: the review against the ticket. Findings go to `fix-review`, then `checks-2` (with `fix-checks-2`), then review again; two fix rounds at most.
5. `publish`: pushes the branch. Nothing lands on `main`, so the queue marks the ticket `status: pushed` with `branch: <name>` (it can, because the ticket lives in the data folder, outside the repo), not `closed`. A pushed ticket never runs again. A ticket blocked by it waits until that branch is merged: each `queue run` fetches `origin` once and counts a pushed blocker as done only when its branch head is already in `origin/main`, then sets it to `closed`. If the fetch fails, pushed blockers count as not merged and the queue says so.

### `models.toml`: which model does what

- `[category.<name>]`: the model for each kind of task (the category names come from `~/.config/offload/categories.json`). Money, auth, migrations, concurrency, PR review and design decisions use Opus; code locating and log reading use Haiku; the rest Sonnet. A pipeline stage names a category, or a `model` directly.
- `[effort]`: the default thinking effort per model.
- `[review]`: the model for each review stage (change map and sweep Haiku, planner and reviewers Sonnet, deep check Opus).
- `[price.*]`: dollars per million tokens, used to estimate the cost of a step that is still running or was killed. An unknown model gets the deliberately high `default`.

### The data folder

`~/Projects/workboy/data` is part of this repo, so it is committed and pushed with the tool (which is why the repo must stay private). Set `WORKBOY_DATA_DIR` to use another folder (the tests do this, so they never touch your real data).

| Folder or file | What it holds |
|---|---|
| `backlog/BACKLOG.md` | Every open piece of work across all projects |
| `timeline/` | The plan for each limit week, `week-ending-<reset date>.md` |
| `repos/<name>.toml` | Settings per repo, for repos that should carry no workboy file (see "Where a repo's settings live") |
| `plans/` | Plans; `plans/<repo>/<feature>/tickets/` holds tickets for `workboy queue` |
| `parked/` | One note per paused piece of work, from `/park`, the queue or a parked review |
| `reviews/<key>/` | Everything one PR review writes (see "Files a review writes") |
| `runs/<repo>-<run>/status.json` | A short live status of every run and review |
| `worktrees.md` | The list of every worktree and its verdict, from `workboy worktrees report` |
| `workflows/` | How work is routed between Claude, free and paid models |
| `research/`, `designs/`, `ledger/` | Notes, design write-ups and the usage ledger |
| `local-dev/`, `tools/` | Local development helpers and small tools |
| `history/` | Saved brainstorms and follow-ups |
| `model-lab/` | Model testing data from `offload`, usage readings and OpenCode settings, moved between machines by `model-lab/sync.py` |
| `run-logs/` | Compressed logs of past runs, secrets removed |
| `repo-local/` | Your personal per-repo files (not in the team repos) |
| `.dashboard.json`, `.dashboard.log` | The running dashboard's port, token and log |
| `.worktrees-state.json` | What the worktree report last wrote, to tell your hand edits apart |

## Every command

Arguments in `<angle brackets>` are required; `[square brackets]` are optional. A **slug** is a run's short name: 1 to 24 lower-case letters, digits and dashes, not ending in `-test` or `-tenant` (database names would clash).

### Build runs: `workboy run`

A **run** builds one piece of work: it makes a worktree, then walks the pipeline's stages (agents that write code, shell checks, a gate waiting for your approval, a publish step that pushes or lands the work). The run's full state lives inside the repo at `.git/workboy/runs/<slug>/`.

**`run start`** makes the worktree and starts the run in the background.

    workboy run start <slug> --spec <file> [<file> ...] [options]

- `--spec <file> ...` (required): the spec files the agents work from, copied into the run.
- `--pipeline <file>`: the pipeline. Default: `pipeline` in the repo's settings file; without either, it stops.
- `--answers owner|judgement|manager`: who answers an agent's question. `owner` (default): an agent picks its recommended option, carries on and lists the question in `artifacts/open-questions.md` (counted in `run status` and shown in the run report); it stops and waits for you only when it cannot build anything sensible without the answer. `judgement` tells the agent once to decide itself and note it in `decisions.md`; `manager` asks an Opus manager agent, which falls back to you (or to judgement) when it has no basis. After an answer, a stall or a usage limit, a Claude session idle for more than 50 minutes is not continued (its prompt cache has expired, so continuing re-pays the whole conversation): a fresh session starts with a short "where you left off" note instead.
- `--no-push`: drop the publish stage; nothing is pushed and the worktree stays.
- `--no-evidence`: record no model evidence for this run (for trial runs).
- `--set STAGE.KEY=VALUE` (repeatable): override a stage setting for this run: `category`, `model`, `budget_usd`, `max_visits`, `timeout_s`, `escalate`, `tools` or `split`.
- `--var NAME=VALUE` (repeatable): a value for `{name}` placeholders in the pipeline.
- `--env NAME=VALUE` (repeatable): an environment variable for every agent, shell stage and publish step.
- `--base <ref>`: the commit to start from (default `origin/main` for `pms` and `scripts`, `HEAD` for `scratch`).
- `--branch <name>`: the run's branch (default `feature/<slug>`; `run/<slug>` with `scripts`).
- `--profile <name>`, `--repo <path>`: as above.

Example: `workboy run start eta-stmt --spec ~/specs/eta-statement.md --answers judgement --repo ~/Projects/pharmacy-management-system`

**`run status [<slug>]`** shows one run: stage, visit, cost, the running step's attempt and how long its log has been quiet. `--json` prints the same as JSON. Without a slug it lists every run, like `run list`. Example: `workboy run status eta-stmt`

**`run watch <slug>`** shows the status live, once a second. Ctrl-C stops watching; the run goes on.

**`run stop <slug>`** asks the run to stop: no new step starts and the running step may finish.

**`run resume <slug> [--heal-ai]`** carries on a parked or stopped run. The visit that parked runs again (continuing the agent's Claude session when it was cut off), so a stage allowed only one visit can still be retried. It runs the automatic repair first (see "Repairing a broken review or run" below); `--heal-ai` hands what the script can not fix to Haiku.

**`run approve <slug>`** lets a run waiting at a gate stage go on.

**`run answer <slug> <text>`** answers the question a run is waiting on. Start the text with `@` to read it from a file: `workboy run answer eta-stmt @answer.md`.

**`run report <slug>`** writes and prints `artifacts/REPORT.md`: every stage, its outcome and cost.

**`run list`** lists the repo's runs.

**`run reap [--dry-run]`** stops containers that a run left running after nothing drives it any more (see "A run's containers" below). `--dry-run` only lists them.

All of them accept `--repo <path>`.

#### The log made of steps

Every row of a run's `activity.jsonl` can carry a `step` id: a step process gets it from the `WORKBOY_STEP` environment variable, and a review's parallel agent calls set it per thread (`activity.in_step`), so their rows can interleave in the file and still be told apart. Each step writes a `step_start` row and a `step_end` row (title, model, status, seconds, cost, and a one-line result: the first meaningful line of the agent's final output, no model involved). `steplog.py` folds the rows into steps for the dashboard; `GET /api/run/steps` serves the fold and `GET /api/activity/row` one whole row (command output) by its byte offset. `POST /api/run/retry` and `POST /api/review/retry` run `workboy retry <id>` and nothing else; what it prints goes to `retry.log` in the run's or review's own folder, which is kept.

#### A run's containers

A PMS run has its own Docker containers (its compose project, named `rx-run-<slug>`). workboy now stops them whenever the process driving the run ends: the run parks, you stop it, it fails, the engine hits an error, you press Ctrl-C, or the process gets a SIGTERM. Stopping is `docker compose stop`: the containers, their volumes, the run's databases and the worktree all stay. `run resume` starts them again before the run goes on; if they won't start, the run parks and says why. Reviews do the same: a `review start`, `resume` or `run` stops its containers when it ends, and `review resume` or `review run` starts them again. Every stop is one `container` line in the run's activity log.

Only a hard kill (SIGKILL, a power cut) can leave containers running. `workboy run reap` finds them: it looks only at compose projects workboy recorded for a run, and stops one only when nothing runs that run (no loop, no step, no review command). Containers it doesn't know, and worktrees you made by hand with `workboy worktree new`, are never touched. It runs only when you type it.

### Finishing a run: `workboy finish`

When you are done with a run (merged, dropped, or just not needed), `finish` cleans it up for good:

    workboy finish <slug> [--repo <path>] [--yes] [--force] [--delete-branch] [--feature <name>]
    workboy review finish <key> [same options]

It refuses while the run is running (stop it first). It lists what it will remove and asks you to type `yes`, unless you pass `--yes`. Then it:

1. removes the containers and their volumes (`docker compose down -v`);
2. drops the run's databases and removes the worktree (the same code as `workboy worktree rm`); the branch stays unless you pass `--delete-branch`;
3. copies the activity log, the model calls and `REPORT.md` to `data/runs/<repo>-<slug>/archive/`, then deletes the run folder in `.git/workboy/runs/<slug>`;
4. marks the run `finished` in its `status.json` and drops its row from `data/worktrees.md`;
5. moves the open items of the feature's own backlog to the main backlog and prints them. The feature comes from the queue's map folder the run was started from, or from `--feature <name>` (or `<repo>/<name>`).

Safety: with uncommitted changes in the worktree, or commits on the branch that no remote has, it refuses and says which. `--force` goes ahead anyway; with `--force --delete-branch`, the unpushed commits are first kept on a new branch `workboy/rescued-<commit>`. Running `finish` twice does no harm: the second time it says the run is already finished. Example: `workboy finish eta-stmt --delete-branch --repo ~/Projects/pharmacy-management-system`

### A repo's settings: `workboy config`

**`config where [--repo <path>]`** prints the settings file workboy uses for the repo (see "Where a repo's settings live"), or `none` and the two places it looked. Example: `workboy config where --repo ~/Projects/pharmacy-management-system`

### A feature's own backlog: `workboy backlog`

While you work on a feature you notice things to do later. Drop them in the feature's own small backlog instead of the main one: `workboy backlog add <repo> <feature> "<text>" [--size S|M|L|XL]`. It is the file `data/plans/<repo>/<feature>/BACKLOG.md`, one line per item (`- [ ] text (size: S) [source: review F3]`, same style as the main backlog; size and source are optional). `workboy backlog list [<repo> <feature>]` shows them.

When the feature is finished, `workboy backlog transfer <repo> <feature>` copies every open item to the end of the main backlog (`- [ ] pms: text. From feature invoices. (size: M) [status: todo]`; no size means M) and marks the lines `[moved]` in the feature file. Run it twice and nothing is added twice. Items you ticked `[x]` as done stay behind. The dashboard has a Backlogs tab with the same things: add an item, mark one done, and a "Transfer to main backlog" button.

### The queue: `workboy queue`

The queue builds a feature's tickets one by one. A **ticket** is a Markdown file in `<map>/tickets/`, written by the `/plan` skill (see "Planning and building a feature"). The **map folder** is the feature's folder that holds `tickets/`.

**`queue status`** shows the counts, the tickets that would run next, and the tickets waiting for you.

    workboy queue status --map <folder> [--repo <path>]

`--map` (required) is relative to the repo or absolute. It exits 1 when a ticket is blocked by a ticket file that does not exist. Pushed tickets (built and pushed for a pull request, not on `main` yet) are listed with their branch and "waiting for merge"; `status` does not fetch, so it judges merges by the last fetch.

**`queue run`** builds the next ticket, waits for it, checks it closed on `main` (or, when the pipeline only pushes a branch, marks it `pushed`), then the next, until one parks or a limit is reached. A ticket blocked by a pushed ticket starts only once that branch is merged into `origin/main`.

    workboy queue run --map <folder> [--repo <path>] [--max N] [--budget-usd X] [--answers MODE] [--dry-run] [--detach]

- `--max N`: stop after N runs.
- `--budget-usd X`: stop once the runs have cost X dollars.
- `--answers`: as for `run start`, but the default here is `judgement` (nobody is there to answer).
- `--dry-run`: list the build order and start nothing.
- `--detach`: run in the background and print the log's path.

Example: `workboy queue run --repo ~/Projects/isupply-mail --map ~/Projects/workboy/data/plans/isupply-mail/wayfinder --max 1`

The repo needs a settings file (`data/repos/<name>.toml` or `.workboy.toml`) with at least `pipeline`. One queue per repo at a time. A ticket that parks, fails or waits ends the queue and writes a note in `data/parked/` saying where it stopped and the command that resumes it.

### One run's worktree: `workboy worktree`

Mostly used by `run start` and `run`'s clean-up; useful by hand to set up or remove a run's worktree.

- **`worktree new <slug> [--base <ref>] [--branch <name>] [--repo <path>]`**: make a run's worktree without starting a pipeline. For PMS this also creates its container, its own databases and its `.env` files; it needs `.env` and `.env.testing` in the main checkout. Example: `workboy worktree new try-login --repo ~/Projects/pharmacy-management-system`
- **`worktree check <slug> [--repo <path>]`**: for PMS, confirm the run's container is running and that its normal and testing settings point only at the run's own databases. Other profiles just say OK.
- **`worktree list [--repo <path>]`**: the repo's recorded runs, with unpushed commit counts.
- **`worktree rm <slug> [--force] [--delete-branch] [--repo <path>]`**: close a run: stop its container, drop its databases, remove the worktree. Without `--force` it refuses when there are uncommitted changes or commits not on any remote. `--delete-branch` also deletes the run's branch.

### Safe commands inside a run: `workboy tool`

    workboy tool <name> <slug> [--repo <path>] [-- <the command's own arguments>]

Runs one allowed command in a run's worktree. The profile decides the names (PMS: `test`, `pint`, `phpstan`, `artisan`, `checks`; scripts: the `[tools]` table). Tests and PHPStan first wait for free memory and a quiet CPU, so parallel runs don't starve each other. Example: `workboy tool test eta-stmt -- --filter=StatementTest`

### Every worktree on the machine: `workboy worktrees`

**`worktrees report [--no-model]`** rewrites `data/worktrees.md`. It finds every repo (from thoth's `repos.local.md`, `~/Projects` and `~/.claude`), fetches it, and gives each extra worktree a verdict from git facts:

- `delete`: nothing uncommitted, the work is merged or pushed, no workboy run uses it (or its folder is already gone).
- `keep`: unpushed commits, uncommitted changes, an open run, or a note in `data/parked/` that names it.
- `check first`: anything else, such as leftover files, a running container or an unreachable remote.

Haiku only writes two guessed lines per worktree (why it was probably made, what the uncommitted changes are); `--no-model` writes `unknown` instead and costs nothing.

**`worktrees clean [--yes]`** deletes the rows marked `delete`, checking each one again first. It asks `Delete these N worktrees? Type yes:`; `--yes` skips the question. Branches are never deleted.

### Reviewing PRs: `workboy review`

A **review key** names one review: the PR's linked work item id, else the feature branch's name. Everything for it goes into `data/reviews/<key>/`.

**`review start`** reads the PR, makes a review worktree, merges the latest main branch in, checks the branches, sorts the changed files, then runs the agent stages that write the review.

    workboy review start <feature branch> <PR number or link> [options]

- `<feature branch>`: the branch to review. It may differ from the PR's own source branch: when the PR comes from a pivot (a throwaway merge branch), review the feature branch and the pivot is checked against it.
- `<PR number or link>`: a number, or an Azure DevOps or GitHub PR link.
- `--spec <file or text>`: the story or feature description, plus anything you want looked at. It is saved with the review, so later `resume`, `run` or `start` use it again. Reviewers check that code, changed docs and tests match it and each other.
- `--target`, `--pivot`, `--main <branch>`: name the three branches yourself. Defaults: the PR's target; the PR's source branch when it is not the feature branch; the `main_branch` repo setting, else `main`, else `master`, else origin's default branch. Development and staging branches come from the `development_branch` and `staging_branch` settings (default `development`, `develop`, `dev` and `staging`, `stg`).
- `--checks`: also run style, static analysis and tests. Off by default, because CI runs them.
- `--on-conflict ask|park|haiku`: what to do when merging the main branch conflicts. `ask` (default) asks you; `park` stops and writes a note saying it waits for the author; `haiku` lets Haiku resolve the conflict locally (never pushed), and findings in those lines are marked as maybe coming from that fix.
- `--dry-run`: read the PR and print what would happen; create nothing.
- `--setup-only`: stop after the setup; run the agents later with `review run`.
- `--fresh`: start over a review that already exists. Without it, `start` on an existing review carries it on like `review resume`, but only when the branch and PR you typed are the ones it was for; otherwise it stops and says to use `--fresh` or `review resume <key>`. The old `setup.json` is kept as `setup.json.bak-<date-time>`. `--fresh` refuses while another workboy command is working on the review.
- `--heal-ai`: as for `review resume`.
- `--focus <text>`: something specific the reviewers must also check; kept for later resumes. It counts as asking for a new review.
- `--force`: review again even when nothing new was pushed since the last finished review (see below). Not the `--force` of `workboy retry`.
- `--repo <path>`: the repo (default: the folder you are in).

**Nothing new to review.** When `review start` finds an existing review, or on `review resume`, workboy compares the feature branch's last real commit (the newest non-merge commit that is not already in main, development or staging) with the one last reviewed. Merging main, development or staging into the branch does not count. If it is the same and the last pass finished, the agents do not run: you get the branch checks and a message saying which commit it was and when it was reviewed. At a terminal it asks "Review again anyway? [y/N]", then "Anything specific you want checked?"; without a terminal it exits 0, and `--force` reviews again. A rebase counts as new work. `review run` never skips.

Example: `workboy review start feature/eta-statement 17705 --spec ~/specs/eta.md --repo ~/Projects/pharmacy-management-system`

**`review run <key> [--reparse] [--heal-ai] [--repo <path>]`** runs, or runs again, the agent stages on a finished setup. When the setup stopped half way, it finishes the setup first. It fetches first, and updates the worktree when the feature or main branch moved. `--reparse` calls no model: it reads every stage's answer back from its saved log in `steps/` and rebuilds the review files (useful when a parsing bug lost an answer).

**`review resume <key> [--on-conflict ask|park|haiku] [--setup-only] [--feature <branch>] [--pr <number>] [--heal-ai] [--focus <text>] [--force] [--repo <path>]`** fetches again, moves the review branch to the author's latest commits, merges main again and reviews again. Use it after a parked conflict, after the author pushes fixes, and after a review stopped half way (Ctrl-C, a crash, a restart). `--on-conflict` defaults to what the review started with. A missing or broken `setup.json` is rebuilt from `RECORD.md` and the PR; `--feature` and `--pr` give the branch and PR when `RECORD.md` does not say them (older reviews made by the review skill). `--heal-ai` hands what the automatic repair can not fix to Haiku. `--focus` and `--force` are as in `review start`, including the "nothing new to review" check.

#### Getting a stuck review or run going again: `workboy retry`

`workboy retry <review key or run name> [--force] [--heal-ai] [--repo <path>]` (also `run retry` and `review retry`) repairs first (as `workboy heal`), then gets it going from your shell: it ends a usage-limit wait, starts a run whose background process died or was stopped, carries on a parked run (with one more visit for the stage that hit its limit), and stops a hung step, manager call or review command before starting again. Before stopping anything it checks the process belongs to that run or review; when its log was written in the last two minutes it asks for `--force`. A run waiting for your approval or answer only gets the question and the command to type. A review carries on from the first unfinished stage and uses again the answers the stopped pass already got at the same head commit.

When Claude's usage limit is reached, runs and reviews stop starting agents, keep what is finished, and show "waiting for usage limit until <time>". They carry on by themselves at that time, within a few seconds of a change of Claude account (`claude`, then `/login`; workboy reads only the account and organization ids from `.claude.json`, never tokens or emails), or on `workboy retry`. Each wait lasts at least a minute (even when the reset time has already passed) and grows when the same step hits the limit again: 1, 2, 5, then 10 minutes. After 5 hits in a row for one step the run or review parks and says to carry on with `workboy retry <name>` once the limit has reset. An ordinary error that only mentions a "rate limit" is not treated as the usage limit. A run whose background process died shows as "stopped unexpectedly", with `workboy retry <name>` as the next step. Full list: `commands.md`.

#### Repairing a broken review or run: `workboy heal`

`review start`, `review resume`, `review run` and `run resume` repair what they can by themselves before carrying on. `workboy heal <review key or run name> [--ai] [--dry-run] [--repo <path>]` does the same repair on its own. It starts Docker and the shared MySQL when they are down, marks a review still shown as running (with no workboy command working on it) as interrupted, rebuilds a broken `run.json` or `setup.json`, restores a broken `state.json` from its `state.json.prev` copy, makes a broken compose file again, finishes a half-built run, adds back a deleted worktree folder, aborts a merge left half done in a review worktree, and starts a stopped container from that run's own compose file. Uncommitted changes in a review worktree are saved as a commit under workboy's own git name `refs/workboy/stash/<run>-<date-time>` before the worktree is cleared (it prints the `git -C <worktree> stash apply <commit>` command that brings them back); git's stash list, shared with your main checkout, is never used. Only `rv-` review worktrees in workboy's own worktree folder are cleaned, and only `review/...` branches deleted; a build run's worktree and the main checkout are never changed. It refuses to repair a build run while its loop is running and suggests `workboy retry` instead. Every file it replaces is first copied to `<name>.bak-<date-time>`. `--dry-run` only says what it would do. `--ai` hands what is left to Haiku, which edits copies of the record files in a temporary folder; workboy checks the result and puts back the names Haiku must never change (worktree path, review branch, container, databases) before using it. Full list: `commands.md`.

**`review verdicts <key> [--date <date>] [--repo <path>]`** reads your verdicts from the review file and prints them. Each rejected finding adds one line of model evidence against the model that wrote it. `--date` picks a review by date (`2026-12-11`) or file name; default the newest.

**`review post <key> [--date <date>] [--dry-run] [--repost <label>] [--repo <path>]`** posts each approved finding as an inline comment, and replies on this tool's earlier threads whose settlement you approved.

- `--dry-run`: print every comment exactly as it would be posted; post nothing, add no evidence.
- `--repost F3` (repeatable): post a finding even though it looks like an earlier comment at the same lines.
- `--date`: as for `verdicts`.

### The dashboard: `workboy dashboard`

    workboy dashboard [start|stop|status] [--port N] [--no-browser]

`start` (the default) starts the page in the background, or reuses the running one, and opens your browser. `status` says whether it runs and prints its link; `stop` stops it. `--port` is the first port to try (default 8765); `--no-browser` doesn't open the browser.

The page shows the data folder as a file browser (Markdown rendered), every run from `data/runs/`, and on each review file approve and reject buttons that write the finding's `Verdict:` line. It updates by itself when a file changes.

- **Editing.** Every `.md` file has an Edit button. It swaps the page for a plain text box; Save (or Ctrl+S) writes the file, Cancel or Escape goes back. If the file changed on disk while you were typing (a run or a review wrote to it), the save is refused and the page says so, so you can copy your text and reload. Your open editor is never wiped by the live refresh.
- **Wide content.** Paragraphs keep a readable line length, but lists, code and tables use the whole screen. Long table cells wrap inside sensible column widths, and a table too wide for the screen scrolls sideways instead of squeezing.
- **The run monitor.** A selected run shows its stages as a strip (done, running, waiting for you, parked, failed), the current stage and visit, how long it has run, how long since its log last moved (amber after five quiet minutes), spend against the budget, and the full question with an answer box when it waits for you. Below that, the log reads as a timeline: one line per step (read a file, ran a command, edited a file, started a subagent), failed commands in red, long output folded to its first lines, and a last line with the cost and turns. It follows new lines as they come, stops following when you scroll up, and offers "jump to latest". A toggle shows the raw log instead. Only the newest part of a big log is read, and after that only the new bytes.

## Workflows, step by step

### Reviewing a PR end to end

1. **Start.** From the repo's folder: `workboy review start feature/eta-statement 17705 --spec story.md`. It sets up the worktree (for PMS with its own test database), then runs the stages: a change map (Haiku), a planner (Sonnet) that splits big PRs into at most four pieces, a rule sweep, reviewers (Sonnet, up to three at once), a deep check (Opus) on money, permissions, sync and migration lines and every Critical or Major finding, and a script that merges and numbers the findings.
2. **Read.** Open `data/reviews/<key>/CHANGES.md` first (what the PR does, the routes and screens, the schema, the flows, the files by flow, what QC should test), then `REVIEW-<date>.md`: a short box at the top, a summary table, then one section per finding (`### F1 · Major · TX3 · title`) with where, what's wrong, why it matters, how likely, how to make it happen and how to fix it.
3. **Write verdicts.** Each finding ends with the template line `Verdict: approve | reject · reason:`. Replace it with one of:

       Verdict: approve · reason: real bug, two refunds can run at once
       Verdict: reject · reason: already guarded in the controller

   Case, bold (`**Verdict:**`) and the separator (`·`, `-` or `|`) don't matter. Left as the template it counts as pending (not posted). Anything else, such as both words or another word, counts as unreadable. Or use the dashboard's buttons.
4. **Check.** `workboy review verdicts <key>` lists how each finding reads.
5. **Preview.** `workboy review post <key> --dry-run` prints every comment and where it will land. A finding's line can move, because the review worktree merged the target in; the preview says whether it is the same line, a moved one, or only the file.
6. **Post.** `workboy review post <key>`. It asks `Post these N comments and replies to PR <id>? Type yes:`, checks the PR has not moved, then posts. If it fails halfway, run it again: it posts only the rest.
7. **Re-review after the author pushes.** `workboy review resume <key>`. The new round first settles every open thread on the PR (fixed, not fixed, partly fixed or disputed). They appear in the new review file under "Earlier comment threads" as T1, T2 and so on. Threads this tool posted end with a `Verdict:` line: approve one and `review post` replies on the thread with the text shown, and marks it resolved when it is fixed. Threads other people posted are settled for the record only. A new finding at the same place as an open, unfixed thread of this tool is folded into that thread's settlement instead of being raised again.

### Planning and building a feature

1. In a Claude session in `~/Projects/isupply-thoth`, run `/plan`. The skill asks you questions until the feature is clear, reads the code and docs of every repo it touches, and writes tickets into `~/Projects/workboy/data/plans/<repo>/<feature>/tickets/` plus a short `map.md`.
2. Each ticket has a header block like this:

       ---
       status: open
       mode: afk
       category: pattern-feature
       assignee:
       blocked-by: [01-bootstrap-workspace]
       may-edit: [Cargo.lock]
       touches: [src/store/]
       ---

   `mode: afk` means the queue may build it; `hitl` means it waits for you. `blocked-by` lists the tickets (file names without `.md`) that must be closed first (or pushed and merged into `origin/main`). `status` is `open`, `closed`, or `pushed` (set by the queue, with `branch:`, when a run pushed a branch for a pull request). `may-edit` names protected files this ticket may change. `touches` names the folders the work is in, used to pick the rule files.
3. Check the tickets: `workboy queue status --repo <repo> --map <feature folder>`, then `workboy queue run --dry-run --repo <repo> --map <feature folder>`.
4. Build one to see it work: `workboy queue run --repo <repo> --map <feature folder> --max 1`. Drop `--max` to build them all; add `--detach` to run in the background.
5. Follow it in the dashboard. A run that parks writes a note in `data/parked/`; fix the cause, then `workboy run resume <slug>` and start the queue again.

### Cleaning up worktrees

1. `workboy worktrees report` writes `data/worktrees.md`.
2. Read it. Change a verdict by editing the word in the Verdict column; the next report keeps your choice until the worktree changes.
3. `workboy worktrees clean` checks every `delete` row again and asks before deleting. For a single run you are done with, `workboy finish <slug>` is the direct way: it also keeps the run's logs in an archive and moves the feature's leftover backlog items (see "Finishing a run"). `workboy worktree rm <slug>` removes only the worktree.

### Using the dashboard

1. `workboy dashboard` opens the page (the link carries a token; keep it to yourself).
2. Runs: pick a run to see its stage strip and its log as a timeline, and use resume, stop, approve or answer when a run needs you. A parked, stopped, done or failed run also has a Finish button: it first lists what `workboy finish` would remove (and anything that blocks it, such as uncommitted changes), lets you tick "also delete the branch", and finishes only after you confirm. The page never forces; for that, use `workboy finish --force` in a terminal.
3. Files: open any `.md` file and press Edit to fix it in place; Ctrl+S saves.
4. Reviews: open a `REVIEW-<date>.md` and press approve or reject on each finding, with a reason.
5. Posting: the page shows the exact `review post --dry-run` text first, and posts only after you type `yes`.
6. `workboy dashboard stop` when you are done.

## Safety rules built in

- **Posting needs a typed `yes`.** Without a terminal, `review post` refuses to ask and posts nothing. The dashboard asks the same way, and posts only if the comments are still exactly the ones you read.
- **Nothing is posted twice.** `posted.json` remembers every post and reply. Each comment also carries a hidden marker, so a post that `posted.json` missed is found on the PR and recorded instead of posted again. A finding that looks like an earlier comment at the same lines needs `--repost`.
- **Other people's threads are never touched.** Before replying or resolving, workboy reads the thread live and refuses one this tool didn't post.
- **The commit re-check.** Just before posting, workboy reads the PR again. If the author pushed while you were reading, nothing is posted. A settlement made at an older commit is skipped until the review runs again.
- **Repairs never lose work.** The automatic repair (`workboy heal`, and the start of `review start`, `resume`, `run` and `run resume`) never deletes uncommitted work (a review worktree's changes are kept as a commit under `refs/workboy/stash/`), never changes a build run's worktree or your main checkout, never drops a database, and copies every file to `<name>.bak-<date-time>` before replacing it. Haiku (with `--ai`) edits copies only, has no shell, and its result is checked before workboy uses it.
- **A review never pushes.** Its branch, `review/<name>`, has no upstream, and nothing in the review runs `git push`.
- **Test databases only.** PMS runs and reviews get their own databases (`rx_run_<slug>`, `rx_run_<slug>_test`). Before anything runs, workboy checks that the worktree's `.env` files name only those, never the database in your main `.env` or any known shared one; if it can't confirm that, it stops.
- **The dashboard's token.** It listens on `127.0.0.1` only. Every request needs the random token in its link, and buttons also check where the request came from. Saving an edit works only on `.md` files inside the data folder (a link pointing outside is refused), only if the file hasn't changed since you opened it, and replaces the file in one step so a crash never leaves half a file.
- **Failed reviews say so.** When a review stage fails, the review's top box says `INCOMPLETE` and names the failed stages and the files nobody read. "No findings" from a partial review is never shown as a clean review.

## Files a review writes

All in `data/reviews/<key>/`.

| File | What it is for |
|---|---|
| `setup.json` | Everything the setup found: the PR, its threads, changed files, kinds, rule files, entry points, costs |
| `SETUP.md` | A plain summary of the setup, and why it parked if it did |
| `spec.md` | The `--spec` text, when given |
| `CHANGES.md` | The change map, in this order: a read-this-first box and what the PR does; a table of routes and screens (screen, method, URI, severity, what changed) with the top things to look at; the schema changes, each migration with its `up()` code copied from the worktree; the flows, most important first, as short numbered stories; every file grouped by flow (one line per method, starting Added or Changed), then one table of tests; and QC checks by screen, written in screen names for QC to run as they are. Class names in backticks carry a hover title with the full class name. A correction from a reviewer or the deep check replaces the entry and takes any point it disproves out of every other place that repeats it (flows are not corrected). An old-shape map still renders, with files grouped by layer |
| `REVIEW-<date>.md` | The review you read and fill in; a second one the same day is `REVIEW-<date>-2.md` |
| `REVIEW-<date>.json` | The same findings as data, used for posting |
| `RECORD.md` | Every round, every finding's status and every PR thread, across reviews |
| `verdicts.json` | Which rejections already added model evidence, so it is never added twice |
| `posted.json` | Every comment and reply posted, with its thread |
| `steps/` | One folder per agent stage, with its log; `review run --reparse` reads these |

## Rule-file lists

Each agent gets only the rule files for the folders it works in. A repo gives the list in one of two ways.

**1. A `[rules]` table in the repo's settings file:**

```toml
[rules]
index = "docs/rules/index.md"        # optional: also read this rules index
always = ["docs/rules/general.md"]   # read for any change

[rules.paths]                         # rule file = path tokens
"docs/rules/tests.md" = ["tests/**", "!tests/e2e/**"]
"docs/rules/exemplars.md" = ["new:app/**/*.php"]

[rules.words]                         # rule file = words; a changed file containing one pulls it in
"docs/rules/transactions-locking.md" = ["DB::transaction", "lockForUpdate"]
```

**2. A Paths column in the rules index** (`[review].rules_index`, default `docs/rules/index.md`). The first cell links the rule file; the Paths cell holds path tokens in backticks; an optional Words column holds words:

```
| File | Load when the change touches | Paths | Words |
|---|---|---|---|
| [`general.md`](general.md) | any code at all | `always` | |
| [`tests.md`](tests.md) | anything under `tests/` except E2E | `tests/**` `!tests/e2e/**` | |
```

Path tokens:

- `glob`: `**` is any folders, `*` stays within one name, a trailing `/` means everything below.
- `!glob`: never for paths matching it.
- `new:glob`: only for files the change adds.
- `always`: for any change.

Check a repo's list with `python3 rulemap.py <repo> [path or folder/ ...]`. It prints where the list came from, any warnings (such as a rule file that doesn't exist), and the rule files for the paths you give. Without a list it prints `no rule list`, and workboy falls back to its older way of picking rule files (by the kind of each changed file).

## How a build run behaves

Short notes on what a run does on its own; the details are in `engine.py` and the profiles.

- **Stalls.** A step whose log stops growing for 20 minutes (90 minutes while it has child processes, such as a long test run) is killed and run again; after three stalls in a row the run parks.
- **Cost.** The running cost is estimated from the log with `[price.*]`. A step that passes 1.25 times its `budget_usd` is killed and the run parks.
- **No progress.** An agent that may write files but changes nothing in the worktree for four hours is killed and the run parks.
- **Split stages.** A stage with `split = true` may let its lead agent plan the work into up to 12 packages, each done by a fresh agent, then check that the pieces fit.
- **Heavy commands wait.** Tests and PHPStan wait for 2000 MB free memory and a 1-minute load of at most 0.75 per CPU. Each PMS run's container is held to 2 GB and 2 CPUs (`WORKBOY_RUN_MEM`, `WORKBOY_RUN_CPUS`).
- **Publish.** `mode = "push"` (default) pushes the run's branch. `mode = "land"` squashes the run into one commit and puts it on `main`: rebased onto `origin/main` and pushed (never forced), or with `land_push = false` only on local `main`. A failed land puts the branch back as it was.
- **Queue variables.** Queue runs set `WORKBOY_RUN=1` and `WORKBOY_MAY_EDIT` (the ticket's `may-edit` paths) for the repo's hooks, which agents only run with `worker_hooks = true`.

## Troubleshooting

- **`the Azure CLI is not signed in to Azure DevOps`**: run `az login` (or `az devops login` with a personal access token), then run the command again.
- **`the GitHub CLI is not signed in`**: run `gh auth login`.
- **`give --pipeline, or set pipeline in the repo's settings file (...)`**: `run start` doesn't know which pipeline to run. Pass `--pipeline ~/Projects/workboy/pipelines/pms-feature.toml` (a relative path is read from the folder you are in) or add the key.
- **`<path> has no workboy settings; add <data>/repos/<name>.toml or <path>/.workboy.toml`** from `queue run`: the queue only runs repos with a settings file; add one (the data-folder one for team repos) with at least `pipeline`.
- **`warning: two settings files for this repo; using A and ignoring B`**: the repo has both; delete the one you don't want.
- **`<path> is not inside a git repository`**: you ran the command outside the repo. `cd` into it or pass `--repo`.
- **`review <key> already exists; carrying it on`**: `review start` found the review and continues it. Add `--fresh` to start it over (the old `setup.json` is kept as a `.bak` copy).
- **`Docker is not running on this machine`**: workboy tried to start it. Run `sudo systemctl start docker`, wait a few seconds, then run the command again. The review is parked until then. (Tests set `WORKBOY_START_DOCKER=0` so workboy never tries to start Docker itself.)
- **`review <key> is being worked on by another workboy command right now`**: another `review` command holds it. Wait for it to end, or stop it, then run yours again.
- **`... cannot be read ...`** with `workboy heal <name>` next to it: a record file is broken. Run the `workboy heal` command it prints; add `--ai` when it says the script could not fix everything.
- **`kept as commit <sha> under workboy's own git name refs/workboy/stash/...`**: the repair found uncommitted changes in a review worktree. Nothing is lost: run the `git -C <worktree> stash apply <sha>` command it printed to get them back. Your own `git stash list` is not touched.
- **`the saved review <key> is for branch X, but you typed branch Y`**: `review start` found a review of the same key for another branch or PR. Add `--fresh` for a new review, or run `workboy review resume <key>` to carry on the old one.
- **`run '<slug>' is running right now ... not repaired while it runs`**: `workboy heal` will not change a run whose loop is working on it. Use `workboy retry <slug>`, which stops the loop and repairs first.
- **`Claude's usage limit stopped ... 5 times in a row`**: one step kept hitting the usage limit even after longer and longer waits, so the run or review parked. Once your limit has reset (or after `/login` to another account), run the `workboy retry` command it printed.
- **`the review's test database could not be confirmed safe`**: a `.env` file names a database that isn't the run's own, or your main `.env` is unreadable (for example owned by root after a Sail run). Fix the file; nothing ran.
- **`another queue is already running for <repo>`**: one queue per repo. Wait for it, or find it in the dashboard.
- **`the main checkout <repo> has uncommitted changes`** or **`is on <branch>, not main`**: the queue lands work on `main`, so the main checkout must be clean and on `main`.
- **`workboy: not asking without a terminal; run it in a terminal`**: `review post` was run from a script or agent. Run it yourself in a terminal, or post from the dashboard.
- **`the PR moved from commit X to Y while you were reading; nothing posted`**: the author pushed. Run `review post` again to see the comments at their new lines, or `review resume` to review the new commits.
- **`F3: looks like an earlier comment ... (pass --repost F3 to post it anyway)`**: an earlier comment at the same lines exists. Check the PR; repost only if it is really new.
- **`bad slug '...'`**: use 1 to 24 lower-case letters, digits and dashes, not ending in `-test` or `-tenant`.
- **`run '<slug>' already recorded; remove it first`**: close the old one with `workboy worktree rm <slug>`, or pick another slug.
- **A run parked**: `workboy run status <slug>` says why; fix the cause and `workboy run resume <slug>`.

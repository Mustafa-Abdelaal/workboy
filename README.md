# workboy

Runs a pipeline of stages (model workers, shell checks, a publish step) unattended in a git worktree of a repo.
Run it as `python3 workboy.py ...` from this folder; `workboy run start`, `status`, `watch`, `report` drive a run.

## Profiles

A profile (a file in `profiles/`) holds everything repo-specific: how a worktree is made and removed, which
commands exist, and what a worker may run.

- `pms`: the Laravel project (containers, databases, Sail wrappers). Never edit it for other repos.
- `scratch`: plain git, no tools beyond `test` and `checks`. Used by the tests.
- `scripts`: for repos whose own `scripts/` are the interface. Tools come from `.workboy.toml`.

The profile is chosen in this order: `--profile` on the command line, then `profile` in the repo's
`.workboy.toml`, then `pms`. The choices are simply the `.py` files in `profiles/`.

## `.workboy.toml` (in the repo root, all keys optional)

- `profile`: profile name.
- `pipeline`: pipeline file, relative to the repo or absolute. Used when `run start` gets no `--pipeline`.
- `[tools]`: tool name to command, for example `check = "scripts/check"`. Each runs in the worktree. A worker
  calls it through `<run>/bin/<name>`; a pipeline stage can call it with `workboy tool <name> <slug> -- args`.
- `[env]`: environment variables for tools and shell stages. A leading `~` is expanded.
- `allow`: extra permission rules for workers, for example `"Bash(cargo check*)"`.
- `commit_trailers`: lines added to the commit made by a `land` publish stage.
- `test_lock_tools`: tools that take the machine-wide test lock and wait for free memory (default `test`, `check`).
  The `scripts` profile keeps its old limits here (30 minutes for the lock, 10 for memory, no load check).
- `land_push`: `true` (default) or `false`; see below.

With the `scripts` profile, shell stages already run on the host in the worktree, so `host = true` is not needed.

## Publish modes

A `publish` stage has a `mode`.

- `push` (default): `git push -u origin <run branch>`. Nothing else.
- `land`: puts the work on `main`.
  1. All commits since the run's base are squashed into one commit. Its message comes from
     `<run dir>/commit-message.md` if a stage wrote it, else `chore(<slug>): land run <slug>`. The
     `commit_trailers` are appended. The commit runs the repo's hooks; if a hook fails the stage is FAIL
     and the hook output is in the report.
  2. With push on (default): fetch, rebase onto `origin/main`, `git push origin HEAD:main` (never forced; one
     retry after a rejection). The main checkout is fast-forwarded only if it has `main` checked out and is clean.
  3. With push off (`push = false` on the stage, or `land_push = false` in the config; the stage wins): no fetch,
     no push. The run is rebased onto local `main`, then local `main` is fast-forwarded. A dirty main checkout
     or a move that is not a fast-forward is FAIL.
  4. A rebase conflict is aborted and reported as FAIL with the conflicting paths. On any failure the run
     branch is put back as it was. With `cleanup = true` the worktree and the run branch are then removed.

Default timeout for a `land` stage is 1800 seconds because hooks run inside it.

## Heavy commands wait their turn (PMS profile)

`tool test` and `tool phpstan` first pass a start gate: they wait until the machine has at least `WORKBOY_MIN_MEM_MB`
(default 2000) MB of `MemAvailable` AND the 1-minute load average divided by the CPU count is at most
`WORKBOY_MAX_LOAD_PER_CORE` (default 0.75). The gate polls every 15 s and prints one line a minute saying what it waits
for and the current numbers. It has no end date; `WORKBOY_MEM_WAIT_S=<seconds>` sets one (the command then fails and
names the command to run later), for scripts that would rather fail than wait.

A checkout whose tests support their own tenant test database (`TEST_TENANT_DB_DATABASE`) runs tests in parallel with
other runs. An older checkout still takes the machine-wide test lock and waits until no other container runs tests;
both waits also have no end date (`WORKBOY_TEST_LOCK_WAIT_S`, `WORKBOY_OTHER_TESTS_WAIT_S` set one). The per-command
limits stay: a test run is stopped after `WORKBOY_TEST_TIMEOUT_S` (2400), PHPStan after `WORKBOY_PHPSTAN_TIMEOUT_S` (1200).

Each run's container gets `mem_limit` and `cpus` in its generated `compose.yml` so one run can not starve the others:
`WORKBOY_RUN_MEM` (default `2g`) and `WORKBOY_RUN_CPUS` (default `2`), read when the run is created
(`workboy run start` / `worktree new`). Runs created before this keep their compose file without limits. PHPStan's
worker count is taken from the smaller of the host's free memory and that `mem_limit` (1536M per worker, 1000M kept
back), so a 2g container gets one worker; raise `WORKBOY_RUN_MEM` if PHPStan or tests run out of memory there.

## A running step: stalls, cost, no progress

Agent and shell stages have no wall-clock timeout any more. Instead the loop looks at a running step every
`WORKBOY_HEALTH_S` (30) seconds:

- Stalled: its log has not grown for `WORKBOY_STALL_S` (1200) seconds and the worker has no child processes, or for
  `WORKBOY_STALL_CHILD_S` (5400) seconds while it has some (a long quiet test run is alive; 5400 covers the 2400 s test
  limit plus a start-gate wait). "Child processes" means processes below the worker itself (the Claude CLI, or the
  shell of a shell stage), found by walking `/proc` on every check. Without children the 1200 s count from the later
  of the last log growth and the last time children were seen, so a worker whose long test run just ended gets the
  full 1200 s to answer it. A stalled step is killed (its process group and everything below
  it), recorded as `STALLED` with its estimated cost, and the same visit runs again (no new visit is counted): an agent
  continues its Claude session when the log had a session id, otherwise it starts fresh with a `previous-attempt.md`
  handoff. After 3 stalls in a row for one visit the run parks. Shell stages stream their output into the log as it
  comes, so a talking command never looks stalled.
- Cost: the Claude CLI reports a step's cost only at its end. The loop estimates the running cost from the token usage
  in the log (read incrementally) with the prices in `models.toml` `[price.*]` (an unknown model gets the high
  `default`). A step that ends without a cost (killed, stalled, died, or cut off by an explicit timeout) keeps the
  estimate in its history entry, so `spend()` and the run's `budget_usd` count it. The CLI stops itself at the stage's
  `budget_usd` (`--max-budget-usd`); if the estimate passes 1.25 times that budget anyway, the step is killed
  (`OVER_BUDGET`) and the run parks, resumable.
- No progress: an agent stage that may write files (tools not `readonly`) whose visit has run `WORKBOY_IDLE_VISIT_S`
  (4 hours, all attempts together, time between attempts not counted) without any change in the worktree (HEAD,
  `git status --porcelain` and the size and time of the listed files; checked every `WORKBOY_PROGRESS_S`, 300 s) is
  killed (`NO_PROGRESS`) and the run parks, resumable.

An explicit `timeout_s` on an agent or shell stage (or `--set <stage>.timeout_s=<seconds>`) still kills the step after
that time (`TIMEOUT`). Publish stages keep their default timeout (300 s, 1800 s for `land`). A run started before
this change carries the old `timeout_s` values in the pipeline copy inside its `state.json`; set those to `null` (agent
and shell stages only) before resuming it to switch it to the stall check.

`workboy run status` shows for the running step its attempt, how many times it stalled in a row (of 3), how long its log
has been quiet and the estimated cost so far; `--json` has the same under `running`.

## Split stages

An agent stage with `split = true` (or `--set <stage>.split=true`) may be split into a chain of fresh agents. The PMS
pipeline has it on `write-tests`, `implement`, `fix-checks`, `fix-review`, `fix-checks-2` and `review`. One visit then
has up to three parts:

1. Lead plan: the stage's normal first step, with `prompts/common/split-lead.md` added. When the work fits one session
   (about 40-60 turns) the lead just does it and the stage behaves as before. Otherwise it writes a plan
   (`artifacts/plans/<stage>-<visit>.json`, through its outbox like its report: packages with `id`, `goal`, `ledger`,
   `files`, `after`, optional `tests`, `model`, `budget_usd`) and reports `STATUS: PLANNED`. A bad plan (unknown or
   duplicate ids, a cycle, a bad model, no packages, more than 12, `"split": false`) parks the run (`park_kind` `plan`);
   resume runs the lead again.
2. Packages: one fresh agent each, one at a time, in plan order among those whose `after` packages are finished. Each
   has its own step folder and report (`<stage>-<visit>-<package>`) and sees the stage prompt, the plan, its package and
   the finished packages' reports (path and first 60 lines). Its model is the package's (sonnet by default) but never
   stronger than the stage's own model or its `escalate` model. DONE goes on; QUESTION uses the answers mode for that
   package; INCOMPLETE or BLOCKED gets one more attempt on that ceiling model when it is stronger, then parks, and
   resume runs that same package again. Stalls, deaths, escalation, answers and the no-progress clock count per package.
3. Lead check (`<stage>-<visit>-integrate`): checks that the pieces fit, fixes small seams and writes the stage's own
   report, which routes the stage as usual. For a review the packages are diff chunks and the check merges the findings.

The progress is in `state.json` under `plans` (`phase` package, integrate or done; `order`, `done`, `current`), so a
resume after any park goes on where it stopped; a new visit of the stage starts a new plan. History entries of a
package carry `package` (the lead check: `integrate`). `workboy run status` shows for example
`split: implement visit 1: package 2/6 statement-build`; the run report has a "Split stages" table per plan.
Inside a split visit `{latest:<own stage>}` and `{after:<own stage>}` skip the visit's own entries, so every step sees
what the lead saw (the previous visit's report, not the plan).

## Resuming a parked run

`workboy run resume <slug>` runs the visit that parked again, without counting a new visit, so a stage with
`max_visits = 1` that parked (INCOMPLETE, BLOCKED with no `on` rule, a timeout, stalls, its budget, no progress, a
missing context file, an engine error inside the visit) can be retried. When its last attempt ended `STALLED`, `LIMIT`
or `TIMEOUT` and has a session id, that Claude session is continued; otherwise the attempt starts fresh with a
`previous-attempt.md` handoff. Two parks happen before a visit starts and resume as before: the visit limit ("would
start visit N but max_visits is M"; raise `max_visits` of that stage in `state.json`, then resume) and the run's
`budget_usd` (resume lets one more step through). The cause is kept in `state.json` as `park_kind`; a state file
without it (from before this change) is judged by its history: the newest entry belonging to the parked stage and visit
means that visit is re-entered.

## Environment for workers and shell stages

`workboy run start --env NAME=VALUE` (repeatable) sets variables for every worker, shell stage and publish step of that
run. `workboy queue` always sets two: `WORKBOY_RUN=1` (the repo's Claude Code hooks turn permission prompts into
denials) and `WORKBOY_MAY_EDIT=a:b` (the ticket's `may-edit` paths, colon-separated, empty if none; the hooks
pre-approve those protected paths). Workers start with `disableAllHooks` unless
`.workboy.toml` sets `worker_hooks = true` (default false): then the repo's own Claude Code hooks run for workers and
see both variables. isupply-mail turns it on and also ends its pipeline with a `protected-paths` shell stage that fails
(parks) the run if the branch touched protected paths.

A pipeline stage may write `category = "{category}"`: run variables (`--var category=...`) are filled in at run time,
and `run start` refuses a value that is not a known category. `escalate = "opus"` works with it.
A prompt path is looked up next to the pipeline file first, then in this folder.

## Running a repo's roadmap unattended (`workboy queue`)

Tickets are `<map>/tickets/*.md` with frontmatter `status` (open|closed), `mode` (afk|hitl), `category`, `assignee`,
`blocked-by: [slugs]` and optional `may-edit: [paths]`. The frontier is every open afk ticket nobody has claimed whose
blockers all exist and are closed, in file name order. A missing blocker file is an error.

    workboy queue status --repo R --map docs/wayfinder/v1        counts, the next tickets, tickets waiting for the owner
    workboy queue run --repo R --map M [--max N] [--budget-usd X] [--answers judgement] [--dry-run] [--detach]

`queue run` loops: with `land_push` on it fetches and requires the main checkout on `main`, clean and able to
fast-forward; it starts a run for the first frontier ticket (run slug from the file name, `-2`, `-3` if taken; vars
`ticket`, `ticket_slug`, `map`, `category`; the ticket is the `--spec`); polls the run every 30 s
(`WORKBOY_QUEUE_POLL` overrides); and when it is done checks the ticket is closed on main. A run that parks, fails,
stops or waits ends the queue and writes `<data folder>/parked/<repo>-<ticket>.md` (`WORKBOY_PARKED_DIR`
overrides) with the stage, the last report and the resume command. It also stops at `--max` runs, at `--budget-usd`,
or when no ticket is left (the owner's tickets are listed). One queue per repo (a lock in the state dir); `--detach`
runs it in the background and prints the log path. `--dry-run` lists what would run and starts nothing.

## Every run's status in one place (`data/runs/`)

Each run keeps its full state inside the repo it runs on (`.git/workboy/runs/<run>/`). So that one place shows every
run on the machine, each run also writes a small summary into the data folder whenever its state changes:

    <data folder>/runs/<repo>-<run>/status.json

The data folder is `WORKBOY_DATA_DIR`, or `~/Projects/workboy/data` when that is not set. Parked notes from
`workboy queue` go to `<data folder>/parked/` too.

`status.json` says which repo and run it is, what kind of run (`build` for now), the ticket, the current stage in
plain words, the state (`running`, `waiting`, `parked`, `failed`, `done` or `stopped`), the question when the run waits
for you, when it started and last changed, the cost so far, the worktree, the log of the current stage and the
command that resumes it. A run that crashed (engine error, or a step that died twice) shows as `failed`; one paused
by a usage limit shows as `running`, since it goes on by itself.

The file is replaced in one step, so a reader never sees half of it. If it cannot be written (a full disk, a missing
folder), the run goes on and one line is logged. The tests point `WORKBOY_DATA_DIR` at a temp folder (`testenv.py`,
imported first by every test file), so they never touch your real data.

## The dashboard (`workboy dashboard`)

    workboy dashboard [--no-browser] [--port 8765]   start it in the background (or reuse the running one) and open it
    workboy dashboard status                         is it running, and its link
    workboy dashboard stop

A page over the data folder: a file browser (Markdown rendered in the browser, other files as text), the runs from
`data/runs/` with a live tail of the current stage's log and resume, stop, approve and answer buttons, and on each
`REVIEW-<date>.md` approve and reject buttons that write the finding's `Verdict:` line. Posting a review shows the
exact `review post --dry-run` text first; it posts only after you type `yes`, only if the comments are still exactly
the ones you read, and still re-checks the PR's commit like the CLI.

One small Python process on `127.0.0.1` only (`dashboard.py`, static files in `dashboard/`). It sleeps until a file in
the data folder changes (inotify on Linux, a once-a-second scan elsewhere) and pushes the change to the page. The link
carries a random token; requests without it get 403, and buttons also check the `Host` and `Origin` headers. Its pid,
port and token are in `<data folder>/.dashboard.json`, its log in `.dashboard.log`.

## The list of every worktree (`workboy worktrees`)

    workboy worktrees report [--no-model]     rewrite <data folder>/worktrees.md
    workboy worktrees clean [--yes]           delete the rows marked `delete`, after checking each again

`report` finds every main clone (each `- name: /path` line of `~/Projects/isupply-thoth/repos.local.md`, every git repo
directly under `~/Projects`, and the main clone of any worktree found by its `.git` file under `~/Projects` and
`~/.claude`, six folders deep), fetches each remote (60 seconds at most; a failure marks that repo as possibly out of
date) and reads from git, for every extra worktree: branch, last commit, unpushed commits, whether it is merged into
the remote's default branch, ahead and behind, uncommitted files (`graphify-out/`, `vendor/` and `node_modules/` left
out), whether its folder is gone, an open workboy run in it, and a running Docker container named after its folder.

The script decides the verdict:

- `delete`: nothing uncommitted, the work is merged or every commit is pushed to a branch of the same name, and no
  workboy run uses it. A worktree whose folder is already gone is `delete` too.
- `keep`: unpushed commits, uncommitted changes, an open workboy run (running, waiting, paused, parked, stopped, or a
  run worktree without a pipeline) or a note in `<data folder>/parked/` that names its folder or branch.
- `check first`: everything else, such as only leftover files (new notes, logs, Python cache, env files, a local edit
  of a Docker Compose file), a running container, a remote that could not be reached, or commits that are on the remote
  but not on a branch of that name.

Haiku only writes two lines per worktree: why it was probably made, and what the uncommitted changes are. All
worktrees go in one call (40 per call). The answers are kept in `<data folder>/.worktrees-state.json` by folder, HEAD
and uncommitted file list, so the next report only asks about worktrees that changed. `--no-model` writes `unknown`.

You may change a verdict by hand: edit the word in the Verdict column of the table. The next report keeps it, shown as
`delete (set by you)`, until the worktree changes (a new commit or a different set of uncommitted files); then the
script's verdict comes back and the reason says so. The sidecar file holds what the script last wrote, which is how
your edits are told apart.

`clean` takes every row whose verdict is `delete` and checks it again right away. It skips one that now has
uncommitted files, unpushed commits or no longer counts as safe, an open run or a running container, and says why.
A `delete` you set by hand is allowed to be unmerged or unpushed, but never to have uncommitted files, and is skipped
if the worktree changed since the report. It then lists the folders and asks `Delete these N worktrees? Type yes:`
(`--yes` skips the question; without a terminal and without `--yes` it stops). A run's worktree is closed through
`workboy worktree rm` (which removes the run's container and databases too); any other through
`git worktree remove` (never forced); a missing folder through `git worktree prune`. Branches are never deleted.
The deleted rows leave the list and the sidecar.

## Reviewing a PR (`workboy review`)

`workboy review start <feature branch> <PR id or link>` sets up a fresh review worktree (it never pushes), merges the
target branch in, and then runs the agent stages that write the review. The files land in `data/reviews/<key>/`.

- `--setup-only` stops after the setup; `workboy review run <key>` runs (or reruns) the agent stages later.
- `workboy review run <key> --reparse` calls no model: it reads every stage's answer back from its saved log in `steps/`, then rebuilds CHANGES.md, the review file and RECORD.md. Use it when a stage's answer was lost by a parsing bug. A stage with no saved log stays failed.
- `workboy review resume <key>` fetches again (for example after the author fixed conflicts) and reviews again.

The stages, in order:

1. **Change map** (Haiku): `CHANGES.md`, what the PR does, its files by layer, the routes and screens touched and what QC should test.
2. **Planner** (Sonnet): splits the PR into at most 4 pieces, or keeps one reviewer for a small or single-purpose PR.
3. **Mechanical sweep** (`offload ask --task review`, Haiku when offload declines): rule-break candidates. The script keeps only those found at the line they name and inside the PR's changes; a reviewer still confirms each one.
4. **Reviewers** (Sonnet, up to 3 at once; set `WORKBOY_REVIEW_PARALLEL` to change it): each gets the spec, the change map, its own files, only its rule files and earlier findings on those files. They also correct the change map.
5. **Deep check** (Opus): every changed line touching money, permissions, landlord-tenant sync or migrations, plus confirming, downgrading or rejecting every Critical and Major finding.
6. **Merge** (script): duplicates joined, rulings applied, earlier records matched (disputed or won't-fix findings stay dropped unless the code changed; a fixed one that is back is marked regressed), F-numbers continue the record, and "introduced by this PR or already on main" is checked against the diff.

It writes `CHANGES.md`, `REVIEW-<date>.md` (a short box to read first, a summary table, then each finding ending in a
`Verdict:` line for you to fill in) and `RECORD.md` (rounds, every finding's status, and the PR comment threads, each
with a short summary). The models per stage live in the `[review]` table of `models.toml`. Cost per stage is in
`setup.json` and the review's cost table. Posting approved findings is not built yet.

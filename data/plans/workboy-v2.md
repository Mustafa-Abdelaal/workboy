# workboy v2: the plan

> **Read this first.** The agreed plan (2026-12-10) for turning workboy into the owner's one tool for building, reviewing and tracking work.
> **State:** every step in the build order is built (2026-12-11); the PMS docs branch for step 7 waits for the owner's review; the guide to every command is the tool's `README.md`.
> **Next step:** use it on real work; ideas for later are at the bottom.

## What workboy becomes

One command for everything the owner does with agents, run from the thoth folder (`~/Projects/isupply-thoth`), where the archive of every iSupply repo sits:

| Command | What it does |
|---|---|
| `workboy plan` (a skill in thoth) | Questions the owner until a feature is clear, checks the code and docs of every repo it touches, then saves a plan workboy can run. |
| `workboy run` | Builds a plan in a fresh worktree, commits, pushes, removes the worktree. Exists today. |
| `workboy review` | Reviews a PR in a fresh worktree and writes a review the owner can judge, then posts what the owner approved. New; replaces the pr-review skill. |
| `workboy dashboard` | Opens a light browser page showing everything in `data/` and every run, live. New. |

The rule for building it: **anything a script can do, a script does.** Same result every time, no AI cost. Agents only do the thinking: understanding code, judging it, writing findings.

It works for iSupply repos and the owner's own repos alike. A repo picks its setup in `.workboy.toml` (profiles `pms`, `scratch`, `scripts` today).

## Folders

```
~/Projects/workboy/          the tool's code, one private git repo
~/Projects/workboy/data/     the owner's private data (the old workboard), part of the same repo since 2026-12-16
```

- The tool's repo ignores `data/`, so the tool can be shared or hosted one day without leaking the backlog or reviews of company PRs.
- Links kept for older notes and running sessions: `~/Projects/workboard` → `data/`, `~/.claude/tools/workboy` → the tool folder.
- `data/` holds: `backlog/`, `timeline/`, `parked/`, `reviews/`, `plans/`, `runs/` (new), `worktrees.md` (new), `workflows/`, `research/`, `designs/`.

## workboy review

### How the owner starts it

```
workboy review <feature branch> <PR id or link> [--spec <file or text>] [--checks] [--on-conflict ask|park|haiku]
```

- The **feature branch** is given by hand because the PR may come from an in-between branch.
- The **spec** is the story or feature description plus anything the owner wants looked at.
- `--checks` is **off by default**. The CI pipeline already runs code style, static analysis and tests, and its results usually arrive before the review ends. Turn it on only on purpose.

### What the script does (no agents)

**Built (part 1).** `workboy review start <feature branch> <PR id or link>` and `workboy review resume <key>` live in `review.py`. Scripts reach Azure DevOps through the `az` CLI (with its azure-devops extension) and GitHub through `gh`; workboy never reads or stores a token, and when the CLI isn't signed in it stops and says what to run. `--dry-run` reads the PR and prints the plan without creating anything. The setup lands in `data/reviews/<key>/setup.json` with a short `SETUP.md`. For PMS the test database is the `pms` profile's own `rx_run_<slug>_test`, not `testing_<slug>`, and a Haiku conflict fix is committed on the local review branch only (it is never pushed).

1. Reads the PR from Azure DevOps or GitHub: title, description, target branch, linked work item (title, description, acceptance criteria), and every existing comment thread with its author, file and line.
2. Fetches, then creates a worktree for the feature branch on a local branch named `review/<slug>` with no upstream. **The review worktree never pushes.**
3. **Merges the latest `origin/<target>` (usually `main`) into it.** An outdated branch makes the diff show changes the branch never made. After the merge, the diff against `origin/<target>` shows only what the branch really changes.
4. If the merge hits a conflict, it follows `--on-conflict` (default `ask`, which asks the owner):
   - **park:** abort the merge, keep everything set up so far, and write a parked note saying "waiting for the author to fix the merge conflicts in <files>". `workboy review resume <id>` fetches again and carries on once the author has pushed.
   - **haiku:** Haiku resolves the conflicts just well enough to keep both sides' changes. Nothing is committed or pushed, so it only has to be readable. The review lists every file Haiku resolved, and any finding in those lines is marked "may come from the automatic conflict fix, not the author".
5. Starts a php-only container connected to the services already running for the main clone (MySQL, Redis), **with its own test database** (`testing_<slug>`). Tests can never reach the owner's real database, and two reviews at once never share a database. Reuse the per-worktree container and database setup the `pms` profile already has.
6. Refreshes the code graph for the worktree (graphify).
7. Sorts the changed files by kind (migration, money, auth, API, Livewire, job, test and so on) and picks the rule files for each kind from the repo's own list (see "Smaller context for every agent" below). PMS already has this list as the "Load when" lines in `docs/rules/index.md`.
8. Lists the entry points the change reaches (routes, Livewire components, jobs, listeners, commands, schedules) by grepping callers up from each changed service, model or DTO.
9. With `--checks`: runs code style, static analysis and tests for the changed areas. Skipped otherwise.

### The change map (Haiku drafts it, smarter models correct it)

The owner's problem: a PR with 70+ changed files, no idea where to start, and the choice is either hours of tracing or blind trust in the review. The change map fixes that and is the first thing the owner reads.

A Haiku agent writes `CHANGES.md` from the diff and the script's lists. Then the Sonnet planner reads it, and every Sonnet or Opus reviewer gets it as background, which saves them lookups. Reviewers **correct it** when they learn what the code really does: Haiku may say "changed to do X", while Opus sees it was "changed to do X while avoiding Y". The final `CHANGES.md` is the corrected one.

`CHANGES.md` holds:

1. **What this PR does**, in a few plain sentences at feature level: "adds credit orders for pharmacies; changes how the wallet is charged so a credit order is tracked instead of paid at once".
2. **Files, grouped by layer**, each marked new, changed or deleted, with what changed and why:
   - `OrderController` (changed): added `index()`, `create()`, `update()` for orders. `update()` has unusual code that skips the status check when the order is a draft.
   - `OrderService` (changed): `create()` now accepts credit orders as well as cash, so the order is tracked against the pharmacy's credit limit.
3. **Routes and screens affected**: a table with the route or screen, what changed in it, how risky the change is, and **what QC should test** there. The owner passes these to QC as test hints.
4. **Unusual things worth a look**, even when they're not bugs.

### Splitting the work

The Sonnet planner reads `CHANGES.md`, the spec and the diff stats, then decides:

- **One reviewer** for a small or single-purpose PR.
- **Split by feature or by fix** when the PR holds separate pieces (two flows, several fixes). Each piece is reviewed on its own.
- Split only when a piece is worth an agent's startup cost (about 28k tokens, or 80–125k with PMS's rules loaded). Many tiny slices cost more than one reviewer reading it all.

Who does what:

| Work | Who |
|---|---|
| Drafting the change map, summarising files, mechanical rule sweeps | Haiku or free models through `offload` |
| Normal logic review | Sonnet |
| Every changed line touching money, auth, permissions, landlord-tenant sync or migrations on filled tables, plus confirming every Critical and Major finding | Opus (this "deep check" is carried over from the pr-review skill) |

Each agent gets: the spec, `CHANGES.md`, its files, only the rule files that match its files, and earlier findings on those files from the review record.

### What every finding must contain

A finding with any part missing is incomplete. The owner usually hasn't read the code yet, so **each finding gives full context**: which class and method, what they're responsible for, what the specific part does, and why it's wrong.

1. **Title**, severity, and rule code when one applies (rule codes like `TX3` are fine: they're in the repo's rules folder).
2. **Where:** `file:line`, the class and method and what each is for, and the route or screen a user reaches it from.
3. **What's wrong**, in plain words, with full context.
4. **Why it matters:** who gets hurt and what happens, with a worked example with real numbers when it involves money.
5. **How bad**, and why that severity.
6. **How likely it is to really happen.** One of:
   - happens in normal use;
   - needs unusual but possible steps in the UI;
   - only through a hand-made request or browser dev tools (low priority unless it's money or auth);
   - only in theory: no path to it was found.
   Say whether the path was actually traced. Many "might go wrong" findings fall apart once traced, so trace before claiming.
7. **How to make it happen:** numbered steps in the UI, or the exact request.
8. **Where it came from:** introduced by this PR, made worse by this PR, or already on main. Check against the base with `git blame` or the diff.
9. **How to fix it:** a recommendation plus code. Code ready to apply when an exact replacement exists; otherwise an example with clear placeholders such as `<pharmacy_id>` and a note that it isn't meant to be pasted as is.
10. **Confidence:** traced and confirmed, or read only.

### Files the review writes (`data/reviews/<work item id or branch>/`)

- `CHANGES.md`: the change map above.
- `REVIEW-<date>.md`: the summary table first (finding, title, severity, likelihood, origin), then every finding in full. Each finding ends with a line for the owner: `Verdict: approve | reject · reason:`.
- `RECORD.md`: the record across review rounds and PRs, carried over from the pr-review skill: PRs, rounds, every finding's status. It adds **a table of PR comment threads**: thread ID, a short summary of the comment, file and line, author, status. Azure doesn't show thread IDs in its UI, so an ID is never written without its summary.

Finding labels: `F1`, `F2` and so on, numbered on from the record. Never internal labels like chunk numbers, which mean nothing to the owner.

### The owner's verdict, then posting

1. The owner marks each finding approved or rejected, with a reason, in `REVIEW-<date>.md` (later with buttons on the dashboard).
2. Rejected findings each add one evidence line (`offload evidence add`) against the model that wrote them, so the record of which models review well grows from the owner's verdicts.
3. `workboy review post <id>` asks once, then:
   - posts each approved finding as an inline comment;
   - on threads this tool posted earlier: replies with the result and marks them resolved when fixed, or still open with a reason;
   - never resolves a thread someone else posted, and never posts a finding twice.

**PR comment format.** Authors have complained that comments read as too technical, so they follow the finding format in plain language, with no internal labels:

```markdown
**<Severity> · <rule code, if any>** <one-line title in plain words>

**What's wrong:** <full context: the method, what it's for, what this part does>
**Why it matters:** <who gets hurt, how; a small example>
**How likely:** <normal use / unusual UI steps / hand-made request only>
**How to fix:** <the recommendation>

```suggestion
<exact replacement, when there is one>
```
```

When no exact replacement exists, use a normal code block with clear placeholders and say it's an example.

### Re-review and dropped PRs

Carried over from the pr-review skill:

- Running it again first settles the old threads (fixed, not fixed, partly fixed, disputed), then reviews the **whole** feature diff again, because a fix can break something it didn't touch.
- A dropped and recreated PR keeps the same record, which is keyed by work item.

### Retiring the pr-review skill

After `workboy review` matches it, delete `isupply-thoth/skills.local/pr-review` and its link in `~/.claude/skills/`. The copy inside PMS stays. Update the line about pr-review records in `~/.claude/CLAUDE.md`.

## Every run reports its progress into `data/runs/`

Today each run's state lives inside the repo it runs on (`<repo>/.git/workboy/runs/<id>/run.json`, plus a `WORKBOY-RUNS.md` at that repo's root). For one place to see everything, every run (build or review) also writes into `data/runs/<id>/`:

- `status.json`: repo, kind (build or review), ticket or PR, current stage in plain words, state (running, waiting for the owner, parked, failed, done), started and updated times, cost so far, and the worktree path.
- A pointer to the live log of the current stage.

The dashboard reads only this folder.

## Worktrees list (`data/worktrees.md`)

A list of every worktree on the machine: which repo it's from, its branch, why it was probably created, its uncommitted work, and whether it can go. Built on 2026-12-10 as two commands:

- `workboy worktrees report` rewrites `data/worktrees.md`. The script reads every fact from git (it fetches each remote first), plus workboy's own run records and Docker, and decides the verdict itself: `delete`, `check first` or `keep`. Haiku only writes two soft lines per worktree, why it was probably made and what the uncommitted changes are, all in one call; its answers are remembered, so the next report only asks about worktrees that changed. `--no-model` skips it.
- You can change a verdict by hand in the table. The next report keeps your choice, shown as `delete (set by you)`, until the worktree gets a new commit or different uncommitted files; then the script's verdict comes back and the reason says why.
- `workboy worktrees clean` deletes every row marked `delete`. It first checks each one again (the list may be old) and skips any that gained uncommitted work, unpushed commits, an open run or a running container, saying why. Then it shows the list and asks you to type `yes`. A run's worktree is closed through workboy's own `worktree rm`, so its container and databases go too. Branches are never deleted.
- What the script last wrote, the facts and Haiku's answers live next to the list in `data/.worktrees-state.json`.

Later: `workboy worktree new` takes a `--why "<reason>"` and records it, so the list no longer has to guess.

## workboy dashboard

- `workboy dashboard` starts it in the background and opens the browser; `workboy dashboard stop` ends it.
- **As light as possible, so the agents keep the laptop's power.** One small Python process (workboy is Python already), no Docker, listening on `127.0.0.1` only. It sleeps until a file in `data/` changes, then pushes the change to the page within about a second. Idle cost: close to zero CPU and about 30 MB of memory. The browser renders the Markdown, so the server does no formatting work.
- Shows:
  - a file browser over `data/` with a good Markdown viewer;
  - the list of runs with state, stage and live log;
  - action buttons that call the same CLI commands: resume, stop, approve, answer a question, post a review;
  - approve or reject buttons for review findings (they write the verdict line into the review file).
- **Later:** talking to live Claude Code sessions from the page.

## The plan skill (in thoth)

- Lives in thoth's `skills.local/` (or a private skills repo linked there).
- Questions the owner until the feature is clear.
- Reads the target repo's code, and the code or docs of any other repo the feature touches (`repos.local.md` gives the paths; `docs/integration-map.md` gives the links between systems).
- Writes the plan as a ticket in the format `workboy queue` reads (frontmatter `status`, `mode`, `category`, `may-edit`, `blocked-by`) into `data/plans/<repo>/`, so the plan runs with no copying by hand.
- Thoth's local Claude settings should allow reading the repo folders, so it doesn't ask permission for every file.

## Smaller context for every agent

Goal: each agent loads as little as possible and still gets everything it needs.

- Each repo's `CLAUDE.md` is a short table of contents. Every line says **when** to read a file ("read `migrations.md` when the change touches `database/migrations/`"), not what's in it.
- Big repos go one level deeper: coding rules, then backend rules, then migration, API and service rules.
- Each repo keeps a list workboy can read that says which rule files go with which folders. workboy puts only the matching files into each agent's brief, so agents never read the table of contents itself. PMS already has this as `docs/rules/index.md` with its "Load when" lines; the job there is to make it easy for a script to read.
- Code lookups go through graphify, so an agent reads only the files the graph names.
- Team repos get these changes through normal PRs. The owner plans a longer pass over every repo's docs after the tools are built.

## Build order

| Step | What | Status |
|---|---|---|
| 1 | Writing rules in `~/.claude/CLAUDE.md`: talk like a normal person, codes only where the reader can look them up, explain made-up names every time, full context for code, plain PR comments | ✅ done 2026-12-10 |
| 2 | workboy as its own repo at `~/Projects/workboy`, the old workboard moved into `data/`, links at the old paths, every reference updated | ✅ done 2026-12-10 |
| 3 | Every run reports its progress into `data/runs/` | ✅ done 2026-12-10 (workboy commit `41b5ed3`, `runstatus.py`) |
| 4 | `workboy review`, then retire the pr-review skill | ✅ done 2026-12-11: setup, agent stages, verdicts, posting, settling earlier threads, `--reparse` (commits `b280cfc`, `5266da0`, `594a78d`); first real review on PR 17173 posted thread 115291; old pr-review skill retired |
| 5 | `workboy dashboard` | ✅ done 2026-12-11 (commit `681d542`, `dashboard.py`) |
| 6 | The plan skill in thoth | ✅ done 2026-12-11 (`isupply-thoth/skills.local/plan`, linked as `/plan`) |
| 7 | The per-repo list of which rules go with which folders, PMS first | ✅ tool built 2026-12-11 (commit `155676e`, `rulemap.py`). PMS docs restructure (slim `CLAUDE.md`, module index with entry docs, path-scoped rule files, known-issues index, insurance folder, six new module docs) is on local branch `docs/agent-context` in `~/Projects/pms-docs-agent-context`, waiting for the owner's review and push; it includes the old `docs/rules-index-load-when` commit |

## Later: where workboy could go

Not now. Written down so it isn't lost:

- **Reach it from the phone:** open the dashboard from anywhere and start a task that runs on the home PC. Needs real login and security before anything is exposed beyond `127.0.0.1`.
- **Talk to live Claude Code sessions** from the dashboard: see their output, answer their questions.
- **Backlog in the dashboard:** add, size, order and start backlog items from the page, so `data/backlog/` is managed there.
- **Hosting** for remote runs, once the local version is solid.
- **Sharing workboy with the team**, once it's stable. The tool repo already holds no private data, which keeps that option open.

- 2026-12-11: repo settings can live in `data/repos/<repo>.toml` (with a `repo =` key naming the checkout), so team repos carry no workboy file; PMS's is `data/repos/pharmacy-management-system.toml`. New pipeline `pipelines/pms-ticket.toml` builds one `/plan` ticket; a ticket whose run only pushed a branch is marked `pushed` and its dependents wait until it's merged into `origin/main` (workboy commits `9bde007`, `6256734`, `2ee83cb`).

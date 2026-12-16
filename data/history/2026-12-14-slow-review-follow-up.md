# Follow-up on the slow reviews (14 December 2026)
Session transcript (the owner and Claude), saved word for word so the thinking is not lost. It is a record, not a decision.


## user 12-14T13:15
<command-name>/clear</command-name>
            <command-message>clear</command-message>
            <command-args></command-args>

## user 12-14T13:15
<command-name>/model</command-name>
            <command-message>model</command-message>
            <command-args></command-args>

## user 12-14T13:15
<local-command-stdout>Set model to `Sonnet 5.5` and saved as your default for new sessions with `high` effort</local-command-stdout>

## user 12-14T14:41
<command-message>loop</command-message>
<command-name>/loop</command-name>

## user 12-14T14:42
<command-name>/login</command-name>
            <command-message>login</command-message>
            <command-args></command-args>

## user 12-14T14:42
<local-command-stdout>Login successful</local-command-stdout>

## user 12-14T14:43


<pasted_content id="292f">
● ▎ Most of the 28 minutes in workboy review isn't review. About 10 minutes is a code-graph rebuild before any model runs, and about 12 minutes is two Opus "deep check" calls that run one after the other. workboy feature is a long chain of stages with 
  ▎ fix-and-recheck loops, and the one run I could measure took 3.4 hours of agent time. I haven't fixed anything.

  Where the 28 minutes goes in workboy review

  These figures come from the log of the latest round on PR 17703 (.git/workboy/runs/rv-17703/activity.jsonl, 12:34 to 13:03 today).

  ┌────────────────────────────────────────────┬─────────┬───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
  │                    Step                    │  Time   │                                                                          What it is                                                                           │
  ├────────────────────────────────────────────┼─────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
  │ Setup                                      │ ~10 min │ Makes a worktree and its own Docker containers and databases. Then it rebuilds graphify's code map of the repo. Earlier rounds took 8.7 and 7.8 min for this. │
  ├────────────────────────────────────────────┼─────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
  │ Settle threads, change map, planner, sweep │ ~5 min  │ Four cheap-model calls: check whether old PR comments are fixed, summarise the diff, split files into review slices, run the mechanical rule check.           │
  ├────────────────────────────────────────────┼─────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
  │ Reviewers                                  │ ~1 min  │ Sonnet reviewers on each slice, up to 3 at once.                                                                                                              │
  ├────────────────────────────────────────────┼─────────┼───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┤
  │ Deep check                                 │ ~12 min │ Two Opus calls of 6.4 and 5.8 min, run one after the other. About $23 of the round's roughly $25 to $30.                                                      │
  └────────────────────────────────────────────┴─────────┴───────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘

  - Each step is a fresh claude -p process, 12 to 15 per round. Each one starts cold and gets a 60 to 230 KB prompt.
  - 17703 has been reviewed 5 times in 2 days. Each round pays for setup and every stage again. That PR has cost $45.44 in total.

  Why workboy feature takes hours

  - The stage chain is: harvest, ledger-check, write-tests, implement, checks (Pint, tests, PHPStan), fix-checks, review sweep and map, review (Opus, in chunks), fix-review, checks again, review again, publish. All of this is in pipelines/pms-feature.toml.
  - The fix loops can revisit a stage 4 or 5 times, and every visit is a new cold agent. A stalled step is only killed after 20 minutes of silence.
  - The one run I could measure, eta-stmt2, spent 3.4 hours on build steps and $53.7. The implement steps on Opus took 35 to 44 minutes each.
  - That run is still marked running, so I have no completed feature run to compare against.

  Your normal flow

  /pr-review and /rx-code-review run in your already-open session. They load only the rule files the diff touches. They have no worktree, no containers, no graph rebuild and a single pass. They use Sonnet reviewers, Haiku for the sweep, and Opus only on spots a
  reviewer flags. I didn't time them. The gap in setup and process launches is clear from the code, but the exact minutes saved are my estimate.

  Likely causes, most important first

  1. The graph rebuild at the start of every review takes about 10 of the 28 minutes. This is confirmed by the log.
  2. The two Opus deep checks run in sequence, about 12 minutes. Confirmed by timestamps. I haven't read the code to see why they aren't parallel.
  3. Repeated full rounds. Each re-review pays for everything again, where your flow does one pass.
  4. For feature runs, the number of cold agents and fix loops. The step times are measured. The loop counts are my inference.
  5. Huge pre-built prompts are probably a minor cost. The 230 KB change-map call took only about 1.5 minutes. This one is inference.

  What I need from you

  1. Should I have an agent change workboy review so it skips the graph rebuild unless the graph is stale, and runs the two deep checks side by side? That could save about 15 of the 28 minutes. It means editing the workboy repo, so I'll wait for your go-ahead.
  2. For feature runs, tell me which run you'd like me to dig into. I can read why the fix loops repeat, but I need a finished run, or the eta-stmt2 one once it ends.

● Agent "Why workboy is slow vs skills" finished · 53s

──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
❯ 1- let's copy the graph cache from base repo and run the update command so it only updates the graph with missing stuff, this should cut it down to sub 2-mins, right?
  2- WHY DO WE HAVE 2 OPUS DEEP REVIEWS??!!!! didn't we have a whole system about giving work to simpler models very sparringly?? why did we fallback to opus TWICE???!! was it really worth it? did it need opus??
  3- So the whole idea of starting from scrach was basically to simulate a fresh session between tasks, which usually saves cost instead of doing multiple tasks in the same session and paying the cost of re-read entire history at each action. But if workboy is
  doing it excessively that it's costing more to re-read everything then it's back to being un-optimized and MUST be changed. The WHOLE POINT  of workboy is saving me time and money. So the cost MUST be less than what I pay manually and also help me automate
  workflows and not have to worry about it.
  4- I think this will be solved on its own as we fix the flow's issues, so we shouldn't have cold agents or excessive fix loops
  5- elaborate, what's that?

  And for the side-by-side YES OF COURSE !! my idea was having a sonnet reviewer coordinator which starts either opus/sonnet/haiku/free/cheap agents based on the task at hand, so it smartly chooses an agent based on the task complexity, gives it sufficient
  context and nothing more nothing less and can run them in parallel (like haiku/cheap/free run mechanical checks and sonnet/opus runs the logic itself) so the work is fast, cheap and comprehensive.
  I want to look at feature runs as I think it has the same unoptimized issues plagueing review runs
</pasted_content id="292f">


## assistant 12-14T14:43
I'll look into this from two sides at once. One agent reads the review code: why there are two Opus deep checks and how the graph rebuild can be cut. The other measures the feature runs.

## assistant 12-14T14:43
> Two agents are reading the workboy code and logs right now. One checks why there were two Opus deep checks and whether copying the graph cache gets setup under 2 minutes. The other measures the feature runs. I haven't changed anything yet, and I'll report when they finish.

### Your question 5: what "huge pre-built prompts" means

Before each step, workboy pastes everything that step might need into one message: the rule files, a summary of the diff, the spec. Those prompts are 60 to 230 KB, roughly 15,000 to 60,000 words of text. The model has to read all of it before it does anything, and you pay for that reading on every step. Two things can go wrong:
- The same material gets pasted into several steps.
- The step never needed some of it.

The agent said the cost looks small for the one step it timed. That step took about 1.5 minutes for 230 KB. The feature-run agent is now checking how much of this is repeated across steps, so I'll have a real answer shortly.

### What I'll do when they report

1. Give you the plain answer on whether copying the graph cache and running the update gets setup under 2 minutes. I won't promise that before I know how the cache decides what changed. A fresh worktree has a different folder path and new file timestamps, which could make it re-read everything.
2. Tell you why the two Opus calls happened. I'll say what triggered each one, what it found, and whether Sonnet could have done it. The guess is that nobody capped them or checked your "Opus only on flagged spots" rule. I want evidence before I say that.
3. Show the feature-run timings stage by stage, with the loops and the Opus steps that could have been cheaper models.

### Your coordinator idea

Your idea is a Sonnet coordinator that looks at each job, picks Opus, Sonnet, Haiku or a free model, gives each one only the context it needs, and runs them in parallel. I'll plan that as one design for both reviews and feature runs. You'd approve it before any agent builds it, because choosing which model gets which job is a design decision. The two simple fixes (graph cache, deep checks side by side) I'll hand to an agent once the research confirms them.

## assistant 12-14T14:44
> The research on `workboy review` is back. Your graph cache idea is already built into workboy and the setup still takes about 8 to 10 minutes, so it won't get to 2 minutes. The two Opus checks were not chosen with care, and I've started an agent on running them side by side. The feature-run numbers are still coming.

### 1. Graph cache: already done, and it isn't the slow part

The review setup already copies the graph folder from your main checkout and runs the update command, in `refresh_graph` (`review.py:1580`). The log for the 12:34 round says 4,120 of 4,432 files came from the cache (92%), and only 312 were re-read. So the cache works, and the update still took 470 to 580 seconds each round.

The time goes into rebuilding the 43,924-node graph, grouping it into clusters, and writing the `graph.html` page. The update command has a `--no-cluster` option that skips the grouping. It's the most likely big saving, but nobody has timed it. It might also leave the graph without the cluster information that graphify queries use. I'd test it on one real round before trusting it.

The 312 files that missed the cache are probably files changed since main's graph was last built. Keeping main's graph fresh (one `graphify update` after each merge) would shrink that.

### 2. Why there were two Opus deep checks

- **Nobody asked for them.** The deep check is a planned stage, `deep_check()` in `review_stages.py:2065`. It sends a changed place to Opus if it touches a money, auth, migration or sync file, or if the lines match loose keywords such as price, total, balance and wallet (`DEEP_WORDS`, line 96). A Sonnet reviewer doesn't have to flag anything first. That means your rule "Opus only sparingly, on flagged spots" is not enforced.
- **Two calls because of size.** More than 40 places get split into groups. This round had about 200 places, so two groups.
- **Sequential because of a plain loop** (`while queue`, line 2092). Nothing in the plan says they must run one after the other.
- **Did it need Opus?** Partly. Only 4 places were flagged by reviewers. Those were real questions about concurrency, sync and ordering, and Opus found new major problems there (3 across the two calls). The other roughly 200 places were keyword matches, such as enum lines, that Sonnet could have cleared.
- **Better design:** Sonnet looks at everything first. Opus only gets the flagged places and anything Sonnet rates critical or major.

### 3. The $23 figure was wrong

The earlier report said the two Opus calls cost about $23 of a $25 to $30 round. The log shows $3.29 and $2.87, so $6.15 for those two, and about $7.50 for the whole round. I can't find where $23 came from. The earlier rounds on PR 17703 had Opus calls of $5.59, $7.46, $7.76, $3.88 and $4.21, so the $45 total across five rounds is plausible. Opus is the biggest part of each round, but much less than we thought for the latest one.

### What's running

- An `implementer` agent (Sonnet) is making the deep check groups run at the same time, about 20 to 40 lines. It only changes timing, not which model is used, what triggers it or what it costs. It adds a small test and commits on a new branch in the workboy repo, without pushing.
- The feature-run agent is still measuring. I'll report that next.

### What I need from you

1. Should I also change the deep check so Sonnet screens the places first, and Opus only gets the flagged and critical ones? It would cut the Opus bill most, but it changes how the review works. I'd do it as part of the coordinator design, so it can wait until you've seen the feature-run numbers. If you don't answer, I'll leave it as is.
2. Do you want me to time `--no-cluster` on one real review round (about 10 minutes of waiting, no model cost)? If you don't answer, I won't run it.

## assistant 12-14T14:44
> The feature-run numbers are in. The `eta-stmt2` run has cost $92.90 so far (not $53.7), 70% of it on Opus, and it's still running. Most of the money and time comes from the model choices the lead agent makes for each package. Real bugs and long waits for your answers account for the rest. I need two decisions from you, at the bottom.

### What the run looks like

`eta-stmt2` is the feature run for the ETA statement work. It's the only run with full logs. Its last log line was at 16:12 today. Total agent time is about 433 minutes.

| Stage | What it does | Time | Cost |
|---|---|---|---|
| write-tests (10 packages) | Writes the tests first | 47 min | $25.50 |
| implement (6 packages) | Writes the code | 191 min | $45.60 |
| fix-checks (1 round) | Fixes failing checks | 36 min | $2.05 |
| review 1 and 2 (Opus) | Reviews the code | 11 min | $7.47 |
| fix-review round 1 | Fixes what review 1 found | 22 min | $2.40 |
| fix-review round 2 | Fixes what review 2 found | 116+ min, not finished | about $11.30 |

A "package" here means one slice of the job that the lead agent hands to one agent.

### Were the fix loops noise?

No. They were real bugs, so the loops aren't the main waste:
- **fix-checks:** 56 feature tests returned a server error, because the approval list and document window were never rebuilt for statement invoices.
- **Review 1:** found a critical bug and 5 major ones. For example, the credit-note scan still skipped unpaid claims, which goes against your own correction.
- **Review 2:** found two more real problems. About 28 old per-sale test files now fail because of this change, and the fix for the critical bug queues a lookup job for every pharmacy with a fresh insured sale.

One thing is worth fixing in the flow. The checks step only runs the feature's own new tests, so it can't see the 28 old tests this change breaks. The review found them instead, and fixing them is the 116-minute round that's still going. If checks also ran the old tests in the touched area, that round would have happened earlier and cheaper.

### Where the money and time go

1. **Opus on implementation packages:** $38.40 across 9 attempts. Credit-notes alone cost $12.40 with its first failed try. Whether it needed Opus is my guess, since money logic could justify it.
2. **Opus on test writing:** $18.20 for four packages that just write tests. That's mechanical work, and your rule says Sonnet handles that even in risky areas. The lead agent picked Opus for them, and the pipeline lets it.
3. **Waiting for you:** the run sat about 7 hours on one question and about 8.8 hours overnight after another. Several shorter waits came from the usage limit. This costs clock time, not money. The run can't skip questions, but each one leaves it idle.
4. **Prompts re-sent to every package:** each package gets the whole feature doc (69 KB), the ledger (45 KB) and the full reports of every earlier package. A package's prompt is 39 to 115 KB, and the agents could read those reports from files themselves. The agent counted 166M cached tokens read across all calls. How much money that causes is a guess, since the logs show prompt size but not what was actually needed.
5. **Nothing caps a stage's wall-clock time.** Stalls are only caught after 20 minutes of silence, or 90 minutes if a child process is running. The agent found no maximum number of turns per agent either.

### Smaller findings

- Review 1 says "Bash was denied for this run", so it read current files instead of the actual diff. I haven't checked why. It could mean reviews miss changes.
- The pipeline's $50 cap was clearly passed. A state file named `state.json.before-cap-150` suggests someone raised it.

### What I need from you

1. **Model choice per package.** The lead agent can pick Opus for any package, and the pipeline only caps the stage total. My pick: Sonnet by default for write-tests and implement. Opus only for packages that touch money, auth, permissions, migrations, concurrency or sync, and the lead must write one line of reason for each Opus pick. If you don't answer, I'll fold this into the coordinator design as a proposal for you to approve.
2. **Questions that stall the run.** The run has no way to carry on while it waits for you. My pick: have it park the blocked package and keep working on the others, and write all open questions in one place. Say if you'd rather it stops everything, as it does now.

The agent for running the deep checks at the same time is still working. I'll report when it's done and then write the coordinator proposal, covering reviews and feature runs, for you to approve.

## user 12-14T14:44
<task-notification>
<task-id>aa205bc6feaf7cbc6</task-id>
<tool-use-id>toolu_0167ZB2mXzCeT7x4BjZBmwV3</tool-use-id>
<output-file>/tmp/claude-1000/-home-mustafa-Projects-pharmacy-management-system/3b4c87c9-06e4-441d-88a8-3e12a0b6e21f/tasks/aa205bc6feaf7cbc6.output</output-file>
<status>completed</status>
<summary>Agent "Feature runs: time, cost, loops" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>This agent's report was delivered to you as a message from "aa205bc6feaf7cbc6" (its SubagentHandback call). Read it there; it is not repeated here.
</result>
<usage><subagent_tokens>75864</subagent_tokens><tool_uses>16</tool_uses><duration_ms>65597</duration_ms></usage>
</task-notification>

## user 12-14T18:11
<task-notification>
<task-id>a4b2df57272d0c89a</task-id>
<output-file>/tmp/claude-1000/-home-mustafa-Projects-pharmacy-management-system/3b4c87c9-06e4-441d-88a8-3e12a0b6e21f/tasks/a4b2df57272d0c89a.output</output-file>
<status>stopped</status>
<summary>Background agent "Run deep checks in parallel" didn't finish before the previous session ended</summary>
<note>No completion record was found for it in the previous session. It may have been stopped, or it may have been running when the previous Claude Code process exited — either way its transcript is saved, so its progress is not lost. Resume it by sending it a message with SendMessage, or check its worktree/output for partial work before assuming the task landed.</note>
</task-notification>

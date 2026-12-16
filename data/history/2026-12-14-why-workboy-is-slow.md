# Why workboy reviews are slow (14 December 2026)
Session transcript (the owner and Claude), saved word for word so the thinking is not lost. It is a record, not a decision.


## user 12-14T11:15
workboy review take like 30+ mins while workoy feature is taking HOURS now 
This is WAAAAAAAAAAAAY too long for what I'm used to, so wtf is it doing that takes so long?????!!
Compare between its workflow and my normal workflow of calling /pr-review or /rx-code-review with some inlined prompt instructions

## assistant 12-14T11:15
I'll have a research agent read workboy's code and the two skills and report where the time goes.

## assistant 12-14T11:15
> I've sent a research agent to read workboy's code, its run logs and your two review skills, and to work out where the time goes. I don't have an answer yet. I'll report when it finishes.

It's checking four things:
- The stages `workboy review` and `workboy feature` run, and whether each one starts a fresh Claude process that re-reads the repo rules.
- The stages in `/pr-review` and `/rx-code-review`, for comparison.
- Real timings per stage, if workboy logged any.
- Whether the time comes from extra stages, serial runs, slower models, worktree setup, or fix-and-recheck loops.

Nothing needs doing from you for now.

## assistant 12-14T11:17
> Most of the 28 minutes in `workboy review` isn't review. About 10 minutes is a code-graph rebuild before any model runs, and about 12 minutes is two Opus "deep check" calls that run one after the other. `workboy feature` is a long chain of stages with fix-and-recheck loops, and the one run I could measure took 3.4 hours of agent time. I haven't fixed anything.

### Where the 28 minutes goes in `workboy review`

These figures come from the log of the latest round on PR 17703 (`.git/workboy/runs/rv-17703/activity.jsonl`, 12:34 to 13:03 today).

| Step | Time | What it is |
|---|---|---|
| Setup | ~10 min | Makes a worktree and its own Docker containers and databases. Then it rebuilds graphify's code map of the repo. Earlier rounds took 8.7 and 7.8 min for this. |
| Settle threads, change map, planner, sweep | ~5 min | Four cheap-model calls: check whether old PR comments are fixed, summarise the diff, split files into review slices, run the mechanical rule check. |
| Reviewers | ~1 min | Sonnet reviewers on each slice, up to 3 at once. |
| Deep check | ~12 min | Two Opus calls of 6.4 and 5.8 min, run one after the other. About $23 of the round's roughly $25 to $30. |

- Each step is a fresh `claude -p` process, 12 to 15 per round. Each one starts cold and gets a 60 to 230 KB prompt.
- 17703 has been reviewed 5 times in 2 days. Each round pays for setup and every stage again. That PR has cost $45.44 in total.

### Why `workboy feature` takes hours

- The stage chain is: harvest, ledger-check, write-tests, implement, checks (Pint, tests, PHPStan), fix-checks, review sweep and map, review (Opus, in chunks), fix-review, checks again, review again, publish. All of this is in `pipelines/pms-feature.toml`.
- The fix loops can revisit a stage 4 or 5 times, and every visit is a new cold agent. A stalled step is only killed after 20 minutes of silence.
- The one run I could measure, `eta-stmt2`, spent 3.4 hours on build steps and $53.7. The implement steps on Opus took 35 to 44 minutes each.
- That run is still marked running, so I have no completed feature run to compare against.

### Your normal flow

`/pr-review` and `/rx-code-review` run in your already-open session. They load only the rule files the diff touches. They have no worktree, no containers, no graph rebuild and a single pass. They use Sonnet reviewers, Haiku for the sweep, and Opus only on spots a reviewer flags. I didn't time them. The gap in setup and process launches is clear from the code, but the exact minutes saved are my estimate.

### Likely causes, most important first

1. **The graph rebuild at the start of every review** takes about 10 of the 28 minutes. This is confirmed by the log.
2. **The two Opus deep checks run in sequence**, about 12 minutes. Confirmed by timestamps. I haven't read the code to see why they aren't parallel.
3. **Repeated full rounds.** Each re-review pays for everything again, where your flow does one pass.
4. **For feature runs, the number of cold agents and fix loops.** The step times are measured. The loop counts are my inference.
5. **Huge pre-built prompts** are probably a minor cost. The 230 KB change-map call took only about 1.5 minutes. This one is inference.

### What I need from you

1. Should I have an agent change `workboy review` so it skips the graph rebuild unless the graph is stale, and runs the two deep checks side by side? That could save about 15 of the 28 minutes. It means editing the workboy repo, so I'll wait for your go-ahead.
2. For feature runs, tell me which run you'd like me to dig into. I can read why the fix loops repeat, but I need a finished run, or the `eta-stmt2` one once it ends.

## user 12-14T11:17
<task-notification>
<task-id>a49269c2265ec328c</task-id>
<tool-use-id>toolu_01M91cwN9syXD87bDFcTEKTJ</tool-use-id>
<output-file>/tmp/claude-1000/-home-mustafa-Projects-pharmacy-management-system/3b4c87c9-06e4-441d-88a8-3e12a0b6e21f/tasks/a49269c2265ec328c.output</output-file>
<status>completed</status>
<summary>Agent "Why workboy is slow vs skills" finished</summary>
<note>A task-notification fires each time this agent stops with no live background children of its own. The user can send it another message and resume it, so the same task-id may notify more than once.</note>
<result>This agent's report was delivered to you as a message from "a49269c2265ec328c" (its SubagentHandback call). Read it there; it is not repeated here.
</result>
<usage><subagent_tokens>58507</subagent_tokens><tool_uses>15</tool_uses><duration_ms>53766</duration_ms></usage>
</task-notification>

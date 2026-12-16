# Which model does which stage: brainstorm (14 December 2026)
Session transcript (the owner and Claude), saved word for word so the thinking is not lost. It is a record, not a decision.


## user 12-14T18:52
<command-name>/clear</command-name>
            <command-message>clear</command-message>
            <command-args></command-args>

## user 12-14T18:52
<command-name>/model</command-name>
            <command-message>model</command-message>
            <command-args></command-args>

## user 12-14T18:52
<local-command-stdout>Set model to `Opus 5.5` and saved as your default for new sessions</local-command-stdout>

## user 12-14T19:08
I'm building a routing map for my workflow, basically my workflow is first feature planning/grilling, writing test ledgers, writing tests, implementation, running and fixing failed tests, reivew the output and fix the findings in a loop of 2-5 times then run static checks and push
I have opus (all effort levels), sonnet (all levels), haiku (levels) and all cheap and free models which we should now have data and stats and history for
I basically want to first make a default assignation for my workflow, which models (and effort level) is suitable for which stage of the feature implementation, also depending on the feature itself. A feature of upgrading the repo laravel or a big refactor of sort (like migration our 11 tables fully to landlord we did before) is very different in scope to a feature about adding few filters to a page. There's features about POS and money logic, some about stocks, some are big while some are small.
I thought about assigning general defaults with 2 ways of actually assigning based on task, statically and dynamically. dynamically is opus writing a doc now explaning how the assignation process fully works and how pick each model for each phase based on which parameters, it's written as a doc so small models like haiku can do it with high accuracy afterwards as it's a step that'll be repeated A LOT so I don't opus or sonnet to have to do it for each run, and let small model like haiku learn it. Next type is static, where opus writes and actual algorithm to predicts the scale and complexity of the upcoming feature and assign models as such... I'm not sure how we'd get this info from the planning phase but idk, you tell me what you think.
Another idea I have now is making it dynamically change, like haiku start by assigning models to the writing test ledgers (then I read them and correct any scenario I have issue with), writings tests and implementation and also another model for fixing any potentially failed tests, as those can be run statically via the script now. then we can run haiku judge here again to assign models for the remaining steps. the reason this is separate is now I have actual visuals into the amount of changes, scale and scope of them and actually what changes and how sensitive it is. I wanted to say I'd run mechanical judge here that looks at stats of past work to assign remaining phases (like it judges based on amount of work), but ofc not all modules/work is created equal so idk which metrics the static check can use tbh.

Now for context, I also plan of starting new session for each of those steps/phases with each having only what it needs. For example first session is planning/grilling which would have the repo + me talking to sonnet/opus to plan the feature and write spec.
Then test-ledger writing the agent has repo + spec
agent that writes tests has the test ledgers
implementer agent has spec + test ledgers
and so on
I want to MINIMIZE what each models has, as the whole idea of separating them is cost-saving and not have any model has any context it doesn't need
Now ask me anything you want then let's draft the doc for how this system should work (put it in projects/workboy) as I'll integrate it into how workboy works now

## assistant 12-14T19:09
> I read how workboy routes models today and what history we have. My recommendation is one rulebook with two checkpoints: a script does the counting and Haiku only fills in a few judgment answers. I have six questions below. Once you answer, I'll write the doc.

### What workboy already does

The feature pipeline (`pipelines/pms-feature.toml`) already runs your flow as stages: write tests, implement, checks, fix, review, fix again, publish. Each stage gets only the files listed for it. Each stage picks its model through a category in `models.toml`, for example "test-write goes to Sonnet". Money work moves to Opus only when you add `--set` flags by hand when you start the run. So the stages and the minimal context per stage are already in place. What's missing is the part that decides models per feature.

There's also a gap in the data you mentioned. What we have:
- **The work ledger**: what each kind of task cost, by model.
- **The evidence log**: 112 lines saying whether a model did a kind of task well.

Neither one records "for this feature, this stage used this model at this effort and here's how it went." Learning from stats can only start once each run writes that down. Until then, the rules have to be written by hand.

### What I think about static versus dynamic

I'd make them the same thing, split by who is good at which part:

- **The rulebook** (Opus writes it once) is mostly a scoring table. Signals go in, a model and effort level come out for each stage.
- **A script** works out every signal it can count: which folders the change touches, ledger row count, diff size, whether there's a migration, whether both landlord and tenant code change, and how many fix rounds the tests needed.
- **Haiku** answers only the questions a script can't, each one picked from a fixed list. For example: "does this feature change how money is calculated: yes, no, or unsure?" The script then checks Haiku's answers and looks up the final picks in the table.

Haiku is accurate at "pick one of these four answers." It isn't reliably accurate at "choose the right model for this feature." This way it never chooses models; it only fills in the inputs.

Getting signals out of planning is the cheap part. The planning session already knows everything, so it should end by writing a short fixed header at the top of the spec: areas touched, risky-area flags, landlord, tenant or both, and rough size. That's free, and it beats guessing from prose later.

### Your idea of two checkpoints is right

- **Checkpoint 1, after the spec.** Uses the spec header plus a "how risky is each folder" map. It picks the models for ledger writing, test writing, implementation and fixing failed tests.
- **Checkpoint 2, after implementation and the first checks.** Now there's a real diff. It picks the models for review and for fixing findings, and it sets how many review rounds to allow.

On "not all modules are equal": the risk weight of each folder can come from history instead of a guess. For each folder we can count:
- review findings recorded in `data/reviews/`
- commits that fixed bugs there, from git history
- past escalations to Opus

We'd refresh that weekly. Then 40 changed lines in the wallet folder can rank above 400 lines in a filters page, and a script can work that out.

### What I need from you

1. **Spec header.** Is it OK if the planning session always ends by writing that short fixed header (areas, money/auth/migration/sync yes or no, landlord/tenant/both, rough size)? My pick is yes. Without it, Haiku has to infer all of it from the prose, which is less accurate.

2. **What we optimise for.** When cheaper and safer pull in different directions, which comes first: your time (fewer broken runs you have to rescue), your weekly Claude limit, or dollars spent on paid models? My pick, in that order: go cheap freely on low-risk work, but never in a risky area if it means you might have to rescue the run. If you don't answer, I'll write it that way.

3. **Free and cheap models in the writing stages.** Today the free and cheap models only read, review and write small functions, and your rules keep money, auth and migrations with Claude. For low-risk features like page filters, may they write tests or code through `offload agent --write` (`offload` running an open-source coding agent that can edit files)? My pick is no for now. Use them for the stages that only read, like the rule sweep, the change map and explaining test failures. Try them on writing later as a tracked experiment. None of them passed our hardest coding test.

4. **Fable 5.2.** It took 13% of spend in the work ledger, mostly on money and auth work. Should the router ever pick it, or only you, by hand? My pick is only you until it's measured.

5. **Approving the picks.** My pick:
   - At checkpoint 1, show you the picks (one line per stage with the reason). You're already stopping there to read the ledger, so it adds no extra stop.
   - At checkpoint 2, run automatically, but notify you when it moves a stage up to Opus or allows more review rounds.

   Or do you want to approve both, or neither?

6. **Review rounds.** The pipeline stops after 2 fix rounds today; you said 2 to 5. Should checkpoint 2 set the limit per feature, for example 2 for small low-risk work and up to 5 for money or sync? And should it stop early when a round finds only small style comments? My pick is yes to both.

Unless you tell me otherwise, I'll also:
- write the doc so it works for every repo, with one folder-risk map per repo, and fill in PMS first
- put it at `~/Projects/workboy/data/plans/stage-routing.md`, next to the workboy v2 plan
- move the rulebook Haiku reads into the workboy code repo once we build it

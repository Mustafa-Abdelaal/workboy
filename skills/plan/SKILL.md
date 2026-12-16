---
name: plan
description: Turn a feature idea into tickets that workboy can build unattended. Questions the owner until the feature is clear, reads the archive and the code of every iSupply repo it touches, splits the work into one-agent-run tickets with blockers between them, writes them in the exact format `workboy queue` reads into ~/Projects/workboy/data/plans/<repo>/<feature>/, and checks them with workboy's own parser. Use when the owner says "plan this feature", "write a plan for ...", "make a ticket workboy can run", "turn this into tickets", or types /plan.
---

# Plan a feature into workboy tickets

You are planning, not building. The output is a folder of tickets the owner can hand to `workboy queue`, the owner's
tool that builds one ticket per run in a fresh git worktree, unattended. Nothing in the target repo changes here.

Write everything the owner reads in plain language, per the "Writing replies" rules in `~/.claude/CLAUDE.md`: explain
every name you make up (each ticket slug, each feature folder) every time it reaches the owner, and give full context
for any code you mention.

## 1. Question the owner until the feature is clear

Ask in small batches (two to four questions at a time), and only what you cannot find in the archive or the code. You
need, in the owner's words:

- **What it is for**: the problem it solves and why now.
- **Who uses it**: which role (pharmacy manager, Business Developer, warehouse picker, landlord admin...) and on which
  app or screen.
- **Acceptance criteria**: what the owner will check to call it done, with a real example and real numbers.
- **Out of scope**: what it must not do or change.
- **Business rules**: every rule the feature depends on. Never invent one. If the code or archive suggests a rule,
  quote it with its source and ask the owner to confirm. Rules still open become an `hitl` ticket (see step 4), not a
  guess.

Stop asking when you could write every ticket's "Done when" section without guessing. Before writing tickets, play the
feature back in five to ten plain lines and get a yes.

## 2. Find every repo the feature touches

From the archive root (`~/Projects/isupply-thoth`):

1. Name the target repo from the grouped list in `AGENTS.md`; resolve its path through `repos.local.md`.
2. Open `docs/integration-map.md` and list every edge the feature crosses (API, webhook, Kafka topic, Redis stream,
   shared bucket). Each other repo on those edges is in the plan too, even if only to confirm it needs no change.
3. For each repo, read `docs/projects/<repo>/overview.md`, then the `business/` and `technical/` docs that matter.
4. For each local repo, read its own `CLAUDE.md` / `AGENTS.md`, its `CONTEXT.md` or glossary, its `docs/adr/`, and
   its rules index (for example `docs/rules/index.md`, or wms-backend's `docs/coding-standards.md`). Note which rule
   files apply to which kind of change: the tickets will name them.
5. Read the code the feature plugs into, following `docs/agent-navigation.md`: run `./graphify-sync.sh <repo>` first,
   query the graph, then open only the shortlisted files. Note `repo:path:line` for every fact a ticket relies on.
6. A repo marked `not cloned` is planned from its archive record only. Say so in the plan and in each ticket that
   touches it, with the record's read date, and carry over its `unverified` marks. Changing that repo's code needs the
   clone: tell the owner which remote to clone before its tickets can run.

Use the repo's own domain words (from its glossary and code), never a synonym.

## 3. Split the work into tickets

Each ticket is one agent run: roughly 40-60 agent turns. In practice that is one service or class with its tests, or a
batch of 10-15 test files. Split by layer and by risk:

- Keep money, permissions, migrations and sync work in their own tickets, so they get the stronger model and nothing
  low-risk rides along.
- A migration is its own ticket, ahead of the code that uses it.
- Work in another repo is its own ticket (and its own feature folder under that repo, see step 4); the contract side
  (the API or event the other repo reads) goes first.
- Anything only the owner can do (decide an open business rule, supply a credential, test on a device, approve wording)
  is an `hitl` ticket placed where the work needs it.

Set `blocked-by` so a ticket lists the tickets whose output it needs. Keep chains short; independent tickets should not
block each other. Number the files in the order you would build them.

## 4. Write the tickets

Format, field values and one filled-in example: `references/ticket-template.md` in this skill folder. Read it before
writing the first ticket. In short:

- One feature folder per repo: `~/Projects/workboy/data/plans/<repo>/<feature>/`, where `<repo>` is the name used in
  `AGENTS.md` and `<feature>` is a short lower-case name with dashes. Tickets go in its `tickets/` subfolder as
  `NN-short-name.md`. workboy only reads `tickets/`.
- Also write `<feature>/map.md`: the feature in five to ten plain lines, the owner's answers that settle the business
  rules (with the date), the repos involved and whether each is local, and the ticket list in order. Some pipelines give
  `map.md` to every worker as context.
- `status: open`, empty `assignee`.
- `mode`: `afk` unless the ticket needs the owner.
- `category`: pick from the list in the template, using the routing map `~/.claude/skills/offload/MAP.md` for what each
  kind means. Money, auth and permissions, migrations, and sync or concurrency work must use `money-logic`,
  `auth-permissions`, `migration` or `concurrency-sync`: these send the build to the stronger model and its review.
  Owner tickets use `other`.
- `may-edit`: only the protected paths this ticket must change (lock files, generated files, anything the repo's
  hooks block), narrowest first: a file over a folder. Usually `[]`. The files the ticket edits go in its `## Files`.
- Body: every section of the template. Each ticket must stand alone: the builder sees only this ticket, `map.md` and
  the repo, not this conversation. Put the business rule, the code locations, the rule files and the exact check
  commands in the ticket itself.
- Tests run only the repo's standard way (for Laravel: `vendor/bin/sail artisan test` from the main checkout), so
  `.env.testing` is used and the developer database is never wiped.

## 5. Check the tickets with workboy's own parser

Run all three for each feature folder, fix what they report, and rerun until clean:

```
python3 ~/Projects/workboy/skills/plan/scripts/check_tickets.py <feature folder>
cd ~/Projects/workboy && python3 workboy.py queue status --repo <repo path> --map <feature folder>
cd ~/Projects/workboy && python3 workboy.py queue run --dry-run --repo <repo path> --map <feature folder>
```

- `check_tickets.py` (in this skill) loads the tickets with workboy's parser and flags what the parser lets slide
  silently: an unknown `mode` (read as `hitl`), an unknown `category` (fails only when the run starts), a missing
  section, a missing blocker, blockers that go round in a circle.
- `queue status` is workboy's own view: counts, the tickets that would run next, the ones waiting for the owner. It
  exits 1 when a blocker has no file.
- `queue run --dry-run` lists the full build order and starts nothing. It needs the repo to have a `.workboy.toml`
  (workboy's per-repo settings file). If the repo has none, the dry run fails with "has no .workboy.toml": say so to the
  owner, because the queue cannot run that repo until it gets one.

## 6. Tell the owner what you wrote

In plain words, with no bare slugs:

- The feature folder(s) and what each holds.
- Each ticket in build order: what it delivers, who builds it (unattended, or the owner), which model category and
  why if it is high-risk, and what it waits for.
- Anything not confirmed: a repo planned from the archive only, an open business rule parked in an owner ticket.
- The exact command to run it, for example:
  `cd ~/Projects/workboy && python3 workboy.py queue run --repo <repo path> --map <feature folder> --max 1`
  (`--max 1` builds one ticket and stops; drop it to build them all; `--detach` runs it in the background).
- Any blocker to running at all: no `.workboy.toml` in the repo, a repo not cloned.

## 7. Write what you learned into the archive

Per the "Scribe" rule in `AGENTS.md`: anything you learned about a system while planning (a module's wiring, a
business rule the owner confirmed, a cross-repo edge missing from `docs/integration-map.md`, a record the code
contradicts) goes into the archive in the same session, cited `repo:path:line` from code you read. That is a change to
the team's shared records, so it goes on a branch in `~/Projects/isupply-thoth` with a PR. Tell the owner what you
would record and ask before making the branch; never do it silently, and never commit to `main`.

## Don'ts

- Don't edit the target repo, run its tests, or run migrations: this skill only plans.
- Don't invent business rules, field names or endpoints; confirm them in code or with the owner.
- Don't put tickets anywhere but `~/Projects/workboy/data/plans/`; that folder is part of the owner's private workboy repo, so
  never put customer or patient data in a ticket.

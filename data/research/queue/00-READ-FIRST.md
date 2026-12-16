# Read this first (for every research agent)

> You are answering one research brief from this folder for the owner of this machine.
> Take one brief, write one results file, stop. Do not change their setup or code.
> In the briefs, "I" and "my" mean the owner.

## How to take a brief

1. Pick the brief you were given. If none was named, take the first one in `README.md`'s suggested order that has no file in `../results/` and whose needed results already exist.
2. Claim it by creating `../results/<same file name>.md` with the single line `Status: in progress`.
3. When finished, replace that line with your report.

## Who the owner is and what they use

A software engineer working mainly on a pharmacy management system (PMS: Laravel, multi-tenant, one central "landlord" database plus one database per pharmacy), plus warehouse, catalogue and marketplace repos and a personal API workspace. They use Claude Code every day and hit its usage limits.

| Name | What it is | Where |
|---|---|---|
| workboy | Their own tool that runs feature planning, building and review as separate Claude runs in git worktrees | `~/Projects/workboy` |
| data folder | Backlog, plans, review records, this queue | `~/Projects/workboy/data` |
| offload | Command that sends small jobs to free or cheap models and records how good they were | `~/.local/bin/offload` |
| claude-config | Repo that installs their Claude setup on a new machine | `~/Projects/claude-config` |
| thoth | The team's shared knowledge and skills repo | `~/Projects/isupply-thoth` |
| graphify | Tool that builds a knowledge graph of a codebase | a skill |

## What they care about

Their time first, then the weekly Claude limit, then money spent on paid models. No quality loss on money, auth, permissions, migrations or sync. Unused weekly limit is waste, and so is a run they have to rescue.

## Safety and privacy

- Tests can drop every table in the connected database. Never run tests, migrations or seeders without confirming an isolated test database. See the top of `~/.claude/CLAUDE.md`.
- Never send company code, customer data, secrets, names or email addresses to a web search or an outside model. Search in general terms.
- Do not commit, push, install paid things or switch on `offload`'s paid modes.

## How to write the report

- Start with a "Read this first" box: the answer in three lines.
- Plain words. Explain every name and number. The owner skims.
- Separate what you measured, what a source says (with the link and its date) and what you guess.
- Today's facts move fast (this queue was written on 16 Dec 2026). Check dates on every source; prefer the vendor's own page.
- End with: what to do next, what you could not find out, and which other brief should know about it.

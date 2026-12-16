# workboy's data folder (formerly the workboard)

> **Read this first.** This is the owner's private backlog and workflow folder, part of the `workboy` repo: what is planned, what is parked, and how work is split between Claude, free models and paid models.
> **State:** set up 2026-11-27. The backlog is empty until the owner adds it.
> **Next:** add the backlog to `backlog/BACKLOG.md` and this week's plan to `timeline/`, then run `usage-plan`.

## What lives where
- **`backlog/BACKLOG.md`**: every open piece of work across all projects, with a size and status.
- **`timeline/week-ending-YYYY-MM-DD.md`**: the plan for one Claude limit week. The file is named after the weekly reset date of the team account (currently Wednesdays at 18:00 Cairo time). `usage-plan` reads it.
- **`parked/`**: one note per paused item. It says where the work stopped and which Claude session holds it, so a paused item can be resumed instead of started over. Write one with `/park`.
- **`workflows/`**: how work is routed:
  - `model-routing.md`: who does what (Claude, subagents, free models, paid models, chat apps).
  - `weekly-planning.md`: how to read `usage-plan` and when to spend or hold off.
  - `model-review.md`: promoting and demoting models, and testing new ones.
  - `free-chat-relay.md`: using free chat apps by hand.

## Rules
- **Private.** Personal plans only. Team knowledge goes to `~/Projects/isupply-thoth` through a PR, never here.
- **No secrets or customer data.** This folder is committed with workboy, pushed to GitHub and synced across devices, so that repo must stay private.
- **Sizes are in weekly-limit percent** of one account: S = 2%, M = 6%, L = 15%, XL = 30%. These are first guesses; `usage-plan` will calibrate them from real use.

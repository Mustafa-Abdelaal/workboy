# Weekly planning with `usage-plan`

> **Read this first.** `usage-plan` says early in the week whether to push, hold off, or lean on paid models, so the allowance is neither wasted nor run out.
> **State:** working. Its calibration rests on one day of readings, so it is rough until about a week of data has built up.
> **Next:** run `usage-plan` at the start of each day; keep `timeline/week-ending-*.md` current.

## The verdicts (first line of the output)
- **SPEND NOW:** what is left can no longer be used up if you wait. Each 5-hour window only carries about 7.5% of a weekly limit, so start the backlog today.
- **ON PACE:** keep going as planned.
- **HOLD OFF:** you are using faster than the week allows. Keep Claude for hard work and push the rest to subagents and outside models.
- **AT RISK OF RUNNING OUT:** planned plus routine work is more than is left. Move work to outside models (the "outside models" section suggests the paid mode and the dollar cost), or move backlog items to next week.

## Where the numbers come from
- **Live limits:** the status line logs weekly and 5-hour percent per account to `~/.local/state/claude-usage/usage.jsonl`.
- **History:** every session transcript since 2026-10-21, priced at API rates.
- **Calibration:** weekly points per API dollar, learned by comparing the two. It improves as readings build up.
- **Your plan:** open items in this week's `timeline/` file, by size.

## Last week's mistake, and how this prevents it
You held back early, then hit the 5-hour limit in the last two days with about 20% of the weekly limit unused. The reachability check counts the 5-hour windows left in your active hours. It says SPEND NOW while the leftover is still reachable.

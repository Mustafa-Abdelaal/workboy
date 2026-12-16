# Why the pharmacy system's tests are so slow locally

> Read `00-READ-FIRST.md` before this.
> Needs: this machine. Suggested model: Sonnet, high. Depends on no other brief.

## Why I'm asking

This was the biggest time sink on 16 Dec: about 300 e-invoice tests took 20 to 44 minutes, while CI runs all 2,699 in about 8.5 minutes. Running 3 processes at once got 700 tests to 14.5 minutes, but each test still takes about 3.7 seconds.

## Questions to answer

1. Where does the time inside one test go (building the landlord and tenant databases, migrations, seeding, external fakes)?
2. How does CI get its speed, and why does local differ?
3. What are the fixes, each with expected saving and risk?
4. How should an agent choose which tests to run after a small change?

## Where to look

`~/Projects/pharmacy-management-system-main`, its CI pipeline file, and the run script and logs under `docs/handoffs/2026-12-16-eta-einvoice/` there. SAFETY: tests drop database tables. Use only an isolated test database, never the one in `.env`; read the warning at the top of `~/.claude/CLAUDE.md` first. If you cannot confirm the database, do not run tests.

## What to deliver

Timings before and after for one test file, and a ranked fix list. Do not change the work repo without the owner's OK.

Write it to `../results/23-why-pms-tests-are-slow.md`.

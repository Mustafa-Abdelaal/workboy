# 41. Letting building agents run what they write

Status: done (17 December 2026). Written by Claude for Mustafa. Checked against sources on 17 December 2026.

> **Read this first**
> 1. Workers did not run PHP after their edits because nothing made them: workboy gives them no syntax check, turns every hook off (`worker_hooks = false`), and only checks after the whole implement stage; my measured run logs also show many PHP-related commands refused because of how they were written.
> 2. The safest fix is two small Claude Code hooks, not more Bash permissions: a syntax check plus PHPStan on the one edited file after every PHP edit, and only the nearest tests when the agent stops, behind a test-database check. Both are built and tested here (24 of 24 cases behave as designed).
> 3. Keep output small by staying silent on success, sending only the failing lines (300 to 550 characters in my tests), and putting the full output in a log file the agent can open if it needs to.

The kit is in [`41-agents-that-check-their-own-work/`](41-agents-that-check-their-own-work/): two hook scripts, two example settings files, a tiny demo project and the test run.

## How to read this report

Every claim carries one of three labels:

- **Measured**: I ran it or counted it myself on 17 December 2026, in a scratch copy, never against a live system or a database.
- **Docs say**: a source says so. The link and the date I read it are in [Sources](#sources).
- **Guess**: my reasoning, not checked.

Names used below:

- **Worker**: a `claude -p` agent that workboy starts for one stage of a run.
- **Implementer**: the agent in `~/.claude/agents/implementer.md` that the owner uses in interactive sessions.
- **Hook**: a command Claude Code itself runs at a set moment, for example right after a file edit (`PostToolUse`) or when the agent tries to finish (`Stop`, or `SubagentStop` for a subagent). The agent does not choose to run it, and it does not need a Bash permission.
- **Lint**: `php -l FILE`, PHP's own syntax check. It does not run the code.
- **PHPStan**: a tool that reads PHP code and finds type mistakes without running it (static analysis).
- **Nearest tests**: the test files that belong to the files the agent changed, not the whole suite.
- **Sail**: Laravel's Docker setup. In PMS, PHP lives in the `laravel.test` container, not on the host.

## Question 1. Why could the agents not run PHP, and what is the safest fix?

### What I could and could not see

- **Measured**: the 16 December implement logs are not in the workboy repository. The newest run logs in `data/run-logs` go up to 14 December, and commit `1e74946` ("Data: review records and run status up to 16 December") holds review records, not implement transcripts. So I cannot prove the exact cause on 16 December. What follows is what the code and the earlier logs show.
- **Measured**: brief 34 in the queue makes the same complaint ("agents that cannot run PHP write code blind"), so this is not a one-day problem.

### What workboy gives a worker (measured from the code)

- `profiles/pms.py` lines 311 to 321: a worker may run only four wrappers in `<run>/bin`: `test`, `pint`, `phpstan` and `artisan` (only `make:...` and `route:list`). The prompt says: "Do not call docker, php, composer or sail directly; they are not available to you." There is **no wrapper for a syntax check**, so `php -l` is impossible for a worker.
- `claude_adapter.py` lines 406 to 416: every worker starts with `--permission-prompts none` (a command that is not allowed is refused, nobody is asked) and `--settings {"disableAllHooks": true}` unless the repo sets `worker_hooks = true`. The PMS repo config sets `worker_hooks = false`. So **no hook of any kind runs in a PMS worker today**.
- `pipelines/pms-ticket.toml`: implement → checks → fix-checks → reviews → checks again. The first check runs after the whole implement stage, so a mistake in the first file is found only after the agent has written all the others on top of it.
- `bin/phpstan` (profiles/pms.py lines 552 to 582) waits for 2 GB of free memory with no time limit, then runs the whole configured analysis. The prompt warns it "may take up to 20 minutes". **Guess**: an agent told that will rarely run it between edits.

### What the run logs show (measured)

I extracted the workboy run logs (tarballs in `data/run-logs`, runs up to 14 December) and counted refused commands and output sizes.

| What | Count or size |
| --- | --- |
| Refused commands that start with `cd ... &&` | 36 |
| Refused `grep`, `git`, `python3` heredoc, `sed -i` commands | 11, 10, 7, 5 |
| Wrapper calls refused because of how they were written | several, for example `cd <run>/bin && ./pint`, `B=<run>/bin/test; $B ...`, a wrapper chained after `mkdir` |
| Direct PHP attempts refused | `php -v`, `command -v php && php -r ...` |
| `bin/test` results seen by the agent | 117 calls, median 1,507 characters, largest 10,315, none saved to a file |
| `bin/pint` results | 32 calls, median 167 characters, largest 1,997 |
| Narrow test runs, "Duration:" lines | 170 lines (some may repeat), shortest 23 s, median 111 s, longest 470 s |

So workers **could** run tests, and did, but the allowed shape is narrow: one absolute wrapper path, no `cd`, no variables, no chaining. **Docs say**: Claude Code splits a compound command on `&&`, `||`, `;` and checks every part, so a `cd` in front makes the whole command need its own permission (permissions docs).

### What the owner's interactive agents get (measured from the config repo, read 11 December copy)

- `agents/implementer.md`: tools Read, Edit, Write, Grep, Glob, Bash; it says to "run the narrowest relevant test, never a full suite", and has no hooks.
- `settings.json`: no allow list for PHP commands; the auto-mode text calls docker, sail and artisan routine only under the API workspace folder, not PMS; a `block-root-docker.py` PreToolUse hook refuses `docker exec` without `-u`.
- `CLAUDE.md`: run tests only with `vendor/bin/sail artisan test` from the main checkout, and only after confirming the test database; otherwise do not run them and ask.

**Guess** at the 16 December cause, most likely first:
1. The agents were workboy workers: no lint wrapper, no hooks, and PHPStan too slow to use between edits, so they wrote everything and the checks stage found 83 failures at once.
2. If they were interactive subagents in a worktree: PHP is only in the container, the global rules say not to run tests outside the main checkout without confirming the database, and a background subagent's permission prompts may sit unanswered.

To confirm, a two-minute check on the owner's machine: search the 16 December transcripts in `~/.claude/projects/` for "Permission", "denied", "command not found" and "not available". I could not do this here.

### The safest fix

Do not widen Bash permissions. Let Claude Code run fixed checks as hooks:

- **Docs say**: hook commands run outside the Bash tool, so the agent's Bash permission rules do not apply to them (hooks docs). The agent cannot change the command, so it cannot point it at the wrong database.
- **Docs say**: a `PostToolUse` hook that exits with code 2 shows its stderr to Claude next to the edit's result; exit 0 stays silent (hooks docs).
- The per-edit hook never runs tests, migrations or seeders, so it cannot touch a database.
- The stop hook runs tests only when a test command is set and a test-database check passes (see Question 2). In workboy it uses `bin/test`, which already checks the database before it runs.

## Question 2. Which fast checks after every edit, and by which mechanism?

### The three mechanisms compared

| Mechanism | Runs every time? | Cost to the agent | Verdict |
| --- | --- | --- | --- |
| Instruction in the prompt ("run php -l after each edit") | No, the agent decides. The 16 December run shows it may not. | Each check is a Bash call with its own output | Fallback only |
| Script the agent calls (`bin/lint`) | No, same as above | Same | Needed only where hooks cannot run |
| Hook (`PostToolUse` after edits, `Stop` at the end) | Yes, Claude Code runs it | Nothing when clean; a short message when not | **Recommended** |
| Language server (php-lsp plugin with intelephense) | Yes, after each edit | Diagnostics appear on their own | Useful extra in interactive sessions; see below |

**Measured** (intelephense 1.18.5 with a small test client, PHP not installed): it reported a missing semicolon in about 0.5 s but, in my quick test, did not report a wrong return type or an unknown function. I did not find out why (indexing not awaited, or the free version). **Docs say**: Claude Code does not start language servers in cloud sessions. So a language server cannot replace the hooks, and it would not help workboy's `-p` workers unless loaded with `--plugin-dir` (untested).

### Which checks, and when

| Check | When | Measured time (demo) | Why |
| --- | --- | --- | --- |
| `php -l` on the edited file | After every PHP edit, waits | 50 to 110 ms | Catches broken files at once, costs nothing |
| PHPStan on the edited file only | After every PHP edit, in the background | 2.2 to 2.9 s | Catches type mistakes; on PMS with Larastan it will be slower (not measured) |
| Nearest tests | When the agent stops | 0.3 s demo; PMS narrow runs median 111 s (from logs) | Too slow per edit, right at the end |
| Pint (formatting) | Leave to the checks stage | – | Formatting does not change behaviour; running it per edit rewrites files under the agent |
| Full suite | Never from these hooks | – | That is the slow run we want to avoid |

**Docs say**: a hook with `"asyncRewake": true` runs in the background and wakes Claude with its message when it exits with code 2; its timeout still applies (hooks docs). That suits PHPStan: the agent keeps working and hears about a type mistake a few seconds later.

### What I built

`hooks/php-edit-check.py` (PostToolUse, after Edit, Write or MultiEdit of a `.php` file):

1. Pipes the file's bytes into `php -l` (so it checks exactly what the agent wrote, even through a container).
2. Runs PHPStan on that one file with the project's config, using `--error-format=raw`.
3. Reports only PHPStan errors on lines the agent changed (from `git diff -U0`), plus a count of older errors elsewhere in the file. An agent should not be sent off to fix errors it did not cause.
4. Stays silent when clean. On a problem: exit 2 and a message like:

```
PHPStan failed for app/Services/PriceCalculator.php. Fix this before you edit more files.
app/Services/PriceCalculator.php:18:Method App\Services\PriceCalculator::total() should return float but returns string. [identifier=return.type]
Full output: .git/agent-checks/last-check-all.log
```

5. When PHP cannot be reached (no PHP, container not running, wrong command), or the container mounts a different checkout (it compares file hashes), or PHPStan itself is broken, it tells the agent **once** per session and then stays quiet. Otherwise every edit would repeat the same complaint.

`hooks/php-nearest-tests.py` (Stop or SubagentStop):

1. Runs nothing unless `PHP_CHECK_TEST_CMD` is set.
2. **Database guard** (same rule as brief 23): by default `.env.testing` must exist and name a database that looks like a test database and differs from the one in `.env`. With `PHP_CHECK_DB_GUARD=wrapper` it trusts a wrapper that checks the live database itself (workboy's `bin/test` does). The file check cannot see variables a container sets, so the wrapper is the safer choice where one exists.
3. Picks the nearest tests: changed test files, tests named after a changed class (`FooTest.php` for `Foo.php`), and tests that mention a changed class by its full name. More than 8 files: it runs none and says so.
4. On failure: exit 2 with only the failing lines (about 540 characters in my test), so the agent goes back and fixes them. It sends the agent back at most 3 times, and never re-runs tests on code identical to code that just failed.

### Tested on one file (measured, 17 December 2026)

Demo project: one service class, one model, three test files, PHP 8.3.6, PHPUnit 12.5.50, PHPStan 2.4.0. Each case runs in a fresh temporary copy with a simulated hook input, exactly as Claude Code sends it. Full output in [`test-run.txt`](41-agents-that-check-their-own-work/test-run.txt).

| # | Case | Exit | Time | Characters Claude sees |
| --- | --- | --- | --- | --- |
| 01 | clean file, syntax only | 0 | 78 ms | 0 |
| 03 | missing semicolon | 2 | 85 ms | 337 |
| 04 | clean file, syntax + PHPStan | 0 | 2.9 s | 0 |
| 05 | wrong return type | 2 | 2.4 s | 306 |
| 06 | PHP through a command prefix (stand-in for `docker compose exec`) | 0 | 2.9 s | 0 |
| 07 / 08 | PHP not reachable, first edit / second edit | 2 / 1 | 59 / 51 ms | 194 / 0 |
| 09 | container not running | 2 | 47 ms | 136 |
| 10 | container mounts another checkout | 2 | 122 ms | 118 |
| 11 | PHPStan alone, as the background hook runs it | 2 | 2.9 s | 310 |
| 12 | PHPStan through a workboy-style wrapper | 2 | 2.8 s | 310 |
| 13 / 14 | PHPStan config broken, first / second edit | 2 / 1 | 0.9 / 1.0 s | 839 / 0 |
| 15 | older error elsewhere, unrelated edit | 0 | 2.2 s | 0 |
| 16 | new error next to an older one | 2 | 2.7 s | 410 (new one only) |
| 18 | stop after a correct change | 0 | 0.3 s | 0 |
| 19 | stop after a wrong VAT change | 2 | 0.3 s | 541 |
| 20 | stop again, nothing changed | 0 | 0.2 s | 0 (not re-run) |
| 21 / 22 | test database same as main / no `.env.testing` | 0 | 0.2 s | refused, ran nothing |
| 23 | bug only a feature test covers | 2 | 0.3 s | 367 |
| 24 | no test command set | 0 | 39 ms | 0 |

Cases 02 (non-PHP file) and 17 (stop with nothing changed) also behaved as designed. Exit 1 means "shown in the log only", which is how the hook stays quiet after telling the agent once.

**Not tested**: the hooks inside a real Claude Code session (I fed them the input Claude Code sends, but did not start paid sessions), and against a real Sail container (this machine has no Docker; I used stand-in scripts for the container cases).

### How to switch it on

**Interactive implementer** (the owner's machine):

1. Copy `hooks/*.py` to `~/.claude/hooks/`.
2. Add the `hooks:` block from [`examples/implementer-frontmatter.md`](41-agents-that-check-their-own-work/examples/implementer-frontmatter.md) to `~/.claude/agents/implementer.md`. **Docs say**: hooks in a user-level agent file run without a trust step, and a `Stop` hook there becomes `SubagentStop` (subagents docs).
3. Try it once by hand: ask the implementer to add a deliberate syntax error to a scratch branch file and watch for the message.

For a whole project instead of one agent, [`examples/settings-project.json`](41-agents-that-check-their-own-work/examples/settings-project.json) shows the same in `.claude/settings.json`.

**workboy workers** (needs a small code change, not made here):

- Today `worker_hooks = false` turns every hook off, and **docs say** there is no way to turn off one hook while keeping others. Options, best first:
  1. Set `worker_hooks = true` for PMS **after** reading what PMS's own project hooks do (I could not see them; workboy's README says they read `WORKBOY_RUN`), and have workboy pass the two check hooks in its `--settings` JSON with `PHP_CHECK_RUN` set to the run's container prefix (`in_container` in profiles/pms.py), `PHP_CHECK_PHPSTAN_CMD=<run>/bin/phpstan` with `PHP_CHECK_PHPSTAN_ARGS=--error-format=raw`, and `PHP_CHECK_TEST_CMD=<run>/bin/test` with `PHP_CHECK_DB_GUARD=wrapper`. Because `bin/phpstan` waits for free memory, keep PHPStan as the background (`asyncRewake`) hook.
  2. Start workers with `--setting-sources local` so the project's own hooks never load, then turn hooks on. Side effects unknown.
  3. No hooks at all: add a `bin/lint` wrapper and its allow rule, and tell the worker the exact command shape ("one absolute path, no `cd`, no variables"). Weaker, because the agent may still skip it.
- **Not tested**: whether hooks given in an `--agents` definition still run when `disableAllHooks` is true.

## Question 3. How do others keep checks from filling the context?

**Measured** in workboy: tool results are already fairly small (test median 1.5k characters). The savings come mostly from **not running big checks at all**, and from sending only what the agent must act on.

What others do:

| Approach | Who | What it does |
| --- | --- | --- |
| Lint every edit, show only failures | Aider (docs say) | Lints each edited file by default and runs tests after each edit with `--auto-test`; output is shown only when the command fails |
| Reject a broken edit at once, keep views short | SWE-agent (docs say) | Its linter rejects syntactically wrong edits; the file viewer shows 100 lines; search lists file names only; empty output becomes one fixed sentence |
| Cap and paginate tool output | Anthropic (docs say) | Claude Code limits tool responses (25,000 tokens by default per "Writing effective tools for AI agents", Sep 2025); Bash output over 30,000 characters is saved to a file with a preview (`bashOutputMaxChars`) |
| Clear old tool results, use subagents | Anthropic (docs say) | A subagent returns a summary "often 1,000–2,000 tokens" instead of all its output ("Effective context engineering", Sep 2025) |
| Agent-shaped test output | Laravel PAO (docs say) | Compact JSON from PHPUnit, Pest and PHPStan when an agent is detected; needs PHP 8.3+, PHPUnit 12–13, Laravel 12+; inside Docker the agent variables must be passed in (`-e CLAUDECODE` or `PAO_FORCE=true`). Claims "up to 99.8% fewer AI tokens" (not checked) |
| Agent-aware tools | PHPStan 2.4.0 (measured) | Detects agents from variables such as `CLAUDECODE` and then **adds** a block of instructions to its output: 1,897 characters instead of 1,043 for the same errors. `--error-format=raw` plus keeping only `file:line:` lines avoids it |

What my hooks do with all this:

- Silent on success (0 characters in every passing case).
- Only the failing lines, with paths shortened, capped at 1,500 to 2,000 characters; 306 to 541 characters in practice.
- Full output always in `.git/agent-checks/last-check-*.log`, named in the message, so the agent can open it when it needs more.
- Each problem said once (no repeating "PHP is not reachable" on every edit; no re-running identical failing code).
- The heavy test run happens once, at the end, on nearest tests only.

**Guess**: PAO would shrink `bin/test` output further, but whether PMS can use it depends on its PHP, PHPUnit and Laravel versions, which I did not check.

## Trade-offs and limits

- PHPStan per file misses mistakes that show up only in other files (for example a changed method signature breaking a caller). The nearest-tests hook and the checks stage still catch those.
- PHPStan time on PMS is unknown. Larastan boots the framework; if one file takes more than about 30 s, keep only the syntax check per edit and leave PHPStan to the end.
- The nearest-tests guess is by file name and class name. A change can break a test that names neither; the checks stage remains the safety net.
- The `.env.testing` check reads files only. A container can override `DB_DATABASE` with an environment variable the hook cannot see. Prefer a wrapper that asks the live connection, as `bin/test` does.
- A Stop hook that keeps sending the agent back costs turns. The hook stops after 3 tries and never re-runs identical code; `stop_hook_active` is in the input if a stricter rule is wanted.
- Hooks change who runs Docker: the hook runs `docker compose exec` as the user, outside the agent's permission rules. That is the point, but it means the hook script itself must be kept simple and reviewed.

## What to do next

1. On the owner's machine, search the 16 December transcripts for refused or missing PHP commands to confirm the cause (Question 1).
2. Install the two hooks for the interactive implementer (steps above) and try one deliberate mistake.
3. Time PHPStan on one PMS file through Sail. Under about 10 s: keep it as the background hook. Over 30 s: syntax only per edit.
4. For workboy: read PMS's own project hooks, then choose option 1, 2 or 3 above. Option 1 is a small change in `claude_adapter.build_cmd`.
5. Check PMS's PHP, PHPUnit and Laravel versions to see if Laravel PAO fits.

## What I could not find or check

- The 16 December transcripts and the 83 failures themselves.
- PMS's own project hooks and its PHP and PHPUnit versions.
- A live run of the hooks inside Claude Code, and a real Sail container (no Docker here; no paid runs).
- PHPStan time and memory on PMS.
- The SWE-agent paper's ablation numbers (the paper site was blocked from here; I used the project's own docs instead).
- Why intelephense missed the type mistakes in my test.

## Which other briefs should know

- **23** (why PMS tests are slow): narrow test runs take a median of 111 s in the logs, which is why tests run at the end and not per edit. The nearest-tests hook uses the same database rule.
- **24** (why workboy is slow and costly): many worker commands are refused for their shape (36 `cd ...` refusals), and checks found only after the implement stage mean costly fix-check rounds.
- **34** (parallel work isolation): it names the same problem ("agents that cannot run PHP write code blind"); the hooks' container prefix and checkout check matter when many worktrees share containers.
- **52** (skill, hook, script or agent): this brief is a worked case where a hook beats an instruction or a script.
- **61** (guardrails for unattended agents): the database guard and the "tell once" behaviour are guardrails of that kind.
- **42** (how much review is enough) and **91** (workflow redesign): catching mistakes per edit changes what the checks and review stages have to find.

## Sources

All read on 17 December 2026 unless noted.

Claude Code documentation:
- Hooks reference (exit codes, `if`, `asyncRewake`, `disableAllHooks`, "There is no way to disable an individual hook"): https://code.claude.com/docs/en/hooks.md
- Hooks guide: https://code.claude.com/docs/en/hooks-guide.md
- Subagents (frontmatter hooks, trust rule, Stop becomes SubagentStop): https://code.claude.com/docs/en/sub-agents.md
- Permissions (compound commands split, gitignore-style paths, trust): https://code.claude.com/docs/en/permissions.md
- Settings reference (`bashOutputMaxChars`, default 30,000 characters): https://code.claude.com/docs/en/settings-reference.md
- Environment variables (`BASH_MAX_OUTPUT_LENGTH`): https://code.claude.com/docs/en/env-vars.md
- Code intelligence (php-lsp with intelephense; not started in cloud sessions): https://code.claude.com/docs/en/code-intelligence.md

Anthropic engineering posts:
- "Writing effective tools for AI agents", 11 September 2025: https://www.anthropic.com/engineering/writing-tools-for-agents
- "Effective context engineering for AI agents", 29 September 2025: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents

Other tools:
- Aider, linting and testing: https://github.com/Aider-AI/aider/blob/main/aider/website/docs/usage/lint-test.md
- SWE-agent, agent-computer interface: https://github.com/SWE-agent/SWE-agent/blob/main/docs/background/aci.md (paper https://arxiv.org/abs/2405.15793, not read: blocked from here)
- PHPStan 2.4.0 release (phar inspected: `src/Internal/AgentDetector.php`, `src/Command/AnalyseCommand.php`): https://github.com/phpstan/phpstan/releases
- Agent detection list PHPStan says it copied: https://github.com/shipfastlabs/agent-detector
- Laravel PAO (version 1.1.6, 19 November 2026): https://github.com/laravel/pao
- Laravel agent detector: https://github.com/laravel/agent-detector
- intelephense 1.18.5: https://www.npmjs.com/package/intelephense

workboy and the owner's config (read in this repository and a read-only copy of the config repo):
- `claude_adapter.py` lines 387 to 416, `profiles/pms.py` lines 311 to 321 and 552 to 582, `pipelines/pms-ticket.toml`, the PMS repo config, `README.md` line 510, `data/run-logs` (runs up to 14 December 2026).
- Config repo `agents/implementer.md`, `settings.json`, `CLAUDE.md` (copy of 11 December 2026).

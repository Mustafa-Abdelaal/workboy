# Claude Code, Codex CLI, OpenCode and other harnesses: results

> **Read this first**
> 1. Keep Claude Code for every Claude model. It is the only program Anthropic allows to use your Claude subscription, and its headless mode reports the most: cost, budget cap and the 5-hour and 7-day limit windows.
> 2. Build the OpenCode adapter next, the one already listed as planned in `adapters.py`. One adapter reaches your ChatGPT plan (OpenAI names OpenCode as allowed), a Copilot plan, OpenCode Go, OpenRouter, and free and local models. It reports cost per step, and on GPT models it scores the same as OpenAI's own Codex CLI.
> 3. Make `AGENTS.md` the shared instruction file and `.agents/skills` the real skills folder, with `.claude/skills` as a link to it. Then Claude Code, Codex, OpenCode, Copilot CLI and Goose all see the same instructions and skills. Skip Gemini CLI (now for paying Google companies only), Aider (no release since February) and Grok Build, the old Cursor agent (other vendors' models cost API price there).

Brief: `../queue/16-harnesses-compared.md`. Researched 17 Dec 2026 by Claude (Opus 5.5) in a cloud scratch machine. Every source line says when it was checked.

## How to read this report

- **Measured** means I ran it or counted it myself on 17 Dec 2026 (marked **[measured]**).
- **Source** means a vendor page, the tool's own code or a third party says it. The link and date are next to it (marked **[doc]** for vendor docs, **[code]** for the tool's source at the named version, **[3rd]** for a third party).
- **Guess** means my own reading, not checked (marked **[guess]**).

Words used below:

- **Harness**: the program that wraps a model with tools (read file, edit, shell), instructions and a loop. Claude Code is a harness; Claude Opus is a model.
- **Headless**: running the harness from a script with no screen, the way workboy runs `claude -p` for each stage.
- **Subagent**: a helper the main agent starts for a side job, with its own context.
- **Hook**: your own script that the harness runs at set moments, such as before a tool call.
- **Skill**: a folder with a `SKILL.md` file of instructions the agent can load when needed. The format is an open standard at agentskills.io.
- **MCP**: Model Context Protocol, the open standard for plugging extra tools into an agent.
- **`AGENTS.md`**: an open standard name for the project instruction file, like `CLAUDE.md` but read by most harnesses.
- **Tokens**: the unit models count text in; about 4 characters of English or code each.
- **Starting context**: how many tokens the harness sends before your own prompt (its system prompt, tool descriptions, skill list, instruction files). You pay for this on every stage.

I did not install any harness. Installing needs your yes, and reading each tool's source code at its latest release answered most questions without running it. Where only running it would tell, I say so.

## 1. Feature table

Versions are the latest stable releases as of 17 Dec 2026. "Plan" means a monthly subscription such as Claude Max or ChatGPT Pro.

| | **Claude Code** | **Codex CLI** | **OpenCode** | **Copilot CLI** (newcomer) | **Gemini CLI** → Antigravity CLI | **Grok Build** (was Cursor's agent) | **Aider** | **Goose** (newcomer) |
|---|---|---|---|---|---|---|---|---|
| Version, licence | 2.1.351, closed | 0.178.0 (15 Dec), open (Apache-2.0) | 2.6.1 (17 Dec), open (MIT) | 1.0.128 (16 Dec), closed | Gemini CLI 0.74.0 (15 Dec), open; `agy` 1.5.32, closed | 2.0.13, closed | 0.86.2 (12 Feb), open, no release since | 1.63.0 (9 Dec), open (Apache-2.0) |
| Headless command | `claude -p`, stream of JSON events | `codex exec --json` | `opencode run --format json` | `copilot -p --output-format json` | `gemini -p -o stream-json`; `agy -p` | `grok -p`, stream of JSON | `aider --message`, plain text only | `goose run --output-format stream-json` |
| Machine-readable result | Very full: cost, tokens per model, refusals, session id | Tokens per turn, no cost | Tokens and cost per step | JSON lines, fields not documented | Tokens per model | Not documented | None; exit code 0 even on failure | Tokens and cost |
| Model per run | `--model`, `--effort`, `--fallback-model` | `-m`, effort via `-c model_reasoning_effort` | `-m provider/model#effort` | `--model`, `--effort` | `-m` | `--model` | `--model` | `--provider`, `--model` |
| Models it can use | Claude only (plan or API key; also Bedrock, Vertex, Foundry) | OpenAI; others only if they speak OpenAI's Responses API | About 75 providers: OpenAI, ChatGPT plan, Copilot plan, Anthropic API, Google, OpenRouter, local | Claude, GPT and Gemini models on one Copilot plan | Gemini only | Grok; others at API price on Premium plan and up | Almost any, through LiteLLM | Almost any |
| Subagents | Yes (Markdown files) | Yes (TOML files) | Yes (Markdown files) | Yes; also reads `.claude/agents` | Yes | Yes | No | Yes; also reads `.claude/agents` |
| Hooks | About 35 events, 5 handler types | 14 events; need a trust step or a "bypass" flag when unattended | TypeScript plugins | 14 events; accepts Claude's event names and reads `.claude/settings.json` | Yes (11 events, shell commands) | Yes | No | Yes, inside plugins, with Claude-style event names |
| Skills folders read | `.claude/skills` only | `.agents/skills` only | `.opencode`, `.claude`, `.agents` | `.github`, `.agents`, `.claude` | `.gemini`, `.agents` | Yes (docs) | No | `.agents`, `.goose`, `.claude` |
| Instruction files read | `CLAUDE.md`; `AGENTS.md` only if no `CLAUDE.md` | `AGENTS.md` (up to 32 KiB) | `AGENTS.md`, else `CLAUDE.md` | `AGENTS.md`, `CLAUDE.md` and `GEMINI.md`, all merged | `GEMINI.md` (other names by setting) | Own rules files | `CONVENTIONS.md` by flag | `AGENTS.md`, `.goosehints` |
| MCP servers | Yes, per-run config file | Yes, in `config.toml` | Yes | Yes, per-run config | Yes | Yes | No | Yes (its "extensions" are MCP) |
| Permissions when unattended | Tool allow and deny lists, `acceptEdits`, prompts answered "no" | Sandbox `read-only` or `workspace-write`; questions auto-refused | Rules per tool and path; questions auto-refused unless `--auto` | Allow and deny lists, optional OS sandbox | Approval modes | `--always-approve` | Edits files without asking | Fully automatic by default |
| Usage-limit signal | Structured event with 5-hour and 7-day use and reset time | Text message only, exit code 1 | Error event | "AI credits" spent; per-run cap flag | Error | Not documented | No | No |
| Budget cap per run | `--max-budget-usd` | No | No | `--max-ai-credits` | No | No | No | `--max-turns` only |
| Starting context | **About 21k to 26k tokens [measured]** with workboy's slim setup | System prompt about 4.5k tokens [code]; about 9.4k for a first request [3rd] | System prompt about 270 tokens [code]; tools not measured | Not found | Not found | 18.5k to 23k tokens reported for Cursor [3rd] | Small [guess] | Not found |
| Use your plan from it | Claude plan (allowed) | ChatGPT plan (allowed) | ChatGPT plan and Copilot plan (both officially allowed) | Copilot plan | Google AI plans moved to `agy`; terms for scripting `agy` unclear | Grok plan | API keys only | API keys only |

Sources for the table are listed per harness in section 2 and in "Sources" at the end.

## 2. Each harness in a few lines

### Claude Code (what workboy uses today)

- **[measured]** `claude --help` on version 2.1.351 shows the flags workboy uses, plus several it doesn't yet use that matter here:
  - `--max-budget-usd` (stop at a dollar amount)
  - `--fallback-model` (switch model when the main one is busy)
  - `--json-schema` (force a structured final answer)
  - `--disable-slash-commands` ("Disable all skills and commands")
  - `--exclude-dynamic-system-prompt-sections` (move machine-specific lines out of the system prompt so caching works across machines)
  - `--bare`, which skips hooks, plugins and `CLAUDE.md` discovery, but "OAuth and keychain are never read". So `--bare` can't use your Claude subscription, and workboy can't use it.
- **[measured]** `claude import` can copy settings in from "another AI coding agent", and `claude agents` manages background agents.
- **[measured]** workboy's run logs (91 stage logs from Claude Code 2.1.346) show each stage starts with 5 to 7 tools and no MCP servers, as intended, but the skill list still names **62 to 64 skills**. With prompts under 60 KB (32 runs), harness overhead before your prompt was: lowest about 20.8k tokens, median about 25.8k tokens. Method: first request's total input tokens minus the prompt's size divided by 4.
- **[doc]** Anthropic: third-party developers may not "route requests through Free, Pro, Max, or Ultra plan credentials on behalf of their users", but this does not stop "an end user from signing in to the unmodified Claude Code binary with their own Claude subscription". ([legal and compliance](https://code.claude.com/docs/en/legal-and-compliance), checked 17 Dec 2026)
- **[doc]** `claude -p` run with your Claude login still counts against your plan limits (support article updated 30 Oct 2026, entry for 15 Jun 2026). ([Use the Claude Agent SDK with your Claude plan](https://support.claude.com/en/articles/15036540), checked 17 Dec 2026)
- **[doc]** New since 7 Oct 2026: Max ($100 a month of API credit), Ultra ($200) and Team ($20 per Standard seat, $100 per Premium seat, pooled and capped at $500) plans include monthly API credit. It covers `claude -p` "when you run them yourself with an API key" from your linked Console organization. It does not roll over. ([Monthly API credits](https://support.claude.com/en/articles/17154008-monthly-api-credits-for-max-ultra-and-team-plans), page says "updated over a month ago", checked 17 Dec 2026)

### Codex CLI (OpenAI)

- **[code]** `codex exec --json` prints events: thread started, turn started, items (messages, commands, file changes), turn completed with token counts (input, cached, cache-write, output, reasoning), turn failed, error. It prints **no cost** and **no limit windows**. A usage-limit hit is a plain text message such as "You've hit your usage limit…" and exit code 1, so a caller has to match the words. (codex-rs/exec at tag rust-v0.178.0, checked 17 Dec 2026)
- **[code]** Things that would trip a workboy run:
  - It waits forever if stdin is a pipe that is never closed.
  - It refuses to start outside a git repo unless you pass `--skip-git-repo-check`. workboy's worktrees are git repos, so this is fine.
  - Approval questions are refused automatically.
  - Hooks you haven't approved in the interactive screen don't run unattended unless you pass `--dangerously-bypass-hook-trust`.
- **[doc]** Reads `AGENTS.md` up to 32 KiB, skills from `.agents/skills`. It does not read `CLAUDE.md`. ([AGENTS.md docs](https://learn.chatgpt.com/docs/agent-configuration/agents-md), [skills](https://learn.chatgpt.com/docs/build-skills), checked 17 Dec 2026)
- **[doc]** For scripts, OpenAI says an API key is the right way. Copying a ChatGPT login file to a runner is allowed, but "Do not share the same file across concurrent jobs or multiple machines". So parallel workboy stages on one ChatGPT login would need care. ([CI/CD auth](https://learn.chatgpt.com/docs/auth/ci-cd-auth), checked 17 Dec 2026)
- **[code]** Other vendors' models work only if their server speaks OpenAI's "Responses API", so Codex is effectively OpenAI-only.

### OpenCode

- **[code]** Version 2 (a rewrite) is current: npm package `@opencode/cli` 2.6.1, published 17 Dec 2026. `opencode run --format json` prints one JSON object per line. Each step's end carries `cost` and `tokens` (input, output, reasoning, cache read and write). Errors and retries have their own events. (anomalyco/opencode at v2.6.1, checked 17 Dec 2026)
- **[code]** Things that would trip a workboy run:
  - Without `--auto`, any permission question is refused. With `--auto`, everything not explicitly denied is allowed. So pass explicit rules.
  - Default permissions allow everything except reading `.env` files.
  - Config can be passed inline in the `OPENCODE_CONFIG_CONTENT` environment variable, so each stage can get its own rules without touching files.
  - `run` reuses a shared background service if one is running, and that service does not inherit your shell's environment. Use `--standalone`. This matches the note in `data/commands.md` that "the OpenCode window must be closed" for runs.
  - It waits with no time limit on background jobs (`background_wait` events), so workboy needs a stall timeout.
- **[doc]** Reads `AGENTS.md`, falling back to `CLAUDE.md`; skills from `.opencode`, `.claude` and `.agents`. ([instructions](https://opencode.ai/docs/instructions), [skills](https://opencode.ai/docs/skills), checked 17 Dec 2026)
- **[doc]** Sign-ins: ChatGPT Plus or Pro ("Usage counts against your plan"), GitHub Copilot, a Google AI Ultra "pilot", plus API keys and local models. ([providers](https://opencode.ai/docs/providers), checked 17 Dec 2026)
  - OpenCode's own paid models: Go $10 a month, Go Plus $40. ([console](https://opencode.ai/docs/console), checked 17 Dec 2026)
- **[doc]** It also has a "Claude Agent" provider that runs your local Claude Code underneath. With it, Claude Code's own settings, `CLAUDE.md`, hooks, skills and MCP servers "are not loaded". **[guess]** Anthropic has not said whether this is allowed. It adds nothing over calling Claude Code directly, so workboy should not use it. ([claude-agent](https://opencode.ai/docs/claude-agent), checked 17 Dec 2026)
- **[code]** History you should know: OpenCode used to ship plugins that reused Claude Pro/Max logins. After Anthropic blocked that in January 2026, OpenCode removed them; its docs say "Anthropic explicitly prohibits this… no longer the case as of 1.3.0" (commit dated 19 Mar 2026). ([The Register, 20 Feb 2026](https://www.theregister.com/2026/02/20/anthropic_clarifies_ban_third_party_claude_access), [VentureBeat, 9 Jan 2026](https://venturebeat.com/technology/anthropic-cracks-down-on-unauthorized-claude-usage-by-third-party-harnesses))
- **[code]** Starting context: the version 2 base system prompt is 1,093 bytes (about 270 tokens). Tool descriptions are built in code and I could not total them without running it. Version 1 was about 6k tokens for prompt plus tools.
- **[code]** Releases come several times a week with renamed flags (2.2 to 2.6 in under two months). Pin the version.

### GitHub Copilot CLI (strongest newcomer)

- **[doc]** `copilot -p` with `--output-format json` (one JSON object per line; the fields aren't documented), `--model`, `--effort`, `--resume`, `--allow-all`, `--deny-tool`, `--additional-mcp-config`, and a per-run spending cap `--max-ai-credits`. Unanswered approvals are refused, never left hanging. ([programmatic reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-programmatic-reference), checked 17 Dec 2026)
- **[doc]** It reads the most other formats of any harness:
  - Instruction files: `AGENTS.md`, `CLAUDE.md` and `GEMINI.md`.
  - Skills from `.agents/skills` and `.claude/skills`, and agents from `.claude/agents`.
  - Hooks under Claude's event names, from `.claude/settings.json`.
- **[doc]** Billing since 1 Jun 2026 is in "AI credits" (1 credit = $0.01): Pro $10 gives 1,500 a month, Pro+ $39 gives 7,000, Max $100 gives 20,000. Credits are spent per token at each model's price. Models include Claude Opus 5.5 and Sonnet 5.5, GPT-6.x and Gemini. (GitHub docs, checked 17 Dec 2026)
- **[guess]** Interesting as a second way to reach Claude models outside your Claude limit, but credits are priced per token like the API, so it is not cheaper than an API key at volume. Closed source, and the JSON format is undocumented, so an adapter would be built by trial.

### Gemini CLI and Antigravity CLI (Google)

- **[code]** Gemini CLI 0.74.0's own README now says "Enterprise Code Assist only… Free individual access and Google AI Pro / Ultra (Google One) moved to Antigravity CLI on June 18, 2026" and "Not optimized for Gemini 4+". (google-gemini/gemini-cli README at v0.74.0, checked 17 Dec 2026; [Google blog, 19 May 2026](https://developers.googleblog.com/en/an-important-update-transitioning-gemini-cli-to-antigravity-cli/))
- **[code]** Its terms say using its sign-in from other tools (they name OpenClaw, Claude Code, OpenCode) "may be grounds for suspension or termination of your account". (docs/resources/tos-privacy.md at v0.74.0)
- **[doc]** The successor, `agy`, is closed source and has a headless mode. Whether a program like workboy may call `agy -p` on a personal Google plan is unanswered. Two forum threads ask; no Google staff reply. ([forum thread](https://discuss.ai.google.dev/t/is-a-local-single-user-orchestrator-allowed-to-invoke-the-official-agy-p-cli/179013), checked 17 Dec 2026)
- **[guess]** Leave Google for later, through OpenCode with an API key if brief 12 finds a Gemini model worth it.

### Grok Build (Cursor's agent, renamed)

- **[doc]** Cursor became Grok Build on 30 Nov 2026. Its post says "Command-line and API automations that call `agent` will keep working as written". ([forum announcement](https://forum.cursor.com/raw/179623), checked 17 Dec 2026)
- **[doc]** The CLI is now `grok` 2.0.13. Other vendors' models need the Premium plan or above and are charged "at API list price". Exit codes and the limit signal aren't documented. ([Grok Build docs](https://docs.grok.com/build/cli/headless-scripting), [pricing](https://docs.grok.com/build/agents-window/models-and-pricing), checked 17 Dec 2026)
- **[3rd]** Users measured 18.5k to 23k tokens before the first word on Cursor (forum posts 25 Feb and 28 Aug 2026). ([post 1](https://forum.cursor.com/t/initial-token-count-too-high-18-5k-for-a-new-conversation/152935), [post 2](https://forum.cursor.com/t/23-000-tokens-on-hello/169800))
- Flags and format names have changed twice this year. Not worth an adapter now.

### Aider

- **[code]** Last release 0.86.2 on 12 Feb 2026, last commit 22 May 2026. Plain text output, exit code 0 even when it fails, no MCP, hooks, skills or subscription sign-in. (Aider-AI/aider, [PyPI](https://pypi.org/pypi/aider-chat/json), checked 17 Dec 2026)
- Not suitable for unattended stages.

### Goose and the rest

- **[code]** Goose 1.63.0 (9 Dec 2026, Apache-2.0) belongs to the Linux Foundation's Agentic AI Foundation. Its JSON output includes `cost_usd`, it reads `AGENTS.md`, `.agents/skills` and `.claude/skills` and agents from `.claude/agents`, its plugin hooks use Claude-style event names, and it runs fully automatic by default. (aaif-goose/goose at v1.63.0)
  - A fine second choice, but it reaches no subscription that OpenCode doesn't.
- **[code]** Others checked briefly:
  - Kimi CLI is archived (replaced by Kimi Code).
  - Kilo CLI is a fork of OpenCode.
  - Qwen Code is a fork of Gemini CLI.
  - Crush 1.0 uses a source-available licence (FSL), not open source.
  - pi moved to a new owner (earendil-works).
  - None beats OpenCode for workboy.

## 3. What carries over between harnesses (question 2)

### The standards

- **[doc]** `AGENTS.md`, MCP and Goose are founding projects of the Agentic AI Foundation under the Linux Foundation (since 9 Dec 2025). The Agent Skills format joined the same foundation; its governance was adopted 4 Nov 2026, and its site lists 46 tools that read it, including Claude Code, Codex, OpenCode, Copilot, Gemini CLI, Cursor and Goose. ([agentskills.io](https://agentskills.io), [Anthropic changelog](https://claude.com/changelog/agent-skills-agentic-ai-foundation), checked 17 Dec 2026)
- **[code]** Latest MCP spec version: 2026-07-28. (modelcontextprotocol repo, checked 17 Dec 2026)

### What I simulated

**[measured]** I wrote down each harness's documented loading rules and ran them over three test folder layouts (`portability.py` in the attached prototype):

| Layout | Claude Code | Codex | OpenCode | Copilot | Gemini CLI |
|---|---|---|---|---|---|
| a. `AGENTS.md` + `CLAUDE.md` containing `@AGENTS.md` + skills in `.agents/skills` with `.claude/skills` linked to it | CLAUDE.md (which pulls in AGENTS.md), all skills | AGENTS.md, all skills | AGENTS.md, all skills | both files, all skills | no instruction file, all skills |
| b. Same, but no link | all instructions, **0 skills** | all | all | all | skills only |
| c. `AGENTS.md` only + linked skills folder | AGENTS.md, all skills | all | all | all | skills only |

So:

- **Instruction file**: put the content in `AGENTS.md`. Either keep a one-line `CLAUDE.md` that says `@AGENTS.md`, or drop `CLAUDE.md`, since Claude Code reads `AGENTS.md` when there is no `CLAUDE.md` (version 2.1.277 and later).
- **Skills**: the shared folder is `.agents/skills`. Claude Code never reads it, so a `.claude/skills` link is needed.
  - workboy's own way of passing skills, "read and follow skill X: path" in the prompt, already works in every harness, because any harness can read a file. `find_skill` already looks in both folders.
- **Skill content**: the file format carries over, but Claude-only frontmatter fields (such as `allowed-tools` with Claude tool names, or model hints) are ignored or read differently elsewhere. Tool names inside the instructions ("use the Edit tool") differ by harness. **[guess]** Skills written as plain steps travel best.
- **MCP servers**: every harness except Aider supports MCP, but each wants its own config file format (`.mcp.json`, `config.toml`, OpenCode's JSON, Copilot's JSON). workboy runs stages with **no** MCP servers (`--strict-mcp-config`), so nothing needs carrying today. If that changes, generate each harness's file from one list.
- **Hooks, permissions and subagent files do not carry over**, apart from Copilot reading Claude's. workboy disables hooks in stages anyway (`disableAllHooks`), so only permissions need translating. That is part of the adapter (section 5).

## 4. Other vendors' models, quality and terms (question 3)

### Does the harness change quality?

- **[3rd]** AgentField ran 13 harnesses on one model (DeepSeek V4.1 Flash), 87 tasks, 3 tries each. Codex, OpenCode and Claude Code all scored **74.7%**; the spread was 64.8% to 82%, and the confidence ranges of most overlap. AgentField sells the harness that came first, so read its top spot with care. ([Terminal-Bench 2.1 results](https://agentfield.ai/benchmarks/terminal-bench-2-1), 25 Nov 2026, checked 17 Dec 2026)
- **[3rd]** Efrain Garay ran 7 harnesses on MiniMax-M3 over 39 tasks: mini-swe-agent 74%, Codex 67%, OpenCode 64%, Claude Code 59%. "No difference survives" a standard correction for many comparisons. OpenCode was the cheapest ($4.13 for 40 runs, half of Codex) and fastest (6.4 minutes median per task). ([blog](https://efraingaray.com/en/blog/arneses-agentes-minimax-terminal-bench/), 25 Oct 2026, checked 17 Dec 2026)
- **[3rd]** Benchgen ran 7 harnesses on 10 models. For OpenAI's GPT-5.6 models, Codex and OpenCode were within 1.2 points of each other (Sol 69.8 vs 71.0, Terra 66.8 vs 67.0, Luna 67.3 vs 66.9). The top five harnesses were within 1 point overall, but "choosing the harness moves the score about as much as choosing among the top eight models". ([leaderboard](https://benchgen.com/blog/harness-benchmark-leaderboard-2026), 11 Dec 2026, checked 17 Dec 2026)
- **Gap**: I found no public test of Claude models in a non-Claude harness. It doesn't matter for workboy, because Claude stays in Claude Code.
- **[guess]** Summary: the big three harnesses tie on average, but a given model can do several points better in one harness. Test on your own tasks before trusting either (brief 43).

### Is it allowed?

| Plan | Use it from another harness? | Source |
|---|---|---|
| Claude Pro, Max, Ultra | **Only through the Claude Code program itself.** No other program may use the login. API credit included with Max/Ultra/Team can be used by any program through an API key. | [Anthropic legal](https://code.claude.com/docs/en/legal-and-compliance); [API credits](https://support.claude.com/en/articles/17154008-monthly-api-credits-for-max-ultra-and-team-plans); checked 17 Dec 2026 |
| ChatGPT Plus, Pro | **Yes.** OpenAI's help page lists OpenCode among apps that can use your plan; usage counts toward your plan limits. Codex docs prefer an API key for automation and warn against one login shared by parallel jobs. | [help.openai.com 20001542](https://help.openai.com/en/articles/20001542-using-your-chatgpt-plan-in-other-apps-and-sites), [Codex CI auth](https://learn.chatgpt.com/docs/auth/ci-cd-auth); checked 17 Dec 2026 |
| GitHub Copilot | **Yes.** GitHub officially supports OpenCode since 16 Jan 2026. | [GitHub changelog](https://github.blog/changelog/2026-01-16-github-copilot-now-supports-opencode/), checked 17 Dec 2026 |
| Google AI Pro, Ultra | **Not through Gemini CLI's login** (risk of suspension). OpenCode offers an Ultra "pilot"; scripting `agy` is unclear. API key is allowed. | Gemini CLI tos-privacy.md at v0.74.0; [opencode providers](https://opencode.ai/docs/providers); checked 17 Dec 2026 |
| Grok | Third-party models cost API price on Premium and up. The terms (3 Sep 2026) say nothing about CLI automation. | [Grok Build pricing](https://docs.grok.com/build/agents-window/models-and-pricing), checked 17 Dec 2026 |

**[guess]** None of this is legal advice. The terms say "in other apps" and don't separately discuss a personal script launching the app. A single person running OpenCode on their own machine with their own ChatGPT login is exactly the case OpenAI's page describes.

## 5. What workboy needs so a stage can run on any harness (question 4)

workboy already has the right shape: `adapters.py` defines `run(spec) -> dict`, with "fake" and "claude" available and "opencode" planned. The Claude adapter does six things that each new harness must also do:

1. **Build the command line** from a neutral spec: model, effort, permission preset, resume id, extra folders, budget.
2. **Read the event stream** into one result shape: final text, session id, model, cost, error, limit hit, tokens.
3. **Spot a usage limit** so the scheduler can wait instead of failing. Codex only gives text, so match the words.
4. **Price the run**. OpenCode and Goose report cost. For Codex, cost has to come from tokens times a price table, so `models.toml` needs prices for non-Claude models.
5. **Map permissions**. workboy has two presets in practice: a worker that may edit, and a read-only reviewer. Each harness expresses those differently (tool lists, sandbox modes, permission rules).
6. **Resume** a session by id, keeping the existing "don't resume after 50 minutes idle" rule, since caches expire in every harness.

Plus three things the Claude adapter doesn't need today but others do:

7. **A stall timeout**. OpenCode can wait forever on a background job, and Codex on an open stdin. Always close stdin and kill a run that makes no progress.
8. **A version check** at start. OpenCode renames flags often, so refuse to run on an untested version.
9. **Clean config**. Pass settings for each run (OpenCode's `OPENCODE_CONFIG_CONTENT`, Codex's `--ignore-user-config`) so a stage never picks up your personal settings, the same idea as the Claude adapter's slim settings.

**[measured]** To check this is realistic, I wrote a small prototype in the scratch machine (attached as `proto/`, not added to workboy):

- `harness.py` builds the command line and parses output for Claude Code, Codex, OpenCode and Gemini CLI.
  - All four parsers return the same result shape.
  - Permission presets are mapped per harness. For OpenCode: deny `.env` reads, subagents and web fetch; the reviewer preset also denies edits and any shell command except `git diff` and `git log`.
- Tests: 7 tests pass on sample streams built from each tool's own event types.
- The Claude parser gives the same session id, cost and error as workboy's own `parse_stream` on **91 of 91** real stage logs.
- Not tested: the other three against real runs, because that needs installing them (your yes) and signing in.

**[guess]** Effort to add OpenCode to workboy: one adapter file of about 200 to 300 lines, a price table extension, and a few trial runs on a throwaway branch to learn the real event stream of the pinned version.

## 6. Recommendation: what to support first

1. **Keep Claude Code as the only harness for Claude models.** It is the only allowed use of your Claude plan, and its headless mode is the most complete. Two cheap improvements to test (brief 22/24 territory):
   - Try `--disable-slash-commands` on stages. workboy passes skills by path, so the 62 to 64 listed skills are dead weight. **[guess]** It might cut a few thousand of the ~21k starting tokens. Measure it first, since it may also hide skills a stage needs.
   - Consider `--fallback-model` so a busy model doesn't fail a stage.
2. **Build the OpenCode adapter second** (already planned). Reasons:
   - It reaches the most plans that allow it: ChatGPT, Copilot and OpenCode Go.
   - It reaches free and local models, which `offload` already uses.
   - It reports cost per step.
   - It scores the same as Codex on GPT models.
   - Its permission rules can express workboy's two presets.

   Conditions:
   - Pin the version.
   - Always use `--standalone`.
   - Pass permission rules inline and never use `--auto` alone.
   - Add a stall timeout.
   - Don't use its "claude-agent" provider.
3. **Consider Codex CLI third**, only if briefs 11 and 43 show OpenAI's newest model (GPT-6.3 Astra, Codex's default since 15 Dec) clearly does better in Codex than in OpenCode on your own tasks.
4. **Don't build adapters now** for Gemini CLI, Aider, Grok Build, Copilot CLI or Goose. Copilot CLI is the one to revisit if you take a Copilot plan for extra Claude capacity (brief 17).
5. **Change the repo layout once:** `AGENTS.md` as the shared instruction file, skills in `.agents/skills`, and `.claude/skills` as a link. Do this in claude-config and the shared skills repo too, so every harness sees the same skills (brief 51 and 60).

## What to do next

1. Decide whether to allow installing OpenCode 2.6.1 on your machine (free and open source, from npm). Then do one read-only trial stage on a throwaway worktree with your ChatGPT login, and save its JSON stream as the adapter's test sample.
2. Write `opencode_adapter.py` against that sample, starting from the attached prototype's `build("opencode", …)` and `parse_opencode`.
3. Add prices for the non-Claude models you plan to use to `models.toml`, so the cost meter works when a harness reports only tokens.
4. Measure `--disable-slash-commands` on one Claude stage and compare its first-request tokens with today's ~21k to 26k.
5. Move skills to `.agents/skills` with a `.claude/skills` link, and keep `CLAUDE.md` as a pointer to `AGENTS.md`.

## What I couldn't find out

- **Real starting context** for Codex, OpenCode 2.x, Copilot CLI and `agy`, measured the same way as Claude Code. That needs each one installed and run once.
- **OpenCode 2.x tool-description size**, which is built in code and only visible in a live request.
- **Copilot CLI's JSON fields**: not documented, and the program is closed source.
- **Grok Build's** exit codes, limit signal and JSON fields: not documented.
- **Whether Google allows** a personal script to call `agy -p` on a Google AI plan: unanswered on Google's forum.
- **Whether Anthropic allows** OpenCode's "claude-agent" provider: Anthropic hasn't said.
- **Claude models in non-Claude harnesses**: no public benchmark found.
- Several vendor pages (Cursor's old docs, Amp, Factory, Warp) wouldn't load for me; I relied on the tools' own code and changelogs instead.

## Which other briefs should know

- **11 (OpenAI models and Codex)**: ChatGPT plans are officially usable from OpenCode; GPT scores tie between Codex and OpenCode; Codex reports no cost or limit windows.
- **13 and 14 (cheap and free models)**: OpenCode is the one harness that reaches nearly all of them, with cost reported.
- **17 (which subscriptions)**: Max, Ultra and Team now include $100 to $200 a month of API credit usable by any program; Copilot's AI-credit amounts; Claude plans can't be used outside Claude Code.
- **22 and 24 (context and workboy cost)**: each Claude stage starts with about 21k to 26k tokens, including a list of 62 to 64 skills; `--disable-slash-commands` is worth measuring; `--bare` is unusable with a subscription.
- **32 (existing tools vs workboy)**: Copilot CLI and Goose already read Claude-format agents and skills and accept Claude-style hook event names.
- **43 (testing models on my own code)**: harness choice moves scores several points per model, so test model and harness together.
- **51 and 60 (skills and new-machine setup)**: use `.agents/skills` with a `.claude/skills` link.
- **61 and 62 (guardrails and privacy)**: OpenCode allows almost everything by default and Codex hooks need a "bypass trust" flag when unattended; free models in OpenCode send code to outside servers.
- **90 (routing rulebook)**: route Claude models to Claude Code, everything else to OpenCode.

## Sources

All checked 17 Dec 2026 unless marked.

- Claude Code: `claude --help` on 2.1.351 (run in the scratch machine); [legal and compliance](https://code.claude.com/docs/en/legal-and-compliance); [Agent SDK with your plan](https://support.claude.com/en/articles/15036540) (updated 30 Oct 2026); [monthly API credits](https://support.claude.com/en/articles/17154008-monthly-api-credits-for-max-ultra-and-team-plans).
- Codex CLI: source at tag `rust-v0.178.0` ([release](https://github.com/openai/codex/releases/tag/rust-v0.178.0), 15 Dec 2026); [non-interactive mode](https://learn.chatgpt.com/docs/non-interactive-mode); [CI/CD auth](https://learn.chatgpt.com/docs/auth/ci-cd-auth); [hooks](https://learn.chatgpt.com/docs/hooks); [AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md); [what Codex sends](https://0xkato.xyz/what-codex-actually-sends-to-the-model/) (third party, version 0.145.0).
- OpenCode: source at v2.6.1 and v1.19.6 (anomalyco/opencode); [CLI](https://opencode.ai/docs/cli); [permissions](https://opencode.ai/docs/permissions); [providers](https://opencode.ai/docs/providers); [claude-agent](https://opencode.ai/docs/claude-agent); [console and Go](https://opencode.ai/docs/console); [troubleshooting](https://opencode.ai/docs/troubleshooting).
- Copilot CLI: [programmatic reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-programmatic-reference); github/docs repo (CLI reference, hooks, billing pages, as of 16 Dec 2026); github/copilot-cli changelog (1.0.128, 16 Dec 2026); [Copilot supports OpenCode](https://github.blog/changelog/2026-01-16-github-copilot-now-supports-opencode/).
- Gemini and Antigravity: google-gemini/gemini-cli README and docs at v0.74.0; [Google developers blog](https://developers.googleblog.com/en/an-important-update-transitioning-gemini-cli-to-antigravity-cli/) (19 May 2026); [Code Assist deprecation](https://developers.google.com/gemini-code-assist/docs/deprecations/code-assist-individuals); [Antigravity CLI](https://antigravity.google/product/antigravity-cli); [forum question on agy -p](https://discuss.ai.google.dev/t/is-a-local-single-user-orchestrator-allowed-to-invoke-the-official-agy-p-cli/179013).
- Grok Build: [rename announcement](https://forum.cursor.com/raw/179623); [headless scripting](https://docs.grok.com/build/cli/headless-scripting); [models and pricing](https://docs.grok.com/build/agents-window/models-and-pricing); [changelog](https://grok.com/product/build/changelog).
- Aider: [PyPI](https://pypi.org/pypi/aider-chat/json); [scripting docs](https://aider.chat/docs/scripting.html).
- Goose: aaif-goose/goose at v1.63.0.
- Standards: [agentskills.io](https://agentskills.io); agentsmd/agents.md repo; modelcontextprotocol repo (spec 2026-07-28).
- Terms history: [VentureBeat](https://venturebeat.com/technology/anthropic-cracks-down-on-unauthorized-claude-usage-by-third-party-harnesses) (9 Jan 2026); [The Register](https://www.theregister.com/2026/02/20/anthropic_clarifies_ban_third_party_claude_access) (20 Feb 2026); [OpenAI: ChatGPT plan in other apps](https://help.openai.com/en/articles/20001542-using-your-chatgpt-plan-in-other-apps-and-sites).
- Benchmarks: [AgentField](https://agentfield.ai/benchmarks/terminal-bench-2-1) (25 Nov 2026); [Efrain Garay](https://efraingaray.com/en/blog/arneses-agentes-minimax-terminal-bench/) (25 Oct 2026); [Benchgen](https://benchgen.com/blog/harness-benchmark-leaderboard-2026) (11 Dec 2026).

# 21. Fresh session, long session or fork: the break-even

Status: done (17 Dec 2026). Brief: `data/research/queue/21-caching-and-session-shape.md`.

> **Read this first**
> 1. Fresh sessions are not the problem, and one long session would cost more: in the saved runs, continuing the previous step's session was cheaper in only 24 of 49 step pairs and $7.64 dearer overall.
> 2. The real waste is prompt order: the shared material (PR text, change map, diff) sits in the user message after the step's own instructions, so every step writes it to the cache again. Put it in an identical system-prompt file, or fork each step from one base session, and later steps read it at a tenth (Haiku) or a fortieth (Sonnet, Opus) of the write price.
> 3. Rule: same model, same tool list and within the cache's life (1 hour on the subscription) → fork or share the system file; continue a session only when the next step's request count × the leftover tokens it would drag along is under 19× (Haiku) or 39× (Sonnet, Opus) the shared context; otherwise start fresh.

How to read the tags: **[measured]** I counted it myself from the saved run logs or a scratch test. **[source]** a page says so, with link; every page was checked on 17 Dec 2026, and none of them shows its own date. **[guess]** my reasoning, not checked.

Words used below:
- **Token**: the unit the API bills in, roughly 3–4 characters of English or code.
- **Prompt cache**: the API keeps the start of a request (the *prefix*) for a while. A later request that starts with exactly the same bytes *reads* it cheaply instead of paying full price.
- **Cache write**: the first time a prefix is sent it is stored, which costs more than a plain input token.
- **Breakpoint**: a marker in the request saying "cache everything up to here". Lookups happen only at breakpoints.
- **TTL** (time to live): how long a cache entry lasts without being read.
- **Step / call**: one `claude -p` run started by workboy.
- **Fork**: starting a new session that copies an earlier session's history (`claude -p --resume <id> --fork-session`), so it begins with that history already cached.

## 1. How prompt caching works today

All [source], [Prompt caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching) and [Pricing](https://platform.claude.com/docs/en/about-claude/pricing) unless marked.

- **Lifetime.** 5 minutes by default, or 1 hour if asked for. Every read resets the clock at no charge.
- **Price, as a multiple of the normal input price.** Write: 1.25× for 5 minutes, 2× for 1 hour. Read: 0.1× on Haiku 5.5; 0.05× on Opus 5.5 and Sonnet 5.5; 0.025× on Fable 5.2.
- **Prices per million tokens (USD), list price:**

  | Model | Input | Write 5 min | Write 1 h | Read | Output |
  |---|---|---|---|---|---|
  | Haiku 5.5, prompt ≤100k tokens | 0.10 | 0.125 | 0.20 | 0.01 | 0.50 |
  | Haiku 5.5, prompt >100k tokens | 0.50 | 0.625 | 1.00 | 0.05 | 2.50 |
  | Sonnet 5.5 | 2 | 2.50 | 4 | 0.10 | 10 |
  | Opus 5.5 | 4 | 5 | 8 | 0.20 | 20 |
  | Fable 5.2 | 8 | 10 | 16 | 0.20 | 40 |

  The Haiku >100k row applies to the whole request, cache reads and writes included, when the request is over 100k tokens.
- **Smallest cacheable piece:** 512 tokens on the 5.5 models.
- **Order:** tools → system prompt → messages. A change anywhere invalidates that part and everything after it.
- **Exact match only.** One changed byte before a breakpoint means a miss from that point.
- **Lookback:** at each breakpoint the API also checks up to 20 earlier blocks, but "can only find entries that earlier requests already wrote".
- **Parallel requests:** "a cache entry only becomes available after the first response starts". Siblings fired at the same moment all write.
- **Sharing:** cache is per organisation (and per workspace on the Claude API), never across companies.
- **What breaks it in Claude Code** ([How Claude Code uses prompt caching](https://code.claude.com/docs/en/prompt-caching)): a different model (each model has its own cache); fast mode; a changed tool or MCP list; a changed system prompt. A different effort level does *not* break it on the 5.5 models. The cache is "effectively scoped to one machine and directory", and sequential sessions share the prefix "only when the git status snapshot taken at startup matches".
- **TTL in Claude Code** (same page): on a Claude subscription within plan usage, the main conversation, `-p` runs included, gets 1 hour. On usage credits, an API key or a cloud provider it gets 5 minutes. Subagents, forks made by the Agent tool and compaction get 5 minutes unless set otherwise. Controls: `CLAUDE_CODE_PROMPT_CACHE_TTL`, `CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL` (v2.1.242+), `ENABLE_PROMPT_CACHING_1H=1`, `FORCE_PROMPT_CACHING_5M=1`.
- **Useful CLI flags** ([CLI reference](https://code.claude.com/docs/en/cli-reference)): `--fork-session` (with `--resume`), `--append-system-prompt-file`, `--system-prompt-file` with a `__SYSTEM_PROMPT_DYNAMIC_BOUNDARY__` line (v2.1.275+; the part before it gets its own breakpoint), `--system-prompt-snapshot`, `--exclude-dynamic-system-prompt-sections`, `--input-format stream-json`.
- **The attribution header** ([env vars](https://code.claude.com/docs/en/env-vars)): the first system block carries the client version and a prompt fingerprint, but "caching on a direct connection to the Anthropic API is unaffected either way."

**Measured** in the run logs: every cache write in all 104 calls was a 1-hour write; there were no 5-minute writes. So the runs were on the subscription's 1-hour cache. workboy's own rule (`COLD_RESUME_S = 50 min`: past 50 idle minutes, start fresh rather than resume) fits that.

## 2. When is one long session cheaper than N fresh ones?

### What a Claude Code request looks like [measured]

I ran Claude Code 2.1.346 headless, with workboy's flags, against a local fake API that logs every request (no real API, no account). Each request is laid out like this (`*` = cache breakpoint):

1. Tools (about 14 tool definitions)
2. System: identity line `*`, main system prompt plus any `--append-system-prompt` text `*`
3. Message 1, user: CLAUDE.md reminder, attribution reminder, **then the step's prompt from stdin**
4. Message 2, system: environment (folder, git status, platform, date) `*`

So the prompt workboy sends on stdin sits in one block with no breakpoint of its own. The next breakpoint comes after the environment block. A second step can only reuse that block if its prompt and environment are byte-identical, which never happens. Everything after the system prompt is written fresh by every step.

### The formula [my derivation]

For step *k* of a chain, call:
- **S** = shared tokens every step needs (PR text, change map, diff, common rules)
- **B** = this step's own instructions
- **D** = leftovers a continued session would drag along: earlier steps' tool results, file reads and answers
- **n** = number of API requests this step makes (each tool use is one more request)
- **w**, **r** = write and read price per token

Each request in a step re-sends everything before it, so:

- **Fresh:** first request writes S + B; the other n − 1 requests read it. Cost ≈ (S+B)·w + (n−1)(S+B)·r
- **Continue the long session:** first request reads S + D, writes B; the others read S + D + B. Cost ≈ (S+D)·r + B·w + (n−1)(S+D+B)·r
- **Fork from a base that holds S:** first request reads S, writes B; the others read S + B. Cost ≈ S·r + B·w + (n−1)(S+B)·r

The step's own growth (its tool results, its answer) is the same in all three and drops out.

- Fresh − Continue = **S·(w − r) − n·r·D**. So continuing is cheaper only when **n·D < S·(w − r)/r**.
- Fresh − Fork = **S·(w − r)**. A fork always wins over fresh.
- Continue − Fork = **n·r·D**. A fork always wins over continuing, by exactly the leftovers.

The (w − r)/r factor:

| | Haiku 5.5 | Sonnet 5.5, Opus 5.5 |
|---|---|---|
| 1-hour cache (w = 2×, read 0.1× or 0.05×) | 19 | 39 |
| 5-minute cache (w = 1.25×) | 11.5 | 24 |

A fork needs one base session to write S once. In a chain the first step can be that base.

### Worked examples [my arithmetic, list prices]

**A. Five Sonnet review steps, shared S = 60k tokens, B = 3k each, 1-hour cache.**
- Fresh: each step writes 63k → 5 × 63k × $4/M = **$1.26**
- Fork: base writes 60k ($0.24), each step reads 60k (5 × $0.006) and writes 3k (5 × $0.012) → **$0.33**, a 74% cut on that part.
- Continue: worth it at step 2 only if n·D < 39 × 60k = 2.3M. A step with 15 requests passes if step 1 left under 156k of leftovers. A step with 40 requests passes under 58k.

**B. Haiku step with a 120k-token diff.** The prompt goes over 100k, so every token in it costs 5×. Writing 120k at $1/M is $0.12; reading it is $0.006. If two Haiku steps share the diff, the second should read it, not write it.

**C. Real case, a deep check split into two Opus halves [measured].** The two prompts were sent 4 minutes apart and share an identical first 776k bytes (91% of the text). The second half still wrote about 407k tokens to the cache, because the shared text and the step text are in one block with no breakpoint between them. At $8/M write against $0.20/M read, that is about **$3 lost on one call.**

### Checked against the saved runs [measured]

I took every consecutive pair of steps on the same model in the saved runs (49 pairs) and priced both shapes with the formula, using each step's real request count and real token sizes.
- Continuing was cheaper in 24 pairs, fresh in 25.
- Summed: fresh $26.21, continue $33.85.
- Continuing loses on long Opus build steps. They carry many requests and huge leftovers (file reads, test output) that every later request would re-read.

So workboy's belief is half right. Fresh beats continue on the expensive steps. But fresh is not the cheapest shape: forking, or sharing the system file, beats both.

## 3. Can separate headless runs share a cached prefix?

Yes, within limits.

**[source]** Separate requests share a cache entry when all of these hold: same organisation and workspace, same model, identical bytes up to a breakpoint, inside the TTL. For parallel runs, the earlier request's response must also have started.

**[measured, fake API]** The structure is what Claude Code really sends. Hit or miss follows the documented rules, simulated by my fake server, not by Anthropic's.

| Test | Result |
|---|---|
| E1. Two fresh runs, different prompts | Second run reads only tools + system (~4k tokens) |
| E2. Same 31k-token context put in the stdin prompt | Second run writes it all again |
| E3. Same context passed with `--append-system-prompt-file`, step text on stdin | Second run **reads** it (35k read, 3.7k written) |
| E4. One base session, then `--resume <base> --fork-session` per step | Each fork **reads** the whole base (39k read, 39 written) |
| E5. Fork with a different `--tools` list, or a different model | Full miss |
| E5b. Fork with a different effort, or `--exclude-dynamic-system-prompt-sections` | Still a hit (auto memory is off in workboy, so nothing moves) |
| E6. `--system-prompt-file` with the boundary marker **on its own line** | Static part gets its own breakpoint; second run reads it (39.6k read). With the marker at the end of a text line, no split happened and the run missed. |
| E7. One session, three turns via `--input-format stream-json` | Works (writes 44 tokens per turn, reads the rest) **only if each turn is sent after the previous result.** Turns queued up front were merged into one user message and one request. |

**[measured, real logs]** Across processes, the first request of a step already read 5.4k–7.8k tokens (tools + system), or 14.3k with 24 tools. It read 0 when the cache was cold or the tool list was new. The fixed cost of a fresh step was about 11k–20k tokens, of which ~6–7k was already shared. [guess: estimated from first-request sizes; tokens per byte ≈ 0.37–0.50]

How prompts must be ordered:
1. Tools and model the same for every step in a group.
2. Shared material in the system prompt (appended file), byte-identical, most stable part first.
3. Anything per-step (step name, "1 of 2", timestamps, budgets, counters) after it, on stdin.
4. For parallel steps: start one, wait until its first response begins streaming, then start the rest.

## 4. What the real workboy runs show [measured]

Data: 13 archived runs in `data/run-logs/`, 8 of them with usage data (104 calls, Claude Code 2.1.339–2.1.346). The live logs (`.git/workboy/runs/*/activity.jsonl` on the owner's machine) and `data/runs/` were not available to me. Costs are list prices; the subscription does not bill per token.

- **Where the money goes:** total $169.38. Cache writes $83.04 (49%), cache reads $58.49 (35%, 348M tokens read), output about $27.8 (16%). Cache-write tokens: 16.15M.
- **How much of each prompt was repeated:** prompts were about 6.23M tokens [estimate]. Of that, 3.58M (58%) was text already sent by an earlier step of the same run on any model. 2.85M (46%) was already sent on the same model.
- **How much was re-written that could have been read:** in the 4 runs with timing data, same-model repeats inside the 1-hour window came to about 2.0M tokens. Reading them instead of writing saves about **$8.63 of $138.17 (6%)**. Sharing the fixed tools+system+reminders overhead through forks adds about **$2.96 (2%)**. First-request writes were $29.26 of the $65.88 cache-write spend in those runs; the rest is each step's own growth (tool results), which no ordering can avoid.
- **Cold restarts:** one deep check hit the usage limit and was re-run 4.5 hours later, so its cache was gone. Nothing to fix there.
- **Pricing bug:** `models.toml` prices Haiku at the ≤100k rate only. Change-map steps with big diffs go over 100k, where every token costs 5×. One change-map call's logged cost matched only with the >100k rate. workboy's own cost estimates for Haiku steps run low.

Excluded: 3 older runs have no timestamps, so they are left out of the 1-hour-window numbers but kept in the totals.

## The rule for workboy

For each step, in order:
1. **Same model and same tool list as an earlier step, started less than 1 hour after it was last used** (5 minutes on an API key or credits)? Then don't send the shared material fresh. Put it in the appended system file, or fork from that group's base session.
2. **Only continue the same session** (resume without fork) when next step's requests × leftover tokens < 19 × shared tokens on Haiku, or 39 × on Sonnet/Opus. Short follow-ups (answering a question, one fix) pass. Long build or test steps don't.
3. **Otherwise start fresh.** That is what workboy does today, and it stays correct for model or tool changes and cold gaps.

## Prompt-order fixes, most value first

1. **Move shared material out of stdin.** Write the PR description, change map, diff and common rules to one file per run. Pass it with `--append-system-prompt-file` to every step of the same model and tool set. Keep only the step's own instructions on stdin. Prefer *append* over `--system-prompt-file`, which replaces Claude Code's own system prompt. [measured E3]
2. **Order inside that file from most to least stable:** common rules → PR description → change map → diff. No dates, run ids, step names or counters in it.
3. **Deep-check halves:** share the ~776k-byte head through that file (or a fork), and keep "half 1 / half 2" on stdin. Saves about $3 per split check. [measured]
4. **Group steps by (model, tool list).** A different `--tools` list or model is a full miss. Where two steps differ only in tools, check whether one list can serve both. [measured E5]
5. **Or fork:** one base session per group reads the shared file once, then each step runs `--resume <base> --fork-session`. This also shares the ~6–20k fixed overhead. For parallel steps, wait until the base or first sibling has started answering. [measured E4; source on parallel]
6. **If using `--system-prompt-file` with the boundary,** put `__SYSTEM_PROMPT_DYNAMIC_BOUNDARY__` on a line of its own. [measured E6]
7. **If trying one session with `--input-format stream-json`,** send each step only after the previous `result` arrives. [measured E7]
8. **Fix `models.toml`:** add Haiku's >100k-token rate (5×, applied to the whole request).
9. **Keep the 1-hour cache.** It is automatic on the subscription. On an API key or credits, set `CLAUDE_CODE_PROMPT_CACHE_TTL=1h` only when steps are more than 5 minutes apart. Keep the 50-minute cold-resume rule.

## What to do next

1. Make fix 1 for review runs (where steps share the most), then run one review and compare `cache_read_input_tokens` and `cache_creation_input_tokens` per call with the numbers above.
2. Fix the Haiku price in `models.toml`.
3. Try fix 5 (fork per group) on one run and compare quality and cost with fix 1. Forks carry no leftovers, so quality should match fresh runs [guess].

## What I could not find out

- **Weekly-limit weighting.** I found no Anthropic page saying how cache reads and writes count against the Claude subscription's weekly limit. Only third-party posts and user bug reports, none checked. If reads count less than writes, as on the API, the fixes help the limit too [guess].
- **Real API check.** I did not test against the real API (no paid calls). Hit and miss in E1–E7 come from my fake server applying the documented rules. Fix 1 should be confirmed on one real run.
- **Live logs.** The live run logs on the owner's machine (`.git/workboy/runs/*/activity.jsonl`) and `data/runs/` were not available.
- **Quality.** Whether a long session's leftovers hurt answer quality. Not measured.

## Which other briefs should know

- **20 (where my tokens and hours go), 24 (why workboy is slow and costly):** cache writes are about half of list-price spend; the fixes above are the cheapest cut.
- **22 (context minimisation):** shrinking the shared material helps, but the bigger win is sending it once per group, not once per step.
- **31 (orchestration and handoffs), 91 (workflow redesign):** the fork-per-group shape and the continue/fresh rule.
- **33 (unattended runs):** cold gaps over 1 hour lose the cache; batch steps close together.
- **34 (parallel work isolation):** the Claude Code cache is "effectively scoped to one machine and directory", so steps in different worktrees may not share it.
- **10 (models and effort):** switching model loses the cache; switching effort does not.
- **42 (how much review is enough), and anyone pricing runs:** the Haiku >100k price.

## Method notes

- Scratch only: a synthetic git repo, synthetic CLAUDE.md and diff, Claude Code 2.1.346 from the public npm registry, a local fake API, a dummy key. No real API calls, no database, nothing from the company sent anywhere.
- Costs re-priced from each logged request's token counts. Output is taken from the CLI's own total, because output counts in the stream logs are incomplete.
- A call's logged time is when it ended; start = end − duration.

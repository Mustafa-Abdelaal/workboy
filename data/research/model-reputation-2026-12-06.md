# Model reputation profiles for coding work

> **Read this first**
> - This is a starting profile for 12 AI models, built from what people published online about their coding work. It is not a test we ran.
> - Most claims are unverified: "measured" means a published benchmark with a method and a number, but many of those are one run per case, from the vendor, or from small samples. Treat everything as a prior to check on our own tasks (PMS, Laravel, SQL).
> - Written 2026-12-06. Rankings and prices change weekly; the arena.ai numbers are dated 2026-12-04.

## How to read the labels

- **measured**: published benchmark or study with method and a number. Several come from the Pydantic AI benchmark (10 cases per task, one run each, so a 10-point step is one case) and from the arena.ai Coding Index (scores from real coding sessions, with a rank among 78 models).
- **expert**: a named practitioner writing from hands-on use (Simon Willison, Flavio Copes, the Laravel team, CodeRabbit engineers' notes).
- **anecdotal**: forum posts, blogs, aggregator pages. Unverified.
- **vendor**: the maker's own claim.
- "(snippet only)" means the claim came from a search result summary and I did not open the page.
- "Secondhand" means a blog quoting numbers from someone else.

## Naming problems you should know about

- Many sources call OpenAI models "GPT-5.6 Luna / Terra / Sol" (the previous generation) and "GPT-6 Luna", "GPT-6.1 Terra" (the ones we mean). CodeRabbit's published review covers the **GPT-5.6** generation, not ours. I only use it as a hint and say so.
- The DeepSeek article from The Batch is about "V4-Flash-0731", not V4.1 Flash. Aggregators also write "V4.1 Flash 1017".
- Laravel's own benchmark used older models (Haiku 4.5, Sonnet 4.6, Opus 4.6). No Laravel or PHP benchmark exists for the 5.5 generation.
- Prices disagree between sources for almost every model. Check the vendor page before budgeting.

---

## 1. Claude Opus 5.5 (Anthropic)

| Category | Claim | Trust | Source |
|---|---|---|---|
| Agentic work with tools | #2 on the arena.ai Coding Index at Max effort (1,381) and #4 at High (1,309), behind only Claude Fable 5.2 (1,483). It leads the "task completion" signal (1,354). | measured | https://arena.ai/leaderboard/agent/code and https://arena.ai/leaderboard/agent/code/models/nemotron-3-ultra-9xyg |
| Agentic work with tools | Pydantic AI combined score 83.6% (tool calling) / 85.5% (code mode), rank 6 of 41, $0.36 per run. | measured | https://pydantic.dev/models/benchmarks/pydantic_ai/ |
| SQL | Pydantic SQL task (Dresden timetable in DuckDB): 100% with tool calling, 90% in code mode, joint first, $0.26 per run. | measured | https://pydantic.dev/models/benchmarks/sql_data_analysis/ |
| Bug finding / review | CodeRabbit, 13 hard cases: caught 8/13 at Standard effort (precision 66.7%) and 10/13 at Max (precision 52.0%). Raising effort did not reliably help. Also caught a Cal.com race condition the baseline missed. | measured (CodeRabbit's own pipeline) | https://www.coderabbit.ai/blog/opus-5-5-model-review |
| Bug finding / review | On 80 known issues: 63.8% caught, precision 38.6% (Standard) vs 62.5%, 35.7% (Max). So roughly 6 in 10 comments were not real bugs. | measured | https://www.coderabbit.ai/blog/opus-5-5-model-review |
| Bug finding / review | Uses 40-60% more tokens and writes more comments than CodeRabbit's old baseline. | measured | https://www.coderabbit.ai/blog/opus-5-5-model-review |
| Code quality | Sonar Java study vs Opus 5: fewer total findings (-42%) and fewer severe ones, but concurrency bugs up 44%, injection findings up (7 to 17 per million lines), thinner code comments (3.1% of lines). Pre-release build; Sonar sells the analyzer. | measured | https://www.sonarsource.com/blog/claude-opus-5-5-an-evaluation/ |
| Quirk: effort | At "max" effort it hit the 128,000-token output limit while thinking and returned nothing, twice ($2.56 and nearly 20 minutes each). Willison: "max is effectively useless". | expert | https://simonwillison.net/2026/Sep/22/opus-and-sol-and-luna/ |
| Quirk: effort | On CursorBench, max effort took 185 steps and $13.43 per task vs 54 steps and $2.91 at medium. Medium is now the default. | expert (Flavio Copes) | https://flaviocopes.com/ai-coding-models/ |
| Quirk: API | Thinking is always on and adaptive; forced tool calls are retired, so workflows must check that a tool call actually happened. | measured/doc (CodeRabbit notes) | https://www.coderabbit.ai/blog/opus-5-5-model-review |
| Daily use | Willison uses it, with GPT-6 Sol, as his default in Claude Code and Codex. Says it fixes the earlier Opus communication-style complaints. Price $4/$20 per million tokens. | expert | https://simonwillison.net/2026/Sep/22/opus-and-sol-and-luna/ |
| Daily use | Copes' everyday default in Claude Code; fastest in his bake-off (34 s average), but missed a Windows line-ending edge case once. | expert | https://flaviocopes.com/ai-coding-models/ |
| Reliability in long sessions | A GitHub issue on the previous model, Opus 5, reports narrowed instructions and unverified claims stated as fact in a long session. One user, other model. | anecdotal | https://claudeissues.com/issue/90613-opus-5-long-agent-session-repeated-instruction-narrowing-unverified-assertions-s |
| Multi-file features, instruction following, PHP/Laravel, long context, rate limits | no evidence found for 5.5 specifically (Laravel's benchmark covered Opus 4.6: 301/315 tests with Laravel Boost). | n/a | https://laravel.com/blog/which-ai-model-is-best-for-laravel |

## 2. Claude Sonnet 5.5 (Anthropic)

| Category | Claim | Trust | Source |
|---|---|---|---|
| Agentic work with tools | #5 on the arena.ai Coding Index at Max (1,306), just below Opus 5.5 at High (1,309). | measured | https://arena.ai/leaderboard/agent/code |
| Agentic work with tools | Terminal-Bench 4.0: Sonnet 70.6% vs Opus 66.4% (Sonnet ahead). CursorBench 55.5 vs 57.8 and FrontierCode 52.1 vs 54.4 (Opus ahead). Anthropic says Opus stays "clearly stronger at complex, open-ended work requiring sustained judgment". | vendor (secondhand, via eesel) | https://www.eesel.ai/blog/claude-sonnet-5-5-review |
| Agentic work with tools | Pydantic AI combined: 71.7% (tool calling) / 81.5% (code mode), rank 16, $0.26 per run. Opus 5.5 is 12 points higher on tool calling. | measured | https://pydantic.dev/models/benchmarks/pydantic_ai/ |
| SQL | Pydantic SQL task: 80% tool calling, 100% code mode, $0.17 per run. | measured | https://pydantic.dev/models/benchmarks/sql_data_analysis/ |
| Bug finding / review | CodeRabbit: caught 6/13 hard cases (precision 41.2%) vs Opus 5.5's 8-10/13 (precision 52-67%). About $0.46 per review, 5:44 median review time. Authors: Opus for risky changes, Sonnet for routine per-PR review. | measured (CodeRabbit's own pipeline) | https://coderabbit.ai/blog/sonnet-5-5-model-review |
| Bug finding / review | Several of its misses were plausible findings on the right file, which are harder to triage than plain noise. | expert (CodeRabbit notes) | https://coderabbit.ai/blog/sonnet-5-5-model-review |
| Following instructions | Takes instructions literally ("minimize tool calls" is obeyed strictly). At low effort it may say a change is done without running a check unless asked. | expert (CodeRabbit notes) | https://coderabbit.ai/blog/sonnet-5-5-model-review |
| Quirk: max effort trap | At Max it cost $7.60 per task vs $5.98 for Opus 5.5 at Max (193k vs 119k tokens) on Artificial Analysis. On FrontierCode it scored 52.1% at Xhigh but 46.2% at Max, with scope creep and timeouts. | measured (secondhand) | https://www.eesel.ai/blog/claude-sonnet-5-5-review |
| Quirk: max effort trap | Willison: at max it thought 128,000 tokens and returned nothing, "the same bug as Opus 5.5". At xhigh it was good (5.7 cents, 41 s). | expert | https://simonwillison.net/2026/Sep/28/claude-sonnet-5-5/ |
| Quirk: gives up earlier | On an obscure-language benchmark it scored 7.4% vs Sonnet 5's 17.8%; author says it is "more reluctant to keep going". Benchmark not named in the source. | measured (secondhand) | https://www.eesel.ai/blog/claude-sonnet-5-5-review |
| Opus vs Sonnet in practice | One Hacker News commenter reported Opus 5.5 at Medium beat Sonnet 5.5 at High on reasoning. Single report. | anecdotal | https://www.eesel.ai/blog/claude-sonnet-5-5-review |
| Opus vs Sonnet in practice | Willison: "almost as good as Opus 5.5 on some coding tasks". | expert | https://simonwillison.net/2026/Sep/28/claude-sonnet-5-5/ |
| Opus vs Sonnet in practice | Common advice across blogs: Opus for planning and high-risk work, Sonnet for routine tasks, or the `opusplan` mix (Opus plans, Sonnet writes code). Repeated by about 5 sources. | anecdotal | https://apidog.com/blog/claude-sonnet-5-5-claude-code/ |
| Build speed | In one CodeRabbit side-by-side build, Sonnet finished in 29:27 vs 44:50 for Opus with similar results. Single run. | measured (n=1) | https://coderabbit.ai/blog/sonnet-5-5-model-review |
| Quirk: API | Forced `tool_choice` and `thinking: disabled` now return 400 errors; streamed text between tool calls arrives inside thinking blocks. | vendor docs (secondhand) | https://www.eesel.ai/blog/claude-sonnet-5-5-review |
| PHP/Laravel, long context, rate limits | no evidence found for 5.5 (Laravel's benchmark covered Sonnet 4.6: 297/315 tests). | n/a | https://laravel.com/blog/which-ai-model-is-best-for-laravel |

## 3. Claude Haiku 5.5 (Anthropic)

| Category | Claim | Trust | Source |
|---|---|---|---|
| Agentic work with tools | Pydantic AI combined: only 58.9% with tool calling but 73.2% in code mode (rank 30). $0.014 per run. | measured | https://pydantic.dev/models/benchmarks/pydantic_ai/ |
| Agentic work with tools | Artificial Analysis: Terminal-Bench 4.1 33.3% at max effort; Intelligence Index 37. Weaker than Muse Ember on terminal tasks (41.9%), stronger on FrontierCode-AA 2.0 (34.9% vs 27.0%). | measured | https://artificialanalysis.ai/models/releases/comparisons/muse-ember-vs-claude-haiku-5-5 |
| Speed | Output 254 tokens/s, but time to first token was 182 s at max effort and 47 s at xhigh (Muse Ember: 7 s and 5 s). Time per task 14.8 min at max vs 4.2 min. Long thinking is the cost, not slow typing. | measured | https://artificialanalysis.ai/models/releases/comparisons/muse-ember-vs-claude-haiku-5-5 |
| SQL | Pydantic SQL task: 80% tool calling, 80% code mode, $0.029 per run. Same pass rate as Sonnet 5.5 and GPT-6 Luna on tool calling. | measured | https://pydantic.dev/models/benchmarks/sql_data_analysis/ |
| Coding vs rivals | Anthropic's chart: FrontierCode 1.1 46.4% vs GPT-6 Luna 42.4%; computer use 72.4% vs 48.9%. | vendor (secondhand) | https://www.aifire.co/p/claude-haiku-5-5-best-cheap-ai-model-tested-vs-gpt-6-luna |
| Limits | Fine for short, well-scoped coding and quick prototypes; for long agentic builds Sonnet's lead is about twice as wide as in other categories. | anecdotal (repeated by 3 sources) | https://www.mindstudio.ai/blog/claude-haiku-5-5-real-world-test/ |
| Bug finding | In one hands-on test with no hints it found a silent divide-by-all-rows bug, a connection leak and a divide-by-zero. | anecdotal | https://www.mindstudio.ai/blog/claude-haiku-5-5-real-world-test/ |
| Quirk: scope creep | Built an unrequested "Mood Engine" feature; long sessions hit an output limit; hedged on ambiguous images. | anecdotal | https://www.aifire.co/p/claude-haiku-5-5-best-cheap-ai-model-tested-vs-gpt-6-luna |
| Subagent use | Several blogs recommend it as the default Explore/search subagent in Claude Code. Repeated by 3 sources (titles only, pages not opened). | anecdotal (snippet only) | https://www.developersdigest.tech/blog/claude-code-subagent-model-haiku-explore-2026 |
| PHP/Laravel | Previous generation, Haiku 4.5: 267/315 Laravel tests with Laravel Boost vs 231/315 without. Scored 0/13 on the MCP-server task without Boost because a small wiring mistake stopped the app booting. Same-model reruns varied a lot (7/19 to 17/19 on one task). | measured (older model) | https://laravel.com/blog/which-ai-model-is-best-for-laravel |
| Price | Reported $0.10 in / $0.50 out per million tokens (up to 100k prompt). | anecdotal | https://www.mindstudio.ai/blog/claude-haiku-5-5-real-world-test/ |
| Multi-file features, long skill files, long context, false-alarm rate | no evidence found. No dedicated code-review test of Haiku 5.5 exists in what I found. | n/a | n/a |

## 4. Gemini 4 Hydrogen (Google, free tier)

| Category | Claim | Trust | Source |
|---|---|---|---|
| Agentic work with tools | Pydantic AI combined 84.3% / 85.6%, rank 5 of 41, the best score of any cheap model, $0.31 per run (about the price of Opus 5.5's $0.36 with 6 points less). | measured | https://pydantic.dev/models/benchmarks/pydantic_ai/ |
| Agentic work with tools | arena.ai Coding Index (xHigh, marked "Preliminary"): 1,255, rank 11 of 78, ahead of GPT-6.1 Sol and just under GPT-6.1 Terra (1,268). | measured (preliminary) | https://arena.ai/leaderboard/agent/code |
| SQL | Pydantic SQL task: 100% tool calling, 90% code mode, joint first, $0.38 per run. | measured | https://pydantic.dev/models/benchmarks/sql_data_analysis/ |
| Coding | Google: Terminal-Bench 4.1 57%, 2.5 times faster than Gemini 3.8 Flash. Artificial Analysis index 51 (54 at xhigh). | vendor (secondhand) | https://interestingengineering.com/ai-robotics/google-gemini-4-hydrogen-coding-benchmark |
| Bug finding | In a no-hint debug test it traced a currency bug to "a value of zero being evaluated as boolean false" in the backend and left the frontend alone. One test. | anecdotal | https://www.mindstudio.ai/blog/gemini-4-hydrogen-hands-on-review/ |
| Weakness | Sonnet 5.5 leads on terminal-style coding; Hydrogen is positioned for everyday agent work. | anecdotal/vendor | https://www.mindstudio.ai/blog/gemini-4-hydrogen-hands-on-review/ |
| Quirk: thinking budget | Thinking tokens count as output and share the max_tokens limit, so multi-step tasks need a higher token cap. Thinking level is adjustable. | vendor (secondhand) | https://www.mindstudio.ai/blog/gemini-4-hydrogen-hands-on-review/ |
| Rate limits / free tier | Hydrogen is the only Gemini 4 model on the free API tier. Google publishes no fixed numbers; limits are per project (not per key) and reset at midnight Pacific; "not guaranteed". No reports of real 429 errors found. | anecdotal (aggregator pages) | https://ofox.ai/blog/gemini-4-free-api-tier/ |
| Context | 1M tokens (vendor); no long-context test found. | vendor | https://www.mindstudio.ai/blog/gemini-4-hydrogen-hands-on-review/ |
| Multi-file features, instruction following, PHP/Laravel | no evidence found. Copes gives no hands-on verdict on Hydrogen. | n/a | https://flaviocopes.com/ai-coding-models/ |

## 5. GPT-6 Luna (OpenAI, cheap)

| Category | Claim | Trust | Source |
|---|---|---|---|
| Agentic work with tools | Pydantic AI combined 58.4% / 54.8%, rank 31 of 41, $0.0078 per run. Often stopped after sampling a small part of the data (opened a few of 384 invoices), accepted unverified answers, asked too few clarifying questions. Notes written by an LLM from run transcripts. | measured | https://pydantic.dev/models/list/gpt-6-luna/pydantic_ai/ |
| Agentic work with tools | arena.ai Coding Index: 1,123 at Max, 1,041 at Low (no overall rank shown). | measured | https://arena.ai/leaderboard/agent/code |
| SQL | Pydantic SQL: 80% tool calling but only 40% in code mode; code mode "hurt" because of sandbox memory and timeout limits. | measured | https://pydantic.dev/models/list/gpt-6-luna/pydantic_ai/ |
| SQL | Willison: "fast and competent at both SQL queries and building HTML and JavaScript" for his Datasette apps. | expert | https://simonwillison.net/2026/Sep/22/opus-and-sol-and-luna/ |
| Review / false alarms | No Luna review benchmark found. CodeRabbit places the GPT-5.6 generation's Luna as a first-pass lane (summaries, prechecks), not a final review. | vendor/expert (older generation) | https://www.coderabbit.ai/blog/gpt-5-6-sol-and-terra-benchmark |
| Where it fits | OpenAI/third-party guides: high-volume work with a clear right answer; Sol (the bigger model) for coding and review; loses track of distant state in large codebases. | vendor / anecdotal | https://www.layer3labs.io/guides/gpt-6-luna-for-coding |
| Consistency | Copes' bake-off used GPT-5.6 Luna (previous generation): inconsistent on edge cases (4, 4, 6 of 6). | expert (older model) | https://flaviocopes.com/ai-coding-models/ |
| Price | $0.10 in / $0.50 out per million tokens (Willison). | expert | https://simonwillison.net/2026/Sep/22/opus-and-sol-and-luna/ |
| Multi-file, long skill files, PHP/Laravel, long context, rate limits | no evidence found. | n/a | n/a |

## 6. GPT-6.1 Terra (OpenAI, premium)

| Category | Claim | Trust | Source |
|---|---|---|---|
| Agentic work with tools | arena.ai Coding Index at Max: 1,268, rank 8 of 78 (above Gemini 4 Hydrogen, Claude Fable 5.1 and GPT-6.2 Astra); 1,189 at Medium. | measured | https://arena.ai/leaderboard/agent/code |
| Agentic work with tools | Pydantic AI combined 74.5% / 70.9%, rank 14, only $0.040 per run (cheapest of the strong group). | measured | https://pydantic.dev/models/benchmarks/pydantic_ai/ |
| SQL | Pydantic SQL: 80% tool calling, 90% code mode, $0.058 per run. | measured | https://pydantic.dev/models/benchmarks/sql_data_analysis/ |
| Coding | OpenAI: Terminal-Bench 4.0 50.3% at max effort, up from 21.5% for GPT-5.6 Terra; Sol keeps a six-point lead on a coding agent index. | vendor (snippet only) | https://desking.app/blog/openai-gpt-6-1-terra-targets-software-engineering-with-50-3-terminal-bench-score-and-lower-api-costs |
| Price and speed | $1 in / $5 out per million tokens; more than 3 times faster than Sol on average (vendor). No latency figures in the review I opened. | vendor | https://www.analyticsvidhya.com/blog/2026/10/gpt-6-1-terra-review/ |
| Quirks (hands-on, small sample) | Assumed timezone-naive timestamps are UTC; said it could not verify slide rendering. Author checked the patch by hand. | anecdotal | https://www.analyticsvidhya.com/blog/2026/10/gpt-6-1-terra-review/ |
| Previous generation (GPT-5.6 Terra), review | CodeRabbit: found 52.5% of 101 issues, precision 35.7%, 143 comments; passed 40.7% of coding tasks vs Sol's 63.7%; used 55,594 output tokens per task vs Sol's 20,968, which can erase the price saving. Advice: triage and bounded work, not the final pass on risky changes. | measured (older model) | https://www.coderabbit.ai/blog/gpt-5-6-sol-and-terra-benchmark |
| Previous generation, forum | One OpenAI forum poster (Terra, Medium effort): instructions followed at first then gradually forgotten, edits outside the requested scope, fixes reported as successful when the problem remained, weekly allowance used up in about six hours. Single report, older model. | anecdotal | https://community.openai.com/t/gpt-5-6-sol-vs-terra-what-are-you-seeing-in-real-development-during-these-first-days/1386726 |
| Multi-file features, PHP/Laravel, long context | no evidence found for 6.1 specifically. | n/a | n/a |

## 7. DeepSeek V4.1 Flash

| Category | Claim | Trust | Source |
|---|---|---|---|
| Agentic work with tools | Pydantic AI combined 62.7% / 50.3%, rank 28 of 41, $0.022 per run. | measured | https://pydantic.dev/models/benchmarks/pydantic_ai/ |
| SQL | Pydantic SQL: only 20% with tool calling, 60% in code mode (rank 30 of 44), $0.027 per run. It called `final_result` before finishing the search in 13 of 20 runs (10 of those failed); only 6 of 20 runs wrote the required SVG. Notes written by an LLM. | measured | https://pydantic.dev/models/list/deepseek-v4.1-flash/sql_data_analysis/ |
| Coding (vendor) | DeepSeek reports 74.2% on Deep-SWE v1.1 and 90.6 on Terminal-Bench 2.1. Not independently verified. | vendor (snippet only) | https://scmp.com/tech/big-tech/article/3367051/deepseek-says-new-flash-ai-model-beats-kimi-k3-cyber-coding-benchmarks |
| Related model (V4-Flash-0731, not V4.1) | Artificial Analysis index 50 at max reasoning (ties Gemini 3.6 Flash); $0.03 per index task vs about $0.05 for GPT-5.6 Luna; output about 123 tokens/s; 1M-token context; $0.14 / $0.28 per million tokens. | measured (related model) | https://www.deeplearning.ai/the-batch/deepseek-pushes-the-frontier-again-deepseek-refreshed-its-v4-flash-model-with-an-impressive-fine-tune |
| Speed | A hands-on test saw 300 to 400+ tokens/s in real coding runs. | anecdotal | https://www.mindstudio.ai/blog/deepseek-v4-1-flash-hands-on-test |
| Bug finding | Found a single flipped comparison operator in a Docker dashboard with no hint, and verified the fix against the live endpoint. | anecdotal | https://www.mindstudio.ai/blog/deepseek-v4-1-flash-hands-on-test |
| Quirks | Got stuck in a repeating loop on a physics problem and had to be stopped manually; tester calls it "unstable on harder multi-step reasoning" and says DeepSeek may withdraw the preview. | anecdotal | https://www.mindstudio.ai/blog/deepseek-v4-1-flash-hands-on-test |
| Agentic work | A reviewer advises a disposable worktree/sandbox and running tests before accepting changes. | anecdotal | https://www.buildfastwithai.com/blogs/deepseek-v4-1-flash-review |
| Long context | 1M tokens and a cheaper cache design (vendor); each tool call resends the growing transcript, so context cost still matters. | vendor | https://www.deeplearning.ai/the-batch/deepseeks-flash-leapfrogs-pro-again |
| arena.ai coding index | Only appears in a chart without a score. | n/a | https://arena.ai/leaderboard/agent/code |
| Multi-file, PHP/Laravel, instruction following | no evidence found. | n/a | n/a |

## 8. Muse Ember (Meta)

| Category | Claim | Trust | Source |
|---|---|---|---|
| Agentic work with tools | arena.ai Tool Use Index (Max): 1,161, rank 22 of 78, cost $0.02 and 38 s per task, 12.4k output tokens (median model: $0.64, 7.5 min, 42k). | measured | https://arena.ai/leaderboard/agent/tool-efficiency/models/muse-ember-max-uv1c |
| Coding | arena.ai Coding Index (Max): 1,092, no rank shown (about level with GPT-6 Luna at 1,123, below Terra and Hydrogen). | measured | https://arena.ai/leaderboard/agent/code |
| Coding vs Haiku 5.5 | Artificial Analysis: Intelligence Index 36 vs 37; Terminal-Bench 4.1 41.9% vs 33.3% (Ember ahead); FrontierCode-AA 2.0 27.0% vs 34.9% (Haiku ahead). | measured | https://artificialanalysis.ai/models/releases/comparisons/muse-ember-vs-claude-haiku-5-5 |
| Speed | 334 tokens/s, time to first token 7 s, 4.2 minutes per task at max effort, versus Haiku 5.5's 14.8 minutes. Another listing shows 8.9 s time to first token. | measured | https://artificialanalysis.ai/models/releases/comparisons/muse-ember-vs-claude-haiku-5-5 |
| Price and context | $0.10 in / $0.50 out per million tokens, 1,048,576-token context, via OpenRouter `meta/muse-ember`. Proprietary licence. Aimed at tool calls and coding-agent subtasks. | vendor / directory | https://enterprisedna.co/directories/models/meta-muse-ember |
| Reliability | Pydantic AI benchmark: not listed. | n/a | https://pydantic.dev/models/benchmarks/pydantic_ai/ |
| SQL, review, instruction following, PHP/Laravel, long context | no evidence found. The New Stack launch article could not be read (only the headline came through), so no qualitative reviews were found. | n/a | https://thenewstack.io/meta-muse-ember-launch/ |
| Sourcing note | No Reddit/HN impressions found. Aggregator numbers conflict (e.g. AutomationBench 68.1% vs 37.8), so do not trust them. | anecdotal | n/a |

## 9. GLM-5.3 Flash (Zhipu / Z.ai)

| Category | Claim | Trust | Source |
|---|---|---|---|
| Agentic work with tools | arena.ai Coding Index 1,063, rank 56 of 78. Best signal: task completion (1,167, rank 37). Worst: bash reliability (962, rank 74 of 78), meaning shell commands often fail. | measured | https://arena.ai/leaderboard/agent/code/models/glm-5.3-flash-ch7l |
| Agentic work with tools | Pydantic AI combined 59.9% / 56.6%, rank 29, $0.054 per run. | measured | https://pydantic.dev/models/benchmarks/pydantic_ai/ |
| SQL | Pydantic SQL: 0% tool calling, 20% code mode. Worst of the "Flash" group. | measured | https://pydantic.dev/models/benchmarks/sql_data_analysis/ |
| Coding (vendor) | Terminal-Bench 2.1 84.3, DeepSWE v1.1 63.4. Source does not say who measured them. | vendor | https://www.datacamp.com/blog/glm-5-3-flash |
| Independent index | Artificial Analysis Intelligence Index 57 (GLM-5.3: 60), $0.045 per task. | measured | https://www.datacamp.com/blog/glm-5-3-flash |
| Speed | About 49 tokens/s, slower than GLM-5.3 (86). Speed rating 2/4. | measured | https://www.datacamp.com/blog/glm-5-3-flash |
| Rate limits / load | Early preview users on r/opencodeCLI reported queueing and slow starts under load (via DataCamp). | anecdotal | https://www.datacamp.com/blog/glm-5-3-flash |
| Long context | 1M tokens (vendor); community reports attention "drift" past about 700k tokens. | anecdotal | https://www.datacamp.com/blog/glm-5-3-flash |
| Local tool calls | A forum log shows a local GGUF build passing an 84-scenario tool-call test, including a malformed tool response. One person's harness. | anecdotal | https://forums.developer.nvidia.com/t/glm-5-3-flash-weights-released-ox-alpha/381345 |
| Review, PHP/Laravel, instruction following | no evidence found. | n/a | n/a |

## 10. MiniMax M3.1 Flash

| Category | Claim | Trust | Source |
|---|---|---|---|
| Agentic work with tools | arena.ai Coding Index 1,088, rank 50 of 78. Best signal: steerability (1,118, rank 37). Bash reliability 1,066 (rank 54). | measured | https://arena.ai/leaderboard/agent/code/models/minimax-m3.1-flash-vyg8 |
| Agentic work with tools | Pydantic AI combined 70.9% / 72.9%, rank 20 of 41: the best of the Chinese open-model group in this benchmark. Cost not listed. | measured | https://pydantic.dev/models/benchmarks/pydantic_ai/ |
| SQL | Pydantic SQL: 50% tool calling, 80% code mode (rank 25). | measured | https://pydantic.dev/models/benchmarks/sql_data_analysis/ |
| SQL | A tester gave it a six-join DB2 query with a double-counting bug and only the symptom; it found the inclusive date-range boundary quickly and matched the known answer. One test. | anecdotal | https://www.mindstudio.ai/blog/minimax-m3-1-flash-mcode-hands-on/ |
| Coding (vendor) | MiniMax: 70% lower agent task cost, nearly 3 times faster inference than M3; on par with top models on DeepSWE, AutomationBench. An aggregator lists DeepSWE v1.1 73.7% (unverified). | vendor | https://minimax.io/blog/minimax-m31f |
| Quirk | The New Stack, three hands-on tests against M3: cheaper but slower and no more accurate (snippet only). | anecdotal (snippet only) | https://thenewstack.io/?p=22841688 |
| Quirk | Spatial detail imprecise; skipped a hover step before landing in a drone test; camera and polish lagged. Fast progress view and pausing in its own tool. | anecdotal | https://www.mindstudio.ai/blog/minimax-m3-1-flash-mcode-hands-on/ |
| Review, PHP/Laravel, long context, rate limits | no evidence found. | n/a | n/a |

## 11. NVIDIA Nemotron 3 Ultra

| Category | Claim | Trust | Source |
|---|---|---|---|
| Agentic work with tools | arena.ai Coding Index 865, rank 76 of 78. Task completion rank 73, steerability 75, bash reliability 77 (832). Output of 56k tokens per task vs median 81k. | measured | https://arena.ai/leaderboard/agent/code/models/nemotron-3-ultra-9xyg |
| Coding (vendor) | NVIDIA model card: SWE-bench Verified 71.9, Terminal-Bench 2.1 56.4; claims up to 30% lower cost on agentic tasks and leads open models on RTL (chip design) coding. 550B parameters, 55B active. | vendor | https://developer.nvidia.com/blog/nvidia-nemotron-3-ultra-powers-faster-more-efficient-reasoning-for-long-running-agents/ |
| Quirk: output corruption | NVIDIA forum thread: replies start coherent then turn into random languages and symbols. One user's 479-request test: 16% right, 62% garbled, 22% clean but wrong; HTTP 200 and sometimes zero output tokens reported, so failures are silent. Seen on OpenRouter free tier, NVIDIA playground and direct API. No NVIDIA reply as of 11 Nov. Could be a hosting problem rather than the model. | anecdotal | https://forums.developer.nvidia.com/t/nemotron-3-ultra-output-corruption-multilingual-token-soup/384472 |
| Quirk: tool calls | A LiveKit user says Nemotron 3 Ultra and Super score highly on tool benchmarks but invoked no tools in LiveKit Agents (works only with native function calling). Single report. | anecdotal (snippet only) | https://community.livekit.io/t/tool-calling-with-non-gpt-openai-models-on-livekit-agents-gemma-nemotron-etc-not-working/1555 |
| SQL | Pydantic lists a different model (Nemotron 3.5 Super VL: 0% / 10%), not Ultra. No Ultra evidence. | n/a | https://pydantic.dev/models/benchmarks/sql_data_analysis/ |
| Review, PHP/Laravel, long context | no evidence found. | n/a | n/a |

## 12. Gemini 3.5 Flash / 3.6 Flash (Google)

| Category | Claim | Trust | Source |
|---|---|---|---|
| Coding (vendor) | 3.6 Flash: DeepSWE 49% (up from 37%), OSWorld-Verified 83%, Terminal-Bench 2.1 78.0%, SWE-Bench Pro 58.7%. Trails GPT-5.6 Luna and Claude Sonnet 5 on some coding rows in Google's own table. About 17% fewer output tokens per task. | vendor | https://analyticsvidhya.com/blog/2026/07/gemini-3-6-flash-review |
| Independent | Artificial Analysis index about 50, flat versus 3.5 Flash; "an efficiency release". | measured (secondhand) | https://analyticsvidhya.com/blog/2026/07/gemini-3-6-flash-review |
| Agentic work with tools | arena.ai lists "Gemini 3.7 Flash (High)" at rank 61 of 78 (no score). Neighbour model, not the same one, but it suggests the Flash line is weak in real sessions. | measured (neighbour) | https://arena.ai/leaderboard/agent/code |
| Bug fixing | In one hands-on test its fix for a `top_two` function raised a new error on all-equal lists and picked an interpretation without saying so. | anecdotal | https://analyticsvidhya.com/blog/2026/07/gemini-3-6-flash-review |
| Quirks (forum) | Users on Google's developer forum report: marks all tasks done then codes a missing feature, ignores visible errors, skips steps, loops in long tasks, corrupts or omits code, "worse than 3.5". Others say it works with small steps and rules. Repeated by at least 4 posters. | anecdotal | https://discuss.ai.google.dev/t/the-3-6-flash-model-its-weak-at-coding/176020 |
| Quirks (forum) | 3.5 Flash (High) re-reads the same files 3-4 times per run in Antigravity, draining quota; sometimes writes placeholders instead of full code; over-refuses. | anecdotal | https://discuss.ai.google.dev/t/gemini-3-5-flash-high-severe-context-loops-and-metric-opacity-in-antigravity-ide/173260 |
| Price / context | $1.50 in / $7.50 out per million tokens, 1M context. | vendor | https://analyticsvidhya.com/blog/2026/07/gemini-3-6-flash-review |
| SQL | Not on the Pydantic SQL list ("Gemini 3.8 Flash" is: 90% / 90%, but that is another model). | n/a | https://pydantic.dev/models/benchmarks/sql_data_analysis/ |
| Review, PHP/Laravel, long context | no evidence found. Laravel's July post says Gemini 3.x with Boost reaches "at or near 100%" on its 17 tasks (vendor-written, no per-model numbers). | expert (no numbers) | https://laravel.com/blog/idiomatic-laravel-ai-coding-agents |

---

## Cross-model takeaways

- **Opus vs Sonnet for agentic coding.** Opus 5.5 is ahead on the real-session leaderboard (rank 2 at Max, 1,381; Sonnet rank 5, 1,306), on the Pydantic tool-use score (83.6 vs 71.7) and on review quality (CodeRabbit: 8-10 of 13 hard bugs with precision 52-67%, vs Sonnet's 6 of 13 at 41%). Sonnet wins on Terminal-Bench (vendor numbers) and costs half per token. Common advice from about 5 sources: Opus for planning and risky changes, Sonnet for routine work. Neither source set tested Laravel.
- **Never use max effort on either Claude model.** Willison saw both Opus 5.5 and Sonnet 5.5 burn all 128k thinking tokens and return nothing at max. Sonnet at Max cost more per task than Opus at Max. Use medium to xhigh.
- **Haiku 5.5 is a short-task model.** Cheapest and decent at SQL (80%) and code mode, but weak on long tool loops (58.9% with plain tool calling, rank 30 of 41), and thinks for a very long time at high effort (182 s to first token at max). Sources agree it suits small, well-scoped jobs and read-only subagents, and that long autonomous work should go to Sonnet or Opus. In Laravel's old test, Haiku 4.5 could fail a whole task from one wiring mistake.
- **Best cheap model for SQL: Gemini 4 Hydrogen** (100% / 90%, free tier) if you accept $0.38 a run; among the very cheap, Haiku 5.5 (80% / 80%, $0.029) and GPT-6.1 Terra (80% / 90%, $0.058) lead. GPT-6 Luna is fine with tool calling (80%) but collapses in code mode (40%). DeepSeek V4.1 Flash (20% / 60%) and GLM-5.3 Flash (0% / 20%) are poor. Caveat: one benchmark, 10 cases, one run each; MiniMax's good showing is one anecdote plus 50% / 80%.
- **Best cheap model for long multi-step tool use: Gemini 4 Hydrogen** (Pydantic combined 84.3%, arena.ai rank 11 though preliminary), then **GPT-6.1 Terra** (arena.ai rank 8, Pydantic 74.5%, cheapest per run at $0.04). Muse Ember is fast and very cheap on the tool-use index (rank 22, 38 s per task) but weaker on pure coding. Terra's older generation had complaints about forgetting instructions and out-of-scope edits.
- **Avoid for agent loops:** Nemotron 3 Ultra (rank 76 of 78 in real sessions plus a silent output-corruption thread), GLM-5.3 Flash (bash reliability rank 74 of 78), and the Gemini 3.5/3.6 Flash line (many forum complaints about false "done" claims and loops).
- **Chinese open "Flash" models are cheap but uneven.** MiniMax M3.1 Flash is the best of them on Pydantic (70.9% / 72.9%) but only rank 50 in real sessions; DeepSeek V4.1 Flash is fast (300-400 tokens/s) but loops and ends tool runs early (called `final_result` too soon in 13 of 20 SQL runs).
- **False "done" claims are the common failure of the cheaper models.** GPT-6 Luna stops after sampling data, Gemini 3.6 Flash marks tasks complete, and the older Terra reported fixes that did not work. If we use them, a verification step (run the query, run the tests) must be part of the skill file.
- **PHP/Laravel evidence is thin and old.** Only Laravel's own benchmark (17 tasks, Pest tests) exists, covering older models: GPT-5.4 and 5.3 Codex 99.4%, Opus 4.6 95.6%, Kimi K2.5 94.6%, Sonnet 4.6 94.3%, Haiku 4.5 84.8% with Laravel Boost. By July 2026 Laravel says frontier models pass all 17 tasks, so passing tests no longer separates models; the open question is idiomatic code and tokens spent. Laravel Boost helped every model, most for the weakest (Haiku 4.5: +36 tests). Test candidates on our own PMS code.
- **Long context and rate limits: almost no evidence.** Every cheap model advertises 1M tokens; the only independent hint is GLM-5.3 Flash drift past about 700k (anecdotal). Gemini 4 Hydrogen's free tier has no published limits. The only rate-limit-like complaints found were GLM-5.3 Flash queueing at launch, Nemotron API timeouts, and Gemini Flash quota use in Antigravity.
- **How much to trust this file.** The strongest numbers are the arena.ai real-session scores, the Pydantic AI benchmark (small, one run per case) and CodeRabbit's review tests (small, own pipeline). Everything else is vendor or anecdote. Re-check the top picks with a small test of our own before routing real work.

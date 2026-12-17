# 13. DeepSeek, Kimi, GLM, MiniMax, Qwen and other cheap models

Status: done, 17 Dec 2026

> **Read this first**
> - **Two new cheap models are worth a bench now:** DeepSeek V4.1 Flash 1214 (14 Dec, open weights) and Meta's Muse Ember 1.1 (8 Dec). On an independent agent test each solves about 45% of tasks, against 30% for the DeepSeek and 41% for the Muse Ember in your order, at $0.12 to $0.68 a task. Kimi K3.1 Pro is the strongest open model (64%, level with Opus 5.5) but costs about $4.50 a task and fits only building work.
> - **Your free routes train on what you send.** Google's free Gemini API tier (outside the EU and UK) and NVIDIA's free catalogue both say so, and both ask you not to send confidential material. Those are steps 1 and 2 of offload's order today.
> - **What to do next:** bench, in this order, DeepSeek 1214 on DeepInfra, Muse Ember 1.1, Kimi K3.1 Pro on Fireworks for building cases only, and Qwen4-35B-A3B for small jobs. Make the next bench agentic, raise its 64k output cap, and keep free models to public text until brief 62 decides. A ready-to-paste candidates block is in section 6.

Written 17 Dec 2026 by a research agent.

**How to read the tags.** **[measured]** means I computed or ran it myself in a scratch copy, on your bench files. **[source]** means a published page; the link and the date I read it are given. **[vendor]** is a source that is the model's maker or seller, so it has a reason to look good. **[guess]** means my judgment.

No company code, names or data went to any web search or outside model. Searches were in general terms. Nothing was installed, no paid API was called, no model was called, and no account was opened. Your `candidates.json` and other files were not changed; the proposed entries live in this report.

**Words used throughout.**
- **Open weights:** anyone can download the model and run it, so many companies ("hosts") sell access to the same model at different prices and speeds.
- **Price** is US dollars per million tokens, written in / out. A token is about three quarters of a word. "Out" includes the model's hidden thinking, which is most of the bill for these models.
- **tok/s** is output speed in tokens per second.
- **Agentic** means the model works on its own over many steps: it runs commands, reads files, calls tools and fixes its own mistakes. **One-shot** means it gets the code in one message and answers once. Your 27 Nov bench was one-shot.
- **No-retention** (often written ZDR, "zero data retention") means the host promises not to keep your prompts after answering.
- **OpenRouter** is the service offload uses to reach most hosts.

---

## Contents

1. What came out since late November
2. Price and speed per host
3. Independent tests of agentic coding
4. Which hosts train on prompts or keep them
5. What I tested in a scratch copy
6. The shortlist, ready for offload's candidate list
7. What to do next, what I could not find out, and which briefs should know

---

## 1. What came out since late November

Your bench ran on 27 Nov. These are the cheap or open-weight models with coding claims released since about 15 Nov 2026, newest first. "Weights" says whether you can download it.

| Model | Released | Weights | Size (total / active per token) | Maker price, in / out | What it is |
|---|---|---|---|---|---|
| **DeepSeek V4.1 Flash 1214** | 14 Dec | **open, MIT** | 763B / about 8–16B | $0.15 / $0.60 off-peak, double at peak | New version of the 1017 model already in your order. Adds parallel tool calls. DeepSeek's API name now points to it |
| **Muse Ember 1.1** (Meta) | 8 Dec | closed | not published | $0.07 / $0.35 | New version of Muse Ember, step 5 of your order. Cheaper than 1.0 ($0.10 / $0.50) |
| Ling-3.2-flash (Ant Group) | 7 Dec | open, MIT | not checked | $0.30 / $0.90 | Little independent data |
| Qwen4-35B-A3B (Alibaba) | 3–4 Dec | open, Apache 2.0 | 35B / 3B | hosts $0.02–0.06 / $0.15–0.36 | Small, cheap, fast. Good at tool calls, weak on long tasks |
| **MiniMax M4** | 3 Dec | promised "in the next few weeks" | 2.74T / 66B | $0.80 / $3.10 | Strong on agent tests, slow, only on MiniMax's own API so far |
| GLM-5.4 (Z.ai) | API 2 Dec | weights link on OpenRouter; Artificial Analysis calls it proprietary | not checked | $1.40 / $4.40 | Same price as GLM-5.3, adds vision. Not cheap |
| Amazon Ergo 1.0 | 1 Dec | open (Amazon licence) | 1.1T / 55B | $1.00 / $3.00 | First Amazon open model aimed at coding |
| Step 5 (StepFun) | 30 Nov–1 Dec | weights linked | not checked | $1.00 / $2.70 | Uses few tokens per task |
| ERNIE 5.5 Flash Preview (Baidu) | 24 Nov | open | not checked | not checked | Little independent data |
| Tencent Hy4 and Hy4 Flash | 16 Nov | API only so far | not checked | Flash $0.07 / $0.28 | Hy4 Flash scores low on agent tests |

Sources, all read 16–17 Dec 2026: DeepSeek [release note](https://api-docs.deepseek.com/news/news261214/) and [pricing page](https://api-docs.deepseek.com/quick_start/pricing) (I opened the pricing page myself on 16 Dec) **[vendor]**; [DeepSeek 1214 weights](https://huggingface.co/deepseek-ai/DeepSeek-V4.1-Flash-1214) **[vendor]**; [Dataconomy, 17 Dec](https://dataconomy.com/2026/12/17/deepseek-releases-open-weight-ai-model-trained-on-huawei/) **[source]**; [Artificial Analysis on Muse Ember 1.1, 8 Dec](https://artificialanalysis.ai/articles/muse-ember-1-1) **[source]**; [MarkTechPost on Ember 1.1, 9 Dec](https://www.marktechpost.com/2026/12/09/meta-muse-ember-1-1-release/) **[source]**; [Qwen4-35B-A3B weights](https://huggingface.co/Qwen/Qwen4-35B-A3B) **[vendor]**; [MiniMax pricing](https://platform.minimax.io/docs/guides/pricing) and [M4 repository](https://github.com/MiniMax-AI/MiniMax-M4) **[vendor]**; [Ergo 1.0 launch summary](https://llm-stats.com/blog/research/amazon-ergo-1-0-launch) and [MarkTechPost, 1 Dec](https://www.marktechpost.com/2026/12/01/amazon-ergo-open-weight-coding-model/) **[source]**; [Ling-3.2-flash weights](https://huggingface.co/inclusionAI/Ling-3.2-flash) and [price page](https://developer.ant-ling.com/en/docs/models/price/) **[vendor]**; [ERNIE 5.5 Flash Preview weights](https://huggingface.co/baidu/ERNIE-5.5-Flash-Preview) **[vendor]**; [Hy4 Flash](https://llm-stats.com/models/hy4-flash) **[source]**; OpenRouter pages for [GLM-5.4](https://openrouter.ai/z-ai/glm-5.4) and [Step 5](https://openrouter.ai/models/stepfun/step-5) **[source]**; release trackers [af.net](https://af.net/realtime/ai-model-releases-december-2026/) and [Kilo](https://kilo.ai/new-open-weight-models) **[source]**.

**DeepSeek's time-of-day price.** Peak hours are 01:00–04:00 and 06:00–10:00 UTC, Monday to Friday. That is 03:00–06:00 and 08:00–12:00 in Cairo. **[vendor, read 16 Dec]** This only matters if you call DeepSeek's own API, which section 4 advises against. Other hosts charge the same all day.

**Nothing new from:** Mistral, OpenAI's open models, Google's Gemma, xAI, or Moonshot (Kimi K3.1 Pro is still its newest). No new Qwen "Coder" model since Qwen3-Coder. **[source: the trackers above and [BenchLM's Moonshot page](https://benchlm.ai/moonshot/api-pricing), read 17 Dec]**

**Expected soon:** MiniMax M4 weights ("next few weeks", said in early December); GLM-5.5 (one report says December or early 2027); NVIDIA Nemotron 4 Super (early 2027). **[source; dates are the makers' or reporters' words, so treat them as guesses]**

---

## 2. Price and speed per host

All rows come from OpenRouter's host lists, read on 17 Dec 2026 unless marked. Prices move almost daily, and promotions end without notice. **[source]** "Uptime" is OpenRouter's own figure. "fp8" and "fp4" are ways of shrinking a model to run cheaper; fp4 shrinks it more and can cost quality.

### DeepSeek V4.1 Flash 1214 (34 hosts)

| Host | In / out | tok/s | Notes |
|---|---|---|---|
| **DeepInfra (fp8)** | **$0.098 / $0.294** | 53 (116 on 15 Dec) | 51% promotion, list price $0.20 / $0.60, no end date shown. Same host and price as your current DeepSeek step. 1M max output. Slow on 17 Dec |
| Fireworks | $0.15 / $0.60 | 153–184 | Keeps no prompts by default. **Max output 131K** |
| Baseten | $0.25 / $1.00 | 178–186 | Audited no-retention |
| Modal Fast | $0.25 / $1.00 | 401 | Best price for speed |
| Baseten Fast | $0.50 / $2.00 | 538 | |
| Fireworks Ultrafast | $0.375 / $1.50 | 623 | Fastest |
| DeepSeek (maker) | $0.15 / $0.60, double at peak | 187 | Trains on prompts, see section 4 |
| Relace, Wafer | $0.02–0.10 / $0.40–0.50 | 81–193 | **fp4.** Cheapest, but shrunk further |
| Cohere | $0.10 / $0.50 | 19 | 94.6% uptime. Avoid for now |

Sources: [OpenRouter host list](https://openrouter.ai/deepseek/deepseek-v4.1-flash-1214/providers) (read 17 Dec); [DeepInfra's page](https://deepinfra.com/deepseek-ai/DeepSeek-V4.1-Flash-1214) (16 Dec, gives fp8 and the list price) **[vendor]**; [i10x price survey](https://i10x.ai/news/deepseek-v4-1-flash-1214-pricing-openrouter-30-hosts-agent-job-cost) (data from 15 Dec, gives fp4/fp8 per host); [Requesty](https://www.requesty.ai/blog/deepseek-v4-1-flash-1214) (17 Dec, gives max output per host). All **[source]**.

**Broken tool calls differ by host.** An independent tracker of OpenRouter's error data, over the week to 17 Dec, shows DeepSeek V4.1 Flash producing broken tool calls (bad JSON, unknown tool) on 0.03% to 3.64% of calls depending on host. DeepInfra fp8 was 0.52%; DeepInfra's cheaper "flex" tier was 2.68%. Shrinking to fp4 did not predict errors: Relace's fp4 had 0.11%. **[source: [dottxt provider tracker](https://providers.dottxt.ai/m/deepseek/deepseek-v4.1-flash/), read 17 Dec]** Only parallel tool calls (several tools in one step, new in 1214) need a host that supports them; DeepInfra and Fireworks did not, on 15 Dec. **[source: i10x]**

### Muse Ember 1.1

| Host | In / out | tok/s |
|---|---|---|
| Google Vertex | $0.07 / $0.35 | 308 |
| Meta | $0.07 / $0.35 | 201 |

[OpenRouter page](https://openrouter.ai/meta/muse-ember-1.1), read 17 Dec. **[source]** Muse Ember 1.0 is still listed at $0.10 / $0.50. A free Ember 1.1 appears in search results but I could not open it, so it is unverified.

### Kimi K3.1 Pro (28 hosts)

| Host | In / out | tok/s | Uptime and notes |
|---|---|---|---|
| **Fireworks Spot** | **$1.00 / $5.00** | 55 | 99.2%. Cheapest output. "Spot" is spare capacity |
| **Doubleword** | $1.45 / $7.25 | 105–107 | 100%. Best balance of price, speed and uptime |
| Moonshot (maker) | $2.00 / $10.00 | 33 | Your 27 Nov deployment. Slow. Trains on prompts |
| PrimaLabs Fast | $2.50 / $12.00 | 166 | Fastest |
| Fireworks (standard) | $2.00 / $10.00 | 58–94 | **87–90% uptime. Avoid** |
| Relace Prime, Wafer | about $0.20 / $8.00 | 77–110 | Input almost free, which suits long agent loops that resend history |

[OpenRouter host list](https://openrouter.ai/moonshotai/kimi-k3.1-pro/providers), read 17 Dec. **[source]**

Moonshot runs its own check of hosts ("Kimi Vendor Verifier"). For K3.1 Pro, tool-call accuracy was 0.972 at Moonshot itself, 0.986 at Fireworks, 0.998 at Together and 1.0 at Modal. Doubleword was not among the hosts I saw on its list. **[vendor: [Kimi Vendor Verifier](https://github.com/MoonshotAI/Kimi-Vendor-Verifier), read 17 Dec]**

### Qwen4-35B-A3B and the old Qwen3.8-27B

| Model and host | In / out | tok/s |
|---|---|---|
| Qwen4-35B-A3B, DeepInfra / Modal and others | $0.06 / $0.35–0.36 | 78–173 |
| Qwen4-35B-A3B, Makora | $0.06 / $0.35 | 222 |
| Qwen4-35B-A3B, Venice (50% off) | $0.02 / $0.15 | 128 |
| Qwen3.8-27B, Chutes (in your bench) | $0.06 / $1.25 | 41 |
| Qwen3.8-27B, Cerebras | $0.99 / $1.49 | 642 |

OpenRouter pages for [Qwen4-35B-A3B](https://openrouter.ai/qwen/qwen4-35b-a3b/providers) and [Qwen3.8-27B](https://openrouter.ai/qwen/qwen3.8-27b/providers), read 17 Dec. **[source]**

### The rest, in brief

| Model | Cheapest sensible host, in / out | Speed | Comment |
|---|---|---|---|
| MiniMax M4 | only MiniMax, $0.80 / $3.10 | 66 tok/s | Single host, see section 4 |
| GLM-5.4 | Modal, $1.40 / $4.40 | 209 tok/s | Maker price everywhere |
| GLM-5.3 Flash (in your order, demoted) | Doubleword $0.10 / $0.34, or Friendli at maker price $0.15 / $0.50 | 240 tok/s | Cheaper hosts than on 27 Nov |
| MiniMax M3.1 Flash (in your order, demoted) | ModelRun $0.09 / $0.45 | 108 tok/s | |
| Step 5 | StepFun or Together, $1.00 / $2.70 | 91–200 tok/s | |
| Nemotron 3 Ultra (NVIDIA) | Fireworks Spot $0.30 / $1.20; free on OpenRouter | 106 tok/s | Free version: see section 4 |
| Mistral Large 4 | only Mistral, $0.70 / $2.10 | 84 tok/s | |

Source: the matching OpenRouter model pages, read 16–17 Dec. **[source]**

### Free routes

- **OpenRouter free models:** 20 requests a minute and 50 a day (1,000 a day once you have bought $10 of credit). The coding-relevant free models are NVIDIA's Nemotron family and Particle-1 (a coding fine-tune of DeepSeek). No free DeepSeek, GLM, Kimi or MiniMax. **[source: [BetterClaw's list](https://www.betterclaw.io/blog/openrouter-free-models), checked 7–8 Dec]**
- **NVIDIA's free catalogue (build.nvidia.com):** about 40 requests a minute. Free now: GLM-5.3 Flash, MiniMax M3.1 Flash, Kimi K3.1 Pro, Nemotron 3 Ultra, Step 5 Preview, Mistral Large 4. DeepSeek V4 left the free list between August and November. **[source: [AgentDeals](https://agentdeals.dev/vendor/nvidia-nim), verified 16 Dec]**
- **Google's free Gemini API tier:** Gemini 4 Hydrogen, offload's step 1. Not re-checked here; see brief 12.

Every free route above trains on what you send or forbids confidential material. Section 4 has the detail.

---

## 3. Independent tests of agentic coding

### The main tables

The most useful public test for your question is **Terminal-Bench 4.1**: 66 to 89 real tasks done in a terminal, each needing many commands and checks. Two independent groups run it, with different tools around the model, so their numbers differ.

- **Vals** runs every model with the same simple agent (mini-swe-agent), three times each, and reports the average and the cost per task. That makes models comparable with each other. **[source: [Vals Terminal-Bench 4.1](https://www.vals.ai/benchmarks/terminal-bench-4-1), page updated 14 Dec, read by me 17 Dec]**
- **Artificial Analysis** runs its own harness and also publishes a "Coding Agent Index" where each model may use its maker's own agent. **[source: [Artificial Analysis coding agents](https://artificialanalysis.ai/agents/coding-agents) and its TB 4.1 board as mirrored by [BenchLeader](https://www.benchleader.com/benchmarks/aa_terminalbench_41), snapshot 17 Dec]**
- **Pydantic AI** runs a smaller private test of tool calling: 10 cases, one run each. **[source: [Pydantic AI benchmark](https://pydantic.dev/models/benchmarks/pydantic_ai/), updated 14 Dec, read 17 Dec]**

| Model | Vals TB 4.1 (% solved) | Vals cost per task | Vals time | Artificial Analysis TB 4.1 | AA Coding Agent Index | Pydantic tool calling |
|---|---|---|---|---|---|---|
| *Opus 5.5, for reference* | *62.1%* | *$13.48* | | | | |
| *Sonnet 5.5, for reference* | *63.6%* | *$10.75* | | | | |
| **Kimi K3.1 Pro** | **64.1%** | $4.57 | 49 min | **68.2%** | 49 | 76.2% |
| GPT-6.2 Sol | 58.1% | $1.13 | | | | |
| Gemini 4 Hydrogen | 53.5% | $7.56 | | 56.1% | | 84.3% |
| GPT-6.1 Terra | 51.0% | $2.16 | | 56.6% | | 74.5% |
| Qwen 4 Max (closed) | 49.5% | $3.90 | | 47.5% | | |
| Amazon Ergo 1.0 | 49.0% | $2.43 | | 49.0% | | |
| **Muse Ember 1.1** | **45.0%** | **$0.12** | 33 min | 54.0% | 46 | 73.1% |
| **DeepSeek V4.1 Flash 1214** | **45.0%** | **$0.68** | 37 min | 53.0% | 49 | 76.3% |
| MiniMax M4 | 45.0% | $3.65 | 1 h 36 min | 56.1% | not found | 71.3% |
| Muse Ember 1.0 (in your order) | 41.4% | $0.22 | | | | |
| GLM-5.4 | 39.9% | $4.86 | | 46.5% | | 64.6% |
| Tencent Hy4 | 38.4% | $1.28 | | | | |
| GLM-5.3 Flash (in your order) | 37.4% | $1.22 | | 32.8% | | 59.9% |
| Haiku 5.5 (in your order) | 35.9% | $3.12 | | | 37 | 58.9% |
| Step 5 Preview | 31.3% | | | | | |
| DeepSeek V4.1 Flash 1017 (in your order) | 30.3% | $0.54 | | 32.3% | 37 | 67.0% |
| Mistral Large 4 | 26.3% | | | | | |
| MiniMax M3.1 Flash (in your order) | 25.8% | $0.73 | | | | 70.9% |
| Qwen4-35B-A3B | | | | 21.2% | | 65.4% |
| Qwen3.8-27B (in your bench) | | | | | | 56.9% |
| GPT-6 Luna (in your order) | | | | | 31 | 58.4% |
| Tencent Hy4 Flash | 14.1% | $0.10 | | | | |

Blank means no result published. The 1214 Artificial Analysis numbers come from AlphaSignal's report of AA's results ([15 Dec](https://alphasignal.ai/news/deepseek-v4-1-flash-jumps-9-points-but-burns-50-more-tokens)), and its Coding Agent Index score of 49 was in DeepSeek's own agent. Muse Ember 1.1's 46 was in Meta's own agent. MiniMax M4 numbers come from AlphaSignal's report ([4 Dec](https://alphasignal.ai/news/minimax-m4-matches-kimi-s-score-at-half-the-cost)). **[source]**

**What the table says.** **[guess, from the numbers above]**
- **DeepSeek 1214 and Muse Ember 1.1 are the two new cheap models that matter.** Both moved up a class: from about 30–41% to 45% on Vals, from about 32% to 53–54% on Artificial Analysis. On Vals, Ember 1.1 solves the same share as 1214 for a sixth of the cost per task.
- **Kimi K3.1 Pro is the only cheap-ish model level with Claude on agentic work.** It solved more than Opus 5.5 on Vals at about a third of Opus's cost per task. It is "cheap" only next to Claude: $4.57 a task is 38 times Ember 1.1.
- **GPT-6.2 Sol is a quiet bargain** at 58% for $1.13 a task. That belongs to brief 11.
- **MiniMax M4 is strong but slow and pricey per task.** It thinks a lot: Artificial Analysis says it uses 2.1 times Kimi's output tokens.
- **Haiku 5.5 is weaker on agent work than the new cheap models** and costs more per task.

### Smaller and vendor tests

| Test | Who runs it | What it found | Weight |
|---|---|---|---|
| [Kodus code review](https://kodus.io/en/open-source-llms-for-code-review/), 30 pull requests, 245 known bugs, updated 14 Dec | code-review vendor | Share of known bugs found: Kimi K3.1 Pro 51.8%, DeepSeek 1214 37.5% ($0.136 per pull request), GLM-5.3 35.1%, Qwen3.8-27B 18.8%. DeepSeek 1214 also left 47 comments out of 139 that matched no bug. | **[vendor]**, one run each, ±10–20 points |
| [Bito long sessions](https://bito.ai/blog/best-open-weight-model-for-coding-kimi-k3-1-pro-glm-5-3-deepseek/), updated 11 Nov | code-review vendor | On 5- and 20-turn sessions, DeepSeek 1017 73.2%, GLM-5.3 66.2%, Kimi K3.1 Pro 59.3% (weakest over long sessions), Opus 5.5 86.9%. A 20-turn session cost $3.28 with DeepSeek and $149.86 with Kimi, because Kimi resent the whole history each turn. | **[vendor]**, older models |
| [MaxxBench](https://agentspulse.github.io/tutorials/best-open-weight-models/), 89 agent tasks with the spec slightly changed, Oct–Nov | independent | Open models lost 8 to 18 points when the task wording changed (DeepSeek 1017 lost 18). Opus 5.5 lost 2.2. Suggests open models partly learned the public tests. | **[source]** |
| [Atomic Agent](https://atomicagent.io/blog/minimax-m4/), one task, 13 planted bugs, 3 Dec | blog | MiniMax M4 passed 58–59 of 59 tests in 8.8 minutes for $0.38; Kimi passed all but took 16–29 minutes. | **[source]**, one task |

### Known problems, by model

- **DeepSeek 1214 thinks much longer.** Artificial Analysis says it uses about 50% more output tokens than 1017 (208K against 139K per task on its index) and takes about 33 seconds before the first token. **[source: AlphaSignal, 15 Dec]** Users reported it looping on simple everyday tasks on 16 Dec. **[source: [r/LocalLLaMA via AGI Hunt](https://agihunt.info/en/p/1a27dbe359709a04e3e4ca572a6), anecdotal, unproven]**
- **Muse Ember 1.1 makes things up more often.** Artificial Analysis says its hallucination rate rose from 17.4% to 24.2%. **[source: AA article, 8 Dec]** For bug hunting, that means more false alarms.
- **Kimi K3.1 Pro is slow** (about 160 seconds to first token and 38 minutes per task at Artificial Analysis) and needs temperature 1.0 and top_p 0.95 for reliable tool calls. **[source: [US Tech Automations summary of AA](https://ustechautomations.com/resources/blog/glm-5-4-vs-kimi-k3-1-pro); Kimi Vendor Verifier **[vendor]**]**

### What nobody has measured yet

- **DeepSeek 1214 and MiniMax M4** are not yet on the official Terminal-Bench board, arena.ai's agent leaderboards (last snapshot 22 Nov), SWE-rebench (stuck at July 2026) or the OpenHands index. 1214 has three days of independent data. **[source: those boards, read 17 Dec]**
- **No published test covers PHP work** with any of these models. The newest PHP-framework results are from July 2026 and name no cheap model. **[source: Laravel's own blog posts of [18 Mar](https://laravel.com/blog/which-ai-model-is-best-for-laravel) and [24 Jul](https://laravel.com/blog/idiomatic-laravel-ai-coding-agents) 2026]**
- **The harness matters as much as the model.** Kimi scores 64% with Vals's simple agent, 68% with Artificial Analysis's and 60% inside Claude Code on the official board. Bito saw results move 16 points from a context-window setting alone. **[source]** So these scores rank models roughly; only a bench in your own harness tells you how they do for you.

---

## 4. Which hosts train on prompts or keep them

### Your free routes

| Route | Trains on prompts? | What its terms say | Source |
|---|---|---|---|
| **Google Gemini API, free tier** (offload step 1) | **Yes**, outside the EU, UK and Switzerland | "Google uses the content you submit … to provide, improve, and develop" its products; "human reviewers may read, annotate, and process your API input and output"; "Do not submit sensitive, confidential, or personal information to the Unpaid Services." Paid use is not trained on. | [Gemini API terms](https://ai.google.dev/gemini-api/terms), last updated 28 Apr 2026, read 17 Dec **[vendor]** |
| **NVIDIA build.nvidia.com** (offload step 2) | **Yes** | NVIDIA collects "User Content and Generated Content to improve NVIDIA products and services, including AI models"; you may not "include any confidential information"; trial and evaluation use only. | [NVIDIA API trial terms](https://assets.ngc.nvidia.com/products/api-catalog/legal/NVIDIA%20API%20Trial%20Terms%20of%20Service.pdf), read 17 Dec **[vendor]** |
| **OpenRouter free models** | **Assume yes** | Depends on the host behind each free model. One check in October found 6 of 12 free models served by hosts marked "may train". | [OpenRouter privacy docs](https://openrouter.ai/docs/guides/privacy/provider-logging), read 17 Dec **[vendor]**; developersdigest snapshot of 18 Oct **[source]** |

Egypt is outside the regions where Google's free tier is protected. **[guess, from the terms above]** Brief 42 found the same for Gemini's free tier. Your routing file says secrets, `.env` files and customer data never leave, but ordinary company code does go to steps 1 and 2. Whether that is acceptable is brief 62's question; I flag it because both terms ask in plain words not to send confidential material.

### Paid hosts

| Host | Trains on API prompts? | Keeps prompts? | Where | Verdict for company code |
|---|---|---|---|---|
| **DeepInfra** | No | No, handled in memory | US | **Safe**. On OpenRouter's no-retention list |
| **Fireworks** | No | No by default. Its Responses API stores for 30 days unless you send `store=false` | US | **Safe** |
| **Baseten** | Not stated | No; audited no-retention since 9 Dec | US | **Safe** |
| Together | No | No, for new organisations (check the setting) | US | Safe, but stored prompt samples leaked on 21 Nov 2026 |
| Parasail, Friendli, Cerebras, Groq | No | No (Groq: switch on no-retention) | US | Safe |
| Nebius | No | **Stored by default** (Finland); switch on no-retention | EU | Safe once switched |
| Meta Muse, standard model ids | No | Not stated; no-retention for "qualified accounts" | US | Acceptable. **Discounted ids are trained on** |
| Google Vertex through OpenRouter | No | Prompts flagged for abuse kept up to 90 days | US | Acceptable, not strict no-retention |
| Alibaba Model Studio (international) | No | Up to 30 days; no-retention per workspace | region you pick | Acceptable |
| Z.ai international | No | "Only as necessary" | Singapore | Acceptable |
| Mistral pay-as-you-go | Only if the training toggle is left on | 30 days | France | Acceptable with the toggle off |
| **DeepSeek's own API** | **Likely yes**; OpenRouter blocks it when you refuse paid training | For the life of the account | China | **Avoid** for code. Your general web searches through it are a different matter |
| **Moonshot (Kimi) own API** | **Yes**, unless you have a written agreement | While the account is open | Singapore | **Avoid** |
| **MiniMax own API** | Likely yes ("improve services") | "As long as necessary" | Singapore, stored in US | **Avoid** |
| StepFun | Yes, no opt-out | Not stated | Hong Kong | Avoid |
| Atlas Cloud | No (own models) | Up to 7 days | not stated | Avoid: November incident |
| Chutes, Novita, SambaNova, SiliconFlow, GMI, Xiaomi's API | Unclear | Unclear | various | Not checked well enough to use. Novita misrouted some requests to MiniMax from May to November |

Sources, read 16–17 Dec 2026, all **[vendor]** unless marked: [DeepInfra](https://docs.deepinfra.com/account/data-privacy); [Fireworks](https://docs.fireworks.ai/guides/security_compliance/data_handling); [Baseten](https://www.baseten.co/blog/audited-zero-data-retention-for-inference/); [Together](https://docs.together.ai/docs/zero-data-retention); [Parasail](https://docs.parasail.io/parasail-docs/security-and-account-management/overview); [Friendli](https://friendli.ai/docs/guides/data-handling); [Cerebras](https://www.cerebras.ai/privacy-policy); [Groq](https://console.groq.com/docs/your-data); [Nebius](https://docs.tokenfactory.nebius.com/legal/legal-quick-guide); [Meta Muse](https://enterprise.atmeta.com/muse-models/); [Alibaba Model Studio](https://www.alibabacloud.com/help/en/model-studio/data-retention-policy) (updated 9 Dec 2026); [Z.ai privacy](https://docs.z.ai/legal-agreement/privacy-policy) (5 Dec 2026); [Mistral no-retention](https://docs.mistral.ai/admin/monitor-comply/zero-data-retention) and [terms](https://legal.mistral.ai/terms/commercial-terms-of-service); [DeepSeek privacy policy](https://cdn.deepseek.com/policies/en-US/deepseek-privacy-policy.html) and [platform terms](https://cdn.deepseek.com/policies/en-US/deepseek-open-platform-terms-of-service.html); [Moonshot model-use agreement](https://platform.kimi.ai/docs/agreement/modeluse); [StepFun terms](https://platform.stepfun.ai/docs/en/agreement/userservice); [Atlas Cloud retention](https://atlascloud.ai/data-retention). OpenRouter's block on DeepSeek's own API: an [open-source project's issue report](https://github.com/omnara-ai/omnara/issues/501) from September 2026 **[source]**; your own `pms_deployments.json` records the same block. MiniMax's terms were read through a third-party summary only, because its page did not load **[source]**.

### OpenRouter itself, and what changed in November

- **OpenRouter does not log prompts by default.** It offers account switches to refuse hosts that train on paid prompts and, separately, on free prompts, and a switch to allow only no-retention hosts. A single request can also ask for `provider: {"zdr": true}`. **[vendor: [FAQ](https://openrouter.ai/docs/faq), [no-retention guide](https://openrouter.ai/docs/guides/features/zdr.md), read 17 Dec]**
- **For self-serve accounts, "no-retention" still allows hosts that keep flagged prompts** (Safety Retention, such as Google Vertex). Strict no-retention excludes Vertex, which today serves offload's Muse Ember step. **[vendor]**
- **On 22 Nov 2026 OpenRouter removed 125 host endpoints from its no-retention list and dropped three hosts**, after security research found prompts exposed at several hosts. **[source: [Digital Applied, 27 Nov](https://www.digitalapplied.com/blog/openrouter-125-endpoints-zero-data-retention-incident), secondary report]** So a no-retention label is a promise, not proof.
- OpenRouter publishes its live no-retention list at [this address](https://openrouter.ai/api/v1/endpoints/zdr) (read 17 Dec). It includes DeepSeek V4.1 Flash on DeepInfra, Fireworks, Together, Parasail and Baseten; Kimi K3.1 Pro on Fireworks, Doubleword and others; and Qwen4-35B-A3B on DeepInfra and Modal. No model maker's own API was on the part I read. **[vendor]**

---

## 5. What I tested in a scratch copy

I worked on a copy of your bench results. No model was called.

### 5.1 The 27 Nov "empty answers" were the bench's own output cap

Your routing file says DeepSeek on Fireworks and paid Mistral Large 4 were switched off for "empty answers after thinking until the output limit". In the bench's raw results, all three of DeepSeek-on-Fireworks' empty answers stopped with the reason "length" at exactly 64,000 output tokens, which is the bench's own `max_tokens` setting. DeepSeek on Fireworks thought about twice as long as on DeepInfra: 37,137 output tokens per case on average, against 18,252. Mistral Large 4 had one such cut-off in the five cases it ran; its last three cases were skipped for budget, and its other weak answers were simply wrong. **[measured]**

So for DeepSeek the host did not return empty answers; the model ran out of the room the bench gave it. DeepSeek 1214 thinks about 50% longer than 1017, so on Fireworks it would hit 64,000 tokens more often. **[guess]** Before the next bench, raise the cap to at least 128,000, and record the stop reason so a cut-off is not graded as a miss. Fireworks itself caps DeepSeek's output at 131K. **[source: Requesty, 17 Dec]**

### 5.2 Cost per task on your bench, projected

Method: take each predecessor model's measured tokens per case on your bench, scale output tokens by the growth Artificial Analysis measured for the new version, and price it at today's host price. Check: the script reproduces your bench's measured cost for DeepSeek 1017 ($0.0057), Muse Ember 1.0 ($0.0038) and Kimi K3.1 Pro on Moonshot ($0.0795) exactly. **[measured]** The projections themselves are **[guess]**, because the token growth comes from a different test.

| Model and host | Projected output tokens per case | Projected cost per bench case | Today in your order |
|---|---|---|---|
| Muse Ember 1.1, Vertex or Meta | about 7,800 | **$0.0030** | Ember 1.0: $0.0038 |
| Qwen4-35B-A3B, DeepInfra | about 7,900 (Qwen3.8-27B's) | **$0.0031** | Qwen3.8-27B on Chutes: $0.0100 |
| DeepSeek 1214, DeepInfra fp8 | about 27,300 (largest case about 45,600) | **$0.0084** | 1017: $0.0057 |
| DeepSeek 1214, Fireworks | same | $0.0169 | |
| DeepSeek 1214, Baseten | same | $0.0282 | |
| Kimi K3.1 Pro, Fireworks Spot | about 7,000 | **$0.0397** | Moonshot, switched off: $0.0795 |
| Kimi K3.1 Pro, Doubleword | same | $0.0576 | |

All of these are well under a cent or two per one-shot case. On agentic work the gap is much wider: Vals measured $0.12 a task for Ember 1.1, $0.68 for DeepSeek 1214 and $4.57 for Kimi at Moonshot's price. **[source: Vals, 14 Dec]**

### 5.3 The proposed candidate entries fit offload's file

I wrote the six entries in section 6 in the same shape as your `candidates.json` (the keys `model`, `host`, `price`, `why`, `added`, `status`, `notes`), merged them into a copy of the file, and checked that every entry has exactly those keys and that no model appears twice. **[measured]** The live file was not changed.

---

## 6. The shortlist, ready for offload's candidate list

Bench these four, in this order. **[guess, built on sections 2–5]**

1. **DeepSeek V4.1 Flash 1214 on DeepInfra (fp8), $0.098 / $0.294.** The direct replacement for step 4 of your order: same host, same price, much stronger on agent tests (Vals 30% to 45%). Its risks are longer thinking (slower, costlier, may hit your output cap) and the looping reports. Also run it once on Fireworks ($0.15 / $0.60, about three times faster today), to see whether the host changes the answers.
2. **Muse Ember 1.1, $0.07 / $0.35.** The direct replacement for step 5: cheaper than 1.0 and stronger, and the cheapest model per agentic task on Vals by far. Watch its false alarms, given the higher hallucination rate. Meta's own endpoint is the stricter choice on data; Vertex keeps flagged prompts up to 90 days.
3. **Kimi K3.1 Pro on Fireworks Spot, $1.00 / $5.00, for building cases only.** You switched it off on 27 Nov for review, and the review tests still say it is not worth the price there. It is the only cheap model level with Claude on agentic building, so it is the one to try if offload ever takes on multi-step coding. Cap spend per task, and use Doubleword if Spot capacity is unreliable.
4. **Qwen4-35B-A3B on DeepInfra, $0.06 / $0.36, for small jobs only** (read, summarise, extract). A third of Qwen3.8-27B's cost on your bench and better at tool calls. It is weak on long tasks, so keep it out of bug hunting.

Watch, do not bench yet: **MiniMax M4** (only host trains; wait for weights and a no-retention host), **Amazon Ergo 1.0** (between Ember and Kimi in strength and price; hosts not checked), **GLM-5.4** (expensive for its score), **Step 5** (few tokens per task, but its own host trains; Together also serves it).

Drop from the order: nothing yet. Keep GLM-5.3 Flash and MiniMax M3.1 Flash demoted. Their agentic scores (37% and 26% on Vals) are below the two new cheap models.

**Ready to paste into `candidates.json`** (append to the `candidates` list; all `status: "watch"`; host slugs for Meta, Doubleword and Fireworks Spot on OpenRouter were not verified):

```json
[
  {"model": "deepseek/deepseek-v4.1-flash-1214", "host": "deepinfra/fp8", "price": [0.098, 0.294],
   "why": "Bench first. Successor of the 1017 model already in the order (MIT weights). Independent agentic scores jumped: Vals Terminal-Bench 4.1 30.3% -> 44.95% at $0.68 per test; Artificial Analysis Terminal-Bench 4.1 32% -> 53%. Uses about 1.5x the output tokens of 1017.",
   "added": "2026-12-17", "status": "watch",
   "notes": "DeepInfra price is a 51% promo (list $0.20/$0.60) with no end date; speed fell to 53 tok/s on 17 Dec. Also bench one fast no-retention host (Fireworks $0.15/$0.60, 150-180 tok/s, 131K max output) to see whether the host changes results. Raise the bench's 64k max_tokens. Never the DeepSeek first-party API (OpenRouter flags it as training on paid prompts)."},
  {"model": "meta/muse-ember-1.1", "host": "google-vertex/global", "price": [0.07, 0.35],
   "why": "Bench second. Successor of Muse Ember 1.0 (7.5/8 on the 27 Nov bench). Ties DeepSeek 1214 on Vals Terminal-Bench 4.1 (44.95%) at $0.12 per test, the cheapest per task of any capable model. Closed weights.",
   "added": "2026-12-17", "status": "watch",
   "notes": "Standard model ids only: Meta's discounted ids may be trained on. On OpenRouter, Vertex endpoints need Safety Retention (flagged prompts kept up to 90 days); Meta's own endpoint ($0.07/$0.35, 201 tok/s) is the stricter choice. Artificial Analysis says its hallucination rate rose from 17.4% to 24.2%, so watch false alarms."},
  {"model": "moonshotai/kimi-k3.1-pro", "host": "fireworks (spot)", "price": [1.00, 5.00],
   "why": "Bench third, only on building (agentic, many tool calls) cases, not review. Best open-weight model on every independent agentic test: Vals Terminal-Bench 4.1 64.1% (Opus 5.5: 62.1%), Artificial Analysis 68.2%. Switched off on 27 Nov for review cases (3/4 at $0.08/task); building is a different job.",
   "added": "2026-12-17", "status": "watch",
   "notes": "Expensive per agentic task ($4.57 per Vals test at maker price) and slow. Fireworks Spot is the cheapest host ($1/$5, 55 tok/s, 99.2% uptime); Fireworks passes Moonshot's Kimi Vendor Verifier (tool calls 0.986) and keeps no prompts by default. Avoid Fireworks' standard Kimi endpoint (87-90% uptime). Fallback: Doubleword $1.45/$7.25, about 105 tok/s, on OpenRouter's no-retention list but not in the verifier. Use temperature 1.0, top_p 0.95. Cap spend per task. OpenRouter slug for the Spot tier not verified."},
  {"model": "qwen/qwen4-35b-a3b", "host": "deepinfra", "price": [0.06, 0.36],
   "why": "Bench fourth, for the small-jobs lane only (read, summarise, extract). Apache 2.0, 3B active parameters. Pydantic AI tool calling 65.4% vs 56.9% for Qwen3.8-27B; weak on long agentic tasks (Artificial Analysis Terminal-Bench 4.1 21.2%).",
   "added": "2026-12-17", "status": "watch",
   "notes": "Would replace qwen3.8-27b@chutes (output $1.25 -> $0.36 per million). DeepInfra is on OpenRouter's no-retention list for this model."},
  {"model": "minimax/minimax-m4", "host": null, "price": [0.80, 3.10],
   "why": "Do not bench yet: the only host is MiniMax's own API, whose terms let it use prompts to improve its services. Artificial Analysis Terminal-Bench 4.1 56.1% (max effort); Vals 44.95% at $3.65 per test, slowest at 1h36m.",
   "added": "2026-12-17", "status": "watch",
   "notes": "Revisit when weights are out and a no-retention host serves it (MiniMax said 'next few weeks' in early Dec)."},
  {"model": "amazon/ergo-1.0", "host": null, "price": [1.00, 3.00],
   "why": "Watch. Open weights, US maker. Vals Terminal-Bench 4.1 48.99% at $2.43 per test, Artificial Analysis 49.0%. Kimi is stronger for about twice the per-test cost.",
   "added": "2026-12-17", "status": "watch", "notes": "Hosts and their data terms not checked in this research."}
]
```

---

## 7. What to do next, what I could not find out, and which briefs should know

### What to do next

1. **Decide what code may go to free tiers** (brief 62). Until then, consider sending only public text to offload steps 1 and 2, since both terms ask for no confidential material and say they train.
2. **In your OpenRouter account,** switch on "refuse hosts that train" for both paid and free models, and decide whether to allow only strict no-retention hosts. Strict would drop the Vertex route for Muse Ember; Meta's own endpoint is the alternative.
3. **Fix the bench before re-running it:** raise `max_tokens` from 64,000 to at least 128,000 and record each answer's stop reason.
4. **Make the next bench agentic,** with the model working in a scratch repository through tool calls, because that is what the public tests measure and what your 27 Nov bench could not. Brief 43 explains how many cases you need; eight cannot separate models that all score 7 of 8.
5. **Bench the four in section 6** on the same cases, DeepSeek 1214 and Muse Ember 1.1 first, since each would replace a step you already use.
6. **Watch for:** MiniMax M4 weights, a no-retention host for M4, the end of DeepInfra's 51% promotion on DeepSeek, and DeepSeek 1214 appearing on SWE-rebench or the official Terminal-Bench board.

### What I could not find out

- **OpenRouter's live model list** could not be fetched from this machine (the network blocked it), so all OpenRouter figures come from its web pages, read 16–17 Dec.
- **Host speed is a snapshot.** DeepInfra's DeepSeek speed halved between 15 and 17 Dec. I could not measure speed myself without calling a paid API.
- **Data terms I could not read in full:** MiniMax, Novita, GMI and Xiaomi (pages did not load; read through summaries or not at all), Doubleword's own policy, Amazon Bedrock for Ergo, OpenRouter's per-host policy table (drawn by script and not readable here).
- **No independent agentic result yet** for DeepSeek 1214 on the official Terminal-Bench board, SWE-rebench or OpenHands, and none at all for M4's Coding Agent Index. Nothing for PHP.
- **Not covered:** arena.ai's ranking method, the LMArena web-development board, any Qwen4 Coder (none found), and independent tests of Nemotron 3 Ultra.
- **Whether offload's free Gemini key is on the unpaid tier.** Your deployments file says the free config key is the one to run, which I read as the unpaid tier, but I did not see offload's code.

### Which other briefs should know

- **90 (routing rulebook):** it waits on this brief for the free-model status. My answer: free models only for public text until brief 62 decides, because the free tiers in use train on prompts. If cheap paid models stand in, DeepSeek 1214 and Muse Ember 1.1 are the candidates.
- **62 (what leaves my machine):** section 4 is the evidence it needs: the free Gemini and NVIDIA terms, DeepSeek's and Moonshot's own APIs, and OpenRouter's November clean-up.
- **43 (testing models on my own code):** raise the output cap and record stop reasons; DeepSeek's 27 Nov failures on Fireworks were cap hits, not empty answers.
- **11 (OpenAI models):** GPT-6.2 Sol solved 58% of Vals's agent tasks at $1.13 each, cheaper per task than any Claude or Gemini model there.
- **12 (Google models):** Gemini's free API tier trains on prompts outside the EU, UK and Switzerland.
- **14 (free access):** the free route list in section 2 and the training terms in section 4.

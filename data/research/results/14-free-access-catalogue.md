# 14 · Every free way to run a coding model, with its limits

> **Read this first**
> 1. The best free agent (one that edits files) is still **OpenCode with its built-in free models**, run as `opencode run`. Use **DeepSeek V4.1 Flash Free** first: it is now DeepSeek's 14 Dec snapshot, and it is one of only two free models there that are not kept or trained on. Its free period has run 9 weeks with no end date. Similar free offers there lasted 1 to 4 months, so plan for it to end some time in Jan to Feb 2027 without notice.
> 2. Several free routes `offload` relies on have shrunk or died since 11 Dec. **Groq now gives 100 requests a day per model, not 1,000.** Two of the six free agent models are gone: `opencode/beam-free` and the OpenRouter ERNIE model. Google's free model list has moved on. Gemini CLI's free tier, GitHub Models and Cerebras' free tier ended earlier in 2026.
> 3. New free agents worth a trial are **Antigravity CLI** (Google, replaces Gemini CLI), **GitHub Copilot CLI** on Copilot Free, and **Codex CLI** with a free ChatGPT account. All three train on your prompts by default, and none publishes its quota. The 14 changes to make to `offload` are listed in section 6.

Written 17 Dec 2026. Every source was checked on 17 Dec 2026 unless a date is given. Free tiers change weekly, so re-check anything older than a month before relying on it.

**How to read the labels**
- **measured**: I saw it myself, either on the vendor's live data (for example OpenCode's public model list or OpenRouter's endpoint list) or by running `offload` in a scratch copy.
- **vendor**: the vendor's own page says so. The link is given.
- **third-party**: a blog, forum or tracker says so. The link and date are given.
- **guess**: my own reasoning.

**What I could and could not do.** I could not run `offload limits` or `offload models` on your machine, and I did not use any of your keys. Instead I ran the copy of `offload` and its config that is saved in the `claude-config` repo, last collected on 11 Dec 2026. I ran it in a scratch home folder, with a fake `opencode` program standing in for the real one. I signed up for nothing and called no paid service. The network here blocks direct calls to the providers, so every vendor fact comes from reading their public pages.

---

## 1. The catalogue, most useful first

"Useful" here weighs four things in order: free capacity you can actually use, whether a script can drive it, quality for coding, and how the vendor handles your prompts. For each route the table also says whether it can be an **agent** (edits files and runs commands) or is **one-shot** (answers one prompt).

| # | Route | Free model(s) worth using | Limits | Prompts kept or trained on? | Script? | Agent or one-shot |
|---|---|---|---|---|---|---|
| 1 | **OpenCode built-in free models** (`opencode run -m opencode/<id>`) | `deepseek-v4.1-flash-free` (now the 1214 snapshot; 200K context, 32K output), `hy4-flash-free` (Tencent; 1M context, 65K output). Also `mimo-v2.6-flash-free`, `big-pickle`, `iceman-free`, `flint-v1.1-free`, `nemotron-3.5-*-free`, `subq-savant-1.4-free`. Full list in 2.1 | No published caps. Users report "Free usage exceeded" after some turns and instant 429 errors from VPN or WARP addresses (third-party). SubQ Savant has its own daily cap (vendor) | **DeepSeek Free and Hy4 Free: zero retention, no training** (vendor). Big Pickle, Iceman and Tidepool are kept and trained on. Flint is kept 30 days and may be trained on. Nemotron is logged by NVIDIA | **Only through the `opencode` program.** "Free-tier chat models require OpenCode" (vendor); direct HTTP calls get a 403 `FreeTierError` (third-party) | **Agent** |
| 2 | **NVIDIA API** (`integrate.api.nvidia.com`, your existing key) | `nvidia/nemotron-3-ultra-550b-a55b` (1M), `poolside/laguna-xs-2.1`, `minimaxai/minimax-m3.1-flash`, `nvidia/nemotron-3.5-*`, `stepfun-ai/step-5-preview` | 40 requests a minute (NVIDIA forum moderator). **No NVIDIA source for the "10,000/day" in your config**; one article quotes NVIDIA as saying there is no daily cap | **NVIDIA may use prompts and answers to improve its products and models.** Trial use only (vendor terms, 19 Sep 2025) | Yes, OpenAI-compatible with tool calls | One-shot in `offload`; can also drive an agent |
| 3 | **Gemini API free tier** (`generativelanguage.googleapis.com`) | `gemini-4-hydrogen` (1M), **`gemini-3.8-flash`** (new to you; Google calls it its best Flash for long software work), `gemini-3.6-flash`, `gemini-3.5-flash-lite` | Google no longer publishes per-model free numbers. Your own numbers are only on the AI Studio rate-limit page after you log in (vendor). Forum users report 20 requests a day on 3.8 Flash (third-party, Sep 2026) | **Yes: used to improve Google products, and human reviewers may read them** (vendor terms) | Yes, OpenAI-compatible | One-shot; can also drive an agent |
| 4 | **Antigravity CLI** (`agy -p`, Google; replaced Gemini CLI on 18 Jun 2026) | Gemini 4 Hydrogen only | "Baseline agent quota refreshed weekly"; no number published (vendor) | **Yes**, unless you turn Telemetry off in settings; staff may review (vendor) | Yes: `agy -p "…" --output-format json` | **Agent** |
| 5 | **GitHub Copilot Free** (`copilot -p … -s`) | Automatic model choice only; you cannot pick one (vendor) | 2,000 completions a month. Chat and agent use come from an unpublished allowance of "AI credits" (vendor) | **Yes since 24 Apr 2026, unless you opt out** in Copilot settings (vendor) | Yes: `copilot -p` with `COPILOT_GITHUB_TOKEN` | **Agent** |
| 6 | **Codex with a free ChatGPT account** (`codex exec`) | GPT-6 Luna, "subject to rollout" (vendor) | No numbers; shown only on your usage dashboard (vendor). Codex Cloud is not included | **Yes, unless you opt out** in data controls (vendor) | `codex exec` exists. Whether a free sign-in may use it is not stated (guess: yes) | **Agent** |
| 7 | **Kilo Code CLI** (`kilo run --auto`) | `kilo-auto/free` router, plus Nemotron 3.5 Super VL and Nemotron 3 Ultra marked free | Not published; "may be rate limited by their upstream provider" (vendor) | Free routing "may route your requests to providers that log prompts and … use them" (vendor) | Yes | **Agent**. Needs a free Kilo account, no card |
| 8 | **OpenRouter `:free` models** | `nvidia/nemotron-3-ultra-550b-a55b:free`, `z-ai/glm-5.3:free` (1M), `recursive/flint-v1.1:free` (built for coding agents), `google/gemma-4-31b-it:free` | 20 a minute. **50 a day, or 1,000 a day once you have ever bought $10 of credit.** Failed calls count (vendor) | Depends on the host: NVIDIA logs; Google keeps 55 days; GLM's host shows no policy | Yes | Either. 50 a day is too few for an agent |
| 9 | **Requesty free models** | Same NVIDIA and Gemma models as above | 200 a day and 20 a minute across all free models; no card (vendor) | "Some providers retain prompts or use them for training" (vendor) | Yes, `https://router.requesty.ai/v1` | Either |
| 10 | **Free chat apps** (copy in, copy out) | AI Studio (Gemini 4 Hydrogen, 1M context), a separate free Claude.ai account (Sonnet 5.5), **Duck.ai** (GPT-6 Luna and Claude Haiku 5.5, no account), DeepSeek chat (V4.1 Flash 1214) | See section 5 | Most train by default. **Duck.ai says it neither stores nor trains** (vendor) | **No**: scripting the web pages breaks their terms (guess, terms not all re-read) | One-shot, by hand |
| 11 | **Groq** | `openai/gpt-oss-120b`, `qwen/qwen3.8-27b` (preview, 16K output), `openai/gpt-oss-20b` | **Now 10 a minute, 100 a day, 8,000 tokens a minute, 200,000 tokens a day per model** (vendor page; cut on 14 Dec 2026 per a 7 Dec article) | Not kept by default; abuse logs up to 30 days (vendor) | Yes | One-shot for tiny jobs only |
| 12 | **Kiro Free** (AWS) and **Amazon Q Developer Free** | Kiro: open-weight models and Claude Sonnet 4.5. Q: not named | Kiro: 50 credits a month. Q: 50 agent requests a month (vendor) | Used to improve the service unless you opt out; Kiro Free inputs kept up to 60 days (vendor) | `kiro-cli chat --no-interactive`. Key login is paid-only, so unattended use is unconfirmed | **Agent**, small |
| 13 | **Z.ai API, free Flash models** | `glm-4.7-flash`, `glm-4.5-flash` (GLM-5.3 Flash is paid) | Not published | Privacy policy says API content is not used for training (third-party summary of vendor page) | Yes | Either; older, weaker models |
| 14 | **Cloudflare Workers AI** | `qwen2.5-coder-32b`, `gpt-oss-120b`, `glm-4.7-flash` | 10,000 "neurons" a day, about 100K input plus 60K output tokens on gpt-oss-120b (guess from the price table) | Not checked | Yes | One-shot |
| 15 | **Tiny or trial-only** | Cohere trial (1,000 calls a month), SambaNova (20 a day), OVHcloud anonymous (2 a minute), Pollinations (1 call per 30 s), Cerebras ($5 one-off, card needed, 30 days), Mistral Vibe CLI free mode (small allowance, no API) | | | | Not worth wiring in |

**Gone in 2026 (do not plan around these):**
- **GitHub Models:** fully retired 30 Jul 2026 (vendor).
- **Gemini CLI:** free Google login ended 18 Jun 2026 (vendor).
- **Jules:** read-only since 11 Nov; shuts down 31 Dec 2026 (vendor).
- **Cerebras free tier:** the 1M-tokens-a-day tier is gone (vendor).
- **Mistral free API:** free keys now get HTTP 402 (vendor docs; an older help page disagrees).
- **Qwen Code:** free login ended 15 Apr 2026.
- **iFlow CLI:** stopped 17 Apr 2026.
- **Amp Free:** paused, "We don't intend to bring it back" (vendor).
- **Cline:** new sign-ups closed; credits end 15 Jan 2027 (vendor).
- **Hugging Face:** free monthly credits gone since Oct 2026.
- **Fireworks:** the $1 sign-up credit was dropped.
- **Chutes:** paid only.
- **Anthropic API:** new accounts get no free credits (around 7 Dec 2026).
- **Claude Code:** not included in the Claude Free plan (vendor).

---

## 2. Details per route

### 2.1 OpenCode built-in free models (the "Zen" free list)

Twelve models are free today. Every one is "for a limited time" (vendor, https://opencode.ai/docs/zen, page undated). The context and output sizes come from OpenCode's public model list at `opencode.ai/inference/v1/models` (measured by a research helper, 17 Dec).

| Model id | Maker | Context / output | Data terms (vendor) | Notes |
|---|---|---|---|---|
| `deepseek-v4.1-flash-free` | DeepSeek | 200K / 32K | **Zero retention, no training** | Now the 14 Dec snapshot (see 2.2) |
| `hy4-flash-free` | Tencent | 1M / 65K | **Zero retention, no training** | Free since about 16 Nov |
| `mimo-v2.6-flash-free` | Xiaomi | 200K / 32K | No exception listed, so the default (zero retention) applies | Free since at least 1 Oct |
| `big-pickle` | Undisclosed ("stealth") | 200K / 32K | **May be used to improve the model** | Free for 14+ months. Many reliability complaints from May to Aug |
| `iceman-free` | Stealth | 262K / 131K | **Kept and used to improve the model** | Free since about 17 Nov |
| `tidepool-alpha-free` | Stealth | 1M / 131K (third-party) | **Kept and used** | On the docs page, sometimes missing from the live list |
| `flint-v1.1-free` | Probably Recursive | 262K / 262K | May be used to improve the model; kept 30 days | Since 2 Dec. Built for coding agents |
| `nemotron-3.5-lightning-free`, `nemotron-3.5-super-vl-free` | NVIDIA | 262K / 262K and 1M / 131K | NVIDIA trial: logged, no confidential data | |
| `subq-savant-1.4-free` | Subquadratic | Unclear | Not trained on, but kept and may be reviewed | Has its own daily cap |
| `muse-ember-1.1-free` | Meta | 1M / 270K (third-party) | Not trained on; kept 30 days | "Only available in certain regions"; regions not named, so Egypt is unknown |
| `jev-1.13-free` | TypeSafe AI | n/a | n/a | A "decision" model that returns probabilities. **Not a coding model** |

- **Login:** none is needed for free models inside OpenCode. This is from hands-on tests by Apidog (16 Oct 2026) and BetterClaw (5 Dec), both third-party. Paid models and outside clients need a key.
- **Hiding them:** `OPENCODE_DISABLE_FREE_MODELS=1` hides the free models (vendor).
- **Hosting:** "All our models are hosted in the US and EU" (vendor).
- **VPNs:** avoid one for opencode.ai, because VPN and WARP addresses get instant 429 errors (third-party, GitHub issue #42013).

### 2.2 The DeepSeek V4.1 Flash offer: how long it will last, and what else was free recently (question 5)

- **Start:** 15 Oct 2026, when OpenCode announced it on X (third-party: Apidog, 2 Nov; KuCoin News, 15 Oct).
- **Limits on the free version:** 200K context and 32K output (measured on the public list). The paid version has 1M context and 384K output.
- **It just got an upgrade.** DeepSeek released **V4.1-Flash-1214** on 14 Dec 2026, adding parallel tool calls and open weights (vendor, https://api-docs.deepseek.com/news/news261214/). OpenCode's free id now points to it: the public list shows "DeepSeek V4.1 Flash 1214 Free" with release date 2026-12-14 (measured). Swapping in a newer snapshot suggests the offer is not about to end (guess).
- **No end date has been published.** The previous free DeepSeek model (V4 Flash Free) ran about 3.5 to 4 months and was gone by 21 Aug 2026 (third-party: Apidog; GitHub #43805).
- **Guess:** it lasts into Jan to Feb 2027 and ends without notice. If it ends, the same model costs about $0.10 per million input tokens on DeepInfra, the route you already use.

**What else was free on OpenCode recently** (third-party, mainly the BetterClaw snapshots of 1 Oct to 3 Dec, and dev.to "Model watch", 11 Dec):
- **Beam Free** (Reflection's Beam 1.0, 1M context): free from 16 Oct; removed between 26 Nov and 3 Dec. Still in your config.
- **Seaglass Alpha:** listed 26 Nov to 11 Dec; gone by 17 Dec.
- **GLM-5.3 Flash, Inkling 2 Small and LongCat 2.5:** removed around 24 Nov.
- **Nemotron 3 Ultra Free:** removed around 24 Nov.
- **Flint 40B:** replaced by Flint 1.1 on 2 Dec.
- **Earlier in 2026:** GLM-4.7 and MiniMax M2.1 (ended 23 Jan), MiniMax M2.5 (about Feb to May), DeepSeek V4 Flash (about late Apr to Aug), Grok Code Fast (late 2025 to early 2026).
- **Scale of the churn:** 27 different models were free at some point between 1 Oct and 3 Dec.
- **How long offers last (guess, from the dates above):**
  - Stealth or "alpha" models: about 1 to 6 weeks.
  - Launch offers from named labs: about 1 to 4 months, typically 2 to 3.
  - Big Pickle is the exception: 14 months and counting.
  - Expect the free list to change about once a week.

### 2.3 NVIDIA

- **Limits:** 40 requests a minute (NVIDIA moderator on its forum, 30 May 2026). I found no NVIDIA page giving a daily cap.
- **Data:** the trial terms let NVIDIA use your inputs and outputs "to improve NVIDIA products and services, including AI models", and limit use to testing and evaluation (vendor, API Trial Terms v. 19 Sep 2025).
- **Phone check:** a key needs a phone check by text message. Forum users from Apr to Jun 2026 say Egypt (+20) is not on the list. Your key already works (you benchmarked with it on 23 Nov), so this matters only for a new account.
- **Model ids:**
  - 8 of your 9 ids showed "Free Endpoint: Available", but on page copies from October.
  - **`mistralai/mistral-large-4-1t-a52b` could not be confirmed as free.**
  - A third-party tracker shows NVIDIA removing several free models on 12 and 13 Dec 2026, none of them yours (https://mvalentsev.github.io/awesome-free-ai-coding/providers/nvidia-nim/).
  - Running `offload doctor nvidia` on your machine settles all of this in one minute.

### 2.4 Google

**Free on the API today** (vendor pricing page, https://aistudio.google.com/docs/pricing):

| Model | Status | Note |
|---|---|---|
| `gemini-4-hydrogen` | Free | Since 12 Nov 2026; 1M context |
| `gemini-3.8-flash` | Free | **New to you.** Not in your config |
| `gemini-3.6-flash` | Free | |
| `gemini-3.5-flash-lite` | Free | |
| `gemini-3.1-flash-lite` | Free | Shuts down 7 May 2027 |
| `gemini-3-flash-preview` | Free | Now labelled legacy |
| Gemma 4 | Free | Forum users report a 16,000 tokens-a-minute cap since Jul 2026, which is too small for agents |

- **Not free:** Gemini 4 Neon, Gemini 4 Carbon and 3.1 Pro.
- **`gemini-3.5-flash` is now an alias for `gemini-3.6-flash`** (vendor). That is why your config saw the two sharing one daily pool.
- **`gemini-2.5-flash` and `gemini-2.5-pro`** were retired on 1 Dec 2026 and now route to 3.5 Flash-Lite and 3.8 Flash.
- **No published per-model limits** any more. Your real numbers are on the AI Studio rate-limit page after login.
- **Training:** free use trains Google's models and may be read by human reviewers (vendor terms).
- **Egypt:** on the supported list. Google can still mark one project "free tier not available" (403), and staff say that cannot be appealed (third-party forum).
- **Gemini CLI to Antigravity CLI:** Gemini CLI stopped serving free Google-login users on 18 Jun 2026. It still works with paid API keys (vendor, Google Developers Blog, 19 May 2026). Its replacement is Antigravity CLI (`agy`).
  - Antigravity's free "Individual" plan gives Gemini 4 Hydrogen with "a meaningful quota, refreshed weekly", but no number (vendor, https://antigravity.google/docs/plans).
  - `agy -p` runs it without a person present. `--dangerously-skip-permissions` approves every file write and command, so prefer scoped permissions.
  - It cut quotas twice in 2026 (third-party), so expect small numbers.

### 2.5 GitHub, OpenAI, AWS

- **Copilot Free:**
  - "All plans include Copilot CLI", and Free uses "auto model selection only" (vendor, https://docs.github.com/en/copilot/get-started/plans).
  - Since 1 Jun 2026 all use is billed in AI credits. Free gets an unstated allowance, and the old fallback to free basic models was removed (vendor changelog; heise).
  - GitHub pages disagree on whether the cloud agent is on Free.
  - Training on Free users' prompts has been on since 24 Apr 2026, unless you opt out (vendor, GitHub blog).
- **Codex on ChatGPT Free:**
  - "Codex is included across ChatGPT plans, including Free and Go", but Codex Cloud is not (vendor help article).
  - The model is GPT-6 Luna. No numbers are published.
- **Kiro Free:** 50 credits a month. `kiro-cli chat --no-interactive` exists, but key-based login is for paid plans only.
- **Amazon Q Developer Free:** 50 agent requests a month.

### 2.6 OpenRouter and other gateways

- **Free model limits:** 20 a minute. 50 a day until you have ever bought $10 of credit, then 1,000 a day. The count resets at midnight UTC (vendor, https://openrouter.ai/docs/api-reference/limits.md).
- **Failed calls count** against the daily quota (vendor help centre).
- **A negative balance** can block free models too (vendor).
- **Training setting:** paid and free models have separate "allow providers that may train" settings. With the free one off, the NVIDIA free models cannot be reached.
- **One provider each:** every free model has exactly one provider, so there is no fallback when it is down (third-party, TrueFoundry; matches the endpoint lists).
- **`baidu/ernie-5.5-flash-preview:free` is dead in practice** (measured by a research helper):
  - Its endpoint list is empty (`"endpoints":[]`).
  - It is missing from the live model list and from the 28-model free list.
  - Only its stale marketing page still says "Free".
- **Requesty** is effectively a second free quota for the same NVIDIA and Gemma models: 200 requests a day, no card (vendor, https://docs.requesty.ai/features/free-models.md).

---

## 3. Which free routes can run as an agent (question 3)

**Agents that edit files and run commands, free today:**
- **Free model included:** OpenCode with its free list, Antigravity CLI, Copilot CLI or VS Code agent mode, Codex CLI on ChatGPT Free, Kilo CLI with `kilo-auto/free`, Kiro (50 credits), Amazon Q Developer (50 requests), and Mistral Vibe CLI (tiny allowance).
- **Free API key plugged into a free agent program:** NVIDIA, the Gemini API, OpenRouter `:free` (only realistic after the $10 tier), Requesty, Z.ai Flash or Cloudflare can each drive OpenCode, Kilo, Aider or Crush as a "bring your own key" provider. Groq's 8,000 tokens a minute and 100 requests a day are too small for an agent: one task uses dozens of requests.

**One question at a time only:**
- Every free chat app.
- Groq, in practice.
- Pollinations and OVHcloud's anonymous access (rate limits too low).
- SambaNova (20 a day).
- Gemma 4 on Google (token cap).

---

## 4. What changed for `offload` (question 4)

I ran `offload limits` and `offload models` on the 11 Dec copy of your config in a scratch folder, and compared each entry with what the vendors show today.

| Entry in your config | Status on 17 Dec | Evidence |
|---|---|---|
| `agent_models.free`: `opencode/beam-free` | **Dead.** Removed between 26 Nov and 3 Dec | Not on the vendor page (measured); third-party BetterClaw |
| `agent_models.free`: `openrouter/baidu/ernie-5.5-flash-preview:free` | **Dead.** No provider serves it | Empty endpoint list (measured) |
| `agent_models.free`: `big-pickle`, `deepseek-v4.1-flash-free`, `hy4-flash-free`, `iceman-free` | Live. DeepSeek now serves the 1214 snapshot | Vendor page (measured) |
| Groq limits "1,000 req/day", `rpd: 1000` on 3 models | **Changed to 100 a day**, plus a 200,000 tokens-a-day cap | Vendor rate-limit page; third-party (Activepieces, 7 Dec) dates the cut to 14 Dec |
| `groq/qwen3.8-27b` | Live, but "Preview" with a 16K output cap | Vendor |
| NVIDIA limits "10,000/day" | **Unsourced.** Only 40 a minute is confirmed | Section 2.3 |
| `nvidia/mistral-large-4` | **Probably no longer free** | Section 2.3 |
| Other 8 NVIDIA ids | Probably live (October page copies) | Run `offload doctor nvidia` |
| `google/gemini-3.5-flash` | Now an alias of 3.6 Flash, so it duplicates `google/gemini-3.6-flash` | Vendor |
| `google/gemini-3-flash` (`gemini-3-flash-preview`) | Still free, now "legacy" | Vendor |
| `google/gemini-3.1-flash-lite` | Free; shuts down 7 May 2027 | Vendor |
| Google `rpd` guesses (400 and 20) | Cannot be checked publicly; read your real numbers in AI Studio | Vendor |
| (missing) `gemini-3.8-flash` | **Free, and Google's best Flash for coding** | Vendor |
| `chat_relay.json` → `deepseek-chat` | Model is now V4.1-Flash-1214 | Vendor |
| `chat_relay.json` → `chatgpt` | Web and phone use GPT-5.6 Luna; GPT-6 Luna is only in the desktop app | Vendor |
| `chat_relay.json` → `qwen` | Qwen4-Max free access still unconfirmed. **Qwen Chat's terms reportedly allow non-commercial use only** | Third-party; check before using it for paid work |
| `chat_relay.json` → `zai` | New GLM-5.4 (23 Nov) is confirmed only on the paid Coding Plan | Third-party |
| (missing) Duck.ai | Free GPT-6 Luna and Claude Haiku 5.5, no account, no storage, no training; unpublished daily limit | Vendor |

**Two bugs found by testing in a scratch copy (measured).** I ran `offload agent` against a fake `opencode` program that prints the errors real users report.

1. **A "Free usage exceeded" message is returned as if it were the answer.**
   - What happens: when `opencode` prints `Error: Free usage exceeded, subscribe to Go` on normal output and exits with code 0, `offload` prints that line as the model's answer and stops. It does not try the next model.
   - Why: the error pattern (`PROVIDER_RE`) does not match "usage exceeded", "FreeTierError", "Model not found", "No endpoints found" or "402". I tested the pattern on eight sample messages: it caught "Rate limit exceeded", "Monthly usage limit reached" and "429", and missed the other five.
   - Unknown: whether the real `opencode` exits with code 0 in this case. Removed models usually exit with code 1, which `offload` already handles.
2. **`offload agent --model opencode/big-pickle` is refused** with "free mode only takes free models". The check only accepts ids ending in `-free` or `:free`, and Big Pickle has neither.

---

## 5. Free chat apps (for `offload relay`), short version

Use this to refresh `chat_relay.json`.

**Best picks:**
- **AI Studio:** Gemini 4 Hydrogen with 1M context, for very large reads. Trains on prompts, and human reviewers may read them.
- **A separate free Claude.ai account:** Sonnet 5.5. Anthropic confirms a 5-hour limit; a weekly cap is reported by third parties.
- **Duck.ai:** the only no-account, no-training option with GPT-6 Luna and Claude Haiku 5.5.

**Changes since 27 Nov:**
- **DeepSeek chat** runs the 1214 snapshot. The limit of about 40,000 characters per message is from user reports.
- **ChatGPT Free** uses GPT-5.6 Luna on the web and GPT-6 Luna only in the desktop app.
- **Gemini app** limits are now confirmed by Google's help page: 32K context and "every 5 hours up to a weekly cap". The model free users get is not stated by Google.
- **Phind** shut down in Jan 2026. Drop it.
- **Meta's Muse agent** is US-only.

**Warnings:**
- **Never paste company code into LMArena.** It publishes prompts in public datasets and shares them with model makers, even in "Direct" mode (vendor FAQ).
- Treat every chat app as copy-and-paste only. Scripting their web pages is against most of their terms (guess; I could not re-read every terms page).

---

## 6. Changes to make to `offload`, in order

Nothing below has been applied; this is the list for you to decide on. The bigger items are 1, 2, 4, 5 and 6.

1. **`agent_models.free`:** remove `opencode/beam-free` and `openrouter/baidu/ernie-5.5-flash-preview:free`. Reorder so the models that are not trained on come first:
   - `opencode/deepseek-v4.1-flash-free`
   - `opencode/hy4-flash-free`
   - `opencode/mimo-v2.6-flash-free`
   - `opencode/big-pickle`
   - `opencode/iceman-free`

   Optionally add `opencode/flint-v1.1-free` last.
2. **Fix the error pattern in `cmd_agent`.** Add `usage exceeded|FreeTierError|subscribe to Go|model not found|ProviderModelNotFound|no endpoints found|\b40[23]\b` to `PROVIDER_RE`, so a free-tier refusal moves on to the next model instead of being printed as the answer.
3. **Fix the `--model` check in free mode.** Accept any id listed in `agent_models.free` (so `opencode/big-pickle` works), not only ids ending in `-free` or `:free`.
4. **Add a free-list drift check** (for example `offload doctor --agent`). It would run `opencode models opencode` and flag configured free ids that are missing, plus new free ids. The list changes about weekly, and `doctor` checks API models only today.
5. **Groq:** set `rpd` to 100 on all three models. Add "200K tokens/day" to their `limit_note`, and change the provider `limits` string to "10 req/min, 100 req/day, 8K tokens/min, 200K tokens/day per model (cut 14 Dec 2026)". Their place as "instant answers for tiny jobs" still holds, but they will now run out by mid-day.
6. **Google:**
   - Add `google/gemini-3.8-flash` (`id: gemini-3.8-flash`, `rpd: 20` as an assumption, own pool) and run `offload bench` on it.
   - Remove or disable `google/gemini-3.5-flash`, since it is an alias of 3.6.
   - Mark `google/gemini-3-flash` as legacy.
   - Copy the real per-model numbers from your AI Studio rate-limit page into `rpd`, replacing the 400 and 20 guesses.
7. **NVIDIA:**
   - Change the provider `limits` string to "40 req/min; no published daily cap; trial terms: NVIDIA may use prompts to improve products and models".
   - Run `offload doctor nvidia`, and disable `nvidia/mistral-large-4` if it fails.
8. **`chat_relay.json`:** apply the five changes in section 4, including the Duck.ai entry and the Qwen non-commercial warning. Drop nothing else.
9. **Optional new free agent back ends** for `offload agent --harness`:
   - **Antigravity CLI** (`agy -p … --output-format json`).
   - **Copilot CLI** (`copilot -p … -s`).
   - **Codex CLI on a free ChatGPT account** (`codex exec`).

   Each needs you to create or sign in to the account yourself and choose its privacy setting first. Try them by hand before wiring them in, because none publishes its quota.
10. **Optional:** add OpenRouter `:free` as an `ask` provider for `z-ai/glm-5.3:free` and `recursive/flint-v1.1:free`. Only worth it if you buy the $10 that lifts the cap to 1,000 a day. Otherwise 50 a day, with failures counted, is too few. The NVIDIA models are already reachable directly.
11. **Record training terms per model** in the config, for example a `"trains": true` field. Then the router can keep company code away from models that keep or train on prompts (the NVIDIA trial, Google's free tier, Big Pickle, Iceman), if brief 62 decides it should.
12. **Update `paid/deepseek-v4.1-flash@deepinfra`:** its note names the 1017 snapshot. Check whether DeepInfra now serves 1214 (`deepseek/deepseek-v4.1-flash-1214` or similar) and re-bench if so.
13. **`offload limits`:** print the provider-level `limits` string too. NVIDIA models show "-" today, which hides that NVIDIA's cap is per minute.
14. **Remove from your notes** anything that says GitHub Models, Gemini CLI's free login, Cerebras' free tier or Mistral's free API is available.

---

## 7. What I could not find out

- **Real quotas** for OpenCode's free models, Antigravity's weekly free quota, Copilot Free's AI-credit allowance and Codex Free. None are published. A week of `offload` logs would show the real numbers.
- **What the real `opencode` does on "Free usage exceeded":** whether it exits with code 0 or 1. Run it once on your machine to settle whether bug 1 in section 4 triggers.
- **Whether the 8 NVIDIA model ids are still free today.** My page copies are from October. Run `offload doctor nvidia`.
- **Whether Muse Ember 1.1 Free** on OpenCode is available from Egypt.
- **Qwen Chat and Z.ai:** which models free accounts get. This needs a login, which I did not do.
- **Terms pages** for DeepSeek, Qwen, Kimi, Z.ai and Duck.ai: not re-read, because the page-reading tool hit its hourly limit.
- **Smaller providers:** Moonshot's free trial page, StepFun, Baidu Qianfan, SiliconFlow, Nebius and Hyperbolic were not verified.

## 8. Which other briefs should know

- **13 (open-weight and cheap models):** DeepSeek V4.1 Flash 1214 is out with open weights; Groq and Cerebras free tiers are cut; DeepInfra may need re-pointing to the 1214 snapshot.
- **16 (harnesses compared):** Gemini CLI is replaced by Antigravity CLI; Amp Free is gone; Cline is closing to new users; Copilot CLI and Codex CLI now have free tiers; Kilo has a free router.
- **17 (subscriptions):** OpenCode Go is $10 a month and includes free fallback models; Copilot is billed in AI credits since 1 Jun.
- **62 (what leaves my machine):** see the training column in section 1. Only OpenCode's DeepSeek and Hy4 free models, Groq, Duck.ai and Z.ai's API say they neither keep nor train on prompts. NVIDIA, Google's free tier, Big Pickle, Iceman, Copilot Free and Codex Free all may train by default.
- **12 (Google models):** the free list and the Gemini CLI to Antigravity move in section 2.4.

## Sources (all checked 17 Dec 2026; page dates where shown)

**OpenCode and DeepSeek**
- https://opencode.ai/docs/zen: free list, "Free-tier chat models require OpenCode", privacy exceptions. Undated.
- https://opencode.ai/docs/go: Go prices and free fallbacks. Undated.
- https://apidog.com/blog/deepseek-v4-1-flash-free-opencode/: start date 15 Oct, 200K / 32K, no login needed, 403 outside OpenCode. 2 Nov 2026.
- https://api-docs.deepseek.com/news/news261214/: V4.1-Flash-1214 release. 14 Dec 2026.
- https://www.betterclaw.io/blog/opencode-free-models: free-list snapshots 1 Oct to 3 Dec. 5 Dec 2026.
- https://github.com/anomalyco/opencode/issues/42013: "Free usage exceeded" and VPN 429s. Aug 2026.

**NVIDIA, Groq, Cerebras, SambaNova**
- https://forums.developer.nvidia.com/t/nvidia-nim-faq/300317 and https://forums.developer.nvidia.com/t/request-for-nvidia-nim-api-rate-limit-increase-40-200-rpm/369798: 40 requests a minute.
- https://forums.developer.nvidia.com/t/manual-account-verification-request-country-egypt-not-in-sms-list/371118: Egypt not on the text-message list. 2026.
- https://mvalentsev.github.io/awesome-free-ai-coding/providers/nvidia-nim/: NVIDIA free-set changes through 13 Dec 2026.
- https://console.groq.com/docs/rate-limits: 10 a minute, 100 a day, 8K tokens a minute, 200K tokens a day. Copy of 17 Dec 2026.
- https://www.activepieces.com/blog/groq-free-tier-daily-request-limits-2026-guide: the cut to 100 a day on 14 Dec. 7 Dec 2026.
- https://inference-docs.cerebras.ai/support/rate-limits and the Cerebras pricing page: $5 one-off credit, card needed. Pricing page modified 11 Dec 2026.
- https://docs.sambanova.ai/docs/en/models/rate-limits: 20 a day.

**Google**
- https://aistudio.google.com/docs/pricing, https://aistudio.google.com/docs/rate-limits and https://aistudio.google.com/docs/deprecations: free models, aliases, no published limits.
- https://ai.google.dev/gemini-api/terms: free-tier training and human review.
- https://discuss.ai.google.dev/t/gemini-3-8-flash-free-tier-20-rpd-is-too-limited-for-practical-evaluation/180609: 20 a day on 3.8 Flash. 3 Sep 2026.
- https://developers.googleblog.com/en/an-important-update-transitioning-gemini-cli-to-antigravity-cli/: Gemini CLI free tier ends 18 Jun 2026. 19 May 2026.
- https://antigravity.google/docs/plans, https://antigravity.google/docs/cli/headless and https://antigravity.google/terms: free plan, headless mode, data use.
- https://jules.google/docs/changelog: Jules shutdown.

**GitHub, OpenAI, AWS, Kilo**
- https://docs.github.com/en/copilot/get-started/plans: Free plan contents. Undated, copy of 17 Dec.
- https://docs.github.com/en/copilot/how-tos/copilot-cli/automate-copilot-cli/run-cli-programmatically: `copilot -p`.
- https://blog.github.com/news-insights/company-news/updates-to-github-copilot-interaction-data-usage-policy/: training from 24 Apr 2026.
- https://heise.de/-11275252: AI-credit billing from 1 Jun 2026; free fallback models removed.
- https://github.blog/changelog/2026-07-30-github-models-is-now-retired/: GitHub Models retired.
- https://learn.chatgpt.com/docs/pricing and https://learn.chatgpt.com/docs/developer-commands?surface=cli: Codex on Free, `codex exec`.
- https://kiro.dev/pricing/ and https://kiro.dev/docs/cli/headless/: Kiro Free and headless mode.
- https://kilo.ai/docs/getting-started/using-kilo-for-free and https://kilo.ai/docs/code-with-ai/platforms/cli-reference: Kilo free models and CLI.
- https://ampcode.com/news/amp-free: Amp Free paused.
- https://cline.bot/cline-pass: Cline closing to new users.
- https://github.com/QwenLM/qwen-code: Qwen Code login now needs a subscription.

**Gateways and other hosts**
- https://openrouter.ai/docs/api-reference/limits.md: free-model limits. Undated.
- https://openrouter.ai/baidu/ernie-5.5-flash-preview:free: stale "Free" page; its endpoint list is empty.
- https://openrouter.ai/z-ai/glm-5.3:free: GLM-5.3 free host.
- https://docs.requesty.ai/features/free-models.md: Requesty free models. "Last checked" 17 Dec 2026.
- https://developers.cloudflare.com/workers-ai/platform/pricing/: 10,000 neurons a day. Updated 14 Dec 2026.
- https://docs.z.ai/guides/overview/pricing: free Flash models.
- https://docs.mistral.ai/admin/billing-usage/usage-limits: free mode has no API (HTTP 402).

**Chat apps**
- https://duckduckgo.com/duckduckgo-help-pages/duckai/chat-models: Duck.ai models and privacy.
- https://help.openai.com/en/articles/9275245-chatgpt-free-tier-faq: ChatGPT Free model.
- https://claude.com/pricing: Claude Free contents.

The full notes from the six research areas, about 180 KB with every source and its date, are saved beside this report in the project folder (`workboy-14/findings/`).

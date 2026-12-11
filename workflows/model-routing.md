# Who does what: Claude, free models, paid models, chat apps

> **Read this first.** The routing rules every Claude session follows, with the measured quality and cost behind them.
> **State:** in force since 2026-11-27, after the blind-graded PMS hard bench (8 real bug cases).
> **Next:** review the ranking every two weeks (`offload ranking --write`); see `model-review.md`.

## The ladder (cheapest that does the job correctly)
| Who | Used for | Cost |
|---|---|---|
| Claude Opus, main session | Talking with you, decisions, design, final review | Your weekly limit |
| Opus subagents | Money, auth, permissions, migrations, concurrency, final code review | Your weekly limit (2x Sonnet) |
| Sonnet subagents | Implementing from a clear plan, research in code | Your weekly limit (half of Opus) |
| Haiku subagents | Finding files, running tests | Your weekly limit (tiny) |
| Free models (`offload`) | Reading, summarising, extracting, bug hunting, small code | $0 |
| Cheap paid models (`offload`, paid mode "cheap") | Same jobs when free ones fail or are rate-limited | $0.003 to $0.006 per task |
| DeepSeek with web search (`offload --task web`) | Web research: prices, docs, changelogs, limits | About $0.005 per question |
| GPT-6.1 Terra (paid mode "full", `--hard`) | A precise second opinion: zero false alarms on the bench | About $0.03 per task |
| Free chat apps, by hand (`offload relay`) | Deep Research reports; reads too big for the API | $0, about 5 minutes of your time |

## Order inside `offload` (tried top to bottom, falls back on failure)
1. **Gemini 4 Hydrogen (free):** found 7.5 of 8 bugs. Often busy ("high demand"), then the next model is used.
2. **Other free models** (NVIDIA and Google free tiers).
3. **GPT-6 Luna:** 7 of 8, the fewest false alarms of the cheap models (0.12 per answer), $0.003 per task.
4. **DeepSeek V4.1 Flash on DeepInfra:** 7 of 8 and every fix correct. $0.006 per task; thinks long, so it is slow.
5. **Muse Ember:** 7 of 8, $0.004 per task.
6. **Claude Haiku 5.5:** 7 of 8, 1.5 false alarms per answer, $0.006.
7. **GLM-5.3 Flash and MiniMax M3.1 Flash:** demoted for false alarms (1.5 and 2.4 per answer).

Paid models are used only while the paid mode allows it. The mode is your switch (`offload paid ...`); the "auto" mode follows the weekly budget.

## Switched off (with the reason)
- **Kimi K3.1 Pro:** 3 of 4, $0.08 per task. No better than cheap models at 25 times the price.
- **GPT-6.1 Sol:** replaced by Terra, which was as accurate with zero false alarms.
- **DeepSeek on Fireworks, paid Mistral Large 4:** empty answers after thinking until the output limit.
- **DeepSeek through the direct key:** kept only for web research. DeepInfra is half the price for everything else.

## What the bench could not tell
- **The one hard bug beat everyone:** the Spatie permission cache poisoned by a landlord-model switch. Strong models did no better.
- **The code was handed to the models.** Searching a large repo is still Claude's job.
- **Quality on your real work is measured from now on:** every answer gets rated (`offload feedback`), and the ranking review promotes or demotes models.

## Never sent outside
Secrets, keys, `.env` files, customer or patient data. Auth, permissions, money logic, migrations and the final review of any model-written change stay with Claude.

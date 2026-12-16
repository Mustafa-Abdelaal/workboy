# Free chat apps, used by hand (`offload relay`)

> **Read this first.** Claude can hand you a ready prompt for a free chat app; you paste it in, choose the options it names, and paste the reply back. That costs none of your Claude limit and none of your money.
> **State:** 9 apps researched on 2026-11-27 (`~/.config/offload/chat_relay.json`; sources in `~/.local/share/offload/research/`).
> **Next:** nothing. Claude asks first, and only when it is clearly worth your time.

## When it is worth it (honest view)
- **Deep Research reports:** worth it. One report replaces 100k to 200k tokens of Claude searching and reading. Free allowance is about 5 a month each on ChatGPT and Gemini, a few a day on Qwen, and an unpublished quota on Z.ai.
- **Reads too big for the free API** (over about 150k tokens, like a whole module): AI Studio takes 1M tokens free, with the same Gemini 4 Hydrogen that did best on our bench.
- **Everything else:** usually not worth it. The automatic free and cheap models already do these jobs for $0 to $0.006 without your time.
- **Claude only suggests a relay** when it saves at least $0.50 of Claude work (about 25k Opus tokens), and asks you first.

## How it goes
1. Claude runs `offload relay prep ...`. It writes the prompt to a file, which Claude opens or shows you, and names the app, the model and the options to choose.
2. You paste the prompt (or attach the file), wait for the answer, and copy the whole reply.
3. You paste the reply back into the Claude conversation, or save it to a file. Claude runs `offload relay done <id>`, checks it, and rates it.

## The apps, best first
| App | Free model | Context | Best for |
|---|---|---|---|
| Google AI Studio | Gemini 4 Hydrogen | 1M tokens | Huge reads and reviews |
| Z.ai chat | GLM-5.3 | 1M | Big reads, Deep Research |
| Qwen Chat | Qwen3.8-Max | 1M (attach files) | Big reads, Deep Research |
| Claude.ai, separate free account | Sonnet 5.5 | about 200k | Code review (only with a separate free account) |
| Gemini app | Auto (Hydrogen) | 32k | Deep Research (about 5 a month) |
| ChatGPT | GPT-6 Luna | 27k | Deep Research (5 light ones a month) |
| Perplexity | Auto | small | 1 Research a month, cited answers |
| Kimi | K3.1 Pro (limited) | 128k | Occasional; credit-limited |
| DeepSeek chat | V4.1 Flash | about 40k characters | Rarely: the API costs half a cent anyway |

Skipped: Copilot (4,000-character prompt box), Grok (older unnamed model), Mistral (weak on our bench).
Never relay to your own paid claude.ai accounts: they share your Claude limits.

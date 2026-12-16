# Model review: promotion, demotion, new models

> **Read this first.** How models earn or lose their place, using the data every delegation now logs.
> **State:** logging and ranking live since 2026-11-27. First review due about 2026-12-11.
> **Next:** when `offload` says "ranking review is due", run `offload ranking --write` and decide the suggestions with Claude.

## What gets logged (automatically, every call)
- **Every `offload ask` and `offload relay`:** project, question, task type, model, tokens, cost, time, success or failure.
- **The rating:** after checking an answer, the Claude session runs `offload feedback <id> good|partial|bad|harmful "note"`.
  - **harmful** means the answer was wrong and it misled work or caused an issue.
- **Unrated answers:** `offload pending` lists them.

## The review (`offload ranking --write`, every 14 days)
- **Promote?** At least 10 rated answers, a score of 0.9 or more, nothing harmful: move the model up, or trust it with harder work.
- **Demote?** A score under 0.6 over 5 or more answers, 2 harmful answers, or more than 30% failures: move it down. A score under 0.4 switches it off.
- **Nothing changes by itself.** The report suggests exact config changes; you and Claude decide.
- Reports are saved in `~/.local/share/offload/rankings/`.

## New models
- **Watchlist:** `offload candidates` lists models with online praise that are not yet tested.
  - Add one with `offload candidates add "<model>" --price in,out --why "<praise and links>"`.
- **Testing:** only new models are tested, on the PMS hard bench (`~/.local/share/offload/bench_pms.py`), with a hard dollar cap per run.
  - Results from 2026-11-27 are kept in `~/.local/share/offload/bench-results/2026-11-27-pms-hard/`.
- **Adoption:** a model that matches the current leaders at equal or lower cost gets an entry in the routing order.

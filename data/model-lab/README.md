# model-lab: what I know about models, and my personal setup files

Everything used to rate, test and compare models and agents, plus the other data that lives only on one machine.
This folder is private: it holds company code (test cases, run logs, review data).

## Commands

```bash
python3 ~/Projects/workboy/data/model-lab/sync.py collect           # this machine -> repo, then commit and push
python3 ~/Projects/workboy/data/model-lab/sync.py restore           # repo -> this machine
python3 ~/Projects/workboy/data/model-lab/sync.py restore --force   # also replace files that differ (old ones are backed up)
python3 ~/Projects/workboy/data/model-lab/redact.py scan ~/Projects/workboy   # look for secrets, also inside .gz files
```

`restore` only adds what is missing unless you pass `--force`. Backups go to `~/.local/state/model-lab/backups/`.
When both machines changed the same file, the machine that collects last wins and the other version stays in git
history. So collect, commit and pull before you start working on the other machine.

## What each thing is

| Path | What it is | Lives on a machine at |
|---|---|---|
| `offload/bench-results/` | Raw results of model benchmark runs | `~/.local/share/offload/bench-results/` |
| `offload/pms_cases.json` | Review test cases built from real PMS code | `~/.local/share/offload/` |
| `offload/pms_deployments.json` | Which provider hosts were measured for each model | same |
| `offload/candidates.json` | Models not tested yet (watch list) | same |
| `offload/evidence.jsonl` | One line per judged result: model, kind of task, good or bad. Both directions keep every unique line | same |
| `offload/research/` | Research notes about models | same |
| `offload/ledger/` | What each piece of past work cost, built from this machine's chat transcripts. `work-ledger` rebuilds it, so a rebuild on another machine replaces it | same |
| `usage/<machine>/YYYY-MM.jsonl.gz` | Claude weekly and 5-hour limit readings, one file per month per machine | `~/.local/state/claude-usage/usage.jsonl` |
| `usage/owners.json` | Which account each reading belongs to | `~/.local/state/claude-usage/` |
| `opencode/` | OpenCode settings with every password and token removed | `~/.config/opencode/` (only written when missing) |
| `../run-logs/<repo>/<run>.tar.gz` | Logs and state of every workboy run: prompts, model calls, reports. No source trees. Not restored; unpack one to study it | `<repo>/.git/workboy/runs/<run>/` |
| `../repo-local/<repo>/` | My files inside a repo that git does not track there: CLAUDE.md, settings, RESUME notes, own skills | `~/Projects/<repo>/` (only if the repo is cloned) |
| `../repo-local/links.json` | Folders that are symlinks in a repo, with their targets. In each case `.claude/skills` points at `../.agents/skills`, which that repo tracks or ignores itself; `restore` does not create them | |

Not here on purpose: the `offload` program and its config (in the `claude-config` repo), API keys (`keys.env`),
logins, and SSH keys.

`sync.py` swaps secrets for `__SECRET__` before writing. If a restored file contains that word, fill the value in by hand.

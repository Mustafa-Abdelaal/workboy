### CHANGE MAP

The change makes the overnight scheduler stop handing out OpenRouter free models once this machine has made 900 OpenRouter requests since 00:00 UTC (the account limit is 1,000). It counts the assistant messages OpenCode stored for `openrouter` in its local SQLite DB (opened read-only, 5 s timeout). `rank_models()` drops `openrouter/` models at or past the cap and keeps the even/odd provider rotation. `model_env()` turns an empty list into `"\n"` so `free-agent-run.sh` exits 13 instead of falling back to the whole `free-models.txt`. `status` and the morning report show the count, or say the count is unknown when the DB can't be read. The docs describe the same behaviour.

- `scripts/night.py` — adds `import sqlite3` and `OPENROUTER_DAY_CAP = 900`; new `openrouter_requests_today()` (SQLite count with `json_extract(data,'$.model.providerID')`, `FAKE` override via `NIGHT_FAKE_OPENROUTER`, `None` on `sqlite3.Error`), `rank_models()`, `model_env()`, `openrouter_line()`. `RealEnv.free_models()` now returns `model_env(rank_models(...))`. The free-review step (`freereview` spec) uses `model_env(self.reviewer_models(it))`. `report()` gets an "OpenRouter" line under "## Machine"; `status()` appends `openrouter_line(...)`. `FakeEnv.free_models` is unchanged (fixed list).
- `scripts/night/test_night.py` — adds `from unittest import mock`, `import sqlite3`; new `test_openrouter_cap_leaves_its_models_out` (pure `rank_models`/`model_env`) and `test_openrouter_requests_counted_from_opencode_db` (temp SQLite DB, `FAKE` patched to False, missing-DB → `None`, `openrouter_line` strings).
- `.claude/skills/night/SKILL.md` — the lanes paragraph now says lanes alternate provider and no new step gets OpenRouter past 900 today; `status` shows the count.
- `docs/plans/overnight-v2.md` — Batch 2 note now records the cap as built (2026-11-13), with the 1,015 example and the "not counted" 20/min limit; section 11 says the same.

Risk flags:
- `scripts/night.py:179-197` — opens OpenCode's live DB read-only (`mode=ro`, `timeout=5`). The DB is in WAL mode with `-wal`/`-shm` present now, so OpenCode is writing; any lock wait is up to 5 s and then `None`.
- `scripts/night.py:603` — `RealEnv.free_models` runs the DB query on every call; it is reached from build, fixer/prefix and reviewer spec paths and from `reviewer_models` (`:1584`), so one loop tick can open the DB several times.
- `scripts/night.py:201-208` — `rank_models` changes which models a step receives (the selection path for every free step).
- `scripts/night.py:211-215` — empty-list sentinel `"\n"`: the protection against the runner reading the whole file is entirely in `free-agent-run.sh:202-215`, and no test runs that shell path.
- `scripts/night.py:1796-1802` — build `rc == 13` now also happens at the cap: it retries after `LIMIT_WAIT_S` up to `LIMIT_WAITS` (2) per item and sets global `free_wait_until`. A retry can't clear the cap before 00:00 UTC.
- `scripts/night.py:1503` — the free review gets `"\n"` when the reviewer list is empty (builder's model excluded, or capped), so `rc == 13` reaches `after_freereview` (`:1913`).
- `scripts/night.py:1242` and `:2122` — `report()` is written at `finalize()` and reads "today" then, so a run closed after 00:00 UTC reports the new day's count.
- `scripts/night.py:1485, 1508, 1531` — the cap is applied only when a step starts; a running step keeps its model list, so the count can pass 900 by in-flight steps.
- `scripts/night.py:2163` — `status()` is also called by `cmd_start`/`cmd_resume` (`:2378`), so it opens the DB from the start command too.
- Tests: `scripts/night/test_night.py:838-856` builds a rollback-journal DB, not WAL like the real one; `FakeEnv.free_models` (`night.py:743`) overrides the real method, so no test runs `RealEnv.free_models` with the cap.
- No auth, layout, push/sync, migration or shared-fixture changes.

Not in the diff but relevant:
- `scripts/free-agent-run.sh:202-215` — consumer of `FREE_AGENT_MODEL`; empty-list contract.
- `scripts/free-agent-run.sh:540-561` — mid-run exhaustion also exits 13 (`LIMIT`).
- `docs/plans/free-models.txt` — the roster whose `openrouter/` entries the cap filters.
- `~/.local/share/opencode/opencode.db` (`session_message`: `type`, `time_created`, `data`) — external schema; the repo's test builds its own table.
- `scripts/night/test_night.py` `FakeEnv` (`night.py:612`) — the fake runner that every other test uses.

### CONTEXT PACK

Graphify (`graphify affected`) ran for `openrouter_requests_today`, `rank_models`, `model_env`, `openrouter_line` and `free_models`. Its line numbers are stale (for example it reports `report()` at L3004; the file has it at 2050), and it lists callers that grep does not find (`snapshot`, `follow`, `cmd_finish`, `status_lines`, `try_start`, `spec` at 2262/2085). Grep confirms the direct call sites: `night.py:603`, `:1503`, `:1584` (via `reviewer_models`), `:2122`, `:2163`. `openrouter_line` also reaches `cmd_status` (`:2355`) and `finalize` (`:1242`) indirectly. Excerpts below were read from the file.

#### scripts/night.py:69 — `FAKE` flag, used by `openrouter_requests_today` (`:185`)

```
FAKE = os.environ.get('NIGHT_FAKE') == '1'
```

#### scripts/night.py:123-125 — `now()`, used for the UTC-day start (`:186`)

```
def now():
    return time.time()
```

#### scripts/night.py:599-603 — `RealEnv.free_models`, the only production caller of `rank_models`/`model_env` (changed)

```
    def free_models(self, ordinal):
        """The ranked free models for a lane (rank_models), one per line."""
        path = self.root / 'docs' / 'plans' / 'free-models.txt'
        models = [m for m in (re.sub(r'#.*', '', l).strip() for l in path.read_text().splitlines()) if m]
        return model_env(rank_models(models, ordinal, openrouter_requests_today()))
```

#### scripts/night.py:743-744 — `FakeEnv.free_models`, which overrides the real method in every test

```
    def free_models(self, ordinal):
        return 'fake/model-free\nfake/other-free'
```

#### scripts/night.py:1474-1485 — `spec()` build step: the lane's model list is fixed at step start

```
        if step == 'build':
            plan = Path(d) / 'docs' / 'plans' / f'{it["id"]}.md'
            plan.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(self.idir(it) / 'plan.md', plan)
            if self.env.lane_head(d) == it['base'] and not self.env.lane_dirty(d) \
                    and self.env.main_head() != it['base']:
                self.env.lane_ff(d)          # nothing built yet: start from what landed meanwhile
                it['base'] = self.env.lane_head(d)
            it['start'] = self.env.lane_head(d)
            self.clear_docs_note(it)
            return {'kind': 'free', 'cmd': ['scripts/free-agent-run.sh', it['id']], 'cwd': d,
                    'env': {'FREE_AGENT_LANE': it['lane'], 'FREE_AGENT_MODEL': self.env.free_models(it['ordinal'])}}
```

#### scripts/night.py:1497-1503 — `spec()` free-review step: the changed `model_env` call (`:1503`) and the reviewer list

```
        if step == 'freereview':
            it['review_head'] = self.env.lane_head(d)
            out = self.env.runner_state(it['lane']) / f'{it["id"]}.free-review.md'
            out.unlink(missing_ok=True)
            return {'kind': 'free', 'cwd': d,
                    'cmd': ['scripts/free-agent-run.sh', it['id'], '--review', str(out), '--base', it['start']],
                    'env': {'FREE_AGENT_LANE': it['lane'], 'FREE_AGENT_MODEL': model_env(self.reviewer_models(it))}}
```

#### scripts/night.py:1582-1584 — `reviewer_models`: an empty result becomes `"\n"` through `model_env`, so the `if m` filter here never sees an empty string

```
    def reviewer_models(self, it):
        """The ranked free models minus the builder's: a model does not review its own work."""
        return [m for m in self.env.free_models(it['ordinal'] + 1).splitlines() if m and m != it.get('model')]
```

#### scripts/night.py:1508 and 1531 — other `free_models` callers (prefix/fixer-style free steps; the same call pattern as `:1485`)

```
                    'env': {'FREE_AGENT_LANE': it['lane'], 'FREE_AGENT_MODEL': self.env.free_models(it['ordinal'])}}
                    'env': {'FREE_AGENT_LANE': it['lane'], 'FREE_AGENT_MODEL': self.env.free_models(it['ordinal'])}}
```

#### scripts/night.py:1796-1802 — `after_build` on `rc == 13`: the cap-induced exit goes through here (changed behaviour is in the empty list, not this branch)

```
        elif rc == 13 and not self.env.lane_dirty(d) and self.env.lane_head(d) == it['start'] \
                and it.get('limit_waits', 0) < LIMIT_WAITS:
            it['limit_waits'] = it.get('limit_waits', 0) + 1
            it.update(next='build', wait_until=now() + LIMIT_WAIT_S)
            # Every free model is at its limit: start no new free item meanwhile (they would only plan, then wait).
            self.run['free_wait_until'] = max(self.run.get('free_wait_until', 0), it['wait_until'])
            self.event(it, f'no free model available; retrying at {hhmm(it["wait_until"])}')
```

#### scripts/night.py:1913-1935 — `after_freereview`: how the free review handles `rc == 13`

```
    def after_freereview(self, it, rc, text, res):
        d = it['lane_dir']
        if self.env.lane_dirty(d) or self.env.lane_head(d) != it.get('review_head', self.env.lane_head(d)):
            self.park(it, f'the free reviewer left edits or moved HEAD (it may change nothing); the lane is kept: '
                          f'{text.strip()[-200:]}')
            return
        free = self.env.runner_state(it['lane']) / f'{it["id"]}.free-review.md'
        it['free_reviewed'] = rc == 0
        it['free_findings'] = count_findings(free) if rc == 0 else 0
        m = re.search(r'\bmodel=(\S+)', text)
        if rc == 0:
            it['free_reviewer'] = m.group(1) if m else '?'
        self.event(it, f'free review: {text.strip().splitlines()[0][:160] if text.strip() else rc}')
        # The script's findings and the free reviewer's go to the builder together, for one fix round.
        blocks = [Path(p).read_text() for p in (self.idir(it) / 'mustfail.md', free)
                  if Path(p).exists() and count_findings(p) and (rc == 0 or p != free)]
        if not blocks:
            it['next'] = 'review'
            return
        combined = self.env.runner_state(it['lane']) / f'{it["id"]}.prefix-findings.md'
        combined.write_text('\n\n'.join(blocks))
        it.update(findings=str(combined), prefix_findings=str(combined), next='prefix')
```

#### scripts/night.py:202-215 (in `scripts/free-agent-run.sh`) — the shell side of the empty-list contract (the file is not in the diff)

```
if [ -n "${FREE_AGENT_MODEL:-}" ]; then
  mapfile -t ALL_MODELS <<< "$FREE_AGENT_MODEL"          # one model (or several, one per line) chosen by hand
else
  [ -f docs/plans/free-models.txt ] || refuse "docs/plans/free-models.txt not found"
  mapfile -t ALL_MODELS < <(sed 's/#.*//; s/^[[:space:]]*//; s/[[:space:]]*$//' docs/plans/free-models.txt | grep -v '^$')
fi
CANDIDATES=()
for m in "${ALL_MODELS[@]}"; do
  m="$(printf '%s' "$m" | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
  [ -n "$m" ] || continue
  is_free "$m" || refuse "'$m' is not a free model (its id must end in -free or :free); the free agent never runs on a paid one"
  is_bad "$m" || CANDIDATES+=("$m")
done
[ "${#CANDIDATES[@]}" -gt 0 ] || { echo "LIMIT $ID: every free model in the list failed recently ($BAD_FILE); wait or add one"; exit 13; }
```

Note: `FREE_AGENT_MODEL="\n"` gives `ALL_MODELS=("" "")`, which the loop skips, so `CANDIDATES` is empty and the script exits 13. An unset or empty variable would read the whole `free-models.txt` instead.

#### scripts/night.py:1240-1242 — `finalize()` writes the report, so the "today" count is taken at close time

```
        self.run.update(phase='closed', closed_at=now())
        self.event(None, 'closed')
        (self.dir / 'REPORT.md').write_text(self.report())
```

#### scripts/night.py:2112-2122 — `report()` machine section (the new OpenRouter line is `:2122`)

```
            if it.get('model'):
                models.append(f'- {it["id"]}: built by `{it["model"]}`'
                              + ('' if it['state'] == 'landed' else f', then {it["state"]}'))
            elif it.get('tries', {}).get('build'):
                models.append(f'- {it["id"]}: the free agent did not finish it; '
                              f'{"a Sonnet worker took over" if it.get("built_by") else "nobody finished it"}')
        out += models or ['- No item went through the free agent.']
        peak = r.get('peak', {})
        out += ['', '## Machine', '', f'- Most lanes at once: {peak.get("max_lanes", 0)} (limit '
                f'{r["settings"]["lanes"]}). Lowest free memory seen: {peak.get("min_avail_mb", "?")} MB.',
                f'- {openrouter_line(openrouter_requests_today())}']
```

#### scripts/night.py:2158-2164 — `status()` tail: the new OpenRouter line is `:2163`

```
        if self.paused(t):
            line += f' Claude steps paused until {hhmm(self.run["pause_until"])} (usage limit).'
        line += ' ' + openrouter_line(openrouter_requests_today())
        if (self.dir / 'STOP').exists():
            line += ' Stopping: no new steps start.'
```

#### scripts/night.py:2355-2360 — `cmd_status`: the status and report entry points that reach the new DB read

```
def cmd_status(args):
    n = Night(run_dir(args))
    if args.report:
        print((n.dir / 'REPORT.md').read_text() if (n.dir / 'REPORT.md').exists() else n.report())
    else:
        print(n.status())
```
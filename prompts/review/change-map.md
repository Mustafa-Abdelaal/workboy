You are drafting the change map of a pull request: the first thing the owner reads, so they know where to start in a
PR they have not opened yet. Smarter reviewers will read your map as background and correct it, so be accurate and
say what you saw, not what you guess.

{{writing}}

## The pull request

{{pr}}

## Changed files (from git: status, lines added and removed, kinds the script sorted them into)

{{stats}}

## Entry points the script found (routes, screens, jobs, commands the change reaches)

{{entry_points}}

## The diff, per file

Large files are cut short: for those you see their size and the list of changed places (hunk headers) only. You may
read any file in the worktree (the current directory) if you need more, but keep it short.

{{diffs}}

## What to return

Reply with one JSON object and nothing else (a ```json block is fine):

```json
{
  "summary": "what this PR does, in two to four plain sentences at feature level",
  "files": [
    {"path": "app/Services/OrderService.php", "layer": "services",
     "what": "one or two short sentences: what the file does now, or what changed in it",
     "methods": [{"name": "create()", "does": "what it does now, in a few words"}],
     "why": "one sentence: why, as far as the diff and the PR text show it, or null",
     "watch_out": ["one unusual thing worth a look in this file, one short sentence each (like a status check skipped for drafts)"],
     "risk": "high | medium | low: high when a mistake here could lose money, leak data or let the wrong user act"}
  ],
  "routes": [
    {"route": "the method and route, then the screen in brackets (like POST /api/orders (Orders > New order))",
     "what_changed": "one or two short sentences: what changed for a user there",
     "risk": "high | medium | low",
     "risk_reason": "one sentence: why that risk",
     "qc": ["one concrete test per item: the setup, the action, what should happen"]}
  ],
  "top": [{"file": "path of the file it is in", "point": "one line: the thing most worth a look"}]
}
```

- `files`: one entry for every changed file above, with its exact path.
- `layer`: one of routes, controllers, requests, resources, livewire, views, services, models, jobs, migrations,
  config, tests, other.
- `methods`: the methods added, changed or removed that matter, one per item; an empty list for a file with none
  (config, translations, docs).
- `watch_out`: an empty list when nothing in the file is unusual. Never pad it: each point once, in one sentence.
- `qc`: a list, one test per item; never number tests inside one string.
- `top`: at most five items, the most important watch-out points across the PR, each pointing at its file. Do not
  repeat the whole watch-out text; one short line each.
- No filler: do not restate the file's status or size ("New service, 162 lines"): the script adds those.

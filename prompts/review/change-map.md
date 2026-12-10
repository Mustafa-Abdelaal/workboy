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
  "summary": "what this PR does, in a few plain sentences at feature level",
  "files": [
    {"path": "app/Services/OrderService.php", "layer": "services",
     "what": "what changed in it: methods added, changed or removed",
     "why": "why, as far as the diff and the PR text show it",
     "unusual": "unusual code worth a look in this file (like a status check skipped for drafts), or null",
     "risk": "high | medium | low: high when a mistake here could lose money, leak data or let the wrong user act"}
  ],
  "routes": [
    {"route": "the route or screen (like POST /api/orders, or the Orders > New order screen)",
     "what_changed": "what changed for a user there",
     "risk": "high | medium | low",
     "risk_reason": "why that risk",
     "qc": "what QC should test there, as concrete test hints"}
  ],
  "unusual": ["unusual things worth a look across the PR, even when they are not bugs"]
}
```

- `files`: one entry for every changed file above, with its exact path.
- `layer`: one of routes, controllers, requests, resources, livewire, views, services, models, jobs, migrations,
  config, tests, other.

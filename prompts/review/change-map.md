You are drafting the change map of a pull request: the first thing the owner reads, so they know where to start in a
PR they have not opened yet. Smarter reviewers will read your map as background and correct it, so be accurate and
say what you saw, not what you guess.

{{writing}}

Docs, specs and tests the PR changes are part of the change under review, not proof of what is right. Map them like
code, say what a changed doc or spec claims, and put in `watch_out` any place where code, docs or specs and tests seem
to disagree.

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
  "summary": "what this PR does, in two to four short sentences at feature level, keyword first",
  "routes": [
    {"screen": "the human label: Landlord > Insurance invoice review, or Scheduled insurance payout run (no screen)",
     "method": "GET | POST | PUT | PATCH | DELETE, or CLI for a console command or scheduled run",
     "uri": "the real URI from routes/*.php, or the command signature for CLI",
     "risk": "high | medium | low",
     "what_changed": "keyword first, one or two sentences: Added button X. It does Y.",
     "qc": [{"title": "short check name", "setup": "what must exist first", "do": "what the tester clicks or types",
             "expect": "what the tester must see"}]}
  ],
  "flows": [
    {"name": "Reviewer final-rejects one line",
     "steps": ["Entry point. Added finalRejectItem() in InsuranceInvoiceReview. It checks the reason, then calls the new service.",
               "Money move. Changed update() in UpdateInsuranceInvoiceService. It moves the line's share into rejected."],
     "small": "one line of small supporting changes: blade view, lang strings, a helper",
     "files": ["app/Livewire/Landlord/InsuranceInvoiceReview.php", "app/Services/Landlord/UpdateInsuranceInvoiceService.php"]}
  ],
  "files": [
    {"path": "app/Services/OrderService.php", "layer": "services",
     "what": "one short line: what the file does now, or what changed in it",
     "methods": [{"name": "create()", "change": "added | changed", "does": "what it does now, in a few words"}],
     "why": "one sentence: why, as far as the diff and the PR text show it, or null",
     "watch_out": ["one unusual thing worth a look in this file, one short sentence each (like a status check skipped for drafts)"],
     "risk": "high | medium | low: high when a mistake here could lose money, leak data or let the wrong user act"}
  ],
  "top": [{"file": "path of the file it is in", "point": "one line: the thing most worth a look"}]
}
```

- `routes`: every screen, API endpoint, console command or scheduled run a user or tester can reach that this PR changes,
  most important first. `screen` is the label a person knows, `uri` is the real route (read routes/*.php when the
  entry points above do not show it). `risk` high when money, permissions or data are involved.
- `qc`: written in the screen names and button labels a tester sees, taken from the lang files and views in the diff.
  No method names, no class names. One story per check: a setup, one thing to do, what to expect. A QC person sends
  this section on as it is.
- `flows`: the pieces that work together for one purpose, most important first. `steps` is a short numbered story of
  how the pieces connect, each step starting with a keyword ("Entry point.", "New service.", "Money move."). Changes
  that have nothing to do with the PR's purpose go in a flow named "Not part of this feature". Put every changed file
  except migrations and tests in one flow's `files`. Tests are listed by the script in one table.
- `files`: one entry for every changed file above, with its exact path. Migrations: give `what` (one line: which table,
  which columns, why), `why` and `watch_out`; the script prints the `up()` code itself.
- `layer`: one of routes, controllers, requests, resources, livewire, views, services, models, jobs, migrations,
  config, tests, other.
- `methods`: the methods added, changed or removed that matter, one per item, with `change` "added" or "changed"; an
  empty list for a file with none (config, translations, docs). `does` starts with what the method does, one fact.
  For a test file that only follows a rename or an import move, say so in `what` ("Import follows the moved trait.").
- `watch_out`: an empty list when nothing in the file is unusual. Never pad it: each point once, in one sentence.
- `top`: at most five items, the most important watch-out points across the PR, each pointing at its file. Do not
  repeat the whole watch-out text; one short line each.
- Style: keyword first, one fact per sentence, short plain words, no emojis (see "How to write" above). Write a class
  name alone in backticks and the script links it. Do not restate the file's status or size: the script adds those.

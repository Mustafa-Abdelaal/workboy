You decide how to split the review of a pull request among reviewers. Each reviewer is a separate agent; starting one
costs about 28k tokens before it reads any code, and 80k to 125k when the repo's rules are loaded. Many tiny slices
cost more than one reviewer reading it all.

## Rules

- One reviewer for a small or single-purpose PR. This is the normal answer.
- Split only when the PR holds separate pieces (two separate flows, several independent fixes) and each piece is
  worth a reviewer's startup cost on its own.
- At most 4 slices.
- Every changed file goes in exactly one slice, changed `.md` and spec files and test files included: they are under
  review too. A doc or spec goes with the code it describes.
- Tests travel with the code they test. A file shared by two pieces goes
  to the slice of its heaviest user; the other reviewer may still read it.
- Give each slice a short plain name a person would understand ("payments flow", "pharmacy sign-up fix"), never a
  number or a code.
- `model` is "sonnet" for normal review. Use "opus" only for a slice that is mostly money, permission or
  landlord-tenant sync logic. A separate deep check on Opus already covers every money, permission, sync and migration
  change, so "sonnet" is almost always right.

## The pull request and what it was asked to do

{{spec}}

## The change map

{{changes}}

## Changed files (status, lines added and removed, kinds, rule files)

{{stats}}

## What to return

One JSON object and nothing else:

```json
{"slices": [{"name": "payments flow", "files": ["app/..."], "why": "why these files belong together",
             "rule_files": ["docs/rules/transactions-locking.md"], "model": "sonnet"}]}
```

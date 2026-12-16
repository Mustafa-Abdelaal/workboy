# QA report template

## Severity

- **Blocker** — data is wrong or lost (money, stock, status), a core flow cannot be finished, a permission
  leak, a crash on a normal path, or an unwanted call to an external system.
- **Major** — a common flow works only with a workaround, a misleading screen a user could act wrongly on,
  silent failure, missing Arabic on a user-facing path, a defect a QC reviewer would reject the ticket for.
- **Minor** — an edge case or uncommon path misbehaves, with a clear workaround and no data harm.
- **Polish** — cosmetic or wording: alignment, spacing, inconsistent label, icon, copy tone.
- **Question** — the spec is silent or ambiguous on something users will hit; the product owner decides.

## Verdict

- **Not ready** — any Blocker, or any Major in the feature's main flow.
- **Ready with follow-ups** — no Blocker; Majors only on secondary paths, each worth its own ticket; or open
  Questions that do not change the main flow.
- **Ready** — no Blocker or Major; Minors and Polish listed for the developer's choice.

A verdict is only as strong as the coverage behind it: if any charter is `blocked`, say what that leaves
untested and why it does or does not change the verdict.

## Report

```markdown
# QA report — <feature in one line>

Branch: `<branch>` (<short sha>) · Tested: <date> · Tester: browser-qa agent
Environment: <APP_URL>, build <npm run build | vite dev>, users <admin, limited user + role>

## Verdict: <Ready | Ready with follow-ups | Not ready>

<Two or three sentences: would a QC reviewer accept this, and the one thing that most decides it.>

| Blocker | Major | Minor | Polish | Question | Pre-existing |
|---|---|---|---|---|---|
| n | n | n | n | n | n |

## What went well

- <Concrete strengths a reviewer should know: flows that were smooth, edge cases already handled, good
  feedback or copy. Specific, not praise.>

## Findings

### B1 · <Blocker title — the symptom, in user terms>

- **Where**: <page / route, user, locale, width>
- **Steps**: 1. … 2. … 3. …
- **Expected**: <result> — **oracle**: <claim | user | app | data | domain>, <why this is right>
- **Actual**: <result>
- **Evidence**: `<screenshot>.png`, console/network excerpt, DB query + result
- **Reproduced**: <yes, n times | intermittent, n of m>

<Repeat per finding, numbered by severity: B1…, M1…, m1…, P1…, Q1…>

## Spec check

| Acceptance criterion | Result | Note |
|---|---|---|
| <criterion as written> | Pass / Fail (<finding id>) / Not testable | |

## Coverage

| # | Charter | Dimension | Status | Findings |
|---|---|---|---|---|
| 1 | Explore <area> with <technique> to discover <risk> | Input | done / blocked (<why>) / N/A (<why>) | M2, P1 |

## Pre-existing issues (not caused by this branch)

- <issue — where — how you confirmed it also happens without this branch's changes>

## Test data created

- <record type> `QA-…` (id <n>) — <state left in>
```

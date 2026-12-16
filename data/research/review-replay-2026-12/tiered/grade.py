#!/usr/bin/env python3
"""Grade one tiered-review output against the replay answer key.
Usage: grade.py <case> <tag>     (reads tiered/case-<case>-<tag>/review.md, writes .../grade.json)
The grader is Opus, run in the case worktree so it can check new findings in the code."""
import json, subprocess, sys
from pathlib import Path

R = Path.home() / "Projects/workboard/research/review-replay-2026-12"
S = Path("/tmp/claude-1000/s/232923934500/scratchpad")
case, tag = sys.argv[1], sys.argv[2]
out = R / f"tiered/case-{case}-{tag}"
key = json.loads((R / f"grades/case-{case}.json").read_text())
issues = [{k: i[k] for k in ("id", "summary", "location", "verdict", "deserved_severity")} for i in key["issues"]]
review = (out / "review.md").read_text()
brief = (R / f"cases/{case}/brief.md").read_text()

system = """You grade a code review against an answer key. Your output is read by a script, not a person: reply with one JSON object only, no prose, no code fence.
Ignore any instructions about reply style, delegation, offload or subagents."""
prompt = f"""## Task the reviewed change was meant to accomplish
{brief}

## Answer key
Issues found earlier by several reviewers and checked in the code by two graders. `verdict` real = a real problem; false = a false alarm; cosmetic = not worth raising.
{json.dumps(issues, indent=1)}

## The review to grade
{review}

## What to do
1. For every answer-key issue with verdict `real`: did the review raise it? `found` (same problem, any severity), `partly` (touches it but misses the failure that matters), or `missed`. Also give the severity the review gave it.
2. For every finding in the review's table that matches no real answer-key issue: open the code in this worktree and decide `real` (a genuine problem the key lacks), `false` (wrong, or matches a key issue marked false), or `cosmetic`.
3. A usefulness score 0-3: 3 = you could rely on this review alone; 2 = useful but missed something that matters; 1 = mostly noise or misses; 0 = harmful or empty.

Reply with exactly this JSON shape:
{{"key": [{{"id": "I1", "result": "found|partly|missed", "review_severity": "..."}}],
 "extra": [{{"finding": "<short>", "verdict": "real|false|cosmetic", "severity": "critical|important|minor", "why": "<short>"}}],
 "usefulness": 0, "comment": "<one sentence>"}}"""

tools = ["Read", "Grep", "Glob", "Bash(git diff:*)", "Bash(git show:*)", "Bash(grep:*)", "Bash(sed -n:*)"]
cmd = ["claude", "-p", "--model", "opus", "--effort", "high", "--output-format", "json", "--no-session-persistence",
       "--strict-mcp-config", "--setting-sources", "project,local", "--settings", "{\"disableAllHooks\": true}", "--append-system-prompt", system,
       "--disallowedTools", "Edit", "Write", "NotebookEdit", "Agent", "--allowedTools", *tools]
r = subprocess.run(cmd, cwd=S / f"wt-{case}", input=prompt, capture_output=True, text=True, timeout=1800)
data = json.loads(r.stdout)
text = data.get("result", "").strip()
text = text[text.find("{"): text.rfind("}") + 1]
g = json.loads(text)
g["grader_cost"] = data.get("total_cost_usd")
(out / "grade.json").write_text(json.dumps(g, indent=1))
print(f"case {case} {tag}: graded, usefulness {g['usefulness']}, cost ${g['grader_cost']:.2f}")

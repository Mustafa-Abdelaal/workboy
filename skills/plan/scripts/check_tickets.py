#!/usr/bin/env python3
"""Check a plan's tickets with workboy's own parser, plus the things the parser lets slide silently.

Usage: check_tickets.py <map dir>        (the folder that holds tickets/)

workboy's parser never raises on a bad ticket: an unknown `mode` becomes hitl, a missing `status` becomes open, and a
wrong `category` only fails when the run starts. This script turns those into errors before the owner runs anything.
Exit 0 when every ticket is fine, 1 otherwise. Set WORKBOY_HOME when workboy is not in ~/Projects/workboy.
"""
import os
import re
import sys

WORKBOY = os.environ.get("WORKBOY_HOME") or os.path.expanduser("~/Projects/workboy")
sys.path.insert(0, WORKBOY)
import claude_adapter  # noqa: E402  (workboy's model routing: the known categories)
import workqueue as wq  # noqa: E402  (workboy's ticket parser)

SECTIONS = ["Goal", "Context", "Files", "Steps", "Rules to follow", "How to check", "Done when"]


def main(map_dir):
    errs = []
    tickets = wq.load_tickets(map_dir)
    if not tickets:
        errs.append(f"no tickets in {wq.tickets_dir(map_dir)}")
    known = set(claude_adapter.categories())
    for slug, t in tickets.items():
        with open(t.path, errors="replace") as f:
            text = f.read()
        fmt = wq.parse_frontmatter(text)
        tag = f"{slug}:"
        if not fmt:
            errs.append(f"{tag} no frontmatter (the file must start with a '---' line)")
            continue
        if not re.fullmatch(r"\d{2}-[a-z0-9-]+", slug):
            errs.append(f"{tag} file name should be NN-lower-case-words.md (the number sets the order)")
        if fmt.get("status") not in ("open", "closed", "pushed"):
            errs.append(f"{tag} status must be open, closed or pushed, not {fmt.get('status')!r}")
        if fmt.get("status") == "pushed" and not fmt.get("branch"):
            errs.append(f"{tag} status pushed needs `branch:` (the pushed branch whose merge the queue waits for)")
        if fmt.get("mode") not in ("afk", "hitl"):
            errs.append(f"{tag} mode must be afk or hitl, not {fmt.get('mode')!r}")
        if fmt.get("category") not in known:
            errs.append(f"{tag} category {fmt.get('category')!r} is not one workboy knows: {', '.join(sorted(known))}")
        if fmt.get("assignee"):
            errs.append(f"{tag} assignee must be empty in a new plan (a claimed ticket never runs)")
        if "blocked-by" not in fmt:
            errs.append(f"{tag} blocked-by is missing (write blocked-by: [] when nothing blocks it)")
        if t.title == t.slug:
            errs.append(f"{tag} no '# Title' line after the frontmatter")
        for s in SECTIONS:
            if not re.search(rf"^##\s+{re.escape(s)}\s*$", text, re.M):
                errs.append(f"{tag} body has no '## {s}' section")
    for slug, gone in wq.missing_blockers(tickets).items():
        errs.append(f"{slug}: blocked by {', '.join(gone)}, which has no ticket file")
    # a cycle of blockers means none of them ever runs
    state = {}

    def visit(s, path):
        if state.get(s) == "done" or s not in tickets:
            return
        if state.get(s) == "on":
            errs.append("blockers go round in a circle: " + " -> ".join(path + [s]))
            return
        state[s] = "on"
        for b in tickets[s].blocked_by:
            visit(b, path + [s])
        state[s] = "done"
    for s in tickets:
        visit(s, [])
    for e in errs:
        print("ERROR", e)
    print(f"{len(tickets)} ticket(s), {len(errs)} problem(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(os.path.abspath(sys.argv[1])))

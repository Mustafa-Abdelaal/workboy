"""Turn a repo's first-parent history into one row per unit of work (a merged PR, or a direct commit on the main line).

Usage: python3 -I extract.py <bare-repo-path> <out.jsonl> [branch]
Each row: sha, time, author, subject, body, files [[path, added, deleted]], commits_in_unit.
Nothing here reads file contents; only git metadata.
"""
import json, subprocess, sys

repo, out = sys.argv[1], sys.argv[2]
branch = sys.argv[3] if len(sys.argv) > 3 else "HEAD"
SEP = "\x1e"
fmt = SEP + "%H%x1f%ct%x1f%ae%x1f%P%x1f%s%x1f%b%x1f"
p = subprocess.run(["git", "-C", repo, "log", "--first-parent", "--diff-merges=first-parent", "--numstat",
                    "--no-renames", f"--format={fmt}", branch], capture_output=True, text=True, errors="replace", check=True)
rows = []
for chunk in p.stdout.split(SEP)[1:]:
    head, _, rest = chunk.rpartition("\x1f")
    sha, ct, ae, parents, subj, body = head.split("\x1f", 5)
    files = []
    for line in rest.strip().splitlines():
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        a, d, path = parts
        files.append([path, int(a) if a.isdigit() else 0, int(d) if d.isdigit() else 0])
    ps = parents.split()
    rows.append(dict(sha=sha, time=int(ct), author=ae.lower(), subject=subj, body=body[:500], files=files, parents=ps))
# commits per unit (a PR with many commits went through more rounds)
for r in rows:
    if len(r["parents"]) > 1:
        c = subprocess.run(["git", "-C", repo, "rev-list", "--count", f"{r['parents'][0]}..{r['parents'][1]}"],
                           capture_output=True, text=True)
        r["commits"] = int(c.stdout.strip() or 1)
    else:
        r["commits"] = 1
rows.sort(key=lambda r: r["time"])
with open(out, "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
print(len(rows), "units written to", out)

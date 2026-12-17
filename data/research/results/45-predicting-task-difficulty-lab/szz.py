"""SZZ-lite: for every fix unit, blame the lines it deleted or changed (in the parent) back to the unit that wrote them.

Usage: python3 -I szz.py <bare-repo> <units.jsonl> <out.json> [since_epoch]
Output: {inducing_unit_sha: [fix_unit_sha, ...]}. Blame uses --first-parent, so a line is credited to the merge (the PR)
or direct commit on the main line that brought it in. Fix units touching more than 20 source files are skipped (likely
tangled or bulk changes), as are test files, lockfiles and built assets.
"""
import json, re, subprocess, sys
from multiprocessing import Pool

repo, units_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
since = int(sys.argv[4]) if len(sys.argv) > 4 else 0
FIX = re.compile(r"(\bfix(e[sd]|ing)?\b|\bbug|hotfix|\bregression|\brevert|\bbroken\b|\bcrash|\bincorrect\b|\bwrong\b|[/_-]fix)", re.I)
SRC = re.compile(r"\.(php|js|vue|ts)$")
SKIP = re.compile(r"(^|/)(tests?|Tests?)/|Test\.php$|\.min\.js$|(^|/)public/|(^|/)vendor/|lang/|/build/|\.lock$")


def is_fix(u):
    text = u["subject"] + " " + u["body"][:200]
    if u["subject"].lower().startswith("merge branch"):
        return False
    return bool(FIX.search(text))


def job(u):
    parent = u["parents"][0]
    found = set()
    for path, a, d in u["files"]:
        if d == 0 or not SRC.search(path) or SKIP.search(path):
            continue
        diff = subprocess.run(["git", "-C", repo, "diff", "-U0", "--no-renames", parent, u["sha"], "--", path],
                              capture_output=True, text=True, errors="replace").stdout
        ranges = []
        for m in re.finditer(r"^@@ -(\d+)(?:,(\d+))? \+", diff, re.M):
            start, n = int(m.group(1)), int(m.group(2) or 1)
            if n > 0:
                ranges.append((start, start + n - 1))
        if not ranges or len(ranges) > 40:
            continue
        args = ["git", "-C", repo, "blame", "--first-parent", "-w", "--porcelain"]
        for s, e in ranges:
            args += ["-L", f"{s},{e}"]
        args += [parent, "--", path]
        b = subprocess.run(args, capture_output=True, text=True, errors="replace").stdout
        for m in re.finditer(r"^([0-9a-f]{40}) \d+ \d+", b, re.M):
            found.add(m.group(1))
    return u["sha"], sorted(found)


if __name__ == "__main__":
    units = [json.loads(l) for l in open(units_path)]
    todo = []
    for u in units:
        if u["time"] < since or not u["parents"] or not is_fix(u):
            continue
        n_src = sum(1 for p, a, d in u["files"] if SRC.search(p) and not SKIP.search(p))
        if 0 < n_src <= 20:
            todo.append(u)
    print("fix units to blame:", len(todo), flush=True)
    inducing = {}
    with Pool(4) as pool:
        for i, (fsha, srcs) in enumerate(pool.imap_unordered(job, todo, chunksize=4)):
            for s in srcs:
                if s != fsha:
                    inducing.setdefault(s, []).append(fsha)
            if i % 250 == 0:
                print(i, flush=True)
    json.dump(inducing, open(out, "w"))
    print("units blamed as inducing:", len(inducing))

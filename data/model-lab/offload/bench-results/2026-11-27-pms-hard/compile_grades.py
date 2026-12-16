"""Join blind grades (grading/grades.json) with the letter key and the cost log; print per-deployment results."""
import json, os, collections
S = os.path.dirname(os.path.abspath(__file__))
key = json.load(open(f"{S}/grading/KEY.json"))
grades = json.load(open(f"{S}/grading/grades.json"))
# last non-error result per (deployment, case)
res = {}
for line in open(os.path.expanduser("~/.local/state/offload/pms-results.jsonl")):
    r = json.loads(line)
    if r.get("finish_reason") in ("error",) or r.get("skipped"):
        continue
    res[(r["deployment"], r["case"])] = r
pts = {"found": 1.0, "partial": 0.5, "missed": 0.0}
agg = collections.defaultdict(lambda: dict(n=0, found=0, partial=0, missed=0, score=0.0, fa=0, extra=0, fixok=0, cost=0.0, out=0, cases={}))
for case, letters in key.items():
    for lab, dep in letters.items():
        g = grades[case][lab]
        a = agg[dep]
        r = res.get((dep, case), {})
        a["n"] += 1; a[g["verdict"]] += 1; a["score"] += pts[g["verdict"]]
        a["fa"] += g.get("false_alarms", 0) or 0; a["extra"] += g.get("real_extras", 0) or 0
        a["fixok"] += 1 if (g.get("fix_ok") and g["verdict"] != "missed") else 0
        a["cost"] += r.get("cost", 0.0); a["out"] += r.get("completion_tokens", 0) or 0
        a["cases"][case] = g["verdict"][0].upper()
rows = []
for dep, a in agg.items():
    rows.append(dict(dep=dep, **{k: v for k, v in a.items() if k != "cases"},
                     per_task=a["cost"] / a["n"], per_solved=(a["cost"] / a["found"]) if a["found"] else None,
                     cases=" ".join(f"{c}:{v}" for c, v in sorted(a["cases"].items()))))
rows.sort(key=lambda x: (-x["found"] / x["n"], x["per_task"]))
print(f"{'deployment':40} {'found':>7} {'part':>4} {'FA/ans':>6} {'extra':>5} {'$/task':>8} {'$/found':>8}  cases")
for x in rows:
    ps = f"{x['per_solved']:.4f}" if x["per_solved"] is not None else "-"
    print(f"{x['dep']:40} {x['found']:>3}/{x['n']:<3} {x['partial']:>4} {x['fa']/x['n']:>6.2f} {x['extra']:>5} {x['per_task']:>8.4f} {ps:>8}  {x['cases']}")
json.dump(rows, open(f"{S}/grading/summary.json", "w"), indent=1)

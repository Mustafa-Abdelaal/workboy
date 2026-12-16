#!/usr/bin/env python3
"""Total the tiered-review grades against the answer key. Usage: score.py <tag> [cases...]"""
import json, sys
from pathlib import Path

R = Path.home() / "Projects/workboard/research/review-replay-2026-12"
tag = sys.argv[1]
cases = sys.argv[2:] or ["1", "2", "3", "4", "5", "7", "8"]
T = dict(real=0, found=0, partly=0, serious=0, sfound=0, extra_real=0, false=0, cosm=0, cost=0.0, useful=[])
rows = []
for c in cases:
    d = R / f"tiered/case-{c}-{tag}"
    if not (d / "grade.json").exists():
        rows.append(f"case {c}: not graded"); continue
    g = json.loads((d / "grade.json").read_text())
    run = json.loads((d / "run.json").read_text())
    key = {i["id"]: i for i in json.loads((R / f"grades/case-{c}.json").read_text())["issues"]}
    res = {k["id"]: k["result"] for k in g["key"]}
    real = [i for i, v in key.items() if v["verdict"] == "real"]
    serious = [i for i in real if key[i]["deserved_severity"] in ("critical", "important")]
    found = [i for i in real if res.get(i) == "found"]
    sf = [i for i in serious if res.get(i) == "found"]
    ex = g.get("extra", [])
    T["real"] += len(real); T["found"] += len(found); T["partly"] += sum(res.get(i) == "partly" for i in real)
    T["serious"] += len(serious); T["sfound"] += len(sf)
    T["extra_real"] += sum(e["verdict"] == "real" for e in ex)
    T["false"] += sum(e["verdict"] == "false" for e in ex); T["cosm"] += sum(e["verdict"] == "cosmetic" for e in ex)
    T["cost"] += run["total_cost"]; T["useful"].append(g["usefulness"])
    st = " ".join(f"{s['stage']}={s['cost']:.2f}" for s in run["stages"])
    missed = [i for i in serious if i not in sf]
    rows.append(f"case {c}: real {len(found)}/{len(real)} serious {len(sf)}/{len(serious)}"
                f"{' MISSED ' + ','.join(missed) if missed else ''} · extra real {sum(e['verdict']=='real' for e in ex)}"
                f" false {sum(e['verdict']=='false' for e in ex)} · use {g['usefulness']} · ${run['total_cost']:.2f} ({st})")
print("\n".join(rows))
u = T["useful"]
print(f"\nTOTAL {tag}: real {T['found']}/{T['real']} (+{T['partly']} partly) · serious {T['sfound']}/{T['serious']} · "
      f"new real {T['extra_real']} · false {T['false']} · cosmetic {T['cosm']} · usefulness {sum(u)/max(len(u),1):.2f} · cost ${T['cost']:.2f}")

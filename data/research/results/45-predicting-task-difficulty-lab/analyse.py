"""Which signals from a change predict rework? Time-ordered test on one repo's history.

Usage: python3 -I analyse.py <units.jsonl> <szz.json> <name>
Features use only the unit's own diff and history BEFORE the unit. Two rework labels:
  szz      - a later fix unit's changed lines blame back to this unit (SZZ-lite, see szz.py)
  follow30 - a fix unit within 30 days touches one of this unit's source files (the cheap proxy)
Train period = first 60% of units (by time); test = the rest, minus the last 365 days (szz) or 30 days (follow30)
so every tested unit had time to collect its label.
"""
import json, math, re, sys, os
from collections import defaultdict
import numpy as np

units_path, szz_path, name = sys.argv[1], sys.argv[2], sys.argv[3]
FIX = re.compile(r"(\bfix(e[sd]|ing)?\b|\bbug|hotfix|\bregression|\brevert|\bbroken\b|\bcrash|\bincorrect\b|\bwrong\b|[/_-]fix)", re.I)
SRC = re.compile(r"\.(php|js|vue|ts)$")
SKIP = re.compile(r"(^|/)(tests?|Tests?)/|Test\.php$|\.min\.js$|(^|/)public/|(^|/)vendor/|lang/|/build/|\.lock$")
TEST = re.compile(r"(^|/)(tests?|Tests?)/|Test\.php$")
MIG = re.compile(r"[Mm]igrations?/")
MONEY = re.compile(r"pay|price|tax|invoice|bill|transaction|refund|order|cart|checkout|currenc|discount|amount|bank|wallet|reconcil|credit|ledger|sale", re.I)
AUTH = re.compile(r"auth|permission|role|polic|guard|login|password|acl", re.I)
SYNC = re.compile(r"queue|job|lock|sync|schedul|webhook|listener|event", re.I)
DAY = 86400


def is_fix(u):
    if u["subject"].lower().startswith("merge branch"):
        return False
    return bool(FIX.search(u["subject"] + " " + u["body"][:200]))


def subsystem(p):
    parts = p.split("/")
    if parts[0] in ("packages",) and len(parts) > 2:
        return "/".join(parts[:3])
    if parts[0] in ("modules", "Modules", "app", "resources", "database", "routes", "config") and len(parts) > 2:
        return "/".join(parts[:2])
    return parts[0]


units = [json.loads(l) for l in open(units_path)]
inducing = set(json.load(open(szz_path)))
t_end = units[-1]["time"]

# history structures, built forward in time
dir_changes = defaultdict(list)   # dir -> [time of unit touching it]
dir_fixes = defaultdict(list)
file_fixes = defaultdict(list)
file_last = {}
author_n = defaultdict(int)
fix_units = []                     # (time, set(files)) for follow30 label
rows = []
for u in units:
    src = [(p, a, d) for p, a, d in u["files"] if SRC.search(p) and not SKIP.search(p)]
    tests = [(p, a, d) for p, a, d in u["files"] if TEST.search(p)]
    fix = is_fix(u)
    t = u["time"]
    if src and len(src) <= 300:
        la = sum(a for _, a, _ in src); ld = sum(d for _, _, d in src)
        churn = la + ld
        dirs = {os.path.dirname(p) for p, _, _ in src}
        subs = {subsystem(p) for p, _, _ in src}
        tot = max(churn, 1)
        ent = -sum(((a + d) / tot) * math.log2((a + d) / tot) for _, a, d in src if a + d > 0)

        def recent(lst, days):
            return sum(1 for x in lst if t - days * DAY <= x < t)
        dfix = max(recent(dir_fixes[x], 365) for x in dirs)
        drate = max((recent(dir_fixes[x], 365) + 0.5) / (recent(dir_changes[x], 365) + 2) for x in dirs)
        ffix90 = sum(1 for p, _, _ in src if recent(file_fixes[p], 90) > 0)
        ages = [(t - file_last[p]) / DAY for p, _, _ in src if p in file_last]
        newfiles = sum(1 for p, _, _ in src if p not in file_last)
        paths = " ".join(p for p, _, _ in src)
        rows.append(dict(
            sha=u["sha"], time=t, fix=int(fix),
            la=la, ld=ld, churn=churn, nf=len(src), nd=len(dirs), ns=len(subs), entropy=ent,
            mig=int(any(MIG.search(p) for p, _, _ in u["files"])),
            has_tests=int(bool(tests)), test_lines=sum(a + d for _, a, d in tests),
            money=int(bool(MONEY.search(paths))), auth=int(bool(AUTH.search(paths))), sync=int(bool(SYNC.search(paths))),
            dir_fix_365=dfix, dir_fix_rate=drate, file_fix_90=ffix90,
            age_med=float(np.median(ages)) if ages else 0.0, new_files=newfiles,
            exp=author_n[u["author"]], commits=u.get("commits", 1),
            files=[p for p, _, _ in src],
            szz=int(u["sha"] in inducing)))
    # update history after the unit
    for p, a, d in src:
        dir_changes[os.path.dirname(p)].append(t)
        file_last[p] = t
        if fix:
            dir_fixes[os.path.dirname(p)].append(t)
            file_fixes[p].append(t)
    author_n[u["author"]] += 1
    if fix and src:
        fix_units.append((t, {p for p, _, _ in src}, u["sha"]))

# follow30 label
import bisect
ft = [f[0] for f in fix_units]
for r in rows:
    i = bisect.bisect_right(ft, r["time"])
    fs = set(r["files"])
    lab = 0
    while i < len(fix_units) and fix_units[i][0] <= r["time"] + 30 * DAY:
        if fix_units[i][2] != r["sha"] and fs & fix_units[i][1]:
            lab = 1
            break
        i += 1
    r["follow30"] = lab


def auc(score, y):
    score = np.asarray(score, float); y = np.asarray(y, int)
    order = np.argsort(score, kind="mergesort")
    ranks = np.empty(len(score)); s = score[order]
    i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and s[j + 1] == s[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    npos = y.sum(); nneg = len(y) - npos
    if npos == 0 or nneg == 0:
        return float("nan")
    return (ranks[y == 1].sum() - npos * (npos + 1) / 2) / (npos * nneg)


def recall_at_effort(score, y, churn, frac=0.2):
    order = np.argsort(-np.asarray(score, float), kind="mergesort")
    budget = frac * np.sum(churn); used = 0; found = 0
    for k in order:
        if used + churn[k] > budget:
            continue
        used += churn[k]; found += y[k]
    return found / max(1, np.sum(y))


FEATS = ["churn", "la", "nf", "nd", "ns", "entropy", "mig", "has_tests", "money", "auth", "sync",
         "dir_fix_365", "dir_fix_rate", "file_fix_90", "age_med", "new_files", "exp", "fix", "commits"]

n = len(rows)
split_t = rows[int(n * 0.6)]["time"]
report = {"repo": name, "units": n, "first": rows[0]["time"], "last": t_end, "split": split_t}


def table(label, cutoff_days):
    train = [r for r in rows if r["time"] < split_t]
    test = [r for r in rows if split_t <= r["time"] <= t_end - cutoff_days * DAY]
    y = np.array([r[label] for r in test]); churn = np.array([r["churn"] for r in test])
    out = {"label": label, "train": len(train), "test": len(test), "base_rate": float(y.mean())}
    single = {}
    for f in FEATS:
        x = [r[f] for r in test]
        if f in ("age_med", "exp"):
            x = [-v for v in x]       # older code and more experienced authors are expected to be safer
        single[f] = {"auc": round(auc(x, y), 3), "recall20": round(recall_at_effort(x, y, churn), 3),
                     "recall20_per_line": round(recall_at_effort(np.asarray(x, float) / (churn + 1), y, churn), 3)}
    out["single"] = single
    # logistic regression on log1p features, trained on the train period, tested on the test period
    trn = [r for r in train if r["time"] <= split_t - cutoff_days * DAY]
    def mat(rs, feats):
        X = np.array([[math.log1p(max(r[f], 0)) if f not in ("dir_fix_rate",) else r[f] for f in feats] for r in rs], float)
        return X
    for tag, feats in [("lr_diff_only", ["churn", "nf", "ns", "entropy", "mig", "money", "auth", "sync", "fix"]),
                       ("lr_diff_plus_history", ["churn", "nf", "ns", "entropy", "mig", "money", "auth", "sync", "fix",
                                                 "dir_fix_rate", "file_fix_90", "age_med", "exp"]),
                       ("lr_all_incl_commits", FEATS)]:
        Xtr = mat(trn, feats); ytr = np.array([r[label] for r in trn]); Xte = mat(test, feats)
        mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-9
        Xtr = (Xtr - mu) / sd; Xte = (Xte - mu) / sd
        w = np.zeros(Xtr.shape[1]); b = 0.0
        for _ in range(3000):
            p = 1 / (1 + np.exp(-(Xtr @ w + b)))
            w -= 0.1 * (Xtr.T @ (p - ytr) / len(ytr) + 0.01 * w); b -= 0.1 * np.mean(p - ytr)
        s = Xte @ w + b
        out[tag] = {"auc": round(auc(s, y), 3), "recall20": round(recall_at_effort(s, y, churn), 3),
                    "weights": {f: round(float(v), 2) for f, v in zip(feats, w)}}
    # the hand-written score table (draft in the report), points fixed before looking at the test period
    def points(r):
        pts = 0
        pts += 0 if r["churn"] < 50 else 1 if r["churn"] < 200 else 2 if r["churn"] < 800 else 3
        pts += 1 if r["nf"] >= 10 else 0
        pts += 1 if r["ns"] >= 3 else 0
        pts += 1 if r["mig"] else 0
        pts += 2 if (r["money"] or r["auth"] or r["sync"]) else 0
        pts += 1 if r["file_fix_90"] > 0 else 0
        pts += 1 if r["dir_fix_rate"] >= dir_rate_p80 else 0
        return pts
    dir_rate_p80 = float(np.percentile([r["dir_fix_rate"] for r in train], 80))
    sc = np.array([points(r) for r in test])
    out["score_table"] = {"auc": round(auc(sc, y), 3), "recall20": round(recall_at_effort(sc, y, churn), 3)}
    def likelihood(r):
        pts = 0 if r["churn"] < 50 else 1 if r["churn"] < 200 else 2 if r["churn"] < 800 else 3
        pts += 1 if r["nf"] >= 10 else 0
        pts += 1 if r["file_fix_90"] > 0 else 0
        pts += 1 if r["dir_fix_rate"] >= dir_rate_p80 else 0
        return pts
    lk = np.array([likelihood(r) for r in test])
    out["likelihood_v2"] = {"auc": round(auc(lk, y), 3),
        "tiers": {k: {"share_of_units": round(float(m.mean()), 3), "rework_rate": round(float(y[m].mean()), 3) if m.any() else None,
                      "share_of_rework": round(float(y[m].sum() / max(1, y.sum())), 3)}
                  for k, m in {"0": lk == 0, "1-2": (lk >= 1) & (lk <= 2), "3+": lk >= 3}.items()}}
    # drift: AUC of lines-added and of the likelihood score, per calendar year of the test period
    import datetime
    yrs = {}
    for r, lab, l in zip(test, y, lk):
        yrs.setdefault(datetime.date.fromtimestamp(r["time"]).year, []).append((r["la"], l, lab))
    out["by_year"] = {yr: {"n": len(v), "auc_la": round(auc([a for a, _, _ in v], [c for _, _, c in v]), 3),
                           "auc_likelihood": round(auc([b for _, b, _ in v], [c for _, _, c in v]), 3)} for yr, v in sorted(yrs.items())}
    tiers = {"low (0-2)": sc <= 2, "mid (3-5)": (sc >= 3) & (sc <= 5), "high (6+)": sc >= 6}
    out["score_tiers"] = {k: {"share_of_units": round(float(m.mean()), 3), "rework_rate": round(float(y[m].mean()), 3) if m.any() else None,
                              "share_of_rework": round(float(y[m].sum() / max(1, y.sum())), 3)} for k, m in tiers.items()}
    # size-only tiers, for comparison
    sz = np.array([r["churn"] for r in test])
    out["size_tiers"] = {k: {"share_of_units": round(float(m.mean()), 3), "rework_rate": round(float(y[m].mean()), 3) if m.any() else None}
                         for k, m in {"<50": sz < 50, "50-199": (sz >= 50) & (sz < 200), "200-799": (sz >= 200) & (sz < 800), "800+": sz >= 800}.items()}
    return out


report["szz"] = table("szz", 365)
report["follow30"] = table("follow30", 30)
# how well does the cheap proxy agree with SZZ?
ev = [r for r in rows if split_t <= r["time"] <= t_end - 365 * DAY]
a = np.array([r["szz"] for r in ev]); b = np.array([r["follow30"] for r in ev])
report["proxy_vs_szz"] = {"both": int((a & b).sum()), "szz_only": int((a & ~b.astype(bool)).sum()), "proxy_only": int((~a.astype(bool) & b).sum()),
                          "neither": int(((1 - a) & (1 - b)).sum())}
print(json.dumps(report, indent=1))

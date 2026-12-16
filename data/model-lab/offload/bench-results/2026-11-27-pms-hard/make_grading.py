"""Build blind grading bundles: one markdown file per bug case with the ground truth, the task given to the
models, and every model's answer under a random letter. The letter-to-deployment key is saved separately."""
import json, os, random, re, subprocess, sys

REPO = "/home/mustafa/Projects/pharmacy-management-system"
RUNS = os.path.expanduser("~/.local/state/offload/pms-runs")
OUT = os.path.dirname(os.path.abspath(__file__)) + "/grading"
SPEC = os.path.dirname(os.path.abspath(__file__)) + "/pms-hard-cases.md"
cases = json.load(open(os.path.expanduser("~/.local/share/offload/pms_cases.json")))
cases = cases["cases"] if isinstance(cases, dict) else cases
spec = open(SPEC).read()
os.makedirs(OUT, exist_ok=True)
rng = random.Random(20261127)
key = {}
for c in cases:
    if c["id"].startswith("W"):
        continue
    n = c["id"][1:]
    sec = re.search(rf"## Case {n} - (.*?)(?=\n-{{10,}}|\Z)", spec, re.S).group(0)
    fix = re.search(r"Fix: ([0-9a-f]+)", sec).group(1)
    diff = subprocess.run(["git", "-C", REPO, "show", "--format=", fix, "--", "app"], capture_output=True, text=True).stdout
    deps = sorted(d for d in os.listdir(RUNS) if os.path.exists(f"{RUNS}/{d}/{c['id']}.md"))
    for sub in ("google",):  # free key dir is nested: google/gemini-4-hydrogen
        p = f"{RUNS}/{sub}"
        if os.path.isdir(p):
            deps = [d for d in deps if d != sub] + [f"{sub}/{x}" for x in os.listdir(p) if os.path.exists(f"{p}/{x}/{c['id']}.md")]
    rng.shuffle(deps)
    labels = [chr(65 + i) if i < 26 else "Z" + str(i) for i in range(len(deps))]
    key[c["id"]] = dict(zip(labels, deps))
    parts = [f"# Grading bundle {c['id']}: {c.get('title', '')}",
             "## Ground truth (from the spec; the fix commit is below)", sec,
             "## The fix commit's app/ diff (ground truth)", "```diff", diff[:30000], "```",
             "## The exact task every model received (prompt including the code)", "````text", c["prompt"], "````",
             "## Answers (anonymous; judge only the text)"]
    for lab, d in zip(labels, deps):
        parts += [f"### Answer {lab}", open(f"{RUNS}/{d}/{c['id']}.md").read().strip(), ""]
    open(f"{OUT}/{c['id']}.md", "w").write("\n\n".join(parts))
    print(c["id"], len(deps), "answers", sum(len(x) for x in parts) // 4, "tokens approx")
json.dump(key, open(f"{OUT}/KEY.json", "w"), indent=1)

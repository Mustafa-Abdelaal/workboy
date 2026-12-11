"""Refresh the RX sprint dashboard: plan vs actual vs ideal burnup chart, insights panel and timeline table.

Reads Azure Boards and Analytics with the PAT in PERSONAL_ACCESS_TOKEN (already base64 "user:token"), draws the chart,
uploads it to the RX wiki as an attachment, and rewrites the three Markdown widgets on the target dashboard.
The plan comes from each story's Finish Date: a story is planned to be done by the end of its Finish Date.
Usage: generate.py <dashboard id> [--dry-run]
"""
import base64, datetime as dt, json, os, sys, urllib.error, urllib.parse, urllib.request, collections
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

ORG = "https://dev.azure.com/milesegyptdt"; AN = "https://analytics.dev.azure.com/milesegyptdt/RX/_odata/v4.0-preview/"
PROJ = "1f9693ea-0fea-46fa-8fa4-9e55e6e49091"; TEAM = "eef039b7-5fed-4ba0-b396-2e52c09a046f"; WIKI = "dd8805fc-f1f5-4d76-ace2-f2281bf89f17"
AUTH = {"Authorization": "Basic " + os.environ["PERSONAL_ACCESS_TOKEN"]}
DONE = {"Done", "Released"}; TODO = {"To Do", "New"}
ICON = {"Done": "✅", "Released": "🚀", "To Do": "⏳", "New": "⏳", "Development In Progress": "🔨", "In Review": "👀",
        "Ready for Testing": "🧪", "Testing in Progress": "🧪", "Resolved": "🧪"}


def call(method, url, body=None, ctype="application/json", raw=False):
    data = body if isinstance(body, (bytes, type(None))) else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method, headers={**AUTH, "Content-Type": ctype})
    try:
        out = urllib.request.urlopen(req, timeout=60).read()
    except urllib.error.HTTPError as e:
        sys.exit("%s %s failed: %s %s" % (method, url[:120], e.code, e.read()[:400]))
    return out if raw else json.loads(out.decode("utf-8-sig") or "null")


def analytics(query):
    return call("GET", AN + urllib.parse.quote(query, safe="$=()/,'?&"))["value"]


def sprint_days(start, finish, working):
    names = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    d, out = start, []
    while d <= finish:
        if names[d.weekday()] in working:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def main():
    dash_id = sys.argv[1]; dry = "--dry-run" in sys.argv; today = dt.date.today()
    settings = call("GET", f"{ORG}/RX/{TEAM}/_apis/work/teamsettings?api-version=7.1")
    it = call("GET", f"{ORG}/RX/{TEAM}/_apis/work/teamsettings/iterations?$timeframe=current&api-version=7.1")["value"][0]
    start = dt.date.fromisoformat(it["attributes"]["startDate"][:10]); finish = dt.date.fromisoformat(it["attributes"]["finishDate"][:10])
    days = sprint_days(start, finish, settings["workingDays"]); n = len(days)
    day_no = sum(1 for d in days if d <= today)
    it_path = "RX\\" + it["name"]

    wiql = ("SELECT [System.Id] FROM WorkItems WHERE [System.TeamProject] = 'RX' AND [System.IterationPath] = '%s' "
            "AND [System.WorkItemType] IN ('User Story','Bug') AND [System.State] <> 'Removed'" % it_path.replace("\\", "\\\\"))
    ids = [w["id"] for w in call("POST", f"{ORG}/RX/{TEAM}/_apis/wit/wiql?api-version=7.1", {"query": wiql})["workItems"]]
    fields = "System.Id,System.WorkItemType,System.Title,System.State,System.AssignedTo,Microsoft.VSTS.Scheduling.StoryPoints," \
             "Microsoft.VSTS.Scheduling.StartDate,Microsoft.VSTS.Scheduling.FinishDate,Microsoft.VSTS.Common.StateChangeDate"
    items = call("GET", f"{ORG}/RX/_apis/wit/workitems?ids={','.join(map(str, ids))}&fields={fields}&api-version=7.1")["value"] if ids else []

    def f(w, k, short=True):
        v = w["fields"].get(k)
        if k == "System.AssignedTo":
            return (v or {}).get("displayName", "Unassigned").split()[0].capitalize() if short else (v or {}).get("displayName", "Unassigned")
        if k == "System.Title":
            return (v or "").split(" | ")[-1].replace("|", "/").strip()
        if k.endswith("Date") and v:
            return dt.date.fromisoformat(v[:10])
        return v

    stories = sorted([w for w in items if f(w, "System.WorkItemType") == "User Story"], key=lambda w: (f(w, "Microsoft.VSTS.Scheduling.StartDate") or finish, w["id"]))
    bugs = [w for w in items if f(w, "System.WorkItemType") == "Bug"]
    pts = lambda w: f(w, "Microsoft.VSTS.Scheduling.StoryPoints") or 0
    total = sum(pts(w) for w in stories)
    done_now = sum(pts(w) for w in stories if f(w, "System.State") in DONE)

    # Plan: points whose Finish Date is on or before each day. Ideal: straight line. Actual: Analytics daily snapshots, live value for today.
    plan = [sum(pts(w) for w in stories if (f(w, "Microsoft.VSTS.Scheduling.FinishDate") or finish) <= d) for d in days]
    ideal = [round(total * (i + 1) / n, 1) for i in range(n)]
    snap = analytics(f"WorkItemSnapshot?$apply=filter(Iteration/IterationPath eq '{it_path}' and WorkItemType eq 'User Story' "
                     f"and DateValue ge {start.isoformat()}Z)/groupby((DateValue,StateCategory),aggregate(StoryPoints with sum as Pts))")
    by_day = collections.defaultdict(float); scope_day = collections.defaultdict(float)
    for r in snap:
        d = dt.date.fromisoformat(r["DateValue"][:10]); scope_day[d] += r["Pts"] or 0
        if r["StateCategory"] in ("Resolved", "Completed"):
            by_day[d] += r["Pts"] or 0
    actual = []
    for d in days:
        if d > today:
            break
        actual.append(done_now if d == today else by_day.get(d, 0.0))

    # ---- chart
    fig, ax = plt.subplots(figsize=(6.2, 3.9), dpi=110)
    x = list(range(1, n + 1)); labels = [d.strftime("%a\n%-d %b") for d in days]
    ax.plot(x, plan, color="#2b6cb0", lw=2, marker="s", ms=4, label="Our plan (story Finish Dates)")
    ax.plot(x, ideal, color="#a0aec0", lw=1.6, ls="--", label="Azure ideal (straight line)")
    ax.plot(x[:len(actual)], actual, color="#2f855a", lw=2.6, marker="o", ms=5, label="Actual done (Done + Released)")
    ax.axhline(total, color="#e2e8f0", lw=1, zorder=0); ax.text(n + 0.25, total + 0.5, f"Sprint scope {total:g} pts", fontsize=7, color="#718096", ha="right")
    if actual:
        ax.annotate(f"{actual[-1]:g}", (len(actual), actual[-1]), textcoords="offset points", xytext=(6, -12), fontsize=8, color="#2f855a", weight="bold")
        ax.axvline(len(actual), color="#ed8936", lw=1, ls=":"); ax.text(len(actual) + 0.08, 0.6, "today", fontsize=7, color="#c05621")
    ax.set_xticks(x, labels, fontsize=7); ax.tick_params(axis="y", labelsize=7); ax.set_ylim(0, total * 1.12); ax.set_xlim(0.7, n + 0.3)
    ax.set_ylabel("Story points done", fontsize=8); ax.grid(axis="y", color="#edf2f7"); [s.set_visible(False) for s in ("top", "right") for s in [ax.spines[s]]]
    ax.legend(fontsize=7, loc="upper left", frameon=False)
    fig.tight_layout(); png = f"/tmp/claude-1000/rx-burnup-{it['name'].replace(' ', '')}-{dt.datetime.now():%Y%m%d%H%M}.png"
    os.makedirs(os.path.dirname(png), exist_ok=True); fig.savefig(png); plt.close(fig)

    # ---- insights
    i_today = day_no - 1
    plan_now = plan[i_today] if day_no else 0; ideal_now = ideal[i_today] if day_no else 0
    left_days = n - day_no; need = (total - done_now) / left_days if left_days else 0
    gap = done_now - plan_now
    verdict = "🟢 On plan" if gap >= 0 else ("🟠 Behind plan" if gap > -5 else "🔴 Well behind plan")
    nxt = [d for d in days if d > today][:2]
    attention = []
    for w in stories:
        s, st, fd = f(w, "System.State"), f(w, "Microsoft.VSTS.Scheduling.StartDate"), f(w, "Microsoft.VSTS.Scheduling.FinishDate")
        name = f"{w['id']} {f(w, 'System.Title')[:42]}"; who = f(w, "System.AssignedTo")
        if s in DONE:
            continue
        if fd and fd < today:
            attention.append(f"🔴 **Overdue** since {fd:%a %-d %b}: {name} ({who}, {s})")
        elif fd and (fd == today or fd in nxt):
            attention.append(f"🟠 **Due {fd:%a %-d %b}**, still {s}: {name} ({who})")
        if s in TODO and st and st <= today:
            attention.append(f"🟠 **Not started**, planned from {st:%a %-d %b}: {name} ({who})")
        moved = f(w, "Microsoft.VSTS.Common.StateChangeDate")
        if s not in TODO and moved and len([d for d in sprint_days(moved, today, settings["workingDays"]) if d != moved]) >= 3:
            attention.append(f"🟡 **No status change since {moved:%-d %b}**: {name} ({who}, {s})")
    owners = collections.OrderedDict()
    for w in stories:
        o = owners.setdefault(f(w, "System.AssignedTo"), [0, 0, 0]); o[0] += pts(w); o[1] += pts(w) if f(w, "System.State") in DONE else 0; o[2] += f(w, "System.State") not in DONE
    states = collections.Counter(); [states.__setitem__(f(w, "System.State"), states[f(w, "System.State")] + pts(w)) for w in stories]
    open_bugs = [w for w in bugs if f(w, "System.State") not in ("Resolved", "Closed", "Done", "Released")]

    md = [f"### {it['name']}: day {day_no} of {n}  ·  {verdict}", "",
          f"| Done | Plan today | Azure ideal today | Left | Needed per day |", "|:-:|:-:|:-:|:-:|:-:|",
          f"| **{done_now:g} / {total:g}** ({done_now / total:.0%}) | {plan_now:g} | {ideal_now:g} | {total - done_now:g} pts | {need:.1f} pts × {left_days} days |", "",
          "**Needs attention**", ""] + ([f"- {a}" for a in attention] or ["- Nothing overdue, due soon or stuck. 👍"]) + ["",
          "**Points by status**: " + " · ".join(f"{ICON.get(s, '')} {s} {p:g}" for s, p in sorted(states.items(), key=lambda kv: -kv[1])), "",
          "**Per person** (points done / owned, open stories)", "", "| Who | Done / owned | Open |", "|---|:-:|:-:|"] + \
         [f"| {o} | {v[1]:g} / {v[0]:g} | {v[2]} |" for o, v in owners.items()] + ["",
          f"**Bugs in sprint**: {len(open_bugs)} open, {len(bugs) - len(open_bugs)} resolved" + (" (" + ", ".join(f"{w['id']} {f(w, 'System.AssignedTo')}" for w in open_bugs) + ")" if open_bugs else ""), "",
          f"_Updated {dt.datetime.now():%a %-d %b %H:%M}. Plan = points whose Finish Date has passed. Done counts Done and Released._"]
    insights = "\n".join(md)

    head = " | ".join(("**%s**" if d == today else "%s") % d.strftime("%a %-d") for d in days)
    tl = ["### Timeline (from each story's Start Date and Finish Date)", "", f"| Story | Who | Pts | Status | {head} |", "|---|---|:-:|---|" + "|".join([":-:"] * n) + "|"]
    for w in stories:
        st = f(w, "Microsoft.VSTS.Scheduling.StartDate"); fd = f(w, "Microsoft.VSTS.Scheduling.FinishDate"); s = f(w, "System.State")
        cells = []
        for d in days:
            inside = st and fd and st <= d <= fd
            cells.append(("✅" if s in DONE else "◆") if inside and d == fd else ("■" if inside else "·"))
        tl.append(f"| [{w['id']}]({ORG}/RX/_workitems/edit/{w['id']}) {f(w, 'System.Title')[:38]} | {f(w, 'System.AssignedTo')} | {pts(w):g} | {ICON.get(s, '')} {s} | " + " | ".join(cells) + " |")
    tl += ["| **Planned done by end of day** | | | | " + " | ".join(f"**{p:g}**" for p in plan) + " |",
           "| Azure ideal | | | | " + " | ".join(f"{p:g}" for p in ideal) + " |", "",
           "_■ planned work day · ◆ due day · ✅ done. To change the plan, edit the story's Start Date or Finish Date in Azure Boards; this table and the chart follow on the next refresh._"]
    timeline = "\n".join(tl)

    if dry:
        print(insights, "\n\n", timeline, "\n\nchart:", png); return
    name = os.path.basename(png)
    call("PUT", f"{ORG}/RX/_apis/wiki/wikis/{WIKI}/attachments?name={name}&api-version=7.1", base64.b64encode(open(png, "rb").read()), "application/octet-stream")
    repo = call("GET", f"{ORG}/RX/_apis/wiki/wikis/{WIKI}?api-version=7.1")["repositoryId"]
    img = f"{ORG}/RX/_apis/git/repositories/{repo}/items?path=/.attachments/{name}&versionDescriptor.version=wikiMaster&download=false&resolveLfs=true&$format=octetStream&api-version=5.0"
    chart = f"### Burnup: our plan vs actual vs Azure ideal\n\n![Burnup chart]({img})"
    url = f"{ORG}/RX/{TEAM}/_apis/dashboard/dashboards/{dash_id}?api-version=7.1-preview.3"
    dash = call("GET", url)
    for w in dash["widgets"]:
        if w["contributionId"].endswith("MarkdownWidget"):
            s = w.get("settings") or ""
            w["settings"] = insights if s.startswith("### Sprint ") and "day " in s.split("\n")[0] or s.startswith("<!--insights") else \
                chart if s.startswith("### Burnup") else timeline if s.startswith("### Timeline") else s
    call("PUT", url, dash)
    print("updated", dash["name"], "| chart", name)


if __name__ == "__main__":
    main()

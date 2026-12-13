"""`workboy finish <slug>` and `workboy review finish <key>`: clean a run up for good once the owner is done with it.

Steps (each one skips when it is already done, so running finish twice is harmless):
  1. refuse while the run is running (its loop, its step process or a review command is alive);
  2. refuse when the worktree has uncommitted changes or the branch has commits on no remote, unless --force
     (with --force and --delete-branch, those commits are first kept on a new branch workboy/rescued-<commit>);
  3. show what will be removed and ask, unless --yes;
  4. remove the containers and their volumes (`docker compose down -v`);
  5. the profile's own teardown (the code `workboy worktree rm` runs): drops the run's databases, removes the worktree,
     deletes the local branch when asked;
  6. copy activity.jsonl, calls/, REPORT.md (and state.json, run.json, events.log) to
     <data dir>/runs/<repo>-<slug>/archive/, then remove the run folder <repo>/.git/workboy/runs/<slug>;
  7. status.json says `finished`; the worktree's row leaves data/worktrees.md; a review's setup.json says `finished`;
  8. when the run belongs to a feature with a feature backlog, its open items move to the main backlog.

`plan` is the dry run: what would be removed and what blocks it. The dashboard's Finish button shows it first.
"""

import datetime
import json
import os
import shutil
import sys

import activity
import containers
import featurebacklog
import runsdoc
import runstatus
import workboy as fm

ARCHIVE = "archive"
ARCHIVED = ("activity.jsonl", "calls", "state.json", "run.json", "events.log")


class FinishError(fm.WorkboyError):
    pass


def now_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def read_json(path):
    try:
        with open(path) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def run_dir(common, slug):
    return os.path.join(fm.runs_dir(common), slug)


def status_dir(common, slug):
    return os.path.dirname(runstatus.status_path(common, slug))


def archive_dir(common, slug):
    return os.path.join(status_dir(common, slug), ARCHIVE)


# ---------------------------------------------------------------- the feature a run belongs to

def feature_of(common, main_dir, st, given=None, root=None):
    """(repo name, feature name, where it came from) or (None, None, why not). From --feature (`<feature>` or
    `<repo>/<feature>`), else from the queue's map folder the run recorded when it sits in data/plans/<repo>/<feature>."""
    if given:
        repo, _, feat = given.rpartition("/")
        repo = repo or os.path.basename(main_dir)
        featurebacklog.check_name("repo", repo)
        featurebacklog.check_name("feature", feat)
        return repo, feat, "--feature"
    m = ((st or {}).get("vars") or {}).get("map")
    if not isinstance(m, str) or not m:
        return None, None, "the run was not started from a feature queue; give --feature to move a feature backlog"
    path = os.path.realpath(m if os.path.isabs(m) else os.path.join(main_dir, m))
    plans = os.path.realpath(os.path.join(featurebacklog.data_root(root), "plans"))
    if os.path.commonpath([plans, path]) != plans:
        return None, None, f"the run's map folder {m} is not under {plans}; give --feature to move a feature backlog"
    parts = os.path.relpath(path, plans).split(os.sep)
    if len(parts) < 2 or not all(featurebacklog.NAME_RE.match(p) for p in parts[:2]):
        return None, None, f"the run's map folder {m} is not a feature folder (data/plans/<repo>/<feature>)"
    return parts[0], parts[1], "the queue's map folder"


def open_items(repo, feature, root=None):
    try:
        return sum(1 for it in featurebacklog.list_items(repo, feature, root) if it["state"] == "open")
    except featurebacklog.BacklogError:
        return 0


# ---------------------------------------------------------------- the dry run

def locate(slug=None, repo=None, key=None):
    """(main checkout, git common dir, run slug, review setup or None)."""
    if key is not None:
        import review
        setup = review.load_setup(key)
        rp = setup.get("repo") or {}
        slug = setup.get("run_slug") or (setup.get("worktree") or {}).get("run_slug")
        if not rp.get("common") or not slug:
            raise FinishError(f"review '{key}' has no worktree recorded; nothing to finish")
        return rp.get("path") or runstatus.repo_path_of(rp["common"]), rp["common"], slug, setup
    slug = fm.validate_slug(slug)
    main_dir, common = fm.resolve_repo(repo)
    return main_dir, common, slug, None


def plan(main_dir, common, slug, setup=None, feature=None, delete_branch=False, root=None):
    """What finishing the run would do, and what blocks it. Reads only (git status, docker ps through run_alive)."""
    rd = run_dir(common, slug)
    rec = read_json(fm.run_json_path(common, slug))
    st = read_json(os.path.join(rd, "state.json"))
    status = read_json(runstatus.status_path(common, slug)) or {}
    p = {"slug": slug, "repo": main_dir, "run_dir": rd, "archive": archive_dir(common, slug),
         "status_file": runstatus.status_path(common, slug), "exists": os.path.isdir(rd) and rec is not None,
         "already_finished": False, "review": (setup or {}).get("key") or (rec or {}).get("review"),
         "worktree": None, "worktree_exists": False, "branch": None, "branch_exists": False, "delete_branch": delete_branch,
         "project": None, "databases": [], "closed": False, "dirty": [], "unpushed": 0, "blockers": [], "risks": [],
         "feature": None, "feature_repo": None, "feature_note": None, "feature_open": 0}
    frepo, feat, why = feature_of(common, main_dir, st, feature, root)
    if not feat and (status.get("finish") or {}).get("feature"):
        frepo, feat, why = status["finish"].get("feature_repo"), status["finish"]["feature"], "the earlier finish"
    if feat:
        has = os.path.isfile(featurebacklog.path_of(frepo, feat, root))
        p.update(feature=feat, feature_repo=frepo, feature_open=open_items(frepo, feat, root) if has else 0,
                 feature_note=f"from {why}" if has else f"from {why}; it has no feature backlog ({frepo}/{feat})")
    else:
        p["feature_note"] = why
    if not p["exists"]:
        p["already_finished"] = status.get("state") == "finished"
        if not p["already_finished"]:
            raise FinishError(f"no run '{slug}' recorded in {fm.runs_dir(common)}")
        return p
    wt, branch = rec.get("path"), rec.get("branch")
    p.update(worktree=wt, worktree_exists=bool(wt) and os.path.isdir(wt), branch=branch,
             project=containers.project_of(rec), closed=rec.get("status") == "closed")
    p["branch_exists"] = bool(branch) and fm.git(main_dir, "rev-parse", "--verify", "-q", f"refs/heads/{branch}",
                                                 check=False).returncode == 0
    if not p["closed"]:
        p["databases"] = list(dict.fromkeys((rec.get("databases") or {}).values()))
    if containers.run_alive(common, slug):
        p["blockers"].append({"kind": "running", "text": f"run '{slug}' is still running; stop it first "
                              f"(workboy run stop {slug}), or wait until it ends"})
    if p["worktree_exists"]:
        dirty = fm.git(wt, "status", "--porcelain", check=False).stdout.rstrip("\n")
        p["dirty"] = [line for line in dirty.split("\n") if line.strip()]
        if p["dirty"]:
            p["blockers"].append({"kind": "dirty", "text": f"the worktree {wt} has {len(p['dirty'])} uncommitted change(s); "
                                  "they are lost when it is removed. Commit them, or pass --force to throw them away"})
    if p["branch_exists"] and not p["review"]:   # a review branch never has an upstream: always "unpushed"
        n = fm.unpushed_count(main_dir, branch) or 0
        p["unpushed"] = n
        if n:
            keep = (" (with --delete-branch, they are first kept on a new branch workboy/rescued-<commit>)"
                    if delete_branch else " (the branch itself is kept, so they stay on this machine)")
            p["blockers"].append({"kind": "unpushed", "text": f"branch {branch} has {n} commit(s) on no remote. "
                                  f"Push them, or pass --force{keep}"})
    if delete_branch and rec.get("branch_reused"):
        p["blockers"].append({"kind": "branch_reused", "text": f"the run reused branch {branch}, which existed before "
                              "it (it may have a pull request); finish without --delete-branch, and delete it by hand "
                              "if you mean to"})
    return p


def removal_lines(p):
    """What finish removes, one plain line each."""
    if p["already_finished"]:
        return [f"nothing: run '{p['slug']}' is already finished (archive in {p['archive']})"]
    out = []
    if p["project"]:
        out.append(f"containers and volumes of compose project {p['project']} (docker compose down -v)")
    for name in p["databases"]:
        out.append(f"database {name}")
    if p["worktree_exists"]:
        out.append(f"worktree {p['worktree']}" + (" and its uncommitted changes" if p["dirty"] else ""))
    if p["delete_branch"] and p["branch_exists"]:
        out.append(f"local branch {p['branch']}")
    elif p["branch_exists"]:
        out.append(f"(kept) local branch {p['branch']}")
    out.append(f"run folder {p['run_dir']} (activity log, model calls and REPORT.md are copied to {p['archive']} first)")
    if p["feature"] and p["feature_open"]:
        out.append(f"(moved) {p['feature_open']} open item(s) of feature backlog {p['feature_repo']}/{p['feature']} "
                   "to the main backlog")
    return out


def public(p):
    """The plan as the dashboard gets it."""
    keys = ("slug", "repo", "review", "worktree", "branch", "project", "databases", "archive", "already_finished",
            "blockers", "dirty", "unpushed", "feature", "feature_repo", "feature_open", "feature_note")
    return dict({k: p.get(k) for k in keys}, dirty=p["dirty"][:30], removes=removal_lines(p),
                blocked=bool(p["blockers"]), running=any(b["kind"] == "running" for b in p["blockers"]))


# ---------------------------------------------------------------- doing it

def confirm(out):
    print("Finish this run? Type yes: ", end="", file=out, flush=True)
    try:
        return input().strip().lower() == "yes"
    except EOFError:
        return False


def copy_archive(rd, dest, common, slug):
    os.makedirs(dest, exist_ok=True)
    for name in ARCHIVED:
        src = os.path.join(rd, name)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(dest, name), dirs_exist_ok=True)
        elif os.path.isfile(src):
            shutil.copy2(src, os.path.join(dest, name))
    import engine
    rep = engine.report_path(common, slug)
    if os.path.isfile(rep):
        shutil.copy2(rep, os.path.join(dest, "REPORT.md"))


def remove_containers(rec, project):
    cmd = ["docker", "compose", "-p", project]
    if rec.get("compose_file") and os.path.isfile(rec["compose_file"]):
        cmd += ["-f", rec["compose_file"]]
    p = fm.run(cmd + ["down", "-v", "--remove-orphans"], check=False)
    if p.returncode != 0:
        raise FinishError(f"`docker compose down -v` failed for {project}: {(p.stderr or p.stdout or '').strip()[-300:]}")
    activity.log(None, "container", f"containers and volumes removed (compose project {project})", action="down",
                 project=project, volumes=True)


def write_finished(common, slug, p, transferred):
    path = runstatus.status_path(common, slug)
    st = read_json(path) or {"id": slug, "repo": os.path.basename(p["repo"]), "repo_path": p["repo"],
                             "kind": "review" if p["review"] else "build", "title": slug}
    act = os.path.join(p["archive"], activity.FILE)
    st.update(state="finished", closed=True, resume_command=None, park_reason=None, waiting_question=None, log=None,
              updated=now_iso(), activity=act if os.path.isfile(act) else None,
              finish={"at": now_iso(), "archive": p["archive"], "worktree": p["worktree"], "branch": p["branch"],
                      "branch_deleted": bool(p["delete_branch"]), "feature": p["feature"],
                      "feature_repo": p["feature_repo"], "moved_to_backlog": transferred})
    runstatus.write_atomic(path, st)


def move_backlog(p, root=None):
    """The feature's open items to the main backlog (idempotent). Returns the lines added, or None when there is none."""
    if not p["feature"] or not os.path.isfile(featurebacklog.path_of(p["feature_repo"], p["feature"], root)):
        return None
    try:
        added = featurebacklog.transfer(p["feature_repo"], p["feature"], root=root)
    except featurebacklog.BacklogError as e:
        fm.say(f"feature backlog {p['feature_repo']}/{p['feature']} was not moved: {e}")
        return None
    activity.log(None, "event", f"feature backlog {p['feature_repo']}/{p['feature']}: {len(added)} open item(s) moved "
                 "to the main backlog", action="backlog_transfer", feature=p["feature"], moved=len(added))
    return added


def finish(main_dir, common, slug, setup=None, yes=False, force=False, delete_branch=False, feature=None, root=None,
           out=None, interactive=None, ask=None):
    """Do the whole finish. Returns a dict {finished, already, moved, removed, rescued}. Raises FinishError when it
    refuses (nothing removed then)."""
    out = out or sys.stdout
    p = plan(main_dir, common, slug, setup, feature, delete_branch, root)
    if p["already_finished"]:
        activity.bind(p["archive"])
        fm.say(f"run '{slug}' is already finished; its archive is in {p['archive']}")
        moved = move_backlog(p, root)
        if moved:
            fm.say(f"moved {len(moved)} open item(s) of feature backlog {p['feature_repo']}/{p['feature']} to the main backlog")
        return {"finished": True, "already": True, "moved": moved or [], "removed": [], "rescued": None}
    running = [b for b in p["blockers"] if b["kind"] in ("running", "branch_reused")]
    if running:
        raise FinishError(running[0]["text"])
    if p["blockers"] and not force:
        raise FinishError("not finishing run '" + slug + "':\n  - " + "\n  - ".join(b["text"] for b in p["blockers"])
                          + ("\n" + "\n".join("      " + d for d in p["dirty"][:20]) if p["dirty"] else ""))
    lines = removal_lines(p)
    print(f"finishing run '{slug}' removes:", file=out)
    for line in lines:
        print(f"  - {line}", file=out)
    for b in p["blockers"]:
        print(f"  ! {b['text']} (going ahead: --force)", file=out)
    if not yes:
        interactive = sys.stdin.isatty() if interactive is None else interactive
        if not interactive:
            raise FinishError("not asking without a terminal; run it in a terminal or pass --yes")
        if not (ask or confirm)(out):
            raise FinishError("nothing removed")

    rd = p["run_dir"]
    activity.bind(rd)
    activity.log(None, "event", f"workboy finish: cleaning up run '{slug}'", action="finish_start", force=force,
                 delete_branch=delete_branch)
    rec = fm.load_run(common, slug)
    rescued = None
    if force and delete_branch and p["unpushed"] and p["branch_exists"]:
        import worktrees
        head = fm.git(main_dir, "rev-parse", f"refs/heads/{p['branch']}").stdout.strip()
        rescued, err = worktrees.rescue(main_dir, head)
        if err:
            raise FinishError(f"could not keep branch {p['branch']}'s unpushed commits on a new branch: {err}; nothing removed")
        fm.say(f"kept the unpushed commits of {p['branch']} on new branch {rescued}")
        activity.log(None, "git", f"unpushed commits of {p['branch']} kept on {rescued}", action="rescue", branch=rescued)
    if p["project"]:
        fm.say(f"removing the containers and volumes of {p['project']}")
        remove_containers(rec, p["project"])
    if not p["closed"]:
        fm.say("running the profile's teardown (databases, worktree" + (", branch" if delete_branch else "") + ")")
        profile = fm.load_profile(rec.get("profile") or "pms")
        if p["databases"]:
            fm.ensure_mysql_running(profile)   # dropping the databases needs the shared MySQL up
        profile.teardown(fm, rec, force=force or bool(p["review"]), delete_branch=delete_branch)
    elif delete_branch and p["branch_exists"]:
        fm.git(main_dir, "branch", "-D", p["branch"])
        activity.log(None, "git", f"branch {p['branch']} deleted", action="branch_delete", branch=p["branch"])
    if p["worktree"] and os.path.isdir(p["worktree"]):
        raise FinishError(f"the worktree {p['worktree']} is still there after the teardown; the run folder was kept")

    copy_archive(rd, p["archive"], common, slug)
    activity.log(None, "event", f"activity log, model calls and REPORT.md copied to {p['archive']}", action="archive")
    activity.bind(p["archive"])   # from here on the activity lines land in the archive copy
    runs = os.path.realpath(fm.runs_dir(common))
    if os.path.commonpath([runs, os.path.realpath(rd)]) != runs or os.path.realpath(rd) == runs:
        raise FinishError(f"refusing to remove {rd}: it is not a run folder")
    shutil.rmtree(rd)
    activity.log(None, "event", f"run folder {rd} removed", action="run_folder_removed", path=rd)
    runsdoc.refresh(common)

    if p["worktree"]:
        import worktrees
        day = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
        if worktrees.forget(p["worktree"], f"`workboy finish {slug}` removed {worktrees.tilde(p['worktree'])} on {day}."):
            activity.log(None, "event", "its row was removed from worktrees.md", action="worktrees_md")
    if setup is not None or p["review"]:
        import review
        try:
            s = setup or review.load_setup(p["review"])
            s["status"] = "finished"
            review.save_setup(s)
        except fm.WorkboyError:
            pass

    moved = move_backlog(p, root)
    write_finished(common, slug, p, len(moved) if moved is not None else None)
    activity.log(None, "event", f"run '{slug}' finished", action="finished")
    fm.say(f"run '{slug}' finished; activity log, model calls and REPORT.md are kept in {p['archive']}")
    if moved:
        fm.say(f"moved {len(moved)} open item(s) of feature backlog {p['feature_repo']}/{p['feature']} to the main backlog:")
        for line in moved:
            fm.say(f"  {line}")
    elif moved is not None:
        fm.say(f"feature backlog {p['feature_repo']}/{p['feature']}: no open items to move")
    return {"finished": True, "already": False, "moved": moved or [], "removed": lines, "rescued": rescued}


# ---------------------------------------------------------------- command line

def cmd_finish(args, profile=None):
    main_dir, common, slug, setup = locate(slug=getattr(args, "slug", None), repo=getattr(args, "repo", None),
                                           key=getattr(args, "key", None))
    finish(main_dir, common, slug, setup, yes=args.yes, force=args.force, delete_branch=args.delete_branch,
           feature=getattr(args, "feature", None))
    return 0


def add_arguments(p):
    p.add_argument("--yes", action="store_true", help="do not ask before removing")
    p.add_argument("--force", action="store_true",
                   help="go ahead although the worktree has uncommitted changes or the branch has unpushed commits")
    p.add_argument("--delete-branch", action="store_true", help="also delete the local branch")
    p.add_argument("--feature", help="the feature whose backlog moves to the main backlog (<feature> or <repo>/<feature>); "
                   "default: the feature folder the queue ran the run from")

"""Per-repo settings. Pure parsing; the only side effect is one warning when a repo has two settings files.

Two places, the first that exists wins:
  1. <data dir>/repos/<name>.toml, where <name> is the folder name of the repo's main checkout (a worktree maps to its
     main checkout). Lets a team repo carry no workboy file at all. The data dir is runstatus.data_dir().
  2. `.workboy.toml` in the repo root (the folder passed in).
When both exist the data-folder file is used and a warning names both.
A data-folder file must say which repo it is for, `repo = "<path of the main checkout>"` (a leading ~ expanded), since
two repos can have folders with the same name. Without that key, or when it names another repo, the file is ignored
with one warning and the repo's own `.workboy.toml` (if any) is used. `.workboy.toml` must not carry `repo`.

Keys (all optional, except `repo` in a data-folder file):
  repo               data-folder files only: path of the repo's main checkout the file is for (~ allowed)
  profile            name of a file in profiles/ (without .py)
  pipeline           pipeline file, relative to the repo or absolute, a leading ~ expanded (used when `run start` gets
                     no --pipeline); in a data-folder file give it absolute or with ~
  tools              table: tool name -> shell command run in the worktree
  env                table: environment variables for tools and shell stages (a leading ~ is expanded)
  allow              extra Claude permission rules for workers, e.g. "Bash(cargo check*)"
  commit_trailers    lines appended to the commit made by a publish stage with mode = "land"
  test_lock_tools    tools that take the machine-wide test lock (default: test, check)
  worker_hooks       true: workers run with the repo's own Claude Code hooks (default false: hooks disabled)
  main_branch        the branch a review merges in and diffs against: a name, or a list of names tried in order (the
                     first that exists on origin wins). Default: main, else master, else origin's default branch. Needed
                     when origin has both main and master and the one that is not found first is the real one
  development_branch the development branch(es) of the repo: a name or a list of names (all that exist on origin count).
                     Used by the branch checks to spot development work merged into a feature branch. Default:
                     development, develop, dev
  staging_branch     the same for staging. Default: staging, stg
  land_push          true (default) or false: whether `land` fetches and pushes (a publish stage's `push` key wins)
  review             table for `workboy review`: kinds (kind = ["path pattern", ...], replaces the defaults),
                     rule_keywords (kind = ["word", ...]), rules_index ("docs/rules/index.md" by default),
                     deep_words (kind = ["regex", ...]: changed lines matching one go to the deep check)
  rules              table: which rule files go with which paths (rulemap.py has the format): index (a markdown
                     rules index with a Paths column), always = ["rule file", ...], paths (rule file = ["glob", ...]),
                     words (rule file = ["word", ...]). Unknown keys inside it are warnings, not errors.
"""

import os
import re
import subprocess
import sys
import tomllib

FILENAME = ".workboy.toml"
REPOS_DIR = "repos"           # <data dir>/repos/<main checkout folder name>.toml
KEYS = ("repo", "profile", "pipeline", "tools", "env", "allow", "commit_trailers", "test_lock_tools", "land_push", "worker_hooks",
        "review", "rules", "main_branch", "development_branch", "staging_branch")
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
ENV_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
DEFAULT_TEST_LOCK_TOOLS = ["test", "check"]
DEFAULT_DEVELOPMENT_BRANCHES = ["development", "develop", "dev"]
DEFAULT_STAGING_BRANCHES = ["staging", "stg"]


class ConfigError(Exception):
    pass


def _strings(raw, key, errs):
    v = raw.get(key, [])
    if not isinstance(v, list) or not all(isinstance(x, str) and x.strip() for x in v):
        errs.append(f"{key} must be a list of non-empty strings")
        return []
    return list(v)


def _branch_names(raw, key, errs):
    """A branch setting: one name or a list of names. Returns the list (None when the key is not set)."""
    if key not in raw:
        return None
    v = raw[key]
    names = [v] if isinstance(v, str) else v
    if not isinstance(names, list) or not names or not all(
            isinstance(x, str) and x.strip() and not any(c.isspace() for c in x.strip()) for x in names):
        errs.append(f"{key} must be a branch name or a list of branch names, e.g. {key} = \"develop\" or "
                    f"{key} = [\"develop\", \"dev\"]")
        return None
    return [x.strip() for x in names]


def _expand(value):
    return ":".join(os.path.expanduser(p) for p in value.split(":"))


def _review(rv, errs):
    """The [review] table: kinds, rule_keywords and deep_words are tables of string lists; rules_index and skill (the
    repo's own review skill) are paths relative to the repo."""
    out = {}
    if not isinstance(rv, dict):
        errs.append("review must be a table")
        return out
    for k in rv:
        if k not in ("kinds", "rule_keywords", "rules_index", "deep_words", "skill"):
            errs.append(f"review: unknown key '{k}'")
    for key in ("kinds", "rule_keywords", "deep_words"):
        if key not in rv:
            continue
        t = rv[key]
        if not isinstance(t, dict) or not all(isinstance(v, list) and all(isinstance(x, str) and x for x in v)
                                              for v in t.values()):
            errs.append(f"review.{key} must be a table of name = [\"...\", ...]")
        else:
            out[key] = {n: list(v) for n, v in t.items()}
            for v in (t.values() if key == "deep_words" else []):
                for x in v:
                    try:
                        re.compile(x)
                    except re.error as e:
                        errs.append(f"review.deep_words: bad pattern '{x}': {e}")
    if "rules_index" in rv:
        if not isinstance(rv["rules_index"], str) or not rv["rules_index"].strip():
            errs.append("review.rules_index must be a path")
        else:
            out["rules_index"] = rv["rules_index"]
    if "skill" in rv:
        sk = rv["skill"]
        if not isinstance(sk, str) or not sk.strip():
            errs.append("review.skill must be a path")
        elif os.path.isabs(sk) or ".." in sk.replace("\\", "/").split("/"):
            errs.append("review.skill must be a path inside the repo (relative, no '..')")
        else:
            out["skill"] = sk.strip()
    return out


RULES_KEYS = ("index", "always", "paths", "words")


def _rules(rc, errs, name=FILENAME):
    """The [rules] table: index (a path), always (a list of rule files), paths and words (tables of rule file = string
    list). Returns the table with a "warnings" list (unknown keys); wrong types are errors."""
    out = {"warnings": []}
    if not isinstance(rc, dict):
        errs.append("rules must be a table")
        return out
    for k in rc:
        if k not in RULES_KEYS:
            out["warnings"].append(f"{name} rules: unknown key '{k}' ignored (known: {', '.join(RULES_KEYS)})")
    if "index" in rc:
        ix = rc["index"]
        if not isinstance(ix, str) or not ix.strip() or os.path.isabs(ix) or ".." in ix.split("/"):
            errs.append("rules.index must be a path inside the repo (relative, no '..')")
        else:
            out["index"] = ix.strip()
    if "always" in rc:
        out["always"] = _strings(rc, "always", errs)
    for key in ("paths", "words"):
        if key not in rc:
            continue
        t = rc[key]
        if not isinstance(t, dict) or not all(isinstance(v, list) and all(isinstance(x, str) and x.strip() for x in v)
                                              for v in t.values()):
            errs.append(f"rules.{key} must be a table of \"rule file\" = [\"...\", ...]")
        else:
            out[key] = {n: list(v) for n, v in t.items()}
    return out


def empty(repo_dir=None):
    return {"path": None, "profile": None, "pipeline": None, "tools": {}, "env": {}, "allow": [],
            "commit_trailers": [], "test_lock_tools": list(DEFAULT_TEST_LOCK_TOOLS), "land_push": True, "worker_hooks": False,
            "review": {}, "rules": None, "main_branch": None,
            "development_branch": None, "staging_branch": None}


def main_checkout(repo_dir):
    """The main checkout of the repo that holds `repo_dir` (a worktree maps to it); `repo_dir` itself outside git."""
    start = os.path.abspath(repo_dir or os.getcwd())
    try:
        p = subprocess.run(["git", "-C", start, "rev-parse", "--path-format=absolute", "--git-common-dir"],
                           text=True, capture_output=True)
    except OSError:
        return start
    if p.returncode != 0 or not p.stdout.strip():
        return start
    common = os.path.abspath(p.stdout.strip())
    return os.path.dirname(common)   # <main>/.git -> <main>, as workboy.resolve_repo does


def data_path(repo_dir):
    """<data dir>/repos/<folder name of the main checkout>.toml (it may not exist)."""
    import runstatus
    return os.path.join(runstatus.data_dir(), REPOS_DIR, os.path.basename(main_checkout(repo_dir)) + ".toml")


def repo_path(repo_dir):
    return os.path.join(os.path.abspath(repo_dir or os.getcwd()), FILENAME)


_WARNED = set()


def _warn_once(key, msg):
    if key not in _WARNED:
        _WARNED.add(key)
        print(f"workboy: warning: {msg}", file=sys.stderr)


def data_file_check(repo_dir):
    """(path, problem) for the data-folder file of the repo at `repo_dir`. problem is None when the file is for this
    repo (its `repo` key names the same main checkout) or cannot be read as TOML (load reports that); otherwise a
    sentence saying why the file is ignored. path is None when there is no data-folder file."""
    data = data_path(repo_dir)
    if not os.path.isfile(data):
        return None, None
    try:
        with open(data, "rb") as f:
            raw = tomllib.load(f)
    except (tomllib.TOMLDecodeError, OSError):
        return data, None
    main = main_checkout(repo_dir)
    value = raw.get("repo")
    if value is None:
        return data, (f"{data} has no `repo` key, so it is not known to be for {main}; ignoring it "
                      f"(add repo = \"{main}\" to use it)")
    if not isinstance(value, str) or not value.strip():
        return data, None   # a bad value: load names it as an error
    if os.path.realpath(os.path.expanduser(value.strip())) != os.path.realpath(main):
        return data, f"{data} is for repo = \"{value}\", not {main}; ignoring it"
    return data, None


def where(repo_dir, warn=True):
    """The settings file in effect for the repo at `repo_dir`, or None. The data-folder file wins over the repo's
    .workboy.toml when its `repo` key names this repo; with both, one warning per process names both. A data-folder file
    for another repo (or with no `repo`) is ignored with one warning."""
    local = repo_path(repo_dir)
    data, problem = data_file_check(repo_dir)
    if data and not problem:
        if warn and os.path.isfile(local):
            _warn_once((data, local), f"two settings files for this repo; using {data} and ignoring {local}")
        return data
    if data and warn:
        _warn_once((data, "ignored"), problem)
    return local if os.path.isfile(local) else None


def places(repo_dir):
    """Both places a repo's settings may live, for messages: 'A or B'."""
    return (f"{data_path(repo_dir)} (with repo = \"{main_checkout(repo_dir)}\") or {repo_path(repo_dir)}")


def label(cfg):
    """How messages name the file a config came from: `.workboy.toml` for the repo file, else its full path."""
    path = (cfg or {}).get("path")
    return FILENAME if not path or os.path.basename(path) == FILENAME else path


def load(repo_dir):
    """The validated config of the repo at `repo_dir` (from `where`), or None when it has no settings file."""
    path = where(repo_dir)
    if path is None:
        return None
    try:
        with open(path, "rb") as f:
            raw = tomllib.load(f)
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"{path} is not valid TOML: {e}")
    errs = [f"unknown key '{k}'" for k in raw if k not in KEYS]
    cfg = empty()
    cfg["path"] = path
    if "repo" in raw:
        if os.path.basename(path) == FILENAME:
            errs.append("repo belongs only in a data-folder settings file, not in .workboy.toml; remove it")
        elif not isinstance(raw["repo"], str) or not raw["repo"].strip():
            errs.append("repo must be the path of the repo's main checkout")
    prof = raw.get("profile")
    if prof is not None:
        if not isinstance(prof, str) or not re.match(r"^[a-z0-9_]+$", prof):
            errs.append("profile must be a profile name (lower-case letters, digits, _)")
        else:
            cfg["profile"] = prof
    pipe = raw.get("pipeline")
    if pipe is not None:
        if not isinstance(pipe, str) or not pipe.strip():
            errs.append("pipeline must be a path")
        else:
            pipe = os.path.expanduser(pipe)
            cfg["pipeline"] = pipe if os.path.isabs(pipe) else os.path.normpath(os.path.join(repo_dir, pipe))
    tools = raw.get("tools", {})
    if not isinstance(tools, dict):
        errs.append("tools must be a table of name = \"command\"")
    else:
        for n, c in tools.items():
            if not NAME_RE.match(n):
                errs.append(f"tools: bad tool name '{n}' (letters, digits, - and _)")
            elif not isinstance(c, str) or not c.strip():
                errs.append(f"tools.{n} must be a command string")
            else:
                cfg["tools"][n] = c
    env = raw.get("env", {})
    if not isinstance(env, dict):
        errs.append("env must be a table of NAME = \"value\"")
    else:
        for n, v in env.items():
            if not ENV_RE.match(n) or not isinstance(v, str):
                errs.append(f"env.{n} must be a string and the name a valid variable name")
            else:
                cfg["env"][n] = _expand(v)
    cfg["allow"] = _strings(raw, "allow", errs)
    cfg["commit_trailers"] = _strings(raw, "commit_trailers", errs)
    if "test_lock_tools" in raw:
        cfg["test_lock_tools"] = _strings(raw, "test_lock_tools", errs)
    for key in ("main_branch", "development_branch", "staging_branch"):
        names = _branch_names(raw, key, errs)
        if names:
            cfg[key] = names   # always a list; None when the setting is not there
    if "land_push" in raw:
        if not isinstance(raw["land_push"], bool):
            errs.append("land_push must be true or false")
        else:
            cfg["land_push"] = raw["land_push"]
    if "worker_hooks" in raw:
        if not isinstance(raw["worker_hooks"], bool):
            errs.append("worker_hooks must be true or false")
        else:
            cfg["worker_hooks"] = raw["worker_hooks"]
    if "review" in raw:
        cfg["review"] = _review(raw["review"], errs)
    if "rules" in raw:
        cfg["rules"] = _rules(raw["rules"], errs, label(cfg))
    if errs:
        raise ConfigError(f"{path}:\n  - " + "\n  - ".join(errs))
    return cfg

"""Per-repo settings: `.workboy.toml` in the repo root. Pure parsing, no side effects.

Keys (all optional):
  profile            name of a file in profiles/ (without .py)
  pipeline           pipeline file, relative to the repo or absolute (used when `run start` gets no --pipeline)
  tools              table: tool name -> shell command run in the worktree
  env                table: environment variables for tools and shell stages (a leading ~ is expanded)
  allow              extra Claude permission rules for workers, e.g. "Bash(cargo check*)"
  commit_trailers    lines appended to the commit made by a publish stage with mode = "land"
  test_lock_tools    tools that take the machine-wide test lock (default: test, check)
  worker_hooks       true: workers run with the repo's own Claude Code hooks (default false: hooks disabled)
  land_push          true (default) or false: whether `land` fetches and pushes (a publish stage's `push` key wins)
"""

import os
import re
import tomllib

FILENAME = ".workboy.toml"
KEYS = ("profile", "pipeline", "tools", "env", "allow", "commit_trailers", "test_lock_tools", "land_push", "worker_hooks")
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*$")
ENV_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
DEFAULT_TEST_LOCK_TOOLS = ["test", "check"]


class ConfigError(Exception):
    pass


def _strings(raw, key, errs):
    v = raw.get(key, [])
    if not isinstance(v, list) or not all(isinstance(x, str) and x.strip() for x in v):
        errs.append(f"{key} must be a list of non-empty strings")
        return []
    return list(v)


def _expand(value):
    return ":".join(os.path.expanduser(p) for p in value.split(":"))


def empty(repo_dir=None):
    return {"path": None, "profile": None, "pipeline": None, "tools": {}, "env": {}, "allow": [],
            "commit_trailers": [], "test_lock_tools": list(DEFAULT_TEST_LOCK_TOOLS), "land_push": True, "worker_hooks": False}


def load(repo_dir):
    """The validated config of the repo at `repo_dir`, or None when it has no .workboy.toml."""
    path = os.path.join(repo_dir, FILENAME)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, "rb") as f:
            raw = tomllib.load(f)
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"{path} is not valid TOML: {e}")
    errs = [f"unknown key '{k}'" for k in raw if k not in KEYS]
    cfg = empty()
    cfg["path"] = path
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
    if errs:
        raise ConfigError(f"{path}:\n  - " + "\n  - ".join(errs))
    return cfg

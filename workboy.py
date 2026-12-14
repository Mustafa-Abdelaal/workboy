#!/usr/bin/env python3
"""workboy: ready-to-use git worktrees (own container, own databases) for headless stages.

  workboy worktree new <slug> [--base REF] [--branch NAME] [--repo PATH]
  workboy worktree check <slug> [--repo PATH]     database gate, exit 0 only when both names are the run's
  workboy worktree list [--repo PATH]
  workboy worktree rm <slug> [--force] [--delete-branch] [--repo PATH]
  workboy tool test|pint|phpstan|artisan|checks <slug> [-- args]      safe commands for a run (also <run>/bin/<name>)
  workboy run start|status|watch|stop|resume|approve|answer|list|report ...   pipeline engine (engine.py)

Phase 1: no model tokens. Everything repo-specific lives in profiles/<name>.py.
"""

import argparse
import importlib.util
import json
import os
import re
import shlex
import shutil
import socket
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

if __name__ == "__main__":
    sys.modules.setdefault("workboy", sys.modules["__main__"])   # engine.py does `import workboy`

HERE = os.path.dirname(os.path.realpath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import activity  # noqa: E402
import repoconfig  # noqa: E402
import runsdoc  # noqa: E402  (after the path fix: workboy.py may run from anywhere)
import runstatus  # noqa: E402

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,23}$")
DB_NAME_RE = re.compile(r"^[A-Za-z0-9_]+$")


class WorkboyError(Exception):
    pass


def profile_names():
    """Every profile in profiles/ (a .py file not starting with _)."""
    d = os.path.join(HERE, "profiles")
    return sorted(f[:-3] for f in os.listdir(d) if f.endswith(".py") and not f.startswith("_"))


def repo_config(repo_dir):
    """The repo's settings (data/repos/<name>.toml, else .workboy.toml; repoconfig.where) as a validated dict, or None."""
    try:
        return repoconfig.load(repo_dir)
    except repoconfig.ConfigError as e:
        raise WorkboyError(str(e))


def pick_profile(explicit, repo=None):
    """Profile name: an explicit --profile, else `profile` of the repo's settings file, else "pms"."""
    if explicit:
        return explicit
    p = subprocess.run(["git", "-C", os.path.abspath(repo or os.getcwd()), "rev-parse", "--path-format=absolute",
                        "--git-common-dir"], text=True, capture_output=True)
    if p.returncode == 0:
        cfg = repo_config(os.path.dirname(p.stdout.strip()))
        if cfg and cfg["profile"]:
            return cfg["profile"]
    return "pms"


def load_profile(name="pms"):
    if not re.match(r"^[a-z0-9_]+$", name or ""):
        raise WorkboyError(f"bad profile name '{name}'")
    path = os.path.join(HERE, "profiles", f"{name}.py")
    if not os.path.isfile(path):
        raise WorkboyError(f"no profile '{name}' ({path})")
    spec = importlib.util.spec_from_file_location(f"workboy_profile_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod     # the profile's hooks look themselves up by name
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- pure helpers

def validate_slug(slug):
    if not SLUG_RE.match(slug or ""):
        raise WorkboyError(f"bad slug '{slug}': use 1-24 lower-case letters, digits and dashes, starting with a letter or digit")
    # rx_run_<a>_test / _tenant of one run must never equal another run's default name
    if slug.endswith("-test") or slug.endswith("-tenant"):
        raise WorkboyError(f"bad slug '{slug}': must not end in -test or -tenant (database names would collide)")
    return slug


def rewrite_env(text, updates):
    """Set KEY=value for each update. Comments, blank lines, order and unrelated keys stay.
    Every active `KEY=` line is replaced; a key that is missing is appended."""
    seen = set()
    out = []
    for line in text.split("\n"):
        m = re.match(r"^(\s*)(export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=", line)
        if m and m.group(3) in updates:
            key = m.group(3)
            out.append(f"{key}={updates[key]}")
            seen.add(key)
        else:
            out.append(line)
    result = "\n".join(out)
    missing = [k for k in updates if k not in seen]
    if missing:
        if not result.endswith("\n"):
            result += "\n"
        result += "".join(f"{k}={updates[k]}\n" for k in missing)
    return result


def env_get(text, key):
    val = None
    for line in text.split("\n"):
        m = re.match(r"^\s*(?:export\s+)?%s\s*=(.*)$" % re.escape(key), line)
        if m:
            val = m.group(1).strip().strip("'\"")
    return val


def foreign_databases(text, allowed):
    """Database names in an env file that are not in `allowed` (names only, never other values)."""
    bad = []
    for line in text.split("\n"):
        m = re.match(r"^\s*(?:export\s+)?([A-Za-z_]*DB_DATABASE|[A-Za-z_]*_DATABASE)\s*=(.*)$", line)
        if m:
            val = m.group(2).strip().strip("'\"")
            if val and val not in allowed:
                bad.append((m.group(1), val))
    return bad


def port_is_free(port):
    for fam, addr in ((socket.AF_INET, "0.0.0.0"), (socket.AF_INET6, "::")):
        try:
            s = socket.socket(fam, socket.SOCK_STREAM)
        except OSError:
            continue
        try:
            s.bind((addr, port))
        except OSError:
            return False
        finally:
            s.close()
    return True


def pick_free_port(start, taken=(), is_free=port_is_free):
    p = start
    while p < 65535:
        if p not in taken and is_free(p):
            return p
        p += 1
    raise WorkboyError(f"no free port from {start}")


def drop_guard(name, run, prefix):
    """DROP DATABASE is allowed only for a name recorded in this run's run.json AND starting with the prefix."""
    if not isinstance(name, str) or not DB_NAME_RE.match(name):
        raise WorkboyError(f"refusing to drop {name!r}: not a plain database name")
    if not name.startswith(prefix):
        raise WorkboyError(f"refusing to drop '{name}': does not start with {prefix}")
    if name not in set((run.get("databases") or {}).values()):
        raise WorkboyError(f"refusing to drop '{name}': not recorded in this run")
    return name


# ---- tiny YAML subset (maps, lists of scalars, scalars), enough for sail compose files

def _strip_comment(s):
    out, q = [], None
    for i, ch in enumerate(s):
        if q:
            if ch == q:
                q = None
        elif ch in "'\"":
            q = ch
        elif ch == "#" and (i == 0 or s[i - 1] in " \t"):
            break
        out.append(ch)
    return "".join(out).rstrip()


def _scalar(s):
    s = s.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in "'\"":
        return s[1:-1].replace("''", "'") if s[0] == "'" else s[1:-1]
    return s


def parse_yaml(text):
    lines = []
    for raw in text.split("\n"):
        s = _strip_comment(raw)
        if s.strip():
            lines.append((len(s) - len(s.lstrip(" ")), s.strip()))
    pos = [0]

    def parse_block(indent):
        if lines[pos[0]][1].startswith("- "):
            res = []
            while pos[0] < len(lines) and lines[pos[0]][0] == indent and lines[pos[0]][1].startswith("- "):
                res.append(_scalar(lines[pos[0]][1][2:]))
                pos[0] += 1
            return res
        res = {}
        while pos[0] < len(lines) and lines[pos[0]][0] == indent:
            content = lines[pos[0]][1]
            m = re.match(r"^((?:'[^']*'|\"[^\"]*\"|[^:'\"])+?):(?:\s+(.*))?$", content)
            if not m:
                raise WorkboyError(f"cannot parse yaml line: {content}")
            key, val = _scalar(m.group(1)), m.group(2)
            pos[0] += 1
            if val is None or val == "":
                if pos[0] < len(lines) and (lines[pos[0]][0] > indent or
                                            (lines[pos[0]][0] == indent and lines[pos[0]][1].startswith("- "))):
                    res[key] = parse_block(lines[pos[0]][0])
                else:
                    res[key] = ""
            else:
                res[key] = _scalar(val)
        return res

    return parse_block(lines[0][0]) if lines else {}


def _q(s):
    return "'" + str(s).replace("'", "''") + "'"


class Bare(str):
    """A scalar written without quotes (a number docker compose wants as a number, e.g. `cpus: 2`)."""


def dump_yaml(data, indent=0):
    pad = "    " * indent
    out = []
    for k, v in data.items():
        key = k if re.match(r"^[A-Za-z0-9_.\-]+$", k) else _q(k)
        if isinstance(v, dict):
            out.append(f"{pad}{key}:")
            out.extend(dump_yaml(v, indent + 1))
        elif isinstance(v, list):
            out.append(f"{pad}{key}:")
            out.extend(f"{pad}    - {_q(i)}" for i in v)
        else:
            out.append(f"{pad}{key}: {v if isinstance(v, Bare) else _q(v)}")
    return out


def interpolate(s, variables):
    def sub(m):
        name, default = m.group(1), m.group(3)
        val = variables.get(name)
        if val not in (None, ""):
            return val
        return default if default is not None else ""

    return re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(:?-([^}]*))?\}", sub, s)


def _interp_tree(node, variables):
    if isinstance(node, dict):
        return {k: _interp_tree(v, variables) for k, v in node.items()}
    if isinstance(node, list):
        return [_interp_tree(v, variables) for v in node]
    return interpolate(node, variables)


def generate_compose(base_compose_text, *, service, project, network, worktree, common_dir,
                     container_name, variables, extra_volumes=(), limits=None):
    """A compose file with only `service` from the base ref's own compose file, every ${VAR} resolved
    to a literal, the worktree and the main .git mounted, and an external network. `limits` ({"mem_limit": "2g",
    "cpus": "2"}) caps the container so one run can not starve the others. Pure function."""
    base = parse_yaml(base_compose_text)
    svc = (base.get("services") or {}).get(service)
    if not isinstance(svc, dict):
        raise WorkboyError(f"base compose file has no service '{service}'")
    svc = _interp_tree(svc, dict(variables, PWD=worktree))
    svc.pop("depends_on", None)
    svc.pop("links", None)
    build = svc.get("build")
    if isinstance(build, dict) and build.get("context") and not os.path.isabs(build["context"]):
        build["context"] = os.path.normpath(os.path.join(worktree, build["context"]))
    vols = []
    for v in svc.get("volumes", []):
        if v.startswith(".:") or v.startswith("./:"):
            v = worktree + ":" + v.split(":", 1)[1]
        vols.append(v)
    mount = f"{common_dir}:{common_dir}"
    if mount not in vols:
        vols.append(mount)
    vols.extend(extra_volumes)
    svc["volumes"] = vols
    svc["container_name"] = container_name
    svc["networks"] = ["sail"]
    if limits:
        caps = ((svc.get("deploy") or {}).get("resources") or {}).get("limits") if isinstance(svc.get("deploy"), dict) else None
        if isinstance(caps, dict):   # deploy.resources.limits would conflict with mem_limit / cpus
            caps.pop("memory", None)
            caps.pop("cpus", None)
            if not caps:   # never leave an empty mapping behind (dumped as a null, which compose refuses)
                svc["deploy"]["resources"].pop("limits")
                if not svc["deploy"]["resources"]:
                    svc["deploy"].pop("resources")
                if not svc["deploy"]:
                    svc.pop("deploy")
        if limits.get("mem_limit"):
            svc["mem_limit"] = str(limits["mem_limit"])
        if limits.get("cpus"):
            svc["cpus"] = Bare(str(float(limits["cpus"])).rstrip("0").rstrip("."))
    doc = {
        "name": project,
        "services": {service: svc},
        "networks": {"sail": {"external": "true", "name": network}},
    }
    text = "# generated by workboy; do not edit\n" + "\n".join(dump_yaml(doc)) + "\n"
    return text.replace("external: 'true'", "external: true")


# ---------------------------------------------------------------- shell plumbing

def run(cmd, check=True, cwd=None, env=None, capture=True, input=None):
    t0 = time.time()
    p = subprocess.run(cmd, cwd=cwd, env=env, text=True, input=input,
                       stdout=subprocess.PIPE if capture else None,
                       stderr=subprocess.PIPE if capture else None)
    activity.log_cmd(None, cmd, cwd, p.returncode, time.time() - t0, out=p.stdout or "", err=p.stderr or "")
    if check and p.returncode != 0:
        raise WorkboyError(failure_text(cmd, p.returncode, p.stdout, p.stderr))
    return p


# a line of a failed command's output that says why it failed (PHP prints its errors to stdout, docker to stderr)
ERROR_LINE = re.compile(r"(?i)\b(error|\w*exception|fatal|not found|failed|denied|refused|sqlstate\S*|no such|"
                        r"cannot|could not|unable to)\b|^FAIL")


def failure_text(cmd, rc, out, err, tail_lines=15, limit=1500):
    """The message of a failed command, the reason first so a cut-off message or console still shows it: the first
    lines of its output that look like an error, then the whole command (long arguments shortened), then the last
    lines it printed on stderr and stdout."""
    lines = [l.rstrip() for l in "\n".join(x for x in (err or "", out or "") if x).splitlines() if l.strip()]
    hits = []
    for l in lines:
        s = l.strip()[:300]
        if ERROR_LINE.search(s) and s not in hits:
            hits.append(s)
            if len(hits) == 3:
                break
    reason = " | ".join(hits) or (lines[-1].strip()[:300] if lines else "it printed nothing")
    shown = " ".join(shlex.quote(c if len(c) <= 120 else c[:100] + "...") for c in map(str, cmd))
    tail = "\n".join("    " + l for l in lines[-tail_lines:])
    if len(tail) > limit:
        tail = "    ..." + tail[-limit:]
    return (f"command failed ({rc}): {reason}\n  the command: {shown}"
            + (f"\n  its last output lines (stderr, then stdout):\n{tail}" if tail else ""))


def git(repo, *args, check=True):
    return run(["git", "-C", repo, *args], check=check)


def resolve_repo(path):
    """(main checkout dir, git common dir) from any dir inside the repo or one of its worktrees."""
    start = os.path.abspath(path or os.getcwd())
    p = run(["git", "-C", start, "rev-parse", "--path-format=absolute", "--git-common-dir"], check=False)
    if p.returncode != 0:
        raise WorkboyError(f"{start} is not inside a git repository")
    common = p.stdout.strip()
    return os.path.dirname(common), common


def runs_dir(common):
    return os.path.join(common, "workboy", "runs")


def run_json_path(common, slug):
    return os.path.join(runs_dir(common), slug, "run.json")


def load_run(common, slug):
    path = run_json_path(common, slug)
    if not os.path.isfile(path):
        raise WorkboyError(f"no run '{slug}' recorded ({path})")
    with open(path) as f:
        return json.load(f)


def save_run(common, run_rec):
    path = run_json_path(common, run_rec["slug"])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(run_rec, f, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def all_runs(common):
    """Every readable run record. A corrupt run.json is skipped with a note (`workboy heal <slug>` rebuilds it), so one
    broken file never stops a list."""
    d = runs_dir(common)
    res = []
    if os.path.isdir(d):
        for s in sorted(os.listdir(d)):
            p = os.path.join(d, s, "run.json")
            if os.path.isfile(p):
                try:
                    with open(p) as f:
                        rec = json.load(f)
                except (OSError, ValueError):
                    print(f"note: the run record {p} cannot be read; skipped it (repair it with: workboy heal {s})",
                          file=sys.stderr)
                    continue
                if isinstance(rec, dict):
                    res.append(rec)
    return res


def compose_cmd(rec, *args):
    return ["docker", "compose", "-p", rec["project"], "-f", rec["compose_file"], *args]


def sql(profile, statement):
    """Run one statement as MySQL root inside the shared container (the password never leaves it)."""
    p = run(["docker", "exec", "-e", f"SQL={statement}", profile.MYSQL_CONTAINER, "sh", "-c",
             'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -uroot -N -B -e "$SQL"'])
    return p.stdout


def database_exists(profile, name):
    if not DB_NAME_RE.match(name):
        raise WorkboyError(f"bad database name {name!r}")
    return name in sql(profile, f"SHOW DATABASES LIKE '{name}'").split()


def create_database(profile, name):
    if not name.startswith(profile.DB_PREFIX) or not DB_NAME_RE.match(name):
        raise WorkboyError(f"refusing to create '{name}'")
    sql(profile, f"CREATE DATABASE `{name}`")
    activity.log(None, "db", f"database {name} created", database=name, action="create")


def drop_database(profile, rec, name):
    drop_guard(name, rec, profile.DB_PREFIX)
    sql(profile, f"DROP DATABASE IF EXISTS `{name}`")
    activity.log(None, "db", f"database {name} dropped", database=name, action="drop")


class DockerDown(WorkboyError):
    """Docker itself is not running (not one container missing). A review or run that meets it parks; it does not fail."""


DOCKER_DOWN_HELP = ("Docker is not running on this machine. Start it with `sudo systemctl start docker`, "
                    "then run the same workboy command again")
DOCKER_WAIT_S = 600   # how long a command typed in a terminal waits for the owner to start Docker


def docker_reachable():
    """True when the Docker daemon answers (`docker info`). False when it is down or docker is not installed."""
    try:
        return run(["docker", "info", "--format", "{{.ServerVersion}}"], check=False).returncode == 0
    except OSError:
        return False


def interactive():
    try:
        return sys.stdin.isatty() and sys.stdout.isatty()
    except (AttributeError, ValueError):
        return False


def ensure_docker():
    """Make sure the Docker daemon runs. Tries `systemctl --no-ask-password start docker` (works when the owner's
    account may start it without a password); in a terminal it then asks the owner to start it and waits; elsewhere
    it raises DockerDown with the command to type. Returns a plain line when it started Docker, else None."""
    if docker_reachable():
        return None
    started = False
    if os.environ.get("WORKBOY_START_DOCKER", "1") != "0":   # 0: never try to start it (the test suite sets this)
        try:
            started = run(["systemctl", "--no-ask-password", "start", "docker"], check=False).returncode == 0
        except OSError:
            started = False
    if started:
        for _ in range(CONTAINER_WAIT_STEPS):
            if docker_reachable():
                return "Docker was not running; started it (systemctl start docker)"
            nap(2)
    if not interactive():
        raise DockerDown(DOCKER_DOWN_HELP)
    print("Docker is not running, and workboy may not start it without your password.\n"
          "In another terminal, type:  sudo systemctl start docker\n"
          f"workboy waits here for up to {DOCKER_WAIT_S // 60} minutes (Ctrl-C to stop).", flush=True)
    waited = 0
    while waited < DOCKER_WAIT_S:
        nap(3)
        waited += 3
        if docker_reachable():
            return "Docker was not running; it is now (started by hand)"
    raise DockerDown(DOCKER_DOWN_HELP)


def inspect_state(name):
    """A container's state ("running", "exited", ...), "absent" when Docker runs but the container does not exist.
    Raises DockerDown when Docker itself does not answer, so a dead daemon never reads as a missing container."""
    p = run(["docker", "inspect", "-f", "{{.State.Status}}", name], check=False)
    if p.returncode == 0:
        return p.stdout.strip()
    if not docker_reachable():
        raise DockerDown(DOCKER_DOWN_HELP)
    return "absent"


def container_state(rec):
    return inspect_state(rec["container"])


CONTAINER_WAIT_STEPS = 30   # polls of 2 seconds: about 60 seconds for a started container to be "running"


def nap(seconds):
    time.sleep(seconds)   # one place to patch, so tests never wait


def ensure_container_running(rec):
    """Start the run's container when it is stopped or gone (compose up, no build) and wait until it is running.
    Returns a plain line saying what was done, or None when it already ran. Raises when it cannot be started."""
    state = container_state(rec)
    if state == "running":
        return None
    if not rec.get("project") or not rec.get("compose_file") or not os.path.isfile(rec["compose_file"]):
        raise WorkboyError(f"container {rec['container']} is {state} and cannot be started: the run's compose file "
                           f"({rec.get('compose_file')}) is gone; remove the run and start the review again")
    p = run(compose_cmd(rec, "up", "-d", "--no-build"), check=False)
    if p.returncode != 0:
        raise WorkboyError(f"container {rec['container']} was {state} and `docker compose up` failed: "
                           f"{(p.stderr or p.stdout or '').strip()[-300:]}")
    for _ in range(CONTAINER_WAIT_STEPS):
        if container_state(rec) == "running":
            return f"container {rec['container']} was {state}; started it"
        nap(2)
    raise WorkboyError(f"container {rec['container']} was {state} and did not reach 'running' within "
                       f"{CONTAINER_WAIT_STEPS * 2} seconds after `docker compose up`")


def ensure_mysql_running(profile):
    """Start the shared MySQL container when it is stopped. Returns a plain line, or None when it already ran."""
    name = getattr(profile, "MYSQL_CONTAINER", None)
    if not name:
        return None
    def state():
        return inspect_state(name)
    st = state()
    if st == "running":
        return None
    if st == "absent":
        raise WorkboyError(f"the shared MySQL container {name} does not exist; start the shared stack first")
    p = run(["docker", "start", name], check=False)
    if p.returncode != 0:
        raise WorkboyError(f"the shared MySQL container {name} was {st} and `docker start` failed: "
                           f"{(p.stderr or p.stdout or '').strip()[-300:]}")
    for _ in range(CONTAINER_WAIT_STEPS):
        if state() == "running" and run(["docker", "exec", name, "true"], check=False).returncode == 0:
            return f"the shared MySQL container {name} was {st}; started it"
        nap(2)
    raise WorkboyError(f"the shared MySQL container {name} did not reach 'running' within {CONTAINER_WAIT_STEPS * 2} seconds")


def heal_environment(profile, rec):
    """Make a run's environment ready again before it is checked: MySQL started, the container started, recorded
    databases that vanished created again (empty; the tests load their own schema). Creates and starts only, never
    drops. Returns one plain line per repair."""
    lines = []
    if rec.get("profile", "pms") != "pms" or not rec.get("container"):
        return lines
    line = ensure_docker()
    if line:
        lines.append(line)
    line = ensure_mysql_running(profile)
    if line:
        lines.append(line)
    line = ensure_container_running(rec)
    if line:
        lines.append(line)
    for name in dict.fromkeys((rec.get("databases") or {}).values()):
        if not database_exists(profile, name):
            create_database(profile, name)   # keeps its own name guards
            lines.append(f"database {name} was missing; created it empty")
    return lines


def exec_in(rec, *cmd, user=None, check=True):
    args = ["exec", "-T"]
    if user:
        args += ["-u", user]
    return run(compose_cmd(rec, *args, rec["service"], *cmd), check=check)


def base_file(repo, ref, candidates):
    for name in candidates:
        p = git(repo, "show", f"{ref}:{name}", check=False)
        if p.returncode == 0:
            return name, p.stdout
    return None, None


def say(msg):
    print(msg, flush=True)
    activity.log(None, "note", msg)


# ---------------------------------------------------------------- commands

def find_vendor_donor(repo, lock_path, exclude):
    """Another worktree of the repo whose vendor/ can be copied: same composer.lock, AND its vendor/ was installed
    from that lock (vendor/composer/installed.json readable, no package at another version). A checkout whose
    vendor/ is behind its own lock would only hand the same out-of-date vendor/ on, run after run."""
    import hashlib
    import heal

    def digest(path):
        with open(path, "rb") as f:
            return hashlib.sha1(f.read()).hexdigest()
    want = digest(lock_path)
    cands = []
    for line in git(repo, "worktree", "list", "--porcelain").stdout.split("\n"):
        if line.startswith("worktree "):
            cands.append(line[9:])
    for d in cands:
        if os.path.realpath(d) == os.path.realpath(exclude):
            continue
        lock = os.path.join(d, "composer.lock")
        if os.path.isfile(lock) and os.path.isfile(os.path.join(d, "vendor", "autoload.php")):
            if digest(lock) != want:
                continue
            if heal.read_json(os.path.join(d, "vendor", "composer", "installed.json"))[1] != "ok":
                continue
            if not heal.stale_vendor(d):
                return d
    return None


def effective_databases(rec, env_name=None):
    """What the app inside the container resolves for the default, landlord and tenant connections."""
    php = ("echo 'WORKBOY_JSON:'.json_encode(['cached'=>file_exists(base_path('bootstrap/cache/config.php')),"
           "'env'=>app()->environment(),"
           "'default'=>config('database.connections.'.config('database.default').'.database'),"
           "'landlord'=>config('database.connections.landlord.database'),"
           "'tenant'=>config('database.connections.tenant.database')]);")
    cmd = ["php", "artisan", "tinker", "--no-interaction"]
    if env_name:
        cmd.append(f"--env={env_name}")
    cmd.append(f"--execute={php}")
    out = exec_in(rec, *cmd, user=rec["exec_user"]).stdout
    m = re.search(r"WORKBOY_JSON:(\{.*\})", out)
    if not m:
        raise WorkboyError("could not read the effective database names from the container")
    return json.loads(m.group(1))


def phpunit_db_overrides(rec):
    """DB_* entries phpunit.xml (as the container sees it) would set when running tests."""
    for name in rec["phpunit_candidates"]:
        p = exec_in(rec, "cat", name, check=False)
        if p.returncode == 0 and p.stdout.strip():
            try:
                root = ET.fromstring(p.stdout)
            except ET.ParseError:
                raise WorkboyError(f"{name} in the container is not valid XML")
            res = {}
            for el in root.iter("env"):
                n = el.get("name", "")
                if n.endswith("DB_DATABASE") or n in ("DB_URL", "DATABASE_URL"):
                    res[n] = el.get("value", "")
            return name, res
    return None, {}


def container_file(rec, name):
    """The text of `name` (relative to the app folder) as the run's running container sees it, or None when it can
    not be read."""
    p = exec_in(rec, "cat", name, user=rec.get("exec_user"), check=False)
    return p.stdout if p.returncode == 0 else None


def cmd_check(args, profile):
    _, common = resolve_repo(args.repo)
    rec = load_run(common, validate_slug(args.slug))
    if rec.get("status") == "closed":
        raise WorkboyError(f"run '{rec['slug']}' is closed")
    if rec.get("profile", "pms") != "pms":
        say(f"OK (profile {rec['profile']} has no databases)")
        return 0
    dbs = rec["databases"]
    problems = []
    if container_state(rec) != "running":
        raise WorkboyError(f"container {rec['container']} is not running")
    d = effective_databases(rec)
    t = effective_databases(rec, "testing")
    allowed = set(dbs.values())
    pname, pov = phpunit_db_overrides(rec)
    profile = profile or load_profile(rec.get("profile", "pms"))
    envt_path = os.path.join(rec["path"], ".env.testing")
    envt_value = env_get(open(envt_path).read(), profile.TENANT_TEST_ENV) if os.path.isfile(envt_path) else None
    problems += profile.tenant_test_problems(dbs, envt_value)

    say(f"default environment ({d['env']}): database = {d['default']}")
    say(f"testing environment ({t['env']}): database = {t['default']}")
    if d["default"] != dbs["default"]:
        problems.append(f"default database is {d['default']}, expected {dbs['default']}")
    if t["default"] != dbs["test"]:
        problems.append(f"testing database is {t['default']}, expected {dbs['test']}")
    for label, info in (("default", d), ("testing", t)):
        if info["cached"]:
            problems.append(f"bootstrap/cache/config.php exists ({label}); it would override .env files")
        for conn in ("landlord", "tenant"):
            if info[conn] not in allowed:
                problems.append(f"{label} {conn} connection points at {info[conn]}, not one of this run's databases")
    for n, v in pov.items():
        if v not in allowed:
            problems.append(f"{pname} sets {n}={v}, which is not one of this run's databases")
        elif n == "DB_DATABASE" and v != dbs["test"]:
            problems.append(f"{pname} sets DB_DATABASE={v}, expected {dbs['test']}")
        elif n == profile.TENANT_TEST_ENV and dbs.get("tenant_test") and v != dbs["tenant_test"]:
            problems.append(f"{pname} sets {n}={v}, expected {dbs['tenant_test']}")
    if pname:
        shown = ", ".join(f"{n}={v}" for n, v in pov.items()) or "no database entries"
        say(f"phpunit ({pname}) database entries: {shown}")
    if problems:
        for p in problems:
            print("FAIL: " + p, file=sys.stderr)
        return 1
    say("OK")
    return 0


def branch_exists_checked(main_dir, branch, base):
    """True when the branch already exists and may be reused; False when it does not exist.
    A reused branch must contain the base (base is an ancestor of the branch tip), else it has diverged."""
    if git(main_dir, "rev-parse", "--verify", "-q", f"refs/heads/{branch}", check=False).returncode != 0:
        return False
    if git(main_dir, "merge-base", "--is-ancestor", base, f"refs/heads/{branch}", check=False).returncode != 0:
        raise WorkboyError(f"branch '{branch}' has diverged from base '{base}' (base is not an ancestor of the branch); "
                           f"not reusing it")
    return True


def run_compose_text(profile, main_dir, common, rec, base, compose_text, env_text, limits):
    """The run's compose.yml text: only the one PHP service, under the run's own project and container name. Writes
    the run's patched phpunit file next to it (and records it in rec["phpunit_override"])."""
    state_dir = os.path.dirname(rec["compose_file"])
    extra = []
    pname, ptext = base_file(main_dir, base, profile.PHPUNIT_CANDIDATES)
    rec["phpunit_override"] = None
    if ptext is not None:
        patched, changed = profile.patch_phpunit_xml(ptext, rec["planned_databases"]["test"])
        if changed:
            ppath = os.path.join(state_dir, pname)
            os.makedirs(state_dir, exist_ok=True)
            with open(ppath, "w") as f:
                f.write(patched)
            extra.append(f"{ppath}:/var/www/html/{pname}:ro")
            rec["phpunit_override"] = ppath
    variables = {k: v for k, v in (
        (m.group(1), m.group(2).strip().strip("'\"")) for m in
        (re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$", l) for l in env_text.split("\n")) if m)}
    variables.update({"WWWUSER": str(os.getuid()), "WWWGROUP": str(os.getgid())})
    return generate_compose(compose_text, service=profile.SERVICE, project=rec["project"], network=profile.NETWORK,
                            worktree=rec["path"], common_dir=common, container_name=rec["container"],
                            variables=variables, extra_volumes=extra, limits=limits)


def cmd_new(args, profile):
    slug = validate_slug(args.slug)
    if profile.NAME != "pms":
        profile.provision(sys.modules[__name__], slug, args.base, args.branch, args.repo)
        say(f"ready: {load_run(resolve_repo(args.repo)[1], slug)['path']}")
        runsdoc.refresh(resolve_repo(args.repo)[1])
        return 0
    main_dir, common = resolve_repo(args.repo)
    t0 = time.time()
    base = args.base or profile.DEFAULT_BASE
    branch = args.branch or f"feature/{slug}"
    wt = profile.worktree_path(slug)
    dbs = profile.db_names(slug)
    project = profile.project_name(slug)
    container = f"{project}-{profile.SERVICE}-1"
    state_dir = os.path.join(runs_dir(common), slug)

    old = run_json_path(common, slug)
    if os.path.exists(old):
        if load_run(common, slug).get("status") != "closed":
            raise WorkboyError(f"run '{slug}' already recorded; remove it first (workboy worktree rm {slug})")
        os.replace(old, os.path.join(os.path.dirname(old), time.strftime("run.closed-%Y%m%d-%H%M%S.json")))
    if os.path.exists(wt):
        raise WorkboyError(f"{wt} already exists")
    if git(main_dir, "rev-parse", "--verify", "-q", f"{base}^{{commit}}", check=False).returncode != 0:
        raise WorkboyError(f"base '{base}' is not a known commit")
    branch_reused = branch_exists_checked(main_dir, branch, base)
    reuse = bool(getattr(args, "reuse_databases", False))   # a review heals its own leftovers: same names, no other run uses them
    if reuse:
        in_use = {v for r in all_runs(common) if r.get("status") != "closed" and r.get("slug") != slug
                  for v in list((r.get("databases") or {}).values()) + list((r.get("planned_databases") or {}).values())}
    ensure_docker()
    ensure_mysql_running(profile)   # the database checks below need the shared MySQL up
    for key in dbs:
        if database_exists(profile, dbs[key]) and not (reuse and dbs[key] not in in_use):
            raise WorkboyError(f"database {dbs[key]} already exists; not touching it")
    env_src = os.path.join(main_dir, ".env")
    envt_src = os.path.join(main_dir, ".env.testing")
    for f in (env_src, envt_src):
        if not os.path.isfile(f):
            raise WorkboyError(f"{f} is missing")

    compose_name, compose_text = base_file(main_dir, base, profile.COMPOSE_CANDIDATES)
    if compose_text is None:
        raise WorkboyError(f"no compose file in {base}")
    limits = None
    if hasattr(profile, "container_limits"):
        try:
            limits = profile.container_limits()   # checked before anything is created
        except ValueError as e:
            raise WorkboyError(str(e))

    taken = set()
    for r in all_runs(common):
        if r.get("status") != "closed":
            taken.update((r.get("ports") or {}).values())
    ports = {}
    for key, start in profile.PORT_START.items():
        ports[key] = pick_free_port(start, taken)
        taken.add(ports[key])

    rec = {
        "slug": slug, "status": "creating", "profile": profile.NAME,
        "repo": main_dir, "git_common_dir": common,
        "path": wt, "branch": branch, "base": base,
        "project": project, "container": container, "service": profile.SERVICE,
        "exec_user": profile.EXEC_USER,
        "ports": ports, "databases": {}, "planned_databases": dbs,
        "compose_file": os.path.join(state_dir, "compose.yml"),
        "phpunit_candidates": profile.PHPUNIT_CANDIDATES,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "branch_reused": branch_reused,
    }
    os.makedirs(state_dir, exist_ok=True)
    activity.bind(state_dir)
    save_run(common, rec)

    if branch_reused:
        say(f"[1/8] git worktree add {wt} (existing branch {branch}, reused)")
        git(main_dir, "worktree", "add", "-q", wt, branch)
    else:
        say(f"[1/8] git worktree add {wt} ({branch} from {base})")
        git(main_dir, "worktree", "add", "-q", "-b", branch, wt, base)
    activity.log(None, "worktree", f"worktree created: {wt} (" + (f"existing branch {branch} reused; base {base}" if branch_reused
                 else f"branch {branch} from {base}") + ")", action="create", path=wt,
                 branch=branch, base=base, slug=slug, branch_reused=branch_reused)
    rec["worktree_created"] = True
    save_run(common, rec)

    say("[2/8] databases")
    for key in dbs:
        if not (reuse and database_exists(profile, dbs[key])):
            create_database(profile, dbs[key])
        rec["databases"][key] = dbs[key]
        save_run(common, rec)
    say(f"      created {', '.join(dbs.values())}" + (" (existing ones from an earlier run of this review reused)" if reuse else ""))

    say("[3/8] .env and .env.testing")
    allowed = profile.allowed_databases(dbs)
    env_text = rewrite_env(open(env_src).read(), profile.env_updates(slug, ports, dbs))
    envt_text = rewrite_env(open(envt_src).read(), profile.env_testing_updates(slug, dbs))
    for label, text in ((".env", env_text), (".env.testing", envt_text)):
        bad = foreign_databases(text, allowed)
        if bad:
            raise WorkboyError(f"{label} still names other databases: {', '.join(k for k, _ in bad)} "
                               f"(values: {', '.join(v for _, v in bad)}); run left in place, remove with: workboy worktree rm {slug} --force")
    for name, text in ((".env", env_text), (".env.testing", envt_text)):
        with open(os.path.join(wt, name), "w") as f:
            f.write(text)
        os.chmod(os.path.join(wt, name), 0o600)

    say("[4/8] compose file")
    text = run_compose_text(profile, main_dir, common, rec, base, compose_text, env_text, limits)
    with open(rec["compose_file"], "w") as f:
        f.write(text)
    rec["sail"] = f"cd {wt} && SAIL_FILES={rec['compose_file']} vendor/bin/sail"
    save_run(common, rec)

    say("[5/8] dependencies")
    lock = os.path.join(wt, "composer.lock")
    donor = find_vendor_donor(main_dir, lock, wt) if os.path.isfile(lock) else None
    need_composer = False
    if donor:
        say(f"      copying vendor/ from {donor} (same composer.lock)")
        run(["cp", "-a", "--reflink=auto", os.path.join(donor, "vendor"), os.path.join(wt, "vendor")])
        rec["vendor_from"] = donor
    else:
        need_composer = True
        say("      no sibling whose vendor/ was installed from the same composer.lock; composer install will run in the "
            "container")
    say("      node_modules / built assets: not needed for PHP tests (skipped)")

    say("[6/8] starting container")
    try:
        run(compose_cmd(rec, "up", "-d", "--no-build"), capture=True)
        activity.log(None, "container", f"containers started (compose project {rec['project']})", action="up",
                     project=rec["project"], container=rec["container"], ports=rec["ports"])
        rec["status"] = "running"
        save_run(common, rec)

        if need_composer:
            say("      composer install ...")
            exec_in(rec, "composer", "install", "--no-interaction", "--prefer-dist", user=rec["exec_user"])

        say("[7/8] waiting for php artisan")
        deadline = time.time() + 180
        ver = None
        while time.time() < deadline:
            p = exec_in(rec, "php", "artisan", "--version", user=rec["exec_user"], check=False)
            if p.returncode == 0 and "Laravel" in p.stdout:
                ver = p.stdout.strip()
                break
            time.sleep(3)
        if not ver:
            raise WorkboyError(f"container did not answer php artisan --version in 180s; run left in place: workboy worktree rm {slug} --force")
        say(f"      {ver}")

        say("[8/8] effective databases (read inside the container)")
        d = effective_databases(rec)
        t = effective_databases(rec, "testing")
        say(f"      default environment: {d['default']}")
        say(f"      testing environment: {t['default']}")
        rec["ready_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        activity.log(None, "worktree", f"worktree ready in {round(time.time() - t0, 1)}s", action="ready", path=wt,
                     databases=rec["databases"], effective_default_db=d["default"], effective_testing_db=t["default"])
        rec["seconds_to_ready"] = round(time.time() - t0, 1)
        save_run(common, rec)
        if hasattr(profile, "write_wrappers"):
            profile.write_wrappers(sys.modules[__name__], rec)
    except BaseException:   # the run is left in place for `worktree rm`, but its containers do not keep running
        import containers
        containers.stop(rec, "making the worktree failed after its containers were started", common)
        raise
    say(f"ready in {rec['seconds_to_ready']}s: {wt}  (run `workboy worktree check {slug}` before any test)")
    runsdoc.refresh(common)
    return 0


def unpushed_count(repo, branch):
    p = git(repo, "rev-list", "--count", branch, "--not", "--remotes", check=False)
    return int(p.stdout.strip()) if p.returncode == 0 and p.stdout.strip().isdigit() else None


def cmd_list(args, profile):
    main_dir, common = resolve_repo(args.repo)
    runs = all_runs(common)
    if not runs:
        say("no runs recorded")
    for r in runs:
        n = unpushed_count(main_dir, r["branch"])
        unp = "branch gone" if n is None else ("unpushed commits: %d" % n if n else "no unpushed commits")
        state = "closed" if r.get("status") == "closed" else (container_state(r) if r.get("profile", "pms") == "pms" else "none")
        say(f"{r['slug']}\t{r['branch']}\t{r['path']}\tcontainer: {state}\t{unp}")
    return 0


def cmd_rm(args, profile):
    slug = validate_slug(args.slug)
    main_dir, common = resolve_repo(args.repo)
    rec = load_run(common, slug)
    activity.bind(os.path.join(runs_dir(common), slug))
    if rec.get("status") == "closed":
        raise WorkboyError(f"run '{slug}' is already closed")
    if args.delete_branch and rec.get("branch_reused"):
        raise WorkboyError(
            f"run '{slug}' reused branch {rec.get('branch')}, which already existed (it may have a pull request), "
            "so deleting it would delete that branch on this machine. Nothing was removed. "
            "To delete it anyway, delete the branch by hand with git (git branch -D <branch>).")
    if rec.get("profile", "pms") != "pms":
        load_profile(rec["profile"]).teardown(sys.modules[__name__], rec, args.force, args.delete_branch)
        say(f"run '{slug}' closed")
        runsdoc.refresh(common)
        runstatus.write_from_disk(common, slug)
        return 0
    wt, branch = rec["path"], rec["branch"]
    wt_exists = os.path.isdir(wt)
    if not args.force:
        if wt_exists:
            dirty = git(wt, "status", "--porcelain").stdout.strip()
            if dirty:
                raise WorkboyError(f"{wt} has uncommitted changes; commit them or use --force\n{dirty[:600]}")
        n = unpushed_count(main_dir, branch)
        if n:
            raise WorkboyError(f"branch {branch} has {n} commit(s) not on any remote; push them or use --force")
    if not rec["project"].startswith(profile.PROJECT_PREFIX) or not rec["container"].startswith(profile.PROJECT_PREFIX):
        raise WorkboyError("recorded container/project name does not look like a run's; refusing")

    say("stopping this run's container")
    if os.path.isfile(rec["compose_file"]):
        run(compose_cmd(rec, "down", "--remove-orphans"), check=False)
        activity.log(None, "container", f"containers stopped (compose project {rec['project']})", action="down",
                     project=rec["project"], container=rec["container"])
    if container_state(rec) != "absent":
        run(["docker", "rm", "-f", rec["container"]], check=False)

    say("dropping this run's databases")
    for name in list(rec["databases"].values()):
        drop_database(profile, rec, name)
        say(f"      dropped {name}")

    if wt_exists:
        say("removing the worktree")
        cmd = ["worktree", "remove"] + (["--force"] if args.force else []) + [wt]
        git(main_dir, *cmd)
        activity.log(None, "worktree", f"worktree removed: {wt}", action="remove", path=wt, branch=branch)
    if args.delete_branch:
        if git(main_dir, "rev-parse", "--verify", "-q", f"refs/heads/{branch}", check=False).returncode == 0:
            git(main_dir, "branch", "-D", branch)
            say(f"deleted branch {branch}")
    rec["status"] = "closed"
    rec["closed_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    save_run(common, rec)
    activity.log(None, "cleanup", f"run '{slug}' closed", slug=slug, branch_deleted=bool(args.delete_branch))
    say(f"run '{slug}' closed (record kept in {run_json_path(common, slug)})")
    runsdoc.refresh(common)
    runstatus.write_from_disk(common, slug)
    return 0


def cmd_tool(args, profile):
    """workboy tool <name> <slug> [--repo P] [-- args]: a safe command for a run (the profile decides what is allowed)."""
    _, common = resolve_repo(args.repo)
    rec = load_run(common, validate_slug(args.slug))
    prof = load_profile(rec.get("profile", "pms"))
    if not hasattr(prof, "tool"):
        raise WorkboyError(f"profile '{prof.NAME}' has no tools")
    activity.bind(os.path.join(runs_dir(common), rec["slug"]))
    t0 = time.time()
    activity.log(None, "tool", f"tool {args.name} started: {' '.join(args.args)}".rstrip(), tool=args.name, args=list(args.args),
                 phase="start", cwd=rec.get("path"))
    if rec.get("profile", "pms") == "pms" and rec.get("status") != "closed" and rec.get("container"):
        # the container may have stopped since the run began (Docker restarted, the review command ended): start it
        line = ensure_container_running(rec)
        if line:
            say(line)
    rc = None
    try:
        rc = prof.tool(sys.modules[__name__], rec, args.name, list(args.args))
        return rc
    finally:
        activity.log(None, "tool", f"tool {args.name} finished: exit {rc}", tool=args.name, args=list(args.args),
                     phase="end", exit_code=rc, seconds=round(time.time() - t0, 2))


def cmd_queue_status(args, profile):
    import workqueue
    return workqueue.cmd_status(args, profile)


def cmd_queue_run(args, profile):
    import workqueue
    return workqueue.cmd_run(args, profile)


def cmd_worktrees_report(args, profile):
    import worktrees
    return worktrees.cmd_report(args, profile)


def cmd_worktrees_clean(args, profile):
    import worktrees
    return worktrees.cmd_clean(args, profile)


def cmd_config_where(args, profile):
    """Print the settings file in effect for the repo, or "none" with the two places it may live; plus a line naming a
    data-folder file that was ignored because its `repo` key is missing or names another repo."""
    repo = os.path.abspath(args.repo or os.getcwd())
    path = repoconfig.where(repo, warn=False)
    if path:
        print(path)
    else:
        print(f"none (looked for {repoconfig.places(repo)})")
    _, problem = repoconfig.data_file_check(repo)
    if problem:
        print(f"ignored: {problem}")
    return 0


def build_parser():
    ap = argparse.ArgumentParser(prog="workboy")
    ap.add_argument("--profile", default=None, choices=profile_names(),
                    help="profile (default: `profile` in the repo's settings, data/repos/<name>.toml or .workboy.toml, else pms)")
    sub = ap.add_subparsers(dest="group", required=True)
    wt = sub.add_parser("worktree").add_subparsers(dest="cmd", required=True)

    n = wt.add_parser("new")
    n.add_argument("slug")
    n.add_argument("--base")
    n.add_argument("--branch")
    n.add_argument("--repo")
    n.set_defaults(fn=cmd_new)

    c = wt.add_parser("check")
    c.add_argument("slug")
    c.add_argument("--repo")
    c.set_defaults(fn=cmd_check)

    l = wt.add_parser("list")
    l.add_argument("--repo")
    l.set_defaults(fn=cmd_list)

    r = wt.add_parser("rm")
    r.add_argument("slug")
    r.add_argument("--force", action="store_true")
    r.add_argument("--delete-branch", action="store_true")
    r.add_argument("--repo")
    r.set_defaults(fn=cmd_rm)

    tl = sub.add_parser("tool", help="safe commands for a run (the run's profile decides which names exist)")
    tl.add_argument("name")
    tl.add_argument("slug")
    tl.add_argument("--repo")
    # the command's own arguments come after a literal `--` (split off in main(), argparse would try to read them)
    tl.set_defaults(fn=cmd_tool)

    rn = sub.add_parser("run", help="pipeline runs").add_subparsers(dest="cmd", required=True)
    s = rn.add_parser("start")
    s.add_argument("slug")
    s.add_argument("--pipeline", help="pipeline file (default: `pipeline` in the repo's settings file)")
    s.add_argument("--spec", nargs="+", required=True)
    s.add_argument("--answers", choices=["owner", "judgement", "manager"], default="owner")
    s.add_argument("--no-push", action="store_true",
                   help="skip the publish stage for this run: nothing is pushed and the worktree is kept")
    s.add_argument("--no-evidence", action="store_true",
                   help="record no model evidence (offload) for this run; for trial runs")
    s.add_argument("--set", action="append", metavar="STAGE.KEY=VALUE",
                   help="override a stage key for this run (category, model, budget_usd, max_visits, timeout_s, escalate, "
                        "tools, split)")
    s.add_argument("--var", action="append", metavar="NAME=VALUE",
                   help="a run variable for {name} placeholders in stage commands, prompts and context")
    s.add_argument("--env", action="append", metavar="NAME=VALUE",
                   help="environment variable for every worker, shell stage and publish step of this run")
    s.add_argument("--base")
    s.add_argument("--branch")
    s.add_argument("--profile", dest="profile_sub", choices=profile_names())
    s.add_argument("--repo")
    s.set_defaults(fn="start")
    st = rn.add_parser("status")
    st.add_argument("slug", nargs="?")
    st.add_argument("--json", action="store_true")
    st.add_argument("--repo")
    st.set_defaults(fn="status")
    for name in ("watch", "stop", "resume", "approve"):
        p = rn.add_parser(name)
        p.add_argument("slug")
        p.add_argument("--repo")
        if name == "resume":
            p.add_argument("--heal-ai", action="store_true",
                           help="when the automatic repair cannot fix the run's files, let Haiku try (see `workboy heal --ai`)")
        p.set_defaults(fn=name)
    import retry   # `workboy run retry <slug>`, `workboy retry <key or slug>` (retry.py)
    rt = rn.add_parser("retry", help="get a stuck run going again (usage-limit wait, dead or hung loop, parked run)")
    rt.add_argument("slug")
    retry.add_arguments(rt, "run's stuck step")
    rt.set_defaults(fn="retry")
    an = rn.add_parser("answer")
    an.add_argument("slug")
    an.add_argument("text")
    an.add_argument("--repo")
    an.set_defaults(fn="answer")
    rp = rn.add_parser("report", help="write and print artifacts/REPORT.md")
    rp.add_argument("slug")
    rp.add_argument("--repo")
    rp.set_defaults(fn="report")
    ls = rn.add_parser("list")
    ls.add_argument("--repo")
    ls.set_defaults(fn="list")
    import containers   # `workboy run reap` (containers.py)
    rr = rn.add_parser("reap", help="stop the containers of recorded runs and reviews that nothing drives any more")
    rr.add_argument("--repo", help="also look at this repo's runs (every repo with a run in data/runs/ is looked at)")
    rr.add_argument("--dry-run", action="store_true", help="only list what would be stopped")
    rr.set_defaults(fn=lambda a, p: containers.cmd_reap(a, p))

    import finishrun   # `workboy finish` (finishrun.py)
    fi = sub.add_parser("finish", help="clean a run up for good: containers, volumes, databases, worktree and run "
                        "folder go (logs are archived), the feature backlog moves to the main backlog")
    fi.add_argument("slug")
    fi.add_argument("--repo")
    finishrun.add_arguments(fi)
    fi.set_defaults(fn=lambda a, p: finishrun.cmd_finish(a, p))

    qu = sub.add_parser("queue", help="work through a repo's ticket roadmap unattended").add_subparsers(dest="cmd", required=True)
    qs = qu.add_parser("status", help="counts, the next tickets in order, and the tickets waiting for the owner")
    qs.add_argument("--repo")
    qs.add_argument("--map", required=True, help="the map folder (holds tickets/), relative to the repo or absolute")
    qs.set_defaults(fn=cmd_queue_status)
    qr = qu.add_parser("run", help="build the next ticket, then the next, until one parks or a limit is reached")
    qr.add_argument("--repo")
    qr.add_argument("--map", required=True)
    qr.add_argument("--max", type=int, help="stop after this many runs")
    qr.add_argument("--budget-usd", type=float, help="stop once the runs have cost this much")
    qr.add_argument("--answers", choices=["owner", "judgement", "manager"], default="judgement")
    qr.add_argument("--dry-run", action="store_true", help="list what would run, start nothing")
    qr.add_argument("--detach", action="store_true", help="run in the background and print the log path")
    qr.set_defaults(fn=cmd_queue_run)

    cf = sub.add_parser("config", help="the repo's workboy settings").add_subparsers(dest="cmd", required=True)
    cw = cf.add_parser("where", help="print which settings file is in effect (data/repos/<name>.toml, else "
                       ".workboy.toml), or none")
    cw.add_argument("--repo")
    cw.set_defaults(fn=cmd_config_where)

    wk = sub.add_parser("worktrees", help="the list of every git worktree on this machine (data/worktrees.md)"
                        ).add_subparsers(dest="cmd", required=True)
    wr = wk.add_parser("report", help="rewrite data/worktrees.md from git, with a verdict per worktree")
    wr.add_argument("--no-model", action="store_true", help="ask no model; the two guessed lines say `unknown`")
    wr.set_defaults(fn=cmd_worktrees_report)
    wc = wk.add_parser("clean", help="delete the worktrees marked `delete` in data/worktrees.md, after checking again")
    wc.add_argument("--yes", action="store_true", help="do not ask before deleting")
    wc.set_defaults(fn=cmd_worktrees_clean)

    import review   # `workboy review start|resume` (review.py)
    review.add_parser(sub)

    import heal   # `workboy heal <key or slug>` (heal.py)
    heal.add_parser(sub)
    retry.add_parser(sub)

    import featurebacklog   # `workboy backlog add|list|transfer` (featurebacklog.py)
    featurebacklog.add_parser(sub)

    import dashboard   # `workboy dashboard [start|stop|status]` (dashboard.py)
    dashboard.add_parser(sub)

    # internal: detached processes started by the engine
    sp = sub.add_parser("_step")
    sp.add_argument("spec")
    sp.set_defaults(fn="_step")
    lp = sub.add_parser("_loop")
    lp.add_argument("common")
    lp.add_argument("slug")
    lp.set_defaults(fn="_loop")
    return ap


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    rest = []
    if "tool" in argv[:3] and "--" in argv:
        i = argv.index("--")
        argv, rest = argv[:i], argv[i + 1:]
    args = build_parser().parse_args(argv)
    if getattr(args, "group", None) == "tool":
        args.args = rest
    try:
        if isinstance(args.fn, str):
            import engine
            if args.fn == "_step":
                return engine.step_main(args.spec)
            if args.fn == "_loop":
                return engine.loop_main(args.common, args.slug)
            profile = (load_profile(pick_profile(getattr(args, "profile_sub", None) or args.profile, args.repo))
                       if args.fn == "start" else None)
            return getattr(engine, "cmd_" + args.fn)(args, profile)
        return args.fn(args, load_profile(pick_profile(args.profile, getattr(args, "repo", None))))
    except WorkboyError as e:
        print(f"workboy: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

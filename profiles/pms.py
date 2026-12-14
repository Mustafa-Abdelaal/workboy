"""Everything PMS-specific for workboy. Another repo gets its own profile with the same names."""

import json
import os
import re
import shlex
import subprocess
import sys
import time

import activity

NAME = "pms"
SERVICE = "laravel.test"            # the one compose service a run needs
NETWORK = "rx-main_sail"            # external Docker network of the shared stack (mysql, redis, meilisearch)
MYSQL_CONTAINER = "rx-main-mysql-1"  # root password is read inside this container, never by workboy
RUNS_PARENT = "/home/mustafa/Projects"
WORKTREE_PREFIX = "pms-run-"
PROJECT_PREFIX = "rx-run-"          # docker compose project name = PROJECT_PREFIX + slug
DB_PREFIX = "rx_run_"               # every database a run creates starts with this (the drop guard needs it)
DEFAULT_BASE = "origin/main"
COMPOSE_CANDIDATES = ["compose.yml", "compose.yaml", "docker-compose.yml", "docker-compose.yaml"]
PHPUNIT_CANDIDATES = ["phpunit.xml", "phpunit.xml.dist"]
EXEC_USER = "sail"

# Databases that belong to the owner or to other checkouts. Never touched; a .env naming one is refused.
PROTECTED_DATABASES = {
    "landlord_test", "rx-landlord", "rx_testing", "testing", "migration_test", "rx-test-database",
    "rx-db", "pulse_docker",
}

# First port tried for each kind (the next free one upward is taken).
PORT_START = {"APP_PORT": 8100, "VITE_PORT": 5300, "XDEBUG_PORT": 9100}

# Safe tool commands (`workboy tool`)
TEST_LOCK_NAME = "pms-tests.lock"      # in the workboy state dir; one test process per machine (legacy checkouts only)
# The waits below have no end by default; WORKBOY_TEST_LOCK_WAIT_S, WORKBOY_OTHER_TESTS_WAIT_S and WORKBOY_MEM_WAIT_S
# set a limit in seconds when given (for scripts that would rather fail than wait).
MIN_MEM_MB = 2000                      # WORKBOY_MIN_MEM_MB overrides; MemAvailable needed to start tests or PHPStan
MAX_LOAD_PER_CORE = 0.75               # WORKBOY_MAX_LOAD_PER_CORE overrides; 1-minute load / CPUs allowed to start them
PHPSTAN_TIMEOUT_S = 1200               # WORKBOY_PHPSTAN_TIMEOUT_S overrides
RUN_MEM = "2g"                         # WORKBOY_RUN_MEM overrides; mem_limit of a run's container
RUN_CPUS = "2"                         # WORKBOY_RUN_CPUS overrides; cpus of a run's container
PHPSTAN_MEMORY = "1536M"
PHPSTAN_MAX_WORKERS = 4
PHPSTAN_NICE = "10"
APP_DIR_IN_CONTAINER = "/var/www/html"
DEFAULT_PINT = "vendor/bin/pint app/ config/ database/ routes/ tests/ --config pint.json --dirty"
TOOLS = ("test", "pint", "phpstan", "artisan", "checks")
WORKER_TOOLS = ("test", "pint", "phpstan", "artisan")   # `checks` is for the engine's own stages
TEST_PROCESS_PATTERN = "phpunit|artisan test|paratest"

ENV_DB_KEYS = ("DB_DATABASE", "LANDLORD_DB_DATABASE", "TENANT_DB_DATABASE")
TENANT_TEST_ENV = "TEST_TENANT_DB_DATABASE"   # read by PMS tests/Support/PreparesTestTenantDatabase.php when it supports it
TENANT_TEST_SUPPORT_FILE = os.path.join("tests", "Support", "PreparesTestTenantDatabase.php")


def db_names(slug):
    s = slug.replace("-", "_")
    return {
        "default": f"{DB_PREFIX}{s}",
        "test": f"{DB_PREFIX}{s}_test",
        "tenant": f"{DB_PREFIX}{s}_tenant",
        "tenant_test": f"{DB_PREFIX}{s}_tenant_test",   # the shared test tenant's database of this run's tests
    }


def worktree_path(slug):
    return os.path.join(RUNS_PARENT, WORKTREE_PREFIX + slug)


def project_name(slug):
    return PROJECT_PREFIX + slug


def env_updates(slug, ports, dbs):
    """Changes for the run's .env (the default environment)."""
    return {
        "COMPOSE_PROJECT_NAME": project_name(slug),
        "APP_PORT": str(ports["APP_PORT"]),
        "VITE_PORT": str(ports["VITE_PORT"]),
        "XDEBUG_PORT": str(ports["XDEBUG_PORT"]),
        "APP_URL": f"http://localhost:{ports['APP_PORT']}",
        "DB_DATABASE": dbs["default"],
        "TENANT_DB_DATABASE": dbs["tenant"],
    }


def env_testing_updates(slug, dbs):
    """Changes for the run's .env.testing."""
    return {"DB_DATABASE": dbs["test"], TENANT_TEST_ENV: dbs["tenant_test"]}


def tenant_test_problems(dbs, value):
    """Problems with the run's tenant test database. `dbs` is the run record's recorded databases, `value` is
    TEST_TENANT_DB_DATABASE from the run's .env.testing (None when missing). Pure; [] means fine."""
    own = (dbs or {}).get("tenant_test")
    if not own:
        return ["this run has no tenant test database (it was created before workboy gave every run one); tests would share "
                "the common one. Remove it and start a new run: workboy worktree rm <slug>"]
    if not value:
        return [f".env.testing has no {TENANT_TEST_ENV}; expected {own}"]
    if value in PROTECTED_DATABASES:
        return [f".env.testing sets {TENANT_TEST_ENV}={value}, which is a protected database"]
    if value != own:
        return [f".env.testing sets {TENANT_TEST_ENV}={value}, expected {own}"]
    return []


def supports_tenant_test_db(checkout):
    """True when the checkout's tenant test base reads TEST_TENANT_DB_DATABASE (so a run can have its own database)."""
    return text_supports_tenant_test_db(_read_text(os.path.join(checkout or "", TENANT_TEST_SUPPORT_FILE)))


def text_supports_tenant_test_db(text):
    return TENANT_TEST_ENV in (text or "")


# The PMS test helper names the shared test tenant's database with a fixed string. A run patches that one line in its
# own worktree so the name comes from TEST_TENANT_DB_DATABASE (which workboy writes into the run's .env.testing), and
# marks the file skip-worktree so the patch never lands in the run's commits or its pushed branch. The line has had two
# shapes; the second gives each `artisan test --parallel` process its own copy (<name>_test_<token>), and the patch
# keeps that call around the run's own name:
#   return 'rx-test-database';
#   return static::parallelDatabaseName('rx-test-database');
# A patched helper only ever uses a name that starts with DB_PREFIX (the run's own, from .env.testing); without one it
# stops the test instead of falling back to the shared database, which other runs' tests may be using at that moment.
TENANT_TEST_SHARED_NAME = "rx-test-database"
TENANT_TEST_FIXED_LINE = re.compile(
    r"^(?P<indent>[ \t]*)return[ \t]+(?:(?P<wrap>(?:static|self)::parallelDatabaseName)\([ \t]*)?"
    r"(?P<q>['\"])" + re.escape(TENANT_TEST_SHARED_NAME) + r"(?P=q)(?(wrap)[ \t]*\))[ \t]*;[ \t]*$", re.M)


def tenant_test_patched_lines(indent, wrap):
    """The PHP that replaces the fixed line: the run's own name from the environment, refused unless it starts with
    DB_PREFIX, wrapped in parallelDatabaseName when the original line was."""
    env = TENANT_TEST_ENV
    name = f"{wrap}($database)" if wrap else "$database"
    return (f"{indent}$database = $_SERVER['{env}'] ?? $_ENV['{env}'] ?? null;\n\n"
            f"{indent}if (! is_string($database) || $database === '' || ! str_starts_with($database, '{DB_PREFIX}')) {{\n"
            f"{indent}    throw new \\RuntimeException('{env} must name this workboy run\\'s own tenant test database "
            f"(it starts with {DB_PREFIX}); refusing to use the shared {TENANT_TEST_SHARED_NAME}');\n"
            f"{indent}}}\n\n"
            f"{indent}return {name};")


def patch_tenant_test_db_text(text):
    """(new text, changed) with the fixed tenant test database line (either shape) replaced by the guarded environment
    lookup. Unchanged when the text already reads the variable or the fixed line is not there exactly once. Pure."""
    if not text or text_supports_tenant_test_db(text):
        return text, False
    found = list(TENANT_TEST_FIXED_LINE.finditer(text))
    if len(found) != 1:
        return text, False
    m = found[0]
    return text[:m.start()] + tenant_test_patched_lines(m.group("indent"), m.group("wrap")) + text[m.end():], True


def ensure_tenant_test_db_support(fm, checkout):
    """Make the run's checkout read its own tenant test database name. Returns True when it does (now or already).
    Only ever touches the run's worktree, never the owner's checkouts."""
    path = os.path.join(checkout or "", TENANT_TEST_SUPPORT_FILE)
    text = _read_text(path)
    if text_supports_tenant_test_db(text):
        return True
    new, changed = patch_tenant_test_db_text(text)
    if not changed:
        print(f"note: could not patch {TENANT_TEST_SUPPORT_FILE} (its fixed database line changed); tests share the "
              "common tenant test database and wait for each other", file=sys.stderr)
        return False
    with open(path, "w") as f:
        f.write(new)
    p = fm.git(checkout, "update-index", "--skip-worktree", TENANT_TEST_SUPPORT_FILE, check=False)
    if p.returncode != 0:
        print(f"note: could not keep {TENANT_TEST_SUPPORT_FILE} out of the run's commits: {p.stderr.strip()[-200:]}",
              file=sys.stderr)
    return True


def _read_text(path):
    try:
        with open(path, errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def allowed_databases(dbs):
    return set(dbs.values())


def patch_phpunit_xml(text, test_db):
    """phpunit sets DB_DATABASE from phpunit.xml over .env.testing. Return (new text, changed)."""
    changed = False

    def sub(m):
        nonlocal changed
        changed = True
        return m.group(1) + test_db + m.group(3)

    pattern = r'(<env\s+name="(?:%s)"\s+value=")([^"]*)(")' % "|".join(ENV_DB_KEYS)
    new = re.sub(pattern, sub, text)
    return new, changed


# ---- hooks the pipeline engine calls (the engine passes the workboy module as `fm`)

def provision(fm, slug, base, branch, repo, reuse_databases=False):
    """The phase 1 `worktree new` path, unchanged. Returns the run record."""
    import argparse
    import sys
    me = sys.modules[__name__]
    fm.cmd_new(argparse.Namespace(slug=slug, base=base, branch=branch, repo=repo, reuse_databases=reuse_databases), me)
    _, common = fm.resolve_repo(repo)
    rec = fm.load_run(common, slug)
    write_wrappers(fm, rec)
    ensure_tenant_test_db_support(fm, rec["path"])
    return rec


def seed_worktree(fm, rec, spec_dir, run_vars):
    """Put the feature doc where the feature branch keeps it (docs/feature/<name>.md) when the worktree lacks it.
    The ledger is never copied. Returns event lines."""
    found = {}
    for n in sorted(os.listdir(spec_dir)) if os.path.isdir(spec_dir) else []:
        if n.endswith(LEDGER_SUFFIX):
            with open(os.path.join(spec_dir, n), errors="replace") as f:
                found = parse_ledger_header(f.read())
            break
    rel = (found.get("feature_doc") or "").strip()
    if not rel or rel.lower() == "none":
        return []
    name = os.path.basename(rel)
    src = os.path.join(spec_dir, name)
    dest = os.path.normpath(os.path.join(rec["path"], rel))
    if (name.endswith(LEDGER_SUFFIX) or os.path.isabs(rel) or not dest.startswith(os.path.normpath(rec["path"]) + os.sep)
            or os.path.exists(dest) or not os.path.isfile(src)):
        return []
    import shutil
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.copyfile(src, dest)
    return [f"seeded the worktree with the feature doc {rel} (it was not on the branch)"]


def check(fm, rec):
    """The database gate. Returns (ok, text)."""
    import argparse
    import contextlib
    import io
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = fm.cmd_check(argparse.Namespace(slug=rec["slug"], repo=rec["repo"]), None)
    except fm.WorkboyError as e:
        # the error first (it says why), then what the check printed before it
        return False, "\n".join(x for x in (str(e).strip(), (out.getvalue() + err.getvalue()).strip()) if x)
    return rc == 0, (out.getvalue() + err.getvalue()).strip()


def teardown(fm, rec, force=False, delete_branch=False):
    import argparse
    import sys
    fm.cmd_rm(argparse.Namespace(slug=rec["slug"], force=force, delete_branch=delete_branch, repo=rec["repo"]),
              sys.modules[__name__])


def shell_argv(fm, rec, cmd):
    """A shell command runs inside the run's container (cwd there is the worktree)."""
    return fm.compose_cmd(rec, "exec", "-T", "-u", rec["exec_user"], rec["service"], "sh", "-c", cmd)


def wrapper_path(fm, rec):
    """The sail wrapper lives in the run folder, outside the worktree (nothing new in `git status`)."""
    return os.path.join(fm.runs_dir(rec["git_common_dir"]), rec["slug"], "bin", "sail")


def sail_wrapper_text(rec):
    """bin/sail: sail with the run's own compose file. When the run's container is not running (Docker restarted, the
    review command ended), it is started first with THAT compose file, never the repo's own docker-compose.yml."""
    import shlex
    start = ""
    if rec.get("container") and rec.get("project"):
        q = shlex.quote
        start = (f"if [ \"$(docker inspect -f '{{{{.State.Status}}}}' {q(rec['container'])} 2>/dev/null)\" != running ]; then\n"
                 f"  docker compose -p {q(rec['project'])} -f {q(rec['compose_file'])} up -d --no-build >&2 || exit 1\n"
                 "fi\n")
    return ("#!/bin/sh\n"
            f"export SAIL_FILES={shlex.quote(rec['compose_file'])}\n"
            f"cd {shlex.quote(rec['path'])} || exit 1\n"
            + start +
            'exec vendor/bin/sail "$@"\n')


def write_sail_wrapper(fm, rec):
    p = wrapper_path(fm, rec)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(sail_wrapper_text(rec))
    os.chmod(p, 0o755)
    return p


READ_ONLY_TOOLS = ["Read", "Edit", "Write", "Glob", "Grep",
                   "Bash(git status:*)", "Bash(git diff:*)", "Bash(git log:*)", "Bash(git show:*)",
                   "Bash(git ls-files:*)", "Bash(ls:*)", "Bash(grep:*)", "Bash(rg:*)",
                   "Bash(head:*)", "Bash(tail:*)", "Bash(wc:*)"]
WORKER_READ_TOOLS = READ_ONLY_TOOLS   # old name


def worker_tools(rec, run_dir):
    """(allowed tools, note for the prompt) of the `worker` preset: only the narrow wrappers in <run>/bin."""
    b = os.path.join(run_dir, "bin")
    note = (f"Run tests, Pint, PHPStan and artisan only through these commands (they run inside this run's container):\n"
            f"- `{b}/test <args>`: PHPUnit. You must give `--group=<name>`, `--filter=<name>` or a path under `tests/`. "
            "The whole suite is never run; `--parallel` is refused. It first waits until the machine has free memory and "
            "CPU (no time limit, a status line a minute), so a call can take a long time; let it finish.\n"
            f"- `{b}/pint` (fixes changed files; `--test` only checks).\n"
            f"- `{b}/phpstan` (may take up to 20 minutes; it never touches the baseline).\n"
            f"- `{b}/artisan make:...` or `{b}/artisan route:list`; every other artisan command is refused.\n"
            "Do not call docker, php, composer or sail directly; they are not available to you. Never read `.env` files.")
    rules = [f"Bash({b}/test *)", f"Bash({b}/pint*)", f"Bash({b}/phpstan*)", f"Bash({b}/artisan *)"]
    return rules + READ_ONLY_TOOLS, note


# ---------------------------------------------------------------- safe tool commands

def conf(name, default):
    import tooling
    return tooling.conf_seconds(name, default)


def run_dir_of(fm, rec):
    return os.path.join(fm.runs_dir(rec["git_common_dir"]), rec["slug"])


def tool_wrapper_text(fm_path, rec, name):
    """Shell wrapper <run>/bin/<name>: hands over to `workboy tool`."""
    return ("#!/bin/sh\n"
            f"exec python3 {shlex.quote(fm_path)} tool {name} "
            f"{shlex.quote(rec['slug'])} --repo {shlex.quote(rec['repo'])} -- \"$@\"\n")


def write_tool_wrappers(fm, rec):
    bindir = os.path.dirname(wrapper_path(fm, rec))
    os.makedirs(bindir, exist_ok=True)
    fm_path = os.path.join(fm.HERE, "workboy.py")
    paths = []
    for name in TOOLS:
        p = os.path.join(bindir, name)
        with open(p, "w") as f:
            f.write(tool_wrapper_text(fm_path, rec, name))
        os.chmod(p, 0o755)
        paths.append(p)
    return paths


def write_wrappers(fm, rec):
    write_sail_wrapper(fm, rec)
    write_tool_wrappers(fm, rec)


def run_stream(argv, timeout=None, cwd=None, input=None):
    """Run a command with its output going straight to ours. Returns the exit code (124 on timeout)."""
    sys.stdout.flush()
    sys.stderr.flush()
    t0 = time.time()
    try:
        rc = subprocess.run(argv, cwd=cwd, timeout=timeout).returncode
    except subprocess.TimeoutExpired:
        rc = 124
    activity.log_cmd(None, argv, cwd, rc, time.time() - t0, text=f"{' '.join(map(str, argv))[:140]} -> exit {rc} (output went to the caller)")
    return rc


def run_capture(argv):
    t0 = time.time()
    p = subprocess.run(argv, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    activity.log_cmd(None, argv, None, p.returncode, time.time() - t0, out=p.stdout)
    return p.returncode, p.stdout


def in_container(fm, rec, *cmd, env=None):
    """argv for a command inside this run's container as the exec user."""
    extra = []
    for k, v in (env or {}).items():
        extra += ["-e", f"{k}={v}"]
    return fm.compose_cmd(rec, "exec", "-T", "-u", rec["exec_user"], *extra, rec["service"], *cmd)


def tool(fm, rec, name, args):
    """Entry of `workboy tool <name> <slug> -- args`. Returns the exit code."""
    import tooling
    if name not in TOOLS:
        raise fm.WorkboyError(f"unknown tool '{name}' (use {', '.join(TOOLS)})")
    if rec.get("status") == "closed":
        raise fm.WorkboyError(f"run '{rec['slug']}' is closed")
    try:
        return {"test": tool_test, "pint": tool_pint, "phpstan": tool_phpstan, "artisan": tool_artisan,
                "checks": tool_checks}[name](fm, rec, list(args))
    except tooling.ToolError as e:
        print(f"workboy tool {name}: {e}", file=sys.stderr)
        return 2


def other_test_processes(fm, rec):
    """'<container>' names of other running rx-* containers that have a test process, as a reason string ('' when none)."""
    rc, out = run_capture(["docker", "ps", "--format", "{{.Names}}"])
    if rc != 0:
        import tooling
        raise tooling.ToolError(f"docker ps failed: {out.strip()[-200:]}")
    busy = []
    for c in out.split():
        if not c.startswith("rx-") or c == rec["container"]:
            continue
        rc, _ = run_capture(["docker", "exec", c, "pgrep", "-f", TEST_PROCESS_PATTERN])
        if rc == 0:
            busy.append(c)
        elif rc != 1:
            print(f"note: could not look for test processes in {c} (pgrep exit {rc}); skipped", file=sys.stderr)
    return ("a test process is running in " + ", ".join(busy)) if busy else ""


def owner_command(fm, rec, name, args):
    return " ".join([shlex.quote(os.path.join(run_dir_of(fm, rec), "bin", name))] + [shlex.quote(a) for a in args])


def mem_gate(fm, rec, name, args):
    """The start gate of `tool test` and `tool phpstan`: free memory and a calm CPU, no time limit unless
    WORKBOY_MEM_WAIT_S is set. Returns the free MB."""
    import tooling
    return tooling.wait_for_start(conf("MIN_MEM_MB", MIN_MEM_MB), tooling.conf_number("MAX_LOAD_PER_CORE", MAX_LOAD_PER_CORE),
                                  owner_command(fm, rec, name, args), wait_s=tooling.conf_limit("MEM_WAIT_S"))


def container_limits():
    """mem_limit and cpus of a run's container (the compose service), from WORKBOY_RUN_MEM / WORKBOY_RUN_CPUS or the
    defaults. Raises ValueError on a value docker compose would not take."""
    mem = (os.environ.get("WORKBOY_RUN_MEM") or RUN_MEM).strip()
    cpus = (os.environ.get("WORKBOY_RUN_CPUS") or RUN_CPUS).strip()
    if not re.match(r"^[0-9]+(\.[0-9]+)?[bkmgBKMG]?$", mem):
        raise ValueError(f"WORKBOY_RUN_MEM must look like 2g, 1536m or 2048000000, got {mem!r}")
    try:
        n = float(cpus)
    except ValueError:
        n = 0
    if not n > 0:
        raise ValueError(f"WORKBOY_RUN_CPUS must be a positive number, got {cpus!r}")
    return {"mem_limit": mem.lower(), "cpus": cpus}


def container_mem_mb(rec):
    """The run container's mem_limit in MB, read from its compose file; None when it has none (older runs)."""
    try:
        with open(rec["compose_file"]) as f:
            text = f.read()
    except OSError:
        return None
    m = re.search(r"^\s*mem_limit:\s*['\"]?([0-9]+(?:\.[0-9]+)?)([bkmgBKMG]?)['\"]?\s*$", text, re.M)
    if not m:
        return None
    factor = {"": 1 / 1048576, "b": 1 / 1048576, "k": 1 / 1024, "m": 1, "g": 1024}[m.group(2).lower()]
    return int(float(m.group(1)) * factor)


TEST_TIMEOUT_S = 2400                  # WORKBOY_TEST_TIMEOUT_S overrides; the test run is killed inside the container after this


def test_command(fm, rec, args):
    """The exact command `tool test` runs (argv on the host). `timeout` inside the container ends PHPUnit itself,
    not only the docker client, so a test run can not outlive its stage."""
    secs = int(conf("TEST_TIMEOUT_S", TEST_TIMEOUT_S))
    return in_container(fm, rec, "timeout", "-k", "30", str(secs), "php", "artisan", "test", "--env=testing", *args,
                        env={"APP_ENV": "testing"})


def kill_test_leftovers(fm, rec):
    """Stop phpunit / artisan test processes left in THIS run's container by an earlier, killed stage."""
    return run_capture(in_container(fm, rec, "pkill", "-f", "phpunit|artisan test"))


def tool_test(fm, rec, args):
    import tooling
    problem = tooling.test_args_problem(args)
    if problem:
        print(f"workboy tool test: {problem}", file=sys.stderr)
        return 2
    own_db = ensure_tenant_test_db_support(fm, rec["path"])
    fd = None
    if own_db:
        print("tests run in parallel with others because this run has its own tenant test database")
    else:
        print("waiting for the shared tenant test database (one test process on this machine at a time)")
        lock = os.path.join(tooling.state_dir(), TEST_LOCK_NAME)
        fd = tooling.acquire_lock(lock, tooling.conf_limit("TEST_LOCK_WAIT_S"))
    try:
        if not own_db:
            tooling.wait_until(lambda: other_test_processes(fm, rec), tooling.conf_limit("OTHER_TESTS_WAIT_S"),
                               "another test process is running on this machine")
        mem_gate(fm, rec, "test", args)
        ok, text = check(fm, rec)
        print(text)
        if not ok:
            print("workboy tool test: the database check failed; no test was run", file=sys.stderr)
            return 1
        kill_test_leftovers(fm, rec)
        rc = run_stream(test_command(fm, rec, args), cwd=rec["path"])
        if rc == 124:   # `timeout` inside the container exits 124 (137 when it had to be killed)
            print(f"workboy tool test: timed out after {int(conf('TEST_TIMEOUT_S', TEST_TIMEOUT_S))}s; the test run was stopped",
                  file=sys.stderr)
        elif rc == 137:
            print("workboy tool test: the test run did not stop at the time limit and was killed", file=sys.stderr)
        return rc
    finally:
        if fd is not None:
            tooling.release_lock(fd)


def pint_script(fm, rec):
    """The `pint` composer script of the base branch (fallback: the known default)."""
    p = fm.git(rec["repo"], "show", f"{rec['base']}:composer.json", check=False)
    try:
        script = json.loads(p.stdout)["scripts"]["pint"]
        if isinstance(script, list):
            script = script[0]
        words = shlex.split(script)
        if words and words[0] == "vendor/bin/pint":
            return words
    except (ValueError, KeyError, TypeError, IndexError):
        pass
    return shlex.split(DEFAULT_PINT)


def tool_pint(fm, rec, args):
    import tooling
    problem = tooling.pint_problem(args)
    if problem:
        print(f"workboy tool pint: {problem}", file=sys.stderr)
        return 2
    words = pint_script(fm, rec) + (["--test"] if "--test" in args else [])
    return run_stream(in_container(fm, rec, *words), cwd=rec["path"])


def phpstan_config_text(workers):
    return ("# generated by workboy for one run; do not edit\n"
            "includes:\n"
            f"    - {APP_DIR_IN_CONTAINER}/phpstan.neon\n"
            "parameters:\n"
            "    parallel:\n"
            f"        maximumNumberOfProcesses: {workers}\n")


def phpstan_command(fm, rec, config_in_container, args):
    return in_container(fm, rec, "nice", "-n", PHPSTAN_NICE, "vendor/bin/phpstan", "analyse", "-c", config_in_container,
                        f"--memory-limit={PHPSTAN_MEMORY}", "--no-progress", *args)


def tool_phpstan(fm, rec, args):
    import tooling
    problem = tooling.phpstan_problem(args)
    if problem:
        print(f"workboy tool phpstan: {problem}", file=sys.stderr)
        return 2
    common = rec["git_common_dir"]
    with open(rec["compose_file"]) as f:
        if f"{common}:{common}" not in f.read():
            raise tooling.ToolError(f"the run's compose file does not mount {common}; cannot hand the generated config to PHPStan")
    have = mem_gate(fm, rec, "phpstan", args)
    cap_mb = container_mem_mb(rec)
    # the run's container may have less memory than the host has free: count workers against the smaller of the two
    workers = tooling.phpstan_workers(min(have, cap_mb) if cap_mb else have, cap=PHPSTAN_MAX_WORKERS)
    cfg = os.path.join(run_dir_of(fm, rec), "phpstan.run.neon")
    with open(cfg, "w") as f:
        f.write(phpstan_config_text(workers))
    print(f"phpstan: {workers} worker process(es), memory limit {PHPSTAN_MEMORY}, {have} MB available")
    try:
        rc = run_stream(phpstan_command(fm, rec, cfg, args), timeout=conf("PHPSTAN_TIMEOUT_S", PHPSTAN_TIMEOUT_S), cwd=rec["path"])
        if rc == 124:
            print(f"workboy tool phpstan: timed out after {int(conf('PHPSTAN_TIMEOUT_S', PHPSTAN_TIMEOUT_S))}s", file=sys.stderr)
        return rc
    finally:
        # leftover workers, in this run's container only
        run_capture(in_container(fm, rec, "pkill", "-f", "phpstan"))


def tool_artisan(fm, rec, args):
    import tooling
    problem = tooling.artisan_problem(args)
    if problem:
        print(f"workboy tool artisan: {problem}", file=sys.stderr)
        return 2
    return run_stream(in_container(fm, rec, "php", "artisan", *args), cwd=rec["path"])


PHPSTAN_ROOTS = ("app/", "config/", "database/", "lang/", "routes/", "tests/")


def changed_php_files(fm, rec):
    """PHP files this run changed or added (committed or not) that PHPStan analyses."""
    wt = rec["path"]
    mb = fm.git(wt, "merge-base", rec["base"], "HEAD", check=False).stdout.strip() or rec["base"]
    names = fm.git(wt, "diff", "--name-only", "--diff-filter=ACMR", mb, check=False).stdout.split("\n")
    names += fm.git(wt, "ls-files", "--others", "--exclude-standard", check=False).stdout.split("\n")
    return sorted({n for n in names if n.endswith(".php") and n.startswith(PHPSTAN_ROOTS)
                   and os.path.isfile(os.path.join(wt, n))})


def tool_checks(fm, rec, args):
    import tooling
    problem = tooling.test_args_problem(args)
    if problem:
        print(f"workboy tool checks: the test arguments are refused: {problem}", file=sys.stderr)
        print("CHECKS: FAIL (tests)")
        return 2
    for label, fn, a in (("pint", tool_pint, []), ("tests", tool_test, args), ("phpstan", tool_phpstan, None)):
        print(f"\n===== checks: {label} =====", flush=True)
        if label == "phpstan":
            # PMS rule TS30: PHPStan on the changed files, never the whole project
            a = changed_php_files(fm, rec)
            if not a:
                print("phpstan: no changed PHP files; skipped")
                continue
        try:
            rc = fn(fm, rec, a)
        except tooling.ToolError as e:
            print(f"workboy tool {label}: {e}", file=sys.stderr)
            rc = 2
        if rc != 0:
            print(f"\nCHECKS: FAIL ({label})")
            return rc
    print("\nCHECKS: PASS")
    return 0


# ---------------------------------------------------------------- run variables and rule files

LEDGER_SUFFIX = "-test-ledger.md"


def _header_value(text, label):
    """Value of a ledger header line `**Label:** value`; the first `backticked` token when there is one."""
    m = re.search(r"^\*\*" + re.escape(label) + r":\*\*[ \t]*(.+?)[ \t]*$", text, re.M)
    if not m:
        return None
    v = m.group(1)
    b = re.search(r"`([^`]+)`", v)
    return (b.group(1) if b else v.split()[0] if v.split() else "").strip() or None


def parse_ledger_header(text):
    """{'group', 'suite_dir', 'feature_doc'} found in a test ledger's header (missing ones are left out)."""
    out = {}
    for key, label in (("group", "Group prefix"), ("suite_dir", "Suite"), ("feature_doc", "Feature doc")):
        v = _header_value(text, label)
        if v:
            out[key] = v
    return out


RUN_VAR_NAMES = ("group", "suite_dir", "feature_doc", "ledger")


def run_vars(spec_dir, given=()):
    """Variables derived from the spec files; a header field that is missing is an error unless named in `given`.
    A ticket run (`ticket` given, as `workboy queue` does; pipelines/pms-ticket.toml) has no ledger and needs none."""
    import tooling
    ledgers = sorted(n for n in os.listdir(spec_dir) if n.endswith(LEDGER_SUFFIX)) if os.path.isdir(spec_dir) else []
    if not ledgers and "ticket" in given:
        return {}
    if not ledgers:
        missing = [n for n in RUN_VAR_NAMES if n not in given]
        if missing:
            raise tooling.ToolError(f"no spec file ends in {LEDGER_SUFFIX}; pass --var for: {', '.join(missing)}")
        return {}
    ledger = ledgers[0]
    with open(os.path.join(spec_dir, ledger), errors="replace") as f:
        found = parse_ledger_header(f.read())
    out = {"ledger": os.path.join(spec_dir, ledger)}
    if "feature_doc" in found:
        out["feature_doc"] = os.path.join(spec_dir, os.path.basename(found["feature_doc"]))
    for k in ("group", "suite_dir"):
        if k in found:
            out[k] = found[k]
    labels = {"group": "**Group prefix:**", "suite_dir": "**Suite:**", "feature_doc": "**Feature doc:**"}
    missing = [f"{k} (header line {labels[k]} in {ledger})" for k in labels if k not in out and k not in given]
    if missing:
        raise tooling.ToolError("the test ledger header lacks: " + "; ".join(missing) + ". Fix the ledger or pass --var name=value")
    return out


RULES_DIR = "docs/rules/"


def _under(path, *prefixes):
    return any(path.startswith(p) for p in prefixes)


def rule_files(changed, added=()):
    """Rule files (repo-relative) that match the changed paths, per docs/rules/index.md. general.md always."""
    changed = [c for c in changed if c]
    rules = ["general.md"]

    def want(name, cond):
        if cond and name not in rules:
            rules.append(name)

    php_app = [c for c in changed if c.startswith("app/") and c.endswith(".php")]
    want("php-layers.md", bool(php_app) or any(re.match(r"^routes/.*\.php$", c) for c in changed))
    want("models-queries.md", any(_under(c, "app/Models/", "app/Scopes/", "app/Search/") for c in changed))
    want("api.md", any(re.match(r"^routes/api[^/]*\.php$", c) or _under(c, "app/Http/Controllers/Api/", "app/Http/Resources/")
                       for c in changed))
    want("security.md", any(_under(c, "app/Policies/", "app/Http/Requests/", "app/Http/Middleware/") or
                            re.match(r"^config/(auth|permission|sanctum)[^/]*\.php$", c) or "/Auth" in c for c in changed))
    want("schema-migrations.md", any(_under(c, "database/migrations/") for c in changed))
    want("transactions-locking.md", any(_under(c, "app/Services/", "app/Observers/") for c in changed))
    want("jobs-queues.md", any(_under(c, "app/Jobs/", "app/Listeners/", "app/Events/", "app/Console/") or
                               re.match(r"^config/(horizon|queue)\.php$", c) for c in changed))
    want("tenancy-sync.md", any(_under(c, "app/Kafka/", "app/Models/Landlord/", "app/Models/Tenant/", "app/Services/Tenant/",
                                       "app/Services/Landlord/") or "SyncWithTenants" in c or "Sync" in os.path.basename(c)
                                for c in changed))
    want("frontend-blade-livewire.md", any(_under(c, "resources/views/", "app/Livewire/", "lang/") for c in changed))
    want("frontend-react.md", any(_under(c, "resources/js/") for c in changed))
    want("tests.md", any(_under(c, "tests/") and not _under(c, "tests/e2e/") for c in changed))
    want("e2e.md", any(_under(c, "tests/e2e/") for c in changed))
    want("exemplars.md", any(c.startswith("app/") and c.endswith(".php") for c in added))
    return [RULES_DIR + r for r in rules]


# `workboy review`: PMS money code has names the default kinds miss (the POS cart in app/Livewire/CartHandler.php,
# promotion discount forms, Cart and Promotion DTOs). Built on first use from review.DEFAULT_KINDS and
# review_stages.DEEP_WORDS, so this file imports neither at load time. `.workboy.toml` [review] still wins.
REVIEW_MONEY_PATTERNS = ["**/*Cart*", "**/*Sale*", "**/*Promotion*", "**/*Discount*", "**/*Insurance*", "**/*Wallet*",
                         "**/*Statement*", "**/*Invoice*", "**/*Settlement*", "**/*Copay*", "**/*CoPay*",
                         "**/*Commission*"]
REVIEW_EXTRA_DEEP_WORDS = {"money": [r"insurance", r"promotion", r"refund", r"settle"]}


def __getattr__(name):
    if name == "REVIEW_KINDS":
        import review
        kinds = {k: list(v) for k, v in review.DEFAULT_KINDS.items()}
        kinds["money"] += [p for p in REVIEW_MONEY_PATTERNS if p not in kinds["money"]]
        return kinds
    if name == "REVIEW_DEEP_WORDS":
        import review_stages
        words = {k: list(v) for k, v in review_stages.DEEP_WORDS.items()}
        for k, v in REVIEW_EXTRA_DEEP_WORDS.items():
            words.setdefault(k, []).extend(x for x in v if x not in words.get(k, []))
        return words
    raise AttributeError(name)

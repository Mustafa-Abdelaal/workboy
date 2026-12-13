"""Imported first by every test module: points the data folder (WORKBOY_DATA_DIR) at a temp folder for the whole suite,
so no test, and no loop a test starts, ever writes into the owner's real ~/Projects/workboy/data."""

import atexit
import os
import shutil
import tempfile

DATA_DIR = tempfile.mkdtemp(prefix="workboy-tests-data-")
os.environ["WORKBOY_DATA_DIR"] = DATA_DIR
os.environ["WORKBOY_START_DOCKER"] = "0"   # a test never starts the machine's Docker service (workboy.ensure_docker)
# the Claude account a usage-limit wait compares (usagelimit.account_id) is read from here, never the owner's real one
os.environ["CLAUDE_CONFIG_DIR"] = os.path.join(DATA_DIR, "claude-config")
os.environ.setdefault("WORKBOY_LIMIT_POLL", "0.05")
os.environ.setdefault("WORKBOY_LIMIT_BACKOFF", "0.05,0.1,0.2,0.3")   # the real shortest waits after a limit are minutes
atexit.register(shutil.rmtree, DATA_DIR, True)

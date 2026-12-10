"""Imported first by every test module: points the data folder (WORKBOY_DATA_DIR) at a temp folder for the whole suite,
so no test, and no loop a test starts, ever writes into the owner's real ~/Projects/workboy/data."""

import atexit
import os
import shutil
import tempfile

DATA_DIR = tempfile.mkdtemp(prefix="workboy-tests-data-")
os.environ["WORKBOY_DATA_DIR"] = DATA_DIR
atexit.register(shutil.rmtree, DATA_DIR, True)

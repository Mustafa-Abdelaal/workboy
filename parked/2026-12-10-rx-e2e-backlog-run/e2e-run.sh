#!/usr/bin/env bash
# Usage: e2e-run.sh <worktree dir> <args for npm run e2e...>
# Waits for the shared lock so only one Playwright run touches the local PMS at a time.
set -uo pipefail
dir="$1"; shift
lock=/tmp/claude-1000/s/001344246544/scratchpad/e2e-run.lock
cd "$dir" || exit 2
echo "[$(date +%T)] waiting for the run lock..."
exec 9>"$lock"
flock -w "${LOCK_WAIT:-540}" 9 || { echo "LOCK TIMEOUT: another run is still going; try again"; exit 75; }
echo "[$(date +%T)] got the lock, running: $*"
name="rx-e2e-run-$(basename "$dir")-$$"
# If this shell is killed, stop the container too, so no run goes on against PMS without the lock
trap 'docker rm -f "$name" >/dev/null 2>&1' EXIT INT TERM HUP
COMPOSE_PROJECT_NAME=rx-e2e docker compose run --rm --name "$name" --user 1000:1000 e2e npm run e2e -- "$@"
rc=$?
echo "[$(date +%T)] exit $rc"
exit $rc

#!/usr/bin/env bash
# Usage: e2e-check.sh <worktree dir> <npm script, e.g. typecheck>
# Takes its own lock so typechecks run one at a time (the machine is short on memory).
cd "$1" || exit 2; shift
exec 8>/tmp/claude-1000/s/001344246544/scratchpad/e2e-check.lock
flock -w 300 8 || { echo "LOCK TIMEOUT: another typecheck is running; try again"; exit 75; }
COMPOSE_PROJECT_NAME=rx-e2e docker compose run --rm --user 1000:1000 e2e npm run "$@"

#!/usr/bin/env bash
# Re-run the review replay cases through tiered-review.
# Usage: run_replay.sh <case> [small|big]   (one case per call; run several in parallel)
set -euo pipefail
c=$1; force=${2:-}
R=$HOME/Projects/workboard/research/review-replay-2026-12
S=/tmp/claude-1000/s/232923934500/scratchpad
W=$S/wt-$c
tag=${force:-auto}
out=$R/tiered/case-$c-$tag
kind=$(python3 -c "import json;print(json.load(open('$R/cases/$c/meta.json'))['kind'])")
base=$(python3 -c "import json;print(json.load(open('$R/cases/$c/meta.json'))['base'])")
head=$(python3 -c "import json;print(json.load(open('$R/cases/$c/meta.json'))['head'] or '')")

if [ ! -d "$W" ]; then
  if [ "$kind" = range ]; then
    git -C "$HOME/Projects/api-workspace" worktree add -q --detach "$W" "$head"
  else
    git -C "$HOME/Projects/api-workspace" worktree add -q --detach "$W" "$base"
    git -C "$W" apply "$R/cases/$c/change.diff"
  fi
fi

args=(--brief-file "$R/cases/$c/brief.md" --no-tests --out "$out")
[ "$kind" = range ] && args+=(--range "$base..$head")
[ "$kind" = lock ] && args+=(--paths backend/composer.lock)
[ -n "$force" ] && args+=(--force "$force")
mkdir -p "$out"
cd "$W" && tiered-review "${args[@]}" > "$out/review.md" 2> "$out/stderr.txt" || echo "case $c FAILED" >> "$out/stderr.txt"
echo "case $c $tag: $(tail -1 "$out/review.md" | cut -c1-200)"

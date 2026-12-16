#!/usr/bin/env bash
R=$HOME/Projects/workboard/research/review-replay-2026-12
S=/tmp/claude-1000/s/232923934500/scratchpad
cd $R/tiered
for c in 1 2 3 4 7 8; do
  W=$S/wt-$c; [ -d "$W" ] && continue
  kind=$(python3 -c "import json;print(json.load(open('$R/cases/$c/meta.json'))['kind'])")
  base=$(python3 -c "import json;print(json.load(open('$R/cases/$c/meta.json'))['base'])")
  head=$(python3 -c "import json;print(json.load(open('$R/cases/$c/meta.json'))['head'] or '')")
  if [ "$kind" = range ]; then git -C $HOME/Projects/api-workspace worktree add -q --detach "$W" "$head"
  else git -C $HOME/Projects/api-workspace worktree add -q --detach "$W" "$base" && git -C "$W" apply "$R/cases/$c/change.diff"; fi
  echo "worktree $c ready"
done
printf "%s\n" "1" "2" "3" "4" "7" "8" "3 big" "4 big" | xargs -P 3 -I{} bash -c './run_replay.sh {}'
printf "%s\n" "5 auto" "1 auto" "2 auto" "3 auto" "4 auto" "7 auto" "8 auto" "3 big" "4 big" | xargs -P 3 -I{} bash -c 'set -- {}; python3 grade.py $1 $2 || echo "grade $1 $2 FAILED"'
python3 score.py auto; python3 score.py big 3 4
echo "ALL DONE"

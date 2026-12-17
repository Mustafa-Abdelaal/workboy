#!/usr/bin/env bash
# Tests the two hooks in ../hooks on one small PHP project, with simulated Claude Code hook
# input. Copies this demo to a temporary folder, makes it its own git repo and works only
# there. The demo's tests use no database.
#
# Needs: php, git, python3, composer (for PHPUnit) and PHPStan.
#   PHPSTAN="php /path/to/phpstan.phar" ./test-hooks.sh     (default: vendor/bin/phpstan)
#   VENDOR=/path/to/a/vendor/folder ./test-hooks.sh         (reuse an installed vendor/)
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
W=$(mktemp -d)
trap 'rm -rf "$W" "$W.other"' EXIT
cp -r "$HERE/." "$W/"
mkdir -p "$W/.claude/hooks" && cp "$HERE/../hooks/"*.py "$W/.claude/hooks/"
cd "$W"
if [ -n "${VENDOR:-}" ]; then cp -r "$VENDOR" vendor;   # a copy, not a link: composer autoload resolves paths from vendor/
 else composer install -q --no-interaction || exit 1; fi
printf 'DB_DATABASE=shop\n' > .env
printf 'DB_DATABASE=shop_test\n' > .env.testing
git init -q . && git add -A . && git -c user.email=t@t -c user.name=t commit -qm base
export PHPSTAN="${PHPSTAN:-vendor/bin/phpstan}"
export PHP_CHECK_PHPSTAN_CMD="$PHPSTAN"
EDIT=.claude/hooks/php-edit-check.py
STOP=.claude/hooks/php-nearest-tests.py
F=app/Services/PriceCalculator.php
restore() { git checkout -q -- app; }
n=0
edit_in() { printf '{"session_id":"%s","hook_event_name":"PostToolUse","tool_name":"Edit","tool_input":{"file_path":"%s"},"cwd":"%s"}' "$2" "$1" "$PWD"; }
stop_in() { printf '{"session_id":"%s","hook_event_name":"SubagentStop","agent_id":"a1","agent_type":"implementer","stop_hook_active":false,"cwd":"%s"}' "$1" "$PWD"; }
case_() { # name, hook, input, [VAR=value ...]
  local name=$1 hook=$2 input=$3; shift 3
  n=$((n+1)); local s e c
  s=$(date +%s%N)
  printf '%s' "$input" | env "$@" python3 "$hook" >/dev/null 2>"$W/.err"; c=$?
  e=$(date +%s%N)
  printf '\n### %02d %s\nexit %s, %d ms, %d characters on stderr (Claude sees them only when the exit is 2)\n' \
    "$n" "$name" "$c" $(( (e-s)/1000000 )) "$(wc -c <"$W/.err")"
  sed -e "s|$W/||g" -e 's/^/    /' "$W/.err"
}
commit() { git -c user.email=t@t -c user.name=t commit -qam "$1"; }
sid() { echo "t$RANDOM$RANDOM"; }
bug_vat()   { sed -i 's/(1 + \$rate)/(1 + $rate + 0.01)/' "$F"; }
bug_type()  { sed -i 's/return round(array_sum(\$lines), 2);/return number_format(array_sum($lines), 2);/' "$F"; }
bug_semi()  { sed -i 's/return round(\$net \* (1 + \$rate), 2);/return round($net * (1 + $rate), 2)/' "$F"; }
bug_type2() { sed -i 's/return round(\$net \* (1 + \$rate), 2);/return (string) round($net * (1 + $rate), 2);/' "$F"; }
ok_change() { sed -i 's|rounded to 2 places|rate is a fraction, rounded to 2 places|' "$F"; }

echo "# Hook test run $(date -u +%Y-%m-%dT%H:%MZ), $(php -r 'echo "PHP ".PHP_VERSION;'), $($PHPSTAN --version 2>/dev/null | head -1), $(vendor/bin/phpunit --version | head -1)"

case_ "clean file, syntax check only" "$EDIT" "$(edit_in $F $(sid))" PHP_CHECK_STEPS=lint
case_ "edit of a non-PHP file" "$EDIT" "$(edit_in README.md $(sid))"
bug_semi
case_ "missing semicolon" "$EDIT" "$(edit_in "$PWD/$F" $(sid))"
restore
case_ "clean file, syntax + PHPStan" "$EDIT" "$(edit_in $F $(sid))"
bug_type
case_ "wrong return type (string, not float)" "$EDIT" "$(edit_in $F $(sid))"
restore
case_ "PHP reached through a command prefix (stand-in for docker compose exec)" "$EDIT" "$(edit_in $F $(sid))" PHP_CHECK_RUN=fakebin/fake-compose-exec
S=$(sid)
case_ "PHP not reachable, first edit" "$EDIT" "$(edit_in $F $S)" "PHP_CHECK_RUN=/nonexistent/docker compose exec"
case_ "PHP not reachable, second edit (stays quiet)" "$EDIT" "$(edit_in $F $S)" "PHP_CHECK_RUN=/nonexistent/docker compose exec"
case_ "container not running" "$EDIT" "$(edit_in $F $(sid))" PHP_CHECK_RUN=fakebin/fake-container-down
mkdir -p "$W.other/app/Services" && cp "$F" "$W.other/$F" && echo "// older copy" >> "$W.other/$F"
case_ "container mounts another checkout" "$EDIT" "$(edit_in $F $(sid))" PHP_CHECK_RUN=fakebin/fake-other FAKE_OTHER_DIR="$W.other"
bug_type
case_ "PHPStan alone, as a background hook would run it" "$EDIT" "$(edit_in $F $(sid))" PHP_CHECK_STEPS=phpstan
case_ "PHPStan through a workboy-style wrapper that prints a status line" "$EDIT" "$(edit_in $F $(sid))" PHP_CHECK_STEPS=phpstan PHP_CHECK_PHPSTAN_CMD=fakebin/fake-workboy-phpstan PHP_CHECK_PHPSTAN_ARGS=--error-format=raw
echo 'parameters: [broken' > "$W.bad.neon"
S=$(sid)
case_ "PHPStan itself broken (bad config), first edit" "$EDIT" "$(edit_in $F $S)" PHP_CHECK_STEPS=phpstan "PHP_CHECK_PHPSTAN_ARGS=analyse -c $W.bad.neon --error-format=raw --no-progress"
case_ "PHPStan itself broken, second edit (stays quiet)" "$EDIT" "$(edit_in $F $S)" PHP_CHECK_STEPS=phpstan "PHP_CHECK_PHPSTAN_ARGS=analyse -c $W.bad.neon --error-format=raw --no-progress"
rm -f "$W.bad.neon"
commit "older code with a type error"          # bug_type is still in place: make it old debt
ok_change
case_ "older PHPStan error elsewhere in the file, unrelated edit (not reported)" "$EDIT" "$(edit_in $F $(sid))"
bug_type2
case_ "new error on an edited line next to the older one (only the new one listed)" "$EDIT" "$(edit_in $F $(sid))"
git reset -q --hard HEAD~1

export PHP_CHECK_TEST_CMD=vendor/bin/phpunit
case_ "stop with nothing changed" "$STOP" "$(stop_in $(sid))"
ok_change
case_ "stop after a correct change (nearest tests pass)" "$STOP" "$(stop_in $(sid))"
restore
bug_vat
S=$(sid)
case_ "stop after a wrong VAT change" "$STOP" "$(stop_in $S)"
case_ "stop again without changing anything (not re-run)" "$STOP" "$(stop_in $S)"
printf 'DB_DATABASE=shop\n' > .env.testing
case_ "test database same as main database" "$STOP" "$(stop_in $(sid))"
rm .env.testing
case_ "no .env.testing" "$STOP" "$(stop_in $(sid))"
printf 'DB_DATABASE=shop_test\n' > .env.testing
restore
sed -i 's/return \$calc->withVat(\$calc->total(\$this->lines));/return $calc->total($this->lines);/' app/Models/Invoice.php
case_ "bug in a class that only a feature test covers" "$STOP" "$(stop_in $(sid))"
case_ "no test command configured" "$STOP" "$(stop_in $(sid))" PHP_CHECK_TEST_CMD=
restore

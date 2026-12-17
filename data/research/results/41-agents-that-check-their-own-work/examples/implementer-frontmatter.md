---
name: implementer
description: (keep your current description)
tools: Read, Edit, Write, Grep, Glob, Bash
model: sonnet
hooks:
  PostToolUse:
    - matcher: "Edit|Write|MultiEdit"
      hooks:
        - type: command
          command: "PHP_CHECK_STEPS=lint PHP_CHECK_RUN='docker compose exec -T -u sail laravel.test' python3 ~/.claude/hooks/php-edit-check.py"
          timeout: 60
        - type: command
          command: "PHP_CHECK_STEPS=phpstan PHP_CHECK_RUN='docker compose exec -T -u sail laravel.test' python3 ~/.claude/hooks/php-edit-check.py"
          asyncRewake: true
          timeout: 300
  Stop:
    - hooks:
        - type: command
          command: "PHP_CHECK_TEST_CMD='vendor/bin/sail artisan test --compact' python3 ~/.claude/hooks/php-nearest-tests.py"
          timeout: 960
---

(keep the current body, and add this paragraph)

After each edit to a PHP file a hook checks the file's syntax at once, and PHPStan
checks it in the background. When either finds a problem you will see it next to your
edit or as a new message: fix it before you edit other files. When you finish, a hook
runs the tests nearest to the files you changed and sends you back if they fail. Do not
run the full suite yourself. If a hook says "PHP checks are not running", say so in
your report: your edits were not checked.

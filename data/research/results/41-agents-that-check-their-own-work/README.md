# Brief 41 kit: PHP checks after every edit

- `hooks/php-edit-check.py`: after an edit to a `.php` file, a syntax check (`php -l`) and PHPStan
  on that one file. Silent when clean; a short message when not. Never runs tests.
- `hooks/php-nearest-tests.py`: when the agent stops, runs only the tests that belong to the
  changed files, behind a test-database check. Runs nothing unless `PHP_CHECK_TEST_CMD` is set.
- `examples/`: a project settings file and an agent frontmatter that switch both on.
- `demo/`: a tiny PHP project and `test-hooks.sh`, which runs 24 cases in a temporary copy.
  `test-run.txt` is the output of the last run (17 December 2026).

Run the tests: `cd demo && VENDOR=/path/to/a/vendor PHPSTAN="php /path/to/phpstan.phar" ./test-hooks.sh`
(needs PHP 8.3+, PHPUnit 12 in that vendor folder, and PHPStan 2). It never touches a database:
the demo has no database at all.

Settings for each hook are listed at the top of each script.

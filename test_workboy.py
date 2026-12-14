import os
import socket
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import testenv  # noqa: E402,F401  (first: tests write into a temp data folder, never the real one)
import workboy  # noqa: E402

PROFILE = workboy.load_profile("pms")

SAMPLE_COMPOSE = """# For more information: https://laravel.com/docs/sail
services:
    laravel.test:
        build:
            context: docker/8.5
            dockerfile: Dockerfile
            args:
                WWWGROUP: '${WWWGROUP:-1000}'
        image: isupply/rx:php85
        working_dir: /var/www/html
        extra_hosts:
            - 'host.docker.internal:host-gateway'
        ports:
            - '${APP_PORT:-80}:80'
            - '${VITE_PORT:-5173}:${VITE_PORT:-5173}'
            - '${XDEBUG_PORT:-9003}:9003'
        environment:
            WWWUSER: '${WWWUSER:-1000}'
            LARAVEL_SAIL: 1
            XDEBUG_MODE: '${SAIL_XDEBUG_MODE:-off}'
            IGNITION_LOCAL_SITES_PATH: '${PWD}'
        volumes:
            - '.:/var/www/html'
        depends_on:
            - mysql
        networks:
            - sail
    mysql:
        image: 'mysql:8.0'
        ports:
            - '${FORWARD_DB_PORT:-3306}:3306'
networks:
    sail:
        driver: bridge
"""


class SlugTests(unittest.TestCase):
    def test_good(self):
        for s in ("a", "selftest", "fix-123", "0abc"):
            self.assertEqual(workboy.validate_slug(s), s)

    def test_bad(self):
        for s in ("", "-a", "A", "a_b", "a b", "a/b", "x" * 25, "../x", "foo-test", "foo-tenant", None):
            with self.assertRaises(workboy.WorkboyError, msg=str(s)):
                workboy.validate_slug(s)

    def test_db_names_distinct_and_prefixed(self):
        d = PROFILE.db_names("fix-1")
        self.assertEqual(d, {"default": "rx_run_fix_1", "test": "rx_run_fix_1_test", "tenant": "rx_run_fix_1_tenant",
                         "tenant_test": "rx_run_fix_1_tenant_test"})
        self.assertEqual(len(set(d.values())), 4)


class EnvTests(unittest.TestCase):
    SRC = "# comment\nAPP_NAME=x\nDB_DATABASE=landlord_test\n\nexport APP_PORT=8003 \n#DB_DATABASE=old\nSECRET=a=b#c\n"

    def test_rewrite_keeps_rest(self):
        out = workboy.rewrite_env(self.SRC, {"DB_DATABASE": "rx_run_a", "APP_PORT": "8100", "NEW": "1"})
        self.assertIn("# comment\n", out)
        self.assertIn("APP_NAME=x\n", out)
        self.assertIn("DB_DATABASE=rx_run_a\n", out)
        self.assertIn("APP_PORT=8100\n", out)
        self.assertIn("#DB_DATABASE=old\n", out)
        self.assertIn("SECRET=a=b#c\n", out)
        self.assertTrue(out.endswith("NEW=1\n"))
        self.assertNotIn("landlord_test", out)

    def test_rewrite_replaces_every_active_duplicate(self):
        out = workboy.rewrite_env("A=1\nA=2\n", {"A": "9"})
        self.assertEqual(out, "A=9\nA=9\n")

    def test_env_get(self):
        self.assertEqual(workboy.env_get('A="x"\nA=y\n', "A"), "y")

    def test_foreign_databases(self):
        allowed = {"rx_run_a", "rx_run_a_test"}
        text = "DB_DATABASE=rx_run_a\nTENANT_DB_DATABASE=migration_test\n#LANDLORD_DB_DATABASE=zzz\nMASTERFILE_REDIS_DB=0\n"
        self.assertEqual(workboy.foreign_databases(text, allowed), [("TENANT_DB_DATABASE", "migration_test")])

    def test_profile_updates(self):
        ports = {"APP_PORT": 8100, "VITE_PORT": 5300, "XDEBUG_PORT": 9100}
        up = PROFILE.env_updates("a", ports, PROFILE.db_names("a"))
        self.assertEqual(up["COMPOSE_PROJECT_NAME"], "rx-run-a")
        self.assertEqual(up["APP_URL"], "http://localhost:8100")
        self.assertEqual(up["DB_DATABASE"], "rx_run_a")
        self.assertEqual(up["TENANT_DB_DATABASE"], "rx_run_a_tenant")
        self.assertEqual(PROFILE.env_testing_updates("a", PROFILE.db_names("a")),
                         {"DB_DATABASE": "rx_run_a_test", "TEST_TENANT_DB_DATABASE": "rx_run_a_tenant_test"})


class PortTests(unittest.TestCase):
    def test_skips_taken_and_busy(self):
        self.assertEqual(workboy.pick_free_port(100, taken={100}, is_free=lambda p: p != 101), 102)

    def test_real_busy_port_is_not_free(self):
        s = socket.socket()
        s.bind(("0.0.0.0", 0))
        s.listen(1)
        busy = s.getsockname()[1]
        try:
            self.assertFalse(workboy.port_is_free(busy))
        finally:
            s.close()


class DropGuardTests(unittest.TestCase):
    REC = {"databases": {"default": "rx_run_a", "test": "rx_run_a_test", "tenant": "rx_run_a_tenant"}}

    def test_allows_recorded_prefixed(self):
        self.assertEqual(workboy.drop_guard("rx_run_a_test", self.REC, "rx_run_"), "rx_run_a_test")

    def test_refuses_protected_and_unrecorded(self):
        for name in ("landlord_test", "rx-landlord", "rx_testing", "testing", "migration_test", "rx-test-database",
                     "rx_run_other", "rx_run_a`; DROP DATABASE x; --", "", None, "rx_run_"):
            with self.assertRaises(workboy.WorkboyError, msg=str(name)):
                workboy.drop_guard(name, self.REC, "rx_run_")

    def test_refuses_recorded_name_without_prefix(self):
        rec = {"databases": {"default": "landlord_test"}}
        with self.assertRaises(workboy.WorkboyError):
            workboy.drop_guard("landlord_test", rec, "rx_run_")

    def test_refuses_when_nothing_recorded(self):
        with self.assertRaises(workboy.WorkboyError):
            workboy.drop_guard("rx_run_a", {"databases": {}}, "rx_run_")

    def test_drop_database_never_reaches_sql_when_refused(self):
        calls = []
        orig = workboy.sql
        workboy.sql = lambda p, s: calls.append(s)
        try:
            with self.assertRaises(workboy.WorkboyError):
                workboy.drop_database(PROFILE, self.REC, "landlord_test")
            workboy.drop_database(PROFILE, self.REC, "rx_run_a")
        finally:
            workboy.sql = orig
        self.assertEqual(calls, ["DROP DATABASE IF EXISTS `rx_run_a`"])

    def test_create_refuses_foreign_name(self):
        with self.assertRaises(workboy.WorkboyError):
            workboy.create_database(PROFILE, "landlord_test")

    def test_protected_names_never_match_prefix(self):
        for n in PROFILE.PROTECTED_DATABASES:
            self.assertFalse(n.startswith(PROFILE.DB_PREFIX))


class YamlAndComposeTests(unittest.TestCase):
    def gen(self, **kw):
        args = dict(service="laravel.test", project="rx-run-a", network="rx-main_sail",
                    worktree="/w/pms-run-a", common_dir="/m/.git", container_name="rx-run-a-laravel.test-1",
                    variables={"APP_PORT": "8100", "VITE_PORT": "5300", "XDEBUG_PORT": "9100",
                               "WWWUSER": "1000", "WWWGROUP": "1000"})
        args.update(kw)
        return workboy.generate_compose(SAMPLE_COMPOSE, **args)

    def test_parse_roundtrip_shapes(self):
        d = workboy.parse_yaml(SAMPLE_COMPOSE)
        svc = d["services"]["laravel.test"]
        self.assertEqual(svc["image"], "isupply/rx:php85")
        self.assertEqual(svc["environment"]["LARAVEL_SAIL"], "1")
        self.assertEqual(svc["volumes"], [".:/var/www/html"])

    def test_generated_content(self):
        text = self.gen(extra_volumes=["/s/phpunit.xml:/var/www/html/phpunit.xml:ro"])
        d = workboy.parse_yaml(text)
        self.assertEqual(list(d["services"]), ["laravel.test"])
        svc = d["services"]["laravel.test"]
        self.assertEqual(d["name"], "rx-run-a")
        self.assertEqual(svc["image"], "isupply/rx:php85")
        self.assertEqual(svc["build"]["context"], "/w/pms-run-a/docker/8.5")
        self.assertEqual(svc["ports"], ["8100:80", "5300:5300", "9100:9003"])
        self.assertEqual(svc["volumes"], ["/w/pms-run-a:/var/www/html", "/m/.git:/m/.git",
                                          "/s/phpunit.xml:/var/www/html/phpunit.xml:ro"])
        self.assertEqual(svc["environment"]["IGNITION_LOCAL_SITES_PATH"], "/w/pms-run-a")
        self.assertEqual(svc["environment"]["XDEBUG_MODE"], "off")
        self.assertNotIn("depends_on", svc)
        self.assertEqual(svc["networks"], ["sail"])
        self.assertEqual(d["networks"]["sail"], {"external": "true", "name": "rx-main_sail"})
        self.assertNotIn("${", text)
        self.assertNotIn("mysql:8.0", text)

    def test_container_limits_are_written_for_the_service(self):
        text = self.gen(limits={"mem_limit": "2g", "cpus": "2"})
        self.assertIn("        mem_limit: '2g'\n", text)
        self.assertIn("        cpus: 2\n", text)            # a bare number, as docker compose wants it
        svc = workboy.parse_yaml(text)["services"]["laravel.test"]
        self.assertEqual((svc["mem_limit"], svc["cpus"]), ("2g", "2"))
        self.assertIn("cpus: 0.5\n", self.gen(limits={"mem_limit": "1536m", "cpus": "0.5"}))
        self.assertNotIn("mem_limit", self.gen())          # no limits given: nothing written
        base = SAMPLE_COMPOSE.replace("        image: isupply/rx:php85\n",
                                      "        image: isupply/rx:php85\n        deploy:\n            resources:\n"
                                      "                limits:\n                    memory: 8g\n                    cpus: '6'\n")
        text = workboy.generate_compose(base, service="laravel.test", project="p", network="n", worktree="/w",
                                        common_dir="/c", container_name="c", variables={}, limits={"mem_limit": "2g", "cpus": "2"})
        self.assertNotIn("8g", text)                         # a conflicting deploy limit is dropped
        self.assertNotIn("deploy", text)                     # and no empty mapping is left behind

    def test_profile_container_limits_defaults_and_env(self):
        env = dict(os.environ)
        try:
            os.environ.pop("WORKBOY_RUN_MEM", None)
            os.environ.pop("WORKBOY_RUN_CPUS", None)
            self.assertEqual(PROFILE.container_limits(), {"mem_limit": "2g", "cpus": "2"})
            os.environ.update(WORKBOY_RUN_MEM="3G", WORKBOY_RUN_CPUS="1.5")
            self.assertEqual(PROFILE.container_limits(), {"mem_limit": "3g", "cpus": "1.5"})
            for k, bad in (("WORKBOY_RUN_MEM", "lots"), ("WORKBOY_RUN_CPUS", "0"), ("WORKBOY_RUN_CPUS", "two")):
                os.environ.update(WORKBOY_RUN_MEM="2g", WORKBOY_RUN_CPUS="2")
                os.environ[k] = bad
                with self.assertRaises(ValueError, msg=bad):
                    PROFILE.container_limits()
        finally:
            os.environ.clear()
            os.environ.update(env)

    def test_missing_service(self):
        with self.assertRaises(workboy.WorkboyError):
            workboy.generate_compose("services:\n    other:\n        image: x\n", service="laravel.test", project="p",
                                     network="n", worktree="/w", common_dir="/c", container_name="c", variables={})


class PhpunitPatchTests(unittest.TestCase):
    XML = '<php>\n<env name="APP_ENV" value="testing"/>\n<env name="DB_DATABASE" value="testing"/>\n</php>'

    def test_patch(self):
        new, changed = PROFILE.patch_phpunit_xml(self.XML, "rx_run_a_test")
        self.assertTrue(changed)
        self.assertIn('name="DB_DATABASE" value="rx_run_a_test"', new)
        self.assertIn('name="APP_ENV" value="testing"', new)

    def test_no_db_entry_unchanged(self):
        xml = '<php><env name="APP_ENV" value="testing"/></php>'
        self.assertEqual(PROFILE.patch_phpunit_xml(xml, "x"), (xml, False))


class FailedCommandTests(unittest.TestCase):
    """A failed command says why first; the reason may be on stdout (PHP) and must survive a cut-off message."""

    def test_reason_first_then_the_whole_command_then_the_last_lines(self):
        cmd = ["docker", "compose", "-p", "rx-run-rv-1", "-f", "/x/compose.yml", "exec", "-T", "-u", "sail",
               "laravel.test", "php", "artisan", "tinker", "--execute=" + "x" * 300]
        out = ("\n   Error \n\n  Class \"Acme\\Mail\\MailServiceProvider\" not found\n\n  at vendor/x.php:206\n"
               + "".join(f"  frame {i}\n" for i in range(30)))
        text = workboy.failure_text(cmd, 1, out, "")
        self.assertIn('Class "Acme\\Mail\\MailServiceProvider" not found', text.splitlines()[0])
        self.assertIn("-u sail laravel.test php artisan tinker", text)   # past the first six words
        self.assertNotIn("x" * 101, text)
        self.assertIn("frame 29", text)
        self.assertNotIn("frame 5\n", text)

    def test_run_raises_with_stdout_when_stderr_is_empty(self):
        script = "print('booting'); print('Class \"X\" not found'); raise SystemExit(1)"
        with self.assertRaises(workboy.WorkboyError) as cm:
            workboy.run([sys.executable, "-c", script])
        self.assertIn('Class "X" not found', str(cm.exception).splitlines()[0])
        self.assertIn("booting", str(cm.exception))

    def test_silent_command_says_so(self):
        self.assertIn("it printed nothing", workboy.failure_text(["false"], 1, "", "").splitlines()[0])

    def test_profile_check_puts_the_error_before_what_the_check_printed(self):
        def cmd_check(args, profile):
            print("default environment (local): database = rx_run_a")
            raise workboy.WorkboyError('command failed (1): Class "X" not found')
        fake = type("Fm", (), {"WorkboyError": workboy.WorkboyError, "cmd_check": staticmethod(cmd_check)})
        ok, text = PROFILE.check(fake, {"slug": "a", "repo": "/r"})
        self.assertFalse(ok)
        self.assertTrue(text.startswith('command failed (1): Class "X" not found'))
        self.assertIn("database = rx_run_a", text)


if __name__ == "__main__":
    unittest.main()

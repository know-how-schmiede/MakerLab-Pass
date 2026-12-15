import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from sqlalchemy import select, text
from sqlalchemy.orm import Session
from werkzeug.security import check_password_hash

from makerlab_pass import create_app
from makerlab_pass.config import load_config, validate_url
from makerlab_pass.database import check_database, make_engine, migrate
from makerlab_pass.models import AuditEvent, Person, UserAccount
from tools.runtime import create_admin, main
from version import __version__

ROOT = Path(__file__).resolve().parents[1]


class RuntimeTest(unittest.TestCase):
    def test_plain_smtp_config_validates_relay_host_port_sender_and_no_credentials(self):
        # setUp creates an isolated configuration without an account_mail block.
        source = self.config_file.read_text(encoding="utf-8")
        block = '\n[account_mail]\ntransport = "plain"\nhost = "smtp.example.edu"\nport = 25\nfrom_address = "makerlab@example.edu"\n'
        self.config_file.write_text(source + block, encoding="utf-8")
        self.assertEqual(load_config(self.config_file)["account_mail"]["transport"], "plain")
        for invalid in (block + 'username = "test"\npassword = "secret"\n',
                        block + 'password = "secret"\n', block.replace('host = "smtp.example.edu"', 'host = ""'),
                        block.replace('port = 25', 'port = 0'),
                        block.replace('makerlab@example.edu', 'invalid')):
            with self.subTest(configuration=invalid):
                self.config_file.write_text(source + invalid, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_config(self.config_file)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.config_file = self.directory / "config.toml"
        self.url = "http://192.168.10.20:8080"
        with contextlib.redirect_stdout(io.StringIO()):
            main(["init-config", "--output", str(self.config_file),
                  "--data-dir", str(self.directory), "--public-url", self.url,
                  "--mode", "homeoffice"])
        self.config = load_config(self.config_file)
        self.engine = make_engine(self.config)
        self.addCleanup(self.engine.dispose)

    def make_app(self):
        (self.directory / "REVISION").write_text("test-revision\n", encoding="utf-8")
        with patch("makerlab_pass.ROOT", self.directory):
            app = create_app(self.config_file)
        self.addCleanup(app.extensions["makerlab_engine"].dispose)
        # ROOT is read inside requests, so keep this patch for the test lifetime.
        root_patch = patch("makerlab_pass.ROOT", self.directory)
        root_patch.start()
        self.addCleanup(root_patch.stop)
        return app

    def test_configuration_never_overwrites_existing_secrets(self):
        original = self.config_file.read_bytes()
        with self.assertRaises(FileExistsError):
            main(["init-config", "--output", str(self.config_file), "--data-dir",
                  str(self.directory), "--public-url", self.url, "--mode", "homeoffice"])
        self.assertEqual(self.config_file.read_bytes(), original)
        self.assertGreaterEqual(len(self.config["secret_key"]), 40)
        self.assertFalse(self.config["smtp_enabled"])

    def test_public_urls_require_deliberate_private_http_mode(self):
        for value in ("http://example.edu", "http://8.8.8.8:8080",
                      "http://192.168.0.1:8080/path", "http://u:p@192.168.0.1:8080",
                      "http://169.254.0.1:8080"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_url(value, "homeoffice")
        with self.assertRaises(ValueError):
            validate_url(self.url, "production")
        validate_url("https://makerlab.example.edu", "production")

    def test_migrations_are_repeatable_and_preserve_data(self):
        migrate(self.engine)
        with Session(self.engine) as session:
            session.add(Person(first_name="Test", last_name="Person", person_group="student"))
            session.commit()
        migrate(self.engine)
        self.assertEqual(check_database(self.engine), "0026")
        with Session(self.engine) as session:
            self.assertEqual(session.scalar(select(Person.first_name)), "Test")
        with self.engine.connect() as connection:
            self.assertEqual(connection.execute(text("PRAGMA foreign_keys")).scalar(), 1)
            self.assertEqual(connection.execute(text("PRAGMA journal_mode")).scalar(), "wal")

    def test_page_and_health_require_migrated_database(self):
        app = self.make_app()
        client = app.test_client()
        self.assertEqual(client.get("/health/ready").status_code, 503)
        self.assertEqual(client.get("/").status_code, 503)
        migrate(self.engine)
        health = client.get("/health/ready")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.text, "test-revision")
        page = client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn(f"Version {__version__}", page.text)
        footer = page.text.split("<footer>", 1)[1].split("</footer>", 1)[0]
        self.assertIn(f"MakerLab Pass · Version {__version__}", footer)
        self.assertIn("Dein Einstieg", page.text)
        self.assertNotIn("Application ready", page.text)
        self.assertNotIn(self.config["secret_key"], page.text)
        self.assertNotIn(str(self.directory), page.text)
        self.assertEqual(page.headers["Cache-Control"], "no-store")
        self.assertIn("frame-ancestors 'none'", page.headers["Content-Security-Policy"])
        with client.get("/static/site.css") as stylesheet:
            self.assertEqual(stylesheet.status_code, 200)
        self.assertEqual(client.get("/admin").status_code, 302)

    def test_sqlite_schema_changes_rollback_with_failed_transaction(self):
        with self.assertRaises(ValueError):
            with self.engine.begin() as connection:
                connection.execute(text("CREATE TABLE interrupted_migration (id INTEGER PRIMARY KEY)"))
                raise ValueError("simulated migration failure")
        with self.engine.connect() as connection:
            exists = connection.execute(text("SELECT name FROM sqlite_master WHERE name='interrupted_migration'"))
            self.assertIsNone(exists.first())

    def test_missing_revision_and_wrong_schema_cannot_report_ready(self):
        migrate(self.engine)
        app = self.make_app()
        (self.directory / "REVISION").unlink()
        self.assertEqual(app.test_client().get("/health/ready").status_code, 503)
        (self.directory / "REVISION").write_text("other\n", encoding="utf-8")
        with self.engine.begin() as connection:
            connection.execute(text("UPDATE alembic_version SET version_num = 'future'"))
        self.assertEqual(app.test_client().get("/health/ready").status_code, 503)

    def test_admin_creation_hashes_password_and_audits_atomically(self):
        migrate(self.engine)
        password = "a-test-password-123"
        with patch("sys.stdin.isatty", return_value=True), patch("builtins.input", side_effect=["Test", "Admin", "Test@Example.edu"]), patch("getpass.getpass", return_value=password), contextlib.redirect_stdout(io.StringIO()):
            create_admin(self.engine)
        with Session(self.engine) as session:
            account = session.scalar(select(UserAccount))
            self.assertEqual(account.email_normalized, "test@example.edu")
            self.assertNotEqual(account.password_hash, password)
            self.assertTrue(check_password_hash(account.password_hash, password))
            event = session.scalar(select(AuditEvent))
            self.assertEqual(event.action, "account.created")
            self.assertEqual(event.target_account_id, account.id)
        with patch("sys.stdin.isatty", return_value=True), self.assertRaises(ValueError):
            create_admin(self.engine)

    def test_failed_admin_and_noninteractive_admin_do_not_create_accounts(self):
        migrate(self.engine)
        with patch("sys.stdin.isatty", return_value=False), self.assertRaises(ValueError):
            create_admin(self.engine)
        with patch("sys.stdin.isatty", return_value=True), patch("builtins.input", side_effect=["Test", "Admin", "test@example.edu"]), patch("getpass.getpass", side_effect=["short", "different"]), self.assertRaises(ValueError):
            create_admin(self.engine)
        with Session(self.engine) as session:
            self.assertIsNone(session.scalar(select(UserAccount)))
            self.assertIsNone(session.scalar(select(AuditEvent)))

    def test_cli_migration_and_check_use_deployment_config(self):
        env = {**os.environ, "MAKERLAB_PASS_CONFIG": str(self.config_file)}
        for command in ("migrate", "check", "maintenance-info", "send-mail"):
            result = subprocess.run([sys.executable, "tools/runtime.py", command],
                                    cwd=ROOT, env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(self.config["secret_key"], result.stdout + result.stderr)
        for command in ("prepare-reminders",):
            result = subprocess.run([sys.executable, "tools/runtime.py", command],
                                    cwd=ROOT, env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Expiry reminders queued: 0", result.stdout)


if __name__ == "__main__":
    unittest.main()

"""Account workflows use synthetic people and isolated temporary installations."""
from concurrent.futures import ThreadPoolExecutor
from email import policy
from email.parser import BytesParser
import contextlib
import io
import re
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from sqlalchemy import event, select, text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session
from werkzeug.security import generate_password_hash, check_password_hash

from makerlab_pass import create_app
from makerlab_pass.account_mail import send_mail
from makerlab_pass.accounts import bearer, digest
from makerlab_pass.config import load_config
from makerlab_pass.database import make_engine, migrate, migration_config
from makerlab_pass.models import (AccountMail, AccountSession, AccountToken, AllowedEmailDomain,
    AuditEvent, OrganizationUnit, Person, StudyProgram, UserAccount, utc_now)
from tools.runtime import main
from alembic import command

PASSWORD = "synthetic-password-123"
HASH = generate_password_hash(PASSWORD)


class AccountsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.config_file = self.directory / "config.toml"
        with contextlib.redirect_stdout(io.StringIO()):
            main(["init-config", "--output", str(self.config_file), "--data-dir", str(self.directory),
                  "--public-url", "http://127.0.0.1:8766", "--mode", "homeoffice"])
        with self.config_file.open("a", encoding="utf-8") as output:
            output.write('\n[account_mail]\ntransport = "file"\n')
        self.config = load_config(self.config_file)
        self.engine = make_engine(self.config)
        self.addCleanup(self.engine.dispose)
        migrate(self.engine)
        self.app = create_app(self.config_file)
        self.addCleanup(self.app.extensions["makerlab_engine"].dispose)
        self.app.testing = True
        self.client = self.app.test_client()
        with Session(self.engine) as db:
            unit = db.scalar(select(OrganizationUnit))
            db.add(StudyProgram(faculty_id=unit.id, name="Synthetic Engineering"))
            db.commit()
            self.unit_id = unit.id
            self.program_id = db.scalar(select(StudyProgram.id))
        self.admin_id = self.add_account("system_admin")

    def add_account(self, role="participant", status="active", verified=True):
        with Session(self.engine) as db:
            person = Person(first_name="Synthetic", last_name="User", person_group="student",
                organization_unit_id=self.unit_id, study_program_id=self.program_id)
            db.add(person)
            db.flush()
            user = UserAccount(person_id=person.id, email_normalized=f"test-{person.id}@hs-pforzheim.de",
                password_hash=HASH, role=role, status=status, email_verified_at=utc_now() if verified else None)
            db.add(user)
            db.commit()
            return user.id

    def post(self, url, data=None, client=None):
        client = client or self.client
        client.get("/login")
        with client.session_transaction() as jar:
            csrf = jar["csrf"]
        return client.post(url, data={**(data or {}), "csrf": csrf})

    def login(self, account_id=None, client=None, next_path=""):
        with Session(self.engine) as db:
            address = db.get(UserAccount, account_id or self.admin_id).email_normalized
        return self.post("/login" + next_path, {"email": address, "password": PASSWORD}, client=client)

    def registration(self, **overrides):
        return dict(first_name="Test", last_name="Student", person_group="student",
                    organization_unit_id=str(self.unit_id), study_program_id=str(self.program_id),
                    email="new@hs-pforzheim.de", password=PASSWORD, **overrides)

    def token_link(self, purpose, account_id=None):
        with Session(self.engine) as db:
            query = select(AccountToken).where(AccountToken.purpose == purpose).order_by(AccountToken.id.desc())
            if account_id:
                query = query.where(AccountToken.account_id == account_id)
            token = db.scalar(query)
            return "/account/token/" + bearer(self.config, token.nonce)

    def test_registration_verification_approval_and_staff_scope(self):
        response = self.post("/register", self.registration())
        self.assertEqual(response.status_code, 302)
        with Session(self.engine) as db:
            user = db.scalar(select(UserAccount).where(UserAccount.email_normalized == "new@hs-pforzheim.de"))
            account_id = user.id
            self.assertEqual((user.role, user.status, user.email_verified_at), ("participant", "pending", None))
            self.assertTrue(check_password_hash(user.password_hash, PASSWORD))
        self.login(account_id)
        self.assertIn("Confirmation needed", self.client.get("/portal").text)
        self.assertEqual(self.client.get("/profile").status_code, 302)
        link = self.token_link("verify", account_id)
        self.assertEqual(self.client.get(link).status_code, 200)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(UserAccount, account_id).email_verified_at)
        self.assertEqual(self.post(link).status_code, 302)
        self.assertEqual(self.post(link).status_code, 400)
        staff_id = self.add_account("staff")
        self.login(staff_id)
        self.assertEqual(self.post(f"/admin/accounts/{account_id}", {"action": "approve"}).status_code, 302)
        self.assertEqual(self.client.get(f"/admin/accounts/{self.admin_id}").status_code, 403)
        self.assertEqual(self.client.get("/admin/settings").status_code, 403)
        self.assertEqual(self.post(f"/admin/accounts/{account_id}", {"action": "block"}).status_code, 403)
        self.login(account_id)
        self.assertEqual(self.client.get("/profile").status_code, 200)
        self.assertEqual(self.client.get("/admin").status_code, 403)

    def test_admin_can_edit_comma_separated_domains_but_not_roles_or_sessions(self):
        admin_id = self.add_account("admin")
        self.login(admin_id)
        response = self.post("/admin/settings", {"action": "domains", "domains": " @HS-Pforzheim.de, example.edu,example.edu "})
        self.assertEqual(response.status_code, 302)
        with Session(self.engine) as db:
            self.assertEqual(set(db.scalars(select(AllowedEmailDomain.domain_normalized).where(AllowedEmailDomain.is_active.is_(True)))), {"hs-pforzheim.de", "example.edu"})
        for value in ("*@hs-pforzheim.de", "https://example.edu", "bad\nheader.edu"):
            self.post("/admin/settings", {"action": "domains", "domains": value})
            with Session(self.engine) as db:
                self.assertEqual(len(db.scalars(select(AllowedEmailDomain.id).where(AllowedEmailDomain.is_active.is_(True))).all()), 2)
        self.assertEqual(self.post("/admin/settings", {"action": "sessions", "idle_minutes": "1", "session_hours": "1"}).status_code, 403)
        participant = self.add_account()
        self.assertEqual(self.post(f"/admin/accounts/{participant}", {"action": "role", "role": "admin"}).status_code, 403)
        self.assertNotIn(f"/admin/accounts/{self.admin_id}", self.client.get("/admin").text)

    def test_domains_closed_empty_and_exact_match_no_role_injection(self):
        bad = self.registration()
        bad["email"] = "test@sub.hs-pforzheim.de"
        self.assertEqual(self.post("/register", bad).status_code, 400)
        bad["email"] = "test@hs-pforzheim.de.attacker.example"
        self.assertEqual(self.post("/register", bad).status_code, 400)
        good = self.registration()
        good.update(role="system_admin", status="active", email_verified_at="now")
        self.assertEqual(self.post("/register", good).status_code, 302)
        with Session(self.engine) as db:
            user = db.scalar(select(UserAccount).where(UserAccount.email_normalized == good["email"]))
            self.assertEqual((user.role, user.status, user.email_verified_at), ("participant", "pending", None))
        self.login()
        self.post("/admin/settings", {"action": "domains", "domains": ""})
        self.assertIn("currently unavailable", self.client.get("/register").text)

    def test_profile_faculty_validation_inactive_existing_and_xss(self):
        participant = self.add_account()
        self.login(participant)
        with Session(self.engine) as db:
            another = OrganizationUnit(name="Other faculty", unit_type="faculty")
            db.add(another)
            db.commit()
            other_id = another.id
        values = self.registration()
        values["organization_unit_id"] = str(other_id)
        self.assertEqual(self.post("/profile", values).status_code, 400)
        values["organization_unit_id"] = str(self.unit_id)
        values["first_name"] = '<script>alert("test")</script>'
        self.assertEqual(self.post("/profile", values).status_code, 302)
        self.assertNotIn('<script>alert("test")</script>', self.client.get("/profile").text)
        with Session(self.engine) as db:
            db.get(StudyProgram, self.program_id).is_active = False
            db.commit()
        self.assertEqual(self.post("/profile", values).status_code, 302)
        self.assertEqual(self.post("/register", self.registration()).status_code, 400)

    def test_csrf_logout_session_expiry_and_safe_next(self):
        self.client.get("/login")
        self.assertEqual(self.client.post("/login", data={"email": "x", "password": "x"}).status_code, 400)
        for destination in ("https://evil.example/", "//evil.example/", "/\\evil.example/"):
            response = self.login(next_path="?next=" + destination)
            self.assertEqual(response.location, "/portal")
        with Session(self.engine) as db:
            row = db.scalar(select(AccountSession))
            row.last_seen_at -= 1801
            db.commit()
        self.assertEqual(self.client.get("/profile").status_code, 302)
        self.login()
        self.post("/logout")
        self.assertEqual(self.client.get("/portal").status_code, 302)

    def test_reset_generic_response_one_time_and_all_sessions_revoked(self):
        self.login()
        second = self.app.test_client()
        self.login(client=second)
        first_response = self.post("/password/forgot", {"email": "unknown@hs-pforzheim.de"})
        second_response = self.post("/password/forgot", {"email": "test-1@hs-pforzheim.de"})
        self.assertEqual(first_response.status_code, second_response.status_code)
        self.assertEqual(first_response.location, second_response.location)
        link = self.token_link("reset", self.admin_id)
        response = self.post(link, {"password": "replacement-test-password"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(second.get("/portal").status_code, 302)
        self.assertEqual(self.post(link, {"password": PASSWORD}).status_code, 400)
        with Session(self.engine) as db:
            self.assertTrue(check_password_hash(db.get(UserAccount, self.admin_id).password_hash, "replacement-test-password"))
            self.assertEqual(db.scalars(select(AccountSession)).all(), [])
            self.assertNotIn("replacement-test-password", str(db.scalars(select(AuditEvent.changes_json)).all()))

    def test_concurrent_token_consumption(self):
        self.post("/register", self.registration())
        link = self.token_link("verify")
        clients = [self.app.test_client(), self.app.test_client()]
        for client in clients:
            client.get(link)
        def consume(client):
            with client.session_transaction() as jar:
                csrf = jar["csrf"]
            return client.post(link, data={"csrf": csrf}).status_code
        with ThreadPoolExecutor(max_workers=2) as workers:
            results = list(workers.map(consume, clients))
        self.assertEqual(sorted(results), [302, 400])
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(AuditEvent).where(AuditEvent.action == "email.verified")).all()), 1)

    def test_role_change_revocation_block_and_last_admin(self):
        participant = self.add_account()
        other_client = self.app.test_client()
        self.login(participant, other_client)
        self.login()
        self.assertEqual(self.post(f"/admin/accounts/{self.admin_id}", {"action": "block"}).status_code, 409)
        self.assertEqual(self.post(f"/admin/accounts/{self.admin_id}", {"action": "role", "role": "admin"}).status_code, 409)
        self.assertEqual(self.post(f"/admin/accounts/{participant}", {"action": "role", "role": "staff"}).status_code, 302)
        self.assertEqual(other_client.get("/portal").status_code, 302)
        self.post(f"/admin/accounts/{participant}", {"action": "block"})
        response = self.login(participant, other_client)
        self.assertEqual(response.status_code, 400)
        with Session(self.engine) as db:
            changes = db.scalar(select(AuditEvent.changes_json).where(AuditEvent.action == "account.role_changed"))
            self.assertIn('"old_role": "participant"', changes)
            self.assertIn('"new_role": "staff"', changes)

    def test_account_delete_retains_audit_and_cancels_tokens(self):
        self.post("/register", self.registration())
        with Session(self.engine) as db:
            user = db.scalar(select(UserAccount).where(UserAccount.email_normalized == "new@hs-pforzheim.de"))
            account_id, person_id = user.id, user.person_id
        self.login()
        self.assertEqual(self.post(f"/admin/accounts/{account_id}", {"action": "delete", "confirm": "DELETE"}).status_code, 302)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(UserAccount, account_id))
            self.assertIsNone(db.get(Person, person_id))
            self.assertEqual(db.scalars(select(AccountToken)).all(), [])
            deletion = db.scalar(select(AuditEvent).where(AuditEvent.action == "account.deleted"))
            self.assertIsNotNone(deletion)
            self.assertIsNone(deletion.target_account_id)
        self.assertEqual(send_mail(self.engine, self.config), 0)

    def test_audit_failure_rolls_back_mutation(self):
        self.login()
        def fail_audit(_conn, _cursor, statement, _params, _context, _many):
            if statement.startswith("INSERT INTO audit_events"):
                raise OperationalError("audit unavailable", {}, Exception("test"))
        engine = self.app.extensions["makerlab_engine"]
        event.listen(engine, "before_cursor_execute", fail_audit)
        try:
            response = self.post("/admin/settings", {"action": "domains", "domains": "replacement.example"})
            self.assertEqual(response.status_code, 503)
        finally:
            event.remove(engine, "before_cursor_execute", fail_audit)
        with Session(self.engine) as db:
            self.assertEqual(db.scalars(select(AllowedEmailDomain.domain_normalized)).all(), ["hs-pforzheim.de"])

    def test_test_mail_has_link_no_token_in_database_or_audit_and_concurrent_queue(self):
        self.post("/register", self.registration())
        with ThreadPoolExecutor(max_workers=2) as workers:
            results = list(workers.map(lambda _: send_mail(self.engine, self.config), range(2)))
        self.assertEqual(sum(results), 1)
        files = list((self.directory / "test-mail").glob("*.eml"))
        self.assertEqual(len(files), 1)
        link = self.token_link("verify")
        message = BytesParser(policy=policy.default).parsebytes(files[0].read_bytes())
        self.assertIn(link, message.get_content())
        with self.engine.connect() as conn:
            dumped = "\n".join(conn.connection.driver_connection.iterdump())
        self.assertNotIn(link.rsplit("/", 1)[1], dumped)
        self.assertEqual(send_mail(self.engine, self.config), 0)

    def test_smtp_failure_backoff_and_revoked_token_cancelled(self):
        self.post("/register", self.registration())
        config = {**self.config, "account_mail": {"transport": "tls", "host": "mail.invalid", "port": 465, "from_address": "test@example.edu"}}
        with patch("smtplib.SMTP_SSL", side_effect=OSError("do not disclose SMTP secret")):
            self.assertEqual(send_mail(self.engine, config), 0)
        with Session(self.engine) as db:
            job = db.scalar(select(AccountMail))
            self.assertEqual((job.status, job.attempts, job.last_error_code), ("queued", 1, "delivery_failed"))
            job.next_attempt_at = 0
            db.scalar(select(AccountToken)).revoked_at = 1
            db.commit()
        self.assertEqual(send_mail(self.engine, config), 0)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(AccountMail.status)), "cancelled")

    def test_email_change_preserves_old_until_verified_rechecks_domain_and_revokes_sessions(self):
        self.login()
        self.post("/email/change", {"email": "changed@hs-pforzheim.de", "current_password": PASSWORD})
        link = self.token_link("email_change")
        with Session(self.engine) as db:
            self.assertEqual(db.get(UserAccount, self.admin_id).email_normalized, "test-1@hs-pforzheim.de")
        self.assertEqual(self.post(link).status_code, 302)
        self.assertEqual(self.client.get("/portal").status_code, 302)
        with Session(self.engine) as db:
            self.assertEqual(db.get(UserAccount, self.admin_id).email_normalized, "changed@hs-pforzheim.de")

    def test_disabled_mail_configuration_blocks_registration_and_production_file_transport(self):
        self.app.config["MAKERLAB_CONFIG"]["account_mail"]["transport"] = "disabled"
        self.assertIn("currently unavailable", self.client.get("/register").text)
        self.assertEqual(self.post("/register", self.registration()).status_code, 503)
        original = self.config_file.read_text()
        self.config_file.write_text(original.replace('mode = "homeoffice"', 'mode = "production"').replace('http://127.0.0.1:8766', 'https://makerlab.example.edu'))
        with self.assertRaises(ValueError):
            load_config(self.config_file)

    def test_rate_limit_shared_across_clients(self):
        with Session(self.engine) as db:
            address = db.get(UserAccount, self.admin_id).email_normalized
        for _ in range(8):
            self.assertEqual(self.post("/login", {"email": address, "password": "wrong"}).status_code, 400)
        self.assertEqual(self.post("/login", {"email": address, "password": PASSWORD}, self.app.test_client()).status_code, 429)

    def test_every_account_template_renders_for_authorized_users(self):
        self.login()
        for url in ("/portal", "/profile", "/admin", "/admin/settings", "/admin/accounts/new", f"/admin/accounts/{self.admin_id}", "/password/forgot", "/register"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertIn("MakerLab Pass", response.text)

    def test_password_change_needs_current_password_and_revokes_sessions(self):
        self.login()
        response = self.post("/password/change", {"current_password": "wrong", "password": "new-test-password-123"})
        self.assertIn("Current password is incorrect.", self.client.get(response.location).text)
        with Session(self.engine) as db:
            self.assertTrue(check_password_hash(db.get(UserAccount, self.admin_id).password_hash, PASSWORD))
        other_client = self.app.test_client()
        self.login(client=other_client)
        response = self.post("/password/change", {"current_password": PASSWORD, "password": "new-test-password-123"})
        self.assertEqual(response.location, "/login")
        self.assertIn("Password changed.", self.client.get(response.location).text)
        self.assertEqual(self.client.get("/portal").status_code, 302)
        self.assertEqual(other_client.get("/portal").status_code, 302)
        with Session(self.engine) as db:
            address = db.get(UserAccount, self.admin_id).email_normalized
        self.assertEqual(self.post("/login", {"email": address, "password": PASSWORD}).status_code, 400)
        self.assertEqual(self.post("/login", {"email": address, "password": "new-test-password-123"}).status_code, 302)
        with Session(self.engine) as db:
            self.assertTrue(check_password_hash(db.get(UserAccount, self.admin_id).password_hash, "new-test-password-123"))

    def test_expired_token_and_absolute_session_expiry(self):
        self.post("/register", self.registration())
        link = self.token_link("verify")
        with Session(self.engine) as db:
            db.scalar(select(AccountToken)).expires_at = 1
            db.commit()
        self.assertEqual(self.post(link).status_code, 400)
        self.login()
        with Session(self.engine) as db:
            db.scalar(select(AccountSession)).expires_at = 1
            db.commit()
        self.assertEqual(self.client.get("/portal").status_code, 302)

    def test_invitation_unblock_reissue_and_stammdaten(self):
        self.login()
        values = self.registration()
        values["email"] = "invited@external.example"
        self.assertEqual(self.post("/admin/accounts/new", values).status_code, 302)
        with Session(self.engine) as db:
            target_id = db.scalar(select(UserAccount.id).where(UserAccount.email_normalized == values["email"]))
        previous = self.token_link("verify", target_id)
        for action in ("block", "unblock", "resend"):
            self.assertEqual(self.post(f"/admin/accounts/{target_id}", {"action": action}).status_code, 302)
        self.assertEqual(self.post(previous).status_code, 400)
        self.assertEqual(self.post(self.token_link("verify", target_id)).status_code, 302)
        self.assertEqual(self.post("/admin/settings", {"action": "unit", "name": "Synthetic organisation", "unit_type": "organization"}).status_code, 302)
        with Session(self.engine) as db:
            unit = db.scalar(select(OrganizationUnit).where(OrganizationUnit.name == "Synthetic organisation"))
            unit_id = unit.id
        self.post("/admin/settings", {"action": "default", "unit_id": str(unit_id)})
        values["organization_unit_id"] = str(unit_id)
        values["study_program_id"] = ""
        self.assertEqual(self.post("/profile", values).status_code, 302)
        self.post("/admin/settings", {"action": "sessions", "idle_minutes": "10", "session_hours": "2"})
        self.assertEqual(self.client.get("/admin/settings").status_code, 302)

    def test_smtp_tls_success_and_reclaimed_lease_with_bounded_failure(self):
        self.post("/register", self.registration())
        config = {**self.config, "account_mail": {"transport": "starttls", "host": "mail.invalid", "port": 587, "from_address": "test@example.edu", "username": "test", "password": "synthetic-smtp-secret"}}
        with patch("smtplib.SMTP") as smtp:
            self.assertEqual(send_mail(self.engine, config), 1)
            connection = smtp.return_value
            connection.starttls.assert_called_once()
            connection.login.assert_called_once_with("test", "synthetic-smtp-secret")
            connection.send_message.assert_called_once()
        with Session(self.engine) as db:
            job = db.scalar(select(AccountMail))
            job.status, job.attempts, job.lease_until, job.lease_token = "sending", 4, 1, "expired-test-lease"
            db.commit()
        with patch("smtplib.SMTP", side_effect=OSError("secret not logged")):
            self.assertEqual(send_mail(self.engine, config), 0)
        with Session(self.engine) as db:
            job = db.scalar(select(AccountMail))
            self.assertEqual((job.status, job.attempts), ("failed", 5))
            job.status, job.lease_until = "sending", 1
            db.commit()
        with patch("smtplib.SMTP") as smtp:
            self.assertEqual(send_mail(self.engine, config), 0)
            smtp.assert_not_called()
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(AccountMail.status)), "failed")

    def test_changed_domain_blocks_email_change_token(self):
        self.login()
        self.post("/email/change", {"email": "other@hs-pforzheim.de", "current_password": PASSWORD})
        link = self.token_link("email_change")
        self.post("/admin/settings", {"action": "domains", "domains": "other.example"})
        self.assertEqual(self.post(link).status_code, 409)
        with Session(self.engine) as db:
            self.assertEqual(db.get(UserAccount, self.admin_id).email_normalized, "test-1@hs-pforzheim.de")

    def test_malformed_csrf_rejected_and_production_cookie_flags(self):
        self.client.get("/login")
        self.assertEqual(self.client.post("/login", data={"csrf": "ungültig"}).status_code, 400)
        body = self.config_file.read_text().replace('mode = "homeoffice"', 'mode = "production"').replace('http://127.0.0.1:8766', 'https://makerlab.example.edu').replace('transport = "file"', 'transport = "disabled"')
        self.config_file.write_text(body)
        production = create_app(self.config_file)
        self.addCleanup(production.extensions["makerlab_engine"].dispose)
        response = production.test_client().get("/login", base_url="https://makerlab.example.edu")
        flags = response.headers["Set-Cookie"]
        for value in ("HttpOnly", "Secure", "SameSite=Lax"):
            self.assertIn(value, flags)

    def manual_account(self, **overrides):
        values = self.registration()
        values.update(creation_method="manual", initial_password=PASSWORD,
                      initial_password_confirmation=PASSWORD)
        values.update(overrides)
        return values

    def manual_user_id(self):
        with Session(self.engine) as db:
            return db.scalar(select(UserAccount.id).where(UserAccount.email_normalized == "new@hs-pforzheim.de"))

    def test_manual_creation_without_mail_forces_password_change_then_allows_profile(self):
        self.app.config["MAKERLAB_CONFIG"]["account_mail"]["transport"] = "disabled"
        admin_id = self.add_account("admin")
        self.login(admin_id)
        response = self.post("/admin/accounts/new", self.manual_account(activate="yes", role="system_admin", email_verified_at="forged"))
        self.assertEqual(response.status_code, 302)
        user_id = self.manual_user_id()
        with Session(self.engine) as db:
            user = db.get(UserAccount, user_id)
            self.assertEqual((user.role, user.status), ("participant", "active"))
            self.assertIsNone(user.email_verified_at)
            self.assertIsNotNone(user.admin_provisioned_at)
            self.assertTrue(user.must_change_password)
            self.assertTrue(check_password_hash(user.password_hash, PASSWORD))
            self.assertEqual(db.scalars(select(AccountToken)).all(), [])
            self.assertEqual(db.scalars(select(AccountMail)).all(), [])
            change = db.scalar(select(AuditEvent).where(AuditEvent.action == "account.created"))
            self.assertEqual(change.actor_account_id, admin_id)
            self.assertIn('"creation_method": "manual"', change.changes_json)
        second = self.app.test_client()
        response = self.login(user_id, second)
        self.assertEqual(response.location, "/password/first")
        self.assertIn("Choose your own password", second.get("/password/first").text)
        for path in ("/portal", "/profile", "/admin", "/admin/settings"):
            self.assertEqual(second.get(path).location, "/password/first")
        for path, values in (("/profile", self.registration()), ("/password/change", {"current_password": PASSWORD, "password": "try-to-bypass-password"})):
            self.assertEqual(self.post(path, values, second).location, "/password/first")
        changed = "replacement-synthetic-password"
        response = self.post("/password/first", {"current_password": PASSWORD, "password": changed, "password_confirmation": changed}, second)
        self.assertEqual(response.location, "/login")
        self.assertEqual(self.post("/login", {"email": "new@hs-pforzheim.de", "password": PASSWORD}, second).status_code, 400)
        self.assertEqual(self.post("/login", {"email": "new@hs-pforzheim.de", "password": changed}, second).location, "/portal")
        page = second.get("/portal")
        self.assertIn("Created by team", page.text)
        self.assertNotIn("Your email address has been verified", page.text)
        self.assertEqual(second.get("/profile").status_code, 200)
        self.assertEqual(second.get("/admin").status_code, 403)
        with Session(self.engine) as db:
            self.assertFalse(db.get(UserAccount, user_id).must_change_password)
            self.assertIsNone(db.get(UserAccount, user_id).email_verified_at)

    def test_manual_pending_can_be_approved_without_email_and_first_password_validated(self):
        self.app.config["MAKERLAB_CONFIG"]["account_mail"]["transport"] = "disabled"
        self.login()
        self.assertEqual(self.post("/admin/accounts/new", self.manual_account()).status_code, 302)
        user_id = self.manual_user_id()
        other = self.app.test_client()
        self.login(user_id, other)
        for values in (
            {"current_password": "wrong", "password": "replacement-test-password", "password_confirmation": "replacement-test-password"},
            {"current_password": PASSWORD, "password": PASSWORD, "password_confirmation": PASSWORD},
            {"current_password": PASSWORD, "password": "replacement-test-password", "password_confirmation": "mismatch"},
            {"current_password": PASSWORD, "password": "short", "password_confirmation": "short"},
        ):
            self.assertEqual(self.post("/password/first", values, other).status_code, 400)
        changed = "replacement-test-password"
        self.post("/password/first", {"current_password": PASSWORD, "password": changed, "password_confirmation": changed}, other)
        self.post("/login", {"email": "new@hs-pforzheim.de", "password": changed}, other)
        self.assertEqual(other.get("/profile").location, "/portal")
        staff_id = self.add_account("staff")
        self.login(staff_id)
        self.assertIn("Ready for approval", self.client.get(f"/admin/accounts/{user_id}").text)
        self.assertEqual(self.post(f"/admin/accounts/{user_id}", {"action": "approve"}).status_code, 302)
        self.assertEqual(other.get("/profile").status_code, 200)
        with Session(self.engine) as db:
            self.assertEqual(db.get(UserAccount, user_id).status, "active")
            self.assertIsNone(db.get(UserAccount, user_id).email_verified_at)

    def test_manual_password_validation_duplicates_and_no_secrets_in_responses_or_audit(self):
        self.login()
        for values in (self.manual_account(initial_password="short", initial_password_confirmation="short"),
                       self.manual_account(initial_password_confirmation="different")):
            response = self.post("/admin/accounts/new", values)
            self.assertEqual(response.status_code, 400)
            self.assertNotIn(f'value="{PASSWORD}"', response.text)
            self.assertIsNone(self.manual_user_id())
        self.assertEqual(self.post("/admin/accounts/new", self.manual_account()).status_code, 302)
        self.assertEqual(self.post("/admin/accounts/new", self.manual_account()).status_code, 409)
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(Person)).all()), 2)
            events = db.scalars(select(AuditEvent.changes_json)).all()
            self.assertNotIn(PASSWORD, str(events))

    def test_only_admins_can_create_without_mail_and_public_registration_cannot_forge_provisioning(self):
        staff_id = self.add_account("staff")
        self.login(staff_id)
        self.assertEqual(self.post("/admin/accounts/new", self.manual_account()).status_code, 403)
        self.post("/logout")
        self.assertEqual(self.post("/admin/accounts/new", self.manual_account()).status_code, 302)
        values = self.registration()
        values.update(admin_provisioned_at="forged", must_change_password="false", status="active")
        self.assertEqual(self.post("/register", values).status_code, 302)
        with Session(self.engine) as db:
            user = db.get(UserAccount, self.manual_user_id())
            self.assertIsNone(user.admin_provisioned_at)
            self.assertIsNone(user.email_verified_at)
            self.assertEqual(user.status, "pending")

    def test_disabled_email_invitation_rejected_but_manual_form_available(self):
        self.app.config["MAKERLAB_CONFIG"]["account_mail"]["transport"] = "disabled"
        self.login()
        page = self.client.get("/admin/accounts/new")
        self.assertIn("Create without email", page.text)
        self.assertIn("Initial password", page.text)
        values = self.registration()
        values["creation_method"] = "invite"
        response = self.post("/admin/accounts/new", values)
        self.assertEqual(response.status_code, 400)
        self.assertIn("Choose Create without email", response.text)
        self.assertIsNone(self.manual_user_id())

    def test_manual_account_creation_rolls_back_if_audit_fails(self):
        self.login()
        engine = self.app.extensions["makerlab_engine"]
        def fail_audit(_conn, _cursor, statement, _params, _context, _many):
            if statement.startswith("INSERT INTO audit_events"):
                raise OperationalError("audit unavailable", {}, Exception("test"))
        event.listen(engine, "before_cursor_execute", fail_audit)
        try:
            response = self.post("/admin/accounts/new", self.manual_account(activate="yes"))
            self.assertEqual(response.status_code, 503)
        finally:
            event.remove(engine, "before_cursor_execute", fail_audit)
        self.assertIsNone(self.manual_user_id())
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(Person)).all()), 1)

    def test_manual_provisioning_does_not_enable_email_password_reset(self):
        self.login()
        self.post("/admin/accounts/new", self.manual_account(activate="yes"))
        self.post("/logout")
        self.post("/password/forgot", {"email": "new@hs-pforzheim.de"})
        with Session(self.engine) as db:
            self.assertEqual(db.scalars(select(AccountToken)).all(), [])
            self.assertEqual(db.scalars(select(AccountMail)).all(), [])

    def filter_fixture(self):
        result = {"active_student": self.add_account(), "blocked_student": self.add_account(status="blocked"),
                  "other_student": self.add_account(), "employee": self.add_account(),
                  "external": self.add_account(status="pending")}
        with Session(self.engine) as db:
            faculty = OrganizationUnit(name="Other synthetic faculty", unit_type="faculty", is_active=False)
            organisation = OrganizationUnit(name="Synthetic partner organisation", unit_type="organization")
            db.add_all([faculty, organisation])
            db.flush()
            program = StudyProgram(faculty_id=faculty.id, name="Other synthetic programme", is_active=False)
            db.add(program)
            db.flush()
            for key, group in (("other_student", "student"), ("employee", "employee"), ("external", "external")):
                user = db.get(UserAccount, result[key])
                person = db.get(Person, user.person_id)
                person.person_group = group
                person.organization_unit_id = faculty.id if group == "student" else organisation.id
                person.study_program_id = program.id if group == "student" else None
            blocked = db.get(UserAccount, result["blocked_student"])
            db.get(Person, blocked.person_id).first_name = "SelectedBlocked"
            result.update(other_unit=faculty.id, other_program=program.id, organisation=organisation.id)
            db.commit()
        return result

    def listed_accounts(self, **filters):
        response = self.client.get("/admin", query_string=filters)
        self.assertEqual(response.status_code, 200)
        return set(map(int, re.findall(r'href="/admin/accounts/(\d+)(?:/training)?"', response.text)))

    def test_account_filters_combine_group_program_faculty_status_and_search(self):
        rows = self.filter_fixture()
        self.login()
        self.assertEqual(self.listed_accounts(person_group="employee"), {rows["employee"]})
        self.assertEqual(self.listed_accounts(person_group="external"), {rows["external"]})
        self.assertEqual(self.listed_accounts(person_group="student", organization_unit_id=self.unit_id,
            study_program_id=self.program_id, status="blocked", q="SelectedBlocked"), {rows["blocked_student"]})
        self.assertEqual(self.listed_accounts(person_group="student", organization_unit_id=self.unit_id,
            study_program_id=self.program_id, status="blocked", q="does-not-exist"), set())
        self.assertEqual(self.listed_accounts(organization_unit_id=rows["organisation"]), {rows["employee"], rows["external"]})
        self.assertEqual(self.listed_accounts(q="%_"), set())

    def test_account_status_filter_includes_blocked_unblocked_active_and_pending(self):
        rows = self.filter_fixture()
        self.login()
        all_ids = {self.admin_id, rows["active_student"], rows["blocked_student"], rows["other_student"], rows["employee"], rows["external"]}
        self.assertEqual(self.listed_accounts(), all_ids)
        self.assertEqual(self.listed_accounts(status="blocked"), {rows["blocked_student"]})
        self.assertEqual(self.listed_accounts(status="not_blocked"), all_ids - {rows["blocked_student"]})
        self.assertEqual(self.listed_accounts(status="pending"), {rows["external"]})
        self.assertEqual(self.listed_accounts(status="active"), all_ids - {rows["blocked_student"], rows["external"]})

    def test_study_filter_only_applies_to_students_and_inactive_assignments_remain_filterable(self):
        rows = self.filter_fixture()
        self.login()
        self.assertEqual(self.listed_accounts(person_group="employee", study_program_id=self.program_id), {rows["employee"]})
        self.assertEqual(self.listed_accounts(person_group="student", study_program_id=rows["other_program"]), {rows["other_student"]})
        self.assertEqual(self.listed_accounts(person_group="student", organization_unit_id=rows["other_unit"],
            study_program_id=rows["other_program"]), {rows["other_student"]})
        page = self.client.get("/admin", query_string={"person_group": "student", "organization_unit_id": rows["other_unit"], "study_program_id": rows["other_program"], "status": "active"})
        self.assertIn("Other synthetic faculty (inactive)", page.text)
        self.assertIn("Other synthetic programme (inactive)", page.text)
        self.assertRegex(page.text, r'<option value="student" selected>Student')
        self.assertRegex(page.text, rf'<option value="{rows["other_program"]}"[^>]* selected')
        self.assertIn('href="/admin">Reset filters', page.text)

    def test_account_filters_validate_ids_and_do_not_bypass_role_scope(self):
        rows = self.filter_fixture()
        self.login()
        for filters in ({"person_group": "admin"}, {"status": "banned"}, {"organization_unit_id": "0"},
                        {"organization_unit_id": "9999999999999999999999"}, {"organization_unit_id": "1 OR 1=1"},
                        {"person_group": "student", "study_program_id": "999999"},
                        {"person_group": "student", "organization_unit_id": self.unit_id, "study_program_id": rows["other_program"]}):
            with self.subTest(filters=filters):
                self.assertEqual(self.client.get("/admin", query_string=filters).status_code, 400)
        administrator = self.add_account("admin")
        staff = self.add_account("staff")
        self.login(administrator)
        self.assertNotIn(self.admin_id, self.listed_accounts(person_group="student", organization_unit_id=self.unit_id))
        self.login(staff)
        selected = self.listed_accounts(person_group="student", organization_unit_id=self.unit_id)
        self.assertEqual(selected, {rows["active_student"], rows["blocked_student"]})
        self.assertNotIn(administrator, selected)

    def test_account_filters_apply_before_the_hundred_row_limit(self):
        with Session(self.engine) as db:
            for index in range(105):
                person = Person(first_name="TargetAfterLimit" if index == 104 else "Bulk", last_name="Synthetic",
                                person_group="external", organization_unit_id=self.unit_id)
                db.add(person)
                db.flush()
                user = UserAccount(person_id=person.id, email_normalized=f"bulk-{index}@example.invalid",
                    password_hash=HASH, role="participant", status="blocked" if index == 104 else "active")
                db.add(user)
            db.commit()
            target_id = user.id
        self.login()
        self.assertEqual(self.listed_accounts(person_group="external", status="blocked"), {target_id})
        self.assertEqual(self.listed_accounts(q="TargetAfterLimit"), {target_id})

    def test_role_filter_is_independent_of_person_group(self):
        rows = self.filter_fixture()
        staff_student = self.add_account("staff")
        hiwi_student = self.add_account("hiwi")
        self.login()
        self.assertEqual(self.listed_accounts(role="staff", person_group="student"), {staff_student})
        self.assertEqual(self.listed_accounts(role="hiwi", person_group="student"), {hiwi_student})
        self.assertEqual(self.listed_accounts(role="participant", person_group="employee"), {rows["employee"]})
        self.assertEqual(self.listed_accounts(role="hiwi", status="blocked"), set())
        self.assertEqual(self.client.get("/admin?role=unknown").status_code, 400)
        self.login(staff_student)
        self.assertEqual(self.listed_accounts(role="hiwi"), set())
        self.assertEqual(self.listed_accounts(role="system_admin"), set())

    def test_role_change_updates_view_and_filters_without_changing_student_profile(self):
        participant = self.add_account()
        self.login()
        for role, label in (("staff", "Staff"), ("hiwi", "Hiwi – Student assistant"), ("participant", "Participant")):
            self.assertEqual(self.post(f"/admin/accounts/{participant}", {"action": "role", "role": role}).status_code, 302)
            page = self.client.get(f"/admin/accounts/{participant}")
            self.assertIn(f"Role saved: {label}.", page.text)
            self.assertRegex(page.text, rf'<option value="{role}" selected>')
            self.assertIn(participant, self.listed_accounts(role=role, person_group="student", study_program_id=self.program_id))
            other_role = "staff" if role != "staff" else "participant"
            self.assertNotIn(participant, self.listed_accounts(role=other_role))
            with Session(self.engine) as db:
                user = db.get(UserAccount, participant)
                person = db.get(Person, user.person_id)
                self.assertEqual((user.role, person.person_group, person.study_program_id), (role, "student", self.program_id))

    def test_hiwi_can_read_participants_but_cannot_change_or_approve_accounts(self):
        hiwi = self.add_account("hiwi")
        pending = self.add_account(status="pending")
        participant = self.add_account()
        staff = self.add_account("staff")
        admin = self.add_account("admin")
        self.login(hiwi)
        self.assertEqual(self.listed_accounts(), {pending, participant})
        page = self.client.get(f"/admin/accounts/{pending}")
        self.assertEqual(page.status_code, 200)
        self.assertNotIn("Approve account</button>", page.text)
        self.assertNotIn("Save profile</button>", page.text)
        self.assertNotIn("Save role</button>", page.text)
        for account_id in (hiwi, staff, admin, self.admin_id):
            self.assertEqual(self.client.get(f"/admin/accounts/{account_id}").status_code, 403)
        for action in ("approve", "profile", "role", "block", "unblock", "delete", "resend"):
            self.assertEqual(self.post(f"/admin/accounts/{pending}", {"action": action, "role": "admin", "confirm": "DELETE"}).status_code, 403)
        self.assertEqual(self.client.get("/admin/settings").status_code, 403)
        self.assertEqual(self.client.get("/admin/accounts/new").status_code, 403)
        self.assertEqual(self.post("/admin/accounts/new", self.manual_account()).status_code, 403)
        with Session(self.engine) as db:
            self.assertEqual((db.get(UserAccount, pending).status, db.get(UserAccount, pending).role), ("pending", "participant"))

    def test_account_list_approval_preserves_filter_and_existing_checks(self):
        ready = self.add_account(status="pending")
        incomplete = self.add_account(status="pending", verified=False)
        active = self.add_account()
        self.login()
        page = self.client.get('/admin?status=pending')
        self.assertIn(f'/admin/accounts/{ready}?', page.text)
        self.assertNotIn(f'/admin/accounts/{incomplete}?', page.text)
        self.assertNotIn(f'/admin/accounts/{active}?', page.text)
        response = self.post(f'/admin/accounts/{ready}?return_to=list&status=pending', {'action': 'approve'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, '/admin?status=pending')
        self.assertNotIn(f'/admin/accounts/{ready}?', self.client.get('/admin').text)
        with Session(self.engine) as db:
            self.assertEqual(db.get(UserAccount, ready).status, 'active')
            self.assertTrue(db.scalar(select(AuditEvent).where(
                AuditEvent.action == 'account.approved', AuditEvent.target_account_id == ready)))
        self.assertEqual(self.post(f'/admin/accounts/{ready}?return_to=list', {'action': 'approve'}).status_code, 409)
        self.assertEqual(self.post(f'/admin/accounts/{incomplete}?return_to=list', {'action': 'approve'}).status_code, 409)
        unapproved = self.add_account(status='pending')
        self.assertEqual(self.client.post(f'/admin/accounts/{unapproved}?return_to=list',
                                         data={'action': 'approve', 'csrf': 'invalid'}).status_code, 400)
        staff = self.add_account('staff')
        protected = self.add_account('system_admin', status='pending')
        self.login(staff)
        self.assertEqual(self.post(f'/admin/accounts/{protected}?return_to=list', {'action': 'approve'}).status_code, 403)

    def test_hiwi_retains_own_profile_access_and_staff_retains_approval_rights(self):
        hiwi = self.add_account("hiwi")
        participant = self.add_account(status="pending")
        self.login(hiwi)
        values = self.registration()
        values["phone"] = "+00 12345 synthetic"
        self.assertEqual(self.post("/profile", values).status_code, 302)
        with Session(self.engine) as db:
            self.assertEqual(db.get(Person, db.get(UserAccount, hiwi).person_id).phone, values["phone"])
        staff = self.add_account("staff")
        self.login(staff)
        self.assertEqual(self.post(f"/admin/accounts/{participant}", {"action": "approve"}).status_code, 302)

    def test_saving_same_role_does_not_invalidate_sessions(self):
        participant = self.add_account()
        other = self.app.test_client()
        self.login(participant, other)
        self.login()
        self.post(f"/admin/accounts/{participant}", {"action": "role", "role": "participant"})
        self.assertEqual(other.get("/profile").status_code, 200)


class UpgradeTest(unittest.TestCase):
    def populated_0003(self, directory):
        engine = make_engine({"data_dir": directory})
        config = migration_config()
        with engine.begin() as conn:
            config.attributes["connection"] = conn
            command.upgrade(config, "0003")
        with Session(engine) as db:
            person = Person(first_name="Synthetic", last_name="Migration", person_group="student")
            db.add(person)
            db.flush()
            # Use the actual historical columns, not today's expanded ORM model.
            db.execute(text("INSERT INTO user_accounts(person_id,email_normalized,password_hash,role,status,admin_provisioned_at,must_change_password) VALUES(:person,'synthetic@example.invalid',:hash,'participant','active',:time,1)"),
                       {"person": person.id, "hash": HASH, "time": utc_now()})
            user_id = db.scalar(text("SELECT id FROM user_accounts WHERE person_id=:person"), {"person":person.id})
            db.execute(text("INSERT INTO audit_events(actor_account_id,target_account_id,action,created_at,result) VALUES(:id,:id,'account.created',:time,'success')"),
                       {"id": user_id, "time": utc_now()})
            db.add(AccountSession(account_id=user_id, session_digest="synthetic-session-digest", context="portal", created_at=1, last_seen_at=1, expires_at=9999999999))
            token = AccountToken(account_id=user_id, purpose="verify", nonce="synthetic-token-nonce", token_digest="synthetic-token-digest", expires_at=9999999999)
            db.add(token)
            db.flush()
            db.add(AccountMail(token_id=token.id))
            db.commit()
        return engine

    def test_0003_upgrade_preserves_accounts_and_all_referencing_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = self.populated_0003(directory)
            tables = ("people", "user_accounts", "audit_events", "sessions", "account_tokens", "account_mail")
            columns = {"audit_events": "id,actor_account_id,action,target_account_id,created_at,result,changes_json,request_id",
                       "user_accounts": "id,person_id,email_normalized,password_hash,role,status,email_verified_at,admin_provisioned_at,must_change_password"}
            try:
                with engine.connect() as conn:
                    before = {name: conn.execute(text(f"SELECT {columns.get(name, '*')} FROM {name} ORDER BY id")).all() for name in tables}
                migrate(engine)
                migrate(engine)
                with engine.connect() as conn:
                    after = {name: conn.execute(text(f"SELECT {columns.get(name, '*')} FROM {name} ORDER BY id")).all() for name in tables}
                    self.assertEqual(after, before)
                    self.assertEqual(conn.exec_driver_sql("PRAGMA foreign_keys").scalar(), 1)
                    self.assertEqual(conn.exec_driver_sql("PRAGMA foreign_key_check").all(), [])
                with engine.begin() as conn:
                    conn.execute(text("UPDATE user_accounts SET role='hiwi' WHERE id=1"))
                with self.assertRaises(IntegrityError), engine.begin() as conn:
                    conn.execute(text("UPDATE user_accounts SET status='invalid' WHERE id=1"))
                with self.assertRaises(IntegrityError), engine.begin() as conn:
                    conn.execute(text("UPDATE user_accounts SET role='invalid' WHERE id=1"))
                with self.assertRaises(IntegrityError), engine.begin() as conn:
                    conn.execute(text("UPDATE user_accounts SET person_id=999 WHERE id=1"))
                with self.assertRaises(IntegrityError), engine.begin() as conn:
                    conn.execute(text("INSERT INTO user_accounts (person_id,email_normalized,password_hash,role,status) VALUES (1,'other@example.invalid',:hash,'participant','pending')"), {"hash": HASH})
                with engine.begin() as conn:
                    conn.exec_driver_sql("INSERT INTO people (id,first_name,last_name,person_group) VALUES (2,'Synthetic','Other','external')")
                with self.assertRaises(IntegrityError), engine.begin() as conn:
                    conn.execute(text("INSERT INTO user_accounts (person_id,email_normalized,password_hash,role,status) VALUES (2,'synthetic@example.invalid',:hash,'participant','pending')"), {"hash": HASH})
            finally:
                engine.dispose()

    def test_failed_table_rebuild_rolls_back_and_restores_foreign_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = self.populated_0003(directory)
            def interrupt_rebuild(_conn, _cursor, statement, _params, _context, _many):
                if "ALTER TABLE" in statement.upper() and "RENAME TO user_accounts" in statement:
                    raise OperationalError("synthetic migration interruption", {}, Exception("test"))
            try:
                event.listen(engine, "before_cursor_execute", interrupt_rebuild)
                with self.assertRaises(OperationalError):
                    migrate(engine)
                event.remove(engine, "before_cursor_execute", interrupt_rebuild)
                with engine.connect() as conn:
                    self.assertEqual(conn.exec_driver_sql("PRAGMA foreign_keys").scalar(), 1)
                    self.assertEqual(conn.exec_driver_sql("SELECT version_num FROM alembic_version").scalar(), "0003")
                    self.assertEqual(conn.exec_driver_sql("SELECT password_hash FROM user_accounts").scalar(), HASH)
                    self.assertEqual(conn.exec_driver_sql("SELECT actor_account_id FROM audit_events").scalar(), 1)
                    self.assertEqual(conn.exec_driver_sql("SELECT account_id FROM account_tokens").scalar(), 1)
                migrate(engine)
            finally:
                engine.dispose()

    def test_migration_foreign_key_check_rejects_bad_references_before_commit(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = self.populated_0003(directory)
            def broken_upgrade(config, _target):
                conn = config.attributes["connection"]
                conn.exec_driver_sql("CREATE TABLE should_rollback (id INTEGER PRIMARY KEY)")
                conn.exec_driver_sql("INSERT INTO audit_events (actor_account_id, action, created_at, result) VALUES (999,'synthetic','test','failure')")
            try:
                with patch("makerlab_pass.database.command.upgrade", side_effect=broken_upgrade), self.assertRaises(ValueError):
                    migrate(engine)
                with engine.connect() as conn:
                    self.assertEqual(conn.exec_driver_sql("PRAGMA foreign_keys").scalar(), 1)
                    self.assertEqual(conn.exec_driver_sql("SELECT count(*) FROM audit_events").scalar(), 1)
                    self.assertIsNone(conn.exec_driver_sql("SELECT name FROM sqlite_master WHERE name='should_rollback'").scalar())
            finally:
                engine.dispose()

    def test_0002_upgrade_keeps_pending_invitation_unverified_and_does_not_force_old_passwords(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = make_engine({"data_dir": directory})
            try:
                config = migration_config()
                with engine.begin() as conn:
                    config.attributes["connection"] = conn
                    command.upgrade(config, "0002")
                    conn.execute(text("INSERT INTO people (id, first_name, last_name, person_group) VALUES (1,'Synthetic','Pending','student')"))
                    conn.execute(text("INSERT INTO user_accounts (id,person_id,email_normalized,password_hash,role,status) VALUES (1,1,'pending@example.edu',:hash,'participant','pending')"), {"hash": HASH})
                migrate(engine)
                migrate(engine)
                with Session(engine) as db:
                    user = db.get(UserAccount, 1)
                    self.assertEqual(user.status, "pending")
                    self.assertEqual(user.password_hash, HASH)
                    self.assertIsNone(user.email_verified_at)
                    self.assertIsNone(user.admin_provisioned_at)
                    self.assertFalse(user.must_change_password)
            finally:
                engine.dispose()

    def test_populated_0001_upgrade_preserves_account_hash_and_audit(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = make_engine({"data_dir": directory})
            try:
                config = migration_config()
                with engine.begin() as conn:
                    config.attributes["connection"] = conn
                    command.upgrade(config, "0001")
                    conn.execute(text("INSERT INTO people VALUES (1,'Synthetic','Bootstrap','employee')"))
                    conn.execute(text("INSERT INTO user_accounts VALUES (1,1,'bootstrap@example.edu',:hash,'system_admin','active')"), {"hash": HASH})
                    conn.execute(text("INSERT INTO audit_events VALUES (1,1,'account.created',1,'2026-12-01T00:00:00Z','success')"))
                migrate(engine)
                migrate(engine)
                with Session(engine) as db:
                    self.assertEqual(db.get(UserAccount, 1).password_hash, HASH)
                    self.assertIsNotNone(db.get(UserAccount, 1).email_verified_at)
                    self.assertEqual(db.get(AuditEvent, 1).action, "account.created")
                    self.assertEqual(db.get(Person, 1).last_name, "Bootstrap")
            finally:
                engine.dispose()

"""Permission changes must affect real actions and active sessions, not only UI."""
import json
import unittest

from sqlalchemy import event, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from makerlab_pass import create_app
from makerlab_pass.models import AuditEvent, Person, SystemSetting, UserAccount
from makerlab_pass.permissions import (PERMISSIONS, POLICY_KEY, ROLES, allowed,
                                      default_policy, load_policy, locked)
import test_accounts as account_fixtures

MATRIX = "/admin/settings/permissions"


class PermissionsTest(unittest.TestCase):
    setUp = account_fixtures.AccountsTest.setUp
    add_account = account_fixtures.AccountsTest.add_account
    post = account_fixtures.AccountsTest.post
    login = account_fixtures.AccountsTest.login
    registration = account_fixtures.AccountsTest.registration
    manual_account = account_fixtures.AccountsTest.manual_account
    listed_accounts = account_fixtures.AccountsTest.listed_accounts

    def matrix_form(self, changes=()):
        with Session(self.engine) as db:
            revision, policy = load_policy(db)
        for role, permission, value in changes:
            policy[role][permission] = value
        form = {"revision": str(revision)}
        for role in ROLES:
            for permission in PERMISSIONS:
                if policy[role][permission.key] and not locked(permission, role):
                    form[f"permission.{role}.{permission.key}"] = "1"
        return form

    def save(self, *changes):
        return self.post(MATRIX, self.matrix_form(changes))

    def test_matrix_has_role_columns_and_only_system_admin_can_read_or_write(self):
        self.login()
        page = self.client.get(MATRIX)
        self.assertEqual(page.status_code, 200)
        self.assertIn("Permissions matrix", page.text)
        self.assertIn("Change defaults for new training versions", page.text)
        self.assertNotIn("Training actions are not available yet", page.text)
        for role in ROLES:
            self.assertIn(f'data-role="{role}"', page.text)
        self.assertEqual(self.save().status_code, 302)
        with Session(self.engine) as db:
            self.assertEqual(load_policy(db), (0, default_policy()))
        for role in ("participant", "hiwi", "staff", "admin"):
            self.login(self.add_account(role))
            self.assertEqual(self.client.get(MATRIX).status_code, 403)
            self.assertEqual(self.post(MATRIX, {"revision": "0"}).status_code, 403)

    def test_participant_approval_granted_and_revoked_in_existing_session(self):
        participant = self.add_account("participant")
        pending = self.add_account(status="pending")
        other = self.app.test_client()
        self.login(participant, other)
        self.assertEqual(self.post(f"/admin/accounts/{pending}", {"action": "approve"}, other).status_code, 403)
        self.login()
        self.assertEqual(self.save(("participant", "accounts.read_participants", True), ("participant", "accounts.approve", True), ("participant", "training.assign", True)).status_code, 302)
        page = other.get(f"/admin/accounts/{pending}")
        self.assertIn("Approve account</button>", page.text)
        self.assertEqual(self.post(f"/admin/accounts/{pending}", {"action": "approve"}, other).status_code, 302)
        with Session(self.engine) as db:
            revision, policy = load_policy(db)
            self.assertEqual(revision, 1)
            self.assertTrue(allowed(policy, "participant", "training.assign"))
            self.assertEqual(db.get(UserAccount, pending).status, "active")
            self.assertEqual(db.get(UserAccount, participant).role, "participant")
            changes = db.scalar(select(AuditEvent.changes_json).where(AuditEvent.action == "permissions.changed"))
            self.assertIn('"permission": "accounts.approve"', changes)
        self.assertEqual(self.save(("participant", "accounts.approve", False)).status_code, 302)
        pending2 = self.add_account(status="pending")
        self.assertEqual(other.get(f"/admin/accounts/{pending2}").status_code, 200)
        self.assertNotIn("Approve account</button>", other.get(f"/admin/accounts/{pending2}").text)
        self.assertEqual(self.post(f"/admin/accounts/{pending2}", {"action": "approve"}, other).status_code, 403)

    def test_individual_admin_actions_can_be_revoked_without_removing_read_access(self):
        admin = self.add_account("admin")
        participant = self.add_account()
        other = self.app.test_client()
        self.login(admin, other)
        self.login()
        changes = [("admin", permission, False) for permission in (
            "accounts.create", "accounts.edit", "accounts.block", "accounts.delete", "accounts.resend", "settings.domains", "mail.status", "mail.retry", "notifications.training", "certificates.configure", "activities.manage", "training.defaults")]
        self.assertEqual(self.save(*changes).status_code, 302)
        self.assertEqual(other.get("/admin").status_code, 200)
        self.assertEqual(other.get("/admin/accounts/new").status_code, 403)
        self.assertEqual(other.get("/admin/settings").status_code, 403)
        page = other.get(f"/admin/accounts/{participant}")
        self.assertNotIn("Save profile</button>", page.text)
        for action in ("profile", "block", "unblock", "delete", "resend", "role"):
            self.assertEqual(self.post(f"/admin/accounts/{participant}", {"action": action, "confirm": "DELETE"}, other).status_code, 403)
        with Session(self.engine) as db:
            self.assertEqual(db.get(UserAccount, participant).status, "active")

    def test_grant_creation_to_participant_keeps_account_role_and_scope_restrictions(self):
        participant = self.add_account("participant")
        other = self.app.test_client()
        self.login(participant, other)
        self.login()
        self.assertEqual(self.save(("participant", "accounts.read_participants", True), ("participant", "accounts.create", True)).status_code, 302)
        self.assertEqual(other.get("/admin/accounts/new").status_code, 200)
        self.assertNotIn('name="activate"', other.get("/admin/accounts/new").text)
        self.assertEqual(self.post("/admin/accounts/new", self.manual_account(activate="yes", role="system_admin"), other).status_code, 403)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(UserAccount).where(UserAccount.email_normalized == "new@hs-pforzheim.de")))
        self.assertEqual(self.post("/admin/accounts/new", self.manual_account(role="system_admin"), other).status_code, 302)
        with Session(self.engine) as db:
            user = db.scalar(select(UserAccount).where(UserAccount.email_normalized == "new@hs-pforzheim.de"))
            self.assertEqual(user.role, "participant")
            self.assertEqual(user.status, "pending")
        self.assertEqual(other.get(f"/admin/accounts/{self.admin_id}").status_code, 403)

    def test_team_read_scope_is_separate_and_protected_accounts_stay_protected(self):
        hiwi = self.add_account("hiwi")
        staff = self.add_account("staff")
        other = self.app.test_client()
        self.login(hiwi, other)
        self.login()
        self.assertEqual(other.get(f"/admin/accounts/{staff}").status_code, 403)
        self.assertEqual(self.save(("hiwi", "accounts.read_team", True)).status_code, 302)
        self.assertEqual(other.get(f"/admin/accounts/{staff}").status_code, 200)
        self.assertEqual(other.get(f"/admin/accounts/{self.admin_id}").status_code, 403)
        self.assertEqual(other.get(MATRIX).status_code, 403)
        self.assertEqual(self.post(f"/admin/accounts/{staff}", {"action": "role", "role": "system_admin"}, other).status_code, 403)

    def test_protected_unknown_and_inconsistent_cells_rejected_atomically(self):
        self.login()
        for field in ("permission.hiwi.roles.assign", "permission.admin.permissions.manage",
                      "permission.system_admin.accounts.approve", "permission.hiwi.unknown", "permission.unknown.accounts.approve"):
            form = self.matrix_form()
            form[field] = "1"
            self.assertEqual(self.post(MATRIX, form).status_code, 400)
        form = self.matrix_form((("staff", "accounts.read_participants", False), ("staff", "accounts.approve", True)))
        self.assertEqual(self.post(MATRIX, form).status_code, 400)
        with Session(self.engine) as db:
            self.assertEqual(load_policy(db), (0, default_policy()))

    def test_stale_matrix_cannot_overwrite_a_newer_change(self):
        self.login()
        stale = self.matrix_form()
        self.assertEqual(self.save(("hiwi", "settings.domains", True)).status_code, 302)
        self.assertEqual(self.post(MATRIX, stale).status_code, 409)
        with Session(self.engine) as db:
            revision, policy = load_policy(db)
            self.assertEqual(revision, 1)
            self.assertTrue(policy["hiwi"]["settings.domains"])

    def test_matrix_requires_csrf_and_valid_single_revision(self):
        self.login()
        form = self.matrix_form((("hiwi", "settings.domains", True),))
        self.assertEqual(self.client.post(MATRIX, data=form).status_code, 400)
        form["revision"] = "invalid"
        self.assertEqual(self.post(MATRIX, form).status_code, 400)
        form = self.matrix_form()
        form["permission.hiwi.settings.domains"] = ["1", "1"]
        self.assertEqual(self.post(MATRIX, form).status_code, 400)
        with Session(self.engine) as db:
            self.assertEqual(load_policy(db), (0, default_policy()))

    def test_audit_failure_rolls_back_permission_changes(self):
        self.login()
        engine = self.app.extensions["makerlab_engine"]
        def fail_audit(_conn, _cursor, statement, _params, _context, _many):
            if statement.startswith("INSERT INTO audit_events"):
                raise OperationalError("audit unavailable", {}, Exception("synthetic"))
        event.listen(engine, "before_cursor_execute", fail_audit)
        try:
            self.assertEqual(self.save(("hiwi", "settings.domains", True)).status_code, 503)
        finally:
            event.remove(engine, "before_cursor_execute", fail_audit)
        with Session(self.engine) as db:
            self.assertEqual(load_policy(db), (0, default_policy()))

    def test_persistence_other_app_and_missing_permissions_fail_closed(self):
        self.login()
        self.save(("participant", "accounts.read_participants", True), ("participant", "accounts.approve", True))
        participant = self.add_account("participant")
        pending = self.add_account(status="pending")
        other_app = create_app(self.config_file)
        self.addCleanup(other_app.extensions["makerlab_engine"].dispose)
        other = other_app.test_client()
        self.login(participant, other)
        self.assertIn("Approve account</button>", other.get(f"/admin/accounts/{pending}").text)
        with Session(self.engine) as db:
            row = db.scalar(select(SystemSetting).where(SystemSetting.key == POLICY_KEY))
            stored = json.loads(row.value_json)
            stored["roles"]["participant"].pop("accounts.approve")
            stored["roles"]["participant"]["permissions.manage"] = True
            stored["roles"]["system_admin"]["permissions.manage"] = False
            row.value_json = json.dumps(stored)
            db.commit()
        self.assertNotIn("Approve account</button>", other.get(f"/admin/accounts/{pending}").text)
        self.assertEqual(other.get(MATRIX).status_code, 403)
        self.assertEqual(self.client.get(MATRIX).status_code, 200)

    def test_delegated_domain_permission_only_exposes_its_settings(self):
        hiwi = self.add_account("hiwi")
        self.login()
        self.save(("hiwi", "settings.domains", True))
        other = self.app.test_client()
        self.login(hiwi, other)
        page = other.get("/admin/settings")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Allowed registration domains", page.text)
        self.assertNotIn("Account email</h2>", page.text)
        self.assertNotIn("Session limits</h2>", page.text)
        self.assertEqual(self.post("/admin/settings", {"action": "domains", "domains": "example.edu"}, other).status_code, 302)
        self.assertEqual(self.post("/admin/settings", {"action": "sessions", "idle_minutes": "1", "session_hours": "1"}, other).status_code, 403)

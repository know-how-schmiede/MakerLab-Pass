"""Versioned role permissions shared by server checks and the settings matrix."""
from dataclasses import dataclass
import json

from sqlalchemy import select

from .models import SystemSetting

ROLES = ("participant", "hiwi", "staff", "admin", "system_admin")
ROLE_LABELS = {"participant": "Participant", "hiwi": "Hiwi – Student assistant",
               "staff": "Staff", "admin": "Admin", "system_admin": "System admin"}
TEAM = ("hiwi", "staff", "admin", "system_admin")
STAFF = ("staff", "admin", "system_admin")
ADMINS = ("admin", "system_admin")
POLICY_KEY = "role_permissions"
# Mandatory privacy boundary, including previously saved permissive matrices.
HIWI_READ = {'chat.contact', 'chat.start_participant', 'training.view_participants'}
HIWI_DENIED = {'accounts.create', 'accounts.edit', 'accounts.reset_password', 'accounts.approve',
    'accounts.block', 'accounts.delete', 'accounts.resend', 'mail.status', 'mail.retry',
    'certificates.review', 'certificates.delete', 'expiry.view', 'nfc.manage', 'nfc.delete',
    'terminal.login', 'attendance.view', 'attendance.correct', 'training.assign',
    'training.confirm_practice', 'training.confirm_staff', 'training.record_in_person', 'training.revoke'}


@dataclass(frozen=True)
class Permission:
    key: str
    label: str
    defaults: tuple = ()
    fixed: str = ""  # 'all' for personal access, 'system' for protected operations
    prepared: bool = False
    requires: tuple = ()


PERMISSIONS = (
    Permission("backups.manage", "Export and import full database backups", fixed="system"),
    Permission("logs.configure", "Configure activity logs and retention", fixed="system"),
    Permission("logs.read", "Download activity logs", fixed="system"),
    Permission("profile.own", "Manage own profile and password", fixed="all"),
    Permission("accounts.read_participants", "Search and view participant accounts", TEAM),
    Permission("accounts.read_team", "Search and view team accounts", ADMINS, requires=("accounts.read_participants",)),
    Permission("accounts.create", "Create accounts / invite participants", ADMINS, requires=("accounts.read_participants",)),
    Permission("accounts.edit", "Edit other profiles", ADMINS, requires=("accounts.read_participants",)),
    Permission("accounts.reset_password", "Reset other accounts' passwords", ADMINS, requires=("accounts.read_participants",)),
    Permission("accounts.approve", "Approve accounts", STAFF, requires=("accounts.read_participants",)),
    Permission("accounts.block", "Block / unblock accounts", ADMINS, requires=("accounts.read_participants",)),
    Permission("accounts.delete", "Delete accounts", ADMINS, requires=("accounts.read_participants",)),
    Permission("accounts.resend", "Resend invitations / confirmation emails", ADMINS, requires=("accounts.read_participants",)),
    Permission("settings.domains", "Change allowed registration domains", ADMINS),
    Permission("mail.status", "View account email queue status", ADMINS),
    Permission("mail.configure", "Configure SMTP and send test emails", fixed="system"),
    Permission("mail.retry", "Retry failed emails", ADMINS, requires=("mail.status",)),
    Permission("notifications.global", "Manage global expiry reminders", fixed="system"),
    Permission("notifications.training", "Manage reminder overrides per training", ADMINS),
    Permission("certificates.own", "Upload and delete own external certificates", fixed="all"),
    Permission("certificates.review", "View and review external certificates", STAFF, requires=("accounts.read_participants",)),
    Permission("certificates.delete", "Delete other participants' certificates", ADMINS, requires=("certificates.review",)),
    Permission("certificates.configure", "Allow external certificates and set practice requirements", ADMINS),
    Permission("activities.manage", "Manage activity requirements and usage modes", ADMINS),
    Permission("expiry.view", "View participant expiry overview", STAFF, requires=("accounts.read_participants",)),
    Permission("nfc.manage", "Assign, block and transfer NFC cards", ADMINS, requires=("accounts.read_participants",)),
    Permission("nfc.delete", "Delete NFC card assignments", ADMINS, requires=("nfc.manage",)),
    Permission("stations.manage", "Manage stations and client certificates", fixed="system"),
    Permission("terminal.login", "Sign in to the restricted staff terminal", STAFF, requires=("accounts.read_participants",)),
    Permission("attendance.own", "View own attendance records", fixed="all"),
    Permission("attendance.view", "View participant attendance and occupancy", STAFF, requires=("accounts.read_participants",)),
    Permission("attendance.correct", "Correct attendance with a reason", ADMINS, requires=("attendance.view",)),
    Permission("chat.use", "Use own conversations and read receipts", fixed="all"),
    Permission("chat.contact", "Read and reply in the shared MakerLab team inbox", STAFF, requires=("accounts.read_participants",)),
    Permission("chat.start_participant", "Start team chats with users", STAFF, requires=("chat.contact",)),
    Permission("chat.delete_team", "Permanently delete shared chat histories", ADMINS, requires=("chat.contact",)),
    Permission("chat.settings", "Manage chat email notifications", fixed="system"),
    Permission("roles.assign", "Assign account roles", fixed="system"),
    Permission("accounts.protected", "Manage protected system-admin accounts", fixed="system"),
    Permission("settings.system", "Manage session limits and organisation lists", fixed="system"),
    Permission("permissions.manage", "Manage this permissions matrix", fixed="system"),
    Permission("training.own", "Complete assigned training and view own records", fixed="all"),
    Permission("training.assign", "Assign / unlock training for participants", STAFF, requires=("accounts.read_participants",)),
    Permission("training.confirm_practice", "Confirm practical training", STAFF, requires=("accounts.read_participants",)),
    Permission("appointments.manage", "Create, edit and cancel personal instruction appointments", STAFF),
    Permission("appointments.view", "View appointment participants", STAFF, requires=("accounts.read_participants",)),
    Permission("training.self_practice_test", "Test own personal instruction as system admin", fixed="system"),
    Permission("training.confirm_staff", "Confirm training completion as team", STAFF, requires=("accounts.read_participants",)),
    Permission("training.record_in_person", "Record completed in-person training", STAFF, requires=("accounts.read_participants",)),
    Permission("training.view_participants", "View participant training progress and records", STAFF, requires=("accounts.read_participants",)),
    Permission("training.revoke", "Revoke training records", ADMINS, requires=("accounts.read_participants",)),
    Permission("training.manage", "Create, publish and archive training modules", ADMINS),
    Permission("training.defaults", "Change defaults for new training versions", ADMINS),
)
BY_KEY = {permission.key: permission for permission in PERMISSIONS}


def locked(permission, role):
    return role == "system_admin" or bool(permission.fixed) or (role == 'hiwi' and permission.key in HIWI_READ | HIWI_DENIED)


def fixed_value(permission, role):
    return role == "system_admin" or permission.fixed == "all" or (role == 'hiwi' and permission.key in HIWI_READ)


def default_policy():
    return {role: {p.key: fixed_value(p, role) if locked(p, role) else role in p.defaults
                   for p in PERMISSIONS} for role in ROLES}


def load_policy(db):
    row = db.scalar(select(SystemSetting).where(SystemSetting.key == POLICY_KEY))
    if row is None:
        return 0, default_policy()
    stored = json.loads(row.value_json)
    if (not isinstance(stored, dict) or type(stored.get("revision")) is not int
            or stored["revision"] < 1 or not isinstance(stored.get("roles"), dict)):
        raise ValueError("Invalid permissions configuration")
    policy = {}
    for role in ROLES:
        values = stored["roles"].get(role, {})
        if not isinstance(values, dict):
            raise ValueError("Invalid permissions configuration")
        policy[role] = {}
        for p in PERMISSIONS:
            # Missing future permissions fail closed for an already saved policy.
            value = values.get(p.key, False)
            if type(value) is not bool:
                raise ValueError("Invalid permissions configuration")
            policy[role][p.key] = fixed_value(p, role) if locked(p, role) else value
    return stored["revision"], policy


def allowed(policy, role, key):
    return role in ROLES and key in BY_KEY and policy[role].get(key) is True


def parse_matrix(form):
    policy = default_policy()
    accepted = {"csrf", "revision"}
    for role in ROLES:
        for p in PERMISSIONS:
            name = f"permission.{role}.{p.key}"
            accepted.add(name)
            if name in form:
                if locked(p, role):
                    raise ValueError("Protected permissions cannot be changed.")
                if form.getlist(name) != ["1"]:
                    raise ValueError("Invalid permission value.")
            if not locked(p, role):
                policy[role][p.key] = name in form
    if set(form) - accepted:
        raise ValueError("Unknown permission or role.")
    for role in ROLES:
        for p in PERMISSIONS:
            # Fixed Hiwi read tools still check each target's account scope.
            # Allow the admin to narrow that scope without forcing it back on.
            if role == 'hiwi' and p.key in HIWI_READ:
                continue
            if policy[role][p.key]:
                for prerequisite in p.requires:
                    if not policy[role][prerequisite]:
                        raise ValueError(f"{ROLE_LABELS[role]}: {p.label} requires {BY_KEY[prerequisite].label}.")
    return policy

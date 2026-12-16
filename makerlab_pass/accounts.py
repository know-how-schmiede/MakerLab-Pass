"""Portal-only account workflows. All mutations and audits share a transaction."""
from datetime import date
from functools import wraps
import hashlib
import hmac
import json
import re
import secrets
import time
from urllib.parse import urlsplit

from flask import (Blueprint, abort, current_app, flash, g, redirect, render_template,
                   request, session as cookie, url_for)
from sqlalchemy import delete, or_, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from werkzeug.exceptions import RequestEntityTooLarge
from werkzeug.security import check_password_hash, generate_password_hash

from .models import (AccountMail, AccountSession, AccountToken, AllowedEmailDomain,
                     AuditEvent, AuthLimit, OrganizationUnit, Person, StudyProgram,
                     SystemSetting, UserAccount, utc_now)
from version import __version__
from .i18n import gettext as _
from .permissions import (PERMISSIONS, POLICY_KEY, ROLE_LABELS, ROLES, allowed as permission_allowed,
                          load_policy, locked, parse_matrix)

bp = Blueprint("accounts", __name__)
GENERIC_MAIL = "If the address is eligible, an email with the next step will be sent."
DUMMY_HASH = generate_password_hash("unusable-" + secrets.token_urlsafe(32))
UPLOAD_FIELD_LIMIT = 64 * 1024
UPLOAD_BODY_LIMITS = {"accounts.training_document_upload": 20 * 1024 * 1024 + UPLOAD_FIELD_LIMIT,
                      "accounts.backup_import": 512 * 1024 * 1024 + UPLOAD_FIELD_LIMIT,
                      "accounts.training_checklist_upload": 64 * 1024 + UPLOAD_FIELD_LIMIT,
                      "accounts.avatar_upload": 4 * 1024 * 1024 + UPLOAD_FIELD_LIMIT,
                      "accounts.certificate_upload": 20 * 1024 * 1024 + UPLOAD_FIELD_LIMIT,
                      "accounts.training_asset_upload": 8 * 1024 * 1024 + UPLOAD_FIELD_LIMIT}


def now():
    return int(time.time())


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def bearer(config, nonce):
    # Domain-separated HMAC allows the mail worker to reconstruct a bearer without
    # storing plaintext tokens or mail payloads. Database access alone is insufficient.
    return hmac.new(config["secret_key"].encode(),
                    ("makerlab-account-token-v1:" + nonce).encode(), hashlib.sha256).hexdigest()


def audit(action, target=None, result="success", changes=None):
    g.db.add(AuditEvent(actor_account_id=g.account.id if g.account else None,
                        actor_station_id=getattr(g, "station_id", None),
                        target_account_id=target, action=action, result=result,
                        request_id=g.request_id,
                        changes_json=json.dumps(changes) if changes else None))


def setting(key):
    value = g.db.scalar(select(SystemSetting.value_json).where(SystemSetting.key == key))
    return json.loads(value) if value is not None else None


def set_setting(key, value):
    row = g.db.scalar(select(SystemSetting).where(SystemSetting.key == key))
    if row:
        row.value_json = json.dumps(value)
    else:
        g.db.add(SystemSetting(key=key, value_json=json.dumps(value)))


def domain(value):
    value = value.strip().lstrip("@").casefold()
    try:
        value = value.encode("idna").decode("ascii")
    except UnicodeError:
        raise ValueError("Enter valid email domains.") from None
    if len(value) > 253 or not re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", value):
        raise ValueError("Enter valid email domains, separated by commas.")
    return value


def email(value):
    value = value.strip().casefold()
    if len(value) > 254 or value.count("@") != 1:
        raise ValueError("Enter a valid email address.")
    local, host = value.split("@")
    if not re.fullmatch(r"[a-z0-9.!#$%&'*+/=?^_`{|}~-]{1,64}", local) or local.startswith(".") or local.endswith(".") or ".." in local:
        raise ValueError("Enter a valid email address.")
    return local + "@" + domain(host)


def allowed(address):
    return bool(g.db.scalar(select(AllowedEmailDomain.id).where(
        AllowedEmailDomain.domain_normalized == address.rsplit("@", 1)[1],
        AllowedEmailDomain.is_active.is_(True))))


def password(value):
    if not 12 <= len(value) <= 256:
        raise ValueError("Use a password with 12 to 256 characters.")
    return generate_password_hash(value)


def admin_password_reset_ticket(target):
    """Bind the reset to actor session, target and current hash without disclosing it."""
    payload = f"admin-password-reset-v1:{g.account.id}:{g.auth_session.session_digest}:{target.id}:{target.password_hash}"
    return hmac.new(current_app.config["SECRET_KEY"].encode(), payload.encode(), hashlib.sha256).hexdigest()


def account_setup_complete(account):
    return bool(account.email_verified_at or account.admin_provisioned_at)


def mail_available():
    from .notifications import effective_mail
    return effective_mail(g.db, current_app.config["MAKERLAB_CONFIG"], with_password=False)["transport"] != "disabled"


def issue_token(account, purpose, pending_email=None):
    timestamp = now()
    for previous in g.db.scalars(select(AccountToken).where(
            AccountToken.account_id == account.id, AccountToken.purpose == purpose,
            AccountToken.used_at.is_(None), AccountToken.revoked_at.is_(None))):
        previous.revoked_at = timestamp
    nonce = secrets.token_hex(32)
    value = bearer(current_app.config["MAKERLAB_CONFIG"], nonce)
    token = AccountToken(account_id=account.id, purpose=purpose, nonce=nonce,
                         token_digest=digest(value), pending_email=pending_email,
                         expires_at=timestamp + (3600 if purpose == "reset" else 86400))
    g.db.add(token)
    g.db.flush()
    g.db.add(AccountMail(token_id=token.id))


def revoke(account_id):
    g.db.execute(delete(AccountSession).where(AccountSession.account_id == account_id))
    from .station_models import TerminalSession
    g.db.execute(delete(TerminalSession).where(TerminalSession.account_id == account_id))
    for token in g.db.scalars(select(AccountToken).where(AccountToken.account_id == account_id,
            AccountToken.used_at.is_(None), AccountToken.revoked_at.is_(None))):
        token.revoked_at = now()


def limit(action, identity="", maximum=8):
    # Shared across workers; do not retain raw email or IP addresses.
    secret = current_app.config["SECRET_KEY"].encode()
    g.db.execute(delete(AuthLimit).where(AuthLimit.window_start < now() - 86400))
    for suffix, cap in (("ip:" + (request.remote_addr or "unknown"), maximum * 4),
                        ("identity:" + identity, maximum)):
        key = hmac.new(secret, (action + ":" + suffix).encode(), hashlib.sha256).hexdigest()
        row = g.db.scalar(select(AuthLimit).where(AuthLimit.key_digest == key))
        if not row:
            g.db.add(AuthLimit(key_digest=key, window_start=now(), attempts=1))
        elif now() - row.window_start >= 900:
            row.window_start, row.attempts = now(), 1
        elif row.attempts >= cap:
            audit("auth.rate_limited", result="denied")
            abort(429)
        else:
            row.attempts += 1


def require(*roles, active=True):
    def decorate(function):
        @wraps(function)
        def wrapped(*args, **kwargs):
            if not g.account:
                return redirect(url_for("accounts.login", next=request.full_path.removesuffix("?")))
            if active and (g.account.status != "active" or not account_setup_complete(g.account)):
                return redirect(url_for("accounts.portal"))
            if roles and g.account.role not in roles:
                audit("access.denied", g.account.id, "denied")
                abort(403)
            return function(*args, **kwargs)
        return wrapped
    return decorate


def can(permission):
    return bool(g.account and permission_allowed(g.permission_policy, g.account.role, permission))


def ensure_permission(permission):
    if not can(permission):
        audit("access.denied", result="denied")
        abort(403)


def require_permission(permission):
    def decorate(function):
        @wraps(function)
        @require()
        def wrapped(*args, **kwargs):
            ensure_permission(permission)
            return function(*args, **kwargs)
        return wrapped
    return decorate


def account_scope_permission(target):
    return ("accounts.protected" if target.role == "system_admin" else
            "accounts.read_participants" if target.role == "participant" else "accounts.read_team")


def target_account(account_id):
    target = g.db.get(UserAccount, account_id)
    if not target:
        abort(404)
    if not can(account_scope_permission(target)):
        audit("access.denied", result="denied")
        abort(403)
    return target


def profile_values(existing=None):
    result = {}
    for key in ("first_name", "last_name"):
        result[key] = request.form.get(key, "").strip()
        if not result[key] or len(result[key]) > 100:
            raise ValueError("Enter first and last names (at most 100 characters each).")
    result["person_group"] = request.form.get("person_group", "")
    if result["person_group"] not in {"student", "employee", "external"}:
        raise ValueError("Select a person group.")
    if existing and existing.person_group != result['person_group'] and result['person_group'] != 'employee':
        from .station_models import NfcTag
        active_cards = g.db.scalars(select(NfcTag.id).where(NfcTag.person_id == existing.id, NfcTag.is_active.is_(True))).all()
        if len(active_cards) > 1:
            raise ValueError("Block additional cards before changing to a person group with a one-card limit.")
    birthday = request.form.get("date_of_birth", "")
    try:
        result["date_of_birth"] = date.fromisoformat(birthday) if birthday else None
    except ValueError:
        raise ValueError("Enter a valid birth date.") from None
    if result["date_of_birth"] and result["date_of_birth"] > date.today():
        raise ValueError("Birth date must not be in the future.")
    result["phone"] = request.form.get("phone", "").strip()
    if len(result["phone"]) > 50:
        raise ValueError("Phone number is too long.")
    unit_id = request.form.get("organization_unit_id", "")
    program_id = request.form.get("study_program_id", "")
    if not unit_id.isdecimal() or (program_id and not program_id.isdecimal()):
        raise ValueError("Select an organisation and a matching study programme.")
    unit = g.db.get(OrganizationUnit, int(unit_id))
    if not unit or (not unit.is_active and (not existing or existing.organization_unit_id != unit.id)):
        raise ValueError("Select an active organisation.")
    program = g.db.get(StudyProgram, int(program_id)) if program_id else None
    if unit.unit_type == "organization":
        program = None
    elif result["person_group"] == "student" and not program:
        raise ValueError("Students in a faculty must select a study programme.")
    if program and (program.faculty_id != unit.id or
            (not program.is_active and (not existing or existing.study_program_id != program.id))):
        raise ValueError("The study programme must belong to the selected faculty and be active.")
    result["organization_unit_id"] = unit.id
    result["study_program_id"] = program.id if program else None
    return result


@bp.before_request
def begin_request():
    upload = request.endpoint in UPLOAD_BODY_LIMITS
    if request.endpoint in {"accounts.webpage_settings", "accounts.webpage_preview"}:
        request.max_content_length = 1536 * 1024
        request.max_form_memory_size = 1536 * 1024
    if upload:
        request.max_content_length = UPLOAD_BODY_LIMITS[request.endpoint]
        # MultipartDecoder retains boundary fragments between its 64 KiB reads.
        # A 64 KiB parser cap can therefore reject an ordinary file chunk. Keep
        # headroom here and enforce the smaller aggregate text-field cap below.
        request.max_form_memory_size = 512 * 1024
        request.max_form_parts = 16
    g.account, g.auth_session = None, None
    g.permission_policy = {}
    g.request_id = secrets.token_hex(16)
    g.db = Session(current_app.extensions["makerlab_engine"].execution_options(sqlite_immediate=True))
    # Serialize short portal transactions before reading: token consumption and
    # last-admin checks remain atomic with multiple SQLite/Gunicorn workers.
    g.db.connection()
    g.permission_revision, g.permission_policy = load_policy(g.db)
    from .nfc_cards import READER_API
    if request.endpoint in READER_API:
        # Narrow machine endpoints authenticate their own ephemeral bearer and reject cookies/origins.
        return
    if "csrf" not in cookie:
        cookie["csrf"] = secrets.token_urlsafe(32)
    raw = cookie.get("account_session")
    if raw:
        row = g.db.scalar(select(AccountSession).where(AccountSession.session_digest == digest(raw)))
        if row:
            account = g.db.get(UserAccount, row.account_id)
            if (not account or account.status == "blocked" or row.expires_at <= now()
                    or now() - row.last_seen_at >= setting("idle_minutes") * 60):
                audit("session.expired", account.id if account else None)
                g.db.delete(row)
                cookie.pop("account_session", None)
            else:
                g.account, g.auth_session = account, row
                if request.endpoint not in {"accounts.chat_updates", "accounts.chat_unread", "accounts.avatar_image", "accounts.nfc_scan_status"}:
                    row.last_seen_at = now()
    if request.method == "POST":
        form = request.form
        if upload and sum(len(key.encode("utf-8")) + len(value.encode("utf-8"))
                          for key, value in form.items(multi=True)) > UPLOAD_FIELD_LIMIT:
            raise RequestEntityTooLarge()
        supplied = request.headers.get("X-CSRF-Token", "") if request.endpoint in {
            "accounts.chat_read", "accounts.chat_activity"} and request.is_json else form.get("csrf", "")
        if not hmac.compare_digest(supplied.encode(), cookie["csrf"].encode()):
            audit("csrf.denied", result="denied")
            abort(400)
    if (g.account and g.account.must_change_password and request.endpoint not in {
            "accounts.first_password", "accounts.logout", "accounts.login",
            "accounts.legal_notice", "accounts.privacy_policy", "accounts.help_home", "accounts.help_topic"}):
        return redirect(url_for("accounts.first_password"))


@bp.after_request
def finish_request(response):
    if not hasattr(g, "db"):
        return response
    try:
        if response.status_code < 500:
            g.db.commit()
        else:
            g.db.rollback()
    except SQLAlchemyError:
        g.log_exception_type = "SQLAlchemyError"
        g.db.rollback()
        cookie.pop("_flashes", None)
        return current_app.make_response((render_template("accounts/message.html",
            title="Service temporarily unavailable",
            message="Your change could not be saved. Please try again later."), 503))
    return response


@bp.teardown_request
def close_request(_error):
    if hasattr(g, "db"):
        g.db.close()


@bp.errorhandler(IntegrityError)
def conflict(_error):
    g.db.rollback()
    audit("account.conflict", result="denied")
    return render_template("accounts/message.html", title="Change could not be saved",
                           message="The data conflicts with an existing record. Please try again."), 409


@bp.errorhandler(RequestEntityTooLarge)
def request_too_large(_error):
    audit("request.too_large", result="denied")
    if request.endpoint == "accounts.backup_import":
        return render_template("accounts/message.html", title="Request exceeds the limits",
            message="Database backups may be up to 512 MiB. Keep additional form fields small and try again."), 413
    if request.endpoint == "accounts.avatar_upload":
        return render_template("accounts/message.html", title="Request exceeds the limits",
            message="Profile pictures may be up to 4 MiB. Keep additional form fields small and try again."), 413
    if request.endpoint in {"accounts.webpage_settings", "accounts.webpage_preview"}:
        return render_template("accounts/message.html", title="Request exceeds the limits",
            message="Webpage settings are too large. Use up to 50,000 characters per legal page and keep additional fields small."), 413
    return render_template("accounts/message.html", title="Request exceeds the limits",
        message="PDF uploads may be up to 20 MiB and other attachments up to 8 MiB. "
                "Keep additional form fields small and try again."), 413


@bp.errorhandler(SQLAlchemyError)
def database_failure(_error):
    g.log_exception_type = type(_error).__name__
    g.db.rollback()
    return render_template("accounts/message.html", title="Service temporarily unavailable",
                           message="Your change could not be saved. Please try again later."), 503


@bp.context_processor
def template_context():
    from .privacy import account_label, limited_profile
    from .profile_media import avatar_view, address_values
    from .chat_routes import unread_state
    from .chat import can_start_team_chat, team_chat_unavailable_reason
    from .personal_instruction import personal_tasks, personal_tasks_visible, own_instruction_test
    instruction_counts = None
    if personal_tasks_visible():
        instruction_counts = {state: len(rows) for state, rows in personal_tasks().items()}
        instruction_counts['total'] = sum(instruction_counts.values())
    unread = unread_state(g.db, g.account, g.permission_policy)
    return dict(account=g.account, csrf=cookie.get("csrf"), version=__version__, roles=ROLES,
                instruction_counts=instruction_counts,
                own_instruction_test=own_instruction_test,
                chat_unread=unread["unread"], chat_unread_own=unread["unread_own"], chat_unread_team=unread["unread_team"],
                signed_in_person=g.db.get(Person, g.account.person_id) if g.account else None,
                avatar_view=avatar_view, address_values=address_values,
                role_labels=ROLE_LABELS, account_setup_complete=account_setup_complete,
                mail_enabled=mail_available(), can=can,
                admin_password_reset_ticket=admin_password_reset_ticket,
                account_label=account_label, limited_profile=limited_profile,
                chat_start_allowed=lambda target: can_start_team_chat(g.account, target, g.permission_policy),
                chat_start_reason=lambda target: team_chat_unavailable_reason(g.account, target, g.permission_policy))


def render_profile(template, **kwargs):
    return render_template(template,
        units=g.db.scalars(select(OrganizationUnit).order_by(OrganizationUnit.name)).all(),
        programs=g.db.scalars(select(StudyProgram).order_by(StudyProgram.name)).all(),
        default_unit=setting("default_organization"), **kwargs)


@bp.post("/language")
def public_language():
    from .i18n import LANGUAGES
    if g.account:
        return redirect(url_for("accounts.profile") + "#interface-language")
    selected = request.form.get("ui_language", "")
    if len(request.form.getlist("ui_language")) != 1 or selected not in LANGUAGES:
        return render_template("accounts/message.html", title="Language could not be changed",
                               message="Select a supported interface language."), 400
    cookie["public_ui_language"] = selected
    destination = request.form.get("next", "/")
    try:
        parsed = urlsplit(destination)
        if (len(destination) > 2048 or not destination.startswith("/") or destination.startswith("//")
                or parsed.scheme or parsed.netloc or "\\" in destination
                or any(ord(char) < 32 or ord(char) == 127 for char in destination)):
            destination = "/"
    except ValueError:
        destination = "/"
    return redirect(destination)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        try:
            address = email(request.form.get("email", ""))
        except ValueError:
            address = "invalid"
        limit("login", address)
        account = g.db.scalar(select(UserAccount).where(UserAccount.email_normalized == address))
        valid = check_password_hash(account.password_hash if account else DUMMY_HASH,
                                    request.form.get("password", "")[:256])
        if not valid or not account or account.status == "blocked":
            audit("login.failed", result="denied")
            flash("Email or password is incorrect, or the account is unavailable.", "error")
            return render_template("accounts/login.html"), 400
        if g.auth_session:
            g.db.delete(g.auth_session)
        cookie.clear()
        raw = secrets.token_urlsafe(48)
        cookie.update(account_session=raw, csrf=secrets.token_urlsafe(32))
        g.db.add(AccountSession(account_id=account.id, session_digest=digest(raw), context="portal",
            created_at=now(), last_seen_at=now(), expires_at=now() + setting("session_hours") * 3600))
        g.account = account
        audit("login.succeeded", account.id)
        if account.must_change_password:
            return redirect(url_for("accounts.first_password"))
        destination = request.args.get("next", "")
        parsed = urlsplit(destination)
        if (not destination.startswith("/") or destination.startswith("//")
                or parsed.scheme or parsed.netloc or "\\" in destination
                or any(ord(char) < 32 for char in destination)):
            destination = url_for("accounts.portal")
        return redirect(destination)
    return render_template("accounts/login.html")


@bp.post("/logout")
@require(active=False)
def logout():
    audit("session.logged_out", g.account.id)
    g.db.delete(g.auth_session)
    cookie.clear()
    return redirect(url_for("accounts.login"))


@bp.route("/register", methods=["GET", "POST"])
def register():
    enabled = mail_available() and bool(g.db.scalar(select(AllowedEmailDomain.id).where(AllowedEmailDomain.is_active.is_(True))))
    if request.method == "POST":
        limit("register", request.form.get("email", "").strip().casefold()[:254], 4)
        if not enabled:
            abort(503)
        try:
            values = profile_values()
            address = email(request.form.get("email", ""))
            if not allowed(address):
                raise ValueError("This email domain is not allowed for registration.")
            hashed = password(request.form.get("password", ""))
        except ValueError as error:
            flash(str(error), "error")
            return render_profile("accounts/register.html", enabled=enabled), 400
        if not g.db.scalar(select(UserAccount.id).where(UserAccount.email_normalized == address)):
            person = Person(**values)
            g.db.add(person)
            g.db.flush()
            account = UserAccount(person_id=person.id, email_normalized=address,
                password_hash=hashed, role="participant", status="pending")
            g.db.add(account)
            g.db.flush()
            issue_token(account, "verify")
            audit("account.registered", account.id)
        flash(GENERIC_MAIL)
        return redirect(url_for("accounts.login"))
    return render_profile("accounts/register.html", enabled=enabled)


@bp.get("/portal")
@require(active=False)
def portal():
    from .training import training_overview
    from .instruction_appointments import dashboard_appointments
    from .personal_instruction import personal_tasks, participant_tasks
    from .help_routes import first_steps_visible, workflows_available
    trainings = training_overview(g.account.person_id) if (
        g.account.status == "active" and account_setup_complete(g.account) and can("training.own")) else None
    return render_template("accounts/portal.html", person=g.db.get(Person, g.account.person_id),
                           mail_enabled=mail_available(), trainings=trainings, personal_tasks=personal_tasks(),
                           personal_pending=participant_tasks(), appointments=dashboard_appointments(include_confirmed=False),
                           show_first_steps=first_steps_visible(), help_ready=workflows_available())


@bp.route("/profile", methods=["GET", "POST"])
@require()
def profile():
    person = g.db.get(Person, g.account.person_id)
    if request.method == "POST":
        try:
            values = profile_values(person)
        except ValueError as error:
            flash(str(error), "error")
            return render_profile("accounts/profile.html", person=person), 400
        for key, value in values.items():
            setattr(person, key, value)
        audit("account.profile_changed", g.account.id)
        flash("Profile saved.")
        return redirect(url_for("accounts.profile"))
    return render_profile("accounts/profile.html", person=person)


@bp.post("/profile/language")
@require()
def profile_language():
    from .i18n import LANGUAGES
    selected = request.form.get("ui_language", "")
    if selected not in LANGUAGES:
        flash("Select a supported interface language.", "error")
        return render_profile("accounts/profile.html", person=g.db.get(Person, g.account.person_id)), 400
    previous = g.account.ui_language
    g.account.ui_language = selected
    if previous != selected:
        audit("account.language_changed", g.account.id,
              changes={"previous": previous, "language": selected})
    flash("Interface language saved.")
    return redirect(url_for("accounts.profile"))


@bp.route("/password/forgot", methods=["GET", "POST"])
def forgot():
    if request.method == "POST":
        try:
            address = email(request.form.get("email", ""))
        except ValueError:
            address = "invalid"
        limit("reset", address, 4)
        account = g.db.scalar(select(UserAccount).where(UserAccount.email_normalized == address))
        if account and account.status != "blocked" and account.email_verified_at and mail_available():
            issue_token(account, "reset")
        audit("password.reset_requested")
        flash(GENERIC_MAIL)
        return redirect(url_for("accounts.forgot"))
    return render_template("accounts/forgot.html")


@bp.post("/email/resend")
@require(active=False)
def resend():
    limit("verify", str(g.account.id), 4)
    if not g.account.email_verified_at and mail_available():
        issue_token(g.account, "verify")
    flash(GENERIC_MAIL)
    return redirect(url_for("accounts.portal"))


@bp.post("/email/change")
@require()
def change_email():
    limit("email_change", str(g.account.id), 4)
    try:
        address = email(request.form.get("email", ""))
        if not allowed(address):
            raise ValueError("This email domain is not allowed.")
        if not check_password_hash(g.account.password_hash, request.form.get("current_password", "")[:256]):
            raise ValueError("Current password is incorrect.")
        if not mail_available():
            raise ValueError("Email delivery is not configured.")
        if address == g.account.email_normalized:
            raise ValueError("Enter a different email address.")
        if not g.db.scalar(select(UserAccount.id).where(UserAccount.email_normalized == address)):
            issue_token(g.account, "email_change", address)
        audit("email.change_requested", g.account.id)
        flash(GENERIC_MAIL)
    except ValueError as error:
        flash(str(error), "error")
    return redirect(url_for("accounts.profile"))


@bp.post("/password/change")
@require()
def change_password():
    limit("password_change", str(g.account.id))
    try:
        if not check_password_hash(g.account.password_hash, request.form.get("current_password", "")[:256]):
            raise ValueError("Current password is incorrect.")
        hashed = password(request.form.get("password", ""))
    except ValueError as error:
        flash(str(error), "error")
        return redirect(url_for("accounts.profile"))
    return save_password_change(hashed)


def save_password_change(hashed):
    initial = g.account.must_change_password
    g.account.password_hash = hashed
    g.account.must_change_password = False
    revoke(g.account.id)
    audit("password.changed", g.account.id, changes={"initial_password_replaced": initial})
    cookie.clear()
    flash("Password changed. Sign in again on each device.")
    return redirect(url_for("accounts.login"))


@bp.route("/password/first", methods=["GET", "POST"])
@require(active=False)
def first_password():
    if not g.account.must_change_password:
        return redirect(url_for("accounts.portal"))
    if request.method == "POST":
        limit("password_change", str(g.account.id))
        try:
            if not check_password_hash(g.account.password_hash, request.form.get("current_password", "")[:256]):
                raise ValueError("Initial password is incorrect.")
            value = request.form.get("password", "")
            if value != request.form.get("password_confirmation", ""):
                raise ValueError("The new passwords do not match.")
            if check_password_hash(g.account.password_hash, value):
                raise ValueError("Choose a password different from the initial password.")
            hashed = password(value)
        except ValueError as error:
            flash(str(error), "error")
            return render_template("accounts/first-password.html"), 400
        return save_password_change(hashed)
    return render_template("accounts/first-password.html")


@bp.route("/account/token/<value>", methods=["GET", "POST"])
def consume_token(value):
    token = g.db.scalar(select(AccountToken).where(AccountToken.token_digest == digest(value)))
    account = g.db.get(UserAccount, token.account_id) if token else None
    valid = (token and account and not token.used_at and not token.revoked_at
             and token.expires_at > now() and account.status != "blocked")
    if not valid:
        return render_template("accounts/message.html", title="Link unavailable",
            message="This link has expired or has already been used. Request a new email."), 400
    if request.method == "POST":
        if token.purpose == "reset":
            try:
                hashed = password(request.form.get("password", ""))
            except ValueError as error:
                flash(str(error), "error")
                return render_template("accounts/token.html", purpose=token.purpose), 400
            account.password_hash = hashed
            account.must_change_password = False
            revoke(account.id)
            action = "password.reset_completed"
        else:
            if token.purpose == "email_change":
                if not allowed(token.pending_email) or g.db.scalar(select(UserAccount.id).where(
                        UserAccount.email_normalized == token.pending_email, UserAccount.id != account.id)):
                    abort(409)
                account.email_normalized = token.pending_email
                revoke(account.id)
                action = "email.changed"
            else:
                action = "email.verified"
            account.email_verified_at = utc_now()
        token.used_at = now()
        audit(action, account.id)
        flash("Saved. You can sign in; staff approval is required for new accounts.")
        return redirect(url_for("accounts.login"))
    return render_template("accounts/token.html", purpose=token.purpose)


@bp.get("/admin")
@require()
def administration():
    if not (can("accounts.read_participants") or can("accounts.read_team") or can("accounts.protected")):
        audit("access.denied", result="denied")
        abort(403)
    if g.account.role == 'hiwi':
        from .privacy import hiwi_accounts
        return hiwi_accounts()
    units = g.db.scalars(select(OrganizationUnit).order_by(OrganizationUnit.name)).all()
    programs = g.db.scalars(select(StudyProgram).order_by(StudyProgram.name)).all()
    unit_names = {unit.id: unit.name for unit in units}
    program_names = {program.id: program.name for program in programs}
    filters = {name: request.args.get(name, "").strip() for name in (
        "person_group", "organization_unit_id", "study_program_id", "status", "role")}
    if filters["role"] not in {"", *ROLES}:
        abort(400, description="Select a valid account role.")
    if filters["person_group"] not in {"", "student", "employee", "external"}:
        abort(400, description="Select a valid person group.")
    if filters["status"] not in {"", "active", "pending", "blocked", "not_blocked"}:
        abort(400, description="Select a valid account status.")
    # Programme is an optional additional filter for students only.
    if filters["person_group"] != "student":
        filters["study_program_id"] = ""
    ids = {}
    for key, choices in (("organization_unit_id", unit_names), ("study_program_id", program_names)):
        value = filters[key]
        if value:
            if not re.fullmatch(r"[1-9][0-9]{0,17}", value) or int(value) not in choices:
                abort(400, description="Select an existing organisation or study programme.")
            ids[key] = int(value)
    if "study_program_id" in ids and "organization_unit_id" in ids:
        selected_program = next(program for program in programs if program.id == ids["study_program_id"])
        if selected_program.faculty_id != ids["organization_unit_id"]:
            abort(400, description="The study programme must belong to the selected faculty.")
    query = select(UserAccount, Person).join(Person, Person.id == UserAccount.person_id)
    scope = []
    if can("accounts.read_participants"):
        scope.append(UserAccount.role == "participant")
    if can("accounts.read_team"):
        scope.append(UserAccount.role.not_in(("participant", "system_admin")))
    if can("accounts.protected"):
        scope.append(UserAccount.role == "system_admin")
    query = query.where(or_(*scope))
    if filters["role"]:
        query = query.where(UserAccount.role == filters["role"])
    if filters["person_group"]:
        query = query.where(Person.person_group == filters["person_group"])
    if "organization_unit_id" in ids:
        query = query.where(Person.organization_unit_id == ids["organization_unit_id"])
    if "study_program_id" in ids:
        query = query.where(Person.study_program_id == ids["study_program_id"])
    if filters["status"] == "not_blocked":
        query = query.where(UserAccount.status != "blocked")
    elif filters["status"]:
        query = query.where(UserAccount.status == filters["status"])
    search = request.args.get("q", "").strip()[:100]
    if search:
        term = "%" + search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        query = query.where(Person.first_name.ilike(term, escape="\\") | Person.last_name.ilike(term, escape="\\") | UserAccount.email_normalized.ilike(term, escape="\\"))
    return render_template("accounts/admin.html", users=g.db.execute(query.order_by(UserAccount.id).limit(100)).all(),
        search=search, filters=filters, units=units, programs=programs,
        unit_names=unit_names, program_names=program_names)


@bp.route("/admin/accounts/new", methods=["GET", "POST"])
@require_permission("accounts.create")
def create_account():
    def show_form(status=200):
        return render_profile("accounts/new.html", mail_enabled=mail_available()), status

    if request.method == "POST":
        method = request.form.get("creation_method", "invite")
        if method == "manual" and request.form.get("activate") == "yes":
            ensure_permission("accounts.approve")
        try:
            if method not in {"manual", "invite"}:
                raise ValueError("Select how to create the account.")
            if method == "invite" and not mail_available():
                raise ValueError("Email invitations are unavailable. Choose Create without email.")
            values = profile_values()
            address = email(request.form.get("email", ""))
            if method == "manual":
                initial = request.form.get("initial_password", "")
                if initial != request.form.get("initial_password_confirmation", ""):
                    raise ValueError("The initial passwords do not match.")
                hashed = password(initial)
            else:
                hashed = generate_password_hash(secrets.token_urlsafe(48))
        except ValueError as error:
            flash(str(error), "error")
            return show_form(400)
        person = Person(**values)
        g.db.add(person)
        g.db.flush()
        account = UserAccount(person_id=person.id, email_normalized=address,
            password_hash=hashed, role="participant", status="pending")
        if method == "manual":
            account.admin_provisioned_at = utc_now()
            account.must_change_password = True
            if request.form.get("activate") == "yes":
                account.status = "active"
        g.db.add(account)
        g.db.flush()
        audit("account.created", account.id, changes={"creation_method": method})
        if method == "invite":
            issue_token(account, "verify")
            flash("Invitation queued. After email verification the user can request a password reset; staff approval is still required.")
        else:
            if account.status == "active":
                audit("account.approved", account.id)
            flash("Account created without email. Share the initial password directly; the user must change it at first sign-in."
                  + (" The account is active." if account.status == "active" else " Staff approval is still required."))
        return redirect(url_for("accounts.administration"))
    return show_form()


@bp.route("/admin/accounts/<int:account_id>", methods=["GET", "POST"])
@require()
def manage_account(account_id):
    if g.account.role == 'hiwi':
        from .privacy import hiwi_training
        return hiwi_training(account_id)
    target = target_account(account_id)
    person = g.db.get(Person, target.person_id)
    if request.method == "POST":
        action = request.form.get("action", "")
        action_permissions = {"approve": "accounts.approve", "profile": "accounts.edit",
            "role": "roles.assign", "block": "accounts.block", "unblock": "accounts.block",
            "resend": "accounts.resend", "delete": "accounts.delete", "password_reset": "accounts.reset_password"}
        if action not in action_permissions:
            abort(400)
        ensure_permission(action_permissions[action])
        if action == "password_reset":
            return reset_account_password(target, person)
        if action == "approve":
            if target.status != "pending" or not account_setup_complete(target):
                abort(409)
            target.status = "active"
            audit("account.approved", target.id)
        else:
            if action == "profile":
                try:
                    values = profile_values(person)
                except ValueError as error:
                    flash(str(error), "error")
                    return render_profile("accounts/manage.html", target=target, person=person), 400
                for key, value in values.items():
                    setattr(person, key, value)
                audit("account.profile_changed", target.id)
            elif action == "role":
                role = request.form.get("role")
                if role not in ROLES:
                    abort(400)
                protect_last_admin(target, role=role)
                previous = target.role
                if role != previous:
                    target.role = role
                    revoke(target.id)
                    audit("account.role_changed", target.id, changes={"old_role": previous, "new_role": role})
                flash(_("Role saved: %(role)s. Person group and study programme are unchanged.", role=_(ROLE_LABELS[role])))
                return redirect(url_for("accounts.manage_account", account_id=account_id))
            elif action in {"block", "unblock"}:
                protect_last_admin(target, blocking=True)
                target.status = "blocked" if action == "block" else "pending"
                revoke(target.id)
                audit("account.blocked" if action == "block" else "account.unblocked", target.id)
            elif action == "resend":
                if target.status != "pending" or target.email_verified_at or not mail_available():
                    abort(409)
                issue_token(target, "verify")
                audit("email.verification_requested", target.id)
            elif action == "delete":
                protect_last_admin(target, blocking=True)
                if request.form.get("confirm") != "DELETE":
                    abort(400)
                from .training_models import TrainingAssignment, TrainingRecord
                from .certificate_models import Certificate, MailOutbox
                from .station_models import NfcTag, Visit
                from .chat_models import ConversationMember, ChatMessage, ChatReceipt, ChatNotificationJob
                if (g.db.scalar(select(ConversationMember.id).where(ConversationMember.account_id == target.id))
                        or g.db.scalar(select(ChatMessage.id).where(ChatMessage.sender_account_id == target.id))
                        or g.db.scalar(select(ChatReceipt.message_id).where(ChatReceipt.read_by_account_id == target.id))
                        or g.db.scalar(select(ChatNotificationJob.id).where(ChatNotificationJob.recipient_account_id == target.id))
                        or g.db.scalar(select(NfcTag.id).where(NfcTag.person_id == person.id))
                        or g.db.scalar(select(Visit.id).where(Visit.person_id == person.id))
                        or g.db.scalar(select(Certificate.id).where(Certificate.person_id == person.id))
                        or g.db.scalar(select(TrainingAssignment.id).where(TrainingAssignment.person_id == person.id))
                        or g.db.scalar(select(TrainingRecord.id).where(TrainingRecord.person_id == person.id))):
                    abort(409, "This account has training, card, attendance or chat history. Use blocking to retain its records.")
                revoke(target.id)
                for item in g.db.scalars(select(MailOutbox).where(MailOutbox.recipient_account_id == target.id,
                        MailOutbox.status.in_(["queued", "sending", "failed"]))):
                    item.status, item.lease_token, item.lease_until = "cancelled", None, 0
                audit("account.deleted", target.id, changes={"deleted_account_id": target.id})
                g.db.flush()
                g.db.delete(target)
                g.db.flush()  # Audit references use SET NULL; the event survives.
                g.db.delete(person)
                flash("Account and profile deleted; audit history retained.")
                return redirect(url_for("accounts.administration"))
            else:
                abort(400)
        flash("Account updated.")
        if action == "approve" and request.args.get("return_to") == "list":
            fields = ("q", "person_group", "organization_unit_id", "study_program_id", "status", "role")
            return redirect(url_for("accounts.administration", **{
                name: request.args[name] for name in fields if request.args.get(name)}))
        return redirect(url_for("accounts.manage_account", account_id=account_id))
    return render_profile("accounts/manage.html", target=target, person=person)


def reset_account_password(target, person):
    if target.id == g.account.id:
        abort(403)
    limit("admin_password_reset", str(g.account.id))
    supplied = request.form.get("reset_ticket", "")
    if not hmac.compare_digest(supplied.encode(), admin_password_reset_ticket(target).encode()):
        flash("The password or your session changed. Review the account and enter the reset details again.", "error")
        return render_profile("accounts/manage.html", target=target, person=person), 409
    try:
        admin_password = request.form.get("admin_password", "")
        if (not 1 <= len(admin_password) <= 256
                or not check_password_hash(g.account.password_hash, admin_password)):
            raise ValueError("Your admin password is incorrect.")
        initial = request.form.get("initial_password", "")
        if initial != request.form.get("initial_password_confirmation", ""):
            raise ValueError("The initial passwords do not match.")
        hashed = password(initial)
        if check_password_hash(target.password_hash, initial):
            raise ValueError("Choose an initial password different from the user's current password.")
        if hmac.compare_digest(initial.encode(), admin_password.encode()):
            raise ValueError("Do not use your own admin password as the initial password.")
    except ValueError as error:
        flash(str(error), "error")
        return render_profile("accounts/manage.html", target=target, person=person), 400
    target.password_hash = hashed
    target.must_change_password = True
    revoke(target.id)
    audit("password.reset_by_admin", target.id, changes={"must_change_password":True})
    flash("Password reset. Share the new initial password directly with the user. They must replace it at their next sign-in.")
    return redirect(url_for("accounts.manage_account", account_id=target.id))


def protect_last_admin(target, role=None, blocking=False):
    if target.role == "system_admin" and target.status == "active" and (blocking or role != "system_admin"):
        others = g.db.scalar(select(UserAccount.id).where(UserAccount.role == "system_admin",
            UserAccount.status == "active", UserAccount.email_verified_at.is_not(None) | UserAccount.admin_provisioned_at.is_not(None), UserAccount.id != target.id))
        if not others:
            abort(409)


@bp.route("/admin/settings", methods=["GET", "POST"])
@require()
def settings():
    if not (can("settings.domains") or can("mail.status") or can("settings.system")):
        if request.method == "GET":
            for permission, endpoint in (("training.defaults", "training_defaults"), ("mail.configure", "mail_settings"),
                    ("stations.manage", "station_settings"),
                    ("chat.settings", "chat_settings"),
                    ("logs.read", "log_settings"),
                    ("notifications.training", "mail_settings"), ("certificates.configure", "certificate_settings"),
                    ("activities.manage", "activity_settings"), ("permissions.manage", "permission_settings")):
                if can(permission):
                    return redirect(url_for("accounts." + endpoint))
        audit("access.denied", result="denied")
        abort(403)
    if request.method == "POST":
        action = request.form.get("action")
        try:
            if action == "domains":
                ensure_permission("settings.domains")
                entries = request.form.get("domains", "")
                if len(entries) > 4000:
                    raise ValueError("Domain list is too long.")
                domains = sorted({domain(item) for item in entries.split(",") if item.strip()})
                existing = {row.domain_normalized: row for row in g.db.scalars(select(AllowedEmailDomain))}
                for host, row in existing.items():
                    row.is_active = host in domains
                for host in domains:
                    if host not in existing:
                        g.db.add(AllowedEmailDomain(domain_normalized=host, is_active=True))
                audit("allowed_domains.changed", changes={"domains": domains})
            else:
                ensure_permission("settings.system")
                if action == "sessions":
                    idle = int(request.form.get("idle_minutes", "0"))
                    hours = int(request.form.get("session_hours", "0"))
                    if not 1 <= idle <= 1440 or not 1 <= hours <= 168:
                        raise ValueError("Idle minutes: 1–1440. Absolute session hours: 1–168.")
                    set_setting("idle_minutes", idle)
                    set_setting("session_hours", hours)
                    # Invalidate existing sessions when lifetime policy changes.
                    g.db.execute(delete(AccountSession))
                    audit("session_settings.changed", changes={"idle_minutes": idle, "session_hours": hours})
                elif action == "default":
                    unit = g.db.get(OrganizationUnit, int(request.form.get("unit_id", "0")))
                    if not unit or not unit.is_active:
                        raise ValueError("Select an active organisation.")
                    set_setting("default_organization", unit.id)
                    audit("default_organization.changed")
                elif action == "unit":
                    name = request.form.get("name", "").strip()
                    kind = request.form.get("unit_type")
                    if not name or len(name) > 150 or kind not in {"faculty", "organization"}:
                        raise ValueError("Enter an organisation name and valid type.")
                    g.db.add(OrganizationUnit(name=name, unit_type=kind))
                    audit("organization.created")
                elif action == "program":
                    faculty = g.db.get(OrganizationUnit, int(request.form.get("faculty_id", "0")))
                    name = request.form.get("name", "").strip()
                    if not faculty or not faculty.is_active or faculty.unit_type != "faculty" or not name or len(name) > 150:
                        raise ValueError("Select an active faculty and enter a programme name.")
                    g.db.add(StudyProgram(faculty_id=faculty.id, name=name))
                    audit("study_program.created")
                elif action in {"toggle_unit", "toggle_program"}:
                    model = OrganizationUnit if action == "toggle_unit" else StudyProgram
                    row = g.db.get(model, int(request.form.get("record_id", "0")))
                    if not row:
                        abort(404)
                    row.is_active = not row.is_active
                    audit("organization.changed" if model == OrganizationUnit else "study_program.changed")
                else:
                    abort(400)
        except ValueError as error:
            flash(str(error) if str(error) and not str(error).startswith("invalid literal") else "Enter valid values.", "error")
            return redirect(url_for("accounts.settings"))
        flash("Settings saved.")
        return redirect(url_for("accounts.settings"))
    hosts = g.db.scalars(select(AllowedEmailDomain.domain_normalized).where(
        AllowedEmailDomain.is_active.is_(True)).order_by(AllowedEmailDomain.domain_normalized)).all()
    counts = {}
    for status in ("queued", "sending", "failed"):
        counts[status] = len(g.db.scalars(select(AccountMail.id).where(AccountMail.status == status)).all())
    from .nfc_cards import http_test_settings, private_http_portal
    return render_profile("accounts/settings.html", domains=", ".join(hosts),
        idle_minutes=setting("idle_minutes"), session_hours=setting("session_hours"),
        mail_enabled=mail_available(), mail_counts=counts,
        nfc_http_test=http_test_settings(), nfc_http_available=private_http_portal())


@bp.route("/admin/settings/permissions", methods=["GET", "POST"])
@require_permission("permissions.manage")
def permission_settings():
    def show(status=200):
        return render_template("accounts/permissions.html", permissions=PERMISSIONS,
            policy=g.permission_policy, revision=g.permission_revision, locked=locked), status

    if request.method == "POST":
        submitted_revision = request.form.get("revision", "")
        if (len(request.form.getlist("revision")) != 1 or not re.fullmatch(r"[0-9]{1,18}", submitted_revision)):
            abort(400)
        if int(submitted_revision) != g.permission_revision:
            flash("The permissions changed in another session. Review the current matrix before saving again.", "error")
            return show(409)
        try:
            policy = parse_matrix(request.form)
        except ValueError as error:
            audit("permissions.invalid", result="denied")
            flash(str(error), "error")
            return show(400)
        changes = [{"role": role, "permission": p.key, "old": g.permission_policy[role][p.key], "new": policy[role][p.key]}
                   for role in ROLES for p in PERMISSIONS if g.permission_policy[role][p.key] != policy[role][p.key]]
        if changes:
            set_setting(POLICY_KEY, {"revision": g.permission_revision + 1, "roles": policy})
            audit("permissions.changed", changes={"revision": g.permission_revision + 1, "changes": changes})
            flash("Permissions saved. Changes apply on the next request, including existing sessions.")
        else:
            flash("Permissions are unchanged.")
        return redirect(url_for("accounts.permission_settings"))
    return show()

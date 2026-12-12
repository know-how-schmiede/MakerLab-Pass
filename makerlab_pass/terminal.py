"""A separate, certificate-only application with a deliberately small route set."""
from datetime import date
import base64
import hmac
import secrets
from urllib.parse import urlsplit
from uuid import UUID

from flask import (Blueprint, abort, current_app, flash, g, jsonify, redirect, render_template,
                   request, session as cookie, url_for, send_file)
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from sqlalchemy.orm import Session
from werkzeug.security import check_password_hash

from .accounts import (account_setup_complete, audit, can, digest, ensure_permission, limit, now,
                       target_account, account_scope_permission, DUMMY_HASH)
from .attendance import book_visit, open_visit
from .certificate_models import Activity, Certificate
from .certificate_routes import activity_status, create_record
from .models import Person, UserAccount, utc_now
from .permissions import load_policy, allowed
from .station_models import NfcTag, StationCertificate, TerminalScan, TerminalSession
from .station_security import terminal_identity, uid_digest
from .pdf_import import render_pdf
from .training import available, complete, get, online_ready, record_status, today
from .training_models import TrainingAttempt, TrainingRecord, TrainingVersion
from version import __version__

bp = Blueprint("terminal", __name__)


def same_host(value, configured):
    actual, expected = urlsplit(value), urlsplit(configured)
    return (not actual.username and not actual.password and not actual.path and not actual.query and not actual.fragment
        and actual.scheme == expected.scheme and actual.hostname == expected.hostname
        and (actual.port or 443) == (expected.port or 443))


def current_scan():
    scan = g.db.get(TerminalScan, g.station_id)
    if not scan or scan.expires_at <= now():
        return None
    certificate = g.db.get(StationCertificate, scan.certificate_id)
    if not certificate or certificate.revoked_at or not certificate.valid_from <= now() < certificate.valid_until:
        return None
    return scan


def scanned_account(scan):
    tag = g.db.get(NfcTag, scan.tag_id) if scan and scan.tag_id else None
    account = g.db.scalar(select(UserAccount).where(UserAccount.person_id == tag.person_id)) if tag and tag.is_active else None
    if not account or account.status != "active" or not account_setup_complete(account) or account.must_change_password:
        return None, None
    return account, g.db.get(Person, account.person_id)


def load_staff_session():
    g.account, g.auth_session = None, None
    raw = cookie.get("terminal_session")
    if raw:
        row = g.db.scalar(select(TerminalSession).where(TerminalSession.session_digest == digest(raw)))
        if row:
            account = g.db.get(UserAccount, row.account_id)
            tag = g.db.get(NfcTag, row.tag_id)
            scan = g.db.get(TerminalScan, g.station_id)
            valid = (row.station_id == g.station_id and row.certificate_id == g.device_certificate.id
                and account and account.status == "active" and account_setup_complete(account) and not account.must_change_password
                and tag and tag.is_active and tag.person_id == account.person_id
                and scan and scan.nonce == row.scan_nonce and row.expires_at > now()
                and now() - row.last_seen_at < g.station.staff_idle_seconds
                and allowed(g.permission_policy, account.role, "terminal.login"))
            if valid:
                g.account, g.auth_session = account, row
            else:
                audit("terminal.session_expired", account.id if account else None)
                if scan and scan.nonce == row.scan_nonce:
                    scan.expires_at = 0
                g.db.delete(row)
                cookie.pop("terminal_session", None)


@bp.before_app_request
def begin_terminal_request():
    g.account, g.auth_session, g.station_id = None, None, None
    g.permission_policy, g.request_id = {}, secrets.token_hex(16)
    g.db = Session(current_app.extensions["makerlab_engine"].execution_options(sqlite_immediate=True))
    g.db.connection()
    g.station, g.device_certificate = terminal_identity(g.db, now())
    g.station_id = g.station.id
    configured = current_app.config["MAKERLAB_CONFIG"]["terminal"]["public_url"]
    try:
        if not same_host("https://" + request.host, configured):
            abort(403)
        if request.headers.get("Origin") and not same_host(request.headers["Origin"], configured):
            abort(403)
    except ValueError:
        abort(403)
    g.permission_revision, g.permission_policy = load_policy(g.db)
    cookie.setdefault("csrf", secrets.token_urlsafe(32))
    load_staff_session()
    if request.method == "POST":
        if request.endpoint in {"terminal.reader_scan", "terminal.reader_action"}:
            if not request.is_json or request.headers.get("X-MakerLab-Reader") != "1":
                abort(400)
        else:
            supplied = request.headers.get("X-CSRF-Token", "") if request.is_json else request.form.get("csrf", "")
            if not hmac.compare_digest(supplied.encode(), cookie["csrf"].encode()):
                audit("terminal.csrf_denied", result="denied")
                abort(400)
            if g.auth_session:
                g.auth_session.last_seen_at = now()


@bp.after_app_request
def finish_terminal_request(response):
    try:
        if hasattr(g, "db"):
            g.db.commit() if response.status_code < 500 else g.db.rollback()
    except SQLAlchemyError:
        g.db.rollback()
        return current_app.make_response(("Change could not be saved. Try again.", 503))
    return response


@bp.teardown_app_request
def close_terminal_request(_error):
    if hasattr(g, "db"):
        g.db.close()


@bp.app_errorhandler(SQLAlchemyError)
def terminal_database_error(_error):
    g.log_exception_type = type(_error).__name__
    g.db.rollback()
    return "Terminal temporarily unavailable. No booking was confirmed.", 503


@bp.app_context_processor
def terminal_context():
    return dict(account=getattr(g, "account", None), csrf=cookie.get("csrf"), can=can, version=__version__)


def require_staff():
    if not g.account or not g.auth_session:
        abort(403)
    ensure_permission("terminal.login")


def target_data(account):
    person = g.db.get(Person, account.person_id)
    records = g.db.execute(select(TrainingRecord, TrainingVersion).join(TrainingVersion).where(
        TrainingRecord.person_id == person.id).order_by(TrainingRecord.expires_on.desc())).all()
    activities = [(a, activity_status(g.db, account, a)) for a in g.db.scalars(select(Activity).where(Activity.is_active.is_(True)))]
    return person, records, activities


@bp.get("/")
@bp.get("/terminal")
def home():
    return render_template("terminal/shell.html")


@bp.get("/terminal/poll")
def poll():
    if g.account:
        return jsonify(state="staff", html=render_template("terminal/staff_home.html"), csrf=cookie["csrf"],
            expires_in=min(g.auth_session.expires_at-now(), g.station.staff_idle_seconds-(now()-g.auth_session.last_seen_at)))
    scan = current_scan()
    if not scan:
        return jsonify(state="idle", html="", csrf=cookie["csrf"])
    account, person = scanned_account(scan)
    if not account:
        tag = g.db.get(NfcTag, scan.tag_id) if scan.tag_id else None
        owner = g.db.scalar(select(UserAccount).where(UserAccount.person_id == tag.person_id)) if tag and tag.is_active else None
        initial_password_required = bool(owner and owner.status == 'active' and account_setup_complete(owner)
                                        and owner.must_change_password)
        return jsonify(state="unknown", html=render_template("terminal/unknown.html",
            initial_password_required=initial_password_required), csrf=cookie["csrf"], expires_in=scan.expires_at-now())
    person, records, activities = target_data(account)
    can_login = allowed(g.permission_policy, account.role, "terminal.login")
    return jsonify(state="scan", html=render_template("terminal/scan.html", person=person, records=records,
        activities=activities, scan=scan, visit=open_visit(g.db, person.id), staff_login=can_login,
        record_status=record_status), csrf=cookie["csrf"], expires_in=scan.expires_at-now())


@bp.post("/api/scan")
def reader_scan():
    limit("terminal_scan", str(g.station_id), 600)
    body = request.get_json()
    try:
        request_id = str(UUID(body.get("request_id", "")))
        value = uid_digest(current_app.config["MAKERLAB_CONFIG"], body.get("uid", ""))
    except (ValueError, TypeError, AttributeError):
        abort(400)
    request_hash = digest(request_id)
    tag = g.db.scalar(select(NfcTag).where(NfcTag.uid_digest == value))
    scan = g.db.get(TerminalScan, g.station_id)
    if scan and scan.request_digest == request_hash:
        return jsonify(accepted=True, scan_nonce=scan.nonce, expires_at=scan.expires_at)
    if scan and scan.tag_id == (tag.id if tag else None) and now() - scan.scanned_at < 2:
        return jsonify(accepted=True, scan_nonce=scan.nonce, expires_at=scan.expires_at)
    if not scan:
        scan = TerminalScan(station_id=g.station_id)
        g.db.add(scan)
    scan.certificate_id, scan.tag_id, scan.request_digest = g.device_certificate.id, tag.id if tag else None, request_hash
    scan.nonce, scan.scanned_at, scan.expires_at = secrets.token_hex(24), now(), now()+g.station.display_seconds
    scan.action, scan.visit_id = None, None
    # A new card ends an old staff interaction, including in another browser tab.
    for row in g.db.scalars(select(TerminalSession).where(TerminalSession.station_id == g.station_id)):
        g.db.delete(row)
    return jsonify(accepted=True, scan_nonce=scan.nonce, expires_at=scan.expires_at)


def booking(scan, action):
    account, person = scanned_account(scan)
    if not account:
        abort(403)
    if scan.action:
        if scan.action != action:
            abort(409)
        return {"message": "This action was already processed.", "changed": False}
    visit, changed = book_visit(account, person, g.station, action)
    scan.action, scan.visit_id = action, visit.id if visit else None
    message = ("Arrival recorded." if action == "in" else "Departure recorded.") if changed else (
        "You already have an open visit. No second arrival was created." if action == "in" else
        "No open visit exists. No departure was recorded; contact the team if your arrival is missing.")
    return {"message": message, "changed": changed}


@bp.post("/api/attendance")
def attendance_action():
    body = request.get_json(silent=True) if request.is_json else request.form
    if not hasattr(body, "get"):
        abort(400)
    scan = current_scan()
    if not scan or not hmac.compare_digest(scan.nonce, str(body.get("scan_nonce", ""))):
        abort(409)
    action = body.get("action")
    if action not in ("in", "out"):
        abort(400)
    result = booking(scan, action)
    if request.is_json:
        return jsonify(result)
    flash(result["message"])
    return redirect(url_for("terminal.home"))


@bp.post("/api/reader-action")
def reader_action():
    # Physical buttons use the same short-lived scan nonce and explicit action.
    # A dedicated reader header does not replace mTLS; it only separates API use.
    if not request.is_json or request.headers.get("X-MakerLab-Reader") != "1":
        abort(400)
    return attendance_action()


@bp.post("/terminal/login")
def staff_login():
    scan = current_scan()
    if not scan or not hmac.compare_digest(scan.nonce, request.form.get("scan_nonce", "")):
        abort(403)
    account, _person = scanned_account(scan)
    limit("terminal_login", str(account.id if account else 0), 5)
    valid_password = check_password_hash(account.password_hash if account else DUMMY_HASH, request.form.get("password", ""))
    if not account or not valid_password or not allowed(g.permission_policy, account.role, "terminal.login"):
        audit("terminal.login_failed", result="denied")
        flash("Sign-in failed.", "error")
        return redirect(url_for("terminal.home"))
    raw = secrets.token_urlsafe(32)
    g.db.add(TerminalSession(session_digest=digest(raw), account_id=account.id, station_id=g.station_id,
        certificate_id=g.device_certificate.id, tag_id=scan.tag_id, scan_nonce=scan.nonce,
        created_at=now(), last_seen_at=now(), expires_at=now()+g.station.staff_max_seconds))
    cookie.clear()
    cookie.update(terminal_session=raw, csrf=secrets.token_urlsafe(32))
    g.account = account
    audit("terminal.login", account.id)
    return redirect(url_for("terminal.staff"))


@bp.post("/terminal/logout")
def staff_logout():
    if g.auth_session:
        audit("terminal.logout", g.account.id)
        g.db.delete(g.auth_session)
    scan = g.db.get(TerminalScan, g.station_id)
    if scan:
        scan.expires_at = 0
    cookie.clear()
    return redirect(url_for("terminal.home"))


@bp.post("/terminal/activity")
def activity():
    require_staff()
    return jsonify(active=True)


@bp.get("/terminal/staff")
def staff():
    require_staff()
    term = request.args.get("q", "").strip()[:100]
    rows = []
    if term:
        # Account scope is checked before any target details are returned.
        escaped = "%" + term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        candidates = g.db.execute(select(UserAccount, Person).join(Person, Person.id == UserAccount.person_id).where(
            Person.first_name.ilike(escaped, escape="\\") | Person.last_name.ilike(escaped, escape="\\") |
            UserAccount.email_normalized.ilike(escaped, escape="\\")).order_by(Person.last_name)).all()
        rows = [(a, p) for a, p in candidates if can(account_scope_permission(a))][:50]
    return render_template("terminal/staff.html", rows=rows, search=term)


@bp.route("/terminal/people/<int:account_id>", methods=["GET", "POST"])
def person(account_id):
    require_staff()
    target = target_account(account_id)
    if request.method == "POST":
        if target.id == g.account.id:
            abort(403)
        if target.status != "active" or not account_setup_complete(target) or target.must_change_password:
            abort(409)
        if request.form.get("confirmed") != "yes":
            abort(400)
        action = request.form.get("action")
        if action == "practice":
            ensure_permission("training.confirm_practice")
            attempt = get(TrainingAttempt, int_field("attempt_id"))
            version = get(TrainingVersion, attempt.training_version_id)
            if attempt.person_id != target.person_id:
                abort(404)
            if version.practice_workflow and version.requires_practice:
                abort(409, "Complete the personal instruction checklist in the portal.")
            if not available(attempt, version) or not online_ready(attempt, version) or not version.requires_practice or attempt.practice_confirmed_at:
                abort(409)
            attempt.practice_confirmed_at, attempt.practice_confirmed_by_account_id = utc_now(), g.account.id
            audit("training.practice_confirmed", target.id, changes={"attempt_id": attempt.id})
            complete(attempt, version)
        elif action in {"accept", "certificate_practice"}:
            ensure_permission("certificates.review")
            certificate = get(Certificate, int_field("certificate_id"))
            if certificate.person_id != target.person_id:
                abort(404)
            if certificate.deleted_at:
                abort(409)
            if action == "accept":
                if certificate.review_status != "pending":
                    abort(409)
                try:
                    completed = date.fromisoformat(request.form.get("completed_on", ""))
                    expires = date.fromisoformat(request.form.get("expires_on", ""))
                    if completed > today() or expires < completed:
                        raise ValueError()
                except ValueError:
                    abort(400)
                certificate.completed_on, certificate.expires_on = completed, expires
                certificate.review_status = "accepted"
                certificate.reviewed_at, certificate.reviewed_by_account_id = utc_now(), g.account.id
                audit("certificate.accepted", target.id, changes={"certificate_id": certificate.id})
            else:
                ensure_permission("training.confirm_practice")
                if get(TrainingVersion, certificate.training_version_id).practice_workflow:
                    abort(409, "Complete the personal instruction checklist in the portal.")
                if certificate.review_status != "accepted" or not certificate.requires_practice or certificate.practice_confirmed_at:
                    abort(409)
                certificate.practice_confirmed_at, certificate.practice_confirmed_by_account_id = utc_now(), g.account.id
                audit("certificate.practice_confirmed", target.id, changes={"certificate_id": certificate.id})
            create_record(certificate)
        else:
            abort(403)
        flash("Confirmation saved.")
        return redirect(url_for("terminal.person", account_id=target.id))
    person, records, activities = target_data(target)
    if not can("training.view_participants"):
        records, activities = [], []
    attempts = g.db.execute(select(TrainingAttempt, TrainingVersion).join(TrainingVersion).where(
        TrainingAttempt.person_id == person.id)).all() if can("training.view_participants") or can("training.confirm_practice") else []
    certificates = g.db.execute(select(Certificate, TrainingVersion).join(TrainingVersion).where(
        Certificate.person_id == person.id)).all() if can("certificates.review") else []
    return render_template("terminal/person.html", target=target, person=person, records=records,
        activities=activities, attempts=attempts, certificates=certificates, record_status=record_status,
        available=available, online_ready=online_ready)


def int_field(name):
    try:
        value = int(request.form.get(name, ""))
        if value < 1:
            raise ValueError()
        return value
    except ValueError:
        abort(400)


@bp.get("/terminal/certificates/<int:certificate_id>/file")
def certificate_file(certificate_id):
    require_staff()
    ensure_permission("certificates.review")
    certificate = get(Certificate, certificate_id)
    owner = g.db.scalar(select(UserAccount).where(UserAccount.person_id == certificate.person_id))
    if not owner:
        abort(404)
    target_account(owner.id)
    if certificate.deleted_at or certificate.data is None:
        abort(404)
    data = certificate.data
    g.db.commit()  # Rendering must not hold the shared SQLite writer lock.
    try:
        pages = render_pdf(data)
        page = int(request.args.get("page", "1"))
        if not 1 <= page <= len(pages):
            raise ValueError()
    except ValueError:
        abort(400)
    g.db.expire_all()
    g.station, g.device_certificate = terminal_identity(g.db, now())
    g.station_id = g.station.id
    g.permission_revision, g.permission_policy = load_policy(g.db)
    load_staff_session()
    require_staff()
    ensure_permission("certificates.review")
    certificate = get(Certificate, certificate_id)
    target_account(owner.id)
    if certificate.deleted_at or certificate.data is None:
        abort(404)
    return render_template("terminal/pdf.html", certificate=certificate, owner=owner, page=page, total=len(pages),
        page_image=base64.b64encode(pages[page-1]["image"]).decode())

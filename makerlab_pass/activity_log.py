"""Configurable file logs derived atomically from committed domain audit events.

New actions only need an audit() call. Add them to ACTION_GROUPS for individual
selection; unregistered actions follow the explicit other_actions switch.
File payloads use an allowlist, never arbitrary audit text or request values.
"""
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re

from flask import current_app, g, has_request_context, request
from sqlalchemy import delete, event, inspect, select
from sqlalchemy.orm import Session

from .models import ActivityLogEntry, AuditEvent, SystemSetting
from version import __version__

SETTINGS_KEY = "activity_log_settings"
STATUS_KEY = "activity_log_status"
ACTION_GROUPS = {
    "Sign-in and security": """login.succeeded login.failed session.logged_out session.expired
        password.changed password.reset_requested password.reset_completed password.reset_by_admin
        email.change_requested email.changed email.verified email.verification_requested
        access.denied auth.rate_limited csrf.denied permissions.invalid request.too_large""".split(),
    "Accounts": """account.registered account.created account.approved account.blocked account.unblocked
        account.deleted account.profile_changed account.role_changed account.conflict account.language_changed
        account.address_changed account.avatar_changed account.avatar_deleted account.first_steps_dismissed""".split(),
    "Training and instruction": """training.created training.archived training.reactivated training.defaults_changed
        training_version.created training_version.updated training_version.published training_version.archived
        training.pdf_uploaded training.pdf_rejected training.asset_uploaded training.asset_deleted
        training.assigned training.access_paused training.access_denied training.started training.page_read
        training.reading_confirmed training.quiz_passed training.quiz_failed training.completed
        training.checklist_uploaded training.practice_draft_saved training.practice_documented
        training.practice_participant_confirmed training.practice_correction_started training.practice_confirmed
        training.staff_confirmed training.in_person_recorded training_record.revoked training.record_revoked
        appointment.created appointment.updated appointment.cancelled appointment.booked appointment.unbooked
        appointment.draft_saved appointment.conducted""".split(),
    "Certificates": """certificate.uploaded certificate.upload_rejected certificate.accepted certificate.rejected
        certificate.practice_confirmed certificate.deleted certificate.file_deleted certificate.policy_changed activity.changed""".split(),
    "Cards, stations and attendance": """nfc.assigned nfc.transferred nfc.activated nfc.blocked nfc.deleted
        nfc.label_changed nfc.scan_started nfc.scan_cancelled nfc.station_key_issued nfc.station_key_revoked
        nfc.http_test_changed kiosk.key_issued kiosk.key_revoked station.changed station.certificate_registered
        station.certificate_revoked terminal.login terminal.login_failed terminal.logout terminal.session_expired
        terminal.csrf_denied attendance.arrived attendance.departed attendance.corrected attendance.added""".split(),
    "Email and messages": """account_mail.sent account_mail.failed account_mail.cancelled mail.sent mail.failed
        mail.test_sent mail.test_failed mail.test_requested mail.test_cancelled mail.retry_requested
        notification.queued notification.cancelled chat_notification.queued chat_notification.cancelled
        conversation.created chat.message_sent chat.message_read chat.history_deleted chat.access_denied chat.deletion_denied""".split(),
    "Administration and diagnostics": """permissions.changed session_settings.changed allowed_domains.changed
        default_organization.changed organization.created organization.changed study_program.created study_program.changed
        mail_settings.changed notification_rule.changed chat_notification_settings.changed webpage_links.changed
        logs.settings_changed logs.downloaded backup.exported backup.imported backup.import_denied backup.downloaded request.failed""".split(),
}
ACTIONS = frozenset(action for group in ACTION_GROUPS.values() for action in group)
LABELS = {
    "login.succeeded": "User signed in", "login.failed": "Sign-in failed",
    "session.logged_out": "User signed out", "account.created": "User created",
    "account.registered": "User registered", "password.reset_by_admin": "Password reset by administrator",
    "password.reset_requested": "Password reset requested", "password.reset_completed": "Password reset completed",
    "training.started": "Training started", "training.completed": "Training completed",
    "training.practice_documented": "Instruction confirmed by staff",
    "training.practice_participant_confirmed": "Instruction confirmed by participant",
    "request.failed": "Failed requests and server errors",
}
FILE_PATTERN = re.compile(r"activity-(\d{4}-\d{2}-\d{2})\.jsonl")


def settings_from(raw):
    if raw is None:
        return {"revision": 0, "retention_days": 30, "actions": sorted(ACTIONS), "other_actions": True}
    return json.loads(raw)


def load_settings(db):
    return settings_from(db.scalar(select(SystemSetting.value_json).where(SystemSetting.key == SETTINGS_KEY)))


def safe_details(changes):
    """Only typed references/counts/flags and specifically approved enums."""
    result = {}
    if not isinstance(changes, dict):
        return result
    for key, value in list(changes.items())[:40]:
        if not isinstance(key, str):
            continue
        if (key.endswith(("_id", "_ids")) or key in {
                "revision", "pages", "bytes", "score", "passed", "must_change_password",
                "initial_password_replaced", "enabled", "other_actions", "retention_days", "status_code", "duration_ms",
                "self_instruction_test", "max_participants"}):
            if type(value) in (int, bool) or value is None:
                result[key] = value
            elif isinstance(value, list) and all(type(item) is int for item in value):
                result[key] = value[:100]
        elif key in {"old_role", "new_role", "creation_method"} and isinstance(value, str) and value in {
                "participant", "hiwi", "staff", "admin", "system_admin", "manual", "invite"}:
            result[key] = value
        elif key == "exception_type" and isinstance(value, str) and re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]{0,79}", value):
            result[key] = value
        elif key in {"actions", "old_actions"} and isinstance(value, list) and all(item in ACTIONS for item in value):
            result[key] = value
        elif key == "trace" and isinstance(value, list):
            result[key] = [{"file": row["file"], "function": row["function"], "line": row["line"]}
                for row in value[:12] if isinstance(row, dict)
                and re.fullmatch(r"[A-Za-z_0-9.-]{1,100}", str(row.get("file", "")))
                and re.fullmatch(r"[A-Za-z_0-9<>]{1,100}", str(row.get("function", "")))
                and type(row.get("line")) is int]
    return result


def enqueue_event(connection, item):
    # This insert shares the domain transaction, including savepoint rollback.
    settings = settings_from(connection.scalar(select(SystemSetting.value_json).where(SystemSetting.key == SETTINGS_KEY)))
    selected = item.action in settings["actions"] if item.action in ACTIONS else settings["other_actions"]
    if item.action == "logs.settings_changed":
        selected = True  # Preserve who changed the logging policy, even when disabled.
    if not selected:
        return
    timestamp = datetime.fromisoformat(item.created_at).astimezone(timezone.utc)
    payload = dict(timestamp=timestamp.isoformat(), version=__version__, audit_id=item.id,
                   action=item.action, result=item.result, actor_account_id=item.actor_account_id,
                   target_account_id=item.target_account_id, station_id=item.actor_station_id,
                   request_id=item.request_id, details=safe_details(json.loads(item.changes_json) if item.changes_json else {}))
    if has_request_context():
        payload.update(endpoint=request.endpoint, method=request.method,
                       surface=current_app.config["MAKERLAB_SURFACE"])
    connection.execute(ActivityLogEntry.__table__.insert().values(
        day=timestamp.date().isoformat(), payload_json=json.dumps(payload, ensure_ascii=False)))


@event.listens_for(AuditEvent, "after_insert")
def audit_inserted(_mapper, connection, item):
    enqueue_event(connection, item)


def log_directory(config):
    directory = Path(config["data_dir"]) / "activity-logs"
    if directory.is_symlink():
        raise OSError("Activity log directory must not be a symlink")
    return directory


def private_open(path, flags):
    if path.is_symlink():
        raise OSError("Activity log file must not be a symlink")
    return os.open(path, flags | getattr(os, "O_NOFOLLOW", 0), 0o600)


@contextmanager
def export_lock(directory):
    with os.fdopen(private_open(directory / ".export.lock", os.O_CREAT | os.O_RDWR), "r+b") as lock:
        if os.name == "nt":
            import msvcrt
            if not lock.read(1):
                lock.write(b"\0")
                lock.flush()
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            if os.name == "nt":
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def append_entries(path, rows):
    """Recover an interrupted append; avoid duplicates after fsync/DB-ack crash."""
    with os.fdopen(private_open(path, os.O_CREAT | os.O_RDWR), "r+b") as output:
        end = output.seek(0, os.SEEK_END)
        output.seek(max(0, end - 65536))
        tail = output.read()
        if tail and not tail.endswith(b"\n"):
            # Only fully terminated JSON records are acknowledged.
            removed = len(tail) - (tail.rfind(b"\n") + 1)
            end -= removed
            output.truncate(end)
            tail = tail[:-removed]
        last_id = json.loads(tail.splitlines()[-1])["log_id"] if tail else 0
        output.seek(end)
        for row in rows:
            if row.id > last_id:
                payload = json.loads(row.payload_json)
                payload["log_id"] = row.id
                output.write((json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8"))
        output.flush()
        os.fsync(output.fileno())


def set_status(db, value):
    row = db.scalar(select(SystemSetting).where(SystemSetting.key == STATUS_KEY))
    if row:
        row.value_json = json.dumps({**json.loads(row.value_json), **value})
    else:
        db.add(SystemSetting(key=STATUS_KEY, value_json=json.dumps(value)))


def process_logs(engine, config, *, timestamp=None, limit=1000):
    """Run from the independent minute timer, including on quiet days."""
    timestamp = timestamp or datetime.now(timezone.utc)
    today = timestamp.astimezone(timezone.utc).date()
    directory = log_directory(config)
    directory.mkdir(mode=0o700, exist_ok=True)
    with export_lock(directory):
        try:
            with Session(engine) as db:
                settings = load_settings(db)
            cutoff = (today - timedelta(days=settings["retention_days"])).isoformat()
            for path in directory.iterdir():
                match = FILE_PATTERN.fullmatch(path.name)
                if match and not path.is_symlink() and path.is_file():
                    try:
                        day = date.fromisoformat(match[1]).isoformat()
                    except ValueError:
                        continue
                    if day < cutoff:
                        path.unlink()
            with Session(engine) as db:
                db.execute(delete(ActivityLogEntry).where(ActivityLogEntry.day < cutoff))
                db.commit()
                rows = db.scalars(select(ActivityLogEntry).order_by(ActivityLogEntry.id).limit(limit)).all()
                db.expunge_all()
            days = {row.day for row in rows} | {today.isoformat()}
            for day in sorted(days):
                append_entries(directory / f"activity-{day}.jsonl", [row for row in rows if row.day == day])
            if os.name != "nt":
                descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(descriptor)
                finally:
                    os.close(descriptor)
            with Session(engine) as db:
                if rows:
                    db.execute(delete(ActivityLogEntry).where(ActivityLogEntry.id.in_([row.id for row in rows])))
                set_status(db, {"last_success": timestamp.isoformat(), "error": None, "exported": len(rows)})
                db.commit()
            return len(rows)
        except (OSError, ValueError, KeyError) as error:
            with Session(engine) as db:
                set_status(db, {"error": type(error).__name__})
                db.commit()
            raise


def init_app(app):
    """Record failures after domain rollback without logging request bodies/URLs."""
    from flask import got_request_exception
    import secrets
    import time
    from sqlalchemy.exc import SQLAlchemyError

    @app.before_request
    def request_started():
        g.log_started = time.monotonic()
        if not getattr(g, "request_id", None):
            g.request_id = secrets.token_hex(16)

    def capture_exception(_sender, exception, **_extra):
        import traceback
        g.log_exception_type = type(exception).__name__
        g.log_trace = [{"file": Path(frame.filename).name, "function": frame.name, "line": frame.lineno}
                       for frame in traceback.extract_tb(exception.__traceback__)[-12:]]
    got_request_exception.connect(capture_exception, app, weak=False)

    def safe_exception_log(exc_info):
        # Flask's default includes the URL and exception message, which can
        # contain reset tokens, submitted values or SMTP credentials.
        app.logger.error("Unhandled %s; request_id=%s", exc_info[0].__name__,
                         getattr(g, "request_id", None))
    app.log_exception = safe_exception_log

    @app.after_request
    def request_finished(response):
        response.headers["X-Request-ID"] = g.request_id
        # Header/context helpers can reload expired ORM attributes after the
        # domain commit, opening another BEGIN IMMEDIATE. Release that read
        # transaction before the independent failure-event transaction.
        if hasattr(g, "db"):
            g.db.close()
        if response.status_code >= 400:
            try:
                # All blueprint after_request commit/rollback hooks run first.
                with Session(app.extensions["makerlab_engine"]) as db:
                    account = getattr(g, "account", None)
                    # Technical request telemetry belongs to the expiring file
                    # queue, not the permanent domain audit history.
                    enqueue_event(db.connection(), AuditEvent(action="request.failed", result="failure", request_id=g.request_id,
                        created_at=datetime.now(timezone.utc).isoformat(),
                        actor_account_id=inspect(account).identity[0] if account else None,
                        actor_station_id=getattr(g, "station_id", None), changes_json=json.dumps({
                            "status_code": response.status_code,
                            "duration_ms": int((time.monotonic() - g.log_started) * 1000),
                            "exception_type": getattr(g, "log_exception_type", None),
                            "trace": getattr(g, "log_trace", [])})))
                    db.commit()
            except SQLAlchemyError:
                app.logger.error("Activity log unavailable; request_id=%s", g.request_id)
        return response

"""Shared SMTP configuration, encrypted outbox and expiry planning. No web scheduler."""
import base64
from datetime import datetime
from email.message import EmailMessage
from email.utils import formataddr
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import smtplib
import ssl
import time
from zoneinfo import ZoneInfo

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .models import AuditEvent, SystemSetting, UserAccount, utc_now
from .certificate_models import MailOutbox, NotificationJob
from .training_models import Training, TrainingRecord, TrainingVersion
from .data_keys import data_secret

SMTP_KEY = "smtp_settings"
RULE_KEY = "notification_rules"
DEFAULT_RULE = {"enabled": False, "thresholds": [30], "send_after": "08:00", "timezone": "Europe/Berlin"}


def cipher(config):
    # Separate encryption key from the existing root-managed application secret.
    key = hmac.new(data_secret(config).encode(), b"makerlab-mail-encryption-v1", hashlib.sha256).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def encrypt(config, value):
    return cipher(config).encrypt(json.dumps(value).encode()).decode()


def decrypt(config, value):
    try:
        return json.loads(cipher(config).decrypt(value.encode()))
    except (InvalidToken, ValueError, UnicodeError):
        raise ValueError("Encrypted mail data could not be opened; check the runtime secret.") from None


def read_setting(db, key, default=None):
    value = db.scalar(select(SystemSetting.value_json).where(SystemSetting.key == key))
    return json.loads(value) if value is not None else default


def write_setting(db, key, value):
    row = db.scalar(select(SystemSetting).where(SystemSetting.key == key))
    if row:
        row.value_json = json.dumps(value)
    else:
        db.add(SystemSetting(key=key, value_json=json.dumps(value)))


def effective_mail(db, config, for_test=False, with_password=True):
    saved = read_setting(db, SMTP_KEY)
    if saved is None:
        return dict(config["account_mail"])
    if not saved["enabled"] and not for_test:
        return {"transport": "disabled"}
    values = {key: saved[key] for key in ("host", "port", "transport", "username", "from_address", "from_name", "reply_to")}
    if with_password:
        values["password"] = decrypt(config, saved["secret_ciphertext"]) if saved.get("secret_ciphertext") else ""
    return values


def smtp_deliver(message, settings):
    if (settings["transport"] not in {"plain", "starttls", "tls"}
            or settings["transport"] == "plain" and (settings.get("username") or settings.get("password"))):
        raise smtplib.SMTPNotSupportedError("Invalid SMTP transport or authentication on an unencrypted relay")
    options = dict(host=settings["host"], port=settings["port"], timeout=20)
    context = ssl.create_default_context()
    client = (smtplib.SMTP_SSL(**options, context=context) if settings["transport"] == "tls"
              else smtplib.SMTP(**options))
    with client:
        if settings["transport"] == "starttls":
            client.ehlo()
            client.starttls(context=context)
            client.ehlo()
        if settings.get("username"):
            client.login(settings["username"], settings["password"])
        client.send_message(message, from_addr=settings["from_address"])


def deliver(message, settings, config, identifier):
    if settings["transport"] == "file":
        directory = Path(config["data_dir"]) / "test-mail"
        directory.mkdir(mode=0o700, exist_ok=True)
        descriptor = os.open(directory / f"outbox-{identifier}-{secrets.token_hex(12)}.eml",
                             os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(descriptor, "wb") as output:
            output.write(message.as_bytes())
    else:
        smtp_deliver(message, settings)


def message_headers(message, settings):
    message["From"] = formataddr((settings.get("from_name", ""), settings["from_address"]))
    if settings.get("reply_to"):
        message["Reply-To"] = settings["reply_to"]


def rule_for(db, training_id=None):
    rules = read_setting(db, RULE_KEY, {"revision": 0, "global": DEFAULT_RULE, "overrides": {}})
    return rules["overrides"].get(str(training_id), rules["global"])


def local_now(rule):
    return datetime.now(ZoneInfo(rule["timezone"]))


def effective_records(db, person_id=None):
    """One latest nonrevoked record per person/type, including expired dates for views."""
    query = select(TrainingRecord).where(TrainingRecord.revoked_at.is_(None))
    if person_id is not None:
        query = query.where(TrainingRecord.person_id == person_id)
    result = {}
    for record in db.scalars(query):
        key = (record.person_id, record.training_id)
        previous = result.get(key)
        if previous is None or (record.expires_on, record.id) > (previous.expires_on, previous.id):
            result[key] = record
    return result


def queue(db, config, account, template, payload):
    item = MailOutbox(recipient_account_id=account.id, template_key=template,
        payload_ciphertext=encrypt(config, {**payload, "recipient": account.email_normalized}),
        message_id=f"<makerlab-{secrets.token_hex(24)}@makerlab.invalid>")
    db.add(item)
    db.flush()
    return item


def prepare_reminders(engine, config):
    count = 0
    with Session(engine.execution_options(sqlite_immediate=True)) as db:
        if effective_mail(db, config, with_password=False)["transport"] == "disabled":
            return 0
        accounts = {a.person_id: a for a in db.scalars(select(UserAccount).where(
            UserAccount.status == "active", UserAccount.email_verified_at.is_not(None)))}
        for (person_id, training_id), record in effective_records(db).items():
            account = accounts.get(person_id)
            module = db.get(Training, training_id)
            rule = rule_for(db, training_id)
            current = local_now(rule)
            days = (record.expires_on - current.date()).days
            if (not account or module.status != "active" or not rule["enabled"] or days < 0
                    or current.strftime("%H:%M") < rule["send_after"]):
                continue
            due = [threshold for threshold in rule["thresholds"] if days <= threshold]
            if not due:
                continue
            threshold = min(due)
            existing = db.scalar(select(NotificationJob).where(NotificationJob.person_id == person_id,
                NotificationJob.training_id == training_id, NotificationJob.effective_expires_on == record.expires_on,
                NotificationJob.threshold_days <= threshold).order_by(NotificationJob.threshold_days))
            if existing and (existing.threshold_days != threshold or db.get(MailOutbox, existing.outbox_id).status != "cancelled"):
                continue
            item = queue(db, config, account, "expiry", {"training_id": training_id,
                "expires_on": record.expires_on.isoformat(), "threshold": threshold})
            if existing:
                existing.outbox_id = item.id
            else:
                db.add(NotificationJob(person_id=person_id, training_id=training_id,
                    effective_expires_on=record.expires_on, threshold_days=threshold, outbox_id=item.id))
            db.add(AuditEvent(action="notification.queued", target_account_id=account.id,
                changes_json=json.dumps({"outbox_id": item.id, "training_id": training_id})))
            count += 1
        db.commit()
    return count


def reminder_state(db, account, payload):
    module = db.get(Training, payload["training_id"])
    rule = rule_for(db, payload["training_id"])
    current = local_now(rule)
    record = effective_records(db, account.person_id).get((account.person_id, payload["training_id"]))
    if (not module or module.status != "active" or not rule["enabled"] or not record
            or record.expires_on.isoformat() != payload["expires_on"] or record.expires_on < current.date()
            or payload["threshold"] not in rule["thresholds"]):
        return "cancel"
    if current.strftime("%H:%M") < rule["send_after"]:
        return "defer"
    return "send"


def send_outbox(engine, config, limit=20):
    if not 1 <= limit <= 100:
        raise ValueError("Mail limit must be between 1 and 100")
    count = 0
    for _ in range(limit):
        timestamp = int(time.time())
        with Session(engine.execution_options(sqlite_immediate=True)) as db:
            saved = read_setting(db, SMTP_KEY)
            # Test messages may use a saved, disabled SMTP configuration.
            query = select(MailOutbox).where(or_(
                (MailOutbox.status == "queued") & (MailOutbox.next_attempt_at <= timestamp),
                (MailOutbox.status == "sending") & (MailOutbox.lease_until <= timestamp)))
            normal_settings = effective_mail(db, config)
            if normal_settings["transport"] == "disabled":
                query = query.where(MailOutbox.template_key == "test")
            item = db.scalar(query.order_by(MailOutbox.id))
            if item is None:
                break
            payload = decrypt(config, item.payload_ciphertext)
            account = db.get(UserAccount, item.recipient_account_id) if item.recipient_account_id else None
            chat_first, chat_due = None, None
            stale = (not account or account.status != "active" or not account.email_verified_at
                     or account.email_normalized != payload["recipient"])
            if item.template_key == "test":
                stale = stale or not saved or saved["revision"] != payload["revision"] or account.role != "system_admin"
                settings = effective_mail(db, config, for_test=True)
                state = "send"
            elif item.template_key == "chat":
                from .chat import chat_delivery_state
                settings = normal_settings
                state, chat_first, chat_due = ("cancel", None, None) if stale else chat_delivery_state(db, account, payload, timestamp)
            else:
                settings = normal_settings
                state = "cancel" if stale else reminder_state(db, account, payload)
            if stale or state == "cancel":
                item.status = "cancelled"
                item.lease_token, item.lease_until = None, 0
                db.add(AuditEvent(action="chat_notification.cancelled" if item.template_key == "chat" else "notification.cancelled",
                                  target_account_id=account.id if account else None))
                db.commit()
                continue
            if state == "defer":
                item.status, item.next_attempt_at = "queued", chat_due if item.template_key == "chat" else timestamp + 1800
                item.lease_token, item.lease_until = None, 0
                db.commit()
                continue
            if item.attempt_count >= 5:
                item.status, item.last_error_code = "failed", "attempts_exhausted"
                db.commit()
                continue
            message = EmailMessage()
            message_headers(message, {"from_address": "makerlab@localhost.invalid", **settings})
            message["To"], message["Message-ID"] = payload["recipient"], item.message_id
            if item.template_key == "test":
                message["Subject"] = "MakerLab Pass: SMTP test"
                message.set_content("This is a test of your saved MakerLab Pass SMTP configuration.\n")
            elif item.template_key == "chat":
                message["Subject"] = "MakerLab Pass: unread messages"
                message.set_content("You have unread messages in MakerLab Pass. Sign in to view the conversation.\n\n"
                    + config["public_url"] + f"/messages/{payload['conversation_id']}?focus={chat_first}#message-{chat_first}\n")
            else:
                course = db.scalar(select(TrainingVersion).where(TrainingVersion.training_id == payload["training_id"])
                                   .order_by(TrainingVersion.version_number.desc()))
                record = effective_records(db, account.person_id)[(account.person_id, payload["training_id"])]
                days = (record.expires_on - local_now(rule_for(db, payload["training_id"])).date()).days
                message["Subject"] = "MakerLab Pass: training expires soon"
                message.set_content(f"{course.title}\nValid through {payload['expires_on']} ({days} days remaining).\n"
                    "Repeat the training or submit a new external certificate where permitted. "
                    "Any required personal instruction must be confirmed by the team.\n\n"
                    + config["public_url"] + f"/training#training-{payload['training_id']}\n")
            item.status, item.lease_token, item.lease_until = "sending", secrets.token_hex(24), timestamp + 300
            item.attempt_count += 1
            item_id, lease, template = item.id, item.lease_token, item.template_key
            db.commit()
        error = None
        try:
            deliver(message, settings, config, item_id)
        except (OSError, smtplib.SMTPException):
            error = "delivery_failed"
        with Session(engine.execution_options(sqlite_immediate=True)) as db:
            item = db.get(MailOutbox, item_id)
            if not item or item.status != "sending" or item.lease_token != lease:
                continue
            item.last_error_code = error
            item.lease_token, item.lease_until = None, 0
            if error:
                item.status = "failed" if item.attempt_count >= 5 else "queued"
                item.next_attempt_at = int(time.time()) + (60, 300, 1800, 7200)[min(item.attempt_count - 1, 3)]
            else:
                item.status, item.sent_at = "sent", utc_now()
                if template == "chat":
                    from .chat import mark_chat_notified
                    mark_chat_notified(db, item.id, int(time.time()))
                count += 1
            if template == "test":
                saved = read_setting(db, SMTP_KEY)
                if saved and saved["revision"] == payload["revision"]:
                    saved["last_test_result"] = "failed" if error else "accepted"
                    saved["last_test_at"] = utc_now()
                    write_setting(db, SMTP_KEY, saved)
            db.add(AuditEvent(action=("mail.test_failed" if error else "mail.test_sent") if template == "test"
                             else ("mail.failed" if error else "mail.sent"),
                             target_account_id=item.recipient_account_id, result="failure" if error else "success"))
            db.commit()
    return count

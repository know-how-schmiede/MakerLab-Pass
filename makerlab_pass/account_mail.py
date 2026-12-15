"""Bounded account-email delivery, independent of web workers and future reminders."""
from email.message import EmailMessage
import os
from pathlib import Path
import secrets
import smtplib
import ssl
import time

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .accounts import bearer
from .models import AccountMail, AccountToken, AuditEvent, UserAccount
from .notifications import effective_mail, message_headers


def send_mail(engine, config, limit=20):
    if not 1 <= limit <= 100:
        raise ValueError("Mail limit must be between 1 and 100")
    with Session(engine) as db:
        settings = effective_mail(db, config)
    if settings["transport"] == "disabled":
        return 0
    count = 0
    for _ in range(limit):
        timestamp = int(time.time())
        with Session(engine.execution_options(sqlite_immediate=True)) as db:
            job = db.scalar(select(AccountMail).where(or_(
                (AccountMail.status == "queued") & (AccountMail.next_attempt_at <= timestamp),
                (AccountMail.status == "sending") & (AccountMail.lease_until <= timestamp)
            )).order_by(AccountMail.id))
            if not job:
                break
            token = db.get(AccountToken, job.token_id)
            account = db.get(UserAccount, token.account_id)
            stale = (token.used_at or token.revoked_at or token.expires_at <= timestamp
                     or not account or account.status == "blocked"
                     or (token.purpose == "verify" and account.email_verified_at))
            if stale:
                job.status = "cancelled"
                db.add(AuditEvent(action="account_mail.cancelled", target_account_id=account.id if account else None))
                db.commit()
                continue
            if job.attempts >= 5:
                job.status, job.last_error_code = "failed", "attempts_exhausted"
                job.lease_token, job.lease_until = None, 0
                db.add(AuditEvent(action="account_mail.failed", target_account_id=account.id, result="failure"))
                db.commit()
                continue
            job.status, job.lease_token = "sending", secrets.token_hex(24)
            job.lease_until = timestamp + 300
            job.attempts += 1
            job_id, lease, account_id = job.id, job.lease_token, account.id
            recipient = token.pending_email or account.email_normalized
            link = config["public_url"] + "/account/token/" + bearer(config, token.nonce)
            message = EmailMessage()
            message_headers(message, {"from_address": "makerlab@localhost.invalid", **settings})
            message["To"] = recipient
            message["Subject"] = "MakerLab Pass: " + {
                "reset": "reset your password", "verify": "confirm your email address",
                "email_change": "confirm your new email address"}[token.purpose]
            message["Message-ID"] = f"<makerlab-account-{job.id}-{token.nonce[:16]}@makerlab.invalid>"
            message.set_content("Use this link to continue. Confirm the action on the page.\n\n" + link
                + "\n\nIf you did not request this, ignore this email. The link expires automatically.\n")
            db.commit()
        error = None
        try:
            if settings["transport"] == "file":
                directory = Path(config["data_dir"]) / "test-mail"
                directory.mkdir(mode=0o700, exist_ok=True)
                destination = directory / f"account-{job_id}-{lease}.eml"
                fd = os.open(destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                with os.fdopen(fd, "wb") as output:
                    output.write(message.as_bytes())
            else:
                if (settings["transport"] not in {"plain", "starttls", "tls"}
                        or settings["transport"] == "plain" and (settings.get("username") or settings.get("password"))):
                    raise smtplib.SMTPNotSupportedError("Invalid SMTP transport or authentication on an unencrypted relay")
                options = dict(host=settings["host"], port=settings["port"], timeout=20)
                context = ssl.create_default_context()
                if settings["transport"] == "tls":
                    client = smtplib.SMTP_SSL(**options, context=context)
                else:
                    client = smtplib.SMTP(**options)
                with client:
                    if settings["transport"] == "starttls":
                        client.ehlo()
                        client.starttls(context=context)
                        client.ehlo()
                    if settings.get("username"):
                        client.login(settings["username"], settings["password"])
                    client.send_message(message)
        except (OSError, smtplib.SMTPException):
            error = "delivery_failed"
        with Session(engine.execution_options(sqlite_immediate=True)) as db:
            job = db.get(AccountMail, job_id)
            if not job or job.lease_token != lease or job.status != "sending":
                continue
            job.last_error_code = error
            job.lease_token, job.lease_until = None, 0
            if error:
                job.status = "failed" if job.attempts >= 5 else "queued"
                job.next_attempt_at = int(time.time()) + (60, 300, 1800, 7200)[min(job.attempts - 1, 3)]
            else:
                job.status = "sent"
                count += 1
            # A concurrent deletion must not recreate its account reference.
            target = account_id if db.get(UserAccount, account_id) else None
            db.add(AuditEvent(action="account_mail.failed" if error else "account_mail.sent",
                              target_account_id=target, result="failure" if error else "success"))
            db.commit()
    return count

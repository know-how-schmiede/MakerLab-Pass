"""SMTP administration and notification rules on the shared permissions matrix."""
import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from flask import abort, current_app, flash, g, redirect, render_template, request, url_for
from sqlalchemy import select

from .accounts import (bp, audit, can, email, ensure_permission, limit, require, set_setting, setting,
                       account_scope_permission, target_account)
from .certificate_models import MailOutbox
from .models import AccountMail, AccountToken, UserAccount, utc_now
from .notifications import (SMTP_KEY, RULE_KEY, DEFAULT_RULE, encrypt, queue)
from .training import get, number, text_value
from .training_models import Training


def smtp_values(saved):
    values = {"host": text_value("host", 253), "port": number("port", 1, 65535),
        "transport": request.form.get("transport"), "username": text_value("username", 254, False),
        "from_name": text_value("from_name", 100, False), "from_address": email(request.form.get("from_address", "")),
        "reply_to": email(request.form["reply_to"]) if request.form.get("reply_to", "").strip() else ""}
    if (values["transport"] not in {"plain", "starttls", "tls"} or not re.fullmatch(r"[A-Za-z0-9._:-]+", values["host"])
            or any(ord(c) < 32 or ord(c) == 127 for key in ("username", "from_name") for c in values[key])):
        raise ValueError("Enter a valid SMTP host and transport; control characters are not permitted.")
    secret = saved.get("secret_ciphertext", "")
    supplied = request.form.get("password", "")
    if request.form.get("remove_password") == "yes":
        secret = ""
    elif supplied:
        if len(supplied) > 1024:
            raise ValueError("SMTP password is too long.")
        secret = encrypt(current_app.config["MAKERLAB_CONFIG"], supplied)
    if values["transport"] == "plain" and (values["username"] or secret):
        raise ValueError("Clear the username and remove the stored password to use unencrypted SMTP.")
    if values["username"] and not secret:
        raise ValueError("Enter a password for SMTP authentication, or clear the username for a relay.")
    return {**values, "secret_ciphertext": secret}


def check_revision(expected):
    if len(request.form.getlist("revision")) != 1 or number("revision", 0, 999999999) != expected:
        abort(409, "Settings changed in another session. Reload before saving.")


def parse_rule():
    raw = request.form.get("thresholds", "").split(",")
    if (not 1 <= len(raw) <= 12 or any(not re.fullmatch(r"\s*[0-9]{1,3}\s*", value) for value in raw)):
        raise ValueError("Enter up to 12 reminder thresholds, separated by commas (1–365 days).")
    thresholds = sorted({int(value) for value in raw}, reverse=True)
    if not all(1 <= value <= 365 for value in thresholds):
        raise ValueError("Reminder thresholds must be between 1 and 365 days.")
    send_after = request.form.get("send_after", "")
    if not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", send_after):
        raise ValueError("Enter a time in HH:MM format.")
    timezone = request.form.get("timezone", "")
    try:
        ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError("Enter a valid timezone, for example Europe/Berlin.") from None
    return {"enabled": request.form.get("enabled") == "yes", "thresholds": thresholds,
            "send_after": send_after, "timezone": timezone}


@bp.route("/admin/settings/email", methods=["GET", "POST"])
@require()
def mail_settings():
    if not any(can(p) for p in ("mail.configure", "mail.status", "notifications.global", "notifications.training")):
        abort(403)
    saved = setting(SMTP_KEY) or {"revision": 0, "enabled": False, "host": "", "port": 587,
        "transport": "starttls", "username": "", "from_name": "MakerLab Pass", "from_address": "",
        "reply_to": "", "secret_ciphertext": "", "last_test_result": "not tested", "last_test_at": ""}
    rules = setting(RULE_KEY) or {"revision": 0, "global": DEFAULT_RULE.copy(), "overrides": {}}
    if request.method == "POST":
        action = request.form.get("action")
        try:
            if action in {"smtp", "test", "enable", "disable"}:
                ensure_permission("mail.configure")
                check_revision(saved["revision"])
                if action == "smtp":
                    values = smtp_values(saved)
                    saved.update(values, revision=saved["revision"] + 1, enabled=False,
                                 last_test_result="not tested", last_test_at="", updated_at=utc_now())
                    set_setting(SMTP_KEY, saved)
                    for pending in g.db.scalars(select(MailOutbox).where(MailOutbox.template_key == "test",
                            MailOutbox.status.in_(["queued", "sending"]))):
                        pending.status, pending.lease_token, pending.lease_until = "cancelled", None, 0
                        audit("mail.test_cancelled", changes={"outbox_id": pending.id})
                    audit("mail_settings.changed", changes={"revision": saved["revision"],
                        "secret_changed": bool(request.form.get("password")),
                        "secret_removed": request.form.get("remove_password") == "yes"})
                    flash("SMTP settings saved. Send a test email before enabling delivery.")
                elif action == "test":
                    if not saved["revision"]:
                        raise ValueError("Save SMTP settings before sending a test.")
                    if not g.account.email_verified_at:
                        raise ValueError("A test can only be sent to your verified account address.")
                    limit("smtp_test", str(g.account.id), 3)
                    # The fixed own recipient prevents arbitrary-address test spam.
                    if not g.db.scalar(select(MailOutbox.id).where(MailOutbox.template_key == "test",
                            MailOutbox.status.in_(["queued", "sending"]))):
                        queue(g.db, current_app.config["MAKERLAB_CONFIG"], g.account, "test", {"revision": saved["revision"]})
                        audit("mail.test_requested")
                    flash("Test queued for your verified address. Refresh this page after the mail worker runs.")
                else:
                    if action == "enable" and saved["last_test_result"] != "accepted":
                        raise ValueError("Wait for a successful SMTP test before enabling delivery.")
                    saved["enabled"] = action == "enable"
                    set_setting(SMTP_KEY, saved)
                    audit("mail_settings.changed", changes={"enabled": saved["enabled"]})
                    flash("Email delivery enabled." if saved["enabled"] else "Email delivery disabled.")
            elif action in {"rule", "inherit"}:
                module_id = number("training_id", 0, 999999999)
                ensure_permission("notifications.training" if module_id else "notifications.global")
                if module_id:
                    get(Training, module_id)
                check_revision(rules["revision"])
                if action == "inherit":
                    if not module_id:
                        abort(400)
                    rules["overrides"].pop(str(module_id), None)
                elif module_id:
                    rules["overrides"][str(module_id)] = parse_rule()
                else:
                    rules["global"] = parse_rule()
                rules["revision"] += 1
                set_setting(RULE_KEY, rules)
                audit("notification_rule.changed", changes={"training_id": module_id, "revision": rules["revision"]})
                flash("Reminder rule saved.")
            elif action == "retry":
                ensure_permission("mail.retry")
                item_id = number("item_id", 1, 999999999)
                kind = request.form.get("kind")
                if kind not in {"account", "outbox"}:
                    abort(400)
                item = get(AccountMail if kind == "account" else MailOutbox, item_id)
                recipient_id = get(AccountToken, item.token_id).account_id if kind == "account" else item.recipient_account_id
                if recipient_id is not None:
                    target_account(recipient_id)
                if kind == "outbox" and item.template_key == "test":
                    ensure_permission("mail.configure")
                if item.status != "failed":
                    abort(409)
                item.status, item.next_attempt_at, item.last_error_code = "queued", 0, None
                if kind == "account":
                    item.attempts = 0
                else:
                    item.attempt_count = 0
                audit("mail.retry_requested", changes={"kind": kind, "id": item_id})
                flash("Email queued for another bounded delivery cycle; relevance will be checked again.")
            else:
                abort(400)
        except ValueError as error:
            flash(str(error), "error")
        return redirect(url_for("accounts.mail_settings"))
    # Never pass ciphertext or plaintext secrets to templates.
    public = {key: value for key, value in saved.items() if key != "secret_ciphertext"}
    public["has_password"] = bool(saved["secret_ciphertext"])
    outbox = g.db.scalars(select(MailOutbox).order_by(MailOutbox.id.desc()).limit(100)).all() if can("mail.status") else []
    account_mail = g.db.scalars(select(AccountMail).order_by(AccountMail.id.desc()).limit(100)).all() if can("mail.status") else []
    retry_allowed = set()
    if can("mail.retry"):
        for kind, entries in (("account", account_mail), ("outbox", outbox)):
            for item in entries:
                if item.status != "failed" or (kind == "outbox" and item.template_key == "test" and not can("mail.configure")):
                    continue
                recipient_id = get(AccountToken, item.token_id).account_id if kind == "account" else item.recipient_account_id
                owner = g.db.get(UserAccount, recipient_id) if recipient_id is not None else None
                if owner and can(account_scope_permission(owner)):
                    retry_allowed.add((kind, item.id))
    return render_template("accounts/mail.html", smtp=public, rules=rules,
        modules=g.db.scalars(select(Training).order_by(Training.code)).all(), outbox=outbox, account_mail=account_mail,
        retry_allowed=retry_allowed)

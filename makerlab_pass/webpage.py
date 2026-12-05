"""Public website links configured by system administrators."""
import ipaddress
import json
import re
from urllib.parse import urlsplit

from flask import current_app, flash, g, redirect, render_template, request, url_for
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .accounts import audit, bp, require_permission, set_setting, setting
from .models import SystemSetting

KEY = "webpage_links"
FIELDS = (("makerlab_url", "MakerLab homepage"), ("imprint_url", "Legal notice"),
          ("privacy_url", "Privacy policy"))


def link_url(value):
    value = value.strip()
    if not value:
        return ""
    try:
        parsed = urlsplit(value)
        # Reject ambiguous browser parsing and non-web protocols, including
        # credentials, whitespace and control characters anywhere in the URL.
        if (len(value) > 2048 or re.search(r"[\s\x00-\x1f\x7f\\]", value)
                or parsed.scheme not in {"http", "https"} or not parsed.hostname
                or parsed.username is not None or parsed.password is not None):
            raise ValueError
        _port = parsed.port
        host = parsed.hostname.encode("idna").decode("ascii")
        try:
            ipaddress.ip_address(host)
        except ValueError:
            labels = host.rstrip(".").split(".")
            if len(host) > 253 or not all(re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", label) for label in labels):
                raise ValueError from None
    except (ValueError, UnicodeError):
        raise ValueError("Enter a complete HTTP or HTTPS URL without login credentials.") from None
    return value


def load_links(db):
    raw = db.scalar(select(SystemSetting.value_json).where(SystemSetting.key == KEY))
    values = json.loads(raw) if raw else {}
    return {name: link_url(values.get(name, "")) for name, _label in FIELDS}


def footer_context():
    # The public landing page has no account transaction and can also render
    # before migrations have completed. Read settings afresh, never cache them.
    try:
        if getattr(g, "db", None) is not None:
            links = load_links(g.db)
        else:
            with Session(current_app.extensions["makerlab_engine"]) as db:
                links = load_links(db)
    except (SQLAlchemyError, ValueError, TypeError, AttributeError):
        links = {}
    return {"footer_links": [(label, links[name]) for name, label in FIELDS if links.get(name)]}


@bp.route("/admin/settings/webpage", methods=["GET", "POST"])
@require_permission("settings.system")
def webpage_settings():
    values = setting(KEY) or {}
    if request.method == "POST":
        values = {name: request.form.get(name, "") for name, _label in FIELDS}
        try:
            values = {name: link_url(value) for name, value in values.items()}
        except ValueError as error:
            flash(str(error), "error")
            return render_template("accounts/webpage.html", values=values), 400
        set_setting(KEY, values)
        audit("webpage_links.changed", changes=values)
        flash("Settings saved.")
        return redirect(url_for("accounts.webpage_settings"))
    return render_template("accounts/webpage.html", values=values)

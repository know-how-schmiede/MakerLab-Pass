"""Public legal Markdown pages and configurable footer navigation."""
import ipaddress
import json
import re
from urllib.parse import urlsplit

from flask import abort, current_app, flash, g, redirect, render_template, request, url_for
from markdown_it import MarkdownIt
from markupsafe import Markup, escape
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .accounts import audit, bp, require_permission, set_setting, setting
from .models import SystemSetting
from .i18n import gettext as _

KEY = "webpage_links"
LINK_COUNT = 5
MAX_MARKDOWN = 50_000
OPENINGS = (("same", "Same window"), ("tab", "New tab"), ("window", "New window"))
DOCUMENTS = {"imprint": ("Legal notice", "accounts.legal_notice"),
             "privacy": ("Privacy policy", "accounts.privacy_policy")}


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


def config_values(raw=None):
    raw = raw or {}
    values = {"revision": int(raw.get("revision", 0)), "links": [],
              "imprint_markdown": raw.get("imprint_markdown", ""),
              "privacy_markdown": raw.get("privacy_markdown", ""),
              "imprint_url": link_url(raw.get("imprint_url", "")),
              "privacy_url": link_url(raw.get("privacy_url", ""))}
    if "links" in raw:
        values["links"] = [dict(title=row["title"], url=link_url(row["url"]),
            opening=row["opening"]) for row in raw["links"]]
    elif raw.get("makerlab_url"):
        # Preserve old settings without a GET mutation. A later explicit save
        # turns this default label into the administrator's editable title.
        values["links"] = [dict(title="MakerLab homepage", url=link_url(raw["makerlab_url"]),
                                opening="same", translate_title=True)]
    while len(values["links"]) < LINK_COUNT:
        values["links"].append(dict(title="", url="", opening="same"))
    return values


def load_config(db):
    raw = db.scalar(select(SystemSetting.value_json).where(SystemSetting.key == KEY))
    return config_values(json.loads(raw) if raw else None)


def footer_items(values):
    links = [dict(title=_(row["title"]) if row.get("translate_title") else row["title"],
                  href=row["url"], opening=row["opening"])
             for row in values["links"] if row["title"] and row["url"]]
    service_links = []
    for key, (title, endpoint) in DOCUMENTS.items():
        href = url_for(endpoint) if values[key + "_markdown"].strip() else values[key + "_url"]
        if href:
            service_links.append(dict(title=_(title), href=href, opening="same"))
    return links, service_links


def footer_context():
    # The public landing page has no account transaction and can also render
    # before migrations have completed. Read settings afresh, never cache them.
    try:
        if getattr(g, "db", None) is not None:
            values = load_config(g.db)
        else:
            with Session(current_app.extensions["makerlab_engine"]) as db:
                values = load_config(db)
        links, service_links = footer_items(values)
    except (SQLAlchemyError, ValueError, TypeError, AttributeError, KeyError):
        links = []
        service_links = []
    return {"footer_links": links, "footer_service_links": service_links}


def safe_markdown_url(value):
    if not value or re.search(r"[\s\x00-\x1f\x7f\\]", value):
        return False
    try:
        parsed = urlsplit(value)
        if parsed.scheme in {"http", "https"}:
            return bool(link_url(value))
        if parsed.scheme:
            return parsed.scheme in {"mailto", "tel"}
        return not value.startswith("//")
    except ValueError:
        return False


def render_markdown(source):
    # js-default explicitly disables raw HTML. Only built-in text extensions
    # are used; no user-controlled attributes, IDs, embeds or executable HTML.
    renderer = MarkdownIt("js-default", {"maxNesting": 32})
    renderer.validateLink = safe_markdown_url
    renderer.renderer.rules["image"] = lambda tokens, index, _options, _env: str(escape(tokens[index].content))
    tokens = renderer.parse(source)
    for token in tokens:
        if token.type in {"heading_open", "heading_close"}:
            token.tag = "h" + str(min(6, int(token.tag[1]) + 1))
    return Markup(renderer.renderer.render(tokens, renderer.options, {}))


def markdown_value(name):
    value = request.form.get(name, "").replace("\r\n", "\n").replace("\r", "\n")
    if len(value) > MAX_MARKDOWN or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", value):
        raise ValueError("Markdown text may contain up to 50,000 characters and no control characters.")
    return value


def form_values():
    return dict(revision=request.form.get("revision", ""),
        links=[dict(title=request.form.get(f"link_{i}_title", "").strip(),
                    url=request.form.get(f"link_{i}_url", "").strip(),
                    opening=request.form.get(f"link_{i}_opening", "same")) for i in range(LINK_COUNT)],
        **{key + suffix: request.form.get(key + suffix, "")
           for key in DOCUMENTS for suffix in ("_markdown", "_url")})


def settings_page(values, status=200):
    return render_template("accounts/webpage.html", values=values, openings=OPENINGS,
                           max_markdown=MAX_MARKDOWN), status


@bp.route("/admin/settings/webpage", methods=["GET", "POST"])
@require_permission("settings.system")
def webpage_settings():
    current = config_values(setting(KEY))
    if request.method == "POST":
        revision = request.form.get("revision", "")
        if len(request.form.getlist("revision")) != 1 or not re.fullmatch(r"[0-9]{1,18}", revision):
            abort(400)
        if int(revision) != current["revision"]:
            flash("Webpage settings changed in another session. Review the current settings before saving again.", "error")
            return settings_page(current, 409)
        values = form_values()
        try:
            for row in values["links"]:
                if (len(row["title"]) > 120 or re.search(r"[\x00-\x1f\x7f]", row["title"])
                        or bool(row["title"]) != bool(row["url"])):
                    raise ValueError("Enter both a title (up to 120 characters) and a URL for each footer link, or leave both empty.")
                if row["opening"] not in dict(OPENINGS):
                    raise ValueError("Select a supported link opening mode.")
                row["url"] = link_url(row["url"])
            for key in DOCUMENTS:
                values[key + "_markdown"] = markdown_value(key + "_markdown")
                values[key + "_url"] = link_url(values[key + "_url"])
        except ValueError as error:
            flash(str(error), "error")
            return settings_page(values, 400)
        values.update(format=2, revision=current["revision"] + 1)
        set_setting(KEY, values)
        audit("webpage_links.changed", changes={"revision": values["revision"],
            "link_count": sum(bool(row["url"]) for row in values["links"]),
            "documents": {key: bool(values[key + "_markdown"].strip()) for key in DOCUMENTS}})
        flash("Settings saved.")
        return redirect(url_for("accounts.webpage_settings"))
    return settings_page(current)


@bp.post("/admin/settings/webpage/preview")
@require_permission("settings.system")
def webpage_preview():
    key = request.form.get("preview_document")
    if key not in DOCUMENTS:
        abort(400)
    try:
        content = render_markdown(markdown_value(key + "_markdown"))
    except ValueError as error:
        flash(str(error), "error")
        return settings_page(form_values(), 400)
    return render_template("accounts/legal.html", title=DOCUMENTS[key][0], content=content, preview=True)


def legal_page(key):
    source = config_values(setting(KEY))[key + "_markdown"]
    if not source.strip():
        abort(404)
    return render_template("accounts/legal.html", title=DOCUMENTS[key][0],
                           content=render_markdown(source), preview=False)


@bp.get("/impressum")
def legal_notice():
    return legal_page("imprint")


@bp.get("/datenschutz")
def privacy_policy():
    return legal_page("privacy")

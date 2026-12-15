"""Explicit UI translations; account data and learning content are never translated.

English message IDs remain the default. The anonymous landing page is German.
Missing German entries fall back to English.
No browser header, query argument or process-global language changes a user's choice.
"""
import json
from pathlib import Path

from flask import g, has_request_context, request

LANGUAGES = {"en": "English", "de": "Deutsch"}
GERMAN = json.loads((Path(__file__).parent / "translations" / "de.json").read_text(encoding="utf-8"))
CLIENT_MESSAGES = (
    "Allowed", "Not allowed", "Create user", "Send invitation", "Read", "Read by team",
    "%(count)s unread message", "%(count)s unread messages",
    "Conversation unavailable. Sign in again or contact the team.",
    "Your change could not be saved.", "Enter a text message with 1–4000 characters.",
    "Reload the chat and try again.",
    "This send reference was already used. Reload before sending different text.",
    "Connection failed. Please try again.",
    "Choose a non-empty profile picture up to 4 MiB.",
    "Preview only. Save to apply the new picture.",
    "The profile picture could not be read. Use a valid PNG, JPEG or WebP image.",
    "The instruction is unavailable. Reload the progress page.",
    "The instruction could not be loaded. Please try again.",
    "The instruction image could not be loaded. Please try again.",
    "Loading instruction…",
    "Progress could not be refreshed. Reload the page when the connection is restored.",
)


def language():
    account = getattr(g, "account", None) if has_request_context() else None
    if account is None and has_request_context() and request.endpoint == "index":
        return "de"
    selected = getattr(account, "ui_language", "en")
    return selected if selected in LANGUAGES else "en"


def gettext(message, **values):
    source = str(message)
    translated = source
    if language() == "de":
        # Preserve whitespace around separately rendered text fragments.
        key = source.strip()
        result = GERMAN.get(key)
        if result is None and key.endswith("."):
            base = GERMAN.get(key[:-1])
            result = base + "." if base is not None else None
        if result is not None:
            translated = source[:len(source) - len(source.lstrip())] + result + source[len(source.rstrip()):]
    return translated % values if values else translated


def init_app(app):
    app.jinja_env.globals.update(_=gettext, ui_language=language)

    @app.context_processor
    def translations():
        return {"ui_languages": LANGUAGES,
                "ui_messages": {key: GERMAN.get(key, key) for key in CLIENT_MESSAGES}
                if language() == "de" else {}}

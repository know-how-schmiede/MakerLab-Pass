"""MakerLab Pass application factory."""

from pathlib import Path

from flask import Flask, Response, redirect, render_template, send_from_directory, session, url_for
from sqlalchemy.exc import SQLAlchemyError

from version import __version__
from .config import load_config
from .database import ROOT, check_database, make_engine


def create_app(config_file=None, *, terminal=False):
    config = load_config(config_file)
    app = Flask(__name__)
    from .i18n import init_app as init_translations
    init_translations(app)
    app.config.update(SECRET_KEY=config["secret_key"], DEBUG=False,
                      MAKERLAB_SURFACE="terminal" if terminal else "portal",
                      MAKERLAB_CONFIG=config, MAX_CONTENT_LENGTH=64 * 1024,
                      SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE="Lax",
                      SESSION_COOKIE_SECURE=config["mode"] == "production")
    engine = make_engine(config)
    app.extensions["makerlab_engine"] = engine
    from .activity_log import init_app as init_activity_logs
    init_activity_logs(app)
    if terminal:
        from .terminal import bp
        app.config.update(SESSION_COOKIE_NAME="makerlab_terminal", SESSION_COOKIE_SECURE=True)
    else:
        from .accounts import bp
        from . import training, certificate_routes, mail_routes, station_admin, chat_routes, webpage, profile_media, help_routes
        from . import nfc_cards
        from . import kiosk_display
        from . import enrollment_stations
        from . import personal_instruction
        from . import instruction_appointments
        from . import module_lifecycle
        from . import log_routes
        from . import backup_routes
        app.context_processor(webpage.footer_context)
        from .station_security import deny_terminal_portal_access
        @app.before_request
        def restrict_workstation():
            deny_terminal_portal_access(config)
    app.register_blueprint(bp)

    def ready():
        try:
            check_database(engine)
            revision_file = ROOT / "REVISION"
            revision = revision_file.read_text(encoding="utf-8").strip()
            if not revision:
                raise ValueError("Missing release revision")
            return True, revision
        except (OSError, ValueError, SQLAlchemyError):
            return False, "not ready"

    def index():
        # The portal validates the server-side session, including expiry/blocking.
        if session.get("account_session"):
            return redirect(url_for("accounts.portal"))
        healthy, _revision = ready()
        appointments, courses = [], []
        news_unavailable = not healthy
        if healthy:
            from .i18n import language
            from .public_home import news
            try:
                appointments, courses = news(engine, language())
            except SQLAlchemyError:
                app.logger.exception("Public home listings unavailable")
                news_unavailable = True
                healthy = False
        return render_template("index.html", version=__version__, healthy=healthy,
                               public_appointments=appointments, public_training=courses,
                               news_unavailable=news_unavailable,
                               mode=config["mode"]), 200 if healthy else 503
    if not terminal:
        app.add_url_rule("/", "index", index)

    @app.get("/health/ready")
    def health():
        healthy, revision = ready()
        return Response(revision, status=200 if healthy else 503, mimetype="text/plain")

    @app.get("/brand/logo.png")
    def logo():
        return send_from_directory(ROOT / "images", "MakerLab Pass mit NFC-Hexagon-1.png")

    @app.after_request
    def response_headers(response):
        from .i18n import language
        response.headers["Content-Language"] = language()
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        # Chrome sends Origin:null on form navigations with no-referrer. Keep
        # origin information for the terminal's strict same-origin POST checks,
        # while still excluding paths and account identifiers from referrers.
        response.headers["Referrer-Policy"] = "strict-origin" if terminal else "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self'; img-src 'self'" + (" data:" if terminal else " blob:") + "; "
            "object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
        return response

    return app

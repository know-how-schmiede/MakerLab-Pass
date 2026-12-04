"""MakerLab Pass application factory."""

from pathlib import Path

from flask import Flask, Response, redirect, render_template, send_from_directory, session, url_for
from sqlalchemy.exc import SQLAlchemyError

from version import __version__
from .config import load_config
from .database import ROOT, check_database, make_engine


def create_app(config_file=None):
    config = load_config(config_file)
    app = Flask(__name__)
    app.config.update(SECRET_KEY=config["secret_key"], DEBUG=False,
                      MAKERLAB_CONFIG=config, MAX_CONTENT_LENGTH=64 * 1024,
                      SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE="Lax",
                      SESSION_COOKIE_SECURE=config["mode"] == "production")
    engine = make_engine(config)
    app.extensions["makerlab_engine"] = engine
    from .accounts import bp
    from . import training  # Register domain routes with the shared portal security hooks.
    from . import certificate_routes, mail_routes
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

    @app.get("/")
    def index():
        # The portal validates the server-side session, including expiry/blocking.
        if session.get("account_session"):
            return redirect(url_for("accounts.portal"))
        healthy, _revision = ready()
        return render_template("index.html", version=__version__, healthy=healthy,
                               mode=config["mode"]), 200 if healthy else 503

    @app.get("/health/ready")
    def health():
        healthy, revision = ready()
        return Response(revision, status=200 if healthy else 503, mimetype="text/plain")

    @app.get("/brand/logo.png")
    def logo():
        return send_from_directory(ROOT / "images", "MakerLab Pass mit NFC-Hexagon-1.png")

    @app.after_request
    def response_headers(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self'; img-src 'self'; "
            "object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
        return response

    return app

"""Gunicorn entry point; no migrations or background jobs run on import."""
from makerlab_pass import create_app

app = create_app()

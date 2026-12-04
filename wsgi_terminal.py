"""Dedicated mTLS-proxy backend. It exposes no workstation routes."""
from makerlab_pass import create_app

app = create_app(terminal=True)

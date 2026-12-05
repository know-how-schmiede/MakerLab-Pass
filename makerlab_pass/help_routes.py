"""Short English-first help with translated workflow pages and persistent tips."""
from flask import abort, flash, g, redirect, render_template, url_for

from .accounts import account_setup_complete, audit, bp, require
from .models import AccountHelpState, utc_now

TOPICS = {"profile": ("Profile and language", "help/profile.html"),
          "training": ("Reading and completing instructions", "help/training.html"),
          "messages": ("Contacting the MakerLab team", "help/messages.html")}


def workflows_available():
    return bool(g.account and g.account.status == "active"
                and account_setup_complete(g.account) and not g.account.must_change_password)


def first_steps_visible():
    return g.db.get(AccountHelpState, g.account.id) is None


@bp.get("/help")
def help_home():
    return render_template("help/home.html", help_ready=workflows_available())


@bp.get("/help/<topic>")
def help_topic(topic):
    if topic not in TOPICS:
        abort(404)
    title, template = TOPICS[topic]
    return render_template(template, guide_title=title, help_ready=workflows_available())


@bp.post("/help/first-steps/dismiss")
@require(active=False)
def dismiss_first_steps():
    if first_steps_visible():
        g.db.add(AccountHelpState(account_id=g.account.id, dismissed_at=utc_now()))
        audit("account.first_steps_dismissed", g.account.id)
    flash("First steps hidden. Help is always available in the footer.")
    return redirect(url_for("accounts.portal"))

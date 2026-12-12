"""Protected activity-log settings and daily file downloads."""
from datetime import date
import json

from flask import abort, current_app, flash, g, redirect, request, send_file, url_for
from sqlalchemy import func, select

from .accounts import audit, bp, can, ensure_permission, render_profile, require, require_permission, set_setting
from .activity_log import (ACTIONS, ACTION_GROUPS, FILE_PATTERN, LABELS, SETTINGS_KEY, STATUS_KEY,
                           load_settings, log_directory)
from .models import ActivityLogEntry, SystemSetting


@bp.route("/admin/settings/logs", methods=["GET", "POST"])
@require()
def log_settings():
    if not (can("logs.configure") or can("logs.read")):
        ensure_permission("logs.read")
    settings = load_settings(g.db)
    if request.method == "POST":
        ensure_permission("logs.configure")
        try:
            if int(request.form.get("revision", "-1")) != settings["revision"]:
                abort(409)
            days = int(request.form.get("retention_days", "0"))
            actions = set(request.form.getlist("actions"))
            if not 1 <= days <= 3650 or not actions <= ACTIONS:
                raise ValueError()
        except ValueError:
            flash("Enter a retention period from 1 to 3650 days and valid actions.", "error")
            return redirect(url_for("accounts.log_settings"))
        saved = dict(revision=settings["revision"] + 1, retention_days=days,
                     actions=sorted(actions), other_actions=request.form.get("other_actions") == "yes")
        set_setting(SETTINGS_KEY, saved)
        audit("logs.settings_changed", changes={"retention_days": days, "revision": saved["revision"],
            "old_actions": settings["actions"], "actions": saved["actions"], "other_actions": saved["other_actions"]})
        flash("Log settings saved. Retention changes apply at the next automatic cleanup.")
        return redirect(url_for("accounts.log_settings"))
    status_raw = g.db.scalar(select(SystemSetting.value_json).where(SystemSetting.key == STATUS_KEY))
    files = []
    storage_error = False
    try:
        directory = log_directory(current_app.config["MAKERLAB_CONFIG"])
        if directory.exists():
            for path in directory.iterdir():
                match = FILE_PATTERN.fullmatch(path.name)
                if match and not path.is_symlink() and path.is_file():
                    date.fromisoformat(match[1])
                    files.append(dict(day=match[1], bytes=path.stat().st_size))
    except (OSError, ValueError):
        storage_error = True
    return render_profile("accounts/logs.html", log_settings=settings, groups=ACTION_GROUPS, labels=LABELS,
        log_status=json.loads(status_raw) if status_raw else {}, storage_error=storage_error,
        pending=g.db.scalar(select(func.count()).select_from(ActivityLogEntry)),
        files=sorted(files, key=lambda row: row["day"], reverse=True)[:100])


@bp.get("/admin/logs/<day>/download")
@require_permission("logs.read")
def log_download(day):
    try:
        if date.fromisoformat(day).isoformat() != day:
            abort(404)
        path = log_directory(current_app.config["MAKERLAB_CONFIG"]) / f"activity-{day}.jsonl"
        if path.is_symlink() or not path.is_file():
            abort(404)
        response = send_file(path, as_attachment=True, download_name=path.name,
                             mimetype="application/x-ndjson", conditional=False)
    except (OSError, ValueError):
        abort(404)
    audit("logs.downloaded")
    return response

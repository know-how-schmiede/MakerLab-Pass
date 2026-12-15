"""Protected activity-log settings and daily file downloads."""
from datetime import date
import json
import os

from flask import abort, current_app, flash, g, redirect, request, send_file, url_for
from sqlalchemy import func, select

from .accounts import audit, bp, can, ensure_permission, render_profile, require, require_permission, set_setting
from .activity_log import (ACTIONS, ACTION_GROUPS, FILE_PATTERN, LABELS, SETTINGS_KEY, STATUS_KEY,
                           load_settings, log_directory, private_open)
from .models import ActivityLogEntry, SystemSetting


def available_files(config):
    files = []
    try:
        directory = log_directory(config)
        if directory.exists():
            for path in directory.iterdir():
                match = FILE_PATTERN.fullmatch(path.name)
                if match and not path.is_symlink() and path.is_file():
                    try:
                        date.fromisoformat(match[1])
                    except ValueError:
                        continue
                    files.append(dict(day=match[1], bytes=path.stat().st_size))
    except OSError:
        return [], True
    return sorted(files, key=lambda row: row["day"], reverse=True), False


def recent_entries(db, config, files, limit=100):
    """Bounded file tails plus committed queue entries, deduplicated during export."""
    entries = {}
    failed = False
    try:
        directory = log_directory(config)
        for file in files:
            path = directory / f"activity-{file['day']}.jsonl"
            with os.fdopen(private_open(path, os.O_RDONLY), "rb") as source:
                size = source.seek(0, os.SEEK_END)
                start = max(0, size - 1024 * 1024)
                source.seek(start)
                tail = source.read(1024 * 1024)
            if start:
                tail = tail.partition(b"\n")[2]
            # An exporter may currently be appending the last line.
            for line in reversed(tail.split(b"\n")[:-1]):
                try:
                    entry = json.loads(line)
                    if (not isinstance(entry, dict) or type(entry.get("log_id")) is not int
                            or not all(isinstance(entry.get(key), str) for key in ("timestamp", "action", "result"))):
                        continue
                except (ValueError, UnicodeError):
                    continue
                entries[entry["log_id"]] = dict(entry, pending=False)
                if len(entries) >= limit:
                    break
            if len(entries) >= limit:
                break
    except OSError:
        failed = True
    for row in db.scalars(select(ActivityLogEntry).order_by(
            ActivityLogEntry.day.desc(), ActivityLogEntry.id.desc()).limit(limit)):
        if row.id not in entries:
            entries[row.id] = dict(json.loads(row.payload_json), log_id=row.id, pending=True)
    return sorted(entries.values(), key=lambda row: (row["timestamp"], row["log_id"]), reverse=True)[:limit], failed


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
    config = current_app.config["MAKERLAB_CONFIG"]
    files, storage_error = available_files(config)
    entries, preview_error = recent_entries(g.db, config, files) if can("logs.read") else ([], False)
    return render_profile("accounts/logs.html", log_settings=settings, groups=ACTION_GROUPS, labels=LABELS,
        log_status=json.loads(status_raw) if status_raw else {}, storage_error=storage_error or preview_error,
        pending=g.db.scalar(select(func.count()).select_from(ActivityLogEntry)),
        entries=entries)


@bp.get("/admin/settings/logs/files")
@require_permission("logs.read")
def log_files():
    files, storage_error = available_files(current_app.config["MAKERLAB_CONFIG"])
    pages = max(1, (len(files) + 29) // 30)
    try:
        page = int(request.args.get("page", "1"))
        if not 1 <= page <= pages:
            abort(404)
    except ValueError:
        abort(400)
    return render_profile("accounts/log_files.html", files=files[(page - 1) * 30:page * 30],
                          page=page, pages=pages, storage_error=storage_error)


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

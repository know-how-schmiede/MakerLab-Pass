"""Workstation administration for cards, station certificates and private attendance."""
from datetime import date, datetime, timedelta, timezone
import re

from flask import abort, flash, g, redirect, render_template, request, url_for, current_app
from sqlalchemy import func, or_, select

from .accounts import (bp, audit, can, require, require_permission, ensure_permission, target_account,
    account_scope_permission, account_setup_complete, now)
from .attendance import BERLIN, correct_visit, daily_summary, iso_time, parse_time
from .certificate_routes import number, visible_accounts
from .models import Person, UserAccount, utc_now
from .station_models import NfcTag, Station, StationCertificate, TerminalSession, TerminalScan, Visit, VisitCorrection
from .station_security import certificate_details, uid_digest
from .training import get, text_value, today


@bp.route("/admin/settings/stations", methods=["GET", "POST"])
@require_permission("stations.manage")
def station_settings():
    if request.method == "POST":
        action = request.form.get("action")
        try:
            if action == "station":
                identifier = number("station_id", 0, 999999999)
                station = get(Station, identifier) if identifier else Station()
                if identifier and number("revision", 1, 999999999) != station.revision:
                    abort(409)
                code = text_value("code", 60).lower()
                if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", code):
                    raise ValueError("Use a lowercase station code with letters, digits and hyphens.")
                station.code, station.name = code, text_value("name", 100)
                station.display_seconds = number("display_seconds", 5, 120)
                station.staff_idle_seconds = number("staff_idle_seconds", 30, 900)
                station.staff_max_seconds = number("staff_max_seconds", 60, 3600)
                if station.staff_max_seconds < station.staff_idle_seconds:
                    raise ValueError("Maximum session length must be at least the inactivity limit.")
                station.is_active = request.form.get("active") == "yes"
                station.revision = station.revision + 1 if identifier else 1
                g.db.add(station)
                g.db.flush()
                if not station.is_active:
                    for session in g.db.scalars(select(TerminalSession).where(TerminalSession.station_id == station.id)):
                        g.db.delete(session)
                audit("station.changed", changes={"station_id": station.id, "active": station.is_active})
            elif action == "certificate":
                station = get(Station, number("station_id", 1, 999999999))
                fingerprint, start, end = certificate_details(request.form.get("certificate", ""))
                if end <= now():
                    raise ValueError("This client certificate has expired.")
                certificate = StationCertificate(station_id=station.id, fingerprint_sha256=fingerprint,
                    valid_from=start, valid_until=end)
                g.db.add(certificate)
                g.db.flush()
                audit("station.certificate_registered", changes={"station_id": station.id, "certificate_id": certificate.id})
            elif action == "revoke":
                certificate = get(StationCertificate, number("certificate_id", 1, 999999999))
                if not certificate.revoked_at:
                    certificate.revoked_at = utc_now()
                    for session in g.db.scalars(select(TerminalSession).where(TerminalSession.certificate_id == certificate.id)):
                        g.db.delete(session)
                    audit("station.certificate_revoked", changes={"station_id": certificate.station_id, "certificate_id": certificate.id})
            else:
                abort(400)
        except ValueError as error:
            g.db.rollback()
            flash(str(error), "error")
        else:
            flash("Station settings saved. Existing sessions and device access are checked again on every request.")
        return redirect(url_for("accounts.station_settings"))
    return render_template("stations/settings.html", stations=g.db.scalars(select(Station).order_by(Station.name)).all(),
        certificates=g.db.scalars(select(StationCertificate).order_by(StationCertificate.id.desc())).all(), iso_time=iso_time,
        terminal_enabled=current_app.config["MAKERLAB_CONFIG"]["terminal"]["enabled"])


@bp.route("/admin/accounts/<int:account_id>/cards", methods=["GET", "POST"])
@require_permission("nfc.manage")
def account_cards(account_id):
    target = target_account(account_id)
    if request.method == "POST":
        try:
            if request.form.get("action") == "assign":
                digest = uid_digest(current_app.config["MAKERLAB_CONFIG"], request.form.get("uid", ""))
                tag = g.db.scalar(select(NfcTag).where(NfcTag.uid_digest == digest))
                if tag:
                    if tag.person_id != target.person_id:
                        old_owner = g.db.scalar(select(UserAccount).where(UserAccount.person_id == tag.person_id))
                        if old_owner:
                            target_account(old_owner.id)
                        if tag.is_active or request.form.get("transfer") != "yes":
                            raise ValueError("Block the card at its current account first, then explicitly confirm transfer.")
                        old_person_id = tag.person_id
                        tag.person_id, tag.is_active, tag.label = target.person_id, True, text_value("label", 100, False)
                        tag.revision += 1
                        for scan in g.db.scalars(select(TerminalScan).where(TerminalScan.tag_id == tag.id)):
                            scan.expires_at = 0
                        audit("nfc.transferred", target.id, changes={"tag_id": tag.id, "old_person_id": old_person_id, "new_person_id": target.person_id})
                    else:
                        raise ValueError("This card is already assigned. Use its explicit activation control.")
                else:
                    tag = NfcTag(person_id=target.person_id, uid_digest=digest, label=text_value("label", 100, False))
                    g.db.add(tag)
                    g.db.flush()
                    audit("nfc.assigned", target.id, changes={"tag_id": tag.id})
            elif request.form.get("action") == "toggle":
                tag = get(NfcTag, number("tag_id", 1, 999999999))
                if tag.person_id != target.person_id:
                    abort(404)
                if number("revision", 1, 999999999) != tag.revision:
                    abort(409)
                tag.is_active = not tag.is_active
                tag.revision += 1
                if not tag.is_active:
                    for session in g.db.scalars(select(TerminalSession).where(TerminalSession.tag_id == tag.id)):
                        g.db.delete(session)
                audit("nfc.activated" if tag.is_active else "nfc.blocked", target.id, changes={"tag_id": tag.id})
                for scan in g.db.scalars(select(TerminalScan).where(TerminalScan.tag_id == tag.id)):
                    scan.expires_at = 0
            else:
                abort(400)
        except ValueError as error:
            flash(str(error), "error")
        else:
            flash("Card assignment updated. Card scans alone do not authenticate staff.")
        return redirect(url_for("accounts.account_cards", account_id=target.id))
    return render_template("stations/cards.html", target=target, person=get(Person, target.person_id),
        cards=g.db.scalars(select(NfcTag).where(NfcTag.person_id == target.person_id).order_by(NfcTag.id)).all())


@bp.route("/attendance", methods=["GET", "POST"])
@require_permission("attendance.own")
def attendance_overview():
    team = request.values.get("scope") == "team"
    if team:
        ensure_permission("attendance.view")
    query = select(UserAccount, Person).join(Person, Person.id == UserAccount.person_id)
    query = query.where(UserAccount.role.in_(visible_accounts())) if team else query.where(UserAccount.id == g.account.id)
    accounts = {p.id: (a, p) for a, p in g.db.execute(query)}
    if request.method == "POST":
        ensure_permission("attendance.correct")
        target = target_account(number("account_id", 1, 999999999))
        person = get(Person, target.person_id)
        identifier = number("visit_id", 0, 999999999)
        visit = get(Visit, identifier) if identifier else Visit(person_id=person.id, person_group_at_arrival=person.person_group)
        if visit.person_id != person.id:
            abort(404)
        if identifier and number("revision", 1, 999999999) != visit.revision:
            abort(409)
        try:
            arrived, departed = parse_time(request.form.get("arrived_at", "")), parse_time(request.form.get("departed_at", ""), False)
            correct_visit(target, person, visit, arrived, departed, text_value("reason", 500))
        except ValueError as error:
            flash(str(error), "error")
        else:
            flash("Attendance saved with its correction history. Open visits have no assumed departure time.")
        return redirect(url_for("accounts.attendance_overview", scope="team", account_id=target.id))
    try:
        start = date.fromisoformat(request.args.get("start", (today() - timedelta(days=6)).isoformat()))
        end = date.fromisoformat(request.args.get("end", today().isoformat()))
        if end < start or (end - start).days > 365:
            raise ValueError()
    except ValueError:
        abort(400)
    lower = int(datetime.combine(start, datetime.min.time(), BERLIN).timestamp())
    upper = int(datetime.combine(end + timedelta(days=1), datetime.min.time(), BERLIN).timestamp())
    visits = g.db.scalars(select(Visit).where(Visit.person_id.in_(accounts), Visit.arrived_at < upper,
        or_(Visit.departed_at.is_(None), Visit.departed_at >= lower)).order_by(Visit.arrived_at.desc())).all()
    scope_ids = list(accounts)
    if request.args.get("account_id"):
        try:
            target = target_account(int(request.args["account_id"])) if team else g.account
        except ValueError:
            abort(400)
        visits = [v for v in visits if v.person_id == target.person_id]
        scope_ids = [target.person_id]
    summary = daily_summary(visits, start, end)
    identifiers = [v.id for v in visits[:500]]
    return render_template("stations/attendance.html", visits=visits[:500], truncated=len(visits)>500,
        corrections=g.db.scalars(select(VisitCorrection).where(VisitCorrection.visit_id.in_(identifiers)).order_by(VisitCorrection.id)).all(),
        accounts=accounts, team=team, summary=summary, start=start, end=end, iso_time=iso_time,
        current_open=g.db.scalar(select(func.count()).select_from(Visit).where(
            Visit.person_id.in_(scope_ids), Visit.departed_at.is_(None))))

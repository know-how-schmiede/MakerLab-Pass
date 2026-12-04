"""Explicit, atomic attendance actions and timezone-aware interval summaries."""
from datetime import datetime, timedelta, timezone
import json
from zoneinfo import ZoneInfo

from flask import abort, g
from sqlalchemy import or_, select

from .accounts import account_setup_complete, audit, now
from .station_models import Visit, VisitCorrection

BERLIN = ZoneInfo("Europe/Berlin")


def open_visit(db, person_id):
    return db.scalar(select(Visit).where(Visit.person_id == person_id, Visit.departed_at.is_(None)))


def book_visit(account, person, station, direction):
    if direction not in {"in", "out"}:
        abort(400)
    if account.status != "active" or not account_setup_complete(account) or account.must_change_password:
        abort(403)
    visit = open_visit(g.db, person.id)
    if direction == "in":
        if visit:
            return visit, False
        visit = Visit(person_id=person.id, arrival_station_id=station.id,
                      arrived_at=now(), person_group_at_arrival=person.person_group)
        g.db.add(visit)
        g.db.flush()
        audit("attendance.arrived", account.id, changes={"visit_id": visit.id})
    else:
        if not visit:
            return None, False
        visit.departed_at, visit.departure_station_id = now(), station.id
        visit.revision += 1
        audit("attendance.departed", account.id, changes={"visit_id": visit.id})
    return visit, True


def iso_time(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc).astimezone(BERLIN).isoformat(timespec="seconds") if timestamp is not None else ""


def parse_time(value, required=True):
    if not value and not required:
        return None
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError()
        result = int(parsed.timestamp())
        if result < 0 or result > now():
            raise ValueError()
        return result
    except (ValueError, OverflowError, TypeError, OSError):
        raise ValueError("Enter a past or current ISO date/time with timezone, for example 2026-12-04T10:00:00+01:00.") from None


def correct_visit(account, person, visit, arrived, departed, reason):
    if not reason.strip() or len(reason) > 500:
        raise ValueError("Give a reason with 1–500 characters.")
    if departed is not None and departed < arrived:
        raise ValueError("Departure must be on or after arrival.")
    query = select(Visit.id).where(Visit.person_id == person.id,
        or_(Visit.departed_at.is_(None), Visit.departed_at > arrived))
    if departed is not None:
        query = query.where(Visit.arrived_at < departed)
    if visit.id is not None:
        query = query.where(Visit.id != visit.id)
    if g.db.scalar(query):
        raise ValueError("This interval overlaps another visit or an unresolved open visit.")
    old = {"arrived_at": visit.arrived_at, "departed_at": visit.departed_at} if visit.id else None
    visit.arrived_at, visit.departed_at = arrived, departed
    visit.revision = (visit.revision or 0) + 1
    g.db.add(visit)
    g.db.flush()
    new = {"arrived_at": arrived, "departed_at": departed}
    g.db.add(VisitCorrection(visit_id=visit.id, actor_account_id=g.account.id,
        old_values_json=json.dumps(old), new_values_json=json.dumps(new), reason=reason.strip()))
    audit("attendance.corrected" if old else "attendance.added", account.id,
          changes={"visit_id": visit.id, "old": old, "new": new, "reason": reason.strip()})


def daily_summary(visits, start, end):
    """Closed interval time only; open visits remain a separate unresolved count."""
    rows = []
    day = start
    while day <= end:
        lower = int(datetime.combine(day, datetime.min.time(), BERLIN).timestamp())
        upper = int(datetime.combine(day + timedelta(days=1), datetime.min.time(), BERLIN).timestamp())
        completed = [v for v in visits if v.departed_at is not None and v.arrived_at < upper and v.departed_at > lower]
        seconds = sum(max(0, min(v.departed_at, upper) - max(v.arrived_at, lower)) for v in completed)
        events = []
        for visit in completed:
            events.extend([(max(lower, visit.arrived_at), 1), (min(upper, visit.departed_at), -1)])
        count = peak = 0
        for _timestamp, change in sorted(events):
            count += change
            peak = max(peak, count)
        rows.append({"day": day, "arrivals": sum(lower <= v.arrived_at < upper for v in visits),
            "hours": round(seconds / 3600, 2), "peak": peak,
            "open": sum(v.departed_at is None and v.arrived_at < upper for v in visits)})
        day += timedelta(days=1)
    return rows

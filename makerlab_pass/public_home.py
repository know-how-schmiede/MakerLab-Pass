"""Small, read-only public listings; no account or participant data."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from .training_models import InstructionAppointment, Training, TrainingVersion


def news(engine, language_code, *, timestamp=None):
    timestamp = timestamp or datetime.now(timezone.utc)
    with Session(engine) as db:
        appointments = db.execute(select(
            TrainingVersion.title, TrainingVersion.language_code,
            InstructionAppointment.starts_at, InstructionAppointment.duration_minutes,
            InstructionAppointment.location,
        ).join(InstructionAppointment,
               InstructionAppointment.training_version_id == TrainingVersion.id)
          .join(Training, Training.id == TrainingVersion.training_id)
          .where(Training.status == "active", TrainingVersion.status == "published",
                 InstructionAppointment.status == "scheduled",
                 InstructionAppointment.starts_at > timestamp.isoformat())
          .order_by(InstructionAppointment.starts_at, InstructionAppointment.id).limit(3)).mappings().all()
        # One current published version per module, preferring the selected UI
        # language, then English. Other content languages remain available.
        preferred = case((TrainingVersion.language_code == language_code, 0),
                         (TrainingVersion.language_code == "en", 1), else_=2)
        ranked = select(
            TrainingVersion.id, TrainingVersion.title, TrainingVersion.language_code,
            TrainingVersion.published_at,
            func.row_number().over(partition_by=TrainingVersion.training_id,
                order_by=(preferred, TrainingVersion.language_code,
                          TrainingVersion.version_number.desc(), TrainingVersion.id.desc())).label("position"),
        ).join(Training, Training.id == TrainingVersion.training_id).where(
            Training.status == "active", TrainingVersion.status == "published").subquery()
        courses = db.execute(select(ranked.c.title, ranked.c.language_code, ranked.c.published_at)
            .where(ranked.c.position == 1)
            .order_by(ranked.c.published_at.desc(), ranked.c.id.desc()).limit(3)).mappings().all()
    public_appointments = []
    for row in appointments:
        local = datetime.fromisoformat(row["starts_at"]).astimezone(ZoneInfo("Europe/Berlin"))
        public_appointments.append(dict(row, date=local.strftime("%Y-%m-%d"), time=local.strftime("%H:%M")))
    return public_appointments, courses

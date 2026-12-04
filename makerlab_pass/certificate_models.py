"""Private external evidence, activity requirements and durable notifications."""
from datetime import date
from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, Index, LargeBinary, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from .models import Base, utc_now


class Certificate(Base):
    __tablename__ = "certificates"
    id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("people.id"), index=True)
    training_version_id: Mapped[int] = mapped_column(ForeignKey("training_versions.id"))
    filename: Mapped[str] = mapped_column(String(180))
    data: Mapped[bytes | None] = mapped_column(LargeBinary, deferred=True)
    sha256: Mapped[str] = mapped_column(String(64))
    uploaded_at: Mapped[str] = mapped_column(String(40), default=utc_now)
    review_status: Mapped[str] = mapped_column(String(20), default="pending")
    reviewed_by_account_id: Mapped[int | None] = mapped_column(ForeignKey("user_accounts.id", ondelete="SET NULL"))
    reviewed_at: Mapped[str | None] = mapped_column(String(40))
    rejection_reason: Mapped[str] = mapped_column(String(500), default="")
    completed_on: Mapped[date | None] = mapped_column(Date)
    expires_on: Mapped[date | None] = mapped_column(Date)
    requires_practice: Mapped[bool] = mapped_column(Boolean, default=True)
    practice_confirmed_at: Mapped[str | None] = mapped_column(String(40))
    practice_confirmed_by_account_id: Mapped[int | None] = mapped_column(ForeignKey("user_accounts.id", ondelete="SET NULL"))
    deleted_at: Mapped[str | None] = mapped_column(String(40))
    __table_args__ = (CheckConstraint("review_status IN ('pending','accepted','rejected','deleted')"),
                     CheckConstraint("expires_on IS NULL OR expires_on >= completed_on"))


class Activity(Base):
    __tablename__ = "activities"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160), unique=True)
    equipment: Mapped[str] = mapped_column(String(160), default="")
    usage_mode: Mapped[str] = mapped_column(String(20), default="supervised")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    revision: Mapped[int] = mapped_column(default=1)
    __table_args__ = (CheckConstraint("usage_mode IN ('supervised','independent')"),)


class ActivityRequirement(Base):
    __tablename__ = "activity_requirements"
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id", ondelete="CASCADE"), primary_key=True)
    training_id: Mapped[int] = mapped_column(ForeignKey("trainings.id"), primary_key=True)


class MailOutbox(Base):
    __tablename__ = "mail_outbox"
    id: Mapped[int] = mapped_column(primary_key=True)
    recipient_account_id: Mapped[int | None] = mapped_column(ForeignKey("user_accounts.id", ondelete="SET NULL"), index=True)
    template_key: Mapped[str] = mapped_column(String(20))
    payload_ciphertext: Mapped[str] = mapped_column(Text)
    message_id: Mapped[str] = mapped_column(String(100), unique=True)
    status: Mapped[str] = mapped_column(String(20), default="queued")
    attempt_count: Mapped[int] = mapped_column(default=0)
    next_attempt_at: Mapped[int] = mapped_column(default=0)
    lease_until: Mapped[int] = mapped_column(default=0)
    lease_token: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[str] = mapped_column(String(40), default=utc_now)
    sent_at: Mapped[str | None] = mapped_column(String(40))
    last_error_code: Mapped[str | None] = mapped_column(String(40))
    __table_args__ = (CheckConstraint("template_key IN ('test','expiry','chat')"),
        CheckConstraint("status IN ('queued','sending','sent','failed','cancelled')"),
        Index("ix_outbox_due", "status", "next_attempt_at"), Index("ix_outbox_lease", "status", "lease_until"))


class NotificationJob(Base):
    __tablename__ = "notification_jobs"
    id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("people.id"), index=True)
    training_id: Mapped[int] = mapped_column(ForeignKey("trainings.id"))
    effective_expires_on: Mapped[date] = mapped_column(Date)
    threshold_days: Mapped[int]
    outbox_id: Mapped[int] = mapped_column(ForeignKey("mail_outbox.id"), unique=True)
    __table_args__ = (UniqueConstraint("person_id", "training_id", "effective_expires_on", "threshold_days"),)

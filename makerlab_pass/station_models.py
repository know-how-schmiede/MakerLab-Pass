"""Station-bound terminal sessions, private NFC identifiers and attendance intervals."""
from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column
from .models import Base, utc_now


class NfcTag(Base):
    __tablename__ = "nfc_tags"
    __table_args__ = {'sqlite_autoincrement': True}
    id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("people.id"), index=True)
    uid_digest: Mapped[str] = mapped_column(String(64), unique=True)
    label: Mapped[str] = mapped_column(String(100), default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    revision: Mapped[int] = mapped_column(default=1)
    created_at: Mapped[str] = mapped_column(String(40), default=utc_now)


class Station(Base):
    __tablename__ = "stations"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(60), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    revision: Mapped[int] = mapped_column(default=1)
    display_seconds: Mapped[int] = mapped_column(default=15)
    staff_idle_seconds: Mapped[int] = mapped_column(default=120)
    staff_max_seconds: Mapped[int] = mapped_column(default=900)
    __table_args__ = (CheckConstraint("display_seconds BETWEEN 5 AND 120"),
        CheckConstraint("staff_idle_seconds BETWEEN 30 AND 900"),
        CheckConstraint("staff_max_seconds BETWEEN 60 AND 3600 AND staff_max_seconds >= staff_idle_seconds"))


class StationCertificate(Base):
    __tablename__ = "station_certificates"
    id: Mapped[int] = mapped_column(primary_key=True)
    station_id: Mapped[int] = mapped_column(ForeignKey("stations.id"), index=True)
    fingerprint_sha256: Mapped[str] = mapped_column(String(64), unique=True)
    valid_from: Mapped[int]
    valid_until: Mapped[int]
    revoked_at: Mapped[str | None] = mapped_column(String(40))
    created_at: Mapped[str] = mapped_column(String(40), default=utc_now)
    __table_args__ = (CheckConstraint("valid_until > valid_from"),)


class TerminalSession(Base):
    __tablename__ = "terminal_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    session_digest: Mapped[str] = mapped_column(String(64), unique=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("user_accounts.id", ondelete="CASCADE"))
    station_id: Mapped[int] = mapped_column(ForeignKey("stations.id"), index=True)
    certificate_id: Mapped[int] = mapped_column(ForeignKey("station_certificates.id"))
    tag_id: Mapped[int] = mapped_column(ForeignKey("nfc_tags.id"))
    scan_nonce: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[int]
    last_seen_at: Mapped[int]
    expires_at: Mapped[int]


class Visit(Base):
    __tablename__ = "visits"
    id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("people.id"), index=True)
    arrival_station_id: Mapped[int | None] = mapped_column(ForeignKey("stations.id"))
    departure_station_id: Mapped[int | None] = mapped_column(ForeignKey("stations.id"))
    arrived_at: Mapped[int]
    departed_at: Mapped[int | None]
    person_group_at_arrival: Mapped[str] = mapped_column(String(30))
    revision: Mapped[int] = mapped_column(default=1)
    __table_args__ = (CheckConstraint("departed_at IS NULL OR departed_at >= arrived_at"),
        Index("uq_visit_open_person", "person_id", unique=True, sqlite_where=text("departed_at IS NULL")),
        Index("ix_visit_interval", "arrived_at", "departed_at"))


class VisitCorrection(Base):
    __tablename__ = "visit_corrections"
    id: Mapped[int] = mapped_column(primary_key=True)
    visit_id: Mapped[int] = mapped_column(ForeignKey("visits.id"), index=True)
    actor_account_id: Mapped[int | None] = mapped_column(ForeignKey("user_accounts.id", ondelete="SET NULL"))
    old_values_json: Mapped[str] = mapped_column(Text)
    new_values_json: Mapped[str] = mapped_column(Text)
    reason: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[str] = mapped_column(String(40), default=utc_now)


class TerminalScan(Base):
    """Only the current scan per station; this is not a permanent NFC scan history."""
    __tablename__ = "terminal_scans"
    station_id: Mapped[int] = mapped_column(ForeignKey("stations.id"), primary_key=True)
    certificate_id: Mapped[int] = mapped_column(ForeignKey("station_certificates.id"))
    tag_id: Mapped[int | None] = mapped_column(ForeignKey("nfc_tags.id"))
    request_digest: Mapped[str] = mapped_column(String(64))
    nonce: Mapped[str] = mapped_column(String(64))
    scanned_at: Mapped[int]
    expires_at: Mapped[int]
    action: Mapped[str | None] = mapped_column(String(10))
    visit_id: Mapped[int | None] = mapped_column(ForeignKey("visits.id"))
    __table_args__ = (CheckConstraint("action IS NULL OR action IN ('in','out')"),)

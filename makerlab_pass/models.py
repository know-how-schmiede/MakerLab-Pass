"""Accounts, portal sessions, account mail, audit and registered training models."""

from datetime import date, datetime, timezone

from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, Index, LargeBinary, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def utc_now():
    return datetime.now(timezone.utc).isoformat()


class Base(DeclarativeBase):
    pass


class Person(Base):
    __tablename__ = "people"
    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String(100))
    last_name: Mapped[str] = mapped_column(String(100))
    person_group: Mapped[str] = mapped_column(String(30))
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    phone: Mapped[str] = mapped_column(String(50), default="", server_default="")
    organization_unit_id: Mapped[int | None] = mapped_column(ForeignKey("organization_units.id"))
    study_program_id: Mapped[int | None] = mapped_column(ForeignKey("study_programs.id"))
    __table_args__ = (CheckConstraint("person_group IN ('student','employee','external')"),)


class UserAccount(Base):
    __tablename__ = "user_accounts"
    id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("people.id"), unique=True)
    email_normalized: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(20), default="active")
    email_verified_at: Mapped[str | None] = mapped_column(String(40))
    admin_provisioned_at: Mapped[str | None] = mapped_column(String(40))
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    ui_language: Mapped[str] = mapped_column(String(2), default="en", server_default="en")
    chat_revision: Mapped[int] = mapped_column(default=0, server_default="0")
    __table_args__ = (
        CheckConstraint("role IN ('system_admin','admin','staff','hiwi','participant')", name="ck_user_accounts_role"),
        CheckConstraint("status IN ('active','pending','blocked')", name="ck_user_accounts_status"),
        CheckConstraint("ui_language IN ('en','de')", name="ck_user_accounts_ui_language"),
        CheckConstraint("chat_revision >= 0", name="ck_user_accounts_chat_revision"),
    )


class AccountHelpState(Base):
    __tablename__ = "account_help_state"
    account_id: Mapped[int] = mapped_column(ForeignKey("user_accounts.id", ondelete="CASCADE"), primary_key=True)
    dismissed_at: Mapped[str] = mapped_column(String(40))


class AccountAvatar(Base):
    __tablename__ = "account_avatars"
    account_id: Mapped[int] = mapped_column(ForeignKey("user_accounts.id", ondelete="CASCADE"), primary_key=True)
    content_hash: Mapped[str] = mapped_column(String(64))
    data: Mapped[bytes] = mapped_column(LargeBinary, deferred=True)


class PostalAddress(Base):
    __tablename__ = "postal_addresses"
    person_id: Mapped[int] = mapped_column(ForeignKey("people.id", ondelete="CASCADE"), primary_key=True)
    street_address: Mapped[str] = mapped_column(String(150), default="", server_default="")
    address_extra: Mapped[str] = mapped_column(String(150), default="", server_default="")
    postal_code: Mapped[str] = mapped_column(String(20), default="", server_default="")
    city: Mapped[str] = mapped_column(String(100), default="", server_default="")
    country: Mapped[str] = mapped_column(String(100), default="", server_default="")


class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_account_id: Mapped[int | None] = mapped_column(
        ForeignKey("user_accounts.id", ondelete="SET NULL"))
    action: Mapped[str] = mapped_column(String(80))
    target_account_id: Mapped[int | None] = mapped_column(
        ForeignKey("user_accounts.id", ondelete="SET NULL"))
    created_at: Mapped[str] = mapped_column(String(40), default=utc_now, index=True)
    result: Mapped[str] = mapped_column(String(20), default="success")
    changes_json: Mapped[str | None] = mapped_column(Text)
    request_id: Mapped[str | None] = mapped_column(String(40), index=True)
    actor_station_id: Mapped[int | None] = mapped_column(ForeignKey("stations.id"))


class ActivityLogEntry(Base):
    """Transactional file-export outbox; IDs must never be reused after export."""
    __tablename__ = "activity_log_entries"
    id: Mapped[int] = mapped_column(primary_key=True)
    day: Mapped[str] = mapped_column(String(10), index=True)
    payload_json: Mapped[str] = mapped_column(Text)
    __table_args__ = {"sqlite_autoincrement": True}


class OrganizationUnit(Base):
    __tablename__ = "organization_units"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), unique=True)
    unit_type: Mapped[str] = mapped_column(String(20))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    __table_args__ = (CheckConstraint("unit_type IN ('faculty','organization')"),)


class StudyProgram(Base):
    __tablename__ = "study_programs"
    id: Mapped[int] = mapped_column(primary_key=True)
    faculty_id: Mapped[int] = mapped_column(ForeignKey("organization_units.id"))
    name: Mapped[str] = mapped_column(String(150))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class AllowedEmailDomain(Base):
    __tablename__ = "allowed_email_domains"
    id: Mapped[int] = mapped_column(primary_key=True)
    domain_normalized: Mapped[str] = mapped_column(String(253), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class SystemSetting(Base):
    __tablename__ = "system_settings"
    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(60), unique=True)
    value_json: Mapped[str] = mapped_column(Text)


class AccountToken(Base):
    __tablename__ = "account_tokens"
    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("user_accounts.id", ondelete="CASCADE"), index=True)
    purpose: Mapped[str] = mapped_column(String(20))
    nonce: Mapped[str] = mapped_column(String(64), unique=True)
    token_digest: Mapped[str] = mapped_column(String(64), unique=True)
    pending_email: Mapped[str | None] = mapped_column(String(254))
    expires_at: Mapped[int]
    used_at: Mapped[int | None]
    revoked_at: Mapped[int | None]
    __table_args__ = (CheckConstraint("purpose IN ('verify','email_change','reset')"),)


class AccountSession(Base):
    __tablename__ = "sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("user_accounts.id", ondelete="CASCADE"), index=True)
    session_digest: Mapped[str] = mapped_column(String(64), unique=True)
    context: Mapped[str] = mapped_column(String(20), default="portal")
    created_at: Mapped[int]
    last_seen_at: Mapped[int]
    expires_at: Mapped[int]
    __table_args__ = (CheckConstraint("context = 'portal'"),)


class AuthLimit(Base):
    __tablename__ = "auth_limits"
    id: Mapped[int] = mapped_column(primary_key=True)
    key_digest: Mapped[str] = mapped_column(String(64), unique=True)
    window_start: Mapped[int]
    attempts: Mapped[int]
    __table_args__ = (Index("ix_auth_limits_window", "window_start"),)


class AccountMail(Base):
    """Account-mail queue contains references only; no plaintext bearer links."""
    __tablename__ = "account_mail"
    id: Mapped[int] = mapped_column(primary_key=True)
    token_id: Mapped[int] = mapped_column(ForeignKey("account_tokens.id", ondelete="CASCADE"), unique=True)
    status: Mapped[str] = mapped_column(String(20), default="queued")
    attempts: Mapped[int] = mapped_column(default=0)
    next_attempt_at: Mapped[int] = mapped_column(default=0)
    lease_until: Mapped[int] = mapped_column(default=0)
    lease_token: Mapped[str | None] = mapped_column(String(64))
    last_error_code: Mapped[str | None] = mapped_column(String(40))
    __table_args__ = (CheckConstraint("status IN ('queued','sending','sent','failed','cancelled')"),
                     Index("ix_account_mail_due", "status", "next_attempt_at"),
                     Index("ix_account_mail_lease", "status", "lease_until"))


# Register domain tables on the same metadata used by Alembic.
from . import training_models  # noqa: E402,F401
from . import certificate_models  # noqa: E402,F401
from . import station_models  # noqa: E402,F401
from . import chat_models  # noqa: E402,F401
from . import nfc_models  # noqa: E402,F401

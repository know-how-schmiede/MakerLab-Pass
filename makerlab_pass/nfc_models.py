"""Short-lived workstation reader links and explicit card enrollment jobs."""
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from .models import Base


class NfcReaderLink(Base):
    __tablename__ = 'nfc_reader_links'
    id: Mapped[int] = mapped_column(primary_key=True)
    secret_digest: Mapped[str] = mapped_column(String(64), unique=True)
    code_digest: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(160))
    account_id: Mapped[int | None] = mapped_column(ForeignKey('user_accounts.id', ondelete='CASCADE'))
    session_digest: Mapped[str | None] = mapped_column(ForeignKey('sessions.session_digest', ondelete='CASCADE'), index=True)
    expires_at: Mapped[int]
    last_seen_at: Mapped[int]


class NfcEnrollment(Base):
    __tablename__ = 'nfc_enrollments'
    id: Mapped[str] = mapped_column(String(48), primary_key=True)
    link_id: Mapped[int | None] = mapped_column(ForeignKey('nfc_reader_links.id', ondelete='CASCADE'), index=True)
    station_id: Mapped[int | None] = mapped_column(ForeignKey('stations.id', ondelete='CASCADE'), index=True)
    session_digest: Mapped[str | None] = mapped_column(ForeignKey('sessions.session_digest', ondelete='CASCADE'), index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey('user_accounts.id', ondelete='CASCADE'))
    expires_at: Mapped[int]
    snapshot: Mapped[str] = mapped_column(Text)
    replace_tag_id: Mapped[int | None] = mapped_column(ForeignKey('nfc_tags.id'))
    state: Mapped[str] = mapped_column(String(16), default='pending')
    uid_digest: Mapped[str | None] = mapped_column(String(64))
    uid_ciphertext: Mapped[str | None] = mapped_column(Text)
    saved_tag_id: Mapped[int | None] = mapped_column(ForeignKey('nfc_tags.id'))


class KioskCredential(Base):
    __tablename__ = 'kiosk_credentials'
    station_id: Mapped[int] = mapped_column(ForeignKey('stations.id', ondelete='CASCADE'), primary_key=True)
    secret_digest: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[str] = mapped_column(String(40))
    expires_at: Mapped[int]
    last_seen_at: Mapped[int] = mapped_column(default=0)


class EnrollmentCredential(Base):
    __tablename__ = 'enrollment_credentials'
    station_id: Mapped[int] = mapped_column(ForeignKey('stations.id', ondelete='CASCADE'), primary_key=True)
    secret_digest: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[str] = mapped_column(String(40))
    expires_at: Mapped[int]
    last_seen_at: Mapped[int] = mapped_column(default=0)
    reader_ready: Mapped[bool] = mapped_column(default=False)

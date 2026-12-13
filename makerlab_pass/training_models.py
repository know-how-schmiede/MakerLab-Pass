"""Version-bound training progress and repeatable, revocable records."""
from datetime import date
from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, LargeBinary, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .models import Base, utc_now


class Training(Base):
    __tablename__ = "trainings"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(60), unique=True)
    status: Mapped[str] = mapped_column(String(20), default="active")
    external_certificates_allowed: Mapped[bool] = mapped_column(Boolean, default=False)
    external_requires_practice: Mapped[bool] = mapped_column(Boolean, default=True)
    settings_revision: Mapped[int] = mapped_column(default=1)
    archive_reason: Mapped[str] = mapped_column(String(1000), default="", server_default="")
    __table_args__ = (CheckConstraint("status IN ('active','archived')"),)


class TrainingVersion(Base):
    __tablename__ = "training_versions"
    id: Mapped[int] = mapped_column(primary_key=True)
    training_id: Mapped[int] = mapped_column(ForeignKey("trainings.id"), index=True)
    language_code: Mapped[str] = mapped_column(String(15))
    version_number: Mapped[int]
    title: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    contact: Mapped[str] = mapped_column(String(300), default="")
    status: Mapped[str] = mapped_column(String(20), default="draft")
    validity_days: Mapped[int]
    requires_quiz: Mapped[bool] = mapped_column(Boolean, default=False)
    pass_percent: Mapped[int] = mapped_column(default=100)
    requires_practice: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_staff_confirmation: Mapped[bool] = mapped_column(Boolean, default=False)
    published_at: Mapped[str | None] = mapped_column(String(40))
    archive_reason: Mapped[str] = mapped_column(String(1000), default="", server_default="")
    edit_revision: Mapped[int] = mapped_column(default=1)
    practice_workflow: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    __table_args__ = (
        UniqueConstraint("training_id", "language_code", "version_number"),
        CheckConstraint("status IN ('draft','published','archived')"),
        CheckConstraint("validity_days BETWEEN 1 AND 3650"),
        CheckConstraint("pass_percent BETWEEN 1 AND 100"),
        CheckConstraint("version_number > 0 AND edit_revision > 0"),)


class TrainingChecklist(Base):
    __tablename__ = "training_checklists"
    id: Mapped[int] = mapped_column(primary_key=True)
    training_version_id: Mapped[int] = mapped_column(ForeignKey("training_versions.id"), unique=True)
    filename: Mapped[str] = mapped_column(String(180))
    source: Mapped[str] = mapped_column(Text)
    sha256: Mapped[str] = mapped_column(String(64))
    uploaded_by_account_id: Mapped[int | None] = mapped_column(ForeignKey("user_accounts.id", ondelete="SET NULL"))
    uploaded_at: Mapped[str] = mapped_column(String(40), default=utc_now)


class TrainingPractice(Base):
    __tablename__ = "training_practices"
    id: Mapped[int] = mapped_column(primary_key=True)
    attempt_id: Mapped[int | None] = mapped_column(ForeignKey("training_attempts.id"), index=True)
    certificate_id: Mapped[int | None] = mapped_column(ForeignKey("certificates.id"), index=True)
    round_number: Mapped[int] = mapped_column(default=1)
    edit_revision: Mapped[int] = mapped_column(default=1)
    checklist_source: Mapped[str] = mapped_column(Text)
    checklist_sha256: Mapped[str] = mapped_column(String(64))
    checked_json: Mapped[str] = mapped_column(Text, default="[]")
    notes: Mapped[str] = mapped_column(String(4000), default="")
    updated_at: Mapped[str] = mapped_column(String(40), default=utc_now)
    updated_by_account_id: Mapped[int | None] = mapped_column(ForeignKey("user_accounts.id", ondelete="SET NULL"))
    staff_confirmed_at: Mapped[str | None] = mapped_column(String(40))
    staff_confirmed_by_account_id: Mapped[int | None] = mapped_column(ForeignKey("user_accounts.id", ondelete="SET NULL"))
    participant_confirmed_at: Mapped[str | None] = mapped_column(String(40))
    participant_confirmed_name: Mapped[str | None] = mapped_column(String(201))
    correction_reason: Mapped[str] = mapped_column(String(1000), default="")
    __table_args__ = (UniqueConstraint("attempt_id", "round_number"),
                     UniqueConstraint("certificate_id", "round_number"),
                     CheckConstraint("(attempt_id IS NOT NULL AND certificate_id IS NULL) OR (attempt_id IS NULL AND certificate_id IS NOT NULL)"),
                     CheckConstraint("round_number > 0 AND edit_revision > 0"),)


class InstructionAppointment(Base):
    __tablename__ = 'instruction_appointments'
    id: Mapped[int] = mapped_column(primary_key=True)
    training_version_id: Mapped[int] = mapped_column(ForeignKey('training_versions.id'), index=True)
    starts_at: Mapped[str] = mapped_column(String(40), index=True)
    duration_minutes: Mapped[int]
    max_participants: Mapped[int | None]
    location: Mapped[str] = mapped_column(String(300))
    creator_account_id: Mapped[int | None] = mapped_column(ForeignKey('user_accounts.id', ondelete='SET NULL'))
    creator_name: Mapped[str] = mapped_column(String(201))
    created_at: Mapped[str] = mapped_column(String(40), default=utc_now)
    status: Mapped[str] = mapped_column(String(20), default='scheduled')
    edit_revision: Mapped[int] = mapped_column(default=1)
    checklist_source: Mapped[str] = mapped_column(Text)
    checklist_sha256: Mapped[str] = mapped_column(String(64))
    checked_json: Mapped[str] = mapped_column(Text, default='[]')
    notes: Mapped[str] = mapped_column(String(4000), default='')
    completed_at: Mapped[str | None] = mapped_column(String(40))
    conducted_by_account_id: Mapped[int | None] = mapped_column(ForeignKey('user_accounts.id', ondelete='SET NULL'))
    __table_args__ = (CheckConstraint("status IN ('scheduled','completed','cancelled')"),
                     CheckConstraint('max_participants IS NULL OR max_participants BETWEEN 1 AND 9999'),
                     CheckConstraint('duration_minutes BETWEEN 1 AND 1440 AND edit_revision > 0'),)


class InstructionBooking(Base):
    __tablename__ = 'instruction_bookings'
    id: Mapped[int] = mapped_column(primary_key=True)
    appointment_id: Mapped[int] = mapped_column(ForeignKey('instruction_appointments.id'), index=True)
    person_id: Mapped[int] = mapped_column(ForeignKey('people.id'), index=True)
    attempt_id: Mapped[int | None] = mapped_column(ForeignKey('training_attempts.id'))
    certificate_id: Mapped[int | None] = mapped_column(ForeignKey('certificates.id'))
    booked_at: Mapped[str] = mapped_column(String(40), default=utc_now)
    attendance: Mapped[str] = mapped_column(String(20), default='pending')
    protocol_id: Mapped[int | None] = mapped_column(ForeignKey('training_practices.id'))
    __table_args__ = (UniqueConstraint('appointment_id', 'person_id'),
                     CheckConstraint("attendance IN ('pending','present','absent')"),
                     CheckConstraint('(attempt_id IS NOT NULL AND certificate_id IS NULL) OR '
                                     '(attempt_id IS NULL AND certificate_id IS NOT NULL)'),)


class TrainingDocument(Base):
    __tablename__ = "training_documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    training_version_id: Mapped[int] = mapped_column(ForeignKey("training_versions.id"), unique=True)
    filename: Mapped[str] = mapped_column(String(180))
    sha256: Mapped[str] = mapped_column(String(64))
    page_count: Mapped[int]
    data: Mapped[bytes] = mapped_column(LargeBinary, deferred=True)
    __table_args__ = (CheckConstraint("page_count BETWEEN 1 AND 150"),)


class TrainingPage(Base):
    __tablename__ = "training_pages"
    id: Mapped[int] = mapped_column(primary_key=True)
    training_version_id: Mapped[int] = mapped_column(ForeignKey("training_versions.id"), index=True)
    position: Mapped[int]
    title: Mapped[str] = mapped_column(String(160))
    content: Mapped[str] = mapped_column(Text)
    is_required: Mapped[bool] = mapped_column(Boolean, default=True)
    video_url: Mapped[str] = mapped_column(String(1000), default="")
    document_id: Mapped[int | None] = mapped_column(ForeignKey("training_documents.id"))
    document_page_number: Mapped[int | None]
    __table_args__ = (UniqueConstraint("training_version_id", "position"), CheckConstraint("position > 0"))


class TrainingAsset(Base):
    __tablename__ = "training_assets"
    id: Mapped[int] = mapped_column(primary_key=True)
    page_id: Mapped[int] = mapped_column(ForeignKey("training_pages.id"), index=True)
    filename: Mapped[str] = mapped_column(String(180))
    content_type: Mapped[str] = mapped_column(String(40))
    alt_text: Mapped[str] = mapped_column(String(300), default="")
    data: Mapped[bytes] = mapped_column(LargeBinary, deferred=True)
    __table_args__ = (CheckConstraint("content_type IN ('application/pdf','image/png','image/jpeg','image/webp')"),)


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"
    id: Mapped[int] = mapped_column(primary_key=True)
    training_version_id: Mapped[int] = mapped_column(ForeignKey("training_versions.id"), index=True)
    position: Mapped[int]
    question_text: Mapped[str] = mapped_column(Text)
    __table_args__ = (UniqueConstraint("training_version_id", "position"), CheckConstraint("position > 0"))


class QuizOption(Base):
    __tablename__ = "quiz_options"
    id: Mapped[int] = mapped_column(primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("quiz_questions.id"), index=True)
    position: Mapped[int]
    answer_text: Mapped[str] = mapped_column(Text)
    is_correct: Mapped[bool] = mapped_column(Boolean)
    __table_args__ = (UniqueConstraint("question_id", "position"),)


class TrainingAssignment(Base):
    __tablename__ = "training_assignments"
    id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("people.id"), index=True)
    training_id: Mapped[int] = mapped_column(ForeignKey("trainings.id"))
    assigned_by_account_id: Mapped[int | None] = mapped_column(ForeignKey("user_accounts.id", ondelete="SET NULL"))
    assigned_at: Mapped[str] = mapped_column(String(40), default=utc_now)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    __table_args__ = (UniqueConstraint("person_id", "training_id"),)


class TrainingAttempt(Base):
    __tablename__ = "training_attempts"
    id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("people.id"), index=True)
    training_version_id: Mapped[int] = mapped_column(ForeignKey("training_versions.id"), index=True)
    started_at: Mapped[str] = mapped_column(String(40), default=utc_now)
    reading_confirmed_at: Mapped[str | None] = mapped_column(String(40))
    reading_confirmed_name: Mapped[str | None] = mapped_column(String(201))
    quiz_passed_at: Mapped[str | None] = mapped_column(String(40))
    practice_confirmed_at: Mapped[str | None] = mapped_column(String(40))
    practice_confirmed_by_account_id: Mapped[int | None] = mapped_column(ForeignKey("user_accounts.id", ondelete="SET NULL"))
    staff_confirmed_at: Mapped[str | None] = mapped_column(String(40))
    staff_confirmed_by_account_id: Mapped[int | None] = mapped_column(ForeignKey("user_accounts.id", ondelete="SET NULL"))
    completed_at: Mapped[str | None] = mapped_column(String(40))


class PageProgress(Base):
    __tablename__ = "page_progress"
    attempt_id: Mapped[int] = mapped_column(ForeignKey("training_attempts.id"), primary_key=True)
    page_id: Mapped[int] = mapped_column(ForeignKey("training_pages.id"), primary_key=True)
    visited_at: Mapped[str] = mapped_column(String(40), default=utc_now)


class QuizSubmission(Base):
    __tablename__ = "quiz_submissions"
    id: Mapped[int] = mapped_column(primary_key=True)
    attempt_id: Mapped[int] = mapped_column(ForeignKey("training_attempts.id"), index=True)
    submitted_at: Mapped[str] = mapped_column(String(40), default=utc_now)
    correct_count: Mapped[int]
    question_count: Mapped[int]
    passed: Mapped[bool] = mapped_column(Boolean)
    __table_args__ = (CheckConstraint("correct_count >= 0 AND question_count > 0 AND correct_count <= question_count"),)


class TrainingRecord(Base):
    __tablename__ = "training_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    person_id: Mapped[int] = mapped_column(ForeignKey("people.id"), index=True)
    training_id: Mapped[int] = mapped_column(ForeignKey("trainings.id"), index=True)
    training_version_id: Mapped[int] = mapped_column(ForeignKey("training_versions.id"))
    attempt_id: Mapped[int | None] = mapped_column(ForeignKey("training_attempts.id"), unique=True)
    certificate_id: Mapped[int | None] = mapped_column(ForeignKey("certificates.id"), unique=True)
    completion_type: Mapped[str] = mapped_column(String(20))
    completed_on: Mapped[date] = mapped_column(Date)
    expires_on: Mapped[date] = mapped_column(Date)
    confirmed_by_account_id: Mapped[int | None] = mapped_column(ForeignKey("user_accounts.id", ondelete="SET NULL"))
    revoked_at: Mapped[str | None] = mapped_column(String(40))
    revoked_by_account_id: Mapped[int | None] = mapped_column(ForeignKey("user_accounts.id", ondelete="SET NULL"))
    revocation_reason: Mapped[str] = mapped_column(String(500), default="")
    confirmation_key: Mapped[str | None] = mapped_column(String(32), unique=True)
    __table_args__ = (
        CheckConstraint("completion_type IN ('digital','in_person','external_certificate')"),
        CheckConstraint("expires_on >= completed_on"),
        CheckConstraint("(completion_type = 'digital' AND attempt_id IS NOT NULL AND certificate_id IS NULL) OR "
                        "(completion_type = 'in_person' AND attempt_id IS NULL AND certificate_id IS NULL) OR "
                        "(completion_type = 'external_certificate' AND attempt_id IS NULL AND certificate_id IS NOT NULL)"),)

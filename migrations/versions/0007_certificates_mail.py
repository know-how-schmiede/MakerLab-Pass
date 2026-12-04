"""External evidence, activity requirements and encrypted notification outbox."""
from alembic import op
import sqlalchemy as sa

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("trainings", sa.Column("external_certificates_allowed", sa.Boolean, nullable=False, server_default=sa.false()))
    op.add_column("trainings", sa.Column("external_requires_practice", sa.Boolean, nullable=False, server_default=sa.true()))
    op.add_column("trainings", sa.Column("settings_revision", sa.Integer, nullable=False, server_default="1"))
    op.create_table("certificates",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("person_id", sa.Integer, sa.ForeignKey("people.id"), nullable=False),
        sa.Column("training_version_id", sa.Integer, sa.ForeignKey("training_versions.id"), nullable=False),
        sa.Column("filename", sa.String(180), nullable=False),
        sa.Column("data", sa.LargeBinary),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("uploaded_at", sa.String(40), nullable=False),
        sa.Column("review_status", sa.String(20), nullable=False),
        sa.Column("reviewed_by_account_id", sa.Integer, sa.ForeignKey("user_accounts.id", ondelete="SET NULL")),
        sa.Column("reviewed_at", sa.String(40)),
        sa.Column("rejection_reason", sa.String(500), nullable=False),
        sa.Column("completed_on", sa.Date), sa.Column("expires_on", sa.Date),
        sa.Column("requires_practice", sa.Boolean, nullable=False),
        sa.Column("practice_confirmed_at", sa.String(40)),
        sa.Column("practice_confirmed_by_account_id", sa.Integer, sa.ForeignKey("user_accounts.id", ondelete="SET NULL")),
        sa.Column("deleted_at", sa.String(40)),
        sa.CheckConstraint("review_status IN ('pending','accepted','rejected','deleted')"),
        sa.CheckConstraint("expires_on IS NULL OR expires_on >= completed_on"))
    op.create_index("ix_certificates_person_id", "certificates", ["person_id"])
    op.create_table("activities",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(160), unique=True, nullable=False),
        sa.Column("equipment", sa.String(160), nullable=False),
        sa.Column("usage_mode", sa.String(20), nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False),
        sa.Column("revision", sa.Integer, nullable=False),
        sa.CheckConstraint("usage_mode IN ('supervised','independent')"))
    op.create_table("activity_requirements",
        sa.Column("activity_id", sa.Integer, sa.ForeignKey("activities.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("training_id", sa.Integer, sa.ForeignKey("trainings.id"), primary_key=True))
    op.create_table("mail_outbox",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("recipient_account_id", sa.Integer, sa.ForeignKey("user_accounts.id", ondelete="SET NULL")),
        sa.Column("template_key", sa.String(20), nullable=False),
        sa.Column("payload_ciphertext", sa.Text, nullable=False),
        sa.Column("message_id", sa.String(100), nullable=False, unique=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("attempt_count", sa.Integer, nullable=False),
        sa.Column("next_attempt_at", sa.Integer, nullable=False),
        sa.Column("lease_until", sa.Integer, nullable=False),
        sa.Column("lease_token", sa.String(64)),
        sa.Column("created_at", sa.String(40), nullable=False),
        sa.Column("sent_at", sa.String(40)),
        sa.Column("last_error_code", sa.String(40)),
        sa.CheckConstraint("template_key IN ('test','expiry')"),
        sa.CheckConstraint("status IN ('queued','sending','sent','failed','cancelled')"))
    op.create_index("ix_mail_outbox_recipient_account_id", "mail_outbox", ["recipient_account_id"])
    op.create_index("ix_outbox_due", "mail_outbox", ["status", "next_attempt_at"])
    op.create_index("ix_outbox_lease", "mail_outbox", ["status", "lease_until"])
    op.create_table("notification_jobs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("person_id", sa.Integer, sa.ForeignKey("people.id"), nullable=False),
        sa.Column("training_id", sa.Integer, sa.ForeignKey("trainings.id"), nullable=False),
        sa.Column("effective_expires_on", sa.Date, nullable=False),
        sa.Column("threshold_days", sa.Integer, nullable=False),
        sa.Column("outbox_id", sa.Integer, sa.ForeignKey("mail_outbox.id"), nullable=False, unique=True),
        sa.UniqueConstraint("person_id", "training_id", "effective_expires_on", "threshold_days"))
    op.create_index("ix_notification_jobs_person_id", "notification_jobs", ["person_id"])
    source = sa.Table("training_records", sa.MetaData(), autoload_with=op.get_bind())
    for constraint in list(source.constraints):
        if isinstance(constraint, sa.CheckConstraint) and "completion_type" in str(constraint.sqltext):
            source.constraints.remove(constraint)
    source.append_constraint(sa.CheckConstraint("completion_type IN ('digital','in_person','external_certificate')", name="ck_record_type"))
    source.append_constraint(sa.CheckConstraint(
        "(completion_type = 'digital' AND attempt_id IS NOT NULL AND certificate_id IS NULL) OR "
        "(completion_type = 'in_person' AND attempt_id IS NULL AND certificate_id IS NULL) OR "
        "(completion_type = 'external_certificate' AND attempt_id IS NULL AND certificate_id IS NOT NULL)", name="ck_record_source"))
    with op.batch_alter_table("training_records", copy_from=source, recreate="always") as batch:
        batch.add_column(sa.Column("certificate_id", sa.Integer, sa.ForeignKey("certificates.id", name="fk_record_certificate")))
        batch.create_unique_constraint("uq_record_certificate", ["certificate_id"])


def downgrade():
    raise RuntimeError("Restore the pre-update backup to retain certificate and notification history.")

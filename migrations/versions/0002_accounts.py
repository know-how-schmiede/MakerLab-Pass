"""Portal accounts, revocable sessions and transactional account mail."""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("organization_units",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(150), nullable=False, unique=True),
        sa.Column("unit_type", sa.String(20), nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False),
        sa.CheckConstraint("unit_type IN ('faculty','organization')"))
    op.create_table("study_programs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("faculty_id", sa.Integer, sa.ForeignKey("organization_units.id"), nullable=False),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("is_active", sa.Boolean, nullable=False))
    # Nullable additions preserve existing bootstrap profiles, which must be completed in the portal.
    op.add_column("people", sa.Column("date_of_birth", sa.Date))
    op.add_column("people", sa.Column("phone", sa.String(50), nullable=False, server_default=""))
    # SQLite supports nullable REFERENCES additions without rebuilding a referenced table.
    op.execute("ALTER TABLE people ADD COLUMN organization_unit_id INTEGER REFERENCES organization_units(id)")
    op.execute("ALTER TABLE people ADD COLUMN study_program_id INTEGER REFERENCES study_programs(id)")
    op.add_column("user_accounts", sa.Column("email_verified_at", sa.String(40)))
    # Only already active, explicitly provisioned bootstrap accounts are trusted.
    op.execute("UPDATE user_accounts SET email_verified_at = strftime('%Y-%m-%dT%H:%M:%SZ','now') WHERE status = 'active'")
    op.add_column("audit_events", sa.Column("changes_json", sa.Text))
    op.add_column("audit_events", sa.Column("request_id", sa.String(40)))
    op.create_index("ix_audit_events_request_id", "audit_events", ["request_id"])
    op.create_table("allowed_email_domains",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("domain_normalized", sa.String(253), nullable=False, unique=True),
        sa.Column("is_active", sa.Boolean, nullable=False))
    op.create_table("system_settings",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("key", sa.String(60), nullable=False, unique=True),
        sa.Column("value_json", sa.Text, nullable=False))
    op.create_table("account_tokens",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("account_id", sa.Integer, sa.ForeignKey("user_accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("purpose", sa.String(20), nullable=False),
        sa.Column("nonce", sa.String(64), nullable=False, unique=True),
        sa.Column("token_digest", sa.String(64), nullable=False, unique=True),
        sa.Column("pending_email", sa.String(254)),
        sa.Column("expires_at", sa.Integer, nullable=False),
        sa.Column("used_at", sa.Integer), sa.Column("revoked_at", sa.Integer),
        sa.CheckConstraint("purpose IN ('verify','email_change','reset')"))
    op.create_index("ix_account_tokens_account_id", "account_tokens", ["account_id"])
    op.create_table("sessions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("account_id", sa.Integer, sa.ForeignKey("user_accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_digest", sa.String(64), nullable=False, unique=True),
        sa.Column("context", sa.String(20), nullable=False),
        sa.Column("created_at", sa.Integer, nullable=False),
        sa.Column("last_seen_at", sa.Integer, nullable=False),
        sa.Column("expires_at", sa.Integer, nullable=False),
        sa.CheckConstraint("context = 'portal'"))
    op.create_index("ix_sessions_account_id", "sessions", ["account_id"])
    op.create_table("auth_limits",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("key_digest", sa.String(64), nullable=False, unique=True),
        sa.Column("window_start", sa.Integer, nullable=False),
        sa.Column("attempts", sa.Integer, nullable=False))
    op.create_table("account_mail",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("token_id", sa.Integer, sa.ForeignKey("account_tokens.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("attempts", sa.Integer, nullable=False),
        sa.Column("next_attempt_at", sa.Integer, nullable=False),
        sa.Column("lease_until", sa.Integer, nullable=False),
        sa.Column("lease_token", sa.String(64)),
        sa.Column("last_error_code", sa.String(40)),
        sa.CheckConstraint("status IN ('queued','sending','sent','failed','cancelled')"))
    op.create_index("ix_account_mail_due", "account_mail", ["status", "next_attempt_at"])
    op.create_index("ix_account_mail_lease", "account_mail", ["status", "lease_until"])
    op.create_index("ix_auth_limits_window", "auth_limits", ["window_start"])
    op.execute("INSERT INTO organization_units (name, unit_type, is_active) VALUES ('Fakultät für Technik', 'faculty', 1)")
    op.execute("INSERT INTO system_settings (key, value_json) SELECT 'default_organization', CAST(id AS TEXT) FROM organization_units WHERE name = 'Fakultät für Technik'")
    op.execute("INSERT INTO system_settings (key, value_json) VALUES ('idle_minutes','30'), ('session_hours','12')")
    op.execute("INSERT INTO allowed_email_domains (domain_normalized, is_active) VALUES ('hs-pforzheim.de', 1)")


def downgrade():
    raise RuntimeError("Restore a consistent backup instead of downgrading runtime data")

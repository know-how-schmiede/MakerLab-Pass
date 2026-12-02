"""Initial account and audit tables."""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("people",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("first_name", sa.String(100), nullable=False),
        sa.Column("last_name", sa.String(100), nullable=False),
        sa.Column("person_group", sa.String(30), nullable=False),
        sa.CheckConstraint("person_group IN ('student','employee','external')"))
    op.create_table("user_accounts",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("person_id", sa.Integer, sa.ForeignKey("people.id"), nullable=False, unique=True),
        sa.Column("email_normalized", sa.String(254), nullable=False, unique=True),
        sa.Column("password_hash", sa.Text, nullable=False),
        sa.Column("role", sa.String(30), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.CheckConstraint("role IN ('system_admin','admin','staff','participant')"),
        sa.CheckConstraint("status IN ('active','pending','blocked')"))
    op.create_table("audit_events",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("actor_account_id", sa.Integer, sa.ForeignKey("user_accounts.id", ondelete="SET NULL")),
        sa.Column("action", sa.String(80), nullable=False),
        sa.Column("target_account_id", sa.Integer, sa.ForeignKey("user_accounts.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.String(40), nullable=False),
        sa.Column("result", sa.String(20), nullable=False))
    op.create_index("ix_audit_events_created_at", "audit_events", ["created_at"])


def downgrade():
    raise RuntimeError("Restore a consistent backup instead of downgrading runtime data")

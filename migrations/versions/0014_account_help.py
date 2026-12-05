"""Persist dismissal of the first-steps card without changing existing accounts."""
from alembic import op
import sqlalchemy as sa

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("account_help_state",
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("user_accounts.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("dismissed_at", sa.String(40), nullable=False))


def downgrade():
    raise RuntimeError("Restore a backup to return to a schema without persistent first-steps preferences.")

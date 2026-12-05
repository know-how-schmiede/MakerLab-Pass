"""Persist each account's interface language, retaining English for existing users."""
from alembic import op
import sqlalchemy as sa

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade():
    # SQLite checks a column-level constraint without rebuilding referenced accounts.
    op.add_column("user_accounts", sa.Column("ui_language", sa.String(2),
        sa.CheckConstraint("ui_language IN ('en','de')", name="ck_user_accounts_ui_language"),
        nullable=False, server_default="en"))


def downgrade():
    op.drop_column("user_accounts", "ui_language")

"""Persist participant-visible reasons for archiving an entire module."""
from alembic import op
import sqlalchemy as sa

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("trainings", sa.Column("archive_reason", sa.String(1000), nullable=False, server_default=""))


def downgrade():
    raise RuntimeError("Restore a backup to return to a schema without module archive reasons.")

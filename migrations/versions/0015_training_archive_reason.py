"""Keep the participant-visible reason for archiving an instruction version."""
from alembic import op
import sqlalchemy as sa

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("training_versions", sa.Column("archive_reason", sa.String(1000),
                                                nullable=False, server_default=""))


def downgrade():
    raise RuntimeError("Restore a backup to return to a schema without instruction archive reasons.")

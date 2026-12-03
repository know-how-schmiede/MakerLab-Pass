"""Administrative account creation without email and mandatory initial password change."""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("user_accounts", sa.Column("admin_provisioned_at", sa.String(40)))
    op.add_column("user_accounts", sa.Column("must_change_password", sa.Boolean,
                                          nullable=False, server_default=sa.false()))


def downgrade():
    raise RuntimeError("Restore a consistent backup instead of downgrading runtime data")

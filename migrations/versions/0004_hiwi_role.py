"""Allow the read-only Hiwi role while preserving account references."""
from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    # Snapshot of schema 0003, including both unique keys, status check and FK.
    # The runtime migration wrapper disables FK enforcement for this connection
    # outside the transaction and checks references before committing the rebuild.
    old = sa.Table("user_accounts", sa.MetaData(),
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("person_id", sa.Integer, sa.ForeignKey("people.id"), nullable=False, unique=True),
        sa.Column("email_normalized", sa.String(254), nullable=False, unique=True),
        sa.Column("password_hash", sa.Text, nullable=False),
        sa.Column("role", sa.String(30), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("email_verified_at", sa.String(40)),
        sa.Column("admin_provisioned_at", sa.String(40)),
        sa.Column("must_change_password", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.CheckConstraint("role IN ('system_admin','admin','staff','participant')", name="ck_user_accounts_role"),
        sa.CheckConstraint("status IN ('active','pending','blocked')", name="ck_user_accounts_status"))
    with op.batch_alter_table("user_accounts", recreate="always", copy_from=old) as batch:
        batch.drop_constraint("ck_user_accounts_role", type_="check")
        batch.create_check_constraint("ck_user_accounts_role",
            "role IN ('system_admin','admin','staff','hiwi','participant')")


def downgrade():
    raise RuntimeError("Restore a consistent backup instead of downgrading runtime data")

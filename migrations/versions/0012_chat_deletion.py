"""Protect deleted histories against ID reuse and stale creation forms."""
from alembic import op
import sqlalchemy as sa

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("user_accounts", sa.Column("chat_revision", sa.Integer(),
        sa.CheckConstraint("chat_revision >= 0", name="ck_user_accounts_chat_revision"),
        nullable=False, server_default="0"))
    op.create_table("chat_id_sequence",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("next_conversation_id", sa.Integer(), nullable=False),
        sa.CheckConstraint("id = 1"), sa.CheckConstraint("next_conversation_id > 0"))
    op.execute("INSERT INTO chat_id_sequence(id,next_conversation_id) "
               "SELECT 1,COALESCE(MAX(id),0)+1 FROM conversations")


def downgrade():
    raise RuntimeError("Restore a backup to return to a schema without chat deletion safeguards.")

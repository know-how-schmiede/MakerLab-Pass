"""Individual team reads only for messages sent to MakerLab by admin accounts."""
from alembic import op
import sqlalchemy as sa

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("chat_messages", sa.Column("individual_team_reads", sa.Boolean(), nullable=False,
                                            server_default=sa.false()))
    op.create_table("chat_reader_receipts",
        sa.Column("message_id", sa.Integer(), sa.ForeignKey("chat_messages.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("user_accounts.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("read_at", sa.Integer(), nullable=False))
    # Historical messages have no sender-role snapshot. Preserve known readers
    # using the role at upgrade; never invent reads for all team members.
    op.execute("""UPDATE chat_messages SET individual_team_reads=1
        WHERE sender_account_id IN (SELECT id FROM user_accounts WHERE role IN ('admin','system_admin'))
        AND id IN (SELECT r.message_id FROM chat_message_receipts r JOIN conversation_members m
                   ON m.id=r.recipient_member_id WHERE m.member_kind='contact')""")
    op.execute("""INSERT INTO chat_reader_receipts(message_id,account_id,read_at)
        SELECT r.message_id,r.read_by_account_id,r.read_at FROM chat_message_receipts r
        JOIN chat_messages m ON m.id=r.message_id WHERE m.individual_team_reads=1
        AND r.read_at IS NOT NULL AND r.read_by_account_id IS NOT NULL""")


def downgrade():
    raise RuntimeError("Restore a backup to return to a schema without individual admin-message reads.")

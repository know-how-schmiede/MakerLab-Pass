"""Durable, configurable daily activity-log export."""
from alembic import op
import sqlalchemy as sa

revision = '0024'
down_revision = '0023'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('activity_log_entries',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('day', sa.String(10), nullable=False),
        sa.Column('payload_json', sa.Text(), nullable=False),
        sqlite_autoincrement=True)
    op.create_index('ix_activity_log_entries_day', 'activity_log_entries', ['day'])


def downgrade():
    raise RuntimeError('Restore a backup to remove activity-log export.')

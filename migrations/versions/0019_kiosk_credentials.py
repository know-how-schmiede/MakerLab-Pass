"""Read-only HTTP test station credentials; preserve all cards and visits."""
from alembic import op
import sqlalchemy as sa

revision='0019'
down_revision='0018'
branch_labels=None
depends_on=None


def upgrade():
    op.create_table('kiosk_credentials',
        sa.Column('station_id',sa.Integer(),sa.ForeignKey('stations.id',ondelete='CASCADE'),primary_key=True),
        sa.Column('secret_digest',sa.String(64),nullable=False,unique=True),
        sa.Column('created_at',sa.String(40),nullable=False),
        sa.Column('expires_at',sa.Integer(),nullable=False),
        sa.Column('last_seen_at',sa.Integer(),nullable=False))


def downgrade():
    raise RuntimeError('Restore a backup to return to a schema without display station credentials.')

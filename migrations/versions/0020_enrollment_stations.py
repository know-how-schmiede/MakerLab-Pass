"""Persistent enrollment stations with session-owned, exclusive scan jobs."""
from alembic import op
import sqlalchemy as sa

revision = '0020'
down_revision = '0019'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('enrollment_credentials',
        sa.Column('station_id', sa.Integer(), sa.ForeignKey('stations.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('secret_digest', sa.String(64), nullable=False, unique=True),
        sa.Column('created_at', sa.String(40), nullable=False),
        sa.Column('expires_at', sa.Integer(), nullable=False),
        sa.Column('last_seen_at', sa.Integer(), nullable=False),
        sa.Column('reader_ready', sa.Boolean(), nullable=False))
    with op.batch_alter_table('nfc_enrollments') as batch:
        batch.alter_column('link_id', existing_type=sa.Integer(), nullable=True)
        batch.add_column(sa.Column('station_id', sa.Integer(), nullable=True))
        batch.add_column(sa.Column('session_digest', sa.String(64), nullable=True))
        batch.create_foreign_key('fk_enrollment_station', 'stations', ['station_id'], ['id'], ondelete='CASCADE')
        batch.create_foreign_key('fk_enrollment_session', 'sessions', ['session_digest'], ['session_digest'], ondelete='CASCADE')
        batch.create_index('ix_nfc_enrollments_station_id', ['station_id'])
        batch.create_index('ix_nfc_enrollments_session_digest', ['session_digest'])
    op.create_index('uq_station_open_enrollment', 'nfc_enrollments', ['station_id'], unique=True,
                    sqlite_where=sa.text("station_id IS NOT NULL AND state IN ('pending', 'captured')"))


def downgrade():
    raise RuntimeError('Restore a backup to remove persistent enrollment stations.')

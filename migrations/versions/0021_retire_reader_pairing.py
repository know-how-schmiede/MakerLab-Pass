"""Remove obsolete reader pairing; preserve station jobs, cards and credentials."""
from alembic import op
import sqlalchemy as sa

revision = '0021'
down_revision = '0020'
branch_labels = None
depends_on = None


def upgrade():
    # These are transient legacy scan previews, never the saved card assignments.
    op.execute('DELETE FROM nfc_enrollments WHERE station_id IS NULL OR session_digest IS NULL')
    with op.batch_alter_table('nfc_enrollments', naming_convention={
            'fk': 'fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s'}) as batch:
        batch.drop_constraint('fk_nfc_enrollments_link_id_nfc_reader_links', type_='foreignkey')
        batch.drop_index('ix_nfc_enrollments_link_id')
        batch.drop_column('link_id')
        batch.alter_column('station_id', existing_type=sa.Integer(), nullable=False)
        batch.alter_column('session_digest', existing_type=sa.String(64), nullable=False)
    op.drop_table('nfc_reader_links')


def downgrade():
    raise RuntimeError('Restore a backup to return to obsolete reader pairing.')

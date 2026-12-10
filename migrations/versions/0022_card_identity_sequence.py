"""Keep deleted card numbers distinct from newly registered assignments."""
from alembic import op

revision = '0022'
down_revision = '0021'
branch_labels = None
depends_on = None


def upgrade():
    # Existing card numbers/references stay unchanged. Future numbers are never
    # reused after deletion, including when the last card row has been removed.
    with op.batch_alter_table('nfc_tags', recreate='always',
                             table_kwargs={'sqlite_autoincrement': True}):
        pass


def downgrade():
    raise RuntimeError('Restore a backup to return to reusable card numbers.')

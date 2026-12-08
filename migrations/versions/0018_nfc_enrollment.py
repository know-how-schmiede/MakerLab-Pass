"""Session-bound reader pairing and short-lived explicit NFC enrollment."""
from alembic import op
import sqlalchemy as sa

revision = '0018'
down_revision = '0017'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('nfc_reader_links',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('secret_digest', sa.String(64), nullable=False, unique=True),
        sa.Column('code_digest', sa.String(64), nullable=False, unique=True),
        sa.Column('name', sa.String(160), nullable=False),
        sa.Column('account_id', sa.Integer(), sa.ForeignKey('user_accounts.id', ondelete='CASCADE')),
        sa.Column('session_digest', sa.String(64), sa.ForeignKey('sessions.session_digest', ondelete='CASCADE')),
        sa.Column('expires_at', sa.Integer(), nullable=False),
        sa.Column('last_seen_at', sa.Integer(), nullable=False))
    op.create_index('ix_nfc_reader_links_session_digest', 'nfc_reader_links', ['session_digest'])
    op.create_table('nfc_enrollments',
        sa.Column('id', sa.String(48), primary_key=True),
        sa.Column('link_id', sa.Integer(), sa.ForeignKey('nfc_reader_links.id', ondelete='CASCADE'), nullable=False),
        sa.Column('account_id', sa.Integer(), sa.ForeignKey('user_accounts.id', ondelete='CASCADE'), nullable=False),
        sa.Column('expires_at', sa.Integer(), nullable=False),
        sa.Column('snapshot', sa.Text(), nullable=False),
        sa.Column('replace_tag_id', sa.Integer(), sa.ForeignKey('nfc_tags.id')),
        sa.Column('state', sa.String(16), nullable=False),
        sa.Column('uid_digest', sa.String(64)),
        sa.Column('uid_ciphertext', sa.Text()),
        sa.Column('saved_tag_id', sa.Integer(), sa.ForeignKey('nfc_tags.id')))
    op.create_index('ix_nfc_enrollments_link_id', 'nfc_enrollments', ['link_id'])


def downgrade():
    raise RuntimeError('Restore a backup to return to a schema without NFC enrollment.')

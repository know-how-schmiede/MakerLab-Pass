"""Version-bound Markdown checklists and two-party personal instruction protocols."""
from alembic import op
import sqlalchemy as sa

revision = '0023'
down_revision = '0022'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('training_versions', sa.Column('practice_workflow', sa.Boolean(), nullable=False, server_default='0'))
    op.create_table('training_checklists',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('training_version_id', sa.Integer(), sa.ForeignKey('training_versions.id'), nullable=False, unique=True),
        sa.Column('filename', sa.String(180), nullable=False),
        sa.Column('source', sa.Text(), nullable=False),
        sa.Column('sha256', sa.String(64), nullable=False),
        sa.Column('uploaded_by_account_id', sa.Integer(), sa.ForeignKey('user_accounts.id', ondelete='SET NULL')),
        sa.Column('uploaded_at', sa.String(40), nullable=False))
    op.create_table('training_practices',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('attempt_id', sa.Integer(), sa.ForeignKey('training_attempts.id')),
        sa.Column('certificate_id', sa.Integer(), sa.ForeignKey('certificates.id')),
        sa.Column('round_number', sa.Integer(), nullable=False),
        sa.Column('edit_revision', sa.Integer(), nullable=False),
        sa.Column('checklist_source', sa.Text(), nullable=False),
        sa.Column('checklist_sha256', sa.String(64), nullable=False),
        sa.Column('checked_json', sa.Text(), nullable=False),
        sa.Column('notes', sa.String(4000), nullable=False),
        sa.Column('updated_at', sa.String(40), nullable=False),
        sa.Column('updated_by_account_id', sa.Integer(), sa.ForeignKey('user_accounts.id', ondelete='SET NULL')),
        sa.Column('staff_confirmed_at', sa.String(40)),
        sa.Column('staff_confirmed_by_account_id', sa.Integer(), sa.ForeignKey('user_accounts.id', ondelete='SET NULL')),
        sa.Column('participant_confirmed_at', sa.String(40)),
        sa.Column('participant_confirmed_name', sa.String(201)),
        sa.Column('correction_reason', sa.String(1000), nullable=False),
        sa.UniqueConstraint('attempt_id', 'round_number'),
        sa.UniqueConstraint('certificate_id', 'round_number'),
        sa.CheckConstraint('(attempt_id IS NOT NULL AND certificate_id IS NULL) OR (attempt_id IS NULL AND certificate_id IS NOT NULL)'),
        sa.CheckConstraint('round_number > 0 AND edit_revision > 0'))
    op.create_index('ix_training_practices_attempt_id', 'training_practices', ['attempt_id'])
    op.create_index('ix_training_practices_certificate_id', 'training_practices', ['certificate_id'])
    # Existing published versions and records keep their historical rules.
    op.execute("UPDATE training_versions SET practice_workflow = 1 WHERE status = 'draft'")


def downgrade():
    raise RuntimeError('Restore a backup to return to the single-party practice workflow.')

"""Bookable group appointments and explicit attendance for personal instruction."""
from alembic import op
import sqlalchemy as sa

revision = '0025'
down_revision = '0024'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('instruction_appointments',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('training_version_id', sa.Integer(), sa.ForeignKey('training_versions.id'), nullable=False),
        sa.Column('starts_at', sa.String(40), nullable=False),
        sa.Column('duration_minutes', sa.Integer(), nullable=False),
        sa.Column('location', sa.String(300), nullable=False),
        sa.Column('creator_account_id', sa.Integer(), sa.ForeignKey('user_accounts.id', ondelete='SET NULL')),
        sa.Column('creator_name', sa.String(201), nullable=False),
        sa.Column('created_at', sa.String(40), nullable=False),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('edit_revision', sa.Integer(), nullable=False),
        sa.Column('checklist_source', sa.Text(), nullable=False),
        sa.Column('checklist_sha256', sa.String(64), nullable=False),
        sa.Column('checked_json', sa.Text(), nullable=False),
        sa.Column('notes', sa.String(4000), nullable=False),
        sa.Column('completed_at', sa.String(40)),
        sa.Column('conducted_by_account_id', sa.Integer(), sa.ForeignKey('user_accounts.id', ondelete='SET NULL')),
        sa.CheckConstraint("status IN ('scheduled','completed','cancelled')"),
        sa.CheckConstraint('duration_minutes BETWEEN 1 AND 1440 AND edit_revision > 0'))
    op.create_index('ix_instruction_appointments_training_version_id', 'instruction_appointments', ['training_version_id'])
    op.create_index('ix_instruction_appointments_starts_at', 'instruction_appointments', ['starts_at'])
    op.create_table('instruction_bookings',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('appointment_id', sa.Integer(), sa.ForeignKey('instruction_appointments.id'), nullable=False),
        sa.Column('person_id', sa.Integer(), sa.ForeignKey('people.id'), nullable=False),
        sa.Column('attempt_id', sa.Integer(), sa.ForeignKey('training_attempts.id')),
        sa.Column('certificate_id', sa.Integer(), sa.ForeignKey('certificates.id')),
        sa.Column('booked_at', sa.String(40), nullable=False),
        sa.Column('attendance', sa.String(20), nullable=False),
        sa.Column('protocol_id', sa.Integer(), sa.ForeignKey('training_practices.id')),
        sa.UniqueConstraint('appointment_id', 'person_id'),
        sa.CheckConstraint("attendance IN ('pending','present','absent')"),
        sa.CheckConstraint('(attempt_id IS NOT NULL AND certificate_id IS NULL) OR (attempt_id IS NULL AND certificate_id IS NOT NULL)'))
    op.create_index('ix_instruction_bookings_appointment_id', 'instruction_bookings', ['appointment_id'])
    op.create_index('ix_instruction_bookings_person_id', 'instruction_bookings', ['person_id'])


def downgrade():
    op.drop_table('instruction_bookings')
    op.drop_table('instruction_appointments')

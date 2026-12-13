"""Optional capacity preserves existing appointments; new forms require a limit."""
from alembic import op
import sqlalchemy as sa

revision = '0026'
down_revision = '0025'
branch_labels = None
depends_on = None


def upgrade():
    op.add_column('instruction_appointments', sa.Column('max_participants', sa.Integer(),
        sa.CheckConstraint('max_participants IS NULL OR max_participants BETWEEN 1 AND 9999'), nullable=True))


def downgrade():
    op.drop_column('instruction_appointments', 'max_participants')

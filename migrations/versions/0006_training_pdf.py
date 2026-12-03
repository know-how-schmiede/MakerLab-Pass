"""Teaching PDF source, page association and explicitly entered reading name."""
from alembic import op
import sqlalchemy as sa

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("training_documents",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("training_version_id", sa.Integer, sa.ForeignKey("training_versions.id"), nullable=False, unique=True),
        sa.Column("filename", sa.String(180), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("page_count", sa.Integer, nullable=False),
        sa.Column("data", sa.LargeBinary, nullable=False),
        sa.CheckConstraint("page_count BETWEEN 1 AND 150"))
    op.execute("ALTER TABLE training_pages ADD COLUMN document_id INTEGER REFERENCES training_documents(id)")
    op.add_column("training_pages", sa.Column("document_page_number", sa.Integer))
    op.add_column("training_attempts", sa.Column("reading_confirmed_name", sa.String(201)))


def downgrade():
    raise RuntimeError("Restore the pre-update backup to roll back signed reading history.")

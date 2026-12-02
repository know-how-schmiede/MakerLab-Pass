"""Migrations receive the configured engine connection from the runtime CLI."""
from alembic import context

from makerlab_pass.models import Base

connection = context.config.attributes["connection"]
context.configure(connection=connection, target_metadata=Base.metadata,
                  transactional_ddl=True)
with context.begin_transaction():
    context.run_migrations()

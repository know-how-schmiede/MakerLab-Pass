"""Shared SQLite configuration and explicit Alembic migrations."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parents[1]


def make_engine(config):
    # Register transactional audit-to-file outbox hooks for web and CLI workers.
    from . import activity_log
    database = Path(config["data_dir"]) / "makerlab-pass.sqlite3"
    engine = create_engine(URL.create("sqlite", database=str(database)),
                           connect_args={"timeout": 5}, hide_parameters=True)

    @event.listens_for(engine, "connect")
    def sqlite_settings(connection, _record):
        # Set connection pragmas outside sqlite3's implicit transactions.
        connection.isolation_level = None
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()

    @event.listens_for(engine, "begin")
    def explicit_transaction(connection):
        # sqlite3 legacy mode otherwise leaves DDL outside actual transactions.
        connection.exec_driver_sql("BEGIN IMMEDIATE" if connection.get_execution_options().get("sqlite_immediate") else "BEGIN")

    return engine


def migration_config():
    config = Config()
    config.set_main_option("script_location", str(ROOT / "migrations"))
    return config


def migrate(engine):
    # This command is invoked once by the installer, never by web workers.
    config = migration_config()
    with engine.connect().execution_options(sqlite_immediate=True) as connection:
        raw = connection.connection.driver_connection
        try:
            # SQLite requires FK enforcement off outside a transaction for a table
            # rebuild. This affects this maintenance connection only. Validate all
            # references before committing and restore enforcement on every exit.
            raw.execute("PRAGMA journal_mode=WAL")
            raw.execute("PRAGMA foreign_keys=OFF")
            if raw.execute("PRAGMA foreign_keys").fetchone()[0] != 0:
                raise ValueError("Migration connection must not have an active transaction")
            with connection.begin():
                config.attributes["connection"] = connection
                command.upgrade(config, "head")
                if connection.exec_driver_sql("PRAGMA foreign_key_check").first():
                    raise ValueError("Migration produced invalid foreign key references")
        finally:
            raw.execute("PRAGMA foreign_keys=ON")
            if raw.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
                connection.invalidate()
                raise ValueError("Could not restore foreign key enforcement")


def check_database(engine):
    expected = ScriptDirectory.from_config(migration_config()).get_current_head()
    with engine.connect() as connection:
        current = MigrationContext.configure(connection).get_current_revision()
        if current != expected:
            raise ValueError("Database migration required")
        if connection.execute(text("PRAGMA quick_check")).scalar() != "ok":
            raise ValueError("Database integrity check failed")
        if connection.execute(text("PRAGMA foreign_key_check")).first():
            raise ValueError("Database foreign key check failed")
    return current

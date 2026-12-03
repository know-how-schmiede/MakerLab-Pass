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
    connection = engine.raw_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()
    finally:
        connection.close()
    config = migration_config()
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")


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

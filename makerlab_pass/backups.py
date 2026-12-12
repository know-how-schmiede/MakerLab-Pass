"""Portable SQLite snapshots and atomic data-only restores into the known schema.

Never execute uploaded SQL/schema and never replace the live database inode.
The caller holds the application's immediate transaction during restore.
"""
from contextlib import closing, contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import time
import zipfile
import zlib

from .data_keys import KEY_SETTING, data_secret, wrap_key
from .models import Base
from version import __version__

MAX_BACKUP_BYTES = 512 * 1024 * 1024
FORMAT = 'makerlab-pass-backup-v1'
DATABASE = 'makerlab-pass.sqlite3'
MANIFEST = 'manifest.json'


def connect(path):
    db = sqlite3.connect(Path(path).as_uri() + '?mode=ro&immutable=1', uri=True)
    db.execute('PRAGMA trusted_schema=OFF')
    return db


def schema(db):
    result = []
    for kind, name, table, sql in db.execute("SELECT type,name,tbl_name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name"):
        # Alembic table rebuilds can reorder equivalent constraints. Import only
        # known columns into the target's own constraints, never uploaded DDL.
        if kind == 'table' and sql.upper().startswith('CREATE TABLE '):
            quoted = '"' + name.replace('"', '""') + '"'
            definition = tuple(db.execute(f'PRAGMA table_xinfo({quoted})').fetchall())
        else:
            definition = sql
        result.append((kind, name, table, definition))
    return result


def file_hash(path):
    with open(path, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def export_backup(config, output):
    """Use SQLite's backup API, including committed WAL data, not a file copy."""
    with tempfile.TemporaryDirectory(prefix='makerlab-backup-', dir=config['data_dir']) as directory:
        snapshot = Path(directory) / DATABASE
        source = sqlite3.connect((Path(config['data_dir']) / DATABASE).as_uri() + '?mode=ro', uri=True)
        try:
            with closing(sqlite3.connect(snapshot)) as destination:
                source.backup(destination)
                # Do not recreate old file log entries on the destination server.
                destination.execute('DELETE FROM activity_log_entries')
                destination.execute("DELETE FROM system_settings WHERE key='activity_log_status'")
                destination.commit()
                destination.execute('VACUUM')
                if destination.execute('PRAGMA quick_check').fetchone() != ('ok',):
                    raise ValueError('The database backup could not be verified.')
                revision = destination.execute('SELECT version_num FROM alembic_version').fetchone()[0]
        finally:
            source.close()
        if snapshot.stat().st_size > MAX_BACKUP_BYTES:
            raise ValueError('The database exceeds the 512 MiB portal backup limit.')
        secret = data_secret(config)
        manifest = dict(format=FORMAT, version=__version__, schema=revision,
                        created_at=datetime.now(timezone.utc).isoformat(),
                        database_sha256=file_hash(snapshot), data_secret=secret,
                        key_sha256=hashlib.sha256(secret.encode()).hexdigest())
        with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(MANIFEST, json.dumps(manifest))
            archive.write(snapshot, DATABASE)
        if output.tell() > MAX_BACKUP_BYTES:
            raise ValueError('The backup exceeds the permitted size.')


@contextmanager
def read_backup(stream, config, live):
    """Bound extraction, exact schema, integrity, FK and administrator checks."""
    try:
        position = stream.tell()
        stream.seek(0, 2)
        size = stream.tell()
        stream.seek(position)
        if size > MAX_BACKUP_BYTES:
            raise ValueError('The backup exceeds the permitted size.')
        with tempfile.TemporaryDirectory(prefix='makerlab-import-', dir=config['data_dir']) as directory:
            path = Path(directory) / DATABASE
            with zipfile.ZipFile(stream) as archive:
                infos = archive.infolist()
                if len(infos) != 2 or {item.filename for item in infos} != {MANIFEST, DATABASE}:
                    raise ValueError('Choose an unchanged MakerLab Pass backup ZIP file.')
                if archive.getinfo(MANIFEST).file_size > 8192 or not 1 <= archive.getinfo(DATABASE).file_size <= MAX_BACKUP_BYTES:
                    raise ValueError('The backup exceeds the permitted size.')
                manifest = json.loads(archive.read(MANIFEST))
                if (not isinstance(manifest, dict) or manifest.get('format') != FORMAT
                        or not isinstance(manifest.get('data_secret'), str)
                        or not 40 <= len(manifest['data_secret']) <= 256):
                    raise ValueError('Choose an unchanged MakerLab Pass backup ZIP file.')
                if hashlib.sha256(manifest['data_secret'].encode()).hexdigest() != manifest.get('key_sha256'):
                    raise ValueError('The backup checksum does not match.')
                with archive.open(DATABASE) as source, path.open('xb') as destination:
                    total = 0
                    while chunk := source.read(1024 * 1024):
                        total += len(chunk)
                        if total > MAX_BACKUP_BYTES:
                            raise ValueError('The backup exceeds the permitted size.')
                        destination.write(chunk)
            if file_hash(path) != manifest.get('database_sha256'):
                raise ValueError('The backup checksum does not match.')
            with closing(connect(path)) as db:
                revision = live.execute('SELECT version_num FROM alembic_version').fetchone()[0]
                if manifest.get('schema') != revision or db.execute('SELECT version_num FROM alembic_version').fetchall() != [(revision,)]:
                    raise ValueError('Install the matching database schema before importing this backup.')
                if schema(db) != schema(live):
                    raise ValueError('The backup database schema does not match this installation.')
                if db.execute('PRAGMA integrity_check').fetchall() != [('ok',)] or db.execute('PRAGMA foreign_key_check').fetchone():
                    raise ValueError('The backup database failed its integrity checks.')
                if not db.execute("SELECT 1 FROM user_accounts WHERE role='system_admin' AND status='active' AND must_change_password=0 AND (email_verified_at IS NOT NULL OR admin_provisioned_at IS NOT NULL) LIMIT 1").fetchone():
                    raise ValueError('The backup must contain an active system administrator with completed setup.')
                for (value,) in db.execute('SELECT value_json FROM system_settings'):
                    json.loads(value)
            from sqlalchemy import create_engine
            from sqlalchemy.orm import Session
            from .permissions import load_policy
            probe = create_engine('sqlite://', creator=lambda: connect(path))
            try:
                with Session(probe) as session:
                    load_policy(session)
            finally:
                probe.dispose()
            yield path, manifest
    except (sqlite3.Error, zipfile.BadZipFile, zlib.error, EOFError, RuntimeError, KeyError, TypeError, UnicodeError, json.JSONDecodeError):
        raise ValueError('The backup could not be read or verified.') from None


def restore_backup(db, path, manifest, config):
    """All deletes/inserts/rekeying are rolled back together on any failure."""
    db.flush()
    live = db.connection().connection.driver_connection
    previous_log_sequence = live.execute("SELECT seq FROM sqlite_sequence WHERE name='activity_log_entries'").fetchone()
    db.expunge_all()  # Never flush old ORM identities into the imported data.
    live.execute('PRAGMA defer_foreign_keys=ON')
    tables = list(Base.metadata.sorted_tables)
    for table in reversed(tables):
        live.execute(f'DELETE FROM "{table.name}"')
    with closing(connect(path)) as source:
        for table in tables:
            columns = ','.join(f'"{column.name}"' for column in table.columns)
            placeholders = ','.join('?' for column in table.columns)
            for row in source.execute(f'SELECT {columns} FROM "{table.name}"'):
                live.execute(f'INSERT INTO "{table.name}" ({columns}) VALUES ({placeholders})', row)
        # Preserve never-reuse counters, including deleted card and file-log IDs.
        live.execute('DELETE FROM main.sqlite_sequence')
        live.executemany('INSERT INTO main.sqlite_sequence VALUES (?,?)', source.execute('SELECT * FROM sqlite_sequence').fetchall())
    if previous_log_sequence:
        row = live.execute("SELECT seq FROM sqlite_sequence WHERE name='activity_log_entries'").fetchone()
        if row:
            live.execute("UPDATE sqlite_sequence SET seq=? WHERE name='activity_log_entries'", (max(row[0], previous_log_sequence[0]),))
        else:
            live.execute("INSERT INTO sqlite_sequence VALUES ('activity_log_entries',?)", previous_log_sequence)
    live.execute('DELETE FROM nfc_enrollments')
    live.execute('DELETE FROM sessions')
    live.execute('DELETE FROM terminal_scans')
    live.execute('DELETE FROM terminal_sessions')
    live.execute('DELETE FROM auth_limits')
    live.execute('UPDATE account_tokens SET revoked_at=? WHERE revoked_at IS NULL', (int(time.time()),))
    for table in ('account_mail', 'mail_outbox'):
        live.execute(f"UPDATE {table} SET status='cancelled',lease_token=NULL,lease_until=0 WHERE status IN ('queued','sending','failed')")
    live.execute('DELETE FROM activity_log_entries')
    live.execute("DELETE FROM system_settings WHERE key IN (?, 'activity_log_status')", (KEY_SETTING,))
    live.execute('INSERT INTO system_settings(key,value_json) VALUES (?,?)', (KEY_SETTING, wrap_key(config, manifest['data_secret'])))
    row = live.execute("SELECT id,value_json FROM system_settings WHERE key='smtp_settings'").fetchone()
    smtp = json.loads(row[1]) if row else dict(revision=0, host='', port=587, transport='starttls', username='',
        from_name='MakerLab Pass', from_address='', reply_to='', secret_ciphertext='', last_test_result='not tested', last_test_at='')
    smtp.update(enabled=False, revision=smtp['revision'] + 1)
    if row:
        live.execute('UPDATE system_settings SET value_json=? WHERE id=?', (json.dumps(smtp), row[0]))
    else:
        live.execute("INSERT INTO system_settings(key,value_json) VALUES ('smtp_settings',?)", (json.dumps(smtp),))
    if live.execute('PRAGMA foreign_key_check').fetchone():
        raise ValueError('The restored data failed its integrity checks.')


def safety_backup(config):
    directory = Path(config['data_dir']) / 'backups'
    directory.mkdir(mode=0o700, exist_ok=True)
    filename = 'pre-import-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ-')
    handle, path = tempfile.mkstemp(prefix=filename, suffix='.zip', dir=directory)
    try:
        with os.fdopen(handle, 'w+b') as output:
            export_backup(config, output)
    except BaseException:
        Path(path).unlink(missing_ok=True)
        raise
    return Path(path)

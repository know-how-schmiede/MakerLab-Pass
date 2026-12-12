"""Real portable round trips, rejected inputs and atomic rollback."""
from contextlib import closing
import io
import json
import sqlite3
import unittest
from unittest.mock import patch
import zipfile

from sqlalchemy import event, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

import test_accounts as accounts
import test_training as training
from makerlab_pass.backups import DATABASE, export_backup, read_backup, restore_backup
from makerlab_pass.data_keys import data_secret
from makerlab_pass.models import ActivityLogEntry, AuditEvent, Person, SystemSetting, UserAccount
from makerlab_pass.notifications import encrypt, decrypt
from makerlab_pass.station_models import NfcTag
from makerlab_pass.station_security import uid_digest
from makerlab_pass.training_models import TrainingAsset

PAGE = '/admin/settings/backups'


class BackupTest(unittest.TestCase):
    setUp = accounts.AccountsTest.setUp
    add_account = accounts.AccountsTest.add_account
    login = accounts.AccountsTest.login
    post = training.TrainingTest.post
    setup_course = training.TrainingTest.setup_course

    def export(self):
        self.login()
        response = self.post(PAGE + '/export')
        self.assertEqual(response.status_code, 200)
        result = response.data
        response.close()
        return result

    def import_data(self, data, **extra):
        client = extra.pop('client', None)
        return self.post(PAGE + '/import', {'backup': (io.BytesIO(data), 'backup.zip'),
            'password': accounts.PASSWORD, 'confirm': 'RESTORE', 'replace': 'yes', **extra}, client=client)

    def test_only_system_admin_can_get_export_import_and_safety_download(self):
        self.login()
        self.assertIn('Database backups', self.client.get(PAGE).text)
        self.assertEqual(self.client.post(PAGE + '/export').status_code, 400)
        for role in ('participant', 'hiwi', 'staff', 'admin'):
            self.login(self.add_account(role))
            self.assertEqual(self.client.get(PAGE).status_code, 403)
            self.assertEqual(self.post(PAGE + '/export').status_code, 403)
            self.assertEqual(self.post(PAGE + '/import').status_code, 403)
            self.assertEqual(self.client.get(PAGE + '/safety/pre-import-20261212T120000Z-test.zip').status_code, 403)

    def test_new_install_round_trip_blobs_keys_accounts_and_fresh_login(self):
        course = self.setup_course()
        target_id = self.add_account()
        secret = encrypt(self.config, 'synthetic-mail-secret')
        uid = uid_digest(self.config, '01020304')
        with Session(self.engine) as db:
            db.get(UserAccount, self.admin_id).email_normalized = 'source-admin@example.test'
            db.add(NfcTag(person_id=db.get(UserAccount, target_id).person_id, uid_digest=uid, label='Roundtrip card'))
            db.add(TrainingAsset(page_id=course['page'], filename='test.png', content_type='image/png', data=b'synthetic-private-blob'))
            db.add(SystemSetting(key='roundtrip_test', value_json=json.dumps(dict(ciphertext=secret))))
            db.commit()
        archive = self.export()
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            self.assertEqual(set(zipped.namelist()), {'manifest.json', DATABASE})
        other = accounts.AccountsTest()
        other.setUp()
        try:
            other.login()
            config_before = other.config_file.read_bytes()
            self.assertNotEqual(data_secret(self.config), data_secret(other.config))
            response = self.import_data(archive, client=other.client)
            # import_data uses this fixture's csrf helper but accepts the destination client.
            self.assertEqual(response.status_code, 302)
            with other.client.session_transaction() as jar:
                messages = jar.get('_flashes', [])
            self.assertEqual(response.location, '/login', messages)
            self.assertEqual(other.config_file.read_bytes(), config_before)
            with Session(other.engine) as db:
                self.assertEqual(db.get(UserAccount, self.admin_id).email_normalized, 'source-admin@example.test')
                self.assertEqual(db.scalar(select(TrainingAsset.data)), b'synthetic-private-blob')
                value = json.loads(db.scalar(select(SystemSetting.value_json).where(SystemSetting.key == 'roundtrip_test')))
                self.assertEqual(decrypt(other.config, value['ciphertext']), 'synthetic-mail-secret')
                self.assertEqual(uid_digest(other.config, '01020304'), db.scalar(select(NfcTag.uid_digest)))
                self.assertEqual(json.loads(db.scalar(select(SystemSetting.value_json).where(SystemSetting.key == 'smtp_settings')))['enabled'], False)
                self.assertIsNotNone(db.scalar(select(AuditEvent).where(AuditEvent.action == 'backup.imported')))
            self.assertEqual(other.client.get('/portal').status_code, 302)
            self.assertEqual(other.login().status_code, 302)
            self.assertEqual(other.client.get('/portal').status_code, 200)
            self.assertEqual(len(list((other.directory / 'backups').glob('*.zip'))), 1)
            # A second export/restore keeps the portable key across another move.
            output = io.BytesIO()
            export_backup(other.config, output)
            self.assertGreater(len(output.getvalue()), 100)
        finally:
            other.doCleanups()

    def test_bad_password_confirmation_and_corrupt_archive_leave_data_unchanged(self):
        archive = self.export()
        self.assertEqual(self.import_data(archive, password='wrong').status_code, 302)
        self.assertEqual(self.import_data(archive, confirm='wrong').status_code, 400)
        self.assertEqual(self.import_data(b'not a zip').status_code, 302)
        with Session(self.engine) as db:
            self.assertEqual(db.get(UserAccount, self.admin_id).email_normalized, 'test-1@hs-pforzheim.de')
        self.assertFalse((self.directory / 'backups').exists())

    def test_checksum_schema_paths_and_missing_admin_are_rejected(self):
        original = self.export()
        for mutation in ('checksum', 'schema', 'path', 'no_admin'):
            with zipfile.ZipFile(io.BytesIO(original)) as archive:
                metadata = json.loads(archive.read('manifest.json'))
                data = archive.read(DATABASE)
            if mutation == 'checksum':
                metadata['database_sha256'] = '0' * 64
            elif mutation == 'schema':
                metadata['schema'] = '9999'
            elif mutation == 'no_admin':
                path = self.directory / 'broken.sqlite3'
                path.write_bytes(data)
                with closing(sqlite3.connect(path)) as db:
                    db.execute("UPDATE user_accounts SET status='blocked'")
                    db.commit()
                data = path.read_bytes()
                import hashlib
                metadata['database_sha256'] = hashlib.sha256(data).hexdigest()
            output = io.BytesIO()
            with zipfile.ZipFile(output, 'w') as archive:
                archive.writestr('manifest.json', json.dumps(metadata))
                archive.writestr('../outside.sqlite3' if mutation == 'path' else DATABASE, data)
            self.assertEqual(self.import_data(output.getvalue()).status_code, 302, mutation)
            with Session(self.engine) as db:
                self.assertEqual(db.get(UserAccount, self.admin_id).status, 'active')
        self.assertFalse((self.directory / 'backups').exists())

    def test_failure_after_target_deletion_rolls_back_everything(self):
        archive = self.export()
        original = restore_backup
        def fail(db, path, manifest, config):
            original(db, path, manifest, config)
            raise ValueError('Synthetic rollback')
        with patch('makerlab_pass.backup_routes.restore_backup', side_effect=fail):
            self.assertEqual(self.import_data(archive).status_code, 302)
        with Session(self.engine) as db:
            self.assertEqual(db.get(UserAccount, self.admin_id).email_normalized, 'test-1@hs-pforzheim.de')
        self.assertEqual(self.client.get('/portal').status_code, 200)
        self.assertEqual(len(list((self.directory / 'backups').glob('*.zip'))), 1)

    def test_snapshot_omits_file_log_queue_without_deleting_source_history(self):
        archive = self.export()
        path = self.directory / 'export-check.sqlite3'
        with zipfile.ZipFile(io.BytesIO(archive)) as source:
            path.write_bytes(source.read(DATABASE))
        with closing(sqlite3.connect(path)) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM activity_log_entries').fetchone()[0], 0)
            self.assertGreater(db.execute('SELECT count(*) FROM audit_events').fetchone()[0], 0)
        with Session(self.engine) as db:
            self.assertIsNotNone(db.scalar(select(ActivityLogEntry)))
            self.assertIsNotNone(db.scalar(select(AuditEvent).where(AuditEvent.action == 'backup.exported')))

    def test_import_audit_commit_failure_preserves_target_and_session(self):
        archive = self.export()
        with Session(self.engine) as db:
            db.get(Person, db.get(UserAccount, self.admin_id).person_id).first_name = 'Target after export'
            db.commit()
        engine = self.app.extensions['makerlab_engine']
        def fail(_conn, _cursor, statement, _params, _context, _many):
            if statement.startswith('INSERT INTO audit_events'):
                raise OperationalError('synthetic audit failure', {}, Exception('synthetic'))
        event.listen(engine, 'before_cursor_execute', fail)
        try:
            self.assertEqual(self.import_data(archive).status_code, 503)
        finally:
            event.remove(engine, 'before_cursor_execute', fail)
        with Session(self.engine) as db:
            self.assertEqual(db.get(Person, db.get(UserAccount, self.admin_id).person_id).first_name, 'Target after export')
        self.assertEqual(self.client.get('/portal').status_code, 200)

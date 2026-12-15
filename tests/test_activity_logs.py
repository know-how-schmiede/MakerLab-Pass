"""Synthetic end-to-end logs, rollback, crash recovery, retention and access."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import json
import os
import re
from pathlib import Path
import unittest
from unittest.mock import patch

from alembic import command
from sqlalchemy import event, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from makerlab_pass.activity_log import (ACTIONS, SETTINGS_KEY, STATUS_KEY, load_settings, safe_details,
                                       log_directory, process_logs)
from makerlab_pass.database import check_database, make_engine, migrate, migration_config
from makerlab_pass.models import ActivityLogEntry, AuditEvent, SystemSetting
from makerlab_pass.permissions import POLICY_KEY, default_policy
from version import __version__
from makerlab_pass.log_routes import recent_entries, available_files
import test_accounts as base
import test_personal_instruction as instruction
import test_admin_password_reset as reset_fixture
import test_stations as station_fixture


class ActivityLogsTest(unittest.TestCase):
    setUp = base.AccountsTest.setUp
    add_account = base.AccountsTest.add_account
    post = base.AccountsTest.post
    login = base.AccountsTest.login
    manual_account = base.AccountsTest.manual_account
    manual_user_id = base.AccountsTest.manual_user_id
    registration = base.AccountsTest.registration
    reset_form = reset_fixture.AdminPasswordResetTest.reset_form

    def queued(self):
        with Session(self.engine) as db:
            return [json.loads(row.payload_json) for row in db.scalars(select(ActivityLogEntry))]

    def policy(self, actions=None, other=False, days=30):
        with Session(self.engine) as db:
            row = db.scalar(select(SystemSetting).where(SystemSetting.key == SETTINGS_KEY))
            value = json.dumps(dict(revision=1, actions=actions or [], other_actions=other, retention_days=days))
            if row:
                row.value_json = value
            else:
                db.add(SystemSetting(key=SETTINGS_KEY, value_json=value))
            db.commit()

    def add_event(self, action='login.succeeded', timestamp=None, changes=None):
        with Session(self.engine) as db:
            db.add(AuditEvent(action=action, created_at=(timestamp or datetime.now(timezone.utc)).isoformat(),
                changes_json=json.dumps(changes) if changes else None))
            db.commit()

    def files(self):
        directory = log_directory(self.config)
        return sorted(directory.glob('activity-*.jsonl'))

    def records(self):
        return [json.loads(line) for path in self.files() for line in path.read_text(encoding='utf-8').splitlines()]

    def test_real_login_logout_create_reset_and_secret_exclusion(self):
        self.login()
        self.assertEqual(self.post('/admin/accounts/new', self.manual_account()).status_code, 302)
        user = self.manual_user_id()
        self.assertEqual(self.post(f'/admin/accounts/{user}', self.reset_form(user)).status_code, 302)
        self.post('/logout')
        self.post('/login', {'email':'nonexistent@example.invalid', 'password':'NEVER-LOG-THIS'})
        process_logs(self.engine, self.config)
        records = self.records()
        actions = {row['action'] for row in records}
        self.assertTrue({'login.succeeded','login.failed','session.logged_out','account.created',
                         'password.reset_by_admin'} <= actions, actions)
        raw = json.dumps(records)
        for secret in (base.PASSWORD, reset_fixture.INITIAL, 'NEVER-LOG-THIS', '@hs-pforzheim.de', 'nonexistent@'):
            self.assertNotIn(secret, raw)
        self.assertTrue(all(row['request_id'] for row in records))
        self.assertTrue(all(row['version'] == __version__ for row in records))

    def test_action_selection_future_actions_and_unchanged_database_audit(self):
        self.policy(['login.succeeded'])
        self.add_event('login.succeeded')
        self.add_event('login.failed')
        self.add_event('future.example')
        self.assertEqual([row['action'] for row in self.queued()], ['login.succeeded'])
        self.policy([], other=True)
        self.add_event('future.example')
        self.add_event('login.failed')
        self.add_event('logs.settings_changed')
        self.assertEqual([row['action'] for row in self.queued()],
                         ['login.succeeded', 'future.example', 'logs.settings_changed'])
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(AuditEvent)).all()), 6)

    def test_domain_and_outbox_roll_back_together_including_savepoint(self):
        with Session(self.engine) as db:
            db.add(AuditEvent(action='account.created'))
            db.flush()
            self.assertIsNotNone(db.scalar(select(ActivityLogEntry.id)))
            db.rollback()
            with db.begin_nested() as savepoint:
                db.add(AuditEvent(action='account.approved'))
                db.flush()
                savepoint.rollback()
            db.commit()
        self.assertEqual(self.queued(), [])
        self.login()
        def fail(_conn, _cursor, statement, _params, _context, _many):
            if statement.startswith('INSERT INTO activity_log_entries'):
                raise OperationalError('synthetic', {}, Exception())
        event.listen(self.app.extensions['makerlab_engine'], 'before_cursor_execute', fail)
        try:
            response = self.post('/admin/accounts/new', self.manual_account())
            self.assertEqual(response.status_code, 503)
        finally:
            event.remove(self.app.extensions['makerlab_engine'], 'before_cursor_execute', fail)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(base.UserAccount).where(
                base.UserAccount.email_normalized == 'new@hs-pforzheim.de')))

    def test_rotation_retention_boundary_idle_day_and_no_resurrection(self):
        self.policy(list(ACTIONS), days=2)
        current = datetime(2026, 12, 12, 23, 59, tzinfo=timezone.utc)
        for age in (0, 1, 2, 3):
            self.add_event(timestamp=current-timedelta(days=age))
        directory = log_directory(self.config)
        directory.mkdir()
        (directory/'activity-2026-12-09.jsonl').write_text('old\n')
        (directory/'unrelated.txt').write_text('keep')
        process_logs(self.engine, self.config, timestamp=current)
        self.assertEqual([p.name for p in self.files()], [f'activity-2026-12-{day}.jsonl' for day in ('10','11','12')])
        self.assertEqual(len(self.records()), 3)
        process_logs(self.engine, self.config, timestamp=current+timedelta(minutes=2))
        self.assertEqual([p.name for p in self.files()], [f'activity-2026-12-{day}.jsonl' for day in ('11','12','13')])
        self.assertEqual(self.files()[-1].stat().st_size, 0)
        self.assertEqual((directory/'unrelated.txt').read_text(), 'keep')
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(AuditEvent)).all()), 4)

    def test_write_failure_retry_partial_line_and_acknowledgment_recovery(self):
        self.add_event()
        with patch('makerlab_pass.activity_log.os.fsync', side_effect=OSError('synthetic-disk-full')):
            with self.assertRaises(OSError):
                process_logs(self.engine, self.config)
        self.assertEqual(len(self.queued()), 1)
        with Session(self.engine) as db:
            status = json.loads(db.scalar(select(SystemSetting.value_json).where(SystemSetting.key == STATUS_KEY)))
            self.assertEqual(status['error'], 'OSError')
        path = self.files()[0]
        with path.open('ab') as target:
            target.write(b'{"partial":')
        process_logs(self.engine, self.config)
        self.assertEqual(len(self.records()), 1)
        self.assertEqual(self.queued(), [])
        self.add_event('account.approved')
        process_logs(self.engine, self.config)
        self.assertEqual(len({row['log_id'] for row in self.records()}), 2)

    def test_worker_limit_concurrency_and_private_permissions(self):
        for _ in range(3):
            self.add_event()
        self.assertEqual(process_logs(self.engine, self.config, limit=1), 1)
        self.assertEqual(len(self.queued()), 2)
        def run(_):
            try:
                return process_logs(self.engine, self.config)
            except OSError:  # Another exporter owns the advisory lock.
                return 0
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(run, range(2)))
        self.assertEqual(len(self.records()), 3)
        self.assertEqual(len({row['log_id'] for row in self.records()}), 3)
        if os.name != 'nt':
            self.assertEqual(self.files()[0].stat().st_mode & 0o777, 0o600)

    def test_settings_access_csrf_validation_conflict_and_protected_download(self):
        self.assertEqual(self.client.get('/admin/settings/logs').status_code, 302)
        self.login(self.add_account())
        self.assertEqual(self.client.get('/admin/settings/logs').status_code, 403)
        self.login(self.add_account('admin'))
        self.assertEqual(self.client.get('/admin/settings/logs').status_code, 403)
        self.assertEqual(self.post('/admin/settings/logs', {'revision':'0', 'retention_days':'7'}).status_code, 403)
        self.login()
        page = self.client.get('/admin/settings/logs')
        self.assertIn('training.practice_documented', page.text)
        self.assertEqual(self.client.post('/admin/settings/logs', data={'revision':'0'}).status_code, 400)
        self.post('/admin/settings/logs', {'revision':'0', 'retention_days':'0'})
        with Session(self.engine) as db:
            self.assertEqual(load_settings(db)['revision'], 0)
        saved = self.post('/admin/settings/logs', {'revision':'0', 'retention_days':'7', 'actions':['login.failed']})
        self.assertEqual(saved.status_code, 302)
        self.assertEqual(self.post('/admin/settings/logs', {'revision':'0','retention_days':'9'}).status_code, 409)
        with Session(self.engine) as db:
            self.assertEqual(load_settings(db)['actions'], ['login.failed'])
        process_logs(self.engine, self.config)
        day = self.files()[0].stem.removeprefix('activity-')
        download = self.client.get(f'/admin/logs/{day}/download')
        self.assertEqual(download.status_code, 200)
        self.assertIn('attachment', download.headers['Content-Disposition'])
        download.close()
        self.assertEqual(self.client.get('/admin/logs/not-a-date/download').status_code, 404)
        with Session(self.engine) as db:
            policy = default_policy()
            # A stored matrix cannot grant complete mixed-account files to an
            # ordinary admin, including the protected system-admin activity.
            policy['admin']['logs.read'] = True
            db.add(SystemSetting(key=POLICY_KEY, value_json=json.dumps(dict(revision=1,roles=policy))))
            db.commit()
        self.login(self.add_account('admin'))
        self.assertEqual(self.client.get(f'/admin/logs/{day}/download').status_code, 403)
        self.assertNotIn('/admin/settings/logs', self.client.get('/admin/settings').text)

    def test_compact_preview_includes_pending_entries_and_deduplicates_interrupted_export(self):
        start = datetime.now(timezone.utc) - timedelta(minutes=5)
        for index in range(125):
            self.add_event('account.approved', timestamp=start + timedelta(seconds=index))
        with patch('makerlab_pass.activity_log.os.fsync', side_effect=OSError('synthetic')):
            with self.assertRaises(OSError):
                process_logs(self.engine, self.config)
        self.add_event('password.reset_completed')
        files, failed = available_files(self.config)
        self.assertFalse(failed)
        with Session(self.engine) as db:
            entries, failed = recent_entries(db, self.config, files)
        self.assertFalse(failed)
        self.assertEqual(len(entries), 100)
        self.assertEqual(len({entry['log_id'] for entry in entries}), 100)
        self.assertEqual(entries[0]['action'], 'password.reset_completed')
        self.assertTrue(entries[0]['pending'])
        self.assertFalse(entries[1]['pending'])
        self.assertEqual(entries[-1]['details'], {})
        self.login()
        page = self.client.get('/admin/settings/logs')
        self.assertEqual(len(re.findall(r'data-log-entry\b', page.text)), 100)
        self.assertIn('href="/admin/settings/logs/files"', page.text)
        self.assertNotIn('href="/admin/logs/', page.text)
        self.assertIn('Awaiting export', page.text)

    def test_logfile_download_page_pagination_and_access(self):
        directory = log_directory(self.config)
        directory.mkdir()
        today = datetime.now(timezone.utc).date()
        for offset in range(32):
            (directory / f'activity-{today-timedelta(days=offset)}.jsonl').write_text('')
        self.assertEqual(self.client.get('/admin/settings/logs/files').status_code, 302)
        self.login(self.add_account('admin'))
        self.assertEqual(self.client.get('/admin/settings/logs/files').status_code, 403)
        self.login()
        first = self.client.get('/admin/settings/logs/files')
        second = self.client.get('/admin/settings/logs/files?page=2')
        self.assertEqual(first.status_code, 200)
        self.assertEqual(len(re.findall(r'href="/admin/logs/', first.text)), 30)
        self.assertEqual(len(re.findall(r'href="/admin/logs/', second.text)), 2)
        self.assertIn('/admin/settings/logs#daily-logs', second.text)
        self.assertEqual(self.client.get('/admin/settings/logs/files?page=3').status_code, 404)
        self.assertEqual(self.client.get('/admin/settings/logs/files?page=invalid').status_code, 400)
        with self.client.get(f'/admin/logs/{today}/download') as response:
            self.assertEqual(response.status_code, 200)

    def test_preview_handles_empty_files_partial_lines_and_html_as_text(self):
        files, _ = available_files(self.config)
        with Session(self.engine) as db:
            self.assertEqual(recent_entries(db, self.config, files), ([], False))
        self.add_event('future.example')
        process_logs(self.engine, self.config)
        path = self.files()[0]
        record = json.loads(path.read_text(encoding='utf-8').strip())
        record['action'] = '<script>alert(1)</script>'
        with path.open('ab') as target:
            target.write((json.dumps(dict(record, log_id=999))+'\n').encode())
            target.write(b'not-json\n{"incomplete":')
        self.login()
        page = self.client.get('/admin/settings/logs')
        self.assertEqual(page.status_code, 200)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', page.text)
        self.assertNotIn('<script>alert(1)</script>', page.text)
        self.assertNotIn('not-json', page.text)

    def test_failure_diagnostics_correlate_without_url_query_body_or_exception_message(self):
        def fail():
            raise RuntimeError('NEVER-LOG-EXCEPTION-SECRET')
        self.app.add_url_rule('/synthetic-error/<secret>', 'synthetic_error', fail, defaults={})
        # A simple callable with a path argument, intentionally discarded.
        self.app.view_functions['synthetic_error'] = lambda secret: fail()
        self.app.testing = False
        with self.assertLogs(self.app.logger, level='ERROR') as journal:
            response = self.client.get('/synthetic-error/NEVER-LOG-PATH?token=NEVER-LOG-QUERY')
        self.assertNotIn('NEVER-LOG', '\n'.join(journal.output))
        self.assertIn(response.headers['X-Request-ID'], '\n'.join(journal.output))
        self.assertEqual(response.status_code, 500)
        entry = self.queued()[-1]
        self.assertEqual(entry['action'], 'request.failed')
        self.assertEqual(entry['request_id'], response.headers['X-Request-ID'])
        self.assertEqual(entry['details']['exception_type'], 'RuntimeError')
        self.assertTrue(entry['details']['trace'])
        self.assertNotIn('NEVER-LOG', json.dumps(entry))
        self.assertIsNone(entry['audit_id'])
        with Session(self.engine) as db:
            self.assertEqual(db.scalars(select(AuditEvent)).all(), [])

    def test_unknown_payload_fields_and_free_text_are_excluded(self):
        self.assertEqual(safe_details(['unstructured secret']), {})
        self.assertEqual(safe_details({'old_role': {'private': 'text'}}), {})
        self.add_event(changes={'notes':'private notes','password':'private password','uid':'private card',
            'person_id':123,'record_ids':[1,2], 'old_role':'staff','token_id':'private-token',
            'enabled':True, 'reason':'private reason','message':'private message'})
        self.assertEqual(self.queued()[0]['details'], dict(person_id=123,record_ids=[1,2],old_role='staff',enabled=True))

    def test_terminal_attendance_and_errors_keep_station_and_surface_without_card_data(self):
        fixture = station_fixture.StationTest()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        fixture.staff_login()
        self.assertEqual(fixture.post_terminal('/terminal/logout').status_code, 302)
        nonce = fixture.scan()
        self.assertEqual(fixture.direction(nonce, 'in').status_code, 200)
        self.assertEqual(fixture.get_terminal('/unavailable').status_code, 404)
        process_logs(fixture.engine, fixture.config)
        records = [json.loads(line) for path in log_directory(fixture.config).glob('*.jsonl')
                   for line in path.read_text(encoding='utf-8').splitlines()]
        self.assertTrue({'terminal.login', 'terminal.logout', 'attendance.arrived', 'request.failed'} <=
                        {row['action'] for row in records})
        self.assertTrue(all(row['surface'] == 'terminal' for row in records))
        self.assertTrue(all(row['station_id'] == fixture.station_id for row in records))
        self.assertNotIn('01020304', json.dumps(records))

    def test_populated_0023_upgrade_preserves_audit_and_does_not_backfill(self):
        directory = self.directory/'legacy'
        directory.mkdir()
        engine = make_engine({'data_dir':directory})
        self.addCleanup(engine.dispose)
        with engine.begin() as conn:
            config = migration_config()
            config.attributes['connection'] = conn
            command.upgrade(config, '0023')
            conn.execute(text("INSERT INTO audit_events(action,created_at,result) VALUES ('login.failed','2026-12-01T10:00:00+00:00','denied')"))
        migrate(engine)
        migrate(engine)
        self.assertEqual(check_database(engine), '0026')
        with Session(engine) as db:
            self.assertEqual(len(db.scalars(select(AuditEvent)).all()), 1)
            self.assertEqual(db.scalars(select(ActivityLogEntry)).all(), [])
        with Session(engine) as db:
            db.add(AuditEvent(action='account.created'))
            db.commit()
        self.assertEqual(process_logs(engine, {'data_dir':directory}), 1)


class InstructionLogTest(unittest.TestCase):
    setUp = instruction.PersonalInstructionTest.setUp
    add_account = instruction.PersonalInstructionTest.add_account
    login = instruction.PersonalInstructionTest.login
    post = instruction.PersonalInstructionTest.post
    setup_course = instruction.PersonalInstructionTest.setup_course
    start = instruction.PersonalInstructionTest.start
    read = instruction.PersonalInstructionTest.read
    grant = instruction.PersonalInstructionTest.grant
    course = instruction.PersonalInstructionTest.course
    ready = instruction.PersonalInstructionTest.ready
    protocol_post = instruction.PersonalInstructionTest.protocol_post
    participant_post = instruction.PersonalInstructionTest.participant_post

    def test_real_two_party_instruction_is_exported_without_notes_or_names(self):
        _course, participant, attempt = self.ready()
        self.assertEqual(self.protocol_post(attempt, 'confirm').status_code, 302)
        self.login(participant)
        self.assertEqual(self.participant_post(attempt).status_code, 302)
        config = self.app.config['MAKERLAB_CONFIG']
        process_logs(self.engine, config)
        raw = '\n'.join(path.read_text(encoding='utf-8') for path in log_directory(config).glob('*.jsonl'))
        for action in ('training.practice_documented','training.practice_participant_confirmed','training.completed'):
            self.assertIn(action, raw)
        self.assertNotIn('Synthetic notes', raw)
        self.assertNotIn('Synthetic User', raw)


if __name__ == '__main__':
    unittest.main()

"""Archive reasons and participant notices preserve history and access rules."""
from datetime import timedelta
import json
import re
import unittest
from unittest.mock import patch

from alembic import command
from sqlalchemy import MetaData, Table, func, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from makerlab_pass import create_app
from makerlab_pass.database import check_database, make_engine, migrate, migration_config
from makerlab_pass.models import AuditEvent, UserAccount
from makerlab_pass.training import today
from makerlab_pass.training_models import Training, TrainingAssignment, TrainingAttempt, TrainingRecord, TrainingVersion
import test_training as fixtures


class ArchiveNoticesTest(unittest.TestCase):
    setUp = fixtures.TrainingTest.setUp
    add_account = fixtures.TrainingTest.add_account
    login = fixtures.TrainingTest.login
    post = fixtures.TrainingTest.post
    setup_course = fixtures.TrainingTest.setup_course
    start = fixtures.TrainingTest.start
    read = fixtures.TrainingTest.read
    editor_post = fixtures.TrainingTest.editor_post
    module_archive = fixtures.TrainingTest.module_archive

    def replacement(self, course):
        with Session(self.engine) as db:
            version = TrainingVersion(training_id=course['module'], language_code='en', version_number=2,
                title='Updated instruction', status='published', validity_days=365, contact='Synthetic team')
            db.add(version)
            db.commit()
            return dict(version=version.id, module=course['module'])

    def archive(self, course, reason='Updated safety content. Please complete version 2.'):
        self.login()
        response = self.editor_post(course['version'], 'archive', archive_reason=reason)
        self.assertEqual(response.status_code, 302)

    def notice(self, page, course):
        return re.search(r'<aside[^>]*data-archived-version="'+str(course['version'])+r'"[^>]*>(.*?)</aside>',
                         page, re.S).group(1)

    def test_archive_requires_reason_preserves_errors_revision_and_csrf(self):
        course = self.setup_course()
        self.login()
        for reason in ('', ' \n ', '測'*1001, 'Invalid\x00reason'):
            page = self.editor_post(course['version'], 'archive', archive_reason=reason)
            self.assertEqual(page.status_code, 400)
            self.assertIn('Enter an archive reason', page.text)
            self.assertIn('training-details" open', page.text)
        with Session(self.engine) as db:
            version = db.get(TrainingVersion, course['version'])
            self.assertEqual((version.status, version.archive_reason, version.edit_revision), ('published', '', 1))
        path = f'/admin/training/versions/{course["version"]}'
        self.assertEqual(self.client.post(path, data={'action': 'archive', 'archive_reason': 'Reason'}).status_code, 400)
        self.archive(course, 'Reviewed content changes')
        self.assertEqual(self.post(path, {'action':'archive','revision':'1','archive_reason':'Stale reason'}).status_code,409)
        self.assertEqual(self.editor_post(course['version'], 'archive', archive_reason='Replacement reason').status_code,302)
        with Session(self.engine) as db:
            self.assertEqual(db.get(TrainingVersion,course['version']).archive_reason,'Reviewed content changes')

    def test_completed_history_has_reason_replacement_and_unchanged_valid_record(self):
        course = self.setup_course(quiz=False, practice=False, staff=False)
        participant, attempt = self.start(course)
        self.read(course, attempt)
        replacement = self.replacement(course)
        reason = 'Safety content revised.\n<script>plain text</script>'
        self.archive(course, reason)
        self.login(participant)
        page = self.client.get('/training').text
        notice = self.notice(page, course)
        self.assertIn('&lt;script&gt;plain text&lt;/script&gt;', notice)
        self.assertNotIn('<script>plain text</script>', notice)
        self.assertIn('Please check whether you need to complete', notice)
        self.assertIn(f'href="/training#training-{course["module"]}"', notice)
        self.assertIn('Archived instruction', page)
        self.assertIn('data-training-status="valid"', page)
        self.assertIn('View archived instructions', self.client.get('/portal').text)
        self.assertIn('Safety content revised.', self.client.get(f'/training/attempts/{attempt}').text)
        with Session(self.engine) as db:
            record = db.scalar(select(TrainingRecord).where(TrainingRecord.attempt_id == attempt))
            self.assertIsNone(record.revoked_at)
            self.assertEqual(record.training_version_id, course['version'])
            self.assertEqual(db.scalar(select(func.count()).select_from(TrainingAttempt)), 1)
        fresh = create_app(self.config_file)
        try:
            client = fresh.test_client()
            self.login(participant, client=client)
            self.assertIn('Safety content revised.', client.get('/training').text)
        finally:
            fresh.extensions['makerlab_engine'].dispose()
        response = self.post(f'/training/versions/{replacement["version"]}/start')
        self.assertEqual(response.status_code, 302)
        with Session(self.engine) as db:
            newer = db.get(TrainingAttempt, int(response.location.rsplit('/',1)[1]))
            self.assertIsNone(newer.reading_confirmed_at)
            self.assertIsNone(newer.completed_at)

    def test_unfinished_archive_cannot_resume_and_paused_access_has_no_replacement_link(self):
        course = self.setup_course()
        participant, attempt = self.start(course)
        replacement = self.replacement(course)
        self.archive(course)
        self.login(participant)
        page = self.client.get('/training').text
        self.assertIn('Archived instruction', self.notice(page, course))
        self.assertIn('data-training-status="archived"',page)
        self.assertEqual(self.post(f'/training/attempts/{attempt}/pages/{course["page"]}', {'read':'yes'}).status_code,409)
        self.assertEqual(self.post(f'/training/versions/{course["version"]}/start').status_code,409)
        self.assertNotIn(f'href="/training/attempts/{attempt}"', self.client.get('/portal').text)
        with Session(self.engine) as db:
            db.scalar(select(TrainingAssignment).where(TrainingAssignment.person_id ==
                db.get(TrainingAttempt, attempt).person_id)).is_active = False
            db.commit()
        notice = self.notice(self.client.get('/training').text, course)
        self.assertIn('Access paused', notice)
        self.assertNotIn('View current instructions', notice)
        self.assertEqual(self.post(f'/training/versions/{replacement["version"]}/start').status_code,403)

    def test_completed_current_version_does_not_claim_another_repeat_is_needed(self):
        course = self.setup_course(quiz=False, practice=False, staff=False)
        participant, attempt = self.start(course)
        self.read(course, attempt)
        replacement = self.replacement(course)
        self.archive(course)
        self.login(participant)
        response = self.post(f'/training/versions/{replacement["version"]}/start')
        newer = int(response.location.rsplit('/',1)[1])
        with Session(self.engine) as db:
            person_id = db.get(TrainingAttempt,newer).person_id
            db.get(TrainingAttempt,newer).completed_at = '2026-12-06T10:00:00+00:00'
            db.add(TrainingRecord(person_id=person_id,training_id=course['module'],
                training_version_id=replacement['version'],attempt_id=newer,completion_type='digital',
                completed_on=today(),expires_on=today()+timedelta(days=365)))
            db.commit()
        notice = self.notice(self.client.get('/training').text, course)
        self.assertIn('A current instruction is already recorded as valid', notice)
        self.assertNotIn('Please check whether you need to complete', notice)

    def test_assigned_public_history_module_archive_and_drafts_remain_scoped(self):
        course = self.setup_course()
        participant, _ = self.start(course)
        self.replacement(course)
        draft = self.setup_course(code='private-draft', status='draft')
        self.archive(draft, 'Private draft reason must not leak')
        self.login()
        self.module_archive(course)
        self.login(participant)
        page = self.client.get('/training').text
        notice = self.notice(page,course)
        self.assertIn('Module retired',notice)
        self.assertIn('No current version available',notice)
        self.assertNotIn('View current instructions',notice)
        self.assertNotIn('Private draft reason',page)
        self.login(self.add_account())
        self.assertNotIn('data-archived-version',self.client.get('/training').text)

    def test_archive_audit_failure_rolls_back_reason_status_and_revision(self):
        course = self.setup_course()
        self.login()
        with patch('makerlab_pass.training.audit', side_effect=OperationalError('synthetic',{},Exception())):
            self.assertEqual(self.editor_post(course['version'],'archive',archive_reason='Content updated').status_code,503)
        with Session(self.engine) as db:
            version=db.get(TrainingVersion,course['version'])
            self.assertEqual((version.status,version.archive_reason,version.edit_revision),('published','',1))
        self.login(self.add_account())
        self.assertEqual(self.post(f'/admin/training/versions/{course["version"]}',
            {'action':'archive','revision':'1','archive_reason':'Unauthorized'}).status_code,403)

    def test_assigned_unstarted_and_record_only_history_get_legacy_notice_without_draft_leak(self):
        course=self.setup_course()
        draft=self.setup_course(language='de',status='draft')
        assigned=self.add_account()
        record_owner=self.add_account()
        with Session(self.engine) as db:
            db.get(TrainingVersion,course['version']).published_at='2026-01-01T10:00:00+00:00'
            db.get(TrainingVersion,course['version']).status='archived'
            db.get(TrainingVersion,draft['version']).status='archived'
            db.get(TrainingVersion,draft['version']).archive_reason='Private never-published draft'
            db.add(TrainingAssignment(person_id=db.get(UserAccount,assigned).person_id,training_id=course['module']))
            db.add(TrainingRecord(person_id=db.get(UserAccount,record_owner).person_id,training_id=course['module'],
                training_version_id=course['version'],completion_type='in_person',completed_on=today(),
                expires_on=today()+timedelta(days=30)))
            db.commit()
        for participant in (assigned,record_owner):
            self.login(participant)
            page=self.client.get('/training').text
            self.assertIn('No reason recorded',self.notice(page,course))
            self.assertNotIn('Private never-published draft',page)

    def test_upgrade_0014_preserves_history_and_leaves_old_reason_unknown(self):
        course=self.setup_course(quiz=False,practice=False,staff=False)
        _,attempt=self.start(course)
        self.read(course,attempt)
        directory=self.directory/'legacy-archive';directory.mkdir()
        engine=make_engine({**self.config,'data_dir':str(directory)})
        self.addCleanup(engine.dispose)
        with self.engine.connect() as source, engine.connect() as conn:
            raw=conn.connection.driver_connection;raw.execute('PRAGMA foreign_keys=OFF')
            with conn.begin():
                config=migration_config();config.attributes['connection']=conn
                command.upgrade(config,'0014')
                names=[row[0] for row in source.exec_driver_sql("SELECT name FROM sqlite_master WHERE type='table' AND name NOT IN ('alembic_version','sqlite_sequence')")]
                names = [name for name in names if name not in ('chat_reader_receipts','nfc_reader_links','nfc_enrollments','kiosk_credentials','enrollment_credentials')]
                names = [name for name in names if name not in ('training_checklists', 'training_practices', 'activity_log_entries', 'instruction_appointments', 'instruction_bookings')]
                for name in names:
                    conn.execute(Table(name,MetaData(),autoload_with=conn).delete())
                for name in names:
                    table=Table(name,MetaData(),autoload_with=conn)
                    rows=[{key:value for key,value in dict(row).items() if key in table.c}
                          for row in source.execute(select(Table(name,MetaData(),autoload_with=source))).mappings()]
                    if rows:conn.execute(table.insert(),rows)
            raw.execute('PRAGMA foreign_keys=ON')
        with engine.connect() as conn:
            before={name:conn.exec_driver_sql(f'SELECT * FROM "{name}" ORDER BY 1').all() for name in names}
        migrate(engine);migrate(engine)
        self.assertEqual(check_database(engine),'0026')
        with engine.connect() as conn:
            for name in names:
                after=conn.exec_driver_sql(f'SELECT * FROM "{name}" ORDER BY 1').all()
                if name == 'training_versions':
                    self.assertTrue(all(not row[-1] for row in after))
                    after = [tuple(row[:-1]) for row in after]
                if name in {'training_versions','trainings','chat_messages'}:
                    self.assertTrue(all(row[-1] in (0, 1) if name == 'chat_messages' else row[-1]=='' for row in after))
                    after=[tuple(row[:-1]) for row in after]
                self.assertEqual(after,before[name])
            self.assertFalse(conn.exec_driver_sql('PRAGMA foreign_key_check').first())

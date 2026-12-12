"""Whole-module archive reasons and compact participant messages."""
import re
import unittest
from unittest.mock import patch

from alembic import command
from sqlalchemy import MetaData, Table, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from makerlab_pass.database import make_engine, migrate, migration_config, check_database
from makerlab_pass.training_models import Training, TrainingVersion, TrainingRecord
import test_archive_notices as fixtures


class ModuleArchiveReasonTest(unittest.TestCase):
    setUp = fixtures.ArchiveNoticesTest.setUp
    add_account = fixtures.ArchiveNoticesTest.add_account
    login = fixtures.ArchiveNoticesTest.login
    post = fixtures.ArchiveNoticesTest.post
    setup_course = fixtures.ArchiveNoticesTest.setup_course
    start = fixtures.ArchiveNoticesTest.start
    read = fixtures.ArchiveNoticesTest.read
    editor_post = fixtures.ArchiveNoticesTest.editor_post
    archive = fixtures.ArchiveNoticesTest.archive
    notice = fixtures.ArchiveNoticesTest.notice
    module_archive = fixtures.ArchiveNoticesTest.module_archive

    def test_module_form_requires_reason_and_keeps_failed_input_in_open_module_section(self):
        course=self.setup_course()
        self.login()
        editor=self.client.get(f'/admin/training/versions/{course["version"]}').text
        self.assertIn('Only archive this version', editor)
        self.assertNotIn('name="confirm_all_versions"', editor)
        page=self.client.get(f'/admin/training/{course["module"]}/lifecycle').text
        form=re.search(r'<form[^>]*action="/admin/training/\d+/archive".*?</form>',page,re.S).group()
        self.assertIn('name="archive_reason" maxlength="1000" required',form)
        path=f'/admin/training/{course["module"]}/archive'
        for reason in ('', ' \n ', 'x'*1001, 'bad\x00reason'):
            response=self.module_archive(course,reason,version_id=str(course['version']))
            self.assertEqual(response.status_code,400)
            self.assertIn('Enter an archive reason',response.text)
            module_section=response.text[response.text.index('data-module-archive'):]
            self.assertIn('name="archive_reason"',module_section)
            self.assertIn('name="confirm_all_versions"',response.text)
            self.assertIn(f'action="/admin/training/versions/{course["version"]}" data-version-archive',editor)
        with Session(self.engine) as db:
            module=db.get(Training,course['module'])
            self.assertEqual((module.status,module.archive_reason,module.settings_revision),('active','',1))
        other=self.setup_course(code='other')
        self.assertEqual(self.post(path,{'archive_reason':'Reason','version_id':str(other['version'])}).status_code,400)
        self.assertEqual(self.client.post(path,data={'archive_reason':'Reason'}).status_code,400)

    def test_module_reason_is_persistent_wins_over_version_reason_and_keeps_records(self):
        course=self.setup_course(quiz=False,practice=False,staff=False)
        participant,attempt=self.start(course)
        self.read(course,attempt)
        self.archive(course,'Earlier version reason')
        self.login()
        reason='Whole module retired.\nUse <safe> equipment.'
        path=f'/admin/training/{course["module"]}/archive'
        self.assertEqual(self.module_archive(course,reason).status_code,302)
        self.assertEqual(self.module_archive(course,'Changed reason').status_code,302)
        with Session(self.engine) as db:
            module=db.get(Training,course['module'])
            self.assertEqual((module.status,module.archive_reason,module.settings_revision),('archived',reason,2))
            self.assertEqual(db.get(TrainingVersion,course['version']).archive_reason,'Earlier version reason')
            self.assertIsNone(db.scalar(select(TrainingRecord)).revoked_at)
        editor=self.client.get(f'/admin/training/versions/{course["version"]}').text
        self.assertIn('Module archive reason',editor)
        self.assertIn('Whole module retired.',editor)
        self.login(participant)
        notice=self.notice(self.client.get('/training').text,course)
        self.assertIn('Whole module retired.',notice)
        self.assertIn('&lt;safe&gt;',notice)
        self.assertNotIn('Earlier version reason',notice)
        self.assertIn('No current version available.',notice)
        self.assertLessEqual(notice.count('<p>'),3)

    def test_module_archive_permissions_and_audit_failure_leave_module_unchanged(self):
        course=self.setup_course()
        self.login()
        path=f'/admin/training/{course["module"]}/archive'
        with patch('makerlab_pass.training.audit',side_effect=OperationalError('synthetic',{},Exception())):
            self.assertEqual(self.module_archive(course).status_code,503)
        with Session(self.engine) as db:
            module=db.get(Training,course['module'])
            self.assertEqual((module.status,module.archive_reason,module.settings_revision),('active','',1))
        self.login(self.add_account())
        self.assertEqual(self.post(path,{'archive_reason':'Unauthorized'}).status_code,403)

    def test_upgrade_0015_preserves_version_reason_and_adds_empty_module_reason(self):
        course=self.setup_course()
        self.archive(course,'Existing version reason')
        directory=self.directory/'legacy-module-reason';directory.mkdir()
        engine=make_engine({**self.config,'data_dir':str(directory)})
        self.addCleanup(engine.dispose)
        with self.engine.connect() as source,engine.begin() as conn:
            config=migration_config();config.attributes['connection']=conn
            command.upgrade(config,'0015')
            for name in ('trainings','training_versions'):
                target=Table(name,MetaData(),autoload_with=conn)
                rows=[{key:value for key,value in dict(row).items() if key in target.c}
                      for row in source.execute(select(Table(name,MetaData(),autoload_with=source))).mappings()]
                conn.execute(target.insert(),rows)
        with engine.connect() as conn:
            before={name:conn.exec_driver_sql(f'SELECT * FROM "{name}" ORDER BY id').all()
                    for name in ('trainings','training_versions')}
        migrate(engine);migrate(engine)
        self.assertEqual(check_database(engine),'0024')
        with engine.connect() as conn:
            after=conn.exec_driver_sql('SELECT * FROM trainings ORDER BY id').all()
            self.assertTrue(all(row[-1]=='' for row in after))
            self.assertEqual([tuple(row[:-1]) for row in after],before['trainings'])
            version_rows = conn.exec_driver_sql('SELECT * FROM training_versions ORDER BY id').all()
            self.assertTrue(all(not row[-1] for row in version_rows))
            self.assertEqual([tuple(row[:-1]) for row in version_rows], before['training_versions'])
            self.assertFalse(conn.exec_driver_sql('PRAGMA foreign_key_check').first())

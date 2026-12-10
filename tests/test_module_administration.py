"""Module table, separate creation form and authoring-only change dates."""
import json
import re
import unittest
from unittest.mock import patch

from sqlalchemy import select, func
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from makerlab_pass.models import AuditEvent
from makerlab_pass.training_models import Training, TrainingVersion
import test_training as fixtures


class ModuleAdministrationTest(unittest.TestCase):
    setUp = fixtures.TrainingTest.setUp
    add_account = fixtures.TrainingTest.add_account
    login = fixtures.TrainingTest.login
    post = fixtures.TrainingTest.post
    setup_course = fixtures.TrainingTest.setup_course
    grant = fixtures.TrainingTest.grant
    module_archive = fixtures.TrainingTest.module_archive

    def test_table_and_separate_creation_keep_module_admin_menu_active(self):
        self.login()
        page = self.client.get('/admin/training').text
        self.assertIn('No modules yet. Create a new module to begin.', page)
        self.assertIn('href="/admin/training/new"', page)
        self.assertNotIn('name="code"', page)
        course = self.setup_course()
        self.assertIn('<td>—</td>', self.client.get('/admin/training').text)
        for path in ('/admin/training', '/admin/training/new',
                     f'/admin/training/versions/{course["version"]}'):
            page = self.client.get(path).text
            nav = re.search(r'<nav class="wrap account-nav".*?</nav>', page, re.S).group()
            active = re.findall(r'href="([^"]+)" aria-current="page"', nav)
            self.assertEqual(active, ['/admin/training'], path)
        for path, target in (('/admin', '/admin'), ('/admin/settings/training', '/admin/settings')):
            page = self.client.get(path).text
            self.assertIn(f'href="{target}" aria-current="page"', page)

    def test_rows_show_all_languages_versions_and_only_authoring_change_dates(self):
        course = self.setup_course(code='alpha', status='draft')
        with Session(self.engine) as db:
            original = db.get(TrainingVersion, course['version'])
            original.title = '<Module title>'
            second = TrainingVersion(training_id=course['module'], language_code='de',
                version_number=2, title='German title', status='published', validity_days=365,
                published_at='2026-01-03T11:00:00+00:00')
            db.add(second)
            db.add_all([AuditEvent(action=action, created_at=stamp, result=result,
                changes_json=json.dumps({'training_id': course['module'], 'version_id': course['version']}))
                for action, stamp, result in (
                    ('training.created', '2026-01-01T10:00:00+00:00', 'success'),
                    ('training.pdf_uploaded', '2026-01-02T10:00:00+00:00', 'success'),
                    ('training.started', '2026-02-01T10:00:00+00:00', 'success'),
                    ('training_version.updated', '2026-03-01T10:00:00+00:00', 'failure'))])
            db.commit()
            second_id = second.id
        self.login()
        page = self.client.get('/admin/training').text
        table = re.search(r'<table class="module-table">(.*?)</table>', page, re.S).group(1)
        self.assertEqual(table.count('<th scope="row">alpha</th>'), 2)
        self.assertIn('&lt;Module title&gt;', table)
        self.assertIn('<td>de</td><td>2</td>', table)
        self.assertIn('<td>en</td><td>1</td>', table)
        self.assertIn('2026-01-02 11:00', table)
        self.assertIn('2026-01-03 12:00', table)
        self.assertNotIn('2026-02-01', table)
        self.assertNotIn('2026-03-01', table)
        for identifier in (course['version'], second_id):
            self.assertIn(f'href="/admin/training/versions/{identifier}"', table)
        self.module_archive(course)
        page = self.client.get('/admin/training').text
        self.assertEqual(page.count('Archived module<span'), 2)
        self.assertIn('Version status:', page)
        self.assertNotIn('Add a version or language', self.client.get(
            f'/admin/training/versions/{second_id}').text)

    def test_create_preserves_errors_rejects_duplicate_and_opens_editor(self):
        self.login()
        self.assertIn('name="code"', self.client.get('/admin/training/new').text)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(Training)), 0)
        values = dict(code='new-module', title='New title', language_code='en')
        response = self.post('/admin/training/new', values)
        self.assertEqual(response.status_code, 302)
        self.assertIn('/admin/training/versions/', response.location)
        editor = self.client.get(response.location).text
        title = re.search(r'<title>(.*?)</title>', editor, re.S).group(1)
        self.assertNotIn('<form', title)
        self.assertIn('Add a version or language', editor)
        self.assertIn('Manage entire module', editor)
        self.assertNotIn('name="confirm_all_versions"', editor)
        for invalid in ({**values, 'language_code': 'invalid'}, values):
            response = self.post('/admin/training/new', invalid)
            self.assertEqual(response.status_code, 400)
            self.assertIn('value="New title"', response.text)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(Training)), 1)
            self.assertEqual(db.scalar(select(func.count()).select_from(TrainingVersion)), 1)
        self.post('/profile/language', {'ui_language': 'de'})
        response = self.post('/admin/training/new', values)
        self.assertIn('Dieser Modulcode wird bereits verwendet.', response.text)
        self.assertIn('Neues Modul erstellen', response.text)

    def test_creation_permissions_csrf_and_audit_rollback(self):
        values = dict(code='protected', title='Protected module', language_code='en')
        self.login(self.add_account())
        self.assertEqual(self.client.get('/admin/training/new').status_code, 403)
        self.assertEqual(self.post('/admin/training/new', values).status_code, 403)
        self.login()
        self.assertEqual(self.client.post('/admin/training/new', data=values).status_code, 400)
        with patch('makerlab_pass.training.audit', side_effect=OperationalError('synthetic', {}, Exception())):
            self.assertEqual(self.post('/admin/training/new', values).status_code, 503)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(Training)), 0)
            self.assertEqual(db.scalar(select(func.count()).select_from(TrainingVersion)), 0)
        staff = self.add_account('staff')
        self.grant('staff', 'training.manage', True)
        self.login(staff)
        self.assertEqual(self.client.get('/admin/training/new').status_code, 200)
        self.assertEqual(self.post('/admin/training/new', values).status_code, 302)

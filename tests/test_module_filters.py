"""Combined module filters, literal Unicode search and stable table sorting."""
import re
import unittest

from sqlalchemy import select
from sqlalchemy.orm import Session

from makerlab_pass.models import AuditEvent
from makerlab_pass.training_models import Training, TrainingVersion
import test_training as fixtures


class ModuleFiltersTest(unittest.TestCase):
    setUp = fixtures.TrainingTest.setUp
    login = fixtures.TrainingTest.login
    add_account = fixtures.TrainingTest.add_account
    post = fixtures.TrainingTest.post
    setup_course = fixtures.TrainingTest.setup_course

    def courses(self):
        published = self.setup_course(code='laser-safety', language='en', status='published')
        draft = self.setup_course(code='laser-safety', language='de', status='draft')
        archived = self.setup_course(code='old-course', language='en', status='archived')
        inactive = self.setup_course(code='inactive-course', language='de', status='draft')
        with Session(self.engine) as db:
            db.get(TrainingVersion, published['version']).title = 'Laser introduction'
            db.get(TrainingVersion, draft['version']).title = 'Überblick Sicherheit 100%_'
            db.get(Training, inactive['module']).status = 'archived'
            v2 = TrainingVersion(training_id=published['module'], language_code='en',
                version_number=2, title='Laser second version', validity_days=365, status='draft',
                published_at='2026-03-01T10:00:00+00:00')
            v10 = TrainingVersion(training_id=published['module'], language_code='en',
                version_number=10, title='Laser tenth version', validity_days=365, status='published',
                published_at='2026-01-01T10:00:00+00:00')
            db.add_all([v2, v10])
            db.commit()
            return dict(published=published['version'], draft=draft['version'], archived=archived['version'],
                        inactive=inactive['version'], v2=v2.id, v10=v10.id)

    def visible(self, **query):
        response = self.client.get('/admin/training', query_string=query)
        self.assertEqual(response.status_code, 200)
        return [int(value) for value in re.findall(r'href="/admin/training/versions/(\d+)"', response.text)]

    def test_language_version_status_and_search_combine_on_same_row(self):
        ids = self.courses()
        self.login()
        self.assertEqual(self.visible(language='en', version='10', status='published', q='LaSeR'), [ids['v10']])
        self.assertEqual(self.visible(language='de', version='1', status='draft', q='sicherheit'), [ids['draft']])
        self.assertEqual(self.visible(language='de', version='10'), [])
        self.assertEqual(self.visible(status='archived'), [ids['archived']])
        self.assertEqual(self.visible(status='archived_module'), [ids['inactive']])
        self.assertNotIn(ids['inactive'], self.visible(status='draft'))
        self.assertEqual(set(self.visible()), set(ids.values()))

    def test_partial_search_matches_code_or_title_with_literal_unicode_text(self):
        ids = self.courses()
        self.login()
        self.assertEqual(set(self.visible(q='ser-safe')), {ids['published'], ids['draft'], ids['v2'], ids['v10']})
        self.assertEqual(self.visible(q='  ÜBERBLICK  '), [ids['draft']])
        self.assertEqual(self.visible(q='U\u0308berblick'), [ids['draft']])
        self.assertEqual(self.visible(q='100%_'), [ids['draft']])
        self.assertEqual(self.visible(q="' OR 1=1 --"), [])
        page = self.client.get('/admin/training', query_string={'q': '<script>alert(1)</script>'}).text
        self.assertIn('value="&lt;script&gt;alert(1)&lt;/script&gt;"', page)
        self.assertNotIn('<script>alert(1)</script>', page)

    def test_sort_is_numeric_stable_and_unknown_dates_stay_last(self):
        ids = self.courses()
        self.login()
        self.assertEqual(self.visible(language='en', q='laser', sort='version'),
                         [ids['published'], ids['v2'], ids['v10']])
        self.assertEqual(self.visible(language='en', q='laser', sort='version', direction='desc'),
                         [ids['v10'], ids['v2'], ids['published']])
        self.assertEqual(self.visible(q='laser', sort='changed')[:2], [ids['v10'], ids['v2']])
        self.assertEqual(self.visible(q='laser', sort='changed', direction='desc')[:2], [ids['v2'], ids['v10']])
        self.assertEqual(self.visible(q='laser', sort='changed', direction='desc')[2:],
                         [ids['draft'], ids['published']])
        self.assertEqual(self.visible(sort='code'),
                         [ids['inactive'], ids['draft'], ids['v10'], ids['v2'], ids['published'], ids['archived']])
        self.assertEqual(self.visible(sort='language', direction='desc'),
                         [ids['v10'], ids['v2'], ids['published'], ids['archived'], ids['inactive'], ids['draft']])
        self.assertEqual(self.visible(sort='status'),
                         [ids['archived'], ids['inactive'], ids['draft'], ids['v2'], ids['v10'], ids['published']])
        for key in ('code', 'title', 'language', 'status'):
            ascending = self.visible(sort=key)
            self.assertEqual(set(ascending), set(ids.values()))
            self.assertEqual(ascending, self.visible(sort=key))
        self.assertEqual(self.visible(q='laser', language='en', sort='title'),
                         [ids['published'], ids['v2'], ids['v10']])

    def test_filter_choices_survive_no_results_and_reset_shows_every_version(self):
        ids = self.courses()
        self.login()
        page = self.client.get('/admin/training', query_string=dict(
            language='de', version='10', status='published', q='absent', sort='version', direction='desc')).text
        self.assertIn('No matching modules. Adjust or reset the filters.', page)
        self.assertIn('0 of 6 versions', page)
        self.assertIn('value="de" selected', page)
        self.assertIn('value="10" selected', page)
        self.assertIn('value="published" selected', page)
        self.assertIn('value="desc" selected', page)
        self.assertIn('<option value="en"', page)
        self.assertEqual(len(self.visible()), len(ids))
        self.assertEqual(self.visible(language='fr', version='99'), [])

    def test_invalid_queries_and_read_only_filters_keep_permission_boundaries(self):
        self.courses()
        self.login()
        with self.engine.connect() as conn:
            before_versions = conn.execute(select(TrainingVersion)).all()
            before_events = conn.execute(select(AuditEvent)).all()
        for query in ({'version': '-1'}, {'version': '2.5'}, {'version': '1 OR 1=1'},
                      {'language': '../../de'}, {'status': 'unknown'}, {'sort': 'title;DROP TABLE trainings'},
                      {'direction': 'sideways'}, {'q': 'a' * 161}):
            self.assertEqual(self.client.get('/admin/training', query_string=query).status_code, 400)
        self.visible(q='laser', language='de', status='draft')
        with self.engine.connect() as conn:
            self.assertEqual(conn.execute(select(TrainingVersion)).all(), before_versions)
            self.assertEqual(conn.execute(select(AuditEvent)).all(), before_events)
        self.post('/profile/language', {'ui_language': 'de'})
        page = self.client.get('/admin/training', query_string={'q': 'absent'}).text
        self.assertIn('Keine passenden Module.', page)
        self.assertIn('Modultitel oder Modulcode suchen', page)
        self.login(self.add_account())
        self.assertEqual(self.client.get('/admin/training?q=laser&status=draft').status_code, 403)

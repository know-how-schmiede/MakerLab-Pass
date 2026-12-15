"""Public entry page: approved content, account links and privacy boundaries."""
from html.parser import HTMLParser
import unittest
from unittest.mock import patch

from sqlalchemy.orm import Session
from sqlalchemy.exc import OperationalError

import test_accounts as accounts
from makerlab_pass.models import UserAccount
from makerlab_pass.training_models import InstructionAppointment, Training, TrainingVersion
from version import __version__


class PageStructure(HTMLParser):
    def __init__(self):
        super().__init__()
        self.articles = 0
        self.links = []
        self.images = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'article':
            self.articles += 1
        if tag == 'a':
            self.links.append(attrs.get('href'))
        if tag == 'img':
            self.images.append(attrs.get('src'))


class PublicHomeTest(unittest.TestCase):
    setUp = accounts.AccountsTest.setUp
    add_account = accounts.AccountsTest.add_account
    post = accounts.AccountsTest.post
    login = accounts.AccountsTest.login

    def test_public_page_explains_benefits_and_links_to_real_account_flows(self):
        (self.directory / 'REVISION').write_text('synthetic-home-revision', encoding='utf-8')
        with patch('makerlab_pass.ROOT', self.directory):
            page = self.client.get('/')
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.headers['Content-Language'], 'en')
        self.assertIn('<html lang="en">', page.text)
        for expected in ('Your start', 'in the MakerLab.', 'online training', 'messages',
                         'Start with your own account.', 'Create a MakerPass account',
                         'Upcoming personal instruction', 'New training', 'Important notices',
                         'spam or junk folder', 'No upcoming personal instruction appointments',
                         'No published training is currently available.'):
            self.assertIn(expected, page.text)
        structure = PageStructure()
        structure.feed(page.text)
        self.assertEqual(structure.articles, 3)
        self.assertIn('/register', structure.links)
        self.assertIn('/login', structure.links)
        self.assertIn('/brand/logo.png', structure.images)
        self.assertNotIn('/health/ready', structure.links)
        for expected in ('Application ready', 'Installation status', 'Chromium', 'Initial deployment',
                         'Homeoffice test environment', 'test-1@hs-pforzheim.de', 'Synthetic User'):
            self.assertNotIn(expected, page.text)
        main = page.text.split('<main', 1)[1].split('</main>', 1)[0]
        self.assertNotIn('Version', main)
        self.assertIn(f'MakerLab Pass · Version {__version__}', page.text.split('<footer>', 1)[1])
        self.assertEqual(self.client.get('/register').status_code, 200)
        self.assertEqual(self.client.get('/login').status_code, 200)

    def public_page(self):
        (self.directory / 'REVISION').write_text('synthetic-home-revision', encoding='utf-8')
        with patch('makerlab_pass.ROOT', self.directory):
            return self.client.get('/')

    def course(self, code, title, *, language='en', version=1, module_id=None,
               status='published', module_status='active', published='2026-12-01T10:00:00+00:00'):
        with Session(self.engine) as db:
            if module_id is None:
                module = Training(code=code, status=module_status)
                db.add(module)
                db.flush()
                module_id = module.id
            course = TrainingVersion(training_id=module_id, language_code=language,
                version_number=version, title=title, status=status, validity_days=365,
                published_at=published, description='PRIVATE DESCRIPTION', contact='PRIVATE CONTACT')
            db.add(course)
            db.commit()
            return course.id, module_id

    def appointment(self, course_id, starts, *, status='scheduled'):
        with Session(self.engine) as db:
            db.add(InstructionAppointment(training_version_id=course_id, starts_at=starts,
                duration_minutes=45, location='Synthetic Workshop', status=status,
                creator_name='PRIVATE CREATOR', notes='PRIVATE NOTES',
                checklist_source='PRIVATE CHECKLIST', checklist_sha256='0' * 64))
            db.commit()

    def test_next_three_appointments_are_sorted_filtered_and_public_fields_only(self):
        courses = [self.course(str(i), f'Workshop {i}')[0] for i in range(4)]
        for i in (3, 1, 0, 2):
            self.appointment(courses[i], f'2090-01-0{i+1}T09:00:00+00:00')
        self.appointment(courses[0], '2000-01-01T09:00:00+00:00')
        self.appointment(courses[0], '2089-01-01T09:00:00+00:00', status='cancelled')
        self.appointment(courses[0], '2089-01-01T10:00:00+00:00', status='completed')
        for label, kwargs in [('Draft', dict(status='draft')),
                              ('Archived version', dict(status='archived')),
                              ('Archived module', dict(module_status='archived'))]:
            course_id, _ = self.course(label, label, **kwargs)
            self.appointment(course_id, '2088-01-01T09:00:00+00:00')
        page = self.public_page()
        self.assertEqual(page.status_code, 200)
        tile = page.text.split('<article>', 1)[1].split('</article>', 1)[0]
        self.assertEqual(tile.count('data-public-appointment'), 3)
        self.assertLess(tile.index('Workshop 0'), tile.index('Workshop 1'))
        self.assertLess(tile.index('Workshop 1'), tile.index('Workshop 2'))
        self.assertIn('2090-01-01 · 10:00', tile)
        self.assertIn('45 minutes', tile)
        self.assertIn('Synthetic Workshop', tile)
        for hidden in ('Workshop 3', '2000-', '2089-', '2088-', 'Draft', 'Archived'):
            self.assertNotIn(hidden, tile)
        self.assertNotIn('PRIVATE', page.text)
        self.assertIn('/login?next=/appointments', page.text)

    def test_three_distinct_latest_published_modules_and_language_preference(self):
        for i in range(4):
            self.course(str(i), f'Training {i}', published=f'2026-12-0{i+1}T10:00:00+00:00')
        _, module_id = self.course('translated', 'Old English', published='2026-12-05T10:00:00+00:00')
        self.course('translated', 'Current English', module_id=module_id, version=2,
                    published='2026-12-06T10:00:00+00:00')
        self.course('translated', 'Aktuelles Deutsch', module_id=module_id, language='de',
                    published='2026-12-07T10:00:00+00:00')
        for label, kwargs in [('Unpublished draft', dict(status='draft')),
                              ('Archived version', dict(status='archived')),
                              ('Archived module', dict(module_status='archived'))]:
            self.course(label, label, published='2090-01-01T10:00:00+00:00', **kwargs)
        page = self.public_page()
        tile = page.text.split('<article>', 2)[2].split('</article>', 1)[0]
        self.assertEqual(tile.count('data-public-training'), 3)
        self.assertLess(tile.index('Current English'), tile.index('Training 3'))
        self.assertLess(tile.index('Training 3'), tile.index('Training 2'))
        for hidden in ('Old English', 'Aktuelles Deutsch', 'Training 1', 'Training 0',
                       'Unpublished draft', 'Archived version', 'Archived module', 'PRIVATE'):
            self.assertNotIn(hidden, tile)
        with self.client.session_transaction() as browser_session:
            browser_session['public_ui_language'] = 'de'
        translated = self.public_page()
        self.assertIn('Aktuelles Deutsch', translated.text)
        self.assertNotIn('Current English', translated.text)
        self.assertIn('Anmelden, um Einweisungen anzusehen', translated.text)
        self.assertIn('Derzeit sind keine anstehenden persönlichen Einweisungstermine vorhanden.', translated.text)

    def test_content_is_escaped_and_legacy_publication_without_date_is_supported(self):
        course_id, _ = self.course('escaped', '<script>alert(1)</script>', language='fr', published=None)
        self.appointment(course_id, '2090-07-01T09:00:00+00:00')
        page = self.public_page()
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.text.count('&lt;script&gt;alert(1)&lt;/script&gt;'), 2)
        self.assertNotIn('<script>alert(1)</script>', page.text)
        self.assertIn('2090-07-01 · 11:00', page.text)
        self.assertIn('>FR</span>', page.text)

    def test_listing_failure_is_not_reported_as_empty_and_does_not_expose_details(self):
        error = OperationalError('PRIVATE QUERY', {}, Exception('PRIVATE DATABASE'))
        with patch('makerlab_pass.public_home.news', side_effect=error):
            page = self.public_page()
        self.assertEqual(page.status_code, 503)
        self.assertEqual(page.text.count('News is currently unavailable. Please try again later.'), 2)
        self.assertNotIn('No published training', page.text)
        self.assertNotIn('PRIVATE', page.text)

    def test_landing_language_is_scoped_and_account_preferences_are_preserved(self):
        with patch('makerlab_pass.ROOT', self.directory):
            page = self.client.get('/?lang=de', headers={'Accept-Language': 'de'})
        self.assertEqual(page.headers['Content-Language'], 'en')
        self.assertEqual(self.client.get('/login').headers['Content-Language'], 'en')
        self.login()
        self.assertEqual(self.client.get('/').location, '/portal')
        self.assertEqual(self.client.get('/portal').headers['Content-Language'], 'en')
        with Session(self.engine) as db:
            self.assertEqual(db.get(UserAccount, self.admin_id).ui_language, 'en')

    def test_readiness_errors_keep_http_status_without_public_installation_details(self):
        with patch('makerlab_pass.ROOT', self.directory):
            page = self.client.get('/')
            health = self.client.get('/health/ready')
        self.assertEqual(page.status_code, 503)
        self.assertEqual(health.status_code, 503)
        self.assertEqual(health.text, 'not ready')
        for private in (str(self.directory), self.config['secret_key'], 'Check the service journal'):
            self.assertNotIn(private, page.text)


if __name__ == '__main__':
    unittest.main()

"""English default, explicit anonymous session language and profile precedence."""
import unittest
from unittest.mock import patch

from sqlalchemy import select
from sqlalchemy.orm import Session

import test_accounts as accounts
from makerlab_pass import create_app
from makerlab_pass.models import UserAccount


class PublicLanguageTest(unittest.TestCase):
    add_account = accounts.AccountsTest.add_account
    post = accounts.AccountsTest.post
    login = accounts.AccountsTest.login

    def setUp(self):
        accounts.AccountsTest.setUp(self)
        (self.directory / 'REVISION').write_text('synthetic-language-revision', encoding='utf-8')
        source_patch = patch('makerlab_pass.ROOT', self.directory)
        source_patch.start()
        self.addCleanup(source_patch.stop)

    def choose(self, value, destination='/'):
        return self.post('/language', {'ui_language': value, 'next': destination})

    def test_all_public_entry_pages_default_to_english_and_show_explicit_language_control(self):
        for path in ('/', '/login', '/register', '/password/forgot', '/help', '/help/profile'):
            with self.subTest(path=path):
                page = self.client.get(path + '?lang=de', headers={'Accept-Language': 'de'})
                self.assertEqual(page.status_code, 200)
                self.assertEqual(page.headers['Content-Language'], 'en')
                self.assertIn('<html lang="en">', page.text)
                self.assertIn('action="/language"', page.text)
                self.assertIn('name="ui_language"', page.text)
                self.assertIn('After sign-in, the language saved in your profile is used.', page.text)
        with self.client.session_transaction() as state:
            self.assertNotIn('public_ui_language', state)
            self.assertFalse(state.get('_permanent', False))

    def test_root_csrf_and_explicit_german_choice_follow_public_navigation_and_are_isolated(self):
        self.client.get('/')
        with self.client.session_transaction() as state:
            csrf = state['csrf']
        response = self.client.post('/language', data={'csrf': csrf, 'ui_language': 'de', 'next': '/login'})
        self.assertEqual((response.status_code, response.location), (302, '/login'))
        for path, phrase in (('/', 'Dein Einstieg'), ('/login', 'Willkommen zurück.'),
                             ('/register', 'Erstelle dein Konto.'), ('/help', 'Das Wichtigste')):
            with self.subTest(path=path):
                page = self.client.get(path)
                self.assertEqual(page.headers['Content-Language'], 'de')
                self.assertIn('<html lang="de">', page.text)
                self.assertIn(phrase, page.text)
        login = self.client.get('/login').text
        self.assertIn('Spam- oder Junkordner', login)
        self.assertNotIn('Emails from MakerLab Pass may arrive', login)
        self.assertEqual(self.app.test_client().get('/').headers['Content-Language'], 'en')
        self.assertEqual(self.choose('en').status_code, 302)
        self.assertIn('Your start', self.client.get('/').text)

    def test_csrf_unsupported_duplicate_and_get_requests_do_not_change_language(self):
        self.choose('de')
        for value in ('fr', '', 'EN', '../de', '<script>'):
            with self.subTest(value=value):
                self.assertEqual(self.choose(value).status_code, 400)
        self.assertEqual(self.post('/language', {'ui_language': ['en', 'de']}).status_code, 400)
        self.assertEqual(self.client.post('/language', data={'ui_language': 'en'}).status_code, 400)
        self.assertEqual(self.client.get('/language?ui_language=en').status_code, 405)
        with self.client.session_transaction() as state:
            self.assertEqual(state['public_ui_language'], 'de')
        terminal = create_app(self.config_file, terminal=True)
        try:
            self.assertNotIn('/language', {rule.rule for rule in terminal.url_map.iter_rules()})
        finally:
            terminal.extensions['makerlab_engine'].dispose()

    def test_language_redirect_preserves_local_query_and_rejects_external_or_malformed_destinations(self):
        destination = '/login?next=%2Fappointments'
        self.assertEqual(self.choose('de', destination).location, destination)
        for destination in ('https://example.org/', '//example.org/', '/\\example.org/',
                            '/login\r\nX-Test: value', '/login\x7f', 'http://[invalid', '', '/' + 'x' * 2048):
            with self.subTest(destination=destination):
                self.assertEqual(self.choose('en', destination).location, '/')

    def test_login_rotates_temporary_choice_and_profile_preference_wins(self):
        self.choose('de')
        self.login()
        with self.client.session_transaction() as state:
            self.assertNotIn('public_ui_language', state)
        self.assertEqual(self.client.get('/portal').headers['Content-Language'], 'en')
        self.post('/profile/language', {'ui_language': 'de'})
        self.post('/logout')
        self.assertEqual(self.client.get('/login').headers['Content-Language'], 'en')
        self.choose('en')
        self.login()
        self.assertEqual(self.client.get('/portal').headers['Content-Language'], 'de')
        self.assertNotIn('action="/language"', self.client.get('/portal').text)
        self.assertEqual(self.choose('en').location, '/profile#interface-language')
        with Session(self.engine) as db:
            self.assertEqual(db.get(UserAccount, self.admin_id).ui_language, 'de')

    def test_registration_does_not_store_anonymous_language_in_new_profile(self):
        self.choose('de')
        self.assertEqual(self.post('/register', accounts.AccountsTest.registration(self)).status_code, 302)
        with Session(self.engine) as db:
            account = db.scalar(select(UserAccount).where(UserAccount.email_normalized == 'new@hs-pforzheim.de'))
            self.assertIsNotNone(account)
            self.assertEqual(account.ui_language, 'en')
        self.assertEqual(self.client.get('/login').headers['Content-Language'], 'de')


if __name__ == '__main__':
    unittest.main()

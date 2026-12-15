"""Public entry page: approved content, account links and privacy boundaries."""
from html.parser import HTMLParser
import unittest
from unittest.mock import patch

from sqlalchemy.orm import Session

import test_accounts as accounts
from makerlab_pass.models import UserAccount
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
        self.assertEqual(page.headers['Content-Language'], 'de')
        self.assertIn('<html lang="de">', page.text)
        for expected in ('Dein Einstieg', 'ins MakerLab.', 'Online-Einweisungen', 'Nachrichten',
                         'Starte mit deinem eigenen Account.', 'Account erstellen',
                         'Persönliche Einweisungen', 'Neue Einweisungen', 'Wichtige Hinweise',
                         'Spam- oder Junkordner', 'Hier findest du künftig', 'Hier stellen wir dir künftig'):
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

    def test_landing_language_is_scoped_and_account_preferences_are_preserved(self):
        with patch('makerlab_pass.ROOT', self.directory):
            page = self.client.get('/?lang=en', headers={'Accept-Language': 'en'})
        self.assertEqual(page.headers['Content-Language'], 'de')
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

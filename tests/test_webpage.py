"""Website links remain public, persistent and protected against unsafe changes."""
import json
import re
import unittest
from unittest.mock import patch

from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

import test_accounts as fixtures
from makerlab_pass import create_app
from makerlab_pass.models import AuditEvent, SystemSetting
from makerlab_pass.webpage import KEY

URLS = dict(makerlab_url='https://makerlab.example.org/',
            imprint_url='https://makerlab.example.org/imprint?a=1&b=2',
            privacy_url='https://makerlab.example.org/privacy')


class WebpageTest(unittest.TestCase):
    setUp = fixtures.AccountsTest.setUp
    add_account = fixtures.AccountsTest.add_account
    login = fixtures.AccountsTest.login
    post = fixtures.AccountsTest.post

    def test_persistent_public_footer_and_removal(self):
        self.login()
        self.assertEqual(self.post('/admin/settings/webpage', URLS).status_code, 302)
        fresh = create_app(self.config_file)
        try:
            client = fresh.test_client()
            for path in ('/', '/login', '/register'):
                page = client.get(path).text
                self.assertIn('href="https://makerlab.example.org/"', page)
                self.assertIn('href="https://makerlab.example.org/imprint?a=1&amp;b=2"', page)
                self.assertIn('Privacy policy', page)
                self.assertNotIn('test-1@', page)
        finally:
            fresh.extensions['makerlab_engine'].dispose()
        self.post('/profile/language', {'ui_language': 'de'})
        page = self.client.get('/portal').text
        self.assertIn('>Impressum</a>', page)
        self.assertIn('>Datenschutz</a>', page)
        self.assertEqual(self.post('/admin/settings/webpage', {}).status_code, 302)
        self.assertNotIn('class="footer-links"', self.client.get('/portal').text)

    def test_permissions_csrf_and_no_partial_save(self):
        for role in ('participant', 'staff', 'admin'):
            self.login(self.add_account(role))
            self.assertEqual(self.client.get('/admin/settings/webpage').status_code, 403)
            self.assertEqual(self.post('/admin/settings/webpage', URLS).status_code, 403)
            self.assertNotIn('>Webpage</a>', self.client.get('/portal').text)
        self.login()
        self.assertEqual(self.client.post('/admin/settings/webpage', data=URLS).status_code, 400)
        for value in ('javascript:alert(1)', '//evil.example.org', 'data:text/html,test',
                      'https://user:password@example.org', 'https://example.org\\@evil.org',
                      'https://example.org/\nnext', 'https://example.org:invalid/',
                      'https://', 'https://example.org/' + 'a'*2048):
            with self.subTest(value=value[:80]):
                self.assertEqual(self.post('/admin/settings/webpage', {**URLS, 'privacy_url':value}).status_code, 400)
                with Session(self.engine) as db:
                    self.assertIsNone(db.scalar(select(SystemSetting).where(SystemSetting.key == KEY)))
        self.assertEqual(self.post('/admin/settings/webpage', URLS).status_code, 302)

    def test_audit_failure_rolls_back_settings(self):
        self.login()
        self.post('/admin/settings/webpage', URLS)
        with patch('makerlab_pass.webpage.audit', side_effect=OperationalError('synthetic', {}, Exception())):
            self.assertEqual(self.post('/admin/settings/webpage', {'makerlab_url':'https://changed.example.org'}).status_code, 503)
        with Session(self.engine) as db:
            self.assertEqual(json.loads(db.scalar(select(SystemSetting.value_json).where(SystemSetting.key == KEY))), URLS)
            self.assertEqual(len(db.scalars(select(AuditEvent).where(AuditEvent.action == 'webpage_links.changed')).all()), 1)

    def test_actor_profile_link_menu_and_active_section(self):
        target = self.add_account()
        self.login()
        page = self.client.get(f'/admin/accounts/{target}').text
        header = re.search(r'<div class="signed-in-user">(.*?)</div>', page, re.S).group(1)
        self.assertIn('href="/profile"', header)
        self.assertIn('test-1@hs-pforzheim.de', header)
        self.assertNotIn(f'test-{target}@', header)
        self.assertNotIn('Signed in as', header)
        nav = re.search(r'<nav class="wrap account-nav"(.*?)</nav>', page, re.S).group(1)
        self.assertNotIn('href="/profile"', nav)
        self.assertIn('href="/admin" aria-current="page"', nav)
        self.assertIn('class="menu-icon"', nav)
        page = self.client.get('/admin/settings/webpage').text
        self.assertIn('href="/admin/settings" aria-current="page"', page)
        self.assertIn('href="/admin/settings/webpage" aria-current=page', page)

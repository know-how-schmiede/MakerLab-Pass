"""Website links remain public, persistent and protected against unsafe changes."""
import json
from html.parser import HTMLParser
import re
import unittest
from unittest.mock import patch

from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

import test_accounts as fixtures
from makerlab_pass import create_app
from makerlab_pass.models import AuditEvent, SystemSetting
from makerlab_pass.webpage import KEY, LINK_COUNT, MAX_MARKDOWN, config_values, render_markdown

URLS = dict(makerlab_url='https://makerlab.example.org/',
            imprint_url='https://makerlab.example.org/imprint?a=1&b=2',
            privacy_url='https://makerlab.example.org/privacy')


class WebpageTest(unittest.TestCase):
    setUp = fixtures.AccountsTest.setUp
    add_account = fixtures.AccountsTest.add_account
    login = fixtures.AccountsTest.login
    post = fixtures.AccountsTest.post

    def form(self, **changes):
        with Session(self.engine) as db:
            raw = db.scalar(select(SystemSetting.value_json).where(SystemSetting.key == KEY))
        values = config_values(json.loads(raw) if raw else None)
        form = dict(revision=str(values['revision']), imprint_markdown=values['imprint_markdown'],
                    privacy_markdown=values['privacy_markdown'], imprint_url=values['imprint_url'],
                    privacy_url=values['privacy_url'])
        for i, row in enumerate(values['links']):
            for key in ('title', 'url', 'opening'):
                form[f'link_{i}_{key}'] = row[key]
        return {**form, **changes}

    def save(self, **changes):
        return self.post('/admin/settings/webpage', self.form(**changes))

    def legacy_form(self):
        return self.form(link_0_title='MakerLab homepage', link_0_url=URLS['makerlab_url'],
                         imprint_url=URLS['imprint_url'], privacy_url=URLS['privacy_url'])

    def test_persistent_public_footer_and_removal(self):
        self.login()
        self.assertEqual(self.post('/admin/settings/webpage', self.legacy_form()).status_code, 302)
        fresh = create_app(self.config_file)
        try:
            client = fresh.test_client()
            for path in ('/', '/login', '/register'):
                page = client.get(path).text
                self.assertIn('href="https://makerlab.example.org/"', page)
                self.assertIn('href="https://makerlab.example.org/imprint?a=1&amp;b=2"', page)
                self.assertIn('Datenschutz' if path == '/' else 'Privacy policy', page)
                self.assertNotIn('test-1@', page)
        finally:
            fresh.extensions['makerlab_engine'].dispose()
        self.post('/profile/language', {'ui_language': 'de'})
        page = self.client.get('/portal').text
        self.assertIn('>Impressum</a>', page)
        self.assertIn('>Datenschutz</a>', page)
        self.assertEqual(self.save(link_0_title='', link_0_url='', imprint_url='', privacy_url='').status_code, 302)
        self.assertIn('href="/help" data-footer-help', self.client.get('/portal').text)
        self.assertNotIn('https://makerlab.example.org/', self.client.get('/portal').text)

    def test_permissions_csrf_and_no_partial_save(self):
        for role in ('participant', 'staff', 'admin'):
            self.login(self.add_account(role))
            self.assertEqual(self.client.get('/admin/settings/webpage').status_code, 403)
            self.assertEqual(self.post('/admin/settings/webpage', self.legacy_form()).status_code, 403)
            self.assertEqual(self.post('/admin/settings/webpage/preview', dict(preview_document='imprint', imprint_markdown='Private draft')).status_code, 403)
            self.assertNotIn('>Webpage</a>', self.client.get('/portal').text)
        self.login()
        self.assertEqual(self.client.post('/admin/settings/webpage', data=URLS).status_code, 400)
        for value in ('javascript:alert(1)', '//evil.example.org', 'data:text/html,test',
                      'https://user:password@example.org', 'https://example.org\\@evil.org',
                      'https://example.org/\nnext', 'https://example.org:invalid/',
                      'https://', 'https://example.org/' + 'a'*2048):
            with self.subTest(value=value[:80]):
                self.assertEqual(self.save(link_0_title='MakerLab', link_0_url=value).status_code, 400)
                with Session(self.engine) as db:
                    self.assertIsNone(db.scalar(select(SystemSetting).where(SystemSetting.key == KEY)))
        self.assertEqual(self.post('/admin/settings/webpage', self.legacy_form()).status_code, 302)

    def test_audit_failure_rolls_back_settings(self):
        self.login()
        self.post('/admin/settings/webpage', self.legacy_form())
        with Session(self.engine) as db:
            previous = db.scalar(select(SystemSetting.value_json).where(SystemSetting.key == KEY))
        with patch('makerlab_pass.webpage.audit', side_effect=OperationalError('synthetic', {}, Exception())):
            self.assertEqual(self.save(link_0_url='https://changed.example.org', imprint_markdown='# Changed legal text').status_code, 503)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(SystemSetting.value_json).where(SystemSetting.key == KEY)), previous)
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

    def test_legacy_read_is_lossless_and_markdown_takes_priority_over_external_links(self):
        with Session(self.engine) as db:
            db.add(SystemSetting(key=KEY, value_json=json.dumps(URLS)))
            db.commit()
        public = self.app.test_client()
        page = public.get('/').text
        self.assertIn('href="https://makerlab.example.org/"', page)
        self.assertIn('href="https://makerlab.example.org/imprint?a=1&amp;b=2"', page)
        self.login()
        page = self.client.get('/admin/settings/webpage').text
        self.assertIn('name="link_0_title"', page)
        self.assertIn('value="MakerLab homepage"', page)
        with Session(self.engine) as db:
            self.assertEqual(json.loads(db.scalar(select(SystemSetting.value_json).where(SystemSetting.key == KEY))), URLS)
        self.assertEqual(self.save(imprint_markdown='# Internal legal text').status_code, 302)
        page = public.get('/').text
        self.assertIn('href="/impressum"', page)
        self.assertNotIn('href="https://makerlab.example.org/imprint?', page)
        self.assertIn('href="https://makerlab.example.org/privacy"', page)
        self.save(imprint_markdown='')
        self.assertEqual(public.get('/impressum').status_code, 404)
        self.assertIn('href="https://makerlab.example.org/imprint?', public.get('/').text)

    def test_five_custom_titles_targets_and_legal_links_persist_without_translating_custom_text(self):
        self.login()
        values = {}
        for i in range(LINK_COUNT):
            values.update({f'link_{i}_title':('Overview' if i == 0 else f'Custom link {i+1}'),
                f'link_{i}_url':f'https://makerlab.example.org/page-{i}',
                f'link_{i}_opening':('same', 'tab', 'window')[i % 3]})
        self.assertEqual(self.save(**values, imprint_markdown='# Legal text', privacy_markdown='# Privacy text').status_code, 302)
        self.post('/profile/language', {'ui_language':'de'})
        page = self.client.get('/portal').text
        footer = page[page.index('<footer>'):]
        self.assertIn('>Overview</a>', footer)
        self.assertNotIn('>Übersicht</a>', footer)
        parser = Tags(); parser.feed(footer)
        anchors = [attrs for tag, attrs in parser.tags if tag == 'a']
        self.assertEqual(len(anchors), LINK_COUNT+3)
        self.assertNotIn('target', anchors[0])
        self.assertEqual(anchors[1]['target'], '_blank')
        self.assertEqual(anchors[1]['rel'], 'noopener noreferrer')
        self.assertNotIn('data-open-window', anchors[1])
        self.assertIn('data-open-window', anchors[2])
        fresh = create_app(self.config_file)
        try:
            self.assertIn('Custom link 5', fresh.test_client().get('/login').text)
        finally:
            fresh.extensions['makerlab_engine'].dispose()

    def test_public_markdown_pages_and_required_password_change_access(self):
        self.login()
        source = '# Contact\n\n**MakerLab** and *team*\n\n- One\n- Two\n\n[Mail](mailto:lab@example.org)\n\nA | B\n---|---\n1|2\n\n```text\n<example>\n```'
        self.save(imprint_markdown=source, privacy_markdown='## Privacy\n\nPersonal data information.')
        public = self.app.test_client()
        for path in ('/impressum', '/datenschutz'):
            self.assertEqual(public.get(path).status_code, 200)
        page = public.get('/impressum').text
        self.assertIn('<h2>Contact</h2>', page)
        self.assertIn('<strong>MakerLab</strong>', page)
        self.assertIn('<em>team</em>', page)
        self.assertIn('<li>One</li>', page)
        self.assertIn('<table>', page)
        self.assertIn('&lt;example&gt;', page)
        self.assertIn('href="mailto:lab@example.org"', page)
        target = self.add_account()
        with Session(self.engine) as db:
            from makerlab_pass.models import UserAccount
            db.get(UserAccount, target).must_change_password = True
            db.commit()
        self.login(target)
        self.assertEqual(self.client.get('/profile').status_code, 302)
        self.assertEqual(self.client.get('/impressum').status_code, 200)
        self.assertEqual(self.client.get('/datenschutz').status_code, 200)
        terminal = create_app(self.config_file, terminal=True)
        try:
            paths = {rule.rule for rule in terminal.url_map.iter_rules()}
            self.assertNotIn('/impressum', paths)
            self.assertNotIn('/datenschutz', paths)
        finally:
            terminal.extensions['makerlab_engine'].dispose()

    def test_markdown_does_not_execute_html_templates_or_unsafe_links(self):
        source = '''<script>alert(1)</script><img src=x onerror=alert(1)>

[a](javascript:alert(1)) [b](JaVaScRiPt:alert(2)) [c](vbscript:msgbox(1))
[d](data:text/html,test) [e](file:///tmp/test) [f](//evil.example.org)
[g](java&#x73;cript:alert(1)) [h](https://user:password@example.org)

![Private picture](https://tracker.example.org/pixel.png)

{{ 7 * 7 }}

[Safe](https://makerlab.example.org/?a=1&b=2) [Phone](tel:+4912345) [Part](#part)
'''
        result = str(render_markdown(source))
        parser = Tags(); parser.feed(result)
        self.assertFalse(any(tag in ('script','img','iframe','style','svg') for tag, _ in parser.tags))
        anchors = [attrs for tag, attrs in parser.tags if tag == 'a']
        self.assertEqual(len(anchors), 3)
        self.assertEqual(anchors[0]['href'], 'https://makerlab.example.org/?a=1&b=2')
        self.assertEqual(anchors[1]['href'], 'tel:+4912345')
        self.assertEqual(anchors[2]['href'], '#part')
        self.login()
        self.save(imprint_markdown=source)
        page = self.app.test_client().get('/impressum').text
        self.assertIn('&lt;script&gt;', page)
        self.assertIn('{{ 7 * 7 }}', page)
        self.assertIn('Private picture', page)

    def test_preview_is_private_and_never_saves_or_publishes(self):
        self.login()
        values = self.form(imprint_markdown='# Unsaved draft\n\n**Preview only**', preview_document='imprint')
        response = self.post('/admin/settings/webpage/preview', values)
        self.assertEqual(response.status_code, 200)
        self.assertIn('<strong>Preview only</strong>', response.text)
        self.assertIn('These changes have not been saved.', response.text)
        self.assertEqual(self.app.test_client().get('/impressum').status_code, 404)
        self.assertEqual(self.client.post('/admin/settings/webpage/preview', data=values).status_code, 400)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(SystemSetting).where(SystemSetting.key == KEY)))
            self.assertFalse(db.scalar(select(AuditEvent).where(AuditEvent.action == 'webpage_links.changed')))
        self.assertEqual(self.post('/admin/settings/webpage/preview', {**values,'preview_document':'unknown'}).status_code, 400)

    def test_pairing_modes_lengths_and_control_characters_fail_without_partial_changes(self):
        self.login()
        for changes in (dict(link_0_title='Missing URL'), dict(link_0_url='https://example.org'),
                dict(link_0_title='x'*121,link_0_url='https://example.org'),
                dict(link_0_title='Bad\nname',link_0_url='https://example.org'),
                dict(link_0_opening='evil-window'), dict(imprint_markdown='x'*(MAX_MARKDOWN+1)),
                dict(privacy_markdown='bad\x00text')):
            self.assertEqual(self.save(**changes).status_code, 400)
            with Session(self.engine) as db:
                self.assertIsNone(db.scalar(select(SystemSetting).where(SystemSetting.key == KEY)))
        self.assertEqual(self.save(link_0_title='<script>title</script>',link_0_url='https://example.org').status_code, 302)
        page = self.client.get('/portal').text
        self.assertIn('&lt;script&gt;title&lt;/script&gt;', page)

    def test_revision_conflict_preserves_saved_documents_and_rejects_old_forms(self):
        self.login()
        stale = self.form(imprint_markdown='# Old draft')
        self.assertEqual(self.save(imprint_markdown='# Current publication').status_code, 302)
        response = self.post('/admin/settings/webpage', stale)
        self.assertEqual(response.status_code, 409)
        self.assertIn('Current publication', response.text)
        self.assertNotIn('Old draft', self.app.test_client().get('/impressum').text)
        self.assertEqual(self.post('/admin/settings/webpage', URLS).status_code, 400)
        self.assertEqual(self.save(revision='invalid').status_code, 400)
        with Session(self.engine) as db:
            events = db.scalars(select(AuditEvent).where(AuditEvent.action == 'webpage_links.changed')).all()
            self.assertEqual(len(events), 1)
            self.assertNotIn('Current publication', events[0].changes_json)

    def test_unicode_markdown_limits_and_unpublishing_are_independent(self):
        self.login()
        source = '測' * MAX_MARKDOWN
        self.assertEqual(self.save(imprint_markdown=source, privacy_markdown=source).status_code, 302)
        self.assertEqual(self.app.test_client().get('/impressum').status_code, 200)
        self.assertEqual(self.save(imprint_markdown='', privacy_markdown='Retained privacy page').status_code, 302)
        self.assertEqual(self.app.test_client().get('/impressum').status_code, 404)
        self.assertIn('Retained privacy page', self.app.test_client().get('/datenschutz').text)
        oversized = self.form(imprint_markdown='x'*(1600*1024))
        response = self.post('/admin/settings/webpage', oversized)
        self.assertEqual(response.status_code, 413)
        self.assertIn('Webpage settings are too large.', response.text)
        self.assertIn('Retained privacy page', self.app.test_client().get('/datenschutz').text)


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

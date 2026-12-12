"""Persistent interface preference, migration, isolation and explicit UI boundaries."""
import json
import re
import unittest
from unittest.mock import patch

from alembic import command
from jinja2 import nodes
from sqlalchemy import MetaData, Table, select, text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

import test_chat as fixtures
from makerlab_pass import create_app
from makerlab_pass.database import check_database, make_engine, migrate, migration_config
from makerlab_pass.i18n import CLIENT_MESSAGES, GERMAN
from makerlab_pass.models import AuditEvent, UserAccount
from makerlab_pass.permissions import PERMISSIONS, ROLE_LABELS


class InterfaceLanguageTest(unittest.TestCase):
    setUp = fixtures.ChatTest.setUp
    add_account = fixtures.ChatTest.add_account
    login = fixtures.ChatTest.login
    post = fixtures.ChatTest.post
    conversation = fixtures.ChatTest.conversation

    def choose(self, value, **extra):
        return self.post('/profile/language', {'ui_language': value, **extra})

    def test_existing_default_and_request_headers_do_not_override_account(self):
        self.login()
        page = self.client.get('/profile?lang=de', headers={'Accept-Language': 'de'})
        self.assertIn('<html lang="en">', page.text)
        self.assertIn('Save language', page.text)
        self.assertEqual(page.headers['Content-Language'], 'en')
        self.assertEqual(self.choose('de').status_code, 302)
        page = self.client.get('/profile?lang=en', headers={'Accept-Language': 'en'})
        self.assertIn('<html lang="de">', page.text)
        self.assertIn('Oberflächensprache gespeichert.', page.text)
        self.assertIn('Sprache speichern', page.text)
        self.assertNotIn('Angemeldet als', page.text)
        self.assertIn('class="profile-link"', page.text)
        self.assertEqual(page.headers['Content-Language'], 'de')
        with Session(self.engine) as db:
            self.assertEqual(db.get(UserAccount, self.admin_id).ui_language, 'de')
            event = db.scalar(select(AuditEvent).where(AuditEvent.action == 'account.language_changed'))
            self.assertEqual(json.loads(event.changes_json), {'previous':'en', 'language':'de'})

    def test_preference_survives_logout_new_app_and_other_authenticated_sessions(self):
        self.login()
        other = self.app.test_client()
        self.login(client=other)
        self.choose('de')
        self.assertIn('<html lang="de">', other.get('/portal').text)
        self.post('/logout')
        self.assertIn('<html lang="en">', self.client.get('/login').text)
        app = create_app(self.config_file)
        try:
            fresh = app.test_client()
            self.login(client=fresh)
            self.assertIn('<html lang="de">', fresh.get('/portal').text)
        finally:
            app.extensions['makerlab_engine'].dispose()

    def test_own_preference_isolated_from_target_accounts_and_profile_edits(self):
        target = self.add_account()
        self.login()
        self.choose('de', account_id=str(target))
        self.assertIn('<html lang="de">', self.client.get(f'/admin/accounts/{target}').text)
        values = dict(first_name='Overview', last_name='Sign out', person_group='student',
                      organization_unit_id=str(self.unit_id), study_program_id=str(self.program_id))
        self.assertEqual(self.post('/profile', values).status_code, 302)
        page = self.client.get('/profile').text
        self.assertIn('Overview Sign out', page)
        self.assertIn('<html lang="de">', page)
        with Session(self.engine) as db:
            self.assertEqual(db.get(UserAccount, target).ui_language, 'en')
        self.login(target)
        self.assertIn('<html lang="en">', self.client.get('/portal').text)

    def test_unsupported_missing_and_forged_requests_do_not_mutate_preference(self):
        self.login()
        for value in ('fr', '', 'DE', '../../de', '<script>'):
            self.assertEqual(self.choose(value).status_code, 400)
        self.assertEqual(self.client.post('/profile/language', data={'ui_language':'de'}).status_code, 400)
        self.assertEqual(self.client.get('/profile/language').status_code, 405)
        with Session(self.engine) as db:
            self.assertEqual(db.get(UserAccount, self.admin_id).ui_language, 'en')
            self.assertFalse(db.scalar(select(AuditEvent).where(AuditEvent.action == 'account.language_changed')))
        anonymous = self.app.test_client()
        self.assertEqual(self.post('/profile/language', {'ui_language':'de'}, client=anonymous).status_code, 302)
        pending = self.add_account(status='pending')
        self.login(pending)
        self.assertEqual(self.choose('de').status_code, 302)
        with Session(self.engine) as db:
            self.assertEqual(db.get(UserAccount, pending).ui_language, 'en')

    def test_switch_back_to_english_and_localized_validation(self):
        self.login()
        self.choose('de')
        self.assertIn('Wähle eine unterstützte Oberflächensprache.', self.choose('invalid').text)
        self.choose('en')
        page = self.client.get('/profile')
        self.assertIn('<html lang="en">', page.text)
        self.assertIn('Interface language saved.', page.text)
        with Session(self.engine) as db:
            self.assertEqual(db.get(UserAccount, self.admin_id).ui_language, 'en')

    def test_failed_audit_rolls_back_language_and_profile(self):
        self.login()
        with patch('makerlab_pass.accounts.audit', side_effect=OperationalError('synthetic', {}, Exception())):
            response = self.choose('de')
        self.assertEqual(response.status_code, 503)
        with Session(self.engine) as db:
            self.assertEqual(db.get(UserAccount, self.admin_id).ui_language, 'en')

    def test_german_chat_and_learning_labels_do_not_translate_private_content(self):
        conversation = self.conversation(body='Sign out <script>private</script>')
        self.choose('de')
        page = self.client.get(f'/messages/{conversation}').text
        self.assertIn('Chat mit dem MakerLab', page)
        self.assertIn('Nachricht schreiben', page)
        self.assertIn('Sign out &lt;script&gt;private&lt;/script&gt;', page)
        for route, label in (('/training','Meine Einweisungen'),('/certificates','Deine Zertifikate'),
                             ('/attendance','Deine Anwesenheit'),('/expiry','Deine ablaufenden Nachweise')):
            response = self.client.get(route)
            self.assertEqual(response.status_code, 200, route)
            self.assertIn(label, response.text)
        self.login()
        self.choose('de')
        for route in ('/admin','/admin/settings','/admin/settings/permissions','/admin/training','/messages'):
            response = self.client.get(route)
            self.assertEqual(response.status_code, 200, route)
            self.assertIn('<html lang="de">', response.text)

    def test_upgrade_0010_preserves_accounts_sessions_chat_and_defaults_to_english(self):
        self.conversation(body='Migration content stays unchanged')
        tables = ('people','sessions','conversations','chat_messages','chat_message_receipts','audit_events')
        original = self.engine
        legacy_dir = self.directory / 'legacy-language'
        legacy_dir.mkdir()
        self.engine = make_engine({'data_dir':legacy_dir})
        self.addCleanup(self.engine.dispose)
        with self.engine.begin() as conn, original.connect() as source:
            config = migration_config()
            config.attributes['connection'] = conn
            command.upgrade(config, '0010')
            for name in ('study_programs','people','user_accounts','sessions','conversations','conversation_members','chat_messages','chat_message_receipts','audit_events'):
                rows = [dict(row) for row in source.execute(text(f'SELECT * FROM {name}')).mappings()]
                if name == 'user_accounts':
                    for row in rows:
                        row.pop('ui_language'); row.pop('chat_revision')
                if name == 'chat_messages':
                    for row in rows:
                        row.pop('individual_team_reads')
                if rows:
                    conn.execute(Table(name, MetaData(), autoload_with=conn).insert(), rows)
            before = {name: conn.execute(text(f'SELECT * FROM {name} ORDER BY 1')).all() for name in tables}
            accounts = conn.execute(text('SELECT * FROM user_accounts ORDER BY id')).all()
        migrate(self.engine)
        migrate(self.engine)
        self.assertEqual(check_database(self.engine), '0024')
        with self.engine.connect() as conn:
            for name in tables:
                after = conn.execute(text(f'SELECT * FROM {name} ORDER BY 1')).all()
                if name == 'training_versions':
                    self.assertTrue(all(not row[-1] for row in after))
                    after = [tuple(row[:-1]) for row in after]
                if name == 'chat_messages':
                    after = [tuple(row[:-1]) for row in after]
                self.assertEqual(after, before[name])
            after = conn.execute(text('SELECT * FROM user_accounts ORDER BY id')).all()
            self.assertEqual([tuple(row[:-2]) for row in after], [tuple(row) for row in accounts])
            self.assertTrue(all(tuple(row[-2:]) == ('en', 0) for row in after))
            self.assertFalse(conn.execute(text('PRAGMA foreign_key_check')).first())
        with self.engine.begin() as conn:
            with self.assertRaises(IntegrityError):
                conn.execute(text("UPDATE user_accounts SET ui_language='fr' WHERE id=:id"), {'id':self.admin_id})

    def test_translation_catalogue_covers_templates_permissions_and_client_ids(self):
        for filename in self.app.jinja_env.list_templates():
            if filename.startswith('terminal/'):
                continue
            source = self.app.jinja_env.loader.get_source(self.app.jinja_env, filename)[0]
            tree = self.app.jinja_env.parse(source)
            for call in tree.find_all(nodes.Call):
                if isinstance(call.node, nodes.Name) and call.node.name == '_' and call.args and isinstance(call.args[0],nodes.Const):
                    key = call.args[0].value.strip()
                    self.assertTrue(key in GERMAN or key.endswith('.') and key[:-1] in GERMAN, (filename,key))
        for key in (*CLIENT_MESSAGES, *ROLE_LABELS.values(), *(p.label for p in PERMISSIONS)):
            self.assertIn(key, GERMAN)
        for key, value in GERMAN.items():
            self.assertEqual(set(re.findall(r'%\(\w+\)s', key)), set(re.findall(r'%\(\w+\)s', value)), key)


if __name__ == '__main__':
    unittest.main()

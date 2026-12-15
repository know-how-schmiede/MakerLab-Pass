"""English-first help, account-local persistence and safe first-login integration."""
import unittest
from unittest.mock import patch

from alembic import command
from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

import test_accounts as fixtures
from makerlab_pass import create_app
from makerlab_pass.database import check_database, migrate, migration_config
from makerlab_pass.models import AccountAvatar, AccountHelpState, AuditEvent, PostalAddress, UserAccount


class HelpTest(unittest.TestCase):
    setUp = fixtures.AccountsTest.setUp
    add_account = fixtures.AccountsTest.add_account
    login = fixtures.AccountsTest.login
    post = fixtures.AccountsTest.post

    def test_first_portal_visit_shows_tips_until_explicit_dismissal_and_persists(self):
        self.assertEqual(self.login().location, '/portal')
        for _ in range(2):
            page = self.client.get('/portal')
            self.assertIn('data-first-steps', page.text)
            self.assertIn('Your next steps', page.text)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(AccountHelpState,self.admin_id))
        self.assertEqual(self.post('/help/first-steps/dismiss').location, '/portal')
        self.assertNotIn('data-first-steps', self.client.get('/portal').text)
        self.post('/logout')
        fresh = create_app(self.config_file)
        try:
            client = fresh.test_client()
            self.login(client=client)
            self.assertNotIn('data-first-steps', client.get('/portal').text)
            self.assertIn('Your next steps', client.get('/help').text)
        finally:
            fresh.extensions['makerlab_engine'].dispose()

    def test_dismissal_is_account_local_cross_session_and_idempotent(self):
        other = self.add_account()
        self.login()
        second = self.app.test_client(); self.login(client=second)
        self.post('/help/first-steps/dismiss', {'account_id':str(other)})
        self.assertNotIn('data-first-steps', second.get('/portal').text)
        self.post('/help/first-steps/dismiss')
        with Session(self.engine) as db:
            self.assertIsNotNone(db.get(AccountHelpState,self.admin_id).dismissed_at)
            self.assertIsNone(db.get(AccountHelpState,other))
            events = db.scalars(select(AuditEvent).where(AuditEvent.action == 'account.first_steps_dismissed')).all()
            self.assertEqual(len(events),1)
            self.assertEqual(events[0].target_account_id,self.admin_id)
            self.assertIsNone(events[0].changes_json)
        self.login(other)
        self.assertIn('data-first-steps', self.client.get('/portal').text)

    def test_csrf_anonymous_and_audit_failure_cannot_hide_tips(self):
        self.assertEqual(self.post('/help/first-steps/dismiss').status_code,302)
        self.login()
        self.assertEqual(self.client.post('/help/first-steps/dismiss').status_code,400)
        self.assertEqual(self.client.get('/help/first-steps/dismiss').status_code,405)
        with patch('makerlab_pass.help_routes.audit',side_effect=OperationalError('synthetic',{},Exception())):
            self.assertEqual(self.post('/help/first-steps/dismiss').status_code,503)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(AccountHelpState,self.admin_id))
        self.assertIn('data-first-steps', self.client.get('/portal').text)

    def test_public_help_keeps_english_and_german_landing_links_to_help(self):
        for path in ('/','/login','/register','/help','/help/profile','/help/training','/help/messages'):
            page = self.client.get(path,headers={'Accept-Language':'de'})
            self.assertIn('href="/help" data-footer-help',page.text)
            self.assertIn('<html lang="de">' if path == '/' else '<html lang="en">',page.text)
            self.assertNotIn('test-1@hs-pforzheim.de',page.text)
        self.assertIn('The essentials for your next steps.',self.client.get('/help').text)
        self.assertNotIn('href="/profile"',self.client.get('/help').text)
        for path in ('/help/unknown','/help/../private','/help/profile/extra'):
            self.assertEqual(self.client.get(path).status_code,404)
        terminal = create_app(self.config_file,terminal=True)
        try:
            self.assertFalse(any(rule.rule.startswith('/help') for rule in terminal.url_map.iter_rules()))
        finally:
            terminal.extensions['makerlab_engine'].dispose()

    def test_help_language_follows_persistent_profile_choice_without_leaking_to_other_users(self):
        self.login()
        self.post('/profile/language',{'ui_language':'de'})
        for path, phrase in (('/portal','Deine nächsten Schritte'),('/help','Das Wichtigste'),
                ('/help/profile','Profil und Sprache'),('/help/training','Einweisungen lesen und abschließen'),
                ('/help/messages','Das MakerLab-Team kontaktieren')):
            page = self.client.get(path)
            self.assertIn('<html lang="de">',page.text)
            self.assertIn(phrase,page.text)
        public = self.app.test_client()
        self.assertIn('<html lang="en">',public.get('/help').text)
        self.assertIn('id="interface-language"',self.client.get('/profile').text)
        self.assertIn('id="training-records"',self.client.get('/training').text)
        self.post('/help/first-steps/dismiss')
        self.post('/profile/language',{'ui_language':'en'})
        self.assertNotIn('data-first-steps',self.client.get('/portal').text)
        self.assertIn('Reading and completing instructions',self.client.get('/help/training').text)

    def test_pending_and_initial_password_accounts_can_read_help_without_bypassing_setup(self):
        pending = self.add_account(status='pending')
        self.login(pending)
        self.assertIn('data-first-steps',self.client.get('/portal').text)
        self.assertIn('team approval',self.client.get('/help').text)
        self.assertNotIn('href="/profile"',self.client.get('/help').text)
        self.assertEqual(self.post('/help/first-steps/dismiss').status_code,302)
        forced = self.add_account()
        with Session(self.engine) as db:
            db.get(UserAccount,forced).must_change_password = True
            db.commit()
        self.assertEqual(self.login(forced).location,'/password/first')
        for path in ('/help','/help/profile','/help/training','/help/messages'):
            self.assertEqual(self.client.get(path).status_code,200)
        self.assertIn('Set your personal password',self.client.get('/help').text)
        self.assertEqual(self.client.get('/portal').location,'/password/first')
        self.assertEqual(self.post('/help/first-steps/dismiss').location,'/password/first')
        with Session(self.engine) as db:
            self.assertIsNone(db.get(AccountHelpState,forced))
        self.assertEqual(self.post('/password/first',dict(current_password=fixtures.PASSWORD,
            password='personal-synthetic-password-456',password_confirmation='personal-synthetic-password-456')).status_code,302)
        self.assertEqual(self.post('/login',dict(email=f'test-{forced}@hs-pforzheim.de',password='personal-synthetic-password-456')).location,'/portal')
        self.assertIn('data-first-steps',self.client.get('/portal').text)

    def test_login_next_destinations_and_core_account_state_remain_unchanged(self):
        self.assertEqual(self.login(next_path='?next=%2Ftraining').location,'/training')
        with Session(self.engine) as db:
            account = db.get(UserAccount,self.admin_id)
            before = (account.role,account.status,account.password_hash,account.ui_language,
                      account.email_verified_at,account.chat_revision,account.must_change_password)
        self.post('/help/first-steps/dismiss')
        self.client.get('/help/training')
        with Session(self.engine) as db:
            account = db.get(UserAccount,self.admin_id)
            self.assertEqual((account.role,account.status,account.password_hash,account.ui_language,
                account.email_verified_at,account.chat_revision,account.must_change_password),before)

    def test_account_removal_cascades_help_preference(self):
        target = self.add_account()
        self.login(target); self.post('/help/first-steps/dismiss')
        self.login()
        self.assertEqual(self.post(f'/admin/accounts/{target}',{'action':'delete','confirm':'DELETE'}).status_code,302)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(AccountHelpState,target))

    def test_0013_upgrade_preserves_existing_data_and_starts_without_dismissals(self):
        directory = self.directory/'legacy-help'; directory.mkdir()
        engine = fixtures.UpgradeTest.populated_0003(self,directory)
        self.addCleanup(engine.dispose)
        with engine.connect() as conn:
            raw = conn.connection.driver_connection; raw.execute('PRAGMA foreign_keys=OFF')
            with conn.begin():
                config = migration_config(); config.attributes['connection'] = conn
                command.upgrade(config,'0013')
            raw.execute('PRAGMA foreign_keys=ON')
        with Session(engine) as db:
            owner = db.scalar(select(UserAccount))
            db.add(AccountAvatar(account_id=owner.id,content_hash='d'*64,data=b'synthetic-private-image'))
            db.add(PostalAddress(person_id=owner.person_id,street_address='Synthetic Street 12',city='Example City'))
            db.commit()
        with engine.connect() as conn:
            names = [row[0] for row in conn.exec_driver_sql("SELECT name FROM sqlite_master WHERE type='table' AND name NOT IN ('alembic_version','sqlite_sequence')")]
            before = {name:conn.exec_driver_sql(f'SELECT * FROM "{name}" ORDER BY 1').all() for name in names}
        migrate(engine); migrate(engine)
        self.assertEqual(check_database(engine),'0026')
        with engine.connect() as conn:
            for name in names:
                after = conn.exec_driver_sql(f'SELECT * FROM "{name}" ORDER BY 1').all()
                if name == 'training_versions':
                    self.assertTrue(all(not row[-1] for row in after))
                    after = [tuple(row[:-1]) for row in after]
                if name in {'training_versions', 'trainings', 'chat_messages'}:
                    self.assertTrue(all(row[-1] in (0, 1) if name == 'chat_messages' else row[-1] == '' for row in after))
                    after = [tuple(row[:-1]) for row in after]
                self.assertEqual(after, before[name])
            self.assertEqual(conn.exec_driver_sql('SELECT count(*) FROM account_help_state').scalar(),0)
            self.assertFalse(conn.exec_driver_sql('PRAGMA foreign_key_check').first())

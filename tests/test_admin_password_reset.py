"""Admin recovery without mail: scope, reauthentication, revocation and first change."""
import html
import json
import re
import time
import unittest
from unittest.mock import patch

from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from werkzeug.security import check_password_hash, generate_password_hash

import test_accounts as fixtures
from makerlab_pass.accounts import bearer, digest
from makerlab_pass.models import AccountMail, AccountSession, AccountToken, AuditEvent, Person, UserAccount, utc_now
from makerlab_pass.notifications import write_setting
from makerlab_pass.permissions import POLICY_KEY, default_policy
from makerlab_pass.station_models import Station, StationCertificate, NfcTag, TerminalSession

INITIAL = 'new-initial-password-123'
PERSONAL = 'user-chosen-password-456'


class AdminPasswordResetTest(unittest.TestCase):
    setUp = fixtures.AccountsTest.setUp
    add_account = fixtures.AccountsTest.add_account
    login = fixtures.AccountsTest.login
    post = fixtures.AccountsTest.post

    def reset_form(self, target, client=None, **overrides):
        response = (client or self.client).get(f'/admin/accounts/{target}')
        self.assertEqual(response.status_code, 200)
        ticket = re.search(r'name="reset_ticket" value="([^"]+)"', response.text).group(1)
        return {'action':'password_reset','reset_ticket':html.unescape(ticket),
                'admin_password':fixtures.PASSWORD,'initial_password':INITIAL,
                'initial_password_confirmation':INITIAL, **overrides}

    def reset(self, target, values=None, client=None):
        return self.post(f'/admin/accounts/{target}', values if values is not None else self.reset_form(target,client), client)

    def add_terminal_session(self, target):
        timestamp = int(time.time())
        with Session(self.engine) as db:
            station = Station(code='reset-test',name='Synthetic reset station')
            db.add(station);db.flush()
            certificate = StationCertificate(station_id=station.id,fingerprint_sha256='a'*64,
                valid_from=timestamp-60,valid_until=timestamp+3600)
            tag = NfcTag(person_id=db.get(UserAccount,target).person_id,uid_digest='b'*64,label='Synthetic card')
            db.add_all([certificate,tag]);db.flush()
            db.add(TerminalSession(account_id=target,station_id=station.id,certificate_id=certificate.id,
                tag_id=tag.id,scan_nonce='synthetic-scan',session_digest='c'*64,
                created_at=timestamp,last_seen_at=timestamp,expires_at=timestamp+3600))
            db.commit()

    def add_tokens(self, target):
        links = []
        with Session(self.engine) as db:
            for index,purpose in enumerate(('verify','reset','email_change')):
                nonce = f'synthetic-reset-test-{index}'
                value = bearer(self.config,nonce)
                row = AccountToken(account_id=target,purpose=purpose,nonce=nonce,
                    token_digest=digest(value),expires_at=int(time.time())+3600,
                    pending_email='next@example.invalid' if purpose=='email_change' else None)
                db.add(row);db.flush();db.add(AccountMail(token_id=row.id))
                links.append('/account/token/'+value)
            db.commit()
        return links

    def test_reset_without_mail_revokes_all_access_and_preserves_account_state(self):
        target = self.add_account('staff',verified=False)
        with Session(self.engine) as db:
            account = db.get(UserAccount,target)
            account.admin_provisioned_at = utc_now();account.ui_language='de'
            db.commit()
            preserved = (account.role,account.status,account.email_verified_at,account.admin_provisioned_at,
                         account.ui_language,account.chat_revision,account.person_id)
        user = self.app.test_client();self.login(target,client=user)
        self.add_terminal_session(target)
        old_links = self.add_tokens(target)
        self.app.config['MAKERLAB_CONFIG']['account_mail']['transport']='disabled'
        self.login()
        self.assertEqual(self.reset(target).status_code,302)
        with Session(self.engine) as db:
            account=db.get(UserAccount,target)
            self.assertTrue(account.must_change_password)
            self.assertTrue(check_password_hash(account.password_hash,INITIAL))
            self.assertFalse(check_password_hash(account.password_hash,fixtures.PASSWORD))
            self.assertEqual((account.role,account.status,account.email_verified_at,account.admin_provisioned_at,
                             account.ui_language,account.chat_revision,account.person_id),preserved)
            self.assertFalse(db.scalar(select(AccountSession).where(AccountSession.account_id==target)))
            self.assertFalse(db.scalar(select(TerminalSession).where(TerminalSession.account_id==target)))
            self.assertTrue(all(row.revoked_at for row in db.scalars(select(AccountToken))))
            self.assertEqual(db.scalar(select(func.count()).select_from(AccountMail)),3)
            self.assertIsNotNone(db.scalar(select(AccountSession).where(AccountSession.account_id==self.admin_id)))
        self.assertEqual(user.get('/profile').status_code,302)
        for link in old_links:self.assertEqual(self.client.get(link).status_code,400)
        self.assertEqual(self.client.get('/portal').status_code,200)

    def test_temporary_login_forces_personal_change_and_invalidates_temporary_password(self):
        target=self.add_account();self.login();self.reset(target)
        user=self.app.test_client()
        address=f'test-{target}@hs-pforzheim.de'
        self.assertEqual(self.post('/login',{'email':address,'password':fixtures.PASSWORD},user).status_code,400)
        self.assertEqual(self.post('/login',{'email':address,'password':INITIAL},user).location,'/password/first')
        for route in ('/portal','/profile','/messages','/training'):
            self.assertEqual(user.get(route).location,'/password/first')
        self.assertEqual(self.post('/password/first',{'current_password':INITIAL,'password':INITIAL,
            'password_confirmation':INITIAL},user).status_code,400)
        self.assertEqual(self.post('/password/first',{'current_password':INITIAL,'password':PERSONAL,
            'password_confirmation':PERSONAL},user).location,'/login')
        self.assertEqual(self.post('/login',{'email':address,'password':INITIAL},user).status_code,400)
        self.assertEqual(self.post('/login',{'email':address,'password':PERSONAL},user).location,'/portal')
        self.assertEqual(user.get('/profile').status_code,200)

    def test_admin_reauthentication_validation_and_secret_redaction(self):
        target=self.add_account();self.login()
        original=self.reset_form(target)
        with Session(self.engine) as db:old_hash=db.get(UserAccount,target).password_hash
        for changes in ({'admin_password':'wrong-admin-secret'},
                        {'initial_password_confirmation':'mismatched-secret'},
                        {'initial_password':'short','initial_password_confirmation':'short'},
                        {'initial_password':'x'*257,'initial_password_confirmation':'x'*257},
                        {'initial_password':fixtures.PASSWORD,'initial_password_confirmation':fixtures.PASSWORD}):
            response=self.reset(target,{**original,**changes})
            self.assertEqual(response.status_code,400)
            for secret in (INITIAL,'wrong-admin-secret','mismatched-secret',old_hash):self.assertNotIn(secret,response.text)
        with Session(self.engine) as db:
            self.assertEqual(db.get(UserAccount,target).password_hash,old_hash)
            self.assertFalse(db.get(UserAccount,target).must_change_password)
            self.assertFalse(db.scalar(select(AuditEvent).where(AuditEvent.action=='password.reset_by_admin')))
        self.assertEqual(self.reset(target,original).status_code,302)
        page=self.client.get(f'/admin/accounts/{target}').text
        for secret in (INITIAL,fixtures.PASSWORD,old_hash):self.assertNotIn(secret,page)
        with Session(self.engine) as db:
            events=' '.join(row.changes_json or '' for row in db.scalars(select(AuditEvent)))
            self.assertNotIn(INITIAL,events)
            event=db.scalar(select(AuditEvent).where(AuditEvent.action=='password.reset_by_admin'))
            self.assertEqual((event.actor_account_id,event.target_account_id),(self.admin_id,target))
            self.assertEqual(json.loads(event.changes_json),{'must_change_password':True})

    def test_admin_cannot_share_their_own_password_as_a_start_password(self):
        target=self.add_account()
        with Session(self.engine) as db:
            db.get(UserAccount,target).password_hash=generate_password_hash('different-target-secret');db.commit()
        self.login()
        response=self.reset(target,self.reset_form(target,initial_password=fixtures.PASSWORD,
            initial_password_confirmation=fixtures.PASSWORD))
        self.assertEqual(response.status_code,400)
        self.assertIn('Do not use your own admin password',response.text)

    def test_csrf_self_reset_and_protected_account_boundaries(self):
        target=self.add_account();self.login();values=self.reset_form(target)
        self.assertEqual(self.client.post(f'/admin/accounts/{target}',data=values).status_code,400)
        self.assertNotIn('data-admin-password-reset',self.client.get(f'/admin/accounts/{self.admin_id}').text)
        self.assertEqual(self.reset(self.admin_id,values).status_code,403)
        admin=self.add_account('admin');self.login(admin)
        self.assertIn('data-admin-password-reset',self.client.get(f'/admin/accounts/{target}').text)
        self.assertEqual(self.reset(self.admin_id,values).status_code,403)
        for role in ('staff','hiwi','participant'):
            actor=self.add_account(role);self.login(actor)
            self.assertEqual(self.reset(target,values).status_code,403)

    def test_saved_missing_or_revoked_permission_blocks_reset_in_existing_session(self):
        target=self.add_account();admin=self.add_account('admin');self.login(admin)
        values=self.reset_form(target)
        with Session(self.engine) as db:
            policy=default_policy()
            for role in policy:policy[role].pop('accounts.reset_password')
            write_setting(db,POLICY_KEY,{'revision':1,'roles':policy});db.commit()
        self.assertNotIn('data-admin-password-reset',self.client.get(f'/admin/accounts/{target}').text)
        self.assertEqual(self.reset(target,values).status_code,403)
        self.login()
        self.assertEqual(self.reset(target).status_code,302)

    def test_tickets_bind_session_target_and_password_and_retries_do_not_revoke_new_login(self):
        target=self.add_account();other_target=self.add_account();self.login()
        values=self.reset_form(target)
        self.assertEqual(self.reset(other_target,values).status_code,409)
        other=self.app.test_client();self.login(client=other)
        self.assertEqual(self.reset(target,values,other).status_code,409)
        self.assertEqual(self.reset(target,values).status_code,302)
        user=self.app.test_client()
        self.post('/login',{'email':f'test-{target}@hs-pforzheim.de','password':INITIAL},user)
        self.assertEqual(self.reset(target,values).status_code,409)
        with Session(self.engine) as db:
            self.assertIsNotNone(db.scalar(select(AccountSession).where(AccountSession.account_id==target)))
            self.assertEqual(db.scalar(select(func.count()).select_from(AuditEvent).where(
                AuditEvent.action=='password.reset_by_admin')),1)

    def test_reset_does_not_activate_unverified_pending_or_blocked_accounts(self):
        self.login()
        for status in ('pending','blocked'):
            target=self.add_account(status=status,verified=False)
            self.assertEqual(self.reset(target).status_code,302)
            with Session(self.engine) as db:
                account=db.get(UserAccount,target)
                self.assertEqual(account.status,status)
                self.assertIsNone(account.email_verified_at)
                self.assertIsNone(account.admin_provisioned_at)
                self.assertTrue(account.must_change_password)

    def test_audit_failure_rolls_back_password_sessions_and_tokens(self):
        target=self.add_account();user=self.app.test_client();self.login(target,client=user)
        links=self.add_tokens(target);self.add_terminal_session(target)
        self.login();values=self.reset_form(target)
        with Session(self.engine) as db:old_hash=db.get(UserAccount,target).password_hash
        with patch('makerlab_pass.accounts.audit',side_effect=OperationalError('synthetic',{},Exception())):
            self.assertEqual(self.reset(target,values).status_code,503)
        with Session(self.engine) as db:
            self.assertEqual(db.get(UserAccount,target).password_hash,old_hash)
            self.assertFalse(db.get(UserAccount,target).must_change_password)
            self.assertIsNotNone(db.scalar(select(AccountSession).where(AccountSession.account_id==target)))
            self.assertIsNotNone(db.scalar(select(TerminalSession).where(TerminalSession.account_id==target)))
            self.assertTrue(all(row.revoked_at is None for row in db.scalars(select(AccountToken))))
        self.assertEqual(user.get('/profile').status_code,200)
        for link in links:self.assertEqual(self.client.get(link).status_code,200)


if __name__ == '__main__':
    unittest.main()

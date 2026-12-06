"""Account-list shortcuts and shared conversation lifecycle boundaries."""
import unittest
import html
import json
import re
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from unittest.mock import patch

from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

import test_chat as fixtures
from makerlab_pass.chat import prepare_chat_notifications
from makerlab_pass.chat_models import Conversation, ConversationMember, ChatMessage, ChatReceipt, ChatNotificationJob, ChatIdSequence
from makerlab_pass.certificate_models import MailOutbox
from makerlab_pass.models import AuditEvent, UserAccount, utc_now
from makerlab_pass.notifications import write_setting
from makerlab_pass.permissions import POLICY_KEY, default_policy


class ChatManagementTest(unittest.TestCase):
    setUp = fixtures.ChatTest.setUp
    add_account = fixtures.ChatTest.add_account
    login = fixtures.ChatTest.login
    post = fixtures.ChatTest.post
    conversation = fixtures.ChatTest.conversation
    send = fixtures.ChatTest.send
    configure = fixtures.ChatTest.configure
    backdate = fixtures.ChatTest.backdate
    tickets = fixtures.ChatTest.tickets
    read = fixtures.ChatTest.read

    def confirmation(self, conversation, client=None):
        response = (client or self.client).get(f'/messages/{conversation}/delete')
        self.assertEqual(response.status_code, 200)
        with Session(self.engine) as db:
            owner = db.get(UserAccount, db.get(Conversation, conversation).participant_account_id)
            self.assertIn(owner.email_normalized, response.text)
        return {key:html.unescape(value) for key,value in re.findall(
            r'name="(history_revision|last_sequence)" value="([^"]*)"', response.text)}

    def erase(self, conversation, values=None, client=None):
        values = values if values is not None else self.confirmation(conversation, client)
        return self.post(f'/messages/{conversation}/delete', {**values,'confirm':'yes'}, client)

    def test_account_action_opens_existing_chat_and_prepares_new_chat_without_writes(self):
        target = self.add_account()
        self.login()
        link = f'/messages/new?recipient={target}'
        self.assertIn(f'href="{link}"', self.client.get('/admin').text)
        self.assertIn('Open chat', self.client.get('/admin').text)
        response = self.client.get(link)
        self.assertEqual(response.status_code, 200)
        self.assertIn(f'name="recipient" value="{target}"', response.text)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(Conversation)), 0)
        self.participant = target
        conversation = self.conversation()
        self.login()
        response = self.client.get(link)
        self.assertEqual(response.status_code, 302)
        self.assertIn(f'/messages/{conversation}', response.location)
        self.assertIn('team=1', response.location)

    def test_account_chat_action_and_route_share_scope_readiness_and_permission_checks(self):
        active = self.add_account()
        unavailable = [self.add_account(status='blocked'), self.add_account(status='pending'),
                       self.add_account(verified=False)]
        self.login()
        page = self.client.get('/admin').text
        self.assertIn(f'href="/messages/new?recipient={active}"', page)
        for target in [self.admin_id, *unavailable]:
            self.assertNotIn(f'href="/messages/new?recipient={target}"', page)
        staff = self.add_account('staff')
        protected = self.add_account('system_admin')
        self.login(staff)
        page = self.client.get('/admin').text
        self.assertIn(f'href="/messages/new?recipient={active}"', page)
        self.assertNotIn(f'href="/messages/new?recipient={protected}"', page)
        self.assertNotIn(f'name="recipient" value="{protected}"', self.client.get(f'/messages/new?recipient={protected}').text)
        with Session(self.engine) as db:
            policy = default_policy()
            policy['staff']['chat.start_participant'] = False
            write_setting(db, POLICY_KEY, {'revision':1, 'roles':policy})
            db.commit()
        self.assertNotIn('Open chat', self.client.get('/admin').text)
        self.assertEqual(self.client.get(f'/messages/new?recipient={active}').status_code, 403)

    def test_initial_password_gate_is_explained_and_clears_after_first_password_change(self):
        target = self.add_account(verified=False)
        with Session(self.engine) as db:
            account = db.get(UserAccount, target)
            account.admin_provisioned_at = utc_now()
            account.must_change_password = True
            db.commit()
        self.login()
        self.assertIn('initial password must be changed first', self.client.get('/admin').text)
        self.assertNotIn(f'href="/messages/new?recipient={target}"', self.client.get('/admin').text)
        self.post('/profile/language', {'ui_language':'de'})
        page = self.client.get('/admin').text
        self.assertIn('Startpasswort muss zuerst geändert werden.', page)
        self.assertIn('Eigenes Konto:', page)
        response = self.client.get(f'/messages/new?recipient={target}')
        self.assertNotIn(f'name="recipient" value="{target}"', response.text)
        user = self.app.test_client()
        self.login(target, client=user)
        new_password = 'new-synthetic-password-123'
        response = self.post('/password/first', {
            'current_password':'synthetic-password-123', 'password':new_password,
            'password_confirmation':new_password}, client=user)
        self.assertEqual(response.status_code, 302)
        with Session(self.engine) as db:
            self.assertFalse(db.get(UserAccount, target).must_change_password)
            self.assertIsNone(db.get(UserAccount, target).email_verified_at)
        self.assertIn(f'href="/messages/new?recipient={target}"', self.client.get('/admin').text)
        self.assertEqual(self.client.get(f'/messages/new?recipient={target}').status_code, 200)

    def test_owner_deletion_removes_both_sides_receipts_jobs_and_encrypted_outbox(self):
        conversation = self.conversation(body='Private content to erase')
        self.configure(enabled=True); self.backdate()
        self.assertEqual(prepare_chat_notifications(self.engine, self.config), 1)
        self.login(); self.send(conversation, body='Private team reply')
        self.login(self.participant)
        values = self.confirmation(conversation)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(ChatMessage)), 2)
            self.assertTrue(all(r.read_at is None for r in db.scalars(select(ChatReceipt))))
        self.assertEqual(self.erase(conversation, values).status_code, 302)
        with Session(self.engine) as db:
            for model in (Conversation,ConversationMember,ChatMessage,ChatReceipt,ChatNotificationJob,MailOutbox):
                self.assertEqual(db.scalar(select(func.count()).select_from(model)), 0, model.__name__)
            self.assertEqual(db.get(UserAccount, self.participant).chat_revision, 1)
            audit = db.scalar(select(AuditEvent).where(AuditEvent.action == 'chat.history_deleted'))
            self.assertEqual(json.loads(audit.changes_json)['message_count'], 2)
            self.assertNotIn('Private content', audit.changes_json)
        self.assertEqual(self.client.get('/messages/unread').json, {'unread':0,'unread_own':0,'unread_team':0})
        self.login()
        self.assertEqual(self.client.get('/messages/unread').json, {'unread':0,'unread_own':0,'unread_team':0})
        self.assertEqual(self.client.get(f'/messages/{conversation}').status_code, 403)

    def test_confirmation_csrf_cross_user_and_team_delete_permission_are_required(self):
        conversation = self.conversation()
        values = self.confirmation(conversation)
        self.assertEqual(self.post(f'/messages/{conversation}/delete', values).status_code, 400)
        self.assertEqual(self.client.post(f'/messages/{conversation}/delete', data={**values,'confirm':'yes'}).status_code, 400)
        other = self.add_account()
        self.login(other)
        self.assertEqual(self.client.get(f'/messages/{conversation}/delete').status_code, 403)
        self.assertEqual(self.erase(conversation, values).status_code, 403)
        staff = self.add_account('staff')
        self.login(staff)
        self.assertNotIn('Delete chat history', self.client.get(f'/messages/{conversation}').text)
        self.assertEqual(self.client.get(f'/messages/{conversation}/delete').status_code, 403)
        with Session(self.engine) as db:
            self.assertIsNotNone(db.get(Conversation, conversation))
        self.login(self.add_account('admin'))
        self.assertIn('Delete chat history', self.client.get(f'/messages/{conversation}').text)
        self.assertEqual(self.erase(conversation).status_code, 302)

    def test_revoked_or_missing_saved_team_permission_cannot_delete(self):
        conversation = self.conversation()
        admin = self.add_account('admin')
        self.login(admin)
        values = self.confirmation(conversation)
        with Session(self.engine) as db:
            policy = default_policy()
            for role in policy:
                policy[role].pop('chat.delete_team')
            write_setting(db, POLICY_KEY, {'revision':1,'roles':policy});db.commit()
        self.assertEqual(self.erase(conversation, values).status_code, 403)
        self.login()
        self.assertEqual(self.erase(conversation).status_code, 302)

    def test_new_messages_after_confirmation_require_review_before_deletion(self):
        conversation = self.conversation()
        values = self.confirmation(conversation)
        self.send(conversation, body='Arrived after confirmation')
        response = self.erase(conversation, values)
        self.assertEqual(response.status_code, 409)
        self.assertIn('New messages arrived', response.text)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(ChatMessage)), 2)
        self.assertEqual(self.erase(conversation).status_code, 302)

    def test_stale_forms_old_urls_retries_and_read_tickets_cannot_restore_history(self):
        conversation = self.conversation()
        user = self.app.test_client(); self.login(self.participant, client=user)
        self.login()
        tickets = self.tickets(conversation)
        self.assertTrue(tickets)
        values = self.confirmation(conversation, user)
        self.assertEqual(self.erase(conversation, values, user).status_code, 302)
        stale = {'body':'Old draft','client_message_id':str(uuid4()),'history_revision':'0'}
        self.assertEqual(self.post('/messages/new?scope=own', stale, user).status_code, 409)
        self.assertEqual(self.erase(conversation, values, user).status_code, 403)
        self.assertEqual(self.send(conversation, body='Old retry', client=user).status_code, 403)
        self.assertEqual(self.post('/messages/new?scope=own', {**stale,'body':'New conversation','history_revision':'1'}, user).status_code, 302)
        with Session(self.engine) as db:
            fresh = db.scalar(select(Conversation.id))
            self.assertGreater(fresh, conversation)
            self.assertEqual(db.scalar(select(ChatMessage.body_text)), 'New conversation')
        self.assertEqual(self.read(fresh, tickets).status_code, 403)
        self.assertEqual(self.client.get(f'/messages/{conversation}/updates?after=0').status_code, 403)
        self.assertEqual(self.read(fresh, self.tickets(fresh)).status_code, 200)

    def test_merged_aliases_and_old_subjects_are_deleted_without_touching_other_users(self):
        conversation = self.conversation(body='First user private message')
        first = self.participant
        second = self.add_account()
        self.participant = second
        other = self.conversation(body='Second user keeps this message')
        with Session(self.engine) as db:
            db.add(Conversation(id=100, participant_account_id=first, merged_into_id=conversation,
                created_by_account_id=first, creation_key=str(uuid4()), subject='Private old subject',
                created_at=1,last_message_at=1))
            db.flush()
            message = db.scalar(select(ChatMessage).where(ChatMessage.conversation_id == conversation))
            message.legacy_conversation_id = 100
            db.add_all([ConversationMember(conversation_id=100,account_id=first,member_kind='participant'),
                        ConversationMember(conversation_id=100,account_id=None,member_kind='contact')])
            db.commit()
        self.login(first)
        self.assertEqual(self.erase(conversation).status_code, 302)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(Conversation, 100))
            self.assertIsNotNone(db.get(Conversation, other))
            self.assertEqual(db.scalar(select(ChatMessage.body_text)), 'Second user keeps this message')
        self.participant = first
        fresh = self.conversation(body='Fresh first user message')
        self.assertGreater(fresh, 100)

    def test_audit_failure_rolls_back_every_erasure_and_revision_change(self):
        conversation = self.conversation()
        self.configure(enabled=True);self.backdate()
        prepare_chat_notifications(self.engine, self.config)
        values = self.confirmation(conversation)
        with Session(self.engine) as db:
            previous = db.get(ChatIdSequence, 1).next_conversation_id
        with patch('makerlab_pass.chat_routes.audit', side_effect=OperationalError('synthetic',{},Exception())):
            self.assertEqual(self.erase(conversation, values).status_code, 503)
        with Session(self.engine) as db:
            for model in (Conversation,ChatMessage,ChatReceipt,ChatNotificationJob,MailOutbox):
                self.assertGreater(db.scalar(select(func.count()).select_from(model)), 0)
            self.assertEqual(db.get(UserAccount, self.participant).chat_revision, 0)
            self.assertEqual(db.get(ChatIdSequence, 1).next_conversation_id, previous)

    def test_concurrent_send_and_delete_are_serialized_without_partial_histories(self):
        conversation = self.conversation()
        user = self.app.test_client(); self.login(self.participant,client=user)
        values = self.confirmation(conversation, user)
        self.login()
        with ThreadPoolExecutor(max_workers=2) as pool:
            deleting = pool.submit(self.erase, conversation, values, user)
            sending = pool.submit(self.send, conversation, 'Concurrent reply')
            deleted, sent = deleting.result().status_code, sending.result().status_code
        self.assertIn((deleted,sent), ((302,403),(409,302)))
        with Session(self.engine) as db:
            count = db.scalar(select(func.count()).select_from(ChatMessage))
            self.assertEqual(count, 0 if deleted == 302 else 2)


if __name__ == '__main__':
    unittest.main()

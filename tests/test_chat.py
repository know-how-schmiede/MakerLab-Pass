"""Private chat, explicit display receipts and synthetic mail only."""
from concurrent.futures import ThreadPoolExecutor
import html
import json
import re
import time
import unittest
from uuid import uuid4
from unittest.mock import patch
from alembic import command

from sqlalchemy import event, select, text, func
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

import test_accounts as accounts
import test_training as training
from makerlab_pass.chat import SETTINGS_KEY, settings, prepare_chat_notifications
from makerlab_pass.chat_models import Conversation, ConversationMember, ChatMessage, ChatReceipt, ChatNotificationJob
from makerlab_pass.certificate_models import MailOutbox, Certificate
from makerlab_pass.database import make_engine, migrate, migration_config, check_database
from makerlab_pass.models import AuditEvent, AccountSession, UserAccount
from makerlab_pass.notifications import write_setting, decrypt, send_outbox
from makerlab_pass.permissions import POLICY_KEY, default_policy
from makerlab_pass.training_models import Training


class ChatTest(unittest.TestCase):
    setUp = accounts.AccountsTest.setUp
    add_account = accounts.AccountsTest.add_account
    login = accounts.AccountsTest.login
    post = accounts.AccountsTest.post
    setup_course = training.TrainingTest.setup_course

    def configure(self, enabled=False, delay=1, contacts=None):
        with Session(self.engine) as db:
            write_setting(db, SETTINGS_KEY, {"revision": 0, "contact_ids": contacts if contacts is not None else [self.admin_id],
                "mail_enabled": enabled, "unread_delay_minutes": delay})
            db.commit()

    def conversation(self, body="Private message", subject="Private subject", context="", sender=None, recipient=None):
        self.configure()
        participant = getattr(self, "participant", None) or self.add_account()
        self.participant = participant
        self.login(sender or participant)
        response = self.post("/messages/new", {"recipient":str(recipient or self.admin_id), "creation_key":str(uuid4()),
            "subject":subject, "body":body, "context":context})
        self.assertEqual(response.status_code,302,response.text)
        with Session(self.engine) as db:
            return db.scalar(select(Conversation.id).order_by(Conversation.id.desc()))

    def send(self, conversation, body="Another private message", key=None, client=None):
        return self.post(f"/messages/{conversation}", {"body":body,"client_message_id":key or str(uuid4())},client=client)

    def tickets(self, conversation, client=None):
        response = (client or self.client).get(f"/messages/{conversation}")
        self.assertEqual(response.status_code,200)
        return [{"id":int(identifier),"ticket":html.unescape(ticket)} for identifier,ticket in
            re.findall(r'data-message-id="(\d+)"[^>]*data-read-ticket="([^"]+)"', response.text)]

    def read(self, conversation, receipts, client=None, **changes):
        client = client or self.client
        with client.session_transaction() as jar:
            csrf=jar["csrf"]
        return client.post(f"/messages/{conversation}/read",json={"visible":True,"focused":True,
            "receipts":receipts,**changes},headers={"X-CSRF-Token":csrf})

    def backdate(self, seconds=120):
        with Session(self.engine) as db:
            for message in db.scalars(select(ChatMessage)):
                message.sent_at=int(time.time())-seconds
            db.commit()

    def test_selectable_contacts_defaults_and_settings_permissions(self):
        self.login()
        with Session(self.engine) as db:
            self.assertEqual(settings(db),{"revision":0,"contact_ids":[],"mail_enabled":False,"unread_delay_minutes":60})
        self.assertEqual(self.post("/admin/settings/chat",{"revision":"0","contact_ids":str(self.admin_id),
            "unread_delay_minutes":"60"}).status_code,302)
        self.assertEqual(self.post("/admin/settings/chat",{"revision":"0","unread_delay_minutes":"60"}).status_code,409)
        for role in ("participant","hiwi","staff","admin"):
            self.login(self.add_account(role))
            self.assertEqual(self.client.get("/admin/settings/chat").status_code,403)
        self.login(self.add_account())
        self.assertIn(f'value="{self.admin_id}"',self.client.get("/messages/new").text)

    def test_bidirectional_private_text_and_escaped_content_without_audit_bodies(self):
        conversation=self.conversation(body='<script>alert("private")</script>')
        self.login()
        page=self.client.get(f"/messages/{conversation}")
        self.assertNotIn('<script>alert("private")</script>',page.text)
        self.assertIn('&lt;script&gt;',page.text)
        self.assertEqual(self.send(conversation).status_code,302)
        self.login(self.participant)
        self.assertIn("Another private message",self.client.get(f"/messages/{conversation}").text)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(ConversationMember)),2)
            audit=" ".join(db.scalars(select(AuditEvent.changes_json).where(AuditEvent.changes_json.is_not(None))))
            self.assertNotIn("Private subject",audit)
            self.assertNotIn("Another private message",audit)

    def test_own_membership_required_even_for_other_system_admin(self):
        conversation=self.conversation()
        for role in ("participant","staff","admin","system_admin"):
            self.login(self.add_account(role))
            self.assertNotIn("Private subject",self.client.get("/messages").text)
            for suffix in ("","/updates?after=0"):
                self.assertEqual(self.client.get(f"/messages/{conversation}{suffix}").status_code,403)
            self.assertEqual(self.send(conversation).status_code,403)
            self.assertEqual(self.read(conversation,[{"id":1,"ticket":"invalid"}]).status_code,403)

    def test_get_poll_mail_focus_and_hidden_reports_do_not_mark_read(self):
        conversation=self.conversation()
        self.login()
        for path in ("/messages",f"/messages/{conversation}?focus=1",f"/messages/{conversation}/updates?after=0","/messages/unread"):
            self.assertEqual(self.client.get(path).status_code,200)
        tickets=self.tickets(conversation)
        self.assertEqual(len(tickets),1)
        for changes in ({"focused":False},{"visible":False}):
            self.assertEqual(self.read(conversation,tickets,**changes).status_code,400)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(ChatReceipt)).read_at)
        self.assertEqual(self.read(conversation,tickets).status_code,200)
        self.assertEqual(self.read(conversation,tickets).status_code,200)
        self.assertEqual(self.client.get("/messages/unread").json,{"unread":0})

    def test_receipt_tickets_are_session_bound_csrf_protected_and_batch_atomic(self):
        conversation=self.conversation()
        self.send(conversation)
        self.login()
        tickets=self.tickets(conversation)
        self.assertEqual(len(tickets),2)
        self.assertEqual(self.client.post(f"/messages/{conversation}/read",json={"receipts":tickets}).status_code,400)
        self.assertEqual(self.read(conversation,[tickets[0],{"id":tickets[1]["id"],"ticket":"forged"}]).status_code,403)
        other=self.app.test_client()
        self.login(client=other)
        self.assertEqual(self.read(conversation,tickets,client=other).status_code,403)
        with Session(self.engine) as db:
            self.assertTrue(all(r.read_at is None for r in db.scalars(select(ChatReceipt))))
        self.assertEqual(self.read(conversation,tickets).status_code,200)
        self.assertEqual(other.get("/messages/unread").json,{"unread":0})

    def test_background_poll_does_not_extend_session_and_login_preserves_focus(self):
        conversation=self.conversation()
        self.login()
        with Session(self.engine) as db:
            row=db.scalar(select(AccountSession).where(AccountSession.account_id==self.admin_id).order_by(AccountSession.id.desc()))
            identifier=row.id
            row.last_seen_at=int(time.time())-100
            saved=row.last_seen_at
            db.commit()
        self.client.get(f"/messages/{conversation}/updates?after=0")
        self.client.get("/messages/unread")
        with Session(self.engine) as db:
            self.assertEqual(db.get(AccountSession,identifier).last_seen_at,saved)
        anonymous=self.app.test_client()
        response=anonymous.get(f"/messages/{conversation}?focus=1")
        self.assertIn("focus%3D1",response.location)
        response=self.login(client=anonymous,next_path=f"?next=/messages/{conversation}%3Ffocus%3D1")
        self.assertTrue(response.location.endswith(f"/messages/{conversation}?focus=1"))

    def test_idempotent_creation_and_send_conflicting_key_and_invalid_text(self):
        self.configure()
        self.login(self.add_account())
        form={"recipient":str(self.admin_id),"creation_key":str(uuid4()),"subject":"Hello","body":"First"}
        self.assertEqual(self.post("/messages/new",form).status_code,302)
        self.assertEqual(self.post("/messages/new",form).status_code,302)
        self.assertEqual(self.post("/messages/new",{**form,"subject":"Changed"}).status_code,409)
        key=str(uuid4())
        for _ in range(2):
            self.assertEqual(self.send(1,key=key).status_code,302)
        self.send(1,body="conflicting",key=key)
        for value in ("", "x"*4001, "bad\x00text"):
            self.send(1,body=value)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(Conversation)),1)
            self.assertEqual(db.scalar(select(func.count()).select_from(ChatMessage)),2)

    def test_two_workers_deduplicate_same_send_and_sequence_concurrent_sends(self):
        conversation=self.conversation()
        clients=[self.app.test_client(),self.app.test_client()]
        for client in clients:
            self.login(self.participant,client=client)
        key=str(uuid4())
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda client:self.send(conversation,key=key,client=client).status_code,clients))
        self.assertEqual(results,[302,302])
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(lambda client:self.send(conversation,client=client).status_code,clients))
        self.assertEqual(results,[302,302])
        with Session(self.engine) as db:
            self.assertEqual(list(db.scalars(select(ChatMessage.sequence_number).order_by(ChatMessage.sequence_number))),[1,2,3,4])

    def test_contact_removal_only_blocks_new_chats_but_blocking_stops_existing(self):
        conversation=self.conversation()
        self.configure(contacts=[])
        self.assertEqual(self.client.get(f"/messages/{conversation}").status_code,200)
        self.assertNotIn(f'value="{self.admin_id}"',self.client.get("/messages/new").text)
        with Session(self.engine) as db:
            db.get(UserAccount,self.admin_id).status="blocked"
            db.commit()
        self.assertEqual(self.client.get(f"/messages/{conversation}").status_code,403)

    def test_context_must_be_authorized_at_creation_and_every_read_send(self):
        course=self.setup_course()
        conversation=self.conversation(context=f'training:{course["module"]}')
        with Session(self.engine) as db:
            db.get(Training,course["module"]).status="archived"
            db.commit()
        self.assertEqual(self.client.get(f"/messages/{conversation}").status_code,403)
        self.assertEqual(self.send(conversation).status_code,403)
        self.assertEqual(self.post("/messages/new",{"recipient":str(self.admin_id),"creation_key":str(uuid4()),
            "subject":"Forbidden","body":"No","context":"certificate:99999"}).status_code,403)

    def test_unselected_staff_cannot_start_and_saved_missing_right_stays_denied(self):
        participant=self.add_account()
        staff=self.add_account("staff")
        self.configure(contacts=[staff])
        with Session(self.engine) as db:
            policy=default_policy()
            policy["staff"].pop("chat.contact",None)
            write_setting(db,POLICY_KEY,{"revision":1,"roles":policy})
            db.commit()
        self.login(staff)
        self.assertEqual(self.post("/messages/new",{"recipient":str(participant),"creation_key":str(uuid4()),
            "subject":"No","body":"No"}).status_code,403)

    def test_mail_off_by_default_and_one_generic_hint_per_unread_episode(self):
        conversation=self.conversation()
        self.backdate()
        self.assertEqual(prepare_chat_notifications(self.engine,self.config),0)
        self.configure(enabled=True)
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(pool.map(lambda _:prepare_chat_notifications(self.engine,self.config),range(2))),1)
        with Session(self.engine) as db:
            item=db.scalar(select(MailOutbox))
            payload=decrypt(self.config,item.payload_ciphertext)
            self.assertNotIn("Private",json.dumps(payload))
        with patch("makerlab_pass.notifications.deliver") as deliver:
            self.assertEqual(send_outbox(self.engine,self.config),1)
            message=deliver.call_args.args[0]
            self.assertIn(f"/messages/{conversation}?focus=1#message-1",message.get_content())
            self.assertNotIn("Private",message.as_string())
        self.send(conversation)
        self.backdate()
        self.assertEqual(prepare_chat_notifications(self.engine,self.config),0)
        self.login()
        self.read(conversation,self.tickets(conversation))
        self.login(self.participant)
        self.send(conversation)
        self.backdate()
        self.assertEqual(prepare_chat_notifications(self.engine,self.config),1)

    def test_unread_timer_does_not_restart_when_more_messages_arrive(self):
        conversation=self.conversation()
        self.backdate()
        self.send(conversation)
        self.configure(enabled=True)
        self.assertEqual(prepare_chat_notifications(self.engine,self.config),1)
        self.login()
        tickets=self.tickets(conversation)
        self.read(conversation,tickets[:1])
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(ChatNotificationJob)).first_unread_message_id,tickets[1]["id"])
        with patch("makerlab_pass.notifications.deliver") as deliver:
            self.assertEqual(send_outbox(self.engine,self.config),0)
            deliver.assert_not_called()
        self.backdate()
        # A settings save must make a previously deferred job eligible immediately.
        self.post("/admin/settings/chat",{"revision":"0","contact_ids":str(self.admin_id),
            "unread_delay_minutes":"1","mail_enabled":"yes"})
        with patch("makerlab_pass.notifications.deliver"):
            self.assertEqual(send_outbox(self.engine,self.config),1)

    def test_read_before_send_cancels_hint_and_revoked_context_suppresses_mail(self):
        course=self.setup_course()
        conversation=self.conversation(context=f'training:{course["module"]}')
        self.configure(enabled=True)
        self.backdate()
        self.assertEqual(prepare_chat_notifications(self.engine,self.config),1)
        self.login()
        self.read(conversation,self.tickets(conversation))
        with patch("makerlab_pass.notifications.deliver") as deliver:
            self.assertEqual(send_outbox(self.engine,self.config),0)
            deliver.assert_not_called()
        self.login(self.participant)
        self.send(conversation)
        self.backdate()
        self.assertEqual(prepare_chat_notifications(self.engine,self.config),1)
        with Session(self.engine) as db:
            db.get(Training,course["module"]).status="archived"
            db.commit()
        with patch("makerlab_pass.notifications.deliver") as deliver:
            self.assertEqual(send_outbox(self.engine,self.config),0)
            deliver.assert_not_called()

    def test_changed_email_cancels_and_requeues_current_recipient_without_duplicate_episode(self):
        self.conversation()
        self.configure(enabled=True)
        self.backdate()
        prepare_chat_notifications(self.engine,self.config)
        with Session(self.engine) as db:
            db.get(UserAccount,self.admin_id).email_normalized="updated@example.edu"
            db.commit()
        with patch("makerlab_pass.notifications.deliver") as deliver:
            self.assertEqual(send_outbox(self.engine,self.config),0)
            deliver.assert_not_called()
        self.assertEqual(prepare_chat_notifications(self.engine,self.config),1)
        with patch("makerlab_pass.notifications.deliver") as deliver:
            self.assertEqual(send_outbox(self.engine,self.config),1)
            self.assertEqual(deliver.call_args.args[0]["To"],"updated@example.edu")
        self.assertEqual(prepare_chat_notifications(self.engine,self.config),0)

    def test_disabled_notifications_cancel_pending_and_can_resume_unnotified_episode(self):
        self.conversation()
        self.backdate()
        self.configure(enabled=True)
        prepare_chat_notifications(self.engine,self.config)
        self.login()
        self.post("/admin/settings/chat",{"revision":"0","contact_ids":str(self.admin_id),"unread_delay_minutes":"60"})
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(MailOutbox)).status,"cancelled")
        self.configure(enabled=True)
        self.assertEqual(prepare_chat_notifications(self.engine,self.config),1)

    def test_audit_failure_rolls_back_message_and_receipt(self):
        conversation=self.conversation()
        engine=self.app.extensions["makerlab_engine"]
        def fail(_conn,_cursor,statement,_parameters,_context,_many):
            if statement.startswith("INSERT INTO audit_events"):
                raise OperationalError(statement,{},Exception("synthetic failure"))
        event.listen(engine,"before_cursor_execute",fail)
        try:
            self.assertEqual(self.send(conversation).status_code,503)
        finally:
            event.remove(engine,"before_cursor_execute",fail)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(ChatMessage)),1)
            self.assertEqual(db.scalar(select(func.count()).select_from(ChatReceipt)),1)

    def test_chat_history_blocks_simple_account_deletion(self):
        self.conversation()
        self.login()
        self.post(f"/admin/accounts/{self.participant}",{"action":"delete"})
        with Session(self.engine) as db:
            self.assertIsNotNone(db.get(UserAccount,self.participant))

    def test_external_certificate_context_ownership_deletion_and_both_initiators(self):
        course=self.setup_course()
        self.participant=self.add_account()
        with Session(self.engine) as db:
            certificate=Certificate(person_id=db.get(UserAccount,self.participant).person_id,
                training_version_id=course["version"],filename="synthetic.pdf",data=b"synthetic",sha256="synthetic",requires_practice=True)
            db.add(certificate);db.commit();identifier=certificate.id
        conversation=self.conversation(context=f"certificate:{identifier}",sender=self.admin_id,recipient=self.participant)
        self.login(self.participant)
        self.assertIn(f"Certificate #{identifier}",self.client.get(f"/messages/{conversation}").text)
        self.login(self.add_account())
        self.assertEqual(self.post("/messages/new",{"recipient":str(self.admin_id),"creation_key":str(uuid4()),
            "subject":"No access","body":"No","context":f"certificate:{identifier}"}).status_code,403)
        with Session(self.engine) as db:
            db.get(Certificate,identifier).deleted_at="synthetic-deletion"
            db.commit()
        self.login(self.participant)
        self.assertEqual(self.client.get(f"/messages/{conversation}").status_code,403)

    def test_contact_right_revocation_and_role_change_take_effect_immediately(self):
        staff=self.add_account("staff")
        self.participant=self.add_account()
        self.configure(contacts=[staff])
        self.login(self.participant)
        self.post("/messages/new",{"recipient":str(staff),"creation_key":str(uuid4()),"subject":"Hello","body":"Private"})
        self.assertEqual(self.client.get("/messages/1").status_code,200)
        with Session(self.engine) as db:
            policy=default_policy();policy["staff"]["chat.contact"]=False
            write_setting(db,POLICY_KEY,{"revision":1,"roles":policy});db.commit()
        self.assertEqual(self.client.get("/messages/1").status_code,403)
        with Session(self.engine) as db:
            policy["staff"]["chat.contact"]=True
            write_setting(db,POLICY_KEY,{"revision":2,"roles":policy})
            db.get(UserAccount,self.participant).role="staff"
            db.commit()
        self.assertEqual(self.client.get("/messages/1").status_code,403)

    def test_mail_retry_rechecks_current_read_state_and_unverified_recipients(self):
        conversation=self.conversation()
        self.backdate();self.configure(enabled=True)
        with Session(self.engine) as db:
            db.get(UserAccount,self.admin_id).email_verified_at=None;db.commit()
        self.assertEqual(prepare_chat_notifications(self.engine,self.config),0)
        with Session(self.engine) as db:
            db.get(UserAccount,self.admin_id).email_verified_at="synthetic-verified";db.commit()
        self.assertEqual(prepare_chat_notifications(self.engine,self.config),1)
        with patch("makerlab_pass.notifications.deliver",side_effect=OSError("synthetic SMTP failure")):
            self.assertEqual(send_outbox(self.engine,self.config),0)
        with Session(self.engine) as db:
            item=db.scalar(select(MailOutbox));self.assertEqual(item.attempt_count,1)
            self.assertEqual(item.status,"queued");item.next_attempt_at=0;db.commit()
        self.login();self.read(conversation,self.tickets(conversation))
        with patch("makerlab_pass.notifications.deliver") as deliver:
            self.assertEqual(send_outbox(self.engine,self.config),0);deliver.assert_not_called()

    def test_populated_0008_migration_preserves_outbox_jobs_and_foreign_keys(self):
        directory=self.directory/"legacy";directory.mkdir()
        engine=make_engine({**self.config,"data_dir":str(directory)})
        try:
            config=migration_config()
            with engine.begin() as conn:
                config.attributes["connection"]=conn;command.upgrade(config,"0008")
                conn.execute(text("INSERT INTO people(id,first_name,last_name,person_group) VALUES(1,'Synthetic','Legacy','student')"))
                conn.execute(text("INSERT INTO trainings(id,code,status) VALUES(1,'legacy','active')"))
                conn.execute(text("INSERT INTO mail_outbox(id,template_key,payload_ciphertext,message_id,status,attempt_count,next_attempt_at,lease_until,created_at) VALUES(42,'expiry','encrypted-synthetic','<synthetic@example.edu>','queued',2,123,0,'synthetic')"))
                conn.execute(text("INSERT INTO notification_jobs(id,person_id,training_id,effective_expires_on,threshold_days,outbox_id) VALUES(1,1,1,'2026-12-10',7,42)"))
            migrate(engine);migrate(engine)
            self.assertEqual(check_database(engine),"0009")
            with engine.begin() as conn:
                self.assertEqual(tuple(conn.execute(text("SELECT id,template_key,payload_ciphertext,attempt_count,next_attempt_at FROM mail_outbox")).one()),
                    (42,"expiry","encrypted-synthetic",2,123))
                self.assertEqual(conn.execute(text("SELECT outbox_id FROM notification_jobs")).scalar(),42)
                self.assertEqual(conn.execute(text("PRAGMA foreign_key_check")).all(),[])
                self.assertEqual(conn.execute(text("PRAGMA foreign_keys")).scalar(),1)
        finally:
            engine.dispose()


if __name__ == "__main__":
    unittest.main()

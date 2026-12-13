"""Shared inbox, persistent history, migration and synthetic mail only."""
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
from makerlab_pass import create_app
from makerlab_pass.chat import SETTINGS_KEY, settings, prepare_chat_notifications
from makerlab_pass.chat_models import Conversation, ConversationMember, ChatMessage, ChatReceipt, ChatNotificationJob
from makerlab_pass.certificate_models import MailOutbox
from makerlab_pass.database import make_engine, migrate, migration_config, check_database
from makerlab_pass.models import AuditEvent, AccountSession, UserAccount
from makerlab_pass.notifications import write_setting, decrypt, send_outbox
from makerlab_pass.permissions import POLICY_KEY, default_policy


class ChatTest(unittest.TestCase):
    setUp = accounts.AccountsTest.setUp
    add_account = accounts.AccountsTest.add_account
    login = accounts.AccountsTest.login
    post = accounts.AccountsTest.post

    def configure(self, enabled=False, delay=1, contacts=None):
        with Session(self.engine) as db:
            write_setting(db,SETTINGS_KEY,dict(revision=0,contact_ids=contacts if contacts is not None else [self.admin_id],
                mail_enabled=enabled,unread_delay_minutes=delay));db.commit()

    def conversation(self,body="Private message",sender=None,recipient=None):
        self.participant=getattr(self,"participant",None) or self.add_account()
        self.login(sender or self.participant)
        team=sender and sender != self.participant
        with Session(self.engine) as db:
            revision = db.get(UserAccount, recipient or self.participant).chat_revision
        response=self.post("/messages/new"+ ("" if team else "?scope=own"),
            dict(recipient=str(recipient or self.participant),body=body,client_message_id=str(uuid4()),history_revision=str(revision)))
        self.assertEqual(response.status_code,302,response.text)
        with Session(self.engine) as db:
            return db.scalar(select(Conversation.id).where(Conversation.participant_account_id==self.participant,
                                                          Conversation.merged_into_id.is_(None)))

    def send(self,conversation,body="Another private message",key=None,client=None):
        return self.post(f"/messages/{conversation}",dict(body=body,client_message_id=key or str(uuid4())),client=client)

    def tickets(self,conversation,client=None):
        response=(client or self.client).get(f"/messages/{conversation}")
        self.assertEqual(response.status_code,200)
        return [dict(id=int(identifier),ticket=html.unescape(ticket)) for identifier,ticket in
            re.findall(r'data-message-id="(\d+)"[^>]*data-read-ticket="([^"]+)"',response.text)]

    def read(self,conversation,receipts,client=None,**changes):
        client=client or self.client
        with client.session_transaction() as jar: csrf=jar["csrf"]
        return client.post(f"/messages/{conversation}/read",json={"visible":True,"focused":True,"receipts":receipts,**changes},
                           headers={"X-CSRF-Token":csrf})

    def backdate(self,seconds=120):
        with Session(self.engine) as db:
            for row in db.scalars(select(ChatMessage)): row.sent_at=int(time.time())-seconds
            db.commit()

    def test_user_starts_directly_without_subject_or_contact_selection(self):
        self.login(self.add_account())
        page=self.client.get("/messages")
        self.assertEqual(page.status_code,200)
        self.assertIn("Chat with MakerLab",page.text)
        self.assertNotIn('name="subject"',page.text)
        self.assertNotIn('name="context"',page.text)
        with Session(self.engine) as db:
            self.assertEqual(settings(db)["unread_delay_minutes"],60)
            self.assertFalse(settings(db)["mail_enabled"])
        self.assertEqual(self.post("/messages/new",dict(body="Hello",client_message_id=str(uuid4()),history_revision="0")).status_code,302)

    def test_every_authorized_team_member_can_read_and_reply_without_membership(self):
        conversation=self.conversation()
        for role in ("system_admin","admin","staff"):
            actor=self.add_account(role);self.login(actor)
            self.assertIn("Private message",self.client.get(f"/messages/{conversation}").text)
            self.assertEqual(self.send(conversation,body=role+" reply").status_code,302)
        self.login(self.participant)
        page=self.client.get(f"/messages/{conversation}").text
        for role in ("system_admin","admin","staff"): self.assertIn(role+" reply",page)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(ConversationMember)),2)
            self.assertEqual(len(set(db.scalars(select(ChatMessage.sender_account_id)))),4)

    def test_hiwi_chat_scope_is_revoked_immediately_with_account_read_access(self):
        conversation=self.conversation();hiwi=self.add_account("hiwi");self.login(hiwi)
        self.assertEqual(self.client.get(f"/messages/{conversation}").status_code,200)
        with Session(self.engine) as db:
            policy=default_policy();policy["hiwi"]["accounts.read_participants"]=True
            write_setting(db,POLICY_KEY,dict(revision=1,roles=policy));db.commit()
        self.assertEqual(self.client.get(f"/messages/{conversation}").status_code,200)
        self.assertEqual(self.send(conversation).status_code,302)
        with Session(self.engine) as db:
            policy["hiwi"]["accounts.read_participants"]=False
            write_setting(db,POLICY_KEY,dict(revision=2,roles=policy));db.commit()
        self.assertEqual(self.send(conversation).status_code,403)

    def test_users_cannot_read_other_users_or_act_as_system(self):
        conversation=self.conversation();self.login(self.add_account())
        for suffix in ("","/updates?after=0","?team=1"):
            self.assertEqual(self.client.get(f"/messages/{conversation}{suffix}").status_code,403)
        self.assertEqual(self.send(conversation).status_code,403)
        self.assertEqual(self.post("/messages/new",dict(recipient=str(self.participant),body="No",client_message_id=str(uuid4()))).status_code,403)
        self.login(self.participant)
        self.assertEqual(self.client.get(f"/messages/{conversation}?team=1").status_code,403)

    def test_team_starts_user_chat_and_reuses_same_thread(self):
        conversation=self.conversation(sender=self.admin_id)
        self.login(self.add_account("staff"))
        self.assertEqual(self.client.get(f"/messages/new?recipient={self.participant}").status_code,302)
        self.assertEqual(self.post("/messages/new",dict(recipient=str(self.participant),body="Team two",client_message_id=str(uuid4()),history_revision="0")).status_code,302)
        self.login(self.participant);self.post("/messages/new",dict(body="User again",client_message_id=str(uuid4()),history_revision="0"))
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(Conversation)),1)
            self.assertEqual(db.scalar(select(func.count()).select_from(ChatMessage)),3)

    def test_team_initiation_right_is_separate_from_reply_right(self):
        conversation=self.conversation();staff=self.add_account("staff")
        with Session(self.engine) as db:
            policy=default_policy();policy["staff"]["chat.start_participant"]=False
            write_setting(db,POLICY_KEY,dict(revision=1,roles=policy));db.commit()
        self.login(staff)
        self.assertEqual(self.client.get("/messages/new").status_code,403)
        self.assertEqual(self.send(conversation).status_code,302)

    def test_layout_roles_stay_team_left_user_right_in_both_views_and_escape_text(self):
        conversation=self.conversation(body='<script>alert("private")</script>')
        self.login();self.send(conversation)
        for actor in (self.participant,self.admin_id):
            self.login(actor);page=self.client.get(f"/messages/{conversation}").text
            self.assertIn('chat-message chat-user" id="message-1"',page)
            self.assertIn('chat-message chat-system" id="message-2"',page)
            self.assertIn('&lt;script&gt;',page)
            self.assertNotIn('<script>alert("private")</script>',page)
        with Session(self.engine) as db:
            audit=" ".join(db.scalars(select(AuditEvent.changes_json).where(AuditEvent.changes_json.is_not(None))))
            self.assertNotIn("Another private message",audit)

    def test_history_persists_after_new_app_and_login(self):
        conversation=self.conversation();self.login();self.send(conversation)
        app=create_app(self.config_file)
        try:
            client=app.test_client();self.login(self.participant,client=client)
            self.assertIn("Another private message",client.get(f"/messages/{conversation}").text)
        finally: app.extensions["makerlab_engine"].dispose()

    def test_team_read_is_shared_and_records_first_reader(self):
        conversation=self.conversation();staff=self.add_account("staff")
        self.login(staff);tickets=self.tickets(conversation)
        self.assertEqual(self.read(conversation,tickets).status_code,200)
        self.login()
        self.assertEqual(self.client.get("/messages/unread").json,{"unread":0,"unread_own":0,"unread_team":0})
        self.assertEqual(self.tickets(conversation),[])
        with Session(self.engine) as db: self.assertEqual(db.scalar(select(ChatReceipt)).read_by_account_id,staff)
        self.login(self.participant)
        self.assertIn("Read by team",self.client.get(f"/messages/{conversation}").text)

    def test_get_poll_mail_focus_and_hidden_reports_do_not_mark_read(self):
        conversation=self.conversation();self.login()
        for path in ("/messages",f"/messages/{conversation}?focus=1",f"/messages/{conversation}/updates?after=0","/messages/unread"):
            self.assertEqual(self.client.get(path).status_code,200)
        tickets=self.tickets(conversation)
        for changes in ({"focused":False},{"visible":False}): self.assertEqual(self.read(conversation,tickets,**changes).status_code,400)
        with Session(self.engine) as db: self.assertIsNone(db.scalar(select(ChatReceipt)).read_at)
        self.assertEqual(self.read(conversation,tickets).status_code,200)

    def test_receipt_tickets_are_session_bound_csrf_protected_and_batch_atomic(self):
        conversation=self.conversation();self.send(conversation);self.login();tickets=self.tickets(conversation)
        self.assertEqual(self.client.post(f"/messages/{conversation}/read",json=dict(receipts=tickets)).status_code,400)
        self.assertEqual(self.read(conversation,[tickets[0],dict(id=tickets[1]["id"],ticket="forged")]).status_code,403)
        other=self.app.test_client();self.login(client=other)
        self.assertEqual(self.read(conversation,tickets,client=other).status_code,403)
        with Session(self.engine) as db: self.assertTrue(all(r.read_at is None for r in db.scalars(select(ChatReceipt))))
        self.assertEqual(self.read(conversation,tickets).status_code,200)
        self.assertEqual(other.get("/messages/unread").json,{"unread":0,"unread_own":0,"unread_team":0})

    def test_background_poll_does_not_extend_session_and_login_preserves_focus(self):
        conversation=self.conversation();self.login()
        with Session(self.engine) as db:
            row=db.scalar(select(AccountSession).where(AccountSession.account_id==self.admin_id).order_by(AccountSession.id.desc()))
            identifier=row.id;row.last_seen_at=int(time.time())-100;saved=row.last_seen_at;db.commit()
        self.client.get(f"/messages/{conversation}/updates?after=0");self.client.get("/messages/unread")
        with Session(self.engine) as db: self.assertEqual(db.get(AccountSession,identifier).last_seen_at,saved)
        anonymous=self.app.test_client()
        self.assertIn("focus%3D1",anonymous.get(f"/messages/{conversation}?focus=1").location)
        response=self.login(client=anonymous,next_path=f"?next=/messages/{conversation}%3Ffocus%3D1")
        self.assertTrue(response.location.endswith(f"/messages/{conversation}?focus=1"))

    def test_repeated_creation_send_and_parallel_sends_are_idempotent(self):
        conversation=self.conversation();clients=[self.app.test_client(),self.app.test_client()]
        for client in clients: self.login(self.participant,client=client)
        key=str(uuid4())
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(lambda client:self.send(conversation,key=key,client=client).status_code,clients)),[302,302])
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(lambda client:self.send(conversation,client=client).status_code,clients)),[302,302])
        form=dict(body="First retry",client_message_id=str(uuid4()),history_revision="0")
        for _ in range(2): self.post("/messages/new",form)
        with Session(self.engine) as db:
            self.assertEqual(list(db.scalars(select(ChatMessage.sequence_number).order_by(ChatMessage.sequence_number))),[1,2,3,4,5])
            self.assertEqual(db.scalar(select(func.count()).select_from(Conversation)),1)

    def test_two_staff_sending_same_client_key_have_distinct_authorship(self):
        conversation=self.conversation();key=str(uuid4())
        for actor in (self.admin_id,self.add_account("staff")):
            self.login(actor);self.send(conversation,key=key)
        with Session(self.engine) as db:
            self.assertEqual(len(set(db.scalars(select(ChatMessage.sender_account_id)))),3)

    def test_invalid_text_and_conflicting_send_key_do_not_add_messages(self):
        conversation=self.conversation();key=str(uuid4());self.send(conversation,key=key)
        self.send(conversation,body="Conflicting",key=key)
        for body in ("","x"*4001,"bad\x00text"): self.send(conversation,body=body)
        with Session(self.engine) as db: self.assertEqual(db.scalar(select(func.count()).select_from(ChatMessage)),2)

    def test_blocked_owner_stops_team_access_and_hints(self):
        conversation=self.conversation();self.configure(enabled=True);self.backdate()
        self.assertEqual(prepare_chat_notifications(self.engine,self.config),1)
        with Session(self.engine) as db: db.get(UserAccount,self.participant).status="blocked";db.commit()
        self.login();self.assertEqual(self.client.get(f"/messages/{conversation}").status_code,403)
        with patch("makerlab_pass.notifications.deliver") as deliver:
            self.assertEqual(send_outbox(self.engine,self.config),0);deliver.assert_not_called()

    def test_notification_settings_do_not_restrict_inbox_and_only_system_admin_can_change_them(self):
        conversation=self.conversation();self.configure(contacts=[self.admin_id]);self.login(self.add_account("staff"))
        self.assertEqual(self.client.get(f"/messages/{conversation}").status_code,200)
        self.assertEqual(self.client.get("/admin/settings/chat").status_code,403)
        self.login();self.assertEqual(self.post("/admin/settings/chat",dict(revision="0",unread_delay_minutes="60")).status_code,302)
        self.assertEqual(self.post("/admin/settings/chat",dict(revision="0",unread_delay_minutes="60")).status_code,409)

    def test_shared_team_mail_fanout_is_cancelled_for_all_when_one_person_reads(self):
        conversation=self.conversation();self.add_account("staff");self.configure(enabled=True,contacts=[]);self.backdate()
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(pool.map(lambda _:prepare_chat_notifications(self.engine,self.config),range(2))),2)
        self.login();self.read(conversation,self.tickets(conversation))
        with Session(self.engine) as db: self.assertEqual(set(db.scalars(select(MailOutbox.status))),{"cancelled"})
        with patch("makerlab_pass.notifications.deliver") as deliver:
            self.assertEqual(send_outbox(self.engine,self.config),0);deliver.assert_not_called()

    def test_mail_off_default_and_one_generic_hint_per_recipient_episode(self):
        conversation=self.conversation();self.backdate()
        self.assertEqual(prepare_chat_notifications(self.engine,self.config),0)
        self.configure(enabled=True)
        self.assertEqual(prepare_chat_notifications(self.engine,self.config),1)
        with Session(self.engine) as db:
            self.assertNotIn("Private",json.dumps(decrypt(self.config,db.scalar(select(MailOutbox)).payload_ciphertext)))
        with patch("makerlab_pass.notifications.deliver") as deliver:
            self.assertEqual(send_outbox(self.engine,self.config),1)
            self.assertIn(f"/messages/{conversation}?focus=1#message-1",deliver.call_args.args[0].get_content())
        self.send(conversation);self.backdate();self.assertEqual(prepare_chat_notifications(self.engine,self.config),0)
        self.login();self.read(conversation,self.tickets(conversation));self.login(self.participant);self.send(conversation);self.backdate()
        self.assertEqual(prepare_chat_notifications(self.engine,self.config),1)

    def test_partial_read_and_changed_delay_use_oldest_remaining_unread(self):
        conversation=self.conversation();self.backdate();self.send(conversation);self.configure(enabled=True)
        prepare_chat_notifications(self.engine,self.config);self.login();tickets=self.tickets(conversation);self.read(conversation,tickets[:1])
        with Session(self.engine) as db: self.assertEqual(db.scalar(select(ChatNotificationJob)).first_unread_message_id,tickets[1]["id"])
        with patch("makerlab_pass.notifications.deliver") as deliver:
            self.assertEqual(send_outbox(self.engine,self.config),0);deliver.assert_not_called()
        self.backdate();self.post("/admin/settings/chat",dict(revision="0",unread_delay_minutes="1",mail_enabled="yes"))
        with patch("makerlab_pass.notifications.deliver"): self.assertEqual(send_outbox(self.engine,self.config),1)

    def test_retry_rechecks_current_team_rights_and_verified_address(self):
        conversation=self.conversation();staff=self.add_account("staff");self.configure(enabled=True,contacts=[staff]);self.backdate()
        with Session(self.engine) as db: db.get(UserAccount,staff).email_verified_at=None;db.commit()
        self.assertEqual(prepare_chat_notifications(self.engine,self.config),0)
        with Session(self.engine) as db: db.get(UserAccount,staff).email_verified_at="synthetic";db.commit()
        prepare_chat_notifications(self.engine,self.config)
        with patch("makerlab_pass.notifications.deliver",side_effect=OSError("synthetic")): self.assertEqual(send_outbox(self.engine,self.config),0)
        with Session(self.engine) as db:
            item=db.scalar(select(MailOutbox));self.assertEqual(item.attempt_count,1);item.next_attempt_at=0
            policy=default_policy();policy["staff"]["chat.contact"]=False
            write_setting(db,POLICY_KEY,dict(revision=1,roles=policy));db.commit()
        with patch("makerlab_pass.notifications.deliver") as deliver:
            self.assertEqual(send_outbox(self.engine,self.config),0);deliver.assert_not_called()

    def test_audit_failure_rolls_back_message_and_receipt(self):
        conversation=self.conversation();engine=self.app.extensions["makerlab_engine"]
        def fail(_conn,_cursor,statement,_parameters,_context,_many):
            if statement.startswith("INSERT INTO audit_events"): raise OperationalError(statement,{},Exception("synthetic"))
        event.listen(engine,"before_cursor_execute",fail)
        try: self.assertEqual(self.send(conversation).status_code,503)
        finally: event.remove(engine,"before_cursor_execute",fail)
        with Session(self.engine) as db: self.assertEqual(db.scalar(select(func.count()).select_from(ChatMessage)),1)

    def test_chat_author_and_owner_history_block_simple_deletion(self):
        conversation=self.conversation();staff=self.add_account("staff");self.login(staff);self.send(conversation);self.login()
        for target in (staff,self.participant):
            self.assertEqual(self.post(f"/admin/accounts/{target}",dict(action="delete",confirm="DELETE")).status_code,409)
            with Session(self.engine) as db: self.assertIsNotNone(db.get(UserAccount,target))

    def test_populated_private_chat_migration_merges_history_preserves_sender_receipts_and_links(self):
        directory=self.directory/"legacy";directory.mkdir();engine=make_engine({**self.config,"data_dir":str(directory)})
        try:
            config=migration_config()
            with engine.begin() as conn:
                config.attributes["connection"]=conn;command.upgrade(config,"0009")
                for identifier,role in [(1,"participant"),(2,"system_admin"),(3,"staff")]:
                    conn.execute(text("INSERT INTO people(id,first_name,last_name,person_group) VALUES(:id,'Synthetic','Legacy','student')"),dict(id=identifier))
                    conn.execute(text("INSERT INTO user_accounts(id,person_id,email_normalized,password_hash,role,status,must_change_password) VALUES(:id,:id,:email,'synthetic',:role,'active',0)"),dict(id=identifier,email=f"legacy{identifier}@example.edu",role=role))
                for identifier,contact in [(1,2),(2,3)]:
                    conn.execute(text("INSERT INTO conversations VALUES(:id,1,:contact,1,:key,:subject,NULL,NULL,100,200)"),dict(id=identifier,contact=contact,key=str(uuid4()),subject=f"Legacy {identifier}"))
                    for member_id,kind,account_id in [(identifier*2-1,"participant",1),(identifier*2,"contact",contact)]:
                        conn.execute(text("INSERT INTO conversation_members VALUES(:id,:conv,:account,:kind,1)"),dict(id=member_id,conv=identifier,account=account_id,kind=kind))
                for identifier,conversation,sender,recipient,read_at in [(1,1,1,2,101),(2,2,4,3,None),(3,2,3,4,None)]:
                    conn.execute(text("INSERT INTO chat_messages VALUES(:id,:conv,:seq,:sender,:key,:body,:sent)"),dict(id=identifier,conv=conversation,seq=1 if identifier<3 else 2,sender=sender,key=str(uuid4()),body=f"Preserve {identifier}",sent=100+identifier))
                    conn.execute(text("INSERT INTO chat_message_receipts VALUES(:id,:member,:read)"),dict(id=identifier,member=recipient,read=read_at))
                conn.execute(text("INSERT INTO mail_outbox(id,recipient_account_id,template_key,payload_ciphertext,message_id,status,attempt_count,next_attempt_at,lease_until,created_at) VALUES(42,3,'chat','synthetic','<legacy@example.edu>','queued',2,123,0,'synthetic')"))
                conn.execute(text("INSERT INTO chat_notification_jobs(id,recipient_member_id,episode_number,first_unread_message_id,due_at,outbox_id) VALUES(1,4,1,3,123,42)"))
                conn.execute(text("INSERT INTO system_settings(key,value_json) VALUES('chat_settings',:value)"),dict(value=json.dumps(dict(revision=1,contact_ids=[2],mail_enabled=True,unread_delay_minutes=60))))
            migrate(engine);migrate(engine);self.assertEqual(check_database(engine),"0026")
            with Session(engine) as db:
                self.assertEqual(db.get(Conversation,2).merged_into_id,1)
                messages=db.scalars(select(ChatMessage).order_by(ChatMessage.sequence_number)).all()
                self.assertEqual([(m.id,m.conversation_id,m.sender_account_id,m.body_text) for m in messages],
                    [(1,1,1,"Preserve 1"),(2,1,3,"Preserve 2"),(3,1,1,"Preserve 3")])
                self.assertEqual(db.get(ChatReceipt,(1,2)).read_by_account_id,2)
                self.assertIsNone(db.get(ChatReceipt,(2,1)).read_at)
                self.assertEqual(db.get(MailOutbox,42).status,"cancelled")
                self.assertFalse(settings(db)["mail_enabled"])
                self.assertEqual(db.execute(text("PRAGMA foreign_key_check")).all(),[])
                self.assertEqual(db.execute(text("PRAGMA foreign_keys")).scalar(),1)
        finally: engine.dispose()


if __name__ == "__main__": unittest.main()

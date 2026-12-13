"""Admin-authored incoming messages require a real read by each team account."""
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
import unittest

from alembic import command
from sqlalchemy import MetaData, Table, func, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from makerlab_pass.chat import prepare_chat_notifications, unread_messages
from makerlab_pass.chat_models import ChatMessage, ChatReceipt, ChatReaderReceipt, ConversationMember, ChatNotificationJob
from makerlab_pass.certificate_models import MailOutbox
from makerlab_pass.database import make_engine, migrate, migration_config, check_database
from makerlab_pass.models import UserAccount, AuditEvent
from makerlab_pass.notifications import send_outbox
import test_chat as fixtures
import test_chat_management as management
import test_training as training


class AdminChatReadsTest(unittest.TestCase):
    setUp = fixtures.ChatTest.setUp
    add_account = fixtures.ChatTest.add_account
    login = fixtures.ChatTest.login
    post = fixtures.ChatTest.post
    conversation = fixtures.ChatTest.conversation
    send = fixtures.ChatTest.send
    tickets = fixtures.ChatTest.tickets
    read = fixtures.ChatTest.read
    configure = fixtures.ChatTest.configure
    backdate = fixtures.ChatTest.backdate
    grant = training.TrainingTest.grant
    confirmation = management.ChatManagementTest.confirmation
    erase = management.ChatManagementTest.erase

    def thread(self, role='admin'):
        self.participant=self.add_account(role)
        self.other=getattr(self,'other',None) or self.add_account('system_admin')
        conversation=self.conversation(body=f'Synthetic {role} question to MakerLab')
        with Session(self.engine) as db:
            message=db.scalar(select(ChatMessage).where(ChatMessage.conversation_id==conversation))
            return conversation,message.id

    def test_admin_and_superadmin_messages_remain_unread_for_each_other_reader(self):
        for role in ('admin','system_admin'):
            conversation,message=self.thread(role)
            self.login()
            tickets=self.tickets(conversation)
            self.assertEqual(len(tickets),1)
            self.assertEqual(self.read(conversation,tickets).status_code,200)
            self.assertIn('Read by you',self.client.get(f'/messages/{conversation}').text)
            self.login(self.other)
            page=self.client.get(f'/messages/{conversation}').text
            self.assertIn('data-read-ticket=',page)
            updates=self.client.get(f'/messages/{conversation}/updates?after=1').json
            self.assertEqual(updates['conversation_unread'],1)
            self.assertNotIn(message,updates['read_ids'])
            self.assertEqual(self.client.get('/messages/unread').json['unread_team'],1)
            self.assertEqual(self.read(conversation,self.tickets(conversation)).status_code,200)
            self.assertEqual(self.client.get('/messages/unread').json['unread_team'],0)
            with Session(self.engine) as db:
                readers=set(db.scalars(select(ChatReaderReceipt.account_id).where(ChatReaderReceipt.message_id==message)))
                self.assertEqual(readers,{self.admin_id,self.other})
            self.login(self.participant)
            self.assertIn('Read by a team member',self.client.get(f'/messages/{conversation}').text)

    def test_other_sender_roles_keep_shared_team_read_status(self):
        for role in ('participant','hiwi','staff'):
            conversation,message=self.thread(role)
            self.login()
            self.assertEqual(self.read(conversation,self.tickets(conversation)).status_code,200)
            self.login(self.other)
            self.assertEqual(self.tickets(conversation),[])
            updates=self.client.get(f'/messages/{conversation}/updates?after=1').json
            self.assertEqual(updates['conversation_unread'],0)
            self.assertIn(message,updates['read_ids'])
            with Session(self.engine) as db:
                self.assertFalse(db.get(ChatMessage,message).individual_team_reads)
                self.assertEqual(db.scalar(select(func.count()).select_from(ChatReaderReceipt)),0)

    def test_mode_is_a_sender_role_snapshot_and_not_a_current_role_check(self):
        for initial,later in (('admin','participant'),('participant','admin')):
            conversation,first=self.thread(initial)
            with Session(self.engine) as db:
                db.get(UserAccount,self.participant).role=later
                db.commit()
            self.login(self.participant)
            self.assertEqual(self.send(conversation,body='Message after role change').status_code,302)
            with Session(self.engine) as db:
                messages=db.scalars(select(ChatMessage).where(ChatMessage.conversation_id==conversation).order_by(ChatMessage.id)).all()
                self.assertEqual([m.individual_team_reads for m in messages],[initial=='admin',later=='admin'])
                individual=[m.id for m in messages if m.individual_team_reads]
            self.login()
            self.read(conversation,self.tickets(conversation))
            self.login(self.other)
            self.assertEqual([ticket['id'] for ticket in self.tickets(conversation)],individual)
            self.read(conversation,self.tickets(conversation))

    def test_tickets_focus_and_audit_rollback_cannot_credit_another_account(self):
        conversation,message=self.thread()
        self.login()
        tickets=self.tickets(conversation)
        self.assertEqual(self.read(conversation,tickets,focused=False).status_code,400)
        self.login(self.other)
        self.assertEqual(self.read(conversation,tickets).status_code,403)
        tickets=self.tickets(conversation)
        with patch('makerlab_pass.chat_routes.audit',side_effect=OperationalError('synthetic',{},Exception())):
            self.assertEqual(self.read(conversation,tickets).status_code,503)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(ChatReaderReceipt)),0)
            self.assertIsNone(db.scalar(select(ChatReceipt).where(ChatReceipt.message_id==message)).read_at)
        self.assertEqual(len(self.tickets(conversation)),1)

    def test_revoked_reader_rights_prevent_a_read_even_with_a_previously_valid_ticket(self):
        conversation,_=self.thread()
        reader=self.add_account('admin')
        self.login(reader)
        tickets=self.tickets(conversation)
        self.grant('admin','chat.contact',False)
        self.assertEqual(self.read(conversation,tickets).status_code,403)
        self.assertEqual(self.client.get('/messages/unread').json['unread_team'],0)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(ChatReaderReceipt)),0)

    def test_mail_jobs_close_only_for_the_reader_and_rearm_after_a_new_message(self):
        conversation,_=self.thread()
        self.configure(enabled=True,contacts=[self.admin_id,self.other])
        self.backdate()
        self.assertEqual(prepare_chat_notifications(self.engine,self.config),2)
        self.login()
        self.read(conversation,self.tickets(conversation))
        with Session(self.engine) as db:
            jobs={job.recipient_account_id:job for job in db.scalars(select(ChatNotificationJob))}
            first_outbox=jobs[self.admin_id].outbox_id
            self.assertEqual(db.get(MailOutbox,first_outbox).status,'cancelled')
            self.assertEqual(db.get(MailOutbox,jobs[self.other].outbox_id).status,'queued')
        with patch('makerlab_pass.notifications.deliver'):
            self.assertEqual(send_outbox(self.engine,self.config),1)
        self.login(self.participant)
        self.send(conversation,body='Follow-up while the second reader still has unread messages')
        self.backdate()
        self.assertEqual(prepare_chat_notifications(self.engine,self.config),1)
        with Session(self.engine) as db:
            jobs={job.recipient_account_id:job for job in db.scalars(select(ChatNotificationJob))}
            self.assertNotEqual(jobs[self.admin_id].outbox_id,first_outbox)
            self.assertIsNone(jobs[self.admin_id].episode_closed_at)
            self.assertIsNotNone(jobs[self.other].notified_at)
        self.login(self.other)
        self.read(conversation,self.tickets(conversation))
        self.login()
        self.assertEqual(self.client.get('/messages/unread').json['unread_team'],1)

    def test_concurrent_reads_are_per_account_and_idempotent_across_sessions(self):
        conversation,message=self.thread()
        clients=[self.app.test_client() for _ in range(3)]
        for client,reader in zip(clients,(self.admin_id,self.admin_id,self.other)):
            self.login(reader,client=client)
        tickets=[self.tickets(conversation,client=client) for client in clients]
        with ThreadPoolExecutor(max_workers=3) as pool:
            responses=list(pool.map(lambda item:self.read(conversation,item[1],client=item[0]),zip(clients,tickets)))
        self.assertEqual([response.status_code for response in responses],[200,200,200])
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(ChatReaderReceipt)),2)
            self.assertEqual(db.scalar(select(func.count()).select_from(AuditEvent).where(AuditEvent.action=='chat.message_read')),2)

    def test_deleting_a_thread_removes_individual_receipts_and_old_tickets_stay_invalid(self):
        conversation,_=self.thread()
        self.login()
        tickets=self.tickets(conversation)
        self.read(conversation,tickets)
        self.assertEqual(self.erase(conversation).status_code,302)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(ChatReaderReceipt)),0)
            self.assertEqual(db.scalar(select(func.count()).select_from(ChatMessage)),0)
        self.assertEqual(self.read(conversation,tickets).status_code,403)

    def test_team_replies_have_one_personal_recipient_even_when_the_author_is_admin(self):
        conversation,_=self.thread()
        owner=self.participant
        self.login()
        self.send(conversation,body='Team reply from a superadmin')
        with Session(self.engine) as db:
            reply=db.scalar(select(ChatMessage).where(ChatMessage.conversation_id==conversation).order_by(ChatMessage.id.desc()))
            self.assertFalse(reply.individual_team_reads)
        self.login(owner)
        self.assertEqual(self.client.get('/messages/unread').json['unread_own'],1)
        self.read(conversation,self.tickets(conversation))
        self.assertEqual(self.client.get('/messages/unread').json['unread_own'],0)

    def test_populated_upgrade_preserves_known_reader_without_crediting_everyone(self):
        conversation,message=self.thread()
        self.login()
        self.read(conversation,self.tickets(conversation))
        unknown_conversation,unknown_message=self.thread('system_admin')
        self.login()
        self.read(unknown_conversation,self.tickets(unknown_conversation))
        with Session(self.engine) as db:
            db.scalar(select(ChatReceipt).where(ChatReceipt.message_id==unknown_message)).read_by_account_id=None
            db.commit()
        normal_conversation,normal_message=self.thread('participant')
        self.login()
        self.read(normal_conversation,self.tickets(normal_conversation))
        directory=self.directory/'legacy-individual-reads';directory.mkdir()
        engine=make_engine({**self.config,'data_dir':str(directory)})
        self.addCleanup(engine.dispose)
        with self.engine.connect() as source,engine.connect() as conn:
            raw=conn.connection.driver_connection;raw.execute('PRAGMA foreign_keys=OFF')
            with conn.begin():
                config=migration_config();config.attributes['connection']=conn
                command.upgrade(config,'0016')
                names=[row[0] for row in source.exec_driver_sql("SELECT name FROM sqlite_master WHERE type='table' AND name NOT IN ('alembic_version','sqlite_sequence','nfc_reader_links','nfc_enrollments','kiosk_credentials','enrollment_credentials','chat_reader_receipts')")]
                names = [name for name in names if name not in ('training_checklists', 'training_practices', 'activity_log_entries', 'instruction_appointments', 'instruction_bookings')]
                for name in names:conn.execute(Table(name,MetaData(),autoload_with=conn).delete())
                for name in names:
                    table=Table(name,MetaData(),autoload_with=conn)
                    rows=[{key:value for key,value in dict(row).items() if key in table.c}
                          for row in source.execute(select(Table(name,MetaData(),autoload_with=source))).mappings()]
                    if rows:conn.execute(table.insert(),rows)
            raw.execute('PRAGMA foreign_keys=ON')
        with engine.connect() as conn:
            before={name:conn.exec_driver_sql(f'SELECT * FROM "{name}" ORDER BY 1').all() for name in names}
        migrate(engine);migrate(engine)
        self.assertEqual(check_database(engine),'0026')
        with engine.connect() as conn:
            for name in names:
                after=conn.exec_driver_sql(f'SELECT * FROM "{name}" ORDER BY 1').all()
                if name == 'training_versions':
                    self.assertTrue(all(not row[-1] for row in after))
                    after = [tuple(row[:-1]) for row in after]
                if name=='chat_messages':after=[tuple(row[:-1]) for row in after]
                self.assertEqual(after,before[name])
            self.assertFalse(conn.exec_driver_sql('PRAGMA foreign_key_check').first())
        with Session(engine) as db:
            self.assertEqual([(row.message_id,row.account_id) for row in db.scalars(select(ChatReaderReceipt))],[(message,self.admin_id)])
            member=db.scalar(select(ConversationMember).where(ConversationMember.conversation_id==conversation,ConversationMember.member_kind=='contact'))
            self.assertEqual(unread_messages(db,member.id,self.admin_id),[])
            self.assertEqual([m.id for m in unread_messages(db,member.id,self.other)],[message])
            self.assertFalse(db.get(ChatMessage,normal_message).individual_team_reads)

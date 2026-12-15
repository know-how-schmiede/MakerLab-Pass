"""Synthetic external evidence and mail: real transactions, fake SMTP only."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import io
import json
from pathlib import Path
import smtplib
import ssl
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

from sqlalchemy import event, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from alembic import command
from makerlab_pass.database import make_engine, migrate, migration_config, check_database

import test_accounts as accounts
import test_training as training
from makerlab_pass import create_app
from makerlab_pass.certificate_models import Activity, ActivityRequirement, Certificate, MailOutbox, NotificationJob
from makerlab_pass.certificate_routes import activity_status
from makerlab_pass.models import AuditEvent, SystemSetting, UserAccount
from makerlab_pass.notifications import (DEFAULT_RULE, RULE_KEY, SMTP_KEY, decrypt, effective_mail, encrypt,
    prepare_reminders, read_setting, send_outbox, write_setting)
from makerlab_pass.permissions import POLICY_KEY, default_policy
from makerlab_pass.training import today
from makerlab_pass.training_models import Training, TrainingRecord

MAIL = "/admin/settings/email"
NOW = datetime(2026, 12, 4, 10, 0, tzinfo=ZoneInfo("Europe/Berlin"))


class CertificatesMailTest(unittest.TestCase):
    setUp = accounts.AccountsTest.setUp
    add_account = accounts.AccountsTest.add_account
    login = accounts.AccountsTest.login
    post = training.TrainingTest.post
    setup_course = training.TrainingTest.setup_course

    def smtp_form(self, revision=0, **changes):
        return {"action": "smtp", "revision": str(revision), "host": "smtp.example.edu", "port": "587",
            "transport": "starttls", "username": "synthetic", "password": "synthetic-mail-secret",
            "from_address": "makerlab@example.edu", "from_name": "MakerLab Pass", "reply_to": "", **changes}

    def save_smtp(self):
        self.login()
        self.assertEqual(self.post(MAIL, self.smtp_form()).status_code, 302)

    def enable_smtp(self):
        self.save_smtp()
        self.assertEqual(self.post(MAIL, {"action": "test", "revision": "1"}).status_code, 302)
        with patch("makerlab_pass.notifications.smtp_deliver"):
            self.assertEqual(send_outbox(self.engine, self.config), 1)
        self.assertEqual(self.post(MAIL, {"action": "enable", "revision": "1"}).status_code, 302)

    def rule(self, **changes):
        with Session(self.engine) as db:
            write_setting(db, RULE_KEY, {"revision": 1, "global": {**DEFAULT_RULE, "enabled": True,
                "thresholds": [30, 7, 1], **changes}, "overrides": {}})
            db.commit()

    def record(self, account_id, course, days=5):
        with Session(self.engine) as db:
            person_id = db.get(UserAccount, account_id).person_id
            row = TrainingRecord(person_id=person_id, training_id=course["module"], training_version_id=course["version"],
                completion_type="in_person", completed_on=NOW.date() - timedelta(days=30),
                expires_on=NOW.date() + timedelta(days=days), confirmed_by_account_id=self.admin_id)
            db.add(row)
            db.commit()
            return row.id

    def upload(self, participant, course, practice=True):
        with Session(self.engine) as db:
            module = db.get(Training, course["module"])
            module.external_certificates_allowed = True
            module.external_requires_practice = practice
            db.commit()
        self.login(participant)
        pdf = Path("tests/fixtures/training-reading-two-pages.pdf").read_bytes()
        response = self.post("/certificates/upload", {"version_id": str(course["version"]), "file": (io.BytesIO(pdf), "synthetic.pdf")})
        self.assertEqual(response.status_code, 302)
        with Session(self.engine) as db:
            return db.scalar(select(Certificate.id).order_by(Certificate.id.desc()))

    def accept(self, certificate_id):
        self.login()
        return self.post(f"/admin/certificates/{certificate_id}", {"action": "accept",
            "completed_on": today().isoformat(), "expires_on": (today()+timedelta(days=30)).isoformat()})

    def test_smtp_encrypted_password_blank_keep_remove_and_never_rendered(self):
        self.save_smtp()
        with Session(self.engine) as db:
            saved = read_setting(db, SMTP_KEY)
            original = saved["secret_ciphertext"]
            self.assertNotIn("synthetic-mail-secret", json.dumps(saved))
            self.assertEqual(decrypt(self.config, original), "synthetic-mail-secret")
        self.assertNotIn(original, self.client.get(MAIL).text)
        self.assertNotIn("synthetic-mail-secret", self.client.get(MAIL).text)
        self.post(MAIL, self.smtp_form(1, password=""))
        with Session(self.engine) as db:
            self.assertEqual(read_setting(db, SMTP_KEY)["secret_ciphertext"], original)
        self.post(MAIL, self.smtp_form(2, password="", username="", remove_password="yes"))
        with Session(self.engine) as db:
            self.assertEqual(read_setting(db, SMTP_KEY)["secret_ciphertext"], "")
            self.assertNotIn("synthetic-mail-secret", " ".join(db.scalars(select(AuditEvent.changes_json).where(AuditEvent.changes_json.is_not(None)))))

    def test_only_system_admin_can_configure_smtp_csrf_and_stale_forms(self):
        for role in ("participant", "hiwi", "staff", "admin"):
            self.login(self.add_account(role))
            self.assertEqual(self.post(MAIL, self.smtp_form()).status_code, 403)
        self.save_smtp()
        self.assertEqual(self.post(MAIL, self.smtp_form()).status_code, 409)
        self.assertEqual(self.client.post(MAIL, data=self.smtp_form(1)).status_code, 400)

    def test_smtp_test_gate_changes_disable_and_workers_reload_database(self):
        self.save_smtp()
        self.post(MAIL, {"action": "enable", "revision": "1"})
        with Session(self.engine) as db:
            self.assertEqual(effective_mail(db, self.config)["transport"], "disabled")
        self.post(MAIL, {"action": "test", "revision": "1"})
        with patch("makerlab_pass.notifications.smtp_deliver") as smtp:
            self.assertEqual(send_outbox(self.engine, self.config), 1)
            self.assertEqual(smtp.call_args.args[1]["password"], "synthetic-mail-secret")
        self.post(MAIL, {"action": "enable", "revision": "1"})
        other_app = create_app(self.config_file)
        try:
            self.assertIn("Create account", other_app.test_client().get("/register").text)
            with Session(self.engine) as db:
                self.assertEqual(effective_mail(db, self.config)["transport"], "starttls")
            self.post(MAIL, self.smtp_form(1, host="other.example.edu", password=""))
            with Session(self.engine) as db:
                self.assertEqual(effective_mail(db, self.config)["transport"], "disabled")
        finally:
            other_app.extensions["makerlab_engine"].dispose()

    def test_tls_transports_require_cert_checks_and_auth_after_starttls(self):
        from email.message import EmailMessage
        from makerlab_pass.notifications import smtp_deliver
        settings = {"host":"smtp.example.edu", "port":587, "transport":"starttls", "username":"test",
            "password":"secret", "from_address":"makerlab@example.edu"}
        with patch("makerlab_pass.notifications.smtplib.SMTP") as smtp:
            smtp_deliver(EmailMessage(), settings)
            client = smtp.return_value
            self.assertTrue(client.starttls.call_args.kwargs["context"].check_hostname)
            methods = [call[0] for call in client.method_calls]
            self.assertLess(methods.index("starttls"), methods.index("login"))
        with patch("makerlab_pass.notifications.smtplib.SMTP_SSL") as smtp:
            smtp_deliver(EmailMessage(), {**settings, "transport":"tls", "port":465})
            self.assertTrue(smtp.call_args.kwargs["context"].check_hostname)

    def test_mail_configuration_validation_and_wrong_key(self):
        self.login()
        for changes in ({"host":"smtp.example\n.edu"}, {"port":"0"}, {"transport":"unknown"},
                        {"from_name":"Name\r\nBcc: other@example.edu"}, {"from_address":"bad"},
                        {"username":"test", "password":""}):
            self.post(MAIL, self.smtp_form(**changes))
            with Session(self.engine) as db:
                self.assertIsNone(read_setting(db, SMTP_KEY))
        with self.assertRaises(ValueError):
            decrypt({**self.config,"secret_key":"other-secret"}, encrypt(self.config,"secret"))

    def test_plain_relay_test_gate_both_workers_and_return_to_tls(self):
        from makerlab_pass.account_mail import send_mail
        self.login()
        self.assertEqual(self.post(MAIL, self.smtp_form(transport="plain", port="25",
            username="", password="")).status_code, 302)
        with Session(self.engine) as db:
            saved = read_setting(db, SMTP_KEY)
            self.assertEqual((saved["transport"], saved["secret_ciphertext"], saved["enabled"]), ("plain", "", False))
        self.post(MAIL, {"action": "enable", "revision": "1"})
        with Session(self.engine) as db:
            self.assertFalse(read_setting(db, SMTP_KEY)["enabled"])
        self.post(MAIL, {"action": "test", "revision": "1"})
        with patch("smtplib.SMTP") as smtp, patch("smtplib.SMTP_SSL") as direct_tls:
            self.assertEqual(send_outbox(self.engine, self.config), 1)
            smtp.assert_called_once_with(host="smtp.example.edu", port=25, timeout=20)
            smtp.return_value.starttls.assert_not_called()
            smtp.return_value.login.assert_not_called()
            smtp.return_value.send_message.assert_called_once()
            direct_tls.assert_not_called()
        with Session(self.engine) as db:
            self.assertEqual(read_setting(db, SMTP_KEY)["last_test_result"], "accepted")
        self.post(MAIL, {"action": "enable", "revision": "1"})
        participant = self.add_account()
        with Session(self.engine) as db:
            address = db.get(UserAccount, participant).email_normalized
        self.post("/password/forgot", {"email": address})
        with patch("smtplib.SMTP") as smtp, patch("smtplib.SMTP_SSL") as direct_tls:
            self.assertEqual(send_mail(self.engine, self.config), 1)
            smtp.return_value.starttls.assert_not_called()
            smtp.return_value.login.assert_not_called()
            smtp.return_value.send_message.assert_called_once()
            direct_tls.assert_not_called()
        self.post(MAIL, self.smtp_form(1, transport="starttls", username="", password=""))
        with Session(self.engine) as db:
            saved = read_setting(db, SMTP_KEY)
            self.assertEqual((saved["transport"], saved["enabled"], saved["last_test_result"]),
                ("starttls", False, "not tested"))

    def test_plain_relay_requires_explicit_credential_removal(self):
        self.save_smtp()
        self.post(MAIL, self.smtp_form(1, transport="plain", username="", password=""))
        with Session(self.engine) as db:
            self.assertEqual(read_setting(db, SMTP_KEY)["transport"], "starttls")
        response = self.post(MAIL, self.smtp_form(1, transport="plain", username="", password="",
            remove_password="yes"))
        self.assertEqual(response.status_code, 302)
        with Session(self.engine) as db:
            saved = read_setting(db, SMTP_KEY)
            self.assertEqual((saved["transport"], saved["secret_ciphertext"]), ("plain", ""))
        for changes in ({"username": "test", "password": "secret"}, {"username": "", "password": "secret"}):
            self.post(MAIL, self.smtp_form(2, transport="plain", **changes))
            with Session(self.engine) as db:
                self.assertEqual(read_setting(db, SMTP_KEY)["revision"], 2)

    def test_tls_failure_never_falls_back_to_plain_or_sends_mail(self):
        from email.message import EmailMessage
        from makerlab_pass.notifications import smtp_deliver
        with patch("smtplib.SMTP") as smtp:
            smtp.return_value.starttls.side_effect = ssl.SSLCertVerificationError("synthetic expired certificate")
            with self.assertRaises(ssl.SSLCertVerificationError):
                smtp_deliver(EmailMessage(), {"host": "smtp.example.edu", "port": 25,
                    "transport": "starttls", "from_address": "makerlab@example.edu"})
            smtp.assert_called_once()
            smtp.return_value.send_message.assert_not_called()
            smtp.return_value.login.assert_not_called()

    def test_plain_credentials_are_also_rejected_by_both_workers(self):
        from email.message import EmailMessage
        from makerlab_pass.account_mail import send_mail
        from makerlab_pass.notifications import smtp_deliver
        settings = {"transport": "plain", "host": "smtp.example.edu", "port": 25,
            "from_address": "makerlab@example.edu", "username": "test", "password": "secret"}
        self.post("/register", accounts.AccountsTest.registration(self))
        with patch("smtplib.SMTP") as smtp:
            with self.assertRaises(smtplib.SMTPNotSupportedError):
                smtp_deliver(EmailMessage(), settings)
            self.assertEqual(send_mail(self.engine, {**self.config, "account_mail": settings}), 0)
            smtp.assert_not_called()

    def test_public_login_has_bilingual_spam_notice_before_credentials(self):
        page = self.client.get("/login")
        self.assertEqual(page.status_code, 200)
        self.assertIn('role="note"', page.text)
        self.assertIn('lang="de"', page.text)
        self.assertIn("Spam- oder Junkordner", page.text)
        self.assertIn("confirmation emails and password reset links", page.text)
        self.assertLess(page.text.index('id="login-mail-notice-title"'), page.text.index('name="password"'))

    def test_smtp_audit_failure_rolls_back_configuration(self):
        self.login()
        def fail(_conn, _cursor, statement, _parameters, _context, _many):
            if statement.startswith("INSERT INTO audit_events"):
                raise OperationalError(statement, {}, Exception("synthetic failure"))
        app_engine = self.app.extensions["makerlab_engine"]
        event.listen(app_engine, "before_cursor_execute", fail)
        try:
            self.assertEqual(self.post(MAIL, self.smtp_form()).status_code, 503)
        finally:
            event.remove(app_engine, "before_cursor_execute", fail)
        with Session(self.engine) as db:
            self.assertIsNone(read_setting(db, SMTP_KEY))

    def test_planner_concurrency_urgent_stage_dedup_and_longer_replacement(self):
        self.enable_smtp()
        self.rule()
        participant = self.add_account()
        course = self.setup_course()
        self.record(participant, course, days=5)
        with patch("makerlab_pass.notifications.local_now", return_value=NOW):
            with ThreadPoolExecutor(max_workers=2) as pool:
                self.assertEqual(sum(pool.map(lambda _: prepare_reminders(self.engine,self.config), range(2))), 1)
            self.assertEqual(prepare_reminders(self.engine, self.config), 0)
            with Session(self.engine) as db:
                job = db.scalar(select(NotificationJob))
                self.assertEqual(job.threshold_days, 7)
            self.record(participant,course, days=100)
            with patch("makerlab_pass.notifications.smtp_deliver") as smtp:
                self.assertEqual(send_outbox(self.engine, self.config), 0)
                smtp.assert_not_called()
            with Session(self.engine) as db:
                self.assertEqual(db.get(MailOutbox,job.outbox_id).status,"cancelled")

    def test_disabled_rules_blocked_unverified_expired_and_time_window(self):
        self.enable_smtp()
        self.rule(send_after="11:00")
        course = self.setup_course()
        for status, verified, days in (("blocked",True,5),("active",False,5),("active",True,-1),("active",True,5)):
            self.record(self.add_account(status=status,verified=verified),course,days)
        with patch("makerlab_pass.notifications.local_now", return_value=NOW):
            self.assertEqual(prepare_reminders(self.engine,self.config),0)
        self.rule(enabled=False)
        with patch("makerlab_pass.notifications.local_now", return_value=NOW):
            self.assertEqual(prepare_reminders(self.engine,self.config),0)

    def test_outbox_retry_limit_lease_and_cancel_email_change(self):
        self.enable_smtp()
        self.rule()
        participant=self.add_account()
        self.record(participant,self.setup_course())
        with patch("makerlab_pass.notifications.local_now",return_value=NOW):
            prepare_reminders(self.engine,self.config)
            with patch("makerlab_pass.notifications.smtp_deliver",side_effect=smtplib.SMTPException("secret response")):
                for attempt in range(5):
                    with Session(self.engine) as db:
                        item=db.scalar(select(MailOutbox).where(MailOutbox.template_key=="expiry"))
                        item.next_attempt_at=0
                        item_id=item.id
                        db.commit()
                    self.assertEqual(send_outbox(self.engine,self.config),0)
            with Session(self.engine) as db:
                item=db.get(MailOutbox,item_id)
                self.assertEqual((item.status,item.attempt_count,item.last_error_code),("failed",5,"delivery_failed"))
            self.post(MAIL,{"action":"retry","kind":"outbox","item_id":str(item.id)})
            with Session(self.engine) as db:
                db.get(UserAccount,participant).email_normalized="changed@example.edu"
                db.commit()
            with patch("makerlab_pass.notifications.smtp_deliver") as smtp:
                self.assertEqual(send_outbox(self.engine,self.config),0)
                smtp.assert_not_called()

    def test_two_senders_claim_once_stable_message_id_and_no_lock_during_smtp(self):
        self.enable_smtp()
        self.rule()
        self.record(self.add_account(),self.setup_course())
        messages=[]
        def deliver(message,_settings):
            with Session(self.engine.execution_options(sqlite_immediate=True)) as db:
                db.add(AuditEvent(action="synthetic.smtp_without_write_lock"))
                db.commit()
            messages.append(message)
        with patch("makerlab_pass.notifications.local_now",return_value=NOW),patch("makerlab_pass.notifications.smtp_deliver",side_effect=deliver):
            prepare_reminders(self.engine,self.config)
            with ThreadPoolExecutor(max_workers=2) as pool:
                self.assertEqual(sum(pool.map(lambda _:send_outbox(self.engine,self.config),range(2))),1)
        self.assertEqual(len(messages),1)
        self.assertIn("/training#training-",messages[0].get_content())
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(MailOutbox.message_id).where(MailOutbox.template_key=="expiry")),messages[0]["Message-ID"])

    def test_certificate_review_practice_record_then_delete_and_access_denied(self):
        course=self.setup_course()
        participant=self.add_account()
        identifier=self.upload(participant,course)
        self.assertIsNotNone(identifier)
        self.login(self.add_account())
        self.assertEqual(self.client.get(f"/certificates/{identifier}/file").status_code,403)
        self.assertEqual(self.client.get(f"/certificates/{identifier}/delete").status_code,403)
        self.assertEqual(self.accept(identifier).status_code,302)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingRecord.id)))
        self.post(f"/admin/certificates/{identifier}",{"action":"practice","confirmed":"yes"})
        with Session(self.engine) as db:
            record=db.scalar(select(TrainingRecord))
            self.assertEqual(record.completion_type,"external_certificate")
        self.login(participant)
        self.assertIn("External certificate",self.client.get("/training").text)
        self.assertEqual(self.client.get(f"/certificates/{identifier}/delete").status_code,200)
        self.assertEqual(self.post(f"/certificates/{identifier}/delete",{"confirmed":"yes"}).status_code,302)
        self.assertEqual(self.client.get(f"/certificates/{identifier}/file").status_code,404)
        with Session(self.engine) as db:
            self.assertIsNotNone(db.get(TrainingRecord,record.id).revoked_at)
            self.assertIsNone(db.get(Certificate,identifier).data)

    def test_certificate_accept_without_practice_reject_reason_and_no_self_review(self):
        course=self.setup_course()
        identifier=self.upload(self.admin_id,course,practice=False)
        self.assertEqual(self.accept(identifier).status_code,403)
        participant=self.add_account()
        identifier=self.upload(participant,course,practice=False)
        self.accept(identifier)
        with Session(self.engine) as db:
            self.assertIsNotNone(db.scalar(select(TrainingRecord.id)))
        self.assertEqual(self.accept(identifier).status_code,409)
        second=self.upload(participant,course)
        self.login()
        self.post(f"/admin/certificates/{second}",{"action":"reject","reason":""})
        with Session(self.engine) as db:
            self.assertEqual(db.get(Certificate,second).review_status,"pending")
        self.post(f"/admin/certificates/{second}",{"action":"reject","reason":"Wrong module"})
        self.login(participant)
        self.assertIn("Wrong module",self.client.get("/certificates").text)

    def test_certificate_upload_rejects_bad_encrypted_and_policy_disabled(self):
        course=self.setup_course()
        participant=self.add_account()
        self.login(participant)
        self.assertEqual(self.post("/certificates/upload",{"version_id":str(course['version']),"file":(io.BytesIO(b'%PDF-bad'),'test.pdf')}).status_code,403)
        with Session(self.engine) as db:
            db.get(Training,course['module']).external_certificates_allowed=True
            db.commit()
        for data in (b'%PDF-bad',Path('tests/fixtures/training-reading-encrypted.pdf').read_bytes()):
            self.assertEqual(self.post("/certificates/upload",{"version_id":str(course['version']),"file":(io.BytesIO(data),'test.pdf')}).status_code,302)
            with Session(self.engine) as db:
                self.assertIsNone(db.scalar(select(Certificate.id)))

    def test_activity_all_requirements_account_state_and_replacement(self):
        first=self.setup_course(code='first');second=self.setup_course(code='second')
        participant=self.add_account()
        for course in (first,second):self.record(participant,course,days=100)
        with Session(self.engine) as db:
            activity=Activity(name='Synthetic use',usage_mode='supervised')
            db.add(activity);db.flush()
            db.add_all([ActivityRequirement(activity_id=activity.id,training_id=course['module']) for course in (first,second)])
            db.commit()
            account=db.get(UserAccount,participant)
            self.assertTrue(activity_status(db,account,activity)['allowed'])
            account.status='blocked'
            self.assertFalse(activity_status(db,account,activity)['allowed'])
            account.status='active'
            record=db.scalar(select(TrainingRecord).where(TrainingRecord.training_id==first['module']))
            record.revoked_at='synthetic-revocation';db.flush()
            self.assertFalse(activity_status(db,account,activity)['allowed'])

    def test_expiry_filters_longest_record_and_data_boundaries(self):
        self.login()
        participant=self.add_account()
        course=self.setup_course()
        self.record(participant,course,days=5)
        self.record(participant,course,days=100)
        response=self.client.get('/expiry?scope=team&status=all')
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.text.count('Synthetic training</h3>'),1)
        self.login(participant)
        self.assertEqual(self.client.get('/expiry?scope=team').status_code,403)
        self.assertEqual(self.client.get('/expiry?status=all').status_code,200)
        self.assertEqual(self.client.get('/admin/certificates').status_code,403)

    def test_new_configurable_rights_fail_closed_and_revocation_applies_immediately(self):
        admin=self.add_account('admin')
        with Session(self.engine) as db:
            policy=default_policy()
            for role in policy:
                for key in list(policy[role]):
                    if key.startswith(('certificates.','notifications.','activities.','expiry.','mail.retry')):
                        del policy[role][key]
            write_setting(db,POLICY_KEY,{'revision':1,'roles':policy});db.commit()
        self.login(admin)
        for path in ('/admin/certificates','/admin/settings/certificates','/admin/settings/activities','/expiry?scope=team'):
            self.assertEqual(self.client.get(path).status_code,403)
        self.assertEqual(self.post(MAIL,{'action':'retry','kind':'outbox','item_id':'1'}).status_code,403)

    def test_all_new_pages_render_and_global_override_rules_are_separate(self):
        self.setup_course()
        self.login()
        for path in (MAIL,'/admin/settings/certificates','/admin/settings/activities','/certificates','/admin/certificates','/expiry?scope=team'):
            self.assertEqual(self.client.get(path).status_code,200,path)
        form={'action':'rule','revision':'0','training_id':'0','enabled':'yes','thresholds':'30, 7, 1','send_after':'08:00','timezone':'Europe/Berlin'}
        self.post(MAIL,form)
        self.login(self.add_account('admin'))
        self.assertEqual(self.post(MAIL,{**form,'revision':'1'}).status_code,403)
        self.assertEqual(self.post(MAIL,{**form,'revision':'1','training_id':'1'}).status_code,302)
        with Session(self.engine) as db:
            self.assertIn('1',read_setting(db,RULE_KEY)['overrides'])

    def test_migration_from_populated_0006_preserves_records_and_foreign_keys(self):
        legacy_dir=self.directory/'legacy';legacy_dir.mkdir()
        engine=make_engine({**self.config,'data_dir':str(legacy_dir)})
        try:
            config=migration_config()
            with engine.begin() as conn:
                config.attributes['connection']=conn
                command.upgrade(config,'0006')
                conn.execute(text("INSERT INTO people(id,first_name,last_name,person_group) VALUES(1,'Synthetic','Legacy','student')"))
                conn.execute(text("INSERT INTO trainings(id,code,status) VALUES(1,'legacy','active')"))
                conn.execute(text("INSERT INTO training_versions(id,training_id,language_code,version_number,title,description,contact,status,validity_days,requires_quiz,pass_percent,requires_practice,requires_staff_confirmation,edit_revision) VALUES(1,1,'en',1,'Legacy','','','published',365,0,100,0,0,1)"))
                conn.execute(text("INSERT INTO training_records(id,person_id,training_id,training_version_id,completion_type,completed_on,expires_on,revocation_reason) VALUES(1,1,1,1,'in_person','2026-01-01','2027-01-01','')"))
            migrate(engine);migrate(engine)
            self.assertEqual(check_database(engine),'0026')
            with Session(engine) as db:
                record=db.get(TrainingRecord,1)
                self.assertEqual(record.completion_type,'in_person')
                self.assertIsNone(record.certificate_id)
                self.assertFalse(db.get(Training,1).external_certificates_allowed)
                self.assertFalse(db.execute(text('PRAGMA foreign_key_check')).all())
        finally:
            engine.dispose()

    def test_certificate_delete_audit_failure_preserves_file_and_credit(self):
        course=self.setup_course()
        participant=self.add_account()
        identifier=self.upload(participant,course,practice=False)
        self.accept(identifier)
        self.login(participant)
        def fail(_conn,_cursor,statement,_parameters,_context,_many):
            if statement.startswith('INSERT INTO audit_events'):
                raise OperationalError(statement,{},Exception('synthetic failure'))
        engine=self.app.extensions['makerlab_engine'];event.listen(engine,'before_cursor_execute',fail)
        try:
            self.assertEqual(self.post(f'/certificates/{identifier}/delete',{'confirmed':'yes'}).status_code,503)
        finally:
            event.remove(engine,'before_cursor_execute',fail)
        with Session(self.engine) as db:
            self.assertIsNotNone(db.get(Certificate,identifier).data)
            self.assertIsNone(db.scalar(select(TrainingRecord)).revoked_at)

    def test_certificate_renderer_rechecks_account_and_policy_after_releasing_write_lock(self):
        course=self.setup_course();participant=self.add_account()
        with Session(self.engine) as db:
            db.get(Training,course['module']).external_certificates_allowed=True;db.commit()
        self.login(participant)
        def policy_changed(_data):
            with Session(self.engine.execution_options(sqlite_immediate=True)) as db:
                module=db.get(Training,course['module'])
                module.external_certificates_allowed=False;module.settings_revision+=1;db.commit()
            return []
        with patch('makerlab_pass.certificate_routes.render_pdf',side_effect=policy_changed):
            response=self.post('/certificates/upload',{'version_id':str(course['version']),'file':(io.BytesIO(b'%PDF-synthetic'),'test.pdf')})
        self.assertEqual(response.status_code,409)
        with Session(self.engine) as db:self.assertIsNone(db.scalar(select(Certificate.id)))

    def test_activity_settings_post_and_invalid_parameters_never_grant_empty_requirements(self):
        course=self.setup_course();self.login()
        form={'activity_id':'0','name':'Synthetic activity','equipment':'Test','usage_mode':'independent','active':'yes','training_ids':str(course['module'])}
        self.assertEqual(self.post('/admin/settings/activities',form).status_code,302)
        with Session(self.engine) as db:
            activity=db.scalar(select(Activity));activity_id=activity.id
            self.assertEqual(db.scalar(select(ActivityRequirement.training_id)),course['module'])
        self.post('/admin/settings/activities',{**form,'activity_id':str(activity_id),'revision':'1','training_ids':[]})
        with Session(self.engine) as db:self.assertEqual(db.get(Activity,activity_id).revision,1)
        self.assertEqual(self.post('/admin/settings/certificates',{'training_id':'invalid'}).status_code,400)
        self.assertEqual(self.post('/certificates/upload',{'version_id':'invalid'}).status_code,400)

    def test_cancelled_reminder_can_follow_verified_new_address_but_sent_is_not_replanned(self):
        self.enable_smtp();self.rule();participant=self.add_account();self.record(participant,self.setup_course())
        with patch('makerlab_pass.notifications.local_now',return_value=NOW):
            self.assertEqual(prepare_reminders(self.engine,self.config),1)
            with Session(self.engine) as db:
                db.get(UserAccount,participant).email_normalized='replacement@example.edu';db.commit()
            with patch('makerlab_pass.notifications.smtp_deliver') as smtp:
                self.assertEqual(send_outbox(self.engine,self.config),0);smtp.assert_not_called()
                self.assertEqual(prepare_reminders(self.engine,self.config),1)
                self.assertEqual(send_outbox(self.engine,self.config),1)
                self.assertEqual(smtp.call_args.args[0]['To'],'replacement@example.edu')
                self.assertEqual(prepare_reminders(self.engine,self.config),0)
        with Session(self.engine) as db:self.assertEqual(len(db.scalars(select(NotificationJob)).all()),1)

    def test_deleted_or_revoked_evidence_cancels_pending_reminder(self):
        self.enable_smtp();self.rule();participant=self.add_account()
        record_id=self.record(participant,self.setup_course())
        with patch('makerlab_pass.notifications.local_now',return_value=NOW):
            prepare_reminders(self.engine,self.config)
            with Session(self.engine) as db:db.get(TrainingRecord,record_id).revoked_at='synthetic';db.commit()
            with patch('makerlab_pass.notifications.smtp_deliver') as smtp:
                self.assertEqual(send_outbox(self.engine,self.config),0);smtp.assert_not_called()

    def test_deleting_one_certificate_keeps_longer_valid_replacement_and_account_history(self):
        participant=self.add_account();course=self.setup_course()
        identifier=self.upload(participant,course,practice=False);self.accept(identifier)
        self.record(participant,course,days=100)
        with Session(self.engine) as db:
            activity=Activity(name='Replacement test');db.add(activity);db.flush();activity_id=activity.id
            db.add(ActivityRequirement(activity_id=activity_id,training_id=course['module']));db.commit()
        self.login(participant)
        preview=self.client.get(f'/certificates/{identifier}/delete')
        self.assertIn('No currently eligible activity depends solely',preview.text)
        self.post(f'/certificates/{identifier}/delete',{'confirmed':'yes'})
        with Session(self.engine) as db:
            self.assertTrue(activity_status(db,db.get(UserAccount,participant),db.get(Activity,activity_id))['allowed'])
        self.login()
        self.assertEqual(self.post(f'/admin/accounts/{participant}',{'action':'delete','confirm':'DELETE'}).status_code,409)

    def test_new_certificate_right_granted_and_revoked_in_existing_session(self):
        from test_permissions import PermissionsTest
        course=self.setup_course();hiwi=self.add_account('hiwi');other=self.app.test_client()
        self.login(hiwi,other)
        path='/admin/settings/certificates'
        self.assertEqual(other.get(path).status_code,403)
        self.login()
        form=PermissionsTest.matrix_form(self,[('hiwi','certificates.configure',True)])
        self.assertEqual(self.post('/admin/settings/permissions',form).status_code,302)
        self.assertEqual(other.get(path).status_code,200)
        change={'training_id':str(course['module']),'revision':'1','allowed':'yes','practice':'yes'}
        self.assertEqual(self.post(path,change,other).status_code,302)
        form=PermissionsTest.matrix_form(self,[('hiwi','certificates.configure',False)])
        self.assertEqual(self.post('/admin/settings/permissions',form).status_code,302)
        self.assertEqual(other.get(path).status_code,403)
        self.assertEqual(self.post(path,{**change,'revision':'2'},other).status_code,403)

    def test_unreadable_smtp_secret_does_not_prevent_portal_or_settings_recovery(self):
        self.enable_smtp()
        with Session(self.engine) as db:
            saved=read_setting(db,SMTP_KEY);saved['secret_ciphertext']='damaged';write_setting(db,SMTP_KEY,saved);db.commit()
        self.assertEqual(self.client.get('/portal').status_code,200)
        self.assertEqual(self.client.get(MAIL).status_code,200)
        self.assertEqual(self.post(MAIL,self.smtp_form(1)).status_code,302)
        with Session(self.engine) as db:self.assertEqual(read_setting(db,SMTP_KEY)['last_test_result'],'not tested')

    def test_expiry_file_transport_is_test_only_and_does_not_open_smtp(self):
        self.rule();self.record(self.add_account(),self.setup_course())
        with patch('makerlab_pass.notifications.local_now',return_value=NOW),patch('makerlab_pass.notifications.smtp_deliver') as smtp:
            self.assertEqual(prepare_reminders(self.engine,self.config),1)
            self.assertEqual(send_outbox(self.engine,self.config),1)
            smtp.assert_not_called()
        self.assertEqual(len(list((self.directory/'test-mail').glob('outbox-*.eml'))),1)

    def test_account_mail_worker_uses_backend_smtp_instead_of_local_fallback(self):
        from makerlab_pass.account_mail import send_mail
        self.enable_smtp()
        fresh=self.app.test_client()
        self.post('/register',accounts.AccountsTest.registration(self),fresh)
        with patch('makerlab_pass.account_mail.smtplib.SMTP') as smtp:
            self.assertEqual(send_mail(self.engine,self.config),1)
            self.assertEqual(smtp.call_args.kwargs['host'],'smtp.example.edu')
            smtp.return_value.login.assert_called_once_with('synthetic','synthetic-mail-secret')
            message=smtp.return_value.send_message.call_args.args[0]
            self.assertIn('MakerLab Pass',message['From'])
        self.assertEqual(self.config['account_mail']['transport'],'file')

    def test_unexpired_lease_blocks_second_sender_and_expired_lease_is_recovered(self):
        self.enable_smtp();self.rule();self.record(self.add_account(),self.setup_course())
        with patch('makerlab_pass.notifications.local_now',return_value=NOW),patch('makerlab_pass.notifications.smtp_deliver') as smtp:
            prepare_reminders(self.engine,self.config)
            with Session(self.engine) as db:
                item=db.scalar(select(MailOutbox).where(MailOutbox.template_key=='expiry'))
                item.status='sending';item.lease_token='synthetic';item.lease_until=2**40
                item.attempt_count=1;message_id=item.message_id;item_id=item.id;db.commit()
            self.assertEqual(send_outbox(self.engine,self.config),0);smtp.assert_not_called()
            with Session(self.engine) as db:db.get(MailOutbox,item_id).lease_until=0;db.commit()
            self.assertEqual(send_outbox(self.engine,self.config),1)
            self.assertEqual(smtp.call_args.args[0]['Message-ID'],message_id)

    def test_certificate_list_shows_revoked_credit_despite_completed_review(self):
        participant=self.add_account();course=self.setup_course()
        identifier=self.upload(participant,course,practice=False);self.accept(identifier)
        with Session(self.engine) as db:
            db.scalar(select(TrainingRecord).where(TrainingRecord.certificate_id==identifier)).revoked_at='synthetic';db.commit()
        self.login(participant)
        self.assertIn('Current credit: Revoked',self.client.get('/certificates').text)

    def test_changed_smtp_connection_cancels_old_test_and_allows_new_test_immediately(self):
        self.save_smtp()
        self.post(MAIL,{'action':'test','revision':'1'})
        self.post(MAIL,self.smtp_form(1,host='new.example.edu',password=''))
        self.post(MAIL,{'action':'test','revision':'2'})
        with Session(self.engine) as db:
            items=db.scalars(select(MailOutbox).order_by(MailOutbox.id)).all()
            self.assertEqual([item.status for item in items],['cancelled','queued'])
        with patch('makerlab_pass.notifications.smtp_deliver') as smtp:
            self.assertEqual(send_outbox(self.engine,self.config),1)
            self.assertEqual(smtp.call_args.args[1]['host'],'new.example.edu')


if __name__ == '__main__':
    unittest.main()

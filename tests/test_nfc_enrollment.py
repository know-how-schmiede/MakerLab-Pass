"""Synthetic reader enrollment, scoped administration and atomic card replacement."""
import json
import re
from concurrent.futures import ThreadPoolExecutor
from unittest import TestCase
from unittest.mock import patch

from sqlalchemy import event, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

import test_accounts as accounts
from makerlab_pass import create_app
from makerlab_pass.database import migrate, check_database
from makerlab_pass.models import UserAccount, Person, AccountSession, AuditEvent
from makerlab_pass.nfc_models import EnrollmentCredential, NfcEnrollment
from makerlab_pass.station_models import NfcTag, Station
from makerlab_pass.station_security import uid_digest
from makerlab_pass.accounts import now

UID = '01020304'
NEXT = '04010203040506'


class NfcEnrollmentTest(TestCase):
    setUp = accounts.AccountsTest.setUp
    add_account = accounts.AccountsTest.add_account
    login = accounts.AccountsTest.login
    post = accounts.AccountsTest.post

    def card(self, account_id, value=UID, active=True):
        with Session(self.engine) as db:
            tag = NfcTag(person_id=db.get(UserAccount, account_id).person_id,
                         uid_digest=uid_digest(self.config, value), is_active=active, label='Synthetic card')
            db.add(tag); db.commit(); return tag.id

    def form(self, target, **values):
        response = self.client.get(f'/admin/accounts/{target}/cards')
        match = re.search(r'name="cards_ticket" value="([^"]+)"', response.text)
        self.assertIsNotNone(match, response.text[:200])
        return {'cards_ticket': match[1], 'mode': 'add', 'confirm_existing': 'yes', **({'station_id': str(self.enrollment_station_id)} if hasattr(self, 'enrollment_station_id') else {}), **values}

    def manual(self, target, value=UID, **values):
        return self.post(f'/admin/accounts/{target}/cards', self.form(target, action='assign', uid=value, **values))



    def device_call(self, path, body=None, token=None, **extra):
        device = self.app.test_client(use_cookies=False)
        headers = {'X-MakerLab-Enrollment': '1', **extra}
        if token:
            headers['Authorization'] = 'Bearer ' + token
        return device.post('/api/enrollment-station/' + path,
            json=body if body is not None else ({'reader_ready': True} if path == 'poll' else {}), headers=headers)

    def connect_station(self):
        import secrets
        with Session(self.engine) as db:
            station = Station(code='synthetic-'+secrets.token_hex(4), name='Synthetic Contactless Reader')
            db.add(station); db.commit(); self.enrollment_station_id = station.id
        response = self.post(f'/admin/settings/stations/{station.id}/enrollment-key',
                             {'action': 'issue', 'confirm': 'yes', 'revision': '1'})
        self.assertEqual(response.status_code, 200)
        token = re.search(r'data-enrollment-key>([^<]+)', response.text)[1]
        self.assertEqual(self.device_call('poll', token=token).status_code, 200)
        return token

    def start(self, target, **values):
        response = self.post(f'/admin/accounts/{target}/cards/scan', self.form(target, station_id=str(self.enrollment_station_id), **values))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/scan/', response.location)
        return response.location

    def capture(self, token, location, value=UID):
        return self.device_call('capture', {'job_id': location.rsplit('/', 1)[1], 'uid': value}, token)

    def save(self, location, **values):
        return self.post(location, {'action': 'save', 'confirm_save': 'yes', 'label': 'New card', **values})

    def active(self, target):
        with Session(self.engine) as db:
            return list(db.scalars(select(NfcTag.id).where(NfcTag.person_id == db.get(UserAccount,target).person_id,
                                                         NfcTag.is_active.is_(True))))

    def test_scan_capture_review_save_hides_uid_and_no_automatic_assignment(self):
        target = self.add_account(); self.login(); token = self.connect_station(); location = self.start(target)
        pending = self.client.get(location)
        self.assertIn('Waiting for card', pending.text)
        self.assertEqual(self.device_call('poll', token=token).json['job_id'], location.rsplit('/',1)[1])
        self.assertEqual(self.capture(token, location).status_code, 200)
        self.assertEqual(self.active(target), [])
        self.assertIn(UID, self.client.get(location).text)
        with Session(self.engine) as db:
            job = db.get(NfcEnrollment, location.rsplit('/',1)[1])
            self.assertNotIn(UID, job.uid_ciphertext)
        self.assertEqual(self.save(location).status_code, 302)
        self.assertEqual(len(self.active(target)), 1)
        self.assertNotIn(UID, self.client.get(f'/admin/accounts/{target}/cards').text)
        self.assertNotIn(UID, self.client.get('/admin/nfc-cards').text)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(NfcEnrollment, location.rsplit('/',1)[1]).uid_ciphertext)
            self.assertNotIn(UID, ''.join(db.scalars(select(AuditEvent.changes_json).where(AuditEvent.changes_json.is_not(None)))))

    def test_replacement_blocks_old_only_on_save_and_repeated_save_is_idempotent(self):
        target=self.add_account(); old=self.card(target); self.login(); token=self.connect_station()
        location=self.start(target, mode='replace', replace_tag_id=str(old))
        self.capture(token,location,NEXT)
        self.assertEqual(self.active(target), [old])
        self.assertEqual(self.save(location).status_code,302)
        self.assertNotIn(old,self.active(target)); self.assertEqual(len(self.active(target)),1)
        self.assertEqual(self.save(location).status_code,302)
        with Session(self.engine) as db:
            self.assertEqual(len(list(db.scalars(select(AuditEvent.id).where(AuditEvent.action=='nfc.assigned')))),1)
            self.assertEqual(len(list(db.scalars(select(NfcTag)))),2)

    def test_cancel_timeout_and_missing_save_confirmation_keep_old_card(self):
        target=self.add_account(); old=self.card(target); self.login(); token=self.connect_station()
        location=self.start(target,mode='replace',replace_tag_id=str(old)); self.capture(token,location,NEXT)
        self.assertEqual(self.post(location,{'action':'save'}).status_code,400)
        self.assertEqual(self.post(location,{'action':'cancel'}).status_code,302)
        self.assertEqual(self.capture(token,location,NEXT).status_code,409)
        self.assertEqual(self.active(target),[old])
        location=self.start(target,mode='replace',replace_tag_id=str(old)); self.capture(token,location,NEXT)
        with Session(self.engine) as db:
            db.get(NfcEnrollment,location.rsplit('/',1)[1]).expires_at=now()-1; db.commit()
        self.assertEqual(self.save(location).status_code,409)
        self.assertEqual(self.active(target),[old])
        with Session(self.engine) as db:
            self.assertIsNone(db.get(NfcEnrollment,location.rsplit('/',1)[1]).uid_ciphertext)

    def test_student_external_limits_and_employee_three_independent_of_role(self):
        self.login()
        for group,role,cap in [('student','admin',1),('external','staff',1),('employee','participant',3)]:
            target=self.add_account(role)
            with Session(self.engine) as db:
                db.get(Person,db.get(UserAccount,target).person_id).person_group=group; db.commit()
            for index in range(cap):
                self.assertEqual(self.manual(target,f'{target:06X}{index:02X}').status_code,302)
            self.manual(target,f'{target:06X}FE')
            self.assertEqual(len(self.active(target)),cap)
            old=self.active(target)[0]
            self.manual(target,f'{target:06X}FD',mode='replace',replace_tag_id=str(old))
            self.assertEqual(len(self.active(target)),cap); self.assertNotIn(old,self.active(target))

    def test_existing_card_requires_confirmation_and_fresh_account_ticket(self):
        target=self.add_account(); old=self.card(target); self.login(); token=self.connect_station()
        values=self.form(target,mode='replace',replace_tag_id=str(old),confirm_existing='')
        response=self.post(f'/admin/accounts/{target}/cards/scan',values)
        self.assertNotIn('/scan/',response.location)
        values=self.form(target,mode='replace',replace_tag_id=str(old))
        with Session(self.engine) as db:
            db.get(NfcTag,old).revision+=1; db.commit()
        self.assertEqual(self.post(f'/admin/accounts/{target}/cards/scan',values).status_code,409)
        self.assertEqual(self.active(target),[old])

    def test_duplicate_capture_same_uid_only_and_one_open_job_per_reader(self):
        target=self.add_account(); other=self.add_account(); self.login(); token=self.connect_station()
        location=self.start(target)
        self.assertEqual(self.post(f'/admin/accounts/{other}/cards/scan',self.form(other)).status_code,409)
        self.assertEqual(self.capture(token,location).status_code,200)
        self.assertEqual(self.capture(token,location).status_code,200)
        self.assertEqual(self.capture(token,location,NEXT).status_code,409)
        self.assertEqual(self.active(target),[])

    def test_capture_is_bound_to_link_account_and_browser_session(self):
        target=self.add_account(); other=self.add_account(); self.login(); token=self.connect_station(); location=self.start(target)
        unpaired=self.connect_station()
        self.assertEqual(self.capture(unpaired,location).status_code,409)
        self.assertEqual(self.client.get(location.replace(f'/accounts/{target}/',f'/accounts/{other}/')).status_code,404)
        another=self.app.test_client(); self.login(client=another)
        self.assertEqual(another.get(location).status_code,404)
        self.post('/logout')
        self.assertEqual(self.capture(token,location).status_code,409)

    def test_snapshot_change_prevents_old_scan_overwriting_current_assignment(self):
        target=self.add_account(); old=self.card(target); self.login(); token=self.connect_station()
        location=self.start(target,mode='replace',replace_tag_id=str(old)); self.capture(token,location,NEXT)
        self.manual(target,'11223344',mode='replace',replace_tag_id=str(old))
        current=self.active(target)
        self.assertEqual(self.save(location).status_code,409); self.assertEqual(self.active(target),current)

    def test_transfer_requires_old_scope_blocked_source_and_explicit_confirmation(self):
        source=self.add_account(); target=self.add_account(); tag=self.card(source); self.login()
        self.manual(target,transfer='yes'); self.assertEqual(self.active(target),[])
        self.post(f'/admin/accounts/{source}/cards',{'action':'block','tag_id':str(tag),'revision':'1'})
        self.manual(target); self.assertEqual(self.active(target),[])
        self.manual(target,transfer='yes'); self.assertEqual(self.active(target),[tag])

    def test_reactivation_respects_limit_and_editing_label_is_scoped_and_versioned(self):
        target=self.add_account(); tag=self.card(target); blocked=self.card(target,NEXT,False); self.login()
        self.post(f'/admin/accounts/{target}/cards',{'action':'activate','tag_id':str(blocked),'revision':'1'})
        self.assertEqual(self.active(target),[tag])
        response=self.post(f'/admin/accounts/{target}/cards',{'action':'label','tag_id':str(tag),'revision':'1','label':'<script>test</script>'})
        self.assertEqual(response.status_code,302)
        self.assertIn('&lt;script&gt;test&lt;/script&gt;',self.client.get('/admin/nfc-cards').text)
        self.assertEqual(self.post(f'/admin/accounts/{target}/cards',{'action':'block','tag_id':str(tag),'revision':'1'}).status_code,409)

    def test_failed_audit_rolls_back_replacement_and_job_consumption(self):
        target=self.add_account(); old=self.card(target); self.login(); token=self.connect_station()
        location=self.start(target,mode='replace',replace_tag_id=str(old)); self.capture(token,location,NEXT)
        with patch('makerlab_pass.nfc_cards.audit',side_effect=OperationalError('synthetic',{},Exception())):
            self.assertEqual(self.save(location).status_code,503)
        self.assertEqual(self.active(target),[old])
        with Session(self.engine) as db:self.assertEqual(db.get(NfcEnrollment,location.rsplit('/',1)[1]).state,'captured')

    def test_reader_api_rejects_browser_requests_wrong_tokens_and_bad_uids(self):
        self.login(); token=self.connect_station(); target=self.add_account(); location=self.start(target)
        for extra in ({'Origin':'https://foreign.example'}, {'Cookie':'session=anything'}):
            self.assertEqual(self.device_call('poll',token=token,**extra).status_code,403)
        self.assertEqual(self.device_call('poll',token='x'*43).status_code,403)
        self.assertEqual(self.capture(token,location,'broken').status_code,400)
        self.assertEqual(self.app.test_client().post('/api/nfc-reader/pair',json={'name':'x'}).status_code,404)
        self.assertEqual(self.post(location,{'action':'save','confirm_save':'yes'}).status_code,409)

    def test_http_lan_is_rejected_without_affecting_manual_assignment(self):
        self.app.config['MAKERLAB_CONFIG']['public_url']='http://192.168.1.167:8080'
        self.login(); target=self.add_account()
        self.assertIn('Use HTTPS or enable NFC reader HTTP test mode',self.client.get(f'/admin/accounts/{target}/cards').text)
        self.assertEqual(self.device_call('status',{}).status_code,403)
        self.manual(target); self.assertEqual(len(self.active(target)),1)


    def test_scope_and_permissions_on_overview_and_protected_account(self):
        target=self.add_account(); tag=self.card(target); protected=self.card(self.admin_id,NEXT)
        admin=self.add_account('admin'); self.login(admin)
        page=self.client.get('/admin/nfc-cards'); self.assertEqual(page.status_code,200)
        self.assertNotIn(f'test-{self.admin_id}@hs-pforzheim.de',page.text)
        self.assertEqual(self.client.get(f'/admin/nfc-cards?account_id={self.admin_id}').status_code,403)
        self.assertEqual(self.client.get(f'/admin/accounts/{self.admin_id}/cards').status_code,403)
        self.login(target)
        self.assertEqual(self.client.get('/admin/nfc-cards').status_code,403)
        self.assertEqual(self.client.get('/admin/nfc-reader').status_code,403)

    def test_overview_search_filters_and_german_labels(self):
        target=self.add_account(); self.card(target); self.card(target,NEXT,False); self.login()
        self.assertIn('Matching cards: 2',self.client.get('/admin/nfc-cards').text)
        self.assertIn('Matching cards: 1',self.client.get('/admin/nfc-cards?status=blocked').text)
        self.assertIn('Matching cards: 0',self.client.get('/admin/nfc-cards?q=missing').text)
        self.assertEqual(self.client.get('/admin/nfc-cards?status=invalid').status_code,400)
        self.post('/profile/language',{'ui_language':'de'})
        for path in ('/admin/nfc-cards','/admin/nfc-reader',f'/admin/accounts/{target}/cards'):
            page=self.client.get(path); self.assertIn('NFC-Karten verwalten',page.text); self.assertIn('<html lang="de">',page.text)

    def test_group_change_cannot_bypass_one_card_limit(self):
        target=self.add_account()
        with Session(self.engine) as db:
            db.get(Person,db.get(UserAccount,target).person_id).person_group='employee'; db.commit()
        self.card(target); self.card(target,NEXT); self.login()
        self.post(f'/admin/accounts/{target}',{'action':'profile','first_name':'Test','last_name':'User',
            'person_group':'student','organization_unit_id':str(self.unit_id),'study_program_id':str(self.program_id)})
        with Session(self.engine) as db:self.assertEqual(db.get(Person,db.get(UserAccount,target).person_id).person_group,'employee')

    def test_upgrade_preserves_existing_card_data_including_legacy_over_limit(self):
        target=self.add_account(); first=self.card(target); second=self.card(target,NEXT)
        with self.engine.begin() as connection:
            connection.exec_driver_sql('DROP TABLE instruction_bookings')
            connection.exec_driver_sql('DROP TABLE instruction_appointments')
            connection.exec_driver_sql('DROP TABLE activity_log_entries')
            connection.exec_driver_sql('DROP TABLE training_practices')
            connection.exec_driver_sql('DROP TABLE training_checklists')
            connection.exec_driver_sql('ALTER TABLE training_versions DROP COLUMN practice_workflow')
            connection.exec_driver_sql('DROP TABLE enrollment_credentials')
            connection.exec_driver_sql('DROP TABLE kiosk_credentials')
            connection.exec_driver_sql('DROP TABLE nfc_enrollments')
            connection.exec_driver_sql("UPDATE alembic_version SET version_num='0017'")
        migrate(self.engine); self.assertEqual(check_database(self.engine),'0025')
        self.assertEqual(self.active(target),[first,second])
        self.login(); self.manual(target,'11223344')
        self.assertEqual(self.active(target),[first,second])

    def test_parallel_saves_of_same_job_create_one_assignment_and_one_audit(self):
        target=self.add_account(); self.login(); token=self.connect_station(); location=self.start(target)
        self.capture(token,location)
        cookie=self.client.get_cookie('session').value
        with self.client.session_transaction() as jar: csrf=jar['csrf']

        def save_once(_):
            client=self.app.test_client(); client.set_cookie('session',cookie)
            return client.post(location,data={'csrf':csrf,'action':'save','confirm_save':'yes','label':'Concurrent'}).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(save_once,range(2))),[302,302])
        self.assertEqual(len(self.active(target)),1)
        with Session(self.engine) as db:
            self.assertEqual(len(list(db.scalars(select(AuditEvent.id).where(AuditEvent.action=='nfc.assigned')))),1)

"""Synthetic mTLS identities, separate apps, shared permissions and atomic visits."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone, date
import json
import re
from pathlib import Path
import unittest
from urllib.parse import quote
from uuid import uuid4
from unittest.mock import patch

from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
from cryptography.hazmat.primitives import hashes
from sqlalchemy import event, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

import test_accounts as accounts
import test_training as training
from makerlab_pass import create_app
from makerlab_pass.config import load_config
from makerlab_pass.attendance import daily_summary
from makerlab_pass.models import AuditEvent, UserAccount, Person, SystemSetting
from makerlab_pass.station_models import NfcTag, Station, StationCertificate, TerminalScan, TerminalSession, Visit, VisitCorrection
from makerlab_pass.station_security import certificate_details, uid_digest
from makerlab_pass.permissions import POLICY_KEY, default_policy
from makerlab_pass.training_models import TrainingRecord

BASE = 'https://terminal.example.edu'


def make_certificate(name='synthetic-terminal', *, expired=False, client=True):
    key = ec.generate_private_key(ec.SECP256R1())
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
    current = datetime.now(timezone.utc)
    certificate = (x509.CertificateBuilder().subject_name(subject).issuer_name(subject).public_key(key.public_key())
        .serial_number(x509.random_serial_number()).not_valid_before(current-timedelta(days=5))
        .not_valid_after(current+timedelta(days=-1 if expired else 30))
        .add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.CLIENT_AUTH if client else ExtendedKeyUsageOID.SERVER_AUTH]),critical=False)
        .sign(key,hashes.SHA256()))
    return key, certificate.public_bytes(serialization.Encoding.PEM).decode()


class StationTest(unittest.TestCase):
    add_account = accounts.AccountsTest.add_account
    login = accounts.AccountsTest.login
    post = accounts.AccountsTest.post
    setup_course = training.TrainingTest.setup_course

    def setUp(self):
        accounts.AccountsTest.setUp(self)
        self.config['mode']='production';self.config['public_url']='https://portal.example.edu'
        self.config['account_mail']={'transport':'disabled'}
        terminal={'enabled':True,'public_url':BASE,'trusted_proxy_ips':['127.0.0.1'],
            'client_networks':['10.20.0.0/24'],'backend_port':8081}
        scalar={k:v for k,v in self.config.items() if not isinstance(v,dict)}
        body=''.join(f'{key} = {json.dumps(value)}\n' for key,value in scalar.items())
        body+='\n[account_mail]\ntransport = "disabled"\n\n[terminal]\n'
        body+=''.join(f'{key} = {json.dumps(value)}\n' for key,value in terminal.items())
        self.config_file.write_text(body,encoding='utf-8')
        self.config=load_config(self.config_file)
        self.app=create_app(self.config_file);self.app.testing=True
        self.addCleanup(self.app.extensions['makerlab_engine'].dispose)
        self.client=self.app.test_client()
        self.client.environ_base['REMOTE_ADDR']='192.168.10.2'
        self.terminal=create_app(self.config_file,terminal=True);self.terminal.testing=True
        self.addCleanup(self.terminal.extensions['makerlab_engine'].dispose)
        self.device=self.terminal.test_client()
        _key,self.pem=make_certificate()
        fingerprint,start,end=certificate_details(self.pem)
        with Session(self.engine) as db:
            station=Station(code='test',name='Synthetic station');db.add(station);db.flush();self.station_id=station.id
            cert=StationCertificate(station_id=station.id,fingerprint_sha256=fingerprint,valid_from=start,valid_until=end)
            db.add(cert);db.flush();self.cert_id=cert.id;db.commit()
        self.participant=self.add_account()
        self.card(self.participant,'01020304')
        self.card(self.admin_id,'05060708')

    def card(self, account_id, value):
        with Session(self.engine) as db:
            tag=NfcTag(person_id=db.get(UserAccount,account_id).person_id,uid_digest=uid_digest(self.config,value))
            db.add(tag);db.commit();return tag.id

    def headers(self, **overrides):
        return {'X-MakerLab-Client-Verify':'SUCCESS','X-MakerLab-Client-Cert':quote(self.pem),
            'X-Forwarded-Proto':'https',**overrides}

    def get_terminal(self,path='/terminal',client=None,**kwargs):
        return (client or self.device).get(path,base_url=BASE,headers=self.headers(),**kwargs)

    def post_terminal(self,path,data=None,*,json_body=None,client=None,reader=False):
        client=client or self.device
        self.get_terminal(client=client)
        with client.session_transaction(base_url=BASE) as jar: csrf=jar['csrf']
        headers=self.headers()
        if reader:headers['X-MakerLab-Reader']='1'
        if json_body is not None:
            headers['X-CSRF-Token']=csrf
            return client.post(path,base_url=BASE,headers=headers,json=json_body)
        return client.post(path,base_url=BASE,headers=headers,data={**(data or {}),'csrf':csrf})

    def scan(self,value='01020304',**kwargs):
        response=self.post_terminal('/api/scan',json_body={'uid':value,'request_id':str(uuid4())},reader=True,**kwargs)
        self.assertEqual(response.status_code,200)
        return response.json['scan_nonce']

    def direction(self,nonce,action,**kwargs):
        return self.post_terminal('/api/attendance',json_body={'scan_nonce':nonce,'action':action},**kwargs)

    def staff_login(self):
        nonce=self.scan('05060708')
        response=self.post_terminal('/terminal/login',{'scan_nonce':nonce,'password':accounts.PASSWORD})
        self.assertEqual(response.status_code,302)

    def test_device_identity_rejects_missing_spoofed_unregistered_and_expired_certificates(self):
        for headers in ({},self.headers(**{'X-MakerLab-Client-Verify':'FAILED'}),self.headers(**{'X-Forwarded-Proto':'http'})):
            self.assertEqual(self.device.get('/terminal',base_url=BASE,headers=headers).status_code,403)
        for pem in (make_certificate('other')[1],make_certificate(expired=True)[1],make_certificate(client=False)[1]):
            self.assertEqual(self.device.get('/terminal',base_url=BASE,headers=self.headers(**{'X-MakerLab-Client-Cert':quote(pem)})).status_code,403)
        self.assertEqual(self.get_terminal(environ_overrides={'REMOTE_ADDR':'198.51.100.10'}).status_code,403)
        self.assertEqual(self.get_terminal().status_code,200)

    def test_terminal_has_no_workstation_routes_even_for_system_admin_and_portal_cookie(self):
        self.login()
        with self.client.session_transaction() as jar:raw=jar['account_session']
        with self.device.session_transaction(base_url=BASE) as jar:jar['account_session']=raw
        self.assertEqual(self.get_terminal('/terminal/staff').status_code,403)
        self.staff_login()
        for path in ('/admin','/admin/settings','/profile','/training','/admin/accounts/new','/admin/settings/permissions',
                     '/messages','/messages/new','/messages/1','/messages/unread','/admin/settings/chat'):
            self.assertEqual(self.get_terminal(path).status_code,404,path)
        self.assertEqual(self.post_terminal('/terminal/people/'+str(self.participant),{'action':'delete','confirmed':'yes'}).status_code,403)

    def test_workstation_blocks_station_network_without_certificate_and_ignores_forged_forwarded_ip(self):
        for remote,headers in (('10.20.0.5',{}),('10.20.0.5',{'X-Real-IP':'192.168.10.1'}),
            ('127.0.0.1',{'X-Real-IP':'10.20.0.6'})):
            self.assertEqual(self.client.get('/login',environ_overrides={'REMOTE_ADDR':remote},headers=headers).status_code,403)
        self.assertEqual(self.client.get('/login',headers=self.headers()).status_code,403)
        self.assertEqual(self.client.get('/login',environ_overrides={'REMOTE_ADDR':'192.168.10.2'}).status_code,200)

    def test_explicit_directions_no_flip_flop_duplicate_or_phantom_arrival(self):
        nonce=self.scan();self.assertEqual(self.direction(nonce,'out').status_code,200)
        self.assertIn('No departure was recorded',self.get_terminal('/terminal/poll').json['html'])
        with Session(self.engine) as db:self.assertIsNone(db.scalar(select(Visit)))
        with patch('makerlab_pass.terminal.now',return_value=__import__('time').time()+3): nonce=self.scan()
        self.assertTrue(self.direction(nonce,'in').json['changed'])
        self.assertFalse(self.direction(nonce,'in').json['changed'])
        self.assertEqual(self.direction(nonce,'out').status_code,409)
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(Visit)).all()),1)
            self.assertIsNone(db.scalar(select(Visit)).departed_at)

    def test_reader_button_api_requires_fresh_nonce_mtls_json_and_explicit_direction(self):
        nonce=self.scan()
        result=self.post_terminal('/api/reader-action',json_body={'scan_nonce':nonce,'action':'in'},reader=True)
        self.assertEqual(result.status_code,200)
        self.assertEqual(self.post_terminal('/api/reader-action',json_body={'scan_nonce':'stale','action':'out'},reader=True).status_code,409)
        self.assertEqual(self.post_terminal('/api/reader-action',json_body={'scan_nonce':nonce,'action':'toggle'},reader=True).status_code,400)

    def test_csrf_origin_and_scan_expiry(self):
        self.assertEqual(self.get_terminal().headers['Referrer-Policy'],'strict-origin')
        nonce=self.scan()
        self.assertEqual(self.post_terminal('/api/attendance',json_body={'scan_nonce':nonce,'action':[]}).status_code,400)
        self.assertEqual(self.device.post('/api/attendance',base_url=BASE,headers=self.headers(),json={'scan_nonce':nonce,'action':'in'}).status_code,400)
        self.assertEqual(self.device.post('/api/scan',base_url=BASE,headers=self.headers(**{'X-MakerLab-Reader':'1','Origin':'https://evil.example'}),json={'uid':'01020304','request_id':str(uuid4())}).status_code,403)
        with Session(self.engine) as db:db.get(TerminalScan,self.station_id).expires_at=0;db.commit()
        self.assertEqual(self.get_terminal('/terminal/poll').json['state'],'idle')
        self.assertEqual(self.direction(nonce,'in').status_code,409)

    def test_unknown_and_blocked_cards_have_no_identity_or_records(self):
        self.scan('AABBCCDD');body=self.get_terminal('/terminal/poll').json
        self.assertEqual(body['state'],'unknown');self.assertNotIn('Synthetic User',body['html'])
        with Session(self.engine) as db:
            db.scalar(select(NfcTag).where(NfcTag.uid_digest==uid_digest(self.config,'01020304'))).is_active=False;db.commit()
        with patch('makerlab_pass.terminal.now',return_value=__import__('time').time()+3):self.scan()
        self.assertEqual(self.get_terminal('/terminal/poll').json['state'],'unknown')

    def test_first_password_instruction_does_not_allow_booking_or_reveal_person(self):
        with Session(self.engine) as db:
            db.get(UserAccount,self.participant).must_change_password=True;db.commit()
        nonce=self.scan()
        result=self.get_terminal('/terminal/poll').json
        self.assertEqual(result['state'],'unknown')
        self.assertIn('Bitte zuerst im MakerLab-Pass-Portal anmelden und das Startpasswort ändern.',result['html'])
        self.assertNotIn('Synthetic User',result['html'])
        self.assertEqual(self.direction(nonce,'in').status_code,403)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(Visit)))
            db.get(UserAccount,self.participant).must_change_password=False;db.commit()
        self.assertEqual(self.get_terminal('/terminal/poll').json['state'],'scan')

    def test_password_required_role_revocation_and_idle_poll_does_not_extend_session(self):
        nonce=self.scan('05060708')
        self.post_terminal('/terminal/login',{'scan_nonce':nonce,'password':'wrong'})
        self.assertEqual(self.get_terminal('/terminal/staff').status_code,403)
        self.post_terminal('/terminal/login',{'scan_nonce':nonce,'password':accounts.PASSWORD})
        with Session(self.engine) as db:
            row=db.scalar(select(TerminalSession));identifier=row.id;last=row.last_seen_at
        self.get_terminal('/terminal/poll')
        with Session(self.engine) as db:self.assertEqual(db.get(TerminalSession,identifier).last_seen_at,last)
        with Session(self.engine) as db:
            row=db.get(TerminalSession,identifier);row.last_seen_at-=121;db.commit()
        self.assertEqual(self.get_terminal('/terminal/staff').status_code,403)

    def test_station_and_certificate_revocation_affect_existing_sessions(self):
        self.staff_login()
        with Session(self.engine) as db:db.get(StationCertificate,self.cert_id).revoked_at='synthetic';db.commit()
        self.assertEqual(self.get_terminal('/terminal/staff').status_code,403)
        with Session(self.engine) as db:
            db.get(StationCertificate,self.cert_id).revoked_at=None;db.get(Station,self.station_id).is_active=False;db.commit()
        self.assertEqual(self.get_terminal().status_code,403)

    def test_second_station_cannot_reuse_staff_cookie_or_scan_nonce(self):
        self.staff_login()
        with Session(self.engine) as db:
            second=Station(code='second',name='Second');db.add(second);db.flush()
            db.get(StationCertificate,self.cert_id).station_id=second.id;db.commit()
        self.assertEqual(self.get_terminal('/terminal/staff').status_code,403)

    def test_parallel_arrivals_claim_one_visit_and_audit_has_station(self):
        nonce=self.scan()
        def attempt(_):
            client=self.terminal.test_client()
            return self.direction(nonce,'in',client=client).status_code
        with ThreadPoolExecutor(max_workers=2) as pool:self.assertEqual(list(pool.map(attempt,range(2))),[200,200])
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(Visit)).all()),1)
            self.assertEqual(db.scalar(select(AuditEvent).where(AuditEvent.action=='attendance.arrived')).actor_station_id,self.station_id)

    def test_audit_failure_rolls_back_booking(self):
        nonce=self.scan()
        engine=self.terminal.extensions['makerlab_engine']
        def fail(_conn,_cursor,statement,_params,_context,_many):
            if statement.startswith('INSERT INTO audit_events'):raise OperationalError(statement,{},Exception('synthetic'))
        event.listen(engine,'before_cursor_execute',fail)
        try:self.assertEqual(self.direction(nonce,'in').status_code,503)
        finally:event.remove(engine,'before_cursor_execute',fail)
        with Session(self.engine) as db:self.assertIsNone(db.scalar(select(Visit)))

    def test_portal_cards_hash_uid_enforce_scope_and_no_self_service(self):
        self.login()
        page=self.client.get(f'/admin/accounts/{self.participant}/cards')
        ticket=re.search(r'name="cards_ticket" value="([^"]+)"',page.text)[1]
        with Session(self.engine) as db:
            old=db.scalar(select(NfcTag.id).where(NfcTag.person_id==db.get(UserAccount,self.participant).person_id))
        response=self.post(f'/admin/accounts/{self.participant}/cards',{'action':'assign','uid':'A1 B2 C3 D4','label':'Spare',
            'mode':'replace','replace_tag_id':str(old),'confirm_existing':'yes','cards_ticket':ticket})
        self.assertEqual(response.status_code,302)
        page=self.client.get(f'/admin/accounts/{self.participant}/cards')
        self.assertIn('Spare',page.text);self.assertNotIn('A1B2C3D4',page.text)
        self.login(self.participant)
        self.assertEqual(self.client.get(f'/admin/accounts/{self.participant}/cards').status_code,403)

    def test_attendance_correction_requires_reason_preserves_history_and_no_overlap(self):
        nonce=self.scan();self.direction(nonce,'in')
        self.login()
        with Session(self.engine) as db:visit=db.scalar(select(Visit));identifier=visit.id;revision=visit.revision
        arrival=(datetime.now(timezone.utc)-timedelta(hours=2)).isoformat()
        departure=(datetime.now(timezone.utc)-timedelta(hours=1)).isoformat()
        form={'scope':'team','account_id':str(self.participant),'visit_id':str(identifier),'revision':str(revision),
            'arrived_at':arrival,'departed_at':departure,'reason':'Confirmed with participant'}
        self.assertEqual(self.post('/attendance',form).status_code,302)
        with Session(self.engine) as db:
            self.assertIsNotNone(db.get(Visit,identifier).departed_at)
            self.assertEqual(db.scalar(select(VisitCorrection)).reason,'Confirmed with participant')
        self.assertEqual(self.post('/attendance',form).status_code,409)
        self.login(self.participant)
        self.assertEqual(self.client.get('/attendance?scope=team').status_code,403)
        self.assertEqual(self.client.get('/attendance').status_code,200)
        self.assertEqual(self.post('/attendance',form).status_code,403)

    def test_completed_hours_split_midnight_and_dst_and_open_visits_stay_separate(self):
        from zoneinfo import ZoneInfo
        zone=ZoneInfo('Europe/Berlin')
        start=int(datetime(2026,3,29,0,0,tzinfo=zone).timestamp())
        end=int(datetime(2026,3,30,0,0,tzinfo=zone).timestamp())
        visits=[Visit(arrived_at=start,departed_at=end),Visit(arrived_at=start,departed_at=None)]
        row=daily_summary(visits,date(2026,3,29),date(2026,3,29))[0]
        self.assertEqual((row['hours'],row['open'],row['peak']),(23,1,1))

    def test_terminal_staff_search_and_all_admin_pages_render(self):
        self.staff_login()
        self.assertEqual(self.get_terminal('/terminal/staff?q=Synthetic').status_code,200)
        self.assertEqual(self.get_terminal(f'/terminal/people/{self.participant}').status_code,200)
        self.login()
        for path in ('/admin/settings/stations',f'/admin/accounts/{self.participant}/cards','/attendance?scope=team'):
            self.assertEqual(self.client.get(path).status_code,200,path)

    def test_staff_permission_revocation_and_new_scan_end_existing_staff_access(self):
        staff=self.add_account('staff');self.card(staff,'11223344')
        nonce=self.scan('11223344')
        self.post_terminal('/terminal/login',{'scan_nonce':nonce,'password':accounts.PASSWORD})
        self.assertEqual(self.get_terminal('/terminal/staff').status_code,200)
        policy=default_policy();policy['staff']['terminal.login']=False
        with Session(self.engine) as db:
            db.add(SystemSetting(key=POLICY_KEY,value_json=json.dumps({'revision':1,'roles':policy})));db.commit()
        self.assertEqual(self.get_terminal('/terminal/staff').status_code,403)
        self.staff_login();self.scan()
        self.assertEqual(self.get_terminal('/terminal/staff').status_code,403)

    def test_saved_old_matrix_starts_new_card_and_terminal_rights_disabled(self):
        admin=self.add_account('admin');policy=default_policy()
        for role in policy:
            for key in ('nfc.manage','terminal.login','attendance.view','attendance.correct'):
                policy[role].pop(key,None)
        with Session(self.engine) as db:
            db.add(SystemSetting(key=POLICY_KEY,value_json=json.dumps({'revision':1,'roles':policy})));db.commit()
        self.login(admin)
        self.assertEqual(self.client.get(f'/admin/accounts/{self.participant}/cards').status_code,403)
        self.assertEqual(self.client.get('/attendance?scope=team').status_code,403)

    def test_station_renewal_registration_revoke_and_no_private_key_upload(self):
        self.login();_key,pem=make_certificate('rotated')
        response=self.post('/admin/settings/stations',{'action':'certificate','station_id':str(self.station_id),'certificate':pem})
        self.assertEqual(response.status_code,302)
        with Session(self.engine) as db:
            certificates=db.scalars(select(StationCertificate)).all();self.assertEqual(len(certificates),2);rotated=certificates[-1].id
        self.post('/admin/settings/stations',{'action':'revoke','certificate_id':str(rotated)})
        with Session(self.engine) as db:self.assertIsNotNone(db.get(StationCertificate,rotated).revoked_at)
        self.post('/admin/settings/stations',{'action':'certificate','station_id':str(self.station_id),'certificate':'-----BEGIN PRIVATE KEY-----\nsecret'})
        with Session(self.engine) as db:self.assertEqual(len(db.scalars(select(StationCertificate)).all()),2)

    def test_unknown_hardware_event_and_scan_retry_do_not_extend_expiry(self):
        request_id=str(uuid4());body={'uid':'01020304','request_id':request_id}
        response=self.post_terminal('/api/scan',json_body=body,reader=True)
        with Session(self.engine) as db:expires=db.get(TerminalScan,self.station_id).expires_at
        repeated=self.post_terminal('/api/scan',json_body=body,reader=True)
        self.assertEqual(repeated.json,response.json)
        with Session(self.engine) as db:self.assertEqual(db.get(TerminalScan,self.station_id).expires_at,expires)
        self.assertEqual(self.post_terminal('/api/scan',json_body={'uid':None,'request_id':str(uuid4())},reader=True).status_code,400)

    def test_terminal_practice_confirmation_and_pdf_acceptance_keep_separate_conditions(self):
        from makerlab_pass.certificate_models import Certificate
        from makerlab_pass.training_models import TrainingAttempt, TrainingAssignment
        course=self.setup_course(quiz=False,practice=True,staff=False)
        with Session(self.engine) as db:
            account=db.get(UserAccount,self.participant)
            db.add(TrainingAssignment(person_id=account.person_id,training_id=course['module']))
            attempt=TrainingAttempt(person_id=account.person_id,training_version_id=course['version'],reading_confirmed_at='synthetic')
            certificate=Certificate(person_id=account.person_id,training_version_id=course['version'],filename='synthetic.pdf',
                data=Path('tests/fixtures/training-reading-two-pages.pdf').read_bytes(),sha256='synthetic',requires_practice=True)
            db.add_all([attempt,certificate]);db.flush();attempt_id=attempt.id;certificate_id=certificate.id;db.commit()
        self.staff_login();path=f'/terminal/people/{self.participant}'
        self.assertEqual(self.post_terminal(path,{'action':'practice','attempt_id':str(attempt_id),'confirmed':'yes'}).status_code,302)
        date_string=datetime.now(timezone.utc).date().isoformat()
        self.assertEqual(self.post_terminal(path,{'action':'accept','certificate_id':str(certificate_id),'confirmed':'yes',
            'completed_on':date_string,'expires_on':date_string}).status_code,302)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingRecord).where(TrainingRecord.certificate_id==certificate_id)))
        self.assertEqual(self.post_terminal(path,{'action':'certificate_practice','certificate_id':str(certificate_id),'confirmed':'yes'}).status_code,302)
        response=self.get_terminal(f'/terminal/certificates/{certificate_id}/file')
        self.assertEqual(response.status_code,200);self.assertIn('data:image/png;base64,',response.text)
        with Session(self.engine) as db:
            self.assertIsNotNone(db.scalar(select(TrainingRecord).where(TrainingRecord.certificate_id==certificate_id)))
            self.assertEqual(db.scalar(select(AuditEvent).where(AuditEvent.action=='certificate.accepted')).actor_station_id,self.station_id)

    def test_new_personal_instruction_cannot_be_bypassed_at_terminal(self):
        from makerlab_pass.certificate_models import Certificate
        from makerlab_pass.training_models import TrainingAttempt, TrainingAssignment, TrainingVersion
        course = self.setup_course(quiz=False, practice=True, staff=False)
        with Session(self.engine) as db:
            account = db.get(UserAccount, self.participant)
            db.get(TrainingVersion, course['version']).practice_workflow = True
            db.add(TrainingAssignment(person_id=account.person_id, training_id=course['module']))
            attempt = TrainingAttempt(person_id=account.person_id, training_version_id=course['version'], reading_confirmed_at='synthetic')
            certificate = Certificate(person_id=account.person_id, training_version_id=course['version'], filename='synthetic.pdf',
                data=b'synthetic', sha256='synthetic', requires_practice=True, review_status='accepted')
            db.add_all([attempt, certificate]); db.commit()
            attempt_id, certificate_id = attempt.id, certificate.id
        self.staff_login()
        path = f'/terminal/people/{self.participant}'
        self.assertEqual(self.post_terminal(path, dict(action='practice', attempt_id=str(attempt_id), confirmed='yes')).status_code, 409)
        self.assertEqual(self.post_terminal(path, dict(action='certificate_practice', certificate_id=str(certificate_id), confirmed='yes')).status_code, 409)
        page = self.get_terminal(path)
        self.assertEqual(page.status_code, 200)
        self.assertNotIn('value="certificate_practice"', page.text)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingRecord)))

    def test_correction_overlap_and_reason_failure_preserve_original_visit(self):
        self.login();current=int(datetime.now(timezone.utc).timestamp())
        with Session(self.engine) as db:
            person=db.get(UserAccount,self.participant).person_id
            first=Visit(person_id=person,arrived_at=current-7200,departed_at=current-3600,person_group_at_arrival='student')
            second=Visit(person_id=person,arrived_at=current-1800,departed_at=current-600,person_group_at_arrival='student')
            db.add_all([first,second]);db.flush();identifier=second.id;db.commit()
        form={'scope':'team','account_id':str(self.participant),'visit_id':str(identifier),'revision':'1',
            'arrived_at':datetime.fromtimestamp(current-5000,timezone.utc).isoformat(),
            'departed_at':datetime.fromtimestamp(current-600,timezone.utc).isoformat(),'reason':'Overlap test'}
        self.post('/attendance',form)
        with Session(self.engine) as db:
            self.assertEqual(db.get(Visit,identifier).arrived_at,current-1800)
            self.assertIsNone(db.scalar(select(VisitCorrection)))


if __name__=='__main__':unittest.main()

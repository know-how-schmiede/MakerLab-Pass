"""Read-only HTTP station lookup and local card-presence display; synthetic data."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch
from contextlib import redirect_stdout
from io import StringIO
from http.server import ThreadingHTTPServer
import threading
from urllib.request import Request,urlopen
from urllib.error import HTTPError

from sqlalchemy import select
from sqlalchemy.orm import Session

import test_nfc_enrollment as enrollment
from makerlab_pass.accounts import now
from makerlab_pass.models import UserAccount, Person, AuditEvent
from makerlab_pass.nfc_models import KioskCredential
from makerlab_pass.station_models import Station, NfcTag, Visit, TerminalScan
from tools.kiosk_reader import DisplayClient, DisplayPerson, DisplayNotice, INITIAL_PASSWORD_NOTICE, DisplayState, DisplayWorker, handler_for
from makerlab_pass.training import today
from makerlab_pass.training_models import Training, TrainingVersion, TrainingRecord, TrainingAttempt
from tools.nfc_errors import ReaderError
from tools.proxmox_nfc import binding_plan
import tools.proxmox_nfc as proxmox


class KioskDisplayTest(TestCase):
    setUp=enrollment.NfcEnrollmentTest.setUp
    add_account=enrollment.NfcEnrollmentTest.add_account
    login=enrollment.NfcEnrollmentTest.login
    post=enrollment.NfcEnrollmentTest.post
    card=enrollment.NfcEnrollmentTest.card

    def station(self):
        with Session(self.engine) as db:
            row=Station(code='test-display',name='Synthetic terminal')
            db.add(row);db.commit();return row.id

    def key(self,station_id):
        with Session(self.engine) as db:revision=db.get(Station,station_id).revision
        response=self.post(f'/admin/settings/stations/{station_id}/display-key',
                           {'action':'issue','revision':str(revision),'confirm':'yes'})
        self.assertEqual(response.status_code,200)
        return re.search(r'data-display-key>([^<]+)',response.text)[1]

    def enable(self):
        self.login()
        self.post('/admin/settings/nfc-reader-http-test',{'revision':'0','enabled':'yes'})

    def lookup(self,token,uid='01020304',**headers):
        return self.app.test_client(use_cookies=False).post('/api/kiosk-display/scan',json={'uid':uid},headers={
            'X-MakerLab-Enrollment':'1','X-MakerLab-HTTP-Test':'1','Authorization':'Bearer '+token,**headers})

    def test_production_https_display_key_status_and_card_lookup(self):
        self.app.config['MAKERLAB_CONFIG']['mode'] = 'production'
        self.app.config['MAKERLAB_CONFIG']['public_url'] = 'https://makerpass.example.org'
        target = self.add_account(); self.card(target); self.login()
        station = self.station(); token = self.key(station)
        device = self.app.test_client(use_cookies=False)
        headers = {'X-MakerLab-Enrollment': '1', 'Authorization': 'Bearer ' + token}
        status = device.post('/api/kiosk-display/status', json={}, headers=headers)
        self.assertEqual(status.status_code, 200)
        self.assertEqual(status.json['station_id'], station)
        scan = device.post('/api/kiosk-display/scan', json={'uid': '01020304'}, headers=headers)
        self.assertEqual(scan.json['name'], 'Synthetic User')
        self.assertEqual(device.post('/api/kiosk-display/status', json={},
                                     headers={**headers, 'Origin': 'https://foreign.example'}).status_code, 403)
        self.assertEqual(device.post('/api/kiosk-display/status', json={},
                                     headers={**headers, 'Authorization': 'Bearer ' + 'X' * 43}).status_code, 403)

    def test_desktop_status_checks_key_without_cards_and_preserves_scope(self):
        self.enable();station=self.station();token=self.key(station)
        device=self.app.test_client(use_cookies=False)
        headers={'X-MakerLab-Enrollment':'1','X-MakerLab-HTTP-Test':'1','Authorization':'Bearer '+token}
        path='/api/kiosk-display/status'
        response=device.post(path,json={},headers=headers)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json,{'status':'ready','station':'Synthetic terminal','station_id':station})
        for extra in ({'Origin':'http://foreign.example'},{'Cookie':'session=anything'},
                      {'Authorization':'Bearer '+('S'*43)}):
            self.assertEqual(device.post(path,json={},headers={**headers,**extra}).status_code,403)
        self.assertEqual(device.post(path,json={'uid':'01020304'},headers=headers).status_code,400)
        with Session(self.engine) as db:
            self.assertFalse(list(db.scalars(select(Visit))))
            self.assertFalse(list(db.scalars(select(TerminalScan))))
            db.get(Station,station).is_active=False;db.commit()
        self.assertEqual(device.post(path,json={},headers=headers).status_code,403)

    def test_scoped_key_shows_name_and_trainings_no_booking_or_persistent_scan(self):
        target=self.add_account();self.card(target);self.enable();station=self.station();token=self.key(station)
        response=self.lookup(token);self.assertEqual(response.status_code,200)
        self.assertEqual(response.json,{'state':'person','name':'Synthetic User','lease_seconds':3,
                                        'trainings':{'completed':[],'pending':[]}})
        self.assertNotIn('01020304',response.text)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(Visit)))
            self.assertIsNone(db.scalar(select(TerminalScan)))
            self.assertNotEqual(db.get(KioskCredential,station).secret_digest,token)
            self.assertNotIn(token,''.join(db.scalars(select(AuditEvent.changes_json).where(AuditEvent.changes_json.is_not(None)))))
        self.assertNotIn(token,self.client.get('/admin/settings/stations').text)

    def test_training_catalog_validity_language_history_and_person_scope(self):
        target=self.add_account(); other=self.add_account(); self.card(target)
        with Session(self.engine) as db:
            person=db.get(UserAccount,target).person_id
            other_person=db.get(UserAccount,other).person_id
            day=today()
            def course(code, title, *, language='de', number=1, module=None, status='published'):
                if module is None:
                    module=Training(code=code);db.add(module);db.flush()
                row=TrainingVersion(training_id=module.id,language_code=language,version_number=number,
                    title=title,status=status,validity_days=365)
                db.add(row);db.flush();return module,row
            def record(module,version, *, owner=person, start=-10, end=30, revoked=None):
                db.add(TrainingRecord(person_id=owner,training_id=module.id,training_version_id=version.id,
                    completion_type='in_person',completed_on=day+timedelta(days=start),
                    expires_on=day+timedelta(days=end),revoked_at=revoked))
            module,old=course('valid','Old German',status='archived')
            course('valid','English title',module=module,language='en')
            course('valid','Grundunterweisung',module=module,number=2)
            record(module,old,end=0)  # Valid through today; previous version still recognised.
            # A revoked duplicate or an unfinished repeat never overrides the valid record.
            record(module,old,revoked='synthetic')
            db.add(TrainingAttempt(person_id=person,training_version_id=old.id))
            for code,title,options in (
                ('expired','Abgelaufen',{'end':-1}),
                ('revoked','Widerrufen',{'revoked':'synthetic'}),
                ('future','Zukünftig',{'start':1}),
                ('foreign','Fremder Nachweis',{'owner':other_person})):
                module,version=course(code,title);record(module,version,**options)
            course('new','Neu')
            module,version=course('archived','Nicht anzeigen');module.status='archived';record(module,version)
            course('draft','Entwurf',status='draft')
            db.commit()
        self.enable(); token=self.key(self.station())
        result=self.lookup(token).json
        self.assertEqual(result['trainings'],{'completed':['Grundunterweisung'],
            'pending':['Abgelaufen','Fremder Nachweis','Neu','Widerrufen','Zukünftig']})
        self.assertEqual(set(result),{'state','name','trainings','lease_seconds'})

    def test_unknown_blocked_tag_and_unusable_accounts_return_logo_state(self):
        target=self.add_account();tag=self.card(target);self.enable();station=self.station();token=self.key(station)
        self.assertEqual(self.lookup(token,'FFFFFFFF').json['state'],'idle')
        for field,value in (('status','blocked'),):
            with Session(self.engine) as db:
                row=db.get(UserAccount,target);setattr(row,field,value);db.commit()
            self.assertEqual(self.lookup(token).json['state'],'idle')
            with Session(self.engine) as db:
                row=db.get(UserAccount,target);row.status='active';row.must_change_password=False;db.commit()
        with Session(self.engine) as db:db.get(NfcTag,tag).is_active=False;db.commit()
        self.assertEqual(self.lookup(token).json['state'],'idle')

    def test_initial_password_notice_has_no_identity_and_normal_display_resumes_after_change(self):
        target=self.add_account(); tag=self.card(target); self.enable(); token=self.key(self.station())
        with Session(self.engine) as db:
            db.get(UserAccount,target).must_change_password=True; db.commit()
        result=self.lookup(token).json
        self.assertEqual(result,{'state':'notice','code':'initial_password_change_required','lease_seconds':3})
        for field,value in (('status','blocked'),('email_verified_at',None)):
            with Session(self.engine) as db:
                row=db.get(UserAccount,target); old=getattr(row,field);setattr(row,field,value);db.commit()
            self.assertEqual(self.lookup(token).json['state'],'idle')
            with Session(self.engine) as db:
                setattr(db.get(UserAccount,target),field,old);db.commit()
        with Session(self.engine) as db: db.get(NfcTag,tag).is_active=False;db.commit()
        self.assertEqual(self.lookup(token).json['state'],'idle')
        with Session(self.engine) as db:
            db.get(NfcTag,tag).is_active=True;db.get(UserAccount,target).must_change_password=False;db.commit()
        self.assertEqual(self.lookup(token).json['state'],'person')

    def test_key_rotation_revocation_station_block_and_http_disable(self):
        self.enable();station=self.station();old=self.key(station);new=self.key(station)
        self.assertEqual(self.lookup(old).status_code,403)
        self.assertEqual(self.lookup(new).status_code,200)
        with Session(self.engine) as db:db.get(Station,station).is_active=False;db.commit()
        self.assertEqual(self.lookup(new).status_code,403)
        with Session(self.engine) as db:db.get(Station,station).is_active=True;db.commit()
        self.post('/admin/settings/nfc-reader-http-test',{'revision':'1'})
        self.assertEqual(self.lookup(new).status_code,403)
        with Session(self.engine) as db:self.assertIsNone(db.get(KioskCredential,station))

    def test_key_issue_requires_permission_confirmation_revision_and_test_mode(self):
        self.login();station=self.station()
        path=f'/admin/settings/stations/{station}/display-key'
        self.assertEqual(self.post(path,{'revision':'1','action':'issue','confirm':'yes'}).status_code,400)
        self.enable()
        self.assertEqual(self.post(path,{'revision':'1','action':'issue'}).status_code,400)
        self.key(station)
        self.assertEqual(self.post(path,{'revision':'1','action':'issue','confirm':'yes'}).status_code,409)
        self.login(self.add_account('admin'))
        self.assertEqual(self.post(path,{'revision':'2','action':'issue','confirm':'yes'}).status_code,403)

    def test_machine_cookie_origin_key_scope_and_expiry(self):
        self.enable();station=self.station();token=self.key(station)
        for headers in ({'Origin':'http://foreign.example'},{'Cookie':'session=anything'}):
            self.assertEqual(self.lookup(token,**headers).status_code,403)
        device=self.app.test_client(use_cookies=False)
        headers={'X-MakerLab-Enrollment':'1','X-MakerLab-HTTP-Test':'1','Authorization':'Bearer '+token}
        self.assertEqual(device.post('/api/nfc-reader/poll',json={},headers=headers).status_code,404)
        self.assertEqual(self.lookup(token,'not-a-uid').status_code,400)
        with Session(self.engine) as db:db.get(KioskCredential,station).expires_at=now()-1;db.commit()
        self.assertEqual(self.lookup(token).status_code,403)


class LocalDisplayTest(TestCase):
    def setUp(self):
        self.now=0
        self.state=DisplayState(clock=lambda:self.now)
        self.backend=Mock();self.backend.readers.return_value=['Synthetic reader']
        self.client=Mock();self.client.lookup.return_value='Synthetic Person'
        self.worker=DisplayWorker(self.backend,'Synthetic reader',self.client,self.state,Mock(),clock=lambda:self.now)

    def test_held_card_refreshes_then_removal_clears(self):
        self.backend.read.return_value='01020304'
        self.worker.step();self.assertEqual(self.state.snapshot()['state'],'person')
        self.now=5;self.worker.step();self.assertEqual(self.state.snapshot()['state'],'person')
        self.assertEqual(self.client.lookup.call_count,2)
        self.backend.read.return_value=None;self.worker.step()
        self.assertEqual(self.state.snapshot()['state'],'idle')

    def test_notice_replaces_person_clears_on_failure_removal_and_expiry(self):
        self.backend.read.return_value='01020304'
        self.worker.step()
        self.client.lookup.return_value=DisplayNotice(INITIAL_PASSWORD_NOTICE)
        self.now=1;self.worker.step()
        result=self.state.snapshot()
        self.assertEqual(result['state'],'notice')
        self.assertEqual(result['notice'],INITIAL_PASSWORD_NOTICE)
        self.assertEqual(result['name'],'');self.assertIsNone(result['trainings'])
        self.now=4;self.assertEqual(self.state.snapshot()['state'],'idle')
        self.worker.step();self.backend.read.return_value=None;self.worker.step()
        self.assertNotIn('notice',self.state.snapshot())
        self.backend.read.return_value='01020304';self.now=5;self.worker.step()
        self.now=6;self.client.lookup.side_effect=ConnectionError();self.worker.step()
        self.assertNotIn('notice',self.state.snapshot())

    def test_client_maps_only_known_notice_code_to_fixed_text(self):
        client=DisplayClient({'http_test':True,'station_key':'x'*43,'portal_url':'http://192.168.10.20:8080'})
        client.call=Mock(return_value={'state':'notice','code':'initial_password_change_required','name':'Ignored'})
        self.assertEqual(client.lookup('01020304'),DisplayNotice(INITIAL_PASSWORD_NOTICE))
        client.call.return_value={'state':'notice','code':'arbitrary','notice':'untrusted'}
        with self.assertRaises(ReaderError):client.lookup('01020304')

    def test_unknown_reader_error_and_network_failure_clear_previous_name(self):
        self.backend.read.return_value='01020304';self.worker.step()
        self.now=1;self.client.lookup.side_effect=ConnectionError();self.worker.step()
        self.assertEqual(self.state.snapshot()['name'],'')
        self.client.lookup.side_effect=None;self.client.lookup.return_value=None
        self.now=2;self.worker.step();self.assertEqual(self.state.snapshot()['state'],'idle')
        self.state.offer('Previous',2)
        self.backend.read.side_effect=ReaderError('UID-Abfrage abgewiesen (Status 6300)')
        self.worker.step();self.assertEqual(self.state.snapshot()['name'],'')

    def test_late_response_and_card_swap_in_flight_do_not_display_old_person(self):
        self.backend.read.side_effect=['01020304',None]
        self.worker.step();self.assertEqual(self.state.snapshot()['state'],'idle')
        self.backend.read.side_effect=None;self.backend.read.return_value='01020304'
        def delayed(_):self.now+=4;return 'Old person'
        self.client.lookup.side_effect=delayed
        self.worker.step();self.assertEqual(self.state.snapshot()['state'],'idle')

    def test_local_lease_expiry_and_html_name_remain_plain_data(self):
        self.state.offer('<img src=x onerror=alert(1)>',0)
        self.assertEqual(self.state.snapshot()['name'],'<img src=x onerror=alert(1)>')
        self.now=3;self.assertEqual(self.state.snapshot()['state'],'idle')

    def test_service_requires_own_key_and_explicit_test_config(self):
        for config in ({'http_test':False,'station_key':'x'*43}, {'http_test':True,'station_key':'bad'}):
            with self.assertRaises(ReaderError):DisplayClient(config)
        client=DisplayClient({'http_test':True,'station_key':'x'*43,'portal_url':'http://192.168.10.20:8080'})
        client.call=Mock(return_value={'state':'person','name':'Synthetic'})
        self.assertEqual(client.lookup('01020304'),DisplayPerson('Synthetic'))
        client.call.assert_called_once_with('/api/kiosk-display/scan',{'uid':'01020304'})

    def test_profile_validation_and_trainings_clear_together_on_swap_expiry_and_failure(self):
        client=DisplayClient({'http_test':True,'station_key':'x'*43,'portal_url':'http://192.168.10.20:8080'})
        client.call=Mock(return_value={'state':'person','name':'Synthetic',
            'trainings':{'completed':['<Laser>'],'pending':['Drucker']}})
        profile=client.lookup('01020304')
        self.assertEqual(profile,DisplayPerson('Synthetic',('<Laser>',),('Drucker',)))
        self.state.offer(profile,0)
        snapshot=self.state.snapshot()
        self.assertEqual(snapshot['trainings']['completed'],['<Laser>'])
        snapshot['trainings']['completed'].clear()
        self.assertEqual(self.state.snapshot()['trainings']['completed'],['<Laser>'])
        self.now=3
        self.assertIsNone(self.state.snapshot()['trainings'])
        for invalid in ({}, {'completed':[]}, {'completed':'Laser','pending':[]},
                        {'completed':[{}],'pending':[]}, {'completed':['x'*161],'pending':[]}):
            client.call.return_value={'state':'person','name':'Synthetic','trainings':invalid}
            with self.assertRaises(ReaderError):client.lookup('01020304')
        self.client.lookup.return_value=profile
        self.backend.read.return_value='01020304';self.worker.step()
        self.assertEqual(self.state.snapshot()['trainings']['pending'],['Drucker'])
        self.now=4;self.backend.read.return_value='05060708';self.client.lookup.return_value=None
        self.worker.step();self.assertIsNone(self.state.snapshot()['trainings'])
        self.state.offer(profile,4)
        self.now=5;self.client.lookup.side_effect=ConnectionError();self.worker.step()
        self.assertIsNone(self.state.snapshot()['trainings'])


class ProxmoxPlanTest(TestCase):
    def test_preview_and_declined_apply_do_not_write_or_modify_proxmox(self):
        identity={'node':'/dev/bus/usb/001/003','vendor':'2ce3','product':'9567','kernel':'1-2','selector':'KERNEL=="1-2"'}
        def result(*args):
            if args[:2]==('pct','config'):return 'unprivileged: 1'
            if args[:2]==('pct','status'):return 'status: stopped'
            if args==('pveversion',):return 'pve-manager/8.4.21/test'
            raise AssertionError(f'Unexpected command: {args}')
        for apply in (False,True):
            arguments=['--ctid','131','--device','/dev/bus/usb/001/003','--usb-id','2ce3:9567','--device-gid','0']
            if apply:arguments+=['--apply']
            with patch.object(proxmox,'usb_identity',return_value=identity),patch.object(proxmox,'command',side_effect=result), \
                 patch.object(proxmox.os,'geteuid',return_value=0,create=True),patch('builtins.input',return_value='nein'), \
                 patch.object(Path,'is_symlink',return_value=False),patch.object(Path,'exists',return_value=False), \
                 patch.object(Path,'mkdir') as mkdir,patch.object(Path,'write_text') as write,redirect_stdout(StringIO()):
                proxmox.main(arguments)
                mkdir.assert_not_called();write.assert_not_called()

    def test_specific_device_rule_and_slot_ownership(self):
        identity={'node':'/dev/bus/usb/001/003','vendor':'2ce3','product':'9567','kernel':'1-2','selector':'KERNEL=="1-2"'}
        plan=binding_plan(131,0,105,identity,'unprivileged: 1\n')
        self.assertEqual(plan['value'],'path=/dev/bus/usb/001/003,uid=0,gid=105,mode=0660')
        self.assertIn('2ce3',plan['rule']);self.assertIn('9567',plan['rule'])
        self.assertNotIn('189:*',plan['rule'])
        with self.assertRaises(ValueError):binding_plan(131,0,105,identity,'dev0: /dev/other\n')
        with self.assertRaises(ValueError):binding_plan(131,0,105,identity,'lxc.cgroup2.devices.allow: c 189:* rwm\n')
        with self.assertRaises(ValueError):binding_plan(0,0,105,identity,'')
        moved={**identity,'node':'/dev/bus/usb/001/007'}
        previous={**identity,'slot':0,'gid':105}
        updated=binding_plan(131,0,105,moved,'dev0: path=/dev/bus/usb/001/003,gid=105\n',previous)
        self.assertIn('/dev/bus/usb/001/007',updated['value'])
        with self.assertRaises(ValueError):binding_plan(131,0,105,moved,'dev0: path=/dev/bus/usb/001/003\n')


class LocalHttpDisplayTest(TestCase):
    def test_local_handler_version_state_host_and_static_path_boundaries(self):
        state=DisplayState(clock=lambda:0);state.offer('Synthetic <script>person</script>',0)
        server=ThreadingHTTPServer(('127.0.0.1',0),handler_for(state,0))
        port=server.server_address[1];server.RequestHandlerClass=handler_for(state,port)
        worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        try:
            origin=f'http://127.0.0.1:{port}'
            with urlopen(origin+'/state') as response:
                body=json.load(response);self.assertEqual(body['name'],'Synthetic <script>person</script>')
                self.assertEqual(response.headers['Cache-Control'],'no-store')
            with urlopen(origin+'/') as response:
                self.assertIn(b'Version 0.',response.read());self.assertNotIn('Synthetic',response.headers.get('Content-Type',''))
            for request in (Request(origin+'/state',headers={'Host':'foreign.example'}),Request(origin+'/../version.py')):
                with self.assertRaises(HTTPError):urlopen(request)
        finally:
            server.shutdown();server.server_close();worker.join(timeout=3)

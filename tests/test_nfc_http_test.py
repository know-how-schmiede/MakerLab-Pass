"""Explicit private-LAN HTTP enrollment policy; no real readers or network calls."""
from unittest import TestCase
from unittest.mock import patch

from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

import test_nfc_enrollment as enrollment
UID=enrollment.UID
from makerlab_pass import create_app
from makerlab_pass.models import AuditEvent, SystemSetting
from makerlab_pass.nfc_models import EnrollmentCredential, NfcEnrollment
from tools.nfc_enrollment import EnrollmentClient
from tools.nfc_reader import ReaderError


class NfcHttpTest(TestCase):
    setUp=enrollment.NfcEnrollmentTest.setUp
    add_account=enrollment.NfcEnrollmentTest.add_account
    login=enrollment.NfcEnrollmentTest.login
    post=enrollment.NfcEnrollmentTest.post
    form=enrollment.NfcEnrollmentTest.form
    start=enrollment.NfcEnrollmentTest.start
    save=enrollment.NfcEnrollmentTest.save
    card=enrollment.NfcEnrollmentTest.card
    active=enrollment.NfcEnrollmentTest.active

    def device_call(self, path, body=None, token=None, **extra):
        return enrollment.NfcEnrollmentTest.device_call(self,path,body,token,**{'X-MakerLab-HTTP-Test':'1',**extra})

    connect_station=enrollment.NfcEnrollmentTest.connect_station
    capture=enrollment.NfcEnrollmentTest.capture

    def configure(self, enabled=True, revision='0', **extra):
        data={'revision':revision,**({'enabled':'yes'} if enabled else {}),**extra}
        return self.post('/admin/settings/nfc-reader-http-test',data)

    def lan(self):
        self.app.config['MAKERLAB_CONFIG']['public_url']='http://192.168.1.167:8080'

    def test_default_off_then_complete_private_http_enrollment_without_certificate(self):
        self.lan(); self.login(); target=self.add_account()
        self.assertEqual(self.device_call('status',{}).status_code,403)
        self.assertEqual(self.configure().status_code,302)
        page=self.client.get(f'/admin/accounts/{target}/cards')
        self.assertIn('Private HTTP test mode is active',page.text)
        token=self.connect_station(); location=self.start(target)
        self.assertEqual(self.capture(token,location).status_code,200)
        self.assertIn(UID,self.client.get(location).text)
        self.assertEqual(self.save(location).status_code,302)
        self.assertEqual(len(self.active(target)),1)

    def test_off_switch_revokes_links_and_pending_preview_preserves_saved_card(self):
        self.lan(); self.login(); self.configure(); target=self.add_account(); old=self.card(target)
        token=self.connect_station(); location=self.start(target,mode='replace',replace_tag_id=str(old))
        self.capture(token,location,'11223344')
        self.assertEqual(self.configure(False,'1').status_code,302)
        self.assertEqual(self.device_call('poll',token=token).status_code,403)
        self.assertEqual(self.active(target),[old])
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(EnrollmentCredential)))
            self.assertTrue(all(job.uid_ciphertext is None and job.state == 'cancelled' for job in db.scalars(select(NfcEnrollment))))

    def test_opt_in_required_on_both_backend_and_reader_client(self):
        self.lan(); self.login(); self.configure()
        response=enrollment.NfcEnrollmentTest.device_call(self,'status',{})
        self.assertEqual(response.status_code,403)
        for origin in ('http://10.1.2.3:8080','http://172.20.1.2:8080','http://192.168.1.167:8080'):
            with self.assertRaises(ReaderError):EnrollmentClient(origin)
            client=EnrollmentClient(origin,http_test=True)
            self.assertTrue(client.http_test)
        for origin in ('http://8.8.8.8','http://169.254.1.2','http://portal.example.edu','http://172.32.0.1'):
            with self.assertRaises(ReaderError):EnrollmentClient(origin,http_test=True)

    def test_production_and_nonprivate_portal_cannot_enable_http(self):
        self.login()
        for mode,origin in (('production','https://portal.example.edu'),('production','http://192.168.1.167:8080'),
                            ('homeoffice','http://8.8.8.8'),('homeoffice','http://portal.example.edu')):
            self.app.config['MAKERLAB_CONFIG'].update(mode=mode,public_url=origin)
            self.assertEqual(self.configure().status_code,400)
        self.app.config['MAKERLAB_CONFIG'].update(mode='production',public_url='https://portal.example.edu')
        token = self.connect_station()
        self.assertEqual(self.device_call('poll', token=token).status_code, 200)

    def test_settings_require_system_admin_csrf_and_current_revision(self):
        self.lan(); self.login(self.add_account('admin'))
        self.assertEqual(self.configure().status_code,403)
        self.login()
        self.assertEqual(self.client.post('/admin/settings/nfc-reader-http-test',data={'enabled':'yes','revision':'0'}).status_code,400)
        self.assertEqual(self.configure().status_code,302)
        self.assertEqual(self.configure(False,'0').status_code,409)
        self.assertEqual(self.configure(False,'bad').status_code,400)
        self.assertEqual(self.post('/admin/settings/nfc-reader-http-test',{'revision':'1','enabled':'invalid'}).status_code,400)

    def test_setting_survives_new_app_and_unchanged_save_preserves_pair(self):
        self.lan(); self.login(); self.configure(); token=self.connect_station()
        self.assertEqual(self.configure(True,'1').status_code,302)
        self.assertEqual(self.device_call('poll',token=token).status_code,200)
        app=create_app(self.config_file)
        try:
            client=app.test_client(); self.login(client=client)
            self.assertIn('name="enabled" value="yes" checked',client.get('/admin/settings').text)
        finally:
            app.extensions['makerlab_engine'].dispose()

    def test_failed_audit_rolls_back_switch_and_reader_revocation(self):
        self.lan(); self.login(); self.configure(); token=self.connect_station()
        with patch('makerlab_pass.nfc_cards.audit',side_effect=OperationalError('synthetic',{},Exception())):
            self.assertEqual(self.configure(False,'1').status_code,503)
        self.assertEqual(self.device_call('poll',token=token).status_code,200)
        with Session(self.engine) as db:
            events=list(db.scalars(select(AuditEvent).where(AuditEvent.action=='nfc.http_test_changed')))
            self.assertEqual(len(events),1)
            self.assertNotIn(UID,events[0].changes_json)

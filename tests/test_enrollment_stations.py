"""Synthetic persistent station workflows, ownership and concurrent reservations."""
from concurrent.futures import ThreadPoolExecutor
import re
from unittest import TestCase
from unittest.mock import patch

from sqlalchemy import select, text, Table, MetaData
from sqlalchemy.orm import Session
from sqlalchemy.exc import OperationalError

import test_nfc_enrollment as enrollment
import test_kiosk_display as display
from makerlab_pass.accounts import now
from makerlab_pass.models import AccountSession, AuditEvent, Person, UserAccount, SystemSetting
from makerlab_pass.nfc_models import NfcEnrollment, EnrollmentCredential
from makerlab_pass.station_models import Station
from makerlab_pass.permissions import default_policy, POLICY_KEY
from makerlab_pass.database import make_engine, migration_config, migrate, check_database
from alembic import command
import json


class EnrollmentStationTest(TestCase):
    setUp = enrollment.NfcEnrollmentTest.setUp
    add_account = enrollment.NfcEnrollmentTest.add_account
    login = enrollment.NfcEnrollmentTest.login
    post = enrollment.NfcEnrollmentTest.post
    form = enrollment.NfcEnrollmentTest.form
    save = enrollment.NfcEnrollmentTest.save
    active = enrollment.NfcEnrollmentTest.active
    card = enrollment.NfcEnrollmentTest.card
    display_key = display.KioskDisplayTest.key
    device_call = enrollment.NfcEnrollmentTest.device_call

    def station(self):
        with Session(self.engine) as db:
            identifier = len(list(db.scalars(select(Station)))) + 1
            row = Station(code=f'station-{identifier}', name=f'Synthetic station {identifier}')
            db.add(row); db.commit()
            return row.id

    def issue(self, station):
        with Session(self.engine) as db:
            revision = db.get(Station, station).revision
        response = self.post(f'/admin/settings/stations/{station}/enrollment-key',
            {'action': 'issue', 'confirm': 'yes', 'revision': str(revision)})
        self.assertEqual(response.status_code, 200)
        return re.search(r'data-enrollment-key>([^<]+)', response.text)[1]

    def device(self, token, endpoint='poll', body=None, **extra):
        return self.app.test_client(use_cookies=False).post('/api/enrollment-station/' + endpoint,
            json=body if body is not None else {'reader_ready': True}, headers={
                'X-MakerLab-Enrollment': '1', 'X-MakerLab-HTTP-Test': '1',
                'Authorization': 'Bearer ' + token, **extra})

    def ready(self):
        self.login()
        station = self.station()
        token = self.issue(station)
        self.assertEqual(self.device(token).status_code, 200)
        return station, token

    def start(self, target, station, client=None, **values):
        values = self.form(target, station_id=str(station), **values)
        response = self.post(f'/admin/accounts/{target}/cards/scan', values, client=client)
        self.assertEqual(response.status_code, 302)
        self.assertIn('/scan/', response.location)
        return response.location

    def capture(self, token, location, uid=enrollment.UID):
        return self.device(token, 'capture', {'job_id': location.rsplit('/', 1)[1], 'uid': uid})

    def job(self, location):
        with Session(self.engine) as db:
            return db.get(NfcEnrollment, location.rsplit('/', 1)[1])

    def test_registered_station_scan_review_save_and_resume(self):
        station, token = self.ready(); target = self.add_account()
        page = self.client.get(f'/admin/accounts/{target}/cards').text
        self.assertIn('Synthetic station 1 · Available', page)
        location = self.start(target, station)
        self.assertEqual(self.device(token).json['job_id'], self.job(location).id)
        self.assertIn('Synthetic station 1 · Busy', self.client.get(f'/admin/accounts/{target}/cards').text)
        self.assertEqual(self.capture(token, location).status_code, 200)
        self.assertEqual(self.active(target), [])
        self.assertIn(enrollment.UID, self.client.get(location).text)
        self.assertNotIn(enrollment.UID, self.job(location).uid_ciphertext)
        self.assertEqual(self.save(location).status_code, 302)
        self.assertEqual(self.save(location).status_code, 302)
        self.assertEqual(len(self.active(target)), 1)
        self.assertIsNone(self.job(location).uid_ciphertext)
        self.assertIsNone(self.device(token).json['job_id'])
        self.assertNotIn(token, self.client.get('/admin/settings/stations').text)
        with Session(self.engine) as db:
            self.assertNotEqual(db.get(EnrollmentCredential, station).secret_digest, token)

    def test_replacement_cancel_expiry_and_reader_failure_preserve_old_card(self):
        station, token = self.ready(); target = self.add_account(); old = self.card(target)
        for reason in ('cancel', 'expiry', 'reader'):
            self.device(token)
            location = self.start(target, station, mode='replace', replace_tag_id=str(old))
            self.assertEqual(self.capture(token, location, enrollment.NEXT).status_code, 200)
            if reason == 'cancel':
                self.post(location, {'action': 'cancel'})
            elif reason == 'expiry':
                with Session(self.engine) as db:
                    db.get(NfcEnrollment, self.job(location).id).expires_at = now() - 1; db.commit()
            else:
                self.device(token, body={'reader_ready': False})
            self.assertEqual(self.save(location).status_code, 409)
            self.assertEqual(self.active(target), [old])
            self.assertIsNone(self.job(location).uid_ciphertext)

    def test_replacement_and_employee_limit_reuse_existing_card_rules(self):
        station, token = self.ready(); target = self.add_account()
        with Session(self.engine) as db:
            db.get(Person, db.get(UserAccount, target).person_id).person_group = 'employee'; db.commit()
        first = self.card(target); self.card(target, enrollment.NEXT)
        location = self.start(target, station)
        self.capture(token, location, '11223344'); self.save(location)
        self.assertEqual(len(self.active(target)), 3)
        response = self.post(f'/admin/accounts/{target}/cards/scan', self.form(target, station_id=str(station)))
        self.assertNotIn('/scan/', response.location)
        location = self.start(target, station, mode='replace', replace_tag_id=str(first))
        self.capture(token, location, '22334455'); self.save(location)
        self.assertEqual(len(self.active(target)), 3); self.assertNotIn(first, self.active(target))

    def test_second_station_cannot_capture_and_different_sessions_cannot_review(self):
        station, token = self.ready(); target = self.add_account(); location = self.start(target, station)
        other = self.station(); other_key = self.issue(other); self.device(other_key)
        self.assertEqual(self.capture(other_key, location).status_code, 409)
        other_browser = self.app.test_client(); self.login(client=other_browser)
        self.assertEqual(other_browser.get(location).status_code, 404)
        self.assertEqual(self.post(location, {'action': 'cancel'}, client=other_browser).status_code, 404)
        self.assertEqual(self.capture(token, location).status_code, 200)

    def test_logout_and_idle_session_invalidate_jobs_without_renewal_from_polling(self):
        for expire in ('logout', 'idle'):
            station, token = self.ready(); target = self.add_account(); location = self.start(target, station)
            with Session(self.engine) as db:
                auth = db.scalar(select(AccountSession).where(AccountSession.session_digest == self.job(location).session_digest))
                before = auth.last_seen_at
            self.device(token)
            with Session(self.engine) as db:
                self.assertEqual(db.get(AccountSession, auth.id).last_seen_at, before)
            if expire == 'logout':
                self.post('/logout')
            else:
                with Session(self.engine) as db:
                    db.get(AccountSession, auth.id).last_seen_at = 0; db.commit()
            self.assertEqual(self.capture(token, location).status_code, 409)
            self.assertIsNone(self.device(token).json['job_id'])

    def test_revocation_rotation_deactivation_and_offline_release_reservations(self):
        for reason in ('rotate', 'revoke', 'inactive', 'offline'):
            station, token = self.ready(); target = self.add_account(); location = self.start(target, station)
            self.capture(token, location)
            if reason == 'rotate':
                new_token = self.issue(station)
                self.assertEqual(self.device(token).status_code, 403)
                self.assertIsNone(self.device(new_token).json['job_id'])
            else:
                with Session(self.engine) as db:
                    if reason == 'revoke': db.delete(db.get(EnrollmentCredential, station))
                    if reason == 'inactive': db.get(Station, station).is_active = False
                    if reason == 'offline': db.get(EnrollmentCredential, station).last_seen_at = now()-11
                    db.commit()
            self.assertEqual(self.save(location).status_code, 409)
            self.assertEqual(self.active(target), [])
            self.assertIsNone(self.job(location).uid_ciphertext)

    def test_device_secrets_are_separate_and_browser_csrf_still_required(self):
        self.login(); self.post('/admin/settings/nfc-reader-http-test', {'revision': '0', 'enabled': 'yes'})
        station, token = self.ready(); display_token = self.display_key(station)
        self.assertEqual(self.device(display_token).status_code, 403)
        self.assertEqual(self.app.test_client(use_cookies=False).post('/api/kiosk-display/status', json={}, headers={
            'X-MakerLab-Enrollment': '1', 'X-MakerLab-HTTP-Test': '1', 'Authorization': 'Bearer '+token}).status_code, 403)
        for extra in ({'Origin': 'http://foreign.example'}, {'Cookie': 'session=anything'}):
            self.assertEqual(self.device(token, **extra).status_code, 403)
        self.assertEqual(self.client.post(f'/admin/settings/stations/{station}/enrollment-key', data={'action': 'revoke'}).status_code, 400)
        self.post('/admin/settings/nfc-reader-http-test', {'revision': '1'})
        self.assertEqual(self.device(token).status_code, 403)

    def test_display_is_paused_while_reserved_and_resumes_after_cancel(self):
        self.login(); self.post('/admin/settings/nfc-reader-http-test', {'revision': '0', 'enabled': 'yes'})
        station, token = self.ready(); display_token = self.display_key(station)
        target = self.add_account(); self.card(target)
        def scan():
            return self.app.test_client(use_cookies=False).post('/api/kiosk-display/scan', json={'uid': enrollment.UID},
                headers={'X-MakerLab-Enrollment': '1', 'X-MakerLab-HTTP-Test': '1', 'Authorization': 'Bearer '+display_token}).json
        self.assertEqual(scan()['state'], 'person')
        location = self.start(target, station, mode='replace', replace_tag_id=str(self.active(target)[0]))
        self.assertEqual(scan()['state'], 'idle')
        self.post(location, {'action': 'cancel'})
        self.assertEqual(scan()['state'], 'person')

    def test_concurrent_reservations_only_one_wins_and_stations_are_independent(self):
        station, token = self.ready(); target = self.add_account()
        form = self.form(target, station_id=str(station))
        cookie = self.client.get_cookie('session').value
        with self.client.session_transaction() as jar: csrf = jar['csrf']
        def reserve(_):
            client = self.app.test_client(); client.set_cookie('session', cookie)
            return client.post(f'/admin/accounts/{target}/cards/scan', data={**form, 'csrf': csrf}).status_code
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(reserve, range(2))), [302, 409])
        other = self.station(); other_key = self.issue(other); self.device(other_key)
        self.start(target, other)

    def test_permission_revocation_releases_job_and_denies_direct_calls(self):
        station, token = self.ready(); actor = self.add_account('admin'); target = self.add_account()
        self.login(actor); location = self.start(target, station)
        with Session(self.engine) as db:
            policy = default_policy(); policy['admin']['nfc.manage'] = False
            db.add(SystemSetting(key=POLICY_KEY, value_json=json.dumps({'revision': 1, 'roles': policy}))); db.commit()
        self.assertIsNone(self.device(token).json['job_id'])
        self.assertIsNone(self.job(location).uid_ciphertext)
        self.assertEqual(self.post(location, {'action': 'save', 'confirm_save': 'yes'}).status_code, 403)
        self.assertEqual(self.post(f'/admin/settings/stations/{station}/enrollment-key', {'action': 'issue'}).status_code, 403)

    def test_capture_retry_snapshot_changes_and_audit_rollback(self):
        station, token = self.ready(); target = self.add_account(); location = self.start(target, station)
        self.assertEqual(self.capture(token, location).status_code, 200)
        self.assertEqual(self.capture(token, location).status_code, 200)
        self.assertEqual(self.capture(token, location, enrollment.NEXT).status_code, 409)
        with patch('makerlab_pass.nfc_cards.audit', side_effect=OperationalError('synthetic', {}, Exception())):
            self.assertEqual(self.save(location).status_code, 503)
        self.assertEqual(self.active(target), [])
        self.assertEqual(self.job(location).state, 'captured')
        self.card(target, enrollment.NEXT)
        self.assertEqual(self.save(location).status_code, 409)

    def test_bad_device_bodies_offline_station_and_german_ui(self):
        station, token = self.ready(); target = self.add_account()
        for body in ({}, {'reader_ready': 'yes'}, {'reader_ready': True, 'uid': enrollment.UID}):
            self.assertEqual(self.device(token, body=body).status_code, 400)
        self.device(token, body={'reader_ready': False})
        self.assertEqual(self.post(f'/admin/accounts/{target}/cards/scan', self.form(target, station_id=str(station))).status_code, 409)
        self.post('/profile/language', {'ui_language': 'de'})
        page = self.client.get(f'/admin/accounts/{target}/cards').text
        self.assertIn('Erfassungsstation', page)
        self.assertIn('Station auswählen', page)
        self.assertNotIn('Vorübergehende Readerkopplung', page)


    def test_overview_replaces_pairing_and_preselects_station_without_starting_scan(self):
        station, token = self.ready(); target = self.add_account()
        page = self.client.get('/admin/nfc-reader')
        self.assertEqual(page.status_code, 200)
        self.assertIn('Registered enrollment stations', page.text)
        self.assertNotIn('name="code"', page.text)
        self.assertNotIn('Connect reader', self.client.get('/admin/nfc-cards').text)
        response = self.client.get(f'/admin/nfc-reader?account_id={target}&station_id={station}')
        self.assertEqual(response.status_code, 302)
        self.assertIn(f'station_id={station}', response.location)
        self.assertIn(f'value="{station}"  selected', self.client.get(response.location).text)
        self.assertIsNone(self.device(token).json['job_id'])
        self.assertEqual(self.post('/admin/nfc-reader', {'action': 'pair', 'code': 'OLDCODE000'}).status_code, 405)
        for endpoint in ('pair', 'poll', 'capture'):
            self.assertEqual(self.app.test_client().post('/api/nfc-reader/'+endpoint, json={}).status_code, 404)
        self.assertEqual(self.post(f'/admin/accounts/{target}/cards/scan', self.form(target)).status_code, 400)

    def test_station_overview_respects_scope_offline_and_missing_setup(self):
        self.login(); target = self.add_account()
        self.assertIn('No enrollment station registered', self.client.get('/admin/nfc-reader').text)
        station = self.station(); token = self.issue(station)
        self.assertEqual(self.client.get(f'/admin/nfc-reader?account_id={target}&station_id={station}').status_code, 409)
        self.device(token)
        admin = self.add_account('admin'); self.login(admin)
        account_choices = re.search(r'<select name="account_id".*?</select>', self.client.get('/admin/nfc-reader').text, re.S)[0]
        self.assertNotIn(f'value="{self.admin_id}"', account_choices)
        self.assertNotIn('Configure enrollment stations', self.client.get('/admin/nfc-reader').text)
        self.assertEqual(self.client.get(f'/admin/nfc-reader?account_id={self.admin_id}&station_id={station}').status_code, 403)
        self.login(target)
        self.assertEqual(self.client.get('/admin/nfc-reader').status_code, 403)

    def test_upgrade_0020_retires_only_old_pairing_and_preserves_station_jobs_and_cards(self):
        station, token = self.ready(); target = self.add_account(); self.card(target)
        location = self.start(target, station, mode='replace', replace_tag_id=str(self.active(target)[0]))
        self.capture(token, location, enrollment.NEXT)
        legacy_dir = self.directory/'legacy-0020'; legacy_dir.mkdir()
        engine = make_engine({'data_dir': legacy_dir}); self.addCleanup(engine.dispose)
        tables = ('study_programs', 'people', 'user_accounts', 'sessions', 'stations', 'nfc_tags',
                  'nfc_enrollments', 'kiosk_credentials', 'enrollment_credentials')
        with engine.begin() as connection, self.engine.connect() as source:
            config = migration_config(); config.attributes['connection'] = connection
            command.upgrade(config, '0020')
            for name in tables:
                rows = [dict(row) for row in source.execute(text(f'SELECT * FROM {name}')).mappings()]
                if rows:
                    connection.execute(Table(name, MetaData(), autoload_with=connection).insert(), rows)
            before = {name: connection.execute(text(f'SELECT * FROM {name} ORDER BY 1')).mappings().all() for name in tables}
            session = self.job(location).session_digest
            connection.execute(text("INSERT INTO nfc_reader_links VALUES (777, :secret, :code, 'Legacy reader', :account, :session, :expires, :seen)"),
                dict(secret='a'*64, code='b'*64, account=self.admin_id, session=session, expires=now()+300, seen=now()))
            connection.execute(text("INSERT INTO nfc_enrollments (id,link_id,account_id,expires_at,snapshot,state,uid_ciphertext) VALUES (:id,777,:account,:expires,'[]','captured','synthetic encrypted preview')"),
                dict(id='f'*48, account=target, expires=now()+60))
        migrate(engine); migrate(engine)
        self.assertEqual(check_database(engine), '0022')
        with engine.connect() as connection:
            for name in tables:
                after = [dict(row) for row in connection.execute(text(f'SELECT * FROM {name} ORDER BY 1')).mappings()]
                expected = [{key: value for key, value in dict(row).items() if key != 'link_id'} for row in before[name]]
                self.assertEqual(after, expected, name)
            self.assertFalse(connection.execute(text("SELECT name FROM sqlite_master WHERE name='nfc_reader_links'")).first())
            self.assertFalse(connection.execute(text('PRAGMA foreign_key_check')).first())

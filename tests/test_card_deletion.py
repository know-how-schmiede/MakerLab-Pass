"""Explicit deletion permits a fresh registration without losing personal history."""
from concurrent.futures import ThreadPoolExecutor
import json
from unittest import TestCase
from unittest.mock import patch

from sqlalchemy import select, text, Table, MetaData
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from alembic import command

import test_nfc_enrollment as enrollment
import test_permissions as permissions
from makerlab_pass.accounts import now
from makerlab_pass.models import UserAccount, Person, AuditEvent, SystemSetting
from makerlab_pass.nfc_models import NfcEnrollment
from makerlab_pass.station_models import NfcTag, Station, StationCertificate, TerminalScan, TerminalSession, Visit
from makerlab_pass.permissions import POLICY_KEY, default_policy, ROLES
from makerlab_pass.database import make_engine, migration_config, migrate, check_database


class CardDeletionTest(TestCase):
    setUp = enrollment.NfcEnrollmentTest.setUp
    add_account = enrollment.NfcEnrollmentTest.add_account
    login = enrollment.NfcEnrollmentTest.login
    post = enrollment.NfcEnrollmentTest.post
    card = enrollment.NfcEnrollmentTest.card
    form = enrollment.NfcEnrollmentTest.form
    connect_station = enrollment.NfcEnrollmentTest.connect_station
    device_call = enrollment.NfcEnrollmentTest.device_call
    start = enrollment.NfcEnrollmentTest.start
    capture = enrollment.NfcEnrollmentTest.capture
    save = enrollment.NfcEnrollmentTest.save
    active = enrollment.NfcEnrollmentTest.active

    def location(self, target, card):
        return f'/admin/accounts/{target}/cards/{card}/delete'

    def remove(self, target, card, **values):
        return self.post(self.location(target, card), {'confirmed': 'yes', 'revision': '1', **values})

    def references(self, target, card):
        with Session(self.engine) as db:
            station = Station(code='card-references', name='Synthetic terminal')
            db.add(station); db.flush()
            certificate = StationCertificate(station_id=station.id, fingerprint_sha256='f'*64,
                valid_from=0, valid_until=now()+3600)
            db.add(certificate); db.flush()
            person = db.get(UserAccount, target).person_id
            visit = Visit(person_id=person, person_group_at_arrival='student', arrived_at=now()-60)
            db.add(visit); db.flush()
            db.add(TerminalScan(station_id=station.id, certificate_id=certificate.id, tag_id=card,
                request_digest='a'*64, nonce='b'*64, scanned_at=now(), expires_at=now()+60,
                action='in', visit_id=visit.id))
            db.add(TerminalSession(account_id=target, station_id=station.id, certificate_id=certificate.id,
                tag_id=card, scan_nonce='b'*64, session_digest='c'*64, created_at=now(),
                last_seen_at=now(), expires_at=now()+600))
            db.commit()
            return station.id, visit.id

    def test_confirmed_delete_invalidates_references_and_requires_fresh_scan_to_register(self):
        target = self.add_account(); old = self.card(target); self.login(); token = self.connect_station()
        station, visit = self.references(target, old)
        location = self.start(target, mode='replace', replace_tag_id=str(old))
        self.capture(token, location, enrollment.NEXT)
        with Session(self.engine) as db:
            db.add(NfcEnrollment(id='e'*48, station_id=station, account_id=target,
                session_digest=db.get(NfcEnrollment, location.rsplit('/',1)[1]).session_digest,
                expires_at=now()+60, snapshot='[]', state='committed', saved_tag_id=old,
                uid_digest=db.get(NfcTag, old).uid_digest))
            db.commit()
        preview = self.client.get(self.location(target, old))
        self.assertIn('Delete card assignment?', preview.text)
        self.assertEqual(self.active(target), [old])
        self.assertEqual(self.remove(target, old).status_code, 302)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(NfcTag, old))
            self.assertIsNotNone(db.get(Visit, visit))
            self.assertIsNone(db.scalar(select(TerminalSession)))
            self.assertEqual(db.get(TerminalScan, station).expires_at, 0)
            self.assertIsNone(db.get(TerminalScan, station).tag_id)
            jobs = list(db.scalars(select(NfcEnrollment)))
            self.assertTrue(all(j.uid_ciphertext is None and j.replace_tag_id is None and j.saved_tag_id is None for j in jobs))
            self.assertEqual(db.get(NfcEnrollment, location.rsplit('/',1)[1]).state, 'cancelled')
            event = db.scalar(select(AuditEvent).where(AuditEvent.action == 'nfc.deleted'))
            self.assertNotIn(enrollment.UID, event.changes_json)
        self.assertEqual(self.save(location).status_code, 409)
        self.assertEqual(self.capture(token, location).status_code, 409)
        # A new explicit station transaction can now register that same physical UID.
        fresh = self.start(target); self.capture(token, fresh)
        self.assertEqual(self.active(target), [])
        self.assertEqual(self.save(fresh).status_code, 302)
        self.assertEqual(len(self.active(target)), 1)
        self.assertGreater(self.active(target)[0], old)
        self.assertEqual(self.remove(target, old).status_code, 404)
        self.assertEqual(len(self.active(target)), 1)

    def test_csrf_confirmation_revision_and_scope_are_required(self):
        target = self.add_account(); other = self.add_account(); card = self.card(target); self.login()
        path = self.location(target, card)
        self.assertEqual(self.client.post(path, data={'confirmed': 'yes', 'revision': '1'}).status_code, 400)
        self.assertEqual(self.remove(target, card, confirmed='').status_code, 400)
        self.assertEqual(self.remove(target, card, revision='2').status_code, 409)
        self.assertEqual(self.remove(other, card).status_code, 404)
        self.assertEqual(self.active(target), [card])
        self.login(target)
        self.assertEqual(self.client.get(path).status_code, 403)
        self.assertEqual(self.remove(target, card).status_code, 403)

    def test_permission_defaults_stored_policy_grant_revoke_and_protected_account(self):
        target = self.add_account(); admin = self.add_account('admin'); card = self.card(target)
        with Session(self.engine) as db:
            policy = default_policy()
            for role in ROLES: policy[role].pop('nfc.delete')
            db.add(SystemSetting(key=POLICY_KEY, value_json=json.dumps({'revision': 1, 'roles': policy}))); db.commit()
        self.login(admin)
        self.assertNotIn(self.location(target, card), self.client.get(f'/admin/accounts/{target}/cards').text)
        self.assertEqual(self.remove(target, card).status_code, 403)
        self.login()
        form = permissions.PermissionsTest.matrix_form(self, [('admin', 'nfc.delete', True)])
        self.assertEqual(self.post('/admin/settings/permissions', form).status_code, 302)
        protected = self.card(self.admin_id, enrollment.NEXT)
        self.login(admin)
        self.assertEqual(self.client.get(self.location(self.admin_id, protected)).status_code, 403)
        self.assertIn(self.location(target, card), self.client.get('/admin/nfc-cards').text)
        self.assertEqual(self.remove(target, card).status_code, 302)
        new = self.card(target)
        self.login()
        form = permissions.PermissionsTest.matrix_form(self, [('admin', 'nfc.delete', False)])
        self.post('/admin/settings/permissions', form)
        self.login(admin)
        self.assertEqual(self.remove(target, new).status_code, 403)

    def test_failed_audit_rolls_back_card_and_live_references(self):
        target = self.add_account(); card = self.card(target); station, visit = self.references(target, card); self.login()
        with patch('makerlab_pass.nfc_cards.audit', side_effect=OperationalError('synthetic', {}, Exception())):
            self.assertEqual(self.remove(target, card).status_code, 503)
        self.assertEqual(self.active(target), [card])
        with Session(self.engine) as db:
            self.assertEqual(db.get(TerminalScan, station).tag_id, card)
            self.assertIsNotNone(db.scalar(select(TerminalSession)))
            self.assertIsNotNone(db.get(Visit, visit))

    def test_parallel_deletions_only_remove_once_and_old_form_cannot_delete_new_card(self):
        target = self.add_account(); card = self.card(target); self.login()
        self.client.get(self.location(target, card))
        cookie = self.client.get_cookie('session').value
        with self.client.session_transaction() as jar: csrf = jar['csrf']
        def remove(_):
            client = self.app.test_client(); client.set_cookie('session', cookie)
            return client.post(self.location(target, card), data={'csrf': csrf, 'confirmed': 'yes', 'revision': '1'}).status_code
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(remove, range(2))), [302,404])
        new = self.card(target)
        self.assertGreater(new, card)
        self.assertEqual(remove(0), 404)
        self.assertEqual(self.active(target), [new])
        with Session(self.engine) as db:
            self.assertEqual(len(list(db.scalars(select(AuditEvent.id).where(AuditEvent.action == 'nfc.deleted')))), 1)

    def test_account_readiness_notice_explains_display_gate_without_weakening_it(self):
        target = self.add_account(); card = self.card(target); self.login()
        for field, value, message in (('status', 'pending', 'until the account is active'),
                ('must_change_password', True, 'initial password change'),
                ('email_verified_at', None, 'until account setup is complete')):
            with Session(self.engine) as db:
                account = db.get(UserAccount, target)
                previous = getattr(account, field); setattr(account, field, value); db.commit()
            self.assertIn(message, self.client.get(f'/admin/accounts/{target}/cards').text)
            with Session(self.engine) as db:
                setattr(db.get(UserAccount, target), field, previous); db.commit()
        self.assertEqual(self.active(target), [card])

    def test_terminal_display_rechecks_assignment_after_delete_and_new_registration(self):
        import test_kiosk_display as display
        self.login(); self.post('/admin/settings/nfc-reader-http-test', {'revision': '0', 'enabled': 'yes'})
        token = self.connect_station(); station = self.enrollment_station_id
        display_token = display.KioskDisplayTest.key(self, station)
        target = self.add_account(); card = self.card(target)
        def scan():
            return self.app.test_client(use_cookies=False).post('/api/kiosk-display/scan', json={'uid': enrollment.UID},
                headers={'X-MakerLab-Enrollment':'1','X-MakerLab-HTTP-Test':'1','Authorization':'Bearer '+display_token}).json
        self.assertEqual(scan()['state'], 'person')
        self.remove(target, card)
        self.assertEqual(scan()['state'], 'idle')
        location = self.start(target); self.capture(token, location); self.save(location)
        self.assertEqual(scan()['state'], 'person')

    def test_upgrade_0021_keeps_card_numbers_and_prevents_reuse(self):
        target = self.add_account(); card = self.card(target); self.references(target, card)
        directory = self.directory/'legacy-card-sequence'; directory.mkdir()
        engine = make_engine({'data_dir': directory}); self.addCleanup(engine.dispose)
        tables = ('study_programs','people','user_accounts','stations','station_certificates','nfc_tags',
                  'visits','terminal_scans','terminal_sessions')
        with engine.begin() as conn, self.engine.connect() as source:
            config = migration_config(); config.attributes['connection'] = conn
            command.upgrade(config, '0021')
            for name in tables:
                rows = [dict(row) for row in source.execute(text(f'SELECT * FROM {name}')).mappings()]
                if rows: conn.execute(Table(name, MetaData(), autoload_with=conn).insert(), rows)
            before = {name: conn.execute(text(f'SELECT * FROM {name} ORDER BY 1')).all() for name in tables}
        migrate(engine); migrate(engine)
        self.assertEqual(check_database(engine), '0023')
        with engine.begin() as conn:
            for name in tables:
                self.assertEqual(conn.execute(text(f'SELECT * FROM {name} ORDER BY 1')).all(), before[name])
            self.assertFalse(conn.execute(text('PRAGMA foreign_key_check')).first())
            person = conn.execute(text('SELECT person_id FROM nfc_tags LIMIT 1')).scalar()
            conn.execute(text('DELETE FROM terminal_sessions'))
            conn.execute(text('DELETE FROM terminal_scans'))
            conn.execute(text('DELETE FROM nfc_tags'))
            conn.execute(text("INSERT INTO nfc_tags (person_id,uid_digest,label,is_active,revision,created_at) VALUES (:person,:uid,'new',1,1,'synthetic')"),
                {'person': person, 'uid': 'd'*64})
            self.assertGreater(conn.execute(text('SELECT id FROM nfc_tags')).scalar(), card)

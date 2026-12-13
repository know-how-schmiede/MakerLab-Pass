"""Synthetic group bookings, attendance, matrix boundaries and atomic confirmations."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import io
import re
import unittest

from sqlalchemy import event, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from makerlab_pass.database import check_database, make_engine, migrate, migration_config
from makerlab_pass.models import AuditEvent, Person, UserAccount
from makerlab_pass.training_models import (InstructionAppointment, InstructionBooking, Training,
    TrainingAttempt, TrainingAssignment, TrainingPractice, TrainingRecord, TrainingVersion)
from makerlab_pass.certificate_models import Certificate
from makerlab_pass.permissions import load_policy, POLICY_KEY
from alembic import command
import test_personal_instruction as fixtures

ROOT = '/instruction-appointments'


class AppointmentTest(unittest.TestCase):
    setUp = fixtures.PersonalInstructionTest.setUp
    add_account = fixtures.PersonalInstructionTest.add_account
    login = fixtures.PersonalInstructionTest.login
    post = fixtures.PersonalInstructionTest.post
    setup_course = fixtures.PersonalInstructionTest.setup_course
    course = fixtures.PersonalInstructionTest.course
    start = fixtures.PersonalInstructionTest.start
    read = fixtures.PersonalInstructionTest.read
    grant = fixtures.PersonalInstructionTest.grant
    participant_post = fixtures.PersonalInstructionTest.participant_post
    protocol_post = fixtures.PersonalInstructionTest.protocol_post

    def create(self, course=None, **extra):
        course = course or self.course()
        self.login()
        data = dict(course_id=str(course['version']), date='2090-05-10', time='10:00',
                    duration_minutes='60', location='Workshop A', max_participants='10')
        data.update(extra)
        response = self.post(ROOT + '/new', data)
        self.assertEqual(response.status_code, 302)
        return int(response.location.rsplit('/', 1)[-1])

    def revision(self, appointment):
        with Session(self.engine) as db:
            return str(db.get(InstructionAppointment, appointment).edit_revision)

    def book(self, appointment, action='book', **extra):
        return self.post(f'{ROOT}/{appointment}/book', dict(revision=self.revision(appointment), action=action, **extra))

    def enroll(self, course, appointment, role='participant'):
        participant = self.add_account(role)
        _, attempt = self.start(course, participant)
        self.read(course, attempt)
        self.assertEqual(self.book(appointment).status_code, 302)
        with Session(self.engine) as db:
            booking = db.scalar(select(InstructionBooking).where(InstructionBooking.appointment_id == appointment,
                InstructionBooking.attempt_id == attempt))
            return participant, attempt, booking.id

    def edit_capacity(self, appointment, capacity, **extra):
        data = dict(revision=self.revision(appointment), date='2090-05-10', time='10:00',
                    duration_minutes='60', location='Workshop A', max_participants=capacity)
        data.update(extra)
        return self.post(f'{ROOT}/{appointment}/edit', data)

    def test_capacity_field_requires_positive_integer_and_database_rejects_invalid_limit(self):
        course = self.course()
        self.login()
        page = self.client.get(ROOT + '/new').text
        self.assertIn('type="number" name="max_participants" min="1" max="9999" step="1"', page)
        self.assertNotIn('<select name="max_participants"', page)
        data = dict(course_id=str(course['version']), date='2090-05-10', time='10:00', duration_minutes='60', location='A')
        self.assertEqual(self.post(ROOT + '/new', data).status_code, 400)
        for value in ('', '0', '-1', '1.5', '2e1', '10000', 'abc'):
            response = self.post(ROOT + '/new', {**data, 'max_participants': value})
            self.assertEqual(response.status_code, 400, value)
            self.assertIn('Enter a maximum participant count', response.text)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(InstructionAppointment)))
        for capacity in ('1', '9999'):
            identifier = self.create(course, max_participants=capacity)
            with Session(self.engine) as db:
                self.assertEqual(db.get(InstructionAppointment, identifier).max_participants, int(capacity))
            with self.assertRaises(IntegrityError):
                with self.engine.begin() as connection:
                    connection.execute(text('UPDATE instruction_appointments SET max_participants=0 WHERE id=:id'), {'id': identifier})

    def test_full_capacity_blocks_forged_booking_and_cancellation_releases_place(self):
        course = self.course()
        appointment = self.create(course, max_participants='2')
        first, _, _ = self.enroll(course, appointment)
        self.assertIn('1 places available', self.client.get(f'{ROOT}/{appointment}').text)
        self.enroll(course, appointment)
        third, attempt = self.start(course)
        self.read(course, attempt)
        for path in (f'{ROOT}/{appointment}', ROOT, '/appointments', '/portal'):
            page = self.client.get(path).text
            self.assertIn('Fully booked', page)
            self.assertIn('data-appointment-capacity="2"', page)
            self.assertNotIn('value="book"', page)
        before = self.revision(appointment)
        self.assertEqual(self.book(appointment, max_participants='9999').status_code, 409)
        self.assertEqual(self.revision(appointment), before)
        with Session(self.engine) as db:
            self.assertEqual(db.get(InstructionAppointment, appointment).max_participants, 2)
            self.assertEqual(len(db.scalars(select(InstructionBooking)).all()), 2)
        self.login(first)
        self.assertIn('value="unbook"', self.client.get(f'{ROOT}/{appointment}').text)
        self.assertEqual(self.book(appointment, 'unbook').status_code, 302)
        self.login(third)
        self.assertIn('value="book"', self.client.get(f'{ROOT}/{appointment}').text)
        self.assertEqual(self.book(appointment).status_code, 302)

    def test_capacity_edit_preserves_bookings_and_rejects_lower_limit_invalid_or_stale_changes(self):
        course = self.course()
        appointment = self.create(course, max_participants='2')
        self.enroll(course, appointment)
        self.enroll(course, appointment)
        self.login()
        original_revision = self.revision(appointment)
        response = self.edit_capacity(appointment, '1', location='Must not be saved')
        self.assertEqual(response.status_code, 400)
        self.assertIn('cannot be lower', response.text)
        self.assertIn('name="max_participants" min="1" max="9999" step="1" value="1"', response.text)
        self.assertEqual(self.edit_capacity(appointment, '').status_code, 400)
        with Session(self.engine) as db:
            current = db.get(InstructionAppointment, appointment)
            self.assertEqual((current.max_participants, current.location, str(current.edit_revision)), (2, 'Workshop A', original_revision))
            self.assertEqual(len(db.scalars(select(InstructionBooking)).all()), 2)
        self.assertEqual(self.edit_capacity(appointment, '2').status_code, 302)
        self.assertEqual(self.edit_capacity(appointment, '3').status_code, 302)
        self.assertEqual(self.edit_capacity(appointment, '4', revision=original_revision).status_code, 409)
        self.enroll(course, appointment)
        staff = self.add_account('staff')
        self.grant('staff', 'appointments.manage', False)
        self.login(staff)
        self.assertEqual(self.edit_capacity(appointment, '4').status_code, 403)

    def test_parallel_distinct_participants_cannot_overbook_last_place(self):
        course = self.course()
        appointment = self.create(course, max_participants='1')
        clients = [self.app.test_client(), self.app.test_client()]
        for client in clients:
            participant = self.add_account()
            _, attempt = self.start(course, participant, client)
            self.read(course, attempt, client)
        data = dict(action='book', revision=self.revision(appointment))
        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(lambda client: self.post(f'{ROOT}/{appointment}/book', data, client).status_code, clients))
        self.assertEqual(sorted(statuses), [302, 409])
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(InstructionBooking)).all()), 1)
            self.assertEqual(db.get(InstructionAppointment, appointment).max_participants, 1)

    def test_populated_0025_upgrade_keeps_existing_appointments_unlimited_and_bookings_intact(self):
        course = self.course()
        appointment = self.create(course, max_participants='1')
        _, _, booking = self.enroll(course, appointment)
        with self.engine.begin() as connection:
            connection.exec_driver_sql('ALTER TABLE instruction_appointments DROP COLUMN max_participants')
            connection.exec_driver_sql("UPDATE alembic_version SET version_num='0025'")
            before = connection.exec_driver_sql('SELECT * FROM instruction_appointments').all()
            booked = connection.exec_driver_sql('SELECT * FROM instruction_bookings').all()
        migrate(self.engine)
        migrate(self.engine)
        self.assertEqual(check_database(self.engine), '0026')
        with self.engine.connect() as connection:
            after = connection.exec_driver_sql('SELECT * FROM instruction_appointments').all()
            self.assertEqual([tuple(row[:-1]) for row in after], before)
            self.assertTrue(all(row[-1] is None for row in after))
            self.assertEqual(connection.exec_driver_sql('SELECT * FROM instruction_bookings').all(), booked)
            self.assertIsNone(connection.exec_driver_sql('PRAGMA foreign_key_check').first())
        self.enroll(course, appointment)
        self.login()
        self.assertIn('No participant limit (existing appointment)', self.client.get(f'{ROOT}/{appointment}').text)
        self.assertEqual(self.edit_capacity(appointment, '1').status_code, 400)
        self.assertEqual(self.edit_capacity(appointment, '2').status_code, 302)
        with Session(self.engine) as db:
            self.assertIsNotNone(db.get(InstructionBooking, booking))
            self.assertEqual(db.get(InstructionAppointment, appointment).max_participants, 2)

    def make_due(self, appointment):
        with Session(self.engine) as db:
            db.get(InstructionAppointment, appointment).starts_at = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
            db.commit()

    def group_data(self, appointment, present=(), **extra):
        page = self.client.get(f'{ROOT}/{appointment}').text
        data = dict(revision=self.revision(appointment),
            roster_snapshot=(re.search(r'name="roster_snapshot" value="([^"]+)"', page).group(1)
                             if 'name="roster_snapshot"' in page else 'not-authorized'),
            present=[str(value) for value in present], checked=['1', '2', '3'],
            notes='Group notes', action='confirm', confirmed='yes')
        data.update(extra)
        return data

    def conduct(self, appointment, present=(), **extra):
        return self.post(f'{ROOT}/{appointment}/conduct', self.group_data(appointment, present, **extra))

    def test_create_dashboard_book_cancel_and_rebook_without_read_side_effects(self):
        course = self.course()
        appointment = self.create(course)
        participant, attempt, booking = self.enroll(course, appointment)
        page = self.client.get('/portal').text
        self.assertIn('Personal instruction appointments', page)
        self.assertNotIn('coming soon', page)
        self.assertIn('1 booked places', page)
        self.assertIn('You are booked', page)
        self.assertNotIn('appointment-roster', page)
        self.assertEqual(self.book(appointment).status_code, 409)
        self.assertEqual(self.book(appointment, 'unbook').status_code, 302)
        self.assertEqual(self.book(appointment).status_code, 302)
        self.login()
        page = self.client.get(f'{ROOT}/{appointment}').text
        self.assertIn('Synthetic User', page)
        self.assertIn('Workshop A', page)
        self.assertIn('10.05.2090', page)
        self.assertIn('10:00', page)
        self.assertIn('1 booked places', self.client.get(ROOT).text)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingPractice)))
            self.assertIsNone(db.scalar(select(TrainingRecord)))
            self.assertEqual(db.get(InstructionAppointment, appointment).creator_account_id, self.admin_id)

    def test_personal_table_lists_all_appointments_for_every_active_role(self):
        course = self.course()
        scheduled = self.create(course)
        completed = self.create(course, date='2090-05-11')
        cancelled = self.create(course, date='2090-05-12')
        participant, attempt, booking = self.enroll(course, completed)
        with Session(self.engine) as db:
            db.get(Person, db.get(UserAccount, participant).person_id).first_name = 'Private-attendee'
            db.get(InstructionAppointment, completed).status = 'completed'
            db.get(TrainingAttempt, attempt).practice_confirmed_at = datetime.now(timezone.utc).isoformat()
            db.get(InstructionAppointment, cancelled).status = 'cancelled'
            db.commit()
        for role in ('participant', 'hiwi', 'staff', 'admin', 'system_admin'):
            self.login(self.add_account(role))
            response = self.client.get('/appointments')
            self.assertEqual(response.status_code, 200)
            self.assertIn('data-appointment-table', response.text)
            self.assertIn('training-records-table', response.text)
            self.assertIn('scope="col"', response.text)
            for identifier in (scheduled, completed, cancelled):
                self.assertIn(f'data-appointment="{identifier}"', response.text)
            self.assertIn('Scheduled', response.text)
            self.assertIn('Completed', response.text)
            self.assertIn('Cancelled', response.text)
            self.assertNotIn('Private-attendee', response.text)
            self.assertNotIn(f'test-{participant}@hs-pforzheim.de', response.text)
            nav = re.search(r'<nav class="wrap account-nav".*?</nav>', response.text, re.S).group()
            self.assertEqual(re.findall(r'href="([^"]+)"[^>]* aria-current="page"', nav), ['/appointments'])
        self.login(participant)
        self.assertNotIn(f'data-appointment="{completed}"', self.client.get('/portal').text)
        page = self.client.get('/appointments').text
        self.assertIn(f'data-appointment="{completed}"', page)
        self.assertIn('You are booked', page)
        with Session(self.engine) as db:
            self.assertIsNotNone(db.get(InstructionBooking, booking))

    def test_personal_table_pagination_order_validation_and_read_only_empty_state(self):
        course = self.course()
        first = self.create(course)
        self.assertIn('data-appointment-table', self.client.get('/appointments').text)
        with Session(self.engine) as db:
            original = db.get(InstructionAppointment, first)
            for number in range(1, 31):
                db.add(InstructionAppointment(training_version_id=original.training_version_id,
                    starts_at=(datetime(2090, 5, 10, tzinfo=timezone.utc) + timedelta(days=number)).isoformat(),
                    duration_minutes=original.duration_minutes, location=f'Room {number}',
                    creator_account_id=self.admin_id, creator_name=original.creator_name,
                    checklist_source=original.checklist_source, checklist_sha256=original.checklist_sha256))
            db.commit()
            audit_count = len(db.scalars(select(AuditEvent)).all())
        page = self.client.get('/appointments').text
        second = self.client.get('/appointments?page=2').text
        self.assertEqual(len(re.findall(r'<tr data-appointment=', page)), 30)
        self.assertEqual(len(re.findall(r'<tr data-appointment=', second)), 1)
        self.assertIn('/appointments?page=2', page)
        self.assertIn('/appointments?page=1', second)
        self.assertIn(f'<tr data-appointment="{first}"', page)
        for value in ('0', '-1', 'invalid', '1000000000'):
            self.assertEqual(self.client.get('/appointments?page=' + value).status_code, 400)
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(AuditEvent)).all()), audit_count)
        self.assertIn('No appointments available.', self.client.get('/appointments?page=3').text)

    def test_personal_table_detail_and_booking_keep_personal_navigation(self):
        course = self.course()
        appointment = self.create(course)
        participant, attempt = self.start(course)
        self.read(course, attempt)
        for role in ('participant', 'staff'):
            with Session(self.engine) as db:
                db.get(UserAccount, participant).role = role
                db.commit()
            response = self.client.get(f'{ROOT}/{appointment}?scope=own')
            nav = re.search(r'<nav class="wrap account-nav".*?</nav>', response.text, re.S).group()
            self.assertEqual(re.findall(r'href="([^"]+)"[^>]* aria-current="page"', nav), ['/appointments'])
            self.assertIn('href="/appointments">All appointments', response.text)
            self.assertIn(f'action="{ROOT}/{appointment}/book?scope=own"', response.text)
        response = self.post(f'{ROOT}/{appointment}/book?scope=own', dict(action='book', revision=self.revision(appointment)))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.endswith('?scope=own'))
        self.assertIn('You are booked', self.client.get('/appointments').text)

    def test_personal_table_requires_active_ready_account_and_handles_no_appointments(self):
        self.assertEqual(self.client.get('/appointments').status_code, 302)
        self.login()
        self.assertIn('No appointments available.', self.client.get('/appointments').text)
        self.login(self.add_account(status='pending'))
        self.assertEqual(self.client.get('/appointments').status_code, 302)
        self.assertNotIn('href="/appointments"', self.client.get('/portal').text)
        self.login(self.add_account(verified=False))
        self.assertEqual(self.client.get('/appointments').status_code, 302)
        self.login()
        with Session(self.engine) as db:
            db.get(UserAccount, self.admin_id).must_change_password = True
            db.commit()
        self.assertEqual(self.client.get('/appointments').status_code, 302)

    def test_booking_requires_exact_version_ready_online_assignment_and_active_module(self):
        course = self.course()
        appointment = self.create(course)
        participant, attempt = self.start(course)
        self.assertEqual(self.book(appointment).status_code, 409)
        self.read(course, attempt)
        with Session(self.engine) as db:
            assignment = db.scalar(select(TrainingAssignment).where(TrainingAssignment.person_id == db.get(UserAccount, participant).person_id))
            assignment.is_active = False
            assignment_id = assignment.id
            db.commit()
        self.assertEqual(self.book(appointment).status_code, 409)
        with Session(self.engine) as db:
            db.get(TrainingAssignment, assignment_id).is_active = True
            db.get(Training, course['module']).status = 'archived'
            db.commit()
        self.assertEqual(self.book(appointment).status_code, 409)
        with Session(self.engine) as db:
            db.get(Training, course['module']).status = 'active'
            db.get(TrainingVersion, course['version']).status = 'archived'
            db.commit()
        self.assertEqual(self.book(appointment).status_code, 409)
        # A ready participant in another language cannot book this exact version.
        other_language = self.course(language='de')
        other_participant, other_attempt = self.start(other_language)
        self.read(other_language, other_attempt)
        with Session(self.engine) as db:
            db.get(TrainingVersion, course['version']).status = 'published'
            db.commit()
        self.assertEqual(self.book(appointment).status_code, 409)

    def test_duplicate_module_and_overlapping_bookings_rejected(self):
        course = self.course()
        a = self.create(course)
        b = self.create(course, time='12:00')
        participant, _, _ = self.enroll(course, a)
        self.assertEqual(self.book(b).status_code, 409)
        other = self.course(code='other')
        c = self.create(other, time='10:30')
        self.start(other, participant)
        with Session(self.engine) as db:
            attempt = db.scalar(select(TrainingAttempt).where(TrainingAttempt.training_version_id == other['version']))
            attempt_id = attempt.id
        self.read(other, attempt_id)
        self.assertEqual(self.book(c).status_code, 409)
        self.assertEqual(self.book(a, 'unbook').status_code, 302)
        self.assertEqual(self.book(c).status_code, 302)

    def test_group_only_confirms_present_and_requires_each_personal_confirmation(self):
        course = self.course()
        appointment = self.create(course)
        a, attempt_a, booking_a = self.enroll(course, appointment)
        b, attempt_b, booking_b = self.enroll(course, appointment)
        self.make_due(appointment)
        self.login()
        self.assertEqual(self.conduct(appointment, [booking_a], action='save').status_code, 302)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingPractice)))
        self.assertEqual(self.conduct(appointment, [booking_a]).status_code, 302)
        with Session(self.engine) as db:
            self.assertEqual(db.get(InstructionAppointment, appointment).status, 'completed')
            self.assertEqual(db.get(InstructionBooking, booking_a).attendance, 'present')
            self.assertEqual(db.get(InstructionBooking, booking_b).attendance, 'absent')
            self.assertIsNone(db.get(InstructionBooking, booking_b).protocol_id)
            protocol = db.scalar(select(TrainingPractice))
            self.assertEqual(protocol.attempt_id, attempt_a)
            self.assertEqual(protocol.notes, 'Group notes')
            self.assertIsNone(protocol.participant_confirmed_at)
            self.assertIsNone(db.scalar(select(TrainingRecord)))
        self.login(b)
        self.assertIn('Did not attend', self.client.get(f'{ROOT}/{appointment}').text)
        self.assertNotIn('Confirm your personal instruction', self.client.get('/portal').text)
        self.assertEqual(self.post(f'/training/attempts/{attempt_b}/personal/confirm', {}).status_code, 409)
        self.login(a)
        self.assertIn('Confirm your personal instruction', self.client.get('/portal').text)
        self.assertIn(f'data-appointment="{appointment}"', self.client.get('/portal').text)
        self.assertEqual(self.participant_post(attempt_a).status_code, 302)
        self.assertNotIn(f'data-appointment="{appointment}"', self.client.get('/portal').text)
        self.assertIn(f'data-appointment="{appointment}"', self.client.get(ROOT).text)
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(TrainingRecord)).all()), 1)
            self.assertEqual(db.scalar(select(TrainingRecord)).attempt_id, attempt_a)
        next_appointment = self.create(course, date='2090-05-11')
        self.login(b)
        self.assertIn(f'data-appointment="{appointment}"', self.client.get('/portal').text)
        self.assertEqual(self.book(next_appointment).status_code, 302)

    def test_confirmed_module_offers_leave_personal_notices_but_staff_history_stays(self):
        course = self.course()
        appointment = self.create(course)
        participant, attempt, booking = self.enroll(course, appointment)
        self.make_due(appointment)
        self.login()
        self.assertEqual(self.conduct(appointment, [booking]).status_code, 302)
        other_language = self.course(language='de')
        offer = self.create(other_language, date='2090-05-11')
        other_course = self.course(code='still-required')
        other_appointment = self.create(other_course, date='2090-05-12')
        self.login(participant)
        self.assertEqual(self.participant_post(attempt).status_code, 302)
        for role in ('participant', 'staff'):
            with Session(self.engine) as db:
                db.get(UserAccount, participant).role = role
                before = db.get(InstructionAppointment, appointment).edit_revision
                db.commit()
            page = self.client.get('/portal').text
            self.assertNotIn(f'data-appointment="{appointment}"', page)
            self.assertNotIn(f'data-appointment="{offer}"', page)
            self.assertIn(f'data-appointment="{other_appointment}"', page)
            with Session(self.engine) as db:
                self.assertEqual(db.get(InstructionAppointment, appointment).edit_revision, before)
                self.assertIsNotNone(db.get(InstructionBooking, booking))
            self.assertIn(f'data-appointment="{appointment}"', self.client.get(ROOT).text)
        self.login()
        self.assertIn(f'data-appointment="{appointment}"', self.client.get(ROOT).text)

    def test_expired_or_revoked_records_do_not_hide_future_offers_or_new_repeat_bookings(self):
        from makerlab_pass.training import today
        course = self.course()
        appointment = self.create(course)
        participant, attempt, booking = self.enroll(course, appointment)
        self.make_due(appointment)
        self.login()
        self.assertEqual(self.conduct(appointment, [booking]).status_code, 302)
        offer = self.create(course, date='2090-05-11')
        self.login(participant)
        self.assertEqual(self.participant_post(attempt).status_code, 302)
        with Session(self.engine) as db:
            record = db.scalar(select(TrainingRecord))
            record_id = record.id
            record.completed_on = today() - timedelta(days=31)
            record.expires_on = today() - timedelta(days=1)
            db.commit()
        self.assertIn(f'data-appointment="{offer}"', self.client.get('/portal').text)
        with Session(self.engine) as db:
            record = db.get(TrainingRecord, record_id)
            record.expires_on = today() + timedelta(days=1)
            record.revoked_at = datetime.now(timezone.utc).isoformat()
            db.commit()
        self.assertIn(f'data-appointment="{offer}"', self.client.get('/portal').text)
        with Session(self.engine) as db:
            db.get(TrainingRecord, record_id).revoked_at = None
            db.commit()
        _, repeat = self.start(course, participant)
        self.read(course, repeat)
        self.assertEqual(self.book(offer).status_code, 302)
        page = self.client.get('/portal').text
        self.assertIn(f'data-appointment="{offer}"', page)
        self.assertNotIn(f'data-appointment="{appointment}"', page)

    def test_empty_incomplete_forged_and_early_group_confirmation_cannot_write(self):
        course = self.course()
        appointment = self.create(course)
        _, _, booking = self.enroll(course, appointment)
        self.login()
        self.assertEqual(self.conduct(appointment, [booking]).status_code, 409)
        self.make_due(appointment)
        for extra in [dict(present=[]), dict(checked=['1']), dict(confirmed=''),
                      dict(present=['99999']), dict(checked=['1', '2', '3', '4']),
                      dict(checked=['1', '1']), dict(notes='x' * 4001), dict(action='unknown')]:
            data = self.group_data(appointment, [booking])
            data.update(extra)
            response = self.post(f'{ROOT}/{appointment}/conduct', data)
            self.assertIn(response.status_code, (302, 400))
            with Session(self.engine) as db:
                self.assertIsNone(db.scalar(select(TrainingPractice)))
                self.assertEqual(db.get(InstructionAppointment, appointment).status, 'scheduled')
                self.assertEqual(db.get(InstructionBooking, booking).attendance, 'pending')

    def test_all_or_nothing_when_one_selected_person_is_blocked_or_protocol_changed(self):
        course = self.course()
        appointment = self.create(course)
        _, attempt, a = self.enroll(course, appointment)
        target, _, b = self.enroll(course, appointment)
        self.make_due(appointment)
        self.login()
        data = self.group_data(appointment, [a, b])
        self.protocol_post(attempt, selected=['1'])
        self.assertEqual(self.post(f'{ROOT}/{appointment}/conduct', data).status_code, 409)
        with Session(self.engine) as db:
            db.get(UserAccount, target).status = 'blocked'
            db.commit()
        self.assertEqual(self.conduct(appointment, [a, b]).status_code, 409)
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(TrainingPractice)).all()), 1)
            self.assertIsNone(db.scalar(select(TrainingPractice)).staff_confirmed_at)
            self.assertEqual(db.get(InstructionBooking, a).attendance, 'pending')
        self.assertEqual(self.conduct(appointment, [a]).status_code, 302)

    def test_incomplete_confirmation_preserves_unsaved_attendance_and_checklist(self):
        course = self.course()
        appointment = self.create(course)
        _, _, booking = self.enroll(course, appointment)
        self.make_due(appointment)
        self.login()
        response = self.conduct(appointment, [booking], checked=['1'], notes='Keep this input')
        self.assertEqual(response.status_code, 400)
        self.assertIn(f'name="present" value="{booking}" checked', response.text)
        self.assertIn('name="checked" value="1" checked', response.text)
        self.assertIn('Keep this input', response.text)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingPractice)))
            self.assertEqual(db.get(InstructionBooking, booking).attendance, 'pending')

    def test_unprocessed_past_booking_does_not_prevent_a_new_future_booking(self):
        course = self.course()
        past = self.create(course)
        participant, _, _ = self.enroll(course, past)
        future = self.create(course, date='2090-05-11')
        with Session(self.engine) as db:
            db.get(InstructionAppointment, past).starts_at = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
            db.commit()
        self.login(participant)
        self.assertEqual(self.book(future).status_code, 302)

    def test_edit_preserves_roster_and_cancel_keeps_history_without_confirmation(self):
        course = self.course()
        appointment = self.create(course)
        target, _, booking = self.enroll(course, appointment)
        self.login()
        old_revision = self.revision(appointment)
        response = self.post(f'{ROOT}/{appointment}/edit', dict(revision=old_revision,
            date='2090-05-11', time='14:00', duration_minutes='90', location='Room B', max_participants='10'))
        self.assertEqual(response.status_code, 302)
        with Session(self.engine) as db:
            self.assertIsNotNone(db.get(InstructionBooking, booking))
        self.assertEqual(self.post(f'{ROOT}/{appointment}/cancel', dict(revision=old_revision, confirmed='yes')).status_code, 409)
        self.assertEqual(self.post(f'{ROOT}/{appointment}/cancel', dict(revision=self.revision(appointment), confirmed='yes')).status_code, 302)
        self.login(target)
        self.assertEqual(self.book(appointment).status_code, 409)
        self.assertIn('This appointment was cancelled', self.client.get(f'{ROOT}/{appointment}').text)
        self.assertIn('Cancelled', self.client.get('/portal').text)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingPractice)))

    def test_permissions_direct_routes_grant_revoke_and_no_foreign_roster_for_participants(self):
        course = self.course()
        appointment = self.create(course)
        target, _, booking = self.enroll(course, appointment)
        with Session(self.engine) as db:
            person = db.get(Person, db.get(UserAccount, target).person_id)
            person.first_name, person.last_name = 'Private', 'Participant'
            db.commit()
        other = self.add_account()
        self.login(other)
        for path in (ROOT, f'{ROOT}/{appointment}', '/portal'):
            self.assertNotIn('Private Participant', self.client.get(path).text)
        self.assertEqual(self.client.get(ROOT + '/new').status_code, 403)
        staff = self.add_account('staff')
        self.login(staff)
        self.assertIn('Private Participant', self.client.get(f'{ROOT}/{appointment}').text)
        self.grant('staff', 'appointments.view', False)
        self.assertNotIn('Private Participant', self.client.get(f'{ROOT}/{appointment}').text)
        self.grant('staff', 'appointments.manage', False)
        self.assertEqual(self.client.get(f'{ROOT}/{appointment}/edit').status_code, 403)
        self.assertEqual(self.client.get(ROOT + '/new').status_code, 403)
        self.make_due(appointment)
        self.assertEqual(self.conduct(appointment, [booking]).status_code, 403)
        self.grant('staff', 'appointments.view', True)
        self.grant('staff', 'training.confirm_practice', False)
        self.assertEqual(self.conduct(appointment, [booking]).status_code, 403)

    def test_hiwi_privacy_protected_accounts_and_normal_staff_self_confirmation(self):
        course = self.course()
        appointment = self.create(course)
        staff, _, booking = self.enroll(course, appointment, role='staff')
        self.make_due(appointment)
        self.assertEqual(self.conduct(appointment, [booking]).status_code, 409)
        self.login()
        with Session(self.engine) as db:
            db.get(UserAccount, staff).role = 'system_admin'
            db.commit()
        worker = self.add_account('staff')
        self.login(worker)
        self.assertEqual(self.conduct(appointment, [booking]).status_code, 409)
        self.assertNotIn('name="present"', self.client.get(f'{ROOT}/{appointment}').text)
        hiwi = self.add_account('hiwi')
        self.grant('hiwi', 'appointments.view', True)
        self.grant('hiwi', 'accounts.read_team', True)
        with Session(self.engine) as db:
            db.get(UserAccount, staff).role = 'staff'
            db.commit()
        self.login(hiwi)
        page = self.client.get(f'{ROOT}/{appointment}').text
        self.assertIn(f'test-{staff}@hs-pforzheim.de', page)
        self.assertNotIn('Synthetic User', page.split('<main')[1])
        self.assertEqual(self.conduct(appointment, [booking]).status_code, 403)

    def test_explicit_system_admin_self_test_remains_separate_from_participant_confirmation(self):
        course = self.course()
        appointment = self.create(course)
        self.start(course, self.admin_id)
        with Session(self.engine) as db:
            attempt_id = db.scalar(select(TrainingAttempt.id).where(TrainingAttempt.person_id == db.get(UserAccount, self.admin_id).person_id))
        self.read(course, attempt_id)
        self.assertEqual(self.book(appointment).status_code, 302)
        with Session(self.engine) as db:
            booking_id = db.scalar(select(InstructionBooking.id))
        self.make_due(appointment)
        self.assertIn('Self-test', self.client.get(f'{ROOT}/{appointment}').text)
        self.assertEqual(self.conduct(appointment, [booking_id]).status_code, 302)
        with Session(self.engine) as db:
            import json
            audit = db.scalar(select(AuditEvent).where(AuditEvent.action == 'training.practice_documented'))
            self.assertTrue(json.loads(audit.changes_json)['self_instruction_test'])
            self.assertIsNone(db.scalar(select(TrainingRecord)))
        self.assertEqual(self.participant_post(attempt_id).status_code, 302)

    def test_parallel_bookings_use_revision_and_no_duplicate_seat(self):
        course = self.course()
        appointment = self.create(course)
        participant, attempt = self.start(course)
        self.read(course, attempt)
        clients = [self.app.test_client(), self.app.test_client()]
        for client in clients:
            self.login(participant, client)
        data = dict(revision=self.revision(appointment), action='book')
        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(lambda client: self.post(f'{ROOT}/{appointment}/book', data, client).status_code, clients))
        self.assertEqual(sorted(statuses), [302, 409])
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(InstructionBooking)).all()), 1)

    def test_parallel_group_confirmation_is_exactly_once(self):
        course = self.course()
        appointment = self.create(course)
        _, _, booking = self.enroll(course, appointment)
        self.make_due(appointment)
        self.login()
        data = self.group_data(appointment, [booking])
        clients = [self.app.test_client(), self.app.test_client()]
        for client in clients:
            self.login(client=client)
        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(lambda client: self.post(f'{ROOT}/{appointment}/conduct', data, client).status_code, clients))
        self.assertEqual(sorted(statuses), [302, 409])
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(TrainingPractice)).all()), 1)
            self.assertIsNone(db.scalar(select(TrainingRecord)))

    def test_audit_failure_rolls_back_whole_group(self):
        course = self.course()
        appointment = self.create(course)
        _, _, booking = self.enroll(course, appointment)
        self.make_due(appointment)
        self.login()
        def reject(_mapper, _connection, target):
            if target.action == 'appointment.conducted':
                raise RuntimeError('Synthetic audit failure')
        event.listen(AuditEvent, 'before_insert', reject)
        try:
            with self.assertRaises(RuntimeError):
                self.conduct(appointment, [booking])
        finally:
            event.remove(AuditEvent, 'before_insert', reject)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingPractice)))
            self.assertEqual(db.get(InstructionBooking, booking).attendance, 'pending')
            self.assertEqual(db.get(InstructionAppointment, appointment).status, 'scheduled')

    def test_invalid_times_locations_and_courses_do_not_create_appointments(self):
        course = self.course()
        self.login()
        data = dict(course_id=str(course['version']), date='2090-05-10', time='10:00', duration_minutes='60', location='A', max_participants='10')
        for values in [dict(date='2020-01-01'), dict(date='not-a-date'), dict(time='25:00'),
                       dict(date='2090-03-26', time='02:30'), dict(date='2090-10-29', time='02:30'),
                       dict(location=' '), dict(location='x'*301), dict(duration_minutes='0'), dict(duration_minutes='1441')]:
            self.assertEqual(self.post(ROOT + '/new', {**data, **values}).status_code, 400, values)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(InstructionAppointment)))

    def test_new_permissions_fail_closed_in_preexisting_matrix(self):
        import json
        from makerlab_pass.permissions import default_policy
        from makerlab_pass.models import SystemSetting
        policy = default_policy()
        for values in policy.values():
            values.pop('appointments.manage')
            values.pop('appointments.view')
        with Session(self.engine) as db:
            db.add(SystemSetting(key=POLICY_KEY, value_json=json.dumps(dict(revision=1, roles=policy))))
            db.commit()
            _, saved = load_policy(db)
            self.assertFalse(saved['staff']['appointments.manage'])
            self.assertFalse(saved['staff']['appointments.view'])
            self.assertTrue(saved['system_admin']['appointments.manage'])

    def test_external_certificate_and_online_participant_share_one_group(self):
        from makerlab_pass.training import today
        course = self.course()
        appointment = self.create(course)
        _, _, online_booking = self.enroll(course, appointment)
        participant = self.add_account()
        with Session(self.engine) as db:
            certificate = Certificate(person_id=db.get(UserAccount, participant).person_id,
                training_version_id=course['version'], filename='synthetic.pdf', data=b'synthetic',
                sha256='synthetic', requires_practice=True, review_status='accepted',
                completed_on=today(), expires_on=today())
            db.add(certificate)
            db.commit()
            certificate_id = certificate.id
        self.login(participant)
        self.assertEqual(self.book(appointment).status_code, 302)
        with Session(self.engine) as db:
            booking_id = db.scalar(select(InstructionBooking.id).where(InstructionBooking.certificate_id == certificate_id))
        self.make_due(appointment)
        self.login()
        self.assertEqual(self.conduct(appointment, [online_booking, booking_id]).status_code, 302)
        with Session(self.engine) as db:
            protocol = db.scalar(select(TrainingPractice).where(TrainingPractice.certificate_id == certificate_id))
            data = dict(protocol_id=str(protocol.id), protocol_revision=str(protocol.edit_revision),
                        confirmed='yes', participant_name='Synthetic User')
            self.assertEqual(len(db.scalars(select(TrainingPractice)).all()), 2)
            self.assertIsNone(db.scalar(select(TrainingRecord)))
        self.login(participant)
        self.assertIn(f'data-appointment="{appointment}"', self.client.get('/portal').text)
        self.assertEqual(self.post(f'/certificates/{certificate_id}/personal', data).status_code, 302)
        self.assertNotIn(f'data-appointment="{appointment}"', self.client.get('/portal').text)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(TrainingRecord)).certificate_id, certificate_id)

    def test_csrf_stale_roster_read_only_and_html_escaping(self):
        course = self.course()
        appointment = self.create(course, location='<script>alert(1)</script>')
        self.login()
        with Session(self.engine) as db:
            count = len(db.scalars(select(AuditEvent)).all())
        for path in (ROOT, f'{ROOT}/{appointment}', f'{ROOT}/{appointment}/edit', '/portal'):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertNotIn('<script>alert(1)</script>', response.text)
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(AuditEvent)).all()), count)
        self.assertEqual(self.client.post(f'{ROOT}/{appointment}/cancel', data={'confirmed': 'yes'}).status_code, 400)
        old_revision = self.revision(appointment)
        _, _, booking = self.enroll(course, appointment)
        self.login()
        self.assertEqual(self.post(f'{ROOT}/{appointment}/cancel', dict(revision=old_revision, confirmed='yes')).status_code, 409)

    def test_migration_from_populated_0024_retains_data_and_is_repeatable(self):
        directory = self.directory / 'legacy-appointments'
        directory.mkdir()
        engine = make_engine({'data_dir': directory})
        self.addCleanup(engine.dispose)
        with engine.begin() as connection:
            config = migration_config()
            config.attributes['connection'] = connection
            command.upgrade(config, '0024')
            connection.execute(text("INSERT INTO trainings (code,status,external_certificates_allowed,external_requires_practice,settings_revision,archive_reason) VALUES ('before','active',0,1,1,'')"))
            before = connection.execute(text('SELECT * FROM trainings')).all()
        migrate(engine)
        migrate(engine)
        self.assertEqual(check_database(engine), '0026')
        with engine.connect() as connection:
            self.assertEqual(connection.execute(text('SELECT * FROM trainings')).all(), before)
            self.assertEqual(connection.execute(text('SELECT count(*) FROM instruction_appointments')).scalar(), 0)
            self.assertEqual(connection.execute(text('SELECT count(*) FROM instruction_bookings')).scalar(), 0)
            self.assertIsNone(connection.execute(text('PRAGMA foreign_key_check')).first())

    def test_portable_backup_round_trip_includes_bookings_and_group_protocols(self):
        # Exercise the supported HTTP export/import, including the real schema comparison.
        from test_accounts import PASSWORD
        course = self.course()
        appointment = self.create(course)
        _, _, booking = self.enroll(course, appointment)
        self.make_due(appointment)
        self.login()
        self.assertEqual(self.conduct(appointment, [booking]).status_code, 302)
        response = self.post('/admin/settings/backups/export')
        self.assertEqual(response.status_code, 200)
        backup = response.data
        response.close()
        with Session(self.engine) as db:
            db.get(InstructionAppointment, appointment).location = 'Changed after export'
            db.get(InstructionAppointment, appointment).max_participants = 20
            db.commit()
        response = self.post('/admin/settings/backups/import', dict(backup=(io.BytesIO(backup), 'backup.zip'),
            password=PASSWORD, confirm='RESTORE', replace='yes'))
        self.assertEqual(response.status_code, 302)
        with Session(self.engine) as db:
            self.assertEqual(db.get(InstructionAppointment, appointment).location, 'Workshop A')
            self.assertEqual(db.get(InstructionAppointment, appointment).max_participants, 10)
            self.assertEqual(db.get(InstructionBooking, booking).attendance, 'present')
            self.assertIsNotNone(db.get(InstructionBooking, booking).protocol_id)
            self.assertEqual(len(db.scalars(select(TrainingPractice)).all()), 1)


if __name__ == '__main__':
    unittest.main()

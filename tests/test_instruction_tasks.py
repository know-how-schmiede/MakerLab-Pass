"""Permission-scoped instruction discovery before, during and after online work."""
from datetime import timedelta
import re
import unittest

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from makerlab_pass.models import AuditEvent, Person, UserAccount, utc_now
from makerlab_pass.training import today
from makerlab_pass.training_models import (Training, TrainingAssignment, TrainingAttempt,
    TrainingChecklist, TrainingPractice, TrainingRecord, TrainingVersion)
from makerlab_pass.certificate_models import Certificate
import test_personal_instruction as fixtures
import test_training as base

URL = '/admin/personal-instructions'


class InstructionTasksTest(unittest.TestCase):
    setUp = fixtures.PersonalInstructionTest.setUp
    add_account = fixtures.PersonalInstructionTest.add_account
    login = fixtures.PersonalInstructionTest.login
    post = fixtures.PersonalInstructionTest.post
    setup_course = fixtures.PersonalInstructionTest.setup_course
    start = fixtures.PersonalInstructionTest.start
    read = fixtures.PersonalInstructionTest.read
    grant = fixtures.PersonalInstructionTest.grant
    course = fixtures.PersonalInstructionTest.course
    protocol_post = fixtures.PersonalInstructionTest.protocol_post
    participant_post = fixtures.PersonalInstructionTest.participant_post
    quiz = base.TrainingTest.quiz

    def assign(self, course, participant):
        with Session(self.engine) as db:
            db.add(TrainingAssignment(person_id=db.get(UserAccount, participant).person_id,
                training_id=course['module'], assigned_by_account_id=self.admin_id))
            db.commit()

    def rows(self, page):
        return re.findall(r'<tr\b[^>]*\bdata-instruction-task\b.*?</tr>\s*<tr class="record-status-row">.*?</tr>', page, re.S)

    def count(self, page):
        match = re.search(r'data-instruction-count="(\d+)"', page)
        return int(match[1]) if match else None

    def test_permanent_zero_menu_dashboard_and_role_access(self):
        self.assertEqual(self.client.get(URL).status_code, 302)
        for role in ('participant', 'hiwi', 'staff', 'admin', 'system_admin'):
            self.login(self.add_account(role))
            page = self.client.get('/portal').text
            permitted = role in ('hiwi', 'staff', 'admin', 'system_admin')
            self.assertEqual(self.count(page), 0 if permitted else None)
            self.assertEqual(self.client.get(URL).status_code, 200 if permitted else 403)
            if permitted:
                self.assertIn('data-personal-tasks', page)
                self.assertIn('No open personal instruction tasks in your account scope.', self.client.get(URL).text)

    def test_online_quiz_draft_delivery_participant_confirmation_and_active_menu(self):
        course = self.course()
        with Session(self.engine) as db:
            db.get(TrainingVersion, course['version']).requires_quiz = True
            db.commit()
        participant, attempt = self.start(course)
        self.login()
        page = self.client.get(URL).text
        self.assertEqual(self.count(page), 1)
        self.assertIn('data-instruction-state="online"', page)
        self.assertNotIn('Conduct personal instruction</a>', page)
        self.login(participant)
        self.read(course, attempt)
        self.login()
        self.assertIn('Quiz not yet passed', self.client.get(URL).text)
        self.login(participant)
        self.assertEqual(self.quiz(course, attempt).status_code, 302)
        self.login()
        self.assertIn('data-instruction-state="todo"', self.client.get(URL).text)
        self.protocol_post(attempt)
        self.assertIn('Personal instruction in progress', self.client.get(URL).text)
        protocol_page = self.client.get(f'/admin/training/attempts/{attempt}/personal').text
        nav = re.search(r'<nav class="wrap account-nav".*?</nav>', protocol_page, re.S)[0]
        self.assertEqual(re.findall(r'href="([^"]+)"[^>]* aria-current="page"', nav), [URL])
        self.protocol_post(attempt, 'confirm')
        self.assertIn('data-instruction-state="waiting"', self.client.get(URL).text)
        self.login(participant)
        self.participant_post(attempt)
        self.login()
        self.assertEqual(self.count(self.client.get(URL).text), 0)

    def test_assignment_without_attempt_is_single_and_does_not_create_history(self):
        course = self.course()
        participant = self.add_account()
        self.assign(course, participant)
        with Session(self.engine) as db:
            db.add(TrainingVersion(training_id=course['module'], language_code='en', version_number=2,
                title='Latest assigned version', status='published', validity_days=30, requires_practice=True))
            db.add(TrainingVersion(training_id=course['module'], language_code='de', version_number=1,
                title='German alternative', status='published', validity_days=30, requires_practice=True))
            db.commit()
        self.login()
        with Session(self.engine) as db:
            before_audit = db.scalar(select(func.count()).select_from(AuditEvent))
        page = self.client.get(URL).text
        self.assertEqual(len(self.rows(page)), 1)
        self.assertIn('Latest assigned version', self.rows(page)[0])
        self.assertIn('Assigned, not started', page)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(AuditEvent)), before_audit)
            self.assertEqual(db.scalar(select(func.count()).select_from(TrainingAttempt)), 0)
            self.assertEqual(db.scalar(select(func.count()).select_from(TrainingPractice)), 0)
        self.start(course, participant)
        self.login()
        self.assertEqual(len(self.rows(self.client.get(URL).text)), 1)

    def test_completed_in_person_history_does_not_generate_unstarted_repeat(self):
        course = self.course()
        participant = self.add_account()
        self.assign(course, participant)
        with Session(self.engine) as db:
            db.add(TrainingRecord(person_id=db.get(UserAccount, participant).person_id,
                training_id=course['module'], training_version_id=course['version'],
                completion_type='in_person', completed_on=today(), expires_on=today()+timedelta(days=30)))
            db.commit()
        self.login()
        self.assertEqual(self.count(self.client.get(URL).text), 0)

    def test_account_setup_blockers_remain_visible_without_confirmation_action(self):
        course = self.course()
        first = self.add_account()
        second = self.add_account(verified=False)
        self.assign(course, first)
        self.assign(course, second)
        with Session(self.engine) as db:
            db.get(UserAccount, first).must_change_password = True
            db.commit()
        self.login()
        page = self.client.get(URL).text
        self.assertEqual(self.count(page), 2)
        self.assertIn('Initial password change pending', page)
        self.assertIn('Account setup incomplete', page)
        self.assertNotIn('Conduct personal instruction</a>', page)

    def test_scope_and_revocation_apply_to_counts_filters_and_existing_sessions(self):
        course = self.course()
        participant = self.add_account()
        protected = self.add_account('system_admin')
        self.assign(course, participant)
        self.assign(course, protected)
        self.assign(course, self.admin_id)
        self.login()
        self.assertEqual(self.count(self.client.get(URL).text), 3)  # Includes the system-admin self-test.
        staff = self.add_account('staff')
        self.login(staff)
        page = self.client.get(URL).text
        self.assertEqual(self.count(page), 1)
        self.assertNotIn(f'test-{protected}@hs-pforzheim.de', page)
        self.grant('staff', 'accounts.read_participants', False)
        self.assertEqual(self.count(self.client.get(URL).text), 0)
        self.grant('staff', 'training.confirm_practice', False)
        self.assertEqual(self.client.get(URL).status_code, 403)
        self.assertIsNone(self.count(self.client.get('/portal').text))

    def test_paused_archived_and_inactive_accounts_are_excluded(self):
        course = self.course()
        participant = self.add_account()
        self.assign(course, participant)
        self.login()
        with Session(self.engine) as db:
            assignment = db.scalar(select(TrainingAssignment))
            assignment.is_active = False
            db.commit()
        self.assertEqual(self.count(self.client.get(URL).text), 0)
        with Session(self.engine) as db:
            db.scalar(select(TrainingAssignment)).is_active = True
            db.get(UserAccount, participant).status = 'blocked'
            db.commit()
        self.assertEqual(self.count(self.client.get(URL).text), 0)
        with Session(self.engine) as db:
            db.get(UserAccount, participant).status = 'active'
            db.get(Training, course['module']).status = 'archived'
            db.commit()
        self.assertEqual(self.count(self.client.get(URL).text), 0)

    def test_external_certificate_is_actionable_without_online_assignment(self):
        course = self.course()
        participant = self.add_account()
        with Session(self.engine) as db:
            certificate = Certificate(person_id=db.get(UserAccount, participant).person_id,
                training_version_id=course['version'], filename='synthetic.pdf', sha256='synthetic',
                review_status='accepted', requires_practice=True, completed_on=today(), expires_on=today())
            db.add(certificate)
            db.commit()
            identifier = certificate.id
        self.login()
        page = self.client.get(URL).text
        self.assertIn('External certificate', page)
        self.assertIn('data-instruction-state="todo"', page)
        self.assertIn(f'/admin/certificates/{identifier}/personal', page)

    def test_legacy_certificate_uses_existing_review_and_respects_review_permission(self):
        course = self.setup_course(quiz=False, practice=False, staff=False)
        participant = self.add_account()
        with Session(self.engine) as db:
            certificate = Certificate(person_id=db.get(UserAccount, participant).person_id,
                training_version_id=course['version'], filename='synthetic.pdf', sha256='synthetic',
                review_status='accepted', requires_practice=True, completed_on=today(), expires_on=today())
            db.add(certificate)
            db.commit()
            identifier = certificate.id
        staff = self.add_account('staff')
        self.login(staff)
        self.assertIn(f'href="/admin/certificates/{identifier}"', self.client.get(URL).text)
        self.grant('staff', 'certificates.review', False)
        page = self.client.get(URL).text
        self.assertNotIn(f'href="/admin/certificates/{identifier}"', page)
        self.assertIn('View account progress', page)

    def test_filters_pagination_validation_and_no_self_confirmation(self):
        course = self.course()
        for index in range(32):
            participant = self.add_account()
            self.assign(course, participant)
            if index == 0:
                with Session(self.engine) as db:
                    db.get(Person, db.get(UserAccount, participant).person_id).last_name = 'Needle'
                    db.commit()
        self.login()
        page = self.client.get(URL).text
        self.assertEqual(self.count(page), 32)
        self.assertEqual(len(self.rows(page)), 30)
        self.assertEqual(len(self.rows(self.client.get(URL+'?page=2').text)), 2)
        self.assertEqual(len(self.rows(self.client.get(URL+'?q=Needle&state=online').text)), 1)
        self.assertEqual(len(self.rows(self.client.get(URL+'?state=todo').text)), 0)
        self.assertEqual(len(self.rows(self.client.get(URL+'?module=99999').text)), 0)
        for query in ('state=unknown', 'module=-1', 'module=bad', 'page=0', 'page=bad', 'q='+'a'*161):
            self.assertEqual(self.client.get(URL+'?'+query).status_code, 400)
        self.assertEqual(self.client.get(URL+'?page=3').status_code, 404)


if __name__ == '__main__':
    unittest.main()

"""Explicit system-admin self-tests retain the complete personal instruction flow."""
import json
import unittest

from sqlalchemy import select
from sqlalchemy.orm import Session

from makerlab_pass.activity_log import log_directory, process_logs
from makerlab_pass.models import AuditEvent, UserAccount, SystemSetting
from makerlab_pass.permissions import POLICY_KEY, load_policy
from makerlab_pass.training import today
from makerlab_pass.training_models import TrainingPractice, TrainingRecord, TrainingVersion, TrainingAssignment
from makerlab_pass.certificate_models import Certificate
import test_personal_instruction as fixtures
import test_training as base

URL = '/admin/personal-instructions'


class SelfInstructionTest(unittest.TestCase):
    setUp = fixtures.PersonalInstructionTest.setUp
    add_account = fixtures.PersonalInstructionTest.add_account
    login = fixtures.PersonalInstructionTest.login
    post = fixtures.PersonalInstructionTest.post
    setup_course = fixtures.PersonalInstructionTest.setup_course
    course = fixtures.PersonalInstructionTest.course
    start = fixtures.PersonalInstructionTest.start
    read = fixtures.PersonalInstructionTest.read
    grant = fixtures.PersonalInstructionTest.grant
    protocol_post = fixtures.PersonalInstructionTest.protocol_post
    participant_post = fixtures.PersonalInstructionTest.participant_post
    quiz = base.TrainingTest.quiz

    def own_ready(self):
        course = self.course()
        _, attempt = self.start(course, self.admin_id)
        self.read(course, attempt)
        return course, attempt

    def test_self_checklist_both_steps_and_exported_audit_marker(self):
        _, attempt = self.own_ready()
        page = self.client.get(URL).text
        self.assertIn('data-instruction-count="1"', page)
        self.assertIn('System-admin self-test', page)
        path = f'/admin/training/attempts/{attempt}/personal'
        self.assertIn('data-self-instruction-test', self.client.get(path).text)
        self.assertEqual(self.protocol_post(attempt, 'confirm', ['1']).status_code, 400)
        self.assertEqual(self.protocol_post(attempt).status_code, 302)
        self.assertEqual(self.protocol_post(attempt, 'confirm').status_code, 302)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingRecord)))
            self.assertIsNone(db.scalar(select(TrainingPractice)).participant_confirmed_at)
        self.assertIn(f'href="/training/attempts/{attempt}#personal-instruction"', self.client.get(path).text)
        self.assertEqual(self.participant_post(attempt).status_code, 302)
        with Session(self.engine) as db:
            record = db.scalar(select(TrainingRecord))
            self.assertEqual(record.confirmed_by_account_id, self.admin_id)
            self.assertEqual(db.scalar(select(TrainingPractice)).staff_confirmed_by_account_id, self.admin_id)
            events = db.scalars(select(AuditEvent).where(AuditEvent.action.in_(
                ['training.practice_draft_saved', 'training.practice_documented', 'training.practice_participant_confirmed']))).all()
            self.assertEqual(len(events), 3)
            self.assertTrue(all(json.loads(event.changes_json)['self_instruction_test'] for event in events))
        self.assertIn('data-instruction-count="0"', self.client.get(URL).text)
        process_logs(self.engine, self.config)
        exported = '\n'.join(path.read_text(encoding='utf-8') for path in log_directory(self.config).glob('*.jsonl'))
        self.assertIn('"self_instruction_test": true', exported)

    def test_normal_admin_and_staff_cannot_self_confirm_or_delegate_test_permission(self):
        course = self.course()
        for role in ('admin', 'staff'):
            participant = self.add_account(role)
            self.start(course, participant)
            with Session(self.engine) as db:
                from makerlab_pass.training_models import TrainingAttempt
                attempt = db.scalar(select(TrainingAttempt.id).where(TrainingAttempt.person_id == db.get(UserAccount, participant).person_id))
                revision, policy = load_policy(db)
                policy[role]['training.self_practice_test'] = True
                row = db.scalar(select(SystemSetting).where(SystemSetting.key == POLICY_KEY))
                value = json.dumps(dict(revision=revision+1, roles=policy))
                if row:
                    row.value_json = value
                else:
                    db.add(SystemSetting(key=POLICY_KEY, value_json=value))
                db.commit()
            self.read(course, attempt)
            self.assertEqual(self.client.get(f'/admin/training/attempts/{attempt}/personal').status_code, 403)
            self.assertEqual(self.protocol_post(attempt, 'confirm', self_instruction_test='yes').status_code, 403)
            self.assertNotIn('data-self-instruction-test', self.client.get(URL).text)

    def test_locked_system_admin_permissions_and_role_downgrade_apply_in_existing_session(self):
        _, attempt = self.own_ready()
        path = f'/admin/training/attempts/{attempt}/personal'
        self.grant('system_admin', 'training.confirm_practice', False)
        # Existing policy locks every system-admin permission on, including when
        # a manually stored matrix attempts to turn one off.
        self.assertEqual(self.client.get(path).status_code, 200)
        self.grant('system_admin', 'training.confirm_practice', True)
        self.assertEqual(self.client.get(path).status_code, 200)
        with Session(self.engine) as db:
            db.get(UserAccount, self.admin_id).role = 'admin'
            db.commit()
        self.assertEqual(self.client.get(path).status_code, 403)
        self.assertEqual(self.protocol_post(attempt, 'confirm').status_code, 403)

    def test_self_test_cannot_bypass_quiz_pause_archive_csrf_or_new_workflow(self):
        course = self.course()
        with Session(self.engine) as db:
            db.get(TrainingVersion, course['version']).requires_quiz = True
            db.commit()
        _, attempt = self.start(course, self.admin_id)
        self.read(course, attempt)
        self.assertEqual(self.protocol_post(attempt, 'confirm').status_code, 409)
        self.quiz(course, attempt)
        path = f'/admin/training/attempts/{attempt}/personal'
        self.assertEqual(self.client.post(path, data={'action':'confirm'}).status_code, 400)
        self.assertEqual(self.post(f'/admin/accounts/{self.admin_id}/training',
            {'action':'practice','attempt_id':str(attempt)}).status_code, 409)
        with Session(self.engine) as db:
            db.scalar(select(TrainingAssignment)).is_active = False
            db.commit()
        self.assertEqual(self.protocol_post(attempt, 'confirm').status_code, 409)
        with Session(self.engine) as db:
            db.scalar(select(TrainingAssignment)).is_active = True
            db.get(TrainingVersion, course['version']).status = 'archived'
            db.commit()
        self.assertEqual(self.protocol_post(attempt, 'confirm').status_code, 409)

    def test_legacy_personal_practice_allowed_but_team_approval_and_direct_record_stay_separate(self):
        course = self.setup_course(quiz=False, practice=True, staff=True)
        _, attempt = self.start(course, self.admin_id)
        self.read(course, attempt)
        path = f'/admin/accounts/{self.admin_id}/training'
        self.assertIn('value="practice"', self.client.get(path).text)
        self.assertEqual(self.post(path, {'action':'practice','attempt_id':str(attempt)}).status_code, 302)
        self.assertEqual(self.post(path, {'action':'confirm','attempt_id':str(attempt)}).status_code, 403)
        self.assertEqual(self.post(path, {'action':'in_person','version_id':str(course['version'])}).status_code, 403)
        with Session(self.engine) as db:
            event = db.scalar(select(AuditEvent).where(AuditEvent.action == 'training.practice_confirmed'))
            self.assertTrue(json.loads(event.changes_json)['self_instruction_test'])
            self.assertIsNone(db.scalar(select(TrainingRecord)))

    def test_accepted_own_certificate_personal_step_and_legacy_review_boundary(self):
        course = self.course()
        with Session(self.engine) as db:
            certificate = Certificate(person_id=db.get(UserAccount, self.admin_id).person_id,
                training_version_id=course['version'], filename='synthetic.pdf', sha256='synthetic',
                review_status='accepted', requires_practice=True, completed_on=today(), expires_on=today())
            db.add(certificate)
            db.commit()
            identifier = certificate.id
        self.login()
        self.assertIn('data-self-instruction-test', self.client.get(URL).text)
        self.assertEqual(self.post(f'/admin/certificates/{identifier}/personal', dict(
            action='confirm', protocol_id='0', protocol_revision='0', checked=['1','2','3'], confirmed='yes')).status_code, 302)
        with Session(self.engine) as db:
            protocol = db.scalar(select(TrainingPractice))
            data = dict(protocol_id=str(protocol.id), protocol_revision=str(protocol.edit_revision),
                        participant_name='Synthetic User', confirmed='yes')
        self.assertEqual(self.post(f'/certificates/{identifier}/personal', data).status_code, 302)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(TrainingRecord)).certificate_id, identifier)
            legacy = Certificate(person_id=db.get(UserAccount, self.admin_id).person_id,
                training_version_id=course['version'], filename='legacy.pdf', sha256='synthetic',
                review_status='accepted', requires_practice=True, completed_on=today(), expires_on=today())
            db.add(legacy)
            db.get(TrainingVersion, course['version']).practice_workflow = False
            db.commit()
            identifier = legacy.id
        review = f'/admin/certificates/{identifier}'
        self.assertEqual(self.post(review, {'action':'accept'}).status_code, 403)
        self.assertEqual(self.post(review, {'action':'reject','reason':'not permitted'}).status_code, 403)
        with Session(self.engine) as db:
            db.get(TrainingVersion, course['version']).status = 'archived'
            db.commit()
        self.assertEqual(self.post(review, {'action':'practice','confirmed':'yes'}).status_code, 409)
        with Session(self.engine) as db:
            db.get(TrainingVersion, course['version']).status = 'published'
            db.commit()
        self.assertEqual(self.post(review, {'action':'practice','confirmed':'yes'}).status_code, 302)
        with Session(self.engine) as db:
            event = db.scalar(select(AuditEvent).where(AuditEvent.action == 'certificate.practice_confirmed'))
            self.assertTrue(json.loads(event.changes_json)['self_instruction_test'])


if __name__ == '__main__':
    unittest.main()

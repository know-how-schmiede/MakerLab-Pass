"""The assignment picker reflects module-wide personal processing history."""
from datetime import timedelta
import re
import unittest

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import test_training as fixtures
from makerlab_pass.certificate_models import Certificate
from makerlab_pass.models import UserAccount, utc_now
from makerlab_pass.training import today
from makerlab_pass.training_models import Training, TrainingAssignment, TrainingAttempt, TrainingRecord, TrainingVersion


class ModuleAccessTest(unittest.TestCase):
    setUp = fixtures.TrainingTest.setUp
    add_account = fixtures.TrainingTest.add_account
    login = fixtures.TrainingTest.login
    post = fixtures.TrainingTest.post
    setup_course = fixtures.TrainingTest.setup_course
    start = fixtures.TrainingTest.start
    read = fixtures.TrainingTest.read

    def options(self, account_id):
        response = self.client.get(f'/admin/accounts/{account_id}/training')
        self.assertEqual(response.status_code, 200)
        match = re.search(r'<select name="training_id">(.*?)</select>', response.text, re.S)
        return [] if match is None else re.findall(r'<option value="(\d+)">(.*?)</option>', match.group(1), re.S)

    def test_only_unprocessed_modules_for_this_person_are_offered(self):
        target, other = self.add_account(), self.add_account()
        keys = ('new', 'started', 'finished', 'record-only', 'foreign-history', 'draft', 'archived-module',
                'archived-version', 'accepted-cert', 'pending-cert', 'rejected-cert', 'removed-cert', 'assigned-unstarted')
        courses = {key: self.setup_course(code=key, quiz=False, practice=False, staff=False,
                   status='draft' if key == 'draft' else 'published') for key in keys}
        self.start(courses['started'], target)
        _, finished = self.start(courses['finished'], target)
        self.read(courses['finished'], finished)
        self.start(courses['foreign-history'], other)
        # Another language must not resurrect a module already started in English.
        self.setup_course(code='started', language='de')
        with Session(self.engine) as db:
            person_id = db.get(UserAccount, target).person_id
            db.get(Training, courses['archived-module']['module']).status = 'archived'
            db.get(TrainingVersion, courses['archived-version']['version']).status = 'archived'
            db.add(TrainingRecord(person_id=person_id, training_id=courses['record-only']['module'],
                training_version_id=courses['record-only']['version'], completion_type='in_person',
                completed_on=today()-timedelta(days=60), expires_on=today()-timedelta(days=30), revoked_at=utc_now()))
            for key, state, removed in [('accepted-cert','accepted',False), ('pending-cert','pending',False),
                                        ('rejected-cert','rejected',False), ('removed-cert','accepted',True)]:
                db.add(Certificate(person_id=person_id, training_version_id=courses[key]['version'],
                    filename='synthetic.pdf', data=b'synthetic-private-evidence', sha256='0'*64,
                    review_status=state, requires_practice=True, deleted_at=utc_now() if removed else None))
            db.add(TrainingAssignment(person_id=person_id, training_id=courses['assigned-unstarted']['module'],
                                      assigned_by_account_id=self.admin_id))
            db.commit()
            before = [db.scalar(select(func.count()).select_from(model)) for model in
                      (TrainingAttempt, TrainingRecord, TrainingAssignment, Certificate)]
        self.login()
        actual = {int(identifier) for identifier, _label in self.options(target)}
        expected = {courses[key]['module'] for key in
                    ('new', 'foreign-history', 'pending-cert', 'rejected-cert', 'removed-cert', 'assigned-unstarted')}
        self.assertEqual(actual, expected)
        # The same history must not filter an unrelated person.
        fresh = self.add_account()
        self.assertIn(str(courses['started']['module']), dict(self.options(fresh)))
        with Session(self.engine) as db:
            after = [db.scalar(select(func.count()).select_from(model)) for model in
                     (TrainingAttempt, TrainingRecord, TrainingAssignment, Certificate)]
            self.assertEqual(after, before)

    def test_one_option_per_module_uses_latest_published_preferred_language(self):
        target = self.add_account()
        english = self.setup_course(code='multilingual')
        german = self.setup_course(code='multilingual', language='de')
        with Session(self.engine) as db:
            db.get(UserAccount, target).ui_language = 'de'
            db.get(TrainingVersion, english['version']).title = 'English choice'
            db.get(TrainingVersion, german['version']).title = 'Old German choice'
            db.add(TrainingVersion(training_id=english['module'], language_code='de', version_number=2,
                title='Current German choice', status='published', validity_days=30))
            db.add(TrainingVersion(training_id=english['module'], language_code='de', version_number=3,
                title='Unpublished German choice', status='draft', validity_days=30))
            db.commit()
        self.login()
        self.assertEqual(self.options(target), [(str(english['module']), 'Current German choice · de')])
        with Session(self.engine) as db:
            db.get(UserAccount, target).ui_language = 'en'
            db.commit()
        self.assertEqual(self.options(target), [(str(english['module']), 'English choice · en')])

    def test_empty_picker_does_not_remove_existing_access_controls_or_in_person_choices(self):
        course = self.setup_course(quiz=False)
        target, attempt = self.start(course)
        self.login()
        path = f'/admin/accounts/{target}/training'
        self.assertEqual(self.options(target), [])
        response = self.client.get(path)
        self.assertIn('No unprocessed published modules are available for this account.', response.text)
        self.assertIn('Pause access', response.text)
        self.assertIn('name="version_id"', response.text)
        self.assertEqual(self.post(path, dict(action='pause', training_id=str(course['module']))).status_code, 302)
        self.assertEqual(self.options(target), [])
        self.assertIn('Enable access', self.client.get(path).text)
        self.assertEqual(self.post(path, dict(action='assign', training_id=str(course['module']))).status_code, 302)
        with Session(self.engine) as db:
            self.assertTrue(db.scalar(select(TrainingAssignment)).is_active)
            self.assertEqual(db.scalar(select(func.count()).select_from(TrainingAttempt)), 1)

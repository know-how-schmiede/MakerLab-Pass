"""Personal homepage training actions and authenticated identity boundaries."""
from datetime import timedelta
import re
import unittest
from unittest.mock import patch

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import test_training as fixtures
from makerlab_pass.models import AccountSession, Person, UserAccount
from makerlab_pass.training import today
from makerlab_pass.training_models import Training, TrainingAssignment, TrainingAttempt, TrainingRecord


class PortalTrainingTest(unittest.TestCase):
    setUp = fixtures.TrainingTest.setUp
    add_account = fixtures.TrainingTest.add_account
    post = fixtures.TrainingTest.post
    login = fixtures.TrainingTest.login
    setup_course = fixtures.TrainingTest.setup_course
    start = fixtures.TrainingTest.start
    read = fixtures.TrainingTest.read

    def row(self, course):
        response = self.client.get('/portal')
        self.assertEqual(response.status_code, 200)
        return re.search(r'<li class="portal-training-row" data-training-id="' +
                         str(course['module']) + r'">(.*?)</li>', response.text, re.S).group(1)

    def test_homepage_starts_resumes_and_recognises_an_existing_completion(self):
        course = self.setup_course(quiz=False, practice=False, staff=False)
        self.login(self.add_account())
        row = self.row(course)
        self.assertIn('Start training', row)
        self.assertNotIn('data-training-status="valid"', row)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(TrainingAttempt)), 0)
        response = self.post(f"/training/versions/{course['version']}/start")
        attempt = int(response.location.rsplit('/', 1)[-1])
        self.assertIn(f'href="/training/attempts/{attempt}"', self.row(course))
        self.assertIn('Continue training', self.row(course))
        self.read(course, attempt)
        row = self.row(course)
        self.assertIn('data-training-status="valid"', row)
        self.assertIn('Repeat training', row)
        self.assertIn((today() + timedelta(days=30)).isoformat(), row)
        page = self.client.get('/portal').text
        self.assertLess(page.index('class="grid account-status"'), page.index('portal-trainings'))

    def test_only_published_active_modules_and_accessible_actions_are_offered(self):
        course = self.setup_course(code='paused', quiz=False)
        participant, _ = self.start(course)
        with Session(self.engine) as db:
            db.scalar(select(TrainingAssignment)).is_active = False
            db.commit()
        row = self.row(course)
        self.assertIn('disabled>Access paused', row)
        self.assertNotIn('<form', row)
        self.assertNotIn('href=', row)
        self.assertEqual(self.post(f"/training/versions/{course['version']}/start").status_code, 403)
        draft = self.setup_course(code='draft', status='draft')
        archived = self.setup_course(code='archived')
        with Session(self.engine) as db:
            db.get(Training, archived['module']).status = 'archived'
            db.commit()
        page = self.client.get('/portal').text
        for hidden in [draft, archived]:
            self.assertNotIn(f'data-training-id="{hidden["module"]}"', page)

    def test_language_choice_and_resume_retain_the_original_attempt(self):
        course = self.setup_course(quiz=False, practice=False, staff=False)
        self.setup_course(language='de')
        self.login(self.add_account())
        row = self.row(course)
        self.assertIn(f'href="/training#training-{course["module"]}"', row)
        self.assertIn('Choose a language', row)
        self.assertIn(f'id="training-{course["module"]}"', self.client.get('/training').text)
        response = self.post(f"/training/versions/{course['version']}/start")
        attempt = int(response.location.rsplit('/', 1)[-1])
        self.assertIn(f'href="/training/attempts/{attempt}"', self.row(course))

    def test_online_pending_expired_revoked_and_other_person_do_not_get_ok(self):
        personal = self.setup_course(code='personal', quiz=False, practice=True, staff=False)
        participant, attempt = self.start(personal)
        self.read(personal, attempt)
        self.assertIn('data-training-status="online"', self.row(personal))
        self.assertNotIn('data-training-status="valid"', self.row(personal))
        course = self.setup_course(code='digital', quiz=False, practice=False, staff=False)
        _, attempt = self.start(course, participant)
        self.read(course, attempt)
        with patch('makerlab_pass.training.today', return_value=today() + timedelta(days=31)):
            self.assertIn('data-training-status="expired"', self.row(course))
            self.assertNotIn('data-training-status="valid"', self.row(course))
        with Session(self.engine) as db:
            db.scalar(select(TrainingRecord)).revoked_at = '2026-12-03T00:00:00+00:00'
            db.commit()
        self.assertIn('data-training-status="revoked"', self.row(course))
        self.login(self.add_account())
        self.assertNotIn('data-training-status="valid"', self.row(course))
        self.assertIn('Start training', self.row(course))

    def test_signed_in_identity_stays_the_actor_when_viewing_another_account(self):
        target = self.add_account()
        with Session(self.engine) as db:
            actor = db.get(UserAccount, self.admin_id)
            db.get(Person, actor.person_id).first_name = 'Admin <Root>'
            db.get(Person, db.get(UserAccount, target).person_id).first_name = 'Other person'
            email = actor.email_normalized
            db.commit()
        self.login()
        for url in ['/portal', '/profile', '/training', f'/admin/accounts/{target}']:
            page = self.client.get(url).text
            identity = re.search(r'<div class="signed-in-user">(.*?)</div>', page, re.S).group(1)
            self.assertIn('Admin &lt;Root&gt;', identity)
            self.assertIn(email, identity)
            self.assertNotIn('Other person', identity)
        self.post('/logout')
        self.assertNotIn('signed-in-user', self.client.get('/login').text)

    def test_homepage_and_pending_or_stale_sessions_keep_access_checks(self):
        course = self.setup_course()
        self.assertEqual(self.client.get('/').status_code, 200)
        self.assertEqual(self.client.get('/portal').status_code, 302)
        for account in [self.add_account(status='pending'), self.add_account(verified=False)]:
            self.login(account)
            response = self.client.get('/')
            self.assertTrue(response.location.endswith('/portal'))
            page = self.client.get('/portal').text
            self.assertIn('signed-in-user', page)
            self.assertNotIn('portal-trainings', page)
            self.assertNotIn(f'data-training-id="{course["module"]}"', page)
        self.login()
        with Session(self.engine) as db:
            for session in db.scalars(select(AccountSession)):
                session.expires_at = 0
            db.commit()
        response = self.client.get('/', follow_redirects=True)
        self.assertEqual(response.request.path, '/login')
        self.assertNotIn('signed-in-user', response.text)


if __name__ == '__main__':
    unittest.main()

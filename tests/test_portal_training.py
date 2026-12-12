"""Personal homepage training actions and authenticated identity boundaries."""
from datetime import timedelta
import re
import unittest
from unittest.mock import patch

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import test_training as fixtures
from makerlab_pass.models import AccountSession, Person, UserAccount, utc_now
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

    def own_tasks(self, response):
        return re.search(r'<section\b[^>]*\bdata-own-training\b.*?</section>', response.text, re.S)

    def test_admin_assignment_is_visible_to_own_hiwi_before_start_and_until_completion(self):
        course = self.setup_course(quiz=False, practice=True, staff=False)
        hiwi = self.add_account('hiwi', verified=False)
        with Session(self.engine) as db:
            db.get(UserAccount, hiwi).admin_provisioned_at = utc_now()
            db.commit()
        self.login()
        path = f'/admin/accounts/{hiwi}/training'
        self.assertEqual(self.post(path, dict(action='assign', training_id=str(course['module']))).status_code, 302)
        self.login(hiwi)
        response = self.client.get('/portal')
        own = self.own_tasks(response).group(0)
        self.assertIn('Your open training (1)', own)
        self.assertIn('Synthetic training', own)
        self.assertIn('Not started', own)
        self.assertIn(f'action="/training/versions/{course["version"]}/start"', own)
        self.assertIn('data-instruction-count="0"', response.text)
        self.assertLess(response.text.index('data-own-training'), response.text.index('class="grid account-status"'))
        self.assertNotRegex(response.text, r'<details\b[^>]*id="portal-available-training"[^>]*\bopen\b')
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(TrainingAttempt)), 0)
        started = self.post(f'/training/versions/{course["version"]}/start')
        self.assertEqual(started.status_code, 302)
        attempt = int(started.location.rsplit('/', 1)[-1])
        self.assertIn(f'href="/training/attempts/{attempt}"', self.own_tasks(self.client.get('/portal')).group(0))
        self.read(course, attempt)
        self.assertIn('Online part completed', self.own_tasks(self.client.get('/portal')).group(0))
        self.login()
        self.assertEqual(self.post(path, dict(action='practice', attempt_id=str(attempt))).status_code, 302)
        self.login(hiwi)
        self.assertIsNone(self.own_tasks(self.client.get('/portal')))

    def test_own_task_card_excludes_other_people_paused_archived_and_unassigned_modules(self):
        account = self.add_account('hiwi')
        other = self.add_account()
        courses = {key: self.setup_course(code=key, status='draft' if key == 'draft' else 'published')
                   for key in ('own', 'foreign', 'paused', 'archived', 'draft', 'unassigned')}
        with Session(self.engine) as db:
            for key, course in courses.items():
                if key != 'unassigned':
                    db.add(TrainingAssignment(person_id=db.get(UserAccount, other if key == 'foreign' else account).person_id,
                        training_id=course['module'], is_active=key != 'paused', assigned_by_account_id=self.admin_id))
            db.get(Training, courses['archived']['module']).status = 'archived'
            db.commit()
        self.login(account)
        own = self.own_tasks(self.client.get('/portal')).group(0)
        identifiers = re.findall(r'data-assigned-training-id="(\d+)"', own)
        self.assertEqual(identifiers, [str(courses['own']['module'])])
        self.login(self.add_account('hiwi'))
        self.assertIsNone(self.own_tasks(self.client.get('/portal')))

    def test_own_task_card_is_bounded_and_language_choice_uses_existing_deep_link(self):
        account = self.add_account()
        courses = [self.setup_course(code=f'own-{index}') for index in range(6)]
        self.setup_course(code='own-0', language='de')
        with Session(self.engine) as db:
            db.add_all([TrainingAssignment(person_id=db.get(UserAccount, account).person_id,
                training_id=course['module'], assigned_by_account_id=self.admin_id) for course in courses])
            db.commit()
        self.login(account)
        own = self.own_tasks(self.client.get('/portal')).group(0)
        self.assertIn('Your open training (6)', own)
        self.assertEqual(len(re.findall('data-assigned-training-id=', own)), 5)
        self.assertIn('href="/training#available-modules"', own)
        self.assertIn(f'href="/training#training-{courses[0]["module"]}"', own)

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

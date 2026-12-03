"""Visible OK must reflect a valid personal record, including expiry and revocation."""
from datetime import timedelta
import re
import unittest
from unittest.mock import patch

from sqlalchemy import select
from sqlalchemy.orm import Session

import test_training as fixtures
from makerlab_pass.training import today
from makerlab_pass.training_models import TrainingRecord


class TrainingBadgesTest(unittest.TestCase):
    setUp = fixtures.TrainingTest.setUp
    add_account = fixtures.TrainingTest.add_account
    post = fixtures.TrainingTest.post
    login = fixtures.TrainingTest.login
    setup_course = fixtures.TrainingTest.setup_course
    start = fixtures.TrainingTest.start
    read = fixtures.TrainingTest.read

    def module_status(self, course):
        page = self.client.get('/training')
        self.assertEqual(page.status_code, 200)
        return re.search(r'<article[^>]+data-training-id="'+str(course['module'])+r'"[^>]*>(.*?)</article>',
                         page.text, re.S).group(1)

    def test_completed_record_has_ok_and_expiry_or_revocation_removes_it(self):
        course = self.setup_course(quiz=False, practice=False, staff=False)
        participant, attempt = self.start(course)
        self.assertNotIn('data-training-status="valid"', self.module_status(course))
        self.read(course, attempt)
        self.assertIn('data-training-status="valid"', self.module_status(course))
        self.assertIn(' OK</span>', self.module_status(course))
        page = self.client.get('/training').text
        self.assertIn(f'data-attempt-id="{attempt}"', page)
        self.assertEqual(page.count('data-training-status="valid"'), 3)
        future = today() + timedelta(days=31)
        with patch('makerlab_pass.training.today', return_value=future):
            self.assertIn('data-training-status="expired"', self.module_status(course))
            self.assertNotIn('data-training-status="valid"', self.client.get('/training').text)
        with Session(self.engine) as db:
            identifier = db.scalar(select(TrainingRecord.id))
        self.login()
        self.assertEqual(self.post(f'/admin/accounts/{participant}/training', {
            'action': 'revoke', 'record_id': str(identifier), 'reason': 'Synthetic revocation'}).status_code, 302)
        self.login(participant)
        self.assertIn('data-training-status="revoked"', self.module_status(course))
        self.assertNotIn('data-training-status="valid"', self.client.get('/training').text)

    def test_online_only_is_distinct_until_required_personal_instruction_is_confirmed(self):
        course = self.setup_course(quiz=False, practice=True, staff=False)
        participant, attempt = self.start(course)
        self.read(course, attempt)
        status = self.module_status(course)
        self.assertIn('data-training-status="online"', status)
        self.assertIn('Online part completed', status)
        self.assertIn('personal instruction pending', status)
        self.assertNotIn('data-training-status="valid"', status)
        self.login()
        self.assertEqual(self.post(f'/admin/accounts/{participant}/training', {
            'action':'practice', 'attempt_id':str(attempt)}).status_code,302)
        self.login(participant)
        self.assertIn('data-training-status="valid"',self.module_status(course))

    def test_another_valid_record_keeps_ok_when_a_newer_record_is_revoked(self):
        course = self.setup_course(quiz=False, practice=False, staff=False)
        participant, first = self.start(course)
        self.read(course, first)
        _, second = self.start(course, participant)
        # A repeat in progress does not invalidate the earlier successful record.
        self.assertIn('data-training-status="valid"',self.module_status(course))
        self.read(course, second)
        with Session(self.engine) as db:
            identifier = db.scalar(select(TrainingRecord.id).where(TrainingRecord.attempt_id==second))
        self.login()
        self.assertEqual(self.post(f'/admin/accounts/{participant}/training', {
            'action':'revoke', 'record_id':str(identifier), 'reason':'Synthetic test'}).status_code,302)
        self.login(participant)
        self.assertIn('data-training-status="valid"',self.module_status(course))
        page = self.client.get('/training').text
        second_row = re.search(r'<li data-attempt-id="'+str(second)+r'">(.*?)</li>',page,re.S).group(1)
        self.assertIn('data-training-status="revoked"',second_row)

    def test_other_participants_record_does_not_mark_own_training_as_ok(self):
        course = self.setup_course(quiz=False,practice=False,staff=False)
        _, attempt = self.start(course)
        self.read(course,attempt)
        self.login(self.add_account())
        self.assertIn('data-training-status="not_started"',self.module_status(course))
        self.assertNotIn('data-training-status="valid"',self.client.get('/training').text)


if __name__ == '__main__':
    unittest.main()

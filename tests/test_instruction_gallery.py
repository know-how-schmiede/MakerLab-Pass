"""Gallery responses reuse ownership, ordered reading and explicit acknowledgement."""
import time
import unittest
from unittest.mock import patch

from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

import test_training_pdf as fixtures
from makerlab_pass.models import AccountSession, AuditEvent
from makerlab_pass.training_models import PageProgress, TrainingAttempt, TrainingPage, TrainingRecord

HEADERS = {'X-Instruction-Gallery':'1', 'Accept':'application/json'}


class InstructionGalleryTest(unittest.TestCase):
    setUp = fixtures.PdfTrainingTest.setUp
    add_account = fixtures.PdfTrainingTest.add_account
    login = fixtures.PdfTrainingTest.login
    post = fixtures.PdfTrainingTest.post
    setup_course = fixtures.PdfTrainingTest.setup_course
    start = fixtures.PdfTrainingTest.start
    editor_post = fixtures.PdfTrainingTest.editor_post
    upload_pdf = fixtures.PdfTrainingTest.upload_pdf
    pdf_course = fixtures.PdfTrainingTest.pdf_course
    browse = fixtures.PdfTrainingTest.browse
    confirm = fixtures.PdfTrainingTest.confirm

    def page_urls(self, course, attempt):
        return [f'/training/attempts/{attempt}/pages/{page}' for page in course['pages']]

    def gallery_post(self, path, values=None, client=None):
        client = client or self.client
        client.get('/login')
        with client.session_transaction() as jar:
            csrf = jar['csrf']
        return client.post(path, data={'csrf':csrf, **(values or {'read':'yes'})}, headers=HEADERS)

    def test_fragment_has_no_site_chrome_and_get_does_not_mark_a_page_read(self):
        course = self.pdf_course()
        _, attempt = self.start(course)
        first, _ = self.page_urls(course, attempt)
        response = self.client.get(first, headers=HEADERS)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.is_json)
        self.assertIn('X-Instruction-Gallery', response.vary)
        self.assertEqual(response.headers['Cache-Control'], 'no-store')
        data = response.json
        self.assertEqual(data['page_url'], first)
        self.assertEqual(data['progress_url'], f'/training/attempts/{attempt}')
        self.assertIn('data-gallery-page', data['html'])
        self.assertIn('gallery-image', data['html'])
        self.assertEqual(data['html'].count('data-reading-navigation='), 1)
        for marker in ('<html', '<header', '<footer', 'account-nav', 'session-controls'):
            self.assertNotIn(marker, data['html'])
        with Session(self.engine) as db:
            self.assertFalse(db.scalar(select(PageProgress).where(PageProgress.attempt_id == attempt)))
            self.assertFalse(db.scalar(select(AuditEvent).where(AuditEvent.action == 'training.page_read')))
        fallback = self.client.get(first)
        self.assertIn('X-Instruction-Gallery', fallback.vary)
        self.assertIn('<html', fallback.text)
        self.assertIn('data-instruction-gallery-dialog', fallback.text)

    def test_forward_posts_are_idempotent_and_finish_does_not_acknowledge_reading(self):
        course = self.pdf_course(quiz=True, practice=True)
        _, attempt = self.start(course)
        first, second = self.page_urls(course, attempt)
        self.assertEqual(self.client.get(second, headers=HEADERS).status_code, 409)
        self.assertEqual(self.gallery_post(second).status_code, 409)
        response = self.gallery_post(first)
        self.assertEqual(response.json, {'finished':False, 'next_url':second})
        self.assertEqual(self.gallery_post(first).json, response.json)
        self.client.get(second, headers=HEADERS)
        self.client.get(first, headers=HEADERS)
        self.assertIn(f'data-reading-next href="{second}"', self.client.get(first, headers=HEADERS).json['html'])
        self.assertEqual(self.gallery_post(second).json, {'finished':True,'next_url':f'/training/attempts/{attempt}'})
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(PageProgress).where(PageProgress.attempt_id == attempt)).all()), 2)
            self.assertEqual(len(db.scalars(select(AuditEvent).where(AuditEvent.action == 'training.page_read')).all()), 2)
            item = db.get(TrainingAttempt, attempt)
            self.assertIsNone(item.reading_confirmed_at)
            self.assertIsNone(item.quiz_passed_at)
            self.assertIsNone(item.practice_confirmed_at)
            self.assertFalse(db.scalar(select(TrainingRecord).where(TrainingRecord.attempt_id == attempt)))
        self.assertIn('data-reading-name', self.client.get(f'/training/attempts/{attempt}').text)

    def test_gallery_csrf_ownership_and_page_version_boundaries(self):
        course = self.pdf_course()
        _, attempt = self.start(course)
        first, _ = self.page_urls(course, attempt)
        self.assertEqual(self.client.post(first, data={'read':'yes'}, headers=HEADERS).status_code, 400)
        other = self.setup_course(code='other-gallery', quiz=False, practice=False, staff=False)
        self.assertEqual(self.client.get(f'/training/attempts/{attempt}/pages/{other["page"]}', headers=HEADERS).status_code, 404)
        self.login(self.add_account())
        self.assertEqual(self.client.get(first, headers=HEADERS).status_code, 403)
        self.assertEqual(self.gallery_post(first).status_code, 403)
        anonymous = self.app.test_client()
        self.assertEqual(anonymous.get(first, headers=HEADERS).status_code, 302)
        self.assertEqual(self.gallery_post(first, client=anonymous).status_code, 302)

    def test_completed_gallery_review_preserves_progress_timestamps_and_records(self):
        course = self.pdf_course()
        _, attempt = self.start(course)
        self.browse(course, attempt)
        self.confirm(attempt)
        with Session(self.engine) as db:
            before = [(item.page_id,item.visited_at) for item in db.scalars(select(PageProgress).where(PageProgress.attempt_id == attempt))]
            completed = db.get(TrainingAttempt, attempt).completed_at
        for path in self.page_urls(course, attempt):
            response = self.client.get(path, headers=HEADERS)
            self.assertEqual(response.status_code, 200)
            self.assertNotIn('<form', response.json['html'])
            self.assertEqual(self.gallery_post(path).status_code, 409)
        with Session(self.engine) as db:
            self.assertEqual([(item.page_id,item.visited_at) for item in db.scalars(select(PageProgress).where(PageProgress.attempt_id == attempt))], before)
            self.assertEqual(db.get(TrainingAttempt, attempt).completed_at, completed)
            self.assertEqual(len(db.scalars(select(TrainingRecord).where(TrainingRecord.attempt_id == attempt)).all()), 1)

    def test_session_expiry_stops_gallery_posts_without_saving_progress(self):
        course = self.pdf_course()
        participant, attempt = self.start(course)
        first, _ = self.page_urls(course, attempt)
        self.client.get(first, headers=HEADERS)
        self.client.get('/login')
        with self.client.session_transaction() as jar:
            csrf = jar['csrf']
        with Session(self.engine) as db:
            for row in db.scalars(select(AccountSession).where(AccountSession.account_id == participant)):
                row.expires_at = int(time.time()) - 1
            db.commit()
        response = self.client.post(first, data={'csrf':csrf,'read':'yes'}, headers=HEADERS)
        self.assertEqual(response.status_code, 302)
        self.assertIn('/login', response.location)
        with Session(self.engine) as db:
            self.assertFalse(db.scalar(select(PageProgress).where(PageProgress.attempt_id == attempt)))

    def test_gallery_audit_failure_rolls_back_read_progress(self):
        course = self.pdf_course()
        _, attempt = self.start(course)
        first, _ = self.page_urls(course, attempt)
        with patch('makerlab_pass.training.event', side_effect=OperationalError('synthetic', {}, Exception())):
            self.assertEqual(self.gallery_post(first).status_code, 503)
        with Session(self.engine) as db:
            self.assertFalse(db.scalar(select(PageProgress).where(PageProgress.attempt_id == attempt)))
        self.assertIn('<form', self.client.get(first, headers=HEADERS).json['html'])

    def test_legacy_gallery_keeps_checkbox_and_never_renders_authored_html(self):
        course = self.setup_course(quiz=False, practice=False, staff=False)
        with Session(self.engine) as db:
            page = db.get(TrainingPage, course['page'])
            page.content = 'Private text <script>test()</script>'
            second = TrainingPage(training_version_id=course['version'], position=2,
                title='Second text page', content='Another text page', is_required=True)
            db.add(second); db.commit()
            second_id = second.id
        _, attempt = self.start(course)
        first = f'/training/attempts/{attempt}/pages/{course["page"]}'
        second = f'/training/attempts/{attempt}/pages/{second_id}'
        page = self.client.get(first, headers=HEADERS).json['html']
        self.assertIn('type="checkbox"', page)
        self.assertIn('&lt;script&gt;test()&lt;/script&gt;', page)
        self.assertNotIn('<script>', page)
        self.assertEqual(self.gallery_post(first, {'read':'no'}).status_code, 400)
        self.assertEqual(self.gallery_post(first).json, {'finished':False,'next_url':second})
        self.assertEqual(self.gallery_post(second).json, {'finished':True,'next_url':f'/training/attempts/{attempt}'})

    def test_gallery_launch_and_controls_follow_profile_language(self):
        course = self.pdf_course()
        _, attempt = self.start(course)
        self.post('/profile/language', {'ui_language':'de'})
        page = self.client.get(f'/training/attempts/{attempt}').text
        self.assertIn('data-instruction-gallery href=', page)
        self.assertIn('aria-label="Einweisung schließen"', page)
        self.assertIn('An Fenster anpassen', page)
        self.assertIn('Einweisung wird geladen', page)
        first, _ = self.page_urls(course, attempt)
        page = self.client.get(first, headers=HEADERS).json['html']
        self.assertIn('aria-label="Einweisungsseiten"', page)
        self.assertIn('Seite 1 von 2', page)

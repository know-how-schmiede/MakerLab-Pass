"""Exercise multipart transport, not only PDF rendering, with larger real files."""
import io
from pathlib import Path
import unittest
from unittest.mock import patch

from sqlalchemy import select
from sqlalchemy.orm import Session

import test_training_pdf as pdf_fixtures
from makerlab_pass.training_models import TrainingAsset, TrainingDocument, TrainingPage

ROOT = Path(__file__).resolve().parents[1]
BATTERY_PDF = ROOT / 'docu/einweisungen_bsp/Sicherheitseinweisung_Akkus_nov26.pdf'


class UploadLimitsTest(unittest.TestCase):
    setUp = pdf_fixtures.PdfTrainingTest.setUp
    add_account = pdf_fixtures.PdfTrainingTest.add_account
    post = pdf_fixtures.PdfTrainingTest.post
    login = pdf_fixtures.PdfTrainingTest.login
    setup_course = pdf_fixtures.PdfTrainingTest.setup_course
    upload_pdf = pdf_fixtures.PdfTrainingTest.upload_pdf

    def test_real_battery_pdf_passes_multipart_and_renders_all_33_pages(self):
        course = self.setup_course(status='draft')
        self.login()
        original = BATTERY_PDF.read_bytes()
        response = self.upload_pdf(course['version'], original, BATTERY_PDF.name)
        self.assertEqual(response.status_code, 302)
        with Session(self.engine) as db:
            document = db.scalar(select(TrainingDocument))
            self.assertIsNotNone(document)
            self.assertEqual(document.data, original)
            self.assertEqual(document.page_count, 33)
            self.assertEqual(len(db.scalars(select(TrainingPage)).all()), 33)

    def test_legacy_attachment_also_accepts_the_real_larger_pdf(self):
        course = self.setup_course(status='draft')
        self.login()
        original = BATTERY_PDF.read_bytes()
        response = self.post(f'/admin/training/versions/{course["version"]}/assets', {
            'revision': '1', 'page_id': str(course['page']),
            'file': (io.BytesIO(original), BATTERY_PDF.name)})
        self.assertEqual(response.status_code, 302)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(TrainingAsset)).data, original)

    def test_upload_control_fields_keep_64_kib_aggregate_limit(self):
        course = self.setup_course(status='draft')
        self.login()
        data = (ROOT / 'tests/fixtures/training-reading-two-pages.pdf').read_bytes()
        for extra in ({'note': 'x' * (64 * 1024 + 1)},
                      {'note_a': 'x' * 24000, 'note_b': 'y' * 24000, 'note_c': 'z' * 24000}):
            with patch('makerlab_pass.training.render_pdf') as renderer:
                response = self.post(f'/admin/training/versions/{course["version"]}/document', {
                    'revision': '1', 'file': (io.BytesIO(data), 'example.pdf'), **extra})
                self.assertEqual(response.status_code, 413)
                renderer.assert_not_called()
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingDocument)))

    def test_multipart_part_count_and_total_request_limit_remain_enforced(self):
        course = self.setup_course(status='draft')
        self.login()
        data = (ROOT / 'tests/fixtures/training-reading-two-pages.pdf').read_bytes()
        response = self.post(f'/admin/training/versions/{course["version"]}/document', {
            'revision': '1', 'file': (io.BytesIO(data), 'example.pdf'),
            **{f'field_{index}': 'value' for index in range(17)}})
        self.assertEqual(response.status_code, 413)
        with self.client.session_transaction() as jar:
            csrf = jar['csrf']
        response = self.client.post(f'/admin/training/versions/{course["version"]}/document',
            data={'csrf': csrf, 'revision': '1'},
            environ_overrides={'CONTENT_LENGTH': str(21 * 1024 * 1024)})
        self.assertEqual(response.status_code, 413)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingDocument)))


if __name__ == '__main__':
    unittest.main()

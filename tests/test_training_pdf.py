"""PDF imports, ordered reading and explicit name acknowledgements use real PDFs."""
import io
import json
import re
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from alembic import command
from sqlalchemy import delete, event, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

import test_training as training_fixtures
from makerlab_pass.database import make_engine, migrate, migration_config
from makerlab_pass.models import AccountSession, AuditEvent
from makerlab_pass.pdf_import import render_pdf
from makerlab_pass.training_models import (TrainingDocument, TrainingVersion, TrainingPage, TrainingAsset,
                                          TrainingAttempt, TrainingRecord, PageProgress)

FIXTURES = Path(__file__).parent / 'fixtures'


class PdfTrainingTest(unittest.TestCase):
    setUp = training_fixtures.TrainingTest.setUp
    add_account = training_fixtures.TrainingTest.add_account
    post = training_fixtures.TrainingTest.post
    login = training_fixtures.TrainingTest.login
    setup_course = training_fixtures.TrainingTest.setup_course
    start = training_fixtures.TrainingTest.start
    editor_post = training_fixtures.TrainingTest.editor_post
    upload_pdf = training_fixtures.TrainingTest.upload_pdf
    grant = training_fixtures.TrainingTest.grant
    quiz = training_fixtures.TrainingTest.quiz

    def pdf_course(self, quiz=False, practice=False, publish=True):
        course = self.setup_course(quiz=quiz, practice=practice, staff=False, status='draft')
        self.login()
        self.assertEqual(self.upload_pdf(course['version']).status_code, 302)
        if publish:
            self.assertEqual(self.editor_post(course['version'], 'publish', reviewed='yes').status_code, 302)
        with Session(self.engine) as db:
            course['pages'] = db.scalars(select(TrainingPage.id).where(
                TrainingPage.training_version_id == course['version']).order_by(TrainingPage.position)).all()
            course['document'] = db.scalar(select(TrainingDocument.id))
        self.assertEqual(len(course['pages']), 2)
        return course

    def browse(self, course, attempt):
        for page in course['pages']:
            response = self.client.get(f'/training/attempts/{attempt}/pages/{page}')
            self.assertEqual(response.status_code, 200)
            self.assertIn('pdf-page-image', response.text)
            self.assertEqual(self.post(f'/training/attempts/{attempt}/pages/{page}', {'read':'yes'}).status_code, 302)

    def confirm(self, attempt, name='Synthetic User', checkbox=True):
        values = {'action':'reading', 'reading_name':name}
        if checkbox:
            values['confirm']='yes'
        return self.post(f'/training/attempts/{attempt}', values)

    def test_import_generates_real_pages_and_removes_text_editor(self):
        course = self.pdf_course(publish=False)
        editor = self.client.get(f'/admin/training/versions/{course["version"]}')
        self.assertEqual(editor.status_code, 200)
        self.assertIn('Instruction document', editor.text)
        self.assertNotIn('name="content"', editor.text)
        self.assertNotIn('Add a content page', editor.text)
        self.assertNotIn('name="description"', editor.text)
        self.assertEqual(self.editor_post(course['version'],'page',page_id='0',position='3',title='Forged',content='Ignored').status_code,400)
        with Session(self.engine) as db:
            document = db.get(TrainingDocument, course['document'])
            self.assertEqual(document.data, (FIXTURES/'training-reading-two-pages.pdf').read_bytes())
            pages = db.scalars(select(TrainingPage).order_by(TrainingPage.position)).all()
            self.assertEqual([p.document_page_number for p in pages],[1,2])
            self.assertTrue(all(p.document_id==document.id and p.is_required for p in pages))
            assets = db.scalars(select(TrainingAsset).order_by(TrainingAsset.id)).all()
            self.assertTrue(all(a.data.startswith(b'\x89PNG') for a in assets))
            self.assertNotEqual(assets[0].data, assets[1].data)
        self.assertIn('Page 2 of 2',self.client.get(f'/admin/training/versions/{course["version"]}?pdf_page=2').text)

    def test_every_pdf_page_then_matching_name_and_checkbox_are_required(self):
        course=self.pdf_course()
        _,attempt=self.start(course)
        url=f'/training/attempts/{attempt}'
        second=f'/training/attempts/{attempt}/pages/{course["pages"][1]}'
        self.assertEqual(self.client.get(second).status_code,409)
        self.assertEqual(self.post(second,{'read':'yes'}).status_code,409)
        self.assertEqual(self.confirm(attempt).status_code,409)

        self.assertNotIn('name="reading_name"',self.client.get(url).text)
        self.browse(course,attempt)
        self.assertIn('name="reading_name"',self.client.get(url).text)
        self.assertIn('value="" required autocomplete="off" data-reading-name',self.client.get(url).text)
        self.assertEqual(self.confirm(attempt,name='Another Person').status_code,400)
        self.assertEqual(self.confirm(attempt,name='').status_code,400)
        self.assertEqual(self.confirm(attempt,checkbox=False).status_code,400)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(TrainingAttempt,attempt).reading_confirmed_at)
            self.assertIsNone(db.scalar(select(TrainingRecord)))
        self.assertEqual(self.confirm(attempt,name='  SYNTHETIC   User  ').status_code,302)
        with Session(self.engine) as db:
            item=db.get(TrainingAttempt,attempt)
            self.assertEqual(item.reading_confirmed_name,'SYNTHETIC User')
            self.assertIsNotNone(item.reading_confirmed_at)
            self.assertEqual(db.scalar(select(TrainingRecord)).attempt_id,attempt)
            audit=db.scalar(select(AuditEvent).where(AuditEvent.action=='training.reading_confirmed'))
            self.assertNotIn('SYNTHETIC User',audit.changes_json)
        self.assertEqual(self.confirm(attempt).status_code,409)

    def test_back_and_forward_controls_preserve_progress_and_do_not_unlock_unread_pages(self):
        course = self.pdf_course()
        _, attempt = self.start(course)
        first, second = [f'/training/attempts/{attempt}/pages/{page}' for page in course['pages']]
        navs = lambda html: re.findall(r'<nav class="reading-navigation".*?</nav>', html, re.S)
        page = self.client.get(first)
        self.assertEqual(len(navs(page.text)), 2)
        self.assertEqual(self.client.get(second).status_code, 409)
        self.assertEqual(self.post(first, {'read':'yes'}).location, second)
        page = self.client.get(second)
        for nav in navs(page.text):
            self.assertIn(f'data-reading-previous href="{first}"', nav)
        for _ in range(2):
            page = self.client.get(first)
            for nav in navs(page.text):
                self.assertIn(f'data-reading-next href="{second}"', nav)
                self.assertNotIn('<form', nav)
            self.assertEqual(self.client.get(second).status_code, 200)
        with Session(self.engine) as db:
            self.assertEqual(db.scalars(select(PageProgress.page_id).where(PageProgress.attempt_id == attempt)).all(), [course['pages'][0]])
            self.assertEqual(len(db.scalars(select(AuditEvent).where(AuditEvent.action == 'training.page_read')).all()), 1)
            self.assertIsNone(db.get(TrainingAttempt, attempt).reading_confirmed_at)
        self.assertEqual(self.confirm(attempt).status_code, 409)
        self.post(second, {'read':'yes'})
        page = self.client.get(second)
        for nav in navs(page.text):
            self.assertIn(f'data-reading-finish href="/training/attempts/{attempt}"', nav)
            self.assertNotIn('<form', nav)
        self.assertIn('name="reading_name"', self.client.get(f'/training/attempts/{attempt}').text)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(TrainingAttempt, attempt).reading_confirmed_at)

    def test_completed_instruction_has_two_way_navigation_without_mutation(self):
        course = self.pdf_course()
        participant, attempt = self.start(course)
        self.browse(course, attempt)
        self.assertEqual(self.confirm(attempt).status_code, 302)
        with Session(self.engine) as db:
            before = [(row.page_id, row.visited_at) for row in db.scalars(select(PageProgress).where(PageProgress.attempt_id == attempt))]
            completed = db.get(TrainingAttempt, attempt).completed_at
            reading_confirmed = db.get(TrainingAttempt, attempt).reading_confirmed_at
        for page_id in reversed(course['pages']):
            response = self.client.get(f'/training/attempts/{attempt}/pages/{page_id}')
            self.assertEqual(response.status_code, 200)
            navs = re.findall(r'<nav class="reading-navigation".*?</nav>', response.text, re.S)
            self.assertEqual(len(navs), 2)
            self.assertTrue(all('<form' not in nav for nav in navs))
        with Session(self.engine) as db:
            self.assertEqual([(row.page_id,row.visited_at) for row in db.scalars(select(PageProgress).where(PageProgress.attempt_id == attempt))], before)
            self.assertEqual(db.get(TrainingAttempt, attempt).completed_at, completed)
            self.assertEqual(db.get(TrainingAttempt, attempt).reading_confirmed_at, reading_confirmed)
            self.assertEqual(len(db.scalars(select(TrainingRecord).where(TrainingRecord.attempt_id == attempt)).all()), 1)
        self.login(self.add_account())
        self.assertEqual(self.client.get(f'/training/attempts/{attempt}/pages/{course["pages"][0]}').status_code, 403)

    def test_paused_or_archived_instruction_does_not_offer_unavailable_forward_action(self):
        course = self.pdf_course()
        _, attempt = self.start(course)
        with Session(self.engine) as db:
            db.get(TrainingVersion, course['version']).status = 'archived'
            db.commit()
        first, second = [f'/training/attempts/{attempt}/pages/{page}' for page in course['pages']]
        response = self.client.get(first)
        self.assertEqual(response.status_code, 200)
        navs = re.findall(r'<nav class="reading-navigation".*?</nav>', response.text, re.S)
        self.assertEqual(len(navs), 2)
        self.assertTrue(all('disabled>Next page' in nav and '<form' not in nav for nav in navs))
        self.assertEqual(self.post(first, {'read':'yes'}).status_code, 409)
        self.assertEqual(self.client.get(second).status_code, 409)
        with Session(self.engine) as db:
            self.assertFalse(db.scalar(select(PageProgress).where(PageProgress.attempt_id == attempt)))

    def test_instruction_labels_and_accessible_page_names_follow_account_language(self):
        course = self.pdf_course()
        _, attempt = self.start(course)
        page = self.client.get(f'/training/attempts/{attempt}').text
        self.assertIn('Continue reading instruction', page)
        self.assertIn('Download instruction', page)
        self.assertNotIn('Continue reading PDF', page)
        self.post('/profile/language', {'ui_language':'de'})
        page = self.client.get(f'/training/attempts/{attempt}').text
        self.assertIn('Einweisung weiterlesen', page)
        self.assertIn('Einweisung herunterladen', page)
        blocked = self.client.get(f'/training/attempts/{attempt}/pages/{course["pages"][1]}')
        self.assertEqual(blocked.status_code, 409)
        self.assertIn('Lies zuerst die vorhergehenden Einweisungsseiten.', blocked.text)
        page = self.client.get(f'/training/attempts/{attempt}/pages/{course["pages"][0]}').text
        self.assertIn('Einweisung · Seite 1', page)
        self.assertIn('aria-label="Einweisungsseite vergrößern"', page)
        self.assertIn('alt="Seite 1 von 2 · Synthetic training"', page)
        self.assertIn('Text dieser Einweisungsseite', page)
        self.assertEqual(page.count('data-reading-navigation='), 2)
        self.browse(course, attempt)
        self.assertIn('Einweisung ansehen', self.client.get(f'/training/attempts/{attempt}').text)

    def test_legacy_text_pages_keep_explicit_read_action_and_allow_browsing(self):
        course = self.setup_course(quiz=False, practice=False, staff=False)
        with Session(self.engine) as db:
            page = TrainingPage(training_version_id=course['version'], position=2,
                title='Second text page', content='Legacy content stays unchanged.', is_required=True)
            db.add(page); db.commit()
            second_id = page.id
        _, attempt = self.start(course)
        first = f'/training/attempts/{attempt}/pages/{course["page"]}'
        second = f'/training/attempts/{attempt}/pages/{second_id}'
        for path, target in ((first,second),(second,first)):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            navs = re.findall(r'<nav class="reading-navigation".*?</nav>', response.text, re.S)
            self.assertEqual(len(navs), 2)
            self.assertTrue(all(f'href="{target}"' in nav for nav in navs))
            self.assertIn('I have read this page and its attached documents.', response.text)
        with Session(self.engine) as db:
            self.assertFalse(db.scalar(select(PageProgress).where(PageProgress.attempt_id == attempt)))

    def test_personal_instruction_remains_pending_after_online_confirmation(self):
        course=self.pdf_course(practice=True)
        participant,attempt=self.start(course)
        self.browse(course,attempt)
        self.assertEqual(self.confirm(attempt).status_code,302)
        listing=self.client.get('/training').text
        self.assertIn('Personal instruction required',listing)
        self.assertIn('Online part processed · personal instruction pending',listing)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingRecord)))
        self.login()
        self.assertEqual(self.post(f'/admin/accounts/{participant}/training',{'action':'practice','attempt_id':str(attempt)}).status_code,302)
        with Session(self.engine) as db:
            self.assertIsNotNone(db.scalar(select(TrainingRecord)))

    def test_optional_quiz_stays_after_pdf_reading(self):
        course=self.pdf_course(quiz=True)
        _,attempt=self.start(course)
        self.assertEqual(self.client.get(f'/training/attempts/{attempt}/quiz').status_code,409)
        self.browse(course,attempt)
        self.assertEqual(self.confirm(attempt).status_code,302)
        self.assertIn('knowledge check pending',self.client.get('/training').text)
        self.assertEqual(self.quiz(course,attempt).status_code,302)
        with Session(self.engine) as db:
            self.assertIsNotNone(db.scalar(select(TrainingRecord)))

    def test_invalid_encrypted_and_overlong_pdfs_preserve_previous_draft(self):
        course=self.pdf_course(publish=False)
        with Session(self.engine) as db:
            before=db.scalar(select(TrainingDocument)).sha256
            old_pages=db.scalars(select(TrainingPage.id)).all()
        for contents in (b'%PDF-1.4\nbroken\n%%EOF',
                (FIXTURES/'training-reading-encrypted.pdf').read_bytes(),
                (FIXTURES/'training-reading-too-many-pages.pdf').read_bytes()):
            self.assertEqual(self.upload_pdf(course['version'],contents).status_code,302)
            with Session(self.engine) as db:
                self.assertEqual(db.scalar(select(TrainingDocument)).sha256,before)
                self.assertEqual(db.scalars(select(TrainingPage.id)).all(),old_pages)

    def test_pdf_replacement_and_copy_preserve_publications(self):
        course=self.pdf_course()
        self.assertEqual(self.upload_pdf(course['version']).status_code,409)
        self.assertEqual(self.post(f'/admin/training/{course["module"]}/version',{'language_code':'de','source_version_id':str(course['version'])}).status_code,302)
        with Session(self.engine) as db:
            copied=db.scalar(select(TrainingVersion).where(TrainingVersion.language_code=='de'))
            copy_id=copied.id
            documents=db.scalars(select(TrainingDocument).order_by(TrainingDocument.id)).all()
            self.assertEqual(len(documents),2)
            self.assertEqual(documents[0].data,documents[1].data)
            pages=db.scalars(select(TrainingPage).where(TrainingPage.training_version_id==copy_id)).all()
            self.assertTrue(all(p.document_id==documents[1].id for p in pages))
        self.assertEqual(self.upload_pdf(copy_id).status_code,302)
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(TrainingDocument)).all()),2)
            self.assertEqual(len(db.scalars(select(TrainingPage)).all()),4)
            self.assertEqual(db.get(TrainingVersion,course['version']).status,'published')

    def test_draft_pdf_and_pages_are_private_and_csrf_is_required(self):
        course=self.pdf_course(publish=False)
        participant=self.add_account()
        with Session(self.engine) as db:
            asset=db.scalar(select(TrainingAsset)).id
        self.login(participant)
        self.assertEqual(self.client.get(f'/training/documents/{course["document"]}').status_code,403)
        self.assertEqual(self.client.get(f'/training/assets/{asset}').status_code,403)
        self.assertEqual(self.upload_pdf(course['version']).status_code,403)
        self.login()
        self.assertEqual(self.client.post(f'/admin/training/versions/{course["version"]}/document',data={}).status_code,400)

    def test_role_revocation_during_render_prevents_import(self):
        course=self.setup_course(status='draft')
        admin=self.add_account('admin')
        self.login(admin)
        def revoke(contents):
            self.grant('admin','training.manage',False)
            return render_pdf(contents)
        with patch('makerlab_pass.training.render_pdf',side_effect=revoke):
            self.assertEqual(self.upload_pdf(course['version']).status_code,403)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingDocument)))
            self.assertEqual(db.get(TrainingVersion,course['version']).edit_revision,1)

    def test_concurrent_edit_during_render_prevents_stale_replacement(self):
        course=self.pdf_course(publish=False)
        def edit(contents):
            with Session(self.engine) as db:
                db.get(TrainingVersion,course['version']).edit_revision+=1
                db.commit()
            return render_pdf(contents)
        with patch('makerlab_pass.training.render_pdf',side_effect=edit):
            self.assertEqual(self.upload_pdf(course['version']).status_code,409)
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(TrainingDocument)).all()),1)
            self.assertEqual(len(db.scalars(select(TrainingPage)).all()),2)

    def test_session_revocation_during_render_prevents_import(self):
        course=self.setup_course(status='draft')
        admin=self.add_account('admin')
        self.login(admin)
        def revoke(contents):
            with Session(self.engine) as db:
                db.execute(delete(AccountSession).where(AccountSession.account_id==admin))
                db.commit()
            return render_pdf(contents)
        with patch('makerlab_pass.training.render_pdf',side_effect=revoke):
            self.assertEqual(self.upload_pdf(course['version']).status_code,403)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingDocument)))

    def test_failed_audit_restores_previous_pdf_and_all_pages(self):
        course=self.pdf_course(publish=False)
        with Session(self.engine) as db:
            before=db.scalar(select(TrainingDocument)).data
            revision=db.get(TrainingVersion,course['version']).edit_revision
        engine=self.app.extensions['makerlab_engine']
        def fail(_conn,_cursor,statement,_params,_context,_many):
            if statement.startswith('INSERT INTO audit_events'):
                raise OperationalError('synthetic audit failure',{},Exception('synthetic'))
        event.listen(engine,'before_cursor_execute',fail)
        try:
            self.assertEqual(self.upload_pdf(course['version']).status_code,503)
        finally:
            event.remove(engine,'before_cursor_execute',fail)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(TrainingDocument)).data,before)
            self.assertEqual(db.get(TrainingVersion,course['version']).edit_revision,revision)
            self.assertEqual(len(db.scalars(select(TrainingPage)).all()),2)

    def test_renderer_timeout_is_bounded(self):
        with patch('makerlab_pass.pdf_import.subprocess.run',side_effect=subprocess.TimeoutExpired('synthetic',20)):
            with self.assertRaisesRegex(ValueError,'too long'):
                render_pdf((FIXTURES/'training-reading-two-pages.pdf').read_bytes())

    def test_0005_upgrade_keeps_legacy_reading_without_inventing_a_name(self):
        directory=self.directory/'old-pdf-upgrade'
        directory.mkdir()
        engine=make_engine({'data_dir':directory})
        self.addCleanup(engine.dispose)
        cfg=migration_config()
        with engine.begin() as conn:
            cfg.attributes['connection']=conn
            command.upgrade(cfg,'0005')
            conn.exec_driver_sql("INSERT INTO people (id,first_name,last_name,person_group,phone) VALUES (9,'Old','User','employee','')")
            conn.exec_driver_sql("INSERT INTO trainings (id,code,status) VALUES (7,'old','active')")
            conn.exec_driver_sql("INSERT INTO training_versions (id,training_id,language_code,version_number,title,description,contact,status,validity_days,requires_quiz,pass_percent,requires_practice,requires_staff_confirmation,edit_revision) VALUES (8,7,'en',1,'Old title','','Team','published',365,0,100,0,0,1)")
            conn.exec_driver_sql("INSERT INTO training_attempts (id,person_id,training_version_id,started_at,reading_confirmed_at) VALUES (6,9,8,'2026-12-01','2026-12-02')")
            conn.exec_driver_sql("INSERT INTO training_pages (id,training_version_id,position,title,content,is_required,video_url) VALUES (5,8,1,'Old page','Kept',1,'')")
        migrate(engine)
        with engine.connect() as conn:
            row=conn.exec_driver_sql('SELECT reading_confirmed_at,reading_confirmed_name FROM training_attempts').one()
            self.assertEqual(tuple(row),('2026-12-02',None))
            self.assertEqual(conn.exec_driver_sql('SELECT content FROM training_pages').scalar(),'Kept')
            self.assertEqual(conn.exec_driver_sql('SELECT count(*) FROM training_documents').scalar(),0)
            self.assertIsNone(conn.exec_driver_sql('PRAGMA foreign_key_check').first())


if __name__=='__main__':
    unittest.main()

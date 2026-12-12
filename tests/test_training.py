"""Synthetic end-to-end training workflows, permission boundaries and migrations."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import io
import json
import re
import unittest
from pathlib import Path

from alembic import command
from PIL import Image
from sqlalchemy import event, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

import test_accounts as fixtures
from makerlab_pass.database import make_engine, migrate, migration_config
from makerlab_pass.models import AuditEvent, SystemSetting
from makerlab_pass.permissions import POLICY_KEY, default_policy, load_policy
from makerlab_pass.training import BASE_DEFAULTS, DEFAULTS_KEY, today
from makerlab_pass.training_models import (Training, TrainingVersion, TrainingPage, TrainingAsset,
    QuizQuestion, QuizOption, TrainingAssignment, TrainingAttempt, PageProgress, QuizSubmission, TrainingRecord)


class TrainingTest(unittest.TestCase):
    setUp = fixtures.AccountsTest.setUp
    add_account = fixtures.AccountsTest.add_account
    login = fixtures.AccountsTest.login

    def post(self, url, data=None, client=None):
        response = fixtures.AccountsTest.post(self, url, data, client)
        # Werkzeug spools large multipart test request bodies to a temporary file.
        # The response's shallow request does not own/close that input stream.
        response.request.environ['wsgi.input'].close()
        return response

    def setup_course(self, quiz=True, practice=True, staff=True, language="en", code="synthetic", status="published"):
        with Session(self.engine) as db:
            module = db.scalar(select(Training).where(Training.code == code))
            if not module:
                module = Training(code=code)
                db.add(module)
                db.flush()
            version = TrainingVersion(training_id=module.id, language_code=language, version_number=1,
                title="Synthetic training", description="Test content only", contact="Synthetic team",
                status=status, validity_days=30, requires_quiz=quiz, requires_practice=practice,
                requires_staff_confirmation=staff, pass_percent=100)
            db.add(version)
            db.flush()
            page = TrainingPage(training_version_id=version.id, position=1, title="Required page",
                                content="Read this synthetic page.", is_required=True)
            db.add(page)
            question = QuizQuestion(training_version_id=version.id, position=1, question_text="Synthetic question?")
            db.add(question)
            db.flush()
            right = QuizOption(question_id=question.id, position=1, answer_text="Synthetic right", is_correct=True)
            wrong = QuizOption(question_id=question.id, position=2, answer_text="Synthetic wrong", is_correct=False)
            db.add_all([right, wrong])
            db.commit()
            return dict(module=module.id, version=version.id, page=page.id, question=question.id,
                        right=right.id, wrong=wrong.id)

    def module_archive(self, course, reason='Module retired', **overrides):
        module_id = course['module'] if isinstance(course, dict) else course
        page = self.client.get(f'/admin/training/{module_id}/lifecycle').text
        data = {key: re.search(r'name="' + key + r'" value="([^"]+)"', page).group(1)
                for key in ('module_revision', 'version_snapshot')}
        data.update(archive_reason=reason, confirm_all_versions='yes')
        data.update(overrides)
        return self.post(f'/admin/training/{module_id}/archive', data)

    def start(self, course, participant=None, client=None):
        participant = participant or self.add_account()
        client = client or self.client
        self.login(participant, client)
        response = self.post(f"/training/versions/{course['version']}/start", client=client)
        self.assertEqual(response.status_code, 302)
        return participant, int(response.location.rsplit("/", 1)[-1])

    def read(self, course, attempt, client=None):
        self.assertEqual(self.post(f"/training/attempts/{attempt}/pages/{course['page']}", {"read": "yes"}, client).status_code, 302)
        self.assertEqual(self.post(f"/training/attempts/{attempt}", {"action": "reading", "confirm": "yes", "reading_name": "Synthetic User"}, client).status_code, 302)

    def upload_pdf(self, version_id, contents=None, filename="instruction.pdf"):
        if contents is None:
            contents = (Path(__file__).parent / 'fixtures/training-reading-two-pages.pdf').read_bytes()
        with Session(self.engine) as db:
            revision = db.get(TrainingVersion, version_id).edit_revision
        return self.post(f"/admin/training/versions/{version_id}/document", {
            "revision": str(revision), "file": (io.BytesIO(contents), filename)})

    def quiz(self, course, attempt, right=True, client=None):
        return self.post(f"/training/attempts/{attempt}/quiz",
                         {f"question_{course['question']}": str(course['right'] if right else course['wrong'])}, client)

    def editor_post(self, version_id, action, **data):
        with Session(self.engine) as db:
            revision = db.get(TrainingVersion, version_id).edit_revision
        return self.post(f"/admin/training/versions/{version_id}", {"revision": str(revision), "action": action, **data})

    def grant(self, role, key, value):
        with Session(self.engine) as db:
            revision, policy = load_policy(db)
            policy[role][key] = value
            row = db.scalar(select(SystemSetting).where(SystemSetting.key == POLICY_KEY))
            if row is None:
                row = SystemSetting(key=POLICY_KEY)
                db.add(row)
            row.value_json = json.dumps({"revision": revision + 1, "roles": policy})
            db.commit()

    def test_self_start_read_quiz_practice_staff_completion_and_repeat(self):
        course = self.setup_course()
        participant, attempt = self.start(course)
        self.assertIn("Synthetic training", self.client.get("/training").text)
        self.assertEqual(self.post(f"/training/attempts/{attempt}", {"action": "reading", "confirm": "yes"}).status_code, 409)
        self.assertEqual(self.client.get(f"/training/attempts/{attempt}/quiz").status_code, 409)
        self.read(course, attempt)
        quiz_page = self.client.get(f"/training/attempts/{attempt}/quiz")
        self.assertEqual(quiz_page.status_code, 200)
        self.assertNotIn("is_correct", quiz_page.text)
        self.assertNotIn("(correct)", quiz_page.text)
        self.assertEqual(self.quiz(course, attempt, right=False).status_code, 302)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(TrainingAttempt, attempt).quiz_passed_at)
        self.assertEqual(self.quiz(course, attempt).status_code, 302)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingRecord)))
        self.login()
        team_url = f"/admin/accounts/{participant}/training"
        self.assertEqual(self.post(team_url, {"action": "confirm", "attempt_id": str(attempt)}).status_code, 409)
        self.assertEqual(self.post(team_url, {"action": "practice", "attempt_id": str(attempt)}).status_code, 302)
        self.assertEqual(self.post(team_url, {"action": "confirm", "attempt_id": str(attempt)}).status_code, 302)
        self.assertEqual(self.post(team_url, {"action": "confirm", "attempt_id": str(attempt)}).status_code, 409)
        with Session(self.engine) as db:
            record = db.scalar(select(TrainingRecord))
            self.assertEqual(record.attempt_id, attempt)
            self.assertEqual(record.expires_on, today() + timedelta(days=30))
            self.assertEqual(record.confirmed_by_account_id, self.admin_id)
            self.assertEqual(len(db.scalars(select(QuizSubmission)).all()), 2)
            events = set(db.scalars(select(AuditEvent.action)))
            self.assertTrue({"training.reading_confirmed", "training.quiz_failed", "training.quiz_passed",
                             "training.practice_confirmed", "training.staff_confirmed", "training.completed"} <= events)
        _, second = self.start(course, participant)
        self.assertNotEqual(second, attempt)

    def test_reading_only_completes_once_and_resume_keeps_progress(self):
        course = self.setup_course(quiz=False, practice=False, staff=False)
        participant, attempt = self.start(course)
        _, same = self.start(course, participant)
        self.assertEqual(same, attempt)
        self.read(course, attempt)
        self.assertEqual(self.post(f"/training/attempts/{attempt}", {"action": "reading", "confirm": "yes"}).status_code, 409)
        self.assertIn("Valid record", self.client.get(f"/training/attempts/{attempt}").text)
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(TrainingRecord)).all()), 1)

    def test_ownership_foreign_page_and_foreign_answers_cannot_be_forged(self):
        first = self.setup_course()
        second = self.setup_course(code="other")
        participant, attempt = self.start(first)
        self.assertEqual(self.client.get(f"/training/attempts/{attempt}/pages/{second['page']}").status_code, 404)
        self.read(first, attempt)
        self.assertEqual(self.post(f"/training/attempts/{attempt}/quiz",
                                  {f"question_{first['question']}": str(second['right'])}).status_code, 400)
        self.login(self.add_account())
        for path in (f"/training/attempts/{attempt}", f"/training/attempts/{attempt}/pages/{first['page']}",
                     f"/training/attempts/{attempt}/quiz"):
            self.assertEqual(self.client.get(path).status_code, 403)
        self.assertEqual(self.post(f"/training/attempts/{attempt}", {"action": "reading", "confirm": "yes"}).status_code, 403)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingRecord)))

    def test_authoring_defaults_publish_immutable_clone_and_languages(self):
        self.login()
        values = {"validity_days": "90", "pass_percent": "75", "requires_quiz": "yes", "revision": "0"}
        self.assertEqual(self.post("/admin/settings/training", values).status_code, 302)
        self.assertEqual(self.post("/admin/training", {"code": "pilot", "title": "Pilot", "language_code": "en"}).status_code, 302)
        with Session(self.engine) as db:
            version = db.scalar(select(TrainingVersion))
            identifier, module = version.id, version.training_id
            self.assertEqual((version.validity_days, version.pass_percent, version.requires_practice), (90, 75, False))
        self.assertEqual(self.client.get(f"/admin/training/versions/{identifier}").status_code, 200)
        self.assertEqual(self.editor_post(identifier, "publish", reviewed="yes").status_code, 400)
        self.assertEqual(self.editor_post(identifier, "settings", title="Pilot", description="Example", contact="Team",
            validity_days="45", pass_percent="50").status_code, 302)
        self.assertEqual(self.upload_pdf(identifier).status_code, 302)
        self.assertEqual(self.editor_post(identifier, "publish", reviewed="yes").status_code, 302)
        self.assertEqual(self.editor_post(identifier, "settings", title="Changed").status_code, 409)
        self.assertEqual(self.post(f"/admin/training/{module}/version", {"language_code": "de", "source_version_id": str(identifier)}).status_code, 302)
        with Session(self.engine) as db:
            copied = db.scalar(select(TrainingVersion).where(TrainingVersion.language_code == "de"))
            self.assertEqual((copied.validity_days, copied.version_number, copied.status), (45, 1, "draft"))
            copy_page = db.scalar(select(TrainingPage).where(TrainingPage.training_version_id == copied.id))
            self.assertIn("<script>do_not_run()</script>", copy_page.content)
        self.assertEqual(self.post("/admin/settings/training", {"revision": "1", "validity_days": "180", "pass_percent": "100"}).status_code, 302)
        with Session(self.engine) as db:
            self.assertEqual(db.get(TrainingVersion, identifier).validity_days, 45)
        participant, attempt = self.start(dict(version=identifier))
        with Session(self.engine) as db:
            page = db.scalar(select(TrainingPage).where(TrainingPage.training_version_id == identifier))
            page_id = page.id
        page = self.client.get(f"/training/attempts/{attempt}/pages/{page_id}")
        self.assertIn("&lt;script&gt;", page.text)
        self.assertNotIn("<script>do_not_run()", page.text)
        self.assertNotIn("Start / resume · de", self.client.get("/training").text)

    def test_staff_grant_revoke_and_no_self_confirmation(self):
        course = self.setup_course(quiz=False, staff=False)
        participant, attempt = self.start(course)
        self.read(course, attempt)
        staff = self.add_account("staff")
        self.login(staff)
        path = f"/admin/accounts/{participant}/training"
        self.assertEqual(self.client.get(path).status_code, 200)
        self.grant("staff", "training.confirm_practice", True)
        self.assertEqual(self.client.get(path).status_code, 200)
        self.grant("staff", "training.confirm_practice", False)
        self.assertEqual(self.post(path, {"action": "practice", "attempt_id": str(attempt)}).status_code, 403)
        self.grant("staff", "training.confirm_practice", True)
        self.assertEqual(self.post(path, {"action": "practice", "attempt_id": str(attempt)}).status_code, 302)
        self.grant("staff", "accounts.read_team", True)
        _, own = self.start(course, staff)
        self.read(course, own)
        self.assertEqual(self.post(f"/admin/accounts/{staff}/training", {"action": "practice", "attempt_id": str(own)}).status_code, 403)
        self.assertEqual(self.client.get(f"/admin/accounts/{self.admin_id}/training").status_code, 403)

    def test_pause_archival_and_account_status_stop_progress(self):
        course = self.setup_course()
        participant, attempt = self.start(course)
        self.login()
        path = f"/admin/accounts/{participant}/training"
        self.assertEqual(self.post(path, {"action": "pause", "training_id": str(course['module'])}).status_code, 302)
        self.login(participant)
        self.assertEqual(self.post(f"/training/versions/{course['version']}/start").status_code, 403)
        self.assertEqual(self.post(f"/training/attempts/{attempt}/pages/{course['page']}", {"read": "yes"}).status_code, 409)
        self.login()
        self.assertEqual(self.post(path, {"action": "assign", "training_id": str(course['module'])}).status_code, 302)
        self.assertEqual(self.editor_post(course['version'], "archive", archive_reason="Instruction content revised").status_code, 302)
        self.login(participant)
        self.assertEqual(self.post(f"/training/versions/{course['version']}/start").status_code, 409)
        self.assertIn("archived", self.client.get(f"/training/attempts/{attempt}").text)
        self.login(self.add_account(status="pending"))
        self.assertEqual(self.client.get("/training").status_code, 302)

    def test_defaults_permission_stale_revision_and_new_saved_permissions_fail_closed(self):
        hiwi = self.add_account("hiwi")
        self.login(hiwi)
        self.assertEqual(self.client.get("/admin/settings/training").status_code, 403)
        self.grant("hiwi", "training.defaults", True)
        self.assertEqual(self.client.get("/admin/settings").location, "/admin/settings/training")
        self.assertEqual(self.post("/admin/settings/training", {"revision": "0", "validity_days": "42", "pass_percent": "80"}).status_code, 302)
        self.assertEqual(self.post("/admin/settings/training", {"revision": "0", "validity_days": "90", "pass_percent": "80"}).status_code, 409)
        self.assertEqual(self.post("/admin/settings/training", {"revision": "1", "validity_days": "0", "pass_percent": "80"}).status_code, 400)
        with Session(self.engine) as db:
            row = db.scalar(select(SystemSetting).where(SystemSetting.key == POLICY_KEY))
            saved = json.loads(row.value_json)
            saved['roles']['staff'].pop('training.confirm_staff')
            row.value_json = json.dumps(saved)
            db.commit()
        self.login(self.add_account('staff'))
        page = self.client.get('/admin/settings/permissions')
        self.assertEqual(page.status_code, 403)
        with Session(self.engine) as db:
            self.assertFalse(load_policy(db)[1]['staff']['training.confirm_staff'])

    def test_in_person_record_replay_revocation_expiry_and_delete_history_guard(self):
        course = self.setup_course()
        participant = self.add_account()
        self.login()
        path = f"/admin/accounts/{participant}/training"
        data = dict(action="in_person", version_id=str(course['version']),
                    completed_on=(today() - timedelta(days=60)).isoformat(), confirm="yes", confirmation_key="a"*32)
        self.assertEqual(self.post(path, data).status_code, 302)
        self.assertEqual(self.post(path, data).status_code, 409)
        self.assertIn("Expired", self.client.get(path).text)
        with Session(self.engine) as db:
            record = db.scalar(select(TrainingRecord))
            identifier = record.id
        self.assertEqual(self.post(path, {"action": "revoke", "record_id": str(identifier), "reason": "Synthetic revocation"}).status_code, 302)
        self.assertIn("Revoked", self.client.get(path).text)
        self.assertEqual(self.post(f"/admin/accounts/{participant}", {"action": "delete", "confirm": "DELETE"}).status_code, 409)

    def test_draft_uploads_are_private_validated_immutable_and_copied(self):
        course = self.setup_course(status="draft")
        participant = self.add_account()
        self.login()
        data = io.BytesIO()
        Image.new("RGB", (12, 12), "yellow").save(data, format="PNG")
        original = data.getvalue()
        upload = f"/admin/training/versions/{course['version']}/assets"
        self.assertEqual(self.post(upload, {"revision": "1", "page_id": str(course['page']), "alt_text": "Synthetic image",
            "file": (io.BytesIO(original), "example.png")}).status_code, 302)
        with Session(self.engine) as db:
            asset = db.scalar(select(TrainingAsset))
            identifier = asset.id
            self.assertEqual(asset.data, original)
        self.login(participant)
        self.assertEqual(self.client.get(f"/training/assets/{identifier}").status_code, 403)
        self.login()
        self.assertEqual(self.post(upload, {"revision": "2", "page_id": str(course['page']),
            "file": (io.BytesIO(b'<svg onload="x()"/>'), "evil.png")}).status_code, 302)
        self.assertEqual(self.post(upload, {"revision": "2", "page_id": str(course['page']),
            "file": (io.BytesIO(b'%PDF-1.4\nsynthetic\n%%EOF'), "example.pdf")}).status_code, 302)
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(TrainingAsset)).all()), 2)
        # Simulate an existing 0.3.0 publication: legacy files stay usable and immutable.
        with Session(self.engine) as db:
            db.get(TrainingVersion, course['version']).status = 'published'
            db.commit()
        self.assertEqual(self.post(upload, {"revision": "4", "page_id": str(course['page']), "file": (io.BytesIO(original), "example.png")}).status_code, 409)
        self.login(participant)
        response = self.client.get(f"/training/assets/{identifier}")
        self.assertEqual((response.status_code, response.mimetype, response.data), (200, "image/png", original))
        self.login()
        self.assertEqual(self.post(f"/admin/training/{course['module']}/version", {"language_code": "de", "source_version_id": str(course['version'])}).status_code, 302)
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(TrainingAsset)).all()), 4)

    def test_audit_failure_rolls_back_completion(self):
        course = self.setup_course(quiz=False, practice=False, staff=False)
        _, attempt = self.start(course)
        self.post(f"/training/attempts/{attempt}/pages/{course['page']}", {"read": "yes"})
        engine = self.app.extensions['makerlab_engine']
        def fail(_conn, _cursor, statement, _params, _context, _many):
            if statement.startswith('INSERT INTO audit_events'):
                raise OperationalError('synthetic audit failure', {}, Exception('synthetic'))
        event.listen(engine, 'before_cursor_execute', fail)
        try:
            self.assertEqual(self.post(f"/training/attempts/{attempt}", {"action": "reading", "confirm": "yes", "reading_name": "Synthetic User"}).status_code, 503)
        finally:
            event.remove(engine, 'before_cursor_execute', fail)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(TrainingAttempt, attempt).reading_confirmed_at)
            self.assertIsNone(db.scalar(select(TrainingRecord)))

    def test_audit_failure_rolls_back_file_and_default_changes(self):
        course = self.setup_course(status="draft")
        self.login()
        engine = self.app.extensions['makerlab_engine']
        def fail(_conn, _cursor, statement, _params, _context, _many):
            if statement.startswith('INSERT INTO audit_events'):
                raise OperationalError('synthetic audit failure', {}, Exception('synthetic'))
        event.listen(engine, 'before_cursor_execute', fail)
        try:
            self.assertEqual(self.post("/admin/settings/training", {'revision':'0', 'validity_days':'90', 'pass_percent':'80'}).status_code, 503)
            self.assertEqual(self.post(f"/admin/training/versions/{course['version']}/assets", {'revision':'1',
                'page_id':str(course['page']), 'file':(io.BytesIO(b'%PDF-1.4\nsynthetic\n%%EOF'),'test.pdf')}).status_code, 503)
        finally:
            event.remove(engine, 'before_cursor_execute', fail)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(SystemSetting).where(SystemSetting.key==DEFAULTS_KEY)))
            self.assertIsNone(db.scalar(select(TrainingAsset)))
            self.assertEqual(db.get(TrainingVersion,course['version']).edit_revision,1)

    def test_new_publication_preserves_started_version_and_archived_records(self):
        first = self.setup_course(quiz=False,practice=False,staff=False)
        participant, old_attempt = self.start(first)
        self.login()
        self.assertEqual(self.post(f"/admin/training/{first['module']}/version", {'language_code':'en','source_version_id':str(first['version'])}).status_code,302)
        with Session(self.engine) as db:
            next_version=db.scalar(select(TrainingVersion).where(TrainingVersion.version_number==2))
            next_id=next_version.id
        self.assertEqual(self.editor_post(next_id,'settings',title='Updated synthetic course',description='New content',contact='Team',validity_days='60',pass_percent='100').status_code,302)
        self.assertEqual(self.upload_pdf(next_id).status_code,302)
        self.assertEqual(self.editor_post(next_id,'publish',reviewed='yes').status_code,302)
        self.login(participant)
        catalog=self.client.get('/training')
        self.assertIn(f'/training/versions/{next_id}/start',catalog.text)
        self.assertNotIn(f'/training/versions/{first["version"]}/start',catalog.text)
        self.read(first,old_attempt)
        self.assertIn('Synthetic training',self.client.get(f'/training/attempts/{old_attempt}').text)
        self.login()
        self.assertEqual(self.module_archive(first).status_code,302)
        self.login(participant)
        self.assertIn('Valid record',self.client.get(f'/training/attempts/{old_attempt}').text)
        self.assertEqual(self.post(f'/training/versions/{next_id}/start').status_code,409)
        with Session(self.engine) as db:
            record=db.scalar(select(TrainingRecord))
            self.assertEqual(record.training_version_id,first['version'])
            self.assertEqual(record.expires_on-record.completed_on,timedelta(days=30))

    def test_concurrent_start_and_final_confirmation_do_not_duplicate_history(self):
        course = self.setup_course(quiz=False, practice=False, staff=False)
        participant = self.add_account()
        clients = [self.app.test_client(), self.app.test_client()]
        for client in clients:
            self.login(participant, client)
        def start(client):
            return self.post(f"/training/versions/{course['version']}/start", client=client)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(start, clients))
        self.assertEqual([r.status_code for r in results], [302, 302])
        self.assertEqual(results[0].location, results[1].location)
        attempt = int(results[0].location.rsplit('/',1)[-1])
        self.post(f"/training/attempts/{attempt}/pages/{course['page']}", {"read": "yes"}, clients[0])
        def confirm(client):
            return self.post(f"/training/attempts/{attempt}", {"action": "reading", "confirm": "yes", "reading_name": "Synthetic User"}, client)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(confirm, clients))
        self.assertEqual(sorted(r.status_code for r in results), [302, 409])
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(TrainingRecord)).all()), 1)

    def test_stale_draft_and_publish_validation_do_not_mutate(self):
        course = self.setup_course(status="draft")
        self.login()
        self.assertEqual(self.editor_post(course['version'], "question", question_id="0", position="2", question_text="Extra?",
            answer_1="One", answer_2="Two", correct="1").status_code, 302)
        self.assertEqual(self.post(f"/admin/training/versions/{course['version']}", {"revision": "1", "action": "archive"}).status_code, 409)
        self.assertEqual(self.editor_post(course['version'], "publish").status_code, 400)
        with Session(self.engine) as db:
            self.assertEqual(db.get(TrainingVersion, course['version']).status, "draft")

    def test_csrf_asset_size_and_other_role_authoring_are_rejected(self):
        course = self.setup_course(status="draft")
        self.login()
        self.assertEqual(self.client.post("/admin/settings/training", data={"revision": "0"}).status_code, 400)
        self.assertEqual(self.post(f"/admin/training/versions/{course['version']}/assets", {"revision": "1",
            "page_id": str(course['page']), "file": (io.BytesIO(b'x'*(8*1024*1024+1)), "large.pdf")}).status_code, 302)
        self.login(self.add_account("staff"))
        self.assertEqual(self.client.get("/admin/training").status_code, 403)
        self.assertEqual(self.post(f"/admin/training/versions/{course['version']}", {"revision": "1", "action": "publish"}).status_code, 403)

    def test_0004_upgrade_preserves_existing_accounts_policy_and_audit(self):
        directory = self.directory/'old'
        directory.mkdir()
        engine = make_engine({'data_dir':directory})
        self.addCleanup(engine.dispose)
        cfg = migration_config()
        with engine.begin() as conn:
            cfg.attributes['connection'] = conn
            command.upgrade(cfg,'0004')
            conn.execute(text("INSERT INTO people (id,first_name,last_name,person_group,phone) VALUES (9,'Old','User','employee','')"))
            conn.execute(text("INSERT INTO user_accounts (id,person_id,email_normalized,password_hash,role,status,must_change_password) VALUES (9,9,'old@example.edu','hash','hiwi','active',0)"))
            conn.execute(text("INSERT INTO system_settings (key,value_json) VALUES ('role_permissions',:value)"), {'value':json.dumps({'revision':8,'roles':default_policy()})})
        with engine.connect() as conn:
            before = conn.exec_driver_sql('SELECT * FROM user_accounts').all()
            policy = conn.exec_driver_sql("SELECT value_json FROM system_settings WHERE key='role_permissions'").scalar()
        migrate(engine)
        migrate(engine)
        with engine.connect() as conn:
            self.assertEqual(conn.exec_driver_sql('SELECT id,person_id,email_normalized,password_hash,role,status,email_verified_at,admin_provisioned_at,must_change_password FROM user_accounts').all(),before)
            self.assertEqual(conn.exec_driver_sql('SELECT ui_language FROM user_accounts').scalar(), 'en')
            self.assertEqual(conn.exec_driver_sql("SELECT value_json FROM system_settings WHERE key='role_permissions'").scalar(),policy)
            self.assertEqual(conn.exec_driver_sql("SELECT count(*) FROM training_records").scalar(),0)
            self.assertIsNone(conn.exec_driver_sql('PRAGMA foreign_key_check').first())


if __name__ == '__main__':
    unittest.main()

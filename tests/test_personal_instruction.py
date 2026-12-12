"""Synthetic two-party instruction, immutable sources, scope and concurrent forms."""
from concurrent.futures import ThreadPoolExecutor
import io
import json
import unittest
from unittest.mock import patch

from sqlalchemy import event, select, text
from sqlalchemy.orm import Session

from makerlab_pass.checklists import parse_checklist, checklist_ids
from makerlab_pass.models import AuditEvent, UserAccount, Person
from makerlab_pass.certificate_models import Certificate
from makerlab_pass.training import today
from makerlab_pass.database import make_engine, migration_config, migrate, check_database
from alembic import command
from makerlab_pass.training_models import (Training, TrainingVersion, TrainingAttempt,
    TrainingAssignment, TrainingChecklist, TrainingPractice, TrainingRecord)
import test_training as base

SOURCE = '# Safety\n- Explain emergency stop\n- Discuss materials\n\n# Operation\n- Complete a supervised test\n'


class PersonalInstructionTest(unittest.TestCase):
    setUp = base.TrainingTest.setUp
    add_account = base.TrainingTest.add_account
    login = base.TrainingTest.login
    post = base.TrainingTest.post
    setup_course = base.TrainingTest.setup_course
    start = base.TrainingTest.start
    read = base.TrainingTest.read
    grant = base.TrainingTest.grant
    upload_pdf = base.TrainingTest.upload_pdf
    editor_post = base.TrainingTest.editor_post

    def course(self, **kwargs):
        course = self.setup_course(quiz=False, staff=False, **kwargs)
        with Session(self.engine) as db:
            db.get(TrainingVersion, course['version']).practice_workflow = True
            db.add(TrainingChecklist(training_version_id=course['version'], filename='test.md', source=SOURCE,
                                     sha256='synthetic-source-digest', uploaded_by_account_id=self.admin_id))
            db.commit()
        return course

    def ready(self):
        course = self.course()
        participant, attempt = self.start(course)
        self.read(course, attempt)
        self.login()
        return course, participant, attempt

    def protocol_post(self, attempt, action='save', selected=None, **extra):
        with Session(self.engine) as db:
            protocol = db.scalar(select(TrainingPractice).where(TrainingPractice.attempt_id == attempt)
                                 .order_by(TrainingPractice.round_number.desc()))
            data = dict(protocol_id=str(protocol.id if protocol else 0),
                        protocol_revision=str(protocol.edit_revision if protocol else 0))
        data.update(action=action, checked=selected if selected is not None else ['1', '2', '3'], notes='Synthetic notes')
        if action == 'confirm':
            data['confirmed'] = 'yes'
        data.update(extra)
        return self.post(f'/admin/training/attempts/{attempt}/personal', data)

    def participant_post(self, attempt, **extra):
        with Session(self.engine) as db:
            protocol = db.scalar(select(TrainingPractice).where(TrainingPractice.attempt_id == attempt)
                                 .order_by(TrainingPractice.round_number.desc()))
            data = dict(protocol_id=str(protocol.id), protocol_revision=str(protocol.edit_revision),
                        participant_name='Synthetic User', confirmed='yes')
        data.update(extra)
        return self.post(f'/training/attempts/{attempt}/personal/confirm', data)

    def test_strict_markdown_and_limits(self):
        parsed = parse_checklist(SOURCE)
        self.assertEqual(checklist_ids(parsed), {'1', '2', '3'})
        self.assertEqual(parsed[1]['title'], 'Operation')
        for invalid in ['', '- Before a heading', '# Empty', '# A\n# B\n- Item',
                        '## Category\n- Item', '# A\nParagraph', '# A\n- [x] Already checked',
                        '# A\n- [ ] Task list', '# A\n\t- Nested', '# A\n- Bad\x00',
                        '# A\n' + '- Item\n' * 201, '# A\n- ' + 'x' * 501,
                        '# A\n- ' + 'x' * 65536]:
            with self.subTest(invalid=invalid[:45]), self.assertRaises(ValueError):
                parse_checklist(invalid)

    def test_full_workflow_requires_both_parties_and_preserves_online_confirmation(self):
        course, participant, attempt = self.ready()
        page = self.client.get('/portal').text
        self.assertIn(f'/admin/training/attempts/{attempt}/personal', page)
        self.assertEqual(self.protocol_post(attempt, selected=['1']).status_code, 302)
        self.assertIn('Personal instruction in progress', self.client.get('/portal').text)
        self.assertEqual(self.protocol_post(attempt, 'confirm', ['1']).status_code, 400)
        self.assertEqual(self.protocol_post(attempt, 'confirm').status_code, 302)
        self.assertIn('Waiting for participant confirmation', self.client.get('/portal').text)
        with Session(self.engine) as db:
            online_at = db.get(TrainingAttempt, attempt).reading_confirmed_at
            self.assertIsNone(db.get(TrainingAttempt, attempt).practice_confirmed_at)
            self.assertIsNone(db.scalar(select(TrainingRecord)))
        self.login(participant)
        page = self.client.get(f'/training/attempts/{attempt}').text
        self.assertIn('Explain emergency stop', page)
        self.assertIn('Synthetic notes', page)
        self.assertIn('name="participant_name"', page)
        self.assertEqual(self.participant_post(attempt, participant_name='Someone Else').status_code, 302)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingRecord)))
        self.assertEqual(self.participant_post(attempt, participant_name='  Synthetic   User  ').status_code, 302)
        with Session(self.engine) as db:
            record = db.scalar(select(TrainingRecord))
            self.assertEqual(record.attempt_id, attempt)
            self.assertEqual(record.confirmed_by_account_id, self.admin_id)
            self.assertEqual(db.get(TrainingAttempt, attempt).reading_confirmed_at, online_at)
            protocol = db.scalar(select(TrainingPractice))
            self.assertEqual(protocol.participant_confirmed_name, 'Synthetic User')
            self.assertEqual(protocol.checklist_source, SOURCE)
        self.assertEqual(self.participant_post(attempt).status_code, 409)

    def test_get_is_read_only_and_finalize_requires_all_items_and_security_confirmation(self):
        _, _, attempt = self.ready()
        self.assertEqual(self.client.get(f'/admin/training/attempts/{attempt}/personal').status_code, 200)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingPractice)))
        self.assertEqual(self.protocol_post(attempt, 'confirm', confirmed='').status_code, 400)
        self.assertEqual(self.protocol_post(attempt, selected=['1', '99']).status_code, 400)
        self.assertEqual(self.protocol_post(attempt, selected=['1', '1']).status_code, 400)
        self.assertEqual(self.protocol_post(attempt, notes='a' * 4001).status_code, 400)
        self.assertEqual(self.protocol_post(attempt, action='unknown').status_code, 400)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingPractice)))

    def test_old_buttons_and_direct_record_cannot_bypass_protocol(self):
        course, participant, attempt = self.ready()
        team_url = f'/admin/accounts/{participant}/training'
        page = self.client.get(team_url).text
        self.assertIn('Conduct personal instruction', page)
        self.assertNotIn('name="action" value="practice"', page)
        self.assertEqual(self.post(team_url, dict(action='practice', attempt_id=str(attempt))).status_code, 409)
        self.assertEqual(self.post(team_url, dict(action='in_person', version_id=str(course['version']))).status_code, 409)

    def test_new_workflow_versions_remain_assignable_without_direct_record_bypass(self):
        course = self.course()
        participant = self.add_account()
        self.login()
        path = f'/admin/accounts/{participant}/training'
        page = self.client.get(path).text
        self.assertIn('Assign / enable module', page)
        self.assertIn('name="training_id"', page)
        self.assertNotIn('name="action" value="in_person"', page)
        self.assertEqual(self.post(path, dict(action='assign', training_id=str(course['module']))).status_code, 302)
        with Session(self.engine) as db:
            assignment = db.scalar(select(TrainingAssignment))
            self.assertTrue(assignment.is_active)

    def test_permissions_account_scope_self_confirmation_and_forged_participant(self):
        _, participant, attempt = self.ready()
        staff = self.add_account('staff')
        self.login(staff)
        self.assertEqual(self.protocol_post(attempt).status_code, 302)
        self.grant('staff', 'training.confirm_practice', False)
        self.assertEqual(self.protocol_post(attempt).status_code, 403)
        self.assertNotIn('data-personal-tasks', self.client.get('/portal').text)
        self.login(participant)
        self.assertEqual(self.protocol_post(attempt).status_code, 403)
        self.assertEqual(self.participant_post(attempt).status_code, 409)
        self.login()
        self.assertEqual(self.protocol_post(attempt, 'confirm').status_code, 302)
        self.assertEqual(self.participant_post(attempt).status_code, 403)
        # A normal staff member cannot see protected system-admin trainees.
        with Session(self.engine) as db:
            db.get(UserAccount, participant).role = 'system_admin'
            db.commit()
        self.grant('staff', 'training.confirm_practice', True)
        self.login(staff)
        self.assertEqual(self.client.get(f'/admin/training/attempts/{attempt}/personal').status_code, 403)
        self.assertNotIn(f'/admin/training/attempts/{attempt}/personal', self.client.get('/portal').text)
        self.login(participant)
        # A system admin can now open their own protocol for the explicit self-test.
        self.assertEqual(self.client.get(f'/admin/training/attempts/{attempt}/personal').status_code, 200)

    def test_stale_forms_and_correction_preserve_previous_protocol(self):
        _, participant, attempt = self.ready()
        self.assertEqual(self.protocol_post(attempt).status_code, 302)
        with Session(self.engine) as db:
            original = db.scalar(select(TrainingPractice))
            old_id, old_revision = str(original.id), str(original.edit_revision)
        self.assertEqual(self.protocol_post(attempt, 'confirm').status_code, 302)
        self.assertEqual(self.protocol_post(attempt, protocol_revision=old_revision).status_code, 409)
        with Session(self.engine) as db:
            previous = db.scalar(select(TrainingPractice))
            old_revision = str(previous.edit_revision)
        self.assertEqual(self.protocol_post(attempt, 'correct', reason='Clarify demonstration').status_code, 302)
        with Session(self.engine) as db:
            protocols = db.scalars(select(TrainingPractice).order_by(TrainingPractice.id)).all()
            self.assertEqual(len(protocols), 2)
            self.assertIsNotNone(protocols[0].staff_confirmed_at)
            self.assertIsNone(protocols[1].staff_confirmed_at)
            self.assertEqual(protocols[1].round_number, 2)
        self.login(participant)
        self.assertEqual(self.participant_post(attempt, protocol_id=old_id, protocol_revision=old_revision).status_code, 409)
        self.login()
        self.assertEqual(self.protocol_post(attempt, 'confirm').status_code, 302)
        self.login(participant)
        self.assertEqual(self.participant_post(attempt).status_code, 302)
        self.login()
        self.assertEqual(self.protocol_post(attempt, 'correct', reason='Too late').status_code, 409)

    def test_archived_paused_and_incomplete_online_cannot_be_confirmed(self):
        course, participant, attempt = self.ready()
        with Session(self.engine) as db:
            db.get(TrainingAttempt, attempt).reading_confirmed_at = None
            db.commit()
        self.assertEqual(self.protocol_post(attempt).status_code, 409)
        self.login(participant)
        self.read(course, attempt)
        self.login()
        self.protocol_post(attempt, 'confirm')
        with Session(self.engine) as db:
            db.scalar(select(TrainingAssignment)).is_active = False
            db.commit()
        self.login(participant)
        self.assertEqual(self.participant_post(attempt).status_code, 409)
        with Session(self.engine) as db:
            db.scalar(select(TrainingAssignment)).is_active = True
            db.get(TrainingVersion, course['version']).status = 'archived'
            db.commit()
        self.assertEqual(self.participant_post(attempt).status_code, 409)
        self.login()
        page = self.client.get('/portal').text
        self.assertIn('data-personal-tasks', page)
        self.assertIn('data-instruction-count="0"', page)
        self.assertNotIn(f'/admin/training/attempts/{attempt}/personal', page)

    def test_upload_validation_draft_revision_preview_and_publication_gate(self):
        course = self.setup_course(quiz=False, staff=False, status='draft')
        self.login()
        self.upload_pdf(course['version'])
        with Session(self.engine) as db:
            db.get(TrainingVersion, course['version']).practice_workflow = True
            db.commit()
        self.assertEqual(self.editor_post(course['version'], 'publish', reviewed='yes').status_code, 400)
        url = f"/admin/training/versions/{course['version']}/checklist"
        def upload(data=SOURCE.encode(), filename='checklist.md', revision=None):
            with Session(self.engine) as db:
                rev = db.get(TrainingVersion, course['version']).edit_revision
            return self.post(url, dict(revision=str(revision if revision is not None else rev),
                                       file=(io.BytesIO(data), filename)))
        for data, name in [(b'# A\n- Test', 'wrong.pdf'), (b'\xff', 'bad.md'), (b'# Empty', 'empty.md'),
                           (b'# A\n- ' + b'x' * 65536, 'large.md')]:
            self.assertEqual(upload(data, name).status_code, 400)
        self.assertEqual(upload(revision=1).status_code, 409)
        self.assertEqual(upload().status_code, 302)
        preview = self.client.get(f"/admin/training/versions/{course['version']}").text
        self.assertIn('Generated checklist preview', preview)
        self.assertIn('Explain emergency stop', preview)
        self.assertEqual(self.client.get(url).data.decode(), SOURCE)
        self.assertEqual(self.editor_post(course['version'], 'publish', reviewed='yes').status_code, 302)
        self.assertEqual(upload().status_code, 409)
        self.assertEqual(self.post(f"/admin/training/{course['module']}/version", dict(
            source_version_id=str(course['version']), language_code='en')).status_code, 302)
        with Session(self.engine) as db:
            versions = db.scalars(select(TrainingVersion).order_by(TrainingVersion.id)).all()
            copied = db.scalar(select(TrainingChecklist).where(TrainingChecklist.training_version_id == versions[-1].id))
            self.assertEqual(copied.source, SOURCE)
            self.assertTrue(versions[-1].practice_workflow)

    def test_html_is_escaped_in_content_notes_and_filename(self):
        course, _, attempt = self.ready()
        with Session(self.engine) as db:
            db.scalar(select(TrainingChecklist)).source = '# <script>alert(1)</script>\n- <img src=x onerror=alert(1)>\n'
            db.commit()
        self.assertEqual(self.protocol_post(attempt, 'confirm', selected=['1'], notes='<script>bad()</script>').status_code, 302)
        page = self.client.get(f'/admin/training/attempts/{attempt}/personal').text
        self.assertNotIn('<script>bad()', page)
        self.assertNotIn('<img src=x', page)
        self.assertIn('&lt;script&gt;', page)

    def test_audit_failure_rolls_back_draft_and_confirmation(self):
        _, _, attempt = self.ready()
        def reject(_mapper, _connection, target):
            if target.action == 'training.practice_documented':
                raise RuntimeError('Synthetic audit failure')
        event.listen(AuditEvent, 'before_insert', reject)
        try:
            with self.assertRaises(RuntimeError):
                self.protocol_post(attempt, 'confirm')
        finally:
            event.remove(AuditEvent, 'before_insert', reject)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingPractice)))

    def test_parallel_saves_reject_one_stale_form(self):
        _, _, attempt = self.ready()
        clients = [self.app.test_client(), self.app.test_client()]
        for client in clients:
            self.login(client=client)
        def save(client):
            return self.post(f'/admin/training/attempts/{attempt}/personal',
                dict(action='save', checked=['1'], notes='', protocol_id='0', protocol_revision='0'), client).status_code
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(save, clients))
        self.assertEqual(sorted(results), [302, 409])
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(TrainingPractice)).all()), 1)

    def test_external_certificate_uses_both_confirmations_and_instructor_attribution(self):
        course = self.course()
        participant = self.add_account()
        with Session(self.engine) as db:
            owner = db.get(UserAccount, participant)
            certificate = Certificate(person_id=owner.person_id, training_version_id=course['version'],
                filename='synthetic.pdf', data=b'synthetic', sha256='synthetic', requires_practice=True,
                review_status='accepted', completed_on=today(), expires_on=today())
            db.add(certificate)
            db.commit()
            certificate_id = certificate.id
        self.login()
        self.assertIn(f'/admin/certificates/{certificate_id}/personal', self.client.get('/portal').text)
        self.assertEqual(self.post(f'/admin/certificates/{certificate_id}', dict(action='practice', confirmed='yes')).status_code, 409)
        self.assertEqual(self.post(f'/admin/certificates/{certificate_id}/personal', dict(
            action='confirm', protocol_id='0', protocol_revision='0', checked=['1', '2', '3'],
            notes='External practical instruction', confirmed='yes')).status_code, 302)
        with Session(self.engine) as db:
            protocol = db.scalar(select(TrainingPractice))
            self.assertIsNone(protocol.attempt_id)
            self.assertEqual(protocol.certificate_id, certificate_id)
            data = dict(protocol_id=str(protocol.id), protocol_revision=str(protocol.edit_revision),
                        confirmed='yes', participant_name='Synthetic User')
            self.assertIsNone(db.scalar(select(TrainingRecord)))
        self.login(participant)
        self.assertIn('data-personal-pending', self.client.get('/portal').text)
        self.assertIn('name="participant_name"', self.client.get(f'/certificates/{certificate_id}/personal').text)
        self.assertEqual(self.post(f'/certificates/{certificate_id}/personal', data).status_code, 302)
        with Session(self.engine) as db:
            record = db.scalar(select(TrainingRecord))
            self.assertEqual(record.certificate_id, certificate_id)
            self.assertEqual(record.confirmed_by_account_id, self.admin_id)

    def test_deleted_certificate_cannot_be_confirmed_and_does_not_create_credit(self):
        course = self.course()
        participant = self.add_account()
        with Session(self.engine) as db:
            owner = db.get(UserAccount, participant)
            certificate = Certificate(person_id=owner.person_id, training_version_id=course['version'],
                filename='synthetic.pdf', data=b'synthetic', sha256='synthetic', requires_practice=True,
                review_status='accepted', completed_on=today(), expires_on=today())
            db.add(certificate); db.commit()
            certificate_id = certificate.id
        self.login()
        self.assertEqual(self.post(f'/admin/certificates/{certificate_id}/personal', dict(
            action='confirm', protocol_id='0', protocol_revision='0', checked=['1', '2', '3'],
            notes='', confirmed='yes')).status_code, 302)
        with Session(self.engine) as db:
            certificate = db.get(Certificate, certificate_id)
            certificate.deleted_at = '2026-12-10T12:00:00+00:00'
            certificate.review_status = 'deleted'
            protocol = db.scalar(select(TrainingPractice))
            data = dict(protocol_id=str(protocol.id), protocol_revision=str(protocol.edit_revision),
                        confirmed='yes', participant_name='Synthetic User')
            certificate_id = certificate.id
            db.commit()
        self.login(participant)
        self.assertEqual(self.post(f'/certificates/{certificate_id}/personal', data).status_code, 409)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingRecord)))

    def test_parallel_participant_confirmation_creates_exactly_one_record(self):
        _, participant, attempt = self.ready()
        self.protocol_post(attempt, 'confirm')
        with Session(self.engine) as db:
            protocol = db.scalar(select(TrainingPractice))
            data = dict(protocol_id=str(protocol.id), protocol_revision=str(protocol.edit_revision),
                        confirmed='yes', participant_name='Synthetic User')
        clients = [self.app.test_client(), self.app.test_client()]
        for client in clients:
            self.login(participant, client)
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda client: self.post(
                f'/training/attempts/{attempt}/personal/confirm', data, client).status_code, clients))
        self.assertEqual(sorted(results), [302, 409])
        with Session(self.engine) as db:
            self.assertEqual(len(db.scalars(select(TrainingRecord)).all()), 1)

    def test_completed_name_confirmation_audit_failure_rolls_back_record(self):
        _, participant, attempt = self.ready()
        self.protocol_post(attempt, 'confirm')
        self.login(participant)
        def reject(_mapper, _connection, target):
            if target.action == 'training.practice_participant_confirmed':
                raise RuntimeError('Synthetic audit failure')
        event.listen(AuditEvent, 'before_insert', reject)
        try:
            with self.assertRaises(RuntimeError):
                self.participant_post(attempt)
        finally:
            event.remove(AuditEvent, 'before_insert', reject)
        with Session(self.engine) as db:
            self.assertIsNone(db.scalar(select(TrainingRecord)))
            self.assertIsNone(db.scalar(select(TrainingPractice)).participant_confirmed_at)
            self.assertIsNone(db.get(TrainingAttempt, attempt).practice_confirmed_at)

    def test_populated_0022_upgrade_preserves_published_rules_and_existing_data(self):
        old_directory = self.directory / 'old-installation'
        old_directory.mkdir()
        engine = make_engine({**self.config, 'data_dir': str(old_directory)})
        self.addCleanup(engine.dispose)
        config = migration_config()
        with engine.begin() as connection:
            config.attributes['connection'] = connection
            command.upgrade(config, '0022')
            for status, version in [('published', 1), ('draft', 2)]:
                if version == 1:
                    connection.execute(text("INSERT INTO trainings(id,code,status,external_certificates_allowed,external_requires_practice,settings_revision,archive_reason) VALUES(1,'old','active',0,1,1,'')"))
                connection.execute(text("INSERT INTO training_versions(id,training_id,language_code,version_number,title,description,contact,status,validity_days,requires_quiz,pass_percent,requires_practice,requires_staff_confirmation,edit_revision,archive_reason) VALUES(:id,1,'en',:id,'Old training','Old content','Team',:status,30,0,100,1,1,1,'')"), dict(id=version, status=status))
            before = [dict(row._mapping) for row in connection.execute(text('SELECT * FROM training_versions'))]
        migrate(engine)
        migrate(engine)
        self.assertEqual(check_database(engine), '0024')
        with engine.connect() as connection:
            after = [dict(row._mapping) for row in connection.execute(text('SELECT * FROM training_versions ORDER BY id'))]
            self.assertFalse(after[0].pop('practice_workflow'))
            self.assertTrue(after[1].pop('practice_workflow'))
            self.assertEqual(before, after)
            self.assertFalse(connection.execute(text('PRAGMA foreign_key_check')).all())
            self.assertEqual(connection.execute(text('SELECT count(*) FROM training_practices')).scalar(), 0)


if __name__ == '__main__':
    unittest.main()

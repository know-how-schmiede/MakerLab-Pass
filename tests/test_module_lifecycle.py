"""Version-only archive isolation and explicitly reviewed whole-module recovery."""
import re
import unittest
from unittest.mock import patch

from sqlalchemy import select, func
from sqlalchemy.orm import Session
from sqlalchemy.exc import OperationalError

from makerlab_pass.models import AuditEvent
from makerlab_pass.training_models import Training, TrainingVersion, TrainingAssignment, TrainingRecord
import test_training as fixtures


class ModuleLifecycleTest(unittest.TestCase):
    setUp = fixtures.TrainingTest.setUp
    add_account = fixtures.TrainingTest.add_account
    login = fixtures.TrainingTest.login
    post = fixtures.TrainingTest.post
    setup_course = fixtures.TrainingTest.setup_course
    start = fixtures.TrainingTest.start
    read = fixtures.TrainingTest.read
    editor_post = fixtures.TrainingTest.editor_post
    module_archive = fixtures.TrainingTest.module_archive

    def courses(self):
        first = self.setup_course(quiz=False, practice=False, staff=False, code='transferpressen')
        german = self.setup_course(quiz=False, practice=False, staff=False, code='transferpressen', language='de', status='draft')
        with Session(self.engine) as db:
            second = TrainingVersion(training_id=first['module'], language_code='en', version_number=2,
                title='Transfer presses v2', contact='Synthetic team', status='published', validity_days=30)
            db.add(second); db.commit()
            first['v2'] = second.id
            first['de'] = german['version']
        self.login()
        return first

    def fields(self, course):
        page = self.client.get(f"/admin/training/{course['module']}/lifecycle")
        self.assertEqual(page.status_code, 200)
        return {key: re.search(r'name="' + key + r'" value="([^"]+)"', page.text).group(1)
                for key in ('module_revision', 'version_snapshot')}

    def reactivate(self, course, **overrides):
        data = self.fields(course)
        data.update(reactivation_reason='Whole module was archived by mistake', confirm_reactivation='yes')
        data.update(overrides)
        return self.post(f"/admin/training/{course['module']}/reactivate", data)

    def statuses(self, course):
        with Session(self.engine) as db:
            return [(v.id, v.status, v.edit_revision, v.published_at) for v in db.scalars(
                select(TrainingVersion).where(TrainingVersion.training_id == course['module']).order_by(TrainingVersion.id))]

    def test_archiving_v1_leaves_v2_other_language_and_other_module_available(self):
        course = self.courses()
        other = self.setup_course(code='other')
        before = self.statuses(course)
        self.assertEqual(self.editor_post(course['version'], 'archive', archive_reason='Replaced by v2').status_code, 302)
        after = self.statuses(course)
        self.assertEqual(after[1:], before[1:])
        self.assertEqual(after[0][1], 'archived')
        with Session(self.engine) as db:
            self.assertEqual(db.get(Training, course['module']).status, 'active')
            self.assertEqual(db.get(TrainingVersion, other['version']).status, 'published')
        participant = self.add_account(); self.login(participant)
        self.assertEqual(self.post(f"/training/versions/{course['v2']}/start").status_code, 302)
        self.assertEqual(self.post(f"/training/versions/{course['version']}/start").status_code, 409)

    def test_version_editor_has_no_whole_module_archive_form(self):
        course = self.courses()
        page = self.client.get(f"/admin/training/versions/{course['version']}").text
        self.assertIn('Only archive this version', page)
        self.assertIn('Archive only version 1 (en)', page)
        self.assertNotIn('name="confirm_all_versions"', page)
        self.assertNotIn(f'action="/admin/training/{course["module"]}/archive"', page)
        self.assertIn(f'/admin/training/{course["module"]}/lifecycle', page)

    def test_module_archive_requires_explicit_scope_confirmation_and_current_snapshot(self):
        course = self.courses()
        self.assertEqual(self.module_archive(course, confirm_all_versions='').status_code, 400)
        self.assertEqual(self.module_archive(course, module_revision='').status_code, 400)
        self.assertEqual(self.module_archive(course, version_snapshot='old').status_code, 409)
        with Session(self.engine) as db:
            self.assertEqual(db.get(Training, course['module']).status, 'active')
        before = self.statuses(course)
        self.assertEqual(self.module_archive(course).status_code, 302)
        self.assertEqual(self.statuses(course), before)
        page = self.client.get('/admin/training').text
        self.assertIn('Archived module<span', page)
        self.assertIn('Version status: Published', page)
        participant = self.add_account(); self.login(participant)
        self.assertEqual(self.post(f"/training/versions/{course['v2']}/start").status_code, 409)

    def test_reactivation_preserves_individually_archived_versions_records_and_pauses(self):
        course = self.courses()
        participant, attempt = self.start(course)
        self.read(course, attempt)
        self.login()
        self.editor_post(course['version'], 'archive', archive_reason='V1 superseded')
        self.module_archive(course)
        with Session(self.engine) as db:
            assignment = db.scalar(select(TrainingAssignment))
            assignment.is_active = False
            record = db.scalar(select(TrainingRecord))
            record.revoked_at, record.revocation_reason = '2026-12-10', 'Synthetic prior revocation'
            db.commit()
            before_record = {col.name: getattr(record, col.name) for col in TrainingRecord.__table__.columns}
        before_versions = self.statuses(course)
        self.assertEqual(self.reactivate(course).status_code, 302)
        self.assertEqual(self.statuses(course), before_versions)
        with Session(self.engine) as db:
            self.assertEqual(db.get(Training, course['module']).status, 'active')
            self.assertEqual(db.get(Training, course['module']).archive_reason, 'Module retired')
            self.assertFalse(db.scalar(select(TrainingAssignment)).is_active)
            record = db.scalar(select(TrainingRecord))
            self.assertEqual({col.name: getattr(record, col.name) for col in TrainingRecord.__table__.columns}, before_record)
            self.assertEqual(db.get(TrainingVersion, course['version']).status, 'archived')
            self.assertEqual(db.get(TrainingVersion, course['v2']).status, 'published')
            self.assertEqual(db.get(TrainingVersion, course['de']).status, 'draft')

    def test_accidental_module_archive_can_be_reversed_then_only_v1_archived(self):
        course = self.courses()
        self.module_archive(course, 'Archived entire module instead of v1')
        self.assertEqual(self.reactivate(course).status_code, 302)
        self.assertEqual(self.editor_post(course['version'], 'archive', archive_reason='Use v2').status_code, 302)
        with Session(self.engine) as db:
            self.assertEqual(db.get(Training, course['module']).status, 'active')
            self.assertEqual(db.get(TrainingVersion, course['v2']).status, 'published')
        participant = self.add_account(); self.login(participant)
        self.assertEqual(self.post(f"/training/versions/{course['v2']}/start").status_code, 302)

    def test_reactivation_requires_reason_confirmation_and_csrf(self):
        course = self.courses(); self.module_archive(course)
        for overrides in [dict(reactivation_reason=''), dict(reactivation_reason='x'*1001),
                          dict(reactivation_reason='bad\x00reason'), dict(confirm_reactivation='')]:
            self.assertEqual(self.reactivate(course, **overrides).status_code, 400)
        path = f"/admin/training/{course['module']}/reactivate"
        self.assertEqual(self.client.post(path, data=self.fields(course)).status_code, 400)
        with Session(self.engine) as db:
            self.assertEqual(db.get(Training, course['module']).status, 'archived')

    def test_changed_version_list_rejects_stale_archive_and_reactivation_forms(self):
        course = self.courses()
        initial = self.fields(course)
        self.post(f"/admin/training/{course['module']}/version", dict(language_code='en', source_version_id='0'))
        self.assertEqual(self.post(f"/admin/training/{course['module']}/archive", {
            **initial, 'archive_reason':'Stale', 'confirm_all_versions':'yes'}).status_code, 409)
        self.module_archive(course)
        initial = self.fields(course)
        with Session(self.engine) as db:
            db.get(TrainingVersion, course['v2']).edit_revision += 1
            db.commit()
        self.assertEqual(self.post(f"/admin/training/{course['module']}/reactivate", {
            **initial, 'reactivation_reason':'Stale', 'confirm_reactivation':'yes'}).status_code, 409)

    def test_permissions_and_audit_failure_leave_module_archived(self):
        course = self.courses(); self.module_archive(course)
        with patch('makerlab_pass.training.audit', side_effect=OperationalError('synthetic', {}, Exception())):
            self.assertEqual(self.reactivate(course).status_code, 503)
        with Session(self.engine) as db:
            self.assertEqual(db.get(Training, course['module']).status, 'archived')
        for role in ['participant', 'staff']:
            self.login(self.add_account(role))
            self.assertEqual(self.client.get(f"/admin/training/{course['module']}/lifecycle").status_code, 403)
            self.assertEqual(self.post(f"/admin/training/{course['module']}/reactivate").status_code, 403)

    def test_duplicate_reactivation_is_idempotent_and_archived_module_has_no_version_action(self):
        course = self.courses(); self.module_archive(course)
        page = self.client.get(f"/admin/training/versions/{course['v2']}").text
        self.assertNotIn('data-version-archive', page)
        self.assertEqual(self.editor_post(course['v2'], 'archive', archive_reason='Blocked').status_code, 409)
        self.assertEqual(self.reactivate(course).status_code, 302)
        self.assertEqual(self.reactivate(course).status_code, 302)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(func.count()).select_from(AuditEvent).where(AuditEvent.action == 'training.reactivated')), 1)


if __name__ == '__main__':
    unittest.main()

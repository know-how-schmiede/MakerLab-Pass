"""Hiwi privacy is enforced on HTML, live JSON, files and direct mutations."""
import json
import unittest

from sqlalchemy import select
from sqlalchemy.orm import Session

import test_personal_instruction as instruction
import test_chat as chat
from makerlab_pass.models import Person, PostalAddress, SystemSetting, UserAccount, AccountAvatar
from makerlab_pass.permissions import POLICY_KEY, default_policy, load_policy, HIWI_DENIED


class HiwiPrivacyTest(unittest.TestCase):
    setUp = instruction.PersonalInstructionTest.setUp
    add_account = instruction.PersonalInstructionTest.add_account
    login = instruction.PersonalInstructionTest.login
    post = instruction.PersonalInstructionTest.post
    setup_course = instruction.PersonalInstructionTest.setup_course
    course = instruction.PersonalInstructionTest.course
    start = instruction.PersonalInstructionTest.start
    read = instruction.PersonalInstructionTest.read
    conversation = chat.ChatTest.conversation

    def prepare(self):
        course = self.course()
        target, attempt = self.start(course)
        self.read(course, attempt)
        done = self.setup_course(code='completed-proof', practice=False, quiz=False, staff=False)
        _, finished = self.start(done, target)
        self.read(done, finished)
        self.participant = target
        thread = self.conversation(body='Synthetic question')
        hiwi = self.add_account('hiwi')
        with Session(self.engine) as db:
            user = db.get(UserAccount, target)
            person = db.get(Person, user.person_id)
            person.first_name, person.last_name, person.phone = 'Hiddenfirst', 'Hiddenlast', '999-HIDDEN-PHONE'
            db.add(PostalAddress(person_id=person.id, street_address='HIDDEN-STREET', city='HIDDEN-CITY'))
            db.add(AccountAvatar(account_id=target, content_hash='hidden-avatar-hash', data=b'private-avatar'))
            db.commit()
        self.login(hiwi)
        return hiwi, target, attempt, thread

    def assert_private(self, text):
        for value in ('Hiddenfirst','Hiddenlast','999-HIDDEN-PHONE','HIDDEN-STREET','HIDDEN-CITY','hidden-avatar-hash'):
            self.assertNotIn(value, text)

    def test_email_training_states_and_chat_remain_visible_without_profile_data(self):
        hiwi, target, attempt, thread = self.prepare()
        for url in ('/admin', f'/admin/accounts/{target}', f'/admin/accounts/{target}/training',
                    '/admin/personal-instructions', '/portal', '/messages/new', f'/messages/{thread}',
                    f'/messages/{thread}/updates?after=0'):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200, url)
            self.assert_private(response.text)
        response = self.client.get(f'/admin/accounts/{target}/training')
        self.assertIn('Completed training', response.text)
        self.assertIn('Personal instruction still required', response.text)
        self.assertIn('Synthetic training', response.text)
        self.assertIn('Instruction to conduct', response.text)
        self.assertIn(f'test-{target}@hs-pforzheim.de', response.text)
        self.assertEqual(self.client.get(f'/accounts/{target}/avatar.png').status_code, 403)
        self.assertEqual(self.client.get('/admin?q=Hiddenfirst').status_code, 200)
        self.assertNotIn(f'test-{target}@hs-pforzheim.de', self.client.get('/admin?q=Hiddenfirst').text)
        self.assertEqual(self.client.get('/admin?person_group=student').status_code, 400)
        self.assertEqual(self.client.get('/profile').status_code, 200)
        self.assertEqual(self.client.get(f'/admin/accounts/{self.admin_id}').status_code, 403)

    def test_old_permissive_matrix_cannot_restore_sensitive_access_or_mutations(self):
        hiwi, target, attempt, thread = self.prepare()
        with Session(self.engine) as db:
            policy = default_policy()
            for key in HIWI_DENIED:
                policy['hiwi'][key] = True
            db.add(SystemSetting(key=POLICY_KEY, value_json=json.dumps(dict(revision=1, roles=policy))))
            db.commit()
            loaded = load_policy(db)[1]
            self.assertTrue(all(not loaded['hiwi'][key] for key in HIWI_DENIED))
        for url in ('/admin/accounts/new', '/admin/nfc-cards', '/admin/certificates', '/expiry?scope=team',
                    '/attendance?scope=team', f'/admin/training/attempts/{attempt}/personal', '/admin/settings/backups'):
            self.assertEqual(self.client.get(url).status_code, 403, url)
        for url in (f'/admin/accounts/{target}', f'/admin/accounts/{target}/training'):
            self.assertEqual(self.post(url, dict(action='approve')).status_code, 403)
            self.assert_private(self.client.get(url).text)
        self.assertEqual(chat.ChatTest.send(self, thread).status_code, 302)

    def test_role_change_applies_to_existing_session_and_preserves_admin_views(self):
        hiwi, target, attempt, thread = self.prepare()
        with Session(self.engine) as db:
            db.get(UserAccount, hiwi).role = 'staff'
            db.commit()
        self.assertIn('Hiddenfirst', self.client.get(f'/admin/accounts/{target}').text)
        with Session(self.engine) as db:
            db.get(UserAccount, hiwi).role = 'hiwi'
            db.commit()
        self.assert_private(self.client.get(f'/admin/accounts/{target}').text)
        self.assert_private(self.client.get(f'/messages/{thread}/updates?after=0').text)

    def test_matrix_can_narrow_account_scope_without_disabling_fixed_tools(self):
        from test_permissions import PermissionsTest
        hiwi, target, attempt, thread = self.prepare()
        self.login()
        form = PermissionsTest.matrix_form(self, [('hiwi', 'accounts.read_participants', False)])
        self.assertEqual(self.post('/admin/settings/permissions', form).status_code, 302)
        self.login(hiwi)
        for path in ('/admin', f'/admin/accounts/{target}', f'/messages/{thread}'):
            self.assertEqual(self.client.get(path).status_code, 403, path)

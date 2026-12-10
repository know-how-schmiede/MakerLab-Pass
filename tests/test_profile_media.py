"""Synthetic profile pictures, private access, addresses and upgrade preservation."""
import io
import json
import re
import struct
import unittest
import zlib
from unittest.mock import patch

from alembic import command
from PIL import Image
from sqlalchemy import select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

import test_accounts as fixtures
import test_chat as chat_fixtures
from makerlab_pass import create_app
from makerlab_pass.database import check_database, make_engine, migrate, migration_config
from makerlab_pass.models import AccountAvatar, AccountSession, AuditEvent, Person, PostalAddress, UserAccount
from makerlab_pass.profile_media import initials, MAX_AVATAR_BYTES
from makerlab_pass.notifications import write_setting
from makerlab_pass.permissions import POLICY_KEY, default_policy


def picture(fmt="PNG", color="gold", metadata=False):
    image = Image.new("RGB", (120, 80), color)
    options = {}
    if metadata:
        exif = Image.Exif()
        exif[315], exif[274] = "synthetic-private-camera-owner", 6
        options["exif"] = exif
    output = io.BytesIO()
    image.save(output, format=fmt, **options)
    return output.getvalue()


ADDRESS = dict(street_address="Synthetic Street 12", address_extra="Building B",
               postal_code="00123", city="Example City", country="Example Country")


class ProfileMediaTest(unittest.TestCase):
    setUp = fixtures.AccountsTest.setUp
    add_account = fixtures.AccountsTest.add_account
    login = fixtures.AccountsTest.login
    post = fixtures.AccountsTest.post
    conversation = chat_fixtures.ChatTest.conversation
    send = chat_fixtures.ChatTest.send

    def upload(self, data=None, filename="synthetic.png", **extra):
        response = self.post("/profile/avatar", {"avatar": (io.BytesIO(data if data is not None else picture()), filename), **extra})
        self.addCleanup(response.close)  # Werkzeug owns temporary multipart streams.
        self.addCleanup(response.request.input_stream.close)
        return response

    def avatar_path(self, identifier=None):
        return f"/accounts/{identifier or self.admin_id}/avatar.png"

    def test_initials_and_makerlab_identity_across_chat_views(self):
        person = Person(first_name="  Rene", last_name="Triebenstein")
        self.assertEqual(initials(person), "RT")
        person.first_name, person.last_name = "E\u0301milie", "Özdemir"
        self.assertEqual(initials(person), "ÉÖ")
        person.first_name, person.last_name = "!", "?"
        self.assertEqual(initials(person), "?")
        conversation = self.conversation()
        with Session(self.engine) as db:
            user = db.get(UserAccount, self.participant)
            person = db.get(Person, user.person_id)
            person.first_name, person.last_name = "Alex", "Example"
            db.commit()
        self.login()
        for path in ("/messages", f"/messages/{conversation}", f"/messages/new?recipient={self.participant}"):
            self.assertIn('<span>AE</span>', self.client.get(path, follow_redirects=True).text)
        self.assertIn('<span>SU</span>', self.client.get('/profile').text)
        self.login(self.participant)
        page = self.client.get(f"/messages/{conversation}").text
        self.assertIn('<span>ML</span>', page)
        self.assertIn('<span>AE</span>', page)

    def test_normalizes_image_strips_metadata_and_sets_private_response_headers(self):
        self.login()
        original = picture("JPEG", metadata=True)
        self.assertEqual(self.upload(original, "private-camera-name.jpg").status_code, 302)
        response = self.client.get(self.avatar_path())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "image/png")
        self.assertEqual(response.headers['Cache-Control'], 'no-store')
        self.assertEqual(response.headers['X-Content-Type-Options'], 'nosniff')
        self.assertNotIn(b'synthetic-private-camera-owner', response.data)
        with Image.open(io.BytesIO(response.data)) as image:
            self.assertEqual(image.size, (256, 256))
            self.assertEqual(len(image.getexif()), 0)
            self.assertNotIn('exif', image.info)
        with Session(self.engine) as db:
            row = db.get(AccountAvatar, self.admin_id)
            self.assertEqual(row.data, response.data)
            self.assertNotEqual(row.data, original)
            events = db.scalars(select(AuditEvent).where(AuditEvent.action == 'account.avatar_changed')).all()
            self.assertEqual(len(events), 1)
            self.assertIsNone(events[0].changes_json)
        self.assertNotIn('private-camera-name', self.client.get('/profile').text)

    def test_all_supported_formats_persist_and_replacement_changes_url(self):
        self.login()
        urls = []
        for fmt, color in (("PNG", "gold"), ("JPEG", "blue"), ("WEBP", "green")):
            self.assertEqual(self.upload(picture(fmt, color), "untrusted-filename.svg").status_code, 302)
            page = self.client.get('/profile').text
            urls.append(re.search(r'src="(/accounts/[^\"]+)"', page).group(1))
            self.assertEqual(self.client.get(self.avatar_path()).mimetype, 'image/png')
        self.assertEqual(len(set(urls)), 3)
        fresh = create_app(self.config_file)
        try:
            client = fresh.test_client()
            self.login(client=client)
            self.assertEqual(client.get(self.avatar_path()).status_code, 200)
        finally:
            fresh.extensions['makerlab_engine'].dispose()

    def test_invalid_images_size_dimensions_and_animation_preserve_previous_picture(self):
        self.login()
        self.upload()
        original = self.client.get(self.avatar_path()).data
        animated = io.BytesIO()
        Image.new('RGB', (12, 12), 'red').save(animated, format='PNG', save_all=True,
            append_images=[Image.new('RGB', (12, 12), 'blue')], duration=100, loop=0)
        large_header = bytearray(picture())
        large_header[16:24] = struct.pack('>II', 4001, 4000)
        large_header[29:33] = struct.pack('>I', zlib.crc32(large_header[12:29]))
        for data in (b'', b'<svg onload="alert(1)"/>', b'%PDF-1.4', picture()[:40],
                     animated.getvalue(), bytes(large_header)):
            self.assertEqual(self.upload(data).status_code, 400)
            self.assertEqual(self.client.get(self.avatar_path()).data, original)
        response = self.upload(b'x'*(MAX_AVATAR_BYTES+1))
        self.assertIn(response.status_code, (400, 413))
        self.assertEqual(self.client.get(self.avatar_path()).data, original)
        response = self.upload(b'x'*(MAX_AVATAR_BYTES+128*1024))
        self.assertEqual(response.status_code, 413)
        self.assertIn('4 MiB', response.text)
        self.assertEqual(self.post('/profile/avatar').status_code, 400)

    def test_upload_and_removal_are_self_only_csrf_protected_and_require_ready_account(self):
        other = self.add_account()
        self.login()
        self.assertEqual(self.upload(account_id=str(other)).status_code, 302)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(AccountAvatar, other))
        self.assertEqual(self.client.post('/profile/avatar/delete').status_code, 400)
        self.assertEqual(self.client.post('/profile/avatar', data={'avatar':(io.BytesIO(picture()),'image.png')}).status_code, 400)
        self.assertEqual(self.post('/profile/avatar/delete', {'account_id':str(other)}).status_code, 302)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(AccountAvatar, self.admin_id))
        self.post('/logout')
        self.assertEqual(self.upload().status_code, 302)
        for status in ('pending', 'active'):
            actor = self.add_account(status=status)
            if status == 'active':
                with Session(self.engine) as db:
                    db.get(UserAccount, actor).must_change_password = True
                    db.commit()
            self.login(actor)
            self.assertEqual(self.upload().status_code, 302)
            with Session(self.engine) as db:
                self.assertIsNone(db.get(AccountAvatar, actor))

    def test_picture_access_checks_account_scope_and_actual_shared_history(self):
        conversation = self.conversation()
        self.login()
        self.upload()
        self.login(self.participant)
        self.assertEqual(self.client.get(self.avatar_path()).status_code, 403)
        self.login()
        self.assertEqual(self.send(conversation, body='Synthetic team reply').status_code, 302)
        self.login(self.participant)
        self.assertEqual(self.client.get(self.avatar_path()).status_code, 200)
        stranger = self.add_account()
        self.login(stranger)
        self.assertEqual(self.client.get(self.avatar_path()).status_code, 403)
        self.login(self.add_account('staff'))
        self.assertEqual(self.client.get(self.avatar_path()).status_code, 200)
        with Session(self.engine) as db:
            policy = default_policy()
            policy['staff']['chat.contact'] = False
            write_setting(db, POLICY_KEY, dict(revision=1, roles=policy))
            db.commit()
        self.assertEqual(self.client.get(self.avatar_path()).status_code, 403)
        self.login()
        with Session(self.engine) as db:
            row = db.scalar(select(AccountSession).where(AccountSession.account_id == self.admin_id))
            row.last_seen_at -= 30
            previous = row.last_seen_at
            db.commit()
        self.assertEqual(self.client.get(self.avatar_path()).status_code, 200)
        with Session(self.engine) as db:
            self.assertEqual(db.scalar(select(AccountSession.last_seen_at).where(AccountSession.account_id == self.admin_id)), previous)
        self.post('/logout')
        self.assertEqual(self.client.get(self.avatar_path()).status_code, 302)
        from makerlab_pass.chat import erase_history
        from makerlab_pass.chat_models import Conversation
        with Session(self.engine) as db:
            erase_history(db, db.get(Conversation, conversation))
            db.commit()
        self.login(self.participant)
        self.assertEqual(self.client.get(self.avatar_path()).status_code, 403)

    def test_delete_removes_blob_and_returns_to_initials(self):
        self.login()
        self.upload()
        self.assertIn('/avatar.png?v=', self.client.get('/profile').text)
        self.assertEqual(self.post('/profile/avatar/delete').status_code, 302)
        self.assertEqual(self.client.get(self.avatar_path()).status_code, 404)
        page = self.client.get('/profile').text
        self.assertNotIn('/avatar.png?v=', page)
        self.assertIn('<span>SU</span>', page)
        self.assertEqual(self.post('/profile/avatar/delete').status_code, 302)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(AccountAvatar, self.admin_id))

    def test_avatar_and_address_audit_failures_roll_back_atomically(self):
        self.login()
        self.upload()
        self.post('/profile/address', ADDRESS)
        original = self.client.get(self.avatar_path()).data
        with patch('makerlab_pass.profile_media.audit', side_effect=OperationalError('synthetic', {}, Exception())):
            self.assertEqual(self.upload(picture(color='blue')).status_code, 503)
            self.assertEqual(self.post('/profile/avatar/delete').status_code, 503)
            self.assertEqual(self.post('/profile/address', {**ADDRESS, 'city':'Changed'}).status_code, 503)
        self.assertEqual(self.client.get(self.avatar_path()).data, original)
        with Session(self.engine) as db:
            user = db.get(UserAccount, self.admin_id)
            self.assertEqual(db.get(PostalAddress, user.person_id).city, ADDRESS['city'])

    def test_address_persists_without_changing_other_profile_fields_and_is_not_in_chat(self):
        self.login()
        self.assertEqual(self.post('/profile/address', ADDRESS).status_code, 302)
        values = dict(first_name='Updated', last_name='Name', person_group='student',
            organization_unit_id=str(self.unit_id), study_program_id=str(self.program_id))
        self.assertEqual(self.post('/profile', values).status_code, 302)
        self.upload()
        self.post('/profile/language', {'ui_language':'de'})
        self.assertIn('Postanschrift (optional)', self.client.get('/profile').text)
        for path in ('/messages', '/portal'):
            self.assertNotIn(ADDRESS['street_address'], self.client.get(path).text)
        fresh = create_app(self.config_file)
        try:
            client = fresh.test_client()
            self.login(client=client)
            self.assertIn('value="00123"', client.get('/profile').text)
        finally:
            fresh.extensions['makerlab_engine'].dispose()
        with Session(self.engine) as db:
            user = db.get(UserAccount, self.admin_id)
            address = db.get(PostalAddress, user.person_id)
            self.assertEqual({key:getattr(address,key) for key in ADDRESS}, ADDRESS)
            event = db.scalar(select(AuditEvent).where(AuditEvent.action == 'account.address_changed'))
            self.assertIsNone(event.changes_json)
        target = self.add_account()
        self.login(target)
        self.assertNotIn(ADDRESS['street_address'], self.client.get('/profile').text)
        self.assertEqual(self.client.get(f'/admin/accounts/{self.admin_id}').status_code, 403)

    def test_address_validation_removal_escaping_scope_and_csrf(self):
        owner = self.add_account()
        self.login(owner)
        self.assertEqual(self.post('/profile/address', {**ADDRESS, 'city':'<script>test</script>', 'account_id':self.admin_id}).status_code, 302)
        page = self.client.get('/profile').text
        self.assertIn('&lt;script&gt;test&lt;/script&gt;', page)
        self.assertNotIn('<script>test</script>', page)
        for key, value in (('postal_code','x'*21), ('city','bad\ncity'), ('country','bad\x00country')):
            self.assertEqual(self.post('/profile/address', {**ADDRESS, key:value}).status_code, 400)
        self.assertEqual(self.client.post('/profile/address', data=ADDRESS).status_code, 400)
        self.login()
        page = self.client.get(f'/admin/accounts/{owner}').text
        self.assertIn(ADDRESS['street_address'], page)
        self.assertIn('&lt;script&gt;test&lt;/script&gt;', page)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(PostalAddress, db.get(UserAccount,self.admin_id).person_id))
        self.login(owner)
        self.assertEqual(self.post('/profile/address', {}).status_code, 302)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(PostalAddress, db.get(UserAccount,owner).person_id))

    def test_account_removal_cascades_optional_profile_data(self):
        target = self.add_account()
        self.login(target)
        self.upload()
        self.post('/profile/address', ADDRESS)
        with Session(self.engine) as db:
            person_id = db.get(UserAccount,target).person_id
        self.login()
        self.assertEqual(self.post(f'/admin/accounts/{target}', {'action':'delete','confirm':'DELETE'}).status_code, 302)
        with Session(self.engine) as db:
            self.assertIsNone(db.get(AccountAvatar,target))
            self.assertIsNone(db.get(PostalAddress,person_id))
            self.assertIsNone(db.get(UserAccount,target))

    def test_0012_upgrade_preserves_existing_rows_and_adds_only_optional_data(self):
        directory = self.directory/'legacy-profile'
        directory.mkdir()
        engine = fixtures.UpgradeTest.populated_0003(self, directory)
        self.addCleanup(engine.dispose)
        with engine.connect() as conn:
            raw = conn.connection.driver_connection
            raw.execute('PRAGMA foreign_keys=OFF')
            with conn.begin():
                config = migration_config()
                config.attributes['connection'] = conn
                command.upgrade(config, '0012')
            raw.execute('PRAGMA foreign_keys=ON')
            tables = [row[0] for row in conn.exec_driver_sql("SELECT name FROM sqlite_master WHERE type='table' AND name NOT IN ('alembic_version','sqlite_sequence')")]
            before = {name:conn.exec_driver_sql(f'SELECT * FROM "{name}" ORDER BY 1').all() for name in tables}
        migrate(engine)
        migrate(engine)
        self.assertEqual(check_database(engine), '0023')
        with engine.connect() as conn:
            for name in tables:
                after = conn.exec_driver_sql(f'SELECT * FROM "{name}" ORDER BY 1').all()
                if name == 'training_versions':
                    self.assertTrue(all(not row[-1] for row in after))
                    after = [tuple(row[:-1]) for row in after]
                if name in {'training_versions', 'trainings', 'chat_messages'}:
                    self.assertTrue(all(row[-1] in (0, 1) if name == 'chat_messages' else row[-1] == '' for row in after))
                    after = [tuple(row[:-1]) for row in after]
                self.assertEqual(after, before[name])
            self.assertEqual(conn.exec_driver_sql('SELECT count(*) FROM account_avatars').scalar(), 0)
            self.assertEqual(conn.exec_driver_sql('SELECT count(*) FROM postal_addresses').scalar(), 0)
            self.assertFalse(conn.exec_driver_sql('PRAGMA foreign_key_check').first())

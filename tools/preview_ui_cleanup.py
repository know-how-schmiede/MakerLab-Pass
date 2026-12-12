"""Loopback-only UI cleanup fixture with synthetic people and no SMTP."""
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / 'tests')]
from sqlalchemy.orm import Session
from test_personal_instruction import PersonalInstructionTest
from makerlab_pass.models import Person, UserAccount
from makerlab_pass.activity_log import process_logs
from makerlab_pass.station_models import NfcTag
from makerlab_pass.station_security import uid_digest
from test_chat import ChatTest
from makerlab_pass.training_models import TrainingAssignment, TrainingVersion


def main():
    fixture = PersonalInstructionTest()
    fixture.setUp()
    try:
        course = fixture.course(language='de')
        online, _ = fixture.start(course)
        ready, attempt = fixture.start(course)
        fixture.read(course, attempt)
        waiting, attempt = fixture.start(course)
        fixture.read(course, attempt)
        fixture.login()
        fixture.protocol_post(attempt, 'confirm')
        assigned = fixture.add_account()
        password = fixture.add_account()
        staff = fixture.add_account('staff')
        protected = fixture.add_account('system_admin')
        _, attempt = fixture.start(course, protected)
        fixture.read(course, attempt)
        _, attempt = fixture.start(course, fixture.admin_id)
        fixture.read(course, attempt)
        with Session(fixture.engine) as db:
            for identifier, first, last in ((fixture.admin_id, 'Robin', 'Admin'), (online, 'Ada', 'Online'),
                    (ready, 'Bea', 'Ready'), (waiting, 'Chris', 'Waiting'), (assigned, 'Dana', 'Assigned'),
                    (password, 'Eli', 'Password'), (staff, 'Sam', 'Staff'), (protected, 'Pat', 'Protected')):
                account = db.get(UserAccount, identifier)
                person = db.get(Person, account.person_id)
                person.first_name, person.last_name = first, last
                account.ui_language = 'de'
            db.get(UserAccount, password).must_change_password = True
            for identifier in (assigned, password):
                db.add(TrainingAssignment(person_id=db.get(UserAccount, identifier).person_id,
                    training_id=course['module'], assigned_by_account_id=fixture.admin_id))
            db.get(TrainingVersion, course['version']).title = 'Laser – persönliche Einweisung'
            db.commit()
        with Session(fixture.engine) as db:
            for identifier, uid, label, active in ((online, '01020304', 'Campuskarte', True), (assigned, '05060708', 'Ersatzkarte', False)):
                db.add(NfcTag(person_id=db.get(UserAccount, identifier).person_id,
                    uid_digest=uid_digest(fixture.config, uid), label=label, is_active=active))
            db.commit()
        fixture.participant = online
        conversation = ChatTest.conversation(fixture, body='Eine Nachricht vom Team.', sender=fixture.admin_id, recipient=online)
        fixture.login(online)
        ChatTest.send(fixture, conversation, body='Frage an das Team.')
        proof = fixture.setup_course(code='safety-proof', language='de', quiz=False, practice=False, staff=False)
        _, proof_attempt = fixture.start(proof, online)
        fixture.post(f"/training/attempts/{proof_attempt}/pages/{proof['page']}", {'read':'yes'})
        fixture.post(f'/training/attempts/{proof_attempt}', {'action':'reading', 'confirm':'yes', 'reading_name':'Ada Online'})
        fixture.login()
        process_logs(fixture.engine, fixture.config)
        fixture.app.config['MAKERLAB_CONFIG']['account_mail']['transport'] = 'disabled'
        fixture.app.jinja_env.auto_reload = True
        fixture.app.run(host='127.0.0.1', port=8784, use_reloader=False, debug=False)
    finally:
        fixture.doCleanups()


if __name__ == '__main__':
    main()

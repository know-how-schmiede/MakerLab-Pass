"""Loopback-only instruction task fixture with synthetic people and no SMTP."""
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / 'tests')]
from sqlalchemy.orm import Session
from test_personal_instruction import PersonalInstructionTest
from makerlab_pass.models import Person, UserAccount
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
        fixture.app.config['MAKERLAB_CONFIG']['account_mail']['transport'] = 'disabled'
        fixture.app.run(host='127.0.0.1', port=8783, use_reloader=False, debug=False)
    finally:
        fixture.doCleanups()


if __name__ == '__main__':
    main()

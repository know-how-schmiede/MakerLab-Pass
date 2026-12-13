"""Isolated loopback fixture for appointment browser checks; no real data or SMTP."""
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / 'tests')]
from sqlalchemy.orm import Session
from test_instruction_appointments import AppointmentTest
from makerlab_pass.models import Person, UserAccount
from makerlab_pass.training_models import InstructionAppointment, TrainingVersion


def main():
    fixture = AppointmentTest()
    fixture.setUp()
    try:
        course = fixture.course()
        future = fixture.create(course)
        due = fixture.create(course, date='2090-05-11')
        learner, attempt = fixture.start(course)
        fixture.read(course, attempt)
        present, _, _ = fixture.enroll(course, due)
        absent, _, _ = fixture.enroll(course, due)
        instructor = fixture.add_account('staff')
        fixture.make_due(due)
        with Session(fixture.engine) as db:
            for account_id, first, last in [(1, 'Alex', 'Admin'), (learner, 'Mia', 'Beispiel'),
                    (present, 'Noah', 'Test'), (absent, 'Kim', 'Probe'), (instructor, 'Lena', 'Muster')]:
                account = db.get(UserAccount, account_id)
                account.ui_language = 'de'
                person = db.get(Person, account.person_id)
                person.first_name, person.last_name = first, last
            db.get(TrainingVersion, course['version']).title = 'Transferpressen – persönliche Einweisung'
            for identifier in (future, due):
                appointment = db.get(InstructionAppointment, identifier)
                appointment.creator_account_id, appointment.creator_name = instructor, 'Lena Muster'
                appointment.location = 'MakerLab · Werkraum 2'
            db.commit()
        fixture.app.config['MAKERLAB_CONFIG']['account_mail']['transport'] = 'disabled'
        fixture.app.run(host='127.0.0.1', port=8793, debug=False, use_reloader=False)
    finally:
        fixture.doCleanups()


if __name__ == '__main__':
    main()

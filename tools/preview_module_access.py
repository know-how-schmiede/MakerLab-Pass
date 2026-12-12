"""Synthetic module-assignment history on loopback; no SMTP."""
from datetime import timedelta
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / 'tests')]
from sqlalchemy.orm import Session
from test_training import TrainingTest
from makerlab_pass.models import Person, UserAccount
from makerlab_pass.training import today
from makerlab_pass.training_models import TrainingVersion, TrainingRecord


def main():
    fixture = TrainingTest()
    fixture.setUp()
    try:
        target, done = fixture.add_account(), fixture.add_account()
        started = fixture.setup_course(code='started', language='de', quiz=False)
        completed = fixture.setup_course(code='completed', language='de', quiz=False, practice=False, staff=False)
        fresh = fixture.setup_course(code='fresh', language='de')
        fixture.setup_course(code='fresh', language='en')
        fixture.start(started, target)
        _, attempt = fixture.start(completed, target)
        fixture.read(completed, attempt)
        with Session(fixture.engine) as db:
            for identifier, first, last in ((fixture.admin_id, 'Robin', 'Admin'), (target, 'Ada', 'Training'), (done, 'Bea', 'Abgeschlossen')):
                user = db.get(UserAccount, identifier)
                user.ui_language = 'de'
                person = db.get(Person, user.person_id)
                person.first_name, person.last_name = first, last
            for key, title in ((started, 'Bereits begonnene Einweisung'), (completed, 'Bereits abgeschlossene Einweisung'), (fresh, 'Neue Einweisung')):
                db.get(TrainingVersion, key['version']).title = title
            for course in (started, completed, fresh):
                db.add(TrainingRecord(person_id=db.get(UserAccount, done).person_id, training_id=course['module'],
                    training_version_id=course['version'], completion_type='in_person', completed_on=today(),
                    expires_on=today()+timedelta(days=30)))
            db.commit()
        fixture.login()
        fixture.app.config['MAKERLAB_CONFIG']['account_mail']['transport'] = 'disabled'
        fixture.app.run(host='127.0.0.1', port=8793, debug=False, use_reloader=False)
    finally:
        fixture.doCleanups()


if __name__ == '__main__':
    main()

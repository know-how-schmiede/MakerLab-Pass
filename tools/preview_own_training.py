"""Loopback fixture: a team-created Hiwi with an unstarted admin assignment."""
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / 'tests')]
from sqlalchemy.orm import Session
from test_personal_instruction import PersonalInstructionTest
from makerlab_pass.models import Person, UserAccount, utc_now
from makerlab_pass.training_models import TrainingVersion


def main():
    fixture = PersonalInstructionTest()
    fixture.setUp()
    try:
        course = fixture.course(language='de')
        hiwi = fixture.add_account('hiwi', verified=False)
        with Session(fixture.engine) as db:
            user = db.get(UserAccount, hiwi)
            user.admin_provisioned_at, user.ui_language = utc_now(), 'en'
            person = db.get(Person, user.person_id)
            person.first_name, person.last_name = 'Mika', 'Hiwi'
            db.get(TrainingVersion, course['version']).title = 'Transferpressen – Testeinweisung'
            db.commit()
        fixture.login()
        response = fixture.post(f'/admin/accounts/{hiwi}/training', dict(action='assign', training_id=str(course['module'])))
        assert response.status_code == 302
        fixture.app.config['MAKERLAB_CONFIG']['account_mail']['transport'] = 'disabled'
        fixture.app.run(host='127.0.0.1', port=8792, debug=False, use_reloader=False)
    finally:
        fixture.doCleanups()


if __name__ == '__main__':
    main()

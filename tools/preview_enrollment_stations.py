"""Loopback-only station fixture; synthetic people/cards and no real mail or reader."""
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1]/'tests')]
from sqlalchemy.orm import Session
from test_enrollment_stations import EnrollmentStationTest
from makerlab_pass.models import UserAccount, Person


def main():
    fixture = EnrollmentStationTest()
    fixture.setUp()
    try:
        target = fixture.add_account()
        needs_password = fixture.add_account()
        fixture.station(); fixture.station()
        with Session(fixture.engine) as db:
            for identifier, first, last in ((fixture.admin_id, 'Robin', 'Verwaltung'), (target, 'Alex', 'Studium')):
                account = db.get(UserAccount, identifier)
                person = db.get(Person, account.person_id)
                person.first_name, person.last_name = first, last
                account.ui_language = 'de'
            db.commit()
            account = db.get(UserAccount, needs_password)
            account.must_change_password = True
            person = db.get(Person, account.person_id)
            person.first_name, person.last_name = 'Kim', 'Erstpasswort'
            db.commit()
        fixture.app.config['MAKERLAB_CONFIG']['account_mail']['transport'] = 'disabled'
        fixture.app.run(host='127.0.0.1', port=8772, debug=False, use_reloader=False)
    finally:
        fixture.doCleanups()


if __name__ == '__main__':
    main()

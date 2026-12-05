"""Loopback-only avatar/address fixture; synthetic accounts, no mail delivery."""
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1]/"tests")]
from sqlalchemy.orm import Session
from test_accounts import AccountsTest
from makerlab_pass.models import Person, UserAccount


def main():
    fixture = AccountsTest()
    fixture.setUp()
    try:
        user, staff, stranger = fixture.add_account(), fixture.add_account('staff'), fixture.add_account()
        with Session(fixture.engine) as db:
            for identifier, first, last in ((fixture.admin_id, 'Robin', 'Admin'),
                    (user, 'Alex', 'Example'), (staff, 'Sam', 'Staff'), (stranger, 'Dana', 'Other')):
                account = db.get(UserAccount, identifier)
                person = db.get(Person, account.person_id)
                person.first_name, person.last_name = first, last
                account.ui_language = 'de'
            db.commit()
        fixture.app.config['MAKERLAB_CONFIG']['account_mail']['transport'] = 'disabled'
        fixture.app.run(host='127.0.0.1', port=8770, use_reloader=False, debug=False)
    finally:
        fixture.doCleanups()


if __name__ == '__main__':
    main()

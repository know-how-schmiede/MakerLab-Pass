"""Synthetic account states for explaining unavailable chat actions; loopback only."""
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1]/"tests")]
from sqlalchemy.orm import Session
from test_chat import ChatTest
from makerlab_pass.models import Person, UserAccount, utc_now


def main():
    fixture = ChatTest()
    fixture.setUp()
    try:
        cases = [
            (fixture.add_account(verified=False), 'Pat', 'First password', True, True),
            (fixture.add_account(verified=False), 'Alex', 'Ready', True, False),
            (fixture.add_account('hiwi',verified=False), 'Sam', 'First password', True, True),
            (fixture.add_account(status='pending'), 'Case', 'Approval', False, False),
            (fixture.add_account(status='blocked'), 'Case', 'Blocked', False, False),
            (fixture.add_account(verified=False), 'Case', 'Email', False, False),
        ]
        with Session(fixture.engine) as db:
            admin = db.get(UserAccount, fixture.admin_id)
            person = db.get(Person, admin.person_id)
            person.first_name, person.last_name = 'Robin', 'Admin'
            for identifier, first, last, provisioned, initial in cases:
                account = db.get(UserAccount, identifier)
                account.admin_provisioned_at = utc_now() if provisioned else None
                account.must_change_password = initial
                person = db.get(Person, account.person_id)
                person.first_name, person.last_name = first, last
            db.commit()
        fixture.app.run(host='127.0.0.1', port=8768, use_reloader=False, debug=False)
    finally:
        fixture.doCleanups()


if __name__ == '__main__':
    main()

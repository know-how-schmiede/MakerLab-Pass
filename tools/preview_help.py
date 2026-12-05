"""Loopback-only first-steps/help fixture; synthetic accounts, no mail delivery."""
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1]/"tests")]
from sqlalchemy.orm import Session
from test_accounts import AccountsTest
from makerlab_pass.models import Person, UserAccount, utc_now


def main():
    fixture = AccountsTest()
    fixture.setUp()
    try:
        user = fixture.add_account()
        pending = fixture.add_account(status='pending', verified=False)
        forced = fixture.add_account()
        with Session(fixture.engine) as db:
            for identifier, first, last in ((fixture.admin_id,'Robin','Admin'), (user,'Alex','Example'),
                    (pending,'Pending','Example'), (forced,'Initial','Example')):
                account = db.get(UserAccount,identifier)
                person = db.get(Person,account.person_id)
                person.first_name,person.last_name = first,last
            account = db.get(UserAccount,forced)
            account.must_change_password = True
            account.admin_provisioned_at = utc_now()
            db.commit()
        fixture.app.config['MAKERLAB_CONFIG']['account_mail']['transport'] = 'disabled'
        fixture.app.run(host='127.0.0.1', port=8773, use_reloader=False, debug=False)
    finally:
        fixture.doCleanups()


if __name__ == '__main__':
    main()

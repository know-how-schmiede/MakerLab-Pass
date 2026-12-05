"""Loopback-only legal Markdown/footer fixture with synthetic data and no mail."""
from pathlib import Path
import json
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1]/"tests")]
from sqlalchemy.orm import Session
from test_accounts import AccountsTest
from makerlab_pass.models import Person, SystemSetting, UserAccount
from makerlab_pass.webpage import KEY


def main():
    fixture = AccountsTest()
    fixture.setUp()
    try:
        user = fixture.add_account()
        with Session(fixture.engine) as db:
            for identifier, first, last in ((fixture.admin_id, 'Robin', 'Admin'), (user, 'Alex', 'Example')):
                account = db.get(UserAccount, identifier)
                person = db.get(Person, account.person_id)
                person.first_name, person.last_name = first, last
                account.ui_language = 'de'
            db.add(SystemSetting(key=KEY, value_json=json.dumps(dict(
                makerlab_url='https://makerlab.example.org/',
                imprint_url='https://makerlab.example.org/imprint',
                privacy_url='https://makerlab.example.org/privacy'))))
            db.commit()
        fixture.app.config['MAKERLAB_CONFIG']['account_mail']['transport'] = 'disabled'
        fixture.app.run(host='127.0.0.1', port=8771, use_reloader=False, debug=False)
    finally:
        fixture.doCleanups()


if __name__ == '__main__':
    main()

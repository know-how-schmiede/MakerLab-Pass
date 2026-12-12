"""Loopback-only log settings fixture, synthetic identities and isolated storage."""
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / 'tests')]
from sqlalchemy.orm import Session
from test_accounts import AccountsTest
from makerlab_pass.activity_log import process_logs
from makerlab_pass.models import UserAccount


def main():
    fixture = AccountsTest()
    fixture.setUp()
    try:
        fixture.add_account('admin')
        fixture.add_account()
        with Session(fixture.engine) as db:
            db.get(UserAccount, fixture.admin_id).ui_language = 'de'
            db.commit()
        fixture.login()
        fixture.post('/logout')
        process_logs(fixture.engine, fixture.config)
        fixture.app.run(host='127.0.0.1', port=8770, use_reloader=False, debug=False)
    finally:
        fixture.doCleanups()


if __name__ == '__main__':
    main()

"""Loopback fixture with synthetic cards, users and no real reader or mail."""
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1]/'tests')]
from sqlalchemy.orm import Session
from test_nfc_enrollment import NfcEnrollmentTest
from makerlab_pass.models import UserAccount, Person


def main():
    fixture=NfcEnrollmentTest()
    fixture.setUp()
    try:
        student=fixture.add_account()
        employee=fixture.add_account('staff')
        fixture.card(student)
        fixture.card(employee,'11223344')
        fixture.card(employee,'AABBCCDD')
        with Session(fixture.engine) as db:
            for identifier,first,last,group in ((fixture.admin_id,'Robin','Verwaltung','employee'),
                (student,'Alex','Studium','student'),(employee,'Sam','Team','employee')):
                account=db.get(UserAccount,identifier)
                person=db.get(Person,account.person_id)
                person.first_name,person.last_name,person.person_group=first,last,group
                account.ui_language='de'
            db.commit()
        fixture.app.config['MAKERLAB_CONFIG']['account_mail']['transport']='disabled'
        # A synthetic LAN origin exercises HTTP policy; the fixture still listens only on loopback.
        fixture.app.config['MAKERLAB_CONFIG']['public_url']=(
            'http://192.168.10.20:8080' if '--http-test-fixture' in sys.argv else 'http://127.0.0.1:8772')
        fixture.app.run(host='127.0.0.1',port=8772,debug=False,use_reloader=False)
    finally:
        fixture.doCleanups()


if __name__=='__main__':
    main()

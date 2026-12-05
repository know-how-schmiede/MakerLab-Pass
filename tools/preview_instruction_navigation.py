"""Loopback-only instruction navigation fixture with synthetic users and no mail."""
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1]/"tests")]
from sqlalchemy.orm import Session
from test_training_pdf import PdfTrainingTest
from makerlab_pass.models import Person, UserAccount
from makerlab_pass.training_models import TrainingVersion


def main():
    fixture = PdfTrainingTest()
    fixture.setUp()
    try:
        course = fixture.pdf_course()
        user = fixture.add_account()
        with Session(fixture.engine) as db:
            db.get(TrainingVersion, course['version']).title = 'Einweisung – synthetischer Test'
            for identifier, first, last in ((fixture.admin_id, 'Robin', 'Admin'), (user, 'Alex', 'Example')):
                account = db.get(UserAccount, identifier)
                person = db.get(Person, account.person_id)
                person.first_name, person.last_name = first, last
                account.ui_language = 'de'
            db.commit()
        fixture.app.config['MAKERLAB_CONFIG']['account_mail']['transport'] = 'disabled'
        fixture.app.run(host='127.0.0.1', port=8772, use_reloader=False, debug=False)
    finally:
        fixture.doCleanups()


if __name__ == '__main__':
    main()

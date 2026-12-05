"""Loopback-only temporary interface-language fixture; no real mail or accounts."""
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1]/"tests")]
from sqlalchemy.orm import Session
from test_chat import ChatTest
from test_training import TrainingTest
from makerlab_pass.models import Person, UserAccount
from makerlab_pass.training_models import TrainingVersion


def main():
    fixture = ChatTest()
    fixture.setUp()
    try:
        conversation = fixture.conversation(body="Could you explain the safety training?")
        fixture.login()
        fixture.send(conversation, body="Your English chat text stays unchanged.")
        course = TrainingTest.setup_course(fixture, quiz=False, practice=False, staff=False, status="draft")
        response = TrainingTest.upload_pdf(fixture, course['version'])
        assert response.status_code == 302, response.text
        with Session(fixture.engine) as db:
            db.get(TrainingVersion, course['version']).status = 'published'
            for identifier, first, last in ((fixture.admin_id, 'Robin', 'Admin'),
                                            (fixture.participant, 'Alex', 'Example')):
                person = db.get(Person, db.get(UserAccount, identifier).person_id)
                person.first_name, person.last_name = first, last
            db.commit()
        fixture.app.run(host="127.0.0.1", port=8767, use_reloader=False, debug=False)
    finally:
        fixture.doCleanups()


if __name__ == '__main__':
    main()

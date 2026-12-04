"""Loopback-only temporary chat fixture for browser checks; no SMTP."""
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1]/"tests")]
from sqlalchemy.orm import Session
from test_chat import ChatTest
from makerlab_pass.models import Person, UserAccount


def main():
    fixture=ChatTest();fixture.setUp()
    conversation=fixture.conversation(body="Can you help me arrange my practical instruction?")
    staff=fixture.add_account("staff")
    fixture.login()
    fixture.send(conversation,body="Yes. Please suggest a suitable time for your visit.")
    fixture.login(staff)
    fixture.send(conversation,body="I can take over your practical instruction on Tuesday. We all see the same history here.")
    with Session(fixture.engine) as db:
        db.get(Person,db.get(UserAccount,fixture.admin_id).person_id).first_name="Robin"
        db.get(Person,db.get(UserAccount,fixture.admin_id).person_id).last_name="Admin"
        db.get(Person,db.get(UserAccount,staff).person_id).first_name="Sam"
        db.get(Person,db.get(UserAccount,staff).person_id).last_name="Staff"
        db.get(Person,db.get(UserAccount,fixture.participant).person_id).first_name="Alex"
        db.get(Person,db.get(UserAccount,fixture.participant).person_id).last_name="Example"
        db.commit()
    fixture.configure(delay=60)
    try:
        fixture.app.run(host="127.0.0.1",port=8766,use_reloader=False,debug=False)
    finally:
        fixture.doCleanups()


if __name__ == "__main__":
    main()

"""Loopback fixture for individual admin-message and shared participant reads."""
from pathlib import Path
import sys

sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parents[1]/'tests')]
from sqlalchemy.orm import Session
from test_admin_chat_reads import AdminChatReadsTest
from makerlab_pass.models import Person, UserAccount


def main():
    fixture=AdminChatReadsTest()
    fixture.setUp()
    try:
        fixture.thread('admin')  # Author 2, readers 1 and 3, conversation/message 1.
        author=fixture.participant
        other=fixture.other
        fixture.participant=fixture.add_account()
        participant=fixture.participant
        fixture.conversation(body='Synthetic participant question: shared team read status.')
        with Session(fixture.engine) as db:
            for identifier,first,last in ((fixture.admin_id,'Robin','Reader'),(author,'Alex','Admin'),
                                           (other,'Sam','Reader'),(participant,'Casey','Participant')):
                account=db.get(UserAccount,identifier)
                person=db.get(Person,account.person_id)
                person.first_name,person.last_name=first,last
                account.ui_language='de'
            db.commit()
        fixture.app.config['MAKERLAB_CONFIG']['account_mail']['transport']='disabled'
        fixture.app.run(host='127.0.0.1',port=8771,use_reloader=False,debug=False)
    finally:
        fixture.doCleanups()


if __name__=='__main__':
    main()

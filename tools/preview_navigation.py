"""Loopback navigation fixture with personal/team chats and synthetic roles."""
from pathlib import Path
import sys

sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parents[1]/'tests')]
from sqlalchemy.orm import Session
from test_navigation_groups import NavigationGroupsTest
from makerlab_pass.models import Person, UserAccount


def main():
    fixture=NavigationGroupsTest()
    fixture.setUp()
    try:
        participant=fixture.add_account()
        staff=fixture.add_account('staff')
        other_admin=fixture.add_account('system_admin')
        fixture.participant=participant
        team_conversation=fixture.conversation(body='Synthetic participant question for the team.')
        fixture.participant=fixture.admin_id
        own_conversation=fixture.conversation(body='Synthetic personal admin question.')
        fixture.login(other_admin)
        fixture.send(own_conversation,body='Synthetic reply for your personal question.')
        fixture.login()
        fixture.send(team_conversation,body='Synthetic team reply to the participant.')
        with Session(fixture.engine) as db:
            for identifier,first,last in ((fixture.admin_id,'Robin','Admin'),(participant,'Alex','Example'),
                                           (staff,'Sam','Staff'),(other_admin,'Casey','Admin')):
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

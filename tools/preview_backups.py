"""Two loopback installations with synthetic backup/Hiwi data; no SMTP."""
from pathlib import Path
import sys
from threading import Thread

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / 'tests')]
from sqlalchemy.orm import Session
from werkzeug.serving import make_server
from test_accounts import AccountsTest
from test_personal_instruction import PersonalInstructionTest
from test_chat import ChatTest
from makerlab_pass.backups import export_backup
from makerlab_pass.models import Person, PostalAddress, UserAccount


def main():
    source = PersonalInstructionTest()
    source.setUp()
    target = AccountsTest()
    target.setUp()
    server = None
    try:
        hiwi = source.add_account('hiwi')
        course = source.course(language='de')
        person_id, attempt = source.start(course)
        source.read(course, attempt)
        proof = source.setup_course(code='synthetic-proof', language='de', quiz=False, practice=False, staff=False)
        _, finished = source.start(proof, person_id)
        source.read(proof, finished)
        source.participant = person_id
        ChatTest.conversation(source, body='Synthetische Frage zur Einweisung.')
        with Session(source.engine) as db:
            for identifier, first, last in ((source.admin_id, 'Robin', 'Admin'), (hiwi, 'Kim', 'Hiwi'), (person_id, 'PRIVATE-FIRST', 'PRIVATE-LAST')):
                account = db.get(UserAccount, identifier)
                person = db.get(Person, account.person_id)
                person.first_name, person.last_name = first, last
                account.ui_language = 'de'
            db.add(PostalAddress(person_id=db.get(UserAccount, person_id).person_id, street_address='PRIVATE-STREET'))
            db.commit()
        with Session(target.engine) as db:
            db.get(UserAccount, target.admin_id).ui_language = 'de'
            db.commit()
        source.app.config['MAKERLAB_CONFIG']['account_mail']['transport'] = 'disabled'
        target.app.config['MAKERLAB_CONFIG']['account_mail']['transport'] = 'disabled'
        source.app.jinja_env.auto_reload = target.app.jinja_env.auto_reload = True
        destination = Path(__file__).resolve().parents[1] / '.test-artifacts/v0610-browser-backup.zip'
        with destination.open('w+b') as output:
            export_backup(source.config, output)
        server = make_server('127.0.0.1', 8791, target.app)
        Thread(target=server.serve_forever, daemon=True).start()
        source.app.run(host='127.0.0.1', port=8790, debug=False, use_reloader=False)
    finally:
        if server:
            server.shutdown()
            server.server_close()
        target.doCleanups()
        source.doCleanups()


if __name__ == '__main__':
    main()

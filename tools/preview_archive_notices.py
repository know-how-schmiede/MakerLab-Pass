"""Loopback archive workflow with synthetic participants and disabled mail."""
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1]/"tests")]
from sqlalchemy.orm import Session
from test_archive_notices import ArchiveNoticesTest
from makerlab_pass.models import Person, UserAccount
from makerlab_pass.training_models import TrainingPage, TrainingVersion


def main():
    fixture=ArchiveNoticesTest()
    fixture.setUp()
    try:
        course=fixture.setup_course(code='synthetic-safety',language='de',quiz=False,practice=False,staff=False)
        completed=fixture.add_account()
        _,attempt=fixture.start(course,completed)
        fixture.read(course,attempt)
        pending=fixture.add_account()
        fixture.start(course,pending)
        replacement=fixture.replacement(course)
        legacy=fixture.setup_course(code='older-instruction',language='de',quiz=False,practice=False,staff=False)
        fixture.start(legacy,pending)
        with Session(fixture.engine) as db:
            db.get(TrainingVersion,course['version']).title='Sicherheit im MakerLab'
            updated=db.get(TrainingVersion,replacement['version'])
            updated.title='Sicherheit im MakerLab – aktuelle Fassung'
            updated.language_code='de'
            db.add(TrainingPage(training_version_id=updated.id,position=1,title='Updated safety content',
                content='Synthetic revised instruction. Read and confirm explicitly.',is_required=True))
            older=db.get(TrainingVersion,legacy['version'])
            older.title='Ältere Einweisung ohne Ersatzfassung'
            older.status='archived'
            for identifier,first,last in ((fixture.admin_id,'Robin','Admin'),(completed,'Alex','Example'),(pending,'Sam','Example')):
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

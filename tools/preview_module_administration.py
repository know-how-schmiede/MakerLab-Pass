"""Loopback-only module administration with synthetic versions and no mail."""
from pathlib import Path
import json
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "tests")]
from sqlalchemy.orm import Session
from test_training import TrainingTest
from makerlab_pass.models import AuditEvent, Person, UserAccount
from makerlab_pass.training_models import Training, TrainingVersion


def main(filters=False):
    fixture = TrainingTest()
    fixture.setUp()
    try:
        published = fixture.setup_course(code='general-safety', language='de', status='published')
        draft = fixture.setup_course(code='general-safety', language='en', status='draft')
        archived = fixture.setup_course(code='archived-module', status='archived')
        user = fixture.add_account()
        with Session(fixture.engine) as db:
            db.get(TrainingVersion, published['version']).title = 'Allgemeine Sicherheit'
            db.get(TrainingVersion, draft['version']).title = 'General safety'
            db.get(Training, archived['module']).status = 'archived'
            for course in (published, draft, archived):
                db.add(AuditEvent(action='training.created', created_at='2026-12-06T09:30:00+00:00',
                    changes_json=json.dumps({'training_id': course['module'], 'version_id': course['version']})))
            if filters:
                for number, status, title in ((2, 'draft', 'General safety advanced'),
                                               (10, 'published', 'General safety revised')):
                    version = TrainingVersion(training_id=draft['module'], language_code='en',
                        version_number=number, title=title, validity_days=365, status=status)
                    db.add(version)
                    db.flush()
                    db.add(AuditEvent(action='training.created', created_at='2026-12-05T09:30:00+00:00',
                        changes_json=json.dumps({'training_id': draft['module'], 'version_id': version.id})))
            for identifier, first, last in ((fixture.admin_id, 'Robin', 'Admin'), (user, 'Alex', 'Example')):
                account = db.get(UserAccount, identifier)
                person = db.get(Person, account.person_id)
                person.first_name, person.last_name = first, last
                account.ui_language = 'de'
            db.commit()
        fixture.app.config['MAKERLAB_CONFIG']['account_mail']['transport'] = 'disabled'
        fixture.app.run(host='127.0.0.1', port=8771, use_reloader=False, debug=False)
    finally:
        fixture.doCleanups()


if __name__ == '__main__':
    main(filters='--filters' in sys.argv)

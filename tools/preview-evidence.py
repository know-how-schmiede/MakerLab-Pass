"""Isolated synthetic 0.4.0 browser fixture. SMTP is replaced; no real mail is sent."""
from datetime import timedelta
from pathlib import Path
import sys
import threading

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "tests")]
from sqlalchemy.orm import Session
from test_training import TrainingTest
from makerlab_pass import notifications
from makerlab_pass.certificate_models import Activity, ActivityRequirement
from makerlab_pass.training import today
from makerlab_pass.training_models import Training, TrainingRecord, TrainingVersion


def main():
    fixture = TrainingTest()
    fixture.setUp()
    participant = fixture.add_account()
    course = fixture.setup_course(code="external", quiz=False, practice=False, staff=False)
    expiring = fixture.setup_course(code="expiring", quiz=False, practice=False, staff=False)
    with Session(fixture.engine) as db:
        module = db.get(Training, course["module"])
        module.external_certificates_allowed = True
        module.external_requires_practice = True
        db.get(TrainingVersion, course["version"]).title = "External certificate training"
        db.get(TrainingVersion, expiring["version"]).title = "Expiring synthetic training"
        activity = Activity(name="Synthetic equipment use", equipment="Test equipment", usage_mode="supervised")
        db.add(activity)
        db.flush()
        db.add(ActivityRequirement(activity_id=activity.id, training_id=course["module"]))
        db.add(TrainingRecord(person_id=participant, training_id=expiring["module"],
            training_version_id=expiring["version"], completion_type="in_person",
            completed_on=today()-timedelta(days=30), expires_on=today()+timedelta(days=5)))
        db.commit()
    notifications.smtp_deliver = lambda *_args: None
    stop = threading.Event()
    def worker():
        while not stop.wait(.25):
            notifications.prepare_reminders(fixture.engine, fixture.config)
            notifications.send_outbox(fixture.engine, fixture.config)
    thread = threading.Thread(target=worker, daemon=True)
    thread.start()
    print(f"Synthetic admin: test-1@hs-pforzheim.de; participant: test-{participant}@hs-pforzheim.de; SMTP simulated.", flush=True)
    try:
        fixture.app.run(host="127.0.0.1", port=8774, debug=False, use_reloader=False)
    finally:
        stop.set()
        thread.join(timeout=25)
        fixture.doCleanups()


if __name__ == "__main__":
    main()

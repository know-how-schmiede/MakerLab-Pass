"""Synthetic TLS preview gateway for browser QA; never a deployment proxy."""
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import ssl
import sys
import threading
from urllib.parse import quote

sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parents[1]/'tests')]
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from sqlalchemy.orm import Session
from werkzeug.serving import make_server, WSGIRequestHandler
from test_stations import StationTest
from test_terminal_tls import issue
from makerlab_pass.certificate_models import Certificate
from makerlab_pass.station_models import Station, Visit
from makerlab_pass.training_models import TrainingAttempt, TrainingAssignment


def main():
    fixture=StationTest();fixture.setUp()
    course=fixture.setup_course(quiz=False,practice=True,staff=False)
    with Session(fixture.engine) as db:
        station=db.get(Station,fixture.station_id);station.display_seconds=60;station.staff_idle_seconds=30
        db.add(TrainingAssignment(person_id=fixture.participant,training_id=course['module']))
        db.add(TrainingAttempt(person_id=fixture.participant,training_version_id=course['version'],reading_confirmed_at='synthetic'))
        db.add(Certificate(person_id=fixture.participant,training_version_id=course['version'],filename='synthetic.pdf',
            data=Path('tests/fixtures/training-reading-two-pages.pdf').read_bytes(),sha256='synthetic',requires_practice=True))
        current=int(datetime.now(timezone.utc).timestamp())
        db.add(Visit(person_id=fixture.participant,arrived_at=current-7200,departed_at=current-3600,person_group_at_arrival='student'))
        db.commit()
    ca_key=ec.generate_private_key(ec.SECP256R1());ca=issue('Synthetic preview CA',ca_key,None,ca_key,ca=True)
    key=ec.generate_private_key(ec.SECP256R1());certificate=issue('Synthetic preview server',key,ca.subject,ca_key,server=True)
    (fixture.directory/'server.pem').write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
    (fixture.directory/'server.key').write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    Path('.local/station-preview-ca.pem').write_bytes(ca.public_bytes(serialization.Encoding.PEM))
    class PortalGateway(WSGIRequestHandler):
        def make_environ(self):
            environment=super().make_environ();environment['HTTP_X_REAL_IP']='192.168.10.2'
            environment['HTTP_HOST']='portal.example.edu'
            return environment
        def log(self,*_args,**_kwargs):pass
    class TerminalGateway(WSGIRequestHandler):
        # This synthetic adapter asserts a fixture identity for the browser.
        # Real mTLS is independently tested in test_terminal_tls.py.
        def make_environ(self):
            environment=super().make_environ()
            environment['HTTP_HOST']='terminal.example.edu'
            environment['HTTP_X_MAKERLAB_CLIENT_VERIFY']='SUCCESS'
            environment['HTTP_X_MAKERLAB_CLIENT_CERT']=quote(fixture.pem)
            environment['HTTP_X_FORWARDED_PROTO']='https'
            if environment.get('HTTP_ORIGIN')=='https://127.0.0.1:8778':
                environment['HTTP_ORIGIN']='https://terminal.example.edu'
            return environment
        def log(self,*_args,**_kwargs):pass
    context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);context.load_cert_chain(fixture.directory/'server.pem',fixture.directory/'server.key')
    portal=make_server('127.0.0.1',8777,fixture.app,ssl_context=context,request_handler=PortalGateway,threaded=True)
    terminal=make_server('127.0.0.1',8778,fixture.terminal,ssl_context=context,request_handler=TerminalGateway,threaded=True)
    thread=threading.Thread(target=portal.serve_forever,daemon=True);thread.start()
    print('Synthetic portal https://127.0.0.1:8777; terminal https://127.0.0.1:8778; fixture device identity only.',flush=True)
    try:terminal.serve_forever()
    finally:
        terminal.server_close();portal.shutdown();portal.server_close();thread.join(timeout=3);fixture.doCleanups()


if __name__=='__main__':main()

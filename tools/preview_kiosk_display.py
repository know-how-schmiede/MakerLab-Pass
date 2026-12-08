"""Synthetic local card-presence fixture; never opens a physical reader."""
from pathlib import Path
import json
import sys
import threading
from http.server import ThreadingHTTPServer

sys.path[:0]=[str(Path(__file__).resolve().parents[1]),str(Path(__file__).resolve().parents[1]/'tests')]
from sqlalchemy.orm import Session
from test_kiosk_display import KioskDisplayTest
from makerlab_pass.models import UserAccount,Person
from tools.kiosk_reader import DisplayWorker,DisplayState,handler_for
from tools.nfc_errors import ReaderError

CONTROL=Path('.local/terminal-display-preview.json')


def control():
    try:
        return json.loads(CONTROL.read_text(encoding='utf-8'))
    except (OSError,ValueError):
        return {}


def main():
    fixture=KioskDisplayTest();fixture.setUp()
    stop=threading.Event()
    try:
        person_id=fixture.add_account();fixture.card(person_id)
        with Session(fixture.engine) as db:
            person=db.get(Person,db.get(UserAccount,person_id).person_id)
            person.first_name,person.last_name='Alex','Beispiel'
            db.commit()
        fixture.enable();station=fixture.station();key=fixture.key(station)
        CONTROL.parent.mkdir(exist_ok=True)
        CONTROL.write_text('{}',encoding='utf-8')

        class Backend:
            def readers(self):return ['Synthetic reader']
            def read(self,_reader):
                data=control()
                if data.get('reader_error'):raise ReaderError('Synthetic reader unavailable')
                return data.get('uid')

        class Client:
            def lookup(self,uid):
                if control().get('network_error'):raise ConnectionError()
                response=fixture.lookup(key,uid)
                if response.status_code!=200:raise ValueError()
                return response.json.get('name') if response.json['state']=='person' else None

        state=DisplayState();worker=DisplayWorker(Backend(),'Synthetic reader',Client(),state)
        threading.Thread(target=worker.run,args=(stop,),daemon=True).start()
        server=ThreadingHTTPServer(('127.0.0.1',8810),handler_for(state,8810))
        print('Synthetic terminal fixture: http://127.0.0.1:8810',flush=True)
        try:server.serve_forever()
        finally:server.server_close()
    finally:
        stop.set();fixture.doCleanups()


if __name__=='__main__':
    main()

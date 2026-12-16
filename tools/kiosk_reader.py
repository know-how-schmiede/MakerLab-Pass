"""Local-only terminal display and PC/SC worker for the approved private HTTP test."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from dataclasses import dataclass
import argparse
import json
from pathlib import Path
import re
import signal
import sys
import threading
import time
import tomllib

if __package__ in (None,''):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from tools.nfc_enrollment import EnrollmentClient
from tools.nfc_errors import ReaderError
from tools.nfc_reader import PcscBackend, select_reader
from version import __version__

ROOT=Path(__file__).resolve().parents[1]
INITIAL_PASSWORD_NOTICE='Bitte zuerst im MakerLab-Pass-Portal anmelden und das Startpasswort ändern.'


@dataclass(frozen=True)
class DisplayNotice:
    message: str


@dataclass(frozen=True)
class DisplayPerson:
    name: str
    completed: tuple[str, ...] | None = None
    pending: tuple[str, ...] | None = None


class DisplayState:
    def __init__(self,clock=time.monotonic):
        self.lock=threading.Lock()
        self.clock=clock
        self.name=None
        self.trainings=None
        self.notice=None
        self.deadline=0
        self.reader_ready=False
        self.server_ready=False

    def clear(self):
        with self.lock:
            self.name,self.deadline=None,0
            self.trainings=None
            self.notice=None

    def offer(self,person,sampled_at):
        if isinstance(person,str):
            person=DisplayPerson(person)
        with self.lock:
            if isinstance(person,DisplayNotice):
                self.name,self.trainings,self.notice=None,None,person.message
            else:
                self.name,self.notice=person.name,None
                self.trainings=({'completed':list(person.completed),'pending':list(person.pending)}
                                if person.completed is not None and person.pending is not None else None)
            self.deadline=sampled_at+3

    def snapshot(self):
        with self.lock:
            remaining=max(0,self.deadline-self.clock())
            if not remaining:
                self.name=None
                self.trainings=None
                self.notice=None
            result={'state':'notice' if self.notice else ('person' if self.name else 'idle'),'name':self.name or '',
                    'trainings':({'completed':list(self.trainings['completed']),
                                  'pending':list(self.trainings['pending'])} if self.trainings else None),
                    'lease_ms':int(remaining*1000) if self.name or self.notice else 0}
            if self.notice:
                result['notice']=self.notice
            return result


class DisplayClient(EnrollmentClient):
    def __init__(self,config):
        if not config.get('portal_url') or not re.fullmatch(r'[A-Za-z0-9_-]{43}',config.get('station_key','')):
            raise ReaderError('Portaladresse und gueltiger eigener Stationsschluessel sind erforderlich.')
        super().__init__(config['portal_url'],http_test=config.get('http_test') is True)
        self.token=config['station_key']

    def lookup(self,uid):
        response=self.call('/api/kiosk-display/scan',{'uid':uid})
        if response.get('state')=='idle':
            return None
        if response.get('state')=='notice':
            if response.get('code')!='initial_password_change_required':
                raise ReaderError('Unbekannter Terminalhinweis; Anzeige bleibt beim Logo.')
            return DisplayNotice(INITIAL_PASSWORD_NOTICE)
        if response.get('state')!='person' or not isinstance(response.get('name'),str) or not 1<=len(response['name'])<=201:
            raise ReaderError('Ungueltige Terminalantwort; Anzeige bleibt beim Logo.')
        trainings=response.get('trainings')
        if trainings is None:
            # Older backends can still show the name, but cannot claim an empty catalog.
            return DisplayPerson(response['name'])
        if (not isinstance(trainings,dict) or set(trainings)!={'completed','pending'}
            or any(not isinstance(trainings[key],list) or any(
                not isinstance(title,str) or not 1<=len(title)<=160 for title in trainings[key])
                for key in ('completed','pending'))):
            raise ReaderError('Ungueltige Einweisungsantwort; Anzeige bleibt beim Logo.')
        return DisplayPerson(response['name'],tuple(trainings['completed']),tuple(trainings['pending']))


class DisplayWorker:
    def __init__(self,backend,name,client,state,report=print,clock=time.monotonic):
        self.backend,self.reader_name,self.client,self.state=backend,name,client,state
        self.report,self.clock=report,clock
        self.last_uid=None
        self.refreshed=float('-inf')
        self.last_error=None

    def read(self):
        return self.backend.read(select_reader(self.backend.readers(),self.reader_name))

    def step(self):
        sampled=self.clock()
        try:
            uid=self.read()
            self.state.reader_ready=True
        except ReaderError as error:
            self.state.reader_ready=False
            self.last_uid=None
            self.state.clear()
            if str(error)!=self.last_error:
                self.report(str(error))
                self.last_error=str(error)
            return
        if uid is None:
            self.last_uid=None
            self.state.clear()
            self.last_error=None
            return
        changed=uid!=self.last_uid
        if changed:
            self.last_uid=uid
            self.state.clear()
        if not changed and sampled-self.refreshed<1:
            return
        self.refreshed=sampled
        try:
            person=self.client.lookup(uid)
            self.state.server_ready=True
            # A delayed response must not display a card removed or exchanged in flight.
            if self.read()!=uid or self.clock()-sampled>=3:
                self.state.clear()
                self.last_uid=None
                return
            if person:
                self.state.offer(person,sampled)
            else:
                self.state.clear()
            self.last_error=None
        except (OSError,ValueError,KeyError,TypeError):
            self.state.server_ready=False
            self.state.clear()
            if self.last_error!='server':
                self.report('Server oder Kartenverbindung nicht verfuegbar. Logoanzeige aktiv; keine Buchung.')
                self.last_error='server'

    def run(self,stop):
        while not stop.is_set():
            self.step()
            stop.wait(0.25)
        self.state.clear()


def handler_for(state,port,assets=ROOT/'kiosk',logo=ROOT/'images'/'MakerLab Pass mit NFC-Hexagon-1.png'):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*_args):
            pass

        def do_GET(self):
            if self.headers.get('Host') not in (f'127.0.0.1:{port}',f'localhost:{port}'):
                self.send_error(403)
                return
            files={'/':(assets/'display.html','text/html; charset=utf-8'),
                   '/display.js':(assets/'display.js','text/javascript; charset=utf-8'),
                   '/display.css':(assets/'display.css','text/css; charset=utf-8'),'/logo.png':(logo,'image/png'),
                   '/images/MakerLab%20Pass%20mit%20NFC-Hexagon-1.png':(logo,'image/png')}
            if self.path=='/state':
                body=json.dumps(state.snapshot(),ensure_ascii=False).encode()
                content_type='application/json'
            elif self.path=='/health':
                body=json.dumps({'version':__version__,'reader_ready':state.reader_ready,
                                 'server_ready':state.server_ready}).encode()
                content_type='application/json'
            elif self.path in files:
                path,content_type=files[self.path]
                try:
                    body=path.read_bytes()
                    if self.path=='/':
                        body=body.replace(b'__VERSION__',__version__.encode())
                except OSError:
                    self.send_error(503)
                    return
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header('Content-Type',content_type)
            self.send_header('Content-Length',str(len(body)))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Referrer-Policy','no-referrer')
            self.send_header('Content-Security-Policy',"default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(body)

    return Handler


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',required=True)
    args=parser.parse_args(argv)
    with open(args.config,'rb') as source:
        config=tomllib.load(source)
    name=config.get('reader','')
    port=config.get('display_port',8765)
    if not isinstance(name,str) or not name or type(port) is not int or not 1024<=port<=65535:
        raise ReaderError('Exakten kontaktlosen Readernamen und gueltigen lokalen Anzeigeport konfigurieren.')
    state=DisplayState()
    worker=DisplayWorker(PcscBackend(),name,DisplayClient(config),state,lambda message:print(message,flush=True))
    stop=threading.Event()
    thread=threading.Thread(target=worker.run,args=(stop,),daemon=True)
    server=ThreadingHTTPServer(('127.0.0.1',port),handler_for(state,port))
    server.daemon_threads=True
    def finish(*_args):
        stop.set()
        raise KeyboardInterrupt()
    signal.signal(signal.SIGTERM,finish)
    thread.start()
    print(f'MakerLab Pass {__version__}: lokale Terminalanzeige auf 127.0.0.1:{port}; keine automatische Buchung.',flush=True)
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        state.clear()
        server.server_close()
        thread.join(timeout=6)


if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError,TypeError):
        sys.exit('Terminalreader konnte nicht starten. Lokale Konfiguration, PC/SC und Anzeigeport pruefen; keine Geheimnisse protokollieren.')

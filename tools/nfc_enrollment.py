"""Outbound-only reader enrollment client. No listener or portal password on the PC."""
import ipaddress
import json
import ssl
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPSHandler, HTTPRedirectHandler, Request

from tools.nfc_errors import ReaderError
from tools.nfc_reader import select_reader


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ReaderError('Reader-Anfragen duerfen nicht umgeleitet werden. Portaladresse pruefen.')


class EnrollmentClient:
    def __init__(self, origin, ca_bundle=None, local_test=False, http_test=False):
        url = urlsplit(origin)
        if (not url.hostname or url.username or url.password or url.path or url.query or url.fragment
                or url.scheme not in ('http', 'https') or (url.port is not None and not 1 <= url.port <= 65535)):
            raise ReaderError('Explizite Portaladresse ohne Pfad oder Zugangsdaten angeben.')
        try:
            address = ipaddress.IPv4Address(url.hostname)
            loopback = address.is_loopback
            private = any(address in ipaddress.IPv4Network(network)
                for network in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '127.0.0.0/8'))
        except ValueError:
            loopback, private = False, False
        if url.scheme != 'https' and not ((local_test and loopback) or (http_test and private)):
            raise ReaderError('HTTP-Testbetrieb benoetigt --http-test und eine private IPv4-Portaladresse; sonst HTTPS verwenden.')
        self.origin = origin
        self.http_test = http_test and url.scheme == 'http'
        self.token = None
        self.opener = build_opener(NoRedirect(), HTTPSHandler(context=ssl.create_default_context(cafile=ca_bundle)))

    def call(self, endpoint, body):
        # Identical immediate retry only. Never retain an event for later delivery.
        data = json.dumps(body).encode()
        headers = {'Content-Type': 'application/json', 'X-MakerLab-Enrollment': '1'}
        if self.http_test:
            headers['X-MakerLab-HTTP-Test'] = '1'
        if self.token:
            headers['Authorization'] = 'Bearer ' + self.token
        for attempt in range(2):
            try:
                with self.opener.open(Request(self.origin + endpoint, data=data, headers=headers), timeout=5) as response:
                    result = json.loads(response.read(65536))
                    if not isinstance(result, dict):
                        raise ReaderError('Ungueltige Reader-Antwort.')
                    return result
            except HTTPError:
                raise ReaderError('Readerauftrag abgewiesen. Sitzung, Kopplung und Scanauftrag pruefen; bei Bedarf neu koppeln.') from None
            except (OSError, URLError, ValueError):
                if attempt:
                    raise ConnectionError('Portal nicht erreichbar; keine Zuordnung bestaetigt.') from None

    def pair(self, name):
        response = self.call('/api/nfc-reader/pair', {'name': name})
        self.token = response['token']
        return response['code']


def run_enrollment(backend, name, client, report=print, *, sleep=time.sleep, clock=time.monotonic):
    code = client.pair(name)
    report(f'Reader-Code: {code} (5 Minuten gueltig). Unter NFC-Karten verwalten / Reader verbinden eingeben.')
    report('Karten nur nach gestartetem Scanauftrag auflegen. Beenden mit Strg+C.')
    last_uid, job_id, last_poll, state = None, None, float('-inf'), None
    while True:
        if clock() - last_poll >= 1:
            last_poll = clock()
            try:
                response = client.call('/api/nfc-reader/poll', {})
                job_id = response.get('job_id')
                status = 'Scanauftrag bereit: Karte auflegen.' if job_id else (
                    'Verbunden. Scan im Benutzerkonto starten.' if response['paired'] else 'Warte auf Kopplung im Portal.')
                if status != state:
                    report(status)
                    state = status
            except ConnectionError:
                job_id = None
                if state != 'offline':
                    report('Portal nicht erreichbar. Kein Scan wird zwischengespeichert.')
                    state = 'offline'
        try:
            uid = backend.read(select_reader(backend.readers(), name))
        except ReaderError as error:
            if state != str(error):
                report(str(error))
                state = str(error)
        else:
            if uid is None:
                last_uid = None
            elif uid != last_uid:
                last_uid = uid
                if job_id:
                    current_job, job_id = job_id, None
                    try:
                        client.call('/api/nfc-reader/capture', {'job_id': current_job, 'uid': uid})
                    except (ConnectionError, ReaderError):
                        report('Scan nicht bestaetigt. Karte abheben und einen aktuellen Scanauftrag pruefen. Keine Warteschlange.')
                    else:
                        report('Karte gelesen. Zuordnung im Benutzerkonto pruefen und ausdruecklich speichern.')
        sleep(0.25)

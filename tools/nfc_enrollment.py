"""Outbound-only reader enrollment client. No listener or portal password on the PC."""
import ipaddress
import json
import ssl
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPSHandler, HTTPRedirectHandler, Request

from tools.nfc_errors import ReaderError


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
                raise ReaderError('Readerauftrag abgewiesen. Stationsschluessel, aktive Station und Scanauftrag pruefen.') from None
            except (OSError, URLError, ValueError):
                if attempt:
                    raise ConnectionError('Portal nicht erreichbar; keine Zuordnung bestaetigt.') from None

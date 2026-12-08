"""Read PC/SC NFC UIDs locally or send scans to the existing mTLS terminal API."""
import argparse
from pathlib import Path
import sys
import time
import tomllib

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.terminal_reader import Reader
from tools.nfc_errors import ReaderError
from version import __version__


class PcscBackend:
    def __init__(self):
        try:
            from smartcard.System import readers
            from smartcard.Exceptions import NoCardException, SmartcardException
            from smartcard.pcsc.PCSCExceptions import BaseSCardException
        except ImportError:
            raise ReaderError(
                'PC/SC-Modul fehlt. Reader-Abhaengigkeiten aus '
                'tools/requirements-reader.txt in der lokalen Python-Umgebung installieren.'
            ) from None
        self._readers = readers
        self._no_card = NoCardException
        self._error = (SmartcardException, BaseSCardException)

    def readers(self):
        try:
            return self._readers()
        except self._error as error:
            status = getattr(error, 'hresult', None)
            if isinstance(status, int) and status & 0xFFFFFFFF == 0x8010006A:
                raise ReaderError(
                    'PC/SC-Zugriff verweigert. Unter Linux die Polkit-Regel fuer '
                    'das Readerkonto und die Protokolle von polkit/pcscd pruefen.'
                ) from None
            raise ReaderError(
                'PC/SC nicht verfuegbar. Reader und Smartcard-Dienst pruefen '
                '(Windows: SCardSvr; Linux: pcscd).'
            ) from None

    def read(self, reader):
        connection = None
        try:
            connection = reader.createConnection()
            connection.connect()
            # GET DATA / UID only. No NDEF, authentication, write or lock commands.
            data, sw1, sw2 = connection.transmit([0xFF, 0xCA, 0x00, 0x00, 0x00])
            if (sw1, sw2) != (0x90, 0x00):
                raise ReaderError(
                    f'UID-Abfrage abgewiesen (Status {sw1:02X}{sw2:02X}). '
                    'Kontaktlose Schnittstelle und Tag-Kompatibilitaet pruefen.'
                )
            if len(data) not in (4, 7, 10):
                raise ReaderError('UID-Laenge fuer MakerLab Pass nicht unterstuetzt (erwartet: 4, 7 oder 10 Byte).')
            return bytes(data).hex().upper()
        except self._no_card:
            return None
        except self._error:
            raise ReaderError(
                'Kartenverbindung fehlgeschlagen. Andere NFC-Software schliessen, '
                'Reader pruefen und Karte erneut auflegen.'
            ) from None
        finally:
            if connection is not None:
                try:
                    connection.disconnect()
                except self._error:
                    pass
                finally:
                    try:
                        connection.release()
                    except self._error:
                        pass


def select_reader(readers, name):
    matches = [reader for reader in readers if str(reader) == name]
    if len(matches) != 1:
        raise ReaderError(
            'Gewaehlte Reader-Schnittstelle fehlt oder ist nicht eindeutig. '
            '--list-readers aufrufen und den vollstaendigen Namen mit --reader angeben.'
        )
    return matches[0]


def watch(backend, name, on_scan, report, *, once=False, timeout=30,
          clock=time.monotonic, sleep=time.sleep):
    """No queue: consume a UID before delivery, rearm only on confirmed removal.

    Connection failures and unplugging do not rearm the same held card. A new
    UID still works when two tags are exchanged between polling intervals.
    """
    last_uid = None
    last_status = None
    started = clock()
    while True:
        if once and clock() - started >= timeout:
            report('Zeitlimit erreicht; kein erfolgreicher Scan. Keine Buchung bestaetigt.')
            return 1
        try:
            reader = select_reader(backend.readers(), name)
            uid = backend.read(reader)
            status = 'Bereit. Karte auflegen; Beenden mit Strg+C.'
            if status != last_status:
                report(status)
                last_status = status
            if uid is None:
                last_uid = None
            elif uid != last_uid:
                last_uid = uid
                try:
                    on_scan(uid)
                except (OSError, ValueError, KeyError, TypeError):
                    report('Scan nicht bestaetigt. Keine Offline-Warteschlange; Karte abheben und erneut auflegen.')
                    if once:
                        return 1
                else:
                    if once:
                        return 0
        except ReaderError as error:
            status = str(error)
            if status != last_status:
                report(status)
                last_status = status
        sleep(0.25)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--version', action='version', version=f'MakerLab Pass {__version__}')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--list-readers', action='store_true', help='PC/SC-Schnittstellen auflisten; keine Karte lesen')
    mode.add_argument('--diagnose', action='store_true', help='Nur lokal lesen; keine Serververbindung')
    mode.add_argument('--config', help='Lokale TOML-Datei fuer mTLS-Scanuebermittlung')
    mode.add_argument('--enroll', action='store_true', help='Karten im Benutzerkonto zuordnen; getrennt von Terminalbuchungen')
    parser.add_argument('--portal-url', help='Ursprung des Verwaltungsportals fuer --enroll')
    parser.add_argument('--ca-bundle', help='Lokale CA-Datei fuer die Portal-HTTPS-Verbindung')
    parser.add_argument('--local-test', action='store_true', help='Isolierter Loopback-HTTP-Test fuer --enroll')
    parser.add_argument('--http-test', action='store_true', help='Privater HTTP-Testbetrieb; zusaetzlich im Backend freigeben')
    parser.add_argument('--reader', help='Vollstaendiger PC/SC-Name der kontaktlosen Schnittstelle')
    parser.add_argument('--show-uid', action='store_true', help='UID nur zur lokalen Kartenzuordnung anzeigen')
    parser.add_argument('--once', action='store_true', help='Nach einem erfolgreichen Scan beenden')
    parser.add_argument('--timeout', type=int, default=30, help='Zeitlimit fuer --once in Sekunden (Standard: 30)')
    args = parser.parse_args(argv)
    if not args.list_readers and not args.reader:
        parser.error('--reader fehlt; zuerst --list-readers verwenden')
    if args.show_uid and not args.diagnose:
        parser.error('--show-uid ist nur zusammen mit --diagnose erlaubt')
    if args.timeout <= 0:
        parser.error('--timeout muss groesser als null sein')
    if args.enroll and (not args.portal_url or args.once):
        parser.error('--enroll benoetigt --portal-url und laeuft ohne --once')
    if not args.enroll and (args.portal_url or args.ca_bundle or args.local_test or args.http_test):
        parser.error('Portaloptionen sind nur mit --enroll erlaubt')

    try:
        backend = PcscBackend()
        available = backend.readers()
        if args.list_readers:
            if not available:
                raise ReaderError('Kein PC/SC-Reader gefunden. USB-Verbindung und Smartcard-Dienst pruefen.')
            for reader in available:
                print(str(reader), flush=True)
            return 0
        select_reader(available, args.reader)
        if args.enroll:
            from tools.nfc_enrollment import EnrollmentClient, run_enrollment
            return run_enrollment(backend, args.reader,
                EnrollmentClient(args.portal_url, args.ca_bundle, args.local_test, args.http_test),
                lambda message: print(message, flush=True))
        if args.config:
            with open(args.config, 'rb') as source:
                terminal = Reader(tomllib.load(source))

            def on_scan(uid):
                terminal.event({'uid': uid})
                print('Scan am Terminal angenommen; Kommen oder Gehen im Terminal waehlen. Noch keine Buchung.', flush=True)
        else:
            def on_scan(uid):
                message = f'Karte erkannt ({len(uid) // 2} Byte UID). Lokal gelesen; keine Buchung.'
                if args.show_uid:
                    message += f' UID: {uid}'
                print(message, flush=True)

        return watch(backend, args.reader, on_scan,
                     lambda message: print(message, flush=True), once=args.once, timeout=args.timeout)
    except ReaderError as error:
        print(str(error), file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, TypeError):
        print('Readerkonfiguration ungueltig. HTTPS-Adresse, CA und lokale Client-Zertifikat-/Schluesseldateien pruefen.', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('\nLesedienst beendet; keine Buchung durch das Beenden.', flush=True)
        return 0


if __name__ == '__main__':
    sys.exit(main())

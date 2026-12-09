"""Desktop checks use the same narrow station credential as the kiosk."""
from tools.kiosk_reader import DisplayClient, DisplayWorker
from tools.nfc_enrollment import EnrollmentClient
from tools.nfc_errors import ReaderError


class DesktopClient(DisplayClient):
    def call(self, endpoint, body):
        try:
            return super().call(endpoint, body)
        except ReaderError as error:
            if str(error).startswith('Readerauftrag abgewiesen.'):
                raise ReaderError('Server lehnt den Zugriff ab. Stations-Anzeigeschlüssel, aktive Station und HTTP-Testfreigabe prüfen; Backend auf den aktuellen App-Stand aktualisieren.') from None
            raise

    def status(self):
        result = self.call('/api/kiosk-display/status', {})
        if result.get('status') != 'ready' or not isinstance(result.get('station'), str):
            raise ReaderError('Unerwartete Serverantwort. Backend auf den aktuellen App-Stand aktualisieren.')
        return result['station']


class StationClient(EnrollmentClient):
    def __init__(self, config, key):
        super().__init__(config['portal_url'], http_test=config['http_test'])
        self.token = key

    def call(self, endpoint, body):
        try:
            return super().call(endpoint, body)
        except ReaderError as error:
            if str(error).startswith('Readerauftrag abgewiesen.'):
                raise ReaderError('Aufnahmeschlüssel oder Scanauftrag abgewiesen. Aktive Station, HTTP-Testfreigabe und Backend 0.6.3 prüfen.') from None
            raise

    def check_station(self, display):
        enrollment = self.call('/api/enrollment-station/status', {})
        station = display.call('/api/kiosk-display/status', {})
        if (type(enrollment.get('station_id')) is not int or enrollment.get('status') != 'ready'
                or not isinstance(enrollment.get('station'), str)
                or enrollment['station_id'] != station.get('station_id')):
            raise ReaderError('Anzeige- und Aufnahmeschlüssel müssen zur selben aktiven Station gehören.')
        return enrollment['station']

    def status(self):
        result = self.call('/api/enrollment-station/status', {})
        if (result.get('status') != 'ready' or type(result.get('station_id')) is not int
                or not isinstance(result.get('station'), str)):
            raise ReaderError('Ungültige Erfassungsantwort. Backend auf 0.6.3 aktualisieren.')
        return result['station']

    def poll(self, ready):
        result = self.call('/api/enrollment-station/poll', {'reader_ready': ready})
        if (type(result.get('station_id')) is not int or not isinstance(result.get('station'), str)
                or result.get('state') not in ('idle', 'pending', 'captured')
                or (result.get('state') != 'idle' and (not isinstance(result.get('job_id'), str)
                    or len(result['job_id']) != 48))):
            raise ReaderError('Ungültige Erfassungsantwort. Backend auf 0.6.3 aktualisieren.')
        return result


class CombinedWorker(DisplayWorker):
    """One reader owner. Capture requires removal after receiving a fresh job."""
    def __init__(self, *args, enrollment=None, display_enabled=True, **kwargs):
        super().__init__(*args, **kwargs)
        self.enrollment = enrollment
        self.display_enabled = display_enabled
        self.next_poll = float('-inf')
        self.job = None
        self.job_state = 'idle'
        self.armed = False
        self.deadline = 0
        self.enrollment_ready = False

    def step(self):
        if self.enrollment is None:
            if self.display_enabled:
                return super().step()
            self.state.clear()
            return
        sampled = self.clock()
        try:
            uid = self.read()
            ready = True
        except ReaderError:
            uid, ready = None, False
        self.state.reader_ready = ready
        if sampled >= self.next_poll:
            self.next_poll = sampled + 1
            try:
                result = self.enrollment.poll(ready)
                self.enrollment_ready = True
                self.state.server_ready = True
                job = result['job_id']
                if job != self.job:
                    self.armed = False
                    self.last_uid = None
                    self.state.clear()
                self.job, self.job_state = job, result['state']
                remaining = result.get('expires_in', 0)
                if type(remaining) is not int or not 0 <= remaining <= 60:
                    raise ReaderError('Ungültige Scanfrist.')
                self.deadline = sampled + remaining
                if job:
                    self.report('Kartenaufnahme: Karte abheben und auflegen.' if self.job_state == 'pending'
                                else 'Karte gelesen. Im Portal prüfen und ausdrücklich speichern.')
                else:
                    self.report(('Anzeige bereit.' if self.display_enabled else 'Erfassungsstation bereit.')
                                + ' Kartenaufnahme im Benutzerkonto starten.')
            except (ReaderError, OSError, ValueError, KeyError, TypeError):
                self.job, self.armed, self.enrollment_ready = None, False, False
                self.state.server_ready = False
                self.state.clear()
                self.report('Erfassungsstation nicht erreichbar oder Schlüssel abgewiesen. Keine Karte gespeichert; Einstellungen prüfen.')
        if not ready:
            self.armed = False
            self.state.clear()
            return
        if not self.enrollment_ready:
            self.state.clear()
            return
        if not self.job:
            if self.display_enabled:
                return super().step()
            self.state.clear()
            return
        self.state.clear()
        if self.clock() >= self.deadline:
            self.armed = False
            return
        if self.job_state != 'pending':
            return
        if uid is None:
            self.armed = True
        elif self.armed:
            self.armed = False
            try:
                # Never submit a sample removed/exchanged during polling.
                if self.read() != uid or self.clock() - sampled >= 3:
                    return
                result = self.enrollment.call('/api/enrollment-station/capture', {'job_id': self.job, 'uid': uid})
                if result.get('accepted') is not True:
                    raise ReaderError('Scan nicht bestätigt.')
                self.job_state = 'captured'
                self.report('Karte gelesen. Im Portal prüfen und ausdrücklich speichern.')
            except (ReaderError, OSError, ValueError, KeyError, TypeError):
                self.enrollment_ready = False
                self.state.clear()
                self.report('Scan nicht bestätigt. Karte abheben und aktuellen Auftrag im Portal prüfen.')

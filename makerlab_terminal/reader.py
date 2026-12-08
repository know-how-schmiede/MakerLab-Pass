"""Desktop checks use the same narrow station credential as the kiosk."""
from tools.kiosk_reader import DisplayClient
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

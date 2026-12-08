"""Non-secret settings and explicit OS-backed secret storage."""
from dataclasses import asdict, dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile

from tools.kiosk_reader import DisplayClient
from tools.nfc_errors import ReaderError


@dataclass
class Settings:
    portal_url: str = ''
    reader: str = ''
    http_test: bool = True
    fullscreen: bool = False
    autostart: bool = False
    remember_key: bool = True

    def validate(self, key):
        if not self.reader or any(ord(char) < 32 for char in self.reader):
            raise ReaderError('Bitte eine vollständige kontaktlose Reader-Schnittstelle auswählen.')
        if not re.fullmatch(r'[A-Za-z0-9_-]{43}', key):
            raise ReaderError('Der Anzeigeschlüssel muss genau 43 Zeichen enthalten. Bitte vollständig einfügen.')
        try:
            if any(char.isspace() for char in self.portal_url):
                raise ValueError()
            DisplayClient(self.client_config(key))
        except ReaderError:
            raise
        except (ValueError, OSError):
            raise ReaderError('Serveradresse ist ungültig. Adresse ohne Pfad und mit gültigem Port eingeben.') from None

    def client_config(self, key):
        return {'portal_url': self.portal_url, 'reader': self.reader,
                'http_test': self.http_test, 'station_key': key}

    @classmethod
    def load(cls, path):
        path = Path(path)
        if not path.exists():
            return cls()
        if path.stat().st_size > 16384:
            raise ReaderError('Einstellungsdatei ist zu groß.')
        try:
            body = json.loads(path.read_text(encoding='utf-8'))
            if not isinstance(body, dict) or set(body) - set(cls.__dataclass_fields__):
                raise ValueError()
            result = cls(**body)
            if any(not isinstance(getattr(result, name), str) for name in ('portal_url', 'reader')):
                raise ValueError()
            if any(type(getattr(result, name)) is not bool for name in (
                    'http_test', 'fullscreen', 'autostart', 'remember_key')):
                raise ValueError()
            return result
        except (ValueError, TypeError, UnicodeError):
            raise ReaderError('Einstellungsdatei ist ungültig. Bitte die Einstellungen neu speichern.') from None

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if path.is_symlink():
            raise ReaderError('Symbolische Einstellungsdatei abgewiesen.')
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent,
                                             delete=False, prefix='.settings-') as target:
                temporary = Path(target.name)
                json.dump(asdict(self), target, ensure_ascii=False, indent=2)
                target.write('\n')
            temporary.chmod(0o600)
            os.replace(temporary, path)
        finally:
            if temporary:
                temporary.unlink(missing_ok=True)


class SecretStore:
    """Never choose plaintext or third-party fallback keyrings implicitly."""
    service = 'MakerLabPass.Terminal'

    def __init__(self, backend=None):
        self.backend = backend
        if backend is None:
            try:
                if sys.platform == 'win32':
                    from keyring.backends.Windows import WinVaultKeyring
                    self.backend = WinVaultKeyring()
                elif sys.platform.startswith('linux'):
                    from keyring.backends.SecretService import Keyring
                    self.backend = Keyring()
                if self.backend is None or self.backend.priority <= 0:
                    self.backend = None
            except Exception:
                self.backend = None

    @staticmethod
    def account(origin):
        return hashlib.sha256(origin.encode('utf-8')).hexdigest()

    def call(self, operation, origin, *args):
        if self.backend is None:
            raise ReaderError('Kein sicherer Schlüsselbund verfügbar. Unter Linux den Desktop-Schlüsselbund entsperren; alternativ nur für diese Sitzung verwenden.')
        try:
            return getattr(self.backend, operation)(self.service, self.account(origin), *args)
        except Exception:
            raise ReaderError('Der Betriebssystem-Schlüsselbund ist nicht verfügbar oder gesperrt. Bitte entsperren oder nur für diese Sitzung verwenden.') from None

    def get(self, origin):
        return self.call('get_password', origin) or ''

    def put(self, origin, key):
        self.call('set_password', origin, key)

    def remove(self, origin):
        if self.get(origin):
            self.call('delete_password', origin)

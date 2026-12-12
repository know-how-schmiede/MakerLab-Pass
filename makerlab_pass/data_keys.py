"""Keep portable data keys wrapped by this installation's root-managed secret."""
import base64
from contextlib import closing
import hashlib
import hmac
import json
from pathlib import Path
import sqlite3

from cryptography.fernet import Fernet, InvalidToken

KEY_SETTING = 'portable_data_key'


def key_cipher(config):
    key = hmac.new(config['secret_key'].encode(), b'portable-data-key-v1', hashlib.sha256).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def wrap_key(config, secret):
    return json.dumps(key_cipher(config).encrypt(secret.encode()).decode())


def data_secret(config):
    if 'data_dir' not in config:
        return config['secret_key']
    path = Path(config['data_dir']) / 'makerlab-pass.sqlite3'
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
        row = db.execute('SELECT value_json FROM system_settings WHERE key=?', (KEY_SETTING,)).fetchone()
    if not row:
        return config['secret_key']
    try:
        return key_cipher(config).decrypt(json.loads(row[0]).encode()).decode()
    except (InvalidToken, ValueError, TypeError, UnicodeError):
        raise ValueError('The portable data key could not be opened.') from None

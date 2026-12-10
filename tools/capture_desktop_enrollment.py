"""Capture native combined settings with synthetic data and no stored key."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PySide6.QtWidgets import QApplication
from makerlab_terminal.gui import TerminalWindow, SettingsDialog, STYLE
from makerlab_terminal.config import Settings, SecretStore
from tools.kiosk_reader import DisplayNotice, INITIAL_PASSWORD_NOTICE


app = QApplication([])
app.setStyleSheet(STYLE)
with TemporaryDirectory() as directory:
    window = TerminalWindow(Path(directory)/'settings.json', start=False, backend_store=SecretStore(Mock()))
    window.message.setText('Kartenaufnahme: Karte abheben und auflegen. Zuordnung im Portal bestätigen.')
    window.state.reader_ready = window.state.server_ready = True
    window.show(); app.processEvents()
    window.grab().save('docu/screenshots/desktop-terminal-enrollment.png')
    window.message.setText('Verbunden mit Station: Synthetisches Testterminal')
    window.state.offer(DisplayNotice(INITIAL_PASSWORD_NOTICE),time.monotonic())
    window.refresh();app.processEvents()
    window.grab().save('docu/screenshots/desktop-terminal-erstpasswort.png')
    window.state.clear();window.refresh()
    with patch('makerlab_terminal.gui.PcscBackend') as backend:
        backend.return_value.readers.return_value = ['Synthetic Contactless Reader']
        settings = Settings('http://192.168.10.20:8080', 'Synthetic Contactless Reader', mode='combined')
        dialog = SettingsDialog(settings, '', SecretStore(Mock()), window)
        dialog.resize(1050, 1000)
        dialog.show()
        until = time.monotonic()+1
        while time.monotonic() < until:
            app.processEvents(); time.sleep(.01)
        dialog.grab().save('docu/screenshots/desktop-terminal-enrollment-settings.png')
        for mode in ('display', 'enrollment'):
            dialog.mode.setCurrentIndex(dialog.mode.findData(mode))
            app.processEvents()
            dialog.grab().save(f'docu/screenshots/desktop-terminal-settings-{mode}.png')
        dialog.reject()
    window.close()
print('Captured native enrollment/settings; no real key, reader or account data.')

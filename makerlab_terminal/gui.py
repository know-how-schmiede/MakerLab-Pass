"""Native Qt terminal. Reader/network work never runs in the GUI thread."""
import argparse
from dataclasses import replace
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time

from PySide6.QtCore import QStandardPaths, QThread, QTimer, QTime, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontDatabase, QIcon, QKeySequence, QPainter, QPainterPath, QPen, QPixmap, QShortcut
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog,
    QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLayout, QLineEdit, QMainWindow,
    QMessageBox, QPushButton, QScrollArea, QVBoxLayout, QWidget)

from tools.kiosk_reader import DisplayState, DisplayWorker
from tools.nfc_errors import ReaderError
from tools.nfc_reader import PcscBackend, select_reader
from version import __version__
from . import autostart
from .config import SecretStore, Settings
from .reader import DesktopClient, StationClient, CombinedWorker

ROOT = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1]))
LOGO = ROOT / 'images' / 'MakerLab Pass mit NFC-Hexagon-1.png'
STYLE = '''
QWidget { background: #f7f6f2; color: #292a27; font-family: "Noto Sans"; font-size: 15px; }
QPushButton { background: #ffcc00; border: 0; border-radius: 6px; padding: 11px 18px; font-weight: 600; }
QPushButton:disabled { background: #dddcd6; color: #777; }
QLineEdit, QComboBox { background: white; border: 1px solid #bcbcb4; border-radius: 4px; padding: 10px; }
QLabel#muted { color: #66675e; }
'''
_font_loaded = False


def ensure_font():
    global _font_loaded
    if not _font_loaded:
        font_id = QFontDatabase.addApplicationFont(str(ROOT / 'makerlab_terminal' / 'assets' / 'NotoSans.ttf'))
        if font_id >= 0:
            QApplication.instance().setFont(QFont(QFontDatabase.applicationFontFamilies(font_id)[0], 11))
        _font_loaded = True


class Operation(QThread):
    done = Signal(object, str)

    def __init__(self, function, parent):
        super().__init__(parent)
        self.function = function

    def run(self):
        try:
            self.done.emit(self.function(), '')
        except ReaderError as error:
            self.done.emit(None, str(error))
        except Exception:
            self.done.emit(None, 'Prüfung fehlgeschlagen. Reader, Serveradresse und Testfreigabe prüfen.')


class ReaderThread(QThread):
    message = Signal(str)

    def __init__(self, settings, key, state, parent, enrollment_key=''):
        super().__init__(parent)
        self.settings, self.key, self.state = settings, key, state
        self.enrollment_key = enrollment_key

    def run(self):
        try:
            client = DesktopClient(self.settings.client_config(self.key)) if self.settings.display_enabled else None
            enrollment = StationClient(self.settings.client_config(self.key), self.enrollment_key) if self.settings.enrollment_enabled else None
            if enrollment:
                if client:
                    enrollment.check_station(client)
                else:
                    enrollment.status()
                worker = CombinedWorker(PcscBackend(), self.settings.reader, client, self.state,
                                        self.message.emit, enrollment=enrollment, display_enabled=self.settings.display_enabled)
            else:
                worker = DisplayWorker(PcscBackend(), self.settings.reader, client, self.state, self.message.emit)
            next_check = 0
            while not self.isInterruptionRequested():
                if worker.last_uid is None and time.monotonic() >= next_check:
                    next_check = time.monotonic() + 20
                    try:
                        station = client.status() if client else enrollment.status()
                        self.state.server_ready = True
                        self.message.emit('Verbunden mit Station: ' + station)
                    except (ReaderError, OSError):
                        self.state.server_ready = False
                        self.message.emit('Serverprüfung fehlgeschlagen. Einstellungen und HTTP-Testfreigabe prüfen; Backend auf den aktuellen App-Stand aktualisieren.')
                if not self.isInterruptionRequested():
                    worker.step()
                self.msleep(250)
        except ReaderError as error:
            self.message.emit(str(error))
        except Exception:
            self.message.emit('Reader konnte nicht starten. Einstellungen und PC/SC-Dienst prüfen.')
        finally:
            self.key = ''
            self.enrollment_key = ''
            self.state.reader_ready = False
            self.state.clear()


class SettingsDialog(QDialog):
    def __init__(self, settings, key, store, parent, enrollment_key=''):
        super().__init__(parent)
        ensure_font()
        self.setWindowTitle(f'MakerLab Pass – Einstellungen – {__version__}')
        self.setMinimumWidth(650)
        self.resize(800, 700)
        self.store, self.jobs, self.result_settings = store, [], None
        self.result_enrollment_key = ''
        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        content = QWidget()
        scroll.setWidget(content)
        outer.addWidget(scroll)
        layout = QVBoxLayout(content)
        intro = QLabel('Reader direkt an diesen Rechner anschließen. Server und Kartenverwaltung bleiben im MakerPass-Backend.')
        intro.setWordWrap(True)
        layout.addWidget(intro)
        form = QFormLayout()
        self.origin = QLineEdit(settings.portal_url)
        self.origin.setPlaceholderText('http://192.168.1.167:8080')
        self.origin.setObjectName('serverAddress')
        form.addRow('Serveradresse', self.origin)
        self.reader = QComboBox()
        self.reader.setObjectName('readerSelection')
        self.reader.setMinimumContentsLength(32)
        self.reader.addItem('Bitte kontaktlose Schnittstelle auswählen', '')
        if settings.reader:
            self.reader.addItem(settings.reader, settings.reader)
            self.reader.setCurrentIndex(1)
        self.find = QPushButton('Reader suchen')
        row = QHBoxLayout()
        row.addWidget(self.reader, 1)
        row.addWidget(self.find)
        form.addRow('NFC-Reader', row)
        self.mode = QComboBox()
        self.mode.setObjectName('operatingMode')
        for label, value in (('Nur Anzeige', 'display'), ('Nur Kartenaufnahme', 'enrollment'),
                             ('Anzeige und Kartenaufnahme', 'combined')):
            self.mode.addItem(label, value)
        self.mode.setCurrentIndex(self.mode.findData(settings.mode))
        form.addRow('Betriebsmodus', self.mode)
        self.key = QLineEdit(key)
        self.key.setObjectName('stationKey')
        self.key.setEchoMode(QLineEdit.EchoMode.Password)
        self.key.setPlaceholderText('43 Zeichen langen Anzeigeschlüssel einfügen')
        form.addRow('Anzeigeschlüssel', self.key)
        self.show_key = QCheckBox('Schlüssel anzeigen')
        self.show_key.toggled.connect(lambda checked: self.key.setEchoMode(
            QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password))
        form.addRow('', self.show_key)
        self.enrollment_key = QLineEdit(enrollment_key)
        self.enrollment_key.setObjectName('enrollmentKey')
        self.enrollment_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.enrollment_key.setPlaceholderText('Separater Schlüssel aus Einstellungen > Stationen')
        form.addRow('Aufnahmeschlüssel', self.enrollment_key)
        self.show_enrollment_key = QCheckBox('Aufnahmeschlüssel anzeigen')
        self.show_enrollment_key.toggled.connect(lambda checked: self.enrollment_key.setEchoMode(
            QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password))
        form.addRow('', self.show_enrollment_key)
        self.enrollment_hint = QLabel()
        self.enrollment_hint.setObjectName('muted')
        self.enrollment_key.textChanged.connect(self.update_hint)
        form.addRow('', self.enrollment_hint)
        self.key_hint = QLabel()
        self.key_hint.setObjectName('muted')
        self.key.textChanged.connect(self.update_hint)
        self.update_hint()
        form.addRow('', self.key_hint)
        self.mode.currentIndexChanged.connect(self.update_mode)
        self.update_mode()
        self.remember = QCheckBox('Schlüssel im Betriebssystem-Schlüsselbund speichern')
        self.remember.setChecked(settings.remember_key)
        form.addRow('', self.remember)
        self.http = QCheckBox('Privaten HTTP-Testbetrieb verwenden\n(auch im Backend freigeben)')
        self.http.setChecked(settings.http_test)
        form.addRow('', self.http)
        self.fullscreen = QCheckBox('Im Vollbild starten (F11: Fenster/Vollbild)')
        self.fullscreen.setChecked(settings.fullscreen)
        form.addRow('', self.fullscreen)
        self.startup = QCheckBox('Bei der Benutzeranmeldung automatisch starten')
        self.startup.setChecked(settings.autostart)
        form.addRow('', self.startup)
        layout.addLayout(form)
        self.check = QPushButton('Verbindung prüfen')
        layout.addWidget(self.check)
        self.status = QLabel('Anzeigeschlüssel: Backend → Einstellungen → Stationen → Terminalanzeige im HTTP-Testbetrieb.')
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        self.status.setMinimumHeight(65)
        layout.addWidget(self.status)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.button(QDialogButtonBox.StandardButton.Save).setText('Speichern und starten')
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('Abbrechen')
        outer.addWidget(self.buttons)
        self.find.clicked.connect(self.find_readers)
        self.check.clicked.connect(self.check_connection)
        self.buttons.accepted.connect(self.validate_input)
        self.buttons.rejected.connect(self.reject)
        self.origin.textEdited.connect(lambda _: self.key.clear())
        self.origin.textEdited.connect(lambda _: self.enrollment_key.clear())
        QTimer.singleShot(0, self.find_readers)

    def update_hint(self):
        self.key_hint.setText(f'Anzeigeschlüssel: {len(self.key.text().strip())} / 43 Zeichen · Einfügen ist möglich.')
        self.enrollment_hint.setText(f'Aufnahmeschlüssel: {len(self.enrollment_key.text().strip())} / 43 Zeichen')

    def update_mode(self):
        mode = self.mode.currentData()
        for widget in (self.key, self.show_key, self.key_hint):
            widget.setEnabled(mode in ('display', 'combined'))
        for widget in (self.enrollment_key, self.show_enrollment_key, self.enrollment_hint):
            widget.setEnabled(mode in ('enrollment', 'combined'))

    def collect(self):
        settings = Settings(self.origin.text().strip().rstrip('/'), self.reader.currentData() or '',
                            self.http.isChecked(), self.fullscreen.isChecked(),
                            self.startup.isChecked(), self.remember.isChecked())
        key = self.key.text().strip()
        settings.mode = self.mode.currentData()
        settings.validate(key, self.enrollment_key.text().strip())
        if settings.autostart and not settings.remember_key:
            raise ReaderError('Für Autostart bitte den Schlüssel sicher speichern; alternativ Autostart ausschalten.')
        return settings, key

    def operation(self, function, completed):
        self.find.setEnabled(False)
        self.check.setEnabled(False)
        self.buttons.setEnabled(False)
        job = Operation(function, self)
        self.jobs.append(job)
        job.done.connect(completed)
        def finish():
            self.jobs.remove(job)
            self.find.setEnabled(True)
            self.check.setEnabled(True)
            self.buttons.setEnabled(True)
            job.deleteLater()
        job.finished.connect(finish)
        job.start()

    def find_readers(self):
        self.status.setText('Reader werden gesucht …')
        def completed(result, error):
            if error:
                self.status.setText(error)
                return
            previous = self.reader.currentData()
            self.reader.clear()
            self.reader.addItem('Bitte kontaktlose Schnittstelle auswählen', '')
            for name in result:
                self.reader.addItem(name, name)
            index = self.reader.findData(previous)
            self.reader.setCurrentIndex(max(0, index))
            self.status.setText('Reader gefunden. Kontaktlose Schnittstelle auswählen.' if result else
                                'Kein Reader gefunden. USB-Anschluss und PC/SC-Dienst prüfen.')
        self.operation(lambda: [str(reader) for reader in PcscBackend().readers()], completed)

    def check_connection(self):
        try:
            settings, key = self.collect()
        except ReaderError as error:
            self.status.setText(str(error))
            return
        self.status.setText('Reader, Server und Stationsschlüssel werden geprüft …')
        enrollment_key = self.enrollment_key.text().strip()
        def check():
            select_reader(PcscBackend().readers(), settings.reader)
            client = DesktopClient(settings.client_config(key)) if settings.display_enabled else None
            if settings.enrollment_enabled:
                enrollment = StationClient(settings.client_config(key), enrollment_key)
                if client:
                    return enrollment.check_station(client)
                return enrollment.status()
            return client.status()
        self.operation(check, lambda station, error: self.status.setText(
            error or f'Reader und Server erreichbar. Schlüssel gültig für Station: {station}'))

    def validate_input(self):
        try:
            settings, key = self.collect()
            if settings.remember_key:
                if settings.display_enabled:
                    self.store.put(settings.portal_url, key)
                if settings.enrollment_enabled:
                    self.store.put(settings.portal_url + '#enrollment', self.enrollment_key.text().strip())
            elif self.store.backend is not None:
                self.store.remove(settings.portal_url)
                self.store.remove(settings.portal_url + '#enrollment')
            self.result_enrollment_key = self.enrollment_key.text().strip() if settings.enrollment_enabled else ''
            self.result_settings = (settings, key)
            self.accept()
        except ReaderError as error:
            self.status.setText(str(error))
        except OSError:
            self.status.setText('Speichern fehlgeschlagen. Benutzerrechte prüfen.')

    def reject(self):
        if not self.jobs:
            super().reject()

    def closeEvent(self, event):
        if self.jobs:
            event.ignore()
        else:
            super().closeEvent(event)


class TrainingMark(QWidget):
    """Paint symbols explicitly so they also work without a system symbol font."""
    def __init__(self, completed, parent=None):
        super().__init__(parent)
        self.completed = completed
        self.setFixedSize(32, 32)
        self.setAccessibleName('Erfolgt' if completed else 'Ausstehend')

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor('#218347' if self.completed else '#c13332'), 4,
                            Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                            Qt.PenJoinStyle.RoundJoin))
        path = QPainterPath()
        if self.completed:
            path.moveTo(5, 16)
            path.lineTo(12, 23)
            path.lineTo(27, 8)
        else:
            path.moveTo(16, 5)
            path.lineTo(16, 19)
            path.moveTo(16, 26)
            path.lineTo(16, 26.2)
        painter.drawPath(path)


class TerminalWindow(QMainWindow):
    def __init__(self, config_path=None, *, backend_store=None, start=True):
        super().__init__()
        ensure_font()
        self.setWindowTitle(f'MakerLab Pass Terminal – {__version__}')
        self.setWindowIcon(QIcon(str(LOGO)))
        self.resize(1100, 740)
        self.config_path = Path(config_path or Path(QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppConfigLocation)) / 'settings.json')
        self.store = backend_store or SecretStore()
        self.worker, self.after_stop, self.paused = None, None, False
        self.key = ''
        self.enrollment_key = ''
        self.state = DisplayState()
        self.settings = Settings()
        initial_error = ''
        try:
            self.settings = Settings.load(self.config_path)
            if self.settings.portal_url and self.settings.remember_key:
                if self.settings.display_enabled:
                    self.key = self.store.get(self.settings.portal_url)
                if self.settings.enrollment_enabled:
                    self.enrollment_key = self.store.get(self.settings.portal_url + '#enrollment')
        except (ReaderError, OSError) as error:
            initial_error = str(error)
        body = QWidget()
        self.setCentralWidget(body)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(35, 25, 35, 25)
        top = QHBoxLayout()
        brand = QLabel('MAKERLAB PASS')
        brand.setStyleSheet('font-weight: 700; letter-spacing: 3px;')
        top.addWidget(brand)
        top.addStretch()
        self.full_button = QPushButton('Vollbild · F11')
        self.settings_button = QPushButton('Einstellungen · F10')
        top.addWidget(self.full_button)
        top.addWidget(self.settings_button)
        layout.addLayout(top)
        layout.addStretch()
        self.logo_source = QPixmap(str(LOGO))
        self.logo = QLabel()
        self.logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.logo, 2)
        self.account_notice = QLabel()
        self.account_notice.setObjectName('accountNotice')
        self.account_notice.setWordWrap(True)
        self.account_notice.setTextFormat(Qt.TextFormat.PlainText)
        self.account_notice.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.account_notice.setStyleSheet('font-size: 28px; font-weight: 600; padding: 18px;')
        layout.addWidget(self.account_notice)
        self.person_view = QWidget()
        columns = QHBoxLayout(self.person_view)
        columns.setContentsMargins(0, 0, 0, 0)
        columns.setSpacing(50)
        identity = QWidget()
        identity_layout = QVBoxLayout(identity)
        identity_layout.setContentsMargins(0, 0, 0, 0)
        identity_layout.addStretch()
        self.welcome = QLabel('Willkommen im MakerLab')
        self.welcome.setWordWrap(True)
        self.welcome.setStyleSheet('font-size: 21px;')
        identity_layout.addWidget(self.welcome)
        self.person = QLabel()
        self.person.setObjectName('personName')
        self.person.setTextFormat(Qt.TextFormat.PlainText)
        self.person.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.person.setWordWrap(True)
        self.person.setStyleSheet('font-size: 44px; font-weight: 700;')
        identity_layout.addWidget(self.person)
        self.clock = QLabel()
        self.clock.setObjectName('currentTime')
        self.clock.setStyleSheet('font-size: 32px; color: #66675e;')
        identity_layout.addWidget(self.clock)
        identity_layout.addStretch()
        columns.addWidget(identity, 2)
        self.training_scroll = QScrollArea()
        self.training_scroll.setWidgetResizable(True)
        self.training_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        training_content = QWidget()
        training_layout = QVBoxLayout(training_content)
        training_layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        training_layout.setContentsMargins(0, 10, 15, 10)
        self.completed_heading = QLabel('Erfolgte Einweisungen')
        self.completed_heading.setStyleSheet('font-size: 23px; font-weight: 700;')
        training_layout.addWidget(self.completed_heading)
        self.completed_list = QVBoxLayout()
        training_layout.addLayout(self.completed_list)
        training_layout.addSpacing(28)
        self.pending_heading = QLabel('Ausstehende Einweisungen')
        self.pending_heading.setStyleSheet('font-size: 23px; font-weight: 700;')
        training_layout.addWidget(self.pending_heading)
        self.pending_list = QVBoxLayout()
        training_layout.addLayout(self.pending_list)
        self.training_notice = QLabel()
        self.training_notice.setWordWrap(True)
        training_layout.addWidget(self.training_notice)
        training_layout.addStretch()
        self.training_scroll.setWidget(training_content)
        columns.addWidget(self.training_scroll, 3)
        layout.addWidget(self.person_view, 5)
        self.displayed_profile = None
        layout.addStretch()
        self.hint = QLabel('Karte auflegen')
        self.hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.hint)
        self.health = QLabel()
        self.health.setObjectName('muted')
        layout.addWidget(self.health)
        self.message = QLabel(initial_error or 'Bitte Reader und Server in den Einstellungen einrichten.')
        self.message.setWordWrap(True)
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        self.message.setObjectName('muted')
        layout.addWidget(self.message)
        self.full_button.clicked.connect(self.toggle_fullscreen)
        self.settings_button.clicked.connect(lambda: self.stop_then(self.open_settings))
        for sequence, callback in (('F11', self.toggle_fullscreen),
                                   ('F10', lambda: self.stop_then(self.open_settings)),
                                   ('Escape', self.leave_fullscreen)):
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.activated.connect(callback)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(100)
        self.refresh()
        if start:
            ready = ((not self.settings.display_enabled or bool(self.key))
                     and (not self.settings.enrollment_enabled or bool(self.enrollment_key)))
            QTimer.singleShot(0, self.begin if ready else self.open_settings)

    def begin(self):
        self.state = DisplayState()
        self.paused = False
        if not self.key and self.settings.display_enabled:
            return
        try:
            self.settings.validate(self.key, self.enrollment_key)
        except ReaderError as error:
            self.message.setText(str(error))
            return
        self.worker = ReaderThread(replace(self.settings), self.key, self.state, self, enrollment_key=self.enrollment_key)
        self.worker.message.connect(self.message.setText)
        self.worker.finished.connect(self.worker_finished)
        self.worker.start()
        if self.settings.fullscreen:
            self.showFullScreen()

    def worker_finished(self):
        worker, self.worker = self.worker, None
        if worker:
            worker.deleteLater()
        self.settings_button.setEnabled(True)
        callback, self.after_stop = self.after_stop, None
        if callback:
            callback()

    def stop_then(self, callback):
        if self.after_stop:
            return
        self.paused = True
        self.state.clear()
        self.refresh()
        if self.worker and self.worker.isRunning():
            self.after_stop = callback
            self.settings_button.setEnabled(False)
            self.message.setText('Reader wird angehalten …')
            self.worker.requestInterruption()
        elif self.worker:
            self.after_stop = callback
        else:
            callback()

    def open_settings(self):
        dialog = SettingsDialog(self.settings, self.key, self.store, self, enrollment_key=self.enrollment_key)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            settings, key = dialog.result_settings
            try:
                old_settings = self.settings
                settings.save(self.config_path)
                try:
                    autostart.configure(settings.autostart)
                except Exception:
                    # Preserve the last confirmed settings if OS registration fails.
                    old_settings.save(self.config_path)
                    raise
                self.settings, self.key = settings, key
                self.enrollment_key = dialog.result_enrollment_key
                self.message.setText('Einstellungen gespeichert.')
            except Exception:
                QMessageBox.warning(self, 'Einstellungen', 'Speichern oder Autostart fehlgeschlagen. Pfad und Benutzerrechte prüfen.')
        if not self.settings.fullscreen:
            self.showNormal()
        dialog.key.clear()
        dialog.enrollment_key.clear()
        dialog.result_enrollment_key = ''
        dialog.result_settings = None
        dialog.deleteLater()
        self.begin()

    def refresh(self):
        state = self.state.snapshot()
        notice = state.get('notice', '') if not self.paused and self.settings.display_enabled else ''
        self.account_notice.setText(notice)
        self.account_notice.setVisible(bool(notice))
        name = state['name'] if not self.paused and self.settings.display_enabled else ''
        self.person.setText(name)
        self.person_view.setVisible(bool(name))
        self.clock.setText(QTime.currentTime().toString('HH:mm') if name else '')
        profile = (name, state['trainings'] if name else None)
        if profile != self.displayed_profile:
            self.displayed_profile = profile
            self.show_trainings(profile[1], bool(name))
        self.logo.setVisible(not name)
        self.hint.setText('Anmeldung im Portal erforderlich' if notice else ('Willkommen' if name else (
            'Karte auflegen' if self.settings.display_enabled else 'Kartenaufnahme über das Portal')))
        self.logo.setPixmap(self.logo_source.scaled(max(100, min(self.width() - 90, 650)),
            max(100, min(self.height() - 230, 420)), Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation))
        self.health.setText('Reader: ' + ('bereit' if self.state.reader_ready else 'nicht bereit') +
                            '   ·   Server: ' + ('zuletzt erreichbar' if self.state.server_ready else 'nicht bestätigt'))

    def show_trainings(self, trainings, visible):
        for box in (self.completed_list, self.pending_list):
            while box.count():
                previous = box.takeAt(0).widget()
                previous.hide()
                previous.deleteLater()
        available = trainings is not None and visible
        self.completed_heading.setVisible(available)
        self.pending_heading.setVisible(available)
        self.training_notice.setText('Einweisungen nicht verfügbar. Server auf V0.6.2 aktualisieren.'
                                     if visible and not available else '')
        if available:
            for key, box, completed in (('completed', self.completed_list, True),
                                         ('pending', self.pending_list, False)):
                for title in trainings[key]:
                    row = QWidget()
                    line = QHBoxLayout(row)
                    line.setContentsMargins(0, 3, 0, 3)
                    line.setSpacing(12)
                    line.addWidget(TrainingMark(completed), 0, Qt.AlignmentFlag.AlignTop)
                    label = QLabel(title)
                    label.setObjectName('trainingTitle')
                    label.setTextFormat(Qt.TextFormat.PlainText)
                    label.setWordWrap(True)
                    label.setStyleSheet('font-size: 21px;')
                    line.addWidget(label, 1)
                    box.addWidget(row)
                if not trainings[key]:
                    empty = QLabel('Noch keine gültigen Nachweise.' if completed else 'Keine ausstehenden Einweisungen.')
                    empty.setWordWrap(True)
                    empty.setObjectName('muted')
                    box.addWidget(empty)
        self.training_scroll.verticalScrollBar().setValue(0)

    def toggle_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def leave_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()

    def closeEvent(self, event):
        if self.worker:
            event.ignore()
            self.stop_then(self.close)
        else:
            self.key = ''
            self.enrollment_key = ''
            super().closeEvent(event)


def main(argv=None):
    parser = argparse.ArgumentParser(description='MakerLab Pass Desktop-Terminal')
    parser.add_argument('--autostart', action='store_true', help='Start bei Benutzeranmeldung')
    parser.add_argument('--version', action='version', version=__version__)
    parser.add_argument('--smoke-test', action='store_true', help='Paket ohne Readerzugriff oder Systemeinstellungen prüfen')
    args = parser.parse_args(argv)
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setOrganizationName('MakerLabPass')
    app.setApplicationName('MakerLabPassTerminal')
    app.setDesktopFileName('makerlab-pass-terminal')
    app.setStyleSheet(STYLE)
    if args.smoke_test:
        # Import native PC/SC dependencies, but do not open a reader or key store.
        PcscBackend()
        with TemporaryDirectory() as directory:
            window = TerminalWindow(Path(directory) / 'settings.json', start=False)
            window.show()
            app.processEvents()
            valid = not window.logo_source.isNull() and not window.grab().isNull()
            if sys.platform == 'win32':
                valid = valid and window.store.backend is not None
            window.close()
            return 0 if valid else 2
    window = TerminalWindow()
    window.show()
    return app.exec()

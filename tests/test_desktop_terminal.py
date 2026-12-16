"""Desktop settings, secret boundaries, autostart and native Qt interaction."""
import json
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import time
import threading
from unittest import TestCase
from unittest.mock import MagicMock, Mock, patch

from makerlab_terminal.config import Settings, SecretStore
from makerlab_terminal.autostart import configure, desktop_entry
from tools.nfc_errors import ReaderError
from tools.kiosk_reader import DisplayPerson, DisplayNotice, INITIAL_PASSWORD_NOTICE

KEY = 'S' * 43


class ConfigTest(TestCase):
    def test_https_display_and_combined_modes_do_not_require_http_test(self):
        settings = Settings('https://makerpass.example.org', 'Synthetic', http_test=False)
        settings.validate(KEY)
        settings.mode = 'combined'
        settings.validate(KEY, 'E' * 43)

    def test_modes_migrate_old_settings_and_require_only_their_own_keys(self):
        with TemporaryDirectory() as directory:
            path = Path(directory)/'settings.json'
            for enabled, expected in ((False, 'display'), (True, 'combined')):
                path.write_text(json.dumps({'enrollment_enabled': enabled}))
                settings = Settings.load(path)
                self.assertEqual(settings.mode, expected)
                settings.save(path)
                self.assertNotIn('enrollment_enabled', path.read_text())
                self.assertEqual(Settings.load(path).mode, expected)
            for body in ({'mode': 'wrong'}, {'mode': True}, {'enrollment_enabled': 'yes'}):
                path.write_text(json.dumps(body))
                with self.assertRaises(ReaderError): Settings.load(path)
        settings = Settings('http://127.0.0.1:8080', 'Synthetic', mode='enrollment')
        settings.validate('', 'E'*43)
        with self.assertRaises(ReaderError): settings.validate(KEY, '')
        settings.mode = 'display'
        settings.validate(KEY)
        settings.mode = 'combined'
        with self.assertRaises(ReaderError): settings.validate('', 'E'*43)
        settings.validate(KEY, 'E'*43)

    def test_roundtrip_contains_no_secret_and_malformed_settings_rejected(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'settings.json'
            settings = Settings('http://192.168.10.20:8080', 'Synthetic contactless')
            settings.validate(KEY)
            settings.save(path)
            self.assertEqual(Settings.load(path), settings)
            self.assertNotIn(KEY, path.read_text())
            for body in ({'station_key': KEY}, {'autostart': 'yes'}, [], {'reader': 3}):
                path.write_text(json.dumps(body))
                with self.assertRaises(ReaderError):
                    Settings.load(path)

    def test_public_http_or_incomplete_key_never_accepted(self):
        for settings, key in ((Settings('http://8.8.8.8', 'reader'), KEY),
                              (Settings('http://192.168.1.1', 'reader', False), KEY),
                              (Settings('http://192.168.1.1', ''), KEY),
                              (Settings('http://192.168.1.1', 'reader'), 'short')):
            with self.assertRaises(ReaderError):
                settings.validate(key)

    def test_secrets_are_origin_scoped_and_errors_do_not_leak_backend_data(self):
        backend = Mock()
        store = SecretStore(backend)
        store.put('http://192.168.1.1', KEY)
        store.get('http://192.168.1.2')
        first = backend.set_password.call_args.args
        second = backend.get_password.call_args.args
        self.assertNotEqual(first[1], second[1])
        backend.set_password.side_effect = RuntimeError(KEY)
        with self.assertRaises(ReaderError) as caught:
            store.put('http://192.168.1.1', KEY)
        self.assertNotIn(KEY, str(caught.exception))

    def test_linux_autostart_roundtrip_in_isolated_directory_and_exec_escaping(self):
        with TemporaryDirectory() as directory:
            argv = ['/tmp/My App/terminal%1', '--autostart']
            configure(True, platform='linux', config_home=directory, argv=argv)
            target = Path(directory) / 'autostart' / 'makerlab-pass-terminal.desktop'
            self.assertIn('"/tmp/My App/terminal%%1"', target.read_text())
            self.assertNotIn(KEY, target.read_text())
            configure(False, platform='linux', config_home=directory, argv=argv)
            self.assertFalse(target.exists())
        with self.assertRaises(ValueError):
            desktop_entry(['bad\npath'])
        self.assertIn(r'Exec="/tmp/has\\$\\"slash\\\\name" "--autostart"',
                      desktop_entry([r'/tmp/has$"slash\name', '--autostart']))

    def test_windows_autostart_only_changes_own_value_without_shell(self):
        registry = MagicMock()
        with patch.dict(sys.modules, {'winreg': registry}):
            configure(True, platform='win32', argv=[r'C:\Test Folder\app.exe', '--autostart'])
            arguments = registry.SetValueEx.call_args.args
            self.assertEqual(arguments[1], 'MakerLabPassTerminal')
            self.assertEqual(arguments[-1], '"C:\\Test Folder\\app.exe" --autostart')
            configure(False, platform='win32', argv=['ignored'])
            self.assertEqual(registry.DeleteValue.call_args.args[1], 'MakerLabPassTerminal')


try:
    from PySide6.QtWidgets import QApplication, QDialog, QLabel
    from PySide6.QtCore import QTime, Qt
    from makerlab_terminal.gui import TerminalWindow, SettingsDialog, TrainingMark, STYLE
except ImportError:
    QApplication = None


class GuiTest(TestCase):
    @classmethod
    def setUpClass(cls):
        if QApplication is None:
            from unittest import SkipTest
            raise SkipTest('Optional desktop dependencies not installed')
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyleSheet(STYLE)

    def test_combined_settings_require_separate_key_and_store_no_secret_in_config(self):
        store = SecretStore(Mock())
        settings = Settings('http://192.168.10.20:8080', 'Synthetic Contactless')
        with patch('makerlab_terminal.gui.PcscBackend') as backend:
            backend.return_value.readers.return_value = ['Synthetic Contactless']
            dialog = SettingsDialog(settings, KEY, store, None)
            dialog.show(); self.pump(lambda: not dialog.jobs and dialog.reader.count() == 2)
            dialog.mode.setCurrentIndex(dialog.mode.findData('combined'))
            dialog.validate_input()
            self.assertIn('Aufnahmeschlüssel', dialog.status.text())
            dialog.enrollment_key.setText('E'*43)
            self.assertEqual(dialog.enrollment_key.echoMode(), dialog.enrollment_key.EchoMode.Password)
            dialog.validate_input()
            self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
            self.assertTrue(dialog.result_settings[0].enrollment_enabled)
            self.assertEqual(dialog.result_enrollment_key, 'E'*43)
            self.assertEqual(store.backend.set_password.call_count, 2)
            self.assertNotIn('E'*43, json.dumps(dialog.result_settings[0].__dict__))
            dialog.close()

    def test_enrollment_only_needs_no_display_key_and_checks_only_enrollment_service(self):
        store = SecretStore(Mock())
        settings = Settings('http://192.168.10.20:8080', 'Synthetic Contactless', mode='enrollment')
        with patch('makerlab_terminal.gui.PcscBackend') as backend, \
             patch('makerlab_terminal.gui.DesktopClient') as display, \
             patch('makerlab_terminal.gui.StationClient') as enrollment:
            backend.return_value.readers.return_value = ['Synthetic Contactless']
            enrollment.return_value.status.return_value = 'Synthetic Station'
            dialog = SettingsDialog(settings, '', store, None, enrollment_key='E'*43)
            dialog.show(); self.pump(lambda: not dialog.jobs and dialog.reader.count() == 2)
            self.assertFalse(dialog.key.isEnabled())
            self.assertTrue(dialog.enrollment_key.isEnabled())
            dialog.check_connection(); self.pump(lambda: not dialog.jobs)
            self.assertIn('gültig', dialog.status.text())
            display.assert_not_called()
            enrollment.return_value.check_station.assert_not_called()
            dialog.validate_input()
            self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
            self.assertEqual(dialog.result_settings[0].mode, 'enrollment')
            self.assertEqual(store.backend.set_password.call_count, 1)
            self.assertEqual(store.backend.set_password.call_args.args[-1], 'E'*43)
            dialog.close()

    def test_reader_thread_in_enrollment_only_mode_never_creates_a_display_client(self):
        from makerlab_terminal.gui import ReaderThread
        from tools.kiosk_reader import DisplayState
        settings = Settings('http://127.0.0.1:8080', 'Synthetic', mode='enrollment')
        thread = ReaderThread(settings, '', DisplayState(), None, enrollment_key='E'*43)
        with patch('makerlab_terminal.gui.PcscBackend'), \
             patch('makerlab_terminal.gui.DesktopClient') as display, \
             patch('makerlab_terminal.gui.StationClient') as enrollment, \
             patch('makerlab_terminal.gui.CombinedWorker') as worker, \
             patch.object(thread, 'isInterruptionRequested', side_effect=[False, False, True]):
            enrollment.return_value.status.return_value = 'Synthetic'
            worker.return_value.last_uid = None
            worker.return_value.step.side_effect = thread.requestInterruption
            thread.run()
            display.assert_not_called()
            enrollment.return_value.check_station.assert_not_called()
            self.assertFalse(worker.call_args.kwargs['display_enabled'])

    def pump(self, predicate, timeout=3):
        until = time.monotonic() + timeout
        while time.monotonic() < until:
            self.app.processEvents()
            if predicate():
                return
            time.sleep(.01)
        self.fail('GUI operation did not finish')

    def test_logo_person_removal_and_expired_lease(self):
        with TemporaryDirectory() as directory:
            window = TerminalWindow(Path(directory) / 'settings.json', start=False)
            window.show()
            self.app.processEvents()
            self.assertFalse(window.logo_source.isNull())
            self.assertTrue(window.logo.isVisible())
            window.state.offer('<Synthetic User>', time.monotonic())
            window.refresh()
            self.assertEqual(window.person.text(), '<Synthetic User>')
            self.assertEqual(window.person.textFormat(), Qt.TextFormat.PlainText)
            self.assertFalse(window.logo.isVisible())
            window.state.clear()
            window.refresh()
            self.assertTrue(window.logo.isVisible())
            window.state.offer('Expired person', time.monotonic() - 4)
            window.refresh()
            self.assertEqual(window.person.text(), '')
            window.toggle_fullscreen()
            self.assertTrue(window.isFullScreen())
            window.leave_fullscreen()
            self.assertFalse(window.isFullScreen())
            window.close()

    def test_initial_password_notice_is_plain_text_and_replaces_person_until_cleared(self):
        with TemporaryDirectory() as directory:
            window=TerminalWindow(Path(directory)/'settings.json',start=False)
            window.show()
            window.state.offer(DisplayPerson('Synthetic person',('Training',),()),time.monotonic())
            window.refresh()
            window.state.offer(DisplayNotice(INITIAL_PASSWORD_NOTICE),time.monotonic())
            window.refresh();self.app.processEvents()
            self.assertTrue(window.account_notice.isVisible())
            self.assertEqual(window.account_notice.text(),INITIAL_PASSWORD_NOTICE)
            self.assertEqual(window.account_notice.textFormat(),Qt.TextFormat.PlainText)
            self.assertFalse(window.person_view.isVisible())
            self.assertEqual(window.person.text(),'');self.assertEqual(window.clock.text(),'')
            self.assertEqual(window.completed_list.count(),0)
            window.state.clear();window.refresh()
            self.assertFalse(window.account_notice.isVisible())
            window.state.offer(DisplayNotice(INITIAL_PASSWORD_NOTICE),time.monotonic()-4)
            window.refresh();self.assertEqual(window.account_notice.text(),'')
            window.close()

    def test_reader_selection_connection_validation_and_key_not_in_json(self):
        settings = Settings('http://192.168.10.20:8080')
        store = SecretStore(Mock())
        with patch('makerlab_terminal.gui.PcscBackend') as backend, patch('makerlab_terminal.gui.DesktopClient') as client:
            backend.return_value.readers.return_value = ['Synthetic EMV', 'Synthetic Contactless']
            client.return_value.status.return_value = 'Synthetic Station'
            dialog = SettingsDialog(settings, KEY, store, None)
            dialog.show()
            self.pump(lambda: dialog.reader.count() == 3 and not dialog.jobs)
            self.assertEqual(dialog.reader.currentData(), '')
            dialog.reader.setCurrentIndex(2)
            self.assertNotEqual(dialog.key.echoMode(), dialog.key.EchoMode.Normal)
            dialog.show_key.setChecked(True)
            self.assertEqual(dialog.key.echoMode(), dialog.key.EchoMode.Normal)
            dialog.check_connection()
            self.pump(lambda: not dialog.jobs)
            self.assertIn('gültig', dialog.status.text())
            dialog.validate_input()
            self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
            self.assertEqual(dialog.result_settings[0].reader, 'Synthetic Contactless')
            self.assertEqual(store.backend.set_password.call_args.args[-1], KEY)
            dialog.close()

    def test_person_columns_live_clock_training_groups_and_clear(self):
        with TemporaryDirectory() as directory:
            window=TerminalWindow(Path(directory)/'settings.json',start=False)
            window.show()
            profile=DisplayPerson('Max Mustermann',('Grundunterweisung','<Laser>'),('3D-Druck',))
            window.state.offer(profile,time.monotonic())
            with patch('makerlab_terminal.gui.QTime') as clock:
                clock.currentTime.return_value=QTime(14,15)
                window.refresh();self.app.processEvents()
                self.assertEqual(window.clock.text(),'14:15')
                clock.currentTime.return_value=QTime(14,16)
                window.refresh()
                self.assertEqual(window.clock.text(),'14:16')
            self.assertTrue(window.person_view.isVisible())
            self.assertLess(window.person.mapTo(window,window.person.rect().topLeft()).x(),
                            window.training_scroll.mapTo(window,window.training_scroll.rect().topLeft()).x())
            self.assertLess(window.completed_heading.y(),window.pending_heading.y())
            self.assertEqual(window.completed_list.count(),2)
            self.assertEqual(window.pending_list.count(),1)
            row=window.completed_list.itemAt(1).widget()
            self.assertEqual(row.findChild(QLabel).text(),'<Laser>')
            self.assertEqual(row.findChild(QLabel).textFormat(),Qt.TextFormat.PlainText)
            self.assertTrue(row.findChild(TrainingMark).completed)
            self.assertFalse(window.pending_list.itemAt(0).widget().findChild(TrainingMark).completed)
            window.state.offer(DisplayPerson('Next Person',(),()),time.monotonic())
            window.refresh()
            self.assertEqual(window.completed_list.itemAt(0).widget().text(),'Noch keine gültigen Nachweise.')
            self.assertEqual(window.pending_list.itemAt(0).widget().text(),'Keine ausstehenden Einweisungen.')
            window.state.clear();window.refresh()
            self.assertFalse(window.person_view.isVisible())
            self.assertEqual(window.clock.text(),'')
            self.assertEqual(window.completed_list.count(),0)
            self.assertEqual(window.pending_list.count(),0)
            window.state.offer('Older backend',time.monotonic());window.refresh()
            self.assertIn('Server auf V0.6.2',window.training_notice.text())
            self.assertFalse(window.completed_heading.isVisible())
            window.close()

    def test_long_training_list_scrolls_and_is_not_rebuilt_during_refresh(self):
        with TemporaryDirectory() as directory:
            window=TerminalWindow(Path(directory)/'settings.json',start=False)
            window.resize(900,600);window.show()
            window.state.offer(DisplayPerson('Synthetic Person',tuple('Einweisung '+str(i) for i in range(30)),
                ('Eine ausstehende Einweisung mit einem langen Titel für einen kleinen Bildschirm',)),time.monotonic())
            window.refresh();self.app.processEvents()
            bar=window.training_scroll.verticalScrollBar()
            self.assertGreater(bar.maximum(),0)
            bar.setValue(100)
            first=window.completed_list.itemAt(0).widget()
            window.refresh()
            self.assertIs(window.completed_list.itemAt(0).widget(),first)
            self.assertEqual(bar.value(),100)
            window.close()

    def test_missing_secret_store_allows_session_only_but_not_autostart(self):
        store = SecretStore(Mock())
        store.backend = None
        settings = Settings('http://192.168.10.20:8080', 'Synthetic Contactless')
        with patch('makerlab_terminal.gui.PcscBackend') as backend:
            backend.return_value.readers.return_value = ['Synthetic Contactless']
            dialog = SettingsDialog(settings, KEY, store, None)
            dialog.show()
            self.pump(lambda: not dialog.jobs and dialog.find.isEnabled())
            dialog.validate_input()
            self.assertIn('Schlüsselbund', dialog.status.text())
            dialog.remember.setChecked(False)
            dialog.startup.setChecked(True)
            dialog.validate_input()
            self.assertIsNone(dialog.result_settings)
            dialog.startup.setChecked(False)
            dialog.validate_input()
            self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
            dialog.close()

    def test_native_worker_shows_person_removes_on_error_and_recovers(self):
        present = {'value': True, 'error': False}
        def read(_):
            if present['error']:
                raise ReaderError('Synthetic disconnect')
            return '01020304' if present['value'] else None
        with TemporaryDirectory() as directory, patch('makerlab_terminal.gui.PcscBackend') as backend, patch('makerlab_terminal.gui.DesktopClient') as client:
            backend.return_value.readers.return_value = ['Synthetic Contactless']
            backend.return_value.read.side_effect = read
            client.return_value.lookup.return_value = 'Synthetic Person'
            client.return_value.status.return_value = 'Synthetic Station'
            window = TerminalWindow(Path(directory) / 'settings.json', start=False)
            window.settings = Settings('http://192.168.10.20:8080', 'Synthetic Contactless')
            window.key = KEY
            window.show()
            window.begin()
            try:
                self.pump(lambda: window.person.text() == 'Synthetic Person')
                present['error'] = True
                self.pump(lambda: not window.state.reader_ready and window.person.text() == '')
                present['error'] = False
                self.pump(lambda: window.person.text() == 'Synthetic Person')
                present['value'] = False
                self.pump(lambda: window.person.text() == '')
            finally:
                window.close()
                self.pump(lambda: window.worker is None)

    def test_closing_during_late_reply_clears_name_and_waits_for_worker(self):
        entered, release = threading.Event(), threading.Event()
        def lookup(_):
            entered.set()
            release.wait(3)
            return 'Late Person'
        with TemporaryDirectory() as directory, patch('makerlab_terminal.gui.PcscBackend') as backend, patch('makerlab_terminal.gui.DesktopClient') as client:
            backend.return_value.readers.return_value = ['Synthetic Contactless']
            backend.return_value.read.return_value = '01020304'
            client.return_value.lookup.side_effect = lookup
            client.return_value.status.return_value = 'Synthetic Station'
            window = TerminalWindow(Path(directory) / 'settings.json', start=False)
            window.settings = Settings('http://192.168.10.20:8080', 'Synthetic Contactless')
            window.key = KEY
            window.show()
            window.begin()
            try:
                self.pump(entered.is_set)
                window.close()
                self.assertEqual(window.person.text(), '')
            finally:
                release.set()
                window.close()
                self.pump(lambda: window.worker is None)
            self.assertFalse(window.isVisible())

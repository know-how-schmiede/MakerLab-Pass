"""Synthetic PC/SC connections; no physical tags, HTTP or real bookings."""
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import ModuleType
from unittest import TestCase
from unittest.mock import Mock, patch

from tools import nfc_reader as nfc


UID = '01020304'
OTHER = '04010203040506'
NAME = 'Synthetic Contactless Reader 0'


class SmartcardError(Exception):
    pass


class NoCardError(SmartcardError):
    pass


class PcscContextError(Exception):
    def __init__(self, hresult):
        super().__init__('private provider context detail')
        self.hresult = hresult


class ContextTest(TestCase):
    def backend(self, events):
        # PC/SC exceptions have a separate hierarchy from SmartcardException.
        modules = {name: ModuleType(name) for name in (
            'smartcard', 'smartcard.System', 'smartcard.Exceptions',
            'smartcard.pcsc', 'smartcard.pcsc.PCSCExceptions')}
        modules['smartcard.System'].readers = Mock(side_effect=events)
        modules['smartcard.Exceptions'].SmartcardException = SmartcardError
        modules['smartcard.Exceptions'].NoCardException = NoCardError
        modules['smartcard.pcsc.PCSCExceptions'].BaseSCardException = PcscContextError
        with patch.dict(sys.modules, modules):
            return nfc.PcscBackend()

    def test_denied_context_has_actionable_message_and_cli_returns_failure(self):
        for status in (0x8010006A, 0x8010006A - 0x100000000):
            backend = self.backend([PcscContextError(status)])
            output = StringIO()
            with patch.object(nfc, 'PcscBackend', return_value=backend), redirect_stderr(output):
                self.assertEqual(nfc.main(['--list-readers']), 1)
            self.assertIn('Polkit', output.getvalue())
            self.assertNotIn('private provider', output.getvalue())
            self.assertNotIn('Traceback', output.getvalue())

    def test_other_context_error_is_recoverable_without_provider_details(self):
        backend = self.backend([PcscContextError(0x8010001D), [NAME]])
        with self.assertRaisesRegex(nfc.ReaderError, 'Smartcard-Dienst') as caught:
            backend.readers()
        self.assertNotIn('private provider', str(caught.exception))
        self.assertEqual(backend.readers(), [NAME])


class BackendTest(TestCase):
    def setUp(self):
        self.backend = nfc.PcscBackend.__new__(nfc.PcscBackend)
        self.backend._error = SmartcardError
        self.backend._no_card = NoCardError
        self.connection = Mock()
        self.reader = Mock()
        self.reader.createConnection.return_value = self.connection

    def test_uid_command_only_and_cleanup_for_supported_lengths(self):
        for size in (4, 7, 10):
            self.connection.reset_mock()
            self.connection.transmit.return_value = (list(range(size)), 0x90, 0)
            self.assertEqual(self.backend.read(self.reader), bytes(range(size)).hex().upper())
            self.connection.transmit.assert_called_once_with([0xFF, 0xCA, 0, 0, 0])
            self.connection.disconnect.assert_called_once()
            self.connection.release.assert_called_once()

    def test_no_card_is_only_normal_empty_state(self):
        self.connection.connect.side_effect = NoCardError()
        self.assertIsNone(self.backend.read(self.reader))
        self.connection.transmit.assert_not_called()
        self.connection.release.assert_called_once()

    def test_connection_errors_do_not_become_card_removal_or_leak_data(self):
        self.connection.connect.side_effect = SmartcardError('private provider data')
        with self.assertRaises(nfc.ReaderError) as caught:
            self.backend.read(self.reader)
        self.assertNotIn('private provider data', str(caught.exception))
        self.connection.release.assert_called_once()

    def test_bad_status_or_length_not_forwarded(self):
        for response in (([1, 2, 3, 4], 0x6A, 0x81), ([], 0x90, 0), ([1]*5, 0x90, 0)):
            self.connection.transmit.return_value = response
            with self.assertRaises(nfc.ReaderError):
                self.backend.read(self.reader)

    def test_cleanup_error_after_unplug_does_not_mask_read_error(self):
        self.connection.transmit.side_effect = SmartcardError('provider detail')
        self.connection.disconnect.side_effect = SmartcardError()
        self.connection.release.side_effect = SmartcardError()
        with self.assertRaisesRegex(nfc.ReaderError, 'Kartenverbindung'):
            self.backend.read(self.reader)


class WatchTest(TestCase):
    def run_scans(self, events, callback=None):
        reader = NAME
        backend = Mock()
        backend.readers.return_value = [reader]
        backend.read.side_effect = events
        callback = callback or Mock()
        messages = []
        remaining = len(events)

        def sleep(_):
            nonlocal remaining
            remaining -= 1
            if not remaining:
                raise KeyboardInterrupt()

        with self.assertRaises(KeyboardInterrupt):
            nfc.watch(backend, NAME, callback, messages.append, sleep=sleep)
        return callback, messages

    def test_held_card_only_once_then_rearm_on_removal(self):
        callback, _ = self.run_scans([UID, UID, None, UID, UID])
        self.assertEqual(callback.call_count, 2)

    def test_direct_tag_change(self):
        callback, _ = self.run_scans([UID, OTHER, OTHER])
        self.assertEqual([call.args[0] for call in callback.call_args_list], [UID, OTHER])

    def test_card_error_does_not_rearm_held_tag_and_reports_once(self):
        callback, messages = self.run_scans([UID, nfc.ReaderError('offline'), nfc.ReaderError('offline'), UID])
        callback.assert_called_once_with(UID)
        self.assertEqual(messages.count('offline'), 1)

    def test_unplug_reconnect_same_tag_not_resent(self):
        backend = Mock()
        backend.readers.side_effect = [[NAME], [], [NAME], [NAME]]
        backend.read.side_effect = [UID, UID, None]
        callback = Mock()
        ticks = iter([None, None, None])

        def sleep(_):
            if next(ticks, 'stop') == 'stop':
                raise KeyboardInterrupt()

        with self.assertRaises(KeyboardInterrupt):
            nfc.watch(backend, NAME, callback, Mock(), sleep=sleep)
        callback.assert_called_once_with(UID)

    def test_failed_delivery_not_replayed_until_removal(self):
        callback = Mock(side_effect=[ValueError('network'), None])
        callback, messages = self.run_scans([UID, UID, None, UID], callback)
        self.assertEqual(callback.call_count, 2)
        self.assertTrue(any('Keine Offline-Warteschlange' in message for message in messages))
        self.assertFalse(any(UID in message for message in messages))

    def test_once_success_failure_and_deadline_have_distinct_exit_codes(self):
        backend = Mock()
        backend.readers.return_value = [NAME]
        backend.read.return_value = UID
        self.assertEqual(nfc.watch(backend, NAME, Mock(), Mock(), once=True), 0)
        self.assertEqual(nfc.watch(backend, NAME, Mock(side_effect=ValueError()), Mock(), once=True), 1)
        backend.read.return_value = None
        self.assertEqual(nfc.watch(backend, NAME, Mock(), Mock(), once=True,
                                  timeout=1, clock=Mock(side_effect=[0, 0, 2]), sleep=Mock()), 1)


class CliTest(TestCase):
    def call_main(self, args):
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            result = nfc.main(args)
        return result, output.getvalue()

    def test_selection_requires_exact_unique_interface(self):
        for readers, name in (([NAME], 'Contactless'), ([NAME, NAME], NAME), ([], NAME)):
            with self.assertRaises(nfc.ReaderError):
                nfc.select_reader(readers, name)
        self.assertEqual(nfc.select_reader([NAME, 'Synthetic EMV'], NAME), NAME)

    @patch.object(nfc, 'PcscBackend')
    def test_list_does_not_read_card_or_start_terminal(self, factory):
        factory.return_value.readers.return_value = [NAME, 'Synthetic EMV']
        with patch.object(nfc, 'Reader') as terminal:
            code, output = self.call_main(['--list-readers'])
        self.assertEqual(code, 0)
        self.assertIn(NAME, output)
        factory.return_value.read.assert_not_called()
        terminal.assert_not_called()

    @patch.object(nfc, 'PcscBackend')
    def test_diagnose_offline_private_by_default_explicit_uid_for_assignment(self, factory):
        factory.return_value.readers.return_value = [NAME]
        factory.return_value.read.return_value = UID
        for reveal in (False, True):
            args = ['--diagnose', '--reader', NAME, '--once'] + (['--show-uid'] if reveal else [])
            with patch.object(nfc, 'Reader') as terminal:
                code, output = self.call_main(args)
            self.assertEqual(code, 0)
            self.assertEqual(UID in output, reveal)
            self.assertIn('keine Buchung', output)
            terminal.assert_not_called()

    @patch.object(nfc, 'PcscBackend')
    def test_mtls_forwarding_only_scan_never_action_or_uid_output(self, factory):
        factory.return_value.readers.return_value = [NAME]
        factory.return_value.read.return_value = UID
        with TemporaryDirectory() as directory:
            config = Path(directory) / 'reader.toml'
            config.write_text('terminal_url = "https://terminal.example.edu"\n', encoding='utf-8')
            with patch.object(nfc, 'Reader') as terminal:
                code, output = self.call_main(['--config', str(config), '--reader', NAME, '--once'])
        self.assertEqual(code, 0)
        terminal.return_value.event.assert_called_once_with({'uid': UID})
        self.assertNotIn(UID, output)
        self.assertIn('Noch keine Buchung', output)

    def test_uid_output_requires_diagnose_and_reader_is_mandatory(self):
        for args in (['--diagnose'], ['--config', 'unused', '--reader', NAME, '--show-uid'],
                     ['--diagnose', '--reader', NAME, '--timeout', '0']):
            with self.assertRaises(SystemExit) as caught:
                self.call_main(args)
            self.assertEqual(caught.exception.code, 2)

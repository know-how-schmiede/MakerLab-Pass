"""One physical reader, fresh samples and fail-closed combined mode."""
from unittest import TestCase
from unittest.mock import Mock

from makerlab_terminal.reader import CombinedWorker, StationClient
from tools.kiosk_reader import DisplayState, DisplayPerson
from tools.nfc_errors import ReaderError


class CombinedWorkerTest(TestCase):
    def setUp(self):
        self.time = 10
        self.backend = Mock()
        self.backend.readers.return_value = ['Synthetic contactless']
        self.backend.read.return_value = None
        self.display = Mock()
        self.display.lookup.return_value = DisplayPerson('Synthetic person')
        self.enrollment = Mock()
        self.response = {'station_id': 1, 'station': 'Synthetic', 'job_id': None, 'state': 'idle', 'expires_in': 0}
        self.enrollment.poll.side_effect = lambda _: dict(self.response)
        self.enrollment.call.return_value = {'accepted': True}
        self.state = DisplayState(clock=lambda: self.time)
        self.worker = CombinedWorker(self.backend, 'Synthetic contactless', self.display, self.state,
                                    Mock(), clock=lambda: self.time, enrollment=self.enrollment)

    def step(self, uid=None):
        self.backend.read.return_value = uid
        self.time += 1.1
        self.worker.step()

    def pending(self, identifier='a'*48):
        self.response.update(job_id=identifier, state='pending', expires_in=60)

    def test_enrollment_only_never_looks_up_people_before_during_or_after_capture(self):
        self.worker.display_enabled = False
        self.state.offer('Previous person', self.time)
        self.step('01020304')
        self.assertEqual(self.state.snapshot()['state'], 'idle')
        self.pending(); self.step(None); self.step('11223344')
        self.enrollment.call.assert_called_once()
        self.response.update(job_id=None, state='idle', expires_in=0)
        self.step('11223344')
        self.assertEqual(self.state.snapshot()['state'], 'idle')
        self.display.lookup.assert_not_called()

    def test_existing_card_is_not_captured_and_display_resumes_after_job(self):
        self.step('01020304')
        self.assertEqual(self.state.snapshot()['state'], 'person')
        self.pending(); self.step('01020304')
        self.assertEqual(self.state.snapshot()['state'], 'idle')
        self.enrollment.call.assert_not_called()
        self.step(None); self.step('01020304')
        self.enrollment.call.assert_called_once_with('/api/enrollment-station/capture', {'job_id': 'a'*48, 'uid': '01020304'})
        self.response['state'] = 'captured'
        self.step('01020304')
        self.assertEqual(self.enrollment.call.call_count, 1)
        self.response.update(job_id=None, state='idle', expires_in=0)
        self.step('01020304')
        self.assertEqual(self.state.snapshot()['state'], 'person')

    def test_new_job_requires_new_lift_and_failed_scan_is_not_queued(self):
        self.pending(); self.step(None)
        self.enrollment.call.side_effect = ConnectionError()
        self.step('01020304')
        self.assertEqual(self.state.snapshot()['state'], 'idle')
        self.response['job_id'] = 'b'*48
        self.enrollment.call.side_effect = None
        self.step('01020304')
        self.assertEqual(self.enrollment.call.call_count, 1)
        self.step(None); self.step('11223344')
        self.assertEqual(self.enrollment.call.call_args.args[1], {'job_id': 'b'*48, 'uid': '11223344'})

    def test_poll_or_reader_failure_clears_person_and_prevents_capture(self):
        self.step('01020304')
        self.enrollment.poll.side_effect = ConnectionError()
        self.step('01020304')
        self.assertEqual(self.state.snapshot()['state'], 'idle')
        self.enrollment.call.assert_not_called()
        self.enrollment.poll.side_effect = lambda _: dict(self.response)
        self.backend.read.side_effect = ReaderError('Synthetic disconnect')
        self.time += 2; self.worker.step()
        self.enrollment.poll.assert_called_with(False)
        self.assertFalse(self.state.reader_ready)

    def test_expired_job_and_delayed_card_change_do_not_capture(self):
        self.pending(); self.step(None)
        self.response['expires_in'] = 0
        self.step('01020304')
        self.enrollment.call.assert_not_called()
        self.response['expires_in'] = 60
        self.step(None)
        self.backend.read.side_effect = ['01020304', '11223344']
        self.time += 2; self.worker.step()
        self.enrollment.call.assert_not_called()

    def test_malformed_poll_never_shows_a_stale_person(self):
        self.step('01020304')
        self.enrollment.poll.side_effect = None
        self.enrollment.poll.return_value = {'job_id': 'a'*48, 'state': 'pending', 'expires_in': '60'}
        self.step('01020304')
        self.assertEqual(self.state.snapshot()['state'], 'idle')
        self.assertFalse(self.worker.enrollment_ready)


class StationClientTest(TestCase):
    def client(self):
        return StationClient({'portal_url': 'http://127.0.0.1:8080', 'http_test': True}, 'S'*43)

    def test_keys_must_identify_same_station_and_status_does_not_send_uid(self):
        client = self.client(); client.call = Mock(return_value={'station_id': 1, 'station': 'Synthetic', 'status': 'ready'})
        display = Mock(); display.call.return_value = {'station_id': 2}
        with self.assertRaises(ReaderError): client.check_station(display)
        display.call.return_value = {'station_id': 1}
        self.assertEqual(client.check_station(display), 'Synthetic')
        client.call.assert_called_with('/api/enrollment-station/status', {})

    def test_malformed_poll_is_rejected(self):
        client = self.client()
        for result in ({}, {'station_id': True, 'station': 'x', 'state': 'idle'},
                       {'station_id': 1, 'station': 'x', 'state': 'pending', 'job_id': 3}):
            client.call = Mock(return_value=result)
            with self.assertRaises(ReaderError): client.poll(True)

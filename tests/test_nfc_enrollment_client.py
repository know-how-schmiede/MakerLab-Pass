"""Enrollment client transport and fresh-card gating; no external connections."""
from io import BytesIO
from pathlib import Path
import runpy
from unittest import TestCase
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError

from tools.nfc_enrollment import EnrollmentClient, NoRedirect, run_enrollment
from tools.nfc_reader import ReaderError


class EnrollmentClientTest(TestCase):
    def test_direct_script_backend_uid_rejection_does_not_stop_enrollment(self):
        # A direct script defines its classes outside tools.nfc_reader. Errors
        # must still have the same identity as the enrollment client's handler.
        script=runpy.run_path(str(Path(__file__).resolve().parents[1]/'tools'/'nfc_reader.py'))
        backend=script['PcscBackend'].__new__(script['PcscBackend'])

        class SmartcardError(Exception):
            pass

        class NoCardError(SmartcardError):
            pass

        connection=Mock()
        connection.transmit.side_effect=[([],0x63,0x00),([1,2,3,4],0x90,0)]
        reader=Mock(); reader.__str__=Mock(return_value='Synthetic reader')
        reader.createConnection.return_value=connection
        backend._readers=lambda:[reader]
        backend._error,backend._no_card=SmartcardError,NoCardError
        client=Mock(); client.pair.return_value='SYNTHETIC0'
        client.call.return_value={'paired':True,'job_id':None}
        reports=[]
        ticks=0

        def sleep(_):
            nonlocal ticks
            ticks+=1
            if ticks==2:
                raise KeyboardInterrupt()

        with self.assertRaises(KeyboardInterrupt):
            run_enrollment(backend,'Synthetic reader',client,reports.append,sleep=sleep)
        self.assertEqual(connection.transmit.call_count,2)
        self.assertTrue(any('6300' in message for message in reports))
        self.assertNotIn('01020304',''.join(reports))

    def test_https_origin_required_and_loopback_exception_is_explicit(self):
        for origin in ('http://192.168.1.167:8080', 'https://user:pass@example.edu',
                       'https://example.edu/path', 'https://example.edu?token=x', 'file:///local'):
            with self.assertRaises((ValueError, ReaderError)):
                EnrollmentClient(origin, local_test=True)
        with self.assertRaises(ReaderError):
            EnrollmentClient('http://127.0.0.1:8080')
        EnrollmentClient('https://portal.example.edu')
        EnrollmentClient('http://127.0.0.1:8080', local_test=True)

    def test_redirect_is_never_followed(self):
        with self.assertRaises(ReaderError):
            NoRedirect().redirect_request(None, None, 302, '', {}, 'https://foreign.example')

    def test_private_http_opt_in_header_on_all_machine_calls_and_https_not_downgraded(self):
        client=EnrollmentClient('http://192.168.1.167:8080',http_test=True)
        response=Mock(); response.__enter__=Mock(return_value=response); response.__exit__=Mock()
        response.read.return_value=b'{"paired":true,"job_id":null}'
        client.opener.open=Mock(return_value=response)
        client.call('/api/nfc-reader/poll',{})
        request=client.opener.open.call_args.args[0]
        self.assertEqual(request.get_header('X-makerlab-http-test'),'1')
        self.assertFalse(EnrollmentClient('https://portal.example.edu',http_test=True).http_test)

    def test_identical_immediate_retry_without_cookie_or_credentials_in_url(self):
        client=EnrollmentClient('https://portal.example.edu'); client.token='x'*43
        response=Mock(); response.__enter__=Mock(return_value=response); response.__exit__=Mock()
        response.read.return_value=b'{"accepted":true}'
        client.opener.open=Mock(side_effect=[URLError('offline'),response])
        body={'job_id':'synthetic','uid':'01020304'}
        self.assertTrue(client.call('/api/nfc-reader/capture',body)['accepted'])
        requests=[call.args[0] for call in client.opener.open.call_args_list]
        self.assertEqual(requests[0].data,requests[1].data)
        self.assertNotIn('01020304',requests[0].full_url)
        self.assertIsNone(requests[0].get_header('Cookie'))
        self.assertEqual(requests[0].get_header('Authorization'),'Bearer '+'x'*43)

    def test_http_rejection_is_not_retried_and_offline_has_no_success(self):
        client=EnrollmentClient('https://portal.example.edu')
        client.opener.open=Mock(side_effect=HTTPError('https://portal.example.edu',403,'',{},BytesIO()))
        with self.assertRaises(ReaderError):client.call('/api/nfc-reader/poll',{})
        self.assertEqual(client.opener.open.call_count,1)
        client.opener.open=Mock(side_effect=URLError('offline'))
        with self.assertRaises(ConnectionError):client.call('/api/nfc-reader/poll',{})
        self.assertEqual(client.opener.open.call_count,2)

    def run_agent(self, values, jobs, fail_capture=False):
        backend=Mock(); backend.readers.return_value=['Synthetic reader']; backend.read.side_effect=values
        client=Mock(); client.pair.return_value='PAIRCODE00'
        states=iter(jobs)

        def call(endpoint, body):
            if endpoint.endswith('/poll'):
                return {'paired':True,'job_id':next(states,None)}
            if fail_capture:
                raise ConnectionError()
            return {'accepted':True}

        client.call.side_effect=call
        current=0; index=0

        def sleep(seconds):
            nonlocal current,index
            current+=seconds;index+=1
            if index>=len(values):raise KeyboardInterrupt()

        reports=[]
        with self.assertRaises(KeyboardInterrupt):
            run_enrollment(backend,'Synthetic reader',client,reports.append,sleep=sleep,clock=lambda:current)
        captured=[call.args[1] for call in client.call.call_args_list if call.args[0].endswith('/capture')]
        return captured,reports

    def test_card_read_before_job_is_not_replayed_when_job_starts(self):
        captured,_=self.run_agent(['01020304']*8,[None,'job'])
        self.assertEqual(captured,[])

    def test_fresh_card_for_current_job_sent_once_and_uid_never_reported(self):
        captured,reports=self.run_agent([None,None,None,None,'01020304','01020304'],[None,'job'])
        self.assertEqual(captured,[{'job_id':'job','uid':'01020304'}])
        self.assertNotIn('01020304',''.join(reports))

    def test_uncertain_capture_does_not_replay_held_card(self):
        captured,reports=self.run_agent([None,'01020304']+['01020304']*6,['job','job'],True)
        self.assertEqual(len(captured),1)
        self.assertTrue(any('Keine Warteschlange' in message for message in reports))

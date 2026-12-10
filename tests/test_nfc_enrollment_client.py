"""Enrollment client transport and fresh-card gating; no external connections."""
from io import BytesIO
from pathlib import Path
import runpy
from unittest import TestCase
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError

from tools.nfc_enrollment import EnrollmentClient, NoRedirect
from tools.nfc_reader import ReaderError


class EnrollmentClientTest(TestCase):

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
        client.call('/api/enrollment-station/poll',{})
        request=client.opener.open.call_args.args[0]
        self.assertEqual(request.get_header('X-makerlab-http-test'),'1')
        self.assertFalse(EnrollmentClient('https://portal.example.edu',http_test=True).http_test)

    def test_identical_immediate_retry_without_cookie_or_credentials_in_url(self):
        client=EnrollmentClient('https://portal.example.edu'); client.token='x'*43
        response=Mock(); response.__enter__=Mock(return_value=response); response.__exit__=Mock()
        response.read.return_value=b'{"accepted":true}'
        client.opener.open=Mock(side_effect=[URLError('offline'),response])
        body={'job_id':'synthetic','uid':'01020304'}
        self.assertTrue(client.call('/api/enrollment-station/capture',body)['accepted'])
        requests=[call.args[0] for call in client.opener.open.call_args_list]
        self.assertEqual(requests[0].data,requests[1].data)
        self.assertNotIn('01020304',requests[0].full_url)
        self.assertIsNone(requests[0].get_header('Cookie'))
        self.assertEqual(requests[0].get_header('Authorization'),'Bearer '+'x'*43)

    def test_http_rejection_is_not_retried_and_offline_has_no_success(self):
        client=EnrollmentClient('https://portal.example.edu')
        client.opener.open=Mock(side_effect=HTTPError('https://portal.example.edu',403,'',{},BytesIO()))
        with self.assertRaises(ReaderError):client.call('/api/enrollment-station/poll',{})
        self.assertEqual(client.opener.open.call_count,1)
        client.opener.open=Mock(side_effect=URLError('offline'))
        with self.assertRaises(ConnectionError):client.call('/api/enrollment-station/poll',{})
        self.assertEqual(client.opener.open.call_count,2)

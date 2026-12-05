"""Real loopback TLS handshakes; the verified test gateway replaces nginx only here."""
from datetime import datetime, timedelta, timezone
import ipaddress
import ssl
import threading
import unittest
from urllib.error import URLError, HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
from sqlalchemy.orm import Session
from werkzeug.serving import make_server, WSGIRequestHandler

import test_stations as fixtures
from makerlab_pass.station_models import StationCertificate
from makerlab_pass.station_security import certificate_details


def issue(name, key, issuer, issuer_key, *, ca=False, server=False):
    subject=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,name)])
    current=datetime.now(timezone.utc)
    builder=(x509.CertificateBuilder().subject_name(subject).issuer_name(issuer or subject)
        .public_key(key.public_key()).serial_number(x509.random_serial_number())
        .not_valid_before(current-timedelta(minutes=1)).not_valid_after(current+timedelta(days=2))
        .add_extension(x509.BasicConstraints(ca=ca,path_length=None),critical=True)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()),critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(issuer_key.public_key()),critical=False)
        .add_extension(x509.KeyUsage(digital_signature=True,content_commitment=False,key_encipherment=False,
            data_encipherment=False,key_agreement=False,key_cert_sign=ca,crl_sign=ca,
            encipher_only=False,decipher_only=False),critical=True))
    if not ca:
        builder=builder.add_extension(x509.ExtendedKeyUsage([
            ExtendedKeyUsageOID.SERVER_AUTH if server else ExtendedKeyUsageOID.CLIENT_AUTH]),critical=False)
    if server:
        builder=builder.add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address('127.0.0.1'))]),critical=False)
    return builder.sign(issuer_key,hashes.SHA256())


class RealTlsTest(unittest.TestCase):
    setUp = fixtures.StationTest.setUp
    add_account = fixtures.StationTest.add_account
    card = fixtures.StationTest.card
    def test_real_mutual_tls_missing_client_and_registry_revocation(self):
        key=ec.generate_private_key(ec.SECP256R1())
        ca=issue('Synthetic CA',key,None,key,ca=True)
        server_key=ec.generate_private_key(ec.SECP256R1())
        client_key=ec.generate_private_key(ec.SECP256R1())
        server=issue('Synthetic server',server_key,ca.subject,key,server=True)
        client=issue('Synthetic client',client_key,ca.subject,key)
        for name,value in [('ca',ca),('server',server),('client',client)]:
            (self.directory/f'{name}.pem').write_bytes(value.public_bytes(serialization.Encoding.PEM))
        for name,value in [('server',server_key),('client',client_key)]:
            (self.directory/f'{name}.key').write_bytes(value.private_bytes(serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
        details=certificate_details(client.public_bytes(serialization.Encoding.PEM).decode())
        with Session(self.engine) as db:
            row=db.get(StationCertificate,self.cert_id)
            row.fingerprint_sha256,row.valid_from,row.valid_until=details;db.commit()
        class VerifiedGateway(WSGIRequestHandler):
            def make_environ(self):
                environment=super().make_environ()
                environment['HTTP_X_MAKERLAB_CLIENT_VERIFY']='SUCCESS'
                environment['HTTP_X_MAKERLAB_CLIENT_CERT']=quote(ssl.DER_cert_to_PEM_cert(self.connection.getpeercert(binary_form=True)))
                environment['HTTP_X_FORWARDED_PROTO']='https'
                return environment
            def log(self,*_args,**_kwargs):pass
        context=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(self.directory/'server.pem',self.directory/'server.key')
        context.load_verify_locations(self.directory/'ca.pem');context.verify_mode=ssl.CERT_REQUIRED
        gateway=make_server('127.0.0.1',0,self.terminal,ssl_context=context,request_handler=VerifiedGateway,threaded=True)
        thread=threading.Thread(target=gateway.serve_forever,daemon=True);thread.start()
        try:
            url=f'https://127.0.0.1:{gateway.server_port}/terminal'
            request=Request(url,headers={'Host':'terminal.example.edu','X-MakerLab-Client-Cert':'forged'})
            client_context=ssl.create_default_context(cafile=str(self.directory/'ca.pem'))
            # Windows may report the rejected certificate-less handshake as a TCP reset.
            # The following requests still require 200 with a certificate and 403 after revocation.
            with self.assertRaises((URLError,ssl.SSLError,ConnectionResetError)):
                urlopen(request,context=client_context,timeout=3)
            client_context.load_cert_chain(self.directory/'client.pem',self.directory/'client.key')
            with urlopen(request,context=client_context,timeout=3) as response:self.assertEqual(response.status,200)
            with Session(self.engine) as db:db.get(StationCertificate,self.cert_id).revoked_at='synthetic';db.commit()
            with self.assertRaises(HTTPError) as error:urlopen(request,context=client_context,timeout=3)
            self.assertEqual(error.exception.code,403)
        finally:
            gateway.shutdown();gateway.server_close();thread.join(timeout=3)



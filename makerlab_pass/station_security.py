"""mTLS identity is accepted only from a configured, isolated reverse proxy."""
import hashlib
import hmac
import ipaddress
import re
from urllib.parse import unquote

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.x509.oid import ExtendedKeyUsageOID
from flask import abort, current_app, request
from sqlalchemy import select

from .station_models import Station, StationCertificate
from .data_keys import data_secret


def uid_digest(config, value):
    if not isinstance(value, str):
        raise ValueError("NFC UID must be hexadecimal text.")
    value = re.sub(r"[:\s-]", "", value).upper()
    if not re.fullmatch(r"(?:[0-9A-F]{2}){4,10}", value) or len(value) not in {8, 14, 20}:
        raise ValueError("Enter a 4, 7 or 10 byte hexadecimal NFC UID.")
    return hmac.new(data_secret(config).encode(), ("nfc-uid-v1:" + value).encode(), hashlib.sha256).hexdigest()


def certificate_details(pem):
    if len(pem) > 16000 or "PRIVATE KEY" in pem or pem.count("BEGIN CERTIFICATE") != 1:
        raise ValueError("Paste one public client certificate, never a private key.")
    try:
        cert = x509.load_pem_x509_certificate(pem.encode("ascii"))
        constraints = cert.extensions.get_extension_for_class(x509.BasicConstraints).value
        usage = cert.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value
        if constraints.ca or ExtendedKeyUsageOID.CLIENT_AUTH not in usage:
            raise ValueError()
    except (ValueError, UnicodeError, x509.ExtensionNotFound):
        raise ValueError("A public end-entity certificate with clientAuth usage is required.") from None
    return (cert.fingerprint(hashes.SHA256()).hex(), int(cert.not_valid_before_utc.timestamp()),
            int(cert.not_valid_after_utc.timestamp()))


def trusted_proxy(settings, remote):
    try:
        return any(ipaddress.ip_address(remote) == ipaddress.ip_address(value)
                   for value in settings.get("trusted_proxy_ips", []))
    except ValueError:
        return False


def terminal_identity(db, timestamp):
    settings = current_app.config["MAKERLAB_CONFIG"]["terminal"]
    if not settings["enabled"] or not trusted_proxy(settings, request.remote_addr):
        abort(403)
    if (request.headers.get("X-MakerLab-Client-Verify") != "SUCCESS"
            or request.headers.get("X-Forwarded-Proto") != "https"):
        abort(403)
    try:
        fingerprint, valid_from, valid_until = certificate_details(unquote(request.headers.get("X-MakerLab-Client-Cert", "")))
    except ValueError:
        abort(403)
    certificate = db.scalar(select(StationCertificate).where(StationCertificate.fingerprint_sha256 == fingerprint))
    station = db.get(Station, certificate.station_id) if certificate else None
    if (not certificate or certificate.revoked_at or not station or not station.is_active
            or not max(valid_from, certificate.valid_from) <= timestamp < min(valid_until, certificate.valid_until)):
        abort(403)
    return station, certificate


def deny_terminal_portal_access(config):
    """Block workstation access even when a station omits its client certificate."""
    settings = config["terminal"]
    if not settings["enabled"]:
        return
    # Identity headers must never be accepted as portal credentials, including
    # when a terminal proxy is accidentally pointed at the workstation backend.
    if request.headers.get("X-MakerLab-Client-Cert") or request.headers.get("X-MakerLab-Client-Verify"):
        abort(403)
    address = request.remote_addr
    if trusted_proxy(settings, address):
        address = request.headers.get("X-Real-IP", "")
        if not address:
            # Local readiness is not a user entry point.
            if request.path == "/health/ready":
                return
            abort(403)
    try:
        client = ipaddress.ip_address(address)
        if any(client in ipaddress.ip_network(network) for network in settings["client_networks"]):
            abort(403)
    except ValueError:
        abort(403)

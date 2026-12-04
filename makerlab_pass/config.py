"""Read deployment configuration without creating runtime files on import."""

import ipaddress
import os
from pathlib import Path
import tomllib
from urllib.parse import urlsplit


def validate_url(value: str, mode: str) -> None:
    url = urlsplit(value)
    if (mode not in {"production", "homeoffice"} or not url.hostname
            or url.username or url.password or url.path or url.query or url.fragment):
        raise ValueError("Invalid public URL or deployment mode")
    if url.port is not None and not 1 <= url.port <= 65535:
        raise ValueError("Invalid URL port")
    if mode == "production":
        if url.scheme != "https":
            raise ValueError("Production requires HTTPS")
    else:
        if url.scheme != "http":
            raise ValueError("Homeoffice requires an explicit private HTTP URL")
        address = ipaddress.IPv4Address(url.hostname)
        networks = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8")
        if not any(address in ipaddress.IPv4Network(network) for network in networks):
            raise ValueError("Homeoffice URL must use a private IPv4 address")


def load_config(filename: str | Path | None = None) -> dict:
    filename = filename or os.environ.get("MAKERLAB_PASS_CONFIG")
    if not filename:
        raise ValueError("MAKERLAB_PASS_CONFIG is required; run init-config first")
    with open(filename, "rb") as source:
        config = tomllib.load(source)
    validate_url(config["public_url"], config["mode"])
    data_dir = Path(config["data_dir"])
    if not data_dir.is_absolute() or not data_dir.is_dir():
        raise ValueError("Configured data directory must exist and be absolute")
    if not isinstance(config.get("secret_key"), str) or len(config["secret_key"]) < 40:
        raise ValueError("Missing or invalid application secret")
    if config.get("smtp_enabled") is not False:
        raise ValueError("Keep legacy smtp_enabled false; configure delivery in Settings > Email or account_mail")
    mail = config.setdefault("account_mail", {"transport": "disabled"})
    transport = mail.get("transport", "disabled")
    if transport not in {"disabled", "file", "starttls", "tls"}:
        raise ValueError("Invalid account mail transport")
    mail["transport"] = transport
    if transport == "file" and config["mode"] != "homeoffice":
        raise ValueError("File mail is only permitted for homeoffice test data")
    if transport in {"starttls", "tls"}:
        if not isinstance(mail.get("host"), str) or not mail["host"] or any(c.isspace() for c in mail["host"]):
            raise ValueError("Account SMTP host required")
        if not isinstance(mail.get("port"), int) or not 1 <= mail["port"] <= 65535:
            raise ValueError("Invalid account SMTP port")
        sender = mail.get("from_address", "")
        if not isinstance(sender, str):
            raise ValueError("Valid account mail sender required")
        from .accounts import email
        mail["from_address"] = email(sender)
        if mail.get("username") and not mail.get("password"):
            raise ValueError("SMTP credentials incomplete")
    return config

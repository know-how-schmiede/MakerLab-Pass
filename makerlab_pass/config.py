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
    if transport not in {"disabled", "file", "plain", "starttls", "tls"}:
        raise ValueError("Invalid account mail transport")
    mail["transport"] = transport
    if transport == "file" and config["mode"] != "homeoffice":
        raise ValueError("File mail is only permitted for homeoffice test data")
    if transport in {"plain", "starttls", "tls"}:
        if transport == "plain" and (mail.get("username") or mail.get("password")):
            raise ValueError("Unencrypted SMTP requires a relay without authentication")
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
    terminal = config.setdefault("terminal", {"enabled": False})
    if type(terminal.get("enabled")) is not bool:
        raise ValueError("Terminal enabled must be true or false")
    if terminal["enabled"]:
        if config["mode"] != "production":
            raise ValueError("The terminal requires production HTTPS and an isolated reverse proxy")
        public = urlsplit(terminal.get("public_url", ""))
        validate_url(terminal.get("public_url", ""), "production")
        if public.hostname == urlsplit(config["public_url"]).hostname:
            raise ValueError("Terminal and workstation need separate hostnames")
        if not terminal.get("trusted_proxy_ips") or not terminal.get("client_networks"):
            raise ValueError("Configure the trusted proxy and all terminal client networks")
        for value in terminal["trusted_proxy_ips"]:
            if not ipaddress.ip_address(value).is_loopback:
                raise ValueError("Terminal proxy must run on the backend host loopback interface")
        for value in terminal["client_networks"]:
            ipaddress.ip_network(value)
        port = terminal.setdefault("backend_port", 8081)
        if type(port) is not int or not 1024 <= port <= 65535 or port == (urlsplit(config["public_url"]).port or 443):
            raise ValueError("Invalid terminal backend port")
    return config

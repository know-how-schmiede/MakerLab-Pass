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
        raise ValueError("Mail delivery is not available in this release")
    return config

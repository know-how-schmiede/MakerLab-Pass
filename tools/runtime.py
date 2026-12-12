"""Maintenance CLI for the first installable MakerLab Pass release."""

import argparse
import getpass
import json
import os
from pathlib import Path
import secrets
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from werkzeug.security import generate_password_hash

from makerlab_pass.config import load_config, validate_url
from makerlab_pass.database import check_database, make_engine, migrate
from makerlab_pass.models import AuditEvent, Person, UserAccount, OrganizationUnit, utc_now
from version import __version__


def init_config(args):
    validate_url(args.public_url, args.mode)
    data_dir = Path(args.data_dir).resolve()
    if not data_dir.is_dir():
        raise ValueError("Data directory must already exist")
    values = {"mode": args.mode, "public_url": args.public_url,
              "data_dir": str(data_dir), "secret_key": secrets.token_urlsafe(48),
              "smtp_enabled": False, "timezone": "Europe/Berlin"}
    body = "".join(f"{key} = {json.dumps(value)}\n" for key, value in values.items())
    descriptor = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as output:
        output.write(body)
    print("Configuration created; SMTP disabled.")


def create_admin(engine):
    if not sys.stdin.isatty():
        raise ValueError("create-admin requires an interactive terminal")
    with Session(engine) as session:
        if session.scalar(select(UserAccount.id).where(UserAccount.role == "system_admin")):
            raise ValueError("A system administrator already exists")
        first_name = input("First name: ").strip()
        last_name = input("Last name: ").strip()
        email = input("Email: ").strip().casefold()
        if (not first_name or not last_name or len(first_name) > 100 or len(last_name) > 100
                or len(email) > 254 or email.count("@") != 1 or any(c.isspace() for c in email)
                or not all(email.split("@"))):
            raise ValueError("Valid name and email required")
        password = getpass.getpass("Password (at least 12 characters): ")
        confirmation = getpass.getpass("Repeat password: ")
        if password != confirmation or len(password) < 12:
            raise ValueError("Passwords must match and contain at least 12 characters")
        unit = session.scalar(select(OrganizationUnit.id).where(OrganizationUnit.is_active.is_(True)))
        person = Person(first_name=first_name, last_name=last_name, person_group="employee", organization_unit_id=unit)
        session.add(person)
        session.flush()
        account = UserAccount(person_id=person.id, email_normalized=email,
                              password_hash=generate_password_hash(password),
                              role="system_admin", status="active", email_verified_at=utc_now())
        session.add(account)
        session.flush()
        session.add(AuditEvent(actor_account_id=account.id, target_account_id=account.id,
                               action="account.created"))
        session.commit()
    print("System administrator created. Sign in at /login from a workplace browser.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init-config")
    init.add_argument("--output", required=True)
    init.add_argument("--data-dir", required=True)
    init.add_argument("--public-url", required=True)
    init.add_argument("--mode", choices=["production", "homeoffice"], default="production")
    for name in ("migrate", "check", "create-admin", "maintenance-info", "process-logs", "prepare-reminders", "account-mail-enabled", "terminal-enabled", "terminal-bind"):
        commands.add_parser(name)
    mail = commands.add_parser("send-mail")
    mail.add_argument("--limit", type=int, default=20)
    args = parser.parse_args(argv)
    if args.command == "init-config":
        init_config(args)
        return
    config = load_config()
    if args.command == "terminal-enabled":
        return 0 if config["terminal"]["enabled"] else 1
    if args.command == "terminal-bind":
        if not config["terminal"]["enabled"]:
            raise ValueError("Terminal disabled")
        print(f"127.0.0.1:{config['terminal']['backend_port']}")
        return 0
    engine = make_engine(config)
    try:
        if args.command == "migrate":
            migrate(engine)
            print("Database migrations applied.")
        elif args.command == "check":
            revision = check_database(engine)
            print(f"Runtime ready: version {__version__}, schema {revision}, mode {config['mode']}")
        elif args.command == "create-admin":
            check_database(engine)
            create_admin(engine)
        elif args.command == "process-logs":
            from makerlab_pass.activity_log import process_logs
            check_database(engine)
            print(f"Activity log entries exported: {process_logs(engine, config)}.")
        elif args.command == "send-mail":
            from makerlab_pass.account_mail import send_mail
            from makerlab_pass.notifications import send_outbox
            from makerlab_pass.chat import prepare_chat_notifications
            check_database(engine)
            if not 1 <= args.limit <= 100:
                raise ValueError("Mail limit must be between 1 and 100")
            prepare_chat_notifications(engine, config)
            # Both queues get capacity even during a backlog in the other queue.
            if args.limit == 1:
                from makerlab_pass.certificate_models import MailOutbox
                with Session(engine) as db:
                    timestamp = int(time.time())
                    outbox_waiting = db.scalar(select(MailOutbox.id).where(or_(
                        (MailOutbox.status == "queued") & (MailOutbox.next_attempt_at <= timestamp),
                        (MailOutbox.status == "sending") & (MailOutbox.lease_until <= timestamp))))
                count = send_outbox(engine, config, 1) if outbox_waiting else send_mail(engine, config, 1)
            else:
                count = send_mail(engine, config, args.limit // 2)
                count += send_outbox(engine, config, args.limit - max(1, args.limit // 2))
            print(f"Mail accepted by transport: {count}. SMTP acceptance does not confirm delivery.")
        elif args.command == "prepare-reminders":
            from makerlab_pass.notifications import prepare_reminders
            check_database(engine)
            print(f"Expiry reminders queued: {prepare_reminders(engine, config)}.")
        elif args.command == "account-mail-enabled":
            from makerlab_pass.notifications import effective_mail
            with Session(engine) as db:
                return 0 if effective_mail(db, config, with_password=False)["transport"] != "disabled" else 1
        elif args.command == "maintenance-info":
            revision = check_database(engine)
            print(f"Version: {__version__} | Schema: {revision} | Mode: {config['mode']}")
            with Session(engine) as session:
                admins = session.scalars(select(UserAccount.id).where(UserAccount.role == "system_admin")).all()
                print("System administrator IDs:", ", ".join(map(str, admins)) or "none (use create-admin)")
    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, OSError, SQLAlchemyError):
        # Never expose credentials, paths from config, or SQL parameter values.
        print("Runtime failed: verify arguments, configuration and database.", file=sys.stderr)
        sys.exit(1)

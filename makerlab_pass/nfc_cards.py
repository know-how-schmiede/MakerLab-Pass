"""Explicit workstation enrollment. Reader credentials never grant card management."""
import base64
import hashlib
import hmac
import ipaddress
import json
import re
import secrets
from urllib.parse import urlsplit

from cryptography.fernet import Fernet, InvalidToken
from flask import abort, current_app, flash, g, jsonify, redirect, render_template, request, url_for
from sqlalchemy import delete, select

from .accounts import (bp, audit, can, digest, ensure_permission, require_permission,
                       target_account, now, limit, setting, set_setting, account_setup_complete)
from .certificate_routes import visible_accounts
from .models import AccountSession, Person, UserAccount
from .nfc_models import NfcReaderLink, NfcEnrollment
from .station_models import NfcTag, TerminalScan, TerminalSession, Station
from .station_security import uid_digest
from .training import text_value
from .i18n import gettext as _

READER_API = {'accounts.nfc_reader_pair', 'accounts.nfc_reader_poll', 'accounts.nfc_reader_capture', 'accounts.kiosk_display_scan', 'accounts.kiosk_display_status'}
READER_API.update({'accounts.enrollment_station_poll', 'accounts.enrollment_station_capture', 'accounts.enrollment_station_status'})
HTTP_TEST_KEY = 'nfc_reader_http_test'


def http_test_settings():
    value = setting(HTTP_TEST_KEY) or {}
    return {'revision': value.get('revision', 0), 'enabled': value.get('enabled') is True}


def private_http_portal():
    config = current_app.config['MAKERLAB_CONFIG']
    url = urlsplit(config['public_url'])
    try:
        address = ipaddress.IPv4Address(url.hostname)
    except ipaddress.AddressValueError:
        return False
    return config['mode'] == 'homeoffice' and url.scheme == 'http' and any(
        address in ipaddress.IPv4Network(network)
        for network in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16', '127.0.0.0/8'))


def enrollment_transport():
    config = current_app.config['MAKERLAB_CONFIG']
    url = urlsplit(config['public_url'])
    try:
        loopback = ipaddress.ip_address(url.hostname).is_loopback
    except ValueError:
        loopback = False
    return (config['mode'] == 'production' and url.scheme == 'https') or (
        private_http_portal() and (loopback or http_test_settings()['enabled']))


@bp.post('/admin/settings/nfc-reader-http-test')
@require_permission('settings.system')
def nfc_http_test_settings():
    current = http_test_settings()
    revision = request.form.get('revision', '')
    if len(request.form.getlist('revision')) != 1 or not re.fullmatch(r'[0-9]{1,12}', revision):
        abort(400)
    if int(revision) != current['revision']:
        abort(409, _('Settings changed. Reload the page and try again.'))
    values = request.form.getlist('enabled')
    if values not in ([], ['yes']):
        abort(400)
    enabled = values == ['yes']
    if enabled and not private_http_portal():
        abort(400, _('HTTP reader testing requires homeoffice mode and a private IPv4 portal address.'))
    if current['enabled'] != enabled:
        with g.db.begin_nested():
            set_setting(HTTP_TEST_KEY, {'revision': current['revision']+1, 'enabled': enabled})
            # Switching transport policy discards ephemeral credentials and pending previews.
            g.db.execute(delete(NfcReaderLink))
            from .nfc_models import KioskCredential
            g.db.execute(delete(KioskCredential))
            from .nfc_models import EnrollmentCredential
            for job in g.db.scalars(select(NfcEnrollment).where(NfcEnrollment.station_id.is_not(None),
                    NfcEnrollment.state.in_(('pending', 'captured')))):
                job.state, job.uid_ciphertext = 'cancelled', None
            g.db.execute(delete(EnrollmentCredential))
            audit('nfc.http_test_changed', changes={'enabled': enabled, 'revision': current['revision']+1})
    flash('NFC reader test settings saved. Reconnect readers after changing this setting.')
    return redirect(url_for('accounts.settings')+'#nfc-reader-test')


def cleanup():
    from .enrollment_stations import cleanup_station_jobs
    cleanup_station_jobs()
    # Never keep captured raw identifiers after completion, cancellation or expiry.
    for job in g.db.scalars(select(NfcEnrollment).where(NfcEnrollment.expires_at <= now())):
        job.uid_ciphertext = None
        if job.state in ('pending', 'captured'):
            job.state = 'expired'
    g.db.execute(delete(NfcReaderLink).where(NfcReaderLink.expires_at <= now()))


def cipher():
    key = hmac.new(current_app.config['SECRET_KEY'].encode(), b'nfc-enrollment-preview-v1', hashlib.sha256).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def cards_for(target):
    return list(g.db.scalars(select(NfcTag).where(NfcTag.person_id == target.person_id).order_by(NfcTag.id)))


def card_limit(target):
    return 3 if g.db.get(Person, target.person_id).person_group == 'employee' else 1


def snapshot(target):
    return json.dumps([g.db.get(Person, target.person_id).person_group,
                       [[card.id, card.revision, card.is_active] for card in cards_for(target)]])


def cards_ticket(target):
    payload = f'nfc-card-form-v1:{g.auth_session.session_digest}:{target.id}:{snapshot(target)}'
    return hmac.new(current_app.config['SECRET_KEY'].encode(), payload.encode(), hashlib.sha256).hexdigest()


def number(value):
    if not isinstance(value, str) or not re.fullmatch(r'[1-9][0-9]{0,9}', value):
        abort(400)
    return int(value)


def invalidate(card):
    for scan in g.db.scalars(select(TerminalScan).where(TerminalScan.tag_id == card.id)):
        scan.expires_at = 0
    for session in g.db.scalars(select(TerminalSession).where(TerminalSession.tag_id == card.id)):
        g.db.delete(session)


def replacement(target):
    cards = cards_for(target)
    active = [card for card in cards if card.is_active]
    if cards and request.form.get('confirm_existing') != 'yes':
        raise ValueError('Confirm that this account already has cards before starting another assignment.')
    if not hmac.compare_digest(request.form.get('cards_ticket', ''), cards_ticket(target)):
        abort(409, _('Card assignments changed. Reload the account and try again.'))
    mode = request.form.get('mode', 'add')
    if mode not in ('add', 'replace'):
        abort(400)
    selected = None
    if mode == 'replace':
        identifier = number(request.form.get('replace_tag_id', ''))
        selected = next((card for card in active if card.id == identifier), None)
        if selected is None:
            abort(409)
    if len(active) - bool(selected) >= card_limit(target):
        raise ValueError('The active card limit is reached. Select a card to replace or block an existing card first.')
    return selected


def assign(target, value_digest, label, old=None, transfer=False):
    """All validation precedes mutation; caller encloses change and audit in a savepoint."""
    active = [card for card in cards_for(target) if card.is_active]
    if old and (old.person_id != target.person_id or not old.is_active):
        abort(409)
    if len(active) - bool(old) >= card_limit(target):
        raise ValueError('The active card limit is reached. Select a card to replace or block an existing card first.')
    tag = g.db.scalar(select(NfcTag).where(NfcTag.uid_digest == value_digest))
    previous_owner = None
    if tag:
        if tag.person_id == target.person_id:
            raise ValueError('This card is already assigned. Use its explicit activation control.')
        owner = g.db.scalar(select(UserAccount).where(UserAccount.person_id == tag.person_id))
        if owner:
            target_account(owner.id)
        if tag.is_active or not transfer:
            raise ValueError('Block the card at its current account first, then explicitly confirm transfer.')
        previous_owner = tag.person_id
    if old:
        old.is_active = False
        old.revision += 1
        invalidate(old)
    if tag:
        tag.person_id, tag.is_active, tag.label = target.person_id, True, label
        tag.revision += 1
        invalidate(tag)
    else:
        tag = NfcTag(person_id=target.person_id, uid_digest=value_digest, label=label)
        g.db.add(tag)
    g.db.flush()
    audit('nfc.transferred' if previous_owner else 'nfc.assigned', target.id,
          changes={'tag_id': tag.id, 'replaced_tag_id': old.id if old else None,
                   'old_person_id': previous_owner})
    return tag


def linked_reader():
    cleanup()
    return g.db.scalar(select(NfcReaderLink).where(
        NfcReaderLink.account_id == g.account.id,
        NfcReaderLink.session_digest == g.auth_session.session_digest,
        NfcReaderLink.expires_at > now()))


@bp.route('/admin/accounts/<int:account_id>/cards', methods=['GET', 'POST'])
@require_permission('nfc.manage')
def account_cards(account_id):
    target = target_account(account_id)
    if request.method == 'POST':
        try:
            with g.db.begin_nested():
                action = request.form.get('action')
                if action == 'assign':
                    old = replacement(target)
                    assign(target, uid_digest(current_app.config['MAKERLAB_CONFIG'], request.form.get('uid', '')),
                           text_value('label', 100, False), old, request.form.get('transfer') == 'yes')
                elif action in ('toggle', 'label', 'block', 'activate'):
                    tag = g.db.get(NfcTag, number(request.form.get('tag_id', '')))
                    if not tag or tag.person_id != target.person_id:
                        abort(404)
                    if tag.revision != number(request.form.get('revision', '')):
                        abort(409)
                    if action == 'label':
                        tag.label = text_value('label', 100, False)
                        audit('nfc.label_changed', target.id, changes={'tag_id': tag.id})
                    else:
                        active = not tag.is_active if action == 'toggle' else action == 'activate'
                        if active and not tag.is_active and sum(card.is_active for card in cards_for(target)) >= card_limit(target):
                            raise ValueError('The active card limit is reached. Select a card to replace or block an existing card first.')
                        tag.is_active = active
                        invalidate(tag)
                        audit('nfc.activated' if active else 'nfc.blocked', target.id, changes={'tag_id': tag.id})
                    tag.revision += 1
                else:
                    abort(400)
        except ValueError as error:
            flash(str(error), 'error')
        else:
            flash('Card assignment updated. Card scans alone do not authenticate staff.')
        return redirect(url_for('accounts.nfc_cards_overview') if request.form.get('return_all') == 'yes'
                        else url_for('accounts.account_cards', account_id=target.id))
    cards = cards_for(target)
    from .enrollment_stations import station_options
    return render_template('stations/cards.html', target=target, person=g.db.get(Person, target.person_id),
        enrollment_stations=station_options(),
        cards=cards, active_cards=[card for card in cards if card.is_active], card_limit=card_limit(target),
        cards_ticket=cards_ticket(target), reader=linked_reader(), transport=enrollment_transport(),
        http_test_active=private_http_portal() and http_test_settings()['enabled'])


@bp.get('/admin/nfc-cards')
@require_permission('nfc.manage')
def nfc_cards_overview():
    status = request.args.get('status', '')
    query = request.args.get('q', '').strip()
    if status not in ('', 'active', 'blocked') or len(query) > 100:
        abort(400)
    account_id = request.args.get('account_id', '')
    page = number(request.args.get('page', '1'))
    owners = g.db.execute(select(UserAccount, Person).join(Person, Person.id == UserAccount.person_id)
        .where(UserAccount.role.in_(visible_accounts())).order_by(Person.last_name, Person.first_name)).all()
    allowed = {account.id for account, person in owners}
    if account_id and number(account_id) not in allowed:
        abort(403)
    rows = g.db.execute(select(NfcTag, UserAccount, Person).join(UserAccount, UserAccount.person_id == NfcTag.person_id)
        .join(Person, Person.id == NfcTag.person_id).where(UserAccount.id.in_(allowed))
        .order_by(Person.last_name, Person.first_name, NfcTag.id)).all()
    filtered = [row for row in rows if (not account_id or row[1].id == int(account_id))
        and (not status or row[0].is_active == (status == 'active'))
        and (not query or query.casefold() in ' '.join((str(row[0].id), row[0].label,
            row[1].email_normalized, row[2].first_name, row[2].last_name)).casefold())]
    return render_template('stations/card_list.html', rows=filtered[(page-1)*50:page*50], total=len(filtered),
        page=page, owners=owners, query=query, status=status, selected_account=account_id)


@bp.route('/admin/nfc-reader', methods=['GET', 'POST'])
@require_permission('nfc.manage')
def nfc_reader_settings():
    reader = linked_reader()
    if request.method == 'POST':
        if request.form.get('action') == 'disconnect':
            if reader:
                g.db.delete(reader)
                audit('nfc.reader_disconnected')
        elif request.form.get('action') == 'pair':
            if not enrollment_transport():
                abort(409)
            limit('nfc_pair_approve', str(g.account.id), 12)
            code = request.form.get('code', '').strip().upper()
            candidate = g.db.scalar(select(NfcReaderLink).where(NfcReaderLink.code_digest == digest(code),
                NfcReaderLink.account_id.is_(None), NfcReaderLink.expires_at > now()))
            if not candidate:
                flash('Reader code is invalid or expired.', 'error')
            else:
                if reader:
                    g.db.delete(reader)
                candidate.account_id, candidate.session_digest = g.account.id, g.auth_session.session_digest
                candidate.expires_at = min(now()+3600, g.auth_session.expires_at)
                audit('nfc.reader_paired')
                flash('Reader connected to this signed-in session.')
        else:
            abort(400)
        return redirect(url_for('accounts.nfc_reader_settings'))
    return render_template('stations/reader.html', reader=reader, transport=enrollment_transport(),
        http_test_active=private_http_portal() and http_test_settings()['enabled'])


def reader_body():
    if not enrollment_transport():
        abort(403)
    url = urlsplit(current_app.config['MAKERLAB_CONFIG']['public_url'])
    if url.scheme == 'http' and not ipaddress.ip_address(url.hostname).is_loopback:
        if request.headers.get('X-MakerLab-HTTP-Test') != '1':
            abort(403)
    if (request.headers.get('X-MakerLab-Enrollment') != '1' or request.headers.get('Origin')
            or request.headers.get('Cookie') or not request.is_json):
        abort(403)
    body = request.get_json()
    if not isinstance(body, dict):
        abort(400)
    cleanup()
    return body


def authenticate_reader():
    value = request.headers.get('Authorization', '')
    if not re.fullmatch(r'Bearer [a-zA-Z0-9_-]{43}', value):
        abort(403)
    link = g.db.scalar(select(NfcReaderLink).where(NfcReaderLink.secret_digest == digest(value[7:]),
        NfcReaderLink.expires_at > now()))
    if not link:
        abort(403)
    link.last_seen_at = now()
    if link.account_id:
        auth = g.db.scalar(select(AccountSession).where(AccountSession.session_digest == link.session_digest,
            AccountSession.account_id == link.account_id))
        account = g.db.get(UserAccount, link.account_id)
        if (not auth or not account or auth.expires_at <= now() or now()-auth.last_seen_at >= setting('idle_minutes')*60
                or account.status != 'active' or account.must_change_password or not account_setup_complete(account)):
            abort(403)
        g.account, g.auth_session = account, auth
        ensure_permission('nfc.manage')
    return link


@bp.post('/api/nfc-reader/pair')
def nfc_reader_pair():
    body = reader_body()
    limit('nfc_pair_start', request.remote_addr or 'unknown', 20)
    name = body.get('name')
    if set(body) != {'name'} or not isinstance(name, str) or not 1 <= len(name) <= 160 or any(ord(c)<32 for c in name):
        abort(400)
    token = secrets.token_urlsafe(32)
    code = secrets.token_hex(5).upper()
    g.db.add(NfcReaderLink(secret_digest=digest(token), code_digest=digest(code), name=name,
        expires_at=now()+300, last_seen_at=now()))
    return jsonify(token=token, code=code, expires_in=300)


@bp.post('/api/nfc-reader/poll')
def nfc_reader_poll():
    if reader_body():
        abort(400)
    link = authenticate_reader()
    job = g.db.scalar(select(NfcEnrollment).where(NfcEnrollment.link_id == link.id,
        NfcEnrollment.state == 'pending', NfcEnrollment.expires_at > now())) if link.account_id else None
    if job:
        target_account(job.account_id)
    return jsonify(paired=bool(link.account_id), job_id=job.id if job else None)


@bp.post('/api/nfc-reader/capture')
def nfc_reader_capture():
    body = reader_body()
    link = authenticate_reader()
    if not link.account_id or set(body) != {'job_id', 'uid'}:
        abort(403)
    job = g.db.get(NfcEnrollment, str(body.get('job_id', '')))
    if not job or job.link_id != link.id or job.expires_at <= now():
        abort(409)
    target_account(job.account_id)
    try:
        value_digest = uid_digest(current_app.config['MAKERLAB_CONFIG'], body['uid'])
    except ValueError:
        abort(400)
    if job.state == 'captured' and job.uid_digest == value_digest:
        return jsonify(accepted=True)
    if job.state != 'pending':
        abort(409)
    value = re.sub(r'[:\s-]', '', body['uid']).upper()
    job.uid_ciphertext = cipher().encrypt(value.encode()).decode()
    job.uid_digest, job.state = value_digest, 'captured'
    return jsonify(accepted=True)


@bp.post('/admin/accounts/<int:account_id>/cards/scan')
@require_permission('nfc.manage')
def nfc_scan_start(account_id):
    target = target_account(account_id)
    if request.form.get('station_id'):
        return station_scan_start(target)
    link = linked_reader()
    if not enrollment_transport() or not link or now()-link.last_seen_at > 10:
        flash('Connect a reader before starting a scan.', 'error')
        return redirect(url_for('accounts.account_cards', account_id=target.id))
    try:
        old = replacement(target)
    except ValueError as error:
        flash(str(error), 'error')
        return redirect(url_for('accounts.account_cards', account_id=target.id))
    if g.db.scalar(select(NfcEnrollment.id).where(NfcEnrollment.link_id == link.id,
            NfcEnrollment.state.in_(('pending', 'captured')), NfcEnrollment.expires_at > now())):
        abort(409, _('A scan is already open for this reader. Finish or cancel it first.'))
    job = NfcEnrollment(id=secrets.token_hex(24), link_id=link.id, account_id=target.id,
        expires_at=now()+60, snapshot=snapshot(target), replace_tag_id=old.id if old else None)
    g.db.add(job)
    audit('nfc.scan_started', target.id)
    return redirect(url_for('accounts.nfc_scan_review', account_id=target.id, job_id=job.id))


def station_scan_start(target):
    from .enrollment_stations import station_options
    station_id = number(request.form.get('station_id'))
    options = {station.id: state for station, state in station_options()}
    if options.get(station_id) != 'ready':
        abort(409, _('The enrollment station is busy or offline. Reload and select an available station.'))
    try:
        old = replacement(target)
    except ValueError as error:
        flash(str(error), 'error')
        return redirect(url_for('accounts.account_cards', account_id=target.id))
    job = NfcEnrollment(id=secrets.token_hex(24), station_id=station_id,
        session_digest=g.auth_session.session_digest, account_id=target.id,
        expires_at=min(now()+60, g.auth_session.expires_at), snapshot=snapshot(target),
        replace_tag_id=old.id if old else None)
    g.db.add(job)
    audit('nfc.scan_started', target.id, changes={'station_id': station_id})
    return redirect(url_for('accounts.nfc_scan_review', account_id=target.id, job_id=job.id))


def owned_job(account_id, job_id):
    target = target_account(account_id)
    link = linked_reader()
    job = g.db.get(NfcEnrollment, job_id)
    if job and job.station_id is not None:
        if job.account_id != target.id or job.session_digest != g.auth_session.session_digest:
            abort(404)
        return target, job
    if not link or not job or job.link_id != link.id or job.account_id != target.id:
        abort(404)
    return target, job


@bp.get('/admin/accounts/<int:account_id>/cards/scan/<job_id>/status')
@require_permission('nfc.manage')
def nfc_scan_status(account_id, job_id):
    target, job = owned_job(account_id, job_id)
    return jsonify(state=job.state, expires_at=job.expires_at)


@bp.route('/admin/accounts/<int:account_id>/cards/scan/<job_id>', methods=['GET', 'POST'])
@require_permission('nfc.manage')
def nfc_scan_review(account_id, job_id):
    target, job = owned_job(account_id, job_id)
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'cancel':
            if job.state in ('pending', 'captured'):
                job.state, job.uid_ciphertext = 'cancelled', None
                audit('nfc.scan_cancelled', target.id)
            return redirect(url_for('accounts.account_cards', account_id=target.id))
        if action != 'save':
            abort(400)
        if job.state == 'committed':
            return redirect(url_for('accounts.account_cards', account_id=target.id))
        if request.form.get('confirm_save') != 'yes':
            abort(400)
        if job.state != 'captured' or job.expires_at <= now() or job.snapshot != snapshot(target):
            abort(409, _('Scan expired or card assignments changed. Start a new scan.'))
        try:
            with g.db.begin_nested():
                old = g.db.get(NfcTag, job.replace_tag_id) if job.replace_tag_id else None
                tag = assign(target, job.uid_digest, text_value('label', 100, False), old,
                             request.form.get('transfer') == 'yes')
                job.saved_tag_id, job.state, job.uid_ciphertext = tag.id, 'committed', None
        except ValueError as error:
            flash(str(error), 'error')
        else:
            flash('Card assignment updated. Card scans alone do not authenticate staff.')
            return redirect(url_for('accounts.account_cards', account_id=target.id))
    value = None
    if job.state == 'captured' and job.expires_at > now() and job.uid_ciphertext:
        try:
            value = cipher().decrypt(job.uid_ciphertext.encode(), ttl=60).decode()
        except (InvalidToken, ValueError, UnicodeError):
            abort(409)
    return render_template('stations/card_scan.html', target=target, person=g.db.get(Person, target.person_id),
        job=job, uid=value, replaced=g.db.get(NfcTag, job.replace_tag_id) if job.replace_tag_id else None,
        enrollment_station=g.db.get(Station, job.station_id) if job.station_id else None)

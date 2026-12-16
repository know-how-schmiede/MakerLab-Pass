"""Read-only station display: card lookup without portal or visit rights."""
import hmac
import re
import secrets

from flask import abort, current_app, g, jsonify, render_template, request, redirect, url_for
from sqlalchemy import select

from .accounts import bp, audit, digest, now, require_permission, account_setup_complete, limit
from .models import UserAccount, Person, utc_now
from .nfc_models import KioskCredential, NfcEnrollment
from .nfc_cards import private_http_portal, http_test_settings, reader_body
from .station_models import Station, NfcTag
from .station_security import uid_digest
from .attendance import iso_time
from .training import today
from .training_models import Training, TrainingVersion, TrainingRecord


def display_trainings(person_id):
    """One title per available module, backed by an actually valid record."""
    versions = g.db.scalars(select(TrainingVersion).join(Training).where(
        Training.status == 'active', TrainingVersion.status == 'published')).all()
    # Prefer the German display title, then English, then another published language.
    versions.sort(key=lambda row: (row.training_id,
        {'de': 0, 'en': 1}.get(row.language_code, 2), row.language_code, -row.version_number))
    titles = {}
    for version in versions:
        titles.setdefault(version.training_id, version.title)
    day = today()
    valid = set(g.db.scalars(select(TrainingRecord.training_id).where(
        TrainingRecord.person_id == person_id, TrainingRecord.revoked_at.is_(None),
        TrainingRecord.completed_on <= day, TrainingRecord.expires_on >= day)))
    groups = {'completed': [], 'pending': []}
    for identifier, title in sorted(titles.items(), key=lambda item: (item[1].casefold(), item[0])):
        groups['completed' if identifier in valid else 'pending'].append(title)
    return groups


def enabled():
    config = current_app.config['MAKERLAB_CONFIG']
    from urllib.parse import urlsplit
    return (config['mode'] == 'production' and urlsplit(config['public_url']).scheme == 'https') or (
        private_http_portal() and http_test_settings()['enabled'])


@bp.post('/admin/settings/stations/<int:station_id>/display-key')
@require_permission('stations.manage')
def kiosk_display_key(station_id):
    station=g.db.get(Station,station_id)
    if not station:
        abort(404)
    if request.form.get('revision') != str(station.revision) or len(request.form.getlist('revision')) != 1:
        abort(409)
    action=request.form.get('action')
    credential=g.db.get(KioskCredential,station.id)
    if action=='revoke':
        if credential:
            g.db.delete(credential)
            station.revision+=1
            audit('kiosk.key_revoked',changes={'station_id':station.id})
        return redirect(url_for('accounts.station_settings'))
    if action!='issue' or not enabled() or not station.is_active or request.form.get('confirm')!='yes':
        abort(400)
    token=secrets.token_urlsafe(32)
    if not credential:
        credential=KioskCredential(station_id=station.id)
        g.db.add(credential)
    credential.secret_digest=digest(token)
    credential.created_at,credential.expires_at,credential.last_seen_at=utc_now(),now()+90*86400,0
    station.revision+=1
    audit('kiosk.key_issued',changes={'station_id':station.id})
    return render_template('stations/display_key.html',station=station,token=token,
                           expires=iso_time(credential.expires_at))


def display_station():
    if not enabled():
        abort(403)
    bearer=request.headers.get('Authorization','')
    if not re.fullmatch(r'Bearer [a-zA-Z0-9_-]{43}',bearer):
        abort(403)
    credential=g.db.scalar(select(KioskCredential).where(KioskCredential.secret_digest==digest(bearer[7:])))
    station=g.db.get(Station,credential.station_id) if credential else None
    if not credential or credential.expires_at<=now() or not station or not station.is_active:
        abort(403)
    return credential, station


@bp.post('/api/kiosk-display/status')
def kiosk_display_status():
    body=reader_body()
    credential, station=display_station()
    if body:
        abort(400)
    limit('kiosk_status',str(station.id),120)
    credential.last_seen_at=now()
    return jsonify(status='ready',station=station.name,station_id=station.id)


@bp.post('/api/kiosk-display/scan')
def kiosk_display_scan():
    body=reader_body()
    credential, station=display_station()
    if set(body)!={'uid'}:
        abort(400)
    try:
        value=uid_digest(current_app.config['MAKERLAB_CONFIG'],body['uid'])
    except ValueError:
        abort(400)
    limit('kiosk_display',str(station.id),1800)
    credential.last_seen_at=now()
    if g.db.scalar(select(NfcEnrollment.id).where(NfcEnrollment.station_id == station.id,
            NfcEnrollment.state.in_(('pending', 'captured')))):
        return jsonify(state='idle',lease_seconds=3)
    tag=g.db.scalar(select(NfcTag).where(NfcTag.uid_digest==value,NfcTag.is_active.is_(True)))
    account=g.db.scalar(select(UserAccount).where(UserAccount.person_id==tag.person_id)) if tag else None
    if not account or account.status!='active' or not account_setup_complete(account):
        return jsonify(state='idle',lease_seconds=3)
    if account.must_change_password:
        return jsonify(state='notice',code='initial_password_change_required',lease_seconds=3)
    person=g.db.get(Person,account.person_id)
    return jsonify(state='person',name=f'{person.first_name} {person.last_name}',
                   trainings=display_trainings(person.id),lease_seconds=3)

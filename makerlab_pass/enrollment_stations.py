"""Outbound station capture, separated from display and portal assignment rights."""
import re
import secrets

from flask import abort, g, jsonify, redirect, render_template, request, url_for, current_app
from sqlalchemy import select

from .accounts import (bp, audit, digest, now, require_permission, setting,
                       account_setup_complete, account_scope_permission)
from .models import AccountSession, UserAccount, utc_now
from .nfc_models import EnrollmentCredential, NfcEnrollment
from .station_models import Station
from .permissions import allowed
from .nfc_cards import reader_body, enrollment_transport, cipher
from .station_security import uid_digest
from .attendance import iso_time


def end_jobs(station_id):
    for job in g.db.scalars(select(NfcEnrollment).where(NfcEnrollment.station_id == station_id,
            NfcEnrollment.state.in_(('pending', 'captured')))):
        job.state, job.uid_ciphertext = 'cancelled', None


def usable(credential, station):
    return bool(enrollment_transport() and credential and credential.expires_at > now()
                and station and station.is_active)


def owner_valid(job):
    auth = g.db.scalar(select(AccountSession).where(AccountSession.session_digest == job.session_digest))
    actor = g.db.get(UserAccount, auth.account_id) if auth else None
    target = g.db.get(UserAccount, job.account_id)
    return bool(auth and actor and target and actor.status == 'active' and not actor.must_change_password
        and account_setup_complete(actor) and auth.expires_at > now()
        and now() - auth.last_seen_at < setting('idle_minutes') * 60
        and allowed(g.permission_policy, actor.role, 'nfc.manage')
        and allowed(g.permission_policy, actor.role, account_scope_permission(target)))


def cleanup_station_jobs():
    for job in g.db.scalars(select(NfcEnrollment).where(NfcEnrollment.station_id.is_not(None),
            NfcEnrollment.state.in_(('pending', 'captured')))):
        credential = g.db.get(EnrollmentCredential, job.station_id)
        if (job.expires_at <= now() or not usable(credential, g.db.get(Station, job.station_id))
                or not credential.reader_ready or now() - credential.last_seen_at > 10 or not owner_valid(job)):
            job.state, job.uid_ciphertext = 'expired', None


def station_options():
    cleanup_station_jobs()
    busy = set(g.db.scalars(select(NfcEnrollment.station_id).where(
        NfcEnrollment.station_id.is_not(None), NfcEnrollment.state.in_(('pending', 'captured')))))
    rows = []
    for credential in g.db.scalars(select(EnrollmentCredential)):
        station = g.db.get(Station, credential.station_id)
        if usable(credential, station):
            state = 'busy' if station.id in busy else ('ready' if credential.reader_ready
                and now() - credential.last_seen_at <= 10 else 'offline')
            rows.append((station, state))
    return sorted(rows, key=lambda row: row[0].name.casefold())


@bp.post('/admin/settings/stations/<int:station_id>/enrollment-key')
@require_permission('stations.manage')
def enrollment_station_key(station_id):
    station = g.db.get(Station, station_id)
    if not station:
        abort(404)
    if request.form.getlist('revision') != [str(station.revision)]:
        abort(409)
    credential = g.db.get(EnrollmentCredential, station.id)
    action = request.form.get('action')
    if action not in ('issue', 'revoke'):
        abort(400)
    if action == 'issue' and (not enrollment_transport() or not station.is_active
            or request.form.get('confirm') != 'yes'):
        abort(400)
    end_jobs(station.id)
    station.revision += 1
    audit('nfc.station_key_' + ('issued' if action == 'issue' else 'revoked'), changes={'station_id': station.id})
    if action == 'revoke':
        if credential:
            g.db.delete(credential)
        return redirect(url_for('accounts.station_settings'))
    token = secrets.token_urlsafe(32)
    if not credential:
        credential = EnrollmentCredential(station_id=station.id)
        g.db.add(credential)
    credential.secret_digest = digest(token)
    credential.created_at, credential.expires_at = utc_now(), now() + 90 * 86400
    credential.last_seen_at, credential.reader_ready = 0, False
    return render_template('stations/enrollment_key.html', station=station, token=token,
                           expires=iso_time(credential.expires_at))


def authenticate_station():
    bearer = request.headers.get('Authorization', '')
    if not re.fullmatch(r'Bearer [a-zA-Z0-9_-]{43}', bearer):
        abort(403)
    credential = g.db.scalar(select(EnrollmentCredential).where(
        EnrollmentCredential.secret_digest == digest(bearer[7:])))
    station = g.db.get(Station, credential.station_id) if credential else None
    if not usable(credential, station):
        abort(403)
    return credential, station


@bp.post('/api/enrollment-station/status')
def enrollment_station_status():
    if reader_body():
        abort(400)
    credential, station = authenticate_station()
    return jsonify(station_id=station.id, station=station.name, status='ready')


@bp.post('/api/enrollment-station/poll')
def enrollment_station_poll():
    body = reader_body()
    credential, station = authenticate_station()
    if set(body) != {'reader_ready'} or type(body['reader_ready']) is not bool:
        abort(400)
    credential.last_seen_at, credential.reader_ready = now(), body['reader_ready']
    if not credential.reader_ready:
        end_jobs(station.id)
    job = g.db.scalar(select(NfcEnrollment).where(NfcEnrollment.station_id == station.id,
        NfcEnrollment.state.in_(('pending', 'captured'))))
    return jsonify(station_id=station.id, station=station.name, job_id=job.id if job else None,
                   state=job.state if job else 'idle', expires_in=max(0, job.expires_at-now()) if job else 0)


@bp.post('/api/enrollment-station/capture')
def enrollment_station_capture():
    body = reader_body()
    credential, station = authenticate_station()
    if set(body) != {'job_id', 'uid'} or not isinstance(body['job_id'], str):
        abort(400)
    job = g.db.get(NfcEnrollment, body['job_id'])
    if not job or job.station_id != station.id or job.state not in ('pending', 'captured') or not owner_valid(job):
        abort(409)
    try:
        value_digest = uid_digest(current_app.config['MAKERLAB_CONFIG'], body['uid'])
    except ValueError:
        abort(400)
    if job.state == 'captured':
        if job.uid_digest != value_digest:
            abort(409)
        return jsonify(accepted=True)
    value = re.sub(r'[:\s-]', '', body['uid']).upper()
    job.uid_ciphertext = cipher().encrypt(value.encode()).decode()
    job.uid_digest, job.state = value_digest, 'captured'
    return jsonify(accepted=True)

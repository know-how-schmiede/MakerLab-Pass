"""Version-bound group instruction; booking never implies attendance or completion."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from zoneinfo import ZoneInfo

from flask import abort, flash, g, redirect, render_template, request, url_for
from sqlalchemy import case, select

from .accounts import (bp, can, require_permission, ensure_permission, account_scope_permission,
                       account_setup_complete)
from .models import Person, UserAccount, utc_now
from .certificate_models import Certificate
from .training_models import (InstructionAppointment, InstructionBooking, Training, TrainingVersion,
                              TrainingAttempt, TrainingPractice, TrainingRecord)
from .training import get, number, event, today
from .personal_instruction import (checklist_for, latest_practice, subject_available,
    subject_reference, own_instruction_test, protocol_url)
from .checklists import parse_checklist, checklist_ids

BERLIN = ZoneInfo('Europe/Berlin')


@bp.app_template_filter('appointment_local_date')
def local_date(value):
    return datetime.fromisoformat(value).astimezone(BERLIN).strftime('%Y-%m-%d')


@bp.app_template_filter('appointment_local_time')
def local_time(value):
    return datetime.fromisoformat(value).astimezone(BERLIN).strftime('%H:%M')


def now():
    return datetime.now(timezone.utc)


def start(appointment):
    return datetime.fromisoformat(appointment.starts_at)


def roster(appointment):
    return g.db.scalars(select(InstructionBooking).where(
        InstructionBooking.appointment_id == appointment.id).order_by(InstructionBooking.id)).all()


def target_for(booking):
    return g.db.scalar(select(UserAccount).where(UserAccount.person_id == booking.person_id))


def visible(booking):
    target = target_for(booking)
    return bool(can('appointments.view') and target and can(account_scope_permission(target)))


def subject_for(booking):
    return get(Certificate, booking.certificate_id) if booking.certificate_id else get(TrainingAttempt, booking.attempt_id)


def open_course(course):
    return (course.status == 'published' and course.requires_practice and course.practice_workflow
            and get(Training, course.training_id).status == 'active' and checklist_for(course.id))


def eligible(subject, course):
    if not subject or subject.practice_confirmed_at or not subject_available(subject, course):
        return False
    protocol = latest_practice(subject.id, isinstance(subject, Certificate))
    return not protocol or not protocol.staff_confirmed_at


def own_subject(course):
    if not open_course(course):
        return None
    attempts = g.db.scalars(select(TrainingAttempt).where(
        TrainingAttempt.person_id == g.account.person_id,
        TrainingAttempt.training_version_id == course.id).order_by(TrainingAttempt.id.desc())).all()
    certificates = g.db.scalars(select(Certificate).where(
        Certificate.person_id == g.account.person_id,
        Certificate.training_version_id == course.id).order_by(Certificate.id.desc())).all()
    return next((subject for subject in [*attempts, *certificates] if eligible(subject, course)), None)


def participant_label(booking):
    target = target_for(booking)
    person = get(Person, booking.person_id)
    return target.email_normalized if g.account.role == 'hiwi' else f'{person.first_name} {person.last_name}'


def booking_row(booking):
    protocol = g.db.get(TrainingPractice, booking.protocol_id) if booking.protocol_id else None
    target, subject = target_for(booking), subject_for(booking)
    course = get(TrainingVersion, subject.training_version_id)
    return dict(booking=booking, label=participant_label(booking), protocol=protocol,
                selected=booking.attendance == 'present',
                ready=bool(target and target.status == 'active' and account_setup_complete(target)
                           and not target.must_change_password and eligible(subject, course)),
                self_test=own_instruction_test(booking.person_id))


def card(appointment, *, include_participants=True):
    course = get(TrainingVersion, appointment.training_version_id)
    bookings = roster(appointment)
    own = next((booking for booking in bookings if booking.person_id == g.account.person_id), None)
    local = start(appointment).astimezone(BERLIN)
    return dict(appointment=appointment, course=course, count=len(bookings), own=own,
        full=appointment.max_participants is not None and len(bookings) >= appointment.max_participants,
        free_places=max(0, appointment.max_participants - len(bookings)) if appointment.max_participants is not None else None,
        date=local.strftime('%d.%m.%Y'), time=local.strftime('%H:%M'),
        end=(start(appointment) + timedelta(minutes=appointment.duration_minutes)).astimezone(BERLIN).strftime('%d.%m.%Y %H:%M'),
        creator=appointment.creator_name if g.account.role != 'hiwi' or appointment.creator_account_id == g.account.id else '',
        participants=[booking_row(booking) for booking in bookings if visible(booking)] if include_participants else [],
        bookable=appointment.status == 'scheduled' and start(appointment) > now(),
        eligible=bool(own_subject(course)) if not own else False)


def dashboard_appointments(*, include_confirmed=True):
    if not (g.account and g.account.status == 'active' and account_setup_complete(g.account)
            and not g.account.must_change_password):
        return []
    # Include own past/cancelled bookings so changes and no-shows remain visible.
    own_ids = select(InstructionBooking.appointment_id).where(InstructionBooking.person_id == g.account.person_id)
    appointments = g.db.scalars(select(InstructionAppointment).where(
        (InstructionAppointment.status == 'scheduled') | InstructionAppointment.id.in_(own_ids)
        ).order_by(InstructionAppointment.starts_at)).all()
    management = can('appointments.manage') or can('appointments.view')
    rows = [card(appointment) for appointment in appointments if management
            or start(appointment) + timedelta(minutes=appointment.duration_minutes) > now()
            or g.db.scalar(select(InstructionBooking.id).where(InstructionBooking.appointment_id == appointment.id,
                InstructionBooking.person_id == g.account.person_id))]
    if include_confirmed:
        return rows
    # Personal notices stop at completion. Keep full appointment history on the
    # separate list, and never mistake the staff step for participant confirmation.
    valid_modules = set(g.db.scalars(select(TrainingRecord.training_id).where(
        TrainingRecord.person_id == g.account.person_id, TrainingRecord.revoked_at.is_(None),
        TrainingRecord.expires_on >= today())))
    return [row for row in rows if (not subject_for(row['own']).practice_confirmed_at
            if row['own'] else row['course'].training_id not in valid_modules)]


@bp.get('/instruction-appointments')
@require_permission('training.own')
def instruction_appointments():
    management = can('appointments.manage') or can('appointments.view')
    page = appointment_page_number()
    if management:
        rows, more = appointment_page(page)
    else:
        rows, more = dashboard_appointments(), False
    return render_template('training/appointments.html', appointments=rows, page=page, more=more,
                           management=management)


def appointment_page_number():
    try:
        return number('page', 1, 999999999, request.args) if 'page' in request.args else 1
    except ValueError:
        abort(400)


def appointment_page(page, *, include_participants=True):
    scheduled = InstructionAppointment.status == 'scheduled'
    statement = select(InstructionAppointment).order_by(case((scheduled, 0), else_=1),
        case((scheduled, InstructionAppointment.starts_at)), InstructionAppointment.starts_at.desc(),
        InstructionAppointment.id)
    appointments = g.db.scalars(statement.offset((page - 1) * 30).limit(31)).all()
    return ([card(appointment, include_participants=include_participants) for appointment in appointments[:30]],
            len(appointments) > 30)


@bp.get('/appointments')
@require_permission('training.own')
def personal_appointments():
    page = appointment_page_number()
    rows, more = appointment_page(page, include_participants=False)
    return render_template('training/appointment_table.html', appointments=rows, page=page, more=more,
                           personal_scope=True)


def revision(appointment):
    try:
        value = number('revision', 1, 999999999)
    except ValueError:
        abort(400)
    if request.form.getlist('revision') != [str(value)]:
        abort(400)
    if appointment.edit_revision != value:
        abort(409, 'The appointment changed. Reload before saving or booking.')


def appointment_values():
    try:
        naive = datetime.strptime(request.form.get('date', '') + ' ' + request.form.get('time', ''), '%Y-%m-%d %H:%M')
        local = naive.replace(tzinfo=BERLIN)
        # Reject clock-change gaps and ambiguous times instead of guessing an offset.
        if (local.astimezone(timezone.utc).astimezone(BERLIN).replace(tzinfo=None) != naive
                or local.utcoffset() != naive.replace(tzinfo=BERLIN, fold=1).utcoffset()):
            raise ValueError()
        if local.astimezone(timezone.utc) <= now():
            raise ValueError()
    except ValueError:
        raise ValueError('Choose a future date and an unambiguous Berlin start time.') from None
    location = request.form.get('location', '').strip()
    if not location or len(location) > 300:
        raise ValueError('Enter a location with 1–300 characters.')
    if len(request.form.getlist('max_participants')) != 1:
        raise ValueError('Enter a maximum participant count from 1 to 9999.')
    try:
        capacity = number('max_participants', 1, 9999)
    except ValueError:
        raise ValueError('Enter a maximum participant count from 1 to 9999.') from None
    return dict(starts_at=local.astimezone(timezone.utc).isoformat(),
                duration_minutes=number('duration_minutes', 1, 1440), location=location,
                max_participants=capacity)


@bp.route('/instruction-appointments/new', methods=['GET', 'POST'])
@require_permission('appointments.manage')
def instruction_appointment_new():
    courses = [course for course in g.db.scalars(select(TrainingVersion).order_by(TrainingVersion.title,
               TrainingVersion.language_code, TrainingVersion.version_number)) if open_course(course)]
    if request.method == 'POST':
        try:
            course_id = number('course_id', 1, 999999999)
            course = next((course for course in courses if course.id == course_id), None)
            if not course:
                abort(409)
            values = appointment_values()
        except ValueError as error:
            flash(str(error), 'error')
            return render_template('training/appointment_form.html', courses=courses, appointment=None), 400
        person = get(Person, g.account.person_id)
        checklist = checklist_for(course.id)
        appointment = InstructionAppointment(**values, training_version_id=course.id,
            creator_account_id=g.account.id, creator_name=f'{person.first_name} {person.last_name}',
            checklist_source=checklist.source, checklist_sha256=checklist.sha256)
        g.db.add(appointment)
        g.db.flush()
        event('appointment.created', course, appointment_id=appointment.id, max_participants=appointment.max_participants)
        flash('Appointment created.')
        return redirect(url_for('accounts.instruction_appointment_detail', appointment_id=appointment.id))
    return render_template('training/appointment_form.html', courses=courses, appointment=None)


@bp.route('/instruction-appointments/<int:appointment_id>/edit', methods=['GET', 'POST'])
@require_permission('appointments.manage')
def instruction_appointment_edit(appointment_id):
    appointment = get(InstructionAppointment, appointment_id)
    if appointment.status != 'scheduled' or start(appointment) <= now():
        abort(409)
    if request.method == 'POST':
        revision(appointment)
        try:
            values = appointment_values()
            if values['max_participants'] < len(roster(appointment)):
                raise ValueError('The maximum participant count cannot be lower than the number of existing bookings.')
        except ValueError as error:
            flash(str(error), 'error')
            return render_template('training/appointment_form.html', appointment=appointment, row=card(appointment)), 400
        for key, value in values.items():
            setattr(appointment, key, value)
        appointment.edit_revision += 1
        event('appointment.updated', appointment_id=appointment.id, max_participants=appointment.max_participants)
        flash('Appointment updated. Existing bookings are retained.')
        return redirect(url_for('accounts.instruction_appointment_detail', appointment_id=appointment.id))
    return render_template('training/appointment_form.html', appointment=appointment, row=card(appointment))


@bp.post('/instruction-appointments/<int:appointment_id>/cancel')
@require_permission('appointments.manage')
def instruction_appointment_cancel(appointment_id):
    appointment = get(InstructionAppointment, appointment_id)
    revision(appointment)
    if appointment.status != 'scheduled' or request.form.getlist('confirmed') != ['yes']:
        abort(409)
    appointment.status = 'cancelled'
    appointment.edit_revision += 1
    event('appointment.cancelled', appointment_id=appointment.id)
    flash('Appointment cancelled. No instruction has been confirmed.')
    return redirect(url_for('accounts.instruction_appointment_detail', appointment_id=appointment.id))


@bp.post('/instruction-appointments/<int:appointment_id>/book')
@require_permission('training.own')
def instruction_appointment_book(appointment_id):
    appointment = get(InstructionAppointment, appointment_id)
    revision(appointment)
    if appointment.status != 'scheduled' or start(appointment) <= now():
        abort(409)
    course = get(TrainingVersion, appointment.training_version_id)
    bookings = roster(appointment)
    own = next((booking for booking in bookings if booking.person_id == g.account.person_id), None)
    action = request.form.get('action')
    if action == 'unbook':
        if not own:
            abort(409)
        g.db.delete(own)
    elif action == 'book':
        subject = own_subject(course)
        if own or not subject:
            abort(409)
        if appointment.max_participants is not None and len(bookings) >= appointment.max_participants:
            flash('This appointment is fully booked.', 'error')
            return show_detail(appointment, status=409)
        other_bookings = g.db.scalars(select(InstructionBooking).join(InstructionAppointment).where(
            InstructionBooking.person_id == g.account.person_id,
            InstructionAppointment.status == 'scheduled')).all()
        for booking in other_bookings:
            other = get(InstructionAppointment, booking.appointment_id)
            if start(other) + timedelta(minutes=other.duration_minutes) <= now():
                continue
            other_course = get(TrainingVersion, other.training_version_id)
            if other_course.training_id == course.training_id:
                abort(409, 'You already have an open booking for this module.')
            if start(other) < start(appointment) + timedelta(minutes=appointment.duration_minutes) and start(appointment) < start(other) + timedelta(minutes=other.duration_minutes):
                abort(409, 'This appointment overlaps another booking.')
        g.db.add(InstructionBooking(appointment_id=appointment.id, person_id=g.account.person_id,
                                   **subject_reference(subject)))
    else:
        abort(400)
    appointment.edit_revision += 1
    event('appointment.booked' if action == 'book' else 'appointment.unbooked', course,
          appointment_id=appointment.id)
    flash('Booking saved.' if action == 'book' else 'Booking cancelled.')
    return redirect(url_for('accounts.instruction_appointment_detail', appointment_id=appointment.id,
                            scope='own' if request.args.get('scope') == 'own' else None))


def roster_snapshot(bookings):
    values = []
    for booking in bookings:
        protocol = latest_practice(booking.certificate_id or booking.attempt_id, bool(booking.certificate_id))
        values.append((booking.id, protocol.id if protocol else 0, protocol.edit_revision if protocol else 0))
    return hashlib.sha256(json.dumps(values).encode()).hexdigest()


def conduct_allowed(appointment, bookings):
    return bool(can('training.confirm_practice') and can('appointments.view')
                and appointment.status == 'scheduled' and start(appointment) <= now()
                and all(visible(booking) and (booking.person_id != g.account.person_id
                        or own_instruction_test(booking.person_id)) for booking in bookings))


@bp.get('/instruction-appointments/<int:appointment_id>')
@require_permission('training.own')
def instruction_appointment_detail(appointment_id):
    return show_detail(get(InstructionAppointment, appointment_id))


def show_detail(appointment, submitted=None, status=200):
    row = card(appointment)
    bookings = roster(appointment)
    own = row['own']
    own_protocol_url = protocol_url(subject_for(own)) if own and own.protocol_id else None
    view = dict(categories=parse_checklist(appointment.checklist_source),
                checked=json.loads(appointment.checked_json), notes=appointment.notes)
    if submitted:
        view.update(checked=submitted['checked'], notes=submitted['notes'])
        for participant in row['participants']:
            participant['selected'] = str(participant['booking'].id) in submitted['present']
    return render_template('training/appointment_detail.html', row=row,
        personal_scope=request.args.get('scope') == 'own',
        can_conduct=conduct_allowed(appointment, bookings), snapshot=roster_snapshot(bookings),
        can_view_group=g.account.role != 'hiwi' and all(visible(booking) for booking in bookings),
        own_protocol_url=own_protocol_url, view=view), status


@bp.post('/instruction-appointments/<int:appointment_id>/conduct')
@require_permission('training.confirm_practice')
def instruction_appointment_conduct(appointment_id):
    ensure_permission('appointments.view')
    appointment = get(InstructionAppointment, appointment_id)
    revision(appointment)
    bookings = roster(appointment)
    if not conduct_allowed(appointment, bookings):
        abort(409)
    if request.form.getlist('roster_snapshot') != [roster_snapshot(bookings)]:
        abort(409, 'A participant protocol changed. Reload before confirming the group.')
    selected = request.form.getlist('present')
    checked = request.form.getlist('checked')
    expected = checklist_ids(parse_checklist(appointment.checklist_source))
    action = request.form.get('action')
    notes = request.form.get('notes', '').strip()
    if (action not in {'save', 'confirm'} or len(notes) > 4000 or len(selected) != len(set(selected))
            or not set(selected) <= {str(booking.id) for booking in bookings}
            or len(checked) != len(set(checked)) or not set(checked) <= expected):
        abort(400)
    if action == 'confirm' and (not selected or set(checked) != expected or request.form.getlist('confirmed') != ['yes']):
        flash('Select the people present, check every checkpoint and explicitly confirm the group.', 'error')
        return show_detail(appointment, dict(checked=checked, notes=notes, present=selected), 400)
    course = get(TrainingVersion, appointment.training_version_id)
    protocols = []
    # Validate the entire batch before changing any attendance, draft or protocol.
    for booking in bookings:
        if str(booking.id) not in selected:
            continue
        subject, target = subject_for(booking), target_for(booking)
        protocol = latest_practice(subject.id, isinstance(subject, Certificate))
        if (subject.training_version_id != course.id or not open_course(course) or not eligible(subject, course)
                or not target or target.status != 'active' or not account_setup_complete(target) or target.must_change_password
                or (protocol and protocol.checklist_sha256 != appointment.checklist_sha256)):
            abort(409, 'A selected participant is no longer ready for this instruction. Reload and review attendance.')
        protocols.append((booking, subject, protocol, target))
    appointment.checked_json, appointment.notes = json.dumps(sorted(checked)), notes
    appointment.edit_revision += 1
    for booking in bookings:
        booking.attendance = 'present' if str(booking.id) in selected else 'absent'
    if action == 'confirm':
        timestamp = utc_now()
        for booking, subject, protocol, target in protocols:
            if not protocol:
                protocol = TrainingPractice(**subject_reference(subject), checklist_source=appointment.checklist_source,
                                            checklist_sha256=appointment.checklist_sha256)
                g.db.add(protocol)
            else:
                protocol.edit_revision += 1
            protocol.checked_json, protocol.notes = appointment.checked_json, notes
            protocol.updated_at, protocol.staff_confirmed_at = timestamp, timestamp
            protocol.updated_by_account_id = protocol.staff_confirmed_by_account_id = g.account.id
            g.db.flush()
            booking.protocol_id = protocol.id
            event('training.practice_documented', course, target=target.id,
                  **subject_reference(subject), protocol_id=protocol.id, appointment_id=appointment.id,
                  **({'self_instruction_test': True} if own_instruction_test(booking.person_id) else {}))
        appointment.status, appointment.completed_at = 'completed', timestamp
        appointment.conducted_by_account_id = g.account.id
    event('appointment.conducted' if action == 'confirm' else 'appointment.draft_saved', course,
          appointment_id=appointment.id)
    flash('Group instruction documented. Only those present can now confirm participation.' if action == 'confirm' else 'Group draft saved.')
    return redirect(url_for('accounts.instruction_appointment_detail', appointment_id=appointment.id))

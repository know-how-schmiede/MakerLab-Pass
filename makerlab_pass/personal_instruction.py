"""Versioned personal instruction protocols within the normal portal transaction."""
import hashlib
import io
import json
import unicodedata

from flask import abort, flash, g, redirect, render_template, request, send_file, url_for
from sqlalchemy import select
from werkzeug.utils import secure_filename

from .accounts import (bp, can, require, require_permission, target_account, account_scope_permission,
                       account_setup_complete)
from .checklists import MAX_BYTES, parse_checklist, checklist_ids
from .models import Person, UserAccount, utc_now
from .certificate_models import Certificate
from .training_models import (Training, TrainingVersion, TrainingAttempt, TrainingChecklist,
                              TrainingPractice, TrainingAssignment, TrainingRecord)
from .training import (get, number, event, editable, check_revision, available, online_ready,
                       complete, own_attempt, show_training_editor)


def checklist_for(version_id):
    return g.db.scalar(select(TrainingChecklist).where(TrainingChecklist.training_version_id == version_id))


def latest_practice(attempt_id, certificate=False):
    column = TrainingPractice.certificate_id if certificate else TrainingPractice.attempt_id
    return g.db.scalar(select(TrainingPractice).where(column == attempt_id)
                       .order_by(TrainingPractice.round_number.desc()).limit(1))


def practice_view(attempt, version):
    protocol = latest_practice(attempt.id, isinstance(attempt, Certificate))
    checklist = checklist_for(version.id)
    source = protocol.checklist_source if protocol else checklist.source if checklist else None
    instructor = None
    if protocol and protocol.staff_confirmed_by_account_id:
        instructor = g.db.scalar(select(Person).join(UserAccount, UserAccount.person_id == Person.id)
            .where(UserAccount.id == protocol.staff_confirmed_by_account_id))
    return dict(protocol=protocol, instructor=instructor, categories=parse_checklist(source) if source else [],
                checked=json.loads(protocol.checked_json) if protocol else [],
                notes=protocol.notes if protocol else '')


def subject_reference(subject):
    return {'certificate_id' if isinstance(subject, Certificate) else 'attempt_id': subject.id}


def subject_available(subject, version):
    if isinstance(subject, Certificate):
        return (not subject.deleted_at and subject.review_status == 'accepted'
                and subject.requires_practice and not subject.practice_confirmed_at
                and version.status == 'published' and get(Training, version.training_id).status == 'active')
    return available(subject, version) and online_ready(subject, version)


def protocol_url(subject, staff=False):
    if isinstance(subject, Certificate):
        return url_for('accounts.certificate_personal_instruction' if staff else 'accounts.certificate_personal', certificate_id=subject.id)
    return url_for('accounts.training_personal_instruction' if staff else 'accounts.training_attempt', attempt_id=subject.id)


@bp.app_context_processor
def practice_context():
    return dict(practice_view=practice_view, checklist_for=checklist_for,
                parse_checklist=parse_checklist)


@bp.post('/admin/training/versions/<int:version_id>/checklist')
@require_permission('training.manage')
def training_checklist_upload(version_id):
    version = get(TrainingVersion, version_id)
    editable(version)
    check_revision(version)
    if g.db.scalar(select(TrainingAttempt.id).where(TrainingAttempt.training_version_id == version.id)):
        abort(409)
    try:
        upload = request.files.get('file')
        if not upload or not upload.filename.lower().endswith('.md'):
            raise ValueError('Choose a UTF-8 Markdown file with the .md extension.')
        data = upload.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError('Choose a non-empty UTF-8 Markdown checklist up to 64 KiB.')
        try:
            source = data.decode('utf-8-sig').replace('\r\n', '\n')
        except UnicodeDecodeError:
            raise ValueError('The checklist must be encoded as UTF-8.') from None
        parse_checklist(source)
        filename = secure_filename(upload.filename)[:180] or 'checklist.md'
    except ValueError as error:
        flash(str(error), 'error')
        return show_training_editor(version, 400)
    checklist = checklist_for(version.id)
    if not checklist:
        checklist = TrainingChecklist(training_version_id=version.id)
        g.db.add(checklist)
    checklist.filename, checklist.source = filename, source
    checklist.sha256 = hashlib.sha256(source.encode()).hexdigest()
    checklist.uploaded_at, checklist.uploaded_by_account_id = utc_now(), g.account.id
    version.practice_workflow = True
    if version.requires_practice:
        version.requires_staff_confirmation = False
    version.edit_revision += 1
    event('training.checklist_uploaded', version, sha256=checklist.sha256)
    flash('Checklist uploaded. Review the generated form before publishing.')
    return redirect(url_for('accounts.training_editor', version_id=version.id) + '#personal-checklist')


@bp.get('/admin/training/versions/<int:version_id>/checklist')
@require_permission('training.manage')
def training_checklist_download(version_id):
    checklist = checklist_for(get(TrainingVersion, version_id).id)
    if not checklist:
        abort(404)
    return send_file(io.BytesIO(checklist.source.encode()), mimetype='text/markdown',
                     as_attachment=True, download_name=checklist.filename)


def own_instruction_test(person_id):
    """The protected matrix permission cannot be delegated to other roles."""
    return bool(g.account and person_id == g.account.person_id
                and can('training.self_practice_test') and can('training.confirm_practice'))


def staff_target(attempt, version):
    target = g.db.scalar(select(UserAccount).where(UserAccount.person_id == attempt.person_id))
    if not target:
        abort(404)
    target = target_account(target.id)
    if target.person_id == g.account.person_id and not own_instruction_test(target.person_id):
        abort(403)
    if not version.practice_workflow or not (attempt.requires_practice if isinstance(attempt, Certificate) else version.requires_practice):
        abort(409)
    return target


@bp.route('/admin/training/attempts/<int:attempt_id>/personal', methods=['GET', 'POST'])
@require_permission('training.confirm_practice')
def training_personal_instruction(attempt_id):
    attempt = get(TrainingAttempt, attempt_id)
    version = get(TrainingVersion, attempt.training_version_id)
    return staff_protocol(attempt, version)


@bp.route('/admin/certificates/<int:certificate_id>/personal', methods=['GET', 'POST'])
@require_permission('training.confirm_practice')
def certificate_personal_instruction(certificate_id):
    certificate = get(Certificate, certificate_id)
    return staff_protocol(certificate, get(TrainingVersion, certificate.training_version_id))


def staff_protocol(attempt, version):
    target = staff_target(attempt, version)
    self_test = own_instruction_test(target.person_id)
    test_changes = {'self_instruction_test': True} if self_test else {}
    view = practice_view(attempt, version)
    protocol = view['protocol']
    writable = (subject_available(attempt, version) and target.status == 'active'
                and account_setup_complete(target) and not target.must_change_password)
    def show(status=200):
        return render_template('training/personal.html', attempt=attempt, course=version,
            target=target, person=get(Person, target.person_id), view=view,
            writable=writable, self_instruction_test=self_test,
            self_participant_url=protocol_url(attempt) + '#personal-instruction' if self_test else None), status
    if request.method == 'POST':
        if not writable or not view['categories']:
            abort(409)
        try:
            revision = number('protocol_revision', 0, 999999999)
            protocol_id = number('protocol_id', 0, 999999999)
            if (len(request.form.getlist('protocol_revision')) != 1
                    or len(request.form.getlist('protocol_id')) != 1):
                abort(400)
            if revision != (protocol.edit_revision if protocol else 0) or protocol_id != (protocol.id if protocol else 0):
                abort(409, 'The protocol changed. Reload before saving or confirming.')
            action = request.form.get('action')
            if action == 'correct':
                if not protocol or not protocol.staff_confirmed_at or protocol.participant_confirmed_at:
                    abort(409)
                reason = request.form.get('reason', '').strip()
                if not reason or len(reason) > 1000:
                    raise ValueError('Enter a correction reason (1–1000 characters).')
                replacement = TrainingPractice(**subject_reference(attempt), round_number=protocol.round_number + 1,
                    checklist_source=protocol.checklist_source, checklist_sha256=protocol.checklist_sha256,
                    checked_json=protocol.checked_json, notes=protocol.notes, correction_reason=reason,
                    updated_by_account_id=g.account.id)
                g.db.add(replacement)
                g.db.flush()
                event('training.practice_correction_started', version, target=target.id,
                      **subject_reference(attempt), protocol_id=replacement.id, previous_protocol_id=protocol.id, **test_changes)
            elif action in {'save', 'confirm'}:
                if protocol and protocol.staff_confirmed_at:
                    abort(409)
                selected = request.form.getlist('checked')
                expected = checklist_ids(view['categories'])
                notes = request.form.get('notes', '').strip()
                if len(notes) > 4000:
                    raise ValueError('Notes must contain at most 4000 characters.')
                if len(selected) != len(set(selected)) or not set(selected) <= expected:
                    abort(400)
                # Preserve valid input when reporting an incomplete final confirmation.
                view.update(checked=selected, notes=notes)
                if action == 'confirm' and (set(selected) != expected or request.form.getlist('confirmed') != ['yes']):
                    raise ValueError('Check every checkpoint and explicitly confirm the personal instruction.')
                if not protocol:
                    checklist = checklist_for(version.id)
                    protocol = TrainingPractice(**subject_reference(attempt), checklist_source=checklist.source,
                                                checklist_sha256=checklist.sha256)
                    g.db.add(protocol)
                protocol.checked_json, protocol.notes = json.dumps(sorted(selected)), notes
                protocol.updated_at, protocol.updated_by_account_id = utc_now(), g.account.id
                if protocol.id:
                    protocol.edit_revision += 1
                if action == 'confirm':
                    protocol.staff_confirmed_at, protocol.staff_confirmed_by_account_id = utc_now(), g.account.id
                g.db.flush()
                event('training.practice_documented' if action == 'confirm' else 'training.practice_draft_saved',
                      version, target=target.id, **subject_reference(attempt), protocol_id=protocol.id, **test_changes)
            else:
                abort(400)
        except ValueError as error:
            flash(str(error), 'error')
            return show(400)
        flash('Personal instruction saved.')
        return redirect(protocol_url(attempt, staff=True))
    return show()


@bp.post('/training/attempts/<int:attempt_id>/personal/confirm')
@require_permission('training.own')
def training_personal_confirm(attempt_id):
    attempt, version = own_attempt(attempt_id)
    return confirm_subject(attempt, version)


@bp.route('/certificates/<int:certificate_id>/personal', methods=['GET', 'POST'])
@require_permission('certificates.own')
def certificate_personal(certificate_id):
    certificate = get(Certificate, certificate_id)
    if certificate.person_id != g.account.person_id:
        abort(403)
    version = get(TrainingVersion, certificate.training_version_id)
    if not version.practice_workflow or not certificate.requires_practice or certificate.deleted_at:
        abort(409)
    if request.method == 'POST':
        return confirm_subject(certificate, version)
    person = get(Person, certificate.person_id)
    return render_template('training/personal_certificate.html', attempt=certificate, course=version,
        certificate_protocol=True, writable=subject_available(certificate, version),
        full_name=f'{person.first_name} {person.last_name}')


def confirm_subject(attempt, version):
    is_certificate = isinstance(attempt, Certificate)
    protocol = latest_practice(attempt.id, is_certificate)
    if not version.practice_workflow or not (attempt.requires_practice if is_certificate else version.requires_practice) or not protocol:
        abort(409)
    try:
        protocol_id = number('protocol_id', 1, 999999999)
        revision = number('protocol_revision', 1, 999999999)
    except ValueError:
        abort(400)
    if (request.form.getlist('confirmed') != ['yes'] or len(request.form.getlist('participant_name')) != 1
            or len(request.form.getlist('protocol_id')) != 1 or len(request.form.getlist('protocol_revision')) != 1):
        abort(400)
    if protocol.id != protocol_id or protocol.edit_revision != revision:
        abort(409, 'The protocol changed. Reload before saving or confirming.')
    if not subject_available(attempt, version) or not protocol.staff_confirmed_at:
        abort(409)
    if protocol.participant_confirmed_at or attempt.practice_confirmed_at:
        abort(409)
    person = get(Person, attempt.person_id)
    normalize = lambda value: ' '.join(unicodedata.normalize('NFKC', value).split())
    entered = request.form.get('participant_name', '')
    if len(entered) > 201 or normalize(entered).casefold() != normalize(f'{person.first_name} {person.last_name}').casefold():
        flash('Enter your full name as shown in your profile to confirm personal instruction.', 'error')
        return redirect(protocol_url(attempt) + '#personal-instruction')
    if set(json.loads(protocol.checked_json)) != checklist_ids(parse_checklist(protocol.checklist_source)):
        abort(409)
    protocol.participant_confirmed_at, protocol.participant_confirmed_name = utc_now(), normalize(entered)
    protocol.edit_revision += 1
    attempt.practice_confirmed_at = protocol.participant_confirmed_at
    attempt.practice_confirmed_by_account_id = protocol.staff_confirmed_by_account_id
    test_changes = {'self_instruction_test': True} if protocol.staff_confirmed_by_account_id == g.account.id else {}
    event('training.practice_participant_confirmed', version, **subject_reference(attempt), protocol_id=protocol.id, **test_changes)
    if is_certificate:
        from .certificate_routes import create_record
        create_record(attempt)
    else:
        complete(attempt, version)
    return redirect(protocol_url(attempt) + '#personal-instruction')


def personal_tasks_visible():
    return bool(g.account and (can('training.confirm_practice') or (g.account.role == 'hiwi' and can('training.view_participants'))) and g.account.status == 'active'
                and account_setup_complete(g.account) and not g.account.must_change_password)


def personal_tasks():
    """One permission-scoped snapshot shared by navigation, dashboard and list."""
    if hasattr(g, 'personal_instruction_tasks'):
        return g.personal_instruction_tasks
    tasks = dict(online=[], todo=[], waiting=[])
    g.personal_instruction_tasks = tasks
    if not personal_tasks_visible():
        return tasks
    account_selection = True if own_instruction_test(g.account.person_id) else UserAccount.person_id != g.account.person_id

    assignments = g.db.execute(select(TrainingAssignment, Training, UserAccount, Person)
        .join(Training, TrainingAssignment.training_id == Training.id)
        .join(UserAccount, TrainingAssignment.person_id == UserAccount.person_id)
        .join(Person, Person.id == UserAccount.person_id)
        .where(TrainingAssignment.is_active.is_(True), Training.status == 'active',
               UserAccount.status == 'active', account_selection)).all()
    assignments = {(person.id, module.id): (assignment, module, target, person)
                   for assignment, module, target, person in assignments if can(account_scope_permission(target))}
    protocols = {}
    for protocol in g.db.execute(select(TrainingPractice.id, TrainingPractice.attempt_id,
            TrainingPractice.certificate_id, TrainingPractice.staff_confirmed_at)
            .order_by(TrainingPractice.round_number, TrainingPractice.id)):
        key = ('certificate', protocol.certificate_id) if protocol.certificate_id else ('attempt', protocol.attempt_id)
        protocols[key] = protocol

    def account_blocker(target):
        if target.must_change_password:
            return 'Initial password change pending'
        if not account_setup_complete(target):
            return 'Account setup incomplete'
        return ''

    def progress_url(target):
        return url_for('accounts.training_person', account_id=target.id) if can('training.view_participants') else url_for('accounts.manage_account', account_id=target.id)

    def add(subject, course, target, person, module, protocol, ready, since):
        blocker = account_blocker(target)
        state = 'waiting' if protocol and protocol.staff_confirmed_at else ('todo' if ready else 'online')
        actionable = ready and not blocker
        task_url = progress_url(target)
        if subject and actionable:
            if course.practice_workflow:
                task_url = protocol_url(subject, staff=True)
            elif isinstance(subject, Certificate):
                actionable = can('certificates.review')
                if actionable:
                    task_url = url_for('accounts.certificate_review', certificate_id=subject.id)
            else:
                actionable = can('training.view_participants')
        if g.account.role == 'hiwi':
            actionable, task_url = False, progress_url(target)
        tasks[state].append(dict(attempt=subject, course=course, person=person, target=target,
            module=module, protocol=protocol, state=state, blocker=blocker, since=since,
            source='External certificate' if isinstance(subject, Certificate) else ('Assigned, not started' if subject is None else 'Online training'),
            url=task_url,
            actionable=actionable, self_test=own_instruction_test(person.id)))

    rows = g.db.execute(select(TrainingAttempt, TrainingVersion, UserAccount, Person)
        .join(TrainingVersion, TrainingAttempt.training_version_id == TrainingVersion.id)
        .join(UserAccount, TrainingAttempt.person_id == UserAccount.person_id)
        .join(Person, Person.id == UserAccount.person_id)
        .where(TrainingAttempt.completed_at.is_(None), TrainingAttempt.practice_confirmed_at.is_(None),
               TrainingVersion.requires_practice.is_(True), TrainingVersion.status == 'published',
               UserAccount.status == 'active',
               account_selection)
        .order_by(TrainingAttempt.started_at, TrainingAttempt.id)).all()
    for attempt, version, target, person in rows:
        assignment = assignments.get((person.id, version.training_id))
        if not assignment:
            continue
        protocol = protocols.get(('attempt', attempt.id)) if version.practice_workflow else None
        add(attempt, version, target, person, assignment[1], protocol, online_ready(attempt, version), attempt.started_at)

    # A module assignment has no language/version until the participant starts.
    # Show one indicative current version, preferring the account's UI language.
    history = set(g.db.execute(select(TrainingAttempt.person_id, TrainingVersion.training_id).join(TrainingVersion)).all())
    history.update(g.db.execute(select(TrainingRecord.person_id, TrainingRecord.training_id)).all())
    history.update(g.db.execute(select(Certificate.person_id, TrainingVersion.training_id).join(TrainingVersion)
        .where(Certificate.review_status == 'accepted', Certificate.deleted_at.is_(None))).all())
    versions = g.db.scalars(select(TrainingVersion).where(TrainingVersion.status == 'published')).all()
    for pair, (assignment, module, target, person) in assignments.items():
        if pair in history:
            continue
        choices = sorted((version for version in versions if version.training_id == module.id),
            key=lambda version: (version.language_code != target.ui_language, version.language_code != 'en',
                                 version.language_code, -version.version_number))
        if choices and choices[0].requires_practice:
            add(None, choices[0], target, person, module, None, False, assignment.assigned_at)
    certificates = g.db.execute(select(Certificate, TrainingVersion, UserAccount, Person)
        .join(TrainingVersion, Certificate.training_version_id == TrainingVersion.id)
        .join(UserAccount, Certificate.person_id == UserAccount.person_id)
        .join(Person, Person.id == UserAccount.person_id)
        .where(Certificate.review_status == 'accepted', Certificate.deleted_at.is_(None),
               Certificate.requires_practice.is_(True), Certificate.practice_confirmed_at.is_(None),
               UserAccount.status == 'active',
               account_selection)).all()
    for certificate, version, target, person in certificates:
        module = get(Training, version.training_id)
        if (not can(account_scope_permission(target)) or version.status != 'published' or module.status != 'active'):
            continue
        protocol = protocols.get(('certificate', certificate.id)) if version.practice_workflow else None
        add(certificate, version, target, person, module, protocol, True, certificate.uploaded_at)
    for group in tasks.values():
        group.sort(key=lambda task: (task['since'], task['target'].email_normalized) if g.account.role == 'hiwi'
                   else (task['since'], task['person'].last_name.casefold(), task['person'].first_name.casefold()))
    return tasks


@bp.get('/admin/personal-instructions')
@require()
def personal_instruction_overview():
    if not (can('training.confirm_practice') or (g.account.role == 'hiwi' and can('training.view_participants'))):
        abort(403)
    groups = personal_tasks()
    rows = [task for state in ('todo', 'waiting', 'online') for task in groups[state]]
    modules = sorted({task['module'].id: task['module'] for task in rows}.values(), key=lambda module: module.code.casefold())
    search = request.args.get('q', '').strip()
    state = request.args.get('state', '')
    try:
        module_id = int(request.args.get('module', '') or 0)
        page = int(request.args.get('page', '1'))
        if len(search) > 160 or state not in ('', 'online', 'todo', 'waiting') or not 0 <= module_id <= 999999999 or page < 1:
            abort(400)
    except ValueError:
        abort(400)
    if state:
        rows = [task for task in rows if task['state'] == state]
    if module_id:
        rows = [task for task in rows if task['module'].id == module_id]
    if search:
        needle = search.casefold()
        rows = [task for task in rows if needle in ' '.join(
            (() if g.account.role == 'hiwi' else (task['person'].first_name, task['person'].last_name)) +
            (task['target'].email_normalized, task['module'].code, task['course'].title)).casefold()]
    total = len(rows)
    pages = max(1, (total + 29) // 30)
    if page > pages:
        abort(404)
    def page_url(value):
        return url_for('accounts.personal_instruction_overview', q=search, state=state, module=module_id or '', page=value)
    return render_template('training/personal_overview.html', tasks=rows[(page-1)*30:page*30],
        modules=modules, search=search, selected_state=state, selected_module=module_id,
        total=total, page=page, pages=pages, previous_url=page_url(page-1) if page > 1 else None,
        next_url=page_url(page+1) if page < pages else None)


def participant_tasks():
    """Only the signed-in participant's latest actionable protocols."""
    if g.account.status != 'active' or not account_setup_complete(g.account) or g.account.must_change_password:
        return []
    rows = g.db.execute(select(TrainingAttempt, TrainingVersion).join(TrainingVersion).where(
        TrainingAttempt.person_id == g.account.person_id, TrainingVersion.practice_workflow.is_(True),
        TrainingAttempt.completed_at.is_(None))).all()
    certificates = g.db.execute(select(Certificate, TrainingVersion).join(TrainingVersion).where(
        Certificate.person_id == g.account.person_id, TrainingVersion.practice_workflow.is_(True),
        Certificate.requires_practice.is_(True), Certificate.practice_confirmed_at.is_(None),
        Certificate.review_status == 'accepted', Certificate.deleted_at.is_(None))).all()
    pending = []
    for subject, version in [*rows, *certificates]:
        protocol = latest_practice(subject.id, isinstance(subject, Certificate))
        if protocol and protocol.staff_confirmed_at and not protocol.participant_confirmed_at and subject_available(subject, version):
            pending.append(dict(title=version.title, url=protocol_url(subject) + '#personal-instruction'))
    return pending

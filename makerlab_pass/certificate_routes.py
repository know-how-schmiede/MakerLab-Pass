"""Private external certificate review, live activity status and expiry views."""
from datetime import date
import hashlib
import io

from flask import abort, flash, g, redirect, render_template, request, send_file, url_for
from sqlalchemy import delete, select
from werkzeug.utils import secure_filename

from .accounts import (bp, audit, can, ensure_permission, require, require_permission,
    target_account, account_setup_complete, setting, now, limit)
from .certificate_models import Activity, ActivityRequirement, Certificate
from .models import AccountSession, Person, UserAccount, utc_now
from .notifications import effective_records, rule_for
from .pdf_import import render_pdf
from .permissions import load_policy
from .training import get, number as parse_number, record_status, text_value, today
from .training_models import Training, TrainingRecord, TrainingVersion


def number(name, minimum, maximum):
    try:
        return parse_number(name, minimum, maximum)
    except ValueError:
        abort(400)


def visible_accounts():
    roles = []
    if can("accounts.read_participants"):
        roles.append("participant")
    if can("accounts.read_team"):
        roles.extend(["hiwi", "staff", "admin"])
    if can("accounts.protected"):
        roles.append("system_admin")
    return roles


def certificate_access(certificate, permission="certificates.review"):
    if certificate.person_id == g.account.person_id:
        ensure_permission("certificates.own")
    else:
        ensure_permission(permission)
        owner = g.db.scalar(select(UserAccount).where(UserAccount.person_id == certificate.person_id))
        if not owner:
            abort(404)
        target_account(owner.id)


def activity_status(db, account, activity, exclude_certificate=None):
    requirements = db.scalars(select(ActivityRequirement.training_id).where(
        ActivityRequirement.activity_id == activity.id)).all()
    records = db.scalars(select(TrainingRecord).where(TrainingRecord.person_id == account.person_id,
        TrainingRecord.revoked_at.is_(None), TrainingRecord.expires_on >= today(),
        TrainingRecord.completed_on <= today())).all()
    covered = {training_id: max((r.expires_on for r in records if r.training_id == training_id
               and (exclude_certificate is None or r.certificate_id != exclude_certificate)), default=None)
               for training_id in requirements}
    eligible = (account.status == "active" and account_setup_complete(account) and activity.is_active
                and bool(requirements) and all(covered.values()))
    return {"allowed": eligible, "expires_on": min(covered.values()) if eligible else None,
        "label": ("Independent use" if activity.usage_mode == "independent" else "Supervised use")
                 if eligible else "Requirements not met", "missing": [key for key, value in covered.items() if not value]}


@bp.get("/certificates")
@require_permission("certificates.own")
def certificates():
    rows = g.db.execute(select(Certificate, TrainingVersion).join(TrainingVersion).where(
        Certificate.person_id == g.account.person_id).order_by(Certificate.id.desc())).all()
    activities = [(a, activity_status(g.db, g.account, a)) for a in g.db.scalars(
        select(Activity).where(Activity.is_active.is_(True)).order_by(Activity.name))]
    record_states = {record.certificate_id: record_status(record) for record in g.db.scalars(
        select(TrainingRecord).where(TrainingRecord.person_id == g.account.person_id,
                                     TrainingRecord.certificate_id.is_not(None)))}
    return render_template("certificates/list.html", certificates=rows, activities=activities, record_states=record_states,
        modules=g.db.execute(select(Training, TrainingVersion).join(TrainingVersion).where(
            Training.status == "active", Training.external_certificates_allowed.is_(True),
            TrainingVersion.status == "published").order_by(Training.code, TrainingVersion.version_number.desc())).all())


@bp.post("/certificates/upload")
@require_permission("certificates.own")
def certificate_upload():
    limit("certificate_upload", str(g.account.id), 8)
    version_id = number("version_id", 1, 999999999)
    version = get(TrainingVersion, version_id)
    module = get(Training, version.training_id)
    if module.status != "active" or not module.external_certificates_allowed or version.status != "published":
        abort(403)
    uploaded = request.files.get("file")
    if not uploaded or not uploaded.filename:
        abort(400)
    filename = secure_filename(uploaded.filename)[:180]
    data = uploaded.read(20 * 1024 * 1024 + 1)
    uploaded.close()
    if not filename.lower().endswith(".pdf") or len(data) > 20 * 1024 * 1024:
        abort(400)
    actor_id, session_id, module_revision = g.account.id, g.auth_session.id, module.settings_revision
    g.db.commit()
    error = None
    try:
        render_pdf(data)
    except ValueError as failure:
        error = str(failure)
    g.db.expire_all()
    g.permission_revision, g.permission_policy = load_policy(g.db)
    g.account = g.db.get(UserAccount, actor_id, populate_existing=True)
    g.auth_session = g.db.get(AccountSession, session_id, populate_existing=True)
    if (not g.account or not g.auth_session or g.account.status != "active" or g.account.must_change_password
            or not account_setup_complete(g.account) or g.auth_session.expires_at <= now()
            or now() - g.auth_session.last_seen_at >= setting("idle_minutes") * 60):
        abort(403)
    ensure_permission("certificates.own")
    version = get(TrainingVersion, version_id)
    module = get(Training, version.training_id)
    if (module.settings_revision != module_revision or not module.external_certificates_allowed
            or module.status != "active" or version.status != "published"):
        abort(409)
    if error:
        audit("certificate.upload_rejected", result="denied")
        flash(error, "error")
    else:
        certificate = Certificate(person_id=g.account.person_id, training_version_id=version.id,
            filename=filename, data=data, sha256=hashlib.sha256(data).hexdigest(),
            requires_practice=module.external_requires_practice)
        g.db.add(certificate)
        g.db.flush()
        audit("certificate.uploaded", g.account.id, changes={"certificate_id": certificate.id})
        flash("Certificate uploaded. Pending review; this does not grant training credit yet.")
    return redirect(url_for("accounts.certificates"))


@bp.get("/certificates/<int:certificate_id>/file")
@require()
def certificate_file(certificate_id):
    certificate = get(Certificate, certificate_id)
    certificate_access(certificate)
    if certificate.deleted_at or certificate.data is None:
        abort(404)
    return send_file(io.BytesIO(certificate.data), mimetype="application/pdf", as_attachment=True,
                     download_name=certificate.filename, max_age=0)


def create_record(certificate):
    version = get(TrainingVersion, certificate.training_version_id)
    if version.practice_workflow and certificate.requires_practice:
        from .personal_instruction import latest_practice
        protocol = latest_practice(certificate.id, True)
        if not protocol or not protocol.staff_confirmed_at or not protocol.participant_confirmed_at:
            return
    if certificate.requires_practice and not certificate.practice_confirmed_at:
        return
    if g.db.scalar(select(TrainingRecord.id).where(TrainingRecord.certificate_id == certificate.id)):
        return
    version = get(TrainingVersion, certificate.training_version_id)
    g.db.add(TrainingRecord(person_id=certificate.person_id, training_id=version.training_id,
        training_version_id=version.id, certificate_id=certificate.id, completion_type="external_certificate",
        completed_on=certificate.completed_on, expires_on=certificate.expires_on,
        confirmed_by_account_id=certificate.practice_confirmed_by_account_id or g.account.id))


@bp.get("/admin/certificates")
@require_permission("certificates.review")
def certificate_review_list():
    state = request.args.get("status", "pending")
    if state not in {"pending", "accepted", "rejected", "deleted", "all"}:
        abort(400)
    query = select(Certificate, TrainingVersion, UserAccount, Person).join(
        TrainingVersion, TrainingVersion.id == Certificate.training_version_id).join(
        UserAccount, UserAccount.person_id == Certificate.person_id).join(Person, Person.id == Certificate.person_id)
    query = query.where(UserAccount.role.in_(visible_accounts()))
    if state != "all":
        query = query.where(Certificate.review_status == state)
    return render_template("certificates/review_list.html", rows=g.db.execute(query.order_by(
        Certificate.id.desc()).limit(200)).all(), state=state)


@bp.route("/admin/certificates/<int:certificate_id>", methods=["GET", "POST"])
@require_permission("certificates.review")
def certificate_review(certificate_id):
    certificate = get(Certificate, certificate_id)
    certificate_access(certificate)
    owner = g.db.scalar(select(UserAccount).where(UserAccount.person_id == certificate.person_id))
    if request.method == "POST":
        from .personal_instruction import own_instruction_test
        if certificate.person_id == g.account.person_id and not (request.form.get('action') == 'practice' and own_instruction_test(certificate.person_id)):
            abort(403, "Self-review and self-confirmation are not permitted.")
        if certificate.deleted_at:
            abort(409)
        action = request.form.get("action")
        try:
            if action in {"accept", "reject"}:
                if certificate.review_status != "pending":
                    abort(409)
                if action == "accept":
                    completed = date.fromisoformat(request.form.get("completed_on", ""))
                    expires = date.fromisoformat(request.form.get("expires_on", ""))
                    if completed > today() or expires < completed:
                        raise ValueError("Completion must not be in the future; expiry must be on or after completion.")
                    certificate.completed_on, certificate.expires_on = completed, expires
                    certificate.review_status = "accepted"
                    create_record(certificate)
                else:
                    certificate.rejection_reason = text_value("reason", 500)
                    certificate.review_status = "rejected"
                certificate.reviewed_at, certificate.reviewed_by_account_id = utc_now(), g.account.id
                audit("certificate.accepted" if action == "accept" else "certificate.rejected", owner.id,
                      changes={"certificate_id": certificate.id})
            elif action == "practice":
                ensure_permission("training.confirm_practice")
                version = get(TrainingVersion, certificate.training_version_id)
                if own_instruction_test(certificate.person_id) and (version.status != 'published'
                        or get(Training, version.training_id).status != 'active'):
                    abort(409)
                if version.practice_workflow:
                    abort(409, "Use the personal instruction checklist and participant confirmation.")
                if certificate.review_status != "accepted" or not certificate.requires_practice or certificate.practice_confirmed_at:
                    abort(409)
                if request.form.get("confirmed") != "yes":
                    raise ValueError("Explicitly confirm that personal instruction was completed.")
                certificate.practice_confirmed_at, certificate.practice_confirmed_by_account_id = utc_now(), g.account.id
                create_record(certificate)
                audit("certificate.practice_confirmed", owner.id, changes={"certificate_id": certificate.id,
                    **({'self_instruction_test': True} if own_instruction_test(certificate.person_id) else {})})
            else:
                abort(400)
        except ValueError as error:
            flash(str(error) if action != "accept" else "Enter valid completion and expiry dates; completion must not be in the future.", "error")
        else:
            flash("Certificate updated.")
        return redirect(url_for("accounts.certificate_review", certificate_id=certificate.id))
    return render_template("certificates/review.html", certificate=certificate, owner=owner,
        person=get(Person, certificate.person_id), course=get(TrainingVersion, certificate.training_version_id))


@bp.route("/certificates/<int:certificate_id>/delete", methods=["GET", "POST"])
@require()
def certificate_delete(certificate_id):
    certificate = get(Certificate, certificate_id)
    certificate_access(certificate, "certificates.delete")
    if certificate.deleted_at:
        abort(404)
    owner = g.db.scalar(select(UserAccount).where(UserAccount.person_id == certificate.person_id))
    affected = [a for a in g.db.scalars(select(Activity)) if activity_status(g.db, owner, a)["allowed"]
                and not activity_status(g.db, owner, a, exclude_certificate=certificate.id)["allowed"]]
    if request.method == "POST":
        if request.form.get("confirmed") != "yes":
            abort(400)
        record = g.db.scalar(select(TrainingRecord).where(TrainingRecord.certificate_id == certificate.id))
        if record and not record.revoked_at:
            record.revoked_at, record.revoked_by_account_id = utc_now(), g.account.id
            record.revocation_reason = "Source certificate deleted"
            audit("training.record_revoked", owner.id, changes={"record_id": record.id})
        certificate.deleted_at, certificate.review_status, certificate.data = utc_now(), "deleted", None
        audit("certificate.deleted", owner.id, changes={"certificate_id": certificate.id})
        audit("certificate.file_deleted", owner.id, changes={"certificate_id": certificate.id})
        flash("Certificate file deleted and its training credit revoked. Other valid evidence still counts.")
        return redirect(url_for("accounts.certificates") if owner.id == g.account.id else url_for("accounts.certificate_review_list"))
    return render_template("certificates/delete.html", certificate=certificate, affected=affected)


@bp.route("/admin/settings/certificates", methods=["GET", "POST"])
@require_permission("certificates.configure")
def certificate_settings():
    if request.method == "POST":
        module = get(Training, number("training_id", 1, 999999999))
        if number("revision", 1, 999999999) != module.settings_revision:
            abort(409)
        if request.form.get('allowed') == 'yes' and request.form.get('practice') == 'yes':
            from .personal_instruction import checklist_for
            versions = g.db.scalars(select(TrainingVersion).where(TrainingVersion.training_id == module.id,
                TrainingVersion.status == 'published', TrainingVersion.practice_workflow.is_(True))).all()
            if any(not checklist_for(version.id) for version in versions):
                flash('Publish versions with a personal instruction checklist before enabling this policy.', 'error')
                return redirect(url_for('accounts.certificate_settings'))
        module.external_certificates_allowed = request.form.get("allowed") == "yes"
        module.external_requires_practice = request.form.get("practice") == "yes"
        module.settings_revision += 1
        audit("certificate.policy_changed", changes={"training_id": module.id,
            "allowed": module.external_certificates_allowed, "practice": module.external_requires_practice})
        flash("External certificate policy saved. Existing submissions keep their practice requirement.")
        return redirect(url_for("accounts.certificate_settings"))
    return render_template("certificates/settings.html", modules=g.db.scalars(select(Training).order_by(Training.code)).all())


@bp.route("/admin/settings/activities", methods=["GET", "POST"])
@require_permission("activities.manage")
def activity_settings():
    if request.method == "POST":
        try:
            activity_id = number("activity_id", 0, 999999999)
            activity = get(Activity, activity_id) if activity_id else Activity()
            if activity_id and number("revision", 1, 999999999) != activity.revision:
                abort(409)
            name, equipment = text_value("name", 160), text_value("equipment", 160, False)
            mode = request.form.get("usage_mode")
            if mode not in {"independent", "supervised"}:
                raise ValueError("Choose a usage mode.")
            ids = {int(value) for value in request.form.getlist("training_ids") if value.isascii() and value.isdigit()}
            if (not ids or len(ids) != len(request.form.getlist("training_ids"))
                    or set(g.db.scalars(select(Training.id).where(Training.id.in_(ids)))) != ids):
                raise ValueError("Choose at least one valid required training module.")
            activity.name, activity.equipment, activity.usage_mode = name, equipment, mode
            activity.is_active = request.form.get("active") == "yes"
            activity.revision = activity.revision + 1 if activity_id else 1
            g.db.add(activity)
            g.db.flush()
            g.db.execute(delete(ActivityRequirement).where(ActivityRequirement.activity_id == activity.id))
            for training_id in ids:
                g.db.add(ActivityRequirement(activity_id=activity.id, training_id=training_id))
            audit("activity.changed", changes={"activity_id": activity.id, "required_training_ids": sorted(ids)})
            flash("Activity requirements saved; status is recalculated from current records.")
        except ValueError as error:
            flash(str(error), "error")
        return redirect(url_for("accounts.activity_settings"))
    return render_template("certificates/activities.html", activities=g.db.scalars(select(Activity).order_by(Activity.name)).all(),
        modules=g.db.scalars(select(Training).order_by(Training.code)).all(),
        requirements={(r.activity_id, r.training_id) for r in g.db.scalars(select(ActivityRequirement))})


@bp.get("/expiry")
@require()
def expiry_overview():
    own = request.args.get("scope", "own") == "own"
    if not own:
        ensure_permission("expiry.view")
    query = select(UserAccount, Person).join(Person, Person.id == UserAccount.person_id)
    query = query.where(UserAccount.id == g.account.id) if own else query.where(UserAccount.role.in_(visible_accounts()))
    from .models import OrganizationUnit, StudyProgram
    for key, column in (("unit_id", Person.organization_unit_id), ("program_id", Person.study_program_id)):
        if request.args.get(key):
            try:
                value = int(request.args[key])
            except ValueError:
                abort(400)
            query = query.where(column == value)
    accounts = {a.person_id: (a, person) for a, person in g.db.execute(query)}
    state = request.args.get("status", "soon")
    if state not in {"soon", "expired", "all"}:
        abort(400)
    rows = []
    for (person_id, training_id), record in effective_records(g.db, g.account.person_id if own else None).items():
        if person_id not in accounts or request.args.get("training_id", "") not in {"", str(training_id)}:
            continue
        days = (record.expires_on - today()).days
        threshold = max(rule_for(g.db, training_id)["thresholds"])
        if (state == "soon" and not 0 <= days <= threshold) or (state == "expired" and days >= 0):
            continue
        course = get(TrainingVersion, record.training_version_id)
        account, person = accounts[person_id]
        rows.append((record, course, person, days, account))
    rows.sort(key=lambda row: (row[0].expires_on, row[2].last_name, row[0].id))
    return render_template("certificates/expiry.html", rows=rows, own=own, state=state,
        modules=g.db.scalars(select(Training).order_by(Training.code)).all(),
        units=g.db.scalars(select(OrganizationUnit).order_by(OrganizationUnit.name)).all(),
        programs=g.db.scalars(select(StudyProgram).order_by(StudyProgram.name)).all())

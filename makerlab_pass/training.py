"""Training authoring and version-bound participant workflows on portal transactions."""
from datetime import date, datetime, timedelta
import io
import hashlib
import re
import secrets
import warnings
import unicodedata
from zoneinfo import ZoneInfo

from flask import abort, current_app, flash, g, jsonify, redirect, render_template, request, send_file, url_for
from PIL import Image, UnidentifiedImageError
from sqlalchemy import delete, func, select
from werkzeug.utils import secure_filename

from .accounts import (bp, audit, can, ensure_permission, require, require_permission,
                       set_setting, setting, target_account, account_setup_complete, limit, now)
from .models import AuditEvent, Person, UserAccount, utc_now
from .models import AccountSession
from .permissions import load_policy
from .pdf_import import render_pdf
from .i18n import gettext as _
from .training_models import (Training, TrainingVersion, TrainingPage, QuizQuestion,
    QuizOption, TrainingAssignment, TrainingAttempt, PageProgress, QuizSubmission, TrainingRecord, TrainingAsset,
    TrainingDocument)

DEFAULTS_KEY = "training_defaults"
BASE_DEFAULTS = {"validity_days": 365, "requires_quiz": False, "pass_percent": 100,
                 "requires_practice": True, "requires_staff_confirmation": False}


def today():
    return datetime.now(ZoneInfo("Europe/Berlin")).date()


def number(name, minimum, maximum, source=None):
    source = source if source is not None else request.form
    value = str(source.get(name, ""))
    if not re.fullmatch(r"[0-9]{1,9}", value) or not minimum <= int(value) <= maximum:
        raise ValueError(f"{name.replace('_', ' ').capitalize()}: enter {minimum}–{maximum}.")
    return int(value)


def completion_values():
    return {"validity_days": number("validity_days", 1, 3650),
            "pass_percent": number("pass_percent", 1, 100),
            **{key: request.form.get(key) == "yes" for key in
               ("requires_quiz", "requires_practice", "requires_staff_confirmation")}}


def defaults():
    saved = setting(DEFAULTS_KEY)
    return saved if saved is not None else {"revision": 0, "values": BASE_DEFAULTS.copy()}


@bp.route("/admin/settings/training", methods=["GET", "POST"])
@require_permission("training.defaults")
def training_defaults():
    current = defaults()
    if request.method == "POST":
        try:
            revision = number("revision", 0, 999999999)
            if len(request.form.getlist("revision")) != 1:
                abort(400)
            if revision != current["revision"]:
                flash("Training defaults changed in another session. Review them before saving.", "error")
                return render_template("training/defaults.html", defaults=current), 409
            values = completion_values()
        except ValueError as error:
            flash(str(error), "error")
            return render_template("training/defaults.html", defaults=current), 400
        if values != current["values"]:
            set_setting(DEFAULTS_KEY, {"revision": current["revision"] + 1, "values": values})
            audit("training.defaults_changed", changes={"old": current["values"], "new": values})
        flash("Defaults saved. Existing training versions are unchanged.")
        return redirect(url_for("accounts.training_defaults"))
    return render_template("training/defaults.html", defaults=current)


def get(model, identifier):
    value = g.db.get(model, identifier)
    if value is None:
        abort(404)
    return value


def text_value(name, maximum, required=True):
    value = request.form.get(name, "").strip()
    if len(value) > maximum or (required and not value):
        raise ValueError(f"{name.replace('_', ' ').capitalize()}: enter {'1' if required else '0'}–{maximum} characters.")
    return value


def language():
    value = request.form.get("language_code", "").strip().lower()
    if not re.fullmatch(r"[a-z]{2,3}(?:-[a-z0-9]{2,8})?", value):
        raise ValueError("Enter a language code, for example en or de.")
    return value


def pages_for(version_id):
    return g.db.scalars(select(TrainingPage).where(TrainingPage.training_version_id == version_id)
                        .order_by(TrainingPage.position)).all()


def document_for(version_id):
    return g.db.scalar(select(TrainingDocument).where(TrainingDocument.training_version_id == version_id))


def questions_for(version_id):
    return [(question, g.db.scalars(select(QuizOption).where(QuizOption.question_id == question.id)
                                   .order_by(QuizOption.position)).all())
            for question in g.db.scalars(select(QuizQuestion).where(QuizQuestion.training_version_id == version_id)
                                         .order_by(QuizQuestion.position))]


def event(action, version=None, target=None, **changes):
    if version:
        changes.update(training_id=version.training_id, version_id=version.id)
    audit(action, target=target, changes=changes)


def module_table(rows):
    """Filter existing version rows without changing training or audit data."""
    filters = {key: request.args.get(key, "").strip() for key in ("q", "language", "version", "status")}
    sort = request.args.get("sort", "code")
    direction = request.args.get("direction", "asc")
    statuses = (("draft", "Draft"), ("published", "Published"), ("archived", "Archived"),
                ("archived_module", "Archived module"))
    sorts = (("code", "Module code"), ("title", "Module title"), ("language", "Language"),
             ("version", "Version"), ("changed", "Last changed"), ("status", "Status"))
    if (len(filters["q"]) > 160
            or filters["language"] and not re.fullmatch(r"[a-z]{2,3}(?:-[a-z0-9]{2,8})?", filters["language"])
            or filters["version"] and not re.fullmatch(r"[1-9][0-9]{0,8}", filters["version"])
            or filters["status"] and filters["status"] not in dict(statuses)
            or sort not in dict(sorts) or direction not in {"asc", "desc"}):
        abort(400)
    languages = sorted({course.language_code for _, course, _ in rows if course}
                       | ({filters["language"]} if filters["language"] else set()))
    numbers = sorted({course.version_number for _, course, _ in rows if course}
                     | ({int(filters["version"])} if filters["version"] else set()))

    def status(module, course):
        return "archived_module" if module.status == "archived" else course.status if course else module.status

    search = unicodedata.normalize("NFC", filters["q"]).casefold()
    matches = []
    for module, course, changed_at in rows:
        if filters["language"] and (not course or course.language_code != filters["language"]):
            continue
        if filters["version"] and (not course or course.version_number != int(filters["version"])):
            continue
        if filters["status"] and status(module, course) != filters["status"]:
            continue
        if search and not any(search in unicodedata.normalize("NFC", value).casefold()
                              for value in (module.code, course.title if course else "")):
            continue
        matches.append((module, course, changed_at))

    def sort_key(row):
        module, course, changed_at = row
        if sort == "code":
            return module.code.casefold()
        if sort == "changed":
            return changed_at
        if sort == "status":
            return _("Archived module" if module.status == "archived" else
                     (course.status if course else module.status).capitalize()).casefold()
        if not course:
            return None
        return {"title": course.title.casefold(), "language": course.language_code,
                "version": course.version_number}[sort]

    # Keep unknown dates (or missing versions) last in either direction. Stable
    # sorting preserves the code/language/version order for equal primary keys.
    known = [row for row in matches if sort_key(row) is not None]
    unknown = [row for row in matches if sort_key(row) is None]
    known.sort(key=sort_key, reverse=direction == "desc")
    return render_template("training/admin.html", rows=known + unknown, filters=filters,
        languages=languages, version_numbers=numbers, statuses=statuses, sorts=sorts,
        sort=sort, direction=direction, total=len(rows), match_count=len(matches))


@bp.route("/admin/training", methods=["GET", "POST"])
@require_permission("training.manage")
def training_administration():
    if request.method == "POST":
        # Retain existing POST links while creation has its own page.
        return training_create()
    versions = g.db.execute(select(Training, TrainingVersion).outerjoin(
        TrainingVersion, TrainingVersion.training_id == Training.id).order_by(
        Training.code, TrainingVersion.language_code, TrainingVersion.version_number.desc())).all()
    # Existing authoring audits supply historical dates without mutating old
    # versions. Participant progress must never count as a content change.
    version_id = func.json_extract(AuditEvent.changes_json, "$.version_id")
    authoring_actions = ("training.created", "training_version.created", "training_version.updated",
        "training_version.published", "training_version.archived", "training.pdf_uploaded",
        "training.asset_uploaded", "training.asset_deleted")
    modified = dict(g.db.execute(select(version_id, func.max(AuditEvent.created_at)).where(
        AuditEvent.action.in_(authoring_actions), AuditEvent.result == "success").group_by(version_id)).all())
    module_id = func.json_extract(AuditEvent.changes_json, "$.training_id")
    archived = dict(g.db.execute(select(module_id, func.max(AuditEvent.created_at)).where(
        AuditEvent.action == "training.archived", AuditEvent.result == "success").group_by(module_id)).all())
    rows = []
    for module, course in versions:
        stamps = [stamp for stamp in (modified.get(course.id) if course else None,
            course.published_at if course else None, archived.get(module.id)) if stamp]
        changed_at = max(datetime.fromisoformat(stamp) for stamp in stamps).astimezone(
            ZoneInfo("Europe/Berlin")) if stamps else None
        rows.append((module, course, changed_at))
    return module_table(rows)


@bp.route("/admin/training/new", methods=["GET", "POST"])
@require_permission("training.manage")
def training_create():
    if request.method == "POST":
        try:
            code = text_value("code", 60).lower()
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", code):
                raise ValueError("Use lowercase letters, numbers and single hyphens for the module code.")
            title = text_value("title", 160)
            lang = language()
            if g.db.scalar(select(Training.id).where(Training.code == code)) is not None:
                raise ValueError("This module code is already in use. Choose another code.")
        except ValueError as error:
            flash(str(error), "error")
            return render_template("training/create.html"), 400
        module = Training(code=code)
        g.db.add(module)
        g.db.flush()
        version = TrainingVersion(training_id=module.id, language_code=lang, version_number=1,
                                  title=title, practice_workflow=True, **defaults()["values"])
        g.db.add(version)
        g.db.flush()
        event("training.created", version)
        return redirect(url_for("accounts.training_editor", version_id=version.id))
    return render_template("training/create.html")


@bp.post("/admin/training/<int:training_id>/version")
@require_permission("training.manage")
def training_new_version(training_id):
    module = get(Training, training_id)
    if module.status != "active":
        abort(409)
    try:
        lang = language()
        source_id = number("source_version_id", 0, 999999999)
    except ValueError as error:
        flash(str(error), "error")
        return redirect(url_for("accounts.training_administration"))
    source = get(TrainingVersion, source_id) if source_id else None
    if source and source.training_id != module.id:
        abort(400)
    last = g.db.scalar(select(func.max(TrainingVersion.version_number)).where(
        TrainingVersion.training_id == module.id, TrainingVersion.language_code == lang)) or 0
    values = ({key: getattr(source, key) for key in BASE_DEFAULTS} if source else defaults()["values"])
    version = TrainingVersion(training_id=module.id, language_code=lang, version_number=last + 1,
        title=source.title if source else module.code, description=source.description if source else "",
        contact=source.contact if source else "", practice_workflow=True, **values)
    g.db.add(version)
    g.db.flush()
    if source:
        from .training_models import TrainingChecklist
        from .personal_instruction import checklist_for
        source_checklist = checklist_for(source.id)
        if source_checklist:
            g.db.add(TrainingChecklist(training_version_id=version.id, filename=source_checklist.filename,
                source=source_checklist.source, sha256=source_checklist.sha256,
                uploaded_by_account_id=source_checklist.uploaded_by_account_id,
                uploaded_at=source_checklist.uploaded_at))
        source_document = document_for(source.id)
        copied_document = None
        if source_document:
            copied_document = TrainingDocument(training_version_id=version.id, filename=source_document.filename,
                sha256=source_document.sha256, page_count=source_document.page_count, data=source_document.data)
            g.db.add(copied_document)
            g.db.flush()
        for page in pages_for(source.id):
            copied_page = TrainingPage(training_version_id=version.id, **{key: getattr(page, key) for key in
                ("position", "title", "content", "is_required", "video_url")},
                document_id=copied_document.id if copied_document and page.document_id else None,
                document_page_number=page.document_page_number)
            g.db.add(copied_page)
            g.db.flush()
            for asset in assets_for(page.id):
                g.db.add(TrainingAsset(page_id=copied_page.id, filename=asset.filename,
                    content_type=asset.content_type, alt_text=asset.alt_text, data=asset.data))
        for question, options in questions_for(source.id):
            copied = QuizQuestion(training_version_id=version.id, position=question.position,
                                  question_text=question.question_text)
            g.db.add(copied)
            g.db.flush()
            for option in options:
                g.db.add(QuizOption(question_id=copied.id, position=option.position,
                                    answer_text=option.answer_text, is_correct=option.is_correct))
    event("training_version.created", version, source_version_id=source_id or None)
    return redirect(url_for("accounts.training_editor", version_id=version.id))


@bp.post("/admin/training/<int:training_id>/archive")
@require_permission("training.manage")
def training_archive(training_id):
    from .module_lifecycle import lifecycle_page, check_module_revision
    module = get(Training, training_id)
    if module.status != "archived":
        version_id = request.form.get("version_id")
        if version_id:
            version = get(TrainingVersion, number("version_id", 1, 999999999))
            if version.training_id != module.id:
                abort(400)
        else:
            version = g.db.scalar(select(TrainingVersion).where(TrainingVersion.training_id == module.id)
                                  .order_by(TrainingVersion.id))
        try:
            reason = archive_reason()
            check_module_revision(module)
            if request.form.getlist('confirm_all_versions') != ['yes']:
                raise ValueError('Explicitly confirm that all versions and languages of this module will be blocked.')
        except ValueError as error:
            flash(str(error), "error")
            return lifecycle_page(module, 400)
        module.archive_reason = reason
        module.status = "archived"
        module.settings_revision += 1
        event("training.archived", training_id=module.id, reason=reason,
              settings_revision=module.settings_revision)
    flash("Module archived. History remains available; no further progress or assignments are accepted.")
    return redirect(url_for("accounts.training_module_lifecycle", training_id=module.id))


def editable(version):
    if version.status != "draft" or get(Training, version.training_id).status != "active":
        abort(409)


def check_revision(version):
    try:
        revision = number("revision", 1, 999999999)
    except ValueError:
        abort(400)
    if len(request.form.getlist("revision")) != 1:
        abort(400)
    if revision != version.edit_revision:
        abort(409, "This version changed in another session. Reload before editing.")


def validate_publish(version):
    if version.practice_workflow and version.requires_practice:
        from .personal_instruction import checklist_for
        if not checklist_for(version.id):
            raise ValueError("Upload and review the personal instruction checklist before publishing.")
    if version.practice_workflow:
        module = get(Training, version.training_id)
        if module.external_certificates_allowed and module.external_requires_practice:
            from .personal_instruction import checklist_for
            if not checklist_for(version.id):
                raise ValueError("Upload and review the personal instruction checklist before publishing.")
    if not version.title.strip() or not version.contact.strip():
        raise ValueError("Enter a title and a contact for questions before publishing.")
    pages = pages_for(version.id)
    document = document_for(version.id)
    if not document or len(pages) != document.page_count or any(p.document_id != document.id for p in pages):
        raise ValueError("Upload a PDF document before publishing this version.")
    if version.requires_quiz:
        questions = questions_for(version.id)
        if not questions:
            raise ValueError("This version requires a quiz. Add questions before publishing.")
        if any(len(options) < 2 or sum(o.is_correct for o in options) != 1 for _, options in questions):
            raise ValueError("Each question needs at least two answers and exactly one correct answer.")
    if request.form.get("reviewed") != "yes":
        raise ValueError("Confirm that the content and completion conditions have been reviewed.")


@bp.route("/admin/training/versions/<int:version_id>", methods=["GET", "POST"])
@require_permission("training.manage")
def training_editor(version_id):
    version = get(TrainingVersion, version_id)
    module = get(Training, version.training_id)
    def show(status=200):
        return show_training_editor(version, status)
    if request.method == "POST":
        check_revision(version)
        action = request.form.get("action", "")
        if action == "archive":
            if module.status != 'active':
                abort(409, 'Reactivate the module before changing an individual version.')
            if version.status == "archived":
                return redirect(url_for("accounts.training_editor", version_id=version.id))
            try:
                reason = archive_reason()
            except ValueError as error:
                flash(str(error), "error")
                return show(400)
            version.archive_reason = reason
            version.status = "archived"
            version.edit_revision += 1
            event("training_version.archived", version)
        else:
            editable(version)
            try:
                if action == "settings":
                    values = {"title": text_value("title", 160),
                              "contact": text_value("contact", 300), **completion_values()}
                    if version.practice_workflow and values['requires_practice']:
                        values['requires_staff_confirmation'] = False
                    for key, value in values.items():
                        setattr(version, key, value)
                elif action == "page":
                    abort(400, "Text pages have been replaced by PDF uploads.")
                elif action == "question":
                    identifier = number("question_id", 0, 999999999)
                    position = number("position", 1, 1000)
                    prompt = text_value("question_text", 3000)
                    answers = [text_value(f"answer_{i}", 1000, False) for i in range(1, 5)]
                    correct = number("correct", 1, 4)
                    if sum(bool(a) for a in answers) < 2 or not answers[correct - 1]:
                        raise ValueError("Enter at least two answers and select a non-empty correct answer.")
                    question = get(QuizQuestion, identifier) if identifier else QuizQuestion(training_version_id=version.id)
                    if question.training_version_id != version.id:
                        abort(400)
                    question.position, question.question_text = position, prompt
                    g.db.add(question)
                    g.db.flush()
                    g.db.execute(delete(QuizOption).where(QuizOption.question_id == question.id))
                    for index, answer in enumerate(answers, 1):
                        if answer:
                            g.db.add(QuizOption(question_id=question.id, position=index, answer_text=answer, is_correct=index == correct))
                elif action == "delete_question":
                    item = get(QuizQuestion, number("item_id", 1, 999999999))
                    if item.training_version_id != version.id:
                        abort(400)
                    g.db.execute(delete(QuizOption).where(QuizOption.question_id == item.id))
                    g.db.delete(item)
                elif action == "publish":
                    validate_publish(version)
                    if version.practice_workflow and version.requires_practice:
                        version.requires_staff_confirmation = False
                    version.status, version.published_at = "published", utc_now()
                else:
                    abort(400)
            except ValueError as error:
                flash(str(error), "error")
                return show(400)
            version.edit_revision += 1
            event("training_version.published" if action == "publish" else "training_version.updated", version,
                  edit_revision=version.edit_revision, section=action)
        if action == 'archive':
            flash(_("Only version %(number)s (%(language)s) was archived. Other versions remain unchanged.",
                    number=version.version_number, language=version.language_code))
        else:
            flash("Training version saved.")
        return redirect(url_for("accounts.training_editor", version_id=version.id))
    return show()


def assets_for(page_id):
    return g.db.scalars(select(TrainingAsset).where(TrainingAsset.page_id == page_id).order_by(TrainingAsset.id)).all()


def archive_reason():
    reason = request.form.get("archive_reason", "").strip()
    if not reason or len(reason) > 1000 or any(ord(char) < 32 and char not in "\r\n\t" for char in reason):
        raise ValueError("Enter an archive reason (1–1000 characters). It will be shown to affected participants.")
    return reason


def show_training_editor(version, status=200, module_archive_error=False):
    module = get(Training, version.training_id)
    pages = pages_for(version.id)
    document = document_for(version.id)
    selected = request.args.get("pdf_page", "1")
    if not selected.isdecimal() or not 1 <= int(selected) <= max(1, len(pages)):
        abort(400)
    preview = pages[int(selected) - 1] if pages and document else None
    return render_template("training/editor.html", module=module, course=version,
        versions=g.db.scalars(select(TrainingVersion).where(TrainingVersion.training_id == module.id)
            .order_by(TrainingVersion.language_code, TrainingVersion.version_number.desc())).all(),
        pages=pages, questions=questions_for(version.id), document=document,
        preview=preview, preview_number=int(selected), assets_for=assets_for,
        module_archive_error=module_archive_error), status


@bp.post("/admin/training/versions/<int:version_id>/document")
@require_permission("training.manage")
def training_document_upload(version_id):
    version = get(TrainingVersion, version_id)
    editable(version)
    check_revision(version)
    if g.db.scalar(select(TrainingAttempt.id).where(TrainingAttempt.training_version_id == version.id)):
        abort(409)
    uploaded = request.files.get("file")
    if not uploaded or not uploaded.filename:
        flash("Choose a PDF document.", "error")
        return redirect(url_for("accounts.training_editor", version_id=version.id))
    filename = secure_filename(uploaded.filename)[:180]
    data = uploaded.read(20 * 1024 * 1024 + 1)
    uploaded.close()
    if not filename.lower().endswith(".pdf") or not data or len(data) > 20 * 1024 * 1024:
        flash("Choose a non-empty PDF document up to 20 MiB.", "error")
        return redirect(url_for("accounts.training_editor", version_id=version.id))
    actor_id, session_id = g.account.id, g.auth_session.id
    # Release the SQLite write lock while the isolated renderer works. Recheck
    # session, role policy and edit revision before any business state is changed.
    g.db.commit()
    error = None
    try:
        rendered = render_pdf(data)
    except ValueError as failure:
        error = str(failure)
        rendered = []
    g.db.expire_all()
    g.permission_revision, g.permission_policy = load_policy(g.db)
    g.account = g.db.get(UserAccount, actor_id, populate_existing=True)
    g.auth_session = g.db.get(AccountSession, session_id, populate_existing=True)
    if (not g.account or not g.auth_session or g.account.status != "active"
            or g.account.must_change_password or not account_setup_complete(g.account)
            or g.auth_session.expires_at <= now()
            or now() - g.auth_session.last_seen_at >= setting("idle_minutes") * 60):
        audit("training.access_denied", result="denied")
        abort(403)
    ensure_permission("training.manage")
    version = get(TrainingVersion, version_id)
    editable(version)
    check_revision(version)
    if error:
        audit("training.pdf_rejected", result="denied", changes={"version_id": version.id})
        flash(error, "error")
        return redirect(url_for("accounts.training_editor", version_id=version.id))
    previous = document_for(version.id)
    old_page_ids = [page.id for page in pages_for(version.id)]
    if old_page_ids:
        g.db.execute(delete(TrainingAsset).where(TrainingAsset.page_id.in_(old_page_ids)))
        g.db.execute(delete(TrainingPage).where(TrainingPage.id.in_(old_page_ids)))
    if previous:
        g.db.delete(previous)
    g.db.flush()
    document = TrainingDocument(training_version_id=version.id, filename=filename,
        page_count=len(rendered), sha256=hashlib.sha256(data).hexdigest(), data=data)
    g.db.add(document)
    g.db.flush()
    for index, content in enumerate(rendered, 1):
        page = TrainingPage(training_version_id=version.id, position=index, title=f"Page {index}",
            content=content["text"], is_required=True, document_id=document.id, document_page_number=index)
        g.db.add(page)
        g.db.flush()
        g.db.add(TrainingAsset(page_id=page.id, filename=f"page-{index:04d}.png", content_type="image/png",
            alt_text=f"{version.title}, PDF page {index} of {document.page_count}", data=content["image"]))
    version.edit_revision += 1
    event("training.pdf_uploaded", version, document_id=document.id, pages=document.page_count,
          sha256=document.sha256, edit_revision=version.edit_revision)
    from .i18n import gettext as _
    flash(_("Instruction uploaded: %(count)s pages are ready to read online.", count=document.page_count))
    return redirect(url_for("accounts.training_editor", version_id=version.id))


@bp.get("/training/documents/<int:document_id>")
@require()
def training_document(document_id):
    document = get(TrainingDocument, document_id)
    version = get(TrainingVersion, document.training_version_id)
    module = get(Training, version.training_id)
    if not can("training.manage"):
        historic = g.db.scalar(select(TrainingAttempt.id).where(TrainingAttempt.person_id == g.account.person_id,
            TrainingAttempt.training_version_id == version.id))
        if not historic and (version.status != "published" or module.status != "active"):
            abort(403)
    return send_file(io.BytesIO(document.data), mimetype="application/pdf", download_name=document.filename,
                     as_attachment=True, max_age=0)


@bp.post("/admin/training/versions/<int:version_id>/assets")
@require_permission("training.manage")
def training_asset_upload(version_id):
    version = get(TrainingVersion, version_id)
    editable(version)
    check_revision(version)
    try:
        page = get(TrainingPage, number("page_id", 1, 999999999))
        if page.training_version_id != version.id:
            abort(400)
        if page.document_id:
            abort(409, "Replace the complete draft PDF to change its pages.")
        if g.db.scalar(select(func.count()).select_from(TrainingAsset).where(TrainingAsset.page_id == page.id)) >= 16:
            raise ValueError("A page can contain at most 16 files.")
        uploaded = request.files.get("file")
        if not uploaded or not uploaded.filename:
            raise ValueError("Choose a PDF, PNG, JPEG or WebP file.")
        name = secure_filename(uploaded.filename)[:180]
        data = uploaded.read(8 * 1024 * 1024 + 1)
        uploaded.close()
        if not name or not data or len(data) > 8 * 1024 * 1024:
            raise ValueError("Files must be non-empty and at most 8 MiB.")
        alt = text_value("alt_text", 300, False)
        extension = name.rsplit(".", 1)[-1].lower()
        if extension == "pdf":
            if not re.match(rb"%PDF-[12]\.[0-9]", data) or b"%%EOF" not in data[-1024:]:
                raise ValueError("The file does not have a supported PDF format.")
            content_type = "application/pdf"
        else:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("error", Image.DecompressionBombWarning)
                    with Image.open(io.BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as picture:
                        accepted = {"PNG": ("png",), "JPEG": ("jpg", "jpeg"), "WEBP": ("webp",)}
                        if extension not in accepted[picture.format] or picture.width * picture.height > 16_000_000:
                            raise ValueError("Choose a matching PNG, JPEG or WebP image up to 16 megapixels.")
                        content_type = Image.MIME[picture.format]
                        picture.verify()
                    with Image.open(io.BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as picture:
                        picture.load()
            except (OSError, SyntaxError, UnidentifiedImageError, Image.DecompressionBombError, Image.DecompressionBombWarning):
                raise ValueError("The image could not be validated.") from None
            if not alt:
                raise ValueError("Enter an image description for accessibility.")
        asset = TrainingAsset(page_id=page.id, filename=name, content_type=content_type, alt_text=alt, data=data)
        g.db.add(asset)
        g.db.flush()
        version.edit_revision += 1
        event("training.asset_uploaded", version, page_id=page.id, asset_id=asset.id, content_type=content_type, bytes=len(data))
    except ValueError as error:
        flash(str(error), "error")
        return redirect(url_for("accounts.training_editor", version_id=version.id))
    flash("File uploaded. Published versions preserve their files unchanged.")
    return redirect(url_for("accounts.training_editor", version_id=version.id))


@bp.post("/admin/training/assets/<int:asset_id>/delete")
@require_permission("training.manage")
def training_asset_delete(asset_id):
    asset = get(TrainingAsset, asset_id)
    page = get(TrainingPage, asset.page_id)
    version = get(TrainingVersion, page.training_version_id)
    editable(version)
    if page.document_id:
        abort(409, "Replace the complete draft PDF to change its pages.")
    check_revision(version)
    version.edit_revision += 1
    g.db.delete(asset)
    event("training.asset_deleted", version, page_id=page.id, asset_id=asset.id)
    return redirect(url_for("accounts.training_editor", version_id=version.id))


@bp.get("/training/assets/<int:asset_id>")
@require()
def training_asset(asset_id):
    asset = get(TrainingAsset, asset_id)
    page = get(TrainingPage, asset.page_id)
    version = get(TrainingVersion, page.training_version_id)
    module = get(Training, version.training_id)
    if not can("training.manage"):
        historic = g.db.scalar(select(TrainingAttempt.id).where(TrainingAttempt.person_id == g.account.person_id,
            TrainingAttempt.training_version_id == version.id))
        if not historic and (version.status != "published" or module.status != "active"):
            abort(403)
    return send_file(io.BytesIO(asset.data), mimetype=asset.content_type, download_name=asset.filename,
                     as_attachment=asset.content_type == "application/pdf", max_age=0)


def assignment_for(person_id, training_id):
    return g.db.scalar(select(TrainingAssignment).where(TrainingAssignment.person_id == person_id,
                                                     TrainingAssignment.training_id == training_id))


def progress_for(attempt):
    return set(g.db.scalars(select(PageProgress.page_id).where(PageProgress.attempt_id == attempt.id)))


def available(attempt, version):
    module = get(Training, version.training_id)
    assignment = assignment_for(attempt.person_id, module.id)
    return bool(assignment and assignment.is_active and module.status == "active"
                and version.status == "published" and not attempt.completed_at)


def online_ready(attempt, version):
    return bool(attempt.reading_confirmed_at and (not version.requires_quiz or attempt.quiz_passed_at))


def complete(attempt, version):
    if version.practice_workflow and version.requires_practice:
        from .personal_instruction import latest_practice
        protocol = latest_practice(attempt.id)
        if not protocol or not protocol.staff_confirmed_at or not protocol.participant_confirmed_at:
            return
    if (attempt.completed_at or not available(attempt, version) or not online_ready(attempt, version)
            or (version.requires_practice and not attempt.practice_confirmed_at)
            or (version.requires_staff_confirmation and not (version.practice_workflow and version.requires_practice)
                and not attempt.staff_confirmed_at)):
        return
    attempt.completed_at = utc_now()
    completed_on = today()
    record = TrainingRecord(person_id=attempt.person_id, training_id=version.training_id,
        training_version_id=version.id, attempt_id=attempt.id, completion_type="digital",
        completed_on=completed_on, expires_on=completed_on + timedelta(days=version.validity_days),
        confirmed_by_account_id=attempt.staff_confirmed_by_account_id or attempt.practice_confirmed_by_account_id)
    g.db.add(record)
    g.db.flush()
    event("training.completed", version, attempt_id=attempt.id, person_id=attempt.person_id,
          record_id=record.id, expires_on=record.expires_on.isoformat())


def record_status(record):
    return "Revoked" if record.revoked_at else "Expired" if record.expires_on < today() else "Valid"


def attempt_status(attempt, version):
    if attempt.completed_at:
        return "Completed"
    if not attempt.reading_confirmed_at:
        return "Reading not yet confirmed"
    if version.requires_quiz and not attempt.quiz_passed_at:
        return "Reading confirmed · knowledge check pending"
    if version.requires_practice and not attempt.practice_confirmed_at:
        if version.practice_workflow:
            from .personal_instruction import latest_practice
            protocol = latest_practice(attempt.id)
            if protocol and protocol.staff_confirmed_at:
                return "Personal instruction documented · your confirmation pending"
            if protocol:
                return "Personal instruction in progress"
        return "Online part processed · personal instruction pending"
    if version.requires_staff_confirmation and not attempt.staff_confirmed_at:
        return "Online part processed · team confirmation pending"
    return "Online part processed"


def record_badge(record):
    from .i18n import gettext as _
    status = record_status(record)
    return {"state": status.lower(), "tone": "success" if status == "Valid" else "danger" if status == "Revoked" else "warning",
            "symbol": "✓" if status == "Valid" else "!", "label": "OK" if status == "Valid" else status,
            "detail": _("Valid through %(date)s", date=record.expires_on) if status == "Valid" else f"{_(status)} · {record.expires_on}"}


def progress_badge(attempt, version):
    from .i18n import gettext as _
    online = online_ready(attempt, version)
    return {"state": "online" if online else "pending", "tone": "online" if online else "neutral",
            "symbol": "✓" if online else "○", "label": "Online part completed" if online else "In progress",
            "detail": _(attempt_status(attempt, version))}


def list_badges(catalog, attempts, records, archived_versions=()):
    # Only recognised, currently valid records produce the green OK. They remain
    # valid when another language/version is published or a repeat is in progress.
    module_badges = {}
    attempt_badges = {}
    by_attempt = {record.attempt_id: record for record, _version in records if record.attempt_id is not None}
    for attempt, version in attempts:
        record = by_attempt.get(attempt.id)
        if record:
            attempt_badges[attempt.id] = record_badge(record)
        elif version.id in archived_versions:
            attempt_badges[attempt.id] = dict(state="archived", tone="warning", symbol="!",
                label="Archived", detail=_("This archived instruction cannot be continued."))
        else:
            attempt_badges[attempt.id] = progress_badge(attempt, version)
    for module, _versions, _assignment in catalog:
        history = [record for record, _version in records if record.training_id == module.id]
        valid = [record for record in history if record_status(record) == "Valid"]
        if valid:
            module_badges[module.id] = record_badge(max(valid, key=lambda value: (value.expires_on, value.id)))
            continue
        current = next(((attempt, version) for attempt, version in attempts
                        if version.training_id == module.id and version.status == "published"
                        and not attempt.completed_at), None)
        if current:
            module_badges[module.id] = progress_badge(*current)
        elif history:
            module_badges[module.id] = record_badge(history[0])
        else:
            module_badges[module.id] = {"state": "not_started", "tone": "neutral", "symbol": "○",
                                         "label": "Not started", "detail": ""}
    return module_badges, attempt_badges


def training_overview(person_id):
    all_modules = {module.id: module for module in g.db.scalars(select(Training).order_by(Training.code))}
    modules = [module for module in all_modules.values() if module.status == "active"]
    versions = g.db.scalars(select(TrainingVersion).where(TrainingVersion.status == "published")
        .order_by(TrainingVersion.language_code, TrainingVersion.version_number.desc())).all()
    # One current version per language; started attempts retain their original version.
    catalog = []
    for module in modules:
        languages = {}
        for version in versions:
            if version.training_id == module.id:
                languages.setdefault(version.language_code, version)
        if languages:
            ordered = sorted(languages.values(), key=lambda value: (value.language_code != "en", value.language_code))
            catalog.append((module, ordered, assignment_for(person_id, module.id)))
    attempts = g.db.execute(select(TrainingAttempt, TrainingVersion).join(TrainingVersion).where(
        TrainingAttempt.person_id == person_id).order_by(TrainingAttempt.id.desc())).all()
    records = g.db.execute(select(TrainingRecord, TrainingVersion).join(TrainingVersion).where(
        TrainingRecord.person_id == person_id).order_by(TrainingRecord.id.desc())).all()
    archive_notices = archived_instructions(person_id, all_modules, catalog, attempts, records)
    module_badges, attempt_badges = list_badges(catalog, attempts, records, archive_notices)
    resumable = {}
    for attempt, version in attempts:
        if not attempt.completed_at and version.status == "published":
            resumable.setdefault(version.training_id, attempt)
    open_training = [(module, courses, assignment) for module, courses, assignment in catalog
                     if assignment and assignment.is_active and module_badges[module.id]['state'] != 'valid']
    return dict(catalog=catalog, attempts=attempts, records=records,
                open_training=open_training,
                module_badges=module_badges, attempt_badges=attempt_badges, resumable=resumable,
                archive_notices=archive_notices)


def archived_instructions(person_id, modules, catalog, attempts, records):
    # Scope notices to personal history or assigned, previously public content.
    # An archived draft that the participant never saw must not leak its reason.
    personal = {course.id: course for _, course in [*attempts, *records]}
    assigned = g.db.scalars(select(TrainingVersion).join(TrainingAssignment,
        TrainingAssignment.training_id == TrainingVersion.training_id).where(
        TrainingAssignment.person_id == person_id,
        (TrainingVersion.published_at.is_not(None)) | (TrainingVersion.status == "published")))
    personal.update({course.id: course for course in assigned})
    current = {module.id: (courses, assignment) for module, courses, assignment in catalog}
    notices = {}
    for course in sorted(personal.values(), key=lambda item: (modules[item.training_id].code,
                                                              item.language_code, -item.version_number)):
        module = modules[course.training_id]
        if course.status != "archived" and module.status != "archived":
            continue
        choices, assignment = current.get(module.id, ([], None))
        paused = bool(assignment and not assignment.is_active)
        current_ids = {version.id for version in choices}
        completed_current = any(record.training_version_id in current_ids and record_status(record) == "Valid"
                                for record, _ in records)
        notices[course.id] = dict(course=course, module=module, choices=choices, paused=paused,
            completed_current=completed_current,
            reason=(module.archive_reason or course.archive_reason) if module.status == "archived"
                   else course.archive_reason)
    return notices


@bp.get("/training")
@require_permission("training.own")
def training_list():
    return render_template("training/list.html", **training_overview(g.account.person_id),
                           record_status=record_status, record_badge=record_badge)


@bp.post("/training/versions/<int:version_id>/start")
@require_permission("training.own")
def training_start(version_id):
    version = get(TrainingVersion, version_id)
    if version.status != "published" or get(Training, version.training_id).status != "active":
        abort(409)
    assignment = assignment_for(g.account.person_id, version.training_id)
    if assignment and not assignment.is_active:
        abort(403)
    if not assignment:
        assignment = TrainingAssignment(person_id=g.account.person_id, training_id=version.training_id,
                                        assigned_by_account_id=g.account.id)
        g.db.add(assignment)
    # Starting twice, including in parallel, resumes the same unfinished attempt.
    attempt = g.db.scalar(select(TrainingAttempt).where(TrainingAttempt.person_id == g.account.person_id,
        TrainingAttempt.training_version_id == version.id, TrainingAttempt.completed_at.is_(None)))
    if not attempt:
        attempt = TrainingAttempt(person_id=g.account.person_id, training_version_id=version.id)
        g.db.add(attempt)
        g.db.flush()
        event("training.started", version, attempt_id=attempt.id, person_id=attempt.person_id)
    return redirect(url_for("accounts.training_attempt", attempt_id=attempt.id))


def own_attempt(identifier):
    attempt = get(TrainingAttempt, identifier)
    if attempt.person_id != g.account.person_id:
        audit("training.access_denied", result="denied")
        abort(403)
    return attempt, get(TrainingVersion, attempt.training_version_id)


def gallery_response(**values):
    response = jsonify(values)
    response.vary.add("X-Instruction-Gallery")
    return response


@bp.route("/training/attempts/<int:attempt_id>", methods=["GET", "POST"])
@require_permission("training.own")
def training_attempt(attempt_id):
    attempt, version = own_attempt(attempt_id)
    pages = pages_for(version.id)
    visited = progress_for(attempt)
    def show(status=200):
        person = get(Person, attempt.person_id)
        module = get(Training, version.training_id)
        archive_notice = None
        if version.status == "archived" or module.status == "archived":
            archive_notice = training_overview(attempt.person_id)["archive_notices"].get(version.id)
        record = g.db.scalar(select(TrainingRecord).where(TrainingRecord.attempt_id == attempt.id))
        submissions = g.db.scalars(select(QuizSubmission).where(QuizSubmission.attempt_id == attempt.id)
                                  .order_by(QuizSubmission.id.desc())).all()
        return render_template("training/attempt.html", attempt=attempt, course=version, pages=pages,
            archive_notice=archive_notice,
            visited=visited, writable=available(attempt, version), record=record, record_status=record_status,
            submissions=submissions, ready=online_ready(attempt, version),
            full_name=f"{person.first_name} {person.last_name}",
            resume_page=next((p for p in pages if p.id not in visited), pages[0] if pages else None),
            all_read=all(p.id in visited for p in pages if p.is_required), document=document_for(version.id)), status
    if request.method == "POST":
        if request.form.get("action") != "reading" or request.form.getlist("confirm") != ["yes"]:
            abort(400)
        if not available(attempt, version):
            abort(409)
        if any(page.is_required and page.id not in visited for page in pages):
            abort(409, "Read and mark every required page before confirming the reading.")
        if not attempt.reading_confirmed_at:
            person = get(Person, attempt.person_id)
            entered = request.form.get("reading_name", "")
            normalize = lambda value: " ".join(unicodedata.normalize("NFKC", value).split())
            expected = normalize(f"{person.first_name} {person.last_name}")
            if (len(request.form.getlist("reading_name")) != 1 or len(entered) > 201
                    or normalize(entered).casefold() != expected.casefold()):
                flash("Enter your full name as shown in your profile to confirm the reading.", "error")
                return show(400)
            attempt.reading_confirmed_at = utc_now()
            attempt.reading_confirmed_name = normalize(entered)
            event("training.reading_confirmed", version, attempt_id=attempt.id, person_id=attempt.person_id)
            complete(attempt, version)
        return redirect(url_for("accounts.training_attempt", attempt_id=attempt.id))
    return show()


@bp.route("/training/attempts/<int:attempt_id>/pages/<int:page_id>", methods=["GET", "POST"])
@require_permission("training.own")
def training_page(attempt_id, page_id):
    attempt, version = own_attempt(attempt_id)
    page = get(TrainingPage, page_id)
    if page.training_version_id != version.id:
        abort(404)
    pages = pages_for(version.id)
    index = next(i for i, item in enumerate(pages) if item.id == page.id)
    visited = progress_for(attempt)
    gallery = request.headers.get("X-Instruction-Gallery") == "1"
    if page.document_id and any(item.id not in visited for item in pages[:index]):
        abort(409, _("Read the preceding instruction pages first."))
    if request.method == "POST":
        if not available(attempt, version):
            abort(409)
        if request.form.get("read") != "yes":
            abort(400)
        if not g.db.get(PageProgress, (attempt.id, page.id)):
            g.db.add(PageProgress(attempt_id=attempt.id, page_id=page.id))
            event("training.page_read", version, attempt_id=attempt.id, page_id=page.id, person_id=attempt.person_id)
        if gallery:
            finished = index + 1 == len(pages)
            return gallery_response(finished=finished, next_url=url_for("accounts.training_attempt", attempt_id=attempt.id)
                if finished else url_for("accounts.training_page", attempt_id=attempt.id, page_id=pages[index + 1].id))
        if page.document_id and index + 1 < len(pages):
            return redirect(url_for("accounts.training_page", attempt_id=attempt.id, page_id=pages[index + 1].id))
        return redirect(url_for("accounts.training_attempt", attempt_id=attempt.id))
    context = dict(course=version, page=page, attempt=attempt,
        assets=assets_for(page.id), writable=available(attempt, version),
        page_count=len(pages), page_number=index + 1, previous=pages[index - 1] if index else None,
        next_page=pages[index + 1] if index + 1 < len(pages) else None,
        can_browse_next=not page.document_id or all(item.id in visited for item in pages[:index + 1]),
        page_read=page.id in visited)
    if gallery:
        return gallery_response(html=render_template("training/gallery_page.html", **context),
            title=version.title, page_url=url_for("accounts.training_page", attempt_id=attempt.id, page_id=page.id),
            progress_url=url_for("accounts.training_attempt", attempt_id=attempt.id))
    response = current_app.make_response(render_template("training/page.html", **context))
    response.vary.add("X-Instruction-Gallery")
    return response


@bp.route("/training/attempts/<int:attempt_id>/quiz", methods=["GET", "POST"])
@require_permission("training.own")
def training_quiz(attempt_id):
    attempt, version = own_attempt(attempt_id)
    if not available(attempt, version) or not version.requires_quiz or not attempt.reading_confirmed_at or attempt.quiz_passed_at:
        abort(409)
    questions = questions_for(version.id)
    if request.method == "POST":
        limit("training_quiz", str(attempt.id), 20)
        accepted = {"csrf"} | {f"question_{q.id}" for q, _ in questions}
        if set(request.form) - accepted or not questions:
            abort(400)
        score = 0
        for question, options in questions:
            key = f"question_{question.id}"
            values = request.form.getlist(key)
            if len(values) != 1 or not values[0].isdecimal():
                abort(400)
            selected = next((o for o in options if o.id == int(values[0])), None)
            if selected is None:
                abort(400)
            score += bool(selected.is_correct)
        passed = score * 100 >= version.pass_percent * len(questions)
        g.db.add(QuizSubmission(attempt_id=attempt.id, correct_count=score,
                               question_count=len(questions), passed=passed))
        event("training.quiz_passed" if passed else "training.quiz_failed", version,
              attempt_id=attempt.id, person_id=attempt.person_id, correct=score, total=len(questions))
        if passed:
            attempt.quiz_passed_at = utc_now()
            complete(attempt, version)
        from .i18n import gettext as _
        flash(_("Quiz passed: %(score)s of %(total)s correct." if passed else "Quiz not passed: %(score)s of %(total)s correct.",
                score=score, total=len(questions)))
        return redirect(url_for("accounts.training_attempt", attempt_id=attempt.id))
    # Do not expose correctness flags, even as HTML attributes or hidden fields.
    visible = [{"id": q.id, "text": q.question_text,
                "options": [{"id": o.id, "text": o.answer_text} for o in options]} for q, options in questions]
    return render_template("training/quiz.html", attempt=attempt, course=version, questions=visible)


TEAM_PERMISSIONS = ("training.assign", "training.confirm_practice", "training.confirm_staff",
                    "training.record_in_person", "training.view_participants", "training.revoke")


@bp.route("/admin/accounts/<int:account_id>/training", methods=["GET", "POST"])
@require()
def training_person(account_id):
    if g.account.role == 'hiwi':
        from .privacy import hiwi_training
        return hiwi_training(account_id)
    if not any(can(key) for key in TEAM_PERMISSIONS):
        audit("training.access_denied", result="denied")
        abort(403)
    target = target_account(account_id)
    person = get(Person, target.person_id)
    if request.method == "POST":
        action = request.form.get("action", "")
        permission = {"assign": "training.assign", "pause": "training.assign",
                      "practice": "training.confirm_practice", "confirm": "training.confirm_staff",
                      "in_person": "training.record_in_person", "revoke": "training.revoke"}.get(action)
        if permission is None:
            abort(400)
        ensure_permission(permission)
        if action != "revoke" and (target.status != "active" or not account_setup_complete(target) or target.must_change_password):
            abort(409, "The participant account must be active and have completed its initial setup.")
        try:
            if action in {"assign", "pause"}:
                module = get(Training, number("training_id", 1, 999999999))
                if module.status != "active":
                    abort(409)
                if not g.db.scalar(select(TrainingVersion.id).where(TrainingVersion.training_id == module.id,
                                                                  TrainingVersion.status == "published")):
                    abort(409)
                assignment = assignment_for(person.id, module.id)
                if not assignment:
                    assignment = TrainingAssignment(person_id=person.id, training_id=module.id)
                    g.db.add(assignment)
                assignment.is_active = action == "assign"
                assignment.assigned_by_account_id, assignment.assigned_at = g.account.id, utc_now()
                event("training.assigned" if assignment.is_active else "training.access_paused", target=target.id,
                      person_id=person.id, training_id=module.id)
            elif action in {"practice", "confirm"}:
                from .personal_instruction import own_instruction_test
                if target.id == g.account.id and not (action == 'practice' and own_instruction_test(person.id)):
                    abort(403, "A second authorised person must confirm your training.")
                attempt = get(TrainingAttempt, number("attempt_id", 1, 999999999))
                version = get(TrainingVersion, attempt.training_version_id)
                if attempt.person_id != person.id:
                    abort(404)
                if version.practice_workflow and version.requires_practice:
                    abort(409, "Use the personal instruction checklist and participant confirmation.")
                if not available(attempt, version) or not online_ready(attempt, version):
                    abort(409)
                if action == "practice":
                    if not version.requires_practice or attempt.practice_confirmed_at:
                        abort(409)
                    attempt.practice_confirmed_at, attempt.practice_confirmed_by_account_id = utc_now(), g.account.id
                else:
                    if (not version.requires_staff_confirmation or attempt.staff_confirmed_at
                            or (version.requires_practice and not attempt.practice_confirmed_at)):
                        abort(409)
                    attempt.staff_confirmed_at, attempt.staff_confirmed_by_account_id = utc_now(), g.account.id
                event("training.practice_confirmed" if action == "practice" else "training.staff_confirmed", version,
                      target=target.id, attempt_id=attempt.id, person_id=person.id,
                      **({'self_instruction_test': True} if own_instruction_test(person.id) else {}))
                complete(attempt, version)
            elif action == "in_person":
                if target.id == g.account.id:
                    abort(403)
                version = get(TrainingVersion, number("version_id", 1, 999999999))
                if version.practice_workflow and version.requires_practice:
                    abort(409, "Use the personal instruction checklist and participant confirmation.")
                if version.status != "published" or get(Training, version.training_id).status != "active":
                    abort(409)
                completed = date.fromisoformat(request.form.get("completed_on", ""))
                if completed > today():
                    raise ValueError("The completion date must not be in the future.")
                if request.form.get("confirm") != "yes":
                    raise ValueError("Confirm that all conditions, including any required practice, have been met.")
                confirmation_key = request.form.get("confirmation_key", "")
                if not re.fullmatch(r"[a-f0-9]{32}", confirmation_key):
                    abort(400)
                if g.db.scalar(select(TrainingRecord.id).where(TrainingRecord.confirmation_key == confirmation_key)):
                    abort(409)
                record = TrainingRecord(person_id=person.id, training_id=version.training_id,
                    training_version_id=version.id, completion_type="in_person", completed_on=completed,
                    expires_on=completed + timedelta(days=version.validity_days), confirmed_by_account_id=g.account.id,
                    confirmation_key=confirmation_key)
                g.db.add(record)
                g.db.flush()
                event("training.in_person_recorded", version, target=target.id, person_id=person.id, record_id=record.id)
            elif action == "revoke":
                record = get(TrainingRecord, number("record_id", 1, 999999999))
                if record.person_id != person.id:
                    abort(404)
                reason = text_value("reason", 500)
                if record.revoked_at:
                    abort(409)
                record.revoked_at, record.revoked_by_account_id, record.revocation_reason = utc_now(), g.account.id, reason
                event("training_record.revoked", target=target.id, person_id=person.id, record_id=record.id)
        except (ValueError, OverflowError) as error:
            flash(str(error) if isinstance(error, ValueError) else "Choose a supported date.", "error")
            return redirect(url_for("accounts.training_person", account_id=target.id))
        flash("Training updated.")
        return redirect(url_for("accounts.training_person", account_id=target.id))
    attempts = g.db.execute(select(TrainingAttempt, TrainingVersion).join(TrainingVersion).where(
        TrainingAttempt.person_id == person.id).order_by(TrainingAttempt.id.desc())).all()
    records = g.db.execute(select(TrainingRecord, TrainingVersion).join(TrainingVersion).where(
        TrainingRecord.person_id == person.id).order_by(TrainingRecord.id.desc())).all()
    versions = g.db.scalars(select(TrainingVersion).join(Training).where(
        TrainingVersion.status == "published", Training.status == "active").order_by(TrainingVersion.title)).all()
    assignments = g.db.execute(select(TrainingAssignment, Training).join(Training).where(
        TrainingAssignment.person_id == person.id)).all()
    # Assignment is module-wide: history in any language/version excludes it
    # from the new-assignment picker, including recognised external evidence.
    from .certificate_models import Certificate
    processed = {course.training_id for _attempt, course in attempts}
    processed.update(record.training_id for record, _course in records)
    processed.update(g.db.scalars(select(TrainingVersion.training_id).join(Certificate,
        Certificate.training_version_id == TrainingVersion.id).where(Certificate.person_id == person.id,
        Certificate.review_status == 'accepted', Certificate.deleted_at.is_(None))))
    choices = {}
    for course in sorted(versions, key=lambda value: (value.language_code != target.ui_language,
            value.language_code != 'en', value.language_code, -value.version_number)):
        if course.training_id not in processed:
            choices.setdefault(course.training_id, course)
    return render_template("training/person.html", target=target, person=person, attempts=attempts,
        records=records, assignment_versions=sorted(choices.values(), key=lambda value: (value.title.casefold(), value.training_id)),
        in_person_versions=[v for v in versions if not (v.practice_workflow and v.requires_practice)],
        assignments=assignments, record_status=record_status, record_badge=record_badge,
        available=available, online_ready=online_ready, today=today(), confirmation_key=secrets.token_hex(16))

"""Explicit whole-module actions, separate from version authoring and archiving."""
import hashlib
import json
from flask import abort, flash, g, redirect, render_template, request, url_for
from sqlalchemy import select

from .accounts import bp, require_permission
from .training import get, number, event
from .training_models import Training, TrainingVersion


def lifecycle_page(module, status=200):
    versions = g.db.scalars(select(TrainingVersion).where(TrainingVersion.training_id == module.id)
        .order_by(TrainingVersion.language_code, TrainingVersion.version_number.desc())).all()
    return render_template('training/module_lifecycle.html', module=module, versions=versions,
                           version_snapshot=module_snapshot(module)), status


def module_snapshot(module):
    versions = g.db.execute(select(TrainingVersion.id, TrainingVersion.edit_revision, TrainingVersion.status)
        .where(TrainingVersion.training_id == module.id).order_by(TrainingVersion.id)).all()
    return hashlib.sha256(json.dumps([module.id, [list(row) for row in versions]]).encode()).hexdigest()


def check_module_revision(module):
    revision = number('module_revision', 1, 999999999)
    if len(request.form.getlist('module_revision')) != 1:
        abort(400)
    if revision != module.settings_revision:
        abort(409, 'The module changed. Reload and review all versions before confirming.')
    if (len(request.form.getlist('version_snapshot')) != 1
            or request.form.get('version_snapshot') != module_snapshot(module)):
        abort(409, 'The versions changed. Reload and review all versions before confirming.')


@bp.get('/admin/training/<int:training_id>/lifecycle')
@require_permission('training.manage')
def training_module_lifecycle(training_id):
    return lifecycle_page(get(Training, training_id))


@bp.post('/admin/training/<int:training_id>/reactivate')
@require_permission('training.manage')
def training_module_reactivate(training_id):
    module = get(Training, training_id)
    if module.status == 'archived':
        try:
            check_module_revision(module)
            reason = request.form.get('reactivation_reason', '').strip()
            if not reason or len(reason) > 1000 or any(ord(char) < 32 and char not in '\r\n\t' for char in reason):
                raise ValueError('Enter a reactivation reason (1–1000 characters).')
            if request.form.getlist('confirm_reactivation') != ['yes']:
                raise ValueError('Explicitly confirm reactivation after reviewing the version statuses.')
        except ValueError as error:
            flash(str(error), 'error')
            return lifecycle_page(module, 400)
        module.status = 'active'
        module.settings_revision += 1
        # Preserve the last archive reason and every individual version/record.
        event('training.reactivated', training_id=module.id, reason=reason,
              settings_revision=module.settings_revision)
        flash('Module reactivated. Published versions are available again; individually archived versions remain archived.')
    return redirect(url_for('accounts.training_module_lifecycle', training_id=module.id))

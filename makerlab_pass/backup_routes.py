"""System-admin-only backup download and explicitly confirmed full import."""
import re
import tempfile
from pathlib import Path

from flask import abort, current_app, flash, g, redirect, render_template, request, send_file, session, url_for
from werkzeug.security import check_password_hash

from .accounts import audit, bp, limit, require_permission
from .backups import export_backup, read_backup, restore_backup, safety_backup

SAFETY_NAME = re.compile(r'pre-import-[0-9]{8}T[0-9]{6}Z-[A-Za-z0-9_-]+\.zip')


@bp.get('/admin/settings/backups')
@require_permission('backups.manage')
def backup_settings():
    directory = Path(current_app.config['MAKERLAB_CONFIG']['data_dir']) / 'backups'
    files = sorted((p.name for p in directory.glob('pre-import-*.zip') if SAFETY_NAME.fullmatch(p.name)), reverse=True)[:10]
    return render_template('accounts/backups.html', safety_files=files)


@bp.post('/admin/settings/backups/export')
@require_permission('backups.manage')
def backup_export():
    limit('backup_export', str(g.account.id), 10)
    config = current_app.config['MAKERLAB_CONFIG']
    output = tempfile.TemporaryFile(dir=config['data_dir'])
    try:
        export_backup(config, output)
        output.seek(0)
        audit('backup.exported')
        response = send_file(output, mimetype='application/zip', as_attachment=True,
                             download_name='makerlab-pass-backup.zip', max_age=0)
        response.call_on_close(output.close)
        return response
    except (OSError, ValueError):
        output.close()
        flash('The backup could not be created. Check available disk space and try again.', 'error')
        return redirect(url_for('accounts.backup_settings'))


@bp.get('/admin/settings/backups/safety/<filename>')
@require_permission('backups.manage')
def backup_safety_download(filename):
    if not SAFETY_NAME.fullmatch(filename):
        abort(404)
    path = Path(current_app.config['MAKERLAB_CONFIG']['data_dir']) / 'backups' / filename
    if not path.is_file() or path.is_symlink():
        abort(404)
    audit('backup.downloaded')
    return send_file(path, mimetype='application/zip', as_attachment=True, download_name=filename, max_age=0)


@bp.post('/admin/settings/backups/import')
@require_permission('backups.manage')
def backup_import():
    limit('backup_import', str(g.account.id), 5)
    if not check_password_hash(g.account.password_hash, request.form.get('password', '')):
        audit('backup.import_denied', result='denied')
        flash('Enter your current system administrator password.', 'error')
        return redirect(url_for('accounts.backup_settings'))
    if request.form.get('confirm') != 'RESTORE' or request.form.get('replace') != 'yes':
        abort(400)
    uploaded = request.files.get('backup')
    if not uploaded or not uploaded.filename:
        abort(400)
    config = current_app.config['MAKERLAB_CONFIG']
    initiator = {'initiator_account_id': g.account.id, 'initiator_email': g.account.email_normalized}
    try:
        with read_backup(uploaded.stream, config, g.db.connection().connection.driver_connection) as (path, manifest):
            safety_backup(config)  # Must succeed before the first target mutation.
            restore_backup(g.db, path, manifest, config)
        g.account, g.auth_session = None, None
        audit('backup.imported', changes={**initiator, 'sha256': manifest['database_sha256']})
        g.db.commit()  # Success and sign-out only after the atomic import commits.
    except (OSError, ValueError) as error:
        g.db.rollback()
        flash(str(error) if isinstance(error, ValueError) else 'The backup could not be imported. Check available disk space and try again.', 'error')
        return redirect(url_for('accounts.backup_settings'))
    finally:
        uploaded.close()
    session.clear()
    flash('Backup imported. Sign in with an account from the backup. Email delivery is disabled until reviewed by a system administrator.')
    return redirect(url_for('accounts.login'))

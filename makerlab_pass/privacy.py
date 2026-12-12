"""Hiwi views expose email and training state, never another person's profile."""
from flask import abort, g, render_template, request
from sqlalchemy import select

from .accounts import can, target_account


def limited_profile(target):
    return bool(g.account and g.account.role == 'hiwi' and target.id != g.account.id)


def account_label(target, person):
    return target.email_normalized if limited_profile(target) else person.first_name + ' ' + person.last_name


def hiwi_accounts():
    from .models import UserAccount
    if set(request.args) - {'q'}:
        abort(400)
    search = request.args.get('q', '').strip()[:100]
    scopes = []
    if can('accounts.read_participants'):
        scopes.append('participant')
    if can('accounts.read_team'):
        scopes.extend(('hiwi', 'staff', 'admin'))
    term = '%' + search.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_') + '%'
    users = g.db.scalars(select(UserAccount).where(UserAccount.role.in_(scopes),
        UserAccount.email_normalized.ilike(term, escape='\\')).order_by(UserAccount.email_normalized).limit(100)).all()
    return render_template('accounts/hiwi_accounts.html', users=users, search=search)


def hiwi_training(account_id):
    from .training_models import TrainingRecord, TrainingVersion
    from .personal_instruction import personal_tasks
    if request.method != 'GET':
        abort(403)
    target = target_account(account_id)
    records = g.db.execute(select(TrainingRecord, TrainingVersion).join(TrainingVersion).where(
        TrainingRecord.person_id == target.person_id).order_by(TrainingRecord.completed_on.desc())).all()
    pending = [task for group in personal_tasks().values() for task in group if task['target'].id == target.id]
    return render_template('training/hiwi_person.html', target=target, records=records, pending=pending)

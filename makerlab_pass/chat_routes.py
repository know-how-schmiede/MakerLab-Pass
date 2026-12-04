"""Portal-only chat routes. Membership is mandatory even for system administrators."""
from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

from flask import abort, current_app, flash, g, jsonify, redirect, render_template, request, url_for
from itsdangerous import URLSafeSerializer, BadSignature
from sqlalchemy import func, select

from .accounts import bp, audit, can, require_permission, now, set_setting, limit
from .chat import (SETTINGS_KEY, settings, ready, contact_available, context_allowed, conversation_allowed,
                   member_for, message_body, uuid_value, send_message, unread_messages, close_read_episode)
from .chat_models import Conversation, ConversationMember, ChatMessage, ChatReceipt
from .certificate_models import Certificate, MailOutbox
from .models import UserAccount, Person
from .permissions import allowed
from .training_models import Training, TrainingVersion


def chat_time(value):
    return datetime.fromtimestamp(value, ZoneInfo("Europe/Berlin")).strftime("%d.%m.%Y %H:%M")


def access(identifier):
    conversation = g.db.get(Conversation, identifier)
    member = member_for(g.db, identifier, g.account.id)
    if not conversation or not member or not conversation_allowed(g.db, conversation, g.permission_policy):
        audit("chat.access_denied", result="denied", changes={"conversation_id": identifier})
        abort(403)
    return conversation, member


def display_signer():
    return URLSafeSerializer(current_app.config["SECRET_KEY"], salt="chat-display-v1")


def message_rows(conversation, member, messages):
    rows = []
    for message in messages:
        receipt = g.db.scalar(select(ChatReceipt).where(ChatReceipt.message_id == message.id))
        own = message.sender_member_id == member.id
        ticket = display_signer().dumps([g.auth_session.id, member.id, message.id]) if not own and receipt.read_at is None else ""
        rows.append({"message": message, "own": own, "read_at": receipt.read_at, "ticket": ticket})
    return rows


def unread_count(db, account, policy):
    if not account or not ready(account) or not allowed(policy, account.role, "chat.use"):
        return 0
    result = 0
    for member in db.scalars(select(ConversationMember).where(ConversationMember.account_id == account.id)):
        if conversation_allowed(db, db.get(Conversation, member.conversation_id), policy):
            result += db.scalar(select(func.count()).select_from(ChatReceipt).where(
                ChatReceipt.recipient_member_id == member.id, ChatReceipt.read_at.is_(None)))
    return result


@bp.get("/messages")
@require_permission("chat.use")
def chat_inbox():
    rows = []
    query = select(Conversation, ConversationMember).join(ConversationMember).where(
        ConversationMember.account_id == g.account.id).order_by(Conversation.last_message_at.desc(), Conversation.id.desc())
    for conversation, member in g.db.execute(query):
        if not conversation_allowed(g.db, conversation, g.permission_policy):
            continue
        other_id = conversation.contact_account_id if member.member_kind == "participant" else conversation.participant_account_id
        other = g.db.get(UserAccount, other_id)
        rows.append((conversation, g.db.get(Person, other.person_id), len(unread_messages(g.db, member.id))))
    return render_template("chat/inbox.html", rows=rows[:200], truncated=len(rows)>200, chat_time=chat_time)


def recipients():
    values = settings(g.db)
    if g.account.role == "participant":
        accounts = g.db.scalars(select(UserAccount).where(UserAccount.id.in_(values["contact_ids"]))).all()
        return [a for a in accounts if contact_available(a, g.permission_policy)]
    if can("chat.start_participant") and can("chat.contact") and g.account.id in values["contact_ids"]:
        return [a for a in g.db.scalars(select(UserAccount).where(UserAccount.role == "participant")) if ready(a)]
    return []


@bp.route("/messages/new", methods=["GET", "POST"])
@require_permission("chat.use")
def chat_new():
    choices = recipients()
    lookup = {str(a.id): a for a in choices}
    selected = request.values.get("recipient", str(choices[0].id) if choices else "")
    recipient = lookup.get(selected)
    participant = g.account if g.account.role == "participant" else recipient
    contact = recipient if g.account.role == "participant" else g.account
    contexts = []
    if recipient:
        for module in g.db.scalars(select(Training).order_by(Training.code)):
            sample = Conversation(training_id=module.id)
            if context_allowed(g.db, sample, participant, contact, g.permission_policy):
                contexts.append(("training:"+str(module.id), "Training · "+module.code))
        for certificate in g.db.scalars(select(Certificate).where(Certificate.person_id == participant.person_id,
                                                                 Certificate.deleted_at.is_(None))):
            if context_allowed(g.db, Conversation(certificate_id=certificate.id), participant, contact, g.permission_policy):
                course = g.db.get(TrainingVersion, certificate.training_version_id)
                contexts.append(("certificate:"+str(certificate.id), "Certificate · "+course.title+" · "+certificate.review_status))
    if request.method == "POST":
        if not recipient:
            abort(403)
        limit("chat_new", str(g.account.id), 15)
        try:
            key = uuid_value(request.form.get("creation_key"))
            subject = request.form.get("subject", "").strip()
            body = message_body(request.form.get("body", ""))
            if not 1 <= len(subject) <= 160 or any(ord(char)<32 for char in subject):
                raise ValueError("Enter a subject with 1–160 characters.")
            context = request.form.get("context", "")
            if context and context not in {key for key, _label in contexts}:
                abort(403)
            existing = g.db.scalar(select(Conversation).where(Conversation.created_by_account_id == g.account.id,
                                                             Conversation.creation_key == key))
            if existing:
                access(existing.id)
                first = g.db.scalar(select(ChatMessage).where(ChatMessage.conversation_id == existing.id).order_by(ChatMessage.sequence_number))
                if (existing.participant_account_id != participant.id or existing.contact_account_id != contact.id
                        or existing.subject != subject or first.body_text != body
                        or context != (f"training:{existing.training_id}" if existing.training_id else
                                       f"certificate:{existing.certificate_id}" if existing.certificate_id else "")):
                    abort(409)
                return redirect(url_for("accounts.chat_conversation", conversation_id=existing.id))
            timestamp = now()
            conversation = Conversation(participant_account_id=participant.id, contact_account_id=contact.id,
                created_by_account_id=g.account.id, creation_key=key, subject=subject, created_at=timestamp, last_message_at=timestamp)
            if context:
                kind, identifier = context.split(":")
                setattr(conversation, "training_id" if kind == "training" else "certificate_id", int(identifier))
            g.db.add(conversation)
            g.db.flush()
            members = [ConversationMember(conversation_id=conversation.id, account_id=participant.id, member_kind="participant"),
                       ConversationMember(conversation_id=conversation.id, account_id=contact.id, member_kind="contact")]
            g.db.add_all(members)
            g.db.flush()
            sender = next(m for m in members if m.account_id == g.account.id)
            message, _created = send_message(g.db, conversation, sender, key, body, timestamp)
            audit("conversation.created", changes={"conversation_id": conversation.id})
            audit("chat.message_sent", changes={"conversation_id": conversation.id, "message_id": message.id})
            return redirect(url_for("accounts.chat_conversation", conversation_id=conversation.id, _anchor=f"message-{message.id}"))
        except ValueError as error:
            flash(str(error), "error")
    return render_template("chat/new.html", recipients=[(a, g.db.get(Person, a.person_id)) for a in choices],
        recipient=recipient, contexts=contexts, creation_key=request.form.get("creation_key") or str(uuid4()))


@bp.route("/messages/<int:conversation_id>", methods=["GET", "POST"])
@require_permission("chat.use")
def chat_conversation(conversation_id):
    conversation, member = access(conversation_id)
    if request.method == "POST":
        limit("chat_send", str(g.account.id), 60)
        try:
            body = message_body(request.form.get("body", ""))
            client_id = uuid_value(request.form.get("client_message_id"))
            message, created = send_message(g.db, conversation, member, client_id, body, now())
        except ValueError as error:
            if request.headers.get("Accept") == "application/json":
                return jsonify(error=str(error)), 400
            flash(str(error), "error")
            return redirect(url_for("accounts.chat_conversation", conversation_id=conversation.id))
        if created:
            audit("chat.message_sent", changes={"conversation_id": conversation.id, "message_id": message.id})
        if request.headers.get("Accept") == "application/json":
            return jsonify(message_id=message.id, sequence=message.sequence_number, client_message_id=str(uuid4()))
        return redirect(url_for("accounts.chat_conversation", conversation_id=conversation.id, _anchor=f"message-{message.id}"))
    query = select(ChatMessage).where(ChatMessage.conversation_id == conversation.id)
    focus = request.args.get("focus")
    before = request.args.get("before")
    try:
        if before:
            query = query.where(ChatMessage.sequence_number < int(before))
            messages = list(reversed(g.db.scalars(query.order_by(ChatMessage.sequence_number.desc()).limit(50)).all()))
        else:
            focus_message = g.db.get(ChatMessage, int(focus)) if focus else None
            if focus and (not focus_message or focus_message.conversation_id != conversation.id):
                abort(404)
            pending = unread_messages(g.db, member.id)
            focus_message = focus_message or (pending[0] if pending else None)
            if focus_message:
                messages = g.db.scalars(query.where(ChatMessage.sequence_number >= max(1,focus_message.sequence_number-5))
                    .order_by(ChatMessage.sequence_number).limit(50)).all()
            else:
                messages = list(reversed(g.db.scalars(query.order_by(ChatMessage.sequence_number.desc()).limit(50)).all()))
    except ValueError:
        abort(400)
    other_id = conversation.contact_account_id if member.member_kind == "participant" else conversation.participant_account_id
    other = g.db.get(UserAccount, other_id)
    context_label, context_url = "", ""
    if conversation.training_id:
        context_label = "Training · " + g.db.get(Training, conversation.training_id).code
        context_url = (url_for("accounts.training_list", _anchor=f"training-{conversation.training_id}")
            if member.member_kind == "participant" else url_for("accounts.training_person", account_id=conversation.participant_account_id))
    elif conversation.certificate_id:
        context_label = f"Certificate #{conversation.certificate_id}"
        context_url = url_for("accounts.certificate_file" if member.member_kind == "participant" else "accounts.certificate_review",
                              certificate_id=conversation.certificate_id)
    return render_template("chat/conversation.html", conversation=conversation, member=member,
        context_label=context_label, context_url=context_url,
        other=g.db.get(Person, other.person_id), rows=message_rows(conversation,member,messages), chat_time=chat_time,
        client_message_id=str(uuid4()), first_sequence=messages[0].sequence_number if messages else 0,
        last_sequence=messages[-1].sequence_number if messages else 0)


@bp.get("/messages/<int:conversation_id>/updates")
@require_permission("chat.use")
def chat_updates(conversation_id):
    conversation, member = access(conversation_id)
    try:
        after = int(request.args.get("after", "0"))
        if after < 0:
            raise ValueError()
    except ValueError:
        abort(400)
    messages = g.db.scalars(select(ChatMessage).where(ChatMessage.conversation_id == conversation.id,
        ChatMessage.sequence_number > after).order_by(ChatMessage.sequence_number).limit(50)).all()
    rows = message_rows(conversation, member, messages)
    own_reads = g.db.execute(select(ChatMessage.id, ChatReceipt.read_at).join(ChatReceipt).where(
        ChatMessage.conversation_id == conversation.id, ChatMessage.sender_member_id == member.id,
        ChatReceipt.read_at.is_not(None), ChatMessage.sequence_number <= after).order_by(ChatMessage.sequence_number.desc()).limit(200)).all()
    return jsonify(html=render_template("chat/messages.html",rows=rows,chat_time=chat_time),
        last_sequence=messages[-1].sequence_number if messages else after,
        read_ids=[identifier for identifier, _read in own_reads], has_more=len(messages)==50,
        unread=unread_count(g.db,g.account,g.permission_policy))


@bp.post("/messages/<int:conversation_id>/read")
@require_permission("chat.use")
def chat_read(conversation_id):
    conversation, member = access(conversation_id)
    data = request.get_json(silent=True)
    if (not isinstance(data,dict) or data.get("visible") is not True or data.get("focused") is not True
            or not isinstance(data.get("receipts"),list) or not 1 <= len(data["receipts"]) <= 50):
        abort(400)
    validated = []
    for item in data["receipts"]:
        try:
            if not isinstance(item,dict) or type(item.get("id")) is not int or not isinstance(item.get("ticket"),str):
                abort(400)
            identifier = item["id"]
            if display_signer().loads(item.get("ticket","")) != [g.auth_session.id,member.id,identifier]:
                abort(403)
        except BadSignature:
            abort(403)
        message = g.db.get(ChatMessage,identifier)
        receipt = g.db.get(ChatReceipt,(identifier,member.id))
        if not message or message.conversation_id != conversation.id or not receipt:
            abort(403)
        validated.append(receipt)
    changed = []
    for receipt in validated:
        if receipt.read_at is None:
            receipt.read_at = now()
            changed.append(receipt.message_id)
    close_read_episode(g.db,member,now())
    if changed:
        audit("chat.message_read",changes={"conversation_id":conversation.id,"message_ids":changed})
    return jsonify(read_ids=[r.message_id for r in validated],unread=unread_count(g.db,g.account,g.permission_policy))


@bp.get("/messages/unread")
@require_permission("chat.use")
def chat_unread():
    return jsonify(unread=unread_count(g.db,g.account,g.permission_policy))


@bp.post("/messages/activity")
@require_permission("chat.use")
def chat_activity():
    return jsonify(active=True)


@bp.route("/admin/settings/chat",methods=["GET","POST"])
@require_permission("chat.settings")
def chat_settings():
    values = settings(g.db)
    contacts = [a for a in g.db.scalars(select(UserAccount)) if contact_available(a,g.permission_policy)]
    if request.method == "POST":
        try:
            revision = int(request.form.get("revision",""))
            delay = int(request.form.get("unread_delay_minutes",""))
            identifiers = [int(value) for value in request.form.getlist("contact_ids")]
            if revision != values["revision"]:
                abort(409)
            if not 1 <= delay <= 10080 or not set(identifiers) <= {a.id for a in contacts}:
                raise ValueError()
        except ValueError:
            flash("Choose available contacts and a delay between 1 and 10080 minutes.","error")
        else:
            mail_enabled = request.form.get("mail_enabled") == "yes"
            for item in g.db.scalars(select(MailOutbox).where(MailOutbox.template_key == "chat",
                                                             MailOutbox.status.in_(["queued", "sending"]))):
                if not mail_enabled:
                    item.status, item.lease_token, item.lease_until = "cancelled", None, 0
                elif item.status == "queued":
                    item.next_attempt_at = 0
            set_setting(SETTINGS_KEY,{"revision":revision+1,"contact_ids":sorted(set(identifiers)),
                "unread_delay_minutes":delay,"mail_enabled":mail_enabled})
            audit("chat_notification_settings.changed",changes={"revision":revision+1,"contact_ids":sorted(set(identifiers)),
                "unread_delay_minutes":delay,"mail_enabled":request.form.get("mail_enabled")=="yes"})
            flash("Chat settings saved. Existing conversations keep their members; new requests use the selected contacts.")
        return redirect(url_for("accounts.chat_settings"))
    return render_template("chat/settings.html",values=values,contacts=[(a,g.db.get(Person,a.person_id)) for a in contacts])

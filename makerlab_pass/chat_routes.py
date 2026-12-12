"""Portal-only personal chat and shared team inbox."""
from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo
from flask import abort, current_app, flash, g, jsonify, redirect, render_template, request, url_for
from itsdangerous import URLSafeSerializer, BadSignature
from sqlalchemy import func, select

from .accounts import bp, audit, can, require_permission, now, set_setting, limit, account_scope_permission
from .chat import (SETTINGS_KEY, settings, ready, contact_available, conversation_allowed,
                   member_for, message_body, uuid_value, send_message, unread_messages, close_read_episode,
                   can_start_team_chat, next_conversation_id, erase_history, receipt_time,
                   unread_condition, unread_count_for)
from .chat_models import Conversation, ConversationMember, ChatMessage, ChatReceipt, ChatReaderReceipt
from .certificate_models import MailOutbox
from .models import UserAccount, Person
from .profile_media import avatar_view
from .permissions import allowed


def chat_time(value):
    return datetime.fromtimestamp(value, ZoneInfo("Europe/Berlin")).strftime("%d.%m.%Y %H:%M")


def team_mode():
    return contact_available(g.account, g.permission_policy) and request.args.get("scope") != "own"


def access(identifier):
    conversation = g.db.get(Conversation, identifier)
    if conversation and conversation.merged_into_id:
        conversation = g.db.get(Conversation, conversation.merged_into_id)
    team = bool(conversation and (conversation.participant_account_id != g.account.id or request.args.get("team") == "1"))
    if not conversation or not conversation_allowed(g.db, conversation, g.permission_policy, g.account, team=team):
        audit("chat.access_denied", result="denied", changes={"conversation_id": identifier})
        abort(403)
    return conversation, member_for(g.db, conversation.id, g.account.id, team=team)


def display_signer():
    # Session integer IDs may be reused after logout. Bind display proofs to
    # the actual session nonce as well as the current account, without exposing it.
    return URLSafeSerializer(current_app.config["SECRET_KEY"], salt="chat-display-v4:" + g.auth_session.session_digest)


def message_rows(conversation, member, messages):
    from .privacy import account_label
    rows = []
    system_member = member_for(g.db, conversation.id, team=True)
    for message in messages:
        read_at = receipt_time(g.db, message, member, g.account.id)
        own = message.sender_member_id == member.id
        ticket = display_signer().dumps([g.auth_session.id, g.account.id, conversation.id, member.id, message.id]) if not own and read_at is None else ""
        read_label = ("Read by you" if member.member_kind == "contact" else "Read by a team member") if message.individual_team_reads else ("Read" if message.sender_member_id == system_member.id else "Read by team")
        actor = g.db.get(UserAccount, message.sender_account_id)
        person = g.db.get(Person, actor.person_id)
        legacy = g.db.get(Conversation, message.legacy_conversation_id) if message.legacy_conversation_id else None
        rows.append(dict(message=message, own=own, system=message.sender_member_id == system_member.id,
            avatar=avatar_view(actor, person),
            author=account_label(actor, person), read_at=read_at, ticket=ticket, read_label=read_label,
            legacy_subject=legacy.subject if legacy else ""))
    return rows


def unread_count(db, account, policy):
    return unread_state(db, account, policy)["unread"]


def unread_state(db, account, policy):
    counts = dict(unread=0, unread_own=0, unread_team=0)
    if not ready(account) or not allowed(policy, account.role, "chat.use"):
        return counts
    for conversation in db.scalars(select(Conversation).where(Conversation.merged_into_id.is_(None))):
        own = conversation.participant_account_id == account.id
        if conversation_allowed(db, conversation, policy, account, team=not own):
            member = member_for(db, conversation.id, account.id, team=not own)
            count = unread_count_for(db, member.id, account.id)
            counts["unread"] += count
            counts["unread_own" if own else "unread_team"] += count
    return counts


def sidebar(team, selected=None):
    from .privacy import account_label
    entries = []
    search = request.args.get("q", "").strip()[:100]
    query = select(Conversation).where(Conversation.merged_into_id.is_(None)).order_by(
        Conversation.last_message_at.desc(), Conversation.id.desc())
    for conversation in g.db.scalars(query):
        if not team and conversation.participant_account_id != g.account.id:
            continue
        if not conversation_allowed(g.db, conversation, g.permission_policy, g.account, team=team):
            continue
        owner = g.db.get(UserAccount, conversation.participant_account_id)
        person = g.db.get(Person, owner.person_id)
        name = account_label(owner, person) if team else "MakerLab"
        if search and search.casefold() not in name.casefold():
            continue
        member = member_for(g.db, conversation.id, g.account.id, team=team)
        entries.append(dict(conversation=conversation, name=name, avatar=avatar_view(owner, person) if team else avatar_view(None),
            unread=unread_count_for(g.db, member.id, g.account.id),
            selected=conversation.id == selected, url=url_for("accounts.chat_conversation", conversation_id=conversation.id,
                **({"team": "1"} if team else {}))))
    return entries


def workspace(conversation=None, member=None, recipient=None, messages=(), **extra):
    from .privacy import account_label
    team = member.member_kind == "contact" if member else team_mode()
    title = "MakerLab"
    heading_avatar = avatar_view(None)
    if team and (recipient or conversation):
        owner = recipient or g.db.get(UserAccount, conversation.participant_account_id)
        person = g.db.get(Person, owner.person_id)
        title = account_label(owner, person)
        heading_avatar = avatar_view(owner, person)
    return render_template("chat/workspace.html", conversation=conversation, member=member, recipient=recipient,
        history_revision=(g.db.get(UserAccount, conversation.participant_account_id) if conversation else recipient).chat_revision
                         if conversation or recipient else None,
        can_delete_chat=bool(conversation and (member.member_kind == "participant" or can("chat.delete_team"))),
        team=team, team_available=contact_available(g.account, g.permission_policy), chat_title=title, heading_avatar=heading_avatar,
        entries=sidebar(team, conversation.id if conversation else None), rows=message_rows(conversation, member, messages) if member else [],
        client_message_id=str(uuid4()), chat_time=chat_time, first_sequence=messages[0].sequence_number if messages else 0,
        last_sequence=messages[-1].sequence_number if messages else 0, **extra)


@bp.get("/messages")
@require_permission("chat.use")
def chat_inbox():
    if not team_mode():
        conversation = g.db.scalar(select(Conversation).where(Conversation.participant_account_id == g.account.id,
                                                              Conversation.merged_into_id.is_(None)))
        if conversation:
            return redirect(url_for("accounts.chat_conversation", conversation_id=conversation.id))
        return workspace(recipient=g.account)
    return workspace()


@bp.route("/messages/new", methods=["GET", "POST"])
@require_permission("chat.use")
def chat_new():
    team = team_mode()
    candidates = []
    recipient = g.account
    if team:
        if not can("chat.start_participant"):
            abort(403)
        candidates = [a for a in g.db.scalars(select(UserAccount))
                      if can_start_team_chat(g.account, a, g.permission_policy)]
        recipient = next((a for a in candidates if str(a.id) == request.values.get("recipient")), None)
    elif request.values.get("recipient") and request.values["recipient"] != str(g.account.id):
        abort(403)
    if request.method == "POST":
        if not recipient:
            abort(403)
        if request.form.get("history_revision") != str(recipient.chat_revision):
            return render_template("chat/stale.html"), 409
        limit("chat_new", str(g.account.id), 15)
        try:
            key = uuid_value(request.form.get("client_message_id"))
            body = message_body(request.form.get("body", ""))
            conversation = g.db.scalar(select(Conversation).where(Conversation.participant_account_id == recipient.id,
                                                                Conversation.merged_into_id.is_(None)))
            if not conversation:
                timestamp = now()
                conversation = Conversation(id=next_conversation_id(g.db), participant_account_id=recipient.id, created_by_account_id=g.account.id,
                    creation_key=key, subject="MakerLab", created_at=timestamp, last_message_at=timestamp)
                g.db.add(conversation); g.db.flush()
                g.db.add_all([ConversationMember(conversation_id=conversation.id, account_id=recipient.id, member_kind="participant"),
                              ConversationMember(conversation_id=conversation.id, account_id=None, member_kind="contact")])
                g.db.flush()
                audit("conversation.created", changes={"conversation_id":conversation.id})
            member = member_for(g.db, conversation.id, g.account.id, team=team)
            message, created = send_message(g.db, conversation, member, key, body, now(), g.account.id)
            if created:
                audit("chat.message_sent", changes={"conversation_id":conversation.id,"message_id":message.id})
            return redirect(url_for("accounts.chat_conversation", conversation_id=conversation.id, **({"team":"1"} if team else {})))
        except ValueError as error:
            flash(str(error), "error")
    if recipient:
        existing = g.db.scalar(select(Conversation).where(Conversation.participant_account_id == recipient.id,
                                                        Conversation.merged_into_id.is_(None)))
        if existing and request.method == "GET":
            return redirect(url_for("accounts.chat_conversation", conversation_id=existing.id, **({"team":"1"} if team else {})))
    return workspace(recipient=recipient, candidates=[(a,g.db.get(Person,a.person_id)) for a in candidates], choosing=team and not recipient)


@bp.route("/messages/<int:conversation_id>", methods=["GET", "POST"])
@require_permission("chat.use")
def chat_conversation(conversation_id):
    conversation, member = access(conversation_id)
    if request.method == "POST":
        limit("chat_send", str(g.account.id), 60)
        try:
            body = message_body(request.form.get("body", ""))
            message, created = send_message(g.db, conversation, member, uuid_value(request.form.get("client_message_id")), body, now(), g.account.id)
        except ValueError as error:
            if request.headers.get("Accept") == "application/json":
                return jsonify(error=str(error)),400
            flash(str(error), "error")
            return redirect(url_for("accounts.chat_conversation", conversation_id=conversation.id,
                **({"team":"1"} if member.member_kind == "contact" else {})))
        if created:
            audit("chat.message_sent", changes={"conversation_id":conversation.id,"message_id":message.id})
        if request.headers.get("Accept") == "application/json":
            return jsonify(message_id=message.id, sequence=message.sequence_number, client_message_id=str(uuid4()))
        return redirect(url_for("accounts.chat_conversation", conversation_id=conversation.id,
            **({"team":"1"} if member.member_kind == "contact" else {})))
    query = select(ChatMessage).where(ChatMessage.conversation_id == conversation.id)
    try:
        if request.args.get("before"):
            messages = list(reversed(g.db.scalars(query.where(ChatMessage.sequence_number < int(request.args["before"]))
                                                .order_by(ChatMessage.sequence_number.desc()).limit(50)).all()))
        else:
            focus = request.args.get("focus")
            first = g.db.get(ChatMessage,int(focus)) if focus else None
            if focus and (not first or first.conversation_id != conversation.id):
                abort(404)
            pending = unread_messages(g.db,member.id,g.account.id)
            first = first or (pending[0] if pending else None)
            messages = (g.db.scalars(query.where(ChatMessage.sequence_number >= max(1,first.sequence_number-5))
                .order_by(ChatMessage.sequence_number).limit(50)).all() if first else
                list(reversed(g.db.scalars(query.order_by(ChatMessage.sequence_number.desc()).limit(50)).all())))
    except ValueError:
        abort(400)
    return workspace(conversation,member,messages=messages)


@bp.route("/messages/<int:conversation_id>/delete", methods=["GET", "POST"])
@require_permission("chat.use")
def chat_delete(conversation_id):
    conversation, member = access(conversation_id)
    team = member.member_kind == "contact"
    if team and not can("chat.delete_team"):
        audit("chat.deletion_denied", result="denied", changes={"conversation_id":conversation.id})
        abort(403)
    last_sequence = g.db.scalar(select(func.max(ChatMessage.sequence_number)).where(
        ChatMessage.conversation_id == conversation.id)) or 0
    count = g.db.scalar(select(func.count()).select_from(ChatMessage).where(ChatMessage.conversation_id == conversation.id))
    owner = g.db.get(UserAccount, conversation.participant_account_id)
    if request.method == "POST":
        if request.form.get("confirm") != "yes":
            abort(400)
        if (request.form.get("history_revision") != str(owner.chat_revision)
                or request.form.get("last_sequence") != str(last_sequence)):
            flash("New messages arrived. Review the current history before deleting it.", "error")
            return render_template("chat/delete.html", conversation=conversation, team=team, count=count,
                                   history_owner=g.db.get(Person, owner.person_id), history_email=owner.email_normalized,
                                   history_revision=owner.chat_revision, last_sequence=last_sequence), 409
        identifier, owner_id = conversation.id, owner.id
        removed = erase_history(g.db, conversation)
        audit("chat.history_deleted", owner_id,
              changes={"conversation_id":identifier, "message_count":removed, "side":"team" if team else "user"})
        flash("Chat history permanently deleted for the user and the MakerLab team.")
        return redirect(url_for("accounts.chat_inbox", **({} if team else {"scope":"own"})))
    return render_template("chat/delete.html", conversation=conversation, team=team, count=count,
                           history_owner=g.db.get(Person, owner.person_id), history_email=owner.email_normalized,
                           history_revision=owner.chat_revision, last_sequence=last_sequence)


@bp.get("/messages/<int:conversation_id>/updates")
@require_permission("chat.use")
def chat_updates(conversation_id):
    conversation, member = access(conversation_id)
    try:
        after = int(request.args.get("after","0"))
        if after < 0: raise ValueError()
    except ValueError:
        abort(400)
    messages = g.db.scalars(select(ChatMessage).where(ChatMessage.conversation_id == conversation.id,
        ChatMessage.sequence_number > after).order_by(ChatMessage.sequence_number).limit(50)).all()
    read_condition = ~unread_condition(g.account.id) if member.member_kind == "contact" else ChatReceipt.read_at.is_not(None)
    reads = g.db.scalars(select(ChatMessage.id).join(ChatReceipt).where(ChatMessage.conversation_id == conversation.id,
        ChatMessage.sequence_number <= after, read_condition).order_by(ChatMessage.sequence_number.desc()).limit(200)).all()
    return jsonify(html=render_template("chat/messages.html",rows=message_rows(conversation,member,messages),chat_time=chat_time),
        last_sequence=messages[-1].sequence_number if messages else after,read_ids=reads,has_more=len(messages)==50,
        **unread_state(g.db,g.account,g.permission_policy),conversation_unread=len(unread_messages(g.db,member.id,g.account.id)))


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
            if not isinstance(item,dict) or type(item.get("id")) is not int or not isinstance(item.get("ticket"),str): abort(400)
            identifier = item["id"]
            if display_signer().loads(item["ticket"]) != [g.auth_session.id,g.account.id,conversation.id,member.id,identifier]: abort(403)
        except BadSignature:
            abort(403)
        message = g.db.get(ChatMessage,identifier)
        receipt = g.db.get(ChatReceipt,(identifier,member.id))
        if not message or message.conversation_id != conversation.id or not receipt: abort(403)
        validated.append(receipt)
    changed = []
    for receipt in validated:
        message = g.db.get(ChatMessage, receipt.message_id)
        if message.individual_team_reads and member.member_kind == "contact":
            if not g.db.get(ChatReaderReceipt, (message.id, g.account.id)):
                g.db.add(ChatReaderReceipt(message_id=message.id, account_id=g.account.id, read_at=now()))
                changed.append(message.id)
            # Aggregate delivery only means at least one other team member read
            # the message. It is never another reader's personal receipt.
            if receipt.read_at is None and g.account.id != message.sender_account_id:
                receipt.read_at, receipt.read_by_account_id = now(), g.account.id
            continue
        if receipt.read_at is None:
            receipt.read_at,receipt.read_by_account_id = now(),g.account.id
            changed.append(receipt.message_id)
    close_read_episode(g.db,member,now())
    if changed: audit("chat.message_read",changes={"conversation_id":conversation.id,"message_ids":changed})
    return jsonify(read_ids=[r.message_id for r in validated],**unread_state(g.db,g.account,g.permission_policy),
                   conversation_unread=len(unread_messages(g.db,member.id,g.account.id)))


@bp.get("/messages/unread")
@require_permission("chat.use")
def chat_unread():
    return jsonify(**unread_state(g.db,g.account,g.permission_policy))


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
            if revision != values["revision"]: abort(409)
            if not 1 <= delay <= 10080 or not set(identifiers) <= {a.id for a in contacts}: raise ValueError()
        except ValueError:
            flash("Choose available team recipients and a delay between 1 and 10080 minutes.","error")
        else:
            mail_enabled = request.form.get("mail_enabled") == "yes"
            for item in g.db.scalars(select(MailOutbox).where(MailOutbox.template_key == "chat",MailOutbox.status.in_(["queued","sending"]))):
                if not mail_enabled: item.status,item.lease_token,item.lease_until = "cancelled",None,0
                elif item.status == "queued": item.next_attempt_at = 0
            set_setting(SETTINGS_KEY,dict(revision=revision+1,contact_ids=sorted(set(identifiers)),unread_delay_minutes=delay,mail_enabled=mail_enabled))
            audit("chat_notification_settings.changed",changes={"revision":revision+1,"contact_ids":sorted(set(identifiers)),
                "unread_delay_minutes":delay,"mail_enabled":mail_enabled})
            flash("Chat notification settings saved. Team inbox access is controlled by Permissions.")
        return redirect(url_for("accounts.chat_settings"))
    return render_template("chat/settings.html",values=values,contacts=[(a,g.db.get(Person,a.person_id)) for a in contacts])

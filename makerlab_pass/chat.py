"""One persistent thread per account; authorized staff share the system side."""
import json
import time
from uuid import UUID
from sqlalchemy import and_, delete, exists, func, or_, select
from sqlalchemy.orm import Session

from .accounts import account_setup_complete, account_scope_permission
from .chat_models import Conversation, ConversationMember, ChatMessage, ChatReceipt, ChatReaderReceipt, ChatNotificationJob, ChatIdSequence
from .certificate_models import MailOutbox
from .models import AuditEvent, UserAccount
from .notifications import effective_mail, queue, read_setting
from .permissions import allowed, load_policy

SETTINGS_KEY = "chat_settings"
DEFAULT_SETTINGS = {"revision": 0, "contact_ids": [], "mail_enabled": False, "unread_delay_minutes": 60}


def settings(db):
    return read_setting(db, SETTINGS_KEY, DEFAULT_SETTINGS.copy())


def ready(account):
    return bool(account and account.status == "active" and account_setup_complete(account) and not account.must_change_password)


def contact_available(account, policy):
    return ready(account) and account.role != "participant" and allowed(policy, account.role, "chat.contact")


def team_chat_unavailable_reason(account, target, policy):
    """UI explanation and server eligibility share the same checks."""
    if not account or not target:
        return "Chat unavailable."
    if target.id == account.id:
        return "Own account: use Messages for your personal chat."
    if (not contact_available(account, policy) or not allowed(policy, account.role, "chat.use")
            or not allowed(policy, account.role, "chat.start_participant")):
        return "No permission to start team chats."
    if not allowed(policy, account.role, account_scope_permission(target)):
        return "No permission to chat with this account."
    if target.status == "blocked":
        return "Chat unavailable: account blocked."
    if target.status != "active":
        return "Chat unavailable: account approval pending."
    if not account_setup_complete(target):
        return "Chat unavailable: email confirmation pending."
    if target.must_change_password:
        return "Chat unavailable: initial password must be changed first."
    if not allowed(policy, target.role, "chat.use"):
        return "Chat is not enabled for this account."
    return None


def can_start_team_chat(account, target, policy):
    return team_chat_unavailable_reason(account, target, policy) is None


def next_conversation_id(db):
    # Portal mutations already hold SQLite's immediate transaction lock.
    counter = db.get(ChatIdSequence, 1)
    value = max(counter.next_conversation_id, (db.scalar(select(func.max(Conversation.id))) or 0) + 1)
    counter.next_conversation_id = value + 1
    return value


def erase_history(db, conversation):
    """Remove a thread and its merged aliases, in dependency order, atomically."""
    tree = select(Conversation.id).where(Conversation.id == conversation.id).cte(recursive=True)
    tree = tree.union(select(Conversation.id).where(Conversation.merged_into_id == tree.c.id))
    identifiers = list(db.scalars(select(tree.c.id)))
    members = select(ConversationMember.id).where(ConversationMember.conversation_id.in_(identifiers))
    messages = select(ChatMessage.id).where(ChatMessage.conversation_id.in_(identifiers))
    jobs = or_(ChatNotificationJob.recipient_member_id.in_(members),
               ChatNotificationJob.first_unread_message_id.in_(messages))
    outbox_ids = list(db.scalars(select(ChatNotificationJob.outbox_id).where(jobs)))
    count = db.scalar(select(func.count()).select_from(ChatMessage).where(ChatMessage.conversation_id.in_(identifiers)))
    db.execute(delete(ChatNotificationJob).where(jobs))
    if outbox_ids:
        db.execute(delete(MailOutbox).where(MailOutbox.id.in_(outbox_ids), MailOutbox.template_key == "chat"))
    db.execute(delete(ChatReaderReceipt).where(ChatReaderReceipt.message_id.in_(messages)))
    db.execute(delete(ChatReceipt).where(ChatReceipt.message_id.in_(messages)))
    db.execute(delete(ChatMessage).where(ChatMessage.conversation_id.in_(identifiers)))
    db.execute(delete(ConversationMember).where(ConversationMember.conversation_id.in_(identifiers)))
    db.get(UserAccount, conversation.participant_account_id).chat_revision += 1
    # Reserve any imported aliases as well, even if they exceed the current counter.
    counter = db.get(ChatIdSequence, 1)
    counter.next_conversation_id = max(counter.next_conversation_id, max(identifiers) + 1)
    db.execute(delete(Conversation).where(Conversation.id.in_(identifiers)))
    return count


def conversation_allowed(db, conversation, policy, account=None, team=False):
    owner = db.get(UserAccount, conversation.participant_account_id)
    if not ready(owner) or conversation.merged_into_id or not allowed(policy, owner.role, "chat.use"):
        return False
    if account is None:
        return True
    return (contact_available(account, policy) and allowed(policy, account.role, account_scope_permission(owner))
            if team else account.id == owner.id and ready(account))


def member_for(db, conversation_id, account_id=None, *, team=False):
    query = select(ConversationMember).where(ConversationMember.conversation_id == conversation_id)
    return db.scalar(query.where(ConversationMember.member_kind == "contact")) if team else db.scalar(
        query.where(ConversationMember.member_kind == "participant", ConversationMember.account_id == account_id))


def unread_condition(reader_id):
    personally_read = exists().where(ChatReaderReceipt.message_id == ChatMessage.id,
                                     ChatReaderReceipt.account_id == reader_id)
    return or_(and_(ChatMessage.individual_team_reads.is_(True), ~personally_read),
               and_(ChatMessage.individual_team_reads.is_(False), ChatReceipt.read_at.is_(None)))


def unread_count_for(db, member_id, reader_id):
    return db.scalar(select(func.count()).select_from(ChatMessage).join(ChatReceipt,
        ChatReceipt.message_id == ChatMessage.id).where(ChatReceipt.recipient_member_id == member_id,
                                                       unread_condition(reader_id)))


def unread_messages(db, member_id, reader_id=None):
    query = select(ChatMessage).join(ChatReceipt, ChatReceipt.message_id == ChatMessage.id).where(
        ChatReceipt.recipient_member_id == member_id)
    if reader_id is not None:
        return db.scalars(query.where(unread_condition(reader_id))
            .order_by(ChatMessage.sequence_number)).all()
    # Keep an episode open while any eligible recipient still has an unread
    # individual message, regardless of another reader's acknowledgement.
    candidates = db.scalars(query.where(or_(ChatMessage.individual_team_reads.is_(True),
        ChatReceipt.read_at.is_(None))).order_by(ChatMessage.sequence_number)).all()
    if not any(message.individual_team_reads for message in candidates):
        return candidates
    member = db.get(ConversationMember, member_id)
    conversation = db.get(Conversation, member.conversation_id)
    _, policy = load_policy(db)
    readers = {account.id for account in db.scalars(select(UserAccount))
               if account.id != conversation.participant_account_id
               and conversation_allowed(db, conversation, policy, account, team=True)}
    read_by = {}
    for message_id, account_id in db.execute(select(ChatReaderReceipt.message_id, ChatReaderReceipt.account_id)
            .where(ChatReaderReceipt.message_id.in_([message.id for message in candidates]))):
        read_by.setdefault(message_id, set()).add(account_id)
    return [message for message in candidates if not message.individual_team_reads
            or readers - read_by.get(message.id, set())]


def receipt_time(db, message, member, reader_id):
    if message.individual_team_reads and member.member_kind == "contact":
        receipt = db.get(ChatReaderReceipt, (message.id, reader_id))
    else:
        receipt = db.scalar(select(ChatReceipt).where(ChatReceipt.message_id == message.id))
    return receipt.read_at if receipt else None


def uuid_value(value):
    try:
        return str(UUID(value))
    except (ValueError, AttributeError, TypeError):
        raise ValueError("Reload the chat and try again.") from None


def message_body(value):
    value = value.strip()
    if (not 1 <= len(value) <= 4000 or len(value.encode("utf-8")) > 16000
            or any(ord(char) < 32 and char not in "\n\r\t" for char in value)):
        raise ValueError("Enter a text message with 1–4000 characters.")
    return value.replace("\r\n", "\n").replace("\r", "\n")


def send_message(db, conversation, sender, client_id, body, timestamp, actor_id):
    previous = db.scalar(select(ChatMessage).where(ChatMessage.sender_member_id == sender.id,
        ChatMessage.sender_account_id == actor_id, ChatMessage.client_message_id == client_id))
    if previous:
        if previous.body_text != body:
            raise ValueError("This send reference was already used. Reload before sending different text.")
        return previous, False
    recipient = db.scalar(select(ConversationMember).where(ConversationMember.conversation_id == conversation.id,
                                                          ConversationMember.id != sender.id))
    if not unread_messages(db, recipient.id):
        recipient.episode_number += 1
    sequence = (db.scalar(select(func.max(ChatMessage.sequence_number)).where(
        ChatMessage.conversation_id == conversation.id)) or 0) + 1
    message = ChatMessage(conversation_id=conversation.id, sequence_number=sequence,
        sender_member_id=sender.id, sender_account_id=actor_id, client_message_id=client_id, body_text=body, sent_at=timestamp,
        individual_team_reads=recipient.member_kind == "contact" and db.get(UserAccount, actor_id).role in {"admin", "system_admin"})
    db.add(message)
    db.flush()
    db.add(ChatReceipt(message_id=message.id, recipient_member_id=recipient.id))
    conversation.last_message_at = timestamp
    return message, True


def close_read_episode(db, member, timestamp):
    jobs = db.scalars(select(ChatNotificationJob).where(ChatNotificationJob.recipient_member_id == member.id,
                                                     ChatNotificationJob.episode_number == member.episode_number)).all()
    for job in jobs:
        pending = unread_messages(db, member.id, job.recipient_account_id)
        if pending:
            job.first_unread_message_id = pending[0].id
            job.due_at = pending[0].sent_at + settings(db)["unread_delay_minutes"] * 60
            continue
        job.episode_closed_at = timestamp
        item = db.get(MailOutbox, job.outbox_id)
        if item and item.status in {"queued", "sending", "failed"}:
            item.status, item.lease_token, item.lease_until = "cancelled", None, 0
            db.add(AuditEvent(action="chat_notification.cancelled", target_account_id=job.recipient_account_id,
                changes_json=json.dumps({"conversation_id": member.conversation_id, "outbox_id": item.id})))


def mail_recipients(db, conversation, member, policy, values):
    if member.member_kind == "participant":
        account = db.get(UserAccount, member.account_id)
        return [account] if ready(account) else []
    # Contact selection controls mail recipients only, never team inbox access.
    return [a for a in db.scalars(select(UserAccount)) if a.id != conversation.participant_account_id
            and conversation_allowed(db, conversation, policy, a, team=True)
            and (not values["contact_ids"] or a.id in values["contact_ids"])]


def prepare_chat_notifications(engine, config):
    timestamp = int(time.time())
    count = 0
    with Session(engine.execution_options(sqlite_immediate=True)) as db:
        values = settings(db)
        if not values["mail_enabled"] or effective_mail(db, config, with_password=False)["transport"] == "disabled":
            return 0
        _revision, policy = load_policy(db)
        members = db.scalars(select(ConversationMember).join(Conversation).where(
            Conversation.merged_into_id.is_(None), ConversationMember.episode_number > 0)).all()
        for member in members:
            conversation = db.get(Conversation, member.conversation_id)
            if not conversation_allowed(db, conversation, policy):
                continue
            unread = unread_messages(db, member.id)
            if not unread:
                continue
            due = unread[0].sent_at + values["unread_delay_minutes"] * 60
            if due > timestamp:
                continue
            for account in mail_recipients(db, conversation, member, policy, values):
                if not account.email_verified_at:
                    continue
                unread = unread_messages(db, member.id, account.id)
                if not unread:
                    continue
                due = unread[0].sent_at + values["unread_delay_minutes"] * 60
                if due > timestamp:
                    continue
                job = db.scalar(select(ChatNotificationJob).where(ChatNotificationJob.recipient_member_id == member.id,
                    ChatNotificationJob.episode_number == member.episode_number, ChatNotificationJob.recipient_account_id == account.id))
                if job:
                    item = db.get(MailOutbox, job.outbox_id)
                    if not job.episode_closed_at and (job.notified_at or item.status != "cancelled"):
                        continue
                item = queue(db, config, account, "chat", {"conversation_id": conversation.id,
                    "member_id": member.id, "episode": member.episode_number})
                if job:
                    job.outbox_id, job.first_unread_message_id, job.due_at = item.id, unread[0].id, due
                    job.notified_at, job.episode_closed_at = None, None
                else:
                    db.add(ChatNotificationJob(recipient_member_id=member.id, recipient_account_id=account.id,
                        episode_number=member.episode_number, first_unread_message_id=unread[0].id, due_at=due, outbox_id=item.id))
                db.add(AuditEvent(action="chat_notification.queued", target_account_id=account.id,
                    changes_json=json.dumps({"conversation_id": conversation.id, "episode": member.episode_number, "outbox_id": item.id})))
                count += 1
        db.commit()
    return count


def chat_delivery_state(db, account, payload, timestamp):
    values = settings(db)
    member = db.get(ConversationMember, payload["member_id"])
    conversation = db.get(Conversation, payload["conversation_id"])
    _revision, policy = load_policy(db)
    if (not values["mail_enabled"] or not member or not conversation or member.conversation_id != conversation.id
            or member.episode_number != payload["episode"] or not conversation_allowed(db, conversation, policy)
            or account.id not in {a.id for a in mail_recipients(db, conversation, member, policy, values)}):
        return "cancel", None, None
    job = db.scalar(select(ChatNotificationJob).where(ChatNotificationJob.recipient_member_id == member.id,
        ChatNotificationJob.episode_number == member.episode_number, ChatNotificationJob.recipient_account_id == account.id))
    unread = unread_messages(db, member.id, account.id)
    if not unread or not job or job.notified_at or job.episode_closed_at:
        return "cancel", None, None
    due = unread[0].sent_at + values["unread_delay_minutes"] * 60
    return ("defer" if due > timestamp else "send"), unread[0].id, due


def mark_chat_notified(db, item_id, timestamp):
    job = db.scalar(select(ChatNotificationJob).where(ChatNotificationJob.outbox_id == item_id))
    if job:
        job.notified_at = timestamp

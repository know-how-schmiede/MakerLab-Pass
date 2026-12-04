"""Conversation authorization, display receipts and unread-episode planning."""
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .accounts import account_setup_complete
from .chat_models import Conversation, ConversationMember, ChatMessage, ChatReceipt, ChatNotificationJob
from .certificate_models import Certificate, MailOutbox
from .models import AuditEvent, UserAccount
from .notifications import effective_mail, queue, read_setting
from .permissions import allowed, load_policy
from .training_models import Training, TrainingVersion, TrainingAttempt, TrainingRecord
import json
import time

SETTINGS_KEY = "chat_settings"
DEFAULT_SETTINGS = {"revision": 0, "contact_ids": [], "mail_enabled": False, "unread_delay_minutes": 60}


def settings(db):
    return read_setting(db, SETTINGS_KEY, DEFAULT_SETTINGS.copy())


def ready(account):
    return bool(account and account.status == "active" and account_setup_complete(account) and not account.must_change_password)


def contact_available(account, policy):
    return ready(account) and account.role != "participant" and allowed(policy, account.role, "chat.contact")


def context_allowed(db, conversation, participant, contact, policy):
    if conversation.certificate_id:
        certificate = db.get(Certificate, conversation.certificate_id)
        return bool(certificate and certificate.person_id == participant.person_id and not certificate.deleted_at
                    and allowed(policy, contact.role, "certificates.review"))
    if conversation.training_id:
        module = db.get(Training, conversation.training_id)
        published = module and module.status == "active" and db.scalar(select(TrainingVersion.id).where(
            TrainingVersion.training_id == module.id, TrainingVersion.status == "published"))
        historical = (db.scalar(select(TrainingRecord.id).where(TrainingRecord.person_id == participant.person_id,
                            TrainingRecord.training_id == conversation.training_id))
            or db.scalar(select(TrainingAttempt.id).join(TrainingVersion).where(
                TrainingAttempt.person_id == participant.person_id, TrainingVersion.training_id == conversation.training_id)))
        return bool(module and (published or historical) and allowed(policy, contact.role, "training.view_participants"))
    return True


def conversation_allowed(db, conversation, policy):
    participant = db.get(UserAccount, conversation.participant_account_id)
    contact = db.get(UserAccount, conversation.contact_account_id)
    return bool(ready(participant) and participant.role == "participant" and contact_available(contact, policy)
        and allowed(policy, participant.role, "chat.use") and allowed(policy, contact.role, "chat.use")
        and context_allowed(db, conversation, participant, contact, policy))


def member_for(db, conversation_id, account_id):
    return db.scalar(select(ConversationMember).where(ConversationMember.conversation_id == conversation_id,
                                                     ConversationMember.account_id == account_id))


def unread_messages(db, member_id):
    return db.scalars(select(ChatMessage).join(ChatReceipt, ChatReceipt.message_id == ChatMessage.id).where(
        ChatReceipt.recipient_member_id == member_id, ChatReceipt.read_at.is_(None))
        .order_by(ChatMessage.sequence_number)).all()


def uuid_value(value):
    try:
        return str(UUID(value))
    except (ValueError, AttributeError, TypeError):
        raise ValueError("Reload the form and try again.") from None


def message_body(value):
    value = value.strip()
    if (not 1 <= len(value) <= 4000 or len(value.encode("utf-8")) > 16000
            or any(ord(char) < 32 and char not in "\n\r\t" for char in value)):
        raise ValueError("Enter a text message with 1–4000 characters.")
    return value.replace("\r\n", "\n").replace("\r", "\n")


def send_message(db, conversation, sender, client_id, body, timestamp):
    previous = db.scalar(select(ChatMessage).where(ChatMessage.sender_member_id == sender.id,
                                                  ChatMessage.client_message_id == client_id))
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
        sender_member_id=sender.id, client_message_id=client_id, body_text=body, sent_at=timestamp)
    db.add(message)
    db.flush()
    db.add(ChatReceipt(message_id=message.id, recipient_member_id=recipient.id))
    conversation.last_message_at = timestamp
    return message, True


def close_read_episode(db, member, timestamp):
    pending = unread_messages(db, member.id)
    job = db.scalar(select(ChatNotificationJob).where(ChatNotificationJob.recipient_member_id == member.id,
                                                     ChatNotificationJob.episode_number == member.episode_number))
    if pending:
        if job:
            job.first_unread_message_id = pending[0].id
            job.due_at = pending[0].sent_at + settings(db)["unread_delay_minutes"] * 60
        return
    if job:
        job.episode_closed_at = timestamp
        item = db.get(MailOutbox, job.outbox_id)
        if item and item.status in {"queued", "sending", "failed"}:
            item.status, item.lease_token, item.lease_until = "cancelled", None, 0
            db.add(AuditEvent(action="chat_notification.cancelled", target_account_id=member.account_id,
                changes_json=json.dumps({"conversation_id": member.conversation_id, "outbox_id": item.id})))


def prepare_chat_notifications(engine, config):
    timestamp = int(time.time())
    count = 0
    with Session(engine.execution_options(sqlite_immediate=True)) as db:
        values = settings(db)
        if not values["mail_enabled"] or effective_mail(db, config, with_password=False)["transport"] == "disabled":
            return 0
        _revision, policy = load_policy(db)
        members = db.scalars(select(ConversationMember).where(ConversationMember.episode_number > 0)).all()
        for member in members:
            conversation = db.get(Conversation, member.conversation_id)
            if not conversation_allowed(db, conversation, policy):
                continue
            account = db.get(UserAccount, member.account_id)
            if not account.email_verified_at:
                continue
            unread = unread_messages(db, member.id)
            if not unread:
                continue
            due = unread[0].sent_at + values["unread_delay_minutes"] * 60
            if due > timestamp:
                continue
            job = db.scalar(select(ChatNotificationJob).where(ChatNotificationJob.recipient_member_id == member.id,
                ChatNotificationJob.episode_number == member.episode_number))
            if job:
                item = db.get(MailOutbox, job.outbox_id)
                if job.notified_at or job.episode_closed_at or item.status != "cancelled":
                    continue
            item = queue(db, config, account, "chat", {"conversation_id": conversation.id,
                "member_id": member.id, "episode": member.episode_number})
            if job:
                job.outbox_id, job.first_unread_message_id, job.due_at = item.id, unread[0].id, due
            else:
                db.add(ChatNotificationJob(recipient_member_id=member.id, episode_number=member.episode_number,
                    first_unread_message_id=unread[0].id, due_at=due, outbox_id=item.id))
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
            or member.account_id != account.id or member.episode_number != payload["episode"]
            or not conversation_allowed(db, conversation, policy)):
        return "cancel", None, None
    unread = unread_messages(db, member.id)
    if not unread:
        return "cancel", None, None
    due = unread[0].sent_at + values["unread_delay_minutes"] * 60
    return ("defer" if due > timestamp else "send"), unread[0].id, due


def mark_chat_notified(db, item_id, timestamp):
    job = db.scalar(select(ChatNotificationJob).where(ChatNotificationJob.outbox_id == item_id))
    if job:
        job.notified_at = timestamp

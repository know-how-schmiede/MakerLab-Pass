"""Private two-person conversations and one notification per unread episode."""
from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from .models import Base


class Conversation(Base):
    __tablename__ = "conversations"
    id: Mapped[int] = mapped_column(primary_key=True)
    participant_account_id: Mapped[int] = mapped_column(ForeignKey("user_accounts.id"), index=True)
    contact_account_id: Mapped[int] = mapped_column(ForeignKey("user_accounts.id"), index=True)
    created_by_account_id: Mapped[int] = mapped_column(ForeignKey("user_accounts.id"))
    creation_key: Mapped[str] = mapped_column(String(36))
    subject: Mapped[str] = mapped_column(String(160))
    training_id: Mapped[int | None] = mapped_column(ForeignKey("trainings.id"))
    certificate_id: Mapped[int | None] = mapped_column(ForeignKey("certificates.id"))
    created_at: Mapped[int]
    last_message_at: Mapped[int]
    __table_args__ = (UniqueConstraint("created_by_account_id", "creation_key"),
        CheckConstraint("participant_account_id != contact_account_id"),
        CheckConstraint("training_id IS NULL OR certificate_id IS NULL"))


class ConversationMember(Base):
    __tablename__ = "conversation_members"
    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"), index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("user_accounts.id"), index=True)
    member_kind: Mapped[str] = mapped_column(String(20))
    episode_number: Mapped[int] = mapped_column(default=0)
    __table_args__ = (UniqueConstraint("conversation_id", "account_id"),
        UniqueConstraint("conversation_id", "member_kind"),
        CheckConstraint("member_kind IN ('participant','contact')"))


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"), index=True)
    sequence_number: Mapped[int]
    sender_member_id: Mapped[int] = mapped_column(ForeignKey("conversation_members.id"))
    client_message_id: Mapped[str] = mapped_column(String(36))
    body_text: Mapped[str] = mapped_column(Text)
    sent_at: Mapped[int]
    __table_args__ = (UniqueConstraint("conversation_id", "sequence_number"),
        UniqueConstraint("sender_member_id", "client_message_id"), CheckConstraint("sequence_number > 0"))


class ChatReceipt(Base):
    __tablename__ = "chat_message_receipts"
    message_id: Mapped[int] = mapped_column(ForeignKey("chat_messages.id"), primary_key=True)
    recipient_member_id: Mapped[int] = mapped_column(ForeignKey("conversation_members.id"), primary_key=True)
    read_at: Mapped[int | None]
    __table_args__ = (Index("ix_chat_receipt_unread", "recipient_member_id", "read_at", "message_id"),)


class ChatNotificationJob(Base):
    __tablename__ = "chat_notification_jobs"
    id: Mapped[int] = mapped_column(primary_key=True)
    recipient_member_id: Mapped[int] = mapped_column(ForeignKey("conversation_members.id"), index=True)
    episode_number: Mapped[int]
    first_unread_message_id: Mapped[int] = mapped_column(ForeignKey("chat_messages.id"))
    due_at: Mapped[int]
    outbox_id: Mapped[int] = mapped_column(ForeignKey("mail_outbox.id"), unique=True)
    notified_at: Mapped[int | None]
    episode_closed_at: Mapped[int | None]
    __table_args__ = (UniqueConstraint("recipient_member_id", "episode_number"),)

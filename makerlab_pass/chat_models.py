"""Persistent user-to-MakerLab threads with a shared team side."""
from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, String, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column
from .models import Base


class ChatIdSequence(Base):
    """One counter prevents deleted conversation URLs from identifying future chats."""
    __tablename__ = "chat_id_sequence"
    id: Mapped[int] = mapped_column(primary_key=True)
    next_conversation_id: Mapped[int]
    __table_args__ = (CheckConstraint("id = 1"), CheckConstraint("next_conversation_id > 0"))


class Conversation(Base):
    __tablename__ = "conversations"
    id: Mapped[int] = mapped_column(primary_key=True)
    participant_account_id: Mapped[int] = mapped_column(ForeignKey("user_accounts.id"), index=True)
    contact_account_id: Mapped[int | None] = mapped_column(ForeignKey("user_accounts.id"), index=True)
    merged_into_id: Mapped[int | None] = mapped_column(ForeignKey("conversations.id"))
    created_by_account_id: Mapped[int] = mapped_column(ForeignKey("user_accounts.id"))
    creation_key: Mapped[str] = mapped_column(String(36))
    subject: Mapped[str] = mapped_column(String(160))
    training_id: Mapped[int | None] = mapped_column(ForeignKey("trainings.id"))
    certificate_id: Mapped[int | None] = mapped_column(ForeignKey("certificates.id"))
    created_at: Mapped[int]
    last_message_at: Mapped[int]
    __table_args__ = (UniqueConstraint("created_by_account_id", "creation_key"),
        Index("uq_chat_user_thread", "participant_account_id", unique=True, sqlite_where=text("merged_into_id IS NULL")),
        CheckConstraint("training_id IS NULL OR certificate_id IS NULL"))


class ConversationMember(Base):
    __tablename__ = "conversation_members"
    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id"), index=True)
    account_id: Mapped[int | None] = mapped_column(ForeignKey("user_accounts.id"), index=True)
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
    sender_account_id: Mapped[int] = mapped_column(ForeignKey("user_accounts.id"))
    legacy_conversation_id: Mapped[int | None] = mapped_column(ForeignKey("conversations.id"))
    client_message_id: Mapped[str] = mapped_column(String(36))
    body_text: Mapped[str] = mapped_column(Text)
    sent_at: Mapped[int]
    individual_team_reads: Mapped[bool] = mapped_column(Boolean, default=False, server_default="0")
    __table_args__ = (UniqueConstraint("conversation_id", "sequence_number"),
        UniqueConstraint("sender_member_id", "sender_account_id", "client_message_id"), CheckConstraint("sequence_number > 0"))


class ChatReceipt(Base):
    __tablename__ = "chat_message_receipts"
    message_id: Mapped[int] = mapped_column(ForeignKey("chat_messages.id"), primary_key=True)
    recipient_member_id: Mapped[int] = mapped_column(ForeignKey("conversation_members.id"), primary_key=True)
    read_at: Mapped[int | None]
    read_by_account_id: Mapped[int | None] = mapped_column(ForeignKey("user_accounts.id"))
    __table_args__ = (Index("ix_chat_receipt_unread", "recipient_member_id", "read_at", "message_id"),)


class ChatReaderReceipt(Base):
    """Actual account reads for admin-authored messages addressed to the team."""
    __tablename__ = "chat_reader_receipts"
    message_id: Mapped[int] = mapped_column(ForeignKey("chat_messages.id", ondelete="CASCADE"), primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("user_accounts.id", ondelete="CASCADE"), primary_key=True)
    read_at: Mapped[int]


class ChatNotificationJob(Base):
    __tablename__ = "chat_notification_jobs"
    id: Mapped[int] = mapped_column(primary_key=True)
    recipient_member_id: Mapped[int] = mapped_column(ForeignKey("conversation_members.id"), index=True)
    recipient_account_id: Mapped[int] = mapped_column(ForeignKey("user_accounts.id"))
    episode_number: Mapped[int]
    first_unread_message_id: Mapped[int] = mapped_column(ForeignKey("chat_messages.id"))
    due_at: Mapped[int]
    outbox_id: Mapped[int] = mapped_column(ForeignKey("mail_outbox.id"), unique=True)
    notified_at: Mapped[int | None]
    episode_closed_at: Mapped[int | None]
    __table_args__ = (UniqueConstraint("recipient_member_id", "episode_number", "recipient_account_id"),)

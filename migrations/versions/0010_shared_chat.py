"""Merge private contact conversations into persistent user/system threads."""
import json
import time
from uuid import NAMESPACE_URL, uuid5
from alembic import op
import sqlalchemy as sa

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None

# Frozen schema is appended below; no dependency on application model changes.
DDL = [
    """CREATE TABLE conversations (
	id INTEGER NOT NULL,
	participant_account_id INTEGER NOT NULL,
	contact_account_id INTEGER,
	merged_into_id INTEGER,
	created_by_account_id INTEGER NOT NULL,
	creation_key VARCHAR(36) NOT NULL,
	subject VARCHAR(160) NOT NULL,
	training_id INTEGER,
	certificate_id INTEGER,
	created_at INTEGER NOT NULL,
	last_message_at INTEGER NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (created_by_account_id, creation_key),
	CHECK (training_id IS NULL OR certificate_id IS NULL),
	FOREIGN KEY(participant_account_id) REFERENCES user_accounts (id),
	FOREIGN KEY(contact_account_id) REFERENCES user_accounts (id),
	FOREIGN KEY(merged_into_id) REFERENCES conversations (id),
	FOREIGN KEY(created_by_account_id) REFERENCES user_accounts (id),
	FOREIGN KEY(training_id) REFERENCES trainings (id),
	FOREIGN KEY(certificate_id) REFERENCES certificates (id)
)""",
    """CREATE INDEX ix_conversations_contact_account_id ON conversations (contact_account_id)""",
    """CREATE INDEX ix_conversations_participant_account_id ON conversations (participant_account_id)""",
    """CREATE UNIQUE INDEX uq_chat_user_thread ON conversations (participant_account_id) WHERE merged_into_id IS NULL""",
    """CREATE TABLE conversation_members (
	id INTEGER NOT NULL,
	conversation_id INTEGER NOT NULL,
	account_id INTEGER,
	member_kind VARCHAR(20) NOT NULL,
	episode_number INTEGER NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (conversation_id, account_id),
	UNIQUE (conversation_id, member_kind),
	CHECK (member_kind IN ('participant','contact')),
	FOREIGN KEY(conversation_id) REFERENCES conversations (id),
	FOREIGN KEY(account_id) REFERENCES user_accounts (id)
)""",
    """CREATE INDEX ix_conversation_members_account_id ON conversation_members (account_id)""",
    """CREATE INDEX ix_conversation_members_conversation_id ON conversation_members (conversation_id)""",
    """CREATE TABLE chat_messages (
	id INTEGER NOT NULL,
	conversation_id INTEGER NOT NULL,
	sequence_number INTEGER NOT NULL,
	sender_member_id INTEGER NOT NULL,
	sender_account_id INTEGER NOT NULL,
	legacy_conversation_id INTEGER,
	client_message_id VARCHAR(36) NOT NULL,
	body_text TEXT NOT NULL,
	sent_at INTEGER NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (conversation_id, sequence_number),
	UNIQUE (sender_member_id, sender_account_id, client_message_id),
	CHECK (sequence_number > 0),
	FOREIGN KEY(conversation_id) REFERENCES conversations (id),
	FOREIGN KEY(sender_member_id) REFERENCES conversation_members (id),
	FOREIGN KEY(sender_account_id) REFERENCES user_accounts (id),
	FOREIGN KEY(legacy_conversation_id) REFERENCES conversations (id)
)""",
    """CREATE INDEX ix_chat_messages_conversation_id ON chat_messages (conversation_id)""",
    """CREATE TABLE chat_message_receipts (
	message_id INTEGER NOT NULL,
	recipient_member_id INTEGER NOT NULL,
	read_at INTEGER,
	read_by_account_id INTEGER,
	PRIMARY KEY (message_id, recipient_member_id),
	FOREIGN KEY(message_id) REFERENCES chat_messages (id),
	FOREIGN KEY(recipient_member_id) REFERENCES conversation_members (id),
	FOREIGN KEY(read_by_account_id) REFERENCES user_accounts (id)
)""",
    """CREATE INDEX ix_chat_receipt_unread ON chat_message_receipts (recipient_member_id, read_at, message_id)""",
    """CREATE TABLE chat_notification_jobs (
	id INTEGER NOT NULL,
	recipient_member_id INTEGER NOT NULL,
	recipient_account_id INTEGER NOT NULL,
	episode_number INTEGER NOT NULL,
	first_unread_message_id INTEGER NOT NULL,
	due_at INTEGER NOT NULL,
	outbox_id INTEGER NOT NULL,
	notified_at INTEGER,
	episode_closed_at INTEGER,
	PRIMARY KEY (id),
	UNIQUE (recipient_member_id, episode_number, recipient_account_id),
	FOREIGN KEY(recipient_member_id) REFERENCES conversation_members (id),
	FOREIGN KEY(recipient_account_id) REFERENCES user_accounts (id),
	FOREIGN KEY(first_unread_message_id) REFERENCES chat_messages (id),
	UNIQUE (outbox_id),
	FOREIGN KEY(outbox_id) REFERENCES mail_outbox (id)
)""",
    """CREATE INDEX ix_chat_notification_jobs_recipient_member_id ON chat_notification_jobs (recipient_member_id)""",
]


def upgrade():
    conn = op.get_bind()
    names = ["conversations", "conversation_members", "chat_messages", "chat_message_receipts", "chat_notification_jobs"]
    data = {name: [dict(row) for row in conn.execute(sa.text("SELECT * FROM " + name)).mappings()] for name in names}
    conversations = {row["id"]: row for row in data["conversations"]}
    members = {row["id"]: row.copy() for row in data["conversation_members"]}
    canonical = {}
    for row in sorted(conversations.values(), key=lambda row: row["id"]):
        canonical.setdefault(row["participant_account_id"], row["id"])
    def main(identifier):
        return canonical[conversations[identifier]["participant_account_id"]]
    main_members = {(row["conversation_id"], row["member_kind"]): row["id"] for row in members.values()}
    for row in data["conversations"]:
        row["merged_into_id"] = None if row["id"] == main(row["id"]) else main(row["id"])
        row["contact_account_id"] = None
    for row in data["conversation_members"]:
        if row["member_kind"] == "contact":
            row["account_id"] = None
        if row["conversation_id"] == main(row["conversation_id"]):
            row["episode_number"] = max((m["episode_number"] for m in members.values()
                if main(m["conversation_id"]) == row["conversation_id"] and m["member_kind"] == row["member_kind"]), default=0) + 1
    sequences, used_keys = {}, set()
    for row in sorted(data["chat_messages"], key=lambda row: (row["sent_at"], row["id"])):
        original = row["conversation_id"]
        row["legacy_conversation_id"] = original
        row["conversation_id"] = main(original)
        sender = members[row["sender_member_id"]]
        row["sender_account_id"] = sender["account_id"]
        row["sender_member_id"] = main_members[(main(original), sender["member_kind"])]
        sequences[row["conversation_id"]] = sequences.get(row["conversation_id"], 0) + 1
        row["sequence_number"] = sequences[row["conversation_id"]]
        key = (row["sender_member_id"], row["sender_account_id"], row["client_message_id"])
        collision = 0
        while key in used_keys:
            collision += 1
            row["client_message_id"] = str(uuid5(NAMESPACE_URL, f"makerlab-migration-message:{row['id']}:{collision}"))
            key = (row["sender_member_id"], row["sender_account_id"], row["client_message_id"])
        used_keys.add((row["sender_member_id"], row["sender_account_id"], row["client_message_id"]))
        target = conversations[row["conversation_id"]]
        target["last_message_at"] = max(target["last_message_at"], row["sent_at"])
    for row in data["chat_message_receipts"]:
        old = members[row["recipient_member_id"]]
        row["read_by_account_id"] = old["account_id"] if row["read_at"] else None
        row["recipient_member_id"] = main_members[(main(old["conversation_id"]), old["member_kind"])]
    for row in data["chat_notification_jobs"]:
        row["recipient_account_id"] = members[row["recipient_member_id"]]["account_id"]
        row["episode_closed_at"] = row["episode_closed_at"] or int(time.time())
    for name in reversed(names):
        op.drop_table(name)
    for sql in DDL:
        op.execute(sql)
    metadata = sa.MetaData()
    for name in names:
        table = sa.Table(name, metadata, autoload_with=conn)
        if data[name]:
            # Canonical rows are inserted before their bookmark aliases.
            rows = sorted(data[name], key=lambda row: bool(row.get("merged_into_id")))
            conn.execute(table.insert(), rows)
    conn.execute(sa.text("UPDATE mail_outbox SET status='cancelled',lease_token=NULL,lease_until=0 "
                         "WHERE template_key='chat' AND status IN ('queued','sending','failed')"))
    saved = conn.execute(sa.text("SELECT value_json FROM system_settings WHERE key='chat_settings'")).scalar()
    if saved:
        values = json.loads(saved)
        values["mail_enabled"] = False
        values["revision"] = values.get("revision", 0) + 1
        conn.execute(sa.text("UPDATE system_settings SET value_json=:value WHERE key='chat_settings'"), {"value": json.dumps(values)})


def downgrade():
    raise RuntimeError("Restore the pre-update backup to return to the private-contact chat schema.")

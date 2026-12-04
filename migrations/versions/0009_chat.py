"""Private conversation history, display receipts and notification episodes."""
from alembic import op
import sqlalchemy as sa

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade():
    source = sa.Table("mail_outbox", sa.MetaData(), autoload_with=op.get_bind())
    for constraint in list(source.constraints):
        if isinstance(constraint, sa.CheckConstraint) and "template_key" in str(constraint.sqltext):
            source.constraints.remove(constraint)
    source.append_constraint(sa.CheckConstraint("template_key IN ('test','expiry','chat')", name="ck_outbox_template"))
    with op.batch_alter_table("mail_outbox", copy_from=source, recreate="always"):
        pass
    op.execute("""CREATE TABLE conversations (
	id INTEGER NOT NULL,
	participant_account_id INTEGER NOT NULL,
	contact_account_id INTEGER NOT NULL,
	created_by_account_id INTEGER NOT NULL,
	creation_key VARCHAR(36) NOT NULL,
	subject VARCHAR(160) NOT NULL,
	training_id INTEGER,
	certificate_id INTEGER,
	created_at INTEGER NOT NULL,
	last_message_at INTEGER NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (created_by_account_id, creation_key),
	CHECK (participant_account_id != contact_account_id),
	CHECK (training_id IS NULL OR certificate_id IS NULL),
	FOREIGN KEY(participant_account_id) REFERENCES user_accounts (id),
	FOREIGN KEY(contact_account_id) REFERENCES user_accounts (id),
	FOREIGN KEY(created_by_account_id) REFERENCES user_accounts (id),
	FOREIGN KEY(training_id) REFERENCES trainings (id),
	FOREIGN KEY(certificate_id) REFERENCES certificates (id)
)""")
    op.execute('CREATE INDEX ix_conversations_contact_account_id ON conversations (contact_account_id)')
    op.execute('CREATE INDEX ix_conversations_participant_account_id ON conversations (participant_account_id)')
    op.execute("""CREATE TABLE conversation_members (
	id INTEGER NOT NULL,
	conversation_id INTEGER NOT NULL,
	account_id INTEGER NOT NULL,
	member_kind VARCHAR(20) NOT NULL,
	episode_number INTEGER NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (conversation_id, account_id),
	UNIQUE (conversation_id, member_kind),
	CHECK (member_kind IN ('participant','contact')),
	FOREIGN KEY(conversation_id) REFERENCES conversations (id),
	FOREIGN KEY(account_id) REFERENCES user_accounts (id)
)""")
    op.execute('CREATE INDEX ix_conversation_members_account_id ON conversation_members (account_id)')
    op.execute('CREATE INDEX ix_conversation_members_conversation_id ON conversation_members (conversation_id)')
    op.execute("""CREATE TABLE chat_messages (
	id INTEGER NOT NULL,
	conversation_id INTEGER NOT NULL,
	sequence_number INTEGER NOT NULL,
	sender_member_id INTEGER NOT NULL,
	client_message_id VARCHAR(36) NOT NULL,
	body_text TEXT NOT NULL,
	sent_at INTEGER NOT NULL,
	PRIMARY KEY (id),
	UNIQUE (conversation_id, sequence_number),
	UNIQUE (sender_member_id, client_message_id),
	CHECK (sequence_number > 0),
	FOREIGN KEY(conversation_id) REFERENCES conversations (id),
	FOREIGN KEY(sender_member_id) REFERENCES conversation_members (id)
)""")
    op.execute('CREATE INDEX ix_chat_messages_conversation_id ON chat_messages (conversation_id)')
    op.execute("""CREATE TABLE chat_message_receipts (
	message_id INTEGER NOT NULL,
	recipient_member_id INTEGER NOT NULL,
	read_at INTEGER,
	PRIMARY KEY (message_id, recipient_member_id),
	FOREIGN KEY(message_id) REFERENCES chat_messages (id),
	FOREIGN KEY(recipient_member_id) REFERENCES conversation_members (id)
)""")
    op.execute('CREATE INDEX ix_chat_receipt_unread ON chat_message_receipts (recipient_member_id, read_at, message_id)')
    op.execute("""CREATE TABLE chat_notification_jobs (
	id INTEGER NOT NULL,
	recipient_member_id INTEGER NOT NULL,
	episode_number INTEGER NOT NULL,
	first_unread_message_id INTEGER NOT NULL,
	due_at INTEGER NOT NULL,
	outbox_id INTEGER NOT NULL,
	notified_at INTEGER,
	episode_closed_at INTEGER,
	PRIMARY KEY (id),
	UNIQUE (recipient_member_id, episode_number),
	FOREIGN KEY(recipient_member_id) REFERENCES conversation_members (id),
	FOREIGN KEY(first_unread_message_id) REFERENCES chat_messages (id),
	UNIQUE (outbox_id),
	FOREIGN KEY(outbox_id) REFERENCES mail_outbox (id)
)""")
    op.execute('CREATE INDEX ix_chat_notification_jobs_recipient_member_id ON chat_notification_jobs (recipient_member_id)')


def downgrade():
    raise RuntimeError("Restore the pre-update backup to retain private message history.")

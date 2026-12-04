"""Stations, NFC cards and attributable attendance intervals."""
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""CREATE TABLE nfc_tags (
	id INTEGER NOT NULL, 
	person_id INTEGER NOT NULL, 
	uid_digest VARCHAR(64) NOT NULL, 
	label VARCHAR(100) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	revision INTEGER NOT NULL, 
	created_at VARCHAR(40) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(person_id) REFERENCES people (id), 
	UNIQUE (uid_digest)
)""")
    op.execute('CREATE INDEX ix_nfc_tags_person_id ON nfc_tags (person_id)')
    op.execute("""CREATE TABLE stations (
	id INTEGER NOT NULL, 
	code VARCHAR(60) NOT NULL, 
	name VARCHAR(100) NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	revision INTEGER NOT NULL, 
	display_seconds INTEGER NOT NULL, 
	staff_idle_seconds INTEGER NOT NULL, 
	staff_max_seconds INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (display_seconds BETWEEN 5 AND 120), 
	CHECK (staff_idle_seconds BETWEEN 30 AND 900), 
	CHECK (staff_max_seconds BETWEEN 60 AND 3600 AND staff_max_seconds >= staff_idle_seconds), 
	UNIQUE (code)
)""")
    op.execute("""CREATE TABLE station_certificates (
	id INTEGER NOT NULL, 
	station_id INTEGER NOT NULL, 
	fingerprint_sha256 VARCHAR(64) NOT NULL, 
	valid_from INTEGER NOT NULL, 
	valid_until INTEGER NOT NULL, 
	revoked_at VARCHAR(40), 
	created_at VARCHAR(40) NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (valid_until > valid_from), 
	FOREIGN KEY(station_id) REFERENCES stations (id), 
	UNIQUE (fingerprint_sha256)
)""")
    op.execute('CREATE INDEX ix_station_certificates_station_id ON station_certificates (station_id)')
    op.execute("""CREATE TABLE terminal_sessions (
	id INTEGER NOT NULL, 
	session_digest VARCHAR(64) NOT NULL, 
	account_id INTEGER NOT NULL, 
	station_id INTEGER NOT NULL, 
	certificate_id INTEGER NOT NULL, 
	tag_id INTEGER NOT NULL, 
	scan_nonce VARCHAR(64) NOT NULL, 
	created_at INTEGER NOT NULL, 
	last_seen_at INTEGER NOT NULL, 
	expires_at INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (session_digest), 
	FOREIGN KEY(account_id) REFERENCES user_accounts (id) ON DELETE CASCADE, 
	FOREIGN KEY(station_id) REFERENCES stations (id), 
	FOREIGN KEY(certificate_id) REFERENCES station_certificates (id), 
	FOREIGN KEY(tag_id) REFERENCES nfc_tags (id)
)""")
    op.execute('CREATE INDEX ix_terminal_sessions_station_id ON terminal_sessions (station_id)')
    op.execute("""CREATE TABLE visits (
	id INTEGER NOT NULL, 
	person_id INTEGER NOT NULL, 
	arrival_station_id INTEGER, 
	departure_station_id INTEGER, 
	arrived_at INTEGER NOT NULL, 
	departed_at INTEGER, 
	person_group_at_arrival VARCHAR(30) NOT NULL, 
	revision INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	CHECK (departed_at IS NULL OR departed_at >= arrived_at), 
	FOREIGN KEY(person_id) REFERENCES people (id), 
	FOREIGN KEY(arrival_station_id) REFERENCES stations (id), 
	FOREIGN KEY(departure_station_id) REFERENCES stations (id)
)""")
    op.execute('CREATE INDEX ix_visit_interval ON visits (arrived_at, departed_at)')
    op.execute('CREATE INDEX ix_visits_person_id ON visits (person_id)')
    op.execute('CREATE UNIQUE INDEX uq_visit_open_person ON visits (person_id) WHERE departed_at IS NULL')
    op.execute("""CREATE TABLE visit_corrections (
	id INTEGER NOT NULL, 
	visit_id INTEGER NOT NULL, 
	actor_account_id INTEGER, 
	old_values_json TEXT NOT NULL, 
	new_values_json TEXT NOT NULL, 
	reason VARCHAR(500) NOT NULL, 
	created_at VARCHAR(40) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(visit_id) REFERENCES visits (id), 
	FOREIGN KEY(actor_account_id) REFERENCES user_accounts (id) ON DELETE SET NULL
)""")
    op.execute('CREATE INDEX ix_visit_corrections_visit_id ON visit_corrections (visit_id)')
    op.execute("""CREATE TABLE terminal_scans (
	station_id INTEGER NOT NULL, 
	certificate_id INTEGER NOT NULL, 
	tag_id INTEGER, 
	request_digest VARCHAR(64) NOT NULL, 
	nonce VARCHAR(64) NOT NULL, 
	scanned_at INTEGER NOT NULL, 
	expires_at INTEGER NOT NULL, 
	action VARCHAR(10), 
	visit_id INTEGER, 
	PRIMARY KEY (station_id), 
	CHECK (action IS NULL OR action IN ('in','out')), 
	FOREIGN KEY(station_id) REFERENCES stations (id), 
	FOREIGN KEY(certificate_id) REFERENCES station_certificates (id), 
	FOREIGN KEY(tag_id) REFERENCES nfc_tags (id), 
	FOREIGN KEY(visit_id) REFERENCES visits (id)
)""")
    op.execute("ALTER TABLE audit_events ADD COLUMN actor_station_id INTEGER REFERENCES stations(id)")


def downgrade():
    raise RuntimeError("Restore the pre-update backup to retain station and attendance history.")

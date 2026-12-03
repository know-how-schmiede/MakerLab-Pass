"""Versioned training and immutable history; no seeded course content."""
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade():
    # Frozen DDL: later model changes must not change this migration.
    op.execute("""
CREATE TABLE trainings (
    id INTEGER NOT NULL, 
    code VARCHAR(60) NOT NULL, 
    status VARCHAR(20) NOT NULL, 
    PRIMARY KEY (id), 
    CHECK (status IN ('active','archived')), 
    UNIQUE (code)
)
""")
    op.execute("""
CREATE TABLE training_versions (
    id INTEGER NOT NULL, 
    training_id INTEGER NOT NULL, 
    language_code VARCHAR(15) NOT NULL, 
    version_number INTEGER NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    description TEXT NOT NULL, 
    contact VARCHAR(300) NOT NULL, 
    status VARCHAR(20) NOT NULL, 
    validity_days INTEGER NOT NULL, 
    requires_quiz BOOLEAN NOT NULL, 
    pass_percent INTEGER NOT NULL, 
    requires_practice BOOLEAN NOT NULL, 
    requires_staff_confirmation BOOLEAN NOT NULL, 
    published_at VARCHAR(40), 
    edit_revision INTEGER NOT NULL, 
    PRIMARY KEY (id), 
    UNIQUE (training_id, language_code, version_number), 
    CHECK (status IN ('draft','published','archived')), 
    CHECK (validity_days BETWEEN 1 AND 3650), 
    CHECK (pass_percent BETWEEN 1 AND 100), 
    CHECK (version_number > 0 AND edit_revision > 0), 
    FOREIGN KEY(training_id) REFERENCES trainings (id)
)
""")
    op.execute("""
CREATE INDEX ix_training_versions_training_id ON training_versions (training_id)
""")
    op.execute("""
CREATE TABLE training_pages (
    id INTEGER NOT NULL, 
    training_version_id INTEGER NOT NULL, 
    position INTEGER NOT NULL, 
    title VARCHAR(160) NOT NULL, 
    content TEXT NOT NULL, 
    is_required BOOLEAN NOT NULL, 
    video_url VARCHAR(1000) NOT NULL, 
    PRIMARY KEY (id), 
    UNIQUE (training_version_id, position), 
    CHECK (position > 0), 
    FOREIGN KEY(training_version_id) REFERENCES training_versions (id)
)
""")
    op.execute("""
CREATE INDEX ix_training_pages_training_version_id ON training_pages (training_version_id)
""")
    op.execute("""
CREATE TABLE training_assets (
    id INTEGER NOT NULL, 
    page_id INTEGER NOT NULL, 
    filename VARCHAR(180) NOT NULL, 
    content_type VARCHAR(40) NOT NULL, 
    alt_text VARCHAR(300) NOT NULL, 
    data BLOB NOT NULL, 
    PRIMARY KEY (id), 
    CHECK (content_type IN ('application/pdf','image/png','image/jpeg','image/webp')), 
    FOREIGN KEY(page_id) REFERENCES training_pages (id)
)
""")
    op.execute("""
CREATE INDEX ix_training_assets_page_id ON training_assets (page_id)
""")
    op.execute("""
CREATE TABLE quiz_questions (
    id INTEGER NOT NULL, 
    training_version_id INTEGER NOT NULL, 
    position INTEGER NOT NULL, 
    question_text TEXT NOT NULL, 
    PRIMARY KEY (id), 
    UNIQUE (training_version_id, position), 
    CHECK (position > 0), 
    FOREIGN KEY(training_version_id) REFERENCES training_versions (id)
)
""")
    op.execute("""
CREATE INDEX ix_quiz_questions_training_version_id ON quiz_questions (training_version_id)
""")
    op.execute("""
CREATE TABLE quiz_options (
    id INTEGER NOT NULL, 
    question_id INTEGER NOT NULL, 
    position INTEGER NOT NULL, 
    answer_text TEXT NOT NULL, 
    is_correct BOOLEAN NOT NULL, 
    PRIMARY KEY (id), 
    UNIQUE (question_id, position), 
    FOREIGN KEY(question_id) REFERENCES quiz_questions (id)
)
""")
    op.execute("""
CREATE INDEX ix_quiz_options_question_id ON quiz_options (question_id)
""")
    op.execute("""
CREATE TABLE training_assignments (
    id INTEGER NOT NULL, 
    person_id INTEGER NOT NULL, 
    training_id INTEGER NOT NULL, 
    assigned_by_account_id INTEGER, 
    assigned_at VARCHAR(40) NOT NULL, 
    is_active BOOLEAN NOT NULL, 
    PRIMARY KEY (id), 
    UNIQUE (person_id, training_id), 
    FOREIGN KEY(person_id) REFERENCES people (id), 
    FOREIGN KEY(training_id) REFERENCES trainings (id), 
    FOREIGN KEY(assigned_by_account_id) REFERENCES user_accounts (id) ON DELETE SET NULL
)
""")
    op.execute("""
CREATE INDEX ix_training_assignments_person_id ON training_assignments (person_id)
""")
    op.execute("""
CREATE TABLE training_attempts (
    id INTEGER NOT NULL, 
    person_id INTEGER NOT NULL, 
    training_version_id INTEGER NOT NULL, 
    started_at VARCHAR(40) NOT NULL, 
    reading_confirmed_at VARCHAR(40), 
    quiz_passed_at VARCHAR(40), 
    practice_confirmed_at VARCHAR(40), 
    practice_confirmed_by_account_id INTEGER, 
    staff_confirmed_at VARCHAR(40), 
    staff_confirmed_by_account_id INTEGER, 
    completed_at VARCHAR(40), 
    PRIMARY KEY (id), 
    FOREIGN KEY(person_id) REFERENCES people (id), 
    FOREIGN KEY(training_version_id) REFERENCES training_versions (id), 
    FOREIGN KEY(practice_confirmed_by_account_id) REFERENCES user_accounts (id) ON DELETE SET NULL, 
    FOREIGN KEY(staff_confirmed_by_account_id) REFERENCES user_accounts (id) ON DELETE SET NULL
)
""")
    op.execute("""
CREATE INDEX ix_training_attempts_person_id ON training_attempts (person_id)
""")
    op.execute("""
CREATE INDEX ix_training_attempts_training_version_id ON training_attempts (training_version_id)
""")
    op.execute("""
CREATE TABLE page_progress (
    attempt_id INTEGER NOT NULL, 
    page_id INTEGER NOT NULL, 
    visited_at VARCHAR(40) NOT NULL, 
    PRIMARY KEY (attempt_id, page_id), 
    FOREIGN KEY(attempt_id) REFERENCES training_attempts (id), 
    FOREIGN KEY(page_id) REFERENCES training_pages (id)
)
""")
    op.execute("""
CREATE TABLE quiz_submissions (
    id INTEGER NOT NULL, 
    attempt_id INTEGER NOT NULL, 
    submitted_at VARCHAR(40) NOT NULL, 
    correct_count INTEGER NOT NULL, 
    question_count INTEGER NOT NULL, 
    passed BOOLEAN NOT NULL, 
    PRIMARY KEY (id), 
    CHECK (correct_count >= 0 AND question_count > 0 AND correct_count <= question_count), 
    FOREIGN KEY(attempt_id) REFERENCES training_attempts (id)
)
""")
    op.execute("""
CREATE INDEX ix_quiz_submissions_attempt_id ON quiz_submissions (attempt_id)
""")
    op.execute("""
CREATE TABLE training_records (
    id INTEGER NOT NULL, 
    person_id INTEGER NOT NULL, 
    training_id INTEGER NOT NULL, 
    training_version_id INTEGER NOT NULL, 
    attempt_id INTEGER, 
    completion_type VARCHAR(20) NOT NULL, 
    completed_on DATE NOT NULL, 
    expires_on DATE NOT NULL, 
    confirmed_by_account_id INTEGER, 
    revoked_at VARCHAR(40), 
    revoked_by_account_id INTEGER, 
    revocation_reason VARCHAR(500) NOT NULL, 
    confirmation_key VARCHAR(32), 
    PRIMARY KEY (id), 
    CHECK (completion_type IN ('digital','in_person')), 
    CHECK (expires_on >= completed_on), 
    CHECK ((completion_type = 'digital' AND attempt_id IS NOT NULL) OR (completion_type = 'in_person' AND attempt_id IS NULL)), 
    FOREIGN KEY(person_id) REFERENCES people (id), 
    FOREIGN KEY(training_id) REFERENCES trainings (id), 
    FOREIGN KEY(training_version_id) REFERENCES training_versions (id), 
    UNIQUE (attempt_id), 
    FOREIGN KEY(attempt_id) REFERENCES training_attempts (id), 
    FOREIGN KEY(confirmed_by_account_id) REFERENCES user_accounts (id) ON DELETE SET NULL, 
    FOREIGN KEY(revoked_by_account_id) REFERENCES user_accounts (id) ON DELETE SET NULL, 
    UNIQUE (confirmation_key)
)
""")
    op.execute("""
CREATE INDEX ix_training_records_person_id ON training_records (person_id)
""")
    op.execute("""
CREATE INDEX ix_training_records_training_id ON training_records (training_id)
""")


def downgrade():
    raise RuntimeError("Restore the pre-update backup to roll back training history.")

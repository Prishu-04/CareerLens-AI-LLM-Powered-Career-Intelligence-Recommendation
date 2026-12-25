"""Student decisions, expiry, anonymous deletion receipts and operational counters."""

from alembic import op

revision = "009_workspace"
down_revision = "008_copilot"


def upgrade() -> None:
    op.execute("""
    ALTER TABLE feedback ADD COLUMN comment text CHECK(char_length(comment)<=500),
        ADD COLUMN recommendation_id uuid, ADD COLUMN profile_version integer,
        ADD COLUMN model_version text, ADD COLUMN source_version text,
        ADD COLUMN idem text, ADD COLUMN digest text, ADD UNIQUE(owner_id,idem);
    ALTER TABLE saved_roles ADD COLUMN source_version text, ADD COLUMN recommendation_id uuid,
        ADD COLUMN profile_version integer, ADD COLUMN model_version text;
    CREATE INDEX latest_ranks ON recommendations(owner_id,profile_version,created_at DESC,rank);
    ALTER TABLE essays ADD COLUMN retain_until timestamptz NOT NULL
        DEFAULT now()+interval '30 days';
    ALTER TABLE chat_sessions ADD COLUMN retain_until timestamptz NOT NULL
        DEFAULT now()+interval '30 days';
    CREATE INDEX essay_expiry ON essays(retain_until);
    CREATE INDEX chat_expiry ON chat_sessions(retain_until);
    ALTER TABLE audit_events ALTER COLUMN actor_id DROP NOT NULL,
        DROP CONSTRAINT audit_events_event_check,
        ADD CHECK(event IN ('login','logout','enqueue','admin_read','account_deleted'));
    CREATE TABLE deletion_receipts(id uuid PRIMARY KEY, token_hash text NOT NULL,
        created_at timestamptz NOT NULL DEFAULT now());
    ALTER TABLE pending_object_deletes ADD COLUMN receipt_id uuid REFERENCES deletion_receipts;
    CREATE TABLE provider_usage(day date, bucket text, calls integer NOT NULL,
        PRIMARY KEY(day,bucket));
    CREATE TABLE worker_status(singleton boolean PRIMARY KEY CHECK(singleton),
        seen timestamptz NOT NULL, essay_enabled boolean NOT NULL,
        extraction_enabled boolean NOT NULL);
    """)

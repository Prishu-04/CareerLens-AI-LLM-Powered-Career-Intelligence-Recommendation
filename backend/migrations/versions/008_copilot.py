"""Published evidence, ingestion history and private chat lifecycle."""

from alembic import op

revision = "008_copilot"
down_revision = "007_essays"


def upgrade() -> None:
    op.execute("""
    ALTER TABLE jobs DROP CONSTRAINT jobs_kind_check, ADD CONSTRAINT jobs_kind_check
      CHECK(kind IN ('test','delete_account','extract','company_analysis','essay','ingest'));
    CREATE TABLE corpus_events(
      id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, created_at timestamptz DEFAULT now(),
      actor_id uuid, job_id uuid, action text NOT NULL, config jsonb NOT NULL,
      source_id text, source_version text NOT NULL, chunk_count int NOT NULL);
    CREATE TABLE corpus_state(singleton boolean PRIMARY KEY CHECK(singleton),
      publication bigint REFERENCES corpus_events, epoch bigint NOT NULL DEFAULT 0);
    INSERT INTO corpus_state(singleton) VALUES(true);
    ALTER TABLE document_chunks ADD COLUMN publication bigint REFERENCES corpus_events,
      ADD COLUMN title text, ADD COLUMN category text, ADD COLUMN chunk_hash text;
    ALTER TABLE chat_messages DROP CONSTRAINT chat_messages_session_id_owner_id_fkey,
      ADD FOREIGN KEY(session_id,owner_id) REFERENCES chat_sessions(id,owner_id) ON DELETE CASCADE,
      ADD COLUMN outcome text, ADD COLUMN reason text, ADD COLUMN model text,
      ADD COLUMN idem text, ADD COLUMN digest text, ADD UNIQUE(session_id,idem);
    ALTER TABLE citations DROP CONSTRAINT citations_message_id_owner_id_fkey,
      ADD FOREIGN KEY(message_id,owner_id) REFERENCES chat_messages(id,owner_id) ON DELETE CASCADE,
      ADD COLUMN source_version text, ADD COLUMN chunk_hash text;
    CREATE INDEX chat_by_owner ON chat_sessions(owner_id,created_at);
    CREATE INDEX messages_by_session ON chat_messages(session_id,created_at);
    CREATE TABLE chat_limits(bucket text PRIMARY KEY, expires timestamptz NOT NULL, hits int);
    """)

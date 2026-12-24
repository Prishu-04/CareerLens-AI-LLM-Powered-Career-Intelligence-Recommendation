"""Search indexes, sessions and fenced queue."""

from alembic import op

revision = '002_runtime'
down_revision = '001_core'


def upgrade() -> None:
    op.execute('''
    CREATE EXTENSION IF NOT EXISTS vector;
    CREATE TABLE document_chunks (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), source_id text NOT NULL, version text NOT NULL,
      ordinal int NOT NULL CHECK(ordinal>=0), body text NOT NULL CHECK(trim(body)<>''),
      start_offset int NOT NULL CHECK(start_offset>=0), end_offset int NOT NULL
        CHECK(end_offset=start_offset+char_length(body)),
      search tsvector GENERATED ALWAYS AS (to_tsvector('english',body)) STORED,
      embedding vector(384), embedding_version text,
      CHECK((embedding IS NULL)=(embedding_version IS NULL)),
      CHECK(embedding_version='sentence-transformers/all-MiniLM-L6-v2:cl-v1'),
      FOREIGN KEY(source_id,version) REFERENCES source_documents(id,version),
      UNIQUE(source_id,ordinal));
    CREATE INDEX chunks_search ON document_chunks USING gin(search);
    CREATE INDEX chunks_cosine ON document_chunks USING hnsw(embedding vector_cosine_ops);
    CREATE TABLE citations (message_id uuid, owner_id uuid NOT NULL, chunk_id uuid REFERENCES document_chunks,
      start_offset int NOT NULL CHECK(start_offset>=0), end_offset int NOT NULL CHECK(end_offset>start_offset),
      FOREIGN KEY(message_id,owner_id) REFERENCES chat_messages(id,owner_id),
      PRIMARY KEY(message_id,chunk_id,start_offset));
    CREATE TABLE login_flows (token_hash char(64) PRIMARY KEY, state text UNIQUE NOT NULL,
      nonce text NOT NULL, verifier text NOT NULL, expires timestamptz NOT NULL);
    CREATE TABLE sessions (token_hash char(64) PRIMARY KEY, owner_id uuid NOT NULL REFERENCES users,
      csrf text NOT NULL, expires timestamptz NOT NULL);
    CREATE INDEX sessions_owner ON sessions(owner_id);
    CREATE TABLE jobs (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), owner_id uuid NOT NULL REFERENCES users,
      kind text NOT NULL CHECK(kind IN ('test','delete_account')), idem text NOT NULL,
      body_hash char(64) NOT NULL, UNIQUE(owner_id,idem),
      state text NOT NULL DEFAULT 'queued' CHECK(state IN ('queued','running','succeeded','failed')),
      attempts int NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 3),
      available_at timestamptz NOT NULL DEFAULT now(), lease_until timestamptz, fence uuid,
      failure text CHECK(failure IN ('lease_expired','temporary','permanent')), artifact_key uuid,
      CHECK((state='running')=(lease_until IS NOT NULL)), CHECK((state='running')=(fence IS NOT NULL)),
      CHECK(state<>'failed' OR failure IS NOT NULL));
    CREATE INDEX jobs_queue ON jobs(kind,state,available_at,lease_until);
    ''')

"""Public role retrieval and immutable references for per-student results."""

from alembic import op

revision = "005_ranking"
down_revision = "004_resume_sections"


def upgrade() -> None:
    op.execute("""
    ALTER TABLE roles ADD COLUMN search tsvector GENERATED ALWAYS AS
      (to_tsvector('english',title || ' ' || family || ' ' || description)) STORED;
    CREATE INDEX role_fts ON roles USING gin(search);
    CREATE TABLE role_vectors (
      role_id text PRIMARY KEY REFERENCES roles ON DELETE CASCADE,
      source_hash char(64) NOT NULL, document text NOT NULL,
      version text NOT NULL CHECK(version='sentence-transformers/all-MiniLM-L6-v2:cl-v1'),
      embedding vector(384) NOT NULL CHECK(vector_norm(embedding)>0));
    CREATE INDEX role_cosine_v1 ON role_vectors USING hnsw(embedding vector_cosine_ops);
    ALTER TABLE recommendations ADD COLUMN created_at timestamptz NOT NULL DEFAULT now();
    """)

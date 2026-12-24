"""Private resume evidence, review state, fenced extraction and object reclamation."""

from alembic import op

revision = "003_resume"
down_revision = "002_runtime"


def upgrade() -> None:
    op.execute("""
    ALTER TABLE uploads ADD COLUMN idem text, ADD COLUMN page_count int CHECK(page_count>0),
      ADD COLUMN parser_version text, ADD COLUMN parsed_hash char(64),
      ADD COLUMN created_at timestamptz NOT NULL DEFAULT now(), ADD UNIQUE(owner_id,idem);
    CREATE INDEX uploads_expiry ON uploads(retain_until);
    CREATE TABLE pending_object_deletes (
      object_key uuid PRIMARY KEY, owner_id uuid NOT NULL, queued_at timestamptz DEFAULT now());
    CREATE TABLE reported_skills (
      profile_id uuid REFERENCES profiles ON DELETE CASCADE, skill_id text REFERENCES skills,
      state text NOT NULL CHECK(state IN ('self_reported','missing')),
      PRIMARY KEY(profile_id,skill_id));
    ALTER TABLE jobs DROP CONSTRAINT jobs_kind_check, DROP CONSTRAINT jobs_failure_check,
      ADD COLUMN upload_id uuid, ADD COLUMN extractor text, ADD COLUMN consent_at timestamptz,
      ADD CONSTRAINT jobs_kind_check CHECK(kind IN ('test','delete_account','extract')),
      ADD CHECK((kind='extract')=(upload_id IS NOT NULL)),
      ADD CHECK(kind<>'extract' OR (extractor IS NOT NULL AND
        (extractor='dictionary' OR (extractor='llm' AND consent_at IS NOT NULL)))),
      ADD FOREIGN KEY(upload_id,owner_id) REFERENCES uploads(id,owner_id) ON DELETE CASCADE,
      ADD CONSTRAINT jobs_failure_check CHECK(failure IN ('lease_expired','temporary','permanent',
        'provider_unavailable','invalid_output','invalid_source','taxonomy_unavailable'));
    CREATE UNIQUE INDEX one_extraction ON jobs(upload_id) WHERE state<>'failed';
    ALTER TABLE profile_claims ADD COLUMN excerpt text, ADD COLUMN extractor_version text,
      ADD COLUMN taxonomy_version text, ADD COLUMN rejected boolean NOT NULL DEFAULT false,
      ADD CHECK(NOT (confirmed AND rejected)),
      ADD CHECK(excerpt IS NULL OR (char_length(excerpt)=end_offset-start_offset
        AND page IS NOT NULL
        AND upload_id IS NOT NULL AND skill_id IS NOT NULL AND extractor_version IS NOT NULL
        AND taxonomy_version IS NOT NULL));
    CREATE UNIQUE INDEX claim_evidence ON profile_claims(upload_id,page,start_offset,end_offset);
    CREATE INDEX claim_upload ON profile_claims(owner_id,upload_id);
    """)

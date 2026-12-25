"""Private versioned drafts and owner-bound analysis results."""

from alembic import op

revision = "007_essays"
down_revision = "006_company_analysis"


def upgrade() -> None:
    op.execute("""
    ALTER TABLE essays ALTER COLUMN role_id DROP NOT NULL,
      ALTER COLUMN object_key SET DEFAULT gen_random_uuid(),
      ADD COLUMN body text CHECK(char_length(trim(body)) BETWEEN 1 AND 6000),
      ADD COLUMN version int NOT NULL DEFAULT 1,
      ADD COLUMN role_hash text, ADD COLUMN idem text, ADD COLUMN body_hash text,
      ADD UNIQUE(owner_id,idem);
    ALTER TABLE jobs DROP CONSTRAINT jobs_kind_check, DROP CONSTRAINT jobs_failure_check,
      ADD COLUMN essay_id uuid,
      ADD FOREIGN KEY(essay_id,owner_id) REFERENCES essays(id,owner_id) ON DELETE CASCADE,
      ADD CHECK((kind='essay')=(essay_id IS NOT NULL)),
      ADD CONSTRAINT jobs_kind_check CHECK(kind IN
        ('test','delete_account','extract','company_analysis','essay')),
      ADD CONSTRAINT jobs_failure_check CHECK(failure IN ('lease_expired','temporary','permanent',
        'provider_unavailable','invalid_output','invalid_source','taxonomy_unavailable',
        'provider_timeout','provider_quota','stale_role','consent_required','token_budget'));
    ALTER TABLE essay_feedback DROP CONSTRAINT essay_feedback_essay_id_owner_id_fkey,
      ADD COLUMN model_version text,
      ADD COLUMN draft_version int, ADD COLUMN mode text,
      ADD COLUMN created_at timestamptz NOT NULL DEFAULT now(),
      ADD CONSTRAINT feedback_draft FOREIGN KEY(essay_id,owner_id)
        REFERENCES essays(id,owner_id) ON DELETE CASCADE;
    CREATE INDEX essay_jobs ON jobs(essay_id);
    CREATE INDEX essay_results ON essay_feedback(essay_id,created_at DESC);
    CREATE TABLE essay_requests(owner_id uuid REFERENCES users ON DELETE CASCADE,
      requested_at timestamptz NOT NULL DEFAULT clock_timestamp());
    CREATE INDEX essay_limit ON essay_requests(owner_id,requested_at);
    """)

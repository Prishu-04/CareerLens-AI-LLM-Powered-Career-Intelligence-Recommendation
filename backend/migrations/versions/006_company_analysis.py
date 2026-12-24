"""Scoped, versioned company analysis and durable refresh jobs."""

from alembic import op

revision = "006_company_analysis"
down_revision = "005_ranking"


def upgrade() -> None:
    op.execute("""
    ALTER TABLE jobs DROP CONSTRAINT jobs_kind_check,
      ADD CONSTRAINT jobs_kind_check CHECK(kind IN ('test','delete_account','extract','company_analysis'));
    ALTER TABLE jobs ADD COLUMN company_id text REFERENCES companies ON DELETE CASCADE,
      ADD COLUMN job_payload jsonb NOT NULL DEFAULT '{}';
    ALTER TABLE jobs ADD CONSTRAINT company_analysis_job_scope
      CHECK ((kind='company_analysis')=(company_id IS NOT NULL));
    ALTER TABLE reviews ADD COLUMN source_scope text NOT NULL DEFAULT 'synthetic-v1';
    ALTER TABLE reviews ADD COLUMN withdrawn_at timestamptz;
    ALTER TABLE review_insights ADD COLUMN analysis_version text NOT NULL DEFAULT 'legacy';
    ALTER TABLE review_insights ADD COLUMN source_scope text NOT NULL DEFAULT 'synthetic-v1';
    ALTER TABLE review_insights ADD COLUMN created_at timestamptz NOT NULL DEFAULT now();
    ALTER TABLE review_insights ADD COLUMN stale boolean NOT NULL DEFAULT false;
    CREATE INDEX review_insight_current ON review_insights(company_id,starts,ends,source_scope,stale);
    CREATE INDEX review_active_filter ON reviews(company_id,reviewed_at) WHERE withdrawn_at IS NULL;
    """)


def downgrade() -> None:
    raise RuntimeError("Forward-only migration")

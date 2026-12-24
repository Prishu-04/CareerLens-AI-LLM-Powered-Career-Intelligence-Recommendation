"""Allow evidence-backed section lines in addition to normalized skills."""

from alembic import op

revision = "004_resume_sections"
down_revision = "003_resume"


def upgrade() -> None:
    op.execute("""
    ALTER TABLE profile_claims DROP CONSTRAINT profile_claims_check2,
      ADD CONSTRAINT resume_evidence CHECK(excerpt IS NULL OR (
        char_length(excerpt)=end_offset-start_offset AND page IS NOT NULL
        AND upload_id IS NOT NULL AND extractor_version IS NOT NULL AND
        ((kind='skill' AND skill_id IS NOT NULL AND taxonomy_version IS NOT NULL)
        OR (kind IN ('education','experience','project') AND skill_id IS NULL
            AND normalized_value=excerpt))));
    DROP INDEX claim_evidence;
    CREATE UNIQUE INDEX claim_evidence
      ON profile_claims(upload_id,page,start_offset,end_offset,kind);
    """)

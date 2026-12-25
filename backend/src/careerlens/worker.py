"""Bounded database probes, private extraction and retention cleanup."""

import json
import logging
import time
from uuid import uuid4

from sqlalchemy import inspect, text

from careerlens.adapters.outbound.database import Database, engine_for
from careerlens.adapters.outbound.essay_llm import OpenAIReviewer
from careerlens.adapters.outbound.essays import run_essay
from careerlens.adapters.outbound.extraction_job import run_extraction
from careerlens.adapters.outbound.ingestion import run_ingest
from careerlens.adapters.outbound.llm import StructuredSelector
from careerlens.adapters.outbound.storage import LocalObjects
from careerlens.adapters.outbound.workspace import sweep
from careerlens.application.use_cases.work import run_once
from careerlens.company_analysis import VERSION, analysis
from careerlens.config import Settings
from careerlens.logging_config import configure_logging


def main() -> None:
    settings = Settings()
    configure_logging(settings.log_level)
    engine = engine_for(settings.database_url)
    db = Database(engine)
    logger = logging.getLogger("careerlens.worker")
    while True:
        inspector = inspect(engine)
        ready = False
        if inspector.has_table("pending_object_deletes") and inspector.has_table("jobs"):
            columns = {column["name"] for column in inspector.get_columns("jobs")}
            ready = {"company_id", "essay_id"} <= columns and inspector.has_table("worker_status")
        if ready:
            break
        logger.info("waiting_for_migration")
        time.sleep(5)

    def probe() -> None:
        with engine.begin() as connection:
            connection.execute(text("SET LOCAL statement_timeout='2s'"))
            connection.execute(text("SELECT 1")).scalar_one()

    def company_analysis_job() -> bool:
        fence = uuid4()
        with engine.begin() as connection:
            job = connection.execute(
                text("""WITH candidate AS (SELECT id FROM jobs
              WHERE kind='company_analysis' AND state='queued' AND available_at<=now()
              ORDER BY available_at FOR UPDATE SKIP LOCKED LIMIT 1)
              UPDATE jobs j SET state='running',attempts=attempts+1,
                lease_until=now()+interval '5 minutes',fence=:fence
              FROM candidate c WHERE j.id=c.id RETURNING j.id,j.company_id"""),
                {"fence": fence},
            ).first()
            if not job:
                return False
            records = connection.execute(
                text("""SELECT id,body,reviewed_at FROM reviews
              WHERE company_id=:company AND synthetic AND withdrawn_at IS NULL
              ORDER BY reviewed_at,id"""),
                {"company": job.company_id},
            ).all()
            rows = [(r.id, job.company_id, r.body, r.reviewed_at) for r in records]
            result = analysis(rows)
            connection.execute(
                text("""INSERT INTO model_versions(id,kind,manifest_hash,metrics,state)
              VALUES(:id,'company_sentiment',repeat('0',64),CAST(:metrics AS jsonb),'validated')
              ON CONFLICT(id) DO NOTHING"""),
                {"id": VERSION, "metrics": "{}"},
            )
            connection.execute(
                text("""INSERT INTO review_insights(id,company_id,starts,ends,sample_count,
              themes,evidence,model_id,analysis_version,source_scope)
              VALUES(gen_random_uuid(),:company,COALESCE(CAST(:starts AS date),current_date),
              COALESCE(CAST(:ends AS date),current_date),:count,CAST(:themes AS jsonb),
              CAST(:evidence AS jsonb),
              :model,:version,'synthetic-v1')"""),
                {
                    "company": job.company_id,
                    "starts": result.get("starts"),
                    "ends": result.get("ends"),
                    "count": result["count"],
                    "themes": json.dumps(result["themes"]),
                    "evidence": json.dumps([r.body[:240] for r in records[:20]]),
                    "model": VERSION,
                    "version": VERSION,
                },
            )
            connection.execute(
                text("""UPDATE jobs SET state='succeeded',lease_until=NULL,fence=NULL
              WHERE id=:id AND fence=:fence AND state='running'"""),
                {"id": job.id, "fence": fence},
            )
            return True

    objects = LocalObjects(settings.object_root)
    provider = (
        StructuredSelector(
            settings.extraction_url,
            settings.extraction_model,
            settings.extraction_key.get_secret_value(),
        )
        if settings.extraction_url
        else None
    )
    reviewer = (
        OpenAIReviewer(settings)
        if settings.essay_provider_approved
        and settings.essay_model
        and settings.essay_openai_key.get_secret_value()
        else None
    )
    logger.info("resume_worker_ready")
    next_cleanup = 0.0
    while True:
        if time.monotonic() >= next_cleanup:
            sweep(engine, objects)
            with engine.begin() as connection:
                connection.execute(
                    text("""INSERT INTO worker_status VALUES(true,now(),:e,:x)
                    ON CONFLICT(singleton) DO UPDATE SET seen=now(),essay_enabled=:e,
                    extraction_enabled=:x"""),
                    dict(e=reviewer is not None, x=provider is not None),
                )
            next_cleanup = time.monotonic() + 60
        processed = run_extraction(engine, objects, provider, settings)
        if processed:
            logger.info("extraction_job_transition")
        if run_essay(engine, reviewer, settings):
            processed = True
            logger.info("essay_job_transition")
        company_processed = settings.app_env != "production" and company_analysis_job()
        if settings.app_env != "production" and run_ingest(engine):
            processed = True
            logger.info("ingest_job_transition")
        if company_processed:
            logger.info("company_analysis_job_transition")
        if run_once(db, probe):
            logger.info("test_job_transition")
        elif not processed and not company_processed:
            time.sleep(2)


if __name__ == "__main__":
    main()

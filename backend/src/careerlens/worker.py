"""Bounded database probes, private extraction and retention cleanup."""

import logging
import time

from sqlalchemy import inspect, text

from careerlens.adapters.outbound.database import Database, engine_for
from careerlens.adapters.outbound.extraction_job import run_extraction
from careerlens.adapters.outbound.llm import StructuredSelector
from careerlens.adapters.outbound.storage import LocalObjects
from careerlens.adapters.outbound.workspace import sweep
from careerlens.application.use_cases.work import run_once
from careerlens.config import Settings
from careerlens.logging_config import configure_logging


def main() -> None:
    settings = Settings()
    configure_logging(settings.log_level)
    engine = engine_for(settings.database_url)
    db = Database(engine)
    logger = logging.getLogger("careerlens.worker")
    while not inspect(engine).has_table("pending_object_deletes"):
        logger.info("waiting_for_migration")
        time.sleep(5)

    def probe() -> None:
        with engine.begin() as connection:
            connection.execute(text("SET LOCAL statement_timeout='2s'"))
            connection.execute(text("SELECT 1")).scalar_one()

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
    logger.info("resume_worker_ready")
    next_cleanup = 0.0
    while True:
        if time.monotonic() >= next_cleanup:
            sweep(engine, objects)
            next_cleanup = time.monotonic() + 60
        processed = run_extraction(engine, objects, provider)
        if processed:
            logger.info("extraction_job_transition")
        if run_once(db, probe):
            logger.info("test_job_transition")
        elif not processed:
            time.sleep(2)


if __name__ == "__main__":
    main()

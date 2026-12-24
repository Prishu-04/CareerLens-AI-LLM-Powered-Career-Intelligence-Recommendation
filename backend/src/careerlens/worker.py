"""Only the bounded database probe is registered."""

import logging
import time

from sqlalchemy import inspect, text

from careerlens.adapters.outbound.database import Database, engine_for
from careerlens.application.use_cases.work import run_once
from careerlens.config import Settings
from careerlens.logging_config import configure_logging


def main() -> None:
    settings = Settings()
    configure_logging(settings.log_level)
    engine = engine_for(settings.database_url)
    db = Database(engine)
    logger = logging.getLogger("careerlens.worker")
    while not inspect(engine).has_table("jobs"):
        logger.info("waiting_for_migration")
        time.sleep(5)

    def probe() -> None:
        with engine.begin() as connection:
            connection.execute(text("SET LOCAL statement_timeout='2s'"))
            connection.execute(text("SELECT 1")).scalar_one()

    logger.info("test_job_worker_ready")
    while True:
        if run_once(db, probe):
            logger.info("test_job_transition")
        else:
            time.sleep(2)


if __name__ == "__main__":
    main()

"""Phase 1 worker entry point; no task handlers exist or are executed yet."""

import logging

from careerlens.config import Settings
from careerlens.logging_config import configure_logging


def main() -> None:
    settings = Settings()
    configure_logging(settings.log_level)
    logging.getLogger("careerlens.worker").info(
        "worker_skeleton_no_handlers_registered_no_tasks_executed"
    )


if __name__ == "__main__":
    main()

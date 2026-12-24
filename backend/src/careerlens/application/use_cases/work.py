from collections.abc import Callable

from careerlens.application.ports.core import Transactions
from careerlens.domain.core import Failure


def run_once(tx: Transactions, probe: Callable[[], None]) -> bool:
    with tx() as uow:
        lease = uow.jobs.claim()
    if not lease:
        return False
    with tx() as uow:
        if not uow.jobs.heartbeat(lease):
            return False
    failure = None
    try:
        probe()
    except TimeoutError, ConnectionError:
        failure = Failure.TEMPORARY
    except Exception:
        failure = Failure.PERMANENT
    with tx() as uow:
        return uow.jobs.finish(lease, failure)

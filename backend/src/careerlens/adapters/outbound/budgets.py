from sqlalchemy import Engine, text

from careerlens.config import Settings
from careerlens.corpus import fingerprint


def reserve(engine: Engine, settings: Settings, principal: str) -> bool:
    """Commit before dispatch so a rolled-back job cannot reclaim a paid attempt."""
    with engine.begin() as db:
        for bucket, cap in [
            ("global", settings.daily_llm_budget),
            (fingerprint(principal), settings.user_daily_llm_budget),
        ]:
            if not cap or not db.scalar(
                text("""INSERT INTO provider_usage(day,bucket,calls)
                VALUES((now() AT TIME ZONE 'UTC')::date,:b,1)
                ON CONFLICT(day,bucket) DO UPDATE SET calls=provider_usage.calls+1
                WHERE provider_usage.calls<:cap RETURNING calls"""),
                dict(b=bucket, cap=cap),
            ):
                db.rollback()
                return False
        return True

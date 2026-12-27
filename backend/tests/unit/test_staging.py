import pytest

from careerlens.config import Settings
from careerlens.staging import compatible


def test_vector_compatibility() -> None:
    assert compatible(160016, "0.8.6")
    assert compatible(160007, "0.8.0")
    assert not compatible(170001, "0.8.6")
    for extension in (None, "0.7.3", "0.8.0-beta", "0.9.0"):
        assert not compatible(160016, extension)


def test_staging_binds_database_tls_and_runtime():
    target = "postgresql://role:fixture@db.internal/careerlens_staging"
    config = dict(
        app_env="production",
        staging_database_host="db.internal",
        database_url=target + "?sslmode=verify-full&sslrootcert=/app/rds.pem",
        app_origin="https://staging.example.org",
        cookie_secure=True,
        redis_url="rediss://cache.internal:6379",
        chat_provider="disabled",
        daily_llm_budget=0,
        user_daily_llm_budget=0,
        session_secret="x" * 40,
    )
    Settings(_env_file=None, **config)
    for override in (
        {"database_url": target},
        {"app_env": "test"},
        {"staging_database_host": "other.internal"},
        {"redis_url": "redis://cache"},
        {"redis_url": "rediss://cache?ssl_cert_reqs=none"},
        {"daily_llm_budget": 1},
        {"user_daily_llm_budget": 1},
        {"chat_openai_key": "fixture"},
    ):
        with pytest.raises(ValueError, match="Unsafe staging"):
            Settings(_env_file=None, **(config | override))

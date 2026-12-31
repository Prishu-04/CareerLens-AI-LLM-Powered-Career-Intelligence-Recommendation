"""Validated runtime settings."""

from __future__ import annotations

from typing import Literal
from urllib.parse import parse_qs, urlsplit

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", case_sensitive=False, hide_input_in_errors=True
    )

    app_env: Literal["development", "test", "production"] = "development"
    vercel: bool = False
    staging_database_host: str = ""
    log_level: str = "INFO"
    database_url: str = "postgresql://careerlens:local-dev-only@127.0.0.1:5432/careerlens"
    redis_url: str = "redis://127.0.0.1:6379/0"
    local_dev_identity_enabled: bool = False
    session_secret: SecretStr = Field(default=SecretStr(""))
    cookie_secure: bool = False
    oidc_issuer: str = ""
    oidc_client_id: str = ""
    oidc_client_secret: SecretStr = SecretStr("")
    app_origin: str = "http://localhost:8000"
    object_root: str = "artifacts/private"
    cron_secret: SecretStr = SecretStr("")
    retention_days: int = Field(default=7, ge=1, le=90)
    daily_llm_budget: int = Field(default=100, ge=0, le=100000)
    user_daily_llm_budget: int = Field(default=10, ge=0, le=10000)
    requests_per_minute: int = Field(default=180, ge=1, le=10000)
    extraction_url: str = ""
    extraction_model: str = ""
    extraction_key: SecretStr = SecretStr("")
    essay_provider_approved: bool = False
    chat_provider: Literal["mock", "openai", "disabled"] = "mock"
    chat_model: str = Field(default="", pattern=r"^[a-zA-Z0-9._-]{0,100}$")
    chat_openai_key: SecretStr = SecretStr("")
    chat_cross_encoder_sha256: str = Field(default="", pattern=r"^([0-9a-f]{64})?$")
    essay_model: str = Field(default="", pattern=r"^[a-zA-Z0-9._-]{0,100}$")
    essay_openai_key: SecretStr = SecretStr("")

    @model_validator(mode="after")
    def reject_unsafe_production_settings(self) -> Settings:
        if self.staging_database_host:
            target = urlsplit(self.database_url)
            cache = urlsplit(self.redis_url)
            if (
                self.app_env != "production"
                or target.hostname != self.staging_database_host
                or target.path != "/careerlens_staging"
                or not target.username
                or not target.password
                or parse_qs(target.query, keep_blank_values=True)
                != {"sslmode": ["verify-full"], "sslrootcert": ["/app/rds.pem"]}
                or cache.scheme != "rediss"
                or not cache.hostname
                or cache.query
                or cache.fragment
                or self.chat_provider != "disabled"
                or self.daily_llm_budget
                or self.user_daily_llm_budget
                or self.chat_openai_key.get_secret_value()
                or self.essay_openai_key.get_secret_value()
                or self.extraction_key.get_secret_value()
                or self.essay_provider_approved
                or self.extraction_url
            ):
                raise ValueError("Unsafe staging database, runtime or provider configuration")
        if self.app_env == "production":
            if self.local_dev_identity_enabled:
                raise ValueError("Local development identity is forbidden in production")
            db = urlsplit(self.database_url)
            if (
                db.scheme != "postgresql"
                or not db.hostname
                or db.hostname in ("localhost", "::1", "0.0.0.0")
                or db.hostname.startswith("127.")
                or "local-dev-only" in self.database_url
                or db.path in ("", "/")
            ):
                raise ValueError("Production requires an explicit non-local database configuration")
            if len(self.session_secret.get_secret_value()) < 32:
                raise ValueError("Production requires a session secret of at least 32 characters")
            if not self.cookie_secure:
                raise ValueError("Production requires secure cookies")
            if self.vercel and len(self.cron_secret.get_secret_value()) < 32:
                raise ValueError(
                    "Vercel production requires a cron secret of at least 32 characters"
                )
            if self.log_level.upper() not in {"INFO", "WARNING", "ERROR", "CRITICAL"}:
                raise ValueError("Unsafe production log level")
            if self.chat_provider == "openai" and not (
                self.chat_model
                and self.chat_openai_key.get_secret_value()
                and self.daily_llm_budget
                and self.user_daily_llm_budget
            ):
                raise ValueError("Live chat requires model, credentials and positive budgets")
        origin = urlsplit(self.app_origin)
        if (
            not origin.hostname
            or origin.scheme not in ("https", "http")
            or origin.path
            or origin.query
            or origin.fragment
            or origin.username is not None
            or origin.port == 0
        ):
            raise ValueError("Expected an exact application origin")
        if self.app_env == "production" and origin.scheme != "https":
            raise ValueError("Hosted origin must use HTTPS")
        if self.local_dev_identity_enabled and (
            self.oidc_issuer or origin.hostname not in ("localhost", "127.0.0.1", "::1")
        ):
            raise ValueError("Local identity requires a loopback origin and no hosted issuer")
        issuer = urlsplit(self.oidc_issuer)
        if (
            self.oidc_issuer or self.oidc_client_id or self.oidc_client_secret.get_secret_value()
        ) and (
            not self.oidc_client_id
            or issuer.scheme != "https"
            or not issuer.hostname
            or issuer.username is not None
            or issuer.query
            or issuer.fragment
        ):
            raise ValueError("OIDC requires an HTTPS issuer and client ID")
        if self.extraction_url:
            endpoint = urlsplit(self.extraction_url)
            if (
                endpoint.scheme != "https"
                or not endpoint.hostname
                or endpoint.username
                or endpoint.query
                or endpoint.fragment
                or not self.extraction_model
                or not self.extraction_key.get_secret_value()
            ):
                raise ValueError("Configure an approved HTTPS endpoint, pinned model and key")
        return self

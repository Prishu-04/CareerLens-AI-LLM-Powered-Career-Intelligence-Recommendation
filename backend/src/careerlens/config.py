"""Validated runtime settings."""

from __future__ import annotations

from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    app_env: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"
    database_url: str = "postgresql://careerlens:local-dev-only@127.0.0.1:5432/careerlens"
    redis_url: str = "redis://127.0.0.1:6379/0"
    local_dev_identity_enabled: bool = False
    session_secret: SecretStr = Field(default=SecretStr(""))
    cookie_secure: bool = False

    @model_validator(mode="after")
    def reject_unsafe_production_settings(self) -> Settings:
        if self.app_env == "production":
            if self.local_dev_identity_enabled:
                raise ValueError("Local development identity is forbidden in production")
            if "local-dev-only" in self.database_url or "127.0.0.1" in self.database_url:
                raise ValueError("Production requires an explicit non-local database configuration")
            if len(self.session_secret.get_secret_value()) < 32:
                raise ValueError("Production requires a session secret of at least 32 characters")
            if not self.cookie_secure:
                raise ValueError("Production requires secure cookies")
        return self

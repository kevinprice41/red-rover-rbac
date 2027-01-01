"""Process configuration."""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", populate_by_name=True)

    environment_id: str = Field(default="local", alias="ENVIRONMENT_ID")
    issuer_url: str = Field(default="", alias="ISSUER_URL")
    jwks_url: str = Field(default="", alias="JWKS_URL")
    audience: str = Field(default="rbac", alias="TOKEN_AUDIENCE")
    require_auth: bool = Field(default=False, alias="REQUIRE_AUTH")
    store_backend: str = Field(default="memory", alias="STORE_BACKEND")
    clickhouse_host: str = Field(default="", alias="CLICKHOUSE_HOST")
    clickhouse_port: int = Field(default=8123, alias="CLICKHOUSE_PORT")
    clickhouse_user: str = Field(default="rbac_writer", alias="CLICKHOUSE_USER")
    clickhouse_password: str = Field(default="", alias="CLICKHOUSE_PASSWORD")
    bootstrap_admins: str = Field(default="", alias="RBAC_BOOTSTRAP_ADMINS")
    listen_host: str = Field(default="0.0.0.0", alias="LISTEN_HOST")
    listen_port: int = Field(default=8080, alias="LISTEN_PORT")

    def admin_subjects(self) -> set[str]:
        return {item.strip() for item in self.bootstrap_admins.split(",") if item.strip()}


def load_settings() -> Settings:
    return Settings()

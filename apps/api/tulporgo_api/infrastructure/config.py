"""API operations settings. Sentry DSN and environment are the shared names (one project); the Healthchecks key and
the probe port are the API's own, so its heartbeat and probes never clash with the bot or the userbot."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ApiOpsSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="TULPORGO_", env_file=".env", extra="ignore", env_ignore_empty=True
    )

    api_hc_ping_key: str = Field(default="", validation_alias="API_HC_PING_KEY")
    sentry_dsn: str = Field(default="", validation_alias="SENTRY_DSN")
    environment: str = "production"
    api_ops_port: int = Field(default=8092, validation_alias="API_OPS_PORT")  # 127.0.0.1 only

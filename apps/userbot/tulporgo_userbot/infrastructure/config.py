"""Userbot-only settings and safety constants. Telegram API credentials come from the environment
(`TULPORGO_TELEGRAM_API_ID`, `TULPORGO_TELEGRAM_API_HASH`), never from the repository."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

DEVICE_MODEL = "TulporGo (driver)"
APP_VERSION = "TulporGo userbot"

TICK_SECONDS = 30  # worker loop; at most ONE post per account per tick spreads sends naturally
LOGIN_TTL_SECONDS = 600  # a pending phone login is dropped after 10 minutes
LOGIN_START_COOLDOWN_SECONDS = 60  # do not ask Telegram for a new code more often than this
MAX_LOGIN_ATTEMPTS = 5  # wrong code / password attempts per pending login


class TelegramApiSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="TULPORGO_", env_file=".env", extra="ignore", env_ignore_empty=True
    )

    telegram_api_id: int = 0
    telegram_api_hash: str = ""

    @property
    def configured(self) -> bool:
        return bool(self.telegram_api_id and self.telegram_api_hash)


class UserbotOpsSettings(BaseSettings):
    """Operations settings of the userbot process. Sentry DSN and environment are the bot's names (one project);
    the Healthchecks key and the probe port are the userbot's own, so its heartbeat and probes never clash with the bot."""

    model_config = SettingsConfigDict(
        env_prefix="TULPORGO_", env_file=".env", extra="ignore", env_ignore_empty=True
    )

    userbot_hc_ping_key: str = Field(default="", validation_alias="USERBOT_HC_PING_KEY")
    sentry_dsn: str = Field(default="", validation_alias="SENTRY_DSN")
    environment: str = "production"
    userbot_ops_port: int = Field(
        default=8091, validation_alias="USERBOT_OPS_PORT"
    )  # 127.0.0.1 only

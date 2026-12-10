"""Bot-only settings (kept out of tulporgo_core.infrastructure.config so the shared core stays untouched)."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class BotExtra(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="TULPORGO_", env_file=".env", extra="ignore", env_ignore_empty=True
    )

    drivers_group_id: int | None = (
        None  # closed drivers group: member tags "Tasdiqlangan" / "Elchi" (Bot API 9.5)
    )
    chat_username: str = "tulporgo_chat"  # public Q&A group (decision 27)
    rate_per_second: float = 25.0  # Telegram allows ~30 msg/s to different chats; keep headroom
    expire_every_seconds: int = 60
    tags_every_seconds: int = 1800
    documents_purge_every_seconds: int = 3600  # rejected document copies (decision 63)
    report_weekday: int = 0  # Monday
    report_hour: int = 9  # 09:00 Asia/Tashkent
    # Optional Telegram features: OFF until the owner approves the UX (CLAUDE.md "Telegram ishlari", rule 4).
    # decision 55 (2026-11-10): the GOAL §4 features are ON by default; set a variable to false to turn one off
    # decision 59: OFF — BotFather's Threaded Mode adds a fee to Telegram Stars purchases
    trip_topics: bool = False  # one topic per trip in each party's private chat (Bot API 9.3; needs topics enabled in BotFather)
    ephemeral_group: bool = (
        True  # group commands + stale group buttons answered ephemerally (Bot API 10.2)
    )
    widgets: bool = True  # trip-status HTML widget in private chats (Bot API 10.4; raw sendWidget)

    # operations (0008.11c, 0008.22): Healthchecks ping key (empty = no pings), Sentry DSN (empty = off), probes port
    # the names are shared by every repository (standard 0008.11b): no TULPORGO_ prefix
    hc_ping_key: str = Field(default="", validation_alias="HC_PING_KEY")
    sentry_dsn: str = Field(default="", validation_alias="SENTRY_DSN")
    environment: str = "production"
    ops_port: int = 8090  # /health, /ready, /metrics on 127.0.0.1 only


def get_extra() -> BotExtra:
    return BotExtra()

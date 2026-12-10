"""Bot entry point: `python -m tulporgo_bot`. This process is the ONLY consumer of bot updates (GOAL.md §2)."""

import asyncio
import importlib
import logging
from collections.abc import Callable
from functools import partial
from typing import Any

from aiogram import Bot, Dispatcher, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.base import BaseStorage
from aiogram.fsm.storage.memory import MemoryStorage
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from tulporgo_core.infrastructure.config import Settings, get_settings
from tulporgo_core.infrastructure.db import make_engine, make_sessionmaker
from tulporgo_core.infrastructure.events import EventBus, InMemoryBus, RedisBus

from tulporgo.observability.context_aiogram import HandlerLogContext, UpdateLogContext
from tulporgo.observability.logging import configure_logging
from tulporgo_bot.infrastructure.config import get_extra
from tulporgo_bot.infrastructure.observability.errors import init_error_reporting
from tulporgo_bot.infrastructure.observability.health import Readiness, database_ping
from tulporgo_bot.infrastructure.observability.health import serve as ops_serve
from tulporgo_bot.infrastructure.observability.heartbeat import start_heartbeat, stop_heartbeat
from tulporgo_bot.infrastructure.observability.metrics import UpdateMetrics

from .infrastructure.context import ContextMiddleware

log = logging.getLogger(__name__)
# Routers owned by other workstreams; included when present so the bot runs at every stage of the build.
OPTIONAL_ROUTERS = [
    "tulporgo_bot.presentation.handlers:router",
    "tulporgo_payments.presentation.bot:router",
    "tulporgo_userbot.presentation.bot:router",
]


def make_bus(settings: Settings) -> InMemoryBus:
    if settings.redis_url:
        import redis.asyncio as redis

        from_url: Callable[[str], Redis] = (
            redis.from_url
        )  # typed alias: the redis package has no stubs here
        return RedisBus(from_url(settings.redis_url))
    return InMemoryBus()


def detached(router: Router) -> Router:
    """The routers are module-level singletons; letting a new dispatcher adopt one that an earlier dispatcher still
    holds makes `build_dispatcher` callable more than once (tests, reloads)."""
    router._parent_router = None
    return router


def make_storage(settings: Settings) -> BaseStorage:
    """FSM state survives restarts when Redis is configured; otherwise in memory (development, tests)."""
    if settings.redis_url:
        from aiogram.fsm.storage.redis import RedisStorage

        return RedisStorage.from_url(settings.redis_url)
    return MemoryStorage()


def build_dispatcher(
    settings: Settings,
    maker: async_sessionmaker[AsyncSession],
    bus: EventBus | None,
    storage: BaseStorage | None = None,
) -> Dispatcher:
    dp = Dispatcher(storage=storage or MemoryStorage())
    dp.update.outer_middleware(UpdateLogContext())
    dp.update.outer_middleware(UpdateMetrics())
    dp.message.middleware(HandlerLogContext())
    dp.callback_query.middleware(HandlerLogContext())
    mw = ContextMiddleware(maker, settings, bus)
    for observer in (
        dp.message,
        dp.callback_query,
        dp.inline_query,
        dp.pre_checkout_query,
        dp.my_chat_member,
        dp.chat_join_request,
        dp.guest_message,
    ):
        observer.outer_middleware(mw)
    for spec in OPTIONAL_ROUTERS:
        mod_name, attr = spec.split(":")
        try:
            dp.include_router(detached(getattr(importlib.import_module(mod_name), attr)))
        except ModuleNotFoundError as e:
            if e.name and mod_name.startswith(e.name):
                log.info("router %s not available yet", spec)
            else:
                raise
    return dp


# Background jobs owned by other workstreams: (module, function). Each returns a handle with `.cancel()`.
OPTIONAL_JOBS = [
    ("tulporgo_payments.infrastructure.jobs", "setup_jobs")
]  # W4: expiry reminders, paid notices, Stars subscriptions


def start_optional_jobs(
    bot: Bot, maker: async_sessionmaker[AsyncSession], settings: Settings, bus: EventBus | None
) -> list[Any]:
    handles = []
    for mod_name, attr in OPTIONAL_JOBS:
        try:
            setup_jobs = getattr(importlib.import_module(mod_name), attr)
        except ModuleNotFoundError as e:
            if e.name and mod_name.startswith(e.name):
                log.info("jobs %s.%s not available", mod_name, attr)
                continue
            raise
        handles.append(setup_jobs(bot, maker, settings, bus))
    return handles


def finish_dispatcher(dp: Dispatcher) -> Dispatcher:
    """Free-text orders and the stale-button catch-all must come after every other handler, so they are attached last
    (after any router a test or another workstream adds on top of build_dispatcher)."""
    from tulporgo_bot.presentation.handlers import fallback

    dp.include_router(detached(fallback))
    return dp


async def pulse(bot: Bot, readiness: Readiness) -> None:
    """The heartbeat's minute call: getMe with a short timeout; success refreshes the Telegram timestamp."""
    await bot.get_me(request_timeout=10)
    readiness.telegram_succeeded()


async def run() -> None:
    configure_logging("INFO")
    settings = get_settings()
    extra = get_extra()
    init_error_reporting(
        extra.sentry_dsn,
        extra.environment,
        secrets=(
            settings.database_url,
            settings.redis_url,
            settings.bot_token,
            settings.click_secret_key,
            settings.payme_key,
            settings.userbot_encryption_key,
            settings.documents_encryption_key,
            settings.backup_encryption_key,
            settings.login_client_secret,
            settings.r2_secret_access_key,
        ),
    )
    maker = make_sessionmaker(make_engine(settings.database_url))
    readiness = Readiness(ping_database=database_ping(maker))
    bus = make_bus(settings)
    bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = finish_dispatcher(build_dispatcher(settings, maker, bus, make_storage(settings)))
    setup = getattr(importlib.import_module("tulporgo_bot.presentation.handlers"), "setup", None)
    runtime = None
    if setup:  # W1 wires event subscribers / schedulers here
        runtime = await setup(bot=bot, maker=maker, settings=settings, bus=bus)
    extra_jobs = start_optional_jobs(bot, maker, settings, bus)
    listener = asyncio.create_task(bus.listen()) if isinstance(bus, RedisBus) else None
    async with ops_serve(readiness, extra.ops_port):
        heartbeat = start_heartbeat(
            extra.hc_ping_key, is_ready=readiness.check, pulse=partial(pulse, bot, readiness)
        )
        readiness.started = True
        try:
            await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
        finally:
            await stop_heartbeat(heartbeat)
            if listener:
                listener.cancel()
            for handle in extra_jobs:
                handle.cancel()
            if runtime is not None:
                await runtime.stop()


if __name__ == "__main__":
    asyncio.run(run())

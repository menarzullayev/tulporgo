"""HTTP API for the Mini App and payment callbacks: `uvicorn tulporgo_api.main:app`. Workstream W3 (+ W2/W4 routers)."""

import importlib
import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from tulporgo_core.infrastructure.config import Settings, get_settings
from tulporgo_core.infrastructure.db import make_engine, make_sessionmaker
from tulporgo_core.infrastructure.events import EventBus, InMemoryBus, RedisBus
from tulporgo_core.shared.errors import DomainError

from tulporgo.observability.context_asgi import REQUEST_ID_HEADER, RequestLogContext
from tulporgo.observability.errors import init_error_reporting
from tulporgo.observability.heartbeat import start_heartbeat, stop_heartbeat
from tulporgo.observability.logging import configure_logging
from tulporgo.observability.probes import Readiness, database_ping
from tulporgo.observability.probes import serve as ops_serve
from tulporgo_api.infrastructure.config import ApiOpsSettings

log = logging.getLogger(__name__)
HEARTBEAT_SLUG = "tulporgo-api"  # the Healthchecks check of this process (the bot and the userbot have their own)
slog = structlog.get_logger(__name__)
OPTIONAL_ROUTERS = [
    "tulporgo_api.presentation.routes:router",
    "tulporgo_api.presentation.legal:router",
    "tulporgo_userbot.presentation.api:router",
    "tulporgo_payments.presentation.api:router",
]


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    ops = ApiOpsSettings()
    readiness: Readiness = app.state.readiness
    async with ops_serve(readiness, ops.api_ops_port):
        heartbeat = start_heartbeat(
            ops.api_hc_ping_key, is_ready=readiness.check, pulse=None, slug=HEARTBEAT_SLUG
        )
        readiness.started = True
        try:
            yield
        finally:
            await stop_heartbeat(heartbeat)


def create_app(
    settings: Settings | None = None,
    maker: async_sessionmaker[AsyncSession] | None = None,
    bus: EventBus | None = None,
) -> FastAPI:
    configure_logging("INFO")
    settings = settings or get_settings()
    ops = ApiOpsSettings()
    init_error_reporting(
        ops.sentry_dsn or None,
        ops.environment,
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
    app = FastAPI(title="TulporGo API", version="0.1.0", lifespan=_lifespan)
    app.add_middleware(RequestLogContext)
    app.state.settings = settings
    app.state.maker = maker or make_sessionmaker(make_engine(settings.database_url))
    app.state.readiness = Readiness(ping_database=database_ping(app.state.maker))
    if bus is None:
        if settings.redis_url:
            import redis.asyncio as redis

            from_url: Callable[[str], Redis] = (
                redis.from_url
            )  # typed alias: the redis package has no stubs here
            bus = RedisBus(from_url(settings.redis_url))
        else:
            bus = InMemoryBus()
    app.state.bus = bus

    @app.exception_handler(DomainError)
    async def domain_error(_: Request, e: DomainError) -> object:
        return JSONResponse({"error": e.code, "detail": str(e)}, status_code=e.status)

    @app.exception_handler(Exception)
    async def unhandled_error(_: Request, e: Exception) -> PlainTextResponse:
        # Starlette answers unhandled errors in its outermost middleware, outside RequestLogContext, so the
        # request id is read here from the context that the failing request left bound (it is cleared next request).
        request_id = structlog.contextvars.get_contextvars().get("request_id")
        slog.error("unhandled_error", error_type=type(e).__name__)
        headers = {REQUEST_ID_HEADER: str(request_id)} if request_id else {}
        return PlainTextResponse("Internal Server Error", status_code=500, headers=headers)

    @app.get("/api/health", response_model=None)  # no response_model: keeps app.openapi() unchanged
    async def health() -> object:
        return {"ok": True}

    for spec in OPTIONAL_ROUTERS:
        mod_name, attr = spec.split(":")
        try:
            app.include_router(getattr(importlib.import_module(mod_name), attr))
        except ModuleNotFoundError as e:
            if e.name and mod_name.startswith(e.name):
                log.info("router %s not available yet", spec)
            else:
                raise
    return app


def __getattr__(name: str) -> object:
    if name == "app":  # lazy: importing the module must not need env settings
        return create_app()
    raise AttributeError(name)

"""HTTP API for the Mini App and payment callbacks: `uvicorn tulporgo_api.main:app`. Workstream W3 (+ W2/W4 routers)."""

import importlib
import logging
from collections.abc import Callable

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from tulporgo_core.infrastructure.config import Settings, get_settings
from tulporgo_core.infrastructure.db import make_engine, make_sessionmaker
from tulporgo_core.infrastructure.events import EventBus, InMemoryBus, RedisBus
from tulporgo_core.shared.errors import DomainError

from tulporgo.observability.context_asgi import RequestLogContext
from tulporgo.observability.logging import configure_logging

log = logging.getLogger(__name__)
OPTIONAL_ROUTERS = [
    "tulporgo_api.presentation.routes:router",
    "tulporgo_api.presentation.legal:router",
    "tulporgo_userbot.presentation.api:router",
    "tulporgo_payments.presentation.api:router",
]


def create_app(
    settings: Settings | None = None,
    maker: async_sessionmaker[AsyncSession] | None = None,
    bus: EventBus | None = None,
) -> FastAPI:
    configure_logging("INFO")
    settings = settings or get_settings()
    app = FastAPI(title="TulporGo API", version="0.1.0")
    app.add_middleware(RequestLogContext)
    app.state.settings = settings
    app.state.maker = maker or make_sessionmaker(make_engine(settings.database_url))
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

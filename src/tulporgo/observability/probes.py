"""/health (the process is alive), /ready (it can serve) and /metrics, on 127.0.0.1 only.

Shared by every process. Ready means: the process has started and the database answers
`SELECT 1` within a short timeout. A process with its own upstream freshness check (the bot's
Telegram timestamp) extends `check` in its own module.

A busy port is logged and the process goes on without probes (rule 15).
"""

import asyncio
import socket
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

import structlog
from aiohttp import web
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

logger = structlog.get_logger(__name__)

DB_TIMEOUT_S = 3.0
HOST = "127.0.0.1"


class Readiness:
    def __init__(
        self,
        ping_database: Callable[[], Awaitable[None]],
    ) -> None:
        self._ping_database = ping_database
        self.started = False

    async def check(self) -> bool:
        if not self.started:
            return False
        try:
            async with asyncio.timeout(DB_TIMEOUT_S):
                await self._ping_database()
        except Exception as error:  # any driver error means "not ready"
            logger.warning("readiness_db_failed", error_type=type(error).__name__)
            return False
        return True


def database_ping(maker: async_sessionmaker[AsyncSession]) -> Callable[[], Awaitable[None]]:
    async def ping() -> None:
        async with maker() as session:
            await session.execute(text("SELECT 1"))

    return ping


def create_app(readiness: Readiness) -> web.Application:
    async def health(_: web.Request) -> web.Response:
        return web.json_response({"status": "ok"})

    async def ready(_: web.Request) -> web.Response:
        ok = await readiness.check()
        return web.json_response({"ready": ok}, status=200 if ok else 503)

    async def metrics(_: web.Request) -> web.Response:
        return web.Response(body=generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})

    app = web.Application()
    app.add_routes(
        [web.get("/health", health), web.get("/ready", ready), web.get("/metrics", metrics)]
    )
    return app


@asynccontextmanager
async def serve(readiness: Readiness, port: int) -> AsyncIterator[bool]:
    """Serve the probes while the block runs. Yields False when the port is busy: the process
    still runs."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind((HOST, port))
    except OSError as error:
        sock.close()
        logger.error("ops_port_unavailable", port=port, error_type=type(error).__name__)
        yield False
        return
    sock.listen(16)
    sock.setblocking(False)
    runner = web.AppRunner(create_app(readiness), access_log=None)
    await runner.setup()
    try:
        await web.SockSite(runner, sock).start()
        logger.info("ops_probes_listening", port=port)
        yield True
    finally:
        await runner.cleanup()

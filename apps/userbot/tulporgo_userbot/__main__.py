import asyncio
import contextlib

from .composition.worker import run

with contextlib.suppress(KeyboardInterrupt):
    asyncio.run(run())

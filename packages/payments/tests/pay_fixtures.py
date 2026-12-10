"""Payment test fixtures. Not a conftest.py on purpose: that name would shadow packages/core/tests/conftest.py
(same module name); test modules import these fixtures explicitly."""

from datetime import date, timedelta

import pytest
from pay_helpers import make_settings
from tulporgo_core.infrastructure.db import Base, make_engine, make_sessionmaker
from tulporgo_core.infrastructure.events import InMemoryBus
from tulporgo_payments.application import ports
from tulporgo_payments.infrastructure.providers import get_provider

ports.register_gateways(get_provider)


@pytest.fixture
async def engine():
    eng = make_engine("sqlite+aiosqlite:///:memory:")
    async with eng.begin() as c:
        await c.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest.fixture
def maker(engine):
    return make_sessionmaker(engine)


@pytest.fixture
async def s(maker):
    async with maker() as session:
        yield session


@pytest.fixture
def cfg():
    return make_settings()


@pytest.fixture
def free_cfg():
    return make_settings(free_period_until=date.today() + timedelta(days=30))


@pytest.fixture
def bus():
    return InMemoryBus()

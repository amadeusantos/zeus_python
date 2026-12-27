"""`create_app()` monta o app; as conexões só existem enquanto o `lifespan` está ativo."""

import asyncio
import contextvars

import asyncpg  # type: ignore[import-untyped]  # o pacote não publica tipos
import pytest
import tortoise.context
from tortoise.connection import get_connection

from src.config import envSettings
from src.main import create_app

pytestmark = pytest.mark.anyio


@pytest.fixture
def created_pools(monkeypatch):
    """Registra os pools do asyncpg criados durante o teste."""
    pools: list[asyncpg.Pool] = []
    create_pool = asyncpg.create_pool

    def spy(*args, **kwargs):
        pool = create_pool(*args, **kwargs)
        pools.append(pool)
        return pool

    monkeypatch.setattr(asyncpg, "create_pool", spy)
    return pools


async def run_as_another_process(scenario, monkeypatch):
    """Roda o cenário sem o ORM que a suíte mantém aberto.

    O Tortoise só aceita um contexto global por processo, e um `lifespan` no contexto da suíte
    fecharia as conexões dela.
    """
    monkeypatch.setattr(tortoise.context, "_global_context", None)
    await asyncio.create_task(scenario(), context=contextvars.Context())


def test_create_app_returns_independent_apps():
    first, second = create_app(), create_app()

    first.add_api_route("/only-in-the-first", lambda: None)

    assert "/only-in-the-first" in first.openapi()["paths"]
    assert "/only-in-the-first" not in second.openapi()["paths"]


async def test_connections_are_opened_and_closed_by_the_lifespan(created_pools, monkeypatch):
    async def scenario():
        app = create_app()
        assert created_pools == []

        async with app.router.lifespan_context(app):
            await get_connection("default").execute_query("SELECT 1")
            [pool] = created_pools
            assert not pool.is_closing()

        assert pool.is_closing()

    await run_as_another_process(scenario, monkeypatch)


async def test_database_pool_size_reaches_the_asyncpg_pool(created_pools, monkeypatch):
    async def scenario():
        app = create_app()

        async with app.router.lifespan_context(app):
            await get_connection("default").execute_query("SELECT 1")
            [pool] = created_pools
            assert pool.get_max_size() == envSettings.DATABASE_POOL_SIZE

    await run_as_another_process(scenario, monkeypatch)

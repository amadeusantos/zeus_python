import os
import secrets

import pytest
from httpx import ASGITransport, AsyncClient

from tests.guard import assert_test_database

# `main` lê as configurações e registra o Tortoise no import: as variáveis de teste
# precisam estar definidas antes, e elas têm precedência sobre o `.env`.
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgres://postgres:postgres@localhost:5434/auth_db_test"
)
assert_test_database(TEST_DATABASE_URL)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["DATABASE_POOL_SIZE"] = "5"
os.environ["SECRET_KEY"] = secrets.token_urlsafe(64)
os.environ["ARGON2_SALT_LENGTH"] = "16"

from src.config import envSettings  # noqa: E402

# Confere também o valor que a aplicação vai realmente usar.
assert_test_database(envSettings.DATABASE_URL)

from main import app  # noqa: E402
from tests.database import clean_database, recreate_schema  # noqa: E402


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="session")
async def application(anyio_backend):
    # O ASGITransport não executa o lifespan, que é onde o Tortoise abre as conexões.
    async with app.router.lifespan_context(app):
        await recreate_schema()
        yield app


@pytest.fixture
async def database(application):
    await clean_database()


@pytest.fixture
async def client(application, database):
    transport = ASGITransport(app=application)
    async with AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client

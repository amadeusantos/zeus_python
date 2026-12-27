"""Formato dos erros do ORM que chegam à API sem virar um erro da aplicação.

Nenhuma rota os provoca de propósito (o e-mail e o nome repetidos, por exemplo, só chegam ao
banco numa corrida entre requisições). Por isso o teste pendura no app rotas que os provocam.
"""

import uuid

import pytest

from src.infrastructure.persistence.tortoise_orm.models import Role
from tests.helpers import create_role

pytestmark = pytest.mark.anyio


async def get_missing_role():
    await Role.get(id=uuid.uuid4())


async def create_duplicated_role():
    await create_role(name="duplicated")
    await create_role(name="duplicated")


@pytest.fixture
def failing_routes(application):
    routes = application.router.routes
    original = list(routes)
    application.add_api_route("/test/missing", get_missing_role)
    application.add_api_route("/test/duplicated", create_duplicated_role)
    yield
    routes[:] = original


async def test_does_not_exist_becomes_404_with_detail(client, failing_routes):
    response = await client.get("/test/missing")

    assert response.status_code == 404
    assert response.json() == {"detail": 'Object "Role" does not exist'}


async def test_integrity_error_becomes_422_with_detail(client, failing_routes):
    response = await client.get("/test/duplicated")

    assert response.status_code == 422
    body = response.json()
    assert set(body) == {"detail"}
    [error] = body["detail"]
    assert set(error) == {"loc", "msg", "type"}
    assert (error["loc"], error["type"]) == ([], "IntegrityError")
    assert 'duplicate key value violates unique constraint "roles_name_key"' in error["msg"]

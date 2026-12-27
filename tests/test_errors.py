"""Formato dos erros: o 422 padrão do FastAPI e o `message` dos erros da aplicação."""

import uuid

import pytest

from tests.helpers import bearer, create_admin_with_token

pytestmark = pytest.mark.anyio


@pytest.fixture
async def admin(client):
    _, token = await create_admin_with_token(client)
    return bearer(token)


def errors_of(response) -> list[tuple[str, list]]:
    assert response.status_code == 422, response.text
    body = response.json()
    assert set(body) == {"detail"}
    return [(error["type"], error["loc"]) for error in body["detail"]]


async def test_returns_the_fastapi_422_body(client, admin):
    response = await client.post("/roles", json={"name": "a", "description": "x"}, headers=admin)

    assert response.status_code == 422
    assert response.json() == {
        "detail": [
            {
                "type": "string_too_short",
                "loc": ["body", "name"],
                "msg": "String should have at least 2 characters",
                "input": "a",
                "ctx": {"min_length": 2},
            }
        ]
    }


async def test_reports_every_invalid_field_of_a_payload(client, admin):
    response = await client.post("/roles", json={"active": "maybe"}, headers=admin)

    assert errors_of(response) == [
        ("missing", ["body", "name"]),
        ("missing", ["body", "description"]),
        ("bool_parsing", ["body", "active"]),
    ]


@pytest.mark.parametrize(
    ("params", "error"),
    [
        ({"page": 0}, ("greater_than_equal", ["query", "page"])),
        ({"size": 0}, ("greater_than_equal", ["query", "size"])),
        ({"active": "maybe"}, ("bool_parsing", ["query", "active"])),
    ],
)
async def test_returns_422_for_an_invalid_query_parameter(client, admin, params, error):
    response = await client.get("/roles", params=params, headers=admin)

    assert errors_of(response) == [error]


async def test_returns_422_for_an_id_that_is_not_a_uuid(client, admin):
    response = await client.get("/roles/not-a-uuid", headers=admin)

    assert errors_of(response) == [("uuid_parsing", ["path", "id"])]


async def test_returns_422_for_an_invalid_partial_update(client, admin):
    response = await client.patch(f"/roles/{uuid.uuid4()}", json={"name": "a" * 129}, headers=admin)

    assert errors_of(response) == [("string_too_long", ["body", "name"])]


async def test_returns_application_errors_as_a_message(client, admin):
    response = await client.get(f"/roles/{uuid.uuid4()}", headers=admin)

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {"message": "Role not found"}

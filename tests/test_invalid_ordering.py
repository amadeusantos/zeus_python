"""`ordering` só aceita os campos que aparecem nos itens da listagem."""

import pytest

from tests.helpers import bearer, create_admin_with_token

pytestmark = pytest.mark.anyio

LISTED_FIELDS = {
    "/users": ["id", "full_name", "email", "active", "is_admin"],
    "/roles": ["id", "name", "description", "active"],
}


@pytest.fixture
async def admin_client(client):
    _, token = await create_admin_with_token(client)
    client.headers.update(bearer(token))
    return client


@pytest.mark.parametrize("prefix", ["", "-"], ids=["ascending", "descending"])
@pytest.mark.parametrize(("path", "field"), [(path, field) for path, fields in LISTED_FIELDS.items() for field in fields])
async def test_orders_by_every_field_of_the_list_items(admin_client, path, field, prefix):
    response = await admin_client.get(path, params={"ordering": prefix + field})

    assert response.status_code == 200, response.text


@pytest.mark.parametrize("path", LISTED_FIELDS)
async def test_treats_an_empty_ordering_as_absent(admin_client, path):
    response = await admin_client.get(path, params={"ordering": ""})

    assert response.status_code == 200, response.text
    assert response.json() == (await admin_client.get(path)).json()


@pytest.mark.parametrize(
    ("path", "ordering"),
    [
        ("/users", "password"),
        ("/users", "-password"),
        ("/users", "roles"),
        ("/users", "roles__name"),
        ("/users", "unknown"),
        ("/users", "--email"),
        ("/users", "-"),
        ("/users", "name"),
        ("/roles", "users__password"),
        ("/roles", "full_name"),
    ],
)
async def test_returns_422_for_an_ordering_field_that_is_not_listed(admin_client, path, ordering):
    response = await admin_client.get(path, params={"ordering": ordering})

    assert response.status_code == 422, response.text
    body = response.json()
    assert set(body) == {"detail"}
    assert [error["loc"] for error in body["detail"]] == [["query", "ordering"]]

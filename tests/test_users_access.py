import pytest

from tests.helpers import DEFAULT_PASSWORD, bearer, create_user, create_user_with_token

pytestmark = pytest.mark.anyio

# `{id}` é trocado pelo id de um usuário existente.
ROUTES = [
    ("GET", "/users", None),
    ("POST", "/users", {"full_name": "Jane Doe", "email": "jane@example.com", "password": DEFAULT_PASSWORD}),
    ("GET", "/users/{id}", None),
    ("PATCH", "/users/{id}", {"full_name": "Jane Roe"}),
    ("DELETE", "/users/{id}", None),
]
ROUTE_IDS = [f"{method} {path}" for method, path, _ in ROUTES]


@pytest.mark.parametrize("method, path, payload", ROUTES, ids=ROUTE_IDS)
async def test_returns_401_without_a_token(client, method, path, payload):
    target = await create_user()

    response = await client.request(method, path.format(id=target.id), json=payload)

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize("method, path, payload", ROUTES, ids=ROUTE_IDS)
async def test_returns_403_for_a_non_admin(client, method, path, payload):
    target = await create_user()
    _, token = await create_user_with_token(client)

    response = await client.request(method, path.format(id=target.id), json=payload, headers=bearer(token))

    assert response.status_code == 403
    assert response.json() == {"message": "User not authorized"}

import secrets
from datetime import datetime, timedelta, timezone

import jwt
import pytest

from src.config import envSettings
from tests.helpers import (
    bearer,
    create_admin_with_token,
    create_role,
    create_user,
    create_user_with_token,
    deactivate_user,
    remove_user,
)

pytestmark = pytest.mark.anyio

INVALID_TOKEN = {"message": "Token is invalid or expired"}


async def get_authenticated(client, token=None):
    return await client.get("/auth/authenticated", headers=bearer(token) if token else {})


async def test_returns_the_user_with_only_the_active_roles(client):
    active_role = await create_role(name="editors")
    inactive_role = await create_role(name="retired", active=False)
    user, token = await create_user_with_token(client, full_name="Jane Doe", roles=[active_role, inactive_role])

    response = await get_authenticated(client, token)

    assert response.status_code == 200
    assert response.json() == {
        "id": user.id,
        "full_name": "Jane Doe",
        "email": user.email,
        "is_admin": False,
        "roles": [{"id": str(active_role.id), "name": "editors"}],
    }


async def test_reports_an_admin_as_such(client):
    admin, token = await create_admin_with_token(client)

    response = await get_authenticated(client, token)

    assert response.status_code == 200
    assert response.json() == {
        "id": admin.id,
        "full_name": admin.full_name,
        "email": admin.email,
        "is_admin": True,
        "roles": [],
    }


async def test_returns_401_without_a_token(client):
    response = await get_authenticated(client)

    assert response.status_code == 401
    # Vem do HTTPBearer do FastAPI, por isso `detail` e não `message`.
    assert response.json() == {"detail": "Not authenticated"}
    assert response.headers["www-authenticate"] == "Bearer"


async def test_returns_401_for_a_malformed_token(client):
    response = await get_authenticated(client, "not.a.token")

    assert response.status_code == 401
    assert response.json() == INVALID_TOKEN


async def test_returns_401_for_a_token_signed_with_another_key(client):
    user = await create_user()
    token = jwt.encode(
        {"sub": user.id, "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
        secrets.token_urlsafe(64),
        algorithm="HS512",
    )

    response = await get_authenticated(client, token)

    assert response.status_code == 401
    assert response.json() == INVALID_TOKEN


async def test_returns_401_for_an_expired_token(client):
    user = await create_user()
    token = jwt.encode(
        {"sub": user.id, "exp": datetime.now(timezone.utc) - timedelta(seconds=1)},
        envSettings.SECRET_KEY,
        algorithm="HS512",
    )

    response = await get_authenticated(client, token)

    assert response.status_code == 401
    assert response.json() == INVALID_TOKEN


async def test_returns_401_when_the_user_is_inactivated_after_receiving_the_token(client):
    user, token = await create_user_with_token(client)
    assert (await get_authenticated(client, token)).status_code == 200

    await deactivate_user(user.id)
    response = await get_authenticated(client, token)

    assert response.status_code == 401
    assert response.json() == INVALID_TOKEN


async def test_returns_401_when_the_user_is_removed_after_receiving_the_token(client):
    user, token = await create_user_with_token(client)
    assert (await get_authenticated(client, token)).status_code == 200

    await remove_user(user.id)
    response = await get_authenticated(client, token)

    assert response.status_code == 401
    assert response.json() == INVALID_TOKEN

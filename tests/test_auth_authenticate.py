import jwt
import pytest

from src.config import envSettings
from tests.helpers import DEFAULT_PASSWORD, WRONG_PASSWORD, create_user

pytestmark = pytest.mark.anyio

INVALID_CREDENTIALS = {"message": "Invalid email or password"}
INACTIVE_USER = {"message": "User account is inactive"}


async def authenticate(client, email, password):
    return await client.post("/auth/authenticate", json={"email": email, "password": password})


async def test_returns_a_bearer_token_valid_for_one_day(client):
    user = await create_user()

    response = await authenticate(client, user.email, user.password)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"access_token", "token_type", "expires_in"}
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 86400

    claims = jwt.decode(body["access_token"], envSettings.SECRET_KEY, algorithms=["HS512"])
    assert claims["sub"] == user.id
    # `iat` e `exp` vêm de duas leituras do relógio, que podem cair em segundos diferentes.
    assert claims["exp"] - claims["iat"] in (86400, 86401)


async def test_returns_401_for_a_wrong_password(client):
    user = await create_user()

    response = await authenticate(client, user.email, WRONG_PASSWORD)

    assert response.status_code == 401
    assert response.json() == INVALID_CREDENTIALS


async def test_returns_the_same_401_for_an_unknown_email(client):
    await create_user()

    response = await authenticate(client, "nobody@example.com", DEFAULT_PASSWORD)

    assert response.status_code == 401
    assert response.json() == INVALID_CREDENTIALS


async def test_returns_403_for_an_inactive_user(client):
    user = await create_user(active=False)

    response = await authenticate(client, user.email, user.password)

    assert response.status_code == 403
    assert response.json() == INACTIVE_USER


async def test_checks_inactivity_before_the_password(client):
    user = await create_user(active=False)

    response = await authenticate(client, user.email, WRONG_PASSWORD)

    assert response.status_code == 403
    assert response.json() == INACTIVE_USER
